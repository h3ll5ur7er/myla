# std.draw

Draw into a picture: lines, curves, filled shapes, gradients, other pictures, simple text. Use it for charts, icons, or the content of a window.

```myla
import std.draw as draw
import std.image as image
from std.draw import Paint

fun main() {
    let white = image.rgb(255, 255, 255)
    let blue = Paint.Solid(image.rgb(30, 120, 220))
    var c = draw.blank(100, 60, white)
    c.fill(draw.circle(30.0, 30.0, 20.0), blue)
    c.fill_rect(60.0, 10.0, 30.0, 40.0, blue)
    c.text_bitmap("hello", 62, 25, white)
    print(c.image.color_at(30, 30))
    print(c.image.color_at(0, 0))
    // imageio.save("drawing.png", c.image) saves it
}
// output:
// #1e78dcff
// #ffffffff
```

You draw on a `Canvas`. Its picture is `c.image`, an RGBA picture of [[Language/Standard-library/Image]]. Edges are smooth.

**Coordinates** are `float32` pixels: `x` to the right, `y` **down**, `(0, 0)` at the top left. **Angles** are in radians and turn clockwise.

[TOC]

## A canvas

| Function or method | Does |
| --- | --- |
| `blank(width: int, height: int, background: Color) -> Canvas` | an empty one |
| `canvas(img: Image8) -> Canvas` | one to draw onto a picture you have |
| `width() -> int`, `height() -> int` | its size |
| `clear(color: Color)` | makes everything one colour |

## Fill and outline

| Method | Does |
| --- | --- |
| `fill(path: Path, paint: Paint, rule: FillRule = FillRule.NonZero)` | fills a shape |
| `fill_rect(x, y, w, h, paint: Paint)` | fills a rectangle; faster |
| `stroke(path: Path, style: Stroke, paint: Paint)` | draws its line |

Ready shapes:

| Function | Shape |
| --- | --- |
| `rect(x, y, w, h)`, `rounded_rect(x, y, w, h, r)` | a rectangle, with round corners of radius `r` |
| `circle(cx, cy, r)`, `ellipse(cx, cy, rx, ry)` | around the centre `(cx, cy)` |
| `polygon(points: [Vec2])` | straight lines, closed |
| `polyline(points: [Vec2])`, `line(x0, y0, x1, y1)` | open lines, for `stroke` |

### Lines

`stroke_style(width: float32) -> Stroke` is a solid line. Change it with:

| Method | Sets |
| --- | --- |
| `with_cap(cap: Cap)` | the ends: `Butt` (cut off), `Round`, `Square` |
| `with_join(join: Join)` | the corners: `Miter` (pointed), `Round`, `Bevel` (cut off) |
| `with_dash(dash: [float32], offset: float32 = 0.0)` | dashes: lengths of line and gap in turn |

```myla
import std.draw as draw
import std.image as image
from std.draw import Paint, Cap
from std.linalg.vector32 import vec2

fun main() {
    var c = draw.blank(120, 60, image.rgb(255, 255, 255))
    let values = [10.0, 35.0, 20.0, 50.0, 40.0]
    let points = values.enumerate().map((p) => vec2(10.0 + p.0 as float32 * 25.0, 55.0 - p.1 as float32))
    let red = Paint.Solid(image.rgb(200, 30, 30))
    c.stroke(draw.polyline(points), draw.stroke_style(2.0).with_cap(Cap.Round), red)
    let grid = draw.stroke_style(1.0).with_dash([2.0, 2.0])
    c.stroke(draw.line(0.0, 30.5, 120.0, 30.5), grid, Paint.Solid(image.rgb(180, 180, 180)))
    print(c.image.color_at(85, 5))
}
// output:
// #c81e1eff
```

The fields of a `Stroke` are `width`, `join`, `cap`, `miter_limit` (how long a pointed corner may get), `dash` and `dash_offset`.

### Your own shape

Start with `path()` and add pieces, like a pen that moves:

| Method of `Path` | Does |
| --- | --- |
| `move_to(x, y)` | puts the pen there |
| `line_to(x, y)` | a straight line |
| `quad_to(cx, cy, x, y)` | a curve to `(x, y)`, pulled towards `(cx, cy)` |
| `cubic_to(c1x, c1y, c2x, c2y, x, y)` | a curve with two points that pull |
| `arc(cx, cy, r, start, end)` | a part of a circle, between two angles |
| `close()` | a line back to the start |
| `append(other: Path)` | the pieces of another path |

```myla
import std.draw as draw

fun main() {
    var heart = draw.path()
    heart.move_to(20.0, 35.0)
    heart.cubic_to(-10.0, 15.0, 10.0, 0.0, 20.0, 12.0)
    heart.cubic_to(30.0, 0.0, 50.0, 15.0, 20.0, 35.0)
    heart.close()
    print(heart.segs.len())
    let mask = draw.coverage(heart, 40, 40)
    print(mask.get(20, 25, 0).unwrap_or(0))
}
// output:
// 4
// 255
```

If parts of a path overlap, `FillRule.NonZero` fills the overlap and `FillRule.EvenOdd` leaves it empty, which makes holes.

## Colours and gradients

| `Paint` | Fills with |
| --- | --- |
| `Paint.Solid(color)` | one colour |
| `linear_gradient(x0, y0, x1, y1, stops: [Stop])` | a change of colour from one point to another |
| `radial_gradient(cx, cy, r, stops: [Stop])` | a change from the centre outwards |
| `Paint.Pattern(img)` | a picture, repeated |

`stop(offset: float32, color: Color) -> Stop` says which colour is at which place, 0.0 at the start to 1.0 at the end:

```myla
import std.draw as draw
import std.image as image

fun main() {
    var c = draw.blank(101, 1, image.rgb(0, 0, 0))
    let fade = draw.linear_gradient(0.0, 0.0, 101.0, 0.0,
        [draw.stop(0.0, image.rgb(255, 0, 0)), draw.stop(1.0, image.rgb(0, 0, 255))])
    c.fill_rect(0.0, 0.0, 101.0, 1.0, fade)
    for x in [0, 50, 100] { print(c.image.color_at(x, 0)) }
}
// output:
// #fe0001ff
// #7f0080ff
// #0100feff
```

(`Paint.Linear` and `Paint.Radial` hold a `Gradient` with `start`, `end`, `radius` and `stops`; the functions make them for you.)

## Pictures and text

| Method or function | Does |
| --- | --- |
| `draw_image(src: Image8, x: int, y: int, opacity: float32 = 1.0)` | draws a picture, blended by its transparency |
| `draw_image_scaled(src: Image8, dst: Rect, filter: Filter = Filter.Bilinear)` | fits it into a rectangle; `Filter.Nearest` for pixel art |
| `text_bitmap(s: str, x: int, y: int, color: Color, scale: int = 1)` | writes in a small built-in font of 6 by 10 pixels, ASCII only; `scale` 2 is twice as large |
| `text_size(s: str, scale: int = 1) -> (int, int)` | how much room it needs |
| `GLYPH_WIDTH`, `GLYPH_HEIGHT` | 6 and 10 |

For real fonts, see [[Language/Standard-library/Font]].

## Move, turn, scale

These change where everything is drawn from then on. `save()` before and `restore()` after them brings the old state back.

| Method | Does |
| --- | --- |
| `translate(dx, dy)` | moves the origin |
| `rotate(angle)` | turns around the origin |
| `scale(sx, sy)` | makes everything larger or smaller |
| `concat(m: Mat3)`, `set_transform(m: Mat3)` | adds, or sets, any change from `std.linalg.matrix32` |
| `save()`, `restore()` | remembers, brings back |

```myla
import std.draw as draw
import std.image as image
from std.draw import Paint

fun main() {
    var c = draw.blank(40, 40, image.rgb(255, 255, 255))
    c.save()
    c.translate(20.0, 20.0)
    c.rotate(45.0.to_radians() as float32)
    c.fill_rect(-10.0, -10.0, 20.0, 20.0, Paint.Solid(image.rgb(0, 0, 0)))
    c.restore()
    print(c.image.color_at(20, 7))
    print(c.image.color_at(10, 10))
}
// output:
// #000000ff
// #ffffffff
```

Pictures, `text_bitmap` and single pixels don't follow these changes.

## Draw only inside an area

| Method | Limits drawing to |
| --- | --- |
| `clip_to(r: Rect)` | a rectangle, in pixels |
| `clip_path(path: Path, rule: FillRule = FillRule.NonZero)` | any shape, for example a circle for a portrait |
| `clip_bounds() -> Rect` | (gives the area now) |

`save()` before and `restore()` after ends the limit.

## Groups and shadows

Half-transparent shapes that overlap show through each other. To make a whole group half transparent, draw it in a *layer*:

```myla
import std.draw as draw
import std.image as image
from std.draw import Paint

fun main() {
    var c = draw.blank(60, 40, image.rgb(255, 255, 255))
    c.begin_layer(0.5)
    c.fill_rect(0.0, 0.0, 40.0, 40.0, Paint.Solid(image.rgb(255, 0, 0)))
    c.fill_rect(20.0, 0.0, 40.0, 40.0, Paint.Solid(image.rgb(0, 0, 255)))
    c.end_layer()
    print(c.image.color_at(30, 20))     // blue over white, no red
}
// output:
// #7f7fffff
```

| Method | Does |
| --- | --- |
| `begin_layer(opacity: float32 = 1.0, bounds: Option<Rect> = None)`, `end_layer()` | what is drawn between them is laid on the picture as a whole; `bounds` limits the area, which is faster |
| `shadow(path: Path, blur: float32, dx: float32, dy: float32, color: Color)` | the shape's shadow, moved and blurred. Draw the shape itself afterwards |
| `shadow_mask(path, blur, dx, dy) -> Mask` | the shadow to keep and draw many times with `fill_mask` |
| `shadow_within(path, blur, dx, dy, b: Rect) -> Mask` | the same for a part of the canvas |

## Single pixels

| Method | Does |
| --- | --- |
| `set_pixel(x: int, y: int, color: Color)` | replaces a pixel |
| `put_pixel(x: int, y: int, color: Color)` | blends a colour over it |
| `line_aliased(x0: int, y0: int, x1: int, y1: int, color: Color)` | a line of whole pixels, without smoothing |

## For programs that draw a lot

| Function or method | Does |
| --- | --- |
| `scroll(r: Rect, dx: int, dy: int)` | moves the pixels in a rectangle; you draw only the new strip |
| `fill_mask(m: Mask, paint: Paint)` | fills through a mask |
| `rasterize(path: Path, rule: FillRule = …, tolerance: float32 = TOLERANCE) -> Mask` | a shape as a mask: a gray `image` and its place `x`, `y` |
| `rasterize_clipped(path: Path, clip: Rect, rule: FillRule = …, tolerance: float32 = TOLERANCE) -> Mask` | only the part in a rectangle |
| `coverage(path: Path, width: int, height: int, rule: FillRule = …, tolerance: float32 = TOLERANCE) -> Image8` | how much of each pixel a shape covers, 0 to 255 |

| Method of `Path` | Gives |
| --- | --- |
| `transformed(m: Mat3) -> Path` | the path moved, turned or scaled |
| `bounds() -> Option<(Vec2, Vec2)>` | the corners of the area it needs |
| `flatten(tolerance: float32 = 0.25) -> [[Vec2]]` | its curves as short straight lines |
| `stroked(style: Stroke, tolerance: float32 = 0.25) -> Path` | the outline of its line, as a shape to fill |
| `is_empty() -> bool`, `segs` | whether it has no pieces; the pieces, each a `Seg`: `Move`, `Line`, `Quad`, `Cubic` or `Close` |

`tolerance` is how far straight pieces may be from the true curve; `TOLERANCE` is a quarter of a pixel.

A `Canvas` has the fields `image`, `transform`, `clip` and `masked` (whether a `clip_path` is active). Its method `blend` is a step of the others.

## Pitfalls

- **`y` grows downward**: `(0, 0)` is the top left corner.
- **A line of width 1 looks blurred** when it runs on whole coordinates: its middle lies between two pixels. Use `10.5` instead of `10.0`.
- **`save()` needs a `restore()`**: transformations and clips stay until then.
- **Coordinates are floats**: `10.0`, not `10`. Pictures and pixels are placed with whole numbers.
- **The path comes first**: drawing nothing visible is often a `stroke` of an empty path, or a shape outside the clip.

## See also

[[Language/Standard-library/Image]], [[Language/Standard-library/Font]], [[Language/Standard-library/Imageio]] to save the result, [[Language/Standard-library/Window]].
