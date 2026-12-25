# std.image.pnm

Read and write the Netpbm formats. They are the simplest picture formats there are, a few words of text and then the pixels, so any program can write them without a library. Most programs use [[Language/Standard-library/Imageio]].

```myla
import std.image.pnm as pnm
import std.bytes as bytes
import std.image as image
from std.image import Image8, Layout
from std.image.pnm import Kind

fun main() {
    var img: Image8 = image.new(3, 2, Layout.Rgb, 0)
    img.set_color(0, 0, image.rgb(255, 0, 0))
    let text = pnm.encode_as(img, Kind.Ppm, ascii: true)
    print(bytes.to_str(text).trim())
    print(pnm.decode(text) == Ok(img))
}
// output:
// P3
// 3 2
// 255
// 255 0 0 0 0 0 0 0 0
// 0 0 0 0 0 0 0 0 0
// true
```

The text is easy to read: the kind, width and height, the largest value, then red, green and blue of each pixel.

[TOC]

## Kinds

| `Kind` | File | Holds |
| --- | --- | --- |
| `Pbm` | `.pbm` | black and white |
| `Pgm` | `.pgm` | gray |
| `Ppm` | `.ppm` | colour |
| `Pam` | `.pam` | any of these, with transparency |

Each except `Pam` can be binary, which is small, or text, which you can read and edit.

## Functions

| Function | Gives |
| --- | --- |
| `decode(b: [uint8], max_pixels: int64 = 268435456) -> Result<Image8, ImageError>` | the picture in the bytes of a file, of any kind |
| `decode16(b: [uint8], max_pixels: int64 = 268435456) -> Result<Image16, ImageError>` | the same with 16 bits for each value |
| `info(b: [uint8]) -> Result<ImageInfo, ImageError>` | size, layout and bits, without reading the pixels |
| `encode(img: Image8) -> [uint8]`, `encode16(img: Image16) -> [uint8]` | the bytes of a binary file, of the kind that fits the picture |
| `encode_as(img: Image8, kind: Kind, ascii: bool = false) -> [uint8]`, `encode16_as(img: Image16, kind: Kind, ascii: bool = false) -> [uint8]` | of the kind you choose; with `ascii` as text |

The picture is converted if the kind needs it. For `Pbm`, everything darker than half becomes black.

## Pitfalls

- **Files are large** and unknown to most people. Use PNG for pictures you give away.
- **Transparency** needs `Pam`.
- **A file you write by hand**: the values must not be larger than the third number, or you get `Corrupt`.

## See also

[[Language/Standard-library/Imageio]], [[Language/Standard-library/Image]].
