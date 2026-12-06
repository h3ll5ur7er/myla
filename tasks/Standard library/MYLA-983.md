---
id: MYLA-983
title: "std.unicode: grapheme clusters, line-break classes, case mapping"
type: feature
status: done
priority: medium
labels: [stdlib, unicode, text]
---
Row #10 of [[Project/Standard-library-roadmap]], which had no task. [[selfhost/unicode.my]] has the identifier tables only. A text cursor moves by grapheme clusters, text wraps at line-break opportunities, and `to_upper` beyond ASCII needs the case tables ([[Project/GUI-plan/Rendering]], finding 3).

- **Owns:** `lib/std/unicode.my` (new), its generator under `scripts/`, `docs/Language/Standard-library/Unicode.md`, a row of the index on [[Language/Standard-library]]
- **Package:** U of round 8
- Work by the lane rules of [[Project/Follow-up-plan#round-8-2026-12-01]]: touch only the files this task owns; don't commit seeds or `selfhost/embedded_std.my`.

- [x] The tables generated from the Unicode Character Database of the version `selfhost/unicode.my` uses (15.1), by a script that is committed, as `scripts/gen_std_linalg.py` is; compact (ranges, two-stage tables), their size and the module's check time measured: an implicit cost must stay nothing (D258), so the module is imported, never implicit
- [x] `graphemes(s) -> [str]` and an iterator of byte ranges (UAX #29, extended grapheme clusters), passing `GraphemeBreakTest.txt`
- [x] `line_breaks(s)`: the offsets where a line may break and where it must (UAX #14), passing `LineBreakTest.txt` or the documented exceptions
- [x] `to_upper`, `to_lower`, `to_title`, `fold` on strings and characters (full mappings, no locale tailoring); `category(c)`, `is_alphabetic`, `is_numeric`, `is_whitespace`
- [ ] `width(c)` shared with `std.term.char_width` if the tables allow it without changing std.term's results: **they don't**. std.unicode has its own `char_width(c)` and `width(s)` (std.term's names), from the tables; the two differ on 11,054 scalars (10,964 assigned), so std.term is untouched. Whether std.term should take std.unicode's rule is the owner's call: [[MYLA-1070]]
- [ ] Normalisation (NFC, NFD) as a later box: not started, [[MYLA-1071]]
- [x] The conformance files vendored under `tests/burn/data/` with their licence, a burn test, cases on both runners

## What was built

- **[[lib/std/unicode.my]]**, imported as `import std.unicode as unicode`:
  - grapheme clusters (UAX #29 extended, GB9c's Indic conjuncts included): `graphemes(s: str) -> [str]`, `grapheme_ranges(s: str) -> Graphemes` (an `Iterator<(int, int)>` of byte ranges), `grapheme_count(s: str) -> int`, `next_grapheme(s: str, at: int) -> int`, `prev_grapheme(s: str, at: int) -> int` (back to the nearest boundary no context can undo, then forward: what [[MYLA-976]]'s cursor needs);
  - line breaks (UAX #14 revision 51, LB1 to LB31, with Example 7's regular expression for numbers in place of LB25, which `LineBreakTest.txt` uses): `line_breaks(s: str) -> [LineBreak]`, `LineBreak { at: int, required: bool }`;
  - case (the full mappings, Final_Sigma, no language's tailoring): `to_upper`, `to_lower`, `to_title`, `fold` (`str -> str`) and `char_to_upper`, `char_to_lower`, `char_to_title`, `char_fold` (`char -> str`);
  - properties: `category(c: char) -> Category` (an enum of the 30 values with `name()`, `abbrev()`, `Format`), `is_alphabetic`, `is_numeric` (Nd, Nl, No), `is_whitespace` (White_Space), `char_width(c: char) -> int`, `width(s: str) -> int`, `UNICODE_VERSION`.
  - Positions are byte offsets; a byte that isn't well-formed UTF-8 is one character with U+FFFD's properties, copied unchanged by the case functions.
- **[[scripts/gen_std_unicode.py]]** rewrites the part of the module between `// --- BEGIN GENERATED TABLES` and `// --- END GENERATED TABLES` from the UCD 15.1.0 files (`--fetch DIR` downloads the nine it reads from unicode.org, `--ucd DIR` reads them, `--check` fails when the module isn't current). The source files are not vendored (4.5 MB). Every table is a `str` of base-95 digits (byte `32 + digit`): a three-stage trie over 286 property records (general category, grapheme break, InCB, line break class, East Asian width, and the flags Extended_Pictographic, Alphabetic, White_Space, Cased, Case_Ignorable), runs of simple case mappings, and small tables for the mappings to several characters.
- **Data source**: the UCD 15.1.0 files downloaded from `https://www.unicode.org/Public/15.1.0/ucd/` (UnicodeData, SpecialCasing, CaseFolding, PropList, DerivedCoreProperties, LineBreak, EastAsianWidth, GraphemeBreakProperty, emoji-data), the version of `selfhost/unicode.my`. Nothing was taken from memory; Python's `unicodedata` (also 15.1.0) is only the burn test's cross-check.
- **[[tests/burn/test_unicode.py]]**, its driver [[tests/burn/drivers/unicode_driver.my]], and `tests/burn/data/unicode/` (`GraphemeBreakTest.txt`, `LineBreakTest.txt` of 15.1.0, `LICENSE.txt`: the Unicode License v3).
- **[[examples/text_wrap_unicode.my]]**: mixed-script text wrapped to ten columns at the break opportunities, a cursor moved by clusters, names compared by folding; registered in `test_examples_run.py` and `test_examples_compile.py`.
- **Docs**: [[Language/Standard-library/Unicode]], a row on [[Language/Standard-library]], a section in the skill's `reference/stdlib.md` (both copies).

## Evidence

- **Tests first**: the module's 174 cases were written with the code and run before the tables existed: `44/174 passed` (every case that reads a table failed: `string index 0 out of bounds`). After generating: three cases had wrong expectations of mine (a record number, a base-95 sum, a flag's byte offsets: fixed), then 176/176. The burn test then found one real bug: a title-case run whose delta is 0 (`ǅ` → `ǅ`) read as "no mapping" and fell back to the upper case (50 of the 1,112,064 scalars' title case wrong natively, 4 of the interpreter's 1,408); fixed (`simple` returns -1 when no run holds the code point), with a case for it.
- **Unit cases**: `build/myla test lib/std/unicode.my --stdlib lib`: 186/186 passed; `--native`: 186/186 passed.
- **Conformance** (`python3 -m unittest tests.burn.test_unicode`, 8 tests, OK in 38 s):
  - `GraphemeBreakTest.txt`: **1,187/1,187** natively and in the interpreter (each case's boundaries the same three ways: `next_grapheme`, `prev_grapheme` from the end, `grapheme_ranges`);
  - `LineBreakTest.txt`: **10,274/10,274** natively and in the interpreter, the end required, no exceptions needed;
  - every one of the **1,112,064** scalars natively (and 1,408 in five ranges interpreted) against Python's `unicodedata` 15.1.0: category, `str.upper`/`lower`/`title`/`casefold` (the UCD's full mappings) of the character, the width by the documented rule, `is_numeric`: 0 differences;
  - bytes that are no characters (a lone `0xFF`, a cut-short sequence, a final `0xEF`) through graphemes, line breaks and the case functions.
  - The whole of both files interpreted takes about 8 s (graphemes 1.7 s, line breaks 6.2 s), so the interpreter runs them all, not a sample.
- **Generator**: `python3 scripts/gen_std_unicode.py --ucd <dir> --check` exits 0 on the committed module.
- **Table sizes** (46,814 bytes in all): `STAGE1` 4,352 (2,176 entries), `STAGE2` 15,104 (118 blocks of 64), `STAGE3` 18,528 (1,158 blocks of 8), `RECORDS` 1,430 (286 × 5); simple mappings upper 1,600 (200 runs), lower 1,456 (182), title 112 (14), fold 1,560 (195); full mappings upper 612 + text, lower 6, title 288, fold 624, their texts 1,182.
- **Check time** (x86-64, the tools' embedded library after `scripts/bootstrap.sh`, mean of 20 runs): `myla check` of hello world 6 ms; of a program calling `unicode.to_upper` 10 ms; of one using every part 13 ms. With `--stdlib lib`: 7, 15, 14 ms.
- **Binary size**: hello world 24,312 bytes; with `to_upper` 77,544 (+53 KB); with graphemes, line breaks, case, category and width 93,240 (+69 KB).
- **String tables against list literals** (the trie's three stages as functions returning `[uint16]` literals, the rest unchanged, `scratchpad` variant of the module): `myla check` 39 ms against 15; a binary that scans 196,608 code points' widths 218,848 bytes and 3.65 s against 64,592 bytes and 0.004 s; interpreted, 12,288 widths 30.4 s against 0.67 s. A list literal is built again at every call, and a `const` can't hold a list, so the strings win on every count.
- **Unused costs nothing** (D258, D283): `tests.burn.test_check_cost` and `tests.burn.test_lazy_std` pass (12 tests), before and after the bootstrap that put std.unicode into the tools' embedded library (not committed).
- **Bootstrap**: `scripts/bootstrap.sh` reaches the byte-identical fixed point (36,097,278 bytes, run last, on the final module) with the module in `lib/std/`.
- **Docs**: the page's `myla` block and the skill copies pass `test_doc_blocks` (run on those files).

## Proposals

- **D333** (proposed row): *"Generated tables of `lib/std/` are `str` constants of digits in base 95 (the byte `32 + digit`, `"` and `\` escaped), looked up by index (a trie) or by binary search, not functions that return list literals: a list literal is built at every call (measured for std.unicode: check 2.6× slower, binary 3.4× larger, a lookup 45× slower interpreted, 900× natively). A module with such tables is imported, never implicit, so a program that doesn't use it doesn't carry them ([[MYLA-983]], D258)."*
- **Sharing widths with std.term** ([[MYLA-1070]]): std.term's `char_width` is a hand list of ranges; std.unicode's is UAX #11 plus the general category. Making std.term call std.unicode would change 11,054 answers (for the better: Hangul jamo vowels, the many zero-width marks outside U+0300..U+036F, emoji outside U+1F300..U+1F64F, U+3000's neighbours) and make every program that imports std.term carry the property trie (about 39 KB). Alternatives: (a) std.term imports std.unicode (simplest, the cost above); (b) the generator also writes a width-only table into std.term (the widths change 957 times over the code points: about 5 KB as ranges searched, 14 KB as a two-level table); (c) leave them apart and say so (the state now).

## Follow-ups

- [[MYLA-1070]]: std.term's widths from the UCD (the choice above).
- [[MYLA-1071]]: normalisation (NFC, NFD, NFKC, NFKD) in std.unicode, against `NormalizationTest.txt`.

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
