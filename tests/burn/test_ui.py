"""The UI framework's own tests (round 9, MYLA-1182 to MYLA-1185): each
module of `lib/ui/` with `#test` cases, and each test file of `tests/ui/`,
interpreted and natively, every case passed, run from the repository's
root (where the vendored test font is). The golden pictures
(`tests/ui/pictures_test.my`) run natively only: painting is about 3,000
times slower interpreted (docs/Architecture/UI.md, "Testing").

A machine half as fast as a developer's (CI's aarch64 runner) doesn't get
through all of it within a suite's limit, so it is five suites, which
`scripts/test-target.py` runs side by side: `test_ui`, `test_ui_b` and
`test_ui_c` each a third of the files interpreted, `test_ui_native` and
`test_ui_native_b` each half of them natively (`Part` in this module, which
they share).
"""
from __future__ import annotations

import glob
import os
import subprocess
import tempfile
import unittest

from ._tools import STDLIB_ROOT, selfhost_tool

_REPO = os.path.dirname(STDLIB_ROOT)
NATIVE_ONLY = {"pictures_test.my", "controls_pictures_test.my", "scroll_pictures_test.my", "overlay_pictures_test.my", "menu_pictures_test.my", "palette_pictures_test.my", "textarea_pictures_test.my", "richtext_pictures_test.my",
               "dnd_pictures_test.my", "containers_pictures_test.my", "memo_pictures_test.my", "font_pictures_test.my",
               "measured_list_pictures_test.my", "motion_pictures_test.my", "selection_pictures_test.my", "compose_pictures_test.my", "guides_pictures_test.my",
               # a shadow's blur at scale 2: over a case's minute interpreted on aarch64
               "paint_native_test.my",
               # four faces decoded and 150 strings shaped in each: 10 s interpreted on x86-64
               "mylamono_test.my"}


# a test of a program's own, whose window is one colour, 8 by 8
BESIDE = """import ui
from ui import Model, Context, Job, View, spacer

struct Swatch { n: int }

impl Model<(), ()> for Swatch {
    fun update(var self, msg: (), cx: Context<(), ()>) -> [Job] { return [] }
    fun body(self, cx: Context<(), ()>) -> View { return spacer() }
}

#test
async fun swatch() {
    var app = ui.test(Swatch { n: 0 }, ()).size(8, 8)
    app.expect_picture("pictures/swatch.png")
}
"""


def _count(path: str) -> int:
    with open(path, encoding="utf-8") as fh:
        return sum(1 for line in fh if line.lstrip().startswith("#test"))


def _files() -> list[str]:
    """The files with cases: lib/ui's modules, then tests/ui's."""
    found = sorted(glob.glob(os.path.join(STDLIB_ROOT, "ui", "*.my")))
    found += sorted(glob.glob(os.path.join(_REPO, "tests", "ui", "*.my")))
    return [p for p in found if _count(p) > 0]


def _test(path: str, *flags: str) -> subprocess.CompletedProcess:
    return subprocess.run([selfhost_tool("main"), "test", path, *flags, "--stdlib", STDLIB_ROOT],
                          capture_output=True, text=True, timeout=900, cwd=_REPO)


class Part:
    """What the five suites share: their part of the files (every `OF`th one,
    from the `PART`th, counted from 0), interpreted or natively."""

    PART, OF = 0, 1

    def _passes_all(self, proc: subprocess.CompletedProcess, path: str) -> None:
        n = _count(path)
        self.assertEqual(proc.returncode, 0, proc.stdout[-4000:] + proc.stderr[-2000:])
        self.assertTrue(proc.stdout.endswith(f"\n{n}/{n} passed.\n"), proc.stdout[-2000:])

    def interpreted(self) -> None:
        for path in _files()[self.PART::self.OF]:
            if os.path.basename(path) in NATIVE_ONLY:
                continue
            with self.subTest(file=os.path.relpath(path, _REPO)):
                self._passes_all(_test(path), path)

    def native(self) -> None:
        for path in _files()[self.PART::self.OF]:
            with self.subTest(file=os.path.relpath(path, _REPO)):
                self._passes_all(_test(path, "--native"), path)


class UiCases(Part, unittest.TestCase):
    PART, OF = 0, 3

    def test_files_are_found(self) -> None:
        names = [os.path.basename(p) for p in _files()]
        for expected in ("layout.my", "events.my", "layout_test.my", "driver_test.my"):
            self.assertIn(expected, names)

    def test_the_parts_hold_every_file_once(self) -> None:
        from . import test_ui_b, test_ui_c, test_ui_native, test_ui_native_b
        for suites in ((UiCases, test_ui_b.UiCases, test_ui_c.UiCases), (test_ui_native.UiCases, test_ui_native_b.UiCases)):
            held = [path for part in suites for path in _files()[part.PART::part.OF]]
            self.assertEqual(sorted(held), sorted(_files()))

    def test_interpreted(self) -> None:
        self.interpreted()

    def test_a_picture_is_found_beside_the_test_s_file(self) -> None:
        """MYLA-1277: `expect_picture`'s path starts at the test file's
        folder on both runners, wherever `myla test` runs."""
        with tempfile.TemporaryDirectory() as made:
            tmp = os.path.realpath(made)
            os.makedirs(os.path.join(tmp, "tests", "pictures"))
            path = os.path.join(tmp, "tests", "swatch_test.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(BESIDE)

            def run(cwd: str, *flags: str, **env: str) -> tuple[int, str]:
                proc = subprocess.run([selfhost_tool("main"), "test", os.path.relpath(path, cwd), *flags, "--stdlib", STDLIB_ROOT],
                                      capture_output=True, text=True, timeout=300, cwd=cwd, env={**os.environ, **env})
                return proc.returncode, proc.stdout + proc.stderr

            picture = os.path.join(tmp, "tests", "pictures", "swatch.png")
            code, said = run(tmp)
            self.assertEqual(code, 1, said)
            self.assertIn(f"no picture at {picture}", said.replace("\\\\", "/"))
            self.assertEqual(run(tmp, MYLA_PIN_PICTURES="1")[0], 0)
            self.assertTrue(os.path.isfile(picture))
            for cwd in (tmp, os.path.join(tmp, "tests"), os.path.dirname(tmp)):
                for flags in ((), ("--native",)):
                    with self.subTest(cwd=cwd, flags=flags):
                        code, said = run(cwd, *flags)
                        self.assertEqual(code, 0, said)


if __name__ == "__main__":
    unittest.main()
