"""Burn test: operands that leave (`?`, `return`, `break`, `continue`) after
others were made for the same expression (MYLA-2533), generated.

`_gen_leaves.py` makes an expression of every shape that keeps what its
operands give (calls, methods, constructors, literals, partial applications,
objects, actors, awaited calls), leaves it at each of its operands in turn and
once runs it to its end. Each case prints the same interpreted, native and
`--checked`; then no cell is left: the x86-64 programs run once more with every
allocation and release counted, and a released cell's content spoiled.

The suite runs every shape twice, and once awaited; MYLA_GENERATED=full runs
them 20 and 10 times, and MYLA_GENERATED_SEED draws others.
"""
from __future__ import annotations

import tempfile
import unittest

from . import _gen_leaves as gen
from ._differential import FULL, SEED, THREE, check, driver, run_all
from ._native import CAN_BUILD_NATIVE, READS_X86, SKIP_REASON, write_program
from .test_generated_objects import cells_left, counted_run

CASES = len(gen.FORMS) * (20 if FULL else 2)
AWAITS = len(gen.AWAITED + gen.FORMS) * (10 if FULL else 1)
PER_PROGRAM = 45


def program(cases: list, awaits: bool) -> str:
    return driver(gen.PRELUDE + (gen.AWAITING if awaits else ""), [c[1:] for c in cases], is_async=awaits)


def programs():
    for awaits, count in ((False, CASES), (True, AWAITS)):
        for first in range(0, count, PER_PROGRAM):
            yield awaits, [gen.case(i, str(SEED), awaits) for i in range(first, min(count, first + PER_PROGRAM))]


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class GeneratedLeaves(unittest.TestCase):
    def test_every_runner_prints_the_same(self) -> None:
        for awaits, cases in programs():
            names = [c[0] for c in cases]
            with self.subTest(awaits=awaits, cases=f"{names[0]} to {names[-1]}"):
                with tempfile.TemporaryDirectory() as tmp:
                    results = run_all(write_program(tmp, program(cases, awaits), "leaves.my"), len(names), THREE)
                # (a runtime error would hide what comes after it)
                check(self, names, results, {}, lambda name, outs: next((o for o in outs.values() if "!!" in o), None))

    @unittest.skipUnless(READS_X86, "it counts in the x86-64 assembly")
    def test_no_cell_is_left(self) -> None:
        own = {awaits: cells_left(program([], awaits)) for awaits in (False, True)}     # what the runtime keeps
        for awaits, cases in programs():
            run = counted_run(program(cases, awaits))
            self.assertNotIn("ZZZZ", run.stdout)            # text of a released cell
            if (run.returncode, run.stderr) == own[awaits]:
                continue
            # which of them
            left = {c[0]: cells_left(program([c], awaits)) for c in cases}
            self.fail(f"(status, stderr) with nothing left: {own[awaits]}; with MYLA_GENERATED_SEED={SEED} these leave cells: "
                      + repr({name: got for name, got in left.items() if got != own[awaits]}))


if __name__ == "__main__":
    unittest.main()
