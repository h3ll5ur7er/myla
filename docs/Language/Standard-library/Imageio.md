# std.image.imageio

Load and save pictures. This is the module to start with: it reads PNG, JPEG, GIF, TIFF, BMP, QOI and the Netpbm formats, whatever the file is called, and saves in the format that the new file's name asks for.

```myla
import std.image as image
import std.image.imageio as imageio
from std.image import Image8, ImageError, Layout

fun work() -> Result<(), ImageError> {
    let red: Image8 = image.new(20, 10, Layout.Rgb, 200)
    imageio.save("red.png", red)?

    let picture = imageio.load("red.png")?
    print(f"{picture.width} x {picture.height}")
    imageio.save("small.jpg", picture.crop(image.rect(0, 0, 5, 5)))?
    return Ok(())
}

fun main() {
    if let Err(e) = work() { print(e) }
    if let Err(e) = imageio.load("missing.png") { print(e) }
}
// output:
// 20 x 10
// NotFound
```

What you can do with a picture is on [[Language/Standard-library/Image]].

[TOC]

## Files

| Function | Does |
| --- | --- |
| `load(path: str, max_pixels: int64 = 268435456) -> Result<Image8, ImageError>` | reads a picture; photos from a phone are turned upright |
| `save(path: str, img: Image8, quality: int = 90) -> Result<(), ImageError>` | writes one; `quality`, 1 to 100, is for JPEG |
| `load16(path: str, max_pixels: int64 = 268435456)`, `save16(path: str, img: Image16, quality: int = 90)` | the same with 16 bits for each value (PNG, TIFF and Netpbm; other formats have 8) |

A picture with more than `max_pixels` pixels gives `TooLarge`. Lower the limit for files from strangers.

## Formats

| `Format` | File names | Good for |
| --- | --- | --- |
| `Png` | `.png` | drawings, screenshots, transparency |
| `Jpeg` | `.jpg`, `.jpeg`, `.jpe`, `.jfif` | photos; small files, slightly changed pixels |
| `Gif` | `.gif` | at most 256 colours; animations, with [[Language/Standard-library/Gif]] |
| `Tiff` | `.tif`, `.tiff` | printing and scanning |
| `Bmp` | `.bmp`, `.dib` | old Windows programs |
| `Pnm` | `.pbm`, `.pgm`, `.ppm`, `.pnm`, `.pam` | very simple files for other tools |
| `Qoi` | `.qoi` | very fast to read and write |

| Function or method | Gives |
| --- | --- |
| `formats() -> [Format]` | all of them |
| `format_of(path: str) -> Option<Format>` | the format for a file name |
| `name() -> str`, `extension() -> str` | `jpeg`, `jpg` |
| `lossless() -> bool` | whether every pixel stays exactly the same: all but JPEG and GIF |

## In memory

For pictures from the network or a database, work with bytes:

```myla
import std.image as image
import std.image.imageio as imageio
from std.image import Image8, Layout
from std.image.imageio import Format

fun main() {
    let gray: Image8 = image.new(8, 8, Layout.Gray, 100)
    let bytes = imageio.encode(gray, Format.Png)
    print(imageio.sniff(bytes) == Some(Format.Png))
    if let Ok(info) = imageio.info(bytes) { print(f"{info.width} x {info.height}, {info.layout}") }
    if let Ok(back) = imageio.decode(bytes) { print(back == gray) }
}
// output:
// true
// 8 x 8, gray
// true
```

| Function | Does |
| --- | --- |
| `decode(b: [uint8], max_pixels: int64 = 268435456) -> Result<Image8, ImageError>` | the picture in the bytes of a file, of any format |
| `encode(img: Image8, f: Format, quality: int = 90) -> [uint8]` | the bytes of a file |
| `decode16(b: [uint8], max_pixels: int64 = 268435456)`, `encode16(img: Image16, f: Format, quality: int = 90)` | the same with 16 bits |
| `info(b: [uint8]) -> Result<ImageInfo, ImageError>` | size, layout and number of frames, without reading the pixels |
| `sniff(b: [uint8]) -> Option<Format>` | the format, from the first bytes |

`decode` doesn't turn photos upright; `load` does.

For the options of one format, such as how strongly a PNG is compressed, use its own module: [[Language/Standard-library/Png]], [[Language/Standard-library/Jpeg]], [[Language/Standard-library/Gif]], [[Language/Standard-library/Tiff]], [[Language/Standard-library/Bmp]], [[Language/Standard-library/Pnm]], [[Language/Standard-library/Qoi]]. A program that uses only that module is also smaller.

## Pitfalls

- **The path comes first**: `save(path, img)`.
- **An unknown ending**, such as `picture.webp`, can't be saved: `unsupported: extension .webp`.
- **Saving as JPEG loses transparency and a little quality** each time.
- **An animated GIF** gives its first frame, a TIFF its first page. For all of them, use the format's module.
- **The layout can change**: a colour picture that is only gray comes back from a PNG as `Gray`. Use `convert(Layout.Rgb)` if you need a certain one.

## See also

[[Language/Standard-library/Image]], [[Language/Standard-library/Imgproc]] to resize, [[Language/Standard-library/Draw]].
