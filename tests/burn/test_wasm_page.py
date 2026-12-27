"""The page API of the playground and the course, tools/wasm/myla.mjs over
selfhost/play_main.my built for wasm32: what it checks, runs and tests under
Node is what the native CLI says (MYLA-158). A suite of its own beside
test_wasm, whose longest part it was: it interprets every example in a wasm
module (MYLA-2053).

Every example on x86-64 Linux only (D652, MYLA-2058). On aarch64 and Windows
the module is built too, everything else here runs in it, and of the examples
`FEW`; that it is the module Linux ran the rest in is `scripts/play-module.py`'s
to say, from the record each machine writes where MYLA_PLAY_RECORD names a
directory (CI's job `play-module`). `MYLA_EVERY_EXAMPLE=1` runs them all
anywhere.

The examples are two suites there, which `scripts/test-target.py` runs side by
side (MYLA-2412): `test_wasm_page` and `test_wasm_page_b`, every other example
each (`Part` in this module, which they share). Each writes its own record.
Both are every example:

    python3 scripts/test-target.py host test_wasm_page test_wasm_page_b

Skipped where node, clang (with its wasm32 target) or wasm-ld is missing.
"""
from __future__ import annotations

import glob
import importlib.util
import json
import os
import re
import subprocess
import tempfile
import unittest

from ._native import CAN_BUILD_NATIVE, HOST_TARGET, SKIP_REASON
from ._tools import selfhost_tool
from .test_wasm import HAVE_WASM, WASM_SKIP, build_wasm

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))
_SPEC = importlib.util.spec_from_file_location("play_module", os.path.join(_REPO, "scripts", "play-module.py"))
play_module = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(play_module)

EVERY_EXAMPLE = HOST_TARGET == play_module.RUNS_ALL or os.environ.get("MYLA_EVERY_EXAMPLE") == "1"
# What an engine may do its own way: floats, text, closures (indirect calls),
# tasks and their clock, the heap growing; and a program that paints.
FEW = ["closures.my", "concurrency.my", "draw_chart.my", "floats.my", "hello.my", "maps.my", "regressions.my", "unicode.my"]
# every single-file example (but those reading input or files)
EXAMPLES = [os.path.basename(path) for path in sorted(glob.glob(os.path.join(_REPO, "examples", "*.my")))]


def part_of(part: int, of: int) -> list[str]:
    """Every `of`th of the examples, from the `part`th (from 0): the longest,
    those with a window, follow one another by name, so each part has as many."""
    return EXAMPLES[part::of]


class Part:
    """What the two suites share: the page API (tools/wasm/myla.mjs over
    selfhost/play_main.my built for wasm, its files in memory) and the native
    CLI, and their part of the examples run in both."""

    PART, OF = 0, 2

    @classmethod
    def setUpClass(cls):
        cls.myla = selfhost_tool("main")
        cls.tmp = tempfile.TemporaryDirectory()
        cls.play = os.path.join(cls.tmp.name, "play.wasm")
        # (the library's path as `lib` from the repository: the positions its
        # panics name are in the module, which is compared between machines)
        build_wasm("selfhost/play_main.my", cls.play, "lib")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def page(self, requests: list[dict]) -> list[dict]:
        path = os.path.join(self.tmp.name, "requests.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(requests, fh)
        p = subprocess.run(["node", "--stack-size=7000", os.path.join(_REPO, "tests", "burn", "data", "wasm_page.mjs"), self.play, path],
                           capture_output=True, text=True, timeout=600)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout)

    def native(self, cmd: str, source: str, stdin: str = "", args: list[str] | None = None) -> tuple[str, str, int]:
        # the CLI on the same file, as `main.my` in a directory of its own
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "main.my"), "w", encoding="utf-8") as fh:
                fh.write(source)
            p = subprocess.run([self.myla, cmd, "main.my"] + (args or []), capture_output=True, text=True, cwd=tmp,
                               input=stdin, timeout=120)
            return p.stdout, p.stderr, p.returncode

    def runs_and_tests(self, names: list[str], suite: str = "") -> None:
        """The examples `names`, and their #test cases, against `myla interp`
        and `myla test`; then the machine's record, as `suite`'s."""
        cases = []
        for name in names:
            with open(os.path.join(_REPO, "examples", name), encoding="utf-8") as fh:
                cases.append((name, fh.read()))
        # (two processes of Node, each with a time limit of its own: one for
        # all the runs took past 600 s on CI's Windows machine beside the
        # other long suites, MYLA-2054)
        got = [res for op in ("run", "test") for res in self.page([{"op": op, "files": t} for _, t in cases])]
        right = []
        for i, (name, text) in enumerate(cases):
            with self.subTest(example=name):
                out, err, code = self.native("interp", text)
                self.assertEqual((got[i]["stdout"], got[i]["stderr"], got[i]["exitCode"]), (out, err, code))
                out, err, code = self.native("test", text)
                t = got[len(cases) + i]
                self.assertEqual((t["stdout"], t["stderr"], t["exitCode"]), (out, err, code))
                right.append(name)
        self.assertGreaterEqual(len(right), len(FEW))
        if os.environ.get("MYLA_PLAY_RECORD") and right == names:
            play_module.write(os.environ["MYLA_PLAY_RECORD"], HOST_TARGET, self.play, right, EXAMPLES, suite)


class Parts(unittest.TestCase):
    def test_the_suites_have_every_example_once(self):
        from tests.burn import test_wasm_page_b
        suites = [WasmPage, test_wasm_page_b.WasmPage]
        self.assertEqual([(s.PART, s.OF) for s in suites], [(k, len(suites)) for k in range(len(suites))])
        self.assertEqual(sorted(name for s in suites for name in part_of(s.PART, s.OF)), EXAMPLES)
        self.assertLessEqual(set(FEW), set(EXAMPLES))


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(HAVE_WASM, WASM_SKIP)
class WasmPage(Part, unittest.TestCase):
    PART = 0

    def test_run_gives_what_the_interpreter_gives(self):
        # on a machine that isn't x86-64 Linux, FEW
        self.runs_and_tests(part_of(self.PART, self.OF) if EVERY_EXAMPLE else FEW)

    def test_check_reports_the_error_corpus(self):
        # each file's errors: their kind, message and position, as `myla
        # check` reports them
        files = []
        for path in sorted(glob.glob(os.path.join(_REPO, "examples", "errors", "*.my"))):
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            if "//~ runtime error" in text or "import " in text:
                continue
            files.append((os.path.basename(path), text))
        got = self.page([{"op": "check", "files": text} for _, text in files])
        head = re.compile(r"^((?:lex|parse|module|type) error): (.*)\n  --> main\.my:(\d+):(\d+)$", re.M)
        for (name, text), res in zip(files, got):
            with self.subTest(file=name):
                out, err, code = self.native("check", text)
                want = [(k, m, int(l), int(c)) for k, m, l, c in head.findall(err)]
                errors = [d for d in res["diagnostics"] if d["severity"] == "error"]
                self.assertEqual([(d["kind"], d["message"], d["line"], d["col"]) for d in errors], want)
                self.assertEqual(res["ok"], code == 0)
        self.assertGreater(len(files), 150)

    def test_input_arguments_modules_and_files(self):
        echo = ("import std.io as io\nfrom std.process import args\nimport std.fs as fs\n\nfun main() {\n"
                "    var r = io.stdin()\n    match r.read_line() { Ok(Some(l)) => { print(\"got \" + l) }, _ => { print(\"none\") } }\n"
                "    for a in args() { print(a) }\n"
                "    match fs.write_to_file(\"out/note.txt\", \"written\") { Ok(()) => { print(\"written\") }, Err(e) => { print(\"no dir\") } }\n"
                "    match fs.make_dir(\"out\") { Ok(n) => {}, Err(e) => { print(\"mkdir failed\") } }\n"
                "    match fs.write_to_file(\"out/note.txt\", \"written\") { Ok(()) => { print(\"written\") }, Err(e) => { print(\"write failed\") } }\n"
                "    let xs = [1]\n    print(xs[3])\n}\n")
        geo = {"main.my": "import geo\n\nfun main() {\n    print(geo.twice(21))\n}\n",
               "geo.my": "pub fun twice(n: int) -> int {\n    return 2 * n\n}\n"}
        got = self.page([{"op": "run", "files": echo, "stdin": "hello\nmore\n", "args": ["a", "b c"], "read": ["out/note.txt"]},
                         {"op": "run", "files": geo}, {"op": "check", "files": geo}])
        self.assertEqual((got[0]["stdout"], got[0]["exitCode"]), ("got hello\nmain.my\na\nb c\nno dir\nwritten\n", 1))
        self.assertEqual(got[0]["stderr"], self.native("interp", echo, "hello\nmore\n", ["a", "b c"])[1])
        self.assertEqual(got[0]["read"], {"out/note.txt": "written"})
        self.assertEqual((got[1]["stdout"], got[1]["exitCode"]), ("42\n", 0))
        self.assertEqual(got[2], {"ok": True, "diagnostics": []})

    def test_warnings_and_ranges(self):
        # a warning comes with the errors' fields; an error's range
        warn = "fun main() {\n    print(__clock_ns() > 0)\n}\n"
        bad = "fun main() {\n    let x: int = \"a\"\n}\n"
        got = self.page([{"op": "check", "files": warn}, {"op": "check", "files": bad}])
        out, err, code = self.native("check", warn)
        self.assertEqual(got[0]["ok"], True)
        self.assertEqual([d["severity"] for d in got[0]["diagnostics"]], ["warning"] * err.count("warning[primitive]:"))
        self.assertEqual(err.count("warning[primitive]:"), 1)
        w = got[0]["diagnostics"][0]
        self.assertEqual((w["line"], w["col"]), (2, 11))
        self.assertIn("'__clock_ns' is a primitive", w["message"])
        self.assertEqual([n["label"] for n in w["notes"]], ["help"])
        d = got[1]["diagnostics"][0]
        self.assertEqual((d["severity"], d["kind"], d["line"], d["col"], d["endLine"]), ("error", "type error", 2, 5, 2))
        self.assertGreater(d["endCol"], d["col"])


if __name__ == "__main__":
    unittest.main()
