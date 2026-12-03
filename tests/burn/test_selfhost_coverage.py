"""`#test` coverage of the self-hosted compiler, softly enforced (D109,
MYLA-184): the share of value-returning functions in `selfhost/` with cases is
reported per module and overall; below 80 % the test warns (in its output and,
in CI, as a GitHub annotation) without failing."""

import os
import sys
import unittest
import warnings

_REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(_REPO, "scripts"))

import test_coverage  # noqa: E402


class TestSelfhostCoverage(unittest.TestCase):
    def test_counts(self):
        # the counter itself: functions and methods with a result count, a
        # function counts as tested with one case
        import tempfile
        src = ("#test(1)[1]\nfun a(x: int) -> int {\n    return x\n}\n"
               "fun b(x: int) -> int {\n    return x\n}\n"
               "fun c() {\n    return\n}\n"
               "struct S {\n    n: int,\n}\n"
               "impl S {\n    #test(S { n: 1 })[1]\n    fun get(self) -> int {\n        return self.n\n    }\n"
               "    fun put(var self, n: int) {\n        self.n = n\n    }\n}\n")
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "m.my"), "w", encoding="utf-8") as fh:
                fh.write(src)
            self.assertEqual(test_coverage.coverage(tmp), [("m.my", 2, 3)])

    def test_listed_functions(self):
        listing = "f #1\nf #2 (a label #3)\nt\nT.m #1\n[str: int32].m #1\nV.mul$float64 #1\n"
        self.assertEqual(sorted(test_coverage.listed_functions(listing)), ["f", "m", "m", "mul", "t"])

    def test_what_it_counts_runs(self):
        # every function counted as tested has its cases run by `myla test`
        # (MYLA-1165: the runners skipped a method of an imported type, the
        # back ends' `impl CodeGen` in files of their own, which this counted)
        import collections
        import subprocess
        from tests.burn._tools import STDLIB_ROOT, selfhost_tool
        directory = os.path.join(_REPO, "selfhost")
        for name in sorted(os.listdir(directory)):
            if not name.endswith(".my"):
                continue
            path = os.path.join(directory, name)
            counted, _ = test_coverage.tested_functions(path)
            if not counted:
                continue
            proc = subprocess.run([selfhost_tool("main"), "test", path, "--list", "--stdlib", STDLIB_ROOT],
                                  capture_output=True, text=True, timeout=600)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            listed = collections.Counter(test_coverage.listed_functions(proc.stdout))
            # (by name: a name counted twice, a method of two types, is
            # listed for each)
            missing = collections.Counter(counted) - listed
            self.assertEqual(missing, collections.Counter(), f"{name}: counted as tested, never run")

    def test_selfhost_coverage(self):
        rows = test_coverage.coverage(os.path.join(_REPO, "selfhost"))
        share = test_coverage.overall(rows)
        print("\n" + test_coverage.report(rows), file=sys.stderr)
        if share < test_coverage.TARGET:
            msg = (f"#test coverage of selfhost/ is {share:.0%}, below the target of "
                   f"{test_coverage.TARGET:.0%} (D109)")
            if os.environ.get("GITHUB_ACTIONS"):
                print(f"::warning::{msg}", file=sys.stderr)
            warnings.warn(msg)


if __name__ == "__main__":
    unittest.main()
