# std.image.jpeg

Read and write JPEG, the usual format for photos. It makes small files by leaving out what the eye hardly notices, so each time you save, a little is lost.

Most programs use [[Language/Standard-library/Imageio]]. This module gives you more control over the quality, and the information that cameras store beside the picture.

```myla
import std.image.jpeg as jpeg
import std.image as image
from std.image import Image8, Layout

fun main() {
    var img: Image8 = image.new(64, 64, Layout.Rgb, 80)
    for y in 0..64 {
        for x in 0..64 { img.set_color(x, y, image.rgb((x * 4) as uint8, (y * 4) as uint8, 80)) }
    }
    let good = jpeg.encode(img, 95)
    let small = jpeg.encode(img, 30)
    print(small.len() < good.len())
    if let Ok(back) = jpeg.decode(small) { print(f"{back.width} x {back.height}") }
}
// output:
// true
// 64 x 64
```

[TOC]

## Read

| Function | Gives |
| --- | --- |
| `decode(b: [uint8], max_pixels: int64 = 268435456) -> Result<Image8, ImageError>` | the picture, `Gray` or `Rgb`, as it is stored |
| `decode_with_meta(b: [uint8], max_pixels: int64 = 268435456) -> Result<(Image8, JpegMeta), ImageError>` | the picture and what is stored beside it |
| `info(b: [uint8]) -> Result<ImageInfo, ImageError>` | the size and layout, without reading the pixels |

A damaged file is read as far as possible; the missing part is gray. Two rare kinds (arithmetic coding and lossless JPEG) give `Unsupported`.

### Turn a photo upright

A camera held sideways stores the picture lying down, with a note how to turn it. `imageio.load` turns it for you. With this module:

```myla fragment
let photo = jpeg.decode(bytes)?
let upright = jpeg.apply_orientation(photo, jpeg.orientation(bytes))
```

| Function | Does |
| --- | --- |
| `orientation(b: [uint8]) -> int` | the note, 1 to 8; 1 means "as it is" |
| `apply_orientation<S: Sample>(img: Image<S>, o: int) -> Image<S>` | turns and mirrors accordingly |

## Write

`encode(img: Image8, quality: int = 85, subsampling: Subsampling = Subsampling.S420) -> [uint8]` gives the bytes of the file.

- **`quality`** goes from 1 to 100. 75 to 90 is usual; above 95, files grow without a visible gain.
- **`subsampling`** says how exactly colours are stored; brightness is always exact. `S420` keeps one colour for four pixels, `S422` one for two, `S444` one for each. Use `S444` for pictures with fine coloured lines or text.

JPEG has no transparency; it is left out. A picture without pixels, or with a side over 65,535, gives an empty list.

## Beside the pixels

| Field of `JpegMeta` | Is |
| --- | --- |
| `orientation: int` | how to turn the picture, 1 to 8 |
| `density_x: int`, `density_y: int`, `density_unit: int` | the resolution; unit 1 is per inch, 2 per centimetre, 0 only the ratio |
| `exif: [uint8]` | the camera's data (EXIF) as bytes; empty if there is none |
| `icc: [uint8]` | the colour profile as bytes; empty if there is none |
| `progressive: bool` | whether it loads from coarse to fine |
| `components: int`, `jfif: bool`, `adobe_transform: int` | technical: 1, 3 or 4 values for each pixel; which headers it has |

## Pitfalls

- **A photo that lies on its side**: use `apply_orientation`, or `imageio.load`.
- **No transparency**: a picture with an alpha channel loses it.
- **Text and drawings** get smudges. Use PNG.
- **Saving again and again** makes the picture worse each time. Keep the original.

## See also

[[Language/Standard-library/Imageio]], [[Language/Standard-library/Image]], [[Language/Standard-library/Png]].
