---
id: MYLA-977
title: "std.font: truncation with an ellipsis, and a line limit"
type: feature
status: done
priority: medium
labels: [stdlib, fonts, gui]
---
Finding 3 of [[Project/GUI-plan/Rendering]]: a label that must fit a width can only wrap. Lines break at spaces, tabs and `\n`.

- **Owns:** `lib/std/font.my`, `docs/Language/Standard-library/Font.md`
- **Package:** F of round 8, after [[MYLA-976]] (same file)
- Work by the lane rules of [[Project/Follow-up-plan#round-8-2026-12-01]]: touch only the files this task owns; don't commit seeds or `selfhost/embedded_std.my`.

- [x] `LayoutOptions.with_max_lines(n)`: at most `n` lines; `with_truncation(Truncation.End | Middle | Start | None)`: the last line that doesn't fit is cut and ends in `…` (U+2026, three full stops when the font lacks it). `LayoutOptions` gains `max_lines`, `truncation`, `break_words` (defaults 0, `None`, false: `layout_options()`'s old fields unchanged). End keeps as much of the line's paragraph as fits with the ellipsis, Start the ellipsis and the end of the text's last paragraph, Middle both sides alternately; spaces beside the ellipsis dropped. A truncation also cuts a line wider than `max_width` (an unbroken word). Without a `max_width`: End adds the ellipsis to the line, Start shows it before the last line, Middle both. Cut lines keep carets working: the ellipsis' glyphs carry the first hidden offset, the hidden characters one stop before it
- [x] A word wider than `max_width` may be broken inside (`with_break_words(true)`), at character boundaries: as many characters as fit a line, at least one
- [x] The truncated layout says so (`truncated: bool`), so a view can offer a tooltip
- [ ] With [[MYLA-983]]: break opportunities by line-break class instead of spaces only, a later box (waits for lane U's std.unicode); carried on by [[MYLA-1050]] (std.unicode is merged at `eeba244b`, but importing its tables into std.font has a cost to measure first)
- [x] `Font.md` (a section "Truncation and a line limit", the option list, "Not yet"), the skill's entry (both copies); cases on both runners: the test function `truncated_layouts`, written first (it failed to check: `type 'LayoutOptions' has no method 'with_max_lines'`), and `#test` cases on the three new methods and the new helpers; `build/myla test lib/std/font.my --stdlib lib` 83/83 interpreted, `--native`, `--target aarch64-linux`, `--target wasm32-wasi` 83/83; `tests.burn.test_font` OK unchanged (references, random layouts, fuzzing)

Checked by eye: the label "The quick brown fox jumps over the lazy dog" at 16 px in 150 px renders as "The quick brown f…", "The quick…lazy dog" and "…over the lazy dog", and a two-line limit ends its second line in "…" within the width. `examples/text_field.my` prints the three cuts at 12 px in 110 px and a word broken into "Donau / dampfs / chiff".

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
