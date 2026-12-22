"""Burn test: lib/ui's AT-SPI2 bridge end to end (MYLA-1587, D458).

Each test starts its own accessibility bus: a `dbus-daemon` on a socket in a
temporary directory (never the user's bus), with at-spi2-core's registry
(`at-spi2-registryd`) on it where it is installed, else a registry of the
test's own written in Myla (`FAKE_REGISTRY`: `Socket.Embed`, the desktop's
children, no listeners). The program runs headless with `AT_SPI_BUS_ADDRESS`
naming that bus, which turns its bridge on (`ui/atspi.my`'s
`atspi_wanted`), and with the automation server, which keeps the headless
run going and gives `tree()` to compare with.

- `Libatspi`: libatspi, the library Orca uses, is the client
  (`_atspi_client.py`, run by a Python with GObject introspection's `Atspi`):
  the to-do list's and Genbeya Lite's trees walked and compared element by
  element with the automation server's `tree` (roles, names, states,
  boxes); a checkbox toggled and a button pressed through `Action`, text
  typed through `EditableText` and read back through `Text`, a Tab; and the
  events of each arriving (`object:state-changed`, `children-changed`,
  `text-changed`, `focus:`).
- `MylaClient`: a std.dbus client in Myla walks the same tree, presses a
  button and hears the change, with nothing but `dbus-daemon` (so it runs
  for aarch64 under qemu too).

What is missing is said: a skip with its reason locally; under
MYLA_REQUIRE_TARGETS (CI's Linux jobs) dbus-daemon, at-spi2-registryd and
libatspi's Python bindings are required (`test_the_tools_are_installed`).
Windows and wasm32 build no bridge: their programs say nothing about it
(`NoBridgeElsewhere`)."""
from __future__ import annotations

import contextlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

from ._native import (BUILD_TARGET, CAN_BUILD_NATIVE, ON_WINDOWS, SKIP_REASON, TEST_TARGET, Program, native_build,
                      run_argv, write_program)
from ._tools import STDLIB_ROOT, selfhost_tool
from . import test_genbeya_lite
from .test_ui_automation import Session, program as todo_program
from .test_dbus import FakeBus

_REPO = os.path.dirname(STDLIB_ROOT)
_CLIENT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_atspi_client.py")
DAEMON = shutil.which("dbus-daemon")
UNIX_TARGET = not ON_WINDOWS and BUILD_TARGET not in ("wasm32-wasi", "x86_64-windows")
REQUIRED = bool(os.environ.get("MYLA_REQUIRE_TARGETS")) and UNIX_TARGET and CAN_BUILD_NATIVE
NO_DAEMON = "dbus-daemon isn't installed (Debian and Ubuntu: the dbus-daemon package)"


def _registryd() -> str:
    """at-spi2-core's registry daemon, where the distribution puts it."""
    for p in ("/usr/libexec/at-spi2-registryd", "/usr/lib/at-spi2-core/at-spi2-registryd",
              "/usr/lib/at-spi2/at-spi2-registryd", "/usr/lib/at-spi2-registryd"):
        if os.access(p, os.X_OK):
            return p
    return ""


def _atspi_python() -> str:
    """A Python that can import libatspi's bindings (`gi`'s `Atspi`): this
    one, or the system's, whose `python3-gi` is built for its own version."""
    seen = []
    for p in (sys.executable, "/usr/bin/python3", "/usr/bin/python3.12", "/usr/bin/python3.13", "/usr/bin/python3.11"):
        if not p or p in seen or not os.access(p, os.X_OK):
            continue
        seen.append(p)
        probe = subprocess.run([p, "-I", "-c", "import gi; gi.require_version('Atspi', '2.0'); "
                                "from gi.repository import Atspi"], capture_output=True, text=True, timeout=60)
        if probe.returncode == 0:
            return p
    return ""


REGISTRYD = _registryd()
ATSPI_PYTHON = _atspi_python() if UNIX_TARGET else ""
NO_ATSPI = ("libatspi's Python bindings aren't installed (Debian and Ubuntu: python3-gi, gir1.2-atspi-2.0; "
            "with at-spi2-core for the registry)")


@contextlib.contextmanager
def a11y_bus(real_registry: bool = True):
    """A private accessibility bus with a registry on it: at-spi2-core's when
    installed (and `real_registry`), else the test's own (Myla). Its address;
    everything stopped at the end."""
    with tempfile.TemporaryDirectory(dir="/tmp", prefix="myla-atspi-") as d:
        address = f"unix:path={d}/bus"
        daemon = subprocess.Popen([DAEMON, "--session", "--nofork", f"--address={address}", "--print-address=1"],
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        procs = [daemon]
        try:
            line = daemon.stdout.readline()
            if not line.startswith("unix:"):
                raise RuntimeError(f"dbus-daemon didn't start: {line!r}")
            env = dict(os.environ, AT_SPI_BUS_ADDRESS=address, DBUS_SESSION_BUS_ADDRESS=address)
            env.pop("DISPLAY", None)
            if REGISTRYD and real_registry:
                reg = subprocess.Popen([REGISTRYD], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                argv, exe = run_argv(fake_registry(), "fake_registry", [])
                reg = subprocess.Popen(argv, executable=exe, env=env, stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE, text=True)
            procs.append(reg)
            wait_for_name(address, "org.a11y.atspi.Registry")
            yield address
        finally:
            for p in reversed(procs):
                p.terminate()
                try:
                    p.communicate(timeout=10)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.communicate()


def wait_for_name(address: str, name: str) -> None:
    """Until `name` is owned on the bus (10 s at most)."""
    end = time.monotonic() + 10
    while time.monotonic() < end:
        out = subprocess.run(["dbus-send", f"--bus={address}", "--print-reply", "--dest=org.freedesktop.DBus",
                              "/org/freedesktop/DBus", "org.freedesktop.DBus.NameHasOwner", f"string:{name}"],
                             capture_output=True, text=True, timeout=10)
        if "boolean true" in out.stdout:
            return
        time.sleep(0.05)
    raise RuntimeError(f"{name} never came on the bus")


# A registry in Myla for where at-spi2-core isn't installed: it takes an
# application's `Embed` and gives it as the desktop's child; nobody listens.
FAKE_REGISTRY = """import std.dbus as dbus
import std.task as task
import std.process as process
from std.dbus import Value, Request, Reply

actor Apps {
    refs: [Value],
}

impl Apps {
    fun add(var self, v: Value) {
        self.refs.push(v)
    }

    fun all(self) -> [Value] {
        return self.refs
    }
}

#main
async fun main() {
    let bus = (await dbus.connect(process.env("AT_SPI_BUS_ADDRESS").unwrap_or(""))).expect("the bus")
    async let conn = bus.run()
    let apps = Apps { refs: [] }
    let socket = dbus.interface("org.a11y.atspi.Socket").method("Embed", "(so)", "(so)")
    let acc = dbus.interface("org.a11y.atspi.Accessible").method("GetChildren", "", "a(so)").property("Name", "s")
    let desktop = Value.Struct([Value.Str(bus.unique_name()), Value.Path("/org/a11y/atspi/accessible/root")])
    let root = await bus.export("/org/a11y/atspi/accessible/root", [socket, acc], async (req: Request) => {
        return match req {
            Call(m) => {
                if m.member == "Embed" {
                    await apps.add(m.body[0])
                    Reply.Return([desktop])
                } else {
                    Reply.Return([Value.Array("(so)", await apps.all())])
                }
            }
            Get(p, i, n) => Reply.Return([Value.Str("main")])
            Set(p, i, n, v) => dbus.failed("read-only")
        }
    })
    let reg = dbus.interface("org.a11y.atspi.Registry").method("GetRegisteredEvents", "", "a(ss)")
    let registry = await bus.export("/org/a11y/atspi/registry", [reg], async (req: Request) => {
        return Reply.Return([Value.Array("(ss)", [])])
    })
    let named = await bus.request_name("org.a11y.atspi.Registry")
    await task.sleep(600000)
}
"""

_BUILT: dict[str, str] = {}
_TMP = tempfile.mkdtemp(prefix="atspi-")


def built(name: str, source: str) -> str:
    """A program of the test's own built once for the suites' target."""
    if name not in _BUILT:
        path = write_program(_TMP, source, name + ".my")
        out = os.path.join(_TMP, name)
        native_build(Program(path), out)
        _BUILT[name] = out
    return _BUILT[name]


def fake_registry() -> str:
    return built("fake_registry", FAKE_REGISTRY)


class Client:
    """`_atspi_client.py` run on the bus at `address`: a command a line, a
    JSON answer a line."""

    def __init__(self, address: str) -> None:
        self.proc = subprocess.Popen([ATSPI_PYTHON, "-I", _CLIENT], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, text=True,
                                     env=dict(os.environ, AT_SPI_BUS_ADDRESS=address, NO_AT_BRIDGE="1"))
        assert json.loads(self.proc.stdout.readline()) == {"ready": True}, self.proc.stderr.read()

    def ask(self, line: str):
        self.proc.stdin.write(line + "\n")
        self.proc.stdin.flush()
        got = self.proc.stdout.readline()
        assert got, f"the client ended: {self.proc.stderr.read()[-3000:]}"
        return json.loads(got)

    def close(self) -> None:
        self.proc.stdin.close()
        try:
            self.proc.wait(10)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        self.proc.stdout.close()
        self.proc.stderr.close()


# lib/ui's roles as AT-SPI names them (the table of docs/Architecture/UI.md,
# "The AT-SPI2 bridge"), for the comparison with `tree()`
ROLE_OF_KIND = {"Group": "panel", "Text": "label", "Image": "image", "Button": "push button", "Toggle": "check box",
                "TextField": "entry", "Slider": "slider", "Separator": "separator", "Stepper": "spin button",
                "Picker": "panel", "Progress": "progress bar", "Link": "link", "ScrollView": "scroll pane",
                "List": "list", "Row": "list item", "Menu": "popup menu", "MenuItem": "menu item", "Dialog": "dialog",
                "Tooltip": "tool tip", "TextArea": "text", "Tab": "page tab", "TabList": "page tab list"}


def expected_role(n: dict, nodes: list[dict]) -> str:
    kind, level = n["kind"], n.get("level", 0)
    if kind == "Text" and level > 0:
        return "heading"
    if kind == "Row" and level > 0:
        return "tree item"
    if kind == "TextField" and "secure" in n["states"]:
        return "password text"
    if kind == "List" and any(k["parent"] == n["eid"] and k["kind"] == "Row" and k.get("level", 0) > 0 for k in nodes):
        return "tree"
    return ROLE_OF_KIND[kind]


def compare(test: unittest.TestCase, walked: list[dict], tree: list[dict], title: str) -> None:
    """The tree libatspi walked against the automation server's `tree`:
    the application, its window titled `title`, then each element in order,
    its role, name, states and box."""
    test.assertEqual((walked[0]["role"], walked[1]["role"], walked[1]["name"]), ("application", "frame", title))
    shown = [n for n in tree if n["kind"] != "Shape"]
    elements = walked[2:]
    test.assertEqual(len(elements), len(shown), [(e["role"], e["name"]) for e in elements])
    for e, n in zip(elements, shown):
        where = f"{n['kind']} {n['label']!r} (element {n['eid']})"
        test.assertEqual(e["role"], expected_role(n, tree), where)
        test.assertEqual(e["name"], n["label"], where)
        st = set(e["states"])
        test.assertEqual("enabled" in st, not n["disabled"], where)
        test.assertEqual("focused" in st, n["focused"], where)
        for s in ("checked", "selected", "expanded", "focusable", "editable", "modal", "busy"):
            test.assertEqual(s in st, s in n["states"], f"{where}: {s}")
        test.assertEqual(e["box"], [round(n["x"]), round(n["y"]), round(n["w"]), round(n["h"])], where)


def dump(walked: list[dict]) -> str:
    """The walked tree as an indented text, for messages and the docs."""
    return "\n".join("  " * e["depth"] + f"{e['role']} {e['name']!r} [{', '.join(e['states'])}]" for e in walked)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(UNIX_TARGET, "AT-SPI is Linux's: Windows and wasm32 build no bridge (NoBridgeElsewhere)")
@unittest.skipUnless(DAEMON, NO_DAEMON)
@unittest.skipUnless(ATSPI_PYTHON, NO_ATSPI)
class Libatspi(unittest.TestCase):
    def session(self, address: str, prog: str = "", args=("show",)) -> Served:
        env = {"AT_SPI_BUS_ADDRESS": address}
        if not prog:
            return Served(env)
        return Served(env, [prog, *args])

    def test_the_todo_list_as_libatspi_reads_it(self) -> None:
        with a11y_bus() as address:
            s = self.session(address)
            client = Client(address)
            try:
                s.hello()
                walked = client.ask("walk ui_todo")
                self.assertIsInstance(walked, list, walked)
                tree = s.ask({"tree": True})["tree"]["nodes"]
                compare(self, walked, tree, "To do")
                # no element is named by an id a row carries (MYLA-1670)
                self.assertEqual([n["payload"] for n in tree if "payload" in n], ["1", "2"])
                self.assertEqual([e for e in walked if e["name"] in ("1", "2")], [])
                # the interfaces each kind of element has
                by_name = {(e["role"], e["name"]): e for e in walked}
                self.assertEqual(by_name[("entry", "New item")]["interfaces"],
                                 ["Accessible", "Component", "EditableText", "Text"])
                self.assertEqual(by_name[("check box", "Buy pears")]["interfaces"], ["Accessible", "Action", "Component"])
                # (libatspi doesn't ask the application's root for its
                # interfaces: MylaClient checks what the bridge says there)
                self.assertEqual(walked[0]["role"], "application")
            finally:
                client.close()
                status, out, err = s.end()
            self.assertEqual((status, out), (0, "ended with 2 items\n"), err)
            self.assertNotIn("myla-ui-atspi", err)

    def test_the_language_reaches_libatspi(self) -> None:
        for given, want in (("de-CH", "de_CH"), ("C", "en_GB")):
            with self.subTest(locale=given), a11y_bus() as address:
                s = Served({"AT_SPI_BUS_ADDRESS": address, "MYLA_LOCALE": given})
                client = Client(address)
                try:
                    s.hello()
                    walked = client.ask("walk ui_todo")
                    self.assertIsInstance(walked, list, walked)
                    self.assertEqual({e["locale"] for e in walked}, {want})
                finally:
                    client.close()
                    s.end()

    def test_actions_typing_and_their_events(self) -> None:
        with a11y_bus() as address:
            s = self.session(address)
            client = Client(address)
            try:
                s.hello()
                self.assertIsInstance(client.ask("walk ui_todo"), list)
                self.assertTrue(client.ask("listen"))
                client.ask("events 300")
                # typed through EditableText: the field's text, Add enabled
                self.assertTrue(client.ask("set_text entry|New item|Tea"))
                evs = client.ask("events 5000 object:text-changed")
                self.assertIn(("object:text-changed:insert", "entry", "New item", 0, 3, "Tea"),
                              [(e["type"], e["role"], e["name"], e["detail1"], e["detail2"], e["data"]) for e in evs], evs)
                evs += client.ask("events 1000 object:state-changed:enabled")
                self.assertIn(("object:state-changed:enabled", "push button", "Add", 1),
                              [(e["type"], e["role"], e["name"], e["detail1"]) for e in evs], evs)
                self.assertEqual(client.ask("text entry|New item"),
                                 {"text": "Tea", "count": 3, "caret": 3, "word_at_1": ["Tea", 0, 3]})
                self.assertEqual(s.ask({"find": {"by": "id", "text": "draft"}})["found"]["nodes"][0]["value"], "Tea")
                # Add pressed through Action: a row comes, the field is emptied
                self.assertTrue(client.ask("do push button|Add 0"))
                evs = client.ask("events 5000 object:children-changed:add")
                self.assertTrue(any(e["type"] == "object:children-changed:add" for e in evs), evs)
                walked = client.ask("walk ui_todo")
                self.assertIn(("check box", "Tea"), [(e["role"], e["name"]) for e in walked])
                # a checkbox toggled through Action
                self.assertTrue(client.ask("do check box|Write the UI guide 0"))
                evs = client.ask("events 5000 object:state-changed:checked")
                self.assertIn(("object:state-changed:checked", "check box", "Write the UI guide", 1),
                              [(e["type"], e["role"], e["name"], e["detail1"]) for e in evs], evs)
                # the keyboard's focus moved by Tab, and by GrabFocus
                s.ask({"key": "Tab"})
                evs = client.ask("events 5000 object:state-changed:focused")
                self.assertIn(("object:state-changed:focused", "entry", "New item", 1),
                              [(e["type"], e["role"], e["name"], e["detail1"]) for e in evs], evs)
                self.assertTrue(any(e["type"] == "focus:" and e["name"] == "New item" for e in evs), evs)
                self.assertTrue(client.ask("focus push button|Clear done"))
                evs = client.ask("events 5000 object:state-changed:focused")
                self.assertIn(("object:state-changed:focused", "push button", "Clear done", 1),
                              [(e["type"], e["role"], e["name"], e["detail1"]) for e in evs], evs)
                tree = s.ask({"tree": True})["tree"]["nodes"]
                compare(self, client.ask("walk ui_todo"), tree, "To do")
                self.assertEqual([n["label"] for n in tree if n["kind"] == "Toggle"],
                                 ["Buy pears", "Write the UI guide", "Tea"])
            finally:
                client.close()
                status, out, err = s.end()
            self.assertEqual((status, out), (0, "ended with 3 items\n"), err)

    def test_genbeya_lite_as_libatspi_reads_it(self) -> None:
        prog = test_genbeya_lite.program()
        with tempfile.TemporaryDirectory(prefix="atspi-gl-") as d:
            root = os.path.join(d, "repo")
            shutil.copytree(os.path.join(test_genbeya_lite.PROJECT, test_genbeya_lite.FIXTURE), root)
            with a11y_bus() as address:
                s = self.session(address, prog, (root,))
                client = Client(address)
                try:
                    s.hello()
                    s.ask({"wait": {"by": "id", "text": "status"}})
                    walked = client.ask("walk genbeya_lite")
                    self.assertIsInstance(walked, list, walked)
                    tree = s.ask({"tree": True})["tree"]["nodes"]
                    title = s.ask({"windows": True})["windows"][0]["title"]
                    compare(self, walked, tree, title)
                    self.assertIn(("label", "12 tasks, 5 pages, 15 findings"), [(e["role"], e["name"]) for e in walked])
                finally:
                    client.close()
                    status, out, err = s.end()
                self.assertEqual(status, 0, err)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(UNIX_TARGET, "AT-SPI is Linux's: Windows and wasm32 build no bridge (NoBridgeElsewhere)")
@unittest.skipUnless(DAEMON and shutil.which("dbus-monitor"), NO_DAEMON + " (and dbus-monitor, of dbus-bin)")
@unittest.skipUnless(REGISTRYD, "at-spi2-registryd isn't installed (the at-spi2-core package)")
class WithoutAClient(unittest.TestCase):
    def test_nothing_is_asked_or_said_while_no_client_listens(self) -> None:
        """D456: with the bus and the registry there but no client, the
        program registers and is asked nothing but the id the registry
        gives it: no snapshot is built, no event sent."""
        with a11y_bus() as address:
            mon = subprocess.Popen(["dbus-monitor", "--address", address], stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, text=True)
            try:
                time.sleep(0.5)
                s = Served({"AT_SPI_BUS_ADDRESS": address})
                try:
                    s.hello()
                    s.ask({"press": {"by": "label", "text": "Write the UI guide"}})
                    s.ask({"type_into": {"by": "id", "text": "draft"}, "text": "Tea"})
                    time.sleep(0.5)
                finally:
                    status, out, err = s.end()
                time.sleep(0.3)
            finally:
                mon.terminate()
                seen = mon.communicate(timeout=10)[0]
        self.assertEqual(status, 0, err)
        heads = [l for l in seen.splitlines() if l.startswith(("method call", "signal", "error"))]
        embed = [l for l in heads if "member=Embed" in l]
        self.assertEqual(len(embed), 1, seen[-3000:])
        me = embed[0].split("sender=")[1].split()[0]
        to_me = [l.split("member=")[1] for l in heads if l.startswith("method call") and f"destination={me} " in l]
        self.assertEqual(to_me, ["Set"], seen[-3000:])
        from_me = [l.split("member=")[1] for l in heads if f"sender={me} " in l]
        self.assertEqual(from_me, ["Hello", "Embed", "GetRegisteredEvents", "AddMatch"], seen[-3000:])


class Served(Session):
    """A program served headless (test_ui_automation's `Session`), the
    to-do list by default, its stderr kept whole in a file: `Session` reads
    the server's first line from a pipe, and a line the bridge writes right
    after it would be lost in that read's buffer."""

    def __init__(self, env: dict[str, str], argv: list[str] | None = None) -> None:
        import socket as socketmod
        if argv is None:
            argv, exe = run_argv(todo_program(), "ui_todo", ["show"])
        else:
            exe = None
        self.err = tempfile.TemporaryFile(mode="w+", encoding="utf-8")
        self.proc = subprocess.Popen(argv, executable=exe, cwd=_REPO, stdin=subprocess.DEVNULL,
                                     stdout=subprocess.PIPE, stderr=self.err, text=True,
                                     env=dict(os.environ, MYLA_WINDOW="headless", MYLA_UI_AUTOMATION="127.0.0.1:0",
                                              **env))
        end = time.monotonic() + 120
        self.line = ""
        while not self.line and time.monotonic() < end and self.proc.poll() is None:
            self.err.seek(0)
            for l in self.err.read().splitlines():
                if l.startswith("myla-ui-automation: listening on "):
                    self.line = l
            time.sleep(0.02)
        assert self.line, f"the program didn't serve: {self.stderr()}"
        host, port = self.line.rsplit(" ", 1)[-1].rsplit(":", 1)
        self.sock = socketmod.create_connection((host, int(port)), timeout=60)
        self.sock.settimeout(60)
        self.file = self.sock.makefile("rw", encoding="utf-8", newline="\n")

    def stderr(self) -> str:
        self.err.seek(0)
        return self.err.read()

    def end(self) -> tuple[int, str, str]:
        for c in (self.file, self.sock):
            try:
                c.close()
            except OSError:
                pass
        out, _ = self.proc.communicate(timeout=60)
        err = self.stderr()
        self.err.close()
        return self.proc.returncode, out, err


# A Myla client of the bridge: the registry's desktop's children, the to-do
# list's tree (role and name, a line each, indented), then Add's state and
# the events after the field is set and Add pressed through the bridge.
MYLA_CLIENT = """import std.dbus as dbus
import std.process as process
import std.task as task
from std.dbus import Value, Bus

const ACC: str = "org.a11y.atspi.Accessible"

async fun lines(bus: Bus, name: str, path: str, depth: int) -> [str] {
    let role = (await bus.call(name, path, ACC, "GetRoleName", [])).expect("role")[0].as_str().unwrap_or("")
    let label = (await bus.get_property(name, path, ACC, "Name")).expect("name").as_str().unwrap_or("")
    var out = ["  ".repeat(depth) + role + " '" + label + "'"]
    let kids = (await bus.call(name, path, ACC, "GetChildren", [])).expect("children")[0].as_refs().unwrap_or([])
    for (n, p) in kids {
        out.extend(await lines(bus, n, p, depth + 1))
    }
    return out
}

async fun find(bus: Bus, name: str, path: str, role: str, label: str) -> str {
    let r = (await bus.call(name, path, ACC, "GetRoleName", [])).expect("role")[0].as_str().unwrap_or("")
    let l = (await bus.get_property(name, path, ACC, "Name")).expect("name").as_str().unwrap_or("")
    if r == role && l == label {
        return path
    }
    let kids = (await bus.call(name, path, ACC, "GetChildren", [])).expect("children")[0].as_refs().unwrap_or([])
    for (n, p) in kids {
        let hit = await find(bus, n, p, role, label)
        if hit != "" {
            return hit
        }
    }
    return ""
}

#main
async fun main() {
    let bus = (await dbus.connect(process.env("AT_SPI_BUS_ADDRESS").unwrap_or(""))).expect("the bus")
    async let conn = bus.run()
    // the application, once it has registered (under qemu that takes a while)
    var app = ""
    var tries = 0
    while app == "" && tries < 200 {
        let apps = (await bus.call("org.a11y.atspi.Registry", "/org/a11y/atspi/accessible/root", ACC, "GetChildren", [])).expect("apps")[0].as_refs().unwrap_or([])
        for (n, p) in apps {
            let label = (await bus.get_property(n, p, ACC, "Name")).expect("name").as_str().unwrap_or("")
            if label == "ui_todo" {
                app = n
            }
        }
        if app == "" {
            await task.sleep(100)
        }
        tries += 1
    }
    for l in await lines(bus, app, "/org/a11y/atspi/accessible/root", 0) {
        print(l)
    }
    let events = (await bus.subscribe(dbus.rule().interface("org.a11y.atspi.Event.Object"))).expect("subscribed")
    let root = "/org/a11y/atspi/accessible/root"
    print(f"root interfaces: {(await bus.call(app, root, ACC, "GetInterfaces", [])).expect("interfaces")[0]}")
    let field = await find(bus, app, root, "entry", "New item")
    let add = await find(bus, app, root, "push button", "Add")
    let st = (await bus.call(app, add, ACC, "GetState", [])).expect("state")[0].as_ints().unwrap_or([])
    print(f"Add enabled: {st[0] & 256i64 != 0i64}")
    let typed = (await bus.call(app, field, "org.a11y.atspi.EditableText", "SetTextContents", [Value.Str("Tea")])).expect("typed")
    var seen: [str] = []
    while true {
        let Some(m) = await events.next_timeout(10000) else { break }
        let line = f"{m.member}:{m.body[0].as_str().unwrap_or("")} {m.body[1]} {m.body[3]}"
        if m.path == add && m.member == "StateChanged" && m.body[0].as_str() == Some("enabled") {
            seen.push(line)
            break
        }
        if m.path == field && m.member == "TextChanged" {
            seen.push(line)
        }
    }
    let pressed = (await bus.call(app, add, "org.a11y.atspi.Action", "DoAction", [Value.Int32(0)])).expect("pressed")
    while true {
        let Some(m) = await events.next_timeout(10000) else { break }
        if m.member == "ChildrenChanged" && m.body[0].as_str() == Some("add") {
            seen.push(f"{m.member}:add")
            break
        }
    }
    for l in seen {
        print(l)
    }
    await bus.close()
    let ended = await conn
}
"""


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(UNIX_TARGET, "AT-SPI is Linux's: Windows and wasm32 build no bridge (NoBridgeElsewhere)")
@unittest.skipUnless(DAEMON, NO_DAEMON)
class MylaClient(unittest.TestCase):
    def test_a_myla_client_walks_presses_and_hears(self) -> None:
        client = built("atspi_client", MYLA_CLIENT)
        # the test's own registry: what is checked is the bridge, with only
        # dbus-daemon (and qemu for aarch64)
        with a11y_bus(real_registry=False) as address:
            s = Served({"AT_SPI_BUS_ADDRESS": address})
            try:
                s.hello()
                argv, exe = run_argv(client, "atspi_client", [])
                proc = subprocess.run(argv, executable=exe, capture_output=True, text=True, timeout=120,
                                      env=dict(os.environ, AT_SPI_BUS_ADDRESS=address))
            finally:
                status, out, err = s.end()
            self.assertEqual(proc.returncode, 0, proc.stderr[-3000:])
            lines = proc.stdout.splitlines()
            self.assertEqual(lines[:2], ["application 'ui_todo'", "  frame 'To do'"])
            self.assertIn("            check box 'Buy pears'", lines)
            self.assertIn("root interfaces: ['org.a11y.atspi.Accessible', 'org.a11y.atspi.Application']", lines)
            self.assertIn("Add enabled: false", lines)
            self.assertIn("TextChanged:insert 0 <'Tea'>", lines)
            self.assertIn("StateChanged:enabled 1 <0>", lines)
            self.assertEqual(lines[-1], "ChildrenChanged:add")
            self.assertEqual((status, out), (0, "ended with 3 items\n"), err)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(UNIX_TARGET, "AT-SPI is Linux's: Windows and wasm32 build no bridge (NoBridgeElsewhere)")
class HostileBus(unittest.TestCase):
    """A bus that refuses, never answers, hangs up or sends what is no
    message (test_dbus's `FakeBus`) ends the bridge with one line on
    stderr; the program runs on and ends as usual."""

    def test_the_bridge_ends_quietly_and_the_program_goes_on(self) -> None:
        said = {"reject": "no accessibility bus at {}: authentication failed: REJECTED EXTERNAL",
                "silent": "no accessibility bus at {}: no reply in time",
                "garbage": "the accessibility bus ended: malformed message: the byte order 71",
                "hangup": "the accessibility bus ended: the connection has ended"}
        for mode, line in said.items():
            with self.subTest(mode=mode), tempfile.TemporaryDirectory(dir="/tmp", prefix="myla-atspi-") as d:
                bus = FakeBus(d, mode)
                address = f"unix:path={bus.path}"
                try:
                    s = Served({"AT_SPI_BUS_ADDRESS": address})
                    try:
                        s.hello()
                        # the bridge tries meanwhile (3 s at most for a silent bus)
                        time.sleep(3.5 if mode == "silent" else 1.0)
                        s.ask({"press": {"by": "label", "text": "Write the UI guide"}})
                        # the press done: the program goes on
                        self.assertIn("checked", s.ask({"find": {"by": "label", "text": "Write the UI guide"}})
                                      ["found"]["nodes"][0]["states"])
                    finally:
                        status, out, err = s.end()
                finally:
                    bus.close()
                self.assertEqual((status, out), (0, "ended with 2 items\n"), err)
                self.assertEqual([l for l in err.splitlines() if l.startswith("myla-ui-atspi: ")],
                                 ["myla-ui-atspi: " + line.format(address)], err)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class NoBridgeElsewhere(unittest.TestCase):
    """A program for Windows or wasm32 builds no AT-SPI bridge: with a bus
    named, it runs as before and says nothing; on Linux, a bus named that
    isn't there is one line on stderr, and the run goes on."""

    def test_a_bus_that_isn_t_there_or_a_target_without_one(self) -> None:
        argv, exe = run_argv(todo_program(), "ui_todo", [])
        proc = subprocess.run(argv, executable=exe, cwd=_REPO, capture_output=True, text=True, timeout=600,
                              env=dict(os.environ, AT_SPI_BUS_ADDRESS="unix:path=/nonexistent/myla-atspi-bus"))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertRegex(proc.stdout, r"^3 items, 2 left, \d+ pictures\n$")
        if UNIX_TARGET:
            # the injected events end the run, possibly before the bridge
            # tried: at most its one line
            said = [l for l in proc.stderr.splitlines() if l.startswith("myla-ui-atspi: ")]
            self.assertLessEqual(len(said), 1, proc.stderr)
            for l in said:
                self.assertIn("no accessibility bus at unix:path=/nonexistent/myla-atspi-bus", l)
        else:
            self.assertNotIn("atspi", proc.stderr)


@unittest.skipUnless(REQUIRED,"the tools are required where MYLA_REQUIRE_TARGETS is set (CI's Linux jobs)")
class Required(unittest.TestCase):
    def test_the_tools_are_installed(self) -> None:
        self.assertTrue(DAEMON, NO_DAEMON)
        if TEST_TARGET in ("", "x86_64-linux"):
            self.assertTrue(REGISTRYD, "at-spi2-registryd isn't installed (the at-spi2-core package)")
            self.assertTrue(ATSPI_PYTHON, NO_ATSPI)


if __name__ == "__main__":
    unittest.main()
