"""Burn test: function values called by `become` (MYLA-2495) and chains of
`become await` (MYLA-2493), generated.

`_gen_becomes.py` makes programs of functions, methods, lambdas, partial
applications and compositions that call each other through function values,
mostly by `become`. Each runs interpreted, natively and built `--checked`, all
with one output, those with tasks on eight workers too; with MYLA_TEST_TARGET
the native builds are the target's. Then no cell is left: the x86-64 programs
run once more with every allocation and release counted.

`_gen_chains.py` makes chains of `become await` through functions, methods,
bounds, objects, actors and async lambdas, among calls that wait, children,
deferred blocks, cancels and time limits; built `--checked` they run on 1, 4
and 16 workers.

The suite runs 60 cases without tasks, 30 with them and 40 chains;
MYLA_GENERATED=full runs 1,000, 400 and 600, and MYLA_GENERATED_SEED draws
others.
"""
from __future__ import annotations

import os
import tempfile
import unittest
from unittest import mock

from . import _gen_becomes as gen
from . import _gen_chains
from ._differential import CHECKED, FULL, INTERPRETED, NATIVE, SEED, Runner, check, driver, run_all
from ._native import CAN_BUILD_NATIVE, READS_X86, SKIP_REASON, write_program
from .test_generated_objects import cells_left

CASES = 1000 if FULL else 60
WITH_TASKS = 400 if FULL else 30
PER_PROGRAM = 50
CHAINS = 600 if FULL else 40
CHAINS_PER_PROGRAM = 20

RUNNERS = [INTERPRETED, NATIVE, CHECKED]
TASK_RUNNERS = [*RUNNERS, Runner("8 workers", "native", {"MYLA_THREADS": "8"})]

CHAIN_RUNNERS = [INTERPRETED, NATIVE, *(Runner(f"checked, {n} workers", "checked", {"MYLA_THREADS": n}) for n in ("1", "4", "16"))]


# what the runtime keeps once a program has slept, had a time limit and waited
# in a channel
_WAITED = """let limited = await task.timeout(1, async () => await task.sleep(5))
async let asleep = task.sleep(1)
let ch = task.channel<str>(0)
async let sent = ch.send("x")
let got = await ch.recv()"""


def chains(numbers, first: str = "") -> str:
    cases = [_gen_chains.case(i, str(SEED)) for i in numbers]
    return driver(_gen_chains.PRELUDE, ([("", first)] if first else []) + cases, is_async=True)


def program(numbers, tasks: bool) -> str:
    prelude = gen.PRELUDE + ("\nimport std.task as task" if tasks else "")
    return driver(prelude, [gen.case(i, str(SEED), tasks) for i in numbers], is_async=tasks)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class GeneratedBecomes(unittest.TestCase):
    def held(self, count: int, tasks: bool, runners: list) -> None:
        for first in range(0, count, PER_PROGRAM):
            numbers = range(first, min(count, first + PER_PROGRAM))
            names = [f"case{i}" for i in numbers]
            with tempfile.TemporaryDirectory() as tmp:
                results = run_all(write_program(tmp, program(numbers, tasks), "becomes.my"), len(names), runners)
            with self.subTest(cases=f"{first} to {numbers[-1]}"):
                # (a runtime error would hide what comes after it)
                check(self, names, results, {}, lambda name, outs: next((o for o in outs.values() if "!!" in o), None))

    def test_every_runner_prints_the_same(self) -> None:
        self.held(CASES, False, RUNNERS)

    def test_with_tasks(self) -> None:
        self.held(WITH_TASKS, True, TASK_RUNNERS)

    def test_chains_of_become_await(self) -> None:
        for first in range(0, CHAINS, CHAINS_PER_PROGRAM):
            numbers = range(first, min(CHAINS, first + CHAINS_PER_PROGRAM))
            names = [f"chain{i}" for i in numbers]
            with tempfile.TemporaryDirectory() as tmp:
                results = run_all(write_program(tmp, chains(numbers), "chains.my"), len(names), CHAIN_RUNNERS)
            with self.subTest(cases=f"{first} to {numbers[-1]}"):
                check(self, names, results, {}, lambda name, outs: next((o for o in outs.values() if "!!" in o), None))

    @unittest.skipUnless(READS_X86, "it counts in the x86-64 assembly")
    def test_no_cell_is_left_of_a_chain(self) -> None:
        # (on one worker: another may be freeing one as the program ends)
        with mock.patch.dict(os.environ, MYLA_THREADS="1"):
            own = cells_left(chains([], _WAITED))[0]
            for first in range(0, CHAINS, CHAINS_PER_PROGRAM):
                numbers = range(first, min(CHAINS, first + CHAINS_PER_PROGRAM))
                with self.subTest(cases=f"{first} to {numbers[-1]}"):
                    self.assertEqual(cells_left(chains(numbers, _WAITED)), (own, ""))

    @unittest.skipUnless(READS_X86, "it counts in the x86-64 assembly")
    def test_no_cell_is_left(self) -> None:
        for tasks, count in ((False, CASES), (True, WITH_TASKS)):
            own = cells_left(program([], tasks))[0]     # what the runtime keeps
            for first in range(0, count, PER_PROGRAM):
                numbers = range(first, min(count, first + PER_PROGRAM))
                with self.subTest(tasks=tasks, cases=f"{first} to {numbers[-1]}"):
                    self.assertEqual(cells_left(program(numbers, tasks)), (own, ""))


if __name__ == "__main__":
    unittest.main()
