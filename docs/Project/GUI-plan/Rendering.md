# Rendering

What std.draw and std.font (D313, [[MYLA-968]], [[MYLA-969]]) give the GUI, tried by painting a view with them, and what that changes in the plan. Written on 1 December 2026 at `ef259b4`, after the images, vision and fonts work was merged. Part of [[Project/GUI-plan]].

[TOC]

## A view, painted

![The counter view painted by the probe](rendering-probe.png)

A probe of 185 lines: the counter view of [[Project/GUI-plan/Syntax-without-grammar-change]] as a tree of values, measured with `font.measure`, placed into boxes by a two-pass stack layout, painted onto a 960×640 `draw.Canvas` (a 480×320 window at scale 2) with rounded rectangles, a stroked field and TrueType text through a `font.GlyphCache`, hit-tested over the same boxes, and written with `png.encode`. The font is the suites' `tests/burn/data/images/fonts/MylaTestSans.ttf`. It checked at the first try; nothing in std.draw or std.font had to change.

```myla fragment
struct Painter { c: Canvas, cache: GlyphCache, f: Font, scale: float32 }

impl Painter {
    fun label(var self, s: str, px: float32, x: float32, y: float32, col: Color) {
        let k = self.scale
        let l = font.layout(self.f, s, px * k)
        self.c.fill_masks(self.cache.masks(l, x * k, y * k), Paint.Solid(col))
    }

    fun paint(var self, b: Box) {
        let p = b.view.pad
        match b.view.kind {
            Text(s, px) => { self.label(s, px, b.x + p, b.y + p, image.rgb(20u8, 20u8, 24u8)) }
            Button(s) => {
                self.c.fill(draw.rounded_rect(b.x + p, b.y + p, b.w - 2.0f32 * p, b.h - 2.0f32 * p, 7.0f32), Paint.Solid(image.rgb(10u8, 132u8, 255u8)))
                self.label(s, 15.0f32, b.x + p + 14.0f32, b.y + p + 7.0f32, image.rgb(255u8, 255u8, 255u8))
            }
            …
        }
    }
}
```

## What was measured

On a 4-CPU Xeon at 2.1 GHz, `myla build` without `--checked`, the best of two runs:

| Work | Native | Interpreted (`myla run`) |
| --- | --- | --- |
| Build the view and lay it out (6 texts measured) | 41 µs | 25 ms |
| The first frame's paint, no glyph cached (52 masks made) | 1.6 ms | 2.9 s |
| A whole frame, glyphs cached: clear, rebuild, lay out, paint 960×640 | 3.2 ms | 9.3 s |
| Only the title changed: clip to its rectangle, clear, paint it | 0.15 ms | 0.35 s |
| A 1920×1080 page of 5,680 glyphs: clear, lay out, paint | 16 to 17 ms, of which layout 0.7 to 0.9 ms | not run |
| `png.encode` of the 960×640 frame | 40 ms | 114 s |
| The PNG's bytes | the same file from both runners | |

The plain loops of [[Project/GUI-plan#what-was-measured-and-tried]], run again on this machine and compiler: a 1080p fill 2 ms, a blend 7 ms (4 and 10 to 15 ms on 18 November; the machine isn't known to be the same one).

What the numbers say:

- **Natively the software renderer is fast enough.** A typical window repaints whole in 3 ms and a changed label in 0.15 ms, so 60 frames a second leave most of the 16.7 ms unused. The one case at the limit is a screen full of text repainted whole (about 3 µs a glyph); scrolling should move the pixels already drawn and paint only the lines that come in.
- **Interpreted, pixels are out of reach: about 2,900 times slower.** A frame takes 9 seconds. The view's build and layout, 25 ms interpreted, are fine. This is the measurement behind "the display list is where `myla run` hands over", and it is now the plan's largest open question ([[#under-the-interpreter]]).
- **The same picture from both runners**, to the byte. Golden pictures work as planned ([[Project/GUI-plan/Testing-and-automation]]), but they have to run natively (`myla test --native`): encoding one PNG takes two minutes interpreted.
- **aarch64 runs Myla code about 5 times slower** than x86-64 on comparable machines ([[MYLA-929]]), so the frame above is 16 ms on a Raspberry Pi class machine until that is found. `float32` arithmetic goes through `float64` on every operation ([[MYLA-950]]), and std.draw's coordinates are `float32`.

## After round 8

Measured again on 2026-12-02, on the round's merged tree (lanes D, F, W, U, T, C, M and the language lanes; the speed lane not yet merged), the same probe and machine, best of two runs:

| Work | 1 December | After round 8 |
| --- | --- | --- |
| A whole frame, glyphs cached, 960×640 | 3.2 ms | 0.9 to 1.1 ms |
| Only the title changed | 0.15 ms | 0.12 to 0.13 ms |
| A 1920×1080 page of 5,680 glyphs | 16 to 17 ms | 5.3 ms |
| The probe's picture | | the same bytes |

On 2026-12-04 (round 10, lane D, `benchmarks/draw_ops.my`): a plain fill, 2 ns a pixel above, is now block copies, `clear` 0.17 ns a pixel and an opaque `fill_rect` 0.47 ns at 1598 × 1198 (2.1 and 7.4 ns before); moving a 1600 × 1200 canvas by 80 rows 0.32 ms (8.4 ms); the gallery card's shadow at scale 2 3.8 ms the first time and 1.1 ms from lib/ui's kept mask (about 63 ms before), the same bytes ([[MYLA-1225]], [[MYLA-1218]]).

The gain is std.draw's ([[MYLA-982]]): a solid paint through no path clip blends row by row on the pixel list, with one clip test a mask, and a whole-canvas `clear` keeps its buffer. Every finding of the table below has been built since ([[MYLA-976]] to [[MYLA-982]]), std.window exists with a headless backend and X11 ([[MYLA-985]], [[MYLA-986]]), and std.unicode ([[MYLA-983]]); carets at grapheme clusters are [[MYLA-1050]].

## What fits as it is

| The GUI needs | std has |
| --- | --- |
| Filled and stroked shapes with anti-aliasing | `Canvas.fill`, `stroke`, `rounded_rect`, `circle`, paths with curves and arcs; exact-area coverage |
| Colours, gradients, image fills | `Paint.Solid`, `Linear`, `Radial`, `Pattern` |
| Transforms | `Canvas.translate`, `scale`, `rotate`, `concat`; `save` and `restore` |
| Damage | `Canvas.clip_to(rect)` and `clear`: painting is confined to the rectangle (the 0.15 ms above) |
| Text | `font.parse`, `measure`, `layout` with wrapping and alignment, `GlyphCache`, `Canvas.fill_masks` |
| Text without a font file | `Canvas.text_bitmap` and std.draw's built-in bitmap font: enough for the first headless tests |
| Images in views | `Canvas.draw_image`, `draw_image_scaled`; std.imageio reads PNG, JPEG, GIF, TIFF, BMP, PNM and QOI |
| Pictures for tests | `png.encode`, `png.decode` |
| Shadows and blurs | std.imgproc's Gaussian blur over a coverage mask |
| The browser's canvas | `Canvas.image` is RGBA with straight alpha, which is exactly `ImageData`: `putImageData` takes it without a conversion |

## What the probe found missing or awkward

In the order the framework would meet it; each has a task since 2026-12-01 (1 and 8: [[MYLA-979]]; 2: [[MYLA-976]]; 3: [[MYLA-977]], [[MYLA-983]]; 4: [[MYLA-978]]; 5: [[MYLA-980]]; 6: [[MYLA-981]]; 7 and 10: [[MYLA-982]]). None is a design problem; each is a function or a field to add to std.draw or std.font, or a decision about the framework's own code.

| # | Finding | Effect | Answer |
| --- | --- | --- | --- |
| 1 | **Glyph masks ignore the canvas's transform.** Masks, images and pixel art are placed in pixels (documented). The probe's first picture had shapes at scale 2 and text at scale 1 | Display scale has to be applied by the framework: lay text out at `px × scale` and place it at device positions. Rotated or animated-scale text needs the glyphs' outlines as paths (`f.outline`), without the cache | The framework's text painter does the scaling (five lines in the probe). A `Canvas.fill_text` that follows a pure scale-and-translate transform would move it into std.draw |
| 2 | **A laid-out glyph doesn't say which character it came from**, and spaces aren't in the layout | No text cursor, no selection, no click-to-position: a text field can't be built on `TextLayout` | `Placed` gets the byte offset of its character; the layout gets its lines (start, end, baseline) and a caret position for every offset. A task for std.font |
| 3 | **Lines break at spaces, tabs and `\n` only**; no truncation with an ellipsis; no `std.unicode` | Labels that must fit a width, text in languages without spaces, cursors over combining characters | Truncation in std.font; grapheme clusters and line-break classes with `std.unicode` (#10 of [[Project/Standard-library-roadmap]]) |
| 4 | **One font, no fallback.** A character the font lacks is `.notdef`; bold and italic are other files; there is no search for the system's fonts | Mixed scripts, emoji, a user's font choice | A font set that tries each face in turn; the system's font directories per platform; a bundled default (needs embedding, [[Project/GUI-plan/Gaps#l6-smaller-ones]]) |
| 5 | **The clip is a rectangle.** | Scroll views and damage are served; an image with rounded corners or a circular avatar isn't | Clip to a path: a coverage mask multiplied into every fill |
| 6 | **No layers.** A group can't be drawn translucent as a whole, and a shadow under a group needs the group's shape | Fading a view in or out, sheets, drag images | Draw the group to a canvas of its own and composite it with `draw_image(…, opacity)`; cheap to write, costs a buffer |
| 7 | **The pixel format is RGBA bytes, straight alpha.** X11 and Windows show BGRX or BGRA words | A conversion pass over each damaged rectangle before it is shown (about the cost of a blend: 7 ms for all of 1080p, microseconds for a label) | In the window layer's `present`; or a canvas over BGRA later. The browser needs none |
| 8 | **`GlyphCache` grows without bound** (one mask per glyph, size and quarter pixel) | A long-running program that zooms text | A size limit with eviction, in the framework's wrapper or in std.font |
| 9 | **Glyphs are unhinted** | Fine at scale 2 (the picture above); small text on a scale-1 screen is softer than a system's hinted text | Accept; the quarter-pixel positions already help. Vertical-only hinting or a stem-darkening step are later options |
| 10 | **A page of text costs about 3 µs a glyph** | 17 ms for a full 1080p page repainted whole | Scroll by moving pixels; a row-wise mask blend; [[MYLA-947]], [[MYLA-949]], [[MYLA-950]] |

## Under the interpreter

The first version of this plan assumed the renderer would be compiled into the `myla` binary and reached from interpreted code through a primitive. D313 built std.draw and std.font as pure Myla with no primitive, the same code on every runner, which is what makes the pictures identical and the modules testable. So today `myla run` interprets them, and a frame takes seconds. Four ways to get a usable `myla run` for GUI programs:

| Way | What it is | For | Against |
| --- | --- | --- | --- |
| A. `myla run` builds and runs | For a program that opens a window, `myla run` compiles it natively to a temporary file and starts that | No new mechanism; a build of a small program takes well under a second | It isn't the interpreter: the REPL, the playground in a page and `#test` cases still interpret. Says "interpreted or compiled" is per program, not per run |
| B. Compiled std modules under the interpreter | The `myla` binary carries std.draw and std.font compiled; a call from interpreted code into them converts the arguments and the result between the interpreter's values and native layout | General: every heavy std module gains (std.png, std.jpeg, std.compress, std.regex). The pictures stay identical, since it is the same code | The conversion at the boundary is new and has to be right for every type (lists, structs, enums, closures); a canvas crossing on every call copies its pixels unless it stays on the native side as a handle |
| C. A display-list primitive | Interpreted code builds a list of drawing commands, plain data; one primitive hands it to a compiled executor that owns the canvas | The boundary is one type, designed for it; the pixels never cross; it is the seam the architecture wants anyway (GPU, browser canvas) | std.draw's `Canvas` API isn't what interpreted programs call; a program drawing by hand (`canvas((c, size) => …)`) records commands instead of drawing |
| D. A faster interpreter | [[MYLA-317]] | Helps everything | No interpreter of this kind gets from 2,900 times to 10 times |

Recommended: **C for the framework, A as what `myla run` does until C exists.** C is the display list of [[Project/GUI-plan/Architecture]], now with a measured reason; it needs one primitive whose argument is a list of commands and whose executor is std.draw compiled into the tools, which is the first time a pure-Myla std module would also be reached natively from the interpreter. B is the general form of C and worth its own decision, because the image modules would gain as much (the PNG above encodes in 40 ms natively and in 114 s interpreted).

## What this changes in the plan

- **Phase 3 is mostly done before phase 2 starts.** "Pixels without a window" was the renderer, fonts, text and PNG output. What is left of it is the display list, the framework's text painter (scale, cursor positions once std.font has them) and the golden-picture test helpers.
- **So the core can draw from its first day.** The headless target is a `Canvas` and a PNG, beside the tree dump. The terminal target is no longer the only way to see something early; it stays worth having for what it tests under the interpreter in milliseconds (state, identity, focus, layout in cells), but it isn't on the critical path.
- **A new decision**: how `myla run` runs a GUI program (the table above), decision 8 of [[Project/GUI-plan]]. Taken on 2026-12-02: `myla run` builds and runs every program (A), `myla interp` interprets ([[MYLA-1180]]).
- **Two tasks for std.font before text input** (findings 2 and 3), and a small list for std.draw (5, 6). They are std work with no dependency on the GUI's design, so they can start at once.
- **The window layer's `present`** takes RGBA bytes and converts per platform (finding 7); the sketch on [[Project/GUI-plan/Architecture]] had `[uint32]`.
- **Decision 2 ("who draws") is settled in practice.** Myla's own renderer exists, is deterministic across runners and is fast enough natively.
