---
id: MYLA-982
title: "std.draw: what a window needs: moving pixels, BGRA words, a faster mask blend"
type: improvement
status: done
priority: medium
labels: [stdlib, graphics, gui, performance]
---
Findings 7 and 10 of [[Project/GUI-plan/Rendering]]. A 1080p page of 5,680 glyphs takes 16 to 17 ms to repaint whole (about 3 µs a glyph); X11 and Windows show BGRX and BGRA words where the canvas holds RGBA bytes.

- **Owns:** `lib/std/draw.my`, `lib/std/image.my` (one function), their pages
- **Package:** D of round 8, after [[MYLA-981]]
- Work by the lane rules of [[Project/Follow-up-plan#round-8-2026-12-01]]: touch only the files this task owns; don't commit seeds or `selfhost/embedded_std.my`.

- [x] `c.scroll(r: Rect, dx: int, dy: int)`: the pixels of a rectangle moved within it, the uncovered strip left for the caller to repaint; overlapping moves right in either direction. Narrowed to the clip's rectangle, copied as they are (no blending, no clip path), canvas coordinates inside a layer too. `scrolling` checks ten moves (each direction, diagonals, past the width, none) pixel by pixel against the expected source, and the clip's narrowing. A whole 1920×1080 canvas moved by 40 rows: 6 to 8 ms natively
- [x] `image.to_bgra(img, r: Rect, opaque: bool = false) -> [uint8]`: a rectangle of an image (any layout; clipped to it) as BGRA bytes, premultiplied as `premultiplied` rounds, or with `opaque` the colour as it is and alpha 255 (BGRX), for [[MYLA-985]]'s backends. Seven `#test` cases (failing against a stub first: 1/7, then 7/7 on both runners and wasm32). Checked against Pillow on a random 64×64 RGBA image, whole and a 20×30 part: `convert("RGBa").tobytes("raw", "BGRa")` equal to the byte. A whole 1920×1080 image in 6 to 8 ms (copied at once and converted in place; a part goes a pixel at a time, as `list.filled` and slices are element-wise for now, [[MYLA-949]], [[MYLA-951]])
- [x] `fill_masks` measured (the probe's page, `benchmarks/`), then made faster where the time is. `benchmarks/text_page_std.my` paints a 1920×1080 page of 6,437 glyphs at 20 px (46 lines, `font.layout` with a `max_width`, `cache.masks`, `c.fill_masks`, the suites' MylaTestSans). Natively on a 4-core 2.1 GHz Xeon, the best of 30 frames, the old and new programs run in turn four times (2026-12-02, after the machine's restart, six lanes running):

  | Phase | Before | After |
  | --- | --- | --- |
  | Whole frame: clear, layout, masks, fill | 21.5 ms, 3.33 µs a glyph | 6.9 ms, **1.07 µs a glyph** |
  | `clear` | 9.7 ms | 0 (the cleared image taken back) |
  | `fill_masks` | 10.1 ms, 1.56 µs a glyph | 5.5 ms, 0.85 µs a glyph (0.7 ms of it the copy of the cleared image; 4.8 ms, 0.75 µs a glyph, without the clear's change) |
  | layout, masks (std.font) | 1.0, 0.5 ms | the same |

  The target (under 1.5 µs a glyph for the page) is met. Where the time was (callgrind): a write through `self.image.data` and a method call a pixel cost several times the blend, with the backend's stack code. So `fill_mask` with a solid paint and no clip path goes to `mask_solid`: one clip test a mask, no shader (the old path inverted the transform's matrix for every glyph), the canvas's list taken out of it, a row at a time, `blend` written out with the opaque cases first. `clear` writes its rows the same way, and a clear of the whole image keeps the image it made (a second buffer) so the next whole clear to that colour takes it back and the list is copied once as a block (0.7 ms) at the next write. `fill`'s solid case and `end_layer`'s compositing use the taken-out list too. Nothing in `font.my` needs to change for this: its `fill_masks` calls `fill_mask` per mask, and the per-mask cost there is small beside the pixels
- [x] The pictures unchanged to the byte (the burn suite's Pillow comparisons): the benchmark's page from the old and the new program is the same PNG (`cmp`); `fill_mask_is_blend` compares the fast path with `blend` pixel by pixel over opaque, translucent and transparent pixels, masks partly outside the canvas and the clip, colours of every alpha; `clearing_again` checks the cleared image taken back. `build/myla test lib/std/draw.my --stdlib lib`: 95/95, `--native` 95/95, `--target wasm32-wasi` 95/95; `lib/std/image.my` 128/128 on all three; `check --target aarch64-linux` ok for both (no `qemu-aarch64` here to run them). `tests.burn.test_draw` 9 OK, `tests.burn.test_font` 14 OK, `tests.burn.test_images` 74 of 75 OK: the failure is `test_pillow_decodes_to_the_expected_pixels [bmp/rle4.bmp]`, Pillow 12.3 on this machine reading the corpus file differently, which runs no Myla code. `scripts/bootstrap.sh`: byte-identical fixpoint

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
