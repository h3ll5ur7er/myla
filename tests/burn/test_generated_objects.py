"""Burn test: trait objects, generated (MYLA-2442, MYLA-2445).

`_gen_objects.py` makes programs of random types behind one or several
traits, copied, changed through `var self`, narrowed, nested in lists, maps,
options, structs, enums and each other, captured, and passed to functions
and to generic functions with bounds, with what they must print by a model
in Python that copies every value whole (D900). The runners are
`test_trait_objects`': the interpreter, and once the back ends build objects
(its `NATIVE_TOO`, MYLA-2443) the native and the checked build too, on the
target of MYLA_TEST_TARGET.

The suite runs 60 cases; MYLA_GENERATED=full runs 1,000, and
MYLA_GENERATED_SEED draws others.
"""
from __future__ import annotations

import tempfile
import unittest

from . import _gen_objects as gen
from ._differential import FULL, SEED, check, driver, run_all
from ._native import CAN_BUILD_NATIVE, write_program
from .test_trait_objects import NATIVE_TOO, RUNNERS

CASES = 1000 if FULL else 60
# the cases of one program, which is as long as a program should be
PER_PROGRAM = 100


@unittest.skipUnless(CAN_BUILD_NATIVE or not NATIVE_TOO, "native code can't be built here")
class GeneratedObjects(unittest.TestCase):
    def test_every_case_prints_what_the_model_says(self) -> None:
        for first in range(0, CASES, PER_PROGRAM):
            numbers = range(first, min(CASES, first + PER_PROGRAM))
            cases = [gen.case(i, str(SEED)) for i in numbers]
            names = [f"case{i}" for i in numbers]
            want = {name: c[2] for name, c in zip(names, cases)}
            with tempfile.TemporaryDirectory() as tmp:
                path = write_program(tmp, driver("", [c[:2] for c in cases]), "objects.my")
                results = run_all(path, len(names), RUNNERS)

            def as_the_model(name: str, outs: dict[str, str]) -> str | None:
                got = next(iter(outs.values()))
                return None if got == want[name] else f"the model says {want[name]!r}"
            with self.subTest(cases=f"{first} to {numbers[-1]}"):
                check(self, names, results, {}, as_the_model)


if __name__ == "__main__":
    unittest.main()
