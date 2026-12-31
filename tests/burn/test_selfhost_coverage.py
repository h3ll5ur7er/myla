"""`#test` coverage of the self-hosted compiler, softly enforced (D109,
MYLA-184): the share of value-returning functions in `selfhost/` with cases is
reported per module and overall; below 80 % the test warns (in its output and,
in CI, as a GitHub annotation) without failing. What fails is a module of
`selfhost/`, `lib/` or `tools/` whose share falls below its row of
`tests/burn/data/test-coverage.txt` (D990, MYLA-2556)."""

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

    def test_no_modules_share_falls(self):
        messages = test_coverage.fallen(_REPO, test_coverage.read_table(os.path.join(_REPO, test_coverage.TABLE)))
        self.assertEqual(messages, [], "\n".join(["", *messages, "", test_coverage.ADVICE]))

    def test_what_a_fall_is(self):
        self.assertFalse(test_coverage.falls((8, 10), (8, 10)))
        self.assertTrue(test_coverage.falls((8, 11), (8, 10)))      # a new function without a test
        self.assertTrue(test_coverage.falls((7, 10), (8, 10)))      # a function's cases taken out
        self.assertFalse(test_coverage.falls((7, 9), (8, 10)))      # a tested function taken out
        self.assertFalse(test_coverage.falls((9, 11), (8, 10)))     # two more, one without: the share rose
        self.assertFalse(test_coverage.falls((0, 0), (0, 4)))
        self.assertTrue(test_coverage.is_new_below((3, 4)))
        self.assertFalse(test_coverage.is_new_below((4, 5)))

    def test_what_is_covered(self):
        # by a case, by a test function that calls it, by another file's
        # tests; not by a mention elsewhere
        src = ("#test(1)[1]\nfun a(x: int) -> int {\n    return x\n}\n"
               "fun b<T>(x: T) -> T {\n    return x\n}\n"
               "fun c() -> int {\n    return a(d())\n}\n"
               "fun d() -> int {\n    return 1\n}\n"
               "#test\nfun b_gives_its_argument() {\n    assert(b(2) == 2)\n}\n")
        self.assertEqual(test_coverage.uncovered(src, set()), (["c", "d"], 4))
        self.assertEqual(test_coverage.uncovered(src, {"c"}), (["d"], 4))

    def test_the_message_names_the_module_and_the_new_function(self):
        import subprocess
        import tempfile
        tested = "#test(1)[1]\nfun a(x: int) -> int {\n    return x\n}\n"
        with tempfile.TemporaryDirectory() as tmp:
            def git(*args):
                subprocess.run(["git", "-C", tmp, "-c", "user.name=t", "-c", "user.email=t@example.org", *args],
                               check=True, capture_output=True)
            table = os.path.join(tmp, test_coverage.TABLE)
            os.makedirs(os.path.join(tmp, "selfhost"))
            os.makedirs(os.path.dirname(table))
            module = os.path.join(tmp, "selfhost", "m.my")
            with open(module, "w", encoding="utf-8") as fh:
                fh.write(tested + "fun old() -> int {\n    return 1\n}\n")
            test_coverage.write_table(table, test_coverage.table_rows(tmp))
            git("init", "-q")
            git("add", ".")
            git("commit", "-q", "-m", "t")
            self.assertEqual(test_coverage.fallen(tmp, test_coverage.read_table(table)), [])
            with open(module, "a", encoding="utf-8") as fh:
                fh.write("fun newest() -> int {\n    return 2\n}\n")
            self.assertEqual(test_coverage.fallen(tmp, test_coverage.read_table(table)), [
                "selfhost/m.my: 1 of 3 value-returning functions have a test, 1 of 2 had one; without one since: newest"])

    def test_one_answer(self):
        src = ("#test(1)[true]\n#test(2)[true]\nfun a(x: int) -> bool {\n    return x > 0\n}\n"
               "#test(1)[true]\n#test(0)[false]\nfun b(x: int) -> bool {\n    return x > 0\n}\n"
               "#test(1)[Some(1)]\n#test(2)[Some(2)]\nfun c(x: int) -> Option<int> {\n    return Some(x)\n}\n"
               "#test(\"\")[0]\nfun d(s: str) -> int {\n    return s.len()\n}\n"
               "#test(\"a\")[1]\nfun e(s: str) -> int {\n    return s.len()\n}\n")
        self.assertEqual(test_coverage.one_answer(src), [(3, "a", "true"), (13, "c", "Some"), (17, "d", "0")])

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
