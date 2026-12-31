"""Burn test: trait objects, generated (MYLA-2442 to MYLA-2445).

`_gen_objects.py` makes programs of random types behind one or several
traits, copied, changed through `var self`, narrowed, nested in lists, maps,
options, structs, enums and each other, captured, passed to functions and to
generic functions with bounds, and handed to child tasks and actors, with
what they must print by a model in Python that copies every value whole
(D900). Some run in async functions, their traits with async methods
(MYLA-2490), in programs without tasks and in those with. Each runs interpreted, natively and built `--checked`, those with
tasks on one worker and on eight too; with MYLA_TEST_TARGET the native builds
are the target's. Then no cell is left: the x86-64 programs run once more
with every allocation and release counted.

The suite runs 60 cases of plain functions, 20 of async ones without tasks
and 40 with them; MYLA_GENERATED=full runs 1,000, 300 and 400, and MYLA_GENERATED_SEED draws others.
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
AWAITS = 300 if FULL else 20
WITH_TASKS = 400 if FULL else 40
# the cases of one program, which is as long as a program should be
PER_PROGRAM = 100

TASKS_BEGUN = """async let began = task.sleep(1)
await began
print((await task.timeout(60000, async () => await task.group(async (g: task.Group<int>) => 1))).unwrap_or(0))"""

TASK_RUNNERS = [*RUNNERS, Runner("1 worker", "native", {"MYLA_THREADS": "1"}), Runner("8 workers", "native", {"MYLA_THREADS": "8"})]


def program(cases: list, tasks: bool, awaits: bool = False) -> str:
    prelude = "import std.task as task" if tasks else "async fun no_wait() {}" if awaits else ""
    out = driver(prelude, [c[:2] for c in cases], is_async=tasks or awaits)
    # std.process brings tasks, so async cases without them do without its
    # `args`: after a case that stops the program there is no start at the next
    return out.replace("import std.process as gen_process\n", "").replace("gen_process.args()", '["", "0"]') if awaits else out


def assembly(source: str) -> str:
    """The program's x86-64 assembly."""
    with tempfile.TemporaryDirectory() as tmp:
        path = write_program(tmp, source)
        return subprocess.run([selfhost_tool("gen_main"), path, STDLIB_ROOT], capture_output=True, text=True, check=True).stdout


# a released cell, whose size is 16 bytes before it, filled with 0x5a: what
# still reads it finds no value of the program's, and an address there is none
SPOILED = """\tpushq %rax
\tpushq %rcx
\tpushq %rdi
\tmovq -16(%rdi), %rcx
\tmovb $0x5a, %al
\trep stosb
\tpopq %rdi
\tpopq %rcx
\tpopq %rax
"""


def counted_run(source: str) -> subprocess.CompletedProcess:
    """A run of the x86-64 program `source` whose status is how many cells of
    the heap it still holds as it ends (at most 200): its assembly with a count
    of the runtime's allocations and releases, each cell spoiled as it is
    released. On one worker: another may be freeing one as the program ends."""
    asm = assembly(source)
    with tempfile.TemporaryDirectory() as tmp:
        # (with tasks: `alloc_drained` ends in a second `alloc_tasks`)
        if "\nmyla_std$rt$alloc_tasks:\n" in asm:
            counted = {"alloc_tasks": "incq", "free_tasks": "decq", "alloc_drained": "decq"}
        else:
            counted = {"alloc": "incq", "free": "decq"}
        for name, op in counted.items():
            label = f"\nmyla_std$rt${name}:\n"
            assert asm.count(label) == 1, name
            asm = asm.replace(label, f"{label}\tlock {op} __test_cells(%rip)\n" + (SPOILED if name.startswith("free") else ""))
        label = "\nmyla_std$rt$exit_program:\n"
        assert asm.count(label) == 1
        asm = asm.replace(label, label + "\tmovq __test_cells(%rip), %rdi\n\tcmpq $200, %rdi\n\tjbe .Ltest_few\n"
                                         "\tmovq $200, %rdi\n.Ltest_few:\n")
        asm += "\n\t.bss\n\t.balign 8\n__test_cells:\n\t.skip 8\n"
        binary = os.path.join(tmp, "prog")
        with open(binary + ".s", "w", encoding="utf-8") as fh:
            fh.write(asm)
        assemble(binary + ".s", binary)
        return subprocess.run([binary], capture_output=True, text=True, errors="replace", timeout=120, env=dict(os.environ, MYLA_THREADS="1"))


def cells_left(source: str) -> tuple[int, str]:
    """How many cells `source` still holds as it ends (`counted_run`), and what
    it wrote to stderr."""
    run = counted_run(source)
    return run.returncode, run.stderr


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class GeneratedObjects(unittest.TestCase):
    def held(self, count: int, tasks: bool, runners: list, awaits: bool = False) -> None:
        for first in range(0, count, PER_PROGRAM):
            numbers = range(first, min(count, first + PER_PROGRAM))
            cases = [gen.case(i, str(SEED), tasks, awaits) for i in numbers]
            names = [f"case{i}" for i in numbers]
            want = {name: c[2] for name, c in zip(names, cases)}
            with tempfile.TemporaryDirectory() as tmp:
                results = run_all(write_program(tmp, program(cases, tasks, awaits), "objects.my"), len(names), runners)

            def as_the_model(name: str, outs: dict[str, str]) -> str | None:
                got = next(iter(outs.values()))
                return None if got == want[name] else f"the model says {want[name]!r}"
            with self.subTest(cases=f"{first} to {numbers[-1]}"):
                check(self, names, results, {}, as_the_model)

    def test_every_case_prints_what_the_model_says(self) -> None:
        self.held(CASES, False, RUNNERS)

    def test_async_methods_without_tasks(self) -> None:
        self.held(AWAITS, False, RUNNERS, awaits=True)

    @unittest.skipUnless(READS_X86, "it reads the x86-64 assembly")
    def test_which_programs_have_frames(self) -> None:
        # (the two kinds of async cases differ in it: a frame maker each)
        for tasks, awaits in ((True, False), (False, True)):
            cases = [gen.case(i, str(SEED), tasks, awaits) for i in range(5)]
            self.assertIn("async fun move", program(cases, tasks, awaits))
            self.assertEqual("__new:" in assembly(program(cases, tasks, awaits)), tasks)

    def test_tasks_and_actors_get_copies(self) -> None:
        self.held(WITH_TASKS, True, TASK_RUNNERS)

    @unittest.skipUnless(READS_X86, "it counts in the x86-64 assembly")
    def test_no_cell_is_left(self) -> None:
        # the counting sees a cell that a program ends without releasing
        self.assertEqual(cells_left('fun main() {\n    print(f"{1}")\n}\n'), (0, ""))
        kept = 'import std.process as process\nfun main() {\n    let xs = [f"{1}"]\n    if xs.len() == 1 { process.exit(0) }\n    print(xs[0])\n}\n'
        self.assertEqual(cells_left(kept)[0], cells_left(kept.replace("== 1", "== 2"))[0] + 2)
        for count, tasks, awaits in ((CASES, False, False), (AWAITS, False, True), (WITH_TASKS, True, False)):
            # (what the runtime keeps to the end once a program has done these)
            first = [("", TASKS_BEGUN)] if tasks else []
            programs = {f"cases {i}": program(first + [gen.case(k, str(SEED), tasks, awaits) for k in range(i, min(count, i + PER_PROGRAM))], tasks, awaits)
                        for i in range(0, count, PER_PROGRAM)}
            if not tasks and not awaits:
                programs["the written ones"] = driver(PRELUDE, [(decls, body) for _, decls, body, _ in WRITTEN])
            own = cells_left(program(first, tasks, awaits))[0]
            for name, source in programs.items():
                with self.subTest(tasks=tasks, awaits=awaits, program=name):
                    self.assertEqual(cells_left(source), (own, ""))


if __name__ == "__main__":
    unittest.main()
