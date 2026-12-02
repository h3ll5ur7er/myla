#!/usr/bin/env python3
"""The Decisions page as one heading per decision (MYLA-193).

    python3 scripts/decisions_to_headings.py [PAGE]      # rewrites PAGE in place
    python3 scripts/decisions_to_headings.py --check [PAGE]

PAGE defaults to docs/Project/Decisions.md. The script reads every decision
the page holds, in either form, and writes the page's decisions again in the
heading form:

  - the old form: table rows `| D<n> | <date> | <decision> | <rationale> |`
    anywhere on the page (the log table of before MYLA-193, or rows added to
    the converted page in that form);
  - the heading form this script writes: an index table under `## Index`,
    then one section per month, newest first (`## December 2026`), each
    decision a `### D<n>: <title>` with an anchor `<a id="d<n>"></a>`, its
    date, `**Decision.**` and `**Rationale.**`.

A decision in both forms is taken from its table row. Everything above the
first decision (the introduction, "Adding a decision") is kept, with the two
sentences that described the table form reworded. Running it again on its
output changes nothing, so it can be re-run after rows are added in either
form. The text of each decision and rationale is kept as written; only a
table's `\\|` escapes become `|`, and a decision cell that starts with its
title in bold (after an italic note of what changed it, if any) gives that
title to the heading instead of repeating it.

--check exits 1 when the page isn't in the form the script writes.
Python's standard library only.
"""
from __future__ import annotations

import os
import re
import sys

PAGE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "Project", "Decisions.md")
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December"]
ROW = re.compile(r"^\|\s*D(\d+)\s*\|")
ANCHOR = re.compile(r'^<a id="d(\d+)"></a>$')
HEADING = re.compile(r"^### D(\d+): (.*)$")
MONTH_HEADING = re.compile(r"^## (" + "|".join(MONTHS) + r") \d{4}$")
DATE_LINE = re.compile(r"^\*(\d{4}-\d{2}-\d{2})\*$")

# the sentences of the introduction that described the table form
REWORDED = [
    ("Links in the early rows point at", "Links in the early entries point at"),
    ("; the later rows link their tasks.", "; the later entries link their tasks."),
    ("not editing the old row, which gets an italic note naming the new one. A row may gain a dated clause",
     "not editing the old entry, which gets an italic note naming the new one. An entry may gain a dated clause"),
    ("Add a row at the top with the next number (D315, …), today's date, the decision and the reason,",
     "Add an entry with the next number at the top of its month's section and a line at the top of the index (or a row "
     "`| D<n> | <date> | <decision> | <rationale> |` anywhere on the page, then run `python3 scripts/decisions_to_headings.py`, "
     "which puts it in place), today's date, the decision and the reason,"),
]


class Decision:
    def __init__(self, number: int, date: str, title: str, body: str, rationale: str) -> None:
        self.number, self.date, self.title, self.body, self.rationale = number, date, title, body, rationale

    def key(self):
        return (self.number, self.date, self.title, self.body, self.rationale)


def split_row(line: str) -> list[str]:
    """The cells of a table row: `|` splits outside code spans unless escaped."""
    cells, cur, i, tick = [], [], 0, 0
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    while i < len(s):
        c = s[i]
        if c == "`":
            j = i
            while j < len(s) and s[j] == "`":
                j += 1
            run = j - i
            if tick == 0:
                # a code span only if a closing run of the same length follows
                if s.find("`" * run, j) >= 0:
                    tick = run
            elif run == tick:
                tick = 0
            cur.append(s[i:j])
            i = j
            continue
        if c == "\\" and i + 1 < len(s) and s[i + 1] == "|":
            cur.append("|")
            i += 2
            continue
        if c == "|" and tick == 0:
            cells.append("".join(cur).strip())
            cur = []
            i += 1
            continue
        cur.append(c)
        i += 1
    cells.append("".join(cur).strip())
    return cells


def title_of(cell: str) -> tuple[str, str]:
    """The heading's title and the decision text without it."""
    note = ""
    rest = cell
    m = re.match(r"^(\*(?!\*)(?:[^*]|\*\*)*?\*)\s+", rest)    # a leading italic note
    if m:
        note, rest = m.group(1), rest[m.end():]
    m = re.match(r"^\*\*(.+?)\*\*", rest)
    if m:
        title = m.group(1).strip()
        after = rest[m.end():]
        after = re.sub(r"^\s*([.:]\s*)?", "", after) if re.match(r"^\s*[.:]", after) else after.strip()
        body = (note + " " + after).strip() if note else after
        return title.rstrip(".:"), body
    plain = re.sub(r"\[\[([^\]|]+\|)?([^\]]+)\]\]", r"\2", rest)
    plain = re.sub(r"\*\*?", "", plain)
    first = re.split(r"(?<=[^.]\.)\s|;\s|:\s", plain, maxsplit=1)[0].strip().rstrip(".")
    if len(first) > 90:
        cut = first[:80].rsplit(" ", 1)[0]
        first = cut + " …"
    return first, cell


def from_row(line: str) -> Decision:
    cells = split_row(line)
    if len(cells) != 4:
        raise SystemExit(f"a row with {len(cells)} cells, not 4: {line[:100]}")
    m = re.fullmatch(r"D(\d+)", cells[0])
    if not m:
        raise SystemExit(f"a row without a decision number: {line[:100]}")
    title, body = title_of(cells[2])
    return Decision(int(m.group(1)), cells[1], title, body, cells[3])


def parse(text: str) -> tuple[list[str], dict[int, Decision]]:
    """The lines above the decisions, and the decisions by number."""
    lines = text.split("\n")
    head: list[str] = []
    found: dict[int, Decision] = {}
    rows: dict[int, Decision] = {}
    i = 0
    started = False
    while i < len(lines):
        line = lines[i]
        if ROW.match(line):
            d = from_row(line)
            if d.number in rows:
                raise SystemExit(f"D{d.number} has two rows")
            rows[d.number] = d
            started = True
            i += 1
            continue
        if line.strip() in ("## Log", "## Index") or MONTH_HEADING.match(line) or ANCHOR.match(line):
            started = True
        if ANCHOR.match(line):
            number = int(ANCHOR.match(line).group(1))
            h = HEADING.match(lines[i + 1]) if i + 1 < len(lines) else None
            if not h or int(h.group(1)) != number:
                raise SystemExit(f"the anchor of D{number} isn't followed by its heading")
            j = i + 2
            date = body = rationale = None
            while j < len(lines) and not ANCHOR.match(lines[j]) and not lines[j].startswith("## "):
                ln = lines[j]
                if ROW.match(ln) or re.match(r"^\|\s*(#|-{3})", ln):
                    break    # rows added after it, in the old form
                if DATE_LINE.match(ln):
                    date = DATE_LINE.match(ln).group(1)
                elif ln.startswith("**Decision.** "):
                    body = ln[len("**Decision.** "):]
                elif ln.startswith("**Rationale.** "):
                    rationale = ln[len("**Rationale.** "):]
                elif ln.strip():
                    raise SystemExit(f"D{number}: a line the heading form doesn't have: {ln[:100]}")
                j += 1
            if date is None or body is None or rationale is None:
                raise SystemExit(f"D{number} lacks its date, decision or rationale")
            found[number] = Decision(number, date, h.group(2), body, rationale)
            i = j
            continue
        if not started:
            head.append(line)
        elif not (line.strip() == "" or line.strip() in ("## Log", "## Index") or MONTH_HEADING.match(line)
                  or re.match(r"^\|\s*(#|-{3}|\[D\d+\])", line)):
            # nothing else may stand among the decisions: it would be lost
            raise SystemExit(f"line {i + 1}: text among the decisions that the heading form doesn't keep: {line[:100]}")
        i += 1
    found.update(rows)    # a table row wins: it is what was added last
    return head, found


def render(head: list[str], decisions: dict[int, Decision]) -> str:
    while head and head[-1].strip() == "":
        head.pop()
    intro = "\n".join(head)
    for old, new in REWORDED:
        intro = intro.replace(old, new)
    out = [intro, "", "## Index", "", "| # | Date | Decision | Changed by |", "| --- | --- | --- | --- |"]
    ordered = sorted(decisions.values(), key=lambda d: -d.number)
    for d in ordered:
        note = re.match(r"^\*(?!\*)((?:[^*]|\*\*)*?)\*(\s|$)", d.body)
        changed = ", ".join(dict.fromkeys(re.findall(r"\bD\d+\b", note.group(1)))) if note else ""
        title = d.title.replace("|", "\\|")
        out.append(f"| [D{d.number}](#d{d.number}) | {d.date} | {title} | {changed} |")
    month = None
    for d in ordered:
        y, m = d.date[:4], int(d.date[5:7])
        if (y, m) != month:
            month = (y, m)
            out += ["", f"## {MONTHS[m - 1]} {y}"]
        out += ["", f'<a id="d{d.number}"></a>', f"### D{d.number}: {d.title}", "", f"*{d.date}*", "",
                f"**Decision.** {d.body}", "", f"**Rationale.** {d.rationale}"]
    return "\n".join(out) + "\n"


def convert(text: str) -> str:
    head, decisions = parse(text)
    return render(head, decisions)


def main() -> int:
    args = sys.argv[1:]
    check = "--check" in args
    args = [a for a in args if a != "--check"]
    page = args[0] if args else PAGE
    with open(page, encoding="utf-8") as fh:
        text = fh.read()
    new = convert(text)
    if check:
        if new != text:
            print(f"{page} isn't in the heading form: run python3 scripts/decisions_to_headings.py")
            return 1
        return 0
    with open(page, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(new)
    print(f"{page}: {len(parse(new)[1])} decisions")
    return 0


if __name__ == "__main__":
    sys.exit(main())
