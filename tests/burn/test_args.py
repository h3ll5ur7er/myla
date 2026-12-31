"""Burn test: how a program that asks `std.args` for its arguments ends
(MYLA-2595). The module's own cases see `parse_or_exit`'s exit status; what it
prints, and on which stream, only a program run shows: the help on standard
output, an error and the usage line on standard error, nothing on the other,
and nothing after either."""
import os
import subprocess
import tempfile
import unittest

from tests.burn._native import CAN_BUILD_NATIVE, EXE, SKIP_REASON, Program, native_build, run_argv
from tests.burn._tools import STDLIB_ROOT, selfhost_tool

PROGRAM = """import std.args as args
import std.process as process

fun main() {
    let build = args.spec("build", "Compiles a program.").flag("release", 'r', "optimize").positional("file", "the program")
    let a = args.parse_or_exit(args.spec("tool", "Builds things.").command("build", build), process.args()[1:])
    print(match a.command() {
        Some((name, sub)) => f"{name} {sub.get_or("file", "?")} {sub.flag("release")}"
        None => "no command"
    })
}
"""

HELP = """Compiles a program.

usage: tool build [options] <file>

Arguments:
  <file>         the program

Options:
  -r, --release  optimize
  -h, --help     print this help
"""

RUNS = [
    (["build", "-r", "x.my"], ("build x.my true\n", "", 0)),
    ([], ("no command\n", "", 0)),
    (["build", "--help"], (HELP, "", 0)),
    (["build", "-r"], ("", "tool: missing argument <file>\nusage: tool build [options] <file>\n", 2)),
    (["bild"], ("", "tool: unknown command 'bild'\nusage: tool [options] [<command>]\n", 2)),
]


class ParseOrExit(unittest.TestCase):
    def check(self, command) -> None:
        for argv, want in RUNS:
            with self.subTest(argv=argv):
                args, exe = command(argv)
                p = subprocess.run(args, executable=exe, capture_output=True, text=True, timeout=120)
                self.assertEqual((p.stdout, p.stderr, p.returncode), want)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = os.path.join(tmp.name, "tool.my")
        with open(self.path, "w", encoding="utf-8") as f:
            f.write(PROGRAM)

    def test_interpreted(self):
        main = selfhost_tool("main")
        self.check(lambda argv: ([main, "interp", self.path, *argv, "--stdlib", STDLIB_ROOT], None))

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_built(self):
        binary = self.path[:-3] + EXE
        native_build(Program(self.path), binary)
        self.check(lambda argv: run_argv(binary, binary, argv))


if __name__ == "__main__":
    unittest.main()
