"""Burn test: the benchmarks are correct (MYLA-242).

Each benchmark under benchmarks/ (`benchmarks/run.py` measures them) runs at
its small `test_size`: the interpreter, native code and both C versions
(idiomatic, and with Myla's semantics) print the same, and its `#test` cases
pass. So the set can't drift into measuring wrong programs. And run.py itself:
what it builds for wasm32 prints the same under Node, and its summary
(MYLA-270)."""
import importlib.util
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

from tests.burn._native import CAN_BUILD_NATIVE, SKIP_REASON, linux_only
from tests.burn._tools import _REPO, selfhost_tool
from tests.burn.test_wasm import HAVE_WASM, WASM_SKIP

_BENCH = os.path.join(_REPO, "benchmarks")
_SPEC = importlib.util.spec_from_file_location("benchmarks_run", os.path.join(_BENCH, "run.py"))
run = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(run)


def _names() -> list[str]:
    return sorted(d for d in os.listdir(_BENCH) if os.path.isfile(os.path.join(_BENCH, d, "bench.json")))


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class Benchmarks(unittest.TestCase):
    def test_there_are_benchmarks(self):
        self.assertGreaterEqual(len(_names()), 3)

    def test_every_version_prints_the_same(self):
        myla = selfhost_tool("main")
        cc = shutil.which("cc") or shutil.which("gcc")
        with tempfile.TemporaryDirectory() as tmp:
            for name in _names():
                with self.subTest(benchmark=name):
                    with open(os.path.join(_BENCH, name, "bench.json"), encoding="utf-8") as fh:
                        size = str(json.load(fh)["test_size"])
                    src = os.path.join(_BENCH, name, name + ".my")
                    ran = subprocess.run([myla, "interp", src, size], capture_output=True, text=True)
                    self.assertEqual(ran.returncode, 0, ran.stderr)
                    want = ran.stdout
                    exe = os.path.join(tmp, name)
                    built = subprocess.run([myla, "build", src, "-o", exe], capture_output=True, text=True)
                    self.assertEqual(built.returncode, 0, built.stderr)
                    self.assertEqual(subprocess.run([exe, size], capture_output=True, text=True).stdout, want)
                    tested = subprocess.run([myla, "test", src], capture_output=True, text=True)
                    self.assertEqual(tested.returncode, 0, tested.stdout + tested.stderr)
                    if cc is None:
                        continue
                    for c_file in (name + ".c", name + "_myla.c"):
                        c_exe = os.path.join(tmp, c_file + ".out")
                        compiled = subprocess.run([cc, "-O1", "-fwrapv", "-Wall", "-Werror", "-o", c_exe,
                                                   os.path.join(_BENCH, name, c_file), "-lm"], capture_output=True,
                                                  text=True)
                        self.assertEqual(compiled.returncode, 0, compiled.stderr)
                        out = subprocess.run([c_exe, size], capture_output=True, text=True).stdout
                        self.assertEqual(out, want, c_file)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@linux_only("run.py measures with wait4")
class Run(unittest.TestCase):
    @unittest.skipUnless(HAVE_WASM, WASM_SKIP)
    def test_wasm_prints_what_the_machine_s_program_prints(self):
        myla = selfhost_tool("main")
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(run, "OUT", tmp):
            for name in _names():
                with self.subTest(benchmark=name):
                    size = run.config(name)["test_size"]
                    want = run.run_once(run.build(name, "myla", myla), size)[0]
                    exe = run.build(name, "myla", myla, run.WASM)
                    with open(exe, "rb") as fh:
                        self.assertEqual(fh.read(4), b"\0asm")
                    out, _, _, kb = run.run_once(exe, size, run.WASM)
                    self.assertEqual(out, want)
                    # its linear memory (a stack of 8 MiB and what it used), not Node's
                    self.assertEqual(kb % 64, 0)
                    self.assertGreater(kb, 8192)

    def test_a_version_that_prints_something_else_is_no_result(self):
        with mock.patch.object(run, "build", lambda name, variant, myla, target: variant), \
             mock.patch.object(run.os.path, "getsize", return_value=1), \
             mock.patch.object(run, "run_once", lambda exe, size, target: (exe[0], 1.0, mock.Mock(ru_utime=1, ru_stime=0, ru_minflt=0), 1)):
            with self.assertRaisesRegex(SystemExit, "fib: c_clang printed"):
                run.measure("fib", "myla", 1, False, 0, run.WASM)

    def test_the_summary(self):
        def result(name: str, **seconds: float) -> dict:
            return {"name": name, "size": 1000, "variants": {v: {"seconds": s} for v, s in seconds.items()}}
        lines = run.summary([result("a", myla=0.4, c_clang=0.1, c_myla_clang=0.2), result("b", myla=0.1, c_myla_clang=0.2)]).splitlines()
        self.assertEqual(lines[0], "| Benchmark (size) | Myla | C, clang -O2 | C + Myla semantics, clang -O2 | Myla ÷ C + Myla semantics, clang -O2 |")
        self.assertEqual(lines[2:4], ["| a (1,000) | 400 ms | 100 ms | 200 ms | 2.00× |", "| b (1,000) | 100 ms | – | 200 ms | 0.50× |"])
        self.assertEqual(lines[-1], "Myla ÷ C + Myla semantics, clang -O2, geometric mean: 1.00×.")
        # (nothing to compare with: Myla's times alone)
        self.assertEqual(run.summary([result("a", myla=0.4)]).splitlines()[2:], ["| a (1,000) | 400 ms |"])


if __name__ == "__main__":
    unittest.main()
