---
id: MYLA-980
title: "std.draw: clip to a path"
type: feature
status: todo
priority: medium
labels: [stdlib, graphics, gui]
---
Finding 5 of [[Project/GUI-plan/Rendering]]: `Canvas.clip_to` takes a rectangle. An image with rounded corners, a circular picture and a view that clips its content to its shape need a path.

- **Owns:** `lib/std/draw.my`, `docs/Language/Standard-library/Draw.md`
- **Package:** D of round 8
- Work by the lane rules of [[Project/Follow-up-plan#round-8-2026-12-01]]: touch only the files this task owns; don't commit seeds or `selfhost/embedded_std.my`.

- [ ] `c.clip_path(path, rule = FillRule.NonZero)`: narrows the clip to the path's coverage (through the transform), kept by `save` and restored by `restore`; the rectangle clip stays the fast path when no path clip is set
- [ ] Every drawing call (fill, stroke, masks, images, `clear`) multiplies its coverage by the clip's; anti-aliased edges, checked against the exact area
- [ ] Nested path clips intersect
- [ ] The cost measured and written in `Draw.md` (a clip mask the size of its bounds)
- [ ] Cases on both runners; the fuzz harness unchanged
