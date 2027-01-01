"""Burn test: the self-hosted `myla` CLI ([[selfhost/main.my]], MYLA-31, MYLA-35).

The CLI is built by the self-hosted compiler and copied to `<tmp>/build/myla`
(`myla.exe` on Windows), next to a `<tmp>/lib` that links to this
repository's stdlib (a copy on Windows), the layout of a checkout. It is run
from another directory, so the stdlib root must come from the binary's own
location.

Where it must print what the retired Python CLI printed, the Python CLI's
output is its recorded answer (`tests/burn/_golden.py`, MYLA-219).
"""
from __future__ import annotations

import os
import re
import shutil
import glob
import subprocess
import sys
import tempfile
import unittest

from ._golden import answered_or_recorded, golden, recorded_examples
from ._native import CAN_BUILD_NATIVE, EXE, HOST_TARGET, ON_WINDOWS, SKIP_REASON
from ._tools import STDLIB_ROOT, selfhost_tool

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))


@golden("selfhost_cli.python_cli")
def _recorded_python_cli(argv: list[str], files: dict[str, str]) -> tuple[str, str, int]:
    """(stdout, stderr, exit) of the retired Python CLI (`myla.py *argv`) run
    in a fresh work directory holding `files` (name -> source). `{work}` in
    `argv` is that directory, and in the answer it is written `{work}`."""
    with tempfile.TemporaryDirectory() as work:
        for name, text in files.items():
            with open(os.path.join(work, name), "w", encoding="utf-8") as fh:
                fh.write(text)
        proc = subprocess.run([sys.executable, os.path.join(_REPO, "myla.py"),
                               *(a.replace("{work}", work) for a in argv)],
                              cwd=work, capture_output=True, text=True)
        return proc.stdout.replace(work, "{work}"), proc.stderr.replace(work, "{work}"), proc.returncode


def python_cli(argv: list[str], files: dict[str, str], work: str) -> tuple[str, str, int]:
    """What the Python CLI printed for `argv` (see `_recorded_python_cli`), as
    if it had run in the directory `work`."""
    out, err, code = _recorded_python_cli(argv, files)
    return out.replace("{work}", work), err.replace("{work}", work), code


PROGRAM = """\
from std.process import args

#test(2)[4]
fun double(x: int) -> int {
    return x * 2
}

fun main() {
    let argv = args()
    print(argv.len())
    for a in argv {
        print(a)
    }
    print(double(21))
}
"""


class _Layout(unittest.TestCase):
    """The CLI in a checkout's layout, run from a work directory (no tests)."""

    @classmethod
    def setUpClass(cls) -> None:
        cls._tmp = tempfile.TemporaryDirectory()
        root = cls._tmp.name
        os.makedirs(os.path.join(root, "build"))
        if ON_WINDOWS:
            # a copy: a link to a directory is a privilege on Windows (MYLA-926)
            shutil.copytree(os.path.join(_REPO, "lib"), os.path.join(root, "lib"))
        else:
            os.symlink(os.path.join(_REPO, "lib"), os.path.join(root, "lib"))
        cls.myla = os.path.join(root, "build", "myla" + EXE)
        shutil.copy(selfhost_tool("main"), cls.myla)
        cls.work = os.path.join(root, "work")       # the directory commands run in
        os.makedirs(cls.work)
        with open(os.path.join(cls.work, "prog.my"), "w", encoding="utf-8") as fh:
            fh.write(PROGRAM)

    @classmethod
    def tearDownClass(cls) -> None:
        if not ON_WINDOWS:
            cls._tmp.cleanup()
            return
        # Windows may hold an executable that just ran a moment past its
        # process's end (`build\myla.exe` in use, run 280, MYLA-926): a few
        # tries, then the error as before
        import time
        for _ in range(20):
            try:
                cls._tmp.cleanup()
                return
            except PermissionError:
                time.sleep(0.5)
        cls._tmp.cleanup()

    def myla_cmd(self, *argv: str) -> subprocess.CompletedProcess:
        # (UTF-8 whatever the locale: Windows' is its ANSI code page, MYLA-926)
        return subprocess.run([self.myla, *argv], cwd=self.work, capture_output=True, encoding="utf-8")


# An actor method changing its state after an `await` on the strength of a
# check made before it: a warning (D95, MYLA-146), and the program runs.
WARNED = """\
actor Pay {
    n: int,
}

impl Pay {
    fun charge(var self) -> bool {
        self.n = self.n + 1
        return true
    }
}

actor Inv {
    stock: int,
}

impl Inv {
    async fun buy(var self, p: Pay) -> bool {
        if self.stock == 0 {
            return false
        }
        let paid = await p.charge()
        self.stock = self.stock - 1
        return true
    }
}

async fun main() {
    let inv = Inv { stock: 1 }
    print(await inv.buy(Pay { n: 0 }))
}
"""


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class SelfHostedCli(_Layout):
    def test_warnings_are_printed_and_the_program_runs(self):
        # D95: both CLIs print the warning on stderr, then run the program
        with open(os.path.join(self.work, "warned.my"), "w", encoding="utf-8") as fh:
            fh.write(WARNED)
        for command in ("run", "check"):
            with self.subTest(command=command):
                # (the Python CLI's `run` interpreted: `interp` now, MYLA-1180)
                mine = self.myla_cmd("interp" if command == "run" else command, "warned.my")
                py_out, py_err, py_code = python_cli([command, "warned.my"], {"warned.my": WARNED}, self.work)
                # the Python CLI's, but for the warning's name (D161)
                py_err = py_err.replace("warning: ", "warning[reentrancy]: ")
                self.assertEqual((mine.stdout, mine.stderr, mine.returncode), (py_out, py_err, py_code))
                self.assertEqual(mine.returncode, 0)
                self.assertIn("warning[reentrancy]: 'self.stock' was checked before an 'await'", mine.stderr)
                self.assertIn("note: other calls to the actor may run at this 'await'", mine.stderr)
        self.assertEqual(self.myla_cmd("interp", "warned.my").stdout, "true\n")

    def test_help(self):
        # `--help` prints the usage on stdout and succeeds (MYLA-178)
        for flag in ("--help", "-h", "help"):
            with self.subTest(flag=flag):
                proc = self.myla_cmd(flag)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertTrue(proc.stdout.startswith("usage: myla <command>"), proc.stdout)
        self.assertEqual(self.myla_cmd("--nope").returncode, 2)

    def test_errors_of_programs_that_import(self):
        # the corpus's type errors behind an import, which the checker gate
        # leaves out (it checks single files): the same diagnostics as Python's
        for name in ("type_task_cancel_not_a_task.my", "type_lambda_cancels_child_task.my",
                     "type_task_cancel_as_value.my"):
            with self.subTest(program=name):
                path = os.path.join(_REPO, "examples", "errors", name)
                mine = self.myla_cmd("check", path)
                python = python_cli(["check", path], {}, self.work)
                self.assertEqual((mine.stdout, mine.stderr, mine.returncode), python)
                self.assertEqual(mine.returncode, 1)
                self.assertIn("type error: ", mine.stderr)

    def test_run_finds_the_stdlib_and_passes_arguments(self):
        proc = self.myla_cmd("interp", "prog.my", "a", "b c")
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode),
                         ("3\nprog.my\na\nb c\n42\n", "", 0))

    def test_explicit_stdlib(self):
        proc = self.myla_cmd("interp", "prog.my", "--stdlib", os.path.join(_REPO, "lib"), "x")
        self.assertEqual(proc.stdout, "2\nprog.my\nx\n42\n")
        proc = self.myla_cmd("interp", "prog.my", "--stdlib", "/nowhere")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("cannot resolve import 'std.process'", proc.stderr)

    def test_test(self):
        proc = self.myla_cmd("test", "prog.my")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("1/1 passed", proc.stdout)

    def test_build_leaves_only_the_binary(self):
        out = os.path.join(self.work, "out", "prog" + EXE)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        proc = self.myla_cmd("build", "prog.my", "-o", out)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(os.listdir(os.path.dirname(out)), ["prog" + EXE])
        run = subprocess.run([out, "z"], capture_output=True, text=True)
        self.assertEqual(run.stdout, f"2\n{out}\nz\n42\n")

    def test_build_without_the_assembler_on_path(self):
        # the tools are looked for on PATH (D147): without `as` there (clang
        # on Windows, D211), the build says what it needs
        empty = os.path.join(self.work, "empty-path")
        os.makedirs(empty, exist_ok=True)
        out = os.path.join(self.work, "out", "noas" + EXE)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        proc = subprocess.run([self.myla, "build", "prog.my", "-o", out], cwd=self.work, capture_output=True,
                              text=True, env=dict(os.environ, PATH=empty))
        self.assertEqual(proc.returncode, 1)
        if HOST_TARGET == "x86_64-windows":
            missing = "myla: 'clang' was not found: building for x86_64-windows here needs clang, llvm-dlltool and lld-link"
        else:
            missing = f"myla: 'as' was not found: building for {HOST_TARGET} here needs GNU as and ld (binutils)"
        self.assertIn(missing, proc.stderr)

    @unittest.skipUnless(shutil.which("clang"), "needs clang")
    def test_build_without_the_linker_on_path(self):
        # the target's record names its tools (MYLA-700): with clang but no
        # wasm-ld on PATH, the link names the missing one and the target
        only = os.path.join(self.work, "clang-only")
        os.makedirs(only, exist_ok=True)
        if not os.path.exists(os.path.join(only, "clang" + EXE)):
            os.symlink(shutil.which("clang"), os.path.join(only, "clang" + EXE))
        out = os.path.join(self.work, "out", "nold")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        proc = subprocess.run([self.myla, "build", "prog.my", "--target", "wasm32-wasi", "-o", out], cwd=self.work,
                              capture_output=True, text=True, env=dict(os.environ, PATH=only))
        self.assertEqual(proc.returncode, 1, proc.stderr)
        self.assertIn("myla: 'wasm-ld' was not found: building for wasm32-wasi here needs clang and wasm-ld", proc.stderr)

    def test_windows_is_a_target_unknown_ones_are_named(self):
        # `--target x86_64-windows` is known (MYLA-700) and built since
        # MYLA-702 (tests/burn/test_windows.py runs its programs under Wine):
        # the compiler writes COFF's sections for it, not ELF's
        proc = self.myla_cmd("build", "prog.my", "--target", "x86_64-macos")
        self.assertEqual((proc.stderr, proc.returncode),
                         ("myla: unknown target 'x86_64-macos' (x86_64-linux, aarch64-linux, wasm32-wasi, x86_64-windows)\n", 1))
        gen = subprocess.run([selfhost_tool("gen_main"), "prog.my", STDLIB_ROOT, "--target", "x86_64-windows"],
                             cwd=self.work, capture_output=True, text=True)
        self.assertEqual((gen.stderr, gen.returncode), ("", 0))
        self.assertIn('\t.section .rdata,"dr"\n', gen.stdout)
        self.assertIn("__imp_ExitProcess", gen.stdout)
        self.assertNotIn(".note.GNU-stack", gen.stdout)
        self.assertNotIn("\tsyscall", gen.stdout)

if __name__ == "__main__":
    unittest.main()


FAILING = """\
from std.process import exit
struct P { x: int, name: str }
enum E { A, B(int, str) }
#test()['b']
fun ch() -> char { return 'a' }
#test()[true]
fun b() -> bool { return false }
#test()["it's \\"q\\"\\n\\t\\\\ é😀"]
fun s() -> str { return "say \\"hi\\"" }
#test()["it's"]
fun s2() -> str { return "x'y" }
#test()[[1.5, 1.0e16, 1.0e-5, -0.0, 3.0]]
fun f() -> [float64] { return [0.1 + 0.2] }
#test()[0.5f32]
fun f32() -> float32 { return 0.1f32 }
#test()[P { x: 1, name: "a" }]
fun p() -> P { return P { x: 2, name: "b'" } }
impl P {
    #test(P { x: 1, name: "a" }, 2)[3]
    #test(P { x: 1, name: "a" }, 2)[4]
    fun plus(self, k: int) -> int { return self.x + k }
    #test(P { x: 1, name: "a" })[P { x: 1, name: "a!" }]
    fun shout(var self) -> P {
        self.name = self.name + "!"
        return self
    }
}
#test()[E.B(1, "z")]
fun e() -> E { return E.A }
#test()[[1, 2]]
fun l() -> [int] { return [3] }
#test()[["a": [1]]]
fun m() -> [str: [int]] { var e: [str: [int]] = [:]
    return e }
#test()[["k": 1, "j": 2]]
fun m2() -> [str: int] { return ["j": 2, "k": 1] }
#test()[(1, 'c', "d")]
fun t() -> (int, char, str) { return (2, 'x', "y") }
#test([1, 2], 5)[0]
fun idx(xs: [int], i: int) -> int { return xs[i] }
#test()[Some(1)]
fun o() -> Option<int> { return None }
#test()[1u8]
fun u() -> uint8 { return 255u8 }
#test()[1]
fun pan() -> int { panic("boom")
    return 1 }
#test()[2]
fun quits() -> int { exit(3)
    return 2 }
#test()[3]
fun noisy() -> int { print("from a test")
    return 4 }
#test()[7]
fun after() -> int { return 7 }
"""


def _sources_with_tests() -> list[str]:
    files = (recorded_examples() + glob.glob(os.path.join(_REPO, "selfhost", "*.my"))
             + glob.glob(os.path.join(_REPO, "tools", "*", "*.my"))
             + glob.glob(os.path.join(_REPO, "lib", "std", "**", "*.my"), recursive=True))
    out = []
    for f in sorted(files):
        with open(f, encoding="utf-8") as fh:
            if "#test" in fh.read():
                out.append(f)
    return out


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestCommandParity(_Layout):
    """`myla test` of the self-hosted CLI prints what the Python one prints,
    with the same exit status (MYLA-81): on every source with `#test`s, and
    on failures of every kind (values shown as the Python interpreter's repr,
    runtime errors, `exit`, output from the tests)."""

    def both(self, path: str, files: dict[str, str] | None = None) -> tuple:
        """(stdout, exit) of the Python CLI's (recorded) and the self-hosted
        CLI's `myla test path`; `files` are the work directory's files the
        Python CLI saw (`path` among them written `{work}/name`)."""
        # an example D175 rewrote is asked about as recorded: its cases are
        # the same, `wrapping_add` for a `+` that wrapped
        py_out, _, py_code = answered_or_recorded(path, lambda p: python_cli(["test", p], files or {}, self.work))[0]
        # the Python CLI's stdlib root, not the layout's symlink to it: module
        # ids come from paths as written, and a stdlib module tested through
        # another root would be named as a project module
        my = self.myla_cmd("test", path.replace("{work}", self.work), "--stdlib", STDLIB_ROOT)
        return (py_out, py_code), (my.stdout, my.returncode)

    def test_failures(self):
        with open(os.path.join(self.work, "failing.my"), "w", encoding="utf-8") as fh:
            fh.write(FAILING)
        py, my = self.both("{work}/failing.my", {"failing.my": FAILING})
        self.assertEqual(py[1], 1, py)
        self.assertIn("FAIL  quits #1: exited with status 3", py[0])
        # D162: what a case prints is shown under its FAIL line, not before
        # the report as the Python CLI printed it
        self.assertTrue(py[0].startswith("from a test\n"), py[0])
        want = py[0][len("from a test\n"):].replace("FAIL  noisy #1: expected 3, got 4\n",
                                                      "FAIL  noisy #1: expected 3, got 4\n      | from a test\n")
        self.assertEqual(my, (want, py[1]))

    def test_the_corpus(self):
        files = _sources_with_tests()
        self.assertGreater(len(files), 40)
        compared = 0
        for path in files:
            with self.subTest(file=os.path.relpath(path, _REPO)):
                py, my = self.both(path)
                compared += 1
                self.assertEqual(py[1], 0, py[0][-300:])
                # the recordings predate named cases (MYLA-239): a case's
                # name after its number is left out of the comparison
                unnamed = re.sub(r"^((?:PASS|FAIL)  \S+ #\d+) \(.*?\)(?=:|$)", r"\1", my[0], flags=re.M)
                self.assertEqual((unnamed, *my[1:]), py)
        # the recordings cover the examples; every toolchain file has changed
        # since and is skipped, so the floor is on what was compared (the
        # review of 2026-11-06), and the skip count says how much is left
        self.assertGreater(compared, 25, f"{compared} of {len(files)} files compared with the recordings")


SESSION = """\
let x = 1 + 2
x
fun twice(n: int) -> int {
    return n * 2
}
twice(x)
struct P { x: int, name: str }
var p = P { x: twice(5), name: "é\\"q" }
p
p.x = 7
p.x
[1, 2]
["a": [1]]
(1, 'c', true)
Some(1.5)
let x = "now a string"
x
print(x)
y + 1
let xs = [1]
xs[3]
xs
for i in 0..3 {
    print(i)
}
from std.num import format_float
format_float(0.5)
twice("no")
"""

SESSION_OUT = """\
3
6
P { x: 10, name: "é\\"q" }
7
[1, 2]
["a": [1]]
(1, 'c', true)
Some(1.5)
"now a string"
now a string
[1]
0
1
2
"0.5"
"""


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestRepl(_Layout):
    """`myla repl` (MYLA-82): lines in, values out; declarations accumulate,
    an open bracket continues the input, errors don't end the session."""

    def repl(self, text: str) -> subprocess.CompletedProcess:
        # the input as bytes, UTF-8: Windows' text mode would end each line
        # with "\r\n" (MYLA-926)
        proc = subprocess.run([self.myla, "repl"], cwd=self.work, input=text.encode(), capture_output=True,
                              timeout=120)
        return subprocess.CompletedProcess(proc.args, proc.returncode, proc.stdout.decode(), proc.stderr.decode())

    def test_a_session(self):
        proc = self.repl(SESSION)
        self.assertEqual(proc.stdout, SESSION_OUT)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        # errors name the input's own line, and the session goes on
        self.assertIn("unknown name 'y'", proc.stderr)
        self.assertIn("runtime error: list index 3 out of bounds (len 1)", proc.stderr)
        self.assertIn("  --> <input>:1:", proc.stderr)
        self.assertEqual(proc.stderr.count("error"), 3, proc.stderr)
        # the carets underline the offending range (MYLA-65)
        self.assertIn('1 | twice("no")\n  |       ^^^^\n', proc.stderr)

    def test_errors_inside_a_multiline_input(self):
        proc = self.repl("fun f() -> int {\n    let a = 1\n    return b\n}\nf()\n1\n")
        self.assertEqual(proc.stdout, "1\n")
        self.assertIn("  --> <input>:3:", proc.stderr)
        self.assertIn("3 |     return b", proc.stderr)
        proc = self.repl("1\nfun g() -> int {\n    let a = 1\n}\n")
        self.assertIn("1 | fun g() -> int {\n  | ^^^^^^^^^^^^^^^^\n", proc.stderr)

    def test_several_errors_in_an_input(self):
        # each error against the input's lines, then the summary (MYLA-65, D80)
        proc = self.repl("fun f() -> int {\n    let = 1\n    return = 2\n}\n1\n")
        self.assertEqual(proc.stdout, "1\n")
        self.assertIn("  --> <input>:2:9\n", proc.stderr)
        self.assertIn("  --> <input>:3:12\n", proc.stderr)
        self.assertIn("  |            ^\n\nerror: aborting due to 2 previous errors\n", proc.stderr)

    def test_notes_follow_their_error(self):
        # a note in the input names the input's line, one earlier in the
        # session stands on its own; help lines too (MYLA-65)
        proc = self.repl("fun f() {\n    let n = 1\n    n = 2\n}\nlet count = 3\ncuont + 1\n")
        self.assertIn("3 |     n = 2\n  |     ^^^^^\n"
                      "note: 'n' is declared here\n  --> <input>:2:5\n  |\n2 |     let n = 1\n  |     ^^^^^^^^^\n",
                      proc.stderr)
        self.assertIn("unknown name 'cuont'\n  --> <input>:1:1\n  |\n1 | cuont + 1\n  | ^^^^^\n"
                      "help: did you mean 'count'?\n", proc.stderr)

    def test_a_uint64_is_echoed_unsigned(self):
        # MYLA-546: a uint64 of 2^63 or more was echoed signed, alone and in
        # a list, a tuple, a map, a struct's field and a variant's payload
        proc = self.repl("struct P {\n    a: uint64,\n    b: int64,\n}\n"
                         "enum E {\n    A(uint64),\n}\n"
                         "let m: uint64 = 18446744073709551615\nm\n[m, 1]\n(m, -1i64)\n[m: [m]]\n"
                         "P { a: m, b: -1 }\nE.A(m)\nSome(m)\n[Some((1u64, m))]\n")
        self.assertNotIn("error", proc.stderr)
        self.assertEqual((proc.stdout, proc.returncode),
                         ("18446744073709551615\n[18446744073709551615, 1]\n(18446744073709551615, -1)\n"
                          "[18446744073709551615: [18446744073709551615]]\n"
                          "P { a: 18446744073709551615, b: -1 }\nE.A(18446744073709551615)\n"
                          "Some(18446744073709551615)\n[Some((1, 18446744073709551615))]\n", 0))

    def test_every_declaration_a_file_takes(self):
        # MYLA-2554: an actor and an async fun were read as statements
        # ("expected an expression, found 'actor'"); a view too
        proc = self.repl("actor Counter {\n    n: int,\n}\n"
                         "impl Counter {\n    fun add(var self, by: int) -> int {\n"
                         "        self.n += by\n        return self.n\n    }\n}\n"
                         "async fun twice(c: Counter) -> int {\n    let a = await c.add(1)\n"
                         "    return a + await c.add(1)\n}\n"
                         "trait Named { fun name(self) -> str }\n"
                         "impl Named for int { fun name(self) -> str { return \"int\" } }\n"
                         "3.name()\nlet c = Counter { n: 5 }\nawait twice(c)\nawait c.add(10)\n")
        self.assertEqual((proc.stdout, proc.returncode), ('"int"\n13\n17\n', 0), proc.stderr)
        self.assertNotIn("error", proc.stderr)

    def test_await_at_the_prompt(self):
        # MYLA-2554: variables, actors and child tasks outlive their input;
        # a child runs to its end with the input that starts it
        proc = self.repl("import std.task as task\n"
                         "async fun slow(n: int) -> int {\n    await task.sleep(1)\n    print(n)\n    return n * 10\n}\n"
                         "let a = await slow(1)\na\n"
                         "async let b = slow(2)\nprint(\"started\")\nawait b\n(await b) + a\n"
                         "if a > 5 { print(await slow(3)) }\n"
                         "var t = 0\nfor i in 0..3 { t += await slow(i) }\nt\n"
                         "async () => await slow(1)\n"
                         "await slow(4)\nlet nl = 7\nnl\n")
        self.assertEqual((proc.stdout, proc.returncode),
                         ("1\n10\n2\nstarted\n20\n30\n3\n30\n0\n1\n2\n30\n<function>\n4\n40\n7\n", 0), proc.stderr)

    def test_what_an_input_defers_runs_as_it_ends(self):
        # MYLA-2554: dropped before, in an input that waits as in one that doesn't
        proc = self.repl("async fun f() -> int { return 4 }\ndefer { print(1) }; print(0)\n"
                         "defer { print(3) }; print(2); await f()\n")
        self.assertEqual((proc.stdout, proc.returncode), ("0\n1\n2\n3\n4\n", 0), proc.stderr)

    def test_channels_and_notifiers_live_through_the_session(self):
        # MYLA-2554: what waits and what wakes it are the session's; an input
        # nothing can wake is an error, and the session goes on
        proc = self.repl("import std.task as task\nlet ch = task.channel<int>(4)\nawait ch.send(1)\n"
                         "async let r = ch.recv()\nawait r\nasync let none = ch.recv()\n"
                         "async let late = ch.send(3)\nawait ch.recv()\n"
                         "let n = task.notifier()\nn.notify_one()\nawait n.wait()\n")
        self.assertEqual((proc.stdout, proc.returncode), ("Ok(())\nSome(1)\nSome(3)\ntrue\n", 0), proc.stderr)
        self.assertEqual(proc.stderr.count("error"), 1, proc.stderr)
        self.assertIn("runtime error: every task waits for another one", proc.stderr)

    def test_a_failure_in_a_task_leaves_the_session(self):
        # MYLA-2554: as an error in any input does, an actor's state included
        proc = self.repl("from std.process import exit\n"
                         "actor Box { n: int }\n"
                         "impl Box { fun set(var self, v: int) { self.n = v }; fun get(self) -> int { return self.n } }\n"
                         "async fun bad(b: Box) -> int { await b.set(9); return 1 / (await b.get() - 9) }\n"
                         "let b = Box { n: 3 }\nasync let r = bad(b)\nawait bad(b)\nawait b.get()\n"
                         "async fun leave() { exit(5) }\nawait leave()\nprint(1)\n")
        self.assertEqual((proc.stdout, proc.returncode), ("3\n", 5), proc.stderr)
        self.assertEqual(proc.stderr.count("runtime error: division by zero"), 2, proc.stderr)

    def test_exit_ends_the_session(self):
        proc = self.repl("from std.process import exit\nprint(1)\nexit(4)\nprint(2)\n")
        self.assertEqual((proc.stdout, proc.returncode), ("1\n", 4))

