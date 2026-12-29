"""Burn test: function values called by `become`, generated (MYLA-2495).

`_gen_becomes.py` makes programs of functions, methods, lambdas, partial
applications and compositions that call each other through function values,
mostly by `become`. Each runs interpreted, natively and built `--checked`, all
with one output, those with tasks on eight workers too; with MYLA_TEST_TARGET
the native builds are the target's. Then no cell is left: the x86-64 programs
run once more with every allocation and release counted.

The suite runs 60 cases without tasks and 30 with them; MYLA_GENERATED=full
runs 1,000 and 400, and MYLA_GENERATED_SEED draws others.
"""
from __future__ import annotations

import tempfile
import unittest

from . import _gen_becomes as gen
from ._differential import CHECKED, FULL, INTERPRETED, NATIVE, SEED, Runner, check, driver, run_all
from ._native import CAN_BUILD_NATIVE, READS_X86, SKIP_REASON, write_program
from .test_generated_objects import cells_left

CASES = 1000 if FULL else 60
WITH_TASKS = 400 if FULL else 30
PER_PROGRAM = 50

RUNNERS = [INTERPRETED, NATIVE, CHECKED]
TASK_RUNNERS = [*RUNNERS, Runner("8 workers", "native", {"MYLA_THREADS": "8"})]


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
