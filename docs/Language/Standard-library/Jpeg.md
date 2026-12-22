# std.jpeg

Read and write JPEG, the usual format for photos. It makes small files by leaving out what the eye hardly notices, so each time you save, a little is lost. For loading and saving, most programs use [[Language/Standard-library/Imageio]]; this module gives you the quality setting and the metadata: the camera's data (EXIF), the orientation, the colour profile.

```myla
import std.jpeg as jpeg
import std.encoding as encoding

fun main() {
    // an 8x8 gray JPEG by Pillow: 72x96 dpi, EXIF orientation 6
    var b = encoding.hex_decode("ffd8ffe000104a46494600010101004800600000ffe100224578696600004d4d002a00000008000101120003000000010006000000000000ffe200244943435f50524f46494c450001016e6f74207265616c6c7920612070726f66696c65ffdb004300080606070605080707070909080a0c140d0c0b0b0c1912130f141d1a1f1e1d1a1c1c20242e2720222c231c1c2837292c30313434341f27393d38323c2e333432ffc0000b080008000801011100ffc40014000100000000000000000000000000000001ffc400171000030100000000000000000000000000001764a2ffda0008010100003f001212e4ffd9").unwrap_or([])
    match jpeg.info(b) {
        Ok(i) => print(f"{i.width}x{i.height} {i.layout}, {i.bit_depth} bits")
        Err(e) => print(f"error: {e}")
    }
    match jpeg.decode_with_meta(b) {
        Ok((img, m)) => {
            var row = ""
            for v in img.row(0) {
                row = row + f" {v}"
            }
            print(f"first row:{row}")
            print(f"{m.density_x}x{m.density_y} dpi, orientation {m.orientation}, ICC profile of {m.icc.len()} bytes")
            let shown = jpeg.apply_orientation(img, m.orientation)
            print(f"shown upright: first row {shown.row(0)[0]} {shown.row(0)[1]} ...")
        }
        Err(e) => print(f"error: {e}")
    }
    print(jpeg.orientation(b))

    // the frame header changed to SOF9, arithmetic coding
    b[164] = 0xC9u8
    match jpeg.decode(b) {
        Ok(_) => print("decoded")
        Err(e) => print(f"error: {e}")
    }
}
// output:
// 8x8 gray, 8 bits
// first row: 0 0 0 0 0 0 0 0
// 72x96 dpi, orientation 6, ICC profile of 20 bytes
// shown upright: first row 255 218 ...
// 6
// error: unsupported: arithmetic coding
```

## Functions

| Function | Result |
| --- | --- |
| `info(b: [uint8]) -> Result<ImageInfo, ImageError>` | The size and layout from the frame header, without decoding: `Gray` for one component, `Rgb` for three or four; `bit_depth` 8, `frames` 1, `format` `"jpeg"` |
| `decode(b: [uint8], max_pixels: int64 = image.MAX_PIXELS) -> Result<Image8, ImageError>` | The pixels as stored, `Gray` or `Rgb` (CMYK and YCCK converted); an image of more than `max_pixels` pixels is `TooLarge` before anything is allocated |
| `decode_with_meta(b: [uint8], max_pixels: int64 = image.MAX_PIXELS) -> Result<(Image8, JpegMeta), ImageError>` | `decode`, and what the file says beside the pixels |
| `orientation(b: [uint8]) -> int` | EXIF's orientation, 1 to 8, from the markers before the first scan (nothing decoded); 1 if there is none or it is broken |
| `apply_orientation<S: Sample>(img: Image<S>, o: int) -> Image<S>` | `img` turned as orientation `o` says, so it shows upright, as Pillow's `ImageOps.exif_transpose`: 2 mirrored (`flip_h`), 3 half a turn, 4 flipped (`flip_v`), 5 `transpose`, 6 a quarter clockwise (`rotate90`), 7 transverse, 8 a quarter counter-clockwise (`rotate270`); 1 and anything else unchanged |
| `encode(img: Image8, quality: int = 85, subsampling: Subsampling = Subsampling.S420) -> [uint8]` | `img` as a baseline JFIF file ([Encoding](#encoding)): gray and gray + alpha as one component, RGB and RGBA as YCbCr with the chroma sampled as `subsampling` says, alpha dropped; `quality` clamped to 1 to 100. No bytes (`[]`) for an image JPEG can't hold, with a side of 0 or more than 65,535, or whose `data` doesn't fit its size |

`decode` gives the pixels as the file stores them, as Pillow's `Image.open` does; a viewer turns them first, `apply_orientation(img, meta.orientation)` (std.imageio's `load` will do that).

```myla fragment
pub struct JpegMeta {
    jfif: bool,             // a JFIF APP0 segment
    density_unit: int,      // its unit: 0 an aspect ratio only, 1 dots per inch, 2 per centimetre
    density_x: int,
    density_y: int,
    exif: [uint8],          // APP1 "Exif": the TIFF data after "Exif\0\0", empty if none
    orientation: int,       // EXIF's 0x0112 in IFD0, 1 to 8, 1 if none
    icc: [uint8],           // APP2 "ICC_PROFILE": the chunks joined in order; empty if none or one is missing
    adobe_transform: int,   // APP14 "Adobe": 0 none (RGB, CMYK), 1 YCbCr, 2 YCCK; -1 without it
    progressive: bool,      // SOF2
    components: int,        // 1, 3 or 4, as stored
}
```

## What it reads

- **Frames:** SOF0 (baseline), SOF1 (extended sequential, Huffman tables 0 to 3) and SOF2 (progressive), 8-bit samples, 1, 3 or 4 components, sampling factors 1 to 4 that divide the largest (4:4:4, 4:2:2, 4:2:0, 4:4:0, 4:1:1 and the rest libjpeg reads), interleaved scans of up to 10 blocks an MCU and scans of one component.
- **Tables:** DQT of 8 and 16 bits; DHT, with libjpeg's checks (at most 256 codes, codes that fit their lengths, none all ones, DC symbols up to 15); libjpeg-turbo's default tables (Annex K's) where a file defines none, as Motion JPEG frames do. A component takes its quantisation table at its first scan, as libjpeg latches it.
- **Progressive scans:** spectral selection and successive approximation, DC and AC, first scans and refinements, end-of-band runs, with libjpeg's checks of each scan's band and bits.
- **Restart intervals** (DRI and RST0 to RST7), in sequential and progressive scans.
- **Markers** between segments: bytes that aren't one skipped, fill bytes, COM, DNL and the other APPn segments ignored. Every segment's length is checked against the data before it is read.
- **Not read:** arithmetic coding (SOF9 to SOF15 but SOF12), lossless JPEG (SOF3), hierarchical JPEG (SOF5 to SOF7, DHP, EXP) and 12-bit samples are `Unsupported(name)`; a frame of 2 or more than 4 components, or a height of 0 (DNL), `Unsupported` too.

A scan whose data ends early, or a file without EOI, is decoded as libjpeg decodes it (jdhuff.c, jdphuff.c; it warns, and Pillow then raises unless `LOAD_TRUNCATED_IMAGES`): the MCU in which the data runs out as if zero bits followed, the rest of the restart interval (or of the scan) left as it is, so gray in a sequential scan, and decoding goes on at the next restart marker. A restart marker out of turn is resynchronised as `jpeg_resync_to_restart` does: one of the next two RSTn means intervals were lost (an interval without data), an earlier one is skipped. A component that no scan reaches is gray (128), as libjpeg's IDCT of zero coefficients gives. A file cut before its first scan is `Truncated`. Two differences remain with Pillow on broken files: a bit pattern that is no Huffman code is `Corrupt` (libjpeg warns and takes it as symbol 0), and libjpeg-turbo's SIMD IDCT computes in 16 bits, so wild coefficients that garbage decodes to wrap there and not here (with `JSIMD_FORCENONE=1` Pillow gives this decoder's pixels).

## Errors

`ImageError` ([[Language/Standard-library/Image#Errors]]): `Truncated` (the data ends before the first scan, or inside a segment), `BadSignature` (no SOI), `Unsupported(name)`, `Corrupt(what)` (a bad length, table, frame or scan header, a Huffman code that isn't one, a component or table the scan names that isn't there), `TooLarge(pixels)`. Input is untrusted: every offset and index is checked, so a broken file is an `Err` or an image, never a runtime error.

## Encoding

```myla
import std.jpeg as jpeg
from std.jpeg import Subsampling
import std.image as image
from std.image import Layout
import std.imgproc as imgproc

fun main() {
    // a 24x16 picture: red rising to the right, blue downwards
    var img = image.new(24, 16, Layout.Rgb, 80u8)
    for y in 0..16 {
        for x in 0..24 {
            img[(x, y, 0)] = (x * 10) as uint8
            img[(x, y, 2)] = (y * 15) as uint8
        }
    }
    for s in [Subsampling.S444, Subsampling.S420] {
        let b = jpeg.encode(img, 90, s)
        let back = jpeg.decode(b).unwrap_or(img)
        let p = imgproc.psnr(img, back).unwrap_or(0.0)
        let name = if s == Subsampling.S444 { "4:4:4" } else { "4:2:0" }
        print(f"quality 90, {name}: {b.len()} bytes, PSNR {p:.1} dB")
    }
    // gray (and gray + alpha) is one component; quality 85, 4:2:0 by default
    let g = jpeg.encode(img.convert(Layout.Gray))
    match jpeg.info(g) {
        Ok(i) => print(f"{g.len()} bytes: {i.width}x{i.height} {i.layout}")
        Err(e) => print(f"error: {e}")
    }
    // what JPEG can't hold gives no bytes
    print(jpeg.encode(image.new(70000, 1, Layout.Gray, 0u8)).len())
}
// output:
// quality 90, 4:4:4: 731 bytes, PSNR 46.3 dB
// quality 90, 4:2:0: 696 bytes, PSNR 40.4 dB
// 364 bytes: 24x16 gray
// 0
```

```myla fragment
#derive(Eq)
pub enum Subsampling {
    S444    // Cb and Cr at every pixel
    S422    // at every other column (the MCU 16x8)
    S420    // at every other column of every other row (16x16)
}
```

The file is an ordinary baseline JPEG that every program reads. An alpha channel is left out, and a gray picture stays gray.

## Pitfalls

- **A photo that lies on its side**: cameras store the orientation beside the pixels. Use `apply_orientation`; `imageio.load` does it for you.
- **No transparency**: a picture with an alpha channel loses it.
- **Text and drawings** get smudges. Use PNG.
- **`quality` is from 1 to 100**; 75 to 90 is usual.

## See also

[[Language/Standard-library/Imageio]], [[Language/Standard-library/Image]], [[Language/Standard-library/Png]].
