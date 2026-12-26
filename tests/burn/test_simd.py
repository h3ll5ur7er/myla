"""Burn tests of std.simd (MYLA-2241, MYLA-2242): the vector types, whose
methods' bodies in Myla say what they mean (D775, D780).

- `Module`: the module is what its generator writes, and every one of its
  methods is one the compiler puts instructions for or one listed here.
- `Operations`: every operation against its scalar model on awkward numbers,
  and the errors of what isn't there, interpreted and built (and built with
  the bodies called, `--no-vectors`): the same bits, messages and positions.
"""
from __future__ import annotations

import concurrent.futures
import os
import subprocess
import sys
import tempfile
import unittest

from ._native import CAN_BUILD_NATIVE, SKIP_REASON, Program, native_build, run_argv, selfhost_run, target_flags, write_program
from ._simd_programs import ERROR_CASES, ERRORS, operations
from ._tools import STDLIB_ROOT, selfhost_tool

ROOT = os.path.dirname(STDLIB_ROOT)


def run(binary: str, *args: str) -> tuple[str, str, int]:
    argv, exe = run_argv(binary, args=args)
    proc = subprocess.run(argv, executable=exe, capture_output=True, text=True, timeout=600)
    return proc.stdout, proc.stderr, proc.returncode


class Module(unittest.TestCase):
    def test_it_is_what_the_generator_writes(self) -> None:
        proc = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "gen_std_simd.py"), "--check"], capture_output=True, text=True)
        self.assertEqual((proc.returncode, proc.stderr), (0, ""))


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class Operations(unittest.TestCase):
    maxDiff = 4000

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name

    def test_every_operation(self) -> None:
        path = write_program(self.tmp, operations())
        with concurrent.futures.ThreadPoolExecutor() as pool:
            interpreted = pool.submit(selfhost_run, path)
            built = os.path.join(self.tmp, "prog")
            native_build(Program(path), built)
            out, err, code = run(built)
            self.assertEqual((err, code), ("", 0))
            self.assertEqual([line for line in out.splitlines() if ": 0 wrong, " not in line], [])
            self.assertGreater(len(out.splitlines()), 500)
            self.assertEqual(interpreted.result(), (out, "", 0))

    def test_what_is_not_there(self) -> None:
        path = write_program(self.tmp, ERRORS)
        built = os.path.join(self.tmp, "prog")
        native_build(Program(path), built)

        def case(c: tuple[str, int, int]) -> tuple[tuple, tuple]:
            args = [c[0], str(c[1]), str(c[2])]
            return selfhost_run(path, args), run(built, *args)

        failed = 0
        with concurrent.futures.ThreadPoolExecutor() as pool:
            for c, (interpreted, native) in zip(ERROR_CASES, pool.map(case, ERROR_CASES)):
                with self.subTest(c):
                    self.assertEqual(native[0], interpreted[0])
                    self.assertEqual(native[1].splitlines()[:2], interpreted[1].splitlines()[:2])
                    self.assertEqual(native[2], interpreted[2])
                failed += interpreted[2] != 0
        self.assertGreater(failed, 40)
        self.assertGreater(len(ERROR_CASES) - failed, 20)

    def test_a_position_is_the_programs(self) -> None:
        # a store's error is its call's, also through a function that passes
        # its own caller's on
        path = write_program(self.tmp, ERRORS)
        for args, want in ((["store", "13", "16"], "list index 16 out of bounds (len 16)"), (["passed_on", "1", "4"], "list index 4 out of bounds (len 4)")):
            _, err, code = selfhost_run(path, args)
            self.assertEqual(code, 1)
            self.assertIn(want, err)
            self.assertIn("main.my:", err)
        self.assertIn("simd.my:", selfhost_run(path, ["load", "13", "16"])[1])


if __name__ == "__main__":
    unittest.main()
