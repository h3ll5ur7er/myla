"""Burn test: `std.window` (MYLA-985, MYLA-986).

- the headless backend: a window's first event, injected events in order,
  frames asked for and their virtual clock, a picture presented whole and
  by damaged rectangles, a resize, the close; the same in the interpreter
  and natively;
- `open` under `MYLA_WINDOW=headless`, its events read from
  `MYLA_WINDOW_EVENTS`, so a whole program runs in a suite;
- `open` with no display: `NoDisplay`, never a hang;
- X11 under `Xvfb` (skipped, saying so, where it isn't installed): a window
  opened, a picture presented whole and by a damaged rectangle and read
  back with GetImage, equal to the headless window's; then keys, buttons,
  the wheel, motion, focus and the close button sent to it by a tiny X
  client in Python (SendEvent) and printed by the program; the scale from
  `Xft.dpi`; a display over TCP; a display that isn't there; the window's
  place on the screen (MYLA-1590) after the server moved it and after a
  window manager's synthetic ConfigureNotify, headless too.

std.window's own `#test` cases cover the text form of events, the key
conversions and the pixel conversion."""
import os
import shutil
import socket
import subprocess
import tempfile
import time
import unittest
from unittest import mock

from ._native import (
    CAN_BUILD_NATIVE,
    SKIP_REASON,
    BUILD_TARGET,
    Program,
    build_and_run_full,
    native_build,
    run_argv,
    selfhost_run,
    write_program,
)
from ._tools import STDLIB_ROOT, selfhost_tool

HEADLESS = """import std.window as window
from std.window import Window, Event, Key, Modifiers, Button
import std.draw as draw
import std.image as image
from std.image import Rect

fun show(e: Option<Event>) -> str {
    return match e {
        Some(ev) => f"{ev}"
        None => "none"
    }
}

#main
async fun main() {
    var w = window.headless(16, 8, 2.0)
    print(show(await w.next_event()))
    w.inject(Event.Key(Key.Char('a'), window.modifiers(true, false, false, false), true))
    w.inject(Event.Text("A"))
    w.request_frame()
    w.inject(Event.PointerButton(Button.Left, true, 3.5, 4.0))
    print(show(await w.next_event()))
    print(show(await w.next_event()))
    print(show(await w.next_event()))
    print(show(await w.next_event()))
    print(show(await w.next_event()))
    w.request_frame()
    w.advance(1000)
    print(show(await w.next_event()))
    print(w.now())

    // a picture: all of it, then one rectangle of another
    var c = draw.blank(16, 8, image.rgb(255u8, 255u8, 255u8))
    c.fill_rect(0.0, 0.0, 4.0, 4.0, draw.Paint.Solid(image.rgb(255u8, 0u8, 0u8)))
    match w.present(c.image, []) {
        Ok(()) => print("presented")
        Err(e) => print(f"{e}")
    }
    let p = w.picture()
    print(f"{p.color_at(1, 1)} {p.color_at(10, 5)}")
    var d = draw.blank(16, 8, image.rgb(0u8, 0u8, 255u8))
    let r = w.present(d.image, [image.rect(8, 0, 8, 8)])
    let q = w.picture()
    print(f"{q.color_at(1, 1)} {q.color_at(10, 5)} {w.presented()}")
    match w.present(draw.blank(4, 4, image.rgb(0u8, 0u8, 0u8)).image, []) {
        Ok(()) => print("presented the wrong size")
        Err(e) => print(f"{e}")
    }

    // a resize and the close
    w.inject(Event.Resize(20, 10, 1.0))
    print(show(await w.next_event()))
    print(f"{w.size().0}x{w.size().1} at {w.scale()}, picture {w.picture().width}x{w.picture().height}")
    w.set_title("counter")
    print(w.title())
    w.inject(Event.Close)
    print(show(await w.next_event()))
    w.close()
    w.inject(Event.Focus(true))
    print(show(await w.next_event()))
    match w.present(d.image, []) {
        Ok(()) => print("presented when closed")
        Err(e) => print(f"{e}")
    }
}
"""
HEADLESS_OUT = """resize 16 8 2
key shift+a down
text A
button left down 3.5 4
frame 0
none
frame 16667667
33334334
presented
#ff0000ff #ffffffff
#ff0000ff #0000ffff 2
mismatch: a 4x4 picture for a 16x8 window
resize 20 10 1
20x10 at 1, picture 20x10
counter
close
none
the window is closed
"""

OPENED = """import std.window as window

#main
async fun main() {
    var w = match window.open("test", 32, 16) {
        Ok(w) => w
        Err(e) => {
            print(f"{e}")
            return
        }
    }
    var n = 0
    while let Some(e) = await w.next_event() {
        print(f"{e}")
        n += 1
    }
    print(f"{n} events, headless {w.is_headless()}")
}
"""


# A window's waker (MYLA-1190) on the headless backend: a wake before the
# look, several coalesced, the order after events and a frame, a wake from
# another task, a copy of the waker, a wake after the close; the text form.
WAKER_HEADLESS = """import std.window as window
import std.task as task
from std.window import Window, Event, Waker

fun show(e: Option<Event>) -> str {
    return match e {
        Some(ev) => f"{ev}"
        None => "none"
    }
}

async fun wakes(wk: Waker, n: int) {
    await task.yield()
    for i in 0..n {
        wk.wake()
    }
}

#main
async fun main() {
    var w = window.headless(8, 8, 1.0)
    let wk = w.waker()
    print(show(await w.next_event()))
    print(show(await w.next_event()))
    wk.wake()
    wk.wake()
    wk.wake()
    print(show(await w.next_event()))
    print(show(await w.next_event()))
    wk.wake()
    w.inject(Event.Text("a"))
    w.request_frame()
    print(show(await w.next_event()))
    print(show(await w.next_event()))
    print(show(await w.next_event()))
    print(show(await w.next_event()))
    async let t = wakes(wk, 5)
    await t
    print(show(await w.next_event()))
    let again = w.waker()
    again.wake()
    print(show(await w.next_event()))
    print(show(await w.next_event()))
    w.close()
    wk.wake()
    print(show(await w.next_event()))
    match window.parse_event("wake") {
        Ok(e) => print(f"parsed {e} {e == Event.Wake}")
        Err(why) => print(why)
    }
}
"""
WAKER_HEADLESS_OUT = """resize 8 8 1
none
wake
none
text a
frame 0
wake
none
wake
wake
none
none
parsed wake true
"""

# 1,000 wakes from another task, each after a message in a channel: the
# reader drains the channel only on `Wake`, so a lost wake leaves it
# waiting for good (on X11) or looking forever (headless, which never
# waits: it yields and looks again). Every message is seen, in order, and
# there are no more `Wake`s than `wake()`s. On X11 also: a wake before the
# wait, one during it, and 300 ms of nothing costing no CPU (the task's
# CPU ticks from /proc/self/stat, the loop's turns counted).
WAKER_STORM = """import std.window as window
import std.task as task
import std.time as time
import std.fs as fs
import std.str as str_m
import std.num as num
from std.window import Window, Event, Waker

async fun produce(wk: Waker, ch: task.Channel<int>, n: int) {
    for i in 0..n {
        let r = await ch.send(i)
        wk.wake()
        if i % 7 == 0 {
            await task.yield()
        }
    }
}

async fun late(wk: Waker, ms: int) {
    await task.sleep(ms)
    wk.wake()
}

// The process's CPU time in clock ticks (user + system), -1 without /proc.
fun cpu_ticks() -> int64 {
    let Ok(s) = fs.read_to_string("/proc/self/stat") else {
        return -1
    }
    let rest = s[s.rfind(")").unwrap_or(0) + 2:]
    let fields = rest.split(" ")
    return num.parse_int(fields[11]).unwrap_or(0) + num.parse_int(fields[12]).unwrap_or(0)
}

// Events until a `Wake`: how many other events came first (-1: the window ended).
async fun until_wake(win: Window, headless: bool) -> (Window, int) {
    var w = win
    var others = 0
    while true {
        match await w.next_event() {
            Some(Wake) => { return (w, others) }
            Some(_) => { others += 1 }
            None => {
                if !headless {
                    return (w, -1)
                }
                await task.yield()
            }
        }
    }
    return (w, -1)
}

#main
async fun main() {
    var w = match window.open("wakes", 32, 16) {
        Ok(w) => w
        Err(e) => {
            print(f"{e}")
            return
        }
    }
    let headless = w.is_headless()
    let wk = w.waker()
    wk.wake()
    let (w1, before) = await until_wake(w, headless)
    w = w1
    print(f"before the wait: {before >= 0}")

    let n = 1000
    let ch: task.Channel<int> = task.unbounded()
    async let p = produce(wk, ch, n)
    var got = 0
    var wakes = 0
    var in_order = true
    while got < n {
        let (w2, others) = await until_wake(w, headless)
        w = w2
        if others < 0 {
            break
        }
        wakes += 1
        while let Ok(v) = await ch.try_recv() {
            if v != got {
                in_order = false
            }
            got += 1
        }
    }
    await p
    print(f"storm: {got} messages, in order {in_order}, wakes between 1 and {n}: {wakes >= 1 && wakes <= n}")
    if headless {
        return
    }

    // a wake during the wait, 300 ms away: nothing else meanwhile
    let t0 = time.now_ms()
    let c0 = cpu_ticks()
    async let l = late(wk, 300)
    var turns = 0
    while time.now_ms() - t0 < 250 {
        let (w3, others) = await until_wake(w, headless)
        w = w3
        turns += 1
    }
    await l
    let ms = time.now_ms() - t0
    let ticks = cpu_ticks() - c0
    print(f"during the wait: woken after 300 ms: {ms >= 300 && ms < 2000}, turns {turns <= 2}, idle {ticks <= 3}")
    if ticks > 3 || turns > 2 {
        print(f"  ({ms} ms, {turns} turns, {ticks} ticks)")
    }
    w.close()
}
"""


# The clipboard, the selection, the pointer's shape and the frame's colours
# of headless windows (MYLA-1042, MYLA-1043, MYLA-1432): a window's own
# clipboard, its copies', another window's after `share_clipboard`, the
# selection apart from it, the text kept exactly (non-ASCII, empty, a line
# break); the cursor and the frame colours recorded; a closed window's
# clipboard `Closed`.
CLIPBOARD_HEADLESS = """import std.window as window
import std.image as image
import std.bytes as bytes
from std.window import Window, Cursor, CursorImage, FrameColors

fun said(r: Result<str, window.WindowError>) -> str {
    return match r {
        Ok(t) => f"'{t}'"
        Err(e) => f"error: {e}"
    }
}

#main
async fun main() {
    var a = window.headless(8, 8, 1.0)
    var b = window.headless(8, 8, 1.0)
    print(said(await a.clipboard()))
    let put = await a.set_clipboard("grüße, 世界 😀")
    print(said(await a.clipboard()))
    print(said(await b.clipboard()))
    b.share_clipboard(a)
    print(said(await b.clipboard()))
    let again = await b.set_clipboard("two\\nlines")
    print(said(await a.clipboard()))
    var copy = a
    let empty = await copy.set_clipboard("")
    print(said(await b.clipboard()))
    let sel = await a.set_selection("picked")
    print(f"{said(await b.selection())} {said(await b.clipboard())}")

    // several formats at once: a text is one of them
    let put_more = await a.set_clipboard_data([("image/png", [137u8, 80u8]), ("text/plain", bytes.from_str("a picture"))])
    print(f"{said(await b.clipboard())} {(await b.clipboard_data("image/png")).unwrap_or(None) == Some([137u8, 80u8])}")
    print((await b.clipboard_formats()).unwrap_or([]).join(" "))
    let put_text = await b.set_clipboard("text")
    print(f"{(await a.clipboard_formats()).unwrap_or([]).join(" ")} {(await a.clipboard_data("image/png")).is_err()} {(await a.clipboard_data("image/png")).unwrap_or(None) == None}")

    print(a.cursor() == Cursor.Arrow)
    a.set_cursor(Cursor.Text)
    a.set_cursor(Cursor.ResizeTopLeft)
    print(a.cursor() == Cursor.ResizeTopLeft)
    let brush = Cursor.Picture(CursorImage { image: image.new<uint8>(8, 8, image.Layout.Rgba, 9u8), x: 3, y: 4 })
    a.set_cursor(brush)
    print(f"{a.cursor() == brush} {a.cursor() == Cursor.Hidden}")
    print(a.frame_colors() == window.no_frame_colors())
    let ink = image.rgb(32u8, 33u8, 36u8)
    a.set_frame_colors(true, caption: Some(ink))
    let f = a.frame_colors()
    print(f"{f.dark} {f.caption == Some(ink)} {f.text == None} {f.border == None}")

    a.close()
    print(said(await a.clipboard()))
    print((await a.clipboard_formats()).is_err())
    match await a.set_clipboard("late") {
        Ok(()) => print("set when closed")
        Err(e) => print(f"{e}")
    }
}
"""
CLIPBOARD_HEADLESS_OUT = """''
'grüße, 世界 😀'
''
'grüße, 世界 😀'
'two
lines'
''
'picked' ''
'a picture' true
image/png text/plain
text/plain false true
true
true
true false
true
true true true true
error: the window is closed
true
the window is closed
"""


# data/window_misfits.my, on every system (MYLA-2120): run here headless and
# under Xvfb, by test_window_wayland.py, test_window_windows.py and
# test_window_page.py there.
MISFITS = os.path.join(os.path.dirname(__file__), "data", "window_misfits.my")
MISFITS_OUT = """window 40x30
whole: shown
nothing: mismatch: a 40x30 rgba picture needs 4800 samples, got 0
a sample short: mismatch: a 40x30 rgba picture needs 4800 samples, got 4799
short, a part it has: mismatch: a 40x30 rgba picture needs 4800 samples, got 2400
a sample long: mismatch: a 40x30 rgba picture needs 4800 samples, got 4801
rgb, short: mismatch: a 40x30 rgb picture needs 3600 samples, got 3597
rgb, long: mismatch: a 40x30 rgb picture needs 3600 samples, got 4800
part -5,-5 2147483647x2147483647: shown
part 39,29 2147483647x2147483647: shown
part -2147483648,0 2147483647x2147483647: shown
part 2147483647,2147483647 2147483647x2147483647: shown
part 0,0 -1x-1: shown
part 5,5 -2147483648x3: shown
shows the whole one: true
"""


def run_both(source: str, env: dict[str, str]) -> tuple[str, str, int]:
    with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, env):
        path = write_program(tmp, source)
        interp = selfhost_run(path)
        native = build_and_run_full(Program(path), argv0=path)
    assert interp == native, f"interpreter {interp!r} != native {native!r}"
    return interp


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class Headless(unittest.TestCase):
    def test_events_frames_pictures_and_the_close(self):
        self.assertEqual(run_both(HEADLESS, {}), (HEADLESS_OUT, "", 0))

    def test_a_waker(self):
        self.assertEqual(run_both(WAKER_HEADLESS, {}), (WAKER_HEADLESS_OUT, "", 0))

    def test_the_clipboard_the_cursor_and_the_frame_colours(self):
        self.assertEqual(run_both(CLIPBOARD_HEADLESS, {}), (CLIPBOARD_HEADLESS_OUT, "", 0))

    def test_a_thousand_wakes_from_another_task_none_lost(self):
        out = run_both(WAKER_STORM, {"MYLA_WINDOW": "headless"})
        self.assertEqual(out, ("before the wait: true\nstorm: 1000 messages, in order true, wakes between 1 and 1000: true\n",
                               "", 0))

    def test_open_under_myla_window_headless(self):
        with tempfile.TemporaryDirectory() as d:
            events = os.path.join(d, "events.txt")
            with open(events, "w", encoding="utf-8") as fh:
                fh.write("key ctrl+q down\n# a comment\n\ntext hi there\nscroll 0 -1\nfocus out\nclose\n")
            env = {"MYLA_WINDOW": "headless", "MYLA_WINDOW_EVENTS": events, "MYLA_WINDOW_SCALE": "1.5"}
            out = run_both(OPENED, env)
        self.assertEqual(out, ("resize 32 16 1.5\nkey ctrl+q down\ntext hi there\nscroll 0 -1\nfocus out\nclose\n"
                               "6 events, headless true\n", "", 0))

    def test_a_bad_events_file_is_an_error(self):
        with tempfile.TemporaryDirectory() as d:
            events = os.path.join(d, "events.txt")
            with open(events, "w", encoding="utf-8") as fh:
                fh.write("key a down\nwiggle 3\n")
            out = run_both(OPENED, {"MYLA_WINDOW": "headless", "MYLA_WINDOW_EVENTS": events})
        self.assertEqual(out, (f"no display: {events}:2: unknown event 'wiggle'\n", "", 0))

    def test_a_picture_whose_list_is_of_another_length(self):
        with open(MISFITS, encoding="utf-8") as fh:
            self.assertEqual(run_both(fh.read(), {"MYLA_WINDOW": "headless"}), (MISFITS_OUT, "", 0))

    @unittest.skipIf(BUILD_TARGET in ("wasm32-wasi", "x86_64-windows"), "Linux's X11: DISPLAY means nothing to Windows' or wasm32's programs")
    def test_no_display_is_an_error_not_a_hang(self):
        env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "MYLA_WINDOW")}
        with mock.patch.dict(os.environ, env, clear=True):
            out = run_both(OPENED, {})
        self.assertEqual(out, ("no display: DISPLAY is not set\n", "", 0))


# A headless window's place on its imagined screen (MYLA-1590): (0, 0),
# then where `set_origin` puts it; a client point on the screen; none once
# closed.
ORIGIN_HEADLESS = """import std.window as window

fun show(o: Option<(int, int)>) -> str {
    return match o {
        Some((x, y)) => f"({x}, {y})"
        None => "none"
    }
}

fun main() {
    var w = window.headless(40, 30, 2.0)
    print(show(w.origin()))
    w.set_origin(100, -20)
    print(show(w.origin()))
    print(show(w.to_screen(5, 6)))
    w.close()
    print(show(w.origin()))
}
"""
ORIGIN_HEADLESS_OUT = "(0, 0)\n(100, -20)\n(105, -14)\nnone\n"


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class Origin(unittest.TestCase):
    def test_a_headless_windows_place_on_the_screen(self):
        self.assertEqual(run_both(ORIGIN_HEADLESS, {}), (ORIGIN_HEADLESS_OUT, "", 0))


# --- X11 under Xvfb (MYLA-986) ----------------------------------------------------

# A window opened on the display, a picture presented, read back with
# GetImage and compared with the same picture presented to a headless
# window; then its events printed until the close.
X11_PROGRAM = """import std.window as window
from std.window import Window
import std.draw as draw
import std.image as image

fun picture(w: int, h: int) -> image.Image8 {
    var c = draw.blank(w, h, image.rgb(250u8, 250u8, 250u8))
    c.fill(draw.rounded_rect(2.0, 2.0, 40.0, 20.0, 5.0), draw.Paint.Solid(image.rgb(10u8, 132u8, 255u8)))
    c.text_bitmap("Hi", 8, 6, image.rgb(255u8, 255u8, 255u8))
    c.fill_rect(50.0, 4.0, 9.0, 9.0, draw.Paint.Solid(image.rgba(200u8, 30u8, 40u8, 128u8)))
    return c.image
}

#main
async fun main() {
    var w = match window.open("std.window under Xvfb", 64, 32) {
        Ok(w) => w
        Err(e) => {
            print(f"{e}")
            return
        }
    }
    let p = picture(64, 32)
    match w.present(p, []) {
        Ok(()) => {}
        Err(e) => print(f"present: {e}")
    }
    // a second picture over a damaged rectangle only
    var q = p
    for i in 0..q.data.len() {
        if i % 4 != 3 { q.data[i] = 0u8 }
    }
    let r = w.present(q, [image.rect(60, 28, 10, 10)])
    var h = window.headless(64, 32, 1.0)
    let hp = h.present(p, [])
    let hq = h.present(q, [image.rect(60, 28, 10, 10)])
    match w.screenshot() {
        Ok(shot) => print(f"screenshot matches headless: {shot.data == h.picture().data}")
        Err(e) => print(f"screenshot: {e}")
    }
    w.set_title("events")
    print(f"ready {w.id()}")
    while let Some(e) = await w.next_event() {
        print(f"{e}")
        match e {
            Close => { w.close() }
            _ => {}
        }
    }
    print(f"closed, {w.presented()} pictures")
}
"""
X11_OUT = """screenshot matches headless: true
ready {wid}
resize 64 32 1
key shift+a down
text A
key a up
button left down 5 6
scroll 0 -1
move 7 8
focus in
close
closed, 2 pictures
"""


FIRST_EVENT = """import std.window as window

#main
async fun main() {
    var w = match window.open("first", 64, 32) {
        Ok(w) => w
        Err(e) => {
            print(f"{e}")
            return
        }
    }
    if let Some(e) = await w.next_event() {
        print(f"{e}")
    }
    w.close()
}
"""


# The clipboard, the selection, the cursor and the theme variant on X11
# (MYLA-1042, MYLA-1043, MYLA-1432), one program in several modes:
# `pair` (two windows of one program: the owner's task serves while the
# other reads; ASCII, non-ASCII, empty, 1 MiB by INCR, PRIMARY apart, the
# reader's own text, the owner gone), `own TEXT` (owns both selections and
# serves until its close), `read` (prints both), `stall` (owns the
# clipboard and never reads its events), `cursors` (every shape set, the
# dark variant, the server's errors counted after a round trip).
CLIP_X11 = """import std.window as window
import std.checksum as checksum
import std.process as process
import std.task as task
from std.window import Window, Event, Cursor

// The selection's text in short: its bytes and CRC-32, its start.
fun brief(r: Result<str, window.WindowError>) -> str {
    return match r {
        Ok(t) => {
            let head = if t.len() <= 24 { t } else { t[0:12] }
            f"{t.len()} bytes {checksum.crc32(t)} '{head}'"
        }
        Err(e) => f"error: {e}"
    }
}

// A text of `n` bytes: ASCII lines with a non-ASCII character in each.
fun big(n: int) -> str {
    var sb = StringBuilder()
    var line = 0
    while sb.len() < n - 40 {
        sb.append(f"line {line} of the big text, grüße\\n")
        line += 1
    }
    while sb.len() < n {
        sb.append("x")
    }
    return sb.build()
}

// The window's events until a wake or a close: a window that owns a
// selection answers for it only while its task reads them.
async fun serve(win: Window) -> int {
    var w = win
    var n = 0
    while let Some(e) = await w.next_event() {
        n += 1
        if e == Event.Wake || e == Event.Close {
            break
        }
    }
    w.close()
    return n
}

fun open(title: str) -> Window {
    return match window.open(title, 32, 16) {
        Ok(w) => w
        Err(e) => panic(f"{e}")
    }
}

#main
async fun main() {
    let args = process.args()
    let mode = if args.len() > 1 { args[1] } else { "pair" }
    var a = open("a")
    if mode == "own" {
        // the owner of the clipboard for another program, until its close
        let r = await a.set_clipboard(if args[2] == "big" { big(1048576) } else { args[2] })
        let s = await a.set_selection("primary " + args[2])
        print(f"ready {a.id()}")
        let n = await serve(a)
        print("served")
        return
    }
    if mode == "stall" {
        // an owner that never reads its events: a reader must not hang
        let r = await a.set_clipboard("never served")
        print(f"ready {a.id()}")
        await task.sleep(6000)
        return
    }
    if mode == "read" {
        print(brief(await a.clipboard()))
        print(brief(await a.selection()))
        return
    }
    if mode == "cursors" {
        for c in [Cursor.Arrow, Cursor.Text, Cursor.Hand, Cursor.ResizeHorizontal, Cursor.ResizeVertical, Cursor.ResizeTopLeft,
                  Cursor.ResizeTopRight, Cursor.Move, Cursor.NotAllowed, Cursor.Wait, Cursor.Progress, Cursor.Crosshair,
                  Cursor.Text] {
            a.set_cursor(c)
        }
        a.set_frame_colors(true)
        print(f"errors {a.protocol_errors()}")
        print(f"ready {a.id()}")
        let n = await serve(a)
        return
    }
    // two windows of one program: `a` owns, `b` reads while `a`'s task serves
    var b = open("b")
    print(brief(await b.clipboard()))
    for text in ["hello", "grüße, 世界 😀", "", big(1048576)] {
        let r = await a.set_clipboard(text)
        let wk = a.waker()
        async let s = serve(a)
        let got = await b.clipboard()
        print(f"{brief(got)} {got == Ok(text)}")
        wk.wake()
        let n = await s
        a = open("a")
    }
    // the selection apart from the clipboard, and the reader's own text
    let r = await a.set_selection("picked")
    let wk = a.waker()
    async let s = serve(a)
    print(f"{brief(await b.selection())} / {brief(await b.clipboard())}")
    let own = await b.set_clipboard("b's own")
    print(brief(await b.clipboard()))
    wk.wake()
    let n = await s
    // the owner gone: its text with it
    print(brief(await b.clipboard()))
    print(brief(await b.selection()))
}
"""
CLIP_PAIR_OUT = """0 bytes 0 ''
5 bytes 907060870 'hello' true
20 bytes 307832350 'grüße, 世界 😀' true
0 bytes 0 '' true
1048576 bytes 2052474761 'line 0 of th' true
6 bytes 294059985 'picked' / 0 bytes 0 ''
7 bytes 206810478 'b's own'
7 bytes 206810478 'b's own'
0 bytes 0 ''
"""


def big_text() -> bytes:
    """CLIP_X11's `big(1048576)`."""
    parts, size, line = [], 0, 0
    while size < 1048576 - 40:
        part = f"line {line} of the big text, grüße\n".encode()
        parts.append(part)
        size += len(part)
        line += 1
    return b"".join(parts) + b"x" * (1048576 - size)


class _X:
    """A tiny X11 client in Python, to send the program's window events
    (SendEvent) as a user would cause them."""

    def __init__(self, display: int):
        import struct
        self.struct = struct
        self.s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.s.connect(f"/tmp/.X11-unix/X{display}")
        self.s.sendall(struct.pack("<BxHHHHxx", 0x6C, 11, 0, 0, 0))
        head = self.recv(8)
        assert head[0] == 1, head
        body = self.recv(struct.unpack_from("<H", head, 6)[0] * 4)
        self.setup = head + body
        vendor_len, = struct.unpack_from("<H", self.setup, 24)
        formats = self.setup[29]
        at = 40 + vendor_len + (-vendor_len % 4) + formats * 8
        self.root, = struct.unpack_from("<I", self.setup, at)
        self.min_code, self.max_code = self.setup[34], self.setup[35]
        self.seq = 0

    def recv(self, n: int) -> bytes:
        out = b""
        while len(out) < n:
            chunk = self.s.recv(n - len(out))
            assert chunk, "the X server closed the connection"
            out += chunk
        return out

    def request(self, data: bytes) -> None:
        data += b"\0" * (-len(data) % 4)
        data = data[:2] + self.struct.pack("<H", len(data) // 4) + data[4:]
        self.s.sendall(data)
        self.seq += 1

    def reply(self) -> bytes:
        while True:
            p = self.recv(32)
            if p[0] == 1:
                return p + self.recv(self.struct.unpack_from("<I", p, 4)[0] * 4)
            assert p[0] != 0, f"X error {p[1]}"

    def atom(self, name: str) -> int:
        self.request(self.struct.pack("<BBHHxx", 16, 0, 0, len(name)) + name.encode())
        return self.struct.unpack_from("<I", self.reply(), 8)[0]

    def keycode(self, keysym: int) -> int:
        count = self.max_code - self.min_code + 1
        self.request(self.struct.pack("<BBHBBxx", 101, 0, 0, self.min_code, count))
        r = self.reply()
        per = r[1]
        syms = self.struct.unpack_from(f"<{count * per}I", r, 32)
        for i in range(count):
            if keysym in syms[i * per:(i + 1) * per]:
                return self.min_code + i
        raise AssertionError(f"no key code for {keysym:#x}")

    def send(self, wid: int, mask: int, event: bytes) -> None:
        assert len(event) == 32
        self.request(self.struct.pack("<BBHII", 25, 0, 0, wid, mask) + event)

    def input_event(self, kind: int, detail: int, wid: int, x: int, y: int, state: int) -> bytes:
        return self.struct.pack("<BBHIIIIhhhhHBx", kind, detail, 0, 0, self.root, wid, 0, x, y, x, y, state, 1)

    def sync(self) -> None:
        self.request(self.struct.pack("<BxH", 43, 0))   # GetInputFocus: a round trip
        self.reply()


# The window's place on the screen under X11 (MYLA-1590), printed at each
# focus event the test sends after moving it: the server's move (a real
# ConfigureNotify, so asked again by TranslateCoordinates), then a window
# manager's synthetic ConfigureNotify (taken as it is).
ORIGIN_X11 = """import std.window as window
from std.window import Event

fun show(o: Option<(int, int)>) -> str {
    return match o {
        Some((x, y)) => f"({x}, {y})"
        None => "none"
    }
}

#main
async fun main() {
    var w = match window.open("origin", 64, 32) {
        Ok(w) => w
        Err(e) => {
            print(f"{e}")
            return
        }
    }
    print(f"ready {w.id()} {show(w.origin())}")
    while let Some(e) = await w.next_event() {
        match e {
            Focus(_) => print(f"{e} {show(w.origin())} {show(w.to_screen(1, 2))}")
            Close => {
                w.close()
                print(show(w.origin()))
            }
            _ => {}
        }
    }
}
"""


# Dead keys, the compose key and AltGr (MYLA-1872): every key, text and
# composition event printed.
KEYS_X11 = """import std.window as window
from std.window import Event

#main
async fun main() {
    var w = match window.open("keys", 64, 32) {
        Ok(w) => w
        Err(e) => {
            print(f"{e}")
            return
        }
    }
    print(f"ready {w.id()}")
    while let Some(e) = await w.next_event() {
        match e {
            Key(_, _, true) | Text(_) | Compose(_) => print(f"{e}")
            Focus(_) => w.cancel_composition()
            Close => w.close()
            _ => {}
        }
    }
}
"""


def xvfb_display():
    """A free display number. A server that was killed leaves its socket and
    its lock behind, so there are many to try: with 49, a machine that had
    run the suites often skipped every test that needs a display. Each
    process begins at a place of its own, as suites that run at once would
    find the same number free."""
    for i in range(900):
        n = 91 + (os.getpid() + i) % 900
        if not os.path.exists(f"/tmp/.X11-unix/X{n}") and not os.path.exists(f"/tmp/.X{n}-lock"):
            return n
    raise unittest.SkipTest("no free display number")


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(shutil.which("Xvfb"), "Xvfb isn't installed: the end-to-end test of X11 needs it")
@unittest.skipIf(BUILD_TARGET in ("wasm32-wasi", "x86_64-windows"), "Linux's X11: DISPLAY means nothing to Windows' or wasm32's programs")
class X11(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.display = xvfb_display()
        cls.xvfb = subprocess.Popen(["Xvfb", f":{cls.display}", "-screen", "0", "320x240x24", "-nolisten", "tcp", "-noreset"],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(200):
            if os.path.exists(f"/tmp/.X11-unix/X{cls.display}"):
                break
            time.sleep(0.05)
        else:
            cls.xvfb.kill()
            raise unittest.SkipTest("Xvfb didn't start")

    @classmethod
    def tearDownClass(cls):
        cls.xvfb.terminate()
        cls.xvfb.wait(10)

    def drive(self, argv: list[str], exe: str | None) -> tuple[str, str, int, int]:
        env = dict(os.environ, DISPLAY=f":{self.display}", XAUTHORITY="/nonexistent")
        env.pop("MYLA_WINDOW", None)
        proc = subprocess.Popen(argv, executable=exe, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                env=env)
        try:
            first = proc.stdout.readline()
            ready = proc.stdout.readline()
            if not ready.startswith("ready "):
                proc.kill()
                self.fail(first + ready + proc.stdout.read() + proc.stderr.read())
            wid = int(ready.split()[1])
            x = _X(self.display)
            code_a = x.keycode(0x61)
            x.send(wid, 1, x.input_event(2, code_a, wid, 1, 1, 1))            # KeyPress, shift
            x.send(wid, 2, x.input_event(3, code_a, wid, 1, 1, 0))            # KeyRelease
            x.send(wid, 4, x.input_event(4, 1, wid, 5, 6, 0))                 # ButtonPress 1
            x.send(wid, 4, x.input_event(4, 4, wid, 5, 6, 0))                 # the wheel, up
            x.sync()
            time.sleep(0.2)
            x.send(wid, 64, x.input_event(6, 0, wid, 7, 8, 0))                # MotionNotify
            x.sync()
            time.sleep(0.2)
            x.send(wid, 2097152, x.struct.pack("<BBHIB23x", 9, 0, 0, wid, 0))  # FocusIn
            protocols, delete = x.atom("WM_PROTOCOLS"), x.atom("WM_DELETE_WINDOW")
            x.send(wid, 0, x.struct.pack("<BBHII5I", 33, 32, 0, wid, protocols, delete, 0, 0, 0, 0))
            x.sync()
            x.s.close()
            # read on through the same buffered stream: communicate() would skip
            # what readline() already took into its buffer (a lost "resize")
            rest = proc.stdout.read()
            err = proc.stderr.read()
            proc.wait(60)
        finally:
            proc.kill()
        return first + ready + rest, err, proc.returncode, wid

    def test_dead_keys_compose_sequences_and_altgr(self):
        with tempfile.TemporaryDirectory() as tmp:
            built = os.path.join(tmp, "keys")
            native_build(Program(write_program(tmp, KEYS_X11)), built)
            argv, exe = run_argv(built, "keys", [])
            own = os.path.join(tmp, "Compose")
            with open(own, "w", encoding="utf-8") as fh:
                fh.write('include "%L"\n<Multi_key> <e> <a> : "one of my own"\n')
            x = _X(self.display)
            # keys of their own (codes no layout of Xvfb's uses for letters):
            # dead circumflex and acute, the compose key, `a` with an `æ`
            # and an `Æ` behind AltGr, `ф`
            first, per = 200, 6
            rows = [[0xFE52, 0xFE52, 0, 0, 0, 0], [0xFE51, 0xFE51, 0, 0, 0, 0], [0xFF20, 0xFF20, 0, 0, 0, 0],
                    [0x61, 0x41, 0x61, 0x41, 0xE6, 0xC6], [0x6C6, 0x6E6, 0, 0, 0, 0], [0x65, 0x45, 0, 0, 0, 0]]
            x.request(x.struct.pack("<BBHBBxx", 100, len(rows), 0, first, per)
                      + b"".join(x.struct.pack(f"<{per}I", *r) for r in rows))
            x.sync()
            circ, acute, multi, a, ef, e = range(first, first + len(rows))
            env = dict(os.environ, DISPLAY=f":{self.display}", XAUTHORITY="/nonexistent", XCOMPOSEFILE=own, LANG="de_CH.UTF-8")
            env.pop("MYLA_WINDOW", None)
            proc = subprocess.Popen(argv, executable=exe, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
            try:
                wid = int(proc.stdout.readline().split()[1])
                for code, state in [(circ, 0), (acute, 0), (a, 0), (acute, 0), (a, 1), (a, 128), (a, 129), (ef, 0), (ef, 2),
                                    (multi, 0), (e, 0), (a, 0), (multi, 0), (e, 1), (x.keycode(0x3D), 0),
                                    (acute, 0), (a, 4), (a, 0)]:
                    x.send(wid, 1, x.input_event(2, code, wid, 1, 1, state))
                # given up by the program
                x.send(wid, 1, x.input_event(2, acute, wid, 1, 1, 0))
                x.send(wid, 2097152, x.struct.pack("<BBHIB23x", 9, 0, 0, wid, 0))
                x.sync()
                time.sleep(0.3)
                x.send(wid, 1, x.input_event(2, a, wid, 1, 1, 0))
                protocols, delete = x.atom("WM_PROTOCOLS"), x.atom("WM_DELETE_WINDOW")
                x.send(wid, 0, x.struct.pack("<BBHII5I", 33, 32, 0, wid, protocols, delete, 0, 0, 0, 0))
                x.sync()
                x.s.close()
                out, err = proc.stdout.read(), proc.stderr.read()
                proc.wait(60)
            finally:
                proc.kill()
        self.assertEqual(err, "")
        table = os.path.exists("/usr/share/X11/locale/en_US.UTF-8/Compose")
        euro = ["text €"] if table else ["compose 0 0 0 keep ", "key = down", "text ="]
        self.assertEqual(out.splitlines(), [
            "compose 1 0 0 drop ^", "compose 3 0 0 drop ^´", "text ấ",
            "compose 2 0 0 drop ´", "text Á",
            "key a down", "text æ", "key shift+a down", "text Æ",
            "key ф down", "text ф", "key ф down", "text Ф",
            "compose 2 0 0 drop ·", "compose 1 0 0 drop e", "text one of my own",
            "compose 2 0 0 drop ·", "compose 1 0 0 drop E", *euro,
            "compose 2 0 0 drop ´", "compose 0 0 0 keep ", "key ctrl+a down", "key a down", "text a",
            "compose 2 0 0 drop ´", "key a down", "text a"])

    def test_a_window_its_picture_read_back_and_its_events(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, X11_PROGRAM)
            binary = os.path.join(tmp, "prog")
            native_build(Program(path), binary)
            runs = {"interpreted": ([selfhost_tool("main"), "interp", path, "--stdlib", STDLIB_ROOT], None),
                    "built": run_argv(binary, binary)}
            for name, (argv, exe) in runs.items():
                with self.subTest(runner=name):
                    out, err, code, wid = self.drive(argv, exe)
                    self.assertEqual((out, err, code), (X11_OUT.format(wid=wid), "", 0))

    def first_event(self, display: str) -> tuple[str, str, int]:
        env = dict(os.environ, DISPLAY=display, XAUTHORITY="/nonexistent")
        env.pop("MYLA_WINDOW", None)
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, env, clear=True):
            path = write_program(tmp, FIRST_EVENT)
            interp = selfhost_run(path)
            native = build_and_run_full(Program(path), argv0=path)
        self.assertEqual(interp, native)
        return interp

    def test_wakes_before_and_during_the_wait_none_lost_and_no_busy_loop(self):
        env = dict(os.environ, DISPLAY=f":{self.display}", XAUTHORITY="/nonexistent")
        env.pop("MYLA_WINDOW", None)
        want = ("before the wait: true\nstorm: 1000 messages, in order true, wakes between 1 and 1000: true\n"
                "during the wait: woken after 300 ms: true, turns true, idle true\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, WAKER_STORM)
            binary = os.path.join(tmp, "prog")
            native_build(Program(path), binary)
            for threads in ("1", "4", "16"):
                with self.subTest(workers=threads):
                    proc = subprocess.run([binary], capture_output=True, text=True, timeout=120,
                                          env=dict(env, MYLA_THREADS=threads))
                    self.assertEqual((proc.stdout, proc.stderr, proc.returncode), (want, "", 0))
            with self.subTest(runner="interpreted"):
                proc = subprocess.run([selfhost_tool("main"), "interp", path, "--stdlib", STDLIB_ROOT],
                                      capture_output=True, text=True, timeout=300, env=env)
                self.assertEqual((proc.stdout.splitlines()[:2], proc.stderr, proc.returncode),
                                 (want.splitlines()[:2], "", 0))

    def test_the_windows_place_on_the_screen(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, ORIGIN_X11)
            binary = os.path.join(tmp, "prog")
            native_build(Program(path), binary)
            runs = {"interpreted": ([selfhost_tool("main"), "interp", path, "--stdlib", STDLIB_ROOT], None),
                    "built": run_argv(binary, binary)}
            for name, (argv, exe) in runs.items():
                with self.subTest(runner=name):
                    proc = subprocess.Popen(argv, executable=exe, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                            text=True, env=self.x_env())
                    try:
                        ready = proc.stdout.readline()
                        if not ready.startswith("ready "):
                            proc.kill()
                            self.fail(ready + proc.stdout.read() + proc.stderr.read())
                        wid = int(ready.split()[1])
                        x = _X(self.display)
                        # ConfigureWindow (12): x and y
                        x.request(x.struct.pack("<BxHIHxxii", 12, 0, wid, 3, 40, 30))
                        x.sync()
                        x.send(wid, 2097152, x.struct.pack("<BBHIB23x", 9, 0, 0, wid, 0))       # FocusIn
                        x.sync()
                        time.sleep(0.2)
                        # a window manager's ConfigureNotify: the root's coordinates
                        x.send(wid, 131072, x.struct.pack("<BxHIIIhhHHHBx4x", 22, 0, wid, wid, 0, 300, 200, 64,
                                                          32, 0, 0))
                        x.send(wid, 2097152, x.struct.pack("<BBHIB23x", 10, 0, 0, wid, 0))      # FocusOut
                        protocols, delete = x.atom("WM_PROTOCOLS"), x.atom("WM_DELETE_WINDOW")
                        x.send(wid, 0, x.struct.pack("<BBHII5I", 33, 32, 0, wid, protocols, delete, 0, 0, 0, 0))
                        x.sync()
                        x.s.close()
                        rest = proc.stdout.read()
                        err = proc.stderr.read()
                        proc.wait(60)
                    finally:
                        proc.kill()
                        proc.stdout.close()
                        proc.stderr.close()
                    self.assertEqual((ready + rest, err, proc.returncode),
                                     (f"ready {wid} (0, 0)\nfocus in (40, 30) (41, 32)\n"
                                      "focus out (300, 200) (301, 202)\nnone\n", "", 0))

    def test_the_scale_from_xft_dpi(self):
        x = _X(self.display)
        value = b"Xft.antialias:\t1\nXft.dpi:\t192\n"
        x.request(x.struct.pack("<BBHIIIBxxxI", 18, 0, 0, x.root, 23, 31, 8, len(value)) + value)
        x.sync()
        try:
            self.assertEqual(self.first_event(f":{self.display}"), ("resize 64 32 2\n", "", 0))
        finally:
            x.request(x.struct.pack("<BxHII", 19, 0, x.root, 23))   # DeleteProperty
            x.sync()
            x.s.close()
        self.assertEqual(self.first_event(f":{self.display}.0"), ("resize 64 32 1\n", "", 0))

    def x_env(self) -> dict[str, str]:
        env = dict(os.environ, DISPLAY=f":{self.display}", XAUTHORITY="/nonexistent")
        env.pop("MYLA_WINDOW", None)
        return env

    def test_a_picture_whose_list_is_of_another_length(self):
        with tempfile.TemporaryDirectory() as tmp:
            binary = os.path.join(tmp, "misfits")
            native_build(Program(MISFITS), binary)
            argv, exe = run_argv(binary, "misfits")
            r = subprocess.run(argv, executable=exe, env=self.x_env(), capture_output=True, text=True, timeout=60)
        self.assertEqual((r.stdout, r.stderr, r.returncode), (MISFITS_OUT, "", 0))

    def test_the_clipboard_between_two_windows_of_one_program(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, CLIP_X11)
            binary = os.path.join(tmp, "prog")
            native_build(Program(path), binary)
            runs = {"built": [binary], "interpreted": [selfhost_tool("main"), "interp", path, "--stdlib", STDLIB_ROOT]}
            for name, argv in runs.items():
                with self.subTest(runner=name):
                    proc = subprocess.run(argv, capture_output=True, text=True, timeout=300, env=self.x_env())
                    self.assertEqual((proc.stdout, proc.stderr, proc.returncode), (CLIP_PAIR_OUT, "", 0))

    def test_the_clipboard_between_programs_and_with_xclip(self):
        import zlib
        env = self.x_env()
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, CLIP_X11)
            binary = os.path.join(tmp, "prog")
            native_build(Program(path), binary)

            def read() -> str:
                return subprocess.run([binary, "read"], capture_output=True, text=True, timeout=60, env=env).stdout

            owner = subprocess.Popen([binary, "own", "big"], stdout=subprocess.PIPE, text=True, env=env)
            try:
                ready = owner.stdout.readline()
                self.assertTrue(ready.startswith("ready "), repr(ready))
                big = big_text()
                self.assertEqual(read(), f"1048576 bytes {zlib.crc32(big)} 'line 0 of th'\n11 bytes 3478571375 'primary big'\n")
                if shutil.which("xclip"):
                    with self.subTest(other="xclip reads"):
                        got = subprocess.run(["xclip", "-o", "-selection", "clipboard"], capture_output=True, timeout=30, env=env)
                        self.assertEqual(got.stdout, big)
                        got = subprocess.run(["xclip", "-o", "-selection", "clipboard", "-t", "TARGETS"], capture_output=True,
                                             text=True, timeout=30, env=env)
                        self.assertEqual(got.stdout.split(), ["TARGETS", "TIMESTAMP", "MULTIPLE", "UTF8_STRING", "STRING", "TEXT",
                                                              "text/plain;charset=utf-8", "text/plain"])
                        got = subprocess.run(["xclip", "-o", "-selection", "primary", "-t", "STRING"], capture_output=True,
                                             timeout=30, env=env)
                        self.assertEqual(got.stdout, b"primary big")
                # the owner closed: its text goes with it
                x = _X(self.display)
                protocols, delete = x.atom("WM_PROTOCOLS"), x.atom("WM_DELETE_WINDOW")
                wid = int(ready.split()[1])
                x.send(wid, 0, x.struct.pack("<BBHII5I", 33, 32, 0, wid, protocols, delete, 0, 0, 0, 0))
                x.sync()
                x.s.close()
                self.assertEqual(owner.stdout.read(), "served\n")
                owner.wait(30)
                self.assertEqual(read(), "0 bytes 0 ''\n0 bytes 0 ''\n")
            finally:
                owner.kill()
                owner.wait(10)
                owner.stdout.close()

            if shutil.which("xclip"):
                for text in ["grüße 😀".encode(), "".join(f"{i} ünïcode line\n" for i in range(60000)).encode()]:
                    with self.subTest(other="xclip owns", size=len(text)):
                        clip = subprocess.Popen(["xclip", "-i", "-selection", "clipboard", "-loops", "1"],
                                                stdin=subprocess.PIPE, env=env)
                        clip.stdin.write(text)
                        clip.stdin.close()
                        time.sleep(0.3)
                        head = (text[:12] if len(text) > 24 else text).decode()
                        self.assertEqual(read().splitlines()[0], f"{len(text)} bytes {zlib.crc32(text)} '{head}'")
                        clip.wait(30)

            # an owner that never answers: the reader gives up after CLIPBOARD_WAIT_MS
            staller = subprocess.Popen([binary, "stall"], stdout=subprocess.PIPE, text=True, env=env)
            try:
                self.assertTrue(staller.stdout.readline().startswith("ready "))
                t0 = time.monotonic()
                self.assertEqual(read().splitlines()[0],
                                 "error: protocol error: the selection's owner didn't answer in 2000 ms")
                self.assertLess(time.monotonic() - t0, 10)
            finally:
                staller.kill()
                staller.wait(10)
                staller.stdout.close()

    def test_every_cursor_shape_and_the_dark_variant(self):
        env = self.x_env()
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, CLIP_X11)
            binary = os.path.join(tmp, "prog")
            native_build(Program(path), binary)
            proc = subprocess.Popen([binary, "cursors"], stdout=subprocess.PIPE, text=True, env=env)
            try:
                self.assertEqual(proc.stdout.readline(), "errors 0\n")
                wid = int(proc.stdout.readline().split()[1])
                x = _X(self.display)
                variant = x.atom("_GTK_THEME_VARIANT")
                x.request(x.struct.pack("<BBHIIIII", 20, 0, 0, wid, variant, 0, 0, 16))   # GetProperty
                r = x.reply()
                n, = x.struct.unpack_from("<I", r, 16)
                self.assertEqual(r[32:32 + n], b"dark")
                protocols, delete = x.atom("WM_PROTOCOLS"), x.atom("WM_DELETE_WINDOW")
                x.send(wid, 0, x.struct.pack("<BBHII5I", 33, 32, 0, wid, protocols, delete, 0, 0, 0, 0))
                x.sync()
                x.s.close()
                proc.wait(30)
            finally:
                proc.kill()
                proc.wait(10)
                proc.stdout.close()

    def test_a_display_over_tcp_and_one_that_isnt_there(self):
        n = xvfb_display()
        if n == self.display:
            n += 1
        server = subprocess.Popen(["Xvfb", f":{n}", "-screen", "0", "320x240x24", "-listen", "tcp", "-noreset"],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(200):
                if os.path.exists(f"/tmp/.X11-unix/X{n}"):
                    break
                time.sleep(0.05)
            self.assertEqual(self.first_event(f"localhost:{n}"), ("resize 64 32 1\n", "", 0))
        finally:
            server.terminate()
            server.wait(10)
        out, err, code = self.first_event(":139")
        self.assertEqual((out.startswith("no display: display :139: "), err, code), (True, "", 0))
        self.assertEqual(self.first_event("nonsense"), ("no display: DISPLAY is 'nonsense'\n", "", 0))


if __name__ == "__main__":
    unittest.main()
