"""Burn test: `std.window` in a page, its host a canvas (MYLA-1145, D344).

A wasm32 program that opens a window imports module `myla_window`
(lib/std/platform_wasm.my's `window_*`, selfhost/runtime_wasm.my's
`window_calls`); one that doesn't imports nothing more than WASI. Under
Node, tools/wasm/run.mjs serves the imports with tools/wasm/canvas.mjs's
`FakeCanvas`, which keeps the picture after each present and queues
scripted events after its first resize. Here:

- `Imports`: a hello world's imports are WASI's alone, and so are those of
  a program that uses only a headless window; a program that calls
  `window.open` imports `myla_window`'s, under the names D344's design
  gives.
- `Canvas`: one program run twice under Node, once on the fake canvas fed
  records, once on std.window's headless window fed the same events in
  their text form (`MYLA_WINDOW=headless`, `MYLA_WINDOW_EVENTS`): the same
  event lines printed (pointer, buttons, keys with modifiers, text typed in
  a row joined, the wheel, focus, a resize, the close, a frame), and every
  picture the canvas showed byte for byte the headless window's, at the
  scales 1 and 2 (the canvas has the scale times the CSS size asked for);
  the title, the cursor and the clipboard reached the host.

Under `scripts/test-target.py wasm32-wasi` this suite is one of the
target's (tests/burn/_targets.py); on the other targets it is excused, as
the page is wasm32's."""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest

from ._native import CAN_BUILD_NATIVE, SKIP_REASON
from .test_wasm import HAVE_WASM, NODE, WASM_SKIP, build_wasm, under_the_runner

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))

# The page's window: a picture drawn at each resize (a frame asked for),
# a damaged rectangle at the frame, which ends it; keys set the cursor and
# the clipboard. It writes its own copy of each picture to `<dir>/own-<n>`.
PROGRAM = """import std.window as window
from std.window import Window, Event, Cursor
import std.draw as draw
import std.image as image
import std.fs as fs
import std.process as process
import std.num as num

fun picture(w: int, h: int, n: int) -> image.Image8 {
    var c = draw.blank(w, h, image.rgb(250u8, 250u8, 250u8))
    c.fill(draw.rounded_rect(2.0, 2.0, 40.0, 20.0, 5.0), draw.Paint.Solid(image.rgb(10u8, 132u8, 255u8)))
    c.text_bitmap(f"Hi {n}", 8, 6, image.rgb(255u8, 255u8, 255u8))
    c.fill_rect(50.0, 4.0, 9.0, 9.0, draw.Paint.Solid(image.rgba(200u8, 30u8, 40u8, 128u8)))
    return c.image
}

#main
async fun main() {
    let args = process.args()
    let dir = args[1]
    let size = args[2].split("x")
    let width = num.parse_int(size[0]).unwrap_or(1) as int
    let height = num.parse_int(size[1]).unwrap_or(1) as int
    var w = match window.open("std.window in a page", width, height) {
        Ok(w) => w
        Err(e) => {
            print(f"{e}")
            return
        }
    }
    var n = 0
    while let Some(e) = await w.next_event() {
        match e {
            Frame(_) => print("frame")
            _ => print(f"{e}")
        }
        var shown = false
        match e {
            Resize(width, height, _) => {
                n += 1
                match w.present(picture(width, height, n), []) {
                    Ok(()) => {}
                    Err(e) => print(f"present: {e}")
                }
                shown = true
                w.request_frame()
            }
            Frame(_) => {
                n += 1
                let (width, height) = w.size()
                match w.present(picture(width, height, n), [image.rect(0, 0, 30, 20)]) {
                    Ok(()) => {}
                    Err(e) => print(f"present: {e}")
                }
                let wr = fs.write_bytes(f"{dir}/own-{n}.rgba", w.picture().data)
                match await w.clipboard() {
                    Ok(t) => print(f"clipboard: {t}")
                    Err(e) => print(f"clipboard: {e}")
                }
                w.close()
            }
            Key(k, m, true) => {
                w.set_cursor(Cursor.Hand)
                match await w.set_clipboard(f"key {window.key_name(k)}") {
                    Ok(()) => {}
                    Err(e) => print(f"clipboard: {e}")
                }
            }
            Close => { w.close() }
            _ => {}
        }
        if shown {
            let wr = fs.write_bytes(f"{dir}/own-{n}.rgba", w.picture().data)
        }
    }
    print(f"closed, {w.presented()} pictures, title '{w.title()}'")
}
"""

# What the canvas is fed, as records [kind, a, b, c] (positions times 8),
# and the line each gives in std.window's text form: the headless window
# is fed those lines. Two TEXT records in a row are one `text` event.
EVENTS = [
    ([4, 80, 164, 0], "move 10 20.5"),
    ([5, 257, 80, 160], "button left down 10 20"),
    ([5, 1, 88, 168], "button left up 11 21"),
    ([5, 259, 0, 0], "button right down 0 0"),
    ([2, 97, 3, 1], "key ctrl+shift+a down"),
    ([3, 65, 0, 0], None),
    ([3, 233, 0, 0], "text Aé"),
    ([2, 97, 3, 0], "key ctrl+shift+a up"),
    ([2, 0x110000, 0, 1], "key enter down"),
    ([2, 0x110000 + 14, 1, 1], "key shift+shift down"),
    ([2, 0x120000 + 5, 8, 1], "key meta+f5 down"),
    ([2, 0x110000 + 4, 4, 0], "key alt+up up"),
    ([6, 0, 240, 0], "scroll 0 2"),
    ([6, -60, 0, 0], "scroll -0.5 0"),
    ([7, 0, 0, 0], "focus out"),
    ([7, 1, 0, 0], "focus in"),
]

LAST = "clipboard: key f5"


def headless_lines(events) -> str:
    return "".join(line + "\n" for _, line in events if line is not None)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(HAVE_WASM, WASM_SKIP)
class Imports(unittest.TestCase):
    def imports(self, source: str) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "p.my")
            with open(src, "w", encoding="utf-8") as fh:
                fh.write(source)
            build_wasm(src, os.path.join(tmp, "p.wasm"))
            script = ("const fs = require('fs'); const m = new WebAssembly.Module(fs.readFileSync(process.argv[1]));"
                      "console.log(JSON.stringify(WebAssembly.Module.imports(m).map((i) => i.module + '.' + i.name)))")
            p = subprocess.run(["node", "-e", script, os.path.join(tmp, "p.wasm")], capture_output=True, text=True,
                               check=True)
            return json.loads(p.stdout)

    def test_a_hello_world_imports_wasi_alone(self):
        got = self.imports('fun main() {\n    print("hello")\n}\n')
        self.assertEqual([i for i in got if not i.startswith("wasi_snapshot_preview1.")], [])
        self.assertIn("wasi_snapshot_preview1.fd_write", got)
        self.assertEqual(len(got), 21)

    def test_a_headless_window_imports_wasi_alone(self):
        got = self.imports("import std.window as window\n\nasync fun main() {\n"
                           "    var w = window.headless(4, 4, 1.0)\n    while let Some(e) = await w.next_event() {\n"
                           "        print(f\"{e}\")\n    }\n}\n")
        self.assertEqual([i for i in got if not i.startswith("wasi_snapshot_preview1.")], [])

    def test_a_window_imports_the_canvas(self):
        got = self.imports(PROGRAM)
        self.assertEqual([i for i in got if not i.startswith("wasi_snapshot_preview1.")],
                         ["myla_window." + n for n in ("open", "size", "present", "take", "title", "frame", "cursor",
                                                       "clipboard_set", "clipboard_get", "grab", "close")])


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(HAVE_WASM, WASM_SKIP)
class Canvas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        src = os.path.join(cls.tmp.name, "page.my")
        with open(src, "w", encoding="utf-8") as fh:
            fh.write(PROGRAM)
        cls.wasm = os.path.join(cls.tmp.name, "page.wasm")
        build_wasm(src, cls.wasm)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_both(self, events, scale: int, name: str):
        """The program on the fake canvas and on the headless window: their
        outputs, and the directories of their pictures."""
        page = os.path.join(self.tmp.name, f"{name}-page")
        head = os.path.join(self.tmp.name, f"{name}-head")
        os.makedirs(page)
        os.makedirs(head)
        records = os.path.join(self.tmp.name, f"{name}.json")
        with open(records, "w", encoding="utf-8") as fh:
            json.dump([r for r, _ in events], fh)
        lines = os.path.join(self.tmp.name, f"{name}.txt")
        with open(lines, "w", encoding="utf-8") as fh:
            fh.write(headless_lines(events))
        env = {k: v for k, v in os.environ.items() if not k.startswith(("MYLA_WINDOW", "MYLA_CANVAS"))}
        # the page's window is the size asked for in CSS pixels, times the
        # scale in pixels; a headless window's the size asked for in pixels
        p = subprocess.run([*NODE, under_the_runner(self.wasm), under_the_runner(page), "120x60"], capture_output=True,
                           text=True, timeout=120, cwd=_REPO,
                           env={**env, "MYLA_CANVAS_EVENTS": records, "MYLA_CANVAS_FRAMES": page,
                                "MYLA_CANVAS_SCALE": str(scale)})
        self.assertEqual(p.returncode, 0, p.stderr)
        h = subprocess.run([*NODE, under_the_runner(self.wasm), under_the_runner(head), f"{120 * scale}x{60 * scale}"],
                           capture_output=True,
                           text=True, timeout=120, cwd=_REPO,
                           env={**env, "MYLA_WINDOW": "headless", "MYLA_WINDOW_EVENTS": lines,
                                "MYLA_WINDOW_SCALE": str(scale)})
        self.assertEqual(h.returncode, 0, h.stderr)
        return p.stdout, h.stdout, page, head

    def same_pictures(self, page: str, head: str, count: int):
        for n in range(1, count + 1):
            with open(os.path.join(page, f"page-{n}.rgba"), "rb") as fh:
                shown = fh.read()
            with open(os.path.join(head, f"own-{n}.rgba"), "rb") as fh:
                headless = fh.read()
            with open(os.path.join(page, f"own-{n}.rgba"), "rb") as fh:
                own = fh.read()
            self.assertEqual(len(shown), len(headless), f"picture {n}")
            self.assertTrue(shown == headless, f"picture {n}: the canvas's isn't the headless window's")
            self.assertTrue(own == headless, f"picture {n}: the window's own copy isn't the headless window's")
        self.assertFalse(os.path.exists(os.path.join(page, f"page-{count + 1}.rgba")))

    def test_the_events_and_pictures_are_the_headless_window_s(self):
        for scale in (1, 2):
            with self.subTest(scale=scale):
                events = [*EVENTS, ([1, 100 * scale, 50 * scale, 1000 * scale], f"resize {100 * scale} {50 * scale} {scale}")]
                out, head_out, page, head = self.run_both(events, scale, f"scale{scale}")
                self.assertEqual(out, head_out)
                want = [f"resize {120 * scale} {60 * scale} {scale}", *[l for _, l in events if l is not None], "frame",
                        LAST, "closed, 3 pictures, title 'std.window in a page'"]
                self.assertEqual(out.splitlines(), want)
                self.same_pictures(page, head, 3)
                with open(os.path.join(page, "page.json"), encoding="utf-8") as fh:
                    host = json.load(fh)
                self.assertEqual(host["title"], "std.window in a page")
                self.assertEqual(host["cursor"], "pointer")
                self.assertEqual(host["clipboard"], "key f5")
                self.assertEqual((host["width"], host["height"], host["presented"]), (100 * scale, 50 * scale, 3))

    def test_the_close_ends_it(self):
        events = [([4, 8, 8, 0], "move 1 1"), ([8, 0, 0, 0], "close")]
        out, head_out, page, head = self.run_both(events, 1, "close")
        self.assertEqual(out, head_out)
        self.assertEqual(out.splitlines(), ["resize 120 60 1", "move 1 1", "close",
                                            "closed, 1 pictures, title 'std.window in a page'"])
        self.same_pictures(page, head, 1)


if __name__ == "__main__":
    unittest.main()
