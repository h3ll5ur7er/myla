# std.image.gif

Read and write GIF pictures and animations. A GIF has at most 256 colours in each frame, so photos look poor, but every program can show it. For a single picture most programs use [[Language/Standard-library/Imageio]].

A dot that moves over a gray background:

```myla
import std.image.gif as gif
import std.image as image
from std.image.gif import Animation, Frame, Disposal
from std.image import Image8, Layout

fun main() {
    var frames: [Frame] = []
    for step in 0..3 {
        var picture: Image8 = image.new(8, 4, Layout.Rgb, 90)
        picture.set_color(2 * step, 1, image.rgb(255, 200, 0))
        frames.push(Frame { image: picture, x: 0, y: 0, delay_ms: 80, disposal: Disposal.Keep })
    }
    let film = Animation { width: 8, height: 4, loops: 0, background: image.rgb(90, 90, 90), frames: frames }
    let file = gif.encode_all(film)

    match gif.decode_all(file) {
        Ok(back) => {
            let shown = gif.composite(back)
            print(f"{shown.len()} frames, {back.frames[0].delay_ms} ms each")
            print(shown[2].color_at(4, 1))
        }
        Err(e) => print(e)
    }
}
// output:
// 3 frames, 80 ms each
// #ffc800ff
```

[TOC]

## Animations

| Function | Does |
| --- | --- |
| `decode_all(b: [uint8], max_pixels: int64 = 268435456) -> Result<Animation, ImageError>` | reads all frames; `max_pixels` counts them together |
| `composite(a: Animation) -> [Image8]` | the frames as you see them, each a full picture |
| `encode_all(a: Animation, dither: bool = true) -> [uint8]` | the bytes of a file; only what changes between frames is stored |

An `Animation` has:

| Field | Is |
| --- | --- |
| `width: int`, `height: int` | its size |
| `frames: [Frame]` | the pictures in order |
| `loops: int` | how often to repeat: 0 for ever, -1 once |
| `background: Color` | what is behind the frames |

A `Frame` has:

| Field | Is |
| --- | --- |
| `image: Image8` | the picture; often only the part that changes |
| `x: int`, `y: int` | where it goes |
| `delay_ms: int` | how long it is shown; stored in steps of 10 |
| `disposal: Disposal` | what happens to it afterwards: `Keep` (it stays), `Background` (its place is cleared), `Previous` (what was there comes back), `Unspecified` (like `Keep`) |

(`Disposal` has a number in the file: `code() -> int`, and `disposal_of(code: int) -> Disposal` for the way back.)

## Single pictures

| Function | Does |
| --- | --- |
| `decode(b: [uint8], max_pixels: int64 = 268435456) -> Result<Image8, ImageError>` | the first frame, always `Rgba` |
| `encode(img: Image8, dither: bool = true) -> [uint8]` | the bytes of a file |
| `info(b: [uint8]) -> Result<ImageInfo, ImageError>` | the size and the number of `frames`, without reading the pixels |

## Colours when writing

- Up to 256 colours in a frame are kept exactly.
- More are reduced. `dither` mixes dots of neighbouring colours, which looks better in photos; switch it off for drawings.
- A pixel is transparent or solid, nothing between: opacity below 128 becomes transparent.

A picture over 65,535 pixels wide or high, or an animation without frames, stops the program.

## Pitfalls

- **A frame often holds only what changed.** To get full pictures, use `composite`.
- **Very short delays**: players often show frames of 10 ms for 100 ms. 20 ms or more is safe.
- **Soft shadows and smooth edges** become hard, because there is no half-transparency.

## See also

[[Language/Standard-library/Imageio]], [[Language/Standard-library/Image]].
