"""The test driver's actions reach the element they name, or the test fails
(MYLA-1642): a press, a click, a hover, a wheel's turn or a drag aims at the
element's centre, and where that is outside the window, scrolled away or
clipped, covered by another view, behind a layer, or on a scroll view's bar or
a divider, it says which element and what is in the way.

A case that fails can't be one of `tests/ui/`'s, which all pass: the cases
here are written to a file whose every case has to fail, with the words given
here. The automation server's side is `test_ui_automation`'s.

And the driver's font (MYLA-1321), which depends on where a test runs.
"""
from __future__ import annotations

import os
import re
import subprocess
import tempfile
import unittest

from ._native import shown
from ._tools import STDLIB_ROOT, selfhost_tool

_REPO = os.path.dirname(STDLIB_ROOT)

SCENES = """import ui
from ui import Model, Context, Job, View, by, vstack, hstack, zstack, spacer, text, button, rectangle, scroll_view, constant, split

// A window 320 by 240 whose `scene` a case picks. `pressed` is the last
// button that took a press.
struct Scenes { scene: str, pressed: str }

impl Model<str, ()> for Scenes {
    fun update(var self, msg: str, cx: Context<str, ()>) -> [Job] {
        self.pressed = msg
        return []
    }

    fun body(self, cx: Context<str, ()>) -> View {
        let target = button("Delete", cx.send("deleted")).id("delete")
        return match self.scene {
            // pushed past the window's right edge
            "outside" => hstack {
                spacer().frame(width: 400)
                target.draggable("k", "1")
                spacer()
            }
            // below what the scroll view shows
            "scrolled" => scroll_view {
                vstack(spacing: 0) {
                    text("top").id("top")
                    spacer().frame(height: 600)
                    target
                }
            }.id("page").frame(width: 200, height: 100)
            // under another view, which takes the pointer
            "covered" => zstack {
                target
                button("Cover", cx.send("covered")).frame(width: 300, height: 200)
            }
            // behind a dialog
            "modal" => vstack {
                target
                text("under")
            }.dialog(constant(true)) {
                button("Fine", cx.send("fine"))
            }
            // at the edge of a window without the system's frame
            "edge" => hstack(spacing: 0) { button_strip(cx).frame(width: 4, height: 120) }.fill(alignment: .Leading)
            // a sliver of a pane under the divider's reach
            "divider" => split(at: 100.0, keep: .Leading) {
                hstack(spacing: 0) {
                    spacer().frame(width: 98)
                    rectangle().foreground(.Accent).frame(width: 2, height: 120).on_tap(cx.send("strip")).id("strip")
                }
                text("rest")
            }
            // a narrow view under the scroll view's bar
            _ => scroll_view {
                hstack(spacing: 0) {
                    spacer().frame(width: 190, height: 120)
                    button_strip(cx)
                }
            }.id("page").frame(width: 200, height: 100)
        }
    }
}

fun button_strip(cx: Context<str, ()>) -> View {
    return rectangle().foreground(.Accent).frame(width: 10, height: 120).on_tap(cx.send("strip")).id("strip")
}

fun scene(name: str) -> ui.TestApp<Scenes, str, ()> {
    let app = ui.test(Scenes { scene: name, pressed: "" }, ())
    return if name == "edge" { app.title_bar(.Own) } else { app }
}
"""

# a window with one word, whose width tells the font
FONTS = """import std.fs as fs
import std.font as font
from std.test import expect, expect_eq
import ui
from ui import Model, Context, Job, View, by, text

struct Word { n: int }

impl Model<(), ()> for Word {
    fun update(var self, msg: (), cx: Context<(), ()>) -> [Job] { return [] }
    fun body(self, cx: Context<(), ()>) -> View { return text("Willow mill").id("word") }
}

fun width(app: ui.TestApp<Word, (), ()>) -> float {
    var a = app
    return a.find(by.id("word")).rect.width
}
"""

OUTSIDE = r'by\.id\("delete"\) \(button "Delete" #delete\): its centre \(360, [\d.]+\) isn\'t in view: the window \(320x240\) shows none of its 323,'
SCROLLED = r'by\.id\("delete"\) .*isn\'t in view: .* clipped by scroll = "0,0" #page;'
COVERED = r'by\.id\("delete"\) .*: its centre .* is covered by button "Cover"'
MODAL = r'by\.id\("delete"\) .* is behind an open dialog \(dialog "Fine" \[focused\]\)'
BAR = r'by\.id\("strip"\) .* is under the scroll bar of scroll = "0,0" #page'

# (scene, the action, what the failure says)
CASES = [("outside", f"await app.{act}", OUTSIDE) for act in (
    'press(by.id("delete"))', 'double_click(by.id("delete"))', 'triple_click(by.id("delete"))',
    'secondary_press(by.id("delete"))', 'press_and_hold(by.id("delete"))', 'hover(by.id("delete"))',
    'type_into(by.id("delete"), "x")', 'scroll(by.id("delete"), 0.0, 1.0)',
    'drag(by.id("delete"), by.id("delete"))', 'drag_over_index(by.id("delete"), by.id("delete"), 0)')]
for _scene, _said in (("scrolled", SCROLLED), ("covered", COVERED), ("modal", MODAL)):
    CASES += [(_scene, f'await app.{act}', _said) for act in (
        'press(by.id("delete"))', 'hover(by.id("delete"))', 'scroll(by.id("delete"), 0.0, 1.0)',
        'drag(by.id("delete"), by.id("delete"))')]
CASES += [("bar", 'await app.press(by.id("strip"))', BAR),
          ("edge", 'await app.press(by.id("strip"))', r'by\.id\("strip"\) .* is on the window\'s edge, which resizes it'),
          ("divider", 'await app.press(by.id("strip"))', r'by\.id\("strip"\) .* is under splitter ')]


class Actions(unittest.TestCase):
    maxDiff = None

    def test_an_action_that_can_t_reach_its_element_fails_and_says_why(self) -> None:
        source = SCENES
        for i, (scene, act, _) in enumerate(CASES):
            source += f'\n#test\nasync fun case_{i}() {{\n    var app = scene("{scene}")\n    {act}\n}}\n'
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "actions_test.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            proc = subprocess.run([selfhost_tool("main"), "test", path, "--stdlib", STDLIB_ROOT],
                                  capture_output=True, text=True, timeout=600, cwd=_REPO)
        said = dict(re.findall(r"^(?:FAIL|PASS)  (case_\d+)(.*)$", proc.stdout, re.M))
        self.assertEqual(len(said), len(CASES), proc.stdout[-3000:] + proc.stderr[-3000:])
        for i, (scene, act, why) in enumerate(CASES):
            with self.subTest(scene=scene, act=act):
                self.assertRegex(said[f"case_{i}"], why)


class Fonts(unittest.TestCase):
    def run_from(self, cwd: str, body: str) -> str:
        """What the one case with the body `body` printed, run in `cwd`."""
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "font_test.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(FONTS + "\n#test\nasync fun case() {\n    " + body.replace("\n", "\n    ") + "\n}\n")
            proc = subprocess.run([selfhost_tool("main"), "test", path, "--stdlib", STDLIB_ROOT],
                                  capture_output=True, text=True, timeout=600, cwd=cwd)
        return proc.stdout + proc.stderr

    def test_the_test_font_is_found_from_the_working_directory_up(self) -> None:
        """MYLA-1321: a project in the repository draws its tests with the
        font the repository's root gives, from its own folder."""
        shown = 'expect_eq(f"{width(ui.test(Word { n: 0 }, ()))}", "")'
        want = self.run_from(_REPO, shown)
        self.assertIn("FAIL  case", want)
        self.assertEqual(self.run_from(os.path.join(_REPO, "examples", "genbeya_lite", "src"), shown), want)
        with tempfile.TemporaryDirectory() as elsewhere:
            # none above: the bitmap font, whose widths are others
            self.assertNotEqual(self.run_from(elsewhere, shown), want)

    def test_a_driver_is_given_a_font(self) -> None:
        with tempfile.TemporaryDirectory() as elsewhere:
            font = os.path.join(_REPO, "tests", "burn", "data", "images", "fonts", "MylaTestSans.ttf")
            out = self.run_from(elsewhere, f"""let path = "{shown(font)}"
let plain = ui.test(Word {{ n: 0 }}, ())
let f = font.parse(fs.read_bytes(path).expect("read"), 0).expect("a font")
expect(width(plain.face(f)) != width(plain))
expect_eq(width(plain.font_file(path)), width(plain.face(f)))
// kept by what remakes the window
expect_eq(width(plain.face(f).size(300, 200)), width(plain.face(f)))""")
            self.assertIn("1/1 passed.", out)
            out = self.run_from(elsewhere, 'let app = ui.test(Word { n: 0 }, ()).font_file("none.ttf")')
            self.assertRegex(out, "FAIL  case: .*no font in none.ttf")


if __name__ == "__main__":
    unittest.main()
