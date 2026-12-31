---
id: MYLA-995
title: "Pages that still say a chain needs parentheses"
type: chore
status: review
priority: low
labels: [docs]
---
Found by [[MYLA-589]] (D315), outside its lane's files: since a line that starts with `.name` continues the line before it, these pages say what is no longer so, or show the workaround where the plain form now reads better.

- [x] [[Language/Standard-library/Args]]: "in parentheses, as a line can't start with `.`" (its spec chains may drop the parentheses)
- [x] [[Development/Testing]]: the row of `test_line_continuation.py` names only D104 (3)'s cases; it now also holds MYLA-589's program (every rule, the match-arm pattern after a chain, blank lines and comments between) and what stays an error
- [x] The GUI plan's pages ([[Project/GUI-plan]], [[Project/GUI-plan/Styling]], [[Project/GUI-plan/Syntax-with-grammar-change]], [[Project/GUI-plan/Syntax-without-grammar-change]]) wrap modifier chains in parentheses: say where tier 1d is now built
- [x] Dropped (it was not required): once a seed knows D315 (D207), the compiler's own chains in parentheses may lose them

## Evidence

- Args.md says it no more (checked). [[Development/Testing]]'s row names D315's program and what stays an error. The GUI plan's pages say where [[MYLA-589]] is built; [[Project/GUI-plan/Styling]] doesn't mention it.
