"""Burn tests for the filesystem runtime (v0.5.4c, D29).

`std.fs.read_to_string` is exercised end-to-end: the committed `examples/readfile`
program (which also uses argv, the I/O streams, and exit) plus focused parity
programs are linked against the bundled stdlib and run through both the
interpreter and the native compiler, which must agree on stdout, stderr, and the
process exit status — including the errno-keyed `IoError` paths. (The
interpreter's answers are the retired Python interpreter's, recorded; MYLA-219.)

The directory functions (`list_dir`, `make_dir`, `make_dir_all`, `exists`,
`is_dir`, `is_file`; MYLA-88) are run in the self-hosted interpreter and the
self-hosted native backend, each in a fresh working directory; so is
`current_dir` (MYLA-98), also in a working directory that was removed. (They
ran in the Python interpreter and the Python native backend too until those
were retired, MYLA-219.)"""
import os
import shutil
import subprocess
import tempfile
import unittest

from ._native import (BUILD_TARGET,
    CAN_BUILD_NATIVE,
    EXE,
    ON_WINDOWS,
    SKIP_REASON,
    TEST_TARGET,
    assemble,
    linux_only,
    run_argv,
    target_flags,
    build_and_run_full,
    check_file,
    interpret_full,
    run_file_both_now,
    run_source_both_now,
    write_program,
)
from ._tools import STDLIB_ROOT, selfhost_tool

EXAMPLE = os.path.abspath(
    os.path.join(os.path.dirname(__file__), os.pardir, os.pardir,
                 "examples", "readfile", "main.my")
)
POEM = os.path.abspath(
    os.path.join(os.path.dirname(__file__), os.pardir, os.pardir,
                 "examples", "readfile", "poem.txt")
)
POEM_TEXT = "roses are red\nλ is a letter\n😀 is not\n"


def literal(path: str) -> str:
    """`path` as a Myla string literal holds it: on Windows with `/`, which
    Windows takes too (its `\\` would start an escape)."""
    return path.replace(os.sep, "/")


def _run_both(source: str, args=None):
    """Link/check `source`, run it through both backends with the same argv, and
    return the agreed (stdout, stderr, exit). Asserts the backends match."""
    if ON_WINDOWS:
        # the recorded answers name the files by their Linux paths (the
        # recording checkout's): on Windows today's interpreter is the oracle
        return run_source_both_now(source, args)
    argv0 = "prog"
    program_argv = [argv0, *(args or [])]
    with tempfile.TemporaryDirectory() as tmp:
        path = write_program(tmp, source)
        interp = interpret_full(check_file(path), argv=program_argv)
        native = build_and_run_full(check_file(path), args=args, argv0=argv0)
    assert interp == native, f"interpreter {interp!r} != native {native!r}"
    return interp


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestReadFileExample(unittest.TestCase):
    # The example's error causes changed with D129, so these are its own
    # expectations, not the retired toolchain's recorded answers.
    def test_echoes_the_file(self):
        self.assertEqual(run_file_both_now(EXAMPLE, [POEM]), (POEM_TEXT, "", 0))

    def test_missing_file(self):
        self.assertEqual(run_file_both_now(EXAMPLE, ["/no/such/file"]), ("", "no such file\n", 1))

    def test_a_directory(self):
        self.assertEqual(run_file_both_now(EXAMPLE, ["/"]), ("", "a directory, not a file\n", 1))

    def test_missing_argument(self):
        self.assertEqual(run_file_both_now(EXAMPLE, []), ("", "usage: readfile <path>\n", 2))


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestReadToStringParity(unittest.TestCase):
    def test_reads_committed_file(self):
        # The poem path is absolute, so it resolves the same for both backends.
        # Today's interpreter on every platform (not the recorded answer, which
        # predates D322's warning): its stderr must be empty, so no `Result`
        # is dropped here.
        out, err, code = run_source_both_now(
            "from std.io import write\n"
            "from std.fs import read_to_string, IoError\n"
            "fun main() {\n"
            f'    match read_to_string("{literal(POEM)}") {{\n'
            "        Ok(s) => { let _ = write(1, s) }  // stdout gone: no one to tell\n"
            '        Err(e) => { let _ = write(2, "err") }  // stderr gone: no one to tell\n'
            "    }\n"
            "}\n",
        )
        self.assertEqual((out, err, code), (POEM_TEXT, "", 0))

    def test_byte_length_parity(self):
        out, _, _ = _run_both(
            "from std.fs import read_to_string, IoError\n"
            "fun main() {\n"
            f'    match read_to_string("{literal(POEM)}") {{\n'
            "        Ok(s) => print(s.len()),\n"
            "        Err(e) => print(-1),\n"
            "    }\n"
            "}\n",
        )
        self.assertEqual(out, f"{len(POEM_TEXT.encode('utf-8'))}\n")

    def test_not_found_errno_parity(self):
        out, _, _ = run_source_both_now(
            "from std.io import println\n"
            "from std.fs import read_to_string, IoError\n"
            "fun describe(e: IoError) -> str {\n"
            "    return match e {\n"
            '        IoError.NotFound => "not-found",\n'
            '        IoError.PermissionDenied => "denied",\n'
            '        _ => "other",\n'
            "    }\n"
            "}\n"
            "fun main() {\n"
            '    match read_to_string("/definitely/not/here") {\n'
            '        Ok(s) => println("?"),\n'
            "        Err(e) => println(describe(e)),\n"
            "    }\n"
            "}\n",
        )
        self.assertEqual(out, "not-found\n")


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestWriteToFileParity(unittest.TestCase):
    def test_write_then_read_round_trip_parity(self):
        # Each backend writes the file then reads it back within its own run, so
        # a fixed path is safe; both must produce the same round-tripped output.
        path = literal(os.path.join(tempfile.gettempdir(), "myla_burn_wtf.txt"))
        out, err, code = run_source_both_now(
            "from std.io import write\n"
            "from std.fs import write_to_file, read_to_string, IoError\n"
            "fun main() {\n"
            f'    match write_to_file("{path}", "abc\\nλ done\\n") {{\n'
            '        Ok(()) => print("written"),\n'
            "        Err(e) => print(-1),\n"
            "    }\n"
            f'    match read_to_string("{path}") {{\n'
            "        Ok(s) => { let _ = write(1, s) },\n"
            '        Err(e) => { let _ = write(2, "read-fail") },\n'
            "    }\n"
            "}\n",
        )
        # `Ok(())` once written (D138), then the verbatim file content
        self.assertEqual((out, err, code), ("written\nabc\nλ done\n", "", 0))

    def test_write_to_missing_dir_errno_parity(self):
        out, _, _ = run_source_both_now(
            "from std.io import println\n"
            "from std.fs import write_to_file, IoError\n"
            "fun describe(e: IoError) -> str {\n"
            "    return match e {\n"
            '        IoError.NotFound => "not-found",\n'
            '        IoError.PermissionDenied => "denied",\n'
            '        _ => "other",\n'
            "    }\n"
            "}\n"
            "fun main() {\n"
            '    match write_to_file("/no/such/dir/out.txt", "x") {\n'
            '        Ok(n) => println("?"),\n'
            "        Err(e) => println(describe(e)),\n"
            "    }\n"
            "}\n",
        )
        self.assertEqual(out, "not-found\n")


    def test_directory_read_is_a_directory(self):
        # Opening a directory succeeds but reading it fails with EISDIR, which
        # is IoError.IsADirectory (D129) in both implementations.
        out, _, _ = run_source_both_now(
            "from std.fs import read_to_string, IoError\n"
            "fun code_of(e: IoError) -> int32 {\n"
            "    return match e {\n"
            "        IoError.IsADirectory => 21,\n"
            "        _ => -1,\n"
            "    }\n"
            "}\n"
            "fun main() {\n"
            '    match read_to_string("/") {\n'
            "        Ok(s) => print(-2),\n"
            "        Err(e) => print(code_of(e)),\n"
            "    }\n"
            "}\n",
        )
        self.assertEqual(out, "21\n")   # EISDIR on Linux


# Every directory function of `std.fs` on relative paths, so it can run in a
# fresh working directory (MYLA-88). It was shared with the unit tests of the
# retired Python toolchain; `DirectoryParity` runs it in both implementations.
FS_TOUR = """from std.io import println
from std.fs import list_dir, make_dir, make_dir_all, exists, is_dir, is_file, write_to_file, IoError

fun describe(e: IoError) -> str {
    return match e {
        IoError.NotFound => "not found"
        IoError.PermissionDenied => "permission denied"
        IoError.AlreadyExists => "already exists"
        IoError.NotADirectory => "not a directory"
        IoError.IsADirectory => "is a directory"
        IoError.NotEmpty => "not empty"
        IoError.Other(code) => format("errno {}", code)
        _ => "other"
    }
}

fun joined(names: [str]) -> str {
    var sb = StringBuilder()
    for n in names {
        if sb.len() > 0 { sb.append(",") }
        sb.append(n)
    }
    return sb.build()
}

fun show(label: str, r: Result<[str], IoError>) {
    match r {
        Ok(names) => { println(format("{}: {} [{}]", label, names.len(), joined(names))) },
        Err(e) => { println(format("{}: {}", label, describe(e))) },
    }
}

fun made(label: str, r: Result<(), IoError>) {
    match r {
        Ok(()) => { println(format("{}: ok", label)) },
        Err(e) => { println(format("{}: {}", label, describe(e))) },
    }
}

fun kind(path: str) {
    println(format("'{}': exists {} dir {} file {}", path, exists(path), is_dir(path), is_file(path)))
}

fun touch(path: str) {
    match write_to_file(path, path) {
        Ok(n) => {},
        Err(e) => { println(format("write {}: {}", path, describe(e))) },
    }
}

fun main() {
    show("empty", list_dir("."))
    made("make a", make_dir("a"))
    made("make a again", make_dir("a"))
    made("make in missing", make_dir("missing/b"))
    made("make all", make_dir_all("deep/er/est"))
    made("make all again", make_dir_all("deep/er/est"))
    made("make all trailing", make_dir_all("deep/er/est2/"))
    for name in ["zeta.txt", "Alpha", "beta", "λ.my", "_under", "10", "9", ".hidden", "a b"] {
        touch("a/" + name)
    }
    made("make sub", make_dir("a/sub"))
    show("a", list_dir("a"))
    show("a/", list_dir("a/"))
    show("deep", list_dir("deep/er"))
    show("file", list_dir("a/beta"))
    show("missing", list_dir("missing"))
    made("make all through a file", make_dir_all("a/beta/c"))
    made("make all over a file", make_dir_all("a/beta"))
    kind(".")
    kind("a")
    kind("a/beta")
    kind("a/sub/")
    kind("missing")
    kind("a/beta/x")
    kind("")
    made("make many", make_dir("many"))
    var i = 0
    while i < 300 {
        touch(format("many/entry-number-{}-with-a-longer-name.txt", i))
        i = i + 1
    }
    match list_dir("many") {
        Ok(names) => { println(format("many: {} first {} last {}", names.len(), names[0], names[names.len() - 1])) },
        Err(e) => { println(format("many: {}", describe(e))) },
    }
}
"""

FS_TOUR_OUTPUT = """empty: 0 []
make a: ok
make a again: already exists
make in missing: not found
make all: ok
make all again: ok
make all trailing: ok
make sub: ok
a: 10 [.hidden,10,9,Alpha,_under,a b,beta,sub,zeta.txt,λ.my]
a/: 10 [.hidden,10,9,Alpha,_under,a b,beta,sub,zeta.txt,λ.my]
deep: 2 [est,est2]
file: not a directory
missing: not found
make all through a file: not a directory
make all over a file: already exists
'.': exists true dir true file false
'a': exists true dir true file false
'a/beta': exists true dir false file true
'a/sub/': exists true dir true file false
'missing': exists false dir false file false
'a/beta/x': exists false dir false file false
'': exists false dir false file false
make many: ok
many: 300 first entry-number-0-with-a-longer-name.txt last entry-number-99-with-a-longer-name.txt
"""

# Prints the working directory twice: `current_dir`'s result, and whether it
# names a directory (MYLA-98). `DirectoryParity` runs it in both
# implementations, in a directory that exists and in one that was removed.
CWD_PROGRAM = """from std.io import println
from std.fs import current_dir, is_dir, IoError

fun main() {
    match current_dir() {
        Ok(d) => { println(format("{} {}", d, is_dir(d))) },
        Err(e) => {
            match e {
                IoError.NotFound => { println("not found") },
                IoError.PermissionDenied => { println("permission denied") },
                IoError.Other(code) => { println(format("errno {}", code)) },
                _ => { println("other") },
            }
        },
    }
}
"""


# A directory with many entries of every length from 1 to 255 bytes (the
# longest name Linux allows), so getdents64 fills its buffer many times and
# the native result grows several times over.
MANY = """from std.fs import list_dir
from std.io import println
fun main() {
    match list_dir("big") {
        Ok(names) => {
            var total = 0
            for n in names { total = total + n.len() }
            println(format("{} names, {} bytes", names.len(), total))
            for n in names { println(n) }
        },
        Err(e) => { println("error") },
    }
}
"""


# The same two directories listed 100 times each (MYLA-362): wasm32 kept a
# directory descriptor's readdir cookie in a slot of 64 that opening didn't
# reset, so under Node, which doesn't reuse descriptor numbers, the counts
# went from `6 3` to `0 0` after 32 rounds.
RELIST = """from std.fs import list_dir
from std.io import println

fun count(path: str) -> int {
    return match list_dir(path) {
        Ok(names) => names.len()
        Err(e) => -1
    }
}

fun main() {
    let a = count("a")
    let b = count("b")
    println(f"{a} {b}")
    var round = 1
    while round < 100 {
        let x = count("a")
        let y = count("b")
        if x != a || y != b {
            println(f"round {round + 1}: {x} {y}")
        }
        round += 1
    }
    println("done")
}
"""


# Symbolic links (MYLA-363) in the tree `test_symbolic_links` makes: `t/lf`
# names `f.txt`, `t/la` the directory `a`, `t/a/up` its parent (a loop) and
# `t/dangling` nothing; `t/secret` may not be read (mode 0). The metadata
# comes without opening anything (MYLA-378).
LINKS = """import std.fs as fs
import std.glob as glob
from std.fs import IoError

fun paths(r: Result<[str], IoError>) -> str {
    return match r {
        Ok(ps) => ps.join(" ")
        Err(e) => fs.io_error_name(e)
    }
}

fun main() {
    print(fs.is_symlink("t/lf"))
    print(fs.is_symlink("t/dangling"))
    print(fs.is_symlink("t/f.txt"))
    print(fs.is_symlink("t/a") || fs.is_symlink("t/missing"))
    print(fs.exists("t/dangling"))
    match fs.symlink_metadata("t/lf") {
        Ok(m) => print(m.is_symlink() && m.size == 5)
        Err(e) => print(fs.io_error_name(e))
    }
    match fs.metadata("t/lf") {
        Ok(m) => print(m.is_file() && m.size == 3 && m.modified_ns > 0)
        Err(e) => print(fs.io_error_name(e))
    }
    match fs.metadata("t/la") {
        Ok(m) => print(m.is_dir())
        Err(e) => print(fs.io_error_name(e))
    }
    match fs.metadata("t/dangling") {
        Ok(m) => print("there")
        Err(e) => print(fs.io_error_name(e))
    }
    match fs.metadata("t/secret") {
        // 0, or the 0o644 wasm32 makes up
        Ok(m) => print(m.is_file() && (m.permissions == 0 || m.permissions == 0o644))
        Err(e) => print(fs.io_error_name(e))
    }
    print(paths(glob.walk("t")))
    print(paths(glob.walk_with("t", true)))
    print(paths(glob.glob_in("t", "**")))
    print(paths(glob.glob_in("t", "la/*")))
    // a link that names nothing, named literally, and a file before `/**`:
    // what `walk` and `matches` find (MYLA-426)
    let all = match glob.walk("t") {
        Ok(ps) => ps
        Err(_) => []
    }
    for p in ["dangling", "dangling/**", "f.txt/**", "lf/**", "**/x.txt/**", "**/dangling/**"] {
        let got = paths(glob.glob_in("t", p))
        let want = all.filter((x) => glob.matches(p, x)).join(" ")
        print(f"{p}: {got} {got == want}")
    }
}
"""
LINKS_OUTPUT = """true
true
false
false
false
true
true
true
NotFound
true
a a/up a/x.txt dangling f.txt la lf secret
a a/up a/x.txt dangling f.txt la la/up la/x.txt lf secret
a a/up a/x.txt dangling f.txt la lf secret
la/up la/x.txt
dangling: dangling true
dangling/**: dangling true
f.txt/**: f.txt true
lf/**: lf true
**/x.txt/**: a/x.txt true
**/dangling/**: dangling true
"""

# Where links lead (MYLA-841), in the tree `test_where_links_lead` makes:
# `t/lf` names `f.txt`, `t/la` the directory `a`, `t/a/up` its parent,
# `t/abs` `t/f.txt` by its absolute path, `t/chain` the link `lf`, `t/back`
# `a/../f.txt`, `t/dangling` nothing and `t/loop` itself. A path is shown
# from the working directory (`./`), which `canonical` gives absolute.
WHERE_LINKS_LEAD = """import std.fs as fs
from std.fs import IoError

fun shown(r: Result<str, IoError>, cwd: str) -> str {
    return match r {
        Ok(p) => if p == cwd { "." } else if p.starts_with(cwd + "/") { "." + p[cwd.len():] } else { p }
        Err(e) => fs.io_error_name(e)
    }
}

fun main() {
    let cwd = match fs.current_dir() {
        Ok(d) => d
        Err(e) => "?"
    }
    for p in ["t/lf", "t/a/up", "t/abs", "t/chain", "t/dangling", "t/f.txt", "t/a", "t/missing"] {
        print(f"{p}: {shown(fs.read_link(p), cwd)}")
    }
    for p in ["t/lf", "t/la/x.txt", "t/la/up/lf", "t/a/up/la/up/f.txt", "t/abs", "t/chain", "t/back", "t/la/",
              "t/./la/../f.txt", "t/dangling", "t/loop", "t/lf/x", "t/missing/..", "/", "."] {
        print(f"{p} -> {shown(fs.canonical(p), cwd)}")
    }
    print(fs.canonical(cwd + "/t/la/up/lf") == fs.canonical("t/f.txt"))
}
"""
WHERE_LINKS_LEAD_OUTPUT = """t/lf: f.txt
t/a/up: ..
t/abs: ./t/f.txt
t/chain: lf
t/dangling: nothing
t/f.txt: InvalidInput
t/a: InvalidInput
t/missing: NotFound
t/lf -> ./t/f.txt
t/la/x.txt -> ./t/a/x.txt
t/la/up/lf -> ./t/f.txt
t/a/up/la/up/f.txt -> ./t/f.txt
t/abs -> ./t/f.txt
t/chain -> ./t/f.txt
t/back -> ./t/f.txt
t/la/ -> ./t/a
t/./la/../f.txt -> ./t/f.txt
t/dangling -> NotFound
t/loop -> Other(40)
t/lf/x -> NotADirectory
t/missing/.. -> NotFound
/ -> /
. -> .
true
"""


def where_links_lead_on_windows(drive: str) -> tuple[str, str]:
    """WHERE_LINKS_LEAD and its output on Windows itself (MYLA-926), where a
    path `canonical` gives is Windows' own (`\\`, the drive's root for `/`,
    as `current_dir` gives it), and what `read_link` gives as the link holds
    it (test_windows' WINDOWS_LINKS, the Windows runner's `files/links`)."""
    old = 'p.starts_with(cwd + "/")'
    assert old in WHERE_LINKS_LEAD
    source = WHERE_LINKS_LEAD.replace(old, 'p.starts_with(cwd + "\\\\")')
    lines = []
    for line in WHERE_LINKS_LEAD_OUTPUT.splitlines(True):
        for mark in (" -> ./", ": ./"):
            if mark in line:
                head, tail = line.split(mark, 1)
                line = head + mark[:-1] + "\\" + tail.replace("/", "\\")
        lines.append(line)
    want = "".join(lines).replace("/ -> /\n", f"/ -> {drive}\\\n")
    return source, want


# Opens that don't wait and don't follow a link at the end (MYLA-842), in
# the tree `test_opens_that_neither_wait_nor_follow` makes: `t/fifo` a FIFO
# nobody writes to, `t/lf` a link to `f.txt`, `t/la` one to the directory
# `a`. A FIFO opened without waiting opens at once, a link at the end is
# ELOOP's `Other(40)`, one before the end is followed.
NEITHER_WAIT_NOR_FOLLOW = """import std.fs as fs
import std.bytes as bytes
from std.fs import IoError, File

fun shown(r: Result<File, IoError>) -> str {
    return match r {
        Ok(f) => {
            var g = f
            let what = match g.metadata() {
                Ok(m) => if m.is_file() { match g.read(10) { Ok(b) => f"a file: {bytes.to_str(b)}", Err(e) => fs.io_error_name(e) } } else { "not a file" }
                Err(e) => fs.io_error_name(e)
            }
            let c = g.close()
            what
        }
        Err(e) => fs.io_error_name(e)
    }
}

fun main() {
    let o = fs.options().read(true)
    print(shown(o.nonblocking(true).open("t/fifo")))
    print(shown(o.no_follow(true).open("t/lf")))
    print(shown(o.no_follow(true).open("t/la/x.txt")))
    print(shown(o.no_follow(true).nonblocking(true).open("t/f.txt")))
    print(shown(o.open("t/lf")))
    print(shown(o.no_follow(true).open("t/missing")))
}
"""
NEITHER_WAIT_NOR_FOLLOW_OUTPUT = """not a file
Other(40)
a file: x
a file: abc
a file: abc
NotFound
"""

# Seeks past the ends of an offset (MYLA-426): a sum past int64's range or
# below 0 is EINVAL and leaves the cursor; past the end is allowed and a
# write there leaves a hole. Node's WASI shim lost precision and moved the
# cursor on a failure, and wasm32 read an offset past 2^63 as an errno.
SEEK_EDGES = """import std.fs as fs
from std.io import SeekFrom, Seek, Write, Read
import std.bytes as bytes

fun show(what: str, r: Result<int64, fs.IoError>) {
    match r {
        Ok(p) => print(f"{what}: {p}")
        Err(e) => print(f"{what}: {fs.io_error_name(e)}")
    }
}

fun main() {
    let w = fs.write_to_file("f", "hello")
    var f = match fs.options().read(true).write(true).open("f") {
        Ok(f) => f
        Err(e) => panic(f"{e}")
    }
    show("start 3", f.seek(SeekFrom.Start(3)))
    show("current -10", f.seek(SeekFrom.Current(-10)))
    show("end -6", f.seek(SeekFrom.End(-6)))
    show("start -1", f.seek(SeekFrom.Start(-1)))
    show("current max", f.seek(SeekFrom.Current(9223372036854775807)))
    show("end max", f.seek(SeekFrom.End(9223372036854775807)))
    show("start min", f.seek(SeekFrom.Start(-9223372036854775807 - 1)))
    show("current min", f.seek(SeekFrom.Current(-9223372036854775807 - 1)))
    show("still", f.seek(SeekFrom.Current(0)))
    show("end -2", f.seek(SeekFrom.End(-2)))
    show("end 10", f.seek(SeekFrom.End(10)))
    match f.write(bytes.from_str("x")) {
        Ok(n) => print(f"wrote {n}")
        Err(e) => print(f"write: {e}")
    }
    show("length", f.seek(SeekFrom.End(0)))
    show("start 0", f.seek(SeekFrom.Start(0)))
    match f.read(100) {
        Ok(b) => print(f"read {b.len()}, {b[5]} {b[14]} {b[15]}")
        Err(e) => print(f"read: {e}")
    }
    let c = f.close()
}
"""
SEEK_EDGES_OUTPUT = """start 3: 3
current -10: InvalidInput
end -6: InvalidInput
start -1: InvalidInput
current max: InvalidInput
end max: InvalidInput
start min: InvalidInput
current min: InvalidInput
still: 3
end -2: 3
end 10: 15
wrote 1
length: 16
start 0: 0
read 16, 0 0 120
"""

# Errors past the common causes keep their own numbers on every target
# (MYLA-426): wasm32 gave EIO (Other(5)) for every errno its table didn't
# know, and Node's shim did for every error it didn't name.
ERRNOS = """import std.fs as fs

fun name(r: Result<fs.Metadata, fs.IoError>) -> str {
    return match r {
        Ok(_) => "Ok"
        Err(e) => fs.io_error_name(e)
    }
}

fun main() {
    print("a loop: " + name(fs.metadata("t/loop")))
    print("a long name: " + name(fs.metadata("t/" + "n".repeat(300))))
    print("not there: " + name(fs.metadata("t/nothing")))
}
"""
ERRNOS_OUTPUT = """a loop: Other(40)
a long name: Other(36)
not there: NotFound
"""
# Windows' own codes (MYLA-716): CANT_RESOLVE_FILENAME, which Wine gives a
# loop of links, and FILENAME_EXCED_RANGE
ERRNOS_OUTPUT_WINDOWS = """a loop: Other(1921)
a long name: Other(206)
not there: NotFound
"""

# A device's kind (MYLA-716): wasm32 gave WASI's character and block devices
# and sockets `Other`, as its made-up modes had; they are what Linux calls
# them.
DEVICE_KIND = """import std.fs as fs

fun main() {
    match fs.metadata("/dev/null") {
        Ok(m) => print(match m.kind {
            CharDevice => "/dev/null: a character device"
            Other => "/dev/null: other"
            _ => "/dev/null: something else"
        })
        Err(e) => print(f"/dev/null: {e}")
    }
    // a Unix socket's (D254: under Node's host too, MYLA-798)
    match fs.metadata("sock") {
        Ok(m) => print(match m.kind {
            Socket => "sock: a socket"
            _ => "sock: something else"
        })
        Err(e) => print(f"sock: {e}")
    }
}
"""

# Removing and renaming (MYLA-96): files, empty and full directories, a
# tree holding a symbolic link to a directory outside it (removed, not
# followed), and the errors.
REMOVE_TOUR = """from std.fs import write_to_file, make_dir, remove_file, remove_dir, remove_dir_all, rename, exists, IoError
from std.io import println
fun code(r: Result<(), IoError>) -> str {
    return match r {
        Ok(()) => "ok"
        Err(e) => match e {
            IoError.NotFound => "not found"
            IoError.PermissionDenied => "denied"
            IoError.IsADirectory => "is a directory"
            IoError.NotEmpty => "not empty"
            IoError.Other(c) => format("errno {}", c)
            _ => "other"
        }
    }
}
fun main() {
    write_to_file("a.txt", "hello")
    println(code(rename("a.txt", "b.txt")))
    let a = exists("a.txt")
    let b = exists("b.txt")
    println(format("{} {}", a, b))
    println(code(remove_file("b.txt")))
    println(code(remove_file("b.txt")))
    make_dir("d")
    println(code(remove_file("d")))
    write_to_file("d/f", "x")
    println(code(remove_dir("d")))
    println(code(remove_dir_all("tree")))
    print(exists("tree"))
    print(exists("outside/keep"))
    println(code(remove_dir_all("missing")))
    println(code(remove_dir_all("d")))
    print(exists("d"))
    println(code(rename("nothere", "x")))
    make_dir("e")
    println(code(remove_dir("e")))
}
"""
REMOVE_TOUR_OUTPUT = "ok\nfalse true\nok\nnot found\nis a directory\nnot empty\nok\nfalse\ntrue\nnot found\nok\nfalse\nnot found\nok\n"


# A path with a NUL byte names nothing (the review of 2026-11-06, R7: the
# kernel read it up to the NUL, so "q\u{0}zzz" wrote "q"): every entry point
# fails with `InvalidInput` and touches no file.
NUL_PATHS = """from std.fs import write_to_file, read_to_string, make_dir, remove_file, remove_dir, rename, exists, list_dir, IoError
fun cause(e: IoError) -> str {
    return match e {
        IoError.InvalidInput => "invalid input",
        IoError.NotFound => "not found",
        _ => "other",
    }
}
fun unit(r: Result<(), IoError>) -> str {
    return match r {
        Ok(()) => "ok",
        Err(e) => cause(e),
    }
}
fun main() {
    print(unit(write_to_file("q\\u{0}zzz", "x")))
    print(exists("q"))
    print(unit(write_to_file("q", "kept")))
    print(match read_to_string("q\\u{0}other") {
        Ok(s) => s,
        Err(e) => cause(e),
    })
    print(unit(make_dir("d\\u{0}")))
    print(unit(remove_file("q\\u{0}")))
    print(unit(rename("q", "r\\u{0}s")))
    print(unit(rename("q\\u{0}", "r")))
    print(unit(remove_dir("q\\u{0}")))
    print(exists("q\\u{0}"))
    print(match list_dir(".\\u{0}") {
        Ok(names) => "listed",
        Err(e) => cause(e),
    })
    print(match read_to_string("q") {
        Ok(s) => s,
        Err(e) => cause(e),
    })
}
"""
NUL_PATHS_OUTPUT = ("invalid input\nfalse\nok\ninvalid input\ninvalid input\ninvalid input\ninvalid input\ninvalid input\n"
                    "invalid input\nfalse\ninvalid input\nkept\n")


def prepare_tree(work: str) -> None:
    """`tree/` with files, nested directories and a link to `outside/`
    (none for Windows under Wine: Wine shows a Unix link as what it names, a
    directory or nothing, so `remove_dir_all` would go into it; the links
    are Windows' reparse points, MYLA-704, which Windows itself makes,
    MYLA-926)."""
    os.makedirs(os.path.join(work, "tree", "sub", "deeper"))
    os.makedirs(os.path.join(work, "outside"))
    for rel in ("tree/one", "tree/sub/two", "tree/sub/deeper/three", "outside/keep"):
        with open(os.path.join(work, rel), "w") as fh:
            fh.write(rel)
    if BUILD_TARGET != "x86_64-windows" or ON_WINDOWS:
        os.symlink(os.path.join(work, "outside"), os.path.join(work, "tree", "link"), target_is_directory=True)
        os.symlink("nowhere", os.path.join(work, "tree", "sub", "dangling"))


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class IoErrorCauses(unittest.TestCase):
    """Each portable cause of an `IoError` (D129, MYLA-190), made to happen
    for real, named the same by the interpreter and native code."""

    def test_the_causes(self):
        with tempfile.TemporaryDirectory() as tmp:
            out, err, code = run_source_both_now(
                "from std.fs import IoError, make_dir, remove_file, remove_dir, write_to_file, read_to_string\n"
                "fun cause(r: Result<(), IoError>) -> str {\n"
                "    return match r {\n"
                '        Ok(()) => "ok",\n'
                '        Err(IoError.NotFound) => "not found",\n'
                '        Err(IoError.PermissionDenied) => "permission denied",\n'
                '        Err(IoError.AlreadyExists) => "already exists",\n'
                '        Err(IoError.NotADirectory) => "not a directory",\n'
                '        Err(IoError.IsADirectory) => "is a directory",\n'
                '        Err(IoError.NotEmpty) => "not empty",\n'
                '        Err(IoError.Interrupted) => "interrupted",\n'
                '        Err(IoError.Cancelled) => "cancelled",\n'
                '        Err(IoError.Unsupported) => "unsupported",\n'
                '        Err(IoError.BrokenPipe) => "broken pipe",\n'
                '        Err(IoError.InvalidInput) => "invalid input",\n'
                '        Err(IoError.Other(c)) => f"other {c}",\n'
                '        Err(_) => "a network cause",\n'
                "    }\n"
                "}\n"
                "fun main() {\n"
                f'    let d = "{literal(tmp)}/d"\n'
                "    print(cause(make_dir(d)))\n"
                "    print(cause(make_dir(d)))\n"
                "    print(cause(remove_file(d)))\n"
                '    print(cause(write_to_file(d + "/f", "x")))\n'
                "    print(cause(remove_dir(d)))\n"
                '    print(cause(make_dir(d + "/f/g")))\n'
                '    print(cause(make_dir(d + "/no/such")))\n'
                '    print(cause(remove_file(d + "/f")))\n'
                "    print(cause(remove_dir(d)))\n"
                "}\n",
            )
        self.assertEqual((out, err, code), ("ok\nalready exists\nis a directory\nok\nnot empty\nnot a directory\n"
                                            "not found\nok\nok\n", "", 0))


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class IoErrorModule(unittest.TestCase):
    """`IoError` is std.ioerror's (MYLA-432): std.io no longer imports std.fs
    for it, and std.fs re-exports it with `from_errno` and `io_error_name`,
    so the old names are the same type."""

    def test_std_io_reads_no_fs(self):
        # a library whose std.fs doesn't even parse: a program importing
        # std.io alone (or std.process, std.data.csv) never reads it
        myla = selfhost_tool("main")
        with tempfile.TemporaryDirectory() as tmp:
            lib = os.path.join(tmp, "lib")
            shutil.copytree(STDLIB_ROOT, lib)
            with open(os.path.join(lib, "std", "fs.my"), "w") as fh:
                fh.write("pub fun broken( {\n")
            for module, use in [("from std.io import println", 'println("hi")'),
                                ("import std.process as process", "print(process.args().len() > 0)"),
                                ("import std.data.csv as csv", "print(csv.parse(\"a\").is_ok())")]:
                path = write_program(tmp, f"{module}\n\nfun main() {{\n    {use}\n}}\n")
                proc = subprocess.run([myla, "check", path, "--stdlib", lib], capture_output=True, text=True)
                self.assertEqual((proc.stderr, proc.returncode), ("", 0), module)
            path = write_program(tmp, "import std.fs as fs\n\nfun main() {\n    print(fs.exists(\"/\"))\n}\n")
            proc = subprocess.run([myla, "check", path, "--stdlib", lib], capture_output=True, text=True)
            self.assertIn("parse error", proc.stderr)

    def test_the_old_names_are_the_same_type(self):
        out = run_source_both_now(
            "import std.fs as fs\n"
            "from std.fs import IoError, from_errno, io_error_name\n"
            "import std.ioerror as ioerror\n"
            "fun name(e: fs.IoError) -> str {\n"
            "    return io_error_name(e)\n"
            "}\n"
            "fun main() {\n"
            "    let e: ioerror.IoError = from_errno(2)\n"
            "    let f: IoError = ioerror.from_errno(17)\n"
            "    print(name(e) + \" \" + name(f) + \" \" + fs.io_error_name(fs.from_errno(5)))\n"
            "    print(f\"{f}\")\n"
            "    match fs.read_to_string(\"/no/such/file\") {\n"
            "        Ok(s) => print(s),\n"
            "        Err(IoError.NotFound) => print(\"missing\"),\n"
            "        Err(x) => print(x.message()),\n"
            "    }\n"
            "}\n",
        )
        self.assertEqual(out, ("NotFound AlreadyExists Other(5)\nalready exists (AlreadyExists)\nmissing\n", "", 0))


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class DirectoryParity(unittest.TestCase):
    """The same program, in a fresh working directory, prints the same in the
    self-hosted interpreter and the self-hosted native backend (MYLA-88)."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.interp = selfhost_tool("interp_main")
        cls.gen = selfhost_tool("gen_main")
        cls.tmp = tempfile.TemporaryDirectory()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp.cleanup()

    def commands(self, name: str, source: str) -> dict[str, list[str]]:
        """The command that runs `source` in each implementation."""
        d = os.path.join(self.tmp.name, name)
        os.makedirs(d)
        path = os.path.join(d, "main.my")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(source)
        asm = subprocess.run([self.gen, path, STDLIB_ROOT, *target_flags()],
                             capture_output=True, text=True, check=True)
        sh_native = os.path.join(d, "sh_native" + EXE)
        with open(sh_native + ".s", "w", encoding="utf-8") as fh:
            fh.write(asm.stdout)
        assemble(sh_native + ".s", sh_native)
        return {
            "self-hosted interpreter": [self.interp, path, STDLIB_ROOT],
            "self-hosted native": run_argv(sh_native, sh_native)[0],
        }

    def work_dir(self, name: str, impl: str) -> str:
        """The working directory `run_all` gives the implementation `impl`."""
        return os.path.join(self.tmp.name, name, impl.replace(" ", "-"))

    def run_all(self, name: str, source: str, prepare=None, wrap=None) -> dict[str, tuple[str, str, int]]:
        """Run `source` in each implementation, each in its own empty working
        directory (filled by `prepare(dir)` first; the command is `wrap(argv)`
        if given)."""
        results = {}
        for impl, argv in self.commands(name, source).items():
            work = self.work_dir(name, impl)
            os.makedirs(work)
            if prepare is not None:
                prepare(work)
            if wrap is not None:
                argv = wrap(argv)
            proc = subprocess.run(argv, cwd=work, capture_output=True, timeout=120)
            results[impl] = (proc.stdout.decode(), proc.stderr.decode(), proc.returncode)
        return results

    def test_tour(self) -> None:
        for impl, result in self.run_all("tour", FS_TOUR).items():
            with self.subTest(implementation=impl):
                self.assertEqual(result, (FS_TOUR_OUTPUT, "", 0))

    def test_current_dir(self) -> None:
        for impl, result in self.run_all("cwd", CWD_PROGRAM).items():
            with self.subTest(implementation=impl):
                if ON_WINDOWS:
                    # the directory as it was given, as Windows names it
                    # (realpath would spell out a short name, RUNNER~1)
                    work = os.path.abspath(self.work_dir("cwd", impl))
                else:
                    work = os.path.realpath(self.work_dir("cwd", impl))
                if BUILD_TARGET == "x86_64-windows" and impl.endswith("native") and not ON_WINDOWS:
                    # Windows' own path: Wine's drive Z: is the root
                    work = "Z:" + work.replace("/", "\\")
                self.assertEqual(result, (f"{work} true\n", "", 0))

    @linux_only("Windows can't remove a working directory")
    def test_current_dir_removed(self) -> None:
        # The program starts in a directory that was removed: getcwd fails
        # with ENOENT.
        def wrap(argv: list[str]) -> list[str]:
            return ["sh", "-c", 'mkdir gone && cd gone && rmdir ../gone && exec "$@"', "sh", *argv]

        for impl, result in self.run_all("cwd-removed", CWD_PROGRAM, wrap=wrap).items():
            with self.subTest(implementation=impl):
                self.assertEqual(result, ("not found\n", "", 0))

    def test_remove_and_rename(self) -> None:
        for impl, result in self.run_all("remove", REMOVE_TOUR, prepare_tree).items():
            with self.subTest(implementation=impl):
                self.assertEqual(result, (REMOVE_TOUR_OUTPUT, "", 0))

    def test_a_nul_byte_in_a_path(self) -> None:
        # not "nul": that names Windows' null device in every directory
        for impl, result in self.run_all("nul-byte", NUL_PATHS).items():
            with self.subTest(implementation=impl):
                self.assertEqual(result, (NUL_PATHS_OUTPUT, "", 0))
                self.assertEqual(sorted(os.listdir(self.work_dir("nul-byte", impl))), ["q"])

    def test_seeks_past_the_ends(self) -> None:
        for impl, result in self.run_all("seek_edges", SEEK_EDGES).items():
            with self.subTest(implementation=impl):
                self.assertEqual(result, (SEEK_EDGES_OUTPUT, "", 0))

    def test_errors_keep_their_numbers(self) -> None:
        def prepare(work: str) -> None:
            os.makedirs(os.path.join(work, "t"))
            os.symlink("loop", os.path.join(work, "t", "loop"))

        for impl, result in self.run_all("errnos", ERRNOS, prepare).items():
            with self.subTest(implementation=impl):
                want = ERRNOS_OUTPUT
                # (on Windows itself the interpreter is a Windows program too)
                if BUILD_TARGET == "x86_64-windows" and (impl.endswith("native") or ON_WINDOWS):
                    want = ERRNOS_OUTPUT_WINDOWS
                self.assertEqual(result, (want, "", 0))

    def test_a_device_s_kind(self) -> None:
        if BUILD_TARGET == "x86_64-windows":
            self.skipTest("Windows has no /dev/null")
        def prepare(work: str) -> None:
            import socket
            with socket.socket(socket.AF_UNIX) as s:
                s.bind(os.path.join(work, "sock"))

        for impl, result in self.run_all("device", DEVICE_KIND, prepare).items():
            with self.subTest(implementation=impl):
                self.assertEqual(result, ("/dev/null: a character device\nsock: a socket\n", "", 0))

    def test_symbolic_links(self) -> None:
        # MYLA-363: a link's own kind, and walks that don't follow links (or
        # do, but not round a loop); MYLA-378: metadata without opening
        def prepare(work: str) -> None:
            t = os.path.join(work, "t")
            os.makedirs(os.path.join(t, "a"))
            with open(os.path.join(t, "f.txt"), "w") as fh:
                fh.write("abc")
            open(os.path.join(t, "a", "x.txt"), "w").close()
            os.symlink("f.txt", os.path.join(t, "lf"))
            os.symlink("a", os.path.join(t, "la"))
            os.symlink("..", os.path.join(t, "a", "up"))
            os.symlink("nothing", os.path.join(t, "dangling"))
            open(os.path.join(t, "secret"), "w").close()
            os.chmod(os.path.join(t, "secret"), 0)

        source = LINKS
        if ON_WINDOWS:
            # Windows' own (MYLA-926): a link's size is its file's, 0 (Linux
            # gives the length of what it names), and a mode 0 is the
            # read-only attribute, 0o444 (D218)
            source = source.replace("m.size == 5", "m.size == 0").replace("m.permissions == 0o644",
                                                                          "m.permissions == 0o444")
        for impl, result in self.run_all("links", source, prepare).items():
            with self.subTest(implementation=impl):
                self.assertEqual(result, (LINKS_OUTPUT, "", 0))

    def test_where_links_lead(self) -> None:
        # MYLA-841: what a link holds (`read_link`) and where a path leads
        # through links (`canonical`); the working directory is link-free,
        # as getcwd gives it
        def prepare(work: str) -> None:
            t = os.path.join(work, "t")
            os.makedirs(os.path.join(t, "a"))
            with open(os.path.join(t, "f.txt"), "w") as fh:
                fh.write("abc")
            open(os.path.join(t, "a", "x.txt"), "w").close()
            os.symlink("f.txt", os.path.join(t, "lf"))
            os.symlink("a", os.path.join(t, "la"))
            os.symlink("..", os.path.join(t, "a", "up"))
            # (on Windows the working directory as it was given: realpath
            # would spell out a short name, RUNNER~1, which isn't the cwd's)
            here = os.path.abspath(work) if ON_WINDOWS else os.path.realpath(work)
            os.symlink(os.path.join(here, "t", "f.txt"), os.path.join(t, "abs"))
            os.symlink("lf", os.path.join(t, "chain"))
            os.symlink("a/../f.txt", os.path.join(t, "back"))
            os.symlink("nothing", os.path.join(t, "dangling"))
            os.symlink("loop", os.path.join(t, "loop"))

        source, want = WHERE_LINKS_LEAD, WHERE_LINKS_LEAD_OUTPUT
        if ON_WINDOWS:
            source, want = where_links_lead_on_windows(self.work_dir("where", "x")[:2])
        for impl, result in self.run_all("where", source, prepare).items():
            with self.subTest(implementation=impl):
                self.assertEqual(result, (want, "", 0))

    def test_opens_that_neither_wait_nor_follow(self) -> None:
        # MYLA-842: `OpenOptions.nonblocking` and `no_follow`
        def prepare(work: str) -> None:
            t = os.path.join(work, "t")
            os.makedirs(os.path.join(t, "a"))
            with open(os.path.join(t, "f.txt"), "w") as fh:
                fh.write("abc")
            with open(os.path.join(t, "a", "x.txt"), "w") as fh:
                fh.write("x")
            if not ON_WINDOWS:
                os.mkfifo(os.path.join(t, "fifo"))
            os.symlink("f.txt", os.path.join(t, "lf"))
            os.symlink("a", os.path.join(t, "la"))

        source, want = NEITHER_WAIT_NOR_FOLLOW, NEITHER_WAIT_NOR_FOLLOW_OUTPUT
        if ON_WINDOWS:
            # Windows has no FIFOs: the rest, the links, as on Linux
            fifo = '    print(shown(o.nonblocking(true).open("t/fifo")))\n'
            self.assertIn(fifo, source)
            source, want = source.replace(fifo, ""), want.removeprefix("not a file\n")
        for impl, result in self.run_all("open_bits", source, prepare).items():
            with self.subTest(implementation=impl):
                self.assertEqual(result, (want, "", 0))

    def test_many_long_names(self) -> None:
        names = [f"{i:03d}" + "x" * (i - 3) if i >= 3 else "n" * i for i in range(1, 256)]
        names += [f"short-{i}" for i in range(400)]

        def prepare(work: str) -> None:
            os.makedirs(os.path.join(work, "big"))
            for n in names:
                open(os.path.join(work, "big", n), "w").close()

        ordered = sorted(names, key=str.encode)
        expected = (f"{len(names)} names, {sum(map(len, names))} bytes\n"
                    + "".join(n + "\n" for n in ordered))
        for impl, result in self.run_all("many", MANY, prepare).items():
            with self.subTest(implementation=impl):
                self.assertEqual(result, (expected, "", 0))


    def test_the_same_directories_listed_again(self) -> None:
        # MYLA-362: each of 100 listings of the same directories gives the
        # same count (wasm32 gave short lists after 64 directory opens)
        def prepare(work: str) -> None:
            for d, n in (("a", 6), ("b", 3)):
                os.makedirs(os.path.join(work, d))
                for i in range(n):
                    open(os.path.join(work, d, f"f{i}"), "w").close()

        for impl, result in self.run_all("relist", RELIST, prepare).items():
            with self.subTest(implementation=impl):
                self.assertEqual(result, ("6 3\ndone\n", "", 0))

if __name__ == "__main__":
    unittest.main()
