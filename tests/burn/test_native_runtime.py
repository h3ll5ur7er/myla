"""Burn test: the native runtime's robustness (MYLA-17), for the self-hosted
compiler (and for the Python backend until it was retired, MYLA-219).

- A runtime error writes `runtime error: <message>` to stderr (the
  interpreter's message, without the values), then the source position as
  `  --> file:line:col`, the interpreter's second line (MYLA-65, MYLA-66), and
  exits with status 1, instead of exiting silently. (The interpreter's
  positions are the retired Python interpreter's, recorded.)
- Output isn't lost when a `write` is short or can't proceed yet: here stdout
  is a non-blocking pipe whose reader starts late, so the pipe fills and
  `write` returns EAGAIN or writes part of the buffer.

On Windows (MYLA-926 step 2) the programs are Windows': the address-space
limits, the non-blocking pipe, gdb and /proc are Linux's (`linux_only`).
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

from ._golden import golden
from ._native import CAN_BUILD_NATIVE, EXE, SKIP_REASON, assemble, linux_only
from ._tools import STDLIB_ROOT, selfhost_tool
from ._native import HOST_TARGET  # the machine's target (MYLA-926)

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))
_MYLA = os.path.join(_REPO, "myla.py")


@golden("test_native_runtime.interpreter_run")
def _interpreter_run(path: str) -> tuple[int, str]:
    """(exit, stderr) of the Python CLI's `myla run <file>`, run in the file's
    directory with its bare name, so the positions name it that way."""
    proc = subprocess.run([sys.executable, _MYLA, "run", os.path.basename(path)],
                          cwd=os.path.dirname(path), capture_output=True, text=True)
    return proc.returncode, proc.stderr

# (name, statements in main from line 4 on, the message, the position). The
# position is the interpreter's (checked against it below): the node that
# raises the error, an index's `[`, a call's `(`, a binary operator. The
# message is the interpreter's too, values included (D183, MYLA-415).
TRAPS = [
    ("list_index", "let xs = [1, 2]\n    print(xs[n + 3])", "list index 4 out of bounds (len 2)", "5:13"),
    ("string_index", 'let s = "ab"\n    print(s[n + 1])', "string index 2 out of bounds (len 2)", "5:12"),
    ("map_key", 'let m = ["a": 1]\n    print(m["b"])', "map key 'b' not found", "5:12"),
    ("assign_list_index", "var xs = [1, 2]\n    xs[n + 5] = 3", "list index 6 out of bounds (len 2)", "5:7"),
    ("assign_inner_index", "var g = [[1]]\n    g[n][0] = 3", "list index 1 out of bounds (len 1)", "5:6"),
    ("assign_outer_index", "var g = [[1]]\n    g[0][n] = 3", "list index 1 out of bounds (len 1)", "5:9"),
    ("pop_empty", "var xs: [int] = []\n    print(xs.pop() + n)", "pop from an empty list", "5:17"),
    ("division", "print(7 / (n - 1))", "division by zero", "4:13"),
    ("modulo", "print(7 % (n - 1))", "modulo by zero", "4:13"),
    ("char_surrogate", "print((n + 55295) as char)", "invalid char: 55296 is not a Unicode scalar value", "4:23"),
    ("char_above_max", "print((n + 1114111) as char)", "invalid char: 1114112 is not a Unicode scalar value", "4:25"),
    ("string_range", 'var sb = StringBuilder()\n    sb.append("abc", n, 9)', "string range 1..9 out of bounds (len 3)", "5:14"),
    ("panic", 'panic(f"boom {n}")', "boom 1", "4:10"),
    ("assert", "assert(n == 2)", "assertion failed", "4:11"),
    ("assert_message", 'assert(n == 2, "n is not 2")', "n is not 2", "4:11"),
    ("unreachable", "unreachable()", "reached unreachable code", "4:16"),
]

# A counting loop below a length whose list might change keeps its bounds
# checks (MYLA-251): (name, main's body, its output, the trap's position and
# message, D183).
KEPT_CHECKS = [
    ("assigned", "var xs = [1, 2, 3]\n    let n = xs.len()\n    xs = [1]\n    for i in 0..n { print(xs[i]) }", "1\n", "6:29", "list index 1 out of bounds (len 1)"),
    ("shadowed", "let xs = [1, 2, 3]\n    for i in 0..xs.len() {\n        let xs = [7]\n        print(xs[i])\n    }", "7\n", "6:17", "list index 1 out of bounds (len 1)"),
    ("popped", "var xs = [1, 2, 3]\n    for i in 0..xs.len() {\n        let v = xs.pop()\n        print(xs[i])\n    }", "1\n", "6:17", "list index 1 out of bounds (len 1)"),
    ("another_list", "let xs = [1, 2, 3]\n    let ys = [1]\n    for i in 0..xs.len() { print(ys[i]) }", "1\n", "5:36", "list index 1 out of bounds (len 1)"),
    ("negative_start", "let xs = [1, 2, 3]\n    for i in -1..xs.len() { print(xs[i]) }", "", "4:37", "list index -1 out of bounds (len 3)"),
    ("popped_later", "var xs = [1, 2]\n    let n = xs.len()\n    for k in 0..2 {\n        for i in 0..n { print(xs[i]) }\n        let v = xs.pop()\n    }", "1\n2\n1\n", "6:33", "list index 1 out of bounds (len 1)"),
    ("a_field", "var s = S { items: [1, 2, 3] }\n    let n = s.items.len()\n    s.items = [1]\n    for i in 0..n { print(s.items[i]) }", "1\n", "6:34", "list index 1 out of bounds (len 1)"),
    ("past_the_end", "let xs = [1, 2, 3]\n    for i in 0..xs.len() {\n        for j in i + 2..xs.len() + 2 { print(xs[j]) }\n    }", "3\n", "5:48", "list index 3 out of bounds (len 3)"),
    ("a_string", 'var s = "abc"\n    let n = s.len()\n    s = "a"\n    for i in 0..n { print(s[i]) }', "97\n", "6:28", "string index 1 out of bounds (len 1)"),
]

# A list too big for a chunk of the arena has a mapping of its own, given
# back to the system when it is freed (D157), with tasks too, where it may be
# freed on another worker (the review of 2026-11-06, R6, R29: it stayed
# resident for the program's life).
BIG_LIST_FREED = """from std.fs import read_to_string

// The resident memory in MB, from /proc/self/status's VmRSS (in kB).
fun rss_mb() -> int {
    let text = match read_to_string("/proc/self/status") {
        Ok(t) => t,
        Err(e) => { return -1 },
    }
    var i = 0
    while i + 6 < text.len() {
        if text[i:i + 6] == "VmRSS:" {
            var n = 0
            var j = i + 6
            while j < text.len() && text[j] != 10u8 {
                let c = text[j]
                if c >= 48u8 && c <= 57u8 { n = n * 10 + (c as int - 48) }
                j += 1
            }
            return n / 1024
        }
        i += 1
    }
    return -1
}

fun fill(n: int) -> int {
    var xs: [int64] = []
    for i in 0..n { xs.push(i as int64) }
    return xs.len()
}

fun main() {
    print(fill(40000000))
    print(rss_mb() < 100)
}
"""

BIG_LIST_FREED_TASKS = """from std.fs import read_to_string

// The resident memory in MB, from /proc/self/status's VmRSS (in kB).
fun rss_mb() -> int {
    let text = match read_to_string("/proc/self/status") {
        Ok(t) => t,
        Err(e) => { return -1 },
    }
    var i = 0
    while i + 6 < text.len() {
        if text[i:i + 6] == "VmRSS:" {
            var n = 0
            var j = i + 6
            while j < text.len() && text[j] != 10u8 {
                let c = text[j]
                if c >= 48u8 && c <= 57u8 { n = n * 10 + (c as int - 48) }
                j += 1
            }
            return n / 1024
        }
        i += 1
    }
    return -1
}

fun fill(n: int) -> int {
    var xs: [int64] = []
    for i in 0..n { xs.push(i as int64) }
    return xs.len()
}

import std.task as task

async fun fill_async(n: int) -> int {
    await task.yield()
    return fill(n)
}

#main
async fun main() {
    async let a = fill_async(40000000)
    print(await a)
    print(rss_mb() < 100)
}
"""

# Counting loops whose index is known to be below the length index without a
# check, and run as before (MYLA-251).
UNCHECKED = """\
struct Body { x: float64, v: float64 }

fun sum(xs: [int]) -> int {
    var t = 0
    for i in 0..xs.len() { t += xs[i] }
    return t
}

fun pairs(bodies: [Body]) -> float64 {
    var e = 0.0
    let n = bodies.len()
    for i in 0..n {
        for j in i + 1..n { e += bodies[i].x * bodies[j].x }
    }
    return e
}

fun advance(bodies: [Body]) -> [Body] {
    var bs = bodies
    let n = bs.len()
    for i in 0..n { bs[i].x += bs[i].v }
    return bs
}

fun spaces(s: str) -> int {
    var c = 0
    for i in 0..s.len() { if s[i] == 32 { c += 1 } }
    return c
}

fun each(xs: [int]) -> int {
    var t = 0
    for x in xs { t += x }
    return t
}

fun main() {
    print(sum([1, 2, 3]))
    print(pairs([Body { x: 1.0, v: 0.5 }, Body { x: 2.0, v: 0.5 }]))
    print(advance([Body { x: 1.0, v: 0.5 }])[0].x)
    print(spaces("a b c"))
    print(each([4, 5]))
}
"""

# A runtime error in an imported module names that module's file: in a
# function, a method and a lambda.
MODULE_MAIN = """\
from .lib import Box, at, apply
fun main() {
    let b = Box { xs: [1, 2] }
    let which = b.xs.len()
    print(which)
    if which == WHICH { print(at(b.xs, 7)) }
    if which == WHICH { print(b.get(9)) }
    if which == WHICH { print(apply(2)) }
}
"""
MODULE_LIB = """\
pub struct Box { xs: [int] }
impl Box {
    fun get(self, i: int) -> int {
        return self.xs[i]
    }
}
pub fun at(xs: [int], i: int) -> int {
    return xs[i]
}
pub fun apply(k: int) -> int {
    let f = (d: int) => 10 / (d - 2)
    return f(k)
}
"""
MODULE_TRAPS = [   # (line of main.my to keep, message, position)
    (6, "list index 7 out of bounds (len 2)", "lib.my:8:14"),
    (7, "list index 9 out of bounds (len 2)", "lib.my:4:23"),
    (8, "division by zero", "lib.my:11:28"),
]

# The address space in kB of a program that waits, once its workers have
# looked for work and gone to sleep.
IDLE = """\
import std.task as task
from std.fs import read_to_string
async fun main() {
    await task.sleep(300)
    match read_to_string("/proc/self/status") {
        Ok(text) => {
            for line in text.split("\\n") { if line.starts_with("VmSize:") { print(line[7:].replace("kB", "").trim()) } }
        },
        Err(e) => { print("no /proc") },
    }
}
"""

LINES = 20000
WRITER = f"""\
fun main() {{
    var i = 0
    while i < {LINES} {{
        print("0123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789")
        i = i + 1
    }}
}}
"""


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class NativeRuntime(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmp = tempfile.TemporaryDirectory()
        cls.dir = cls._tmp.name
        cls.stdlib = STDLIB_ROOT
        cls.gen = selfhost_tool("gen_main")

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmp.cleanup()

    def write(self, name: str, source: str, directory: str | None = None) -> str:
        path = os.path.join(directory or self.dir, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(source)
        return path

    def binaries(self, name: str, source: str, cwd: str | None = None) -> list[tuple[str, str]]:
        """`source` built by the self-hosted compiler as `<name>.my` in `cwd`,
        compiled from there with that relative path as `myla build` would be
        (so the positions name `<name>.my`): [(backend, binary)]."""
        cwd = cwd or self.dir
        self.write(name + ".my", source, cwd)
        asm = subprocess.run([self.gen, name + ".my", self.stdlib], cwd=cwd,
                             capture_output=True, text=True, check=True).stdout
        sh = os.path.join(cwd, name + "_self" + EXE)
        self.write(name + "_self" + EXE + ".s", asm, cwd)
        # (the machine's assembler and linker: as and ld, or Windows' LLVM)
        assemble(sh + ".s", sh)
        return [("self-hosted", sh)]

    def interpreter_position(self, name: str, cwd: str | None = None) -> str:
        """The `  --> file:line:col` line `myla run` prints for `<name>.my`
        (the retired Python interpreter's, recorded)."""
        code, stderr = _interpreter_run(os.path.join(cwd or self.dir, name + ".my"))
        self.assertEqual(code, 1, stderr)
        return stderr.splitlines()[1]

    def test_runtime_errors_have_messages_and_positions(self):
        for name, body, message, position in TRAPS:
            source = f"fun main() {{\n    let n = 1\n    print(n)\n    {body}\n    print(99)\n}}\n"
            for backend, binary in self.binaries(name, source):
                with self.subTest(trap=name, backend=backend):
                    proc = subprocess.run([binary], capture_output=True, text=True)
                    where = f"  --> {name}.my:{position}"
                    self.assertEqual((proc.stdout, proc.stderr, proc.returncode),
                                     ("1\n", f"runtime error: {message}\n{where}\n", 1))
                    self.assertEqual(where, self.interpreter_position(name))

    @linux_only("the program reads its resident memory from /proc")
    def test_a_freed_big_list_gives_its_memory_back(self):
        for name, source in (("big_list", BIG_LIST_FREED), ("big_list_tasks", BIG_LIST_FREED_TASKS)):
            for backend, binary in self.binaries(name, source):
                with self.subTest(program=name, backend=backend):
                    proc = subprocess.run([binary], capture_output=True, text=True, timeout=120)
                    self.assertEqual((proc.stdout, proc.returncode), ("40000000\ntrue\n", 0), proc.stderr)

    @linux_only("the program reads its address space from /proc")
    def test_an_idle_worker_maps_no_heap_chunk(self):
        """A worker has 8 MiB of stack and 8 of ready frames; the 16 MiB of a
        heap chunk come with its first allocation (MYLA-928)."""
        for backend, binary in self.binaries("idle", IDLE):
            with self.subTest(backend=backend):
                size = {}
                for workers in (1, 9):
                    proc = subprocess.run([binary], capture_output=True, text=True, timeout=120,
                                          env={**os.environ, "MYLA_THREADS": str(workers)})
                    self.assertRegex(proc.stdout, r"^\d+\n$", proc.stderr)
                    size[workers] = int(proc.stdout)
                each = (size[9] - size[1]) / 8 / 1024
                self.assertGreater(each, 15, "the workers didn't start")
                self.assertLess(each, 20, f"{each:.1f} MiB a worker")

    def test_a_counting_loop_keeps_the_checks_it_needs(self):
        for name, body, out, position, message in KEPT_CHECKS:
            source = f"struct S {{ items: [int] }}\nfun main() {{\n    {body}\n}}\n"
            for backend, binary in self.binaries(name, source):
                with self.subTest(case=name, backend=backend):
                    proc = subprocess.run([binary], capture_output=True, text=True)
                    self.assertEqual((proc.stdout, proc.stderr, proc.returncode),
                                     (out, f"runtime error: {message}\n  --> {name}.my:{position}\n", 1))

    def test_a_counting_loop_below_a_length_indexes_unchecked(self):
        path = self.write("unchecked.my", UNCHECKED)
        ir = subprocess.run([self.gen, path, self.stdlib, "--emit-ir"], capture_output=True, text=True,
                            check=True).stdout
        funcs = {}
        name = ""
        for line in ir.splitlines():
            if line.startswith("fun "):
                name = line.split()[1]
            elif " = elem " in line:
                funcs.setdefault(name, []).append(line.endswith(" unchecked"))
        # (`bs[i].x += bs[i].v` finds its place once, MYLA-506: two elements)
        self.assertEqual({f: funcs.get(f) for f in ("myla_sum", "myla_pairs", "myla_advance", "myla_spaces", "myla_each")},
                         {"myla_sum": [True], "myla_pairs": [True, True], "myla_advance": [True, True],
                          "myla_spaces": [True], "myla_each": [True]})
        for backend, binary in self.binaries("unchecked", UNCHECKED):
            with self.subTest(backend=backend):
                proc = subprocess.run([binary], capture_output=True, text=True)
                self.assertEqual((proc.stdout, proc.returncode), ("6\n2\n1.5\n2\n9\n", 0))

    def test_a_stack_overflow_is_reported(self):
        # the main stack grows to 120 MiB, and running out of it is a runtime
        # error, as from the interpreters (MYLA-182)
        source = ("fun down(n: int) -> int {\n    if n == 0 {\n        return 0\n    }\n"
                  "    return down(n - 1) + 1\n}\n\n"
                  "fun main() {\n    print(down(1000000))\n    print(down(100000000))\n}\n")
        for backend, binary in self.binaries("overflow", source):
            with self.subTest(backend=backend):
                proc = subprocess.run([binary], capture_output=True, text=True, timeout=60)
                # a million calls fit in 120 MiB, where 8 MiB held some 130,000
                self.assertEqual((proc.stdout, proc.stderr, proc.returncode),
                                 ("1000000\n", "runtime error: stack overflow\n", 1))

    def test_a_stack_overflow_on_a_worker_is_reported(self):
        # every worker stack has a guard page and every worker an alternate
        # signal stack, so running out of a worker's 8 MiB is reported as on
        # the main stack, whichever thread runs the task (MYLA-172, D106),
        # once when several overflow at the same time (it was printed twice in
        # about one run of 20)
        source = ("import std.task as task\n\n"
                  "fun down(n: int) -> int {\n    if n == 0 {\n        return 0\n    }\n"
                  "    return down(n - 1) + 1\n}\n\n"
                  "async fun deep(k: int) -> int {\n    return down(100000000 + k)\n}\n\n"
                  "#main\nasync fun main() {\n    var fs: [async () -> int] = []\n"
                  "    for k in 0..4 {\n        fs.push(async () => await deep(k))\n    }\n"
                  "    let rs = await task.all(fs)\n    print(rs.len())\n}\n")
        for backend, binary in self.binaries("worker_overflow", source):
            with self.subTest(backend=backend):
                for _ in range(20):
                    proc = subprocess.run([binary], capture_output=True, text=True, timeout=60,
                                          env={**os.environ, "MYLA_THREADS": "4"})
                    self.assertEqual((proc.stdout, proc.stderr, proc.returncode),
                                     ("", "runtime error: stack overflow\n", 1))

    @linux_only("gdb on a Linux program's registers")
    @unittest.skipUnless(shutil.which("gdb"), "gdb is not installed")
    def test_exit_passes_its_status_sign_extended(self):
        # `exit`'s status reaches std.rt's `exit_program(code: int)` as any
        # `int` argument does, sign-extended in its 64-bit register, with and
        # without tasks (`__exit_program`, `__task_exit`): it came
        # zero-extended, so `code as int64` was 4294967295 for `exit(-1)`
        # (MYLA-588)
        plain = "from std.process import exit\n\nfun main() {\n    exit(-1)\n}\n"
        tasks = ("import std.task as task\nfrom std.process import exit\n\n#main\nasync fun main() {\n"
                 "    await task.sleep(1)\n    exit(-1)\n}\n")
        for name, source in (("exit_plain", plain), ("exit_tasks", tasks)):
            for backend, binary in self.binaries(name, source):
                with self.subTest(program=name, backend=backend):
                    # the first argument's register: x86-64's %rdi, aarch64's x0
                    reg = "$x0" if HOST_TARGET == "aarch64-linux" else "$rdi"
                    proc = subprocess.run(["gdb", "-q", "-batch", "-nx", "-ex", "break __exit_program", "-ex", "run",
                                           "-ex", f"printf \"code %ld\\n\", {reg}", binary],
                                          capture_output=True, text=True, timeout=120)
                    self.assertIn("code -1\n", proc.stdout, proc.stdout + proc.stderr)
                    self.assertEqual(subprocess.run([binary]).returncode, 255)

    @linux_only("an address-space limit (bash's ulimit -v)")
    def test_a_tasked_program_reserves_an_arena_per_worker(self):
        # one 4 GiB arena per worker, not 32 always: with one worker a tasked
        # program runs under a 5.7 GB address-space limit (MYLA-172, D106)
        source = ("async fun one() -> int {\n    return 1\n}\n\n"
                  "#main\nasync fun main() {\n    async let a = one()\n    print(await a)\n}\n")
        for backend, binary in self.binaries("arenas", source):
            with self.subTest(backend=backend):
                proc = subprocess.run(["bash", "-c", f"ulimit -v 6000000 && exec {binary}"],
                                      capture_output=True, text=True, timeout=60,
                                      env={**os.environ, "MYLA_THREADS": "1"})
                self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("1\n", "", 0))

    @linux_only("an address-space limit (bash's ulimit -v)")
    def test_the_heap_grows_in_chunks_under_a_small_address_space_limit(self):
        # the arenas are mapped as the program allocates (D106 (B), MYLA-162):
        # under a 400 MB limit a program with tasks runs on four workers, and
        # one allocating more than a chunk (16 MiB), in small cells and in one
        # cell bigger than a chunk, runs too
        tasks = ("async fun one(i: int) -> int {\n    var xs: [str] = []\n"
                 "    for k in 0..1000 {\n        xs.push(f\"{k}\")\n    }\n    return xs.len() + i\n}\n\n"
                 "#main\nasync fun main() {\n    async let a = one(1)\n    async let b = one(2)\n"
                 "    async let c = one(3)\n    print(await a + await b + await c)\n}\n")
        many = ("fun main() {\n    var xs: [[int]] = []\n    for i in 0..30000 {\n"
                "        var row: [int] = []\n        for j in 0..400 {\n            row.push(j)\n        }\n"
                "        xs.push(row)\n    }\n    var big: [int] = []\n    for i in 0..12000000 {\n"
                "        big.push(i)\n    }\n    print(xs.len() + xs[29999][399] + big[11999999])\n}\n")
        for name, source, threads, expected in [("lazy_tasks", tasks, "4", "3006\n"), ("lazy_many", many, "1", "12030398\n")]:
            for backend, binary in self.binaries(name, source):
                with self.subTest(program=name, backend=backend):
                    proc = subprocess.run(["bash", "-c", f"ulimit -v 400000 && exec {binary}"],
                                          capture_output=True, text=True, timeout=120,
                                          env={**os.environ, "MYLA_THREADS": threads})
                    self.assertEqual((proc.stdout, proc.stderr, proc.returncode), (expected, "", 0))

    def test_runtime_errors_in_an_imported_module_name_its_file(self):
        for line, message, position in MODULE_TRAPS:
            with self.subTest(line=line):
                project = tempfile.mkdtemp(dir=self.dir)
                self.write("lib.my", MODULE_LIB, project)
                lines = MODULE_MAIN.splitlines(keepends=True)
                lines = [l.replace("WHICH", "2" if i + 1 == line else "0") for i, l in enumerate(lines)]
                source = "".join(lines)
                where = f"  --> {position}"
                self.write("main.my", source, project)
                self.assertEqual(self.interpreter_position("main", project), where)
                for backend, binary in self.binaries("main", source, project):
                    with self.subTest(backend=backend):
                        proc = subprocess.run([binary], capture_output=True, text=True)
                        self.assertEqual((proc.stdout, proc.stderr, proc.returncode),
                                         ("2\n", f"runtime error: {message}\n{where}\n", 1))

    @linux_only("a non-blocking pipe (fcntl's O_NONBLOCK)")
    def test_no_output_is_lost_on_a_non_blocking_pipe(self):
        import fcntl
        expected = LINES * 101
        for backend, binary in self.binaries("writer", WRITER):
            with self.subTest(backend=backend):
                r, w = os.pipe()
                fcntl.fcntl(w, fcntl.F_SETFL, fcntl.fcntl(w, fcntl.F_GETFL) | os.O_NONBLOCK)
                proc = subprocess.Popen([binary], stdout=w)
                os.close(w)
                time.sleep(0.3)                 # let the pipe fill up
                got = 0
                with os.fdopen(r, "rb") as reader:
                    while chunk := reader.read(65536):
                        got += len(chunk)
                self.assertEqual(proc.wait(), 0)
                self.assertEqual(got, expected)


if __name__ == "__main__":
    unittest.main()
