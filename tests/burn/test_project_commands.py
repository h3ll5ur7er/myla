"""Burn test: the project commands of the self-hosted `myla` (MYLA-94, D73).

`myla new`, `build`, `run`, `test`, `check` and `clean` run in project mode when
no `.my` file is given: they find `myla.toml` from the working directory
upwards and build `src/main.my` with the packages the project model
([[selfhost/project.my]], MYLA-93) works out, passed to the loader as
`--package` pairs (MYLA-92). The CLI runs in a checkout's layout, as in
test_selfhost_cli.py, so the standard library comes from the binary's location.
"""
from __future__ import annotations

import os
import pathlib
import shutil
import subprocess
import unittest

from ._native import CAN_BUILD_NATIVE, EXE, HOST_TARGET, SKIP_REASON
from .test_selfhost_cli import _Layout

GEO_MANIFEST = """\
[package]
name = "geo"
version = "1.2.0"
"""

GEO_LIB = """\
pub import .shapes as shapes

// The area of a w by h rectangle.
#test(2, 3)[6]
pub fun area(w: int, h: int) -> int {
    return w * h
}
"""

GEO_SHAPES = """\
pub struct Square { side: int }

#test(Square { side: 3 })[12]
pub fun perimeter(s: Square) -> int {
    return 4 * s.side
}
"""

APP_MANIFEST = """\
[package]
name = "app"
version = "0.1.0"

[dependencies]
geo = { path = "../geo" }
"""

APP_MAIN = """\
from std.process import args
import geo
from geo.shapes import Square, perimeter
import util.strings as strings

#test(1)[2]
fun twice(n: int) -> int {
    return 2 * n
}

fun main() {
    print(geo.area(2, twice(3)))
    print(perimeter(Square { side: 5 }))
    print(strings.shout("hi"))
    for a in args() {
        print(a)
    }
}
"""

APP_STRINGS = """\
#test("a")["a!"]
#test("b")["b?"]
pub fun shout(s: str) -> str {
    return s + "!"
}
"""


def _write(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestNewProject(_Layout):
    """`myla new` and the commands on the project it creates."""

    def run_in(self, cwd: str, *argv: str) -> subprocess.CompletedProcess:
        return subprocess.run([self.myla, *argv], cwd=cwd, capture_output=True, text=True)

    def test_new_build_run_test_check_clean(self):
        proc = self.myla_cmd("new", "hello")
        self.assertEqual((proc.stderr, proc.returncode), ("", 0))
        self.assertEqual(proc.stdout, "created package 'hello' in hello/\n")
        root = os.path.join(self.work, "hello")
        with open(os.path.join(root, "myla.toml"), encoding="utf-8") as fh:
            self.assertEqual(fh.read(), '[package]\nname = "hello"\nversion = "0.1.0"\n\n[dependencies]\n')
        with open(os.path.join(root, ".gitignore"), encoding="utf-8") as fh:
            self.assertEqual(fh.read(), "build/\n.myla/\n")
        self.assertTrue(os.path.isfile(os.path.join(root, "src", "main.my")))

        proc = self.run_in(root, "run")
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("Hello from hello!\n", "", 0))
        proc = self.run_in(root, "interp")
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("Hello from hello!\n", "", 0))
        proc = self.run_in(root, "test")
        self.assertEqual((proc.stderr, proc.returncode), ("", 0))
        self.assertEqual(proc.stdout, "== src/main.my\nPASS  greeting #1\n\n1/1 passed in 1 file.\n")
        proc = self.run_in(root, "check")
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("", "", 0))

        proc = self.run_in(root, "build")
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("", "", 0))
        binary = os.path.join(root, "build", "hello" + EXE)
        # (and `run`'s cache, MYLA-1180)
        self.assertEqual(sorted(os.listdir(os.path.join(root, "build"))), ["hello" + EXE, "run"])
        run = subprocess.run([binary], capture_output=True, text=True)
        self.assertEqual(run.stdout, "Hello from hello!\n")

        proc = self.run_in(root, "clean")
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("", "", 0))
        self.assertFalse(os.path.exists(os.path.join(root, "build")))
        proc = self.run_in(root, "clean")          # nothing to remove is fine
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_clean_needs_no_resolvable_dependencies(self):
        # `myla clean` reads only the manifest: an unlocked Git dependency
        # stops `check`, not cleaning (found in the October 2026 review)
        proc = self.myla_cmd("new", "cleanme")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        root = os.path.join(self.work, "cleanme")
        _write(os.path.join(root, "myla.toml"),
               '[package]\nname = "cleanme"\nversion = "0.1.0"\n\n[dependencies]\n'
               'greet = { git = "https://example.invalid/greet.git", tag = "v1" }\n')
        _write(os.path.join(root, "build", "hello" + EXE), "")
        _write(os.path.join(root, ".myla", "deps", "stale"), "")
        proc = self.run_in(root, "check")
        self.assertIn("dependency 'greet' is not locked", proc.stderr)
        proc = self.run_in(root, "clean")
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("", "", 0))
        self.assertFalse(os.path.exists(os.path.join(root, "build")))
        self.assertTrue(os.path.isdir(os.path.join(root, ".myla")))
        proc = self.run_in(root, "clean", "--deps")
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("", "", 0))
        self.assertFalse(os.path.exists(os.path.join(root, ".myla")))

    def test_new_lib(self):
        # MYLA-244: a library project, which another project uses as a path
        # dependency; it has no program
        proc = self.myla_cmd("new", "--lib", "shapes")
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("created library 'shapes' in shapes/\n", "", 0))
        lib = os.path.join(self.work, "shapes")
        self.assertFalse(os.path.exists(os.path.join(lib, "src", "main.my")))
        self.assertTrue(os.path.isfile(os.path.join(lib, "src", "shapes.my")))
        proc = self.run_in(lib, "check")
        self.assertEqual((proc.stderr, proc.returncode), ("", 0))
        proc = self.run_in(lib, "test")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("1/1 passed", proc.stdout + proc.stderr)
        proc = self.run_in(lib, "run")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("'shapes' has no program", proc.stderr)
        proc = self.myla_cmd("new", "useshapes")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        app = os.path.join(self.work, "useshapes")
        _write(os.path.join(app, "myla.toml"),
               '[package]\nname = "useshapes"\nversion = "0.1.0"\n\n[dependencies]\nshapes = { path = "../shapes" }\n')
        _write(os.path.join(app, "src", "main.my"), "import shapes\n\nfun main() {\n    print(shapes.greeting(\"app\"))\n}\n")
        proc = self.run_in(app, "run")
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("Hello from shapes, app!\n", "", 0))
        proc = self.run_in(app, "build")
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_new_errors(self):
        proc = self.myla_cmd("new", "1abc")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("'1abc' is not a valid package name", proc.stderr)
        proc = self.myla_cmd("new", "fun")
        self.assertIn("'fun' is a keyword", proc.stderr)
        os.makedirs(os.path.join(self.work, "taken"), exist_ok=True)
        proc = self.myla_cmd("new", "taken")
        self.assertEqual((proc.returncode, proc.stderr), (1, "myla: 'taken' exists already\n"))
        proc = self.myla_cmd("new")
        self.assertEqual(proc.returncode, 2)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestPathDependency(_Layout):
    """A project `app` with a path dependency `geo` and a nested module."""

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls.geo = os.path.join(cls.work, "geo")
        cls.app = os.path.join(cls.work, "app")
        _write(os.path.join(cls.geo, "myla.toml"), GEO_MANIFEST)
        _write(os.path.join(cls.geo, "src", "geo.my"), GEO_LIB)
        _write(os.path.join(cls.geo, "src", "shapes.my"), GEO_SHAPES)
        _write(os.path.join(cls.app, "myla.toml"), APP_MANIFEST)
        _write(os.path.join(cls.app, "src", "main.my"), APP_MAIN)
        _write(os.path.join(cls.app, "src", "util", "strings.my"), APP_STRINGS)

    def run_in(self, cwd: str, *argv: str) -> subprocess.CompletedProcess:
        return subprocess.run([self.myla, *argv], cwd=cwd, capture_output=True, text=True)

    def test_run_with_arguments(self):
        proc = self.run_in(self.app, "run", "x", "y z")
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode),
                         ("12\n20\nhi!\nsrc/main.my\nx\ny z\n", "", 0))

    def test_run_from_a_subdirectory(self):
        proc = self.run_in(os.path.join(self.app, "src", "util"), "run")
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode),
                         ("12\n20\nhi!\n../main.my\n", "", 0))

    def test_build_and_run_the_binary(self):
        # -g where the machine's target has it (x86-64 Linux's and Windows',
        # MYLA-757; Language/Targets)
        proc = self.run_in(self.app, "build", *(["-g"] if HOST_TARGET in ("x86_64-linux", "x86_64-windows") else []))
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("", "", 0))
        binary = os.path.join(self.app, "build", "app" + EXE)
        run = subprocess.run([binary, "q"], capture_output=True, text=True)
        self.assertEqual(run.stdout, "12\n20\nhi!\n" + binary + "\nq\n")

    def test_test_runs_each_files_own_cases(self):
        proc = self.run_in(self.app, "test")
        self.assertEqual(proc.returncode, 1, proc.stderr)
        self.assertEqual(proc.stdout,
                         "== src/main.my\nPASS  twice #1\n"
                         "== src/util/strings.my\nPASS  shout #1\nFAIL  shout #2: expected 'b?', got 'b!'\n"
                         "\n2/3 passed in 2 files.\n")
        proc = self.run_in(self.geo, "test")      # a library without a program
        self.assertEqual((proc.stderr, proc.returncode), ("", 0))
        self.assertEqual(proc.stdout,
                         "== src/geo.my\nPASS  area #1\n== src/shapes.my\nPASS  perimeter #1\n"
                         "\n2/2 passed in 2 files.\n")

    def test_check(self):
        proc = self.run_in(self.app, "check")
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("", "", 0))
        proc = self.run_in(self.geo, "check")
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("", "", 0))

    def test_a_library_has_no_program(self):
        proc = self.run_in(self.geo, "run")
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(proc.stderr, "myla: 'geo' has no program (src/main.my); `myla check` checks its library\n")
        proc = self.run_in(self.geo, "build")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("has no program", proc.stderr)

    def test_a_file_is_loaded_with_its_project(self):
        # MYLA-1325: every command that takes a file finds the packages and
        # `src/` as the project's commands do, from any directory
        nested = os.path.join("src", "util", "caller.my")
        _write(os.path.join(self.app, nested),
               # (one module by both of its names: with a whole path beside a
               # root from the working directory it was two)
               "import geo\nimport util.strings as strings\nfrom .strings import shout\n\n#test(2)[\"4!\"]\n"
               "fun area(n: int) -> str {\n    return if n > 0 { shout(f\"{geo.area(n, n)}\") } else { strings.shout(\"\") }\n}\n\n"
               "fun main() {\n    print(area(3))\n}\n")
        checks = os.path.join("tests", "area_test.my")
        _write(os.path.join(self.app, checks), "import util.strings as strings\n\n#test\nfun shouts() {\n"
               "    assert(strings.shout(\"x\") == \"x!\", \"one mark\")\n}\n")
        self.addCleanup(os.remove, os.path.join(self.app, nested))
        self.addCleanup(os.remove, os.path.join(self.app, checks))
        away = os.path.dirname(self.app)
        for command, file, cwd, want in [
            ("run", "src/main.my", self.app, "12\n20\nhi!\nsrc/main.my\n"),
            ("interp", "src/main.my", self.app, "12\n20\nhi!\nsrc/main.my\n"),
            ("run", nested, self.app, "9!\n"),
            ("interp", "app/src/util/caller.my", away, "9!\n"),
            ("check", nested, self.app, "ok\n"),
            ("check", os.path.join(self.app, nested), away, "ok\n"),
            ("test", nested, self.app, "PASS  area #1\n\n1/1 passed.\n"),
            ("test", checks, self.app, "PASS  shouts\n\n1/1 passed.\n"),
        ]:
            with self.subTest(command=command, file=file):
                proc = self.run_in(cwd, command, file)
                self.assertEqual((proc.stdout, proc.stderr, proc.returncode), (want, "", 0))
        # several files, each with its own project (the second is geo's)
        proc = self.run_in(away, "test", "app/src/util/caller.my", "geo/src/geo.my")
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode),
                         ("== app/src/util/caller.my\nPASS  area #1\n== geo/src/geo.my\nPASS  area #1\n"
                          "\n2/2 passed in 2 files.\n", "", 0))
        out = os.path.join(self.app, "caller" + EXE)
        self.addCleanup(lambda: os.path.exists(out) and os.remove(out))
        proc = self.run_in(self.app, "build", nested, "-o", out)
        self.assertEqual((proc.stderr, proc.returncode), ("", 0))
        self.assertEqual(subprocess.run([out], capture_output=True, text=True).stdout, "9!\n")

    def test_root_leaves_the_project_aside(self):
        # `--root` says all: the packages come from the flags alone
        proc = self.run_in(self.app, "run", "src/main.my", "--root", "src")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("cannot resolve import 'geo'", proc.stderr)
        proc = self.run_in(self.app, "run", "src/main.my", "--root", "src", "--package", "geo=" + os.path.join(self.geo, "src"))
        self.assertEqual(proc.stdout, "12\n20\nhi!\nsrc/main.my\n")

    def test_a_file_beside_src_resolves_from_its_own_directory(self):
        # a script of the project: its packages, and its own directory's modules
        _write(os.path.join(self.app, "scripts", "once.my"), "import geo\nimport part\n\nfun main() {\n    print(geo.area(2, part.two()))\n}\n")
        _write(os.path.join(self.app, "scripts", "part.my"), "pub fun two() -> int {\n    return 2\n}\n")
        self.addCleanup(shutil.rmtree, os.path.join(self.app, "scripts"))
        proc = self.run_in(self.app, "interp", "scripts/once.my")
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("4\n", "", 0))


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestProjectErrors(_Layout):
    def project(self, name: str, files: dict[str, str]) -> str:
        root = os.path.join(self.work, name)
        for rel, text in files.items():
            _write(os.path.join(root, rel), text)
        return root

    def run_in(self, cwd: str, *argv: str) -> subprocess.CompletedProcess:
        return subprocess.run([self.myla, *argv], cwd=cwd, capture_output=True, text=True)

    def test_no_manifest(self):
        empty = os.path.join(self.work, "empty")
        os.makedirs(empty, exist_ok=True)
        for cmd in ("build", "run", "test", "check", "clean"):
            proc = self.run_in(empty, cmd)
            self.assertEqual((proc.stderr, proc.returncode),
                             ("myla: no myla.toml in this directory or above it\n", 1), cmd)

    def test_manifest_error(self):
        root = self.project("badtoml", {"myla.toml": '[package]\nname = "badtoml"\n', "src/main.my": "fun main() {}\n"})
        proc = self.run_in(root, "build")
        self.assertEqual(proc.returncode, 1)
        self.assertTrue(proc.stderr.startswith("manifest error: "), proc.stderr)
        self.assertIn("version", proc.stderr)
        # and for a file of the project, whose imports can't be told
        proc = self.run_in(root, "check", "src/main.my")
        self.assertEqual((proc.stdout, proc.returncode), ("", 1))
        self.assertTrue(proc.stderr.startswith("manifest error: "), proc.stderr)

    def test_compile_errors_name_the_file(self):
        root = self.project("broken", {
            "myla.toml": '[package]\nname = "broken"\nversion = "1"\n',
            "src/main.my": "fun main() {\n    print(nope)\n}\n",
            "src/ok.my": "pub fun f() -> int {\n    return 1\n}\n",
            "src/bad.my": "pub fun g() -> int {\n    return true\n}\n",
        })
        proc = self.run_in(root, "run")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("--> src/main.my:2:11", proc.stderr)
        proc = self.run_in(root, "check")
        self.assertEqual((proc.stdout, proc.returncode), ("", 1))
        self.assertIn("--> src/bad.my:2:5", proc.stderr)
        self.assertIn("--> src/main.my:2:11", proc.stderr)
        self.assertNotIn("ok.my", proc.stderr)
        proc = self.run_in(root, "test")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("--> src/bad.my:2:5", proc.stderr)
        self.assertEqual(proc.stdout, "no #test cases found.\n")

    def test_a_locked_git_dependency_that_cannot_be_checked_out(self):
        commit = "4f3c2a1e9b0d5c6a7e8f9a0b1c2d3e4f5a6b7c8d"
        url = pathlib.Path(self.work, "no-such-repository").as_uri()
        root = self.project("gitdep", {
            "myla.toml": '[package]\nname = "gitdep"\nversion = "1"\n\n[dependencies]\n'
                         f'json5 = {{ git = "{url}", tag = "v1" }}\n',
            "myla.lock": f'version = 1\n\n[git.json5]\nurl = "{url}"\ntag = "v1"\ncommit = "{commit}"\n',
            "src/main.my": "fun main() {}\n",
        })
        proc = self.run_in(root, "build")
        self.assertEqual(proc.returncode, 1)
        self.assertIn(f"myla: dependency 'json5': cannot check out commit {commit} from {url}", proc.stderr)
        self.assertFalse(os.path.exists(os.path.join(root, ".myla", "deps", "json5-" + commit)))

    def test_usage_mentions_the_project_commands(self):
        proc = self.myla_cmd("nonsense")
        self.assertEqual(proc.returncode, 2)
        for cmd in ("new", "build", "run", "test", "check", "clean"):
            self.assertIn(f"  {cmd} ", proc.stderr)


if __name__ == "__main__":
    unittest.main()


GREETER_MAIN = """\
from std.io import stdin
from .names import polite

#test("bob")["Mr Bob"]
pub fun titled(name: str) -> str {
    return "Mr " + polite(name)
}

fun main() {
    var r = stdin()
    match r.read_line() {
        Ok(Some(line)) => { print("hello " + titled(line)) },
        _ => { print("nobody") },
    }
}
"""

GREETER_NAMES = """\
#test("bob")["Bob"]
pub fun polite(name: str) -> str {
    if name.len() == 0 { return name }
    var up = name[0:1]
    if up == "b" { up = "B" }
    return up + name[1:]
}
"""

# a test program: its input, its output; it imports the project's library
GREETER_TEST_GREETS = """\
from std.io import stdin
from names import polite

fun main() {
    var r = stdin()
    match r.read_line() {
        Ok(Some(line)) => { print("hi " + polite(line)) },
        _ => { print("nobody") },
    }
}
// input:
// bob
// output:
// hi Bob
"""

GREETER_TEST_WRONG = """\
fun main() {
    print("one")
    print("two")
}
// output:
// one
// three
"""

GREETER_TEST_EXITS = """\
from std.process import exit
fun main() {
    print("leaving")
    exit(3)
}
// output:
// leaving
// exit: 3
"""

GREETER_TEST_BOOM = """\
fun main() {
    panic("boom")
}
// output:
// exit: 1
// stderr:
// runtime error: boom
"""

# a file of test functions driving the built program
GREETER_TEST_CLI = """\
import std.test as test
from std.process import command, ExitStatus

fun run_with(input: str) -> (str, int) {
    let out = match command(test.program()).stdin(input).output() {
        Ok(o) => o,
        Err(e) => { test.fail("could not run the program")
            return ("", -1) },
    }
    var sb = StringBuilder()
    for b in out.stdout { sb.append_byte(b) }
    let code = match out.status { ExitStatus.Exited(c) => c, ExitStatus.Signaled(s) => -s }
    return (sb.build(), code)
}

#test
fun greets_by_title() {
    let (out, code) = run_with("bob\\n")
    test.expect_eq(out, "hello Mr Bob\\n")
    test.expect_eq(code, 0)
}

#test
fun greets_nobody() {
    let (out, code) = run_with("")
    test.expect_eq(out, "nobody\\n")
}

#test
fun fails_on_purpose() {
    let (out, code) = run_with("bob\\n")
    test.expect_eq(out, "hello bob\\n")
}
"""

GREETER_WANT = """\
== src/main.my
PASS  titled #1
== src/names.my
PASS  polite #1
== tests/cli.my
PASS  greets_by_title
PASS  greets_nobody
FAIL  fails_on_purpose: runtime error: expected hello bob\\n, got hello Mr Bob\\n
== tests/
PASS  tests/boom.my
PASS  tests/exits.my
PASS  tests/greets.my
FAIL  tests/wrong.my: output differs
      expected:
      | one
      | three
      got:
      | one
      | two

7/9 passed in 7 files.
"""


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestTestsDirectory(_Layout):
    """`myla test` runs the files of `tests/` after `src/` (D162, MYLA-306):
    test programs compared with their `// input:`, `// output:`, `// exit:`
    and `// stderr:` blocks, and files of `#test` functions that drive the
    program `myla test` built first, through `std.test.program()`."""

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls.root = os.path.join(cls.work, "greeter")
        _write(os.path.join(cls.root, "myla.toml"), '[package]\nname = "greeter"\nversion = "0.1.0"\n\n[dependencies]\n')
        _write(os.path.join(cls.root, "src", "main.my"), GREETER_MAIN)
        _write(os.path.join(cls.root, "src", "names.my"), GREETER_NAMES)
        _write(os.path.join(cls.root, "tests", "greets.my"), GREETER_TEST_GREETS)
        _write(os.path.join(cls.root, "tests", "wrong.my"), GREETER_TEST_WRONG)
        _write(os.path.join(cls.root, "tests", "exits.my"), GREETER_TEST_EXITS)
        _write(os.path.join(cls.root, "tests", "boom.my"), GREETER_TEST_BOOM)
        _write(os.path.join(cls.root, "tests", "cli.my"), GREETER_TEST_CLI)

    def run_in(self, cwd: str, *argv: str) -> subprocess.CompletedProcess:
        return subprocess.run([self.myla, *argv], cwd=cwd, capture_output=True, text=True)

    def test_test_programs_and_test_files(self):
        proc = self.run_in(self.root, "test")
        self.assertEqual(proc.returncode, 1, proc.stderr)
        self.assertEqual(proc.stdout, GREETER_WANT)
        self.assertEqual(proc.stderr, "")
        # the program was built first, for test.program()
        self.assertTrue(os.path.isfile(os.path.join(self.root, "build", "greeter" + EXE)))

    def test_list_and_only_cover_the_test_programs(self):
        proc = self.run_in(self.root, "test", "--list")
        self.assertEqual((proc.stderr, proc.returncode), ("", 0))
        self.assertEqual(proc.stdout, "== src/main.my\ntitled #1\n== src/names.my\npolite #1\n"
                                      "== tests/cli.my\ngreets_by_title\ngreets_nobody\nfails_on_purpose\n"
                                      "== tests/\ntests/boom.my\ntests/exits.my\ntests/greets.my\ntests/wrong.my\n")
        proc = self.run_in(self.root, "test", "--only", "greets")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout, "== tests/cli.my\nPASS  greets_by_title\nPASS  greets_nobody\n"
                                      "== tests/\nPASS  tests/greets.my\n\n3/3 passed in 2 files.\n")

    def test_natively(self):
        # the same report, the program and the test programs built and run
        # natively, the test files through the harness (MYLA-307)
        proc = self.run_in(self.root, "test", "--native")
        self.assertEqual(proc.returncode, 1, proc.stderr)
        self.assertEqual(proc.stdout, GREETER_WANT)
        self.assertEqual(proc.stderr, "")

    def test_a_library_project_runs_its_test_programs_too(self):
        # no program: nothing is built, test.program() is a runtime error,
        # and the test programs still run
        lib = os.path.join(self.work, "quiet")
        _write(os.path.join(lib, "myla.toml"), '[package]\nname = "quiet"\nversion = "0.1.0"\n\n[dependencies]\n')
        _write(os.path.join(lib, "src", "quiet.my"), "pub fun one() -> int { return 1 }\n")
        _write(os.path.join(lib, "tests", "one.my"), "from quiet import one\nfun main() { print(one()) }\n// output:\n// 1\n")
        _write(os.path.join(lib, "tests", "prog.my"), "import std.test as test\n#test\nfun needs_a_program() { print(test.program()) }\n")
        proc = self.run_in(lib, "test")
        self.assertEqual(proc.returncode, 1, proc.stderr)
        self.assertEqual(proc.stdout, "== tests/prog.my\nFAIL  needs_a_program: runtime error: test.program() needs a project "
                                      "with a program: run 'myla test' in it\n== tests/\nPASS  tests/one.my\n\n1/2 passed in 2 files.\n")
        self.assertFalse(os.path.exists(os.path.join(lib, "build")))
