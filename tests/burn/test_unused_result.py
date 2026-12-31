"""Burn test: a dropped `Result` is a warning (D322, MYLA-1010).

An expression statement whose value is a `Result` (`write(1, s)`,
`fs.remove_file(p)`) gives `warning[unused_result]`, at the statement, with
a help; `let _ = …` and `let r = …` say the drop is meant, and
`#allow(unused_result)` on a function, a method or an impl block silences it
there. An `Option` or another value stays silent, and so does the standard
library's own code in a program. A warning fails nothing: `check`, `build`,
`run` and `test` all say it and go on.
"""
import os
import subprocess
import tempfile
import unittest

from tests.burn._native import CAN_BUILD_NATIVE, EXE, SKIP_REASON, run_source_both_now
from tests.burn._tools import STDLIB_ROOT, selfhost_tool

WARNING = """warning[unused_result]: this 'Result' is dropped: an error would go unnoticed
  --> main.my:12:5
   |
12 |     parse("abc")
   |     ^^^^^^^^^^^^
help: match it, pass it on with '?', or write 'let _ = …' to drop it on purpose

"""

PROGRAM = """import std.fs as fs

fun parse(s: str) -> Result<int, str> {
    if s == "" {
        return Err("empty")
    }
    return Ok(s.len())
}

#test("ab")[2]
fun twice(s: str) -> int {
    parse("abc")
    let _ = parse("")
    let r = parse("x")
    find(s)
    return s.len()
}

fun find(s: str) -> Option<int> {
    return None
}

fun main() {
    print(twice("ab"))
}
"""

# each drop in another place: a method, a deferred block, an async call, a
# `match` whose arms give one, a call of a function value
PLACES = """import std.fs as fs

struct Store {
    path: str,
}

impl Store {
    fun save(self) -> Result<(), str> {
        return Ok(())
    }

    fun flush(self) {
        self.save()
    }
}

async fun fetch() -> Result<int, str> {
    return Ok(1)
}

fun drops() {
    let s = Store { path: "x" }
    defer {
        fs.remove_file("/nonexistent/x")
    }
    s.flush()
    let f: () -> Result<int, str> = () => Ok(2)
    f()
    match s.path.len() {
        1 => s.save()
        _ => Store { path: "" }.save()
    }
}

#main
async fun go() {
    drops()
    await fetch()
}
"""

ALLOWED = """struct Store {
    path: str,
}

ATTR_IMPLimpl Store {
    fun save(self) -> Result<(), str> {
        return Ok(())
    }

    ATTR_METHODfun flush(self) {
        self.save()
    }
}

ATTR_FUNfun main() {
    Store { path: "x" }.save()
    Store { path: "x" }.flush()
}
"""


class UnusedResult(unittest.TestCase):
    def tool(self, source: str, *args: str) -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "main.my"), "w", encoding="utf-8") as fh:
                fh.write(source)
            return subprocess.run([selfhost_tool("main"), *args, "main.my", "--stdlib", STDLIB_ROOT],
                                  capture_output=True, text=True, cwd=tmp, timeout=600)

    def test_the_warning(self):
        proc = self.tool(PROGRAM, "check")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        # once: not for `let _ =`, `let r =` or a dropped `Option`
        self.assertEqual(proc.stderr, WARNING)

    def test_every_kind_of_statement(self):
        proc = self.tool(PLACES, "check")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        at = [line.split(":")[1] for line in proc.stderr.splitlines() if line.startswith("  --> ")]
        self.assertEqual(at, ["13", "24", "28", "30", "31", "38"], proc.stderr)
        self.assertEqual(proc.stderr.count("warning[unused_result]"), 6, proc.stderr)

    def test_allow(self):
        bare = ALLOWED.replace("ATTR_IMPL", "").replace("ATTR_METHOD", "").replace("ATTR_FUN", "")
        self.assertEqual(self.tool(bare, "check").stderr.count("warning[unused_result]"), 2)
        on_fun = ALLOWED.replace("ATTR_IMPL", "").replace("ATTR_METHOD", "").replace("ATTR_FUN", "#allow(unused_result)\n")
        err = self.tool(on_fun, "check").stderr
        self.assertEqual(err.count("warning[unused_result]"), 1, err)
        self.assertIn("  --> main.my:11:9", err)
        on_method = ALLOWED.replace("ATTR_IMPL", "").replace("ATTR_METHOD", "#allow(unused_result)\n    ") \
            .replace("ATTR_FUN", "#allow(unused_result)\n")
        self.assertEqual(self.tool(on_method, "check").stderr, "")
        on_impl = ALLOWED.replace("ATTR_IMPL", "#allow(unused_result)\n").replace("ATTR_METHOD", "") \
            .replace("ATTR_FUN", "#allow(unused_result)\n")
        self.assertEqual(self.tool(on_impl, "check").stderr, "")
        # the list of names in a wrong one's message
        err = self.tool(ALLOWED.replace("ATTR_IMPL", "").replace("ATTR_METHOD", "")
                        .replace("ATTR_FUN", "#allow(unused)\n"), "check").stderr
        self.assertIn("'unused' is no warning's name: '#allow' takes 'primitive', 'reentrancy', 'unused_result' and 'early_defer'",
                      err)

    def test_the_standard_library_s_own_code_is_quiet(self):
        # a program that calls std.process and std.glob, whose code drops
        # results in places of its own, hears only of its own drops
        src = ("import std.process as process\nimport std.glob as glob\n\n"
               "fun main() {\n    let _ = glob.matches(\"*.my\", \"a.my\")\n    print(process.args().len())\n}\n")
        proc = self.tool(src, "check")
        self.assertEqual((proc.stderr, proc.returncode), ("", 0))

    def test_run_and_test_say_it_and_go_on(self):
        proc = self.tool(PROGRAM, "run")
        self.assertEqual((proc.stdout, proc.returncode), ("2\n", 0), proc.stderr)
        self.assertIn(WARNING, proc.stderr)
        proc = self.tool(PROGRAM, "test")
        self.assertEqual((proc.stdout, proc.returncode), ("PASS  twice #1\n\n1/1 passed.\n", 0), proc.stderr)
        self.assertIn(WARNING, proc.stderr)

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_build_says_it_and_builds(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "main.my"), "w", encoding="utf-8") as fh:
                fh.write(PROGRAM)
            exe = os.path.join(tmp, "prog" + EXE)
            built = subprocess.run([selfhost_tool("main"), "build", "main.my", "-o", exe, "--stdlib", STDLIB_ROOT],
                                   capture_output=True, text=True, cwd=tmp, timeout=600)
            self.assertEqual(built.returncode, 0, built.stderr)
            self.assertIn(WARNING, built.stderr)
            ran = subprocess.run([exe], capture_output=True, text=True)
            self.assertEqual((ran.stdout, ran.returncode), ("2\n", 0))
            native = subprocess.run([selfhost_tool("main"), "test", "main.my", "--native", "--stdlib", STDLIB_ROOT],
                                    capture_output=True, text=True, cwd=tmp, timeout=600)
            self.assertEqual((native.stdout, native.returncode), ("PASS  twice #1\n\n1/1 passed.\n", 0),
                             native.stderr)
            self.assertIn(WARNING, native.stderr)


# `let _ = …` binds nothing: a block may drop several values so, of any
# type, each built and dropped once (natively too: the heap's values freed)
DROPS = """fun parse(s: str) -> Result<[str], str> {
    if s == "" {
        return Err("empty " + s)
    }
    return Ok(s.split(","))
}

fun main() {
    let _ = parse("a,b")
    let _ = parse("")
    var i = 0
    while i < 3 {
        let _ = parse("x,y,z")
        let _ = [1, 2, 3]
        i += 1
    }
    let _ = "text"
    print(i)
}
"""


class LetUnderscore(unittest.TestCase):
    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_said_again_in_a_block(self):
        self.assertEqual(run_source_both_now(DROPS), ("3\n", "", 0))


FULL = "myla: write failed: no space left on device\n"


class FailedWrites(unittest.TestCase):
    """MYLA-1120, found by the warning's measurement: a project's `myla
    test` report, `myla new`'s message, `project_main`'s output and the
    REPL's values dropped their writes' `Result`, so `> /dev/full` said
    nothing and kept the status, as MYLA-718's `gen_main` did."""

    def run_full(self, argv: list[str], cwd: str, stdin: str | None = None) -> tuple[str, int]:
        with open("/dev/full", "w") as full:
            p = subprocess.run(argv, stdout=full, stderr=subprocess.PIPE, text=True, cwd=cwd, input=stdin,
                               timeout=600)
        return p.stderr, p.returncode

    def test_the_tools_report_a_failed_write(self):
        if not os.path.exists("/dev/full"):
            self.skipTest("no /dev/full")
        myla = selfhost_tool("main")
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(self.run_full([myla, "new", "pkg"], tmp), (FULL, 1))
            # it wrote the package before its message
            self.assertTrue(os.path.exists(os.path.join(tmp, "pkg", "src", "main.my")))
            pkg = os.path.join(tmp, "pkg")
            self.assertEqual(self.run_full([myla, "test", "--stdlib", STDLIB_ROOT], pkg), (FULL, 1))
            self.assertEqual(self.run_full([selfhost_tool("project_main")], pkg), (FULL, 1))
            err, code = self.run_full([myla, "repl", "--stdlib", STDLIB_ROOT], tmp, stdin="1 + 2\n")
            self.assertIn(FULL, err)
            self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
