"""Burn test: std.dbus against a real bus (MYLA-1584, D453).

Each test starts its own `dbus-daemon` on a socket in a temporary directory
(never the user's session bus) and stops it at the end, with every program
it started; it is skipped, with the reason, where `dbus-daemon` isn't
installed (CI's Linux jobs install it).

- a Myla client calls the bus (`ListNames`, an unknown method's standard
  error), serves an object of its own and calls it through the bus: a
  method, properties (`Get`, `GetAll`, a read-only `Set`'s error),
  introspection, `Peer.Ping`, a signal it subscribed to, a path nobody
  serves;
- two Myla programs, a service with a well-known name and a client, call
  each other through the bus: arguments of several types, an error reply,
  a property, the service's signal, its end on `Quit` (closed while the call
  is answered, whose reply still goes out);
- the system's tools call a Myla service: `dbus-send` and `gdbus` (where
  installed), and `gdbus introspect` reads its introspection;
- a large message: 4 MiB each way natively, 256 KiB interpreted;
- a broken or hostile bus (a Python program in its place): an
  authentication refused, never answered or answered with an endless line;
  after `Hello`, bytes that are no message, values nested too deeply, a
  length past the limit, a message cut short and never finished, a bus that
  hangs up. Each ends in an error, never a runtime error or a hang.

The programs run in the self-hosted interpreter and built for the test's
target (under qemu-aarch64 for aarch64-linux, `scripts/test-target.py`),
which must print the same. On Windows and wasm32 a connection is
`Unsupported` (`DbusUnsupported`); the wire format's cases run on every
target with std's (`test_std_modules`)."""
from __future__ import annotations

import contextlib
import os
import shutil
import socket
import struct
import subprocess
import tempfile
import threading
import time
import unittest

from ._native import (
    CAN_BUILD_NATIVE,
    ON_WINDOWS,
    SKIP_REASON,
    TEST_TARGET,
    Program,
    native_build,
    run_argv,
    write_program,
)
from ._tools import STDLIB_ROOT, selfhost_tool

DAEMON = shutil.which("dbus-daemon")
NO_DAEMON = "dbus-daemon isn't installed (Debian and Ubuntu: the dbus-daemon package)"
UNIX_TARGET = not ON_WINDOWS and TEST_TARGET not in ("wasm32-wasi", "x86_64-windows")
# a program's whole run, interpreted or native (under qemu too)
RUN_LIMIT = 60


@contextlib.contextmanager
def private_bus():
    """A `dbus-daemon` of its own on a socket in a temporary directory; its
    address. Stopped (and waited for) at the end."""
    with tempfile.TemporaryDirectory(dir="/tmp", prefix="myla-dbus-") as d:
        address = f"unix:path={d}/bus"
        proc = subprocess.Popen([DAEMON, "--session", "--nofork", f"--address={address}", "--print-address=1"],
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        try:
            line = proc.stdout.readline()
            if not line.startswith("unix:"):
                raise RuntimeError(f"dbus-daemon didn't start: {line!r}")
            yield address
        finally:
            proc.terminate()
            try:
                proc.wait(10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
            proc.stdout.close()


class Runner:
    """A program run interpreted or built for the test's target, in the
    foreground (`run`) or in the background (`start`)."""

    def __init__(self, tmp: str, source: str, name: str):
        self.path = write_program(tmp, source, name + ".my")
        self.binary = ""
        self.tmp = tmp
        self.name = name

    def argv(self, how: str, args: list[str]) -> tuple[list[str], str | None]:
        if how == "interpreted":
            return [selfhost_tool("main"), "interp", self.path, *args, "--stdlib", STDLIB_ROOT], None
        if not self.binary:
            self.binary = os.path.join(self.tmp, self.name)
            native_build(Program(self.path), self.binary)
        return run_argv(self.binary, self.path, args)

    def run(self, how: str, args: list[str], env: dict | None = None) -> tuple[str, str, int]:
        argv, exe = self.argv(how, args)
        proc = subprocess.run(argv, executable=exe, capture_output=True, text=True, timeout=RUN_LIMIT, env=env)
        return proc.stdout, proc.stderr, proc.returncode

    def start(self, how: str, args: list[str]) -> subprocess.Popen:
        argv, exe = self.argv(how, args)
        return subprocess.Popen(argv, executable=exe, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def stop(proc: subprocess.Popen) -> tuple[str, str]:
    """`proc`'s output once it ended (killed if it doesn't in time)."""
    try:
        out, err = proc.communicate(timeout=RUN_LIMIT)
    except subprocess.TimeoutExpired:
        proc.kill()
        out, err = proc.communicate()
        raise AssertionError(f"the program didn't end: {out!r} {err!r}")
    return out, err


HOWS = ("interpreted", "built")

CLIENT = """import std.dbus as dbus
import std.process as process
from std.dbus import Value, Bus, Request, Reply

async fun work(bus: Bus) {
    print(f"unique name: {bus.unique_name().starts_with(":1.")}")
    match await bus.call(dbus.BUS_NAME, dbus.BUS_PATH, dbus.BUS_INTERFACE, "ListNames", []) {
        Ok(vs) => print(f"ListNames has the bus: {vs[0].as_strs().unwrap_or([]).contains(dbus.BUS_NAME)}")
        Err(e) => print(f"ListNames: {e}")
    }
    match await bus.call(dbus.BUS_NAME, dbus.BUS_PATH, dbus.BUS_INTERFACE, "NoSuchMethod", []) {
        Ok(_) => print("NoSuchMethod answered")
        Err(e) => print(f"NoSuchMethod: {e.name()}")
    }
    let counter = dbus.interface("org.example.Counter")
        .method("Add", "i", "i")
        .property("Count", "i")
        .writable_property("Label", "s")
        .signal("Changed", "s")
    let made = await bus.export("/org/example/counter", [counter], async (req: Request) => {
        return match req {
            Call(m) => Reply.Return([Value.Int32(m.body[0].as_int().unwrap_or(0i64) as int + 1)])
            Get(path, i, p) => if p == "Count" { Reply.Return([Value.Int32(5)]) } else { Reply.Return([Value.Str("hi")]) }
            Set(path, i, p, v) => Reply.Return([])
        }
    })
    match await bus.request_name("org.example.Client") {
        Ok(r) => print(f"primary owner: {r == dbus.NameReply.PrimaryOwner}")
        Err(e) => print(f"request_name: {e}")
    }
    let me = "org.example.Client"
    let at = "/org/example/counter"
    match await bus.call(me, at, "org.example.Counter", "Add", [Value.Int32(41)]) {
        Ok(vs) => print(f"Add: {vs[0]}")
        Err(e) => print(f"Add: {e}")
    }
    match await bus.call(me, at, "org.example.Counter", "Add", [Value.Str("x")]) {
        Ok(_) => print("Add(s) answered")
        Err(e) => print(f"Add(s): {e}")
    }
    match await bus.get_property(me, at, "org.example.Counter", "Count") {
        Ok(v) => print(f"Count: {v}")
        Err(e) => print(f"Count: {e}")
    }
    match await bus.get_all_properties(me, at, "org.example.Counter") {
        Ok(v) => print(f"GetAll: {v}")
        Err(e) => print(f"GetAll: {e}")
    }
    match await bus.set_property(me, at, "org.example.Counter", "Count", Value.Int32(1)) {
        Ok(()) => print("set Count")
        Err(e) => print(f"set Count: {e.name()}")
    }
    match await bus.set_property(me, at, "org.example.Counter", "Label", Value.Str("new")) {
        Ok(()) => print("set Label")
        Err(e) => print(f"set Label: {e}")
    }
    match await bus.introspect(me, "/org/example") {
        Ok(x) => print(f"introspect /org/example: {x.contains("<node name=\\"counter\\"/>")}")
        Err(e) => print(f"introspect: {e}")
    }
    match await bus.introspect(me, at) {
        Ok(x) => print(f"introspect the counter: {x.contains("<method name=\\"Add\\">")}")
        Err(e) => print(f"introspect: {e}")
    }
    match await bus.ping(me) {
        Ok(()) => print("ping")
        Err(e) => print(f"ping: {e}")
    }
    let sub = (await bus.subscribe(dbus.rule().sender(me).interface("org.example.Counter").member("Changed"))).expect("subscribe")
    let other = (await bus.subscribe(dbus.rule().member("NotThis"))).expect("subscribe")
    let sent = await bus.emit(at, "org.example.Counter", "Changed", [Value.Str("one")])
    match await sub.next_timeout(10000) {
        Some(m) => print(f"signal {m.member} {m.body[0]} from me: {m.sender == bus.unique_name()}")
        None => print("no signal")
    }
    match await other.next_timeout(200) {
        Some(m) => print(f"the other subscription got {m.member}")
        None => print("the other subscription got nothing")
    }
    match await bus.unsubscribe(sub) {
        Ok(()) => print(f"unsubscribed: {(await sub.next_timeout(100)).is_none()}")
        Err(e) => print(f"unsubscribe: {e}")
    }
    match await bus.call(me, "/nowhere", "org.example.Counter", "Add", [Value.Int32(1)]) {
        Ok(_) => print("/nowhere answered")
        Err(e) => print(f"/nowhere: {e.name()}")
    }
    match await bus.call(me, at, "org.example.Nope", "Add", [Value.Int32(1)]) {
        Ok(_) => print("Nope answered")
        Err(e) => print(f"Nope: {e.name()}")
    }
    match await bus.call(":1.9999", at, "org.example.Counter", "Add", [Value.Int32(1)]) {
        Ok(_) => print(":1.9999 answered")
        Err(e) => print(f":1.9999: {e.name()}")
    }
    print(f"signals dropped: {await bus.dropped_signals()}")
    await bus.close()
}

#main
async fun main() {
    let bus = match await dbus.connect(process.args()[1]) {
        Ok(b) => b
        Err(e) => {
            print(f"connect: {e}")
            return
        }
    }
    async let conn = bus.run()
    await work(bus)
    match await conn {
        Ok(()) => print("closed")
        Err(e) => print(f"run: {e}")
    }
    match await bus.call(dbus.BUS_NAME, dbus.BUS_PATH, dbus.BUS_INTERFACE, "ListNames", []) {
        Ok(_) => print("called after the end")
        Err(e) => print(f"after the end: {e}")
    }
}
"""
CLIENT_OUT = """unique name: true
ListNames has the bus: true
NoSuchMethod: org.freedesktop.DBus.Error.UnknownMethod
primary owner: true
Add: 42
Add(s): org.freedesktop.DBus.Error.InvalidArgs: org.example.Counter.Add takes (i), not (s)
Count: 5
GetAll: {'Count': <5>, 'Label': <'hi'>}
set Count: org.freedesktop.DBus.Error.PropertyReadOnly
set Label
introspect /org/example: true
introspect the counter: true
ping
signal Changed 'one' from me: true
the other subscription got nothing
unsubscribed: true
/nowhere: org.freedesktop.DBus.Error.UnknownObject
Nope: org.freedesktop.DBus.Error.UnknownInterface
:1.9999: org.freedesktop.DBus.Error.ServiceUnknown
signals dropped: 0
closed
after the end: the connection has ended
"""

# A service named args[2] on the bus args[1]: org.example.Echo at
# /org/example/echo, until its Quit is called.
SERVICE = """import std.dbus as dbus
import std.process as process
import std.task as task
from std.dbus import Value, Bus, Request, Reply

async fun answer(bus: Bus, done: task.Channel<int>, m: dbus.Message) -> Reply {
    if m.member == "Echo" {
        let s = m.body[0].as_str().unwrap_or("")
        let e = await bus.emit("/org/example/echo", "org.example.Echo", "Said", [Value.Str(f"{s.len()} bytes")])
        return Reply.Return([Value.Str(s)])
    }
    if m.member == "Sum" {
        var t: int64 = 0
        for x in m.body[0].as_ints().unwrap_or([]) {
            t += x
        }
        return Reply.Return([Value.Int64(t)])
    }
    if m.member == "Box" {
        return Reply.Return([dbus.ints([1, 2, 30, 40])])
    }
    if m.member == "Children" {
        return Reply.Return([dbus.refs([(bus.unique_name(), "/org/example/echo/1"), (bus.unique_name(), "/org/example/echo/2")])])
    }
    if m.member == "Quit" {
        // the main task closes the connection while this call is answered:
        // the reply still goes out
        let r = await done.try_send(1)
        await task.sleep(200)
        return Reply.Return([])
    }
    return Reply.Error("org.example.Error.Failed", "it failed")
}

#main
async fun main() {
    let bus = match await dbus.connect(process.args()[1]) {
        Ok(b) => b
        Err(e) => {
            print(f"connect: {e}")
            return
        }
    }
    let done: task.Channel<int> = task.channel(1)
    async let conn = bus.run()
    let echo = dbus.interface("org.example.Echo")
        .method("Echo", "s", "s")
        .method("Sum", "ai", "x")
        .method("Box", "", "(iiii)")
        .method("Children", "", "a(so)")
        .method("Fail", "", "")
        .method("Quit", "", "")
        .property("Greeting", "s")
        .signal("Said", "s")
    let made = await bus.export("/org/example/echo", [echo], async (req: Request) => {
        return match req {
            Call(m) => await answer(bus, done, m)
            Get(path, i, p) => Reply.Return([Value.Str("hello")])
            Set(path, i, p, v) => dbus.failed("read-only")
        }
    })
    match await bus.request_name(process.args()[2], dbus.NAME_DO_NOT_QUEUE) {
        Ok(r) => print(f"ready: {r == dbus.NameReply.PrimaryOwner}")
        Err(e) => print(f"request_name: {e}")
    }
    let q = await done.recv()
    await bus.close()
    match await conn {
        Ok(()) => print("closed")
        Err(e) => print(f"run: {e}")
    }
}
"""

# The service's client: args[1] the bus, args[2] the service's name, args[3]
# the size of the text to echo.
PEER = """import std.dbus as dbus
import std.num as num
import std.process as process
from std.dbus import Value, Bus

#main
async fun main() {
    let svc = process.args()[2]
    let n = num.parse_int(process.args()[3]).unwrap_or(0i64) as int
    let bus = match await dbus.connect(process.args()[1]) {
        Ok(b) => b
        Err(e) => {
            print(f"connect: {e}")
            return
        }
    }
    async let conn = bus.run()
    let at = "/org/example/echo"
    let said = (await bus.subscribe(dbus.rule().sender(svc).path(at).member("Said"))).expect("subscribe")
    let text = "x".repeat(n)
    match await bus.call(svc, at, "org.example.Echo", "Echo", [Value.Str(text)]) {
        Ok(vs) => print(f"Echo: {vs[0].as_str() == Some(text)}")
        Err(e) => print(f"Echo: {e}")
    }
    match await said.next_timeout(10000) {
        Some(m) => print(f"Said: {m.body[0]}")
        None => print("no Said")
    }
    match await bus.call(svc, at, "org.example.Echo", "Sum", [Value.Array("i", [Value.Int32(1), Value.Int32(-5), Value.Int32(2000000000)])]) {
        Ok(vs) => print(f"Sum: {vs[0]}")
        Err(e) => print(f"Sum: {e}")
    }
    match await bus.call(svc, at, "org.example.Echo", "Box", []) {
        Ok(vs) => print(f"Box: {vs[0]} {vs[0].as_ints().unwrap_or([]).len()}")
        Err(e) => print(f"Box: {e}")
    }
    match await bus.call(svc, at, "org.example.Echo", "Children", []) {
        Ok(vs) => print(f"Children: {vs[0].as_refs().unwrap_or([]).len()} {vs[0].signature()}")
        Err(e) => print(f"Children: {e}")
    }
    match await bus.call(svc, at, "org.example.Echo", "Fail", []) {
        Ok(_) => print("Fail answered")
        Err(e) => print(f"Fail: {e}")
    }
    match await bus.get_property(svc, at, "org.example.Echo", "Greeting") {
        Ok(v) => print(f"Greeting: {v}")
        Err(e) => print(f"Greeting: {e}")
    }
    match await bus.call(svc, at, "org.example.Echo", "Quit", []) {
        Ok(_) => print("Quit")
        Err(e) => print(f"Quit: {e}")
    }
    await bus.close()
    match await conn {
        Ok(()) => print("closed")
        Err(e) => print(f"run: {e}")
    }
}
"""
PEER_OUT = """Echo: true
Said: '{n} bytes'
Sum: int64 1999999996
Box: (1, 2, 30, 40) 4
Children: 2 a(so)
Fail: org.example.Error.Failed: it failed
Greeting: 'hello'
Quit
closed
"""


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(UNIX_TARGET, "D-Bus over Unix sockets is Linux's (Windows and wasm32: DbusUnsupported)")
@unittest.skipUnless(DAEMON, NO_DAEMON)
class Bus(unittest.TestCase):
    def test_a_client_calls_the_bus_and_its_own_object(self):
        with tempfile.TemporaryDirectory() as tmp:
            prog = Runner(tmp, CLIENT, "client")
            for how in HOWS:
                with self.subTest(how=how), private_bus() as address:
                    self.assertEqual(prog.run(how, [address]), (CLIENT_OUT, "", 0))

    def run_service_and_peer(self, tmp: str, how: str, size: int) -> None:
        service = Runner(tmp, SERVICE, "service")
        peer = Runner(tmp, PEER, "peer")
        with private_bus() as address:
            svc = service.start(how, [address, "org.example.Svc"])
            try:
                self.assertEqual(svc.stdout.readline(), "ready: true\n")
                self.assertEqual(peer.run(how, [address, "org.example.Svc", str(size)]),
                                 (PEER_OUT.format(n=size), "", 0))
            finally:
                out, err = stop(svc)
            self.assertEqual((out, err, svc.returncode), ("closed\n", "", 0))

    def test_two_programs_call_each_other(self):
        with tempfile.TemporaryDirectory() as tmp:
            for how in HOWS:
                with self.subTest(how=how):
                    self.run_service_and_peer(tmp, how, 12)

    def test_a_large_message(self):
        # 4 MiB each way natively, 256 KiB interpreted (each string's UTF-8
        # is checked byte by byte on both sides)
        with tempfile.TemporaryDirectory() as tmp:
            for how, size in (("built", 4 << 20), ("interpreted", 256 << 10)):
                with self.subTest(how=how):
                    self.run_service_and_peer(tmp, how, size)

    @unittest.skipUnless(shutil.which("dbus-send") and shutil.which("gdbus"), "dbus-send or gdbus isn't installed")
    def test_the_systems_tools_call_a_myla_service(self):
        with tempfile.TemporaryDirectory() as tmp:
            service = Runner(tmp, SERVICE, "service")
            for how in HOWS:
                with self.subTest(how=how), private_bus() as address:
                    env = dict(os.environ, DBUS_SESSION_BUS_ADDRESS=address)
                    svc = service.start(how, [address, "org.example.Tools"])
                    try:
                        self.assertEqual(svc.stdout.readline(), "ready: true\n")

                        def tool(*argv: str) -> str:
                            p = subprocess.run(argv, capture_output=True, text=True, env=env, timeout=RUN_LIMIT)
                            return (p.stdout + p.stderr).strip()

                        dest = ["--dest=org.example.Tools", "/org/example/echo"]
                        got = tool("dbus-send", "--session", "--print-reply", *dest, "org.example.Echo.Echo",
                                   "string:héllo")
                        self.assertTrue(got.endswith('string "héllo"'), got)
                        got = tool("dbus-send", "--session", "--print-reply", *dest, "org.example.Echo.Sum",
                                   "array:int32:1,2,3")
                        self.assertTrue(got.endswith("int64 6"), got)
                        gd = ["gdbus", "call", "--session", "-d", "org.example.Tools", "-o", "/org/example/echo", "-m"]
                        self.assertEqual(tool(*gd, "org.example.Echo.Box"), "((1, 2, 30, 40),)")
                        self.assertEqual(tool(*gd, "org.example.Echo.Fail"),
                                         "Error: GDBus.Error:org.example.Error.Failed: it failed")
                        self.assertEqual(tool(*gd, "org.freedesktop.DBus.Properties.GetAll", "org.example.Echo"),
                                         "({'Greeting': <'hello'>},)")
                        self.assertEqual(tool(*gd, "org.freedesktop.DBus.Peer.Ping"), "()")
                        self.assertIn("Error.UnknownMethod", tool(*gd, "org.example.Echo.Nope"))
                        intro = tool("gdbus", "introspect", "--session", "-d", "org.example.Tools", "-o",
                                     "/org/example/echo")
                        self.assertIn("interface org.example.Echo {", intro)
                        self.assertIn("Sum(in  ai arg_0,", intro)
                        self.assertIn("readonly s Greeting = 'hello';", intro)
                        self.assertEqual(tool(*gd, "org.example.Echo.Quit"), "()")
                    finally:
                        out, err = stop(svc)
                    self.assertEqual((out, err, svc.returncode), ("closed\n", "", 0))


# --- a broken or hostile bus ---------------------------------------------------------

def marshal_reply_hello(serial: int) -> bytes:
    """The bus's reply to Hello (`:1.1`), little-endian, as libdbus writes it."""
    def field(code: int, sig: str, value: bytes) -> bytes:
        return bytes([code, 1]) + sig.encode() + b"\0" + value

    def pad(b: bytes, n: int) -> bytes:
        return b + b"\0" * (-len(b) % n)

    name = b":1.1"
    body = struct.pack("<I", len(name)) + name + b"\0"
    fields = b""
    for code, sig, value in [(5, "u", struct.pack("<I", 1)), (6, "s", struct.pack("<I", 4) + name + b"\0"),
                             (8, "g", b"\x01s\0")]:
        fields = pad(fields, 8)
        f = field(code, sig, b"")
        f = pad(f, 4) + value if sig != "g" else f + value
        fields += f
    head = struct.pack("<BBBBIII", ord("l"), 2, 0, 1, len(body), serial, len(fields))
    return pad(head + fields, 8) + body


# a method call to the client with the body `v` of `depth` variants around a byte
def variant_bomb(depth: int) -> bytes:
    body = b"\x01v\0" * depth + b"\x01y\0\x07"
    fields = b"\x01\x01o\0" + struct.pack("<I", 2) + b"/a\0"
    fields += b"\0" * (-len(fields) % 8) + b"\x03\x01s\0" + struct.pack("<I", 1) + b"M\0"
    fields += b"\0" * (-len(fields) % 8) + b"\x08\x01g\0\x01v\0"
    head = struct.pack("<BBBBIII", ord("l"), 1, 0, 1, len(body), 9, len(fields))
    msg = head + fields
    return msg + b"\0" * (-len(msg) % 8) + body


HOSTILE = """import std.dbus as dbus
import std.process as process

#main
async fun main() {
    let bus = match await dbus.connect(process.args()[1], 3000) {
        Ok(b) => b
        Err(e) => {
            print(f"connect: {e}")
            return
        }
    }
    print(f"connected as {bus.unique_name()}")
    async let conn = bus.run()
    match await bus.call("org.example", "/a", "org.example.I", "M", [], 1500) {
        Ok(_) => print("call answered")
        Err(e) => print(f"call: {e}")
    }
    await bus.close()
    match await conn {
        Ok(()) => print("closed")
        Err(e) => print(f"run: {e}")
    }
}
"""


class FakeBus:
    """A Python program in a bus's place, on a socket in `directory`: it
    reads the client's authentication and does what `mode` says."""

    def __init__(self, directory: str, mode: str):
        self.path = os.path.join(directory, "fake")
        self.mode = mode
        self.srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.srv.bind(self.path)
        self.srv.listen(1)
        self.srv.settimeout(RUN_LIMIT)
        self.thread = threading.Thread(target=self.serve, daemon=True)
        self.thread.start()

    def serve(self) -> None:
        try:
            conn, _ = self.srv.accept()
        except OSError:
            return
        with conn:
            conn.settimeout(RUN_LIMIT)
            try:
                self.talk(conn)
            except OSError:
                pass

    def talk(self, conn: socket.socket) -> None:
        got = b""
        while b"\r\n" not in got:
            chunk = conn.recv(4096)
            if not chunk:
                return
            got += chunk
        if self.mode == "reject":
            conn.sendall(b"REJECTED EXTERNAL\r\n")
            conn.recv(4096)
            return
        if self.mode == "silent":
            conn.recv(4096)
            return
        if self.mode == "flood":
            conn.sendall(b"x" * 20000)
            conn.recv(4096)
            return
        conn.sendall(b"OK 0123456789abcdef0123456789abcdef\r\n")
        while b"Hello" not in got:
            chunk = conn.recv(4096)
            if not chunk:
                return
            got += chunk
        conn.sendall(marshal_reply_hello(1))
        if self.mode == "garbage":
            conn.sendall(b"GARBAGE GARBAGE GARBAGE!")
        elif self.mode == "bomb":
            conn.sendall(variant_bomb(100))
        elif self.mode == "huge":
            conn.sendall(struct.pack("<BBBBIII", ord("l"), 1, 0, 1, 0x7FFFFFF0, 9, 0))
        elif self.mode == "stall":
            # a message of 1 MiB announced, 100 bytes of it sent
            conn.sendall(struct.pack("<BBBBIII", ord("l"), 4, 0, 1, 1 << 20, 9, 0) + b"\0" * 100)
        elif self.mode == "hangup":
            # its side ends and it reads on: closing with a call of the
            # client's unread would reset the connection instead, when the
            # call arrives first (as on a fast machine: both jobs of master's
            # aarch64 run, December 2026)
            conn.shutdown(socket.SHUT_WR)
        # until the client closes
        while conn.recv(4096):
            pass

    def close(self) -> None:
        self.srv.close()
        self.thread.join(RUN_LIMIT)


HOSTILE_OUT = {
    "reject": "connect: authentication failed: REJECTED EXTERNAL\n",
    "silent": "connect: no reply in time\n",
    "flood": "connect: authentication failed: a line longer than 16 KiB\n",
    "garbage": "connected as :1.1\ncall: malformed message: the byte order 71\nrun: malformed message: the byte order 71\n",
    "bomb": "connected as :1.1\ncall: malformed message: values nested too deeply\n"
            "run: malformed message: values nested too deeply\n",
    "huge": "connected as :1.1\ncall: malformed message: a message of 2147483648 bytes, past the limit of 134217728\n"
            "run: malformed message: a message of 2147483648 bytes, past the limit of 134217728\n",
    "stall": "connected as :1.1\ncall: no reply in time\nclosed\n",
    "hangup": "connected as :1.1\ncall: the connection has ended\nrun: the connection has ended\n",
}


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(UNIX_TARGET, "D-Bus over Unix sockets is Linux's (Windows and wasm32: DbusUnsupported)")
class HostileBus(unittest.TestCase):
    def test_a_broken_or_hostile_bus_ends_in_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            prog = Runner(tmp, HOSTILE, "hostile")
            for how in HOWS:
                for mode, want in HOSTILE_OUT.items():
                    with self.subTest(how=how, mode=mode), \
                            tempfile.TemporaryDirectory(dir="/tmp", prefix="myla-dbus-") as d:
                        fake = FakeBus(d, mode)
                        try:
                            started = time.monotonic()
                            got = prog.run(how, [f"unix:path={fake.path}"])
                            took = time.monotonic() - started
                        finally:
                            fake.close()
                        self.assertEqual(got, (want, "", 0))
                        self.assertLess(took, 15, f"{mode} took {took:.1f} s")


@unittest.skipUnless(os.environ.get("MYLA_REQUIRE_TARGETS") and UNIX_TARGET and CAN_BUILD_NATIVE,
                     "dbus-daemon is required where MYLA_REQUIRE_TARGETS is set (CI's Linux jobs)")
class Required(unittest.TestCase):
    def test_dbus_daemon_is_installed(self):
        self.assertTrue(DAEMON, NO_DAEMON)


UNSUPPORTED = """import std.dbus as dbus

#main
async fun main() {
    match await dbus.connect("unix:path=/tmp/nobody") {
        Ok(_) => print("connected")
        Err(e) => print(f"{e}")
    }
    match await dbus.session() {
        Ok(_) => print("connected")
        Err(e) => print(f"{e}")
    }
}
"""


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipIf(UNIX_TARGET, "the suites of a target without Unix sockets (wasm32, Windows)")
class DbusUnsupported(unittest.TestCase):
    def test_a_connection_is_unsupported(self):
        target = TEST_TARGET or "x86_64-windows"
        with tempfile.TemporaryDirectory() as tmp:
            got = Runner(tmp, UNSUPPORTED, "unsupported").run("built", [])
        line = f"unsupported: D-Bus on {target} (no Unix sockets)\n"
        self.assertEqual(got, (line + line, "", 0))


if __name__ == "__main__":
    unittest.main()
