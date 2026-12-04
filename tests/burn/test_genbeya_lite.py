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
- end to end (MYLA-1310): the BUILT program on a copy of the fixture,
  driven from outside over the preview protocol (`--automation`, served by
  lib/ui/host.my) as a user drives it, elements found in its semantic tree,
  and the files on disk looked at afterwards; and a monkey test.

The tools are the burn tests' own (`build/test-tools`), with `--stdlib lib`.
The program is built once, for every test that runs it.
"""
from __future__ import annotations

import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

from ._genbeya_client import Driven, Node
from ._native import CAN_BUILD_NATIVE, SKIP_REASON
from ._tools import STDLIB_ROOT, selfhost_tool

_REPO = os.path.dirname(STDLIB_ROOT)
PROJECT = os.path.join(_REPO, "examples", "genbeya_lite")
FIXTURE = os.path.join("tests", "fixtures", "repo")
FONT = os.path.join(_REPO, "tests", "burn", "data", "images", "fonts", "MylaTestSans.ttf")
SUMMARY = ("12 tasks in 3 epics (backlog 2, todo 3, in-progress 2, review 2, done 2), "
           "5 pages, 15 findings\n")
STATUSES = ["backlog", "todo", "in-progress", "review", "done"]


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


# --- end to end --------------------------------------------------------------------------


def _patiently(do):
    """`do()` (a read or a write of a file the app may be replacing right
    now), tried again for a few seconds on Windows' PermissionError: a file
    being renamed over can't be opened until the rename is done, and Python
    opens a file without sharing its deletion, so its replacement waits for
    us too (MYLA-1384). Elsewhere a PermissionError is the answer."""
    end = time.monotonic() + 5
    while True:
        try:
            return do()
        except PermissionError:
            if os.name != "nt" or time.monotonic() > end:
                raise
            time.sleep(0.02)


def _read_file(p: str) -> str:
    with open(p, encoding="utf-8", newline="") as f:
        return f.read()


def front_field(text: str, key: str) -> str | None:
    """A front matter field's value, as written (quotes taken off)."""
    m = re.match(r"---\r?\n(.*?)\r?\n---", text, re.S)
    if not m:
        return None
    for line in m.group(1).splitlines():
        if line.startswith(key + ":"):
            return line[len(key) + 1:].strip().strip('"')
    return None


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class EndToEnd(unittest.TestCase):
    """The built program on a copy of the fixture, driven over the preview
    protocol, its files looked at afterwards."""

    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp(prefix="genbeya-e2e-")
        self.root = os.path.join(self.tmp, "repo")
        shutil.copytree(os.path.join(PROJECT, FIXTURE), self.root)
        self.before = self.files()
        self.app = Driven([program(), self.root, "--automation", "--size=1920x900", "--watch=200", "--font", FONT],
                          cwd=PROJECT)
        # loaded: the status line has the figures
        self.app.wait_for(lambda t: any(n["id"] == "status" and "findings" in n["label"] for n in t), "the board loaded")

    def tearDown(self) -> None:
        code = self.app.close()
        shutil.rmtree(self.tmp, ignore_errors=True)
        self.assertEqual(code, 0, self.app.err())
        self.assertNotIn("runtime error", self.app.err())

    def files(self) -> dict[str, str]:
        """The copy's files by their paths relative to it, with `/` on every
        platform (as the tests name them, and the app its cards)."""
        out = {}
        for base, _, names in os.walk(self.root):
            for n in names:
                p = os.path.join(base, n)
                out[os.path.relpath(p, self.root).replace(os.sep, "/")] = _patiently(lambda: _read_file(p))
        return out

    def read(self, rel: str) -> str:
        return _patiently(lambda: _read_file(os.path.join(self.root, rel)))

    def write(self, rel: str, text: str) -> None:
        # another program's save: a new file renamed over the old one
        p = os.path.join(self.root, rel)
        with open(p + ".tmp", "w", encoding="utf-8", newline="") as f:
            f.write(text)
        _patiently(lambda: os.replace(p + ".tmp", p))

    def card(self, rel: str) -> Node:
        return self.app.find(id=f"card-{rel}")

    def test_a_task_opened_and_a_box_ticked_changes_that_line(self) -> None:
        a = self.app
        rel = "tasks/Editor/DEMO-7.md"
        a.press(self.card(rel))
        a.wait_for(lambda t: any(n["id"] == "title" and n["label"] == "Tick a box from the task's pane" for n in t), "the task open")
        a.press(a.find(role="toggle", label="Tick writes the file"))
        a.wait_until(lambda: self.read(rel) != self.before[rel], "the file written")
        old, new = self.before[rel].split("\n"), self.read(rel).split("\n")
        changed = [i for i in range(len(old)) if old[i] != new[i]]
        self.assertEqual((len(old), len(new), [new[i] for i in changed]), (len(old), len(old), ["- [x] Tick writes the file\r"]))

    def test_filter_search_and_open_a_result(self) -> None:
        a = self.app
        a.press(a.find(id="filter-text"))
        a.type("board")
        a.wait_for(lambda t: any(n["id"] == "filter-count" and n["label"] == "5 of 11 tasks" for n in t), "the filter")
        a.press(a.find(role="button", label="Search"))
        a.press(a.find(id="search-field"))
        a.type("workflow")
        a.wait_for(lambda t: any(n["id"] == "search-status" and "page" in n["label"] and not n["label"].startswith("Searching") for n in t), "the search's end")
        a.press(a.find(id="hit-page:Guide/Workflow"))
        a.wait_for(lambda t: any("backlog, todo, in-progress" in n["label"] for n in t), "the page")
        # back: the search again, then the board with its filter
        a.key("Left", "alt")
        a.wait_for(lambda t: any(n["id"] == "search-field" for n in t), "back to the search")
        self.assertEqual(self.files(), self.before)

    def test_the_palette_moves_a_task_once_its_file_has_evidence(self) -> None:
        a = self.app
        rel = "tasks/Board/DEMO-2.md"
        a.press(self.card(rel))
        a.key("k", "ctrl")
        a.wait_for(lambda t: any(n["id"] == "palette-query" for n in t), "the palette")
        a.type("move demo-2 to review")
        self.assertFalse(a.exists(label="Move DEMO-2 to review"))
        a.key("Escape")
        # someone adds the evidence; the app sees it, and the palette offers the move
        self.write(rel, self.read(rel) + "\n## Evidence\n\nThe columns show.\n")
        a.wait_for(lambda t: any(n["label"] == "The columns show." for n in t), "the change seen")
        a.key("k", "ctrl")
        a.type("move demo-2 to review")
        a.wait_for(lambda t: any(n["label"] == "Move DEMO-2 to review" for n in t), "the move offered")
        a.key("Enter")
        a.wait_until(lambda: front_field(self.read(rel), "status") == "review", "status: review on disk")

    def test_a_card_dragged_to_a_column_moves_and_ctrl_z_takes_it_back(self) -> None:
        a = self.app
        rel = "tasks/Board/DEMO-4.md"
        a.drag(self.card(rel), a.find(id="drop-in-progress"))
        a.wait_until(lambda: front_field(self.read(rel), "status") == "in-progress", "status: in-progress on disk")
        a.key("z", "ctrl")
        a.wait_until(lambda: front_field(self.read(rel), "status") == "todo", "status: todo again")

    def test_a_move_saved_while_another_program_reads_the_file(self) -> None:
        # MYLA-1384: the file held open while the card moves (on Windows a
        # plain open shares no deletion, so the app's rename over it fails
        # until it is closed): the app tries again and the move is written,
        # not dropped with "Not saved"
        a = self.app
        rel = "tasks/Board/DEMO-4.md"
        with open(os.path.join(self.root, rel), encoding="utf-8", newline="") as held:
            a.drag(self.card(rel), a.find(id="drop-in-progress"))
            a.tree()
            time.sleep(0.4)
            held.read()
        a.wait_until(lambda: front_field(self.read(rel), "status") == "in-progress", "status: in-progress on disk")
        self.assertFalse(a.exists(contains="Not saved"))

    def test_a_file_changed_on_disk_shows_and_is_checked_again(self) -> None:
        a = self.app
        rel = "tasks/Board/DEMO-4.md"
        a.press(self.card(rel))
        text = self.read(rel).replace("title: Filter the board by epic", "title: Filter the board by epic, changed")
        # a state the board doesn't have: the check finds it
        text = text.replace("status: todo", "status: someday")
        self.write(rel, text)
        a.wait_for(lambda t: any(n["id"] == "title" and n["label"] == "Filter the board by epic, changed" for n in t), "the new title")
        a.key("f", "ctrl+shift")
        a.wait_for(lambda t: any(n["role"] == "text" and rel in n["label"] and "someday" in n["label"] for n in t), "the finding in the panel")

    def test_monkey(self) -> None:
        """Seeded random events for a while: no runtime error, every file
        still reads as a task with its id and a state of the board (any
        line may change: the fields, the title and the source are
        editable, MYLA-1307)."""
        a = self.app
        seed = int(os.environ.get("GENBEYA_MONKEY_SEED", "1310"))
        seconds = float(os.environ.get("GENBEYA_MONKEY_SECONDS", "20"))
        rng = random.Random(seed)
        keys = ["Tab", "Enter", "Escape", "Up", "Down", "Left", "Right", "space", "a", "z", "1", "Home", "End"]
        mods = ["", "", "", "shift", "ctrl", "alt"]
        end = time.monotonic() + seconds
        n = 0
        while time.monotonic() < end:
            r = rng.random()
            if r < 0.45:
                a.press_at(rng.uniform(0, 1920), rng.uniform(0, 900), "left" if rng.random() < 0.9 else "right")
            elif r < 0.8:
                a.key(rng.choice(keys), rng.choice(mods))
            elif r < 0.9:
                a.type(rng.choice(["a", "drag", "1307", " "]))
            else:
                x, y = rng.uniform(0, 1920), rng.uniform(0, 900)
                a.send({"scroll": {"x": x, "y": y, "dx": rng.choice([0, 1, -1]), "dy": rng.choice([1, -1, 3])}})
            n += 1
            if n % 25 == 0:
                a.tree()
        a.tree()
        after = self.files()
        self.assertEqual(sorted(after), sorted(self.before), f"seed {seed}: files came or went")
        for rel, text in after.items():
            if not rel.endswith(".md") or not rel.startswith("tasks/") or "/." in rel:
                continue
            old = self.before[rel]
            if text == old:
                continue
            self.assertIn(front_field(text, "status"), STATUSES + [front_field(old, "status")], f"seed {seed}: {rel}")
            self.assertEqual(front_field(text, "id"), front_field(old, "id"), f"seed {seed}: {rel}'s id")

    # --- editing (MYLA-1307) ----------------------------------------------------

    def open_and_type(self, rel: str, text: str) -> None:
        """The task in `rel` opened, its source shown (ctrl+e), `text`
        typed at its end: unsaved."""
        a = self.app
        a.press(self.card(rel))
        a.wait_for(lambda t: any(n["id"] == "title" for n in t), "the task open")
        a.key("e", "ctrl")
        a.press(self.wait_find(role="textarea"))
        a.key("End", "ctrl")
        a.type(text)
        a.wait_for(lambda t: any(n["id"] == "dirty" for n in t), "the unsaved mark")

    def wait_find(self, **query: str) -> Node:
        """The one element `query` names, once the tree shows it."""
        self.app.wait_for(lambda t: any(Driven.matches(n, query.get("role"), query.get("label"), query.get("id"), None) for n in t), str(query))
        return self.app.find(**query)

    def asked(self) -> None:
        self.app.wait_for(lambda t: any(n["label"] == "Unsaved changes" for n in t), "the question about unsaved changes")

    def answer(self, label: str) -> None:
        a = self.app
        dialog = [n for n in a.tree() if n["role"] == "button" and n["label"] == label]
        # the alert's button is the last of that label (the pane has a Save too)
        a.press(dialog[-1])

    def test_the_source_edited_and_saved_is_the_file(self) -> None:
        rel = "tasks/Board/DEMO-4.md"
        self.open_and_type(rel, "Typed in the source.")
        self.assertEqual(self.read(rel), self.before[rel])
        self.app.key("s", "ctrl")
        self.app.wait_until(lambda: self.read(rel) == self.before[rel] + "Typed in the source.", "the file saved")
        self.app.wait_for(lambda t: not any(n["id"] == "dirty" for n in t), "the mark gone")

    def test_leaving_with_unsaved_changes_save_writes_then_goes(self) -> None:
        rel = "tasks/Board/DEMO-4.md"
        self.open_and_type(rel, "Saved on leaving.")
        self.app.press(self.card("tasks/Board/DEMO-2.md"))
        self.asked()
        self.answer("Save")
        self.app.wait_until(lambda: self.read(rel).endswith("Saved on leaving."), "the file saved")
        self.app.wait_for(lambda t: any(n["id"] == "title" and n["label"] == "Show the workflow's columns side by side" for n in t), "the other task")

    def test_leaving_with_unsaved_changes_discard_and_cancel(self) -> None:
        a = self.app
        rel = "tasks/Board/DEMO-4.md"
        self.open_and_type(rel, "Dropped.")
        a.press(a.find(id="close"))
        self.asked()
        self.answer("Cancel")
        a.wait_for(lambda t: not any(n["label"] == "Unsaved changes" for n in t), "the question closed")
        self.assertTrue(a.exists(id="dirty"))
        a.press(a.find(role="button", label="Wiki"))
        self.asked()
        self.answer("Discard")
        a.wait_for(lambda t: any(n["id"] == "page-path" for n in t), "the wiki")
        self.assertEqual(self.files(), self.before)

    def test_a_status_refused_writes_nothing_and_one_allowed_its_line(self) -> None:
        a = self.app
        rel = "tasks/Board/DEMO-4.md"
        a.press(self.card(rel))
        a.press(self.wait_find(id="status-menu"))
        a.press(self.wait_find(role="item", label="review"))
        a.wait_for(lambda t: any(n["id"] == "refused" and "Evidence" in n["label"] for n in t), "the refusal")
        self.assertEqual(self.files(), self.before)
        a.press(a.find(id="status-menu"))
        a.press(self.wait_find(role="item", label="in-progress"))
        a.wait_until(lambda: front_field(self.read(rel), "status") == "in-progress", "status: in-progress on disk")
        old, new = self.before[rel].split("\n"), self.read(rel).split("\n")
        self.assertEqual([i for i in range(len(old)) if old[i] != new[i]], [4])

    def test_a_file_changed_on_disk_under_unsaved_edits_asks_whose_text(self) -> None:
        a = self.app
        rel = "tasks/Board/DEMO-4.md"
        self.open_and_type(rel, "Mine.")
        theirs = self.before[rel] + "Theirs.\n"
        self.write(rel, theirs)
        a.wait_for(lambda t: any(n["id"] == "conflict" for n in t), "the banner")
        a.press(a.find(id="mine"))
        a.key("s", "ctrl")
        a.wait_until(lambda: self.read(rel) == self.before[rel] + "Mine.", "mine written over theirs")


if __name__ == "__main__":
    unittest.main()
