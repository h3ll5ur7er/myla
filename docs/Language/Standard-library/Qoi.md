# std.qoi

Read and write QOI pictures. QOI keeps every pixel exactly, is much faster than PNG, and makes larger files. Good for temporary pictures and for tools. Most programs use [[Language/Standard-library/Imageio]], which picks the format by the file's name.

```myla
import std.image as image
from std.image import Image8, Layout
import std.qoi as qoi

fun main() {
    // a 64x64 RGBA image: flat areas and a gradient compress well
    var img: Image8 = image.new(64, 64, Layout.Rgba, 0u8)
    for y in 0..64 {
        for x in 0..64 {
            let c = if x < 32 { image.rgba(200u8, 30u8, 30u8, 255u8) } else { image.rgba((x * 4) as uint8, 100u8, (y * 4) as uint8, 200u8) }
            img.set_color(x, y, c)
        }
    }
    let file = qoi.encode(img)
    print(f"{img.data.len()} bytes of samples in {file.len()}")
    print(qoi.decode(file, image.MAX_PIXELS).unwrap_or(img) == img)
    if let Ok(i) = qoi.info(file) {
        print(f"{i.width}x{i.height} {i.layout}")
    }
    match qoi.decode(file[:100], image.MAX_PIXELS) {
        Ok(_) => print("decoded")
        Err(e) => print(f"{e}")
    }
}
// output:
// 16384 bytes of samples in 4441
// true
// 64x64 rgba
// truncated input
```

## Functions

| Function | Result |
| --- | --- |
| `info(b: [uint8]) -> Result<ImageInfo, ImageError>` | What the 14-byte header says: size, `Rgb` (3 channels) or `Rgba` (4), 8 bits, one frame, `format` `"qoi"` |
| `decode(b: [uint8], max_pixels: int64 = image.MAX_PIXELS) -> Result<Image8, ImageError>` | The image, `Rgb` or `Rgba` as the header says |
| `encode(img: Image8) -> [uint8]` | The image as a QOI file: 3 channels for `Gray` (written as RGB) and `Rgb`, 4 for a layout with alpha; colour space 0 (sRGB with linear alpha) |

## The format

After the header (`qoif`, width and height as 32-bit big-endian numbers, channels, colour space) each pixel is one of: a run of 1 to 62 copies of the pixel before, an entry of a table of 64 colours seen recently (by a hash of the colour), a difference of -2 to 1 from the pixel before in each of red, green and blue, a "luma" difference (green -32 to 31, red and blue -8 to 7 relative to green's), or the colour itself, as RGB or RGBA. Eight bytes, seven zeros and a one, end the file.

`encode` makes the reference encoder's (`qoi.h`) choices, so it writes the same bytes: the QOI files of the corpus, which Pillow wrote, come back byte for byte but for the colour space byte (Pillow writes 1). `decode` doesn't insist on the end marker, and reads the colour space only to check it is 0 or 1. Data that ends before the last pixel is `Truncated`, channels other than 3 and 4 or a colour space past 1 `Corrupt`, a magic other than `qoif` `BadSignature`. A header that asks for more than `max_pixels` pixels is `TooLarge` before anything is allocated.

## Pitfalls

- **Few programs open QOI.** For pictures you give away, use PNG.

## See also

[[Language/Standard-library/Imageio]], [[Language/Standard-library/Image]], [[Language/Standard-library/Png]].
