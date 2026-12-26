# std.image.png

Read and write PNG, the usual format for screenshots, drawings and icons. It keeps every pixel exactly and can be transparent.

Most programs use [[Language/Standard-library/Imageio]], which picks the format by the file's name. This module gives you the details: 16-bit pictures, the level of compression, palettes, and information stored beside the pixels.

```myla
import std.image.png as png
import std.image as image
from std.image import Image8, Layout

fun main() {
    let red: Image8 = image.new(100, 100, Layout.Rgb, 200)
    let file = png.encode(red, level: 9)
    print(file.len() < 500)
    match png.decode(file) {
        Ok(img) => print(f"{img.width} x {img.height}, {img.layout}")
        Err(e) => print(e)
    }
}
// output:
// true
// 100 x 100, gray
```

The picture came back as gray: all its pixels had equal parts of red, green and blue, so it was stored that way. See [Pitfalls](#pitfalls).

[TOC]

## Read

| Function | Gives |
| --- | --- |
| `decode(b: [uint8], max_pixels: int64 = 268435456) -> Result<Image8, ImageError>` | the picture; 16-bit values are rounded to 8 |
| `decode16(b: [uint8], max_pixels: int64 = 268435456) -> Result<Image16, ImageError>` | the picture with 16 bits for each value |
| `info(b: [uint8]) -> Result<ImageInfo, ImageError>` | size, layout and bits, without reading the pixels |
| `decode_with_meta(b: [uint8], max_pixels: int64 = 268435456) -> Result<(Image8, PngMeta), ImageError>` | the picture and what is stored beside it |

The bytes come from `fs.read_bytes(path)`. Every kind of PNG is read. More than `max_pixels` pixels give `TooLarge`.

## Write

| Function | Gives |
| --- | --- |
| `encode(img: Image8, level: int = 6, filter: Filter = Filter.Adaptive) -> [uint8]` | the bytes of the file; `level` 1 is fast, 9 small, 0 without compression |
| `encode16(img: Image16, level: int = 6, filter: Filter = Filter.Adaptive) -> [uint8]` | with 16 bits for each value |
| `encode_indexed(ix: Indexed, level: int = 6) -> [uint8]` | with a palette, much smaller for few colours |

A `Filter` prepares the rows for the compression: `NoFilter`, `Sub`, `Up`, `Average`, `Paeth`, or `Adaptive`, which picks the best for each row. Leave it at `Adaptive`.

An icon with few colours:

```myla
import std.image.png as png
import std.image as image
from std.image import Image8, Layout

fun main() {
    var icon: Image8 = image.new(16, 16, Layout.Rgb, 255)
    for i in 0..16 { icon.set_color(i, i, image.rgb(255, 0, 0)) }
    let file = png.encode_indexed(image.quantize(icon, 16))
    if let Ok(info) = png.info(file) { print(f"{info.bit_depth} bit for each pixel") }
}
// output:
// 1 bit for each pixel
```

A picture without pixels, or a palette of more than 256 colours, stops the program.

## Beside the pixels

| Field of `PngMeta` | Is |
| --- | --- |
| `text: [TextChunk]` | texts such as title and author, each with `keyword` and `text` (and `language`, `translated`, `compressed`) |
| `phys: Option<Phys>` | the resolution: `x` and `y` pixels per metre if `meter` is true, else only their ratio |
| `icc_name: str`, `icc_profile: [uint8]` | the colour profile; empty if there is none |
| `gamma: Option<int64>`, `srgb: Option<int>` | brightness information: the gamma times 100000, the kind of sRGB |

They are given as they are. The pixels aren't changed by them.

## Pitfalls

- **The layout can change.** `encode` stores a colour picture that is only gray as gray, and leaves out transparency that isn't used. If you need a certain layout, write `img.convert(Layout.Rgba)` after reading.
- **Photos get large**: use JPEG for them.
- **`decode` takes bytes**, not a path.

## See also

[[Language/Standard-library/Imageio]], [[Language/Standard-library/Image]], [[Language/Standard-library/Jpeg]].
