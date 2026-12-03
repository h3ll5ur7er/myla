"""Burn tests for the subprocess runtime (std.process.run / Command, D29).

The committed `examples/subprocess` program imports `std.io`/`std.process`, so
it is linked against the bundled standard library and run through both the
interpreter and the native compiler, which must agree on stdout, stderr, and the
process exit status. The additional parity cases spawn small, universally
present helpers (`/bin/echo`, `/bin/sh`) and assert both backends observe the
same captured output, exit code, and signal.
"""
import os
import shutil
import subprocess
import tempfile
import unittest

from . import test_windows
from ._native import (BUILD_TARGET,
    CAN_BUILD_NATIVE,
    SKIP_REASON,
    TEST_TARGET,
    build_and_run_full,
    check_file,
    interpret_full,
    linux_only,
    native_build,
    run_file_both_now,
    run_source_both_now,
    write_program,
)

EXAMPLE = os.path.abspath(
    os.path.join(os.path.dirname(__file__), os.pardir, os.pardir,
                 "examples", "subprocess", "main.my")
)

EXPECTED_OUT = (
    "hello from myla\n"
    "exited 0\n"
    "built with Command\n"
    "exited 0\n"
    "not found (as expected)\n"
)
EXPECTED_ERR = ""
EXPECTED_CODE = 0

# A `decode`/`status_str` prelude shared by the parity programs below: turn a
# captured `[uint8]` buffer into a `str` and render an `ExitStatus`.
PRELUDE = (
    "from std.io import write, println\n"
    "from std.process import run, command, Output, ExitStatus, SpawnError\n"
    "fun decode(bytes: [uint8]) -> str {\n"
    "    var sb = StringBuilder()\n"
    "    for b in bytes { sb.append_byte(b) }\n"
    "    return sb.build()\n"
    "}\n"
    "fun status_str(s: ExitStatus) -> str {\n"
    "    return match s {\n"
    "        ExitStatus.Exited(c) => format(\"exit {}\", c),\n"
    "        ExitStatus.Signaled(g) => format(\"signal {}\", g),\n"
    "    }\n"
    "}\n"
    "fun err_str(e: SpawnError) -> str {\n"
    "    return match e {\n"
    "        SpawnError.NotFound => \"notfound\",\n"
    "        SpawnError.PermissionDenied => \"perm\",\n"
    "        _ => \"other\",\n"
    "    }\n"
    "}\n"
)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestSubprocessExample(unittest.TestCase):
    # The example names SpawnError's causes (D129): its own expectation, not
    # the retired toolchain's recorded answer.
    def test_interpreter_and_native(self):
        self.assertEqual(run_file_both_now(EXAMPLE), (EXPECTED_OUT, EXPECTED_ERR, EXPECTED_CODE))


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestSubprocessParity(unittest.TestCase):
    """Interpreter and native backend must agree on (stdout, stderr, exit) when
    spawning subprocesses and capturing their output."""

    def test_captures_stdout(self):
        out, err, code = run_source_both_now(
            PRELUDE +
            "fun main() {\n"
            "    match run(\"/bin/echo\", [\"hi\", \"there\"]) {\n"
            "        Ok(o) => { let _ = write(1, decode(o.stdout)) },\n"
            "        Err(e) => println(err_str(e)),\n"
            "    }\n"
            "}\n"
        )
        self.assertEqual((out, err, code), ("hi there\n", "", 0))

    def test_captures_stderr_and_exit_code(self):
        out, err, code = run_source_both_now(
            PRELUDE +
            "fun main() {\n"
            "    match run(\"/bin/sh\", [\"-c\", \"printf out; printf err 1>&2; exit 5\"]) {\n"
            "        Ok(o) => {\n"
            "            let _ = write(1, decode(o.stdout))\n"
            "            let _ = write(2, decode(o.stderr))\n"
            "            println(status_str(o.status))\n"
            "        }\n"
            "        Err(e) => println(err_str(e)),\n"
            "    }\n"
            "}\n"
        )
        self.assertEqual((out, err, code), ("outexit 5\n", "err", 0))

    def test_reports_terminating_signal(self):
        out, err, code = run_source_both_now(
            PRELUDE +
            "fun main() {\n"
            "    match run(\"/bin/sh\", [\"-c\", \"kill -9 $$\"]) {\n"
            "        Ok(o) => println(status_str(o.status)),\n"
            "        Err(e) => println(err_str(e)),\n"
            "    }\n"
            "}\n"
        )
        self.assertEqual((out, err, code), ("signal 9\n", "", 0))

    def test_missing_program_is_not_found(self):
        out, err, code = run_source_both_now(
            PRELUDE +
            "fun main() {\n"
            "    match run(\"/no/such/program\", []) {\n"
            "        Ok(o) => println(\"unexpected\"),\n"
            "        Err(e) => println(err_str(e)),\n"
            "    }\n"
            "}\n"
        )
        self.assertEqual((out, err, code), ("notfound\n", "", 0))

    def test_command_builder_matches_run(self):
        out, err, code = run_source_both_now(
            PRELUDE +
            "fun main() {\n"
            "    match command(\"/bin/echo\").arg(\"a\").args([\"b\", \"c\"]).output() {\n"
            "        Ok(o) => { let _ = write(1, decode(o.stdout)) },\n"
            "        Err(e) => println(err_str(e)),\n"
            "    }\n"
            "}\n"
        )
        self.assertEqual((out, err, code), ("a b c\n", "", 0))

    def test_a_child_gets_sigpipe_back(self):
        # the runtime ignores SIGPIPE (D146), which an exec would keep: a
        # child's `yes` would report its broken pipe on stderr instead of
        # stopping as it does anywhere
        out, err, code = run_source_both_now(
            "from std.process import run\n\n"
            "fun main() {\n"
            "    match run(\"/bin/sh\", [\"-c\", \"yes | head -1\"]) {\n"
            "        Ok(o) => { print(f\"stdout {o.stdout.len()} bytes, stderr {o.stderr.len()} bytes\") },\n"
            "        Err(e) => { print(\"failed\") },\n"
            "    }\n"
            "}\n"
        )
        self.assertEqual((out, err, code), ("stdout 2 bytes, stderr 0 bytes\n", "", 0))

    def test_a_child_s_path_directory_environment_and_input(self):
        # D147: a name without a `/` found on PATH, the directory, the
        # environment changed, cleared or kept, stdin given; a Command is a
        # value its builder methods don't change; a directory that isn't
        # there is its own error (MYLA-419), not the program's "not found",
        # with its cause (MYLA-716: `WorkingDir(IoError)`, which was Linux's
        # errno, `working directory 2`)
        out, err, code = run_source_both_now(
            "from std.process import run, command, Output, SpawnError\n\n"
            "fun text(r: Result<Output, SpawnError>) -> str {\n"
            "    return match r {\n"
            "        Ok(o) => {\n"
            "            var sb = StringBuilder()\n"
            "            for b in o.stdout { sb.append_byte(b) }\n"
            "            sb.build()\n"
            "        }\n"
            "        Err(SpawnError.NotFound) => \"not found\\n\"\n"
            "        Err(SpawnError.WorkingDir(c)) => f\"working directory {c}\\n\"\n"
            "        Err(e) => \"another error\\n\"\n"
            "    }\n"
            "}\n\n"
            "fun main() {\n"
            "    print(text(run(\"echo\", [\"found on PATH\"])))\n"
            "    print(text(command(\"pwd\").cwd(\"/\").output()))\n"
            "    print(text(command(\"pwd\").cwd(\"/no/such/dir\").output()))\n"
            "    let sh = command(\"/bin/sh\").arg(\"-c\")\n"
            "    print(text(sh.arg(\"echo $MYLA_A ${HOME:+home}\").env(\"MYLA_A\", \"set\").output()))\n"
            "    print(text(sh.arg(\"echo ${HOME:-no home}\").env_remove(\"HOME\").output()))\n"
            "    print(text(command(\"/usr/bin/env\").env_clear().env(\"ONLY\", \"this\").output()))\n"
            "    print(text(command(\"cat\").stdin(\"fed to its stdin\\n\").output()))\n"
            "    print(text(run(\"no-such-program-anywhere\", [])))\n"
            "    print(text(sh.arg(\"echo the base is unchanged\").output()))\n"
            "}\n"
        )
        self.assertEqual((out, err, code), (
            "found on PATH\n\n/\n\nworking directory not found (NotFound)\n\nset home\n\nno home\n\nONLY=this\n\n"
            "fed to its stdin\n\nnot found\n\nthe base is unchanged\n\n", "", 0))

    def test_an_environment_name_no_variable_can_have(self):
        # MYLA-295: `env("A=B", "c")` would set A to "B=c"; such a name (and
        # an empty one, or one with a NUL) fails the spawn, which runs nothing
        out, err, code = run_source_both_now(
            "from std.process import command, Output, SpawnError\n\n"
            "fun said(r: Result<Output, SpawnError>) -> str {\n"
            "    return match r {\n"
            "        Ok(o) => {\n"
            "            var sb = StringBuilder()\n"
            "            for b in o.stdout { sb.append_byte(b) }\n"
            "            sb.build()\n"
            "        }\n"
            "        Err(SpawnError.InvalidInput) => \"invalid name\\n\"\n"
            "        Err(e) => \"another error\\n\"\n"
            "    }\n"
            "}\n\n"
            "fun main() {\n"
            "    let env = command(\"/usr/bin/env\").env_clear()\n"
            "    print(said(env.env(\"A=B\", \"c\").output()))\n"
            "    print(said(env.env(\"\", \"c\").output()))\n"
            "    print(said(env.env_remove(\"X=Y\").output()))\n"
            "    print(said(env.env(\"A\", \"B=c\").output()))\n"
            "}\n"
        )
        self.assertEqual((out, err, code), ("invalid name\n\ninvalid name\n\ninvalid name\n\nA=B=c\n\n", "", 0))

    def test_a_child_waited_for_in_a_task(self):
        # `output_async` with stdin, and `run_async`; with tasks (std.task
        # imported) and without, where waiting for the child's output is
        # nothing and the reads block (a program without tasks failed to
        # build: `await __wait_either` was lowered as a call)
        for head in ("", "import std.task as task\n"):
            with self.subTest(tasks=head != ""):
                out, err, code = run_source_both_now(
                    head + "from std.process import command, run_async\n\n"
                    "#main\n"
                    "async fun main() {\n"
                    "    match await command(\"cat\").stdin(\"through a task\\n\").output_async() {\n"
                    "        Ok(o) => { print(o.stdout.len()) },\n"
                    "        Err(e) => { print(-1) },\n"
                    "    }\n"
                    "    match await run_async(\"echo\", [\"found on PATH\"]) {\n"
                    "        Ok(o) => { print(o.stdout.len()) },\n"
                    "        Err(e) => { print(-1) },\n"
                    "    }\n"
                    "}\n"
                )
                self.assertEqual((out, err, code), ("15\n14\n", "", 0))


@unittest.skipUnless(CAN_BUILD_NATIVE and TEST_TARGET in ("", "x86_64-linux") and shutil.which("strace"),
                     "strace's fault injection, on x86-64 Linux")
@linux_only("strace's fault injection (Git for Windows' strace is MSYS2's)")
class FailedPipeRead(unittest.TestCase):
    """A read of a child's pipe that fails is `Other` of its cause in `run`
    and `output`, once the child ended (MYLA-862), not the stream's end with
    the output cut short and `Ok`: strace makes the parent's third read
    (`run`'s first child: the exec report's, then the output's and the
    error's) fail with EIO; the second child's reads succeed."""

    def test_a_failed_read_is_the_run_s_error(self):
        source = (
            "from std.process import run, command, Output, SpawnError\n\n"
            "fun said(r: Result<Output, SpawnError>) -> str {\n"
            "    return match r {\n"
            "        Ok(o) => f\"ok {o.stdout.len()} {o.stderr.len()}\",\n"
            "        Err(SpawnError.Other(n)) => f\"other {n}\",\n"
            "        Err(e) => \"another error\",\n"
            "    }\n"
            "}\n\n"
            "fun main() {\n"
            "    print(said(run(\"/bin/sh\", [\"-c\", \"echo out; echo err 1>&2\"])))\n"
            "    print(said(command(\"/bin/sh\").args([\"-c\", \"echo out\"]).output()))\n"
            "}\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            binary = os.path.join(tmp, "prog")
            native_build(check_file(write_program(tmp, source)), binary)
            plain = subprocess.run([binary], capture_output=True, text=True)
            self.assertEqual((plain.stdout, plain.returncode), ("ok 4 4\nok 4 0\n", 0))
            failed = subprocess.run(["strace", "-qq", "-o", os.devnull, "-e", "trace=read",
                                     "-e", "inject=read:error=EIO:when=3", binary], capture_output=True, text=True)
            self.assertEqual((failed.stdout, failed.returncode), ("other 5\nok 4 0\n", 0))


@unittest.skipUnless(BUILD_TARGET == "x86_64-windows", "the suites for Windows (scripts/test-target.py x86_64-windows)")
class WindowsChildren(test_windows.Children):
    """These suites for Windows (MYLA-705): the tests above run Linux's tools
    (`/bin/echo`, `/bin/sh`, `cat`), which a Windows program can't start
    (they aren't on its PATH, and Wine runs one without the standard handles
    or the exit code it was given), so there each is excused and this runs
    their ground with a Windows program of its own as the child:
    test_windows.Children's output, error, exit code, command builder, PATH,
    directory, environment, input, waiting in a task, killing, and a test
    harness's cases as children. On Windows itself (MYLA-926) the same,
    the programs run as they are."""
