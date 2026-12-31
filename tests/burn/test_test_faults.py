"""`scripts/test_faults.py` itself (MYLA-2556): that it names a fault nobody
notices and only such, finds the kinds of fault it says it does and none in
the tests, draws the same sample for the same seed, and leaves the checkout
alone."""

import argparse
import os
import subprocess
import sys
import tempfile
import unittest

_REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(_REPO, "scripts"))

import test_faults  # noqa: E402
from ._native import ON_WINDOWS  # noqa: E402
from ._tools import selfhost_tool  # noqa: E402

# `clamp`'s cases never reach its upper bound or a bound itself; `half`'s
# are the pro-forma kind: it could always give None
MODULE = '''from std.io import println

const LIMIT: int = 10

#test(1, 2)[3]
#test(5, 0)[5]
fun add(a: int, b: int) -> int {
    return a + b
}

#test(5)[5]
#test(-3)[0]
fun clamp(n: int) -> int {
    if n < 0 { return 0 }
    if n > LIMIT { return LIMIT }
    return n
}

#test(3)[None]
fun half(n: int) -> Option<int> {
    if n % 2 == 1 { return None }
    return Some(n / 2)
}

// a fixture and a case's own function
fun given() -> [int] { return [1, 2] }

#test()[3]
fun total() -> int {
    var sum = 0
    for x in given() { sum += x }
    return sum
}

#test
fun adding() {
    assert(add(1, 1) == 2)
}

pub fun main() {
    println(f"{add(clamp(7), 1)} {half(4).unwrap_or(0) + 1:>3}")
}
'''


@unittest.skipIf(ON_WINDOWS, "the script ends a run by its process group")
class TestFaults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lex = selfhost_tool("lex_main")

    def _all(self, source: str):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "m.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            dump = subprocess.run([self.lex, path], check=True, capture_output=True, text=True).stdout
        return test_faults.all_faults(source, dump)

    def test_the_kinds_of_fault(self):
        source = ('pub fun f(xs: [int], s: str) -> bool {\n    var n = 0x1f\n    n += xs[0] << 2\n    xs.push(-1)\n'
                  '    while !xs.is_empty() || n >= 3 {\n        break\n    }\n    if n == 1 { panic("n < 1 && 2") }\n'
                  '    return s == f"é{n + 1:>4}" // a < b\n}\n')
        faults, _, _ = self._all(source)
        said = {(x.kind, x.says(source)) for x in faults}
        self.assertEqual(said, {
            ("constant", "0x1f -> 0x0f"), ("statement", "n += xs[0] << 2 left out"), ("operator", "+ -> -"),
            ("constant", "0 -> 1"), ("operator", "<< -> >>"), ("constant", "2 -> 3"), ("statement", "xs.push(-1) left out"),
            ("constant", "1 -> 2"), ("operator", "! left out"), ("operator", "|| -> &&"), ("compare", ">= -> >"),
            ("constant", "3 -> 4"), ("statement", "break left out"), ("branch", "n == 1 -> false && (n == 1)"),
            ("compare", "== -> !="), ("statement", 'panic("n < 1 && 2") left out'),
            ("return", 's == f"é{n + 1:>4}" -> !(s == f"é{n + 1:>4}")')})
        # each put in its place and nowhere else
        for x in faults:
            self.assertEqual(x.applied(source)[:x.start], source[:x.start])
            self.assertTrue(x.applied(source).endswith(source[x.end:]))
        shift = next(x for x in faults if x.text == ">>")
        self.assertIn("n += xs[0] >> 2\n", shift.applied(source))

    def test_no_fault_in_the_tests(self):
        faults, functions, tests = self._all(MODULE)
        self.assertEqual(tests, {"given", "total", "adding"})
        self.assertEqual({x.function for x in faults}, {"const LIMIT", "add", "clamp", "half", "main"})
        self.assertEqual({f.name: f.cases for f in functions if f.cases}, {"add": 2, "clamp": 2, "half": 1, "total": 1})

    def test_methods_carry_their_types_name(self):
        faults, _, _ = self._all('struct P { n: int }\nimpl P {\n    priv fun up(self) -> int { return self.n + 1 }\n}\n'
                                 'impl Eq for P {\n    fun eq(self, o: P) -> bool { return self.n == o.n }\n}\n'
                                 'impl<T> [T] {\n    fun second(self) -> int { return 2 }\n}\n')
        self.assertEqual({x.function for x in faults}, {"P.up", "P.eq", "[T].second"})

    def test_the_sample_is_the_seeds(self):
        faults, _, _ = self._all(MODULE)
        first = test_faults.sample(faults, 5, 7)
        self.assertEqual(first, test_faults.sample(list(faults), 5, 7))
        # one of each function before a second of any
        self.assertEqual(len({x.function for x in first}), 5)
        self.assertNotEqual(first, test_faults.sample(faults, 5, 8))
        self.assertEqual(test_faults.sample(faults, 0, 7), faults)

    def test_what_nobody_notices(self):
        # a module of the repository for the length of the test: a name no
        # suite looks for, in a folder none reads
        with tempfile.TemporaryDirectory(dir=os.path.join(_REPO, "build")) as tmp:
            path = os.path.join(tmp, "m.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(MODULE)
            args = argparse.Namespace(myla=selfhost_tool("main"), only="", at=None, faults=0, seed=1, list=False, tests=[], suite=[],
                                      command="", native=False, jobs=2, budget=600, verbose=False)
            r = test_faults.measure(args, os.path.relpath(path, _REPO))
            with open(path, encoding="utf-8") as fh:
                self.assertEqual(fh.read(), MODULE)
        self.assertFalse(r["out of time"])
        left = {(x["function"], x["fault"]) for x in r["ran"] if not x["noticed by"] and x["function"] != "main"}
        self.assertEqual(left, {
            ("const LIMIT", "10 -> 11"),
            ("clamp", "< -> <="),       # equivalent: 0 either way
            ("clamp", "> -> >="),       # equivalent too
            ("clamp", "0 -> 1"),        # clamp(1) would say
            ("clamp", "n > LIMIT -> false && (n > LIMIT)"), ("clamp", "LIMIT -> 0"),
            ("half", "% -> /"), ("half", "2 -> 3"), ("half", "/ -> *"), ("half", "Some(n / 2) -> None")})
        self.assertTrue(any(x["fault"] == "+ -> -" and x["function"] == "add" and x["noticed by"] for x in r["ran"]))

    def test_a_library_modules_other_tests(self):
        self.assertIn("tests/ui/menu_test.my", test_faults.tests_beside("lib/ui/menu.my"))
        self.assertEqual(test_faults.tests_beside("lib/std/regex/syntax.my"), ["lib/std/regex/cases.my"])
        self.assertIn("tests/nn/layers_test.my", test_faults.tests_beside("lib/nn/layers.my"))
        self.assertEqual(test_faults.tests_beside("selfhost/ranges.my"), [])

    def test_what_a_test_writes_stays_in_the_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = test_faults.scratch("lib/ui/menu.my", os.path.join(tmp, "c"))
            self.assertFalse(os.path.islink(path))
            self.assertTrue(os.path.islink(os.path.join(tmp, "c", "lib", "ui", "view.my")))
            for folder in ("tests/ui/pictures", "lib/std", "build", "examples"):
                here = os.path.realpath(os.path.join(tmp, "c", folder))
                self.assertTrue(here.startswith(os.path.realpath(tmp)), folder)

    def test_a_run_ends_at_its_limit(self):
        r = test_faults.run(["sleep", "60"], _REPO, 0.3)
        self.assertEqual(r.outcome, "late")
        self.assertLess(r.seconds, 30)

    def test_a_killed_run_says_nothing(self):
        # by the system, for want of memory: itself, what a shell ran, the
        # harness that `myla test --native` ran
        self.assertEqual(test_faults.run([sys.executable, "-c", "import os; os.kill(os.getpid(), 9)"], _REPO, 60).outcome, "killed")
        self.assertEqual(test_faults.run("sh -c 'kill -9 $$'", _REPO, 60).outcome, "killed")
        said = [sys.executable, "-c", "print('FAIL  f #1: the harness ended with status -9'); exit(1)"]
        self.assertEqual(test_faults.run(said, _REPO, 60).outcome, "killed")
        self.assertEqual(test_faults.run([sys.executable, "-c", "print('FAIL  f #1: expected -9, got 9'); exit(1)"], _REPO, 60).outcome, "failed")

    def test_a_killed_run_counts_neither_way(self):
        with tempfile.TemporaryDirectory(dir=os.path.join(_REPO, "build")) as tmp:
            path = os.path.join(tmp, "m.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("#test(1)[2]\npub fun f(n: int) -> int { return n + 1 }\n")
            # the tests themselves notice nothing here: `myla` stands in for
            # the module as it is, and is killed with a fault in it
            fake = os.path.join(tmp, "myla")
            with open(fake, "w", encoding="utf-8") as fh:
                fh.write(f"#!/bin/sh\nif [ \"$1\" = check ]; then exit 0; fi\ncmp -s \"$2\" {path} || kill -9 $$\n")
            os.chmod(fake, 0o755)
            lexed, test_faults.lexed = test_faults.lexed, lambda p, m: subprocess.run([self.lex, p], check=True, capture_output=True, text=True).stdout
            try:
                args = argparse.Namespace(myla=fake, only="", at=None, faults=0, seed=1, list=False, tests=[], suite=[],
                                          command="", native=False, jobs=2, budget=600, verbose=False)
                r = test_faults.measure(args, os.path.relpath(path, _REPO))
            finally:
                test_faults.lexed = lexed
        self.assertEqual(r["ran"], [])
        self.assertEqual({x["fault"] for x in r["killed"]}, {"n + 1 -> 0", "+ -> -", "1 -> 2"})
        self.assertIn("0 of 0 faults noticed; 0 more didn't compile; 3 possible, seed 1; 3 not known: killed", test_faults.report(r, False))


if __name__ == "__main__":
    unittest.main()
