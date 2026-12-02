"""A `#test` case on a method of an imported type runs (MYLA-1165).

The runners took a function whose name the loader had qualified with a
module id for another module's and skipped its cases. A method is named
after its type, so one in the entry file's `impl` of an imported type
(`impl S` after `from .a import S` is `a$S.next`) was skipped too, by
`myla test` and by `myla test --native`, and its wrong case passed for
nothing. The loader keeps the `#test` cases of the entry file only
(MYLA-360), so every case the runners see is the entry's: they now run
them all and name a method by its type as the file writes it (`S.next`).
"""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import unittest

from ._native import CAN_BUILD_NATIVE, SKIP_REASON
from ._tools import STDLIB_ROOT, selfhost_tool

# the type's own module, with a case of its own that runs only when it is
# the file tested
_A = """\
pub struct S { n: int }

impl S {
    #test(S { n: 5 })[5]
    fun own(self) -> int {
        return self.n
    }
}
"""

_GEO = """\
pub struct Point { x: int, y: int }

pub enum Dir {
    Up,
    Down,
}
"""

_B = """\
from .a import S
from .util.geo import Point, Dir

impl S {
    #test(S { n: 1 })[3] // wrong
    #test(S { n: 2 })[3]
    fun next(self) -> int {
        return self.n + 1
    }
}

impl Point {
    #test(Point { x: 1, y: 2 })[3]
    fun sum(self) -> int {
        return self.x + self.y
    }

    #test(Point { x: 1, y: 2 }, 3)[4]
    fun moved(var self, dx: int) -> int {
        self.x += dx
        return self.x
    }
}

impl Format for Dir {
    #test(Dir.Down, "")["down"]
    fun format(self, spec: str) -> str {
        return match self {
            Up => "up"
            Down => "down"
        }
    }
}

#test(1)[1]
fun id(x: int) -> int {
    return x
}
"""

_REPORT_HEAD = "FAIL  S.next #1 (wrong): expected 3, got 2\n"
_REPORT_TAIL = (
    "PASS  S.next #2\n"
    "PASS  Point.sum #1\n"
    "PASS  Point.moved #1\n"
    "PASS  Dir.format #1\n"
    "PASS  id #1\n"
    "\n5/6 passed.\n"
)


def _test(path: str, *flags: str) -> subprocess.CompletedProcess:
    return subprocess.run([selfhost_tool("main"), "test", path, *flags, "--stdlib", STDLIB_ROOT],
                          capture_output=True, text=True, timeout=600)


class TestImportedTypeCases(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        for rel, text in (("a.my", _A), ("util/geo.my", _GEO), ("b.my", _B)):
            path = os.path.join(self.tmp, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
        self.b = os.path.join(self.tmp, "b.my")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def check(self, *flags: str):
        proc = _test(self.b, *flags)
        self.assertEqual(proc.stderr, "")
        self.assertEqual(proc.stdout, _REPORT_HEAD + _REPORT_TAIL)
        self.assertEqual(proc.returncode, 1)
        # by the method's name as the file writes it
        proc = _test(self.b, "--only", "Point.", *flags)
        self.assertEqual(proc.stdout, "PASS  Point.sum #1\nPASS  Point.moved #1\n\n2/2 passed.\n", proc.stderr)
        proc = _test(self.b, "--list", *flags)
        self.assertEqual(proc.stdout, "S.next #1 (wrong)\nS.next #2\nPoint.sum #1\nPoint.moved #1\nDir.format #1\nid #1\n",
                         proc.stderr)
        # the type's own module still runs its own case, and only it
        proc = _test(os.path.join(self.tmp, "a.my"), *flags)
        self.assertEqual(proc.stdout, "PASS  S.own #1\n\n1/1 passed.\n", proc.stderr)

    def test_interpreted(self):
        self.check()

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_native(self):
        self.check("--native")


if __name__ == "__main__":
    unittest.main()
