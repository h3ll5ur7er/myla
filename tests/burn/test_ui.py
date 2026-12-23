"""The UI framework's own tests (round 9, MYLA-1182 to MYLA-1185): each
module of `lib/ui/` with `#test` cases, and each test file of `tests/ui/`,
interpreted and natively, every case passed, run from the repository's
root (where the vendored test font is). The golden pictures
(`tests/ui/pictures_test.my`) run natively only: painting is about 3,000
times slower interpreted (docs/Architecture/UI.md, "Testing").

A machine half as fast as a developer's (CI's aarch64 runner) doesn't get
through all of it within a suite's limit, so it is four suites, which
`scripts/test-target.py` runs side by side: `test_ui` and `test_ui_b` the
two halves of the files interpreted, `test_ui_native` and `test_ui_native_b`
natively (`Halves` in this module, which they share).
"""
from __future__ import annotations

import glob
import os
import subprocess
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


class Halves:
    """What the four suites share: `HALF` of the files (every second one,
    from the first or the second), interpreted or natively."""

    HALF = 0

    def _passes_all(self, proc: subprocess.CompletedProcess, path: str) -> None:
        n = _count(path)
        self.assertEqual(proc.returncode, 0, proc.stdout[-4000:] + proc.stderr[-2000:])
        self.assertTrue(proc.stdout.endswith(f"\n{n}/{n} passed.\n"), proc.stdout[-2000:])

    def interpreted(self) -> None:
        for path in _files()[self.HALF::2]:
            if os.path.basename(path) in NATIVE_ONLY:
                continue
            with self.subTest(file=os.path.relpath(path, _REPO)):
                self._passes_all(_test(path), path)

    def native(self) -> None:
        for path in _files()[self.HALF::2]:
            with self.subTest(file=os.path.relpath(path, _REPO)):
                self._passes_all(_test(path, "--native"), path)


class UiCases(Halves, unittest.TestCase):
    def test_files_are_found(self) -> None:
        names = [os.path.basename(p) for p in _files()]
        for expected in ("layout.my", "events.my", "layout_test.my", "driver_test.my"):
            self.assertIn(expected, names)

    def test_interpreted(self) -> None:
        self.interpreted()


if __name__ == "__main__":
    unittest.main()
