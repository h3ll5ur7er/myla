---
id: MYLA-979
title: "std.font: text that follows a canvas's scale, and a bounded glyph cache"
type: improvement
status: in-progress
priority: medium
labels: [stdlib, fonts, gui]
---
Findings 1 and 8 of [[Project/GUI-plan/Rendering]]. Glyph masks are placed in pixels and ignore the canvas's transform: the probe's first picture had shapes at scale 2 and text at scale 1. A `GlyphCache` keeps every mask it ever made.

- **Owns:** `lib/std/font.my`, `docs/Language/Standard-library/Font.md`
- **Package:** F of round 8, after [[MYLA-978]]
- Work by the lane rules of [[Project/Follow-up-plan#round-8-2026-12-01]]: touch only the files this task owns; don't commit seeds or `selfhost/embedded_std.my`.

- [ ] `Canvas.fill_text` and a `fill_layout(cache, l, x, y, paint)` follow the canvas's transform when it is a translation and a uniform scale: the text is laid out at `px × scale` and placed at the transformed position, through the cache. The test first: the probe's view at scale 1 and 2 gives text twice as large and at twice the offset
- [ ] Under any other transform (rotation, skew, unequal scale) the glyphs' outlines are filled as paths, uncached; documented with its cost
- [ ] `glyph_cache(f).with_limit(bytes)`: past it the least recently used masks go; `cache.bytes()`; the default stays unbounded
- [ ] `Font.md`
