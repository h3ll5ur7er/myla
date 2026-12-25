# std.image.tiff

Read and write TIFF, a format for scans, printing and science. A file can have several pages, 16-bit or float values, and many tags with extra information. For ordinary pictures most programs use [[Language/Standard-library/Imageio]].

```myla
import std.image.tiff as tiff
import std.image as image
from std.image import Image8, Layout

fun main() {
    let img: Image8 = image.new(64, 32, Layout.Rgb, 128)
    let file = tiff.encode(img)
    print(tiff.decode(file) == Ok(img))
    match tiff.pages(file) {
        Ok(pages) => {
            for p in pages { print(f"{p.width} x {p.height}, {p.bit_depth} bits") }
        }
        Err(e) => print(e)
    }
}
// output:
// true
// 64 x 32, 8 bits
```

[TOC]

## Read

`page` is the number of the page, from 0.

| Function | Gives |
| --- | --- |
| `decode(b: [uint8], page: int = 0, max_pixels: int64 = 268435456) -> Result<Image8, ImageError>` | a page with 8 bits for each value |
| `decode16(b: [uint8], page: int = 0, max_pixels: int64 = 268435456) -> Result<Image16, ImageError>` | with 16 bits |
| `decode_f32(b: [uint8], page: int = 0, max_pixels: int64 = 268435456) -> Result<ImageF, ImageError>` | as floats: float files as they are, whole numbers scaled to 0 to 1 |
| `pages(b: [uint8]) -> Result<[ImageInfo], ImageError>` | size, layout and bits of every page |
| `info(b: [uint8]) -> Result<ImageInfo, ImageError>` | the same for the first page, with `frames` the number of pages |

Every page of a scan:

```myla fragment
let bytes = fs.read_bytes("scan.tif")?
for i in 0..tiff.pages(bytes)?.len() {
    imageio.save(f"page{i + 1}.png", tiff.decode(bytes, i)?)?
}
```

A page that doesn't exist gives `Mismatch`: `no page 3: the file has 3 pages`.

## Write

| Function | Gives |
| --- | --- |
| `encode(img: Image8, compression: Compression = Compression.Lzw) -> [uint8]` | the bytes of a file with one page |
| `encode16(img: Image16, compression: Compression = Compression.Lzw) -> [uint8]` | with 16 bits for each value |

`Compression` is `Lzw`, which every program reads, `Deflate` (smaller), `PackBits` (simple and fast) or `Uncompressed`. None of them changes a pixel.

## Tags

Everything a file says about itself is in numbered tags: 270 is the description, 306 the date, 282 the resolution.

```myla
import std.image.tiff as tiff
import std.image as image
from std.image import Image8, Layout

fun main() {
    let img: Image8 = image.new(8, 8, Layout.Rgb, 0)
    if let Ok(tags) = tiff.tags(tiff.encode(img)) {
        print(tags[256])
        print(tags[282])
        print(tags.get(306).is_none())
    }
}
// output:
// 8
// 72/1
// true
```

`tags(b: [uint8], page: int = 0) -> Result<[int: TagValue], ImageError>` gives them all. A `TagValue` is `Ints([int64])`, `Rationals([(int64, int64)])` (a number as a fraction), `Floats([float64])`, `Ascii(str)` or `Bytes([uint8])`, and can be printed.

## What isn't read

These give an `Unsupported` that names them: pages compressed as JPEG or as a fax (CCITT), the colours CMYK and YCbCr, files of the kind BigTIFF (over 4 GB), and whole numbers of more than 16 bits.

## Pitfalls

- **A file may have several pages.** `decode` gives the first.
- **`unsupported: JPEG compression`**: convert the file with another program first.
- **Scientific pictures look black** when their values aren't between 0 and 1 (or 0 and 65535). Read them with `decode_f32` and scale them, for example with `imgproc.normalize_f`.

## See also

[[Language/Standard-library/Imageio]], [[Language/Standard-library/Image]].
