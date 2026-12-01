---
id: MYLA-981
title: "std.draw: layers, a group drawn with one opacity"
type: feature
status: todo
priority: medium
labels: [stdlib, graphics, gui]
---
Finding 6 of [[Project/GUI-plan/Rendering]]: a group of shapes can't be made translucent as a whole (each shape's alpha shows the ones under it), which fading a view, a sheet's backdrop and a drag image need.

- **Owns:** `lib/std/draw.my`, `docs/Language/Standard-library/Draw.md`
- **Package:** D of round 8, after [[MYLA-980]]
- Work by the lane rules of [[Project/Follow-up-plan#round-8-2026-12-01]]: touch only the files this task owns; don't commit seeds or `selfhost/embedded_std.my`.

- [ ] `c.begin_layer(opacity = 1.0, bounds: Option<Rect> = None)` and `c.end_layer()`: what is drawn between them goes to a transparent buffer of the clip's (or `bounds`') size and is composited onto the canvas at `end_layer`, with the opacity; layers nest; the transform and clip carry over
- [ ] `c.shadow(path, blur, dx, dy, color)`: a path's coverage blurred (std.imgproc's Gaussian on the mask, or a box approximation of its own if importing std.imgproc costs too much check time) and filled, for the shadows under cards and windows
- [ ] The pictures compared with Pillow's or the exact values in the burn suite, as the module's others are
- [ ] `Draw.md`, with the cost of a layer (a buffer and a pass)
