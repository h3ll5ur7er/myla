---
id: MYLA-193
title: Decisions page as one heading per decision
type: chore
status: review
priority: low
labels: [docs]
---
Found by the October 2026 review of the whole project ([[Project/Review-2026-10]]). [[Project/Decisions]] is a 97-row table with decision cells up to 2,600 characters and rationale cells up to 1,500 (12,800 words in one table), newest first, with "(1)…(4)" sub-numbering inside cells. It is the project's "why" and it can't be read in any Markdown renderer or searched by topic.

- [x] One `###` heading per decision (number, date, title, decision, rationale, superseded by / supersedes), grouped by area or by date, with a short index table at the top
- [ ] A convention for decisions made and superseded on the same day (D94 → D96 → D97): a "provisional" marker, or waiting a day before numbering
- [x] The references `D1–D58` across the wiki replaced by a link to the page (already: none is left outside the reviews' history)

On hold ([[MYLA-205]]): Genbeya gets a decision-management mechanism soon, which may replace this page's format.

## Evidence

Checked at `e70eda2` first: the page was one table of 314 rows (D1 to D314), newest first; the "On hold" for Genbeya's decision mechanism ([[MYLA-205]]) is unresolved, so the conversion is a script that can be run again, not a hand edit. What reads the page's table form: nothing parses it (no test, no tool; the website links the page by path only: `website/src/app/shell/footer.component.ts`, `website/scripts/test/markdown.test.mjs`); the skill's `reference/compiler.md` told agents to add "a new row at the top" (now: the row, then the script); `[[Project/Decisions]]` links keep working, and no `[[Project/Decisions#…]]` link exists. `D1–D58` is gone from the README and the wiki (only the reviews' own history quotes it).

The form (`scripts/decisions_to_headings.py`): the introduction and "Adding a decision" kept (four sentences that said "row" reworded); `## Index`, a table of number (linked to the entry), date, title and the decisions that changed it (from the entry's italic note); then one section per month, newest first (`## December 2026` … `## June 2026`), and per decision `<a id="dN"></a>`, `### DN: <title>`, `*<date>*`, `**Decision.** …`, `**Rationale.** …`. The title is the decision cell's leading bold phrase (237 of 314), else its first clause; the text is kept word for word (a table's `\|` becomes `|`). An entry is linked as `[[Project/Decisions#dN]]`.

### How to re-run it (for the coordinator, after adding D315 to D336)

1. Add the new decisions as old-form rows, `| D315 | 2026-12-0x | **Title** ([[MYLA-…]]): decision | rationale |`, anywhere on the page: below `## Index`, at the end, or in a table of their own (its header and separator lines may stay). It also takes the old one-table page whole, so rows added to `master`'s page before this commit work too.
2. `python3 scripts/decisions_to_headings.py` (rewrites `docs/Project/Decisions.md`; prints the count of decisions).
3. `python3 scripts/decisions_to_headings.py --check` exits 0; `python3 -m unittest tests.burn.test_decisions_page` passes. CI's `board` job runs both.

The script refuses (exits with a message, changing nothing) a row without four cells, two rows of one number, and any other text among the decisions, which it would otherwise lose. Running it on its own output changes nothing (`test_it_is_a_fixed_point`, and on the repository's page).

- Tests (`tests/burn/test_decisions_page.py`, 6): the old form to headings (index, months, anchors, the note's `Changed by`, `\|`), the fixed point, rows added to the converted page in the old form give what converting everything at once gives (above the index and appended with a table header), stray text refused, every word of each of the page's 314 decision cells kept and each rationale unchanged, and the script with `--check` on the repository's page.
- The page's conversion is a commit of its own that changes only `docs/Project/Decisions.md` (the next one).

### Same-day decisions (the second box): a proposal for the owner

Proposed: a decision is numbered when it is accepted, and one that is changed again on the day it was made (D94 → D96 → D97) is edited in place, with "(revised the same day)" after its date, instead of taking a new number; from the next day on, a change is a new decision as now. Not applied to the page: it needs the owner's word, and it doesn't renumber the past ones.

Reviewed 2026-12-31 (D975), waits for the owner: test_decisions_page 6 OK, decisions_to_headings.py --check 0; the page has headings and an index. Only the convention for same-day decisions is undecided (D934/D945 of one day show today's way: both kept, "replaced by").

Question: Decisions changed on the day they were made: keep both numbers with "replaced by" (today's practice, recommended) or edit in place as the task proposes?
