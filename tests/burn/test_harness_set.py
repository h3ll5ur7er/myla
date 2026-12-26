"""`myla test a.my b.my … [--native]` (MYLA-2057): several files' cases in one
run, a block of the report per file. Natively one program holds all their
harnesses (selfhost/harness_set.my), so that what they import is compiled
once; each file's block, what its cases write on stderr and how it fails are
those of a run of that file alone, whatever the files declare: the same
names, clashing impls, an error."""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import unittest

from ._native import CAN_BUILD_NATIVE, HOST_TARGET, SKIP_REASON, linux_only
from ._tools import STDLIB_ROOT, selfhost_tool
from .test_std_modules import OWN_PLATFORM
from .test_wasm import HAVE_WASM, WASM_SKIP

_REPO = os.path.dirname(STDLIB_ROOT)
_RUN_MJS = os.path.join(_REPO, "tools", "wasm", "run.mjs")

# Two files whose top-level names are the same and mean different things.
_ONE = """import std.io as io

const STEP: int = 1

struct P { x: int }

#derive(Eq)
enum Kind { A, B(int) }

impl P {
    #test(P { x: 1 })[2]
    fun next(self) -> int { return self.x + STEP }
}

#test(P { x: 1 })[P { x: 5 }]
fun same(p: P) -> P { return p }

#test(1)[Kind.B(1)]
#test(2)[Kind.A]
fun kind(n: int) -> Kind { return helper(n) }

fun helper(n: int) -> Kind {
    io.eprintln(f"one's helper {n}")
    print("shown when it fails")
    return Kind.B(n)
}

fun main() { print("one") }
"""
_TWO = """import std.test as t

const STEP: int = 10

struct P { x: str, y: int }

enum Kind { C }

impl P {
    #test(P { x: "a", y: 1 })[11]
    fun next(self) -> int { return self.y + STEP }
}

#test(P { x: "a", y: 1 })[P { x: "a", y: 1 }]
fun same(p: P) -> P { return p }

#test("no")[panic("no")]
#test("yes")[panic("no")]
fun helper(why: str) { panic(why) }

#test
fun a_directory() { t.expect(t.temp_dir().len() > 0) }

#main
fun start() { print("two") }
"""
_ASYNC = """import std.task as task

struct P { z: bool }

#test(3)[6]
#test(4)[9]
async fun same(n: int) -> int {
    await task.sleep(1)
    return n * 2
}

#test
async fun next() -> Result<(), str> { return Err("not today") }
"""
_CLASH = "impl [int] {\n    #test([1, 2])[%d]\n    fun total(self) -> int { return %d }\n}\n"


class _Files(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name

    def write(self, **files: str) -> None:
        for name, text in files.items():
            self.file(name + ".my", text)

    def file(self, path: str, text: str) -> None:
        full = os.path.join(self.dir, *path.split("/"))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)

    def myla(self, *args: str, env: dict[str, str] | None = None) -> tuple[str, str, int]:
        p = subprocess.run([selfhost_tool("main"), "test", *args, "--stdlib", STDLIB_ROOT], capture_output=True,
                           encoding="utf-8", cwd=self.dir, timeout=600, env=dict(os.environ, **(env or {})))
        return p.stdout, p.stderr, p.returncode

    def as_one_by_one(self, files: list[str], *flags: str, env: dict[str, str] | None = None) -> tuple[str, str, int]:
        """The run of `files` together, held to a run of each."""
        out, err, code = self.myla(*files, *flags, env=env)
        blocks, errs, codes, passed, total, with_cases, broken = "", "", [], 0, 0, 0, 0
        for f in files:
            alone = self.myla(f, *flags, env=env)
            errs += alone[1]
            codes.append(alone[2])
            if alone[0] == "":
                broken += 1
            elif alone[0] != "no #test cases found.\n":
                report, _, last = alone[0].rstrip("\n").rpartition("\n\n")
                p, _, n = last.removesuffix(" passed.").partition("/")
                blocks += f"== {f}\n{report}\n"
                passed, total, with_cases = passed + int(p), total + int(n), with_cases + 1
        plural = "" if with_cases == 1 else "s"
        self.assertEqual(out, f"{blocks}\n{passed}/{total} passed in {with_cases} file{plural}.\n")
        if broken:
            errs += f"myla: {broken} file{'' if broken == 1 else 's'} not compiled\n"
        self.assertEqual(err, errs)
        self.assertEqual(code, max(codes))
        return out, err, code


class Interpreted(_Files):
    def test_several_files(self) -> None:
        self.write(one=_ONE, two=_TWO, waits=_ASYNC, bare="fun main() {}\n")
        out, _, code = self.as_one_by_one(["one.my", "two.my", "bare.my", "waits.my"])
        self.assertEqual(code, 1)
        self.assertIn("== waits.my\nPASS  same #1\nFAIL  same #2: expected 9, got 8\n", out)

    def test_list_and_only(self) -> None:
        self.write(one=_ONE, two=_TWO)
        out, err, code = self.myla("one.my", "two.my", "--list")
        self.assertEqual((err, code), ("", 0))
        self.assertIn("== one.my\nP.next #1\n", out)
        self.assertIn("== two.my\nP.next #1\n", out)
        self.assertNotIn("passed", out)
        self.assertEqual(self.myla("one.my", "two.my", "--only", "nowhere"), ("no #test cases match 'nowhere'.\n", "", 1))

    def test_no_cases(self) -> None:
        self.write(one="fun main() {}\n", two="fun main() {}\n")
        self.assertEqual(self.myla("one.my", "two.my"), ("no #test cases found.\n", "", 0))

    def test_a_second_file_is_for_test_only(self) -> None:
        self.write(one=_ONE, two=_TWO)
        p = subprocess.run([selfhost_tool("main"), "check", "one.my", "two.my"], capture_output=True, text=True, cwd=self.dir)
        self.assertEqual(p.returncode, 2)
        self.assertIn("unknown option 'two.my'", p.stderr)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class Native(_Files):
    def test_the_same_names_in_every_file(self) -> None:
        self.write(one=_ONE, two=_TWO, waits=_ASYNC, bare="fun main() {}\n")
        out, err, code = self.as_one_by_one(["one.my", "waits.my", "two.my", "bare.my"], "--native")
        self.assertEqual(code, 1)
        self.assertIn("FAIL  same #1: expected P { x: 5 }, got P { x: 1 }\n", out)
        self.assertIn("FAIL  same #2: expected 9, got 8\n", out)
        self.assertEqual(err, "one's helper 1\none's helper 2\n")

    def test_a_file_with_an_error_fails_alone(self) -> None:
        self.write(one=_ONE, bad="#test(1)[1]\nfun f(x: int) -> int { return \"x\" }\n",
                   two=_TWO, unread="import .nowhere\n#test()[1]\nfun f() -> int { return 1 }\n")
        out, err, code = self.as_one_by_one(["bad.my", "one.my", "unread.my", "two.my", "missing.my"], "--native")
        self.assertIn("  --> bad.my:2:", err)
        self.assertIn("myla: 3 files not compiled\n", err)
        self.assertEqual(code, 1)

    def test_files_that_cannot_be_one_program(self) -> None:
        # a method is the list type's in the whole program: together `total`
        # is a duplicate, alone each file has its own
        self.write(a=_CLASH % (1, 1), b=_CLASH % (2, 2), c=_CLASH % (4, 3), one=_ONE, two=_TWO)
        out, err, _ = self.as_one_by_one(["a.my", "one.my", "b.my", "two.my", "c.my"], "--native")
        self.assertIn("== b.my\nPASS  [int32].total #1\n", out)
        self.assertNotIn("duplicate", err)

    def test_files_that_import_each_other(self) -> None:
        self.file("shapes.my", "pub struct S { n: int }\n\n#test(2)[S { n: 2 }]\npub fun of(n: int) -> S { return S { n: n } }\n")
        self.file("in/deep.my", "from ..shapes import S, of\nimport .beside\n\n#test(3)[S { n: 4 }]\nfun f(n: int) -> S { return of(beside.up(n)) }\n")
        self.file("in/beside.my", "#test(1)[2]\npub fun up(n: int) -> int { return n + 1 }\n")
        # (a name no import can write)
        self.file("odd-name.my", "#test(1)[1]\nfun f(n: int) -> int { return n }\n")
        files = ["shapes.my", "in/deep.my", "in/beside.my", "odd-name.my"]
        self.as_one_by_one(files, "--native")
        out, _, _ = self.as_one_by_one(files, "--native", "--root", ".")
        self.assertIn("4/4 passed in 4 files.", out)

    def test_a_warning_is_told_once(self) -> None:
        self.write(one="#test()[true]\nfun f() -> bool { return __clock_ns() > 0 }\n", two=_CLASH % (1, 1))
        _, err, _ = self.as_one_by_one(["one.my", "two.my"], "--native")
        self.assertEqual(err.count("warning[primitive]"), 1)

    def test_only(self) -> None:
        self.write(one=_ONE, two=_TWO)
        out, _, code = self.myla("one.my", "two.my", "--native", "--only", "a_dir")
        self.assertEqual((out, code), ("== two.my\nPASS  a_directory\n\n1/1 passed in 1 file.\n", 0))

    def test_a_file_named_twice(self) -> None:
        self.write(two=_CLASH % (1, 1))
        self.as_one_by_one(["two.my", "two.my"], "--native")

    def test_the_librarys_modules(self) -> None:
        # in std's own package, internal modules too, std.test, which every
        # harness imports, and this machine's platform module (another's
        # doesn't build here: Linux's failed on Windows itself)
        std = [os.path.join(STDLIB_ROOT, "std", *n.split("/")) + ".my"
               for n in ("list", "window/keys", "window/x11", "test", "process", "data/json", OWN_PLATFORM[HOST_TARGET])]
        ui = [os.path.join(STDLIB_ROOT, "ui", n + ".my") for n in ("layout", "theme")]
        out, _, code = self.as_one_by_one(std + ui, "--native")
        self.assertEqual(code, 0, out)

    @linux_only("a shell script in the linker's place")
    def test_one_program_is_built(self) -> None:
        self.write(one=_ONE, two=_TWO, waits=_ASYNC, a=_CLASH % (1, 1))
        bin_dir = os.path.join(self.dir, "bin")
        os.makedirs(bin_dir)
        log = os.path.join(self.dir, "links")
        shim = os.path.join(bin_dir, "ld")
        with open(shim, "w") as fh:
            fh.write(f"#!/bin/sh\necho link >> {log}\nexec {shutil.which('ld')} \"$@\"\n")
        os.chmod(shim, 0o755)
        env = {"PATH": bin_dir + os.pathsep + os.environ["PATH"]}
        self.myla("one.my", "two.my", "waits.my", "a.my", "--native", env=env)
        # (one for the files with async cases, whose `#main` is async)
        with open(log) as fh:
            self.assertEqual(len(fh.readlines()), 2)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class OtherTargets(_Files):
    @unittest.skipUnless(HAVE_WASM, WASM_SKIP)
    def test_wasm32_which_starts_no_process(self) -> None:
        self.write(one=_ONE, two=_TWO, waits=_ASYNC)
        out, _, _ = self.as_one_by_one(["one.my", "two.my", "waits.my"], "--target", "wasm32-wasi",
                                       env={"MYLA_EMULATOR": f"node {_RUN_MJS}"})
        self.assertIn("PASS  helper #1\nFAIL  helper #2: ", out)

    @unittest.skipUnless(HOST_TARGET == "x86_64-linux" and all(map(shutil.which, ("clang", "ld.lld", "qemu-aarch64"))),
                         "needs clang, lld and qemu-aarch64")
    def test_aarch64_under_qemu(self) -> None:
        self.write(one=_ONE, two=_TWO)
        self.as_one_by_one(["one.my", "two.my"], "--target", "aarch64-linux")


if __name__ == "__main__":
    unittest.main()
