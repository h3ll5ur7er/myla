# std.image.bmp

Read and write Windows bitmaps (`.bmp`), a simple format without compression that old programs and the Windows clipboard use. Most programs use [[Language/Standard-library/Imageio]], which picks the format by the file's name.

```myla
import std.image.bmp as bmp
import std.image as image
from std.image import Image8, Layout

fun main() {
    let img: Image8 = image.new(3, 2, Layout.Rgb, 200)
    let file = bmp.encode(img)
    print(file.len())
    print(bmp.decode(file) == Ok(img))
}
// output:
// 78
// true
```

[TOC]

## Functions

| Function | Gives |
| --- | --- |
| `decode(b: [uint8], max_pixels: int64 = 268435456) -> Result<Image8, ImageError>` | the picture in the bytes of a file, `Rgb` or `Rgba` |
| `encode(img: Image8) -> [uint8]` | the bytes of a file; gray becomes `Rgb` |
| `info(b: [uint8]) -> Result<ImageInfo, ImageError>` | size, layout and bits, without reading the pixels |

All usual kinds are read, with 1 to 32 bits for each pixel, also compressed ones and those from OS/2. A bitmap that contains a JPEG or PNG gives `Unsupported`. More than `max_pixels` pixels give `TooLarge`.

## Pitfalls

- **Files are large**: three or four bytes for each pixel. Use PNG for storing.
- **Gray pictures come back as `Rgb`.** Use `img.convert(Layout.Gray)`.

## See also

[[Language/Standard-library/Imageio]], [[Language/Standard-library/Image]].
