"""Burn test: `myla run` builds the program and runs it, `myla interp`
interprets it (MYLA-1180, the proposed D349).

`myla run x.my` builds as `myla build --checked` does, into a cache, and runs
the built program with the arguments, the standard streams and the exit
status passed through; a second run of an unchanged program builds nothing.
Where the assembler or the linker is missing it says so in one line and
interprets. `myla interp` is the interpreter `myla run` was.

The CLI runs in a checkout's layout (test_selfhost_cli.py's `_Layout`, a copy
of the tool of its own, whose time stamp a test may change), with the cache
in a directory of the test's own (`XDG_CACHE_HOME`).
"""
from __future__ import annotations

import os
import shutil
import signal
import subprocess
import tempfile
import time
import unittest

from ._native import CAN_BUILD_NATIVE, EXE, SKIP_REASON, linux_only
from .test_selfhost_cli import _Layout

# Deeper than the interpreter's 2,500 calls, well within native code's stack:
# a program that tells which runner ran it.
DEEP = """\
fun depth(n: int) -> int {
    if n == 0 { return 0 }
    return 1 + depth(n - 1)
}

fun main() {
    print(depth(10000))
}
"""

OVERFLOW = """\
from std.process import args

fun main() {
    var x = 2147483647
    print("before")
    x = x + args().len()
    print(x)
}
"""

ECHO = """\
from std.process import args, exit
from std.io import stdin

fun main() {
    for a in args() { print(a) }
    var r = stdin()
    match r.read_line() {
        Ok(Some(l)) => { print("read " + l) },
        _ => { print("nothing") },
    }
    exit(7)
}
"""

MAIN_IMPORTS = """\
from .helper import word

fun main() {
    print(word())
}
"""

HELPER = """\
pub fun word() -> str {
    return "one"
}
"""

# Waits for an interrupt, then says so and ends well: a program that catches
# Ctrl-C itself (std.signal).
CATCHES = """\
import std.signal as signal

async fun main() {
    print("waiting")
    match await signal.interrupted() {
        Ok(s) => { print("caught") },
        Err(e) => { print("no signals") },
    }
}
"""

# Takes half a second to tidy up once it was told to end; a second signal
# ends it.
TIDIES = """\
import std.signal as signal
import std.task as task

async fun main() {
    match signal.listen() {
        Ok(signals) => {
            print("waiting")
            match await signals.next() {
                Ok(s) => { print(f"caught {s}") },
                Err(e) => { print(e.message()) },
            }
            signals.close()
        },
        Err(e) => { print(e.message()) },
    }
    await task.sleep(500)
    print("tidied")
}
"""

SLEEPS = """\
import std.task as task

async fun main() {
    print("sleeping")
    await task.sleep(20000)
    print("woke")
}
"""


PICKS = """\
from .pick import nth
from std.io import eprintln

fun main() {
    eprintln("runtime error: x\\n  --> shows/main.my:1:1")
    print(nth([1, 2], 7))
}
"""

PICK = """\
// picks
pub fun nth(xs: [int], n: int) -> int {
    return xs[n]  // ü
}
"""

@linux_only("the cache's place and the PATH lookup are tested on Linux; Windows' by CI")
@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class RunBuilds(_Layout):
    def setUp(self) -> None:
        self.cache = tempfile.mkdtemp(prefix="cache-", dir=self._tmp.name)
        self.env = dict(os.environ, XDG_CACHE_HOME=self.cache)
        self.env.pop("MYLA_STDLIB", None)

    def tearDown(self) -> None:
        shutil.rmtree(self.cache, ignore_errors=True)

    def write(self, name: str, text: str) -> str:
        path = os.path.join(self.work, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        return name

    def cmd(self, *argv: str, env=None, stdin: str = "", cwd=None) -> subprocess.CompletedProcess:
        return subprocess.run([self.myla, *argv], cwd=cwd or self.work, capture_output=True, encoding="utf-8",
                              input=stdin, env=env or self.env, timeout=120)

    def entries(self) -> list[str]:
        """The cache's entries: a directory per program."""
        root = os.path.join(self.cache, "myla", "run")
        return sorted(os.listdir(root)) if os.path.isdir(root) else []

    def no_tools_env(self) -> dict:
        """The environment with a PATH that has neither `as` nor `ld`."""
        empty = tempfile.mkdtemp(prefix="nopath-", dir=self._tmp.name)
        return dict(self.env, PATH=empty)

    def test_interp_is_the_interpreter(self):
        self.write("deep.my", DEEP)
        proc = self.cmd("interp", "deep.my")
        self.assertEqual(proc.returncode, 1, proc.stderr)
        self.assertIn("runtime error: stack overflow", proc.stderr)
        proc = self.cmd("interp", "prog.my", "a", "b c")
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("3\nprog.my\na\nb c\n42\n", "", 0))
        self.assertEqual(self.entries(), [], "the interpreter builds nothing")

    def test_run_builds_and_runs(self):
        self.write("deep.my", DEEP)
        proc = self.cmd("run", "deep.my")
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("10000\n", "", 0))
        self.assertEqual(len(self.entries()), 1, self.entries())

    def test_arguments_streams_and_status_pass_through(self):
        self.write("echo.my", ECHO)
        for command in ("run", "interp"):
            with self.subTest(command=command):
                proc = self.cmd(command, "echo.my", "x", "--y z", stdin="hello\n")
                self.assertEqual((proc.stdout, proc.stderr, proc.returncode),
                                 ("echo.my\nx\n--y z\nread hello\n", "", 7))

    def test_overflow_traps_as_under_the_interpreter(self):
        # built --checked (D175): the error's text and position the
        # interpreter's, and the output before it
        self.write("over.my", OVERFLOW)
        run = self.cmd("run", "over.my")
        interp = self.cmd("interp", "over.my")
        self.assertEqual((run.stdout, run.returncode), ("before\n", 1))
        self.assertEqual((interp.stdout, interp.returncode), ("before\n", 1))
        self.assertEqual(run.stderr, "runtime error: integer overflow\n  --> over.my:6:11\n  |\n6 |     x = x + args().len()\n  |           ^\n")
        self.assertTrue(interp.stderr.startswith("runtime error: integer overflow\n  --> over.my:6:11\n"), interp.stderr)

    def test_a_runtime_error_shows_its_line(self):
        # MYLA-1201, as the interpreter shows it, in an imported file too;
        # what else the program writes to stderr stays as it wrote it
        self.write("shows/main.my", PICKS)
        self.write("shows/pick.my", PICK)
        run = self.cmd("run", "shows/main.my")
        self.assertEqual(run.returncode, 1)
        own = "runtime error: x\n  --> shows/main.my:1:1\n"
        self.assertEqual(run.stderr, own + "runtime error: list index 7 out of bounds (len 2)\n"
                         "  --> shows/pick.my:3:14\n  |\n3 |     return xs[n]  // ü\n  |              ^\n")
        interp = self.cmd("interp", "shows/main.my")
        self.assertEqual(interp.stderr.splitlines()[:6], run.stderr.splitlines()[:6])

    def test_the_program_keeps_the_terminal(self):
        # the error's line costs the program nothing of its stderr: it is
        # the terminal `myla run` has, not a pipe
        self.write("tty.my", "from std.term import is_tty, Stream\n\nfun main() {\n    print(is_tty(Stream.Stderr))\n}\n")
        ours, theirs = os.openpty()
        self.addCleanup(os.close, ours)
        proc = subprocess.run([self.myla, "run", "tty.my"], cwd=self.work, env=self.env, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=theirs, text=True, timeout=120)
        os.close(theirs)
        self.assertEqual((proc.stdout, proc.returncode), ("true\n", 0))

    def test_a_type_error_is_reported_and_nothing_cached(self):
        self.write("bad.my", "fun main() {\n    let x: int = \"a\"\n}\n")
        proc = self.cmd("run", "bad.my")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("type error: cannot assign value of type 'str'", proc.stderr)
        self.assertEqual(proc.stdout, "")
        self.assertEqual(self.entries(), [], "the cache untouched")

    def test_the_cache_builds_nothing_for_an_unchanged_program(self):
        self.write("deep.my", DEEP)
        self.assertEqual(self.cmd("run", "deep.my").stdout, "10000\n")
        # without an assembler or linker: the cached program runs, natively
        proc = self.cmd("run", "deep.my", env=self.no_tools_env())
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("10000\n", "", 0))

    def test_a_changed_import_is_rebuilt(self):
        self.write("pair/main.my", MAIN_IMPORTS)
        self.write("pair/helper.my", HELPER)
        self.assertEqual(self.cmd("run", "pair/main.my").stdout, "one\n")
        self.write("pair/helper.my", HELPER.replace('"one"', '"two"'))
        self.assertEqual(self.cmd("run", "pair/main.my").stdout, "two\n")
        # cached again: no tools needed
        proc = self.cmd("run", "pair/main.my", env=self.no_tools_env())
        self.assertEqual((proc.stdout, proc.stderr), ("two\n", ""))

    def test_a_changed_tool_rebuilds(self):
        self.write("deep.my", DEEP)
        self.assertEqual(self.cmd("run", "deep.my").stdout, "10000\n")
        st = os.stat(self.myla)
        os.utime(self.myla, ns=(st.st_atime_ns, st.st_mtime_ns + 10_000_000_000))
        # another tool: the program isn't taken from the cache, and without
        # the tools it is interpreted
        proc = self.cmd("run", "deep.my", env=self.no_tools_env())
        self.assertIn("interpret", proc.stderr.splitlines()[0])

    def test_without_an_assembler_it_interprets(self):
        self.write("echo.my", ECHO)
        proc = self.cmd("run", "echo.my", "a", stdin="in\n", env=self.no_tools_env())
        self.assertEqual((proc.stdout, proc.returncode), ("echo.my\na\nread in\n", 7))
        lines = proc.stderr.splitlines()
        self.assertEqual(len(lines), 1, proc.stderr)
        self.assertTrue(lines[0].startswith("myla: ") and "'as'" in lines[0] and "interpret" in lines[0], lines[0])
        self.assertEqual(self.entries(), [], "nothing cached")

    def test_a_failed_link_leaves_nothing_behind(self):
        self.write("deep.my", DEEP)
        self.assertEqual(self.cmd("run", "deep.my").stdout, "10000\n")
        self.write("deep.my", DEEP.replace("10000", "9000"))
        # a linker that fails
        fake = tempfile.mkdtemp(prefix="fakeld-", dir=self._tmp.name)
        with open(os.path.join(fake, "ld"), "w") as fh:
            fh.write("#!/bin/sh\necho 'ld: no' >&2\nexit 1\n")
        os.chmod(os.path.join(fake, "ld"), 0o755)
        env = dict(self.env, PATH=fake + os.pathsep + self.env["PATH"])
        proc = self.cmd("run", "deep.my", env=env)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("myla: linker failed", proc.stderr)
        self.assertEqual(proc.stdout, "")
        (entry,) = self.entries()
        self.assertEqual(os.listdir(os.path.join(self.cache, "myla", "run", entry)), [])
        # the old program isn't taken for the changed one: without the tools
        # it is interpreted (and overflows the interpreter's stack, 9,000 deep)
        proc = self.cmd("run", "deep.my", env=self.no_tools_env())
        self.assertIn("interpret", proc.stderr)
        self.assertNotIn("10000", proc.stdout)

    def test_old_entries_are_removed(self):
        root = os.path.join(self.cache, "myla", "run")
        old = time.time() - 86400
        for k in range(40):
            d = os.path.join(root, f"old{k:02}-0000000000000000")
            os.makedirs(d)
            with open(os.path.join(d, "deps"), "w") as fh:
                fh.write("stale\n")
            os.utime(os.path.join(d, "deps"), (old + k, old + k))
        self.write("deep.my", DEEP)
        self.assertEqual(self.cmd("run", "deep.my").stdout, "10000\n")
        left = self.entries()
        self.assertEqual(len(left), 32, left)
        self.assertTrue(any(e.startswith("deep-") for e in left), left)
        self.assertNotIn("old00-0000000000000000", left)
        self.assertIn("old39-0000000000000000", left)

    def test_ctrl_c_ends_the_built_program(self):
        self.write("sleeps.my", SLEEPS)
        for command in ("interp", "run"):
            with self.subTest(command=command):
                proc = subprocess.Popen([self.myla, command, "sleeps.my"], cwd=self.work, env=self.env,
                                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
                self.assertEqual(proc.stdout.readline(), b"sleeping\n")
                os.killpg(proc.pid, signal.SIGINT)     # what a terminal's Ctrl-C does
                out, err = proc.communicate(timeout=60)
                self.assertEqual((out, err, proc.returncode), (b"", b"", -signal.SIGINT))

    def test_a_program_that_catches_ctrl_c(self):
        self.write("catches.my", CATCHES)
        for command in ("interp", "run"):
            with self.subTest(command=command):
                proc = subprocess.Popen([self.myla, command, "catches.my"], cwd=self.work, env=self.env,
                                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
                self.assertEqual(proc.stdout.readline(), b"waiting\n")
                time.sleep(0.2)
                os.killpg(proc.pid, signal.SIGINT)
                out, err = proc.communicate(timeout=60)
                self.assertEqual((out, err, proc.returncode), (b"caught\n", b"", 0))

    def test_a_terminate_signal_to_myla_alone_ends_the_program(self):
        # MYLA-1200: a supervisor's, sent to the process it started
        self.write("sleeps.my", SLEEPS)
        for command in ("interp", "run"):
            with self.subTest(command=command):
                proc = subprocess.Popen([self.myla, command, "sleeps.my"], cwd=self.work, env=self.env,
                                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
                self.assertEqual(proc.stdout.readline(), b"sleeping\n")
                os.kill(proc.pid, signal.SIGTERM)
                # the pipes end once every process that holds them has: the program too
                out, err = proc.communicate(timeout=10)
                self.assertEqual((out, err, proc.returncode), (b"", b"", -signal.SIGTERM))

    def test_a_terminate_signal_to_the_group_comes_once(self):
        # `timeout` signals the process and then its group: a program that
        # catches the first and tidies up mustn't be ended by a second of
        # `myla run`'s own making
        self.write("tidies.my", TIDIES)
        proc = subprocess.Popen([self.myla, "run", "tidies.my"], cwd=self.work, env=self.env,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        self.assertEqual(proc.stdout.readline(), b"waiting\n")
        os.killpg(proc.pid, signal.SIGTERM)
        out, err = proc.communicate(timeout=30)
        self.assertEqual((out, err, proc.returncode), (b"caught terminate\ntidied\n", b"", 0))

    def test_a_project_runs_built_and_interprets(self):
        app = os.path.join(self.work, "deepapp")
        os.makedirs(os.path.join(app, "src"))
        with open(os.path.join(app, "myla.toml"), "w") as fh:
            fh.write('[package]\nname = "deepapp"\nversion = "0.1.0"\n')
        with open(os.path.join(app, "src", "main.my"), "w") as fh:
            fh.write(DEEP)
        proc = self.cmd("run", cwd=app)
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("10000\n", "", 0))
        self.assertTrue(os.path.isdir(os.path.join(app, "build", "run")), "the project's cache is its build/")
        self.assertEqual(self.entries(), [], "not the user's cache")
        proc = self.cmd("interp", cwd=app)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("runtime error: stack overflow", proc.stderr)

    def test_help_names_both(self):
        out = self.cmd("--help").stdout
        self.assertIn("  run   <file.my>", out)
        self.assertIn("  interp <file.my>", out)


if __name__ == "__main__":
    unittest.main()
