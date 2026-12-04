---
id: MYLA-980
title: "std.draw: clip to a path"
type: feature
status: done
priority: medium
labels: [stdlib, graphics, gui]
---
Finding 5 of [[Project/GUI-plan/Rendering]]: `Canvas.clip_to` takes a rectangle. An image with rounded corners, a circular picture and a view that clips its content to its shape need a path.

- **Owns:** `lib/std/draw.my`, `docs/Language/Standard-library/Draw.md`
- **Package:** D of round 8
- Work by the lane rules of [[Project/Follow-up-plan#round-8-2026-12-01]]: touch only the files this task owns; don't commit seeds or `selfhost/embedded_std.my`.

- [x] `c.clip_path(path, rule = FillRule.NonZero)`: narrows the clip to the path's coverage (through the transform), kept by `save` and restored by `restore`; the rectangle clip stays the fast path when no path clip is set. The canvas has two new fields, `clip_mask: Mask` (over the clip's rectangle) and `masked: bool`; a clip whose coverage is all 255 (a rectangle at whole pixels) keeps no mask (`nested_clip_paths` checks `!t.masked` after a translated rectangle). Without a mask every drawing call takes the code it took before: the existing pictures are unchanged (`fill_matches_masks`, `canvas_fills`, `test_draw`'s Pillow comparisons pass unchanged)
- [x] Every drawing call (fill, stroke, masks, images, `clear`) multiplies its coverage by the clip's; anti-aliased edges, checked against the exact area. `clip_path_coverage`: white over black through a clip to a circle gives `coverage(circle)` exactly for `fill` (solid and gradient), `stroke`, `fill_mask`, `draw_image`, `clear` and `line_aliased`; `clear` and `set_pixel` mix by a partial share (`clear_through_a_clip`). Burn: `test_clip_path_exact_area` (a new driver command `clip`) fills 60 random polygon sets (convex, star, self-intersecting, partly outside; both rules) through a clip natively and `--checked`, 3 interpreted: within one level of the exact per-pixel areas. Looked at a rendered example (stripes clipped to a circle, a gradient card with rounded corners and a circle clip nested in it): the edges anti-aliased, the nested clip keeps the card's corner
- [x] Nested path clips intersect: their coverages multiply (`nested_clip_paths`: two half-pixel squares give 64, 128, 255 where the exact overlap is 1/4, 1/2, 1; even-odd the same; a `clip_to` after a path clip keeps the mask)
- [x] The cost measured and written in `Draw.md` (a clip mask the size of its bounds): natively at 1920×1080, `clip_path` to a 1000×800 rounded rectangle 6.7 ms, a whole-canvas fill through it 10.3 ms against 5.3 ms through a rectangle clip of the same size (best of 10, 2026-12-02)
- [x] Cases on both runners; the fuzz harness unchanged. Before: `build/myla test lib/std/draw.my --stdlib lib` failed with `type 'Canvas' has no method 'clip_path'`. After: 89/89 interpreted, 89/89 `--native`, 89/89 `--target wasm32-wasi` (`MYLA_EMULATOR="node tools/wasm/run.mjs"`); `--target aarch64-linux` checks (`check --target aarch64-linux`: ok) but can't run here (no `qemu-aarch64`). `python3 -m unittest tests.burn.test_draw`: 7 tests OK (the random exact-area corpus unchanged, plus the new clip case)

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
