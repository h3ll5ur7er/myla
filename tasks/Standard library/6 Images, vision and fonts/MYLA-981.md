---
id: MYLA-981
title: "std.draw: layers, a group drawn with one opacity"
type: feature
status: done
priority: medium
labels: [stdlib, graphics, gui]
---
Finding 6 of [[Project/GUI-plan/Rendering]]: a group of shapes can't be made translucent as a whole (each shape's alpha shows the ones under it), which fading a view, a sheet's backdrop and a drag image need.

- **Owns:** `lib/std/draw.my`, `docs/Language/Standard-library/Draw.md`
- **Package:** D of round 8, after [[MYLA-980]]
- Work by the lane rules of [[Project/Follow-up-plan#round-8-2026-12-01]]: touch only the files this task owns; don't commit seeds or `selfhost/embedded_std.my`.

- [x] `c.begin_layer(opacity = 1.0, bounds: Option<Rect> = None)` and `c.end_layer()`: what is drawn between them goes to a transparent buffer of the clip's (or `bounds`') size and is composited onto the canvas at `end_layer`, with the opacity; layers nest; the transform and clip carry over. The canvas has three new fields: `ox`, `oy` (the buffer's top left pixel in canvas coordinates; every pixel index goes through them, 0 outside a layer so nothing else changes) and `layers` (the images under the buffer). `begin_layer` saves the state and `end_layer` restores it, undoing saves made inside; `restore` doesn't pop past a layer's start; `width()`/`height()` stay the canvas's. Module tests: `layers` (two opaque squares at half opacity: the overlap shows only the top one, `(127, 127, 255)`; translucent shapes, a gradient, a transform and a nested layer give byte for byte what separate canvases drawn with `draw_image` give), `layer_bounds` (bounds drop what is outside; pixels, masks and images keep canvas coordinates; an empty layer and an unmatched `end_layer` do nothing)
- [x] `c.shadow(path, blur, dx, dy, color)`: a path's coverage blurred and filled, for the shadows under cards and windows. A Gaussian of its own (std.imgproc is 6,838 lines with std.unionfind, std.random and std.math behind it, which every user of std.draw would then check): the sampled kernel `exp(-x²/2σ²)` over `ceil(3σ)` a side as std.imgproc's, separable, in float64, zero outside, rounded once; only the coverage that reaches the clip through the kernel is rasterised. `shadows` checks no blur against a moved fill (equal images) and σ = 1 against the exact separable sums, every pixel within a level, the area kept within 0.05 px
- [x] The pictures compared with Pillow's or the exact values in the burn suite, as the module's others are: `test_layers` (12 cases natively, 2 interpreted: random translucent polygons in a layer of random opacity over a random translucent or opaque background, each pixel against the exact float source-over of the shapes drawn alone, within half a level) and `test_shadows` (10 natively, 2 interpreted: random polygon sets, σ of 0 to 2.5, fractional offsets, against the exact areas blurred by the same kernel in Python, within 1.5 levels). `python3 -m unittest tests.burn.test_draw`: 9 tests OK. A rendered example looked at: a card with a soft shadow, and three circles at half alpha each beside the same group in a layer at half opacity (the overlaps gone in the layer)
- [x] `Draw.md`, with the cost of a layer (a buffer and a pass), natively at 1920×1080, best of 10: an empty whole-canvas layer 11.6 ms (nearly all making the 8 MB buffer, `image.new`'s `list.filled`, [[MYLA-949]]), a 300×200 layer with a rounded rectangle 1.8 ms; a 300×200 shadow blurred by 8 px 11.3 ms, without a blur 1.1 ms. The compositing pass is `blend` written out over the list taken out of the canvas (a method call a pixel cost more than the blend: a whole-canvas layer with a fill went from 50 to 38 ms)

Tests first: `build/myla test lib/std/draw.my --stdlib lib` failed with `type 'Canvas' has no method 'begin_layer'` before the code; after, 92/92 interpreted, `--native`, `--target wasm32-wasi`; `check --target aarch64-linux` ok (no `qemu-aarch64` here to run it).

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
