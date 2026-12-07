"""Burn test: a warning for a line that is only `- x` after a line that could
go on (MYLA-994, D315). A line that starts with `-` is a statement of its
own, so `let x = 1⏎    - 2` silently leaves `x == 1` where `+ 2` would have
continued the line: the checker warns of an expression statement that is a
unary `-`, on the line after one that ends in a value, indented deeper
than it. A `-` at the end of the line before, a line at the same depth and
a `+` that continues get none. The program still runs, the same on both
runners."""
import os
import subprocess
import tempfile
import unittest

from tests.burn._native import CAN_BUILD_NATIVE, EXE, SKIP_REASON
from tests.burn._tools import STDLIB_ROOT, selfhost_tool

WARNING = ("warning: a line that starts with '-' is a statement of its own: the line before doesn't go on, "
           "and this value is dropped (D315)")
HELP = "help: to subtract it, put the '-' at the end of the line before"

LET = """fun main() {
    let x = 1
        - 2
    print(x)
}
"""

RETURN = """fun f(a: int, b: int) -> int {
    return a
        - b
}

fun main() {
    print(f(5, 2))
}
"""

ASSIGN = """fun main() {
    var y = 10
    y = y
        - 3
    print(y)
}
"""

QUIET = """fun f() -> int {
    return 4
}

fun main() {
    let a = 1 -
        2
    let b = 1
        + 2
    print(a + b)
    - f()
    if a > 0 {
        - f()
    }
    print(b)
}
"""


class LoneMinus(unittest.TestCase):
    def check(self, source: str) -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "main.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            return subprocess.run([selfhost_tool("main"), "check", "main.my", "--stdlib", STDLIB_ROOT],
                                  capture_output=True, text=True, cwd=tmp)

    def test_it_warns(self):
        for name, src, at in (("let", LET, "main.my:3:9"), ("return", RETURN, "main.my:3:9"),
                              ("assign", ASSIGN, "main.my:4:9")):
            with self.subTest(case=name):
                proc = self.check(src)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertIn(WARNING + "\n  --> " + at + "\n", proc.stderr)
                self.assertIn(HELP, proc.stderr)
                self.assertEqual(proc.stderr.count("warning"), 1, proc.stderr)

    def test_none_where_the_line_goes_on_or_stands_alone(self):
        proc = self.check(QUIET)
        self.assertEqual((proc.stderr, proc.returncode), ("", 0))

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_the_program_still_runs_alike(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "main.my"), "w", encoding="utf-8") as fh:
                fh.write(LET)
            run = subprocess.run([selfhost_tool("main"), "interp", "main.my", "--stdlib", STDLIB_ROOT],
                                 capture_output=True, text=True, cwd=tmp)
            self.assertEqual((run.stdout, run.returncode), ("1\n", 0))
            self.assertIn(WARNING, run.stderr)
            exe = os.path.join(tmp, "prog" + EXE)
            built = subprocess.run([selfhost_tool("main"), "build", "main.my", "-o", exe, "--stdlib", STDLIB_ROOT],
                                   capture_output=True, text=True, cwd=tmp)
            self.assertEqual(built.returncode, 0, built.stderr)
            self.assertIn(WARNING, built.stderr)
            ran = subprocess.run([exe], capture_output=True, text=True)
            self.assertEqual((ran.stdout, ran.returncode), ("1\n", 0))


if __name__ == "__main__":
    unittest.main()
