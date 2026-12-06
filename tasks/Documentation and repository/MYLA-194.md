---
id: MYLA-194
title: Validate the task board in CI; one evidence heading; the task types
type: chore
status: done
priority: low
labels: [repository, genbeya]
---
Found by the October 2026 review of the whole project ([[Project/Review-2026-10]]). The board is in good mechanical shape (159 tasks, every one parses, ids match file names, no broken references), and a script keeps it that way. Found on 2026-10-31:

- three invalid `type` values (`test` on [[MYLA-144]], `design` on [[MYLA-160]] and [[MYLA-166]]; `.genbeya.yml` has no `types:`, so the valid ones are `bug`, `feature`, `improvement`, `chore`): add `types:` to `.genbeya.yml` (the owner's call) or recode them
- the evidence convention has three shapes (`## Evidence`, `## Outcome`/`## Results`, inside the checklist); [[Development/Conventions]] names no heading
- 17 `done` tasks keep unticked items (mostly superseded closures); number gaps 90, 91, 112–115, 117, 118 are unexplained
- epic parents ([[MYLA-61]], [[MYLA-62]], [[MYLA-64]] to [[MYLA-67]]) live in `Roadmap ideas/` while their children live in their own epics

- [x] `scripts/check_tasks.py` (front matter, statuses, types, id vs file name, unticked items in `done`, missing evidence) run by CI (a `board` job of its own: there is no `unit` job)
- [x] `## Evidence` as the one heading, named in Conventions (already, since MYLA-214); the validator warns about the other shapes. Retitling them is left to the files' owners (see Evidence)
- [x] The types, the gaps and the epic parents settled: `design`/`test` recoded before this round; two new `refactor` types reported (below); the gaps written into Conventions; the epic parents in their epics with `## Children` (already)

Decided ([[MYLA-214]]): no new types (Genbeya gets its own decision convention), so `design` and `test` become `chore`; epic parents into their folders with `## Children`; `## Evidence` as the one heading; one pull request per theme.

## Evidence

Checked against the tree at `e70eda2` (round 8's start) first: of the four findings of 2026-10-31, `## Evidence` is already named in [[Development/Conventions]], `design` and `test` are gone (MYLA-144, 160, 166 are `chore` or other valid types), and the epic parents ([[MYLA-61]], [[MYLA-62]], [[MYLA-64]] to [[MYLA-67]]) already live in their epics with a `## Children` list. What was missing is the validator, which this task adds:

- `scripts/check_tasks.py` (Python's standard library only): errors for front matter, required fields, id against file name and duplicates, unknown `status`/`type`/`priority` (types from `.genbeya.yml`'s `types:` or Genbeya's four defaults), and `[[…]]` references outside code that name no task or page; warnings for `done` with unticked items, `review`/`done` without `## Evidence`, `## Outcome`/`## Results`, and references to files that have gone; a summary of states and unused numbers. `--strict` fails on warnings, `--quiet` hides them.
- `tests/burn/test_check_tasks.py`, written first (7 failures without the script): clean board, every error, references in code, configured types, warnings and `--strict`, the summary, and this repository's board. With the script: 6 pass; the repository case fails on exactly the two errors below until they are fixed.
- CI: a `board` job of its own (`.github/workflows/ci.yml`), the validator's tests then the board; listed in [[Development/Testing]]. The burn job's `discover` runs the tests too.
- [[Development/Conventions]]: what the validator checks, and why numbers have gaps (blocks per lane; 90, 91, 112–115, 117, 118 were never used).

What it finds on the board at `e70eda2` (638 tasks: backlog 53, todo 42, in-progress 7, review 75, done 461), not fixed here because the files belong to others:

- 2 errors: `type: refactor` on [[MYLA-758]] and [[MYLA-885]] (lane T's) — recode to `improvement` (MYLA-214 decided no new types).
- 150 warnings: 116 `done` and 7 `review` tasks without `## Evidence` (most older than the convention), 24 `done` tasks with unticked items (the Rust edition's 11 and the editor tooling's 47–51 the most, closures that kept their checklists), 3 `## Outcome`/`## Results` headings ([[MYLA-61]], [[MYLA-109]], [[MYLA-144]]), 3 references to files that have gone (`lib/std/platform_aarch64.my` on [[MYLA-754]], two removed corpus files on [[MYLA-313]] and [[MYLA-385]]).
- 354 unused numbers below MYLA-992, most of them blocks handed to lanes and not used.

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
