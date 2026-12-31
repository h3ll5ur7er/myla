"""Burn test: input methods end to end, on Linux, in a page and under Wine
(MYLA-1873, MYLA-1875, MYLA-1874). On Linux: a lib/ui program with a window on Xvfb, its keys sent by a client of the test's
own (`test_window._X`), its fields read through the automation server.

- `FakeIbus`: an IBus of the test's own in Myla (`FAKE`), on a private
  `dbus-daemon`: letters are composed until a space types them. What the
  program tells it (focus, the caret's place, resets) is its output. Among
  the cases one that stops answering, one that goes away and one that comes
  after the program.
- `OnWayland`: the same IBus beside a compositor of the tests' own without
  `text-input-v3` (MYLA-1949), and that Weston, which hasn't it, gets the
  client and Mutter, which has, doesn't.
- `RealIbus`: `ibus-daemon` with a real engine, where it is installed: Telex
  typed with ibus-unikey (else ibus-m17n's `vi:telex`) is Vietnamese in the
  field. CI's x86-64 machines have ibus-unikey (scripts/ci_packages.py).

- `UnderWine`: what imm32 is told of the caret's place, as Wine has it; and,
  where the engine and xdotool are installed, Telex through Wine's imm32.
- `Browser`: the form in a page in Chromium, composed in through the
  browser's own interface for input methods.

What needs no input method (dead keys, the compose key) is in
test_window.py; the composition itself in tests/ui/compose_test.my."""
from __future__ import annotations

import contextlib
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
import unittest

from ._native import BUILD_TARGET, CAN_BUILD_NATIVE, ON_WINDOWS, SKIP_REASON, Program, native_build, run_argv, wine, write_program
from .test_atspi import DAEMON, NO_DAEMON
from .test_ui_automation import Session
from .test_wasm import HAVE_WASM, WASM_SKIP, build_wasm
from .test_window import _X, xvfb_display
from . import test_window_windows as windows
from .test_window_windows import HAVE_TOOLS
from ._wayland import GLOBALS, Compositor as RealCompositor, Fake as Compositor, compiled, xkbcommon
from .test_window_wayland import KEYMAP
from .test_window_page import PAGE_FILES, _have_playwright

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))
LINUX = not ON_WINDOWS and BUILD_TARGET not in ("wasm32-wasi", "x86_64-windows")

FORM = """import ui
from ui import Model, Context, Job, View, vstack, text_field, secure_field, text_editor

enum Msg { Name(str), Code(str), Notes(str) }

struct Form { name: str, code: str, notes: str }

impl Model<Msg, ()> for Form {
    fun update(var self, msg: Msg, cx: Context<Msg, ()>) -> [Job] {
        match msg {
            Name(s) => { self.name = s }
            Code(s) => { self.code = s }
            Notes(s) => { self.notes = s }
        }
        return []
    }

    fun body(self, cx: Context<Msg, ()>) -> View {
        return vstack(spacing: 10) {
            text_field("Name", cx.bind(self.name, Msg.Name)).id("name")
            secure_field("Code", cx.bind(self.code, Msg.Code)).id("code")
            text_editor(cx.bind(self.notes, Msg.Notes)).id("notes").frame(height: 80)
        }.padding(10)
    }
}

#main
async fun main() {
    match await ui.run_with(Form { name: "", code: "", notes: "" }, (), ui.options().size(300, 200), []) {
        Ok(_) => {}
        Err(e) => print(f"{e}")
    }
}
"""

# The form with its first field in a title bar of the program's own (MYLA-1431).
BAR_FORM = (FORM.replace('            text_field("Name", cx.bind(self.name, Msg.Name)).id("name")\n',
                         '            ui.title_bar { text_field("Name", cx.bind(self.name, Msg.Name)).id("name") }\n')
            .replace("size(300, 200)", "size(380, 200).title_bar(.Own)"))

FAKE = """import std.dbus as dbus
import std.task as task
import std.process as process
import std.io as io
from std.dbus import Value, Request, Reply, Bus, Message

const PATH: str = "/org/freedesktop/IBus/InputContext_7"
const CONTEXT: str = "org.freedesktop.IBus.InputContext"

fun ibus_text(s: str) -> Value {
    var n = 0u32
    for c in s {
        n += 1u32
    }
    let none = Value.Dict("s", "v", [])
    let line = Value.Struct([Value.Str("IBusAttribute"), none, Value.Uint32(1u32), Value.Uint32(1u32), Value.Uint32(0u32), Value.Uint32(n)])
    let attrs = Value.Struct([Value.Str("IBusAttrList"), none, Value.Array("v", [Value.Variant(line)])])
    return Value.Variant(Value.Struct([Value.Str("IBusText"), none, Value.Str(s), Value.Variant(attrs)]))
}

actor Engine {
    word: str,
    clears: bool,
    hangs: bool,
}

impl Engine {
    // The signals a key gives, and whether it is taken; None: no answer.
    fun key(var self, sym: int64, state: int64) -> Option<([(str, [Value])], bool)> {
        if self.hangs || sym == 113 {       // q: this and every later key is never answered
            self.hangs = true
            return None
        }
        if (state & 1073741824) != 0 || (state & 4) != 0 {
            return Some(([], false))
        }
        if sym == 120 {                     // x: from now on a click drops what is composed
            self.clears = true
            return Some(([], true))
        }
        if sym >= 97 && sym <= 122 {
            self.word = self.word + f"{((sym as int32) as char)}"
            return Some(([self.shown()], true))
        }
        if sym == 32 && self.word.len() > 0 {
            let said = "<" + self.word + ">"
            self.word = ""
            return Some(([("CommitText", [ibus_text(said)]), ("HidePreeditText", [])], true))
        }
        return Some(([], false))
    }

    fun reset(var self) {
        self.word = ""
    }

    priv fun shown(self) -> (str, [Value]) {
        var n = 0u32
        for c in self.word {
            n += 1u32
        }
        return ("UpdatePreeditTextWithMode", [ibus_text(self.word), Value.Uint32(n), Value.Bool(true), Value.Uint32(if self.clears { 0u32 } else { 1u32 })])
    }
}

async fun answer(bus: Bus, e: Engine, m: Message) -> Reply {
    if m.member == "ProcessKeyEvent" {
        match await e.key(m.body[0].as_int().unwrap_or(0i64), m.body[2].as_int().unwrap_or(0i64)) {
            Some((signals, taken)) => {
                for (name, args) in signals {
                    let sent = await bus.emit(PATH, CONTEXT, name, args)
                }
                return Reply.Return([Value.Bool(taken)])
            }
            None => { await task.sleep(600000) }
        }
    }
    // (before anything else waits: a key that follows the reset is asked of
    // the engine as its own first step, and must find the word gone)
    if m.member == "Reset" {
        await e.reset()
    }
    let nums = m.body.map((v) => f"{v.as_int().unwrap_or(-1i64)}").join(" ")
    io.println(f"{m.member} {nums}".trim())
    return Reply.Return([])
}

#main
async fun main() {
    let bus = (await dbus.connect(process.env("IBUS_ADDRESS").unwrap_or(""))).expect("the bus")
    async let conn = bus.run()
    let e = Engine { word: "", clears: false, hangs: false }
    let ibus = dbus.interface("org.freedesktop.IBus").method("CreateInputContext", "s", "o")
    let a = await bus.export("/org/freedesktop/IBus", [ibus], async (req: Request) => {
        return Reply.Return([Value.Path(PATH)])
    })
    let ctx = dbus.interface(CONTEXT).method("ProcessKeyEvent", "uuu", "b").method("SetCapabilities", "u", "")
        .method("FocusIn", "", "").method("FocusOut", "", "").method("Reset", "", "").method("SetCursorLocation", "iiii", "")
        .method("SetCursorLocationRelative", "iiii", "")
        .writable_property("ClientCommitPreedit", "(b)")
    let b = await bus.export(PATH, [ctx], async (req: Request) => {
        return match req {
            Call(m) => await answer(bus, e, m)
            _ => Reply.Return([])
        }
    })
    let named = await bus.request_name("org.freedesktop.IBus")
    io.println("ready")
    await task.sleep(600000)
}
"""

_BUILT: dict[str, str] = {}
_TMP = tempfile.mkdtemp(prefix="input-method-")


def built(name: str, source: str) -> str:
    if name not in _BUILT:
        out = os.path.join(_TMP, name)
        native_build(Program(write_program(_TMP, source, name + ".my")), out)
        _BUILT[name] = out
    return _BUILT[name]


@contextlib.contextmanager
def bus():
    """A private bus: its address."""
    with tempfile.TemporaryDirectory(dir="/tmp", prefix="myla-ibus-") as d:
        address = f"unix:path={d}/bus"
        daemon = subprocess.Popen([DAEMON, "--session", "--nofork", f"--address={address}", "--print-address=1"],
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        try:
            assert daemon.stdout.readline().startswith("unix:")
            yield address
        finally:
            daemon.terminate()
            daemon.communicate(timeout=10)


class Fake:
    """The fake IBus on the bus at `address`."""

    def __init__(self, address: str) -> None:
        argv, exe = run_argv(built("fake_ibus", FAKE), "fake_ibus", [])
        # one worker: the fake answers each call in a task of its own, and on
        # several a key's task could reach the engine before the task of the
        # Reset sent just before it ('fg' composed for 'g' on CI)
        self.proc = subprocess.Popen(argv, executable=exe, env=dict(os.environ, IBUS_ADDRESS=address, MYLA_THREADS="1"),
                                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        assert self.proc.stdout.readline() == "ready\n"

    def end(self) -> list[str]:
        """Stopped: what it was told, in order."""
        self.proc.terminate()
        out, _ = self.proc.communicate(timeout=30)
        return out.splitlines()


def begin(env: dict[str, str], name: str = "form", source: str = FORM) -> subprocess.Popen:
    argv, exe = run_argv(built(name, source), name, [])
    full = dict(os.environ, XAUTHORITY="/nonexistent", MYLA_UI_ACCESSIBILITY="off", **env)
    full.pop("MYLA_WINDOW", None)
    return subprocess.Popen(argv, executable=exe, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, env=full)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(LINUX, "IBus is Linux's")
@unittest.skipUnless(shutil.which("Xvfb"), "Xvfb isn't installed: the window needs it")
@unittest.skipUnless(DAEMON, NO_DAEMON)
class _OnXvfb(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.display = xvfb_display()
        cls.xvfb = subprocess.Popen(["Xvfb", f":{cls.display}", "-screen", "0", "400x300x24", "-nolisten", "tcp", "-noreset"],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(200):
            if os.path.exists(f"/tmp/.X11-unix/X{cls.display}"):
                break
            time.sleep(0.05)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.xvfb.terminate()
        cls.xvfb.wait(10)

    @contextlib.contextmanager
    def form(self, env: dict[str, str], begin=begin):
        """The form on the display, focused, its first field pressed."""
        s = Session(dict(env, DISPLAY=f":{self.display}"), begin=begin)
        self.session = s
        self.x = _X(self.display)
        try:
            s.hello()
            # the program's window, by its title: ibus-daemon has its own
            self.x.request(self.x.struct.pack("<BxHI", 15, 0, self.x.root))
            r = self.x.reply()
            n, = self.x.struct.unpack_from("<H", r, 16)
            self.win = next(w for w in reversed(self.x.struct.unpack_from(f"<{n}I", r, 32)) if self.title(w) == b"Myla")
            self.focus(True)
            s.ask({"press": {"by": "id", "text": "name"}})
            yield s
        finally:
            self.x.s.close()
            for c in (s.file, s.sock):
                c.close()
            s.proc.kill()
            self.err = s.proc.communicate()[1]

    def title(self, win: int) -> bytes:
        """The window's WM_NAME."""
        self.x.request(self.x.struct.pack("<BxHIIIII", 20, 0, win, 39, 0, 0, 64))
        r = self.x.reply()
        n, = self.x.struct.unpack_from("<I", r, 16)
        return r[32:32 + n]

    def focus(self, on: bool, mode: int = 0) -> None:
        self.x.send(self.win, 2097152, self.x.struct.pack("<BBHIB23x", 9 if on else 10, 0, 0, self.win, mode))
        self.x.sync()

    def keys(self, text: str, state: int = 0) -> None:
        for ch in text:
            code = self.x.keycode({"\n": 0xFF0D, "\b": 0xFF08}.get(ch, ord(ch)))
            shift = 1 if ch.isupper() else 0
            self.x.send(self.win, 1, self.x.input_event(2, code, self.win, 1, 1, state | shift))
            self.x.send(self.win, 2, self.x.input_event(3, code, self.win, 1, 1, state | shift))
        self.x.sync()

    def field(self, name: str) -> tuple[str, str]:
        """A field's text and what is composed in it."""
        n = self.session.ask({"find": {"by": "id", "text": name}})["found"]["nodes"][0]
        return n["value"], n.get("composing", "")

    def expect(self, name: str, want: tuple[str, str], seconds: float = 10) -> None:
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            got = self.field(name)
            if got == want:
                return
            time.sleep(0.02)
        self.assertEqual(self.field(name), want)

    def press(self, name: str) -> None:
        self.session.ask({"press": {"by": "id", "text": name}})


class FakeIbus(_OnXvfb):
    def test_keys_compose_and_type(self) -> None:
        with bus() as address:
            fake = Fake(address)
            with self.form({"IBUS_ADDRESS": address}) as s:
                # (the client connects beside the first frames)
                time.sleep(0.5)
                self.keys("ab")
                self.expect("name", ("", "ab"))
                self.keys(" ")
                self.expect("name", ("<ab>", ""))
                # a key it leaves types what it composed, then does its own
                self.keys("c\b")
                self.expect("name", ("<ab>", ""))
                self.keys("d")
                self.expect("name", ("<ab>", "d"))
                # a click elsewhere types it where it was
                self.press("notes")
                self.expect("name", ("<ab>d", ""))
                self.keys("e ")
                self.expect("notes", ("<e>", ""))
                # the window's focus lost
                self.keys("f")
                self.expect("notes", ("<e>", "f"))
                # (a key let go just before: the focus's loss is behind
                # another event, and the engine must still be told to forget)
                self.x.send(self.win, 2, self.x.input_event(3, self.x.keycode(ord("f")), self.win, 1, 1, 0))
                self.focus(False)
                self.expect("notes", ("<e>f", ""))
                self.focus(True)
                # an engine that says so: dropped
                self.keys("xg")
                self.expect("notes", ("<e>f", "g"))
                self.press("name")
                self.expect("notes", ("<e>f", ""))
                # the password's keys are nobody else's
                self.press("code")
                self.keys("hi ")
                self.expect("code", ("•••", ""))
                # (a dead key twice: its accent)
                self.x.request(self.x.struct.pack("<BBHBBxx", 100, 1, 0, 201, 2) + self.x.struct.pack("<2I", 0xFE51, 0xFE51))
                self.x.sync()
                time.sleep(0.2)
                for _ in range(2):
                    self.x.send(self.win, 1, self.x.input_event(2, 201, self.win, 1, 1, 0))
                    self.x.sync()
                    time.sleep(0.2)
                self.expect("code", ("••••", ""))
                self.assertTrue(s.ask({"settle": True})["settled"])
            told = fake.end()
        self.assertEqual(told[0], "SetCapabilities 9")
        # (the fake answers each call in a task of its own: any order)
        first = sorted(told[1:3])
        self.assertEqual(first[0], "FocusIn")
        self.assertRegex(first[1], r"^SetCursorLocation \d+ \d+ 1 \d+$")
        # the caret's places are the screen's: down the form as the fields go
        places = [tuple(map(int, t.split()[1:3])) for t in told if t.startswith("SetCursorLocation")]
        self.assertLess(places[0][1], max(y for _, y in places))
        self.assertIn("Reset", told)
        self.assertEqual([t for t in told if t.startswith("Focus")], ["FocusIn", "FocusOut", "FocusIn", "FocusOut"])

    def test_a_title_bar_s_field_composes_while_the_window_is_moved(self) -> None:
        """A window manager borrows the focus while it moves a window
        (NotifyGrab, NotifyUngrab): neither the program nor the input method
        hears of it where the program draws the title bar, so the word goes on."""
        with bus() as address:
            fake = Fake(address)
            with self.form({"IBUS_ADDRESS": address}, begin=lambda env: begin(env, "bar_form", BAR_FORM)):
                time.sleep(0.5)
                self.keys("ab")
                self.expect("name", ("", "ab"))
                self.focus(False, 1)
                self.focus(True, 2)
                self.keys("c")
                self.expect("name", ("", "abc"))
                self.keys(" ")
                self.expect("name", ("<abc>", ""))
                self.keys("d")
                self.expect("name", ("<abc>", "d"))
                self.focus(False)
                self.expect("name", ("<abc>d", ""))
                # (the field has ended its word before the bus has carried
                # the program's FocusOut to the fake, which `end` stops)
                time.sleep(1)
            told = fake.end()
        self.assertEqual([t for t in told if t.startswith("Focus")], ["FocusIn", "FocusOut"])

    def test_one_that_stops_answering_is_given_up(self) -> None:
        with bus() as address:
            fake = Fake(address)
            with self.form({"IBUS_ADDRESS": address}):
                time.sleep(0.5)
                self.keys("a")
                self.expect("name", ("", "a"))
                self.keys("qq")
                self.expect("name", ("aqq", ""))
                t = time.monotonic()
                self.keys("rs")
                self.expect("name", ("aqqrs", ""))
                self.assertLess(time.monotonic() - t, 0.4)
            fake.end()
        self.assertIn("myla-ui-ibus: the input method doesn't answer", self.err)

    def test_one_that_goes_away_and_one_that_comes_later(self) -> None:
        with bus() as address:
            with self.form({"IBUS_ADDRESS": address}):
                self.keys("a")
                self.expect("name", ("a", ""))
                fake = Fake(address)
                self.focus(False)
                time.sleep(0.2)
                self.focus(True)
                time.sleep(0.5)
                self.keys("b")
                self.expect("name", ("a", "b"))
                fake.end()
                self.keys("c")
                self.expect("name", ("abc", ""))

    def test_turned_off(self) -> None:
        with bus() as address:
            fake = Fake(address)
            with self.form({"IBUS_ADDRESS": address, "MYLA_UI_INPUT_METHOD": "off"}):
                time.sleep(0.3)
                self.keys("ab ")
                self.expect("name", ("ab ", ""))
            self.assertEqual(fake.end(), [])


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(LINUX, "IBus is Linux's")
@unittest.skipUnless(DAEMON, NO_DAEMON)
class OnWayland(unittest.TestCase):
    # evdev's numbers
    CODES = {"a": 30, "b": 48, "c": 46, "d": 32, "e": 18, "q": 16, "z": 44, " ": 57, "\b": 14, "\N{ACUTE ACCENT}": 13,
             "t": 20, "i": 23, "n": 49, "g": 34, "s": 31}

    @contextlib.contextmanager
    def form(self, env: dict[str, str], scale: int = 1, keymap: str = KEYMAP, **more: int):
        """The form on a compositor without text-input-v3 (`more`: what else
        it has), focused, its first field pressed. The compositor answers in a
        thread; `self.on` is its lock."""
        with tempfile.TemporaryDirectory(dir="/tmp", prefix="myla-way-") as d:
            c = self.c = Compositor(d, keymap, {k: v for k, v in GLOBALS.items() if k != "zwp_text_input_manager_v3"} | more, scale)
            self.on, going = threading.Lock(), True

            def serve() -> None:
                c.accept()
                while going and c.open:
                    with self.on:
                        c.pump(0.005)
                    time.sleep(0.001)

            thread = threading.Thread(target=serve, daemon=True)
            thread.start()
            s = self.session = Session(env | {"WAYLAND_DISPLAY": "wayland-test", "XDG_RUNTIME_DIR": d, "DISPLAY": ""}, begin=begin)
            try:
                s.hello()
                self.focus(True)
                s.ask({"press": {"by": "id", "text": "name"}})
                yield s
            finally:
                going = False
                thread.join(10)
                for f in (s.file, s.sock):
                    f.close()
                s.proc.kill()
                self.err = s.proc.communicate()[1]
                c.end()

    def focus(self, on: bool) -> None:
        with self.on:
            if on:
                self.c.focus()
            else:
                self.c.send(self.c.find("wl_keyboard"), "leave", self.c.next_serial(), self.c.surface())

    def keys(self, text: str, mods: int = 0) -> None:
        with self.on:
            self.c.mods(mods)
            for ch in text:
                self.c.key(self.CODES[ch])
            self.c.mods()

    field, expect, press = _OnXvfb.field, _OnXvfb.expect, _OnXvfb.press

    def test_keys_compose_and_type(self) -> None:
        with bus() as address:
            fake = Fake(address)
            with self.form({"IBUS_ADDRESS": address}, scale=2) as s:
                time.sleep(0.5)
                self.keys("ab")
                self.expect("name", ("", "ab"))
                self.keys(" ")
                self.expect("name", ("<ab>", ""))
                # all at once, a key it leaves among them
                self.keys("ab c\bd")
                self.expect("name", ("<ab><ab>", "d"))
                # a click elsewhere types it where it was
                self.press("notes")
                self.expect("name", ("<ab><ab>d", ""))
                self.keys("e ")
                self.expect("notes", ("<e>", ""))
                # one held down is asked of it each time it repeats
                with self.on:
                    self.c.key(self.CODES["b"], True)
                end = time.monotonic() + 10
                while len(self.field("notes")[1]) < 4 and time.monotonic() < end:
                    time.sleep(0.02)
                with self.on:
                    self.c.key(self.CODES["b"], False)
                self.assertRegex(self.field("notes")[1], "^bbbb+$")
                # the window's focus lost
                self.keys(" a")
                # (how often it repeated is the machine's: what it typed is
                # read once the keys after it are done)
                end = time.monotonic() + 10
                while self.field("notes")[1] != "a" and time.monotonic() < end:
                    time.sleep(0.02)
                was, composing = self.field("notes")
                self.assertEqual(composing, "a")
                self.assertRegex(was, "^<e><bbbb+>$")
                self.focus(False)
                self.expect("notes", (was + "a", ""))
                self.focus(True)
                self.keys("d ")
                self.expect("notes", (was + "a<d>", ""))
                # the password's keys are nobody else's; a dead key there is
                # the window's own
                self.press("code")
                self.keys("ab ")
                self.expect("code", ("•••", ""))
                self.keys("\N{ACUTE ACCENT}e")
                self.expect("code", ("••••", ""))
                self.assertTrue(s.ask({"settle": True})["settled"])
                time.sleep(0.5)
            told = fake.end()
        self.assertEqual(told[0], "SetCapabilities 9")
        # the caret's places are the window's own, in points
        places = [tuple(map(int, t.split()[1:])) for t in told if t.startswith("SetCursorLocation")]
        self.assertTrue(places and all(t.startswith("SetCursorLocationRelative ") for t in told if t.startswith("SetCursorLocation")), told)
        x, y, w, h = places[0]
        self.assertTrue(10 < x < 40 and 10 < y < 40 and w == 1 and 10 < h < 30, places[0])
        self.assertLess(y, max(p[1] for p in places))
        self.assertLess(max(p[0] for p in places), 300)
        self.assertLess(max(p[1] for p in places), 200)
        self.assertIn("Reset", told)
        self.assertEqual([t for t in told if t.startswith("Focus")], ["FocusIn", "FocusOut", "FocusIn", "FocusOut"])

    def test_one_that_stops_answering_is_given_up(self) -> None:
        with bus() as address:
            fake = Fake(address)
            with self.form({"IBUS_ADDRESS": address}):
                time.sleep(0.5)
                self.keys("aqq")
                self.expect("name", ("aqq", ""))
                self.keys("de")
                self.expect("name", ("aqqde", ""), 2)
            fake.end()
        self.assertIn("myla-ui-ibus: the input method doesn't answer", self.err)

    def test_none_where_the_compositor_speaks_to_it(self) -> None:
        with bus() as address:
            fake = Fake(address)
            with self.form({"IBUS_ADDRESS": address}, zwp_text_input_manager_v3=1):
                time.sleep(0.5)
                self.keys("ab ")
                self.expect("name", ("ab ", ""))
                with self.on:
                    text = self.c.find("zwp_text_input_v3")
                    self.c.send(text, "enter", self.c.surface())
                    self.c.send(text, "preedit_string", "tiê", 4, 4)
                    self.c.send(text, "done", 1)
                self.expect("name", ("ab ", "tiê"))
            self.assertEqual(fake.end(), [])

    def test_telex_types_vietnamese(self) -> None:
        lib = xkbcommon()
        if not telex_engine() or lib is None:
            self.skipTest("needs IBus with a Telex engine (ibus, ibus-unikey) and libxkbcommon")
        with ibus(":0") as env, self.form(env, keymap=compiled(lib, "us")[1]):
            time.sleep(0.5)
            self.keys("tiees")
            self.expect("name", ("", "tiế"))
            self.keys("ng ")
            self.expect("name", ("tiếng ", ""))

    @unittest.skipUnless(BUILD_TARGET == "x86_64-linux", "this machine's compositors")
    def test_under_real_compositors(self) -> None:
        for name, wants in (("weston", ["SetCapabilities 9"]), ("mutter", [])):
            with self.subTest(compositor=name):
                if not shutil.which(name):
                    self.skipTest(f"{name} isn't installed")
                # (a compositor's helpers may still write there as it ends)
                d = tempfile.mkdtemp(prefix="way_", dir="/tmp")
                self.addCleanup(shutil.rmtree, d, True)
                with bus() as address:
                    fake = Fake(address)
                    c = RealCompositor(name, d)
                    try:
                        s = Session(c.env | {"IBUS_ADDRESS": address}, begin=begin)
                        s.hello()
                        self.assertTrue(s.ask({"settle": True})["settled"])
                        time.sleep(1)
                        s.proc.kill()
                        s.end()
                    finally:
                        c.stop()
                    self.assertEqual(fake.end(), wants)


def telex_engine() -> str:
    """The engine that types Telex, by what is installed: "" for none."""
    if not shutil.which("ibus-daemon"):
        return ""
    if os.path.exists("/usr/share/ibus/component/unikey.xml"):
        return "Unikey"
    return "m17n:vi:telex" if os.path.exists("/usr/share/m17n/vi-telex.mim") else ""


@contextlib.contextmanager
def ibus(display: str):
    """ibus-daemon with the Telex engine on a bus and a home of its own: the
    environment to run a program in, its display `display`."""
    with tempfile.TemporaryDirectory(dir="/tmp", prefix="myla-ibus-home-") as home, bus() as address:
        env = {"HOME": home, "XDG_CONFIG_HOME": home + "/.config", "XDG_CACHE_HOME": home + "/.cache",
               "XDG_RUNTIME_DIR": home, "DBUS_SESSION_BUS_ADDRESS": address, "DISPLAY": display}
        full = {k: v for k, v in dict(os.environ, **env).items() if k not in ("WAYLAND_DISPLAY", "IBUS_ADDRESS")}
        daemon = subprocess.Popen(["ibus-daemon", "--xim", "--panel", "disable", "--emoji-extension", "disable",
                                   "--config", "default", "--cache", "none"], env=full,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(100):
                subprocess.run(["ibus", "engine", telex_engine()], env=full, capture_output=True, timeout=30)
                now = subprocess.run(["ibus", "engine"], env=full, capture_output=True, text=True, timeout=30)
                if now.stdout.strip() == telex_engine():
                    break
                time.sleep(0.1)
            assert now.stdout.strip() == telex_engine(), now.stderr
            yield env
        finally:
            daemon.terminate()
            daemon.wait(10)


@unittest.skipUnless(LINUX and telex_engine(), "no IBus with a Telex engine is installed (Debian and Ubuntu: ibus, ibus-unikey)")
class RealIbus(_OnXvfb):
    def test_telex_types_vietnamese(self) -> None:
        with ibus(f":{self.display}") as env:
            env.pop("DISPLAY")
            with self.form(env):
                time.sleep(0.5)
                self.keys("tiees")
                self.expect("name", ("", "tiế"))
                self.keys("ng ")
                self.expect("name", ("tiếng ", ""))
                self.keys("Vieejt")
                self.expect("name", ("tiếng ", "Việt"))
                self.press("notes")
                self.expect("name", ("tiếng Việt", ""))
                self.keys("chaof")
                self.expect("notes", ("", "chào"))


# What Windows' input method interface (imm32) is told: the caret's place
# for its list of candidates, no context in a secret text (MYLA-1874).
PLACES = """import std.window as window
import std.window.com as com
import std.task as task
from std.window import TextInput

fun told(hwnd: int64) {
    let himc = com.call(com.function("imm32.dll", "ImmGetContext"), [hwnd])
    let out = com.words([0, 0, 0, 0])
    let got = com.call(com.function("imm32.dll", "ImmGetCandidateWindow"), [himc, 0, out])
    let at = com.word_at(out + 8)
    print(f"context {himc != 0}, candidates at {at & 4294967295i64} {at >> 32}")
}

#main
async fun main() {
    var w = window.open("input methods", 240, 120).expect("a window")
    let k = w.waker()
    for (y, secret) in [(30, false), (60, true), (60, false)] {
        w.set_text_input(Some(TextInput { x: 20, y: y, width: 1, height: 16, secure: secret, multiline: false }))
        await task.sleep(300)
        told(w.id())
    }
    w.close()
}
"""


# The same of a window without the system's frame, whose title bar's parts and
# requests share the window's record and its messages with the input method.
BARE_PLACES = PLACES.replace("240, 120)", "240, 120, framed: false)").replace("    w.close()\n", """    w.set_parts([(window.WindowPart.Caption, image.rect(0, 0, 240, 30))])
    w.request(window.WindowRequest.Maximize)
    await task.sleep(500)
    print(f"maximised {com.call(com.function("user32.dll", "IsZoomed"), [w.id()]) & 4294967295i64}")
    w.set_text_input(Some(TextInput { x: 20, y: 5, width: 1, height: 16, secure: false, multiline: false }))
    await task.sleep(300)
    told(w.id())
    w.close()
""").replace("import std.window as window\n", "import std.window as window\nimport std.image as image\n", 1)


@unittest.skipIf(ON_WINDOWS, "an input method of Windows' own is MYLA-1878's check")
@unittest.skipUnless(HAVE_TOOLS and wine() and shutil.which("Xvfb"), "needs the Windows build tools, Wine and Xvfb")
class UnderWine(windows.UnderWine):
    """IMM32 as Wine has it (MYLA-1874), not Windows' own."""

    # (test_window_windows.py's own cases aren't this suite's)
    test_the_window_s_place_on_the_screen = None
    test_the_bridges_get_it = None

    def test_the_candidates_stand_at_the_caret(self) -> None:
        exe = self.build("places", PLACES)
        p = subprocess.run([*wine(), exe], env=self.env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, text=True, encoding="utf-8", timeout=120)
        self.assertEqual(p.stdout.splitlines(), ["context true, candidates at 20 46", "context false, candidates at 0 0",
                                                 "context true, candidates at 20 76"])

    def test_beside_a_title_bar_of_the_program_s_own(self) -> None:
        exe = self.build("bare_places", BARE_PLACES)
        p = subprocess.run([*wine(), exe], env=self.env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, text=True, encoding="utf-8", timeout=120)
        self.assertEqual(p.stdout.splitlines(), ["context true, candidates at 20 46", "context false, candidates at 0 0",
                                                 "context true, candidates at 20 76", "maximised 1",
                                                 "context true, candidates at 20 21"])

    @unittest.skipUnless(LINUX and telex_engine() and DAEMON and shutil.which("xdotool"),
                         "no IBus with a Telex engine, or no xdotool, is installed (ibus, ibus-unikey, xdotool)")
    def test_telex_through_imm32(self) -> None:
        """IBus as Wine's X input method: its engine's composition comes to
        the program as WM_IME_COMPOSITION."""
        exe = self.build("form", FORM)
        display = self.env["DISPLAY"]
        with ibus(display) as env:
            env = dict(self.env, **env, XMODIFIERS="@im=ibus")
            s = Session({}, begin=lambda more: subprocess.Popen(
                [*wine(), exe], env=dict(env, **more), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, text=True, encoding="utf-8"))
            try:
                s.hello()
                found = ""
                for _ in range(100):
                    found = subprocess.run(["xdotool", "search", "--onlyvisible", "--name", "Myla"], env=env,
                                           capture_output=True, text=True).stdout.split()
                    if found:
                        break
                    time.sleep(0.1)
                subprocess.run(["xdotool", "windowfocus", "--sync", found[-1]], env=env, timeout=30)
                time.sleep(0.5)
                s.ask({"press": {"by": "id", "text": "name"}})
                time.sleep(0.3)

                def keys(*ks: str) -> None:
                    for k in ks:
                        subprocess.run(["xdotool", "key", k], env=env, timeout=30)
                        time.sleep(0.05)

                def expect(name: str, want: tuple[str, str]) -> None:
                    got = None
                    for _ in range(100):
                        n = s.ask({"find": {"by": "id", "text": name}})["found"]["nodes"][0]
                        got = n["value"], n.get("composing", "")
                        if got == want:
                            return
                        time.sleep(0.05)
                    self.assertEqual(got, want)
                keys(*"tiees")
                expect("name", ("", "tiế"))
                keys(*"ng", "space", *"Vieejt")
                expect("name", ("tiếng ", "Việt"))
                # typed once, by the program
                s.ask({"press": {"by": "id", "text": "notes"}})
                expect("name", ("tiếng Việt", ""))
                keys(*"chaof")
                expect("notes", ("", "chào"))
            finally:
                for c in (s.file, s.sock):
                    c.close()
                s.proc.kill()
                s.proc.communicate()


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(HAVE_WASM, WASM_SKIP)
@unittest.skipUnless(_have_playwright(), "the browser test needs Node's playwright with its Chromium")
class Browser(unittest.TestCase):
    """The form in Chromium, composed in through the browser's own input
    method interface (MYLA-1875; `data/input_method_browser.js`)."""

    def test_a_page_composes(self) -> None:
        printing = FORM.replace("self.name = s", 'self.name = s; print(f"name {s}")').replace(
            "self.notes = s", 'self.notes = s; print(f"notes {s.replace(\"\\n\", \"/\")}")')
        with tempfile.TemporaryDirectory() as tmp:
            for f in PAGE_FILES:
                shutil.copy(os.path.join(_REPO, "tools", "wasm", f), tmp)
            build_wasm(write_program(tmp, printing, "form.my"), os.path.join(tmp, "form.wasm"))
            shots = os.environ.get("MYLA_WINDOW_SHOTS", "")
            p = subprocess.run(["node", os.path.join(_REPO, "tests", "burn", "data", "input_method_browser.js"), tmp,
                                *([shots] if shots else [])], capture_output=True, text=True, timeout=300)
            self.assertEqual(p.returncode, 0, p.stderr)
            got = json.loads(p.stdout)
        self.assertNotIn("failure", got, got.get("failure"))
        for name in ("mirror", "plain"):
            with self.subTest(page=name):
                g = got[name]
                self.assertEqual((g["errors"], g["state"]), ([], "running"))
                # nowhere to type yet: no touch keyboard asked for
                self.assertFalse(g["start"]["typed"])
                if name == "plain":
                    self.assertEqual((g["start"]["mode"], g["composing"]["mode"]), ("none", "text"))
                self.assertEqual(g["typed"], ["~t|1", "~tiê|2", "~tiến|4", *"tiến"])
                self.assertEqual(g["cancelled"], ["~x|1", "~|0", "~|0"])
                self.assertEqual(g["clicked"], ["~gz|2"])
                self.assertEqual(g["last"], ["~に|1", "~日本|2", "日", "本", f"<{0x110000}>", "<111>", "o", "<107>", "k"])
                self.assertEqual(g["log"].splitlines(), ["name tiến", "name tiếngz", "notes 日本", "notes 日本/",
                                                         "notes 日本/o", "notes 日本/ok"])
                # the page's element stands at the caret meanwhile
                for at in ("composing", "notes"):
                    for k, v in (("x", 0), ("y", 1), ("h", 2)):
                        self.assertAlmostEqual(g[at][k], g[at]["caret"][v], delta=1.0, msg=f"{at}: {g[at]}")
                self.assertGreater(g["notes"]["y"], g["composing"]["y"] + 40)


del _OnXvfb

if __name__ == "__main__":
    unittest.main()
