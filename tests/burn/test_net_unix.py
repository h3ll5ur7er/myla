"""Burn test: Unix-domain stream sockets of `std.net` (MYLA-984).

- an echo between two tasks of one program over a path, on the reactor
  (`unix_listen`, `accept_async`, `unix_connect_async`, `read_async`,
  `write_async`), then the blocking forms, and a name in Linux's abstract
  namespace (a leading NUL);
- errors: a path nobody made (`NotFound`), one already bound (`AddrInUse`),
  a socket file nobody listens on any more (`ConnectionRefused`), a path too
  long for `sockaddr_un` (`InvalidInput`);
- the other side another program's: a Python server and client on the same
  path, so the bytes cross a real `AF_UNIX` socket both ways.

Each program runs in the self-hosted interpreter and built for the test's
target, which must agree. No new primitive is involved: the path crosses the
`__sock_*` primitives as std.platform's address record of family 1. On Windows
and wasm32 every operation is `Unsupported` (`UnixOnWasm`)."""
import os
import socket
import tempfile
import threading
import unittest

from ._native import (
    CAN_BUILD_NATIVE,
    ON_WINDOWS,
    SKIP_REASON,
    TEST_TARGET,
    Program,
    build_and_run_full,
    selfhost_run,
    write_program,
)

PRELUDE = """from std.fs import IoError
import std.bytes as bytes
import std.io as io
import std.net as net
import std.process as process
from std.net import UnixListener, UnixStream, Shutdown

fun cause(e: IoError) -> str {
    return match e {
        IoError.ConnectionRefused => "ConnectionRefused"
        IoError.AddrInUse => "AddrInUse"
        IoError.NotFound => "NotFound"
        IoError.Unsupported => "Unsupported"
        IoError.InvalidInput => "InvalidInput"
        IoError.Cancelled => "Cancelled"
        IoError.Other(code) => f"Other({code})"
        _ => "another error"
    }
}

"""

ECHO = PRELUDE + """import std.task as task
import std.fs as fs

// One connection served: what it sent, upper-cased, sent back.
async fun serve(l: UnixListener) -> str {
    var s = match await l.accept_async() {
        Ok(s) => s
        Err(e) => { return f"accept: {cause(e)}" }
    }
    var got = ""
    while true {
        let chunk = match await s.read_async(4096) {
            Ok(c) => c
            Err(e) => { return f"read: {cause(e)}" }
        }
        if chunk.len() == 0 {
            break
        }
        got = got + bytes.to_str(chunk)
    }
    let sent = await s.write_async(bytes.from_str(got.to_upper()))
    let c = s.close()
    return f"served {got.len()} bytes"
}

async fun exchange(path: str, text: str) -> str {
    var c = match await net.unix_connect_async(path) {
        Ok(c) => c
        Err(e) => { return f"connect: {cause(e)}" }
    }
    let w = await c.write_async(bytes.from_str(text))
    match c.shutdown(Shutdown.Write) {
        Ok(()) => {}
        Err(e) => { return f"shutdown: {cause(e)}" }
    }
    var back = ""
    while true {
        let chunk = match await c.read_async(4096) {
            Ok(b) => b
            Err(e) => { return f"read: {cause(e)}" }
        }
        if chunk.len() == 0 {
            break
        }
        back = back + bytes.to_str(chunk)
    }
    let gone = c.close()
    return back
}

fun listen_at(path: str) -> UnixListener {
    return match net.unix_listen(path) {
        Ok(l) => l
        Err(e) => panic(f"listen: {cause(e)}")
    }
}

#main
async fun main() {
    let dir = process.args()[1]
    let path = dir + "/echo.sock"

    // tasks on the reactor
    var l = listen_at(path)
    print(l.path() == path)
    async let served = serve(l)
    print(await exchange(path, "hello over a unix socket"))
    print(await served)

    // the blocking forms: the connection waits in the listener's queue
    var c = match net.unix_connect(path) {
        Ok(c) => c
        Err(e) => panic(f"connect: {cause(e)}")
    }
    print(c.peer_path() == path)
    var s = match l.accept() {
        Ok(s) => s
        Err(e) => panic(f"accept: {cause(e)}")
    }
    let w = c.write(bytes.from_str("ping"))
    match s.read(16) {
        Ok(b) => print(bytes.to_str(b))
        Err(e) => print(cause(e))
    }
    let w2 = s.write(bytes.from_str("pong"))
    match c.read(16) {
        Ok(b) => print(bytes.to_str(b))
        Err(e) => print(cause(e))
    }
    // lines, in a task and blocking, through one reader (MYLA-2496)
    let w3 = s.write(bytes.from_str("a line\\nanother\\n"))
    var lines = io.buffered(c)
    for r in [await lines.read_line_async(), lines.read_line()] {
        match r {
            Ok(Some(text)) => print(text)
            _ => print("no line")
        }
    }
    let c1 = s.close()
    match c.read(16) {
        Ok(b) => print(f"end: {b.len()}")
        Err(e) => print(cause(e))
    }
    let c2 = c.close()
    match c.close() {
        Ok(()) => print("closed twice")
        Err(e) => print(f"second close: {cause(e)}")
    }

    // errors
    match net.unix_listen(path) {
        Ok(_) => print("bound twice")
        Err(e) => print(f"again: {cause(e)}")
    }
    match l.close() {
        Ok(()) => print("listener closed")
        Err(e) => print(cause(e))
    }
    match net.unix_connect(path) {
        Ok(_) => print("connected to nobody")
        Err(e) => print(f"stale: {cause(e)}")
    }
    match net.unix_connect(dir + "/nobody.sock") {
        Ok(_) => print("connected to nothing")
        Err(e) => print(f"missing: {cause(e)}")
    }
    match net.unix_connect(dir + "/" + "x".repeat(120)) {
        Ok(_) => print("connected to a long path")
        Err(e) => print(f"long: {cause(e)}")
    }
    match net.unix_listen("") {
        Ok(_) => print("bound to nothing")
        Err(e) => print(f"empty: {cause(e)}")
    }

    // Linux's abstract namespace: no file, gone with the socket
    let name = "\\0myla-test" + path
    var a = listen_at(name)
    async let abs = serve(a)
    print(await exchange(name, "abstract"))
    print(await abs)
    let ac = a.close()
    match net.unix_connect(name) {
        Ok(_) => print("abstract outlived its socket")
        Err(e) => print(f"abstract gone: {cause(e)}")
    }

    // the listener's file stayed
    print(fs.exists(path))
    match fs.remove_file(path) {
        Ok(()) => print("removed")
        Err(e) => print(cause(e))
    }
}
"""
ECHO_OUT = """true
HELLO OVER A UNIX SOCKET
served 24 bytes
true
ping
pong
a line
another
end: 0
second close: Other(9)
again: AddrInUse
listener closed
stale: ConnectionRefused
missing: NotFound
long: InvalidInput
empty: InvalidInput
ABSTRACT
served 8 bytes
abstract gone: ConnectionRefused
true
removed
"""

# The other side a Python program's: the Myla client connects to Python's
# server and gets its greeting, then listens for Python's client.
PEER = PRELUDE + """fun main() {
    let path = process.args()[1]
    var c = match net.unix_connect(path) {
        Ok(c) => c
        Err(e) => panic(f"connect: {cause(e)}")
    }
    let w = c.write(bytes.from_str("from myla"))
    match c.read(64) {
        Ok(b) => print(bytes.to_str(b))
        Err(e) => print(cause(e))
    }
    let gone = c.close()
    var l = match net.unix_listen(path + ".2") {
        Ok(l) => l
        Err(e) => panic(f"listen: {cause(e)}")
    }
    print("listening")
    var s = match l.accept() {
        Ok(s) => s
        Err(e) => panic(f"accept: {cause(e)}")
    }
    match s.read(64) {
        Ok(b) => print(bytes.to_str(b))
        Err(e) => print(cause(e))
    }
    let w2 = s.write(bytes.from_str("myla's answer"))
    let c2 = s.close()
    let c3 = l.close()
}
"""


def run_both(source: str, args=()) -> tuple[str, str, int]:
    """`source` in the self-hosted interpreter and built for the test's
    target, which must agree; their (stdout, stderr, exit)."""
    with tempfile.TemporaryDirectory() as tmp:
        path = write_program(tmp, source)
        interp = selfhost_run(path, list(args))
        native = build_and_run_full(Program(path), args=list(args), argv0=path)
    assert interp == native, f"interpreter {interp!r} != native {native!r}"
    return interp


def short_dir() -> tempfile.TemporaryDirectory:
    """A directory whose socket paths fit `sockaddr_un`'s 108 bytes."""
    return tempfile.TemporaryDirectory(dir="/tmp", prefix="myla-unix-")


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipIf(ON_WINDOWS or TEST_TARGET in ("wasm32-wasi", "x86_64-windows"),
                 "Unix sockets are Linux's here (Windows and wasm32: Unsupported)")
class Unix(unittest.TestCase):
    def test_an_echo_the_blocking_forms_errors_and_an_abstract_name(self):
        with short_dir() as d:
            self.assertEqual(run_both(ECHO, [d]), (ECHO_OUT, "", 0))

    def test_a_python_peer_on_either_side(self):
        with tempfile.TemporaryDirectory() as tmp:
            prog = write_program(tmp, PEER)
            for runner in ("interpreted", "built"):
                with self.subTest(runner=runner), short_dir() as d:
                    path = os.path.join(d, "py.sock")
                    srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                    srv.bind(path)
                    srv.listen(1)
                    heard: list[bytes] = []

                    def python_side():
                        conn, _ = srv.accept()
                        with conn:
                            heard.append(conn.recv(64))
                            conn.sendall(b"hello from python")
                        # Myla listens next: wait for its socket file
                        for _ in range(600):
                            if os.path.exists(path + ".2"):
                                break
                            threading.Event().wait(0.05)
                        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as c:
                            c.connect(path + ".2")
                            c.sendall(b"python asks")
                            heard.append(c.recv(64))

                    t = threading.Thread(target=python_side, daemon=True)
                    t.start()
                    if runner == "interpreted":
                        out = selfhost_run(prog, [path])
                    else:
                        out = build_and_run_full(Program(prog), args=[path], argv0=prog)
                    t.join(30)
                    srv.close()
                    self.assertEqual(out, ("hello from python\nlistening\npython asks\n", "", 0))
                    self.assertEqual(heard, [b"from myla", b"myla's answer"])


UNSUPPORTED = PRELUDE + """fun main() {
    match net.unix_connect("/tmp/x.sock") {
        Ok(_) => print("connected")
        Err(e) => print(cause(e))
    }
    match net.unix_listen("/tmp/x.sock") {
        Ok(_) => print("listening")
        Err(e) => print(cause(e))
    }
}
"""


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(TEST_TARGET in ("wasm32-wasi", "x86_64-windows") or ON_WINDOWS,
                     "the suites of a target without Unix sockets (wasm32, Windows)")
class UnixUnsupported(unittest.TestCase):
    def test_every_operation_is_unsupported(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, UNSUPPORTED)
            out = build_and_run_full(Program(path), argv0=path)
        self.assertEqual(out, ("Unsupported\nUnsupported\n", "", 0))


if __name__ == "__main__":
    unittest.main()
