# std.tiff

Read and write TIFF, a format for scans, printing and science. A file can have several pages, 16-bit or float samples, and many tags with extra information. For ordinary pictures most programs use [[Language/Standard-library/Imageio]].

```myla
import std.tiff as tiff
import std.image as image
from std.image import Image8, Layout

fun main() {
    // a 64x32 gradient, written with LZW and the predictor
    var img: Image8 = image.new(64, 32, Layout.Rgb, 0u8)
    for y in 0..img.height {
        for x in 0..img.width {
            img.set_color(x, y, image.rgb((x * 4) as uint8, (y * 8) as uint8, 128u8))
        }
    }
    let file = tiff.encode(img, tiff.Compression.Lzw)
    print(f"{file.len()} bytes, uncompressed {tiff.encode(img, tiff.Compression.Uncompressed).len()}")

    // what the file holds, then its pixels back
    match tiff.pages(file) {
        Ok(ps) => {
            for p in ps {
                print(f"page: {p.width}x{p.height} {p.layout}, {p.bit_depth} bits")
            }
        }
        Err(e) => print(f"error: {e}")
    }
    if let Ok(t) = tiff.tags(file, 0) {
        print(f"BitsPerSample {t[258]}, Compression {t[259]}, XResolution {t[282]}")
    }
    match tiff.decode(file) {
        Ok(back) => print(f"the same pixels: {back == img}, pixel (5, 2) {back.color_at(5, 2)}")
        Err(e) => print(f"error: {e}")
    }

    // 16 bits, and a file this module doesn't read: BigTIFF
    let deep = tiff.encode16(img.to_u16(), tiff.Compression.Deflate)
    print(f"16 bits: {tiff.decode16(deep).map((d: image.Image16) => d.data[3]).unwrap_or(0u16)}")
    var big = file
    big[2] = 43u8
    match tiff.decode(big) {
        Ok(_) => print("decoded")
        Err(e) => print(f"error: {e}")
    }
}
// output:
// 536 bytes, uncompressed 6336
// page: 64x32 rgb, 8 bits
// BitsPerSample 8, 8, 8, Compression 5, XResolution 72/1
// the same pixels: true, pixel (5, 2) #141080ff
// 16 bits: 1028
// error: unsupported: BigTIFF
```

## Functions

| Function | Result |
| --- | --- |
| `decode(b: [uint8], page: int = 0, max_pixels: int64 = image.MAX_PIXELS) -> Result<Image8, ImageError>` | Page `page` (0 the first) of the file `b` at 8 bits a sample: fewer bits scaled up (`v * 255 / (2^bits - 1)`, rounded), 16 bits rounded down (`(v * 255 + 32767) / 65535`, as libpng and std.image), floats from 0..1 rounded and clamped |
| `decode16(b: [uint8], page: int = 0, max_pixels: int64 = image.MAX_PIXELS) -> Result<Image16, ImageError>` | The page at 16 bits: fewer bits scaled up (8 bits times 257), floats from 0..1 rounded and clamped |
| `decode_f32(b: [uint8], page: int = 0, max_pixels: int64 = image.MAX_PIXELS) -> Result<ImageF, ImageError>` | The page as `float32`: floats as stored, integers scaled to 0..1 |
| `pages(b: [uint8]) -> Result<[ImageInfo], ImageError>` | Every page, in order: its size, the layout the decoders give, the bits of a sample as stored (a palette's index bits, 32 for floats), `frames` 1, `format` `"tiff"`. A page the decoders can't read is an error here too |
| `info(b: [uint8]) -> Result<ImageInfo, ImageError>` | The first page as `pages` describes it, with `frames` the number of pages: counted until the chain of IFDs ends, loops back, overlaps or breaks, so a broken later IFD doesn't make it fail |
| `tags(b: [uint8], page: int = 0) -> Result<[int: TagValue], ImageError>` | Every tag of the page by its number, the values as stored. A tag of a field type TIFF 6 doesn't define, or whose values lie past the end of the file, is left out; of a tag given twice, the first |
| `encode(img: Image8, compression: Compression = Compression.Lzw) -> [uint8]` | A TIFF file of `img`: one page, little endian, in strips |
| `encode16(img: Image16, compression: Compression = Compression.Lzw) -> [uint8]` | The same at 16 bits a sample |

`max_pixels` bounds what a decoder allocates: a page (or a tile) of more pixels is `TooLarge` before anything is read. A page is 0 the first; one past the last is `Mismatch("no page 3: the file has 3 pages")`.

```myla fragment
pub enum TagValue {
    Ints([int64])                  // BYTE, SHORT, LONG, SBYTE, SSHORT, SLONG, IFD (1, 3, 4, 6, 8, 9, 13), signed where the type is
    Rationals([(int64, int64)])    // RATIONAL, SRATIONAL (5, 10): numerator and denominator
    Floats([float64])              // FLOAT, DOUBLE (11, 12)
    Ascii(str)                     // ASCII (2), without the NUL that ends it (or several strings, NUL between them)
    Bytes([uint8])                 // UNDEFINED (7)
}

pub enum Compression { Uncompressed, PackBits, Lzw, Deflate }
```

`TagValue` is `Eq` and has `impl Format`: the values separated by commas, a rational as `72/1`, the first eight of a long list and how many there are (`1, 2, 3, 4, 5, 6, 7, 8, … (10 values)`), text as it is, bytes counted (`5 bytes`).

## What the decoders read

| | |
| --- | --- |
| Byte orders | `II` (little endian) and `MM` (big endian), for the structure and for samples of 16 bits and more |
| Pages | The chain of IFDs, walked with a guard: an IFD met a second time ends it, and so does one that takes the IFDs' bytes past the file's size, which only IFDs that overlap do (`pages` and `info` stop there; a page past it is `Mismatch`). `info` and a page's decoder read only where each IFD before it points, not its tags, so a long hostile chain costs time in proportion to the file |
| Layout of the pixels | Strips (`RowsPerStrip` missing or past the height: one strip) and tiles (the tiles at the right and bottom edges cropped); planar configuration 1 (the samples of a pixel together) and 2 (a plane a sample) |
| Compression | 1 (none), 32773 (PackBits), 5 (LZW, the old LSB-first LZW of TIFF 5.0 too), 8 and 32946 (Deflate, a zlib stream) |
| Predictors | 2 (horizontal differencing) on 8, 16 and 32-bit samples, a sample's difference to the same sample of the pixel before it, in the file's byte order; 3 (floating point, Adobe's Technical Note 3) on 32-bit floats: the bytes of a row split into planes, the most significant first, then differenced |
| Samples | Unsigned integers (`SampleFormat` 1 or 4) of 1 to 16 bits, packed from the highest bit (`FillOrder` 2 reverses each byte's bits first), and 32-bit floats (`SampleFormat` 3) |
| Photometric interpretations | 0 (WhiteIsZero, inverted), 1 (BlackIsZero), 2 (RGB), 3 (palette: `ColorMap` gives RGB, its 16-bit values' high byte at 8 bits, as Pillow, and the values as they are at 16 bits). A missing tag is 0, as Pillow reads it |
| Extra samples | The first one past the colour is alpha unless `ExtraSamples` says 0 (unspecified, then it is left out, as Pillow does); a missing `ExtraSamples` makes it unassociated alpha. Associated alpha (1) is unpremultiplied, as Pillow's `RGBa` to `RGBA` (`v * max / a`, truncated); unassociated (2) is kept. Samples after the alpha are left out |

The image is `Gray`, `GrayAlpha`, `Rgb` or `Rgba` (palette images are `Rgb`, or `Rgba` with an alpha sample).

**Out:** JPEG compression (6 and 7), CCITT RLE, G3 and G4 (2, 3, 4, 32771), JBIG, LZMA, Zstandard, WebP, JPEG 2000 and the rest are `Unsupported("JPEG compression")` and so on, a compression code it doesn't name `Unsupported("compression 99")`; BigTIFF (magic 43) is `Unsupported("BigTIFF")`; the photometric interpretations CMYK (5), YCbCr (6), CIE, ICC and ITU L\*a\*b\* (8 to 10), transparency masks (4), color filter arrays, LogL, LogLuv and LinearRaw are `Unsupported("CMYK")` and so on. Signed integer samples, floats of other sizes than 32 bits, integers of more than 16 bits, samples of different sizes within a pixel and the horizontal predictor on samples of fewer than 8 bits are `Unsupported` too.

**Untrusted input.** Every offset and count is checked against the file before it is used: an IFD outside the file is `Corrupt`, one cut short `Truncated`, a tag's values past the end are left out by `tags` and are `Truncated` where a decoder needs them; fewer strip or tile offsets than the image needs, a missing `StripByteCounts` (but for an uncompressed page, where libtiff computes it too) or a `ColorMap` of the wrong length are `Corrupt`. The size is checked against `max_pixels` (and a tile's too) before a sample is allocated, a tiled plane is allocated once its first tile has come, and each block is decompressed with a `max_output` of a quarter more than it needs, so a few bytes that stand for gigabytes can't take the memory: a block that holds more, or less, than its pixels is `Corrupt` or `Truncated`. A block with more data than it needs gives its first bytes (some writers pad).

## The encoder

`encode` and `encode16` write what baseline readers expect: a little-endian file of one page in strips of about 8 KB (`RowsPerStrip` 8192 bytes over a row's, at least one row, as libtiff's default), `ImageWidth`, `ImageLength`, `BitsPerSample`, `Compression`, `PhotometricInterpretation` (1 for gray, 2 for RGB), `StripOffsets`, `SamplesPerPixel`, `RowsPerStrip`, `StripByteCounts`, `XResolution` and `YResolution` (72/1), `PlanarConfiguration` 1, `ResolutionUnit` 2 (inches), `Predictor` 2 with LZW and Deflate, and `ExtraSamples` 2 (unassociated alpha) for gray and alpha or RGBA. `Compression.Lzw` (the default) and `Compression.Deflate` (zlib at level 6) use the horizontal predictor, `PackBits` compresses each row on its own (as libtiff), `Uncompressed` writes the samples as they are. An image of no pixels gives a file of no strips, which TIFF readers (this one too) refuse.

Pillow 13 reads every file `encode` and `encode16` write to the same pixels, but for 16-bit gray and alpha, a mode it doesn't have (and 16-bit RGB and RGBA, which it reads at 8 bits, the high bytes); ImageMagick 6, through libtiff, reads all of them without a warning, to the same pixels where compared (gray, RGB and RGBA; checked by hand on 300×61 images of each layout, depth and compression: 32 files).

## Pitfalls

- **A file may have several pages.** `decode` gives the first.
- **JPEG-compressed TIFFs** and other rare kinds aren't supported and give an error that says so.

## See also

[[Language/Standard-library/Imageio]], [[Language/Standard-library/Image]].
