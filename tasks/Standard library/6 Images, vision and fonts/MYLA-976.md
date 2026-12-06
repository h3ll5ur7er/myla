---
id: MYLA-976
title: "std.font: a layout that says where every character is"
type: feature
status: done
priority: high
labels: [stdlib, fonts, gui]
---
Finding 2 of [[Project/GUI-plan/Rendering]]: `TextLayout` holds placed glyphs without the character each came from, and no spaces, so a text cursor, a selection and a click's position can't be worked out. A text field needs all three.

- **Owns:** `lib/std/font.my`, `docs/Language/Standard-library/Font.md`
- **Package:** F of round 8
- Work by the lane rules of [[Project/Follow-up-plan#round-8-2026-12-01]]: touch only the files this task owns; don't commit seeds or `selfhost/embedded_std.my`.

- [x] `Placed` gets the byte offset of its character in the text; the tests first. `Placed { glyph, x, y, offset }`; the test function `carets_and_selections` written first failed to check (`struct 'Placed' has no field 'offset'`), then passed
- [x] The layout's lines: `TextLayout.text_lines: [TextLine]`, `TextLine { start, end, baseline, x, advance }` (bytes with the trailing spaces and tabs, without the `\n`; the advance with the trailing spaces). The field is `text_lines` because `lines: int` already exists and keeps its meaning; an empty text has one `TextLine` (its caret's) while `lines` stays 0. Besides: `stops: [CaretStop]` (a stop a character plus the end, `CaretStop { offset, x, line }`), `ascent`, `descent`
- [x] `l.caret(offset) -> (x, y, height)` (a method of `TextLayout`): every offset from 0 to the length, clamped outside; at a `\n` the line's end after its trailing spaces, at a wrapped line's break the next line's start; an offset inside a character snaps to its start
- [x] `l.offset_at(x, y) -> int`: the line under `y` (clamped above the first and below the last), the stop nearest `x` on it; on a wrapped line a click past its end is its last character's start (the offset after it stands on the next line)
- [x] `l.selection_rects(start, end) -> [TextRect]`: one rectangle a line, either order, clamped; empty range none. `TextRect { x, y, w, h: float32 }`, not std.image's `Rect`, whose fields are `int`: carets fall on fractions of a pixel
- [ ] Offsets stand at character boundaries (UTF-8); with [[MYLA-983]], at grapheme clusters. **Characters done** (`char_offsets`, tested with `é` and a tab); grapheme clusters wait for std.unicode ([[MYLA-983]], lane U), so this box stays open; carried on by [[MYLA-1050]] (std.unicode is merged at `eeba244b`, but importing its tables into std.font has a cost to measure first)
- [x] `examples/text_field.my` (new, registered in `test_examples_run.py` and `test_examples_compile.py`) draws a selection and a caret; checked by eye in its PNG (`text_field.my out.png`: "é au " and "l" highlighted, the caret after "l"). `Font.md` has a section "Where every character is"; the skill's std.font entry (both copies)
- [x] Cases interpreted and `--native`, on aarch64 and wasm32, the corpus's fuzz cases unchanged: `build/myla test lib/std/font.my --stdlib lib` 55/55 before, 71/71 after, the same with `--native`, `--target aarch64-linux` and `--target wasm32-wasi` (Node); `python3 -m unittest tests.burn.test_font` OK (FreeType and Pillow references, 200 random layouts against the Python layout, fuzzing plain and `--checked`) unchanged; `test_examples_run`/`_compile`/`_tests` for the new example OK

Speed: the 804-character paragraph of `benchmarks/images_std.my` at 16 px wrapped at 780 px lays out in 95 µs instead of 83 µs natively (median of 200 runs of 16, 2026-12-02), for the stops it now keeps.

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
