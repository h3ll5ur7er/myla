---
id: MYLA-982
title: "std.draw: what a window needs: moving pixels, BGRA words, a faster mask blend"
type: improvement
status: in-progress
priority: medium
labels: [stdlib, graphics, gui, performance]
---
Findings 7 and 10 of [[Project/GUI-plan/Rendering]]. A 1080p page of 5,680 glyphs takes 16 to 17 ms to repaint whole (about 3 µs a glyph); X11 and Windows show BGRX and BGRA words where the canvas holds RGBA bytes.

- **Owns:** `lib/std/draw.my`, `lib/std/image.my` (one function), their pages
- **Package:** D of round 8, after [[MYLA-981]]
- Work by the lane rules of [[Project/Follow-up-plan#round-8-2026-12-01]]: touch only the files this task owns; don't commit seeds or `selfhost/embedded_std.my`.

- [ ] `c.scroll(r: Rect, dx: int, dy: int)`: the pixels of a rectangle moved within it, the uncovered strip left for the caller to repaint; overlapping moves right in either direction
- [ ] `image.to_bgra(img, r: Rect) -> [uint8]` (or into a buffer given): a rectangle of an RGBA image as BGRA bytes, premultiplied or with the alpha set to 255, for [[MYLA-985]]'s backends
- [ ] `fill_masks` measured (the probe's page, `benchmarks/`), then made faster where the time is: one clip test a mask, a row at a time, the solid-paint opaque case without the general compositing. Target: under 1.5 µs a glyph on the probe's page; the measured numbers in the task whatever they are
- [ ] The pictures unchanged to the byte (the burn suite's Pillow comparisons)
