"""Burn test: the task board's validator, `scripts/check_tasks.py` (MYLA-194).

Each case writes a small repository (`.genbeya.yml`, `docs/`, `tasks/`) into a
temporary directory and runs the script on it; the last case runs it on this
repository's own board, which must have no errors (the warnings are reported,
not failed). The script needs only Python's standard library, so this module
builds no Myla tools."""
import os
import subprocess
import sys
import tempfile
import unittest

_REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_SCRIPT = os.path.join(_REPO, "scripts", "check_tasks.py")

_SETTINGS = """\
name: T
wikiRoot: docs
wikiHome: Home.md
taskRoot: tasks
taskPrefix: MYLA
statuses:
  - backlog
  - todo
  - in-progress
  - review
  - done
"""


def task(id_: str, status: str = "todo", body: str = "Text.\n", extra: str = "type: bug\npriority: low\n") -> str:
    return f"---\nid: {id_}\ntitle: \"A task: {id_}\"\n{extra}status: {status}\nlabels: [a, b]\n---\n{body}"


class Board(unittest.TestCase):
    def run_on(self, files: dict[str, str], *args: str) -> tuple[int, str]:
        with tempfile.TemporaryDirectory() as root:
            files = {".genbeya.yml": _SETTINGS, "docs/Home.md": "# Home\n", "docs/Guide/Getting-started.md": "# Getting started\n", **files}
            for rel, text in files.items():
                path = os.path.join(root, rel)
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text)
            p = subprocess.run([sys.executable, _SCRIPT, "--root", root, *args], capture_output=True, text=True)
            return p.returncode, p.stdout + p.stderr

    def test_a_clean_board_passes(self) -> None:
        code, out = self.run_on({
            "tasks/MYLA-1.md": task("MYLA-1", body="See [[MYLA-2]], [[Home]], [[Getting started]], [[Guide/Getting-started|the guide]] and [[docs/Home.md#L1-L2]].\n"),
            "tasks/Epic/Sub/MYLA-2.md": task("MYLA-2", "done", "- [x] did it\n\n## Evidence\n\nRan it.\n"),
        })
        self.assertEqual(code, 0, out)
        self.assertIn("2 tasks, 0 errors, 0 warnings", out)

    def test_errors_fail(self) -> None:
        code, out = self.run_on({
            "tasks/MYLA-1.md": task("MYLA-1", "doing"),
            "tasks/MYLA-2.md": task("MYLA-3"),
            "tasks/MYLA-4.md": task("MYLA-4", extra="type: design\npriority: soon\n"),
            "tasks/MYLA-5.md": "no front matter\n",
            "tasks/MYLA-6.md": "---\nid: MYLA-6\nstatus: todo\n---\n",
            "tasks/A/MYLA-7.md": task("MYLA-7"),
            "tasks/B/MYLA-7.md": task("MYLA-7"),
            "tasks/MYLA-8.md": task("MYLA-8", body="[[MYLA-99]] and [[No such page]] and [[src/gone.my#L3]]\n"),
        })
        self.assertEqual(code, 1, out)
        for expected in [
            "tasks/MYLA-1.md: error: status 'doing' is not one of backlog, todo, in-progress, review, done",
            "tasks/MYLA-2.md: error: id 'MYLA-3' does not match the file name",
            "tasks/MYLA-4.md: error: type 'design' is not one of bug, feature, improvement, chore",
            "tasks/MYLA-4.md: error: priority 'soon' is not one of urgent, high, medium, low",
            "tasks/MYLA-5.md: error: no front matter",
            "tasks/MYLA-6.md: error: no title",
            "error: MYLA-7 is the id of more than one file: tasks/A/MYLA-7.md, tasks/B/MYLA-7.md",
            "tasks/MYLA-8.md:9: error: [[MYLA-99]] names no task",
            "tasks/MYLA-8.md:9: error: [[No such page]] names no task, page or file",
            "tasks/MYLA-8.md:9: warning: [[src/gone.my#L3]] names a file that doesn't exist (any more)",
        ]:
            self.assertIn(expected, out)

    def test_references_in_code_are_not_checked(self) -> None:
        code, out = self.run_on({"tasks/MYLA-1.md": task("MYLA-1", body="`[[MYLA-99]]`\n\n```\n[[Nothing]]\n```\n")})
        self.assertEqual(code, 0, out)

    def test_the_configured_types_replace_the_default_ones(self) -> None:
        settings = _SETTINGS + "types:\n  - bug\n  - name: design\n    icon: pen\n"
        code, out = self.run_on({".genbeya.yml": settings, "tasks/MYLA-1.md": task("MYLA-1", extra="type: design\n"),
                                 "tasks/MYLA-2.md": task("MYLA-2", extra="type: chore\n")})
        self.assertEqual(code, 1, out)
        self.assertIn("tasks/MYLA-2.md: error: type 'chore' is not one of bug, design", out)
        self.assertNotIn("MYLA-1.md", out)

    def test_warnings_are_reported_and_fail_only_when_strict(self) -> None:
        files = {
            "tasks/MYLA-1.md": task("MYLA-1", "done", "- [x] one\n- [ ] two\n"),
            "tasks/MYLA-2.md": task("MYLA-2", "review", "## Outcome\n\nIt works.\n"),
            "tasks/MYLA-3.md": task("MYLA-3", "backlog", "- [ ] later\n"),
        }
        code, out = self.run_on(files)
        self.assertEqual(code, 0, out)
        for expected in [
            "tasks/MYLA-1.md: warning: done with 1 unticked item",
            "tasks/MYLA-1.md: warning: done without an '## Evidence' heading",
            "tasks/MYLA-2.md: warning: review without an '## Evidence' heading",
            "tasks/MYLA-2.md:9: warning: '## Outcome' holds evidence: the heading is '## Evidence'",
            "3 tasks, 0 errors, 4 warnings",
        ]:
            self.assertIn(expected, out)
        self.assertNotIn("MYLA-3", out)
        code, out = self.run_on(files, "--strict")
        self.assertEqual(code, 1, out)

    def test_the_summary_counts_states_and_number_gaps(self) -> None:
        code, out = self.run_on({"tasks/MYLA-1.md": task("MYLA-1"), "tasks/MYLA-4.md": task("MYLA-4", "done", "## Evidence\n\nYes.\n")})
        self.assertEqual(code, 0, out)
        self.assertIn("todo 1, done 1", out)
        self.assertIn("2 unused numbers below MYLA-4: 2, 3", out)

    def test_this_repository_s_board_has_no_errors(self) -> None:
        p = subprocess.run([sys.executable, _SCRIPT, "--root", _REPO], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)


if __name__ == "__main__":
    unittest.main()
