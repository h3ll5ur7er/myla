"""The Genbeya Lite example (MYLA-1300, MYLA-1301): a project of its own in
`examples/genbeya_lite/`, a desktop client for this repository's task board
and wiki written with lib/ui.

- its tests (`myla test` in the project: every `#test` of `src/` and
  `tests/`) pass interpreted and natively, the native run with its pinned
  pictures (`GENBEYA_PICTURES=1`; painting is about 3,000 times slower
  interpreted, so the interpreted run leaves them out);
- the program run headless on the fixture repository prints its one-line
  summary, natively and interpreted alike;
- its board check, run on this repository, prints exactly what
  `scripts/check_tasks.py` prints (the same errors and warnings, in the
  same order, and the same summary).

The tools are the burn tests' own (`build/test-tools`), with `--stdlib lib`.
"""
from __future__ import annotations

import os
import subprocess
import sys
import unittest

from ._native import CAN_BUILD_NATIVE, SKIP_REASON
from ._tools import STDLIB_ROOT, selfhost_tool

_REPO = os.path.dirname(STDLIB_ROOT)
PROJECT = os.path.join(_REPO, "examples", "genbeya_lite")
FIXTURE = os.path.join("tests", "fixtures", "repo")
SUMMARY = ("12 tasks in 3 epics (backlog 2, todo 3, in-progress 2, review 2, done 2), "
           "5 pages, 15 findings\n")


def _myla(*args: str, env: dict[str, str] | None = None, timeout: int = 1800) -> subprocess.CompletedProcess:
    return subprocess.run([selfhost_tool("main"), *args, "--stdlib", STDLIB_ROOT], cwd=PROJECT,
                          capture_output=True, text=True, timeout=timeout, env=dict(os.environ, **(env or {})))


class GenbeyaLite(unittest.TestCase):
    def _all_passed(self, proc: subprocess.CompletedProcess) -> None:
        self.assertEqual(proc.returncode, 0, proc.stdout[-4000:] + proc.stderr[-2000:])
        last = proc.stdout.strip().splitlines()[-1]
        self.assertRegex(last, r"^(\d+)/\1 passed in \d+ files\.$")

    def test_its_tests_pass_interpreted(self) -> None:
        self._all_passed(_myla("test"))

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_its_tests_and_pictures_pass_natively(self) -> None:
        self._all_passed(_myla("test", "--native", env={"GENBEYA_PICTURES": "1"}))

    def test_the_headless_run_prints_its_summary_interpreted(self) -> None:
        proc = _myla("interp", FIXTURE, "--headless")
        self.assertEqual((proc.returncode, proc.stdout), (0, SUMMARY), proc.stderr[-2000:])

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_the_headless_run_prints_its_summary_natively(self) -> None:
        proc = _myla("run", FIXTURE, "--headless")
        self.assertEqual((proc.returncode, proc.stdout), (0, SUMMARY), proc.stderr[-2000:])

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_the_board_check_is_the_script_s_on_this_repository(self) -> None:
        script = subprocess.run([sys.executable, os.path.join(_REPO, "scripts", "check_tasks.py"), "--root", _REPO],
                                capture_output=True, text=True, timeout=300)
        mine = _myla("run", _REPO, "--check")
        self.assertEqual(mine.returncode, script.returncode, mine.stderr[-2000:])
        self.assertEqual(mine.stdout.splitlines(), script.stdout.splitlines())


if __name__ == "__main__":
    unittest.main()
