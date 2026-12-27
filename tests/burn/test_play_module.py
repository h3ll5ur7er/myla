"""`scripts/play-module.py`, which holds the `play.wasm` that `test_wasm_page`
built on aarch64 and Windows to the one that ran every example on x86-64
Linux (MYLA-2058, D652)."""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))
_PATH = os.path.join(_REPO, "scripts", "play-module.py")
_SPEC = importlib.util.spec_from_file_location("play_module", _PATH)
script = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(script)


EXAMPLES = [f"e{n}.my" for n in range(66)]


def record(machine: str, **changed: object) -> dict:
    ran = EXAMPLES if machine == script.RUNS_ALL else EXAMPLES[:5]
    return {"machine": machine, "assembly": "a1", "module": "m1", "tools": ["clang 18", "LLD 18"],
            "ran": ran, "examples": EXAMPLES} | changed


class Compared(unittest.TestCase):
    def problems(self, *records: dict) -> list[str]:
        return script.compare(list(records))[0]

    def three(self, **windows: object) -> list[dict]:
        return [record("x86_64-linux"), record("aarch64-linux"), record("x86_64-windows", **windows)]

    def test_the_same_everywhere(self):
        self.assertEqual(self.problems(*self.three()), [])

    def test_another_assembly_is_a_problem(self):
        found = self.problems(*self.three(assembly="a2"))
        self.assertEqual(len(found), 1, found)
        self.assertIn("x86_64-windows: the compiler wrote other assembly", found[0])

    def test_another_module_is_one_where_the_tools_are_the_same(self):
        found = self.problems(*self.three(module="m2"))
        self.assertEqual(len(found), 1, found)
        self.assertIn("x86_64-windows: the same assembly and tools made another module", found[0])
        # (another clang may write the same instructions otherwise)
        self.assertEqual(self.problems(*self.three(module="m2", tools=["clang 20", "LLD 20"])), [])

    def test_a_missing_or_double_record_is_a_problem(self):
        self.assertIn("no record of aarch64-linux", self.problems(record("x86_64-linux"), record("x86_64-windows"))[0])
        self.assertIn("2 records of aarch64-linux", self.problems(*self.three(), record("aarch64-linux"))[0])

    def test_linux_ran_every_example(self):
        records = self.three()
        records[0]["ran"] = EXAMPLES[:-2]
        self.assertIn("x86_64-linux ran 64 of 66 examples, without e64.my, e65.my", self.problems(*records)[0])
        for r in records:
            r["ran"] = r["examples"] = []
        self.assertIn("x86_64-linux ran 0 of 0 examples", self.problems(*records)[0])

    def test_linux_ran_them_in_two_suites(self):
        def halves(first: dict, second: dict) -> list[str]:
            return self.problems(record("x86_64-linux", ran=EXAMPLES[::2], **first),
                                 record("x86_64-linux", ran=EXAMPLES[1::2], **second), *self.three()[1:])
        self.assertEqual(halves({}, {}), [])
        # one suite's record alone, or an example in both
        self.assertIn("ran 33 of 66 examples, without e1.my",
                      self.problems(record("x86_64-linux", ran=EXAMPLES[::2]), *self.three()[1:])[0])
        self.assertIn("ran 132 of 66 examples", self.problems(record("x86_64-linux"), *self.three())[0])
        for other in ({"module": "m2"}, {"assembly": "a2"}, {"examples": EXAMPLES[1::2]}):
            with self.subTest(other):
                self.assertIn("the suites of x86_64-linux ran other modules", halves({}, other)[0])

    def test_the_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            wasm = os.path.join(tmp, "play.wasm")
            for path in (wasm, wasm + ".s"):
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(path[-2:])
            # (each in a directory of its own, as CI's artifacts are unpacked)
            for machine in script.MACHINES:
                script.write(os.path.join(tmp, "records", machine), machine, wasm, ["a.my"], ["a.my", "b.my"])
            # (Linux's second suite, whose shard may be the same)
            script.write(os.path.join(tmp, "records", script.RUNS_ALL), script.RUNS_ALL, wasm, ["b.my"], ["a.my", "b.my"], "b")
            run = [sys.executable, _PATH, os.path.join(tmp, "records")]
            p = subprocess.run(run, capture_output=True, text=True)
            self.assertEqual((p.returncode, p.stderr), (0, ""), p.stdout)
            self.assertIn("one module", p.stdout)
            with open(wasm + ".s", "a", encoding="utf-8") as fh:
                fh.write("more")
            script.write(os.path.join(tmp, "records", "aarch64-linux"), "aarch64-linux", wasm, ["a.my"], ["a.my", "b.my"])
            p = subprocess.run(run, capture_output=True, text=True)
            self.assertEqual(p.returncode, 1, p.stdout)
            self.assertIn("aarch64-linux: the compiler wrote other assembly", p.stdout)


if __name__ == "__main__":
    unittest.main()
