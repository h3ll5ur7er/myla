# std.image

A picture in memory: its pixels, colours, and the operations every picture program needs, such as cropping, pasting, turning and converting. To load and save files, see [[Language/Standard-library/Imageio]].

```myla
import std.image as image
from std.image import Image8, Layout

fun main() {
    var picture: Image8 = image.new(4, 3, Layout.Rgb, 255)     // white
    picture.set_color(1, 0, image.rgb(255, 0, 0))
    print(picture.color_at(1, 0))
    let turned = picture.rotate90()
    print(f"{turned.width} x {turned.height}")
    print(turned.color_at(2, 1))
}
// output:
// #ff0000ff
// 3 x 4
// #ff0000ff
```

**Pixels are counted from the top left**, first `x`, then `y`, both from 0.

[TOC]

## Kinds of pictures

`Image8` has one byte for each value, 0 to 255. This is what you normally use. `Image16` has 0 to 65535, `ImageF` has floats from 0.0 to 1.0, for calculations. All three are an `Image<S>`.

The `Layout` says what a pixel consists of:

| Layout | Values for each pixel |
| --- | --- |
| `Gray` | brightness |
| `GrayAlpha` | brightness, opacity |
| `Rgb` | red, green, blue |
| `Rgba` | red, green, blue, opacity |

*Opacity* (alpha) is 0 for invisible and 255 for solid. A `Layout` has the methods `channels() -> int` (1 to 4), `has_alpha()` and `is_color()`; `layout_of(n: int) -> Option<Layout>` gives the one with `n` values.

## Make a picture

| Function | Makes |
| --- | --- |
| `new<S: Sample>(width: int, height: int, layout: Layout, fill: S) -> Image<S>` | a picture with every value `fill` |
| `from_data<S: Sample>(width: int, height: int, layout: Layout, data: [S]) -> Result<Image<S>, ImageError>` | a picture from a list of values |
| `merge<S: Sample>(planes: [Image<S>], layout: Layout) -> Result<Image<S>, ImageError>` | one from a gray picture for each of its values |

## Pixels

| Method | Does |
| --- | --- |
| `color_at(x: int, y: int) -> Color` | the colour of a pixel |
| `set_color(x: int, y: int, c: Color)` | changes it |
| `fill(v: [S])` | makes all pixels the same: one value for each channel |
| `in_bounds(x: int, y: int) -> bool` | whether the pixel exists |
| `width: int`, `height: int`, `layout: Layout` | the size and the layout |

For more speed, use the single values. `img[(x, y, c)]` is value `c` of a pixel (0 is red or gray), and `img.get(x, y, c)` the same as an `Option`.

| Method or field | Gives |
| --- | --- |
| `data: [S]` | all values, row after row |
| `offset(x: int, y: int, c: int) -> int` | the place of a value in `data` |
| `row(y: int) -> [S]` | the values of one row |
| `channel(c: int) -> Image<S>` | one value of each pixel, as a gray picture |
| `channels() -> int` | how many values a pixel has |
| `bounds() -> Rect` | the whole picture as a rectangle |

## Change a picture

These give a new picture:

| Method | Gives |
| --- | --- |
| `crop(r: Rect)` | the part inside the rectangle |
| `flip_h()`, `flip_v()` | mirrored left to right, top to bottom |
| `rotate90()`, `rotate180()`, `rotate270()` | turned clockwise |
| `transpose()` | mirrored at the diagonal |
| `convert(layout: Layout)` | in another layout: colours become gray, opacity is added or dropped |
| `to_u8()`, `to_u16()`, `to_f32()` | as `Image8`, `Image16`, `ImageF` |
| `map<T: Sample>(f: (S) -> T) -> Image<T>` | with `f` applied to every value |

`paste(src: Image<S>, x: int, y: int)` changes the picture itself: it copies `src` into it with its top left corner at `(x, y)`. It replaces the pixels. To blend a transparent picture over another, use [[Language/Standard-library/Draw]]. To resize, use [[Language/Standard-library/Imgproc]].

```myla
import std.image as image
from std.image import Image8, Layout

fun main() {
    var page: Image8 = image.new(100, 100, Layout.Rgb, 255)
    let stamp: Image8 = image.new(20, 10, Layout.Rgb, 0)
    page.paste(stamp, 40, 50)
    let part = page.crop(image.rect(30, 45, 40, 20))
    print(f"{part.width} x {part.height}, {part.color_at(10, 5)}")
}
// output:
// 40 x 20, #000000ff
```

## Colours

| Function or method | Gives |
| --- | --- |
| `rgb(r: uint8, g: uint8, b: uint8) -> Color` | a solid colour |
| `rgba(r: uint8, g: uint8, b: uint8, a: uint8) -> Color` | with opacity |
| `parse_color(s: str) -> Option<Color>` | from text: `#f80`, `#ff8800`, or with opacity `#ff880080` |
| `with_alpha(a: uint8) -> Color` | the same colour with another opacity |
| `lerp(o: Color, t: float32) -> Color` | a mix: `t` 0 is this colour, 1 is `o` |

A `Color` has the fields `r`, `g`, `b`, `a`. It prints as `#rrggbbaa`.

## Rectangles

| Function or method | Gives |
| --- | --- |
| `rect(x: int, y: int, w: int, h: int) -> Rect` | a rectangle; the four are also its fields |
| `contains(x: int, y: int) -> bool` | whether a pixel is inside |
| `intersect(o: Rect) -> Rect` | the part that both cover |
| `is_empty() -> bool` | whether it has no pixel |

## Few colours

`quantize(img: Image8, colors: int, dither: bool = true) -> Indexed` reduces a picture to at most `colors` colours (up to 256), as GIF needs it. `dither` mixes dots of neighbouring colours, which looks better in photos.

An `Indexed` has `width`, `height`, the `palette` (a list of colours) and `indices` (for each pixel, its place in the palette). `to_image()` makes a picture of it again.

## Show it in the terminal

`print(image.ansi(img, 80))` draws a small version, 80 columns wide, in a terminal with colours. Good for a quick look: `ansi<S: Sample>(img: Image<S>, columns: int) -> str`.

## For decoders and windows

| Function or method | Is for |
| --- | --- |
| `premultiplied()`, `unpremultiplied()` | multiplies the colours by the opacity, and back: some blending needs it |
| `to_bgra(img: Image8, r: Rect, opaque: bool = false) -> [uint8]` | the bytes that window systems want |
| `check_size(width, height, channels, max_pixels) -> Result<(), ImageError>`, `sample_count(width, height, channels) -> Option<int64>` | testing a size from a file before making the picture |
| `MAX_PIXELS`, `MAX_SAMPLES` | how many pixels a decoder accepts unless told otherwise (268 million); how many values a picture can have |
| `ImageInfo` | what a file says about its picture: `width`, `height`, `layout`, `bit_depth`, `frames`, `format` |

`Sample` is the trait of `uint8`, `uint16` and `float32`, for functions over any picture. It has `max_value()`, `to_f32()`, `from_f32(v)`, `to_unorm8()`, `from_unorm8(v)`, `luma(r, g, b)` (the gray of a colour), `mul_alpha(a)` and `div_alpha(a)`.

## Errors

All picture modules use `ImageError`. Print it, or ask `message()`.

| Error | Cause |
| --- | --- |
| `BadSignature` | the file isn't a picture of this format |
| `Truncated`, `Corrupt(str)`, `Checksum` | the file is incomplete or damaged |
| `Unsupported(str)` | a kind that can't be read or written |
| `TooLarge(int64)` | more pixels than allowed |
| `Mismatch(str)` | sizes or layouts that don't fit together |
| `Io(IoError)` | the file couldn't be read or written |

## Pitfalls

- **`x` first, then `y`**, from the top left corner.
- **`img.crop(…)` alone changes nothing**: it gives a new picture. `let part = img.crop(…)`.
- **A pixel outside** stops the program. Ask `in_bounds`, or use `get`.
- **`paste` doesn't blend**: transparent pixels are copied as they are.

## See also

[[Language/Standard-library/Imageio]], [[Language/Standard-library/Imgproc]], [[Language/Standard-library/Draw]].
