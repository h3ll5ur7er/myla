---
id: MYLA-983
title: "std.unicode: grapheme clusters, line-break classes, case mapping"
type: feature
status: in-progress
priority: medium
labels: [stdlib, unicode, text]
---
Row #10 of [[Project/Standard-library-roadmap]], which had no task. [[selfhost/unicode.my]] has the identifier tables only. A text cursor moves by grapheme clusters, text wraps at line-break opportunities, and `to_upper` beyond ASCII needs the case tables ([[Project/GUI-plan/Rendering]], finding 3).

- **Owns:** `lib/std/unicode.my` (new), its generator under `scripts/`, `docs/Language/Standard-library/Unicode.md`, a row of the index on [[Language/Standard-library]]
- **Package:** U of round 8
- Work by the lane rules of [[Project/Follow-up-plan#round-8-2026-12-01]]: touch only the files this task owns; don't commit seeds or `selfhost/embedded_std.my`.

- [ ] The tables generated from the Unicode Character Database of the version `selfhost/unicode.my` uses (15.1), by a script that is committed, as `scripts/gen_std_linalg.py` is; compact (ranges, two-stage tables), their size and the module's check time measured: an implicit cost must stay nothing (D258), so the module is imported, never implicit
- [ ] `graphemes(s) -> [str]` and an iterator of byte ranges (UAX #29, extended grapheme clusters), passing `GraphemeBreakTest.txt`
- [ ] `line_breaks(s)`: the offsets where a line may break and where it must (UAX #14), passing `LineBreakTest.txt` or the documented exceptions
- [ ] `to_upper`, `to_lower`, `to_title`, `fold` on strings and characters (full mappings, no locale tailoring); `category(c)`, `is_alphabetic`, `is_numeric`, `is_whitespace`
- [ ] `width(c)` shared with `std.term.char_width` if the tables allow it without changing std.term's results
- [ ] Normalisation (NFC, NFD) as a later box
- [ ] The conformance files vendored under `tests/burn/data/` with their licence, a burn test, cases on both runners
