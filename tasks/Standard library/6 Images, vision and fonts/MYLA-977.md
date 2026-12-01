---
id: MYLA-977
title: "std.font: truncation with an ellipsis, and a line limit"
type: feature
status: todo
priority: medium
labels: [stdlib, fonts, gui]
---
Finding 3 of [[Project/GUI-plan/Rendering]]: a label that must fit a width can only wrap. Lines break at spaces, tabs and `\n`.

- **Owns:** `lib/std/font.my`, `docs/Language/Standard-library/Font.md`
- **Package:** F of round 8, after [[MYLA-976]] (same file)
- Work by the lane rules of [[Project/Follow-up-plan#round-8-2026-12-01]]: touch only the files this task owns; don't commit seeds or `selfhost/embedded_std.my`.

- [ ] `LayoutOptions.with_max_lines(n)`: at most `n` lines; `with_truncation(Truncation.End | Middle | Start | None)`: the last line that doesn't fit is cut and ends in `…` (U+2026, three full stops when the font lacks it)
- [ ] A word wider than `max_width` may be broken inside (`with_break_words(true)`), at character boundaries
- [ ] The truncated layout says so (`truncated: bool`), so a view can offer a tooltip
- [ ] With [[MYLA-983]]: break opportunities by line-break class instead of spaces only, a later box
- [ ] `Font.md`, cases on both runners
