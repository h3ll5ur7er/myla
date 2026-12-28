"""Burn test: trait objects, generated (MYLA-2442 to MYLA-2445).

`_gen_objects.py` makes programs of random types behind one or several
traits, copied, changed through `var self`, narrowed, nested in lists, maps,
options, structs, enums and each other, captured, passed to functions and to
generic functions with bounds, and handed to child tasks and actors, with
what they must print by a model in Python that copies every value whole
(D900). Each runs interpreted, natively and built `--checked`, those with
tasks on one worker and on eight too; with MYLA_TEST_TARGET the native builds
are the target's. Then no cell is left: the x86-64 programs run once more
with every allocation and release counted.

The suite runs 60 cases without tasks and 40 with them; MYLA_GENERATED=full
runs 1,000 and 400, and MYLA_GENERATED_SEED draws others.
"""
from __future__ import annotations

import os
import re
import subprocess
import tempfile
import unittest

from . import _gen_objects as gen
from ._differential import FULL, SEED, Runner, check, driver, run_all
from ._native import CAN_BUILD_NATIVE, READS_X86, SKIP_REASON, assemble, write_program
from ._tools import STDLIB_ROOT, selfhost_tool
from .test_trait_objects import CASES as WRITTEN, PRELUDE, RUNNERS

CASES = 1000 if FULL else 60
WITH_TASKS = 400 if FULL else 40
# the cases of one program, which is as long as a program should be
PER_PROGRAM = 100

TASK_RUNNERS = [*RUNNERS, Runner("1 worker", "native", {"MYLA_THREADS": "1"}), Runner("8 workers", "native", {"MYLA_THREADS": "8"})]


def program(cases: list, tasks: bool) -> str:
    return driver("import std.task as task" if tasks else "", [c[:2] for c in cases], is_async=tasks)


def cells_left(source: str) -> tuple[int, str]:
    """How many cells of the heap the x86-64 program `source` still holds as
    it ends (at most 200), and what it wrote to stderr: its assembly with a
    count of the runtime's allocations and releases, given as its status."""
    with tempfile.TemporaryDirectory() as tmp:
        path = write_program(tmp, source)
        asm = subprocess.run([selfhost_tool("gen_main"), path, STDLIB_ROOT], capture_output=True, text=True, check=True).stdout
        # (with tasks: `alloc_drained` ends in a second `alloc_tasks`)
        if "\nmyla_std$rt$alloc_tasks:\n" in asm:
            counted = {"alloc_tasks": "incq", "free_tasks": "decq", "alloc_drained": "decq"}
        else:
            counted = {"alloc": "incq", "free": "decq"}
        for name, op in counted.items():
            label = f"\nmyla_std$rt${name}:\n"
            assert asm.count(label) == 1, name
            asm = asm.replace(label, f"{label}\tlock {op} __test_cells(%rip)\n")
        label = "\nmyla_std$rt$exit_program:\n"
        assert asm.count(label) == 1
        asm = asm.replace(label, label + "\tmovq __test_cells(%rip), %rdi\n\tcmpq $200, %rdi\n\tjbe .Ltest_few\n"
                                         "\tmovq $200, %rdi\n.Ltest_few:\n")
        asm += "\n\t.bss\n\t.balign 8\n__test_cells:\n\t.skip 8\n"
        binary = os.path.join(tmp, "prog")
        with open(binary + ".s", "w", encoding="utf-8") as fh:
            fh.write(asm)
        assemble(binary + ".s", binary)
        run = subprocess.run([binary], capture_output=True, text=True, timeout=120)
        return run.returncode, run.stderr


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class GeneratedObjects(unittest.TestCase):
    def held(self, count: int, tasks: bool, runners: list) -> None:
        for first in range(0, count, PER_PROGRAM):
            numbers = range(first, min(count, first + PER_PROGRAM))
            cases = [gen.case(i, str(SEED), tasks) for i in numbers]
            names = [f"case{i}" for i in numbers]
            want = {name: c[2] for name, c in zip(names, cases)}
            with tempfile.TemporaryDirectory() as tmp:
                results = run_all(write_program(tmp, program(cases, tasks), "objects.my"), len(names), runners)

            def as_the_model(name: str, outs: dict[str, str]) -> str | None:
                got = next(iter(outs.values()))
                return None if got == want[name] else f"the model says {want[name]!r}"
            with self.subTest(cases=f"{first} to {numbers[-1]}"):
                check(self, names, results, {}, as_the_model)

    def test_every_case_prints_what_the_model_says(self) -> None:
        self.held(CASES, False, RUNNERS)

    def test_tasks_and_actors_get_copies(self) -> None:
        self.held(WITH_TASKS, True, TASK_RUNNERS)

    @unittest.skipUnless(READS_X86, "it counts in the x86-64 assembly")
    def test_no_cell_is_left(self) -> None:
        # the counting sees a cell that a program ends without releasing
        self.assertEqual(cells_left('fun main() {\n    print(f"{1}")\n}\n'), (0, ""))
        kept = 'import std.process as process\nfun main() {\n    let xs = [f"{1}"]\n    if xs.len() == 1 { process.exit(0) }\n    print(xs[0])\n}\n'
        self.assertEqual(cells_left(kept)[0], cells_left(kept.replace("== 1", "== 2"))[0] + 2)
        for tasks in (False, True):
            count = WITH_TASKS if tasks else CASES
            programs = {f"cases {i}": program([gen.case(k, str(SEED), tasks) for k in range(i, min(count, i + PER_PROGRAM))], tasks)
                        for i in range(0, count, PER_PROGRAM)}
            if not tasks:
                programs["the written ones"] = driver(PRELUDE, [(decls, body) for _, decls, body, _ in WRITTEN])
            # (what the runtime itself keeps to the end)
            own = cells_left(program([], tasks))[0]
            for name, source in programs.items():
                with self.subTest(tasks=tasks, program=name):
                    self.assertEqual(cells_left(source), (own, ""))


if __name__ == "__main__":
    unittest.main()
