---
id: MYLA-976
title: "std.font: a layout that says where every character is"
type: feature
status: todo
priority: high
labels: [stdlib, fonts, gui]
---
Finding 2 of [[Project/GUI-plan/Rendering]]: `TextLayout` holds placed glyphs without the character each came from, and no spaces, so a text cursor, a selection and a click's position can't be worked out. A text field needs all three.

- **Owns:** `lib/std/font.my`, `docs/Language/Standard-library/Font.md`
- **Package:** F of round 8
- Work by the lane rules of [[Project/Follow-up-plan#round-8-2026-12-01]]: touch only the files this task owns; don't commit seeds or `selfhost/embedded_std.my`.

- [ ] `Placed` gets the byte offset of its character in the text; the tests first
- [ ] The layout's lines: for each, the byte range of the text it holds, its baseline, its left edge and its advance (spaces and tabs included, so a cursor can stand after a trailing space)
- [ ] `caret(l, offset) -> (x, y, height)`: where the cursor stands before the character at a byte offset, for every offset from 0 to the text's length, at a line's end and at a wrapped line's start
- [ ] `offset_at(l, x, y) -> int`: the byte offset nearest a point (a click), the nearer side of the character under it; above the first line and below the last clamp
- [ ] `selection_rects(l, start, end) -> [Rect]`: one rectangle a line for a range
- [ ] Offsets stand at character boundaries (UTF-8); with [[MYLA-983]], at grapheme clusters
- [ ] `examples/font_text.my` or a new example shows a caret and a selection drawn; `Font.md`
- [ ] Cases interpreted and `--native`, on aarch64 and wasm32, the corpus's fuzz cases unchanged
