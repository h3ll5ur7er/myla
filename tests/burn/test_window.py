"""Burn test: `std.window` (MYLA-985, MYLA-986).

- the headless backend: a window's first event, injected events in order,
  frames asked for and their virtual clock, a picture presented whole and
  by damaged rectangles, a resize, the close; the same in the interpreter
  and natively;
- `open` under `MYLA_WINDOW=headless`, its events read from
  `MYLA_WINDOW_EVENTS`, so a whole program runs in a suite;
- `open` with no display: `NoDisplay`, never a hang.

std.window's own `#test` cases cover the text form of events, the key
conversions and the pixel conversion."""
import os
import subprocess
import tempfile
import unittest
from unittest import mock

from ._native import (
    CAN_BUILD_NATIVE,
    SKIP_REASON,
    TEST_TARGET,
    Program,
    build_and_run_full,
    selfhost_run,
    write_program,
)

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

    @unittest.skipIf(TEST_TARGET in ("wasm32-wasi", "x86_64-windows"), "Linux's X11")
    def test_no_display_is_an_error_not_a_hang(self):
        env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "MYLA_WINDOW")}
        with mock.patch.dict(os.environ, env, clear=True):
            out = run_both(OPENED, {})
        self.assertEqual(out, ("no display: DISPLAY is not set\n", "", 0))


if __name__ == "__main__":
    unittest.main()
