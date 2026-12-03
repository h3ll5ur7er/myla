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
  during the wait, on 1, 4 and 16 workers.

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

from ._native import CAN_BUILD_NATIVE, ON_WINDOWS, SKIP_REASON, Program, native_build, write_program
from ._tools import STDLIB_ROOT, selfhost_tool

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
    with open(os.path.join(STDLIB_ROOT, "std", "platform_windows.my"), encoding="utf-8") as fh:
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
                for msg, wp, lp in POSTED:
                    self.assertTrue(user32.PostMessageW(hwnd, msg, wp, lp), f"PostMessageW {msg:#x}")
                rest = proc.stdout.read()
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


if __name__ == "__main__":
    unittest.main()
