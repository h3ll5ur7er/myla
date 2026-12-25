"""`scripts/run-examples.py`, the examples of CI's bootstrap jobs (MYLA-2059):
an example that prints the same built and interpreted passes; one that
doesn't build or whose output differs is named, and the run fails."""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest

from ._native import CAN_BUILD_NATIVE, SKIP_REASON
from ._tools import selfhost_tool

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class RunExamples(unittest.TestCase):
    def run_on(self, *examples: str) -> tuple[int, str]:
        p = subprocess.run([sys.executable, os.path.join(_REPO, "scripts", "run-examples.py"), selfhost_tool("main"), *examples],
                           capture_output=True, text=True, encoding="utf-8", timeout=600)
        return p.returncode, p.stdout + p.stderr

    def file(self, name: str, body: str) -> str:
        path = os.path.join(self.tmp.name, name)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(body)
        return path

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_the_same_both_ways(self):
        code, out = self.run_on("examples/hello.my", "examples/floats.my")
        self.assertEqual(code, 0, out)
        self.assertIn("2 of 2 examples give what the interpreter gives", out)

    def test_an_example_that_does_not_build(self):
        code, out = self.run_on("examples/hello.my", self.file("bad.my", "fun main() {\n    let x: int = \"a\"\n}\n"))
        self.assertEqual(code, 1, out)
        self.assertRegex(out, r"build failed: .*bad\.my")
        self.assertIn("type error", out)
        self.assertIn("1 of 2 examples", out)

    def test_an_example_that_differs(self):
        # its own path: the file interpreted, the program built
        path = self.file("own_name.my", "from std.process import args\n\nfun main() {\n    print(\"one\")\n    print(args()[0])\n}\n")
        code, out = self.run_on(path)
        self.assertEqual(code, 1, out)
        self.assertRegex(out, r"differs: .*own_name\.my")
        self.assertIn(" one", out)
        self.assertRegex(out, r"-.*own_name\.my")


if __name__ == "__main__":
    unittest.main()
