# std.image.qoi

Read and write QOI pictures. QOI keeps every pixel exactly, is much faster than PNG, and makes larger files. Good for temporary pictures and for tools. Most programs use [[Language/Standard-library/Imageio]], which picks the format by the file's name.

```myla
import std.image.qoi as qoi
import std.image as image
from std.image import Image8, Layout

fun main() {
    let img: Image8 = image.new(64, 64, Layout.Rgba, 200)
    let file = qoi.encode(img)
    print(f"{img.data.len()} bytes become {file.len()}")
    print(qoi.decode(file) == Ok(img))
}
// output:
// 16384 bytes become 94
// true
```

[TOC]

## Functions

| Function | Gives |
| --- | --- |
| `decode(b: [uint8], max_pixels: int64 = 268435456) -> Result<Image8, ImageError>` | the picture in the bytes of a file, `Rgb` or `Rgba` |
| `encode(img: Image8) -> [uint8]` | the bytes of a file; gray becomes `Rgb` |
| `info(b: [uint8]) -> Result<ImageInfo, ImageError>` | size and layout, without reading the pixels |

A file that ends too early gives `Truncated`, more than `max_pixels` pixels `TooLarge`.

## Pitfalls

- **Few programs open QOI.** For pictures you give away, use PNG.
- **Gray pictures come back as `Rgb`.** Use `img.convert(Layout.Gray)`.

## See also

[[Language/Standard-library/Imageio]], [[Language/Standard-library/Image]], [[Language/Standard-library/Png]].
