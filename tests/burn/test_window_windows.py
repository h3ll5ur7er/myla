"""Burn test: `std.window` on Windows, user32 and gdi32 (MYLA-1106).

- `Imports` (where clang, llvm-dlltool and lld-link are, Linux too): a
  program that opens a window imports user32.dll and gdi32.dll; one that
  doesn't imports neither (nor carries the runtime's window routines,
  emitted only for a program that registers a window class).
- `OnWindows` (on Windows itself, CI's burn-windows job, D296; skipped
  elsewhere, saying so): a window opened, a picture presented whole and by
  a damaged rectangle, read back with BitBlt and compared with the same
  pictures presented to a headless window; then messages posted to the
  window from Python (`PostMessageW`: a key down and up, characters, one of
  them a surrogate pair, a button, the wheel, the pointer, a size, the
  close) printed by the program in order; then the close. And a window's
  waker (MYLA-1190): 1,000 wakes from another task none lost, before and
  during the wait, on 1, 4 and 16 workers. And the clipboard, the cursor
  and the frame (MYLA-1140, MYLA-1141, MYLA-1432): text round trips
  through CF_UNICODETEXT (ASCII, non-ASCII past the BMP, empty, 1 MiB),
  the selection apart, every cursor set and the DWM attributes asked for
  without a failure, and the clipboard's text kept after the program that
  set it exited, read by another.
  And the window's place on the screen (MYLA-1615), the one ClientToScreen
  gives another process, before and after that process moves it.
- `UnderWine` (Wine and Xvfb, Linux): the window's place on the screen
  before and after another program moves it, and as lib/ui's accessibility
  bridges get it.
- Both (MYLA-2074): what a window shows read back whole, with the system's
  frame and without; under Wine with its X11 driver's `Decorated` off, see
  `UnderWine.test_a_window_without_a_frame_shows_its_whole_picture`.
- `Imports` also: a program that sets the frame's colours imports
  dwmapi.dll, a window that doesn't, doesn't.

Posted messages don't change the keyboard's state, so the modifiers are
none, and `TranslateMessage` may add a `text a` of its own for the key: the
events are checked as a subsequence, as real focus and pointer events may
come between them. Under Wine the same program gives the same lines
(2026-12-02, lane V of round 8), which is Wine's behaviour, not Windows'."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import time
import unittest
from collections.abc import Callable

from ._native import CAN_BUILD_NATIVE, ON_WINDOWS, SKIP_REASON, Program, native_build, wine, wine_server, write_program
from ._tools import STDLIB_ROOT, selfhost_tool
from . import test_window_x11
from .test_window import MISFITS, MISFITS_OUT, xvfb_display

QUIET = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
TOOLS = ("clang", "llvm-dlltool", "lld-link")
HAVE_TOOLS = all(shutil.which(t) for t in TOOLS)

PROGRAM = """import std.window as window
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
    var w = match window.open("std.window on Windows", 240, 120) {
        Ok(w) => w
        Err(e) => {
            print(f"{e}")
            return
        }
    }
    let p = picture(240, 120)
    match w.present(p, []) {
        Ok(()) => {}
        Err(e) => print(f"present: {e}")
    }
    // a second picture over a damaged rectangle only
    var q = p
    for i in 0..q.data.len() {
        if i % 4 != 3 { q.data[i] = 0u8 }
    }
    let r = w.present(q, [image.rect(200, 100, 60, 60)])
    var h = window.headless(240, 120, 1.0)
    let hp = h.present(p, [])
    let hq = h.present(q, [image.rect(200, 100, 60, 60)])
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

# The clipboard, the cursor and the frame on Windows (MYLA-1140, MYLA-1141,
# MYLA-1432): `all` by default; `set TEXT` sets the clipboard and exits;
# `get` prints it. Under Wine the same lines (2026-12-06, lane W of step 1).
CLIP_PROGRAM = """import std.window as window
import std.image as image
import std.process as process
import std.checksum as checksum
from std.window import Window, Cursor

fun brief(r: Result<str, window.WindowError>) -> str {
    return match r {
        Ok(t) => {
            let head = if t.len() <= 24 { t } else { t[0:12] }
            f"{t.len()} bytes {checksum.crc32(t)} '{head}'"
        }
        Err(e) => f"error: {e}"
    }
}

fun big(n: int) -> str {
    var sb = StringBuilder()
    var line = 0
    while sb.len() < n - 40 {
        sb.append(f"line {line} of the big text, grüße 😀\\r\\n")
        line += 1
    }
    while sb.len() < n {
        sb.append("x")
    }
    return sb.build()
}

#main
async fun main() {
    let args = process.args()
    let mode = if args.len() > 1 { args[1] } else { "all" }
    var w = match window.open("clipboard", 64, 32) {
        Ok(w) => w
        Err(e) => {
            print(f"{e}")
            return
        }
    }
    if mode == "set" {
        let r = await w.set_clipboard(args[2])
        print(brief(match r { Ok(()) => Ok(args[2]), Err(e) => Err(e) }))
        w.close()
        return
    }
    if mode == "get" {
        print(brief(await w.clipboard()))
        w.close()
        return
    }
    // the frame in a dark theme's colours, then back: nothing fails
    w.set_frame_colors(true, caption: Some(image.rgb(32u8, 33u8, 36u8)), text: Some(image.rgb(230u8, 230u8, 230u8)),
                       border: Some(image.rgb(80u8, 80u8, 90u8)))
    w.set_frame_colors(false)
    for c in [Cursor.Arrow, Cursor.Text, Cursor.Hand, Cursor.ResizeHorizontal, Cursor.ResizeVertical, Cursor.ResizeTopLeft,
              Cursor.ResizeTopRight, Cursor.Move, Cursor.NotAllowed, Cursor.Wait, Cursor.Progress, Cursor.Crosshair, Cursor.Hidden,
              Cursor.Text] {
        w.set_cursor(c)
    }
    print(f"cursor text {w.cursor() == Cursor.Text}")
    for text in ["hello", "grüße, 世界 😀", "", big(1048576)] {
        let r = await w.set_clipboard(text)
        let got = await w.clipboard()
        print(f"{brief(got)} {got == Ok(text)}")
    }
    let s = await w.set_selection("picked")
    print(f"{brief(await w.selection())} / {brief(await w.clipboard())}")
    w.close()
    print(brief(await w.clipboard()))
}
"""
CLIP_OUT = """cursor text true
5 bytes 907060870 'hello' true
20 bytes 307832350 'grüße, 世界 😀' true
0 bytes 0 '' true
1048576 bytes 2420661961 'line 0 of th' true
6 bytes 294059985 'picked' / 1048576 bytes 2420661961 'line 0 of th'
error: the window is closed
"""
# A window whose pointer is a picture, then none, then the picture again; a line
# read after each.
POINTER_PROGRAM = """import std.window as window
import std.image as image
from std.image import Layout
from std.io import stdin
from std.window import Cursor, CursorImage, Event

#main
async fun main() {
    var w = window.open("pointer", 300, 300).expect("no window")
    var img = image.new<uint8>(32, 32, Layout.Rgba, 0u8)
    for y in 0..32 {
        for x in 0..16 {
            img.data[(y * 32 + x) * 4] = 200u8
            img.data[(y * 32 + x) * 4 + 3] = 255u8
        }
    }
    var lines = stdin()
    for clear in [false, true, false] {
        w.set_cursor(if clear { Cursor.Hidden } else { Cursor.Picture(CursorImage { image: img, x: 7, y: 9 }) })
        print(f"shown {clear}")
        let line = lines.read_line()
    }
    w.close()
}
"""
CLIP_KEPT = "29 bytes 1223305016 'from another'\n"

# The window's place on the screen (MYLA-1615): printed, then again once it
# has moved (the test moves it), with a point of the client area there.
ORIGIN_PROGRAM = """import std.window as window
import std.task as task

fun shown(o: Option<(int, int)>) -> str {
    return match o {
        Some((x, y)) => f"{x} {y}"
        None => "none"
    }
}

#main
async fun main() {
    var w = match window.open("std.window origin", 240, 120) {
        Ok(w) => w
        Err(e) => {
            print(f"{e}")
            return
        }
    }
    let first = w.origin()
    print(f"window {w.id()} at {shown(first)}")
    var waited = 0
    while w.origin() == first && waited < 2000 {
        await task.sleep(10)
        waited += 1
    }
    print(f"moved to {shown(w.origin())}, (3, 4) at {shown(w.to_screen(3, 4))}")
    w.close()
    print(f"closed: {shown(w.origin())}")
}
"""

# And as lib/ui's accessibility bridges get it, in an `Update`'s `origin`.
BRIDGE_PROGRAM = """import std.window as window
import std.process as process
from ui.app import Model, Context, Job, run_on, options
from ui.access import AccessPort
from ui.view import View, text

struct App {
    n: int,
}

impl Model<(), ()> for App {
    fun update(var self, msg: (), cx: Context<(), ()>) -> [Job] {
        return []
    }

    fun body(self, cx: Context<(), ()>) -> View {
        return text("somewhere")
    }
}

#main
async fun main() {
    var w = match window.open("std.window origin", 240, 120) {
        Ok(w) => w
        Err(e) => {
            print(f"{e}")
            return
        }
    }
    let at = w.origin()
    let watch = async (port: AccessPort) => {
        let u = await port.next()
        print(match u {
            Some(up) => f"known {up.origin != None}, the window's {up.origin == at}"
            None => "no update"
        })
        process.exit(0)
    }
    let o = options().bridge(watch, listening: true)
    let end = await run_on(App { n: 0 }, (), o, [], w)
}
"""

BRIDGE_OUT = "known true, the window's true\n"

# A picture presented to a window and read back at once, with the system's
# frame and without: the samples that differ, and in how many rows.
READ_BACK_PROGRAM = """import std.window as window
import std.image as image

fun picture(w: int, h: int) -> image.Image8 {
    var img: image.Image8 = image.new(w, h, image.Layout.Rgba, 255u8)
    var i = 0
    while i < w * h {
        img.data[4 * i] = (50 + i % w % 200) as uint8
        img.data[4 * i + 1] = (100 + i / w % 150) as uint8
        i += 1
    }
    return img
}

fun read_back(framed: bool, width: int, height: int) {
    var w = match window.open("std.window read back", width, height, framed: framed) {
        Ok(w) => w
        Err(e) => {
            print(f"{e}")
            return
        }
    }
    let p = picture(width, height)
    match w.present(p, []) {
        Ok(()) => {}
        Err(e) => print(f"present: {e}")
    }
    match w.screenshot() {
        Ok(s) => {
            var rows = 0
            var last = -1
            var differ = 0
            var i = 0
            while i < p.data.len() && i < s.data.len() {
                if p.data[i] != s.data[i] {
                    differ += 1
                    let row = i / 4 / width
                    if row != last {
                        rows += 1
                        last = row
                    }
                }
                i += 1
            }
            print(f"framed {framed}: {s.width}x{s.height}, {differ} samples differ, in {rows} rows")
            if differ > 0 {
                // what was read where the picture has (50, 100, 255, 255) and
                // its last pixel: a failure's log says by them whether the
                // window wasn't painted or its samples are in another order
                let end = p.data.len() - 4
                print(f"read {s.data[0]}, {s.data[1]}, {s.data[2]}, {s.data[3]} first and {s.data[end]}, {s.data[end + 1]}, {s.data[end + 2]}, {s.data[end + 3]} last, shown {p.data[end]}, {p.data[end + 1]}, {p.data[end + 2]}, {p.data[end + 3]}")
            }
        }
        Err(e) => print(f"screenshot: {e}")
    }
    w.close()
}

#main
async fun main() {
    read_back(true, 301, 97)
    read_back(false, 301, 97)
}
"""

READ_BACK_OUT = ("framed true: 301x97, 0 samples differ, in 0 rows\n"
                 "framed false: 301x97, 0 samples differ, in 0 rows\n")

# How far the test moves it: across the screen's left edge where Wine and
# Windows put a first window, so a negative place is read too.
MOVE = (-500, 21)

# What moves it under Wine, where the test's Python can't call user32 (and
# std's list of user32's functions has no SetWindowPos): a program of its
# own, built for Windows with clang without a C library.
MOVER_C = """typedef void *H;
struct rect { int left, top, right, bottom; };
__declspec(dllimport) H FindWindowW(const unsigned short *cls, const unsigned short *title);
__declspec(dllimport) int GetWindowRect(H h, struct rect *r);
__declspec(dllimport) int SetWindowPos(H h, H after, int x, int y, int w, int t, unsigned flags);
__declspec(dllimport) void ExitProcess(unsigned code);
void start(void) {
    struct rect r;
    H h = FindWindowW(0, L"std.window origin");
    ExitProcess(h && GetWindowRect(h, &r) && SetWindowPos(h, 0, r.left - 500, r.top + 21, 0, 0, 0x15) ? 0 : 1);
}
"""

HELLO = 'fun main() {\n    print("hi")\n}\n'

# (message, wParam, lParam) posted, in order
POSTED = [
    (0x100, 0x41, 0x001E0001),      # WM_KEYDOWN 'A'
    (0x102, 233, 1),                # WM_CHAR é
    (0x102, 0xD83D, 1),             # WM_CHAR, a surrogate pair: 😀
    (0x102, 0xDE00, 1),
    (0x101, 0x41, 0xC01E0001),      # WM_KEYUP 'A'
    (0x201, 1, (6 << 16) | 5),      # WM_LBUTTONDOWN at (5, 6)
    (0x20A, 120 << 16, 0),          # WM_MOUSEWHEEL, a notch away from the user
    (0x200, 0, (8 << 16) | 7),      # WM_MOUSEMOVE to (7, 8)
    (0x005, 0, (200 << 16) | 300),  # WM_SIZE 300 by 200
    (0x010, 0, 0),                  # WM_CLOSE
]
EXPECTED = ["key a down", "text é", "text 😀", "key a up", "button left down 5 6", "scroll 0 -1", "move 7 8",
            "resize 300 200 1", "close", "closed, 2 pictures"]


def staged() -> bool:
    """Whether std.platform names the runtime's window routines yet: before
    the Stage: commit that lets it (D207) `window_open` is UNSUPPORTED."""
    with open(os.path.join(STDLIB_ROOT, "std", "platform", "platform_windows.my"), encoding="utf-8") as fh:
        src = fh.read()
    body = src[src.index("fun window_routines()"):]
    return "return (0, 0)" not in body[:body.index("\n}\n")]


def is_subsequence(want: list[str], got: list[str]) -> bool:
    it = iter(got)
    return all(any(line == w for line in it) for w in want)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(HAVE_TOOLS, "the Windows builds need clang, llvm-dlltool and lld-link")
class Imports(unittest.TestCase):
    def build(self, tmp: str, source: str) -> list[str]:
        """The DLLs a build of `source` for x86-64 Windows imports."""
        from .test_windows import pe_facts
        path = write_program(tmp, source)
        exe = os.path.join(tmp, "prog.exe")
        subprocess.run([selfhost_tool("main"), "build", path, "-o", exe, "--stdlib", STDLIB_ROOT,
                        "--target", "x86_64-windows"], check=True, capture_output=True, text=True)
        return pe_facts(exe)["dlls"]

    def test_a_window_imports_user32_and_gdi32_and_nothing_else_does(self):
        with tempfile.TemporaryDirectory() as tmp:
            dlls = self.build(tmp, PROGRAM)
            self.assertIn("user32.dll", dlls)
            self.assertIn("gdi32.dll", dlls)
        with tempfile.TemporaryDirectory() as tmp:
            dlls = self.build(tmp, HELLO)
            self.assertEqual(dlls, ["kernel32.dll"])

    def test_the_frame_s_colours_import_dwmapi_and_only_they(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertNotIn("dwmapi.dll", self.build(tmp, PROGRAM))
        with tempfile.TemporaryDirectory() as tmp:
            dlls = self.build(tmp, CLIP_PROGRAM)
            self.assertIn("dwmapi.dll", dlls)
            self.assertIn("user32.dll", dlls)


@unittest.skipUnless(ON_WINDOWS and CAN_BUILD_NATIVE, "a window of user32's needs Windows itself (CI's burn-windows job, D296)")
class OnWindows(unittest.TestCase):
    def test_a_window_its_picture_read_back_and_its_events(self):
        import ctypes
        if not staged():
            self.skipTest("std.platform's window_open is UNSUPPORTED until the Stage: commit (MYLA-1106, D207)")
        user32 = ctypes.windll.user32
        user32.PostMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, PROGRAM)
            exe = os.path.join(tmp, "prog.exe")
            native_build(Program(path), exe)
            proc = subprocess.Popen([exe], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                    encoding="utf-8", env={k: v for k, v in os.environ.items() if k != "MYLA_WINDOW"})
            try:
                first = proc.stdout.readline()
                ready = proc.stdout.readline()
                if not ready.startswith("ready "):
                    proc.kill()
                    self.fail(first + ready + proc.stdout.read() + proc.stderr.read())
                hwnd = int(ready.split()[1])
                time.sleep(0.3)
                seen = ""
                for i, (msg, wp, lp) in enumerate(POSTED):
                    self.assertTrue(user32.PostMessageW(hwnd, msg, wp, lp), f"PostMessageW {msg:#x}")
                    if i == 0:
                        # the key's own WM_CHAR ('a', which TranslateMessage
                        # posts as the key is taken) is in the queue before
                        # the rest: it came between the two halves of the
                        # surrogate pair once, and the pair was no character
                        while not seen.endswith("key a down\n"):
                            line = proc.stdout.readline()
                            if not line:
                                break
                            seen += line
                rest = seen + proc.stdout.read()
                err = proc.stderr.read()
                proc.wait(60)
            finally:
                proc.kill()
        self.assertEqual(first, "screenshot matches headless: true\n")
        lines = rest.splitlines()
        self.assertTrue(re.fullmatch(r"resize 240 120 [0-9.]+", lines[0]), lines)
        self.assertTrue(is_subsequence(EXPECTED, lines), lines)
        self.assertEqual((err, proc.returncode), ("", 0))

    def test_wakes_before_and_during_the_wait_none_lost(self):
        """MYLA-1190: a window's waker on user32's window, 1,000 wakes from
        another task none lost, on 1, 4 and 16 workers (test_window's
        program; its CPU reading is Linux's /proc, so on Windows only the
        loop's turns while it waits are checked)."""
        from .test_window import WAKER_STORM
        if not staged():
            self.skipTest("std.platform's window_open is UNSUPPORTED until the Stage: commit (MYLA-1106, D207)")
        want = ("before the wait: true\nstorm: 1000 messages, in order true, wakes between 1 and 1000: true\n"
                "during the wait: woken after 300 ms: true, turns true, idle true\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, WAKER_STORM)
            exe = os.path.join(tmp, "prog.exe")
            native_build(Program(path), exe)
            env = {k: v for k, v in os.environ.items() if k != "MYLA_WINDOW"}
            for threads in ("1", "4", "16"):
                with self.subTest(workers=threads):
                    proc = subprocess.run([exe], capture_output=True, text=True, encoding="utf-8", timeout=120,
                                          env=dict(env, MYLA_THREADS=threads))
                    self.assertEqual((proc.stdout.replace("\r\n", "\n"), proc.stderr, proc.returncode), (want, "", 0))

    def test_the_clipboard_the_cursor_and_the_frame(self):
        env = {k: v for k, v in os.environ.items() if k != "MYLA_WINDOW"}
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, CLIP_PROGRAM)
            exe = os.path.join(tmp, "prog.exe")
            native_build(Program(path), exe)

            def run(*args: str) -> tuple[str, str, int]:
                proc = subprocess.run([exe, *args], capture_output=True, text=True, encoding="utf-8", timeout=120, env=env)
                return proc.stdout.replace("\r\n", "\n"), proc.stderr, proc.returncode

            self.assertEqual(run(), (CLIP_OUT, "", 0))
            # the text outlives the program that set it (Windows keeps it)
            self.assertEqual(run("set", "from another program: grüße"), (CLIP_KEPT, "", 0))
            self.assertEqual(run("get"), (CLIP_KEPT, "", 0))

    def test_the_window_s_place_on_the_screen(self):
        # MYLA-1615: the place is the one ClientToScreen gives another
        # process, before the window is moved and after
        import ctypes
        user32 = ctypes.windll.user32
        user32.SetProcessDPIAware()
        user32.ClientToScreen.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        user32.GetWindowRect.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        user32.SetWindowPos.argtypes = [ctypes.c_void_p, ctypes.c_void_p, *[ctypes.c_int] * 4, ctypes.c_uint]

        def place(hwnd: int) -> tuple[int, int]:
            point = (ctypes.c_long * 2)(0, 0)
            self.assertTrue(user32.ClientToScreen(hwnd, point))
            return point[0], point[1]

        def move(hwnd: int, at: tuple[int, int]) -> None:
            self.assertEqual(place(hwnd), at)
            rect = (ctypes.c_long * 4)()
            self.assertTrue(user32.GetWindowRect(hwnd, rect))
            self.assertTrue(user32.SetWindowPos(hwnd, None, rect[0] + MOVE[0], rect[1] + MOVE[1], 0, 0, 0x15))
            self.assertEqual(place(hwnd), (at[0] + MOVE[0], at[1] + MOVE[1]))

        with tempfile.TemporaryDirectory() as tmp:
            exe = os.path.join(tmp, "prog.exe")
            native_build(Program(write_program(tmp, ORIGIN_PROGRAM)), exe)
            env = {k: v for k, v in os.environ.items() if k != "MYLA_WINDOW"}
            check_origin(self, [exe], env, move)
            native_build(Program(write_program(tmp, BRIDGE_PROGRAM)), exe)
            proc = subprocess.run([exe], capture_output=True, text=True, encoding="utf-8", timeout=120, env=env)
            self.assertEqual((proc.stdout.replace("\r\n", "\n"), proc.stderr, proc.returncode), (BRIDGE_OUT, "", 0))

    def test_a_window_without_a_frame_shows_its_whole_picture(self):
        """MYLA-2074: the client area begins where WM_NCCALCSIZE's answer
        says, at the window's top, with the picture's first row."""
        if not staged():
            self.skipTest("std.platform's window_open is UNSUPPORTED until the Stage: commit (MYLA-1106, D207)")
        with tempfile.TemporaryDirectory() as tmp:
            exe = os.path.join(tmp, "prog.exe")
            native_build(Program(write_program(tmp, READ_BACK_PROGRAM)), exe)
            env = {k: v for k, v in os.environ.items() if k != "MYLA_WINDOW"}
            proc = subprocess.run([exe], capture_output=True, text=True, encoding="utf-8", timeout=120, env=env)
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), (READ_BACK_OUT, "", 0))


def check_origin(case: unittest.TestCase, cmd: list[str], env: dict[str, str],
                 move: Callable[[int, tuple[int, int]], None]) -> None:
    """ORIGIN_PROGRAM run by `cmd`, its window moved by MOVE by `move`, which
    gets its HWND and the place the program printed."""
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", env=env)
    try:
        line = proc.stdout.readline().rstrip()
        at = re.fullmatch(r"window (\d+) at (-?\d+) (-?\d+)", line)
        if at is None:
            proc.kill()
            case.fail(f"{line!r} {proc.stdout.read()!r}")
        x, y = int(at.group(2)), int(at.group(3))
        move(int(at.group(1)), (x, y))
        rest = proc.stdout.read()
        case.assertEqual(proc.wait(60), 0)
    finally:
        proc.kill()
        proc.stdout.close()
        proc.stderr.close()
    x, y = x + MOVE[0], y + MOVE[1]
    case.assertEqual(rest, f"moved to {x} {y}, (3, 4) at {x + 3} {y + 4}\nclosed: none\n")


@unittest.skipIf(ON_WINDOWS, "OnWindows checks it on Windows itself")
@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(HAVE_TOOLS, "the Windows builds need clang, llvm-dlltool and lld-link")
@unittest.skipUnless(wine() and shutil.which("Xvfb"), "a window of Wine's needs Wine and Xvfb")
class UnderWine(unittest.TestCase):
    """What Wine's user32 says, on Xvfb: Wine's behaviour, not Windows'."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.dir = tempfile.mkdtemp(prefix="myla_wine_")
        cls.addClassCleanup(shutil.rmtree, cls.dir, True)
        display = f":{xvfb_display()}"
        # a Wine prefix of its own: the suites' one has a server without a
        # display (TMPDIR: `_native.wine_env`)
        cls.env = {k: v for k, v in os.environ.items() if k not in ("MYLA_WINDOW", "TMPDIR")}
        cls.env |= {"WINEPREFIX": os.path.join(cls.dir, "wine"), "WINEDEBUG": "-all", "DISPLAY": display, "LC_ALL": "C.UTF-8"}
        xvfb = subprocess.Popen(["Xvfb", display, "-screen", "0", "640x480x24", "-nolisten", "tcp", "-noreset"], **QUIET)
        cls.addClassCleanup(xvfb.wait)
        cls.addClassCleanup(xvfb.terminate)
        for _ in range(200):
            if os.path.exists(f"/tmp/.X11-unix/X{display[1:]}"):
                break
            time.sleep(0.05)
        subprocess.run([*wine(), "wineboot", "-i"], env=cls.env, timeout=300, **QUIET)
        if wine_server():
            cls.addClassCleanup(subprocess.run, [wine_server(), "-k"], env=cls.env, timeout=60, **QUIET)

    def build(self, name: str, source: str) -> str:
        exe = os.path.join(self.dir, name + ".exe")
        path = write_program(self.dir, source, name + ".my")
        built = subprocess.run([selfhost_tool("main"), "build", path, "-o", exe, "--stdlib", STDLIB_ROOT, "--target",
                                "x86_64-windows"], capture_output=True, text=True, timeout=600)
        self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
        return exe

    def test_the_window_s_place_on_the_screen(self):
        exe, mover = self.build("origin", ORIGIN_PROGRAM), self.build_mover()

        def move(hwnd: int, at: tuple[int, int]) -> None:
            self.assertEqual(subprocess.run([*wine(), mover], env=self.env, timeout=120, **QUIET).returncode, 0)

        check_origin(self, [*wine(), exe], self.env, move)

    def test_no_pointer_and_one_of_the_programs_own(self):
        exe = self.build("pointer", POINTER_PROGRAM)
        proc = subprocess.Popen([*wine(), exe], env=self.env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
        try:
            x = test_window_x11.Client(int(self.env["DISPLAY"][1:]))
            try:
                for clear in (False, True, False):
                    self.assertEqual(proc.stdout.readline(), f"shown {str(clear).lower()}\n")
                    # (Wine asks for the shape when the pointer moves)
                    end = time.monotonic() + 20
                    at = 100
                    while True:
                        at = 210 - at
                        w, h, px, py, pixels = x.pointer(x.root, at, at)
                        if clear and set(pixels) == {0} or not clear and 0xffc80000 in pixels or time.monotonic() > end:
                            break
                        time.sleep(0.1)
                    if clear:
                        self.assertEqual(set(pixels), {0})
                    else:
                        self.assertEqual((w, h, px, py), (32, 32, 7, 9))
                        # half red, half clear, each row the same
                        self.assertEqual(pixels[:32], (0xffc80000,) * 16 + (0,) * 16)
                        self.assertEqual(pixels[:32] * 32, pixels)
                    proc.stdin.write("\n")
                    proc.stdin.flush()
            finally:
                x.s.close()
            self.assertEqual((proc.stdout.read(), proc.wait(30)), ("", 0))
        finally:
            proc.kill()
            proc.wait(10)
            proc.stdin.close()
            proc.stdout.close()

    def test_a_picture_whose_list_is_of_another_length(self):
        with open(MISFITS, encoding="utf-8") as fh:
            exe = self.build("misfits", fh.read())
        r = subprocess.run([*wine(), exe], env=self.env, capture_output=True, text=True, timeout=120)
        self.assertEqual((r.stdout, r.returncode), (MISFITS_OUT, 0), r.stderr)

    def test_the_bridges_get_it(self):
        exe = self.build("bridge", BRIDGE_PROGRAM)
        proc = subprocess.run([*wine(), exe], env=self.env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, text=True, encoding="utf-8", timeout=120)
        self.assertEqual((proc.stdout, proc.returncode), (BRIDGE_OUT, 0))

    def test_a_window_without_a_frame_shows_its_whole_picture(self):
        """MYLA-2074. Not with Wine's defaults: its X11 driver leaves the
        height of a caption off the X11 window of any window with
        WS_CAPTION, for the title bar the window manager is to draw, whatever
        WM_NCCALCSIZE said. The picture's first rows are then neither on the
        screen nor in the window's DC, and are read back black. Windows
        documents the client area as WM_NCCALCSIZE's answer; with `Decorated`
        off Wine does the same."""
        exe = self.build("read_back", READ_BACK_PROGRAM)
        key = [*wine(), "reg"]
        value = [r"HKCU\Software\Wine\X11 Driver", "/v", "Decorated"]

        def reg(*args: str) -> None:
            subprocess.run([*key, *args], env=self.env, timeout=120, check=True, **QUIET)

        reg("add", *value, "/d", "N", "/f")
        self.addCleanup(reg, "delete", *value, "/f")
        proc = subprocess.run([*wine(), exe], env=self.env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, text=True, encoding="utf-8", timeout=120)
        self.assertEqual((proc.stdout, proc.returncode), (READ_BACK_OUT, 0))

    def build_mover(self) -> str:
        tmp, exe = self.dir, os.path.join(self.dir, "mover.exe")
        source = os.path.join(tmp, "mover.c")
        with open(source, "w", encoding="utf-8") as fh:
            fh.write(MOVER_C)
        libs = []
        for dll, names in (("user32", ["FindWindowW", "GetWindowRect", "SetWindowPos"]), ("kernel32", ["ExitProcess"])):
            definition = os.path.join(tmp, f"{dll}.def")
            with open(definition, "w", encoding="utf-8") as fh:
                fh.write(f"LIBRARY {dll}.dll\nEXPORTS\n" + "".join(f"  {n}\n" for n in names))
            libs.append(os.path.join(tmp, f"{dll}.lib"))
            subprocess.run(["llvm-dlltool", "-m", "i386:x86-64", "-d", definition, "-l", libs[-1]], check=True, timeout=60)
        obj = os.path.join(tmp, "mover.obj")
        subprocess.run(["clang", "--target=x86_64-pc-windows-msvc", "-O1", "-fshort-wchar", "-c", source, "-o", obj],
                       check=True, timeout=60)
        subprocess.run(["lld-link", "/nologo", "/subsystem:console", "/entry:start", "/nodefaultlib", f"/out:{exe}", obj, *libs],
                       check=True, timeout=60)
        return exe


if __name__ == "__main__":
    unittest.main()
