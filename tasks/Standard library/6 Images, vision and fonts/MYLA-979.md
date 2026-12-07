---
id: MYLA-979
title: "std.font: text that follows a canvas's scale, and a bounded glyph cache"
type: improvement
status: done
priority: medium
labels: [stdlib, fonts, gui]
---
Findings 1 and 8 of [[Project/GUI-plan/Rendering]]. Glyph masks are placed in pixels and ignore the canvas's transform: the probe's first picture had shapes at scale 2 and text at scale 1. A `GlyphCache` keeps every mask it ever made.

- **Owns:** `lib/std/font.my`, `docs/Language/Standard-library/Font.md`
- **Package:** F of round 8, after [[MYLA-978]]
- Work by the lane rules of [[Project/Follow-up-plan#round-8-2026-12-01]]: touch only the files this task owns; don't commit seeds or `selfhost/embedded_std.my`.

- [x] `Canvas.fill_text` and a `fill_layout(cache, l, x, y, paint)` follow the canvas's transform when it is a translation and a uniform scale: the text is laid out at `px × scale` and placed at the transformed position, through the cache. The test first: the probe's view at scale 1 and 2 gives text twice as large and at twice the offset. Done as `cache.masks_on(c, l, x, y) -> [Mask]` plus `c.fill_masks(…)`, and `c.fill_text` now follows the transform (identical results at the identity: `drawn_text` and the FreeType suite unchanged). **Not as `c.fill_layout(cache, …)`**: a Myla call changes only its `var self`, and parameters are immutable copies, so a canvas method would draw with a copy of the cache and lose every mask it made; `masks_on` changes the cache, `fill_masks` the canvas (written in `Font.md`). The test function `scaled_text`, written first (failed: `type 'GlyphCache' has no method 'masks_on'`): at scale 2 the masks are `render_glyph` at 20 px at pens (6, 20) for (3, 2) + (0, 8); a translation before the scale moves them; `fill_text` at scale 2 draws what those masks draw. Checked by eye: a rounded "Button" at scale 1 and 2, text and shape scaled together, and rotated text
- [x] Under any other transform (rotation, skew, unequal scale) the glyphs' outlines are filled as paths, uncached; documented with its cost: outline × (transform · pen · font scale) filled within the canvas's clip; measured 247 µs for 21 glyphs at 16 px rotated (about 12 µs a glyph) against 2 µs cached at scale 2 (0.1 µs a glyph), natively, 2026-12-02. Tested: an unequal scale gives the `.notdef` rectangle 8 × 7 px full, a quarter turn 7 × 4 (28 full pixels), the cache's count unchanged
- [x] `glyph_cache(f).with_limit(bytes)`: past it the least recently used masks go; `cache.bytes()`; the default stays unbounded. Eviction goes down to three quarters of the limit, so the use map is sorted once per many new masks, not for each; the newest mask stays even when it alone is larger. `GlyphCache` gains `limit`, `size`, `tick`, `used`. Test function `bounded_caches` (three masks fill the limit, a reused one survives the fourth, the two oldest go)
- [x] `Font.md` (sections "Text under a canvas's transform" and "A bounded cache"), the skill's entry (both copies)

Runners: `build/myla test lib/std/font.my --stdlib lib` 100/100 interpreted, `--native`, `--target aarch64-linux`, `--target wasm32-wasi`; `tests.burn.test_font` OK unchanged.

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
