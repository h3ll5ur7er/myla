"""Burn test: `scripts/decisions_to_headings.py`, the Decisions page as one
heading per decision (MYLA-193). Python only: it builds no Myla tools."""
import os
import re
import subprocess
import sys
import tempfile
import unittest
from collections import Counter

_REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_SCRIPT = os.path.join(_REPO, "scripts", "decisions_to_headings.py")
_PAGE = os.path.join(_REPO, "docs", "Project", "Decisions.md")

sys.path.insert(0, os.path.join(_REPO, "scripts"))
import decisions_to_headings as dth  # noqa: E402

OLD = """# Decisions

Intro. A decision is settled: changing one means adding a new numbered decision that supersedes it, not editing the old row, which gets an italic note naming the new one. A row may gain a dated clause.

## Adding a decision

Add a row at the top with the next number (D315, …), today's date, the decision and the reason, and update the pages.

## Log

| # | Date | Decision | Rationale |
|---|------|----------|-----------|
| D12 | 2026-11-02 | *Changed by D13: now `a \\| b`.* **Pipes** ([[MYLA-1]]): `x |> f` and `a \\| b` | Because |
| D11 | 2026-11-01 | **A title.** And the rest | Why |
| D2 | 2026-06-26 | Function keyword is `fun` (not `fn`) | Owner preference |
"""


class DecisionsPage(unittest.TestCase):
    def test_the_old_form_becomes_headings(self) -> None:
        new = dth.convert(OLD)
        self.assertIn("## Index\n\n| # | Date | Decision | Changed by |\n| --- | --- | --- | --- |\n"
                      "| [D12](#d12) | 2026-11-02 | Pipes | D13 |\n| [D11](#d11) | 2026-11-01 | A title |  |\n"
                      "| [D2](#d2) | 2026-06-26 | Function keyword is `fun` (not `fn`) |  |\n", new)
        self.assertIn('\n## November 2026\n\n<a id="d12"></a>\n### D12: Pipes\n\n*2026-11-02*\n\n'
                      "**Decision.** *Changed by D13: now `a | b`.* ([[MYLA-1]]): `x |> f` and `a | b`\n\n"
                      "**Rationale.** Because\n", new)
        self.assertIn('### D11: A title\n\n*2026-11-01*\n\n**Decision.** And the rest\n', new)
        self.assertIn('\n## June 2026\n\n<a id="d2"></a>\n### D2: Function keyword is `fun` (not `fn`)\n', new)
        self.assertIn("not editing the old entry", new)
        self.assertNotIn("## Log", new)
        self.assertNotIn("| D12 |", new)

    def test_it_is_a_fixed_point(self) -> None:
        once = dth.convert(OLD)
        self.assertEqual(dth.convert(once), once)

    def test_rows_added_to_the_converted_page_are_put_in_place(self) -> None:
        # the coordinator's case: the converted page, then rows in the old form
        old_top, rest = OLD.split("| D12 |", 1)
        converted = dth.convert(old_top.rstrip("\n").rsplit("\n", 2)[0] + "\n" + "| D12 |" + rest)
        row = "| D13 | 2026-12-01 | **Newer** ([[MYLA-2]]): more | Since |\n"
        with_row = converted.replace("## Index\n", row + "\n## Index\n", 1)
        everything = OLD.replace("|---|------|----------|-----------|\n", "|---|------|----------|-----------|\n" + row)
        self.assertEqual(dth.convert(with_row), dth.convert(everything))
        appended = converted + "\n| # | Date | Decision | Rationale |\n|---|---|---|---|\n" + row
        self.assertEqual(dth.convert(appended), dth.convert(everything))

    def test_text_among_the_decisions_is_refused(self) -> None:
        with self.assertRaises(SystemExit):
            dth.convert(dth.convert(OLD) + "\nA stray paragraph.\n")

    def test_the_pages_text_is_kept(self) -> None:
        # every word of each decision cell is in its heading and text, and
        # its rationale is unchanged, read from the page's own rows (before
        # the conversion) or from its headings (after)
        with open(_PAGE, encoding="utf-8") as fh:
            text = fh.read()
        cells = {}
        for line in text.split("\n"):
            if dth.ROW.match(line):
                c = dth.split_row(line)
                cells[int(c[0][1:])] = (c[1], c[2], c[3])
        _, decisions = dth.parse(dth.convert(text))
        self.assertGreater(len(decisions), 300)
        for n, (date, cell, rationale) in cells.items():
            with self.subTest(decision=n):
                d = decisions[n]
                self.assertEqual((d.date, d.rationale), (date, rationale))
                self.assertEqual(Counter(re.findall(r"\w+", cell)) - Counter(re.findall(r"\w+", d.title + " " + d.body)), Counter())

    def test_the_script_on_the_repository_s_page(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            page = os.path.join(tmp, "Decisions.md")
            with open(_PAGE, encoding="utf-8") as fh, open(page, "w", encoding="utf-8") as out:
                out.write(fh.read())
            subprocess.run([sys.executable, _SCRIPT, page], check=True, capture_output=True)
            check = subprocess.run([sys.executable, _SCRIPT, "--check", page], capture_output=True, text=True)
            self.assertEqual(check.returncode, 0, check.stdout)


if __name__ == "__main__":
    unittest.main()
