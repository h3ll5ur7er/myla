"""Burn test: `std.window` in a page, its host a canvas (MYLA-1145, D344).

A wasm32 program that opens a window imports module `myla_window`
(lib/std/platform/platform_wasm.my's `window_*`, selfhost/runtime_wasm.my's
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
import shutil
import subprocess
import tempfile
import unittest

from ._native import CAN_BUILD_NATIVE, SKIP_REASON
from .test_window import MISFITS, MISFITS_OUT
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
                                                       "clipboard_set", "clipboard_get", "grab", "close", "access", "text_input",
                                                       "cursor_picture")])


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

    def test_a_picture_whose_list_is_of_another_length(self):
        wasm = os.path.join(self.tmp.name, "misfits.wasm")
        build_wasm(MISFITS, wasm)
        env = {k: v for k, v in os.environ.items() if not k.startswith(("MYLA_WINDOW", "MYLA_CANVAS"))}
        p = subprocess.run([*NODE, under_the_runner(wasm)], capture_output=True, text=True, timeout=120, cwd=_REPO, env=env)
        self.assertEqual((p.stdout, p.stderr, p.returncode), (MISFITS_OUT, "", 0))

    def test_no_pointer_and_one_of_the_programs_own(self):
        source = """import std.window as window
import std.image as image
from std.image import Layout
from std.window import Cursor, CursorImage

#main
async fun main() {
    var w = window.open("pointer", 40, 30).expect("no window")
    PUT
    w.close()
}
"""
        own = """var img = image.new<uint8>(2, 1, Layout.Rgba, 9u8)
    img.data[4] = 200u8
    w.set_cursor(Cursor.Picture(CursorImage { image: img, x: 1, y: 7 }))"""
        clear = """let none = image.new<uint8>(0, 0, Layout.Gray, 0u8)
    w.set_cursor(Cursor.Picture(CursorImage { image: none, x: 1, y: 7 }))"""
        env = {k: v for k, v in os.environ.items() if not k.startswith(("MYLA_WINDOW", "MYLA_CANVAS"))}
        for name, put, want in [("hidden", "w.set_cursor(Cursor.Hidden)", ("none", None)),
                                ("own", own, ("picture 2x1 1,0", [9, 9, 9, 9, 200, 9, 9, 9])),
                                ("clear", clear, ("picture 1x1 0,0", [0, 0, 0, 0]))]:
            with self.subTest(name), tempfile.TemporaryDirectory(dir=self.tmp.name) as tmp:
                src = os.path.join(tmp, "pointer.my")
                with open(src, "w", encoding="utf-8") as fh:
                    fh.write(source.replace("PUT", put))
                wasm = os.path.join(tmp, "pointer.wasm")
                build_wasm(src, wasm)
                p = subprocess.run([*NODE, under_the_runner(wasm)], capture_output=True, text=True, timeout=120, cwd=_REPO,
                                   env={**env, "MYLA_CANVAS_FRAMES": tmp})
                self.assertEqual((p.stdout, p.stderr, p.returncode), ("", "", 0))
                with open(os.path.join(tmp, "page.json"), encoding="utf-8") as fh:
                    host = json.load(fh)
                self.assertEqual((host["cursor"], host["cursorPicture"]), want)

    def test_the_close_ends_it(self):
        events = [([4, 8, 8, 0], "move 1 1"), ([8, 0, 0, 0], "close")]
        out, head_out, page, head = self.run_both(events, 1, "close")
        self.assertEqual(out, head_out)
        self.assertEqual(out.splitlines(), ["resize 120 60 1", "move 1 1", "close",
                                            "closed, 1 pictures, title 'std.window in a page'"])
        self.same_pictures(page, head, 1)


def _have_playwright() -> bool:
    try:
        return subprocess.run(["node", "-e", "require('playwright')"], capture_output=True, timeout=60).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


# Where the examples' controls are, in CSS pixels of their windows (from
# their pictures at scale 1): the counter's "+", the settings' name field
# and its dark-mode toggle.
POINTS = {"plus": [143, 88], "name": [200, 116], "toggle": [305, 212]}
PAGE_FILES = ("window.html", "window_host.mjs", "canvas.mjs", "mirror.mjs", "wasi.mjs", "mem_fs.mjs", "visitor.mjs")


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(HAVE_WASM, WASM_SKIP)
@unittest.skipUnless(_have_playwright(), "the browser test needs Node's playwright with its Chromium")
class PageInBrowser(unittest.TestCase):
    """tools/wasm/window.html in Chromium (MYLA-1146): examples/ui_counter.my
    and examples/ui_settings.my built for wasm32-wasi in their `show` mode,
    run on the page's thread through JSPI. The counter's canvas, read back,
    is the picture the same module presents on the fake canvas under Node
    (whose pictures `Canvas` holds to the headless window's), before and
    after a click on "+" made of the browser's own pointer events, at device
    scale factors 1 and 2; the settings form takes typed text, its toggle
    flips the theme, a resize of its frame lays it out again; nothing is
    logged as an error; an idle counter costs the page next to no CPU.
    MYLA_WINDOW_SHOTS names a directory for the screenshots."""

    def reference(self, wasm: str, scale: int, events) -> list[bytes]:
        """The pictures `wasm` presents on the fake canvas fed `events`, run
        where the examples' test font isn't (as on a page: the carried
        font)."""
        with tempfile.TemporaryDirectory() as tmp:
            records = os.path.join(tmp, "events.json")
            with open(records, "w", encoding="utf-8") as fh:
                json.dump(events, fh)
            env = {k: v for k, v in os.environ.items() if not k.startswith(("MYLA_WINDOW", "MYLA_CANVAS"))}
            p = subprocess.run([*NODE, wasm, "show"], capture_output=True, text=True, timeout=120, cwd=tmp,
                               env={**env, "MYLA_CANVAS_EVENTS": records, "MYLA_CANVAS_FRAMES": tmp,
                                    "MYLA_CANVAS_SCALE": str(scale)})
            self.assertEqual(p.returncode, 0, p.stderr)
            frames = []
            n = 1
            while os.path.exists(os.path.join(tmp, f"page-{n}.rgba")):
                with open(os.path.join(tmp, f"page-{n}.rgba"), "rb") as fh:
                    frames.append(fh.read())
                n += 1
            return frames

    # the languages and the zone a program finds
    VISITOR = """import std.i18n as i18n
import std.time as time
import std.time.zone as zone

fun main() {
    for l in i18n.system_locales() { print(l) }
    let z = zone.local()
    print(f"{z.name} {z.at(time.from_unix_ns(1780000000000000000))}")
}
"""

    def test_a_program_knows_its_visitor(self):
        with tempfile.TemporaryDirectory() as tmp:
            for f in PAGE_FILES:
                shutil.copy(os.path.join(_REPO, "tools", "wasm", f), tmp)
            src = os.path.join(tmp, "visitor.my")
            with open(src, "w", encoding="utf-8") as fh:
                fh.write(self.VISITOR)
            build_wasm(src, os.path.join(tmp, "visitor.wasm"))
            p = subprocess.run(["node", os.path.join(_REPO, "tests", "burn", "data", "visitor_browser.js"), tmp],
                               capture_output=True, text=True, timeout=300)
            self.assertEqual(p.returncode, 0, p.stderr)
        # and what the page gives the program goes before what it knows
        self.assertEqual(json.loads(p.stdout), {
            "visitor": {"exit": 0, "stdout": "de-CH\nAmerica/St_Johns 2026-05-28T17:56:40-02:30\n", "stderr": ""},
            "asked": {"exit": 0, "stdout": "fr\nAsia/Tokyo 2026-05-29T05:26:40+09:00\n", "stderr": ""}})

    def test_a_programs_own_pointer(self):
        """A picture of 8 by 4 at the scale 2, its left half clear: the style
        the browser takes, and the picture in it."""
        script = """
const { readFileSync } = require("node:fs");
const { chromium } = require("playwright");
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.route("http://page/**", (route) => {
    const name = new URL(route.request().url()).pathname.slice(1);
    return name === "" ? route.fulfill({ contentType: "text/html", body: "<canvas></canvas>" })
      : route.fulfill({ contentType: "text/javascript", body: readFileSync(`tools/wasm/${name}`, "utf8") });
  });
  await page.goto("http://page/");
  const got = await page.evaluate(async () => {
    const { PageCanvas } = await import("http://page/window_host.mjs");
    const canvas = document.querySelector("canvas");
    const host = Object.assign(Object.create(PageCanvas.prototype), { canvas, scale: 2 });
    const rgba = new Uint8ClampedArray(8 * 4 * 4);
    for (let i = 0; i < 32; i++) if (i % 8 >= 4) rgba.set([200, 0, 0, 255], i * 4);
    host.showCursorPicture(rgba, 8, 4, 6, 3);
    const style = getComputedStyle(canvas).cursor;
    const img = new Image();
    img.src = style.match(/"(.*)"/)[1];
    await img.decode();
    const c = document.createElement("canvas").getContext("2d");
    c.drawImage(img, 0, 0);
    return { size: [img.width, img.height], after: style.slice(style.indexOf(")") + 1),
             row: [...c.getImageData(0, 0, 4, 1).data] };
  });
  console.log(JSON.stringify(got));
  await browser.close();
})();
"""
        p = subprocess.run(["node", "-e", script], capture_output=True, text=True, timeout=120, cwd=_REPO)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads(p.stdout), {"size": [4, 2], "after": " 3 1, default",
                                                "row": [0] * 8 + [200, 0, 0, 255] * 2})

    def test_the_examples_in_a_page(self):
        import base64
        with tempfile.TemporaryDirectory() as tmp:
            for f in PAGE_FILES:
                shutil.copy(os.path.join(_REPO, "tools", "wasm", f), tmp)
            counter = os.path.join(tmp, "counter.wasm")
            build_wasm("examples/ui_counter.my", counter)
            build_wasm("examples/ui_settings.my", os.path.join(tmp, "settings.wasm"))
            with open(os.path.join(tmp, "points.json"), "w", encoding="utf-8") as fh:
                json.dump(POINTS, fh)
            refs = {}
            for scale in (1, 2):
                x, y = POINTS["plus"][0] * scale * 8, POINTS["plus"][1] * scale * 8
                first = self.reference(counter, scale, [[0], [8, 0, 0, 0]])
                clicked = self.reference(counter, scale, [[0], [4, x, y, 0], [5, 257, x, y], [5, 1, x, y], [0], [8, 0, 0, 0]])
                refs[scale] = (first[-1], clicked[-1])
            shots = os.environ.get("MYLA_WINDOW_SHOTS", "")
            p = subprocess.run(["node", os.path.join(_REPO, "tests", "burn", "data", "window_browser.js"), tmp,
                                *([shots] if shots else [])], capture_output=True, text=True, timeout=600)
            self.assertEqual(p.returncode, 0, p.stderr)
            got = json.loads(p.stdout)
        self.assertNotIn("failure", got, got.get("failure"))
        self.assertIn("can’t run the demo yet", got["unsupported"])
        if shots:
            with open(os.path.join(shots, "window-measurements.json"), "w", encoding="utf-8") as fh:
                json.dump({"browser": got["version"], **got["measure"],
                           **{f"counter{s}": {k: got[f"counter{s}"][k] for k in ("firstFrameMs", "idleCpuMs", "loadMs")}
                              for s in (1, 2)}}, fh, indent=1)
        pixels = lambda shot: base64.b64decode(shot["rgba"])
        for scale in (1, 2):
            c = got[f"counter{scale}"]
            with self.subTest(what="counter", scale=scale):
                self.assertEqual((c["first"]["width"], c["first"]["height"]), (240 * scale, 180 * scale))
                self.assertTrue(pixels(c["first"]) == refs[scale][0], "the canvas isn't the picture presented")
                self.assertTrue(pixels(c["after"]) == refs[scale][1], "the click on + didn't show the count of 1")
                self.assertNotEqual(pixels(c["after"]), pixels(c["first"]))
                self.assertEqual(c["title"], "Counter")
                self.assertEqual(c["errors"], [])
                # an idle program waits on a promise: next to nothing a second
                self.assertLess(c["idleCpuMs"], 100)
            s = got[f"settings{scale}"]
            with self.subTest(what="settings", scale=scale):
                self.assertEqual((s["first"]["width"], s["first"]["height"]), (360 * scale, 520 * scale))
                self.assertNotEqual(s["typed"]["rgba"], s["first"]["rgba"])
                self.assertNotEqual(s["toggled"]["rgba"], s["typed"]["rgba"])
                self.assertEqual((s["resized"]["width"], s["resized"]["height"]), (300 * scale, 600 * scale))
                self.assertEqual(s["errors"], [])
                self.assertEqual(s["log"], "")
                # the dark theme's background at the bottom left, after the
                # toggle; the light one's before it
                bottom = lambda shot: pixels(shot)[((shot["height"] - 4) * shot["width"] + 4) * 4:][:3]
                self.assertGreater(sum(bottom(s["typed"])), 600)
                self.assertLess(sum(bottom(s["toggled"])), 150)


if __name__ == "__main__":
    unittest.main()
