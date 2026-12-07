# std.draw

2D vector drawing ([[MYLA-968]], D313): paths of lines and Bézier curves, a rasteriser that gives each pixel the exact share of it a path covers, strokes with joins, caps and dashes, and an RGBA canvas that fills, strokes and composites onto an `Image8` ([[Language/Standard-library/Image]]). It has a built-in bitmap font, so a program can write text with no font file; TrueType text goes through std.font, which hands this module its glyph outlines. The plan is [[Project/Standard-library-roadmap/Images-vision-and-fonts#std.draw: 2D vector drawing (MYLA-968)]].

```myla
import std.draw as draw
import std.image as image
from std.draw import Paint, FillRule, Join
from std.vector32 import vec2

fun main() {
    // the share of each pixel a triangle covers, exactly
    let tri = draw.polygon([vec2(0.0, 0.0), vec2(4.0, 0.0), vec2(0.0, 2.0)])
    let cov = draw.coverage(tri, 4, 2)
    for y in 0..2 {
        var row = StringBuilder()
        for x in 0..4 {
            row.append(f"{cov.data[y * 4 + x]:4}")
        }
        print(row.build())
    }

    // two squares overlapping: the even-odd rule leaves the overlap out
    var two = draw.rect(0.0, 0.0, 2.0, 2.0)
    two.append(draw.rect(1.0, 1.0, 2.0, 2.0))
    let eo = draw.coverage(two, 3, 3, FillRule.EvenOdd)
    print(f"{eo.data[4]} {eo.data[0]}")

    // a canvas: a rounded rectangle, a translucent curve, bitmap text
    var c = draw.blank(40, 20, image.rgb(255u8, 255u8, 255u8))
    c.fill(draw.rounded_rect(2.0, 2.0, 20.0, 12.0, 4.0), Paint.Solid(image.rgb(30u8, 120u8, 220u8)))
    var p = draw.path()
    p.move_to(4.0, 18.0)
    p.cubic_to(12.0, 6.0, 26.0, 26.0, 36.0, 10.0)
    c.stroke(p, draw.stroke_style(2.0).with_join(Join.Round), Paint.Solid(image.rgba(200u8, 30u8, 30u8, 128u8)))
    c.text_bitmap("ok", 26, 1, image.rgb(0u8, 0u8, 0u8))
    for (x, y) in [(10, 8), (11, 13), (30, 14), (28, 4)] {
        let k = c.image.data[(y * c.width() + x) * 4:(y * c.width() + x) * 4 + 4]
        print(f"({x}, {y}): {k[0]} {k[1]} {k[2]} {k[3]}")
    }
}
// output:
//  255 255 191  64
//  191  64   0   0
// 0 255
// (10, 8): 30 120 220 255
// (11, 13): 115 75 125 255
// (30, 14): 232 162 162 255
// (28, 4): 0 0 0 255
```

Coordinates are `float32` pixels, x to the right and y down. The pixel `(x, y)` is the square from `(x, y)` to `(x + 1, y + 1)`, so a rectangle at whole numbers covers whole pixels, and a line at `x = 3.5` crosses the middle of a column. Angles are radians, and a positive angle turns from the x axis towards the y axis, which is clockwise on the screen. Points are std.vector32's `Vec2` and transforms std.matrix32's `Mat3` ([[Language/Standard-library/Vector]], [[Language/Standard-library/Matrix]]).

[TOC]

## Paths

A `Path` is a list of subpaths, each begun by a move and made of lines and quadratic and cubic Bézier curves: its field `segs` holds them as `Seg.Move(p)`, `Line(p)`, `Quad(c, p)`, `Cubic(c1, c2, p)` and `Close`. Its commands are `var self` methods; the shapes are functions that return a closed path.

| Method or function | What it does |
| --- | --- |
| `path() -> Path` | An empty path |
| `p.move_to(x, y)` | Begins a subpath at `(x, y)` |
| `p.line_to(x, y)` | A line from the current point; without one it begins a subpath there, as a canvas's `lineTo` does |
| `p.quad_to(cx, cy, x, y)` | A quadratic curve with the control point `(cx, cy)` |
| `p.cubic_to(c1x, c1y, c2x, c2y, x, y)` | A cubic curve with two control points |
| `p.arc(cx, cy, r, start, end)` | An arc of the circle around `(cx, cy)` from the angle `start` to `end` (`end < start` turns the other way), as cubic curves of at most a quarter turn; a line joins the current point to its start |
| `p.close()` | Closes the subpath with a line back to its first point, which becomes the current point: a line after it starts a new subpath there |
| `p.append(other)` | Adds the subpaths of `other` |
| `p.is_empty() -> bool` | Whether the path has no commands |
| `p.transformed(m: Mat3) -> Path` | Every point through the affine `m` (`translation2d`, `rotation2d`, `scaling2d` and their products) |
| `p.bounds() -> Option<(Vec2, Vec2)>` | The box around every point, control points included, as `(min, max)`; `None` for a path without points |
| `p.flatten(tolerance = 0.25) -> [[Vec2]]` | Each subpath as a polyline within `tolerance` of the curves; a closed one ends at its first point again |
| `p.stroked(style, tolerance = 0.25) -> Path` | The outline of the path's stroke, a path to fill by the non-zero rule ([[#Strokes]]) |
| `rect(x, y, w, h)`, `rounded_rect(x, y, w, h, r)` | Rectangles, clockwise on the screen; the corners' radius at most half the shorter side |
| `circle(cx, cy, r)`, `ellipse(cx, cy, rx, ry)` | Four cubic curves, within 0.03 % of the radius of the true curve |
| `polygon(points: [Vec2])`, `polyline(points)`, `line(x0, y0, x1, y1)` | A closed polygon, an open polyline, a line (the last two for stroking) |

Flattening cuts each curve into lines of equal parameter steps, as many as keep every chord within the tolerance of the curve: the second derivative bounds the error (|B''| h² / 8, Wang's formula), so a curve that bends little gets few lines. The tolerance is in the path's units; `Canvas` flattens after its transform, to a quarter of a pixel (`TOLERANCE`).

## Rasterising

```myla fragment
pub struct Mask { image: Image8, x: int, y: int }   // a Gray coverage image placed at (x, y)
pub enum FillRule { NonZero, EvenOdd }

pub fun rasterize(path: Path, rule: FillRule = FillRule.NonZero, tolerance: float32 = TOLERANCE) -> Mask
pub fun rasterize_clipped(path: Path, clip: Rect, rule: FillRule = FillRule.NonZero, tolerance: float32 = TOLERANCE) -> Mask
pub fun coverage(path: Path, width: int, height: int, rule: FillRule = FillRule.NonZero, tolerance: float32 = TOLERANCE) -> Image8
```

The rasteriser computes, for every pixel, the area of it inside the outline: for each edge, the trapezoid it cuts off each cell it crosses, accumulated with the sign of its direction, and summed along each row. That is the "cover" and "area" of FreeType's smooth renderer folded into one list, as font-rs keeps them. The sum is the integral of the winding number over the pixel: non-zero takes its magnitude, clamped to 1, and even-odd folds it so 1 is inside and 2 outside again. The result is scaled to 0..255 and rounded once. A pixel that one simple outline crosses gets exactly its covered area (the burn test checks every pixel of random polygons against areas clipped with Sutherland-Hodgman, to one level). Where an outline crosses itself inside a pixel, the pixel gets the magnitude of the integral, as FreeType's does, which can be more than the area actually covered.

- `rasterize` gives a tight mask over the pixels the path reaches, anywhere, including negative coordinates. std.font caches glyph masks this way and draws them with `c.fill_mask`. A path whose box is more than 2^28 pixels is a failure: use `rasterize_clipped`.
- `rasterize_clipped` gives a mask over the part within `clip`, and `coverage` gives a whole `width` by `height` Gray image at the origin. Either is a failure past what it can hold: `rasterize_clipped` a mask of more than 2^28 pixels (as `rasterize`), `coverage` an image `image.new` refuses (a negative size, more than 2147483647 samples), with `image.new`'s message. A clip may reach past the `int` range: its end is counted in `int64` ([[MYLA-1102]]).
- Edges above or below the clip are dropped. Edges left of it are moved onto its left border, where they still cover the pixels to their right, and so are edges right of it, so a clipped shape is exact up to the border. Points that are not finite are skipped.
- An empty result is a 0 by 0 mask at `(0, 0)`.

## Canvas

```myla fragment
pub struct Canvas { image: Image8, transform: Mat3, clip: Rect, stack: [CanvasState], scratch: [float64], clip_mask: Mask,
    masked: bool, ox: int, oy: int, layers: [Layer], cleared: [uint8], cleared_color: Color }
pub fun canvas(img: Image8) -> Canvas            // any layout, converted to RGBA
pub fun blank(width: int, height: int, background: Color) -> Canvas
```

`image` is always RGBA with straight (not premultiplied) alpha, as `Color` is. `transform` takes user space to pixels: paths, strokes and paints go through it. Pixel art, images and masks are placed in pixels without it. `clip` is the rectangle of pixels drawing may change. When `masked`, a clip path's coverage, `clip_mask`, lies over a rectangle that holds `clip` and multiplies whatever is drawn ([[#Clipping to a path]]). `scratch` is the rasteriser's, kept between fills so a fill doesn't build a list. Inside a layer, `image` is the layer's buffer, its top left pixel the canvas's `(ox, oy)` (both 0 otherwise), and `layers` holds the images under it ([[#Layers and shadows]]); every coordinate stays the canvas's. `cleared` keeps the last image `clear` made whole, of `cleared_color` ([[#What a window needs]]).

| Method | What it does |
| --- | --- |
| `c.width()`, `c.height()` | The canvas's size (inside a layer too) |
| `c.clip_bounds() -> Rect` | The clip within the image |
| `c.save()`, `c.restore()` | Push and pop the transform and the clip (a clip path's too); `restore` without a `save` does nothing, and inside a layer it doesn't pop past the layer's start |
| `c.translate(dx, dy)`, `c.scale(sx, sy)`, `c.rotate(angle)`, `c.concat(m)`, `c.set_transform(m)` | Change user space: each applies before the current transform, as a canvas's do |
| `c.clip_to(r: Rect)` | Narrows the clip to its overlap with `r` (pixels) |
| `c.clip_path(path, rule = FillRule.NonZero)` | Narrows the clip to the path's coverage (user space), anti-aliased ([[#Clipping to a path]]) |
| `c.clear(color)` | Sets every pixel of the clip to `color`, alpha included; where a clip path covers a pixel in part, the two are mixed by that share |
| `c.fill(path, paint, rule = FillRule.NonZero)` | Fills a path |
| `c.fill_rect(x, y, w, h, paint)` | Fills a rectangle of user space |
| `c.stroke(path, style, paint)` | Strokes a path ([[#Strokes]]) |
| `c.fill_mask(m: Mask, paint)` | Composites `paint` through a coverage mask at `(m.x, m.y)`: how text arrives |
| `c.scroll(r: Rect, dx: int, dy: int)` | Moves the pixels of `r` (within the clip's rectangle) by `(dx, dy)` inside it; the strip it uncovers keeps its pixels for the caller to repaint ([[#What a window needs]]) |
| `c.draw_image(src, x, y, opacity = 1.0)` | Draws an image of any layout with its top left pixel at `(x, y)` |
| `c.draw_image_scaled(src, dst: Rect, filter = Filter.Bilinear)` | Draws an image scaled into `dst`, each pixel sampling `src` at its centre: `Filter.Nearest`, or `Filter.Bilinear` between the four nearest pixels (premultiplied, the edges repeated) |
| `c.begin_layer(opacity = 1.0, bounds: Option<Rect> = None)`, `c.end_layer()` | Draw a group into a buffer of its own and composite it with one opacity ([[#Layers and shadows]]) |
| `c.shadow(path, blur, dx, dy, color)` | The path's coverage moved by `(dx, dy)` pixels, blurred by a Gaussian of `blur` pixels and filled with `color` |
| `c.shadow_mask(path, blur, dx, dy) -> Mask` | That blurred coverage over the whole canvas, to keep: `c.fill_mask(m, Paint.Solid(color))` draws the shadow again, to the byte, through any clip |
| `c.shadow_within(path, blur, dx, dy, b: Rect) -> Mask` | The same over the pixels of `b` only (what `shadow` fills, `b` its clip) |

Compositing is source-over. The coverage scales the paint's alpha first, `a = (alpha × coverage + 127) / 255` (256 levels), and then the result is rounded once from the exact value. Over an opaque pixel each channel becomes `(s × a + d × (255 − a) + 127) / 255`. Over a translucent pixel the alpha is `a + d_a (1 − a)`, and each channel is the premultiplied sum divided by it, so a colour drawn on a transparent canvas keeps its channels. A module test checks this against the exact result, within half a level, for every kind of destination.

## Clipping to a path

```myla
import std.draw as draw
import std.image as image
from std.draw import Paint

fun main() {
    // a picture with rounded corners: everything drawn after `clip_path`
    // is multiplied by the path's coverage, until `restore`
    var c = draw.blank(12, 8, image.rgb(255u8, 255u8, 255u8))
    c.save()
    c.clip_path(draw.rounded_rect(0.0, 0.0, 12.0, 8.0, 4.0))
    c.fill_rect(0.0, 0.0, 12.0, 8.0, Paint.Solid(image.rgb(0u8, 0u8, 0u8)))
    c.restore()
    print(f"{c.image.color_at(0, 0).r} {c.image.color_at(1, 1).r} {c.image.color_at(6, 4).r}")
}
// output:
// 255 35 0
```

`c.clip_path(path, rule)` rasterises the path through the transform, within the current clip, into a coverage mask over the pixels it reaches (`clip_mask`), and the clip rectangle shrinks to those pixels. From then on every drawing call multiplies its coverage by the mask's, `(coverage × clip + 127) / 255`, before it composites: fills, strokes, masks and text, images, the pixel-art calls, and `clear` and `set_pixel`, which mix the colour with the pixel by the clip's share (premultiplied, alpha included) where it is partial. So an edge of the clip is anti-aliased with the exact area the path covers: filling the whole canvas through a clip gives each pixel the clip path's coverage, which the burn test compares with exact areas, and a clip over a clip multiplies them. `save` and `restore` keep the mask with the rectangle; a clip that misses the canvas leaves nothing to draw.

A clip whose coverage is all whole pixels, such as a rectangle at whole numbers, keeps no mask: the clip stays a rectangle, which costs nothing per pixel. A mask costs a byte a pixel of its rectangle and one multiplication a drawn pixel. Measured natively at 1920 × 1080 (2026-12-02, shared 4-core x86-64, the best of 10): `clip_path` to a 1000 × 800 rounded rectangle takes 6.7 ms (rasterising it and multiplying it into the old clip), and filling the whole canvas through it 10.3 ms, where the same fill through a rectangle clip of that size takes 5.3 ms.

## Layers and shadows

```myla
import std.draw as draw
import std.image as image
from std.draw import Paint

fun main() {
    let red = Paint.Solid(image.rgb(255u8, 0u8, 0u8))
    let blue = Paint.Solid(image.rgb(0u8, 0u8, 255u8))
    // two overlapping squares at half opacity, each on its own: the red
    // shows through the blue where they overlap
    var a = draw.blank(5, 2, image.rgb(255u8, 255u8, 255u8))
    a.fill_rect(0.0, 0.0, 3.0, 2.0, Paint.Solid(image.rgba(255u8, 0u8, 0u8, 128u8)))
    a.fill_rect(2.0, 0.0, 3.0, 2.0, Paint.Solid(image.rgba(0u8, 0u8, 255u8, 128u8)))
    // as a group at half opacity: the blue covers the red, and the group
    // is composited once
    var b = draw.blank(5, 2, image.rgb(255u8, 255u8, 255u8))
    b.begin_layer(0.5)
    b.fill_rect(0.0, 0.0, 3.0, 2.0, red)
    b.fill_rect(2.0, 0.0, 3.0, 2.0, blue)
    b.end_layer()
    let x = a.image.color_at(2, 0)
    let y = b.image.color_at(2, 0)
    print(f"alone {x.r} {x.g} {x.b}, grouped {y.r} {y.g} {y.b}")
    // a card's shadow, blurred, under the card
    var c = draw.blank(40, 30, image.rgb(255u8, 255u8, 255u8))
    c.shadow(draw.rounded_rect(8.0, 6.0, 24.0, 16.0, 3.0), 2.0, 0.0, 2.0, image.rgba(0u8, 0u8, 0u8, 120u8))
    c.fill(draw.rounded_rect(8.0, 6.0, 24.0, 16.0, 3.0), Paint.Solid(image.rgb(250u8, 250u8, 250u8)))
    print(f"under the card's edge {c.image.color_at(20, 23).r}, far off {c.image.color_at(1, 1).r}")
}
// output:
// alone 127 63 191, grouped 127 127 255
// under the card's edge 183, far off 255
```

`c.begin_layer(opacity, bounds)` saves the state and gives the canvas a transparent buffer over the clip's rectangle, narrowed to `bounds` (canvas pixels) when given; what is drawn until `c.end_layer()` goes there, through the same transform and clip, at the same coordinates. `end_layer` composites the buffer onto what is under it, source-over, its alpha times `opacity` as `draw_image` does (`(alpha × opacity × 255 + 127) / 255` first), without the clip path again (the layer's pixels were clipped when drawn), and restores the transform and the clip of `begin_layer`, undoing the saves made inside the layer. So a layer at opacity `o` gives what drawing its contents on a transparent canvas of their own and drawing that with `draw_image(…, o)` gives, to the byte (a module test), and the burn test checks the result against the exact source-over of the contents. Layers nest; `restore` inside a layer doesn't pop the layer's own state, and `end_layer` without a layer does nothing. Reading `c.image` inside a layer reads the layer's buffer.

`c.shadow(path, blur, dx, dy, color)` rasterises the path through the transform, moved by `(dx, dy)` pixels (offsets in pixels whatever the transform, as a canvas's `shadowOffsetX` is), only as far as the clip and the kernel reach. With `blur > 0` it blurs that coverage by a Gaussian of standard deviation `blur` pixels, the kernel `exp(−x² / 2 blur²)` sampled `ceil(3 blur)` pixels to each side and normalised, separably in `float64`, the outside counting as 0, rounded once; then it fills the result with `color` through the clip. Draw the shape after its shadow. A blur past 21845 pixels (a kernel of 65536 pixels a side) is a failure, and so is an area to rasterise (the clip grown by the kernel, within the path's box) of more than 2^28 pixels, as for `rasterize`; the blurred coverage is made only over the clip. The burn test compares it with the exact areas blurred by the same kernel in Python, within 1.5 levels.

Each blurred value is the sum of its window's inputs in order, so two windows that hold the same inputs give the same value to the bit, and the blur sums only where they don't (MYLA-1218): a row of the mask equal to the one above gives the same row across, a window whose inputs and the one before it are all one value (a run of `2 ceil(3 blur) + 2`) gives the value before it, and a column across equal to the one before it gives the same column down. A shape with straight edges is mostly such runs: only the values near its edges and corners are summed, and the result is the bytes summing every value gives (a module test holds it to the summing blur). `c.shadow_mask(path, blur, dx, dy)` gives the blurred coverage over the whole canvas, whatever the clip; filling it with `fill_mask` draws what `shadow` draws, to the byte, so a painter can keep it: lib/ui's keeps a view's shadow by its outline, blur, offset, scale and the canvas's size, up to 4 MB of masks, and a repaint fills the kept mask.

Costs, natively at 1920 × 1080 (2026-12-02, shared 4-core x86-64, the best of 10): a layer is a buffer of 4 bytes a pixel of its rectangle, made transparent, and one compositing pass over it. An empty layer over the whole canvas takes 11.6 ms, nearly all of it making the 8 MB buffer (`list.filled`, [[MYLA-949]]); the same layer with the whole canvas filled in it 37 to 40 ms; a 300 × 200 layer with a rounded rectangle in it 1.8 ms. A shadow of a 300 × 200 rounded rectangle blurred by 8 pixels takes 11 ms (two passes of 49 taps), without a blur 0.8 ms.

On 2026-12-04 (`benchmarks/draw_ops.my`, the same kind of machine, noisy), the shadow of lib/ui's gallery card (280 × 220 points, corners of 10, a blur of `radius × scale` pixels): radius 4 at scale 2 63 ms before the blur summed only where windows differ, 3.8 ms after (2.7 ms the mask, 1.1 ms its fill); radius 2 at scale 1 9.3 ms, 0.8 ms; radius 8 at scale 2 133 ms, 10.6 ms; radius 24 at scale 2 603 ms, 101 ms. Filling a kept mask is the 1.1 ms (0.42 ms once [[MYLA-1400]] compares rows as blocks).

## What a window needs

A window repaints what changed and hands its pixels to the system. `c.scroll(r, dx, dy)` moves the pixels of the rectangle `r` (canvas pixels, narrowed to the clip's rectangle) by `(dx, dy)` within it, so a scrolled view paints only the strip that comes in: what lands outside `r` is dropped, the strip it uncovers keeps its old pixels, and overlapping moves are copied in the right order whichever way they go. It copies pixels as they are, without blending or a clip path. Moving a whole 1920 × 1080 canvas by 40 rows took 6 to 8 ms natively (2026-12-02); since rows move with `copy_within` (whole rows as one block, MYLA-1225), a 1600 × 1200 canvas moves by 80 rows or columns in 0.3 to 0.36 ms, where the byte loop took 8.4 to 10.3 ms (2026-12-04). std.image's `to_bgra(img, r, opaque)` gives a rectangle of the canvas's RGBA as the BGRA (premultiplied) or BGRX bytes X11 and Windows show ([[Language/Standard-library/Image#Geometry and alpha]]); the browser's `putImageData` takes `c.image.data` as it is.

Text is many small masks, so `fill_mask` with a solid paint and no clip path takes a path of its own: one clip test a mask, then a row at a time over the canvas's list taken out of it, the blend written out (the result is `blend`'s to the byte; a module test compares them over opaque, translucent and transparent pixels), and `clear` fills its rows the same way. Since MYLA-1225 `clear` writes a row's first pixel, copies it over the row in doubling runs and the row over the others, block copies natively (`copy_within`): 0.17 ns a pixel at 1598 × 1198, where writing every pixel took 2.1 to 2.5 ns. A solid fill without a clip path fills the runs of 8 cells no edge touched (the rasteriser marks the others) as spans, an opaque span copied from the row above or doubled: `fill_rect` of 1598 × 1198 opaque 0.47 ns a pixel (7.4 before), a 400 × 300 rounded rectangle 0.08 ms (1.34); a translucent span is still blended a pixel at a time ([[MYLA-1402]]). A `clear` of the whole image also keeps the image it made (`cleared`, which costs a second buffer the canvas's size), and the next `clear` of the whole image to the same colour takes it back: the list is then copied once, at the next write, as one block (0.7 ms for 1920 × 1080) instead of written a pixel at a time.

`benchmarks/text_page_std.my` lays out and paints a 1920 × 1080 page of text with std.font (`font.layout` wrapped at the page's width, `cache.masks`, `c.fill_masks`), 6,437 glyphs at 20 px in 46 lines with the suites' test font. Natively, 2026-12-02 on a 4-core 2.1 GHz Xeon shared with other work, the best of 30 frames, the programs before and after the change run in turn four times: the whole frame (clear, layout, masks from a warm cache, fill) went from 21.5 to 6.9 ms, 3.3 to 1.07 µs a glyph; `clear` from 9.7 ms to nothing, and `fill_masks` from 10.1 to 5.5 ms, 1.56 to 0.85 µs a glyph, the 0.7 ms copy of the cleared image included (4.8 ms, 0.75 µs a glyph, without it). Layout and masks, std.font's, take the other 1.5 ms.

## Paints

```myla fragment
pub enum Paint { Solid(Color), Linear(Gradient), Radial(Gradient), Pattern(Image8) }
pub struct Gradient { start: Vec2, end: Vec2, radius: float32, stops: [Stop] }
pub struct Stop { offset: float32, color: Color }
pub fun linear_gradient(x0: float32, y0: float32, x1: float32, y1: float32, stops: [Stop]) -> Paint
pub fun radial_gradient(cx: float32, cy: float32, r: float32, stops: [Stop]) -> Paint
pub fun stop(offset: float32, color: Color) -> Stop
```

Gradients and patterns live in user space: each pixel's centre goes back through the inverse transform. A linear gradient runs from `start` (offset 0) to `end` (offset 1), and a radial one from its centre out to `radius`. Before the first stop and after the last, the end colours continue (the "pad" spread). Colours are interpolated premultiplied, so a fade to transparent doesn't darken, into a table of 256 entries. A pattern repeats its image in both directions from user space's origin, sampled at the nearest pixel.

## Strokes

```myla fragment
pub enum Join { Miter, Round, Bevel }
pub enum Cap { Butt, Round, Square }
pub struct Stroke { width: float32, join: Join, cap: Cap, miter_limit: float32, dash: [float32], dash_offset: float32 }
pub fun stroke_style(width: float32) -> Stroke   // miter joins (limit 4), butt caps, no dashes: SVG's defaults
// s.with_join(j), s.with_cap(c), s.with_dash(dash, offset = 0.0) give a changed copy
```

A stroke is turned into an outline and filled by the non-zero rule. Each subpath is flattened and, with a dash pattern, cut into dashes. Then it is widened by half the width on each side. On the outer side of a turn go the join's points: the miter's tip, which becomes a bevel past `miter_limit` times the width as SVG says, an arc for a round join, or nothing for a bevel. On the inner side the two offset edges meet at their crossing, so the outline doesn't overlap itself there. Where the segments are too short for that, the outline goes through the vertex itself, as Skia's stroker does, and the non-zero rule fills the small loop this makes. An open subpath gets caps. A closed one gets an outer and an inner outline in opposite directions. A zero-length subpath with round or square caps is a dot.

A dash pattern alternates the lengths drawn and left out. A list of odd length counts twice, and `dash_offset` starts that far into the pattern. A pattern that is empty, negative or adds up to nothing draws the path whole, and so does one that would make more than a million dashes. An offset that isn't finite, or is so far past the pattern's length that float32 can't place it within the pattern, starts at the pattern's beginning.

The canvas strokes in user space and flattens to a quarter pixel after the transform, along its largest scale when it stretches one way more than another, so a scale scales the width too.

## Pixel art and the bitmap font

| Method or function | What it does |
| --- | --- |
| `c.set_pixel(x, y, color)` | Sets one pixel, alpha included, if it is in the clip |
| `c.put_pixel(x, y, color)` | Blends `color` onto one pixel, if it is in the clip |
| `c.line_aliased(x0, y0, x1, y1, color)` | A line of whole pixels, both ends included (Bresenham's), `color` blended onto each. Only the part within the clip's bounds is walked: the walk's pixel after k steps along the longer axis is in closed form, so a line from x = −2³¹ to 2³¹ − 1 costs the pixels it crosses on the canvas, and lights the same pixels as the whole walk ([[MYLA-1061]]). `text_bitmap` likewise counts its cells in `int64` and cuts each to the clip |
| `c.text_bitmap(s, x, y, color, scale = 1)` | `s` in the built-in font, its first cell's top left corner at `(x, y)`, each font pixel `scale` by `scale`; `\n` starts a line below |
| `text_size(s, scale = 1) -> (int, int)` | The size `text_bitmap` gives `s`: the longest line by `GLYPH_WIDTH` (6), the lines by `GLYPH_HEIGHT` (10); a failure for a size past the `int` range |

The font was drawn for std.draw. It covers ASCII 32 to 126, and any other character is drawn as a box. Each glyph is 5 by 10 pixels in a 6 by 10 cell: capitals and digits on rows 1 to 7, lower case from row 3, descenders on rows 8 and 9. Its source is `tests/burn/data/draw/font.txt`, as pixel art, and `draw.my` keeps it as a string of 960 base-32 digits, a digit per row of a glyph. The burn test checks the two against each other and draws every glyph.

## Accuracy and speed

- **References** (`tests/burn/test_draw.py`). Random polygons, including convex, star-shaped, self-intersecting and clipped ones, by both rules, are compared with exact per-pixel areas computed in Python, within one level. Circles, ellipses, rounded rectangles, an even-odd ring and strokes of every join, cap and a dash pattern, at 0.01 px, are compared with numpy references sampled 32 × 32 a pixel, within 4 levels, 0.4 on average. Lines are compared with Pillow's `ImageDraw.line`, rectangles with `ImageDraw.rectangle`, and scaling with `Image.resize` (nearest: equal; bilinear upscaling: within one level).
- **Speed**, natively on 1024 × 1024 (measured on 2026-11-25 on a shared 4-core x86-64 machine, the working tree of [[MYLA-968]] over `0ad529e`): 10,000 random triangles within 64-pixel boxes, translucent, fill in about 0.11 s; 10,000 triangles with vertices anywhere on the canvas (about 90,000 pixels each) in about 8.5 s, about 100 million composited pixels a second; a polyline of 1000 random points, 3 pixels wide, strokes in 0.05 to 0.07 s depending on the join.
- At the default tolerance the chords of a curve lie inside it, by at most a quarter of a pixel. A thin, small circle loses a little area this way, as in other renderers that flatten. Pass a smaller tolerance to `rasterize` or `coverage` for more exact curves.

## Not yet

- Hairlines thinner than a pixel get their exact area, which makes them faint, with no minimum width.
- No conical (two-circle) gradients, no repeat or reflect spread, no transformed images (draw an image through `Paint.Pattern` for that), and no blend modes other than source-over.
