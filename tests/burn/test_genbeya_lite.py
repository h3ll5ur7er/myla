"""The Genbeya Lite example (MYLA-1300, MYLA-1301, MYLA-1308 to MYLA-1310): a
project of its own in `examples/genbeya_lite/`, a desktop client for this
repository's task board and wiki written with lib/ui.

- its tests pass natively with their pinned pictures (`myla test --native`,
  `GENBEYA_PICTURES=1`), and the core's and the app's own cases (`src/`)
  interpreted too (the integration tests in `tests/` drive the whole app
  and take minutes interpreted, so they run natively only);
- the program run headless on the fixture repository prints its one-line
  summary, natively and interpreted alike;
- its board check, run on this repository, prints exactly what
  `scripts/check_tasks.py` prints;
- end to end: the BUILT program on a copy of the fixture, driven through
  lib/ui's automation server with `ui.launch` as a user drives it
  (`tests/automation_test.my`, `tests/automation_edit_test.my`, among the
  native run's tests: MYLA-1552, MYLA-1555), elements found in its semantic
  tree, the files on disk looked at afterwards; and a monkey test. Until
  MYLA-1555 this suite drove the program's own `--automation` mode over the
  preview protocol from Python (MYLA-1310, D377).

The tools are the burn tests' own (`build/test-tools`), with `--stdlib lib`.
The program is built once, for every test that runs it.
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


_BUILT: list[str] = []


def program() -> str:
    """The program, built once (checked, as `myla run` builds it)."""
    if not _BUILT:
        out = os.path.join(PROJECT, "build", "genbeya_lite")
        proc = _myla("build", "--checked")
        assert proc.returncode == 0, proc.stderr[-3000:]
        _BUILT.append(out)
    return _BUILT[0]


class GenbeyaLite(unittest.TestCase):
    def _all_passed(self, proc: subprocess.CompletedProcess) -> None:
        self.assertEqual(proc.returncode, 0, proc.stdout[-4000:] + proc.stderr[-2000:])
        last = proc.stdout.strip().splitlines()[-1]
        self.assertRegex(last, r"^(\d+)/\1 passed\.$|^(\d+)/\2 passed in \d+ files\.$")

    def test_its_own_cases_pass_interpreted(self) -> None:
        # each file of src/ alone (its #test cases): the core's and the app's
        files = []
        for base, _, names in os.walk(os.path.join(PROJECT, "src")):
            files += [os.path.relpath(os.path.join(base, n), PROJECT) for n in names if n.endswith(".my")]
        for f in sorted(files):
            proc = _myla("test", f, "--root", "src")
            if "no #test cases found" in proc.stdout:
                continue
            with self.subTest(file=f):
                self._all_passed(proc)

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_its_tests_and_pictures_pass_natively(self) -> None:
        self._all_passed(_myla("test", "--native", env={"GENBEYA_PICTURES": "1"}))

    def test_the_headless_run_prints_its_summary_interpreted(self) -> None:
        proc = _myla("interp", FIXTURE, "--headless")
        self.assertEqual((proc.returncode, proc.stdout), (0, SUMMARY), proc.stderr[-2000:])

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_the_headless_run_prints_its_summary_natively(self) -> None:
        proc = subprocess.run([program(), FIXTURE, "--headless"], cwd=PROJECT, capture_output=True, text=True, timeout=600)
        self.assertEqual((proc.returncode, proc.stdout), (0, SUMMARY), proc.stderr[-2000:])

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_the_board_check_is_the_script_s_on_this_repository(self) -> None:
        script = subprocess.run([sys.executable, os.path.join(_REPO, "scripts", "check_tasks.py"), "--root", _REPO],
                                capture_output=True, text=True, timeout=300)
        mine = subprocess.run([program(), _REPO, "--check"], cwd=PROJECT, capture_output=True, text=True, timeout=600)
        self.assertEqual(mine.returncode, script.returncode, mine.stderr[-2000:])
        self.assertEqual(mine.stdout.splitlines(), script.stdout.splitlines())


if __name__ == "__main__":
    unittest.main()
