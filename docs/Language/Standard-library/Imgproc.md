# std.image.imgproc

Change and examine pictures: resize, turn, blur, sharpen, find edges, lines and shapes, compare two pictures, find a small one in a big one. Pictures are those of [[Language/Standard-library/Image]].

```myla
import std.image as image
import std.image.imgproc as imgproc
from std.image import Image8, Layout

fun main() {
    let photo: Image8 = image.new(40, 30, Layout.Rgb, 120)
    let half = imgproc.resize(photo, 20, 15)
    print(f"{half.width} x {half.height}")
    let icon = photo |> imgproc.thumbnail(8, 8) |> imgproc.gray()
    print(f"{icon.width} x {icon.height}, {icon.layout}")
}
// output:
// 20 x 15
// 8 x 6, gray
```

The picture is always the first argument, so the functions can be chained with `|>`. Each gives a new picture and leaves the old one alone. The later sections are for recognizing things in pictures (computer vision).

[TOC]

## Resize, turn, distort

| Function | Gives |
| --- | --- |
| `resize<S: Sample>(img: Image<S>, w: int, h: int, filter: Filter = Filter.Bilinear) -> Image<S>` | the picture in a new size |
| `thumbnail<S: Sample>(img: Image<S>, max_w: int, max_h: int, filter: Filter = Filter.Area) -> Image<S>` | made smaller to fit, without distortion; never larger |
| `rotate<S: Sample>(img: Image<S>, degrees: float32, fill: Color = …, expand: bool = false) -> Image<S>` | turned counterclockwise around its centre; `expand` makes room for the corners, `fill` is their colour (transparent black unless you say so) |
| `pad<S: Sample>(img: Image<S>, top: int, right: int, bottom: int, left: int, border: Border = …) -> Image<S>` | with a margin |

For turns by 90 degrees and for cropping, use the methods of the picture itself.

The `Filter` says how new pixels are computed:

| Filter | Use it |
| --- | --- |
| `Bilinear` | for most things |
| `Area` | to make a picture much smaller |
| `Lanczos3` | for the sharpest result |
| `Bicubic` | between `Bilinear` and `Lanczos3` |
| `Nearest` | for pixel art: no new colours |

To straighten something photographed from the side, map its four corners to a rectangle:

```myla
import std.image as image
import std.image.imgproc as imgproc
from std.image import Image8, Layout
from std.linalg.vector32 import vec2

fun main() {
    let photo: Image8 = image.new(40, 40, Layout.Rgb, 90)
    let corners = [vec2(4.0, 6.0), vec2(36.0, 2.0), vec2(38.0, 36.0), vec2(2.0, 32.0)]
    let page = [vec2(0.0, 0.0), vec2(19.0, 0.0), vec2(19.0, 27.0), vec2(0.0, 27.0)]
    match imgproc.perspective_from(corners, page) {
        Some(m) => {
            let flat = imgproc.warp_perspective(photo, m, 20, 28)
            print(f"{flat.width} x {flat.height}, {flat.color_at(10, 14)}")
        }
        None => print("the corners lie on a line")
    }
}
// output:
// 20 x 28, #5a5a5aff
```

| Function | Gives |
| --- | --- |
| `perspective_from(src: [Vec2], dst: [Vec2]) -> Option<Mat3>` | the change that takes four points to four others |
| `affine_from(src: [Vec2], dst: [Vec2]) -> Option<Mat3>` | the same for three points: move, turn, scale, slant |
| `warp_perspective<S: Sample>(img: Image<S>, m: Mat3, w: int, h: int, filter: Filter = …, border: Border = …) -> Image<S>`, `warp_affine(…)` | the picture changed that way, in a new size |

`Vec2` and `Mat3` are those of `std.linalg.vector32` and `std.linalg.matrix32` ([[Language/Standard-library/Matrix]]), which also has functions for turning and scaling.

## Brightness and colour

| Function | Gives |
| --- | --- |
| `gray(img: Image8) -> Image8` | in shades of gray |
| `to_rgb(img: Image8) -> Image8` | with red, green and blue, without transparency |
| `adjust(img: Image8, brightness: float32, contrast: float32 = 1.0) -> Image8` | brighter by `brightness` (of 255); more contrast above 1 |
| `gamma(img: Image8, g: float32) -> Image8` | darker for `g` above 1, brighter below, without changing black and white |
| `invert<S: Sample>(img: Image<S>) -> Image<S>` | the negative |
| `normalize(img: Image8, lo: uint8 = 0, hi: uint8 = 255) -> Image8` | stretched so that the darkest value is `lo` and the brightest `hi` |
| `equalize(img: Image8) -> Image8` | with all brightnesses used equally often: shows details in a flat picture |
| `clahe(img: Image8, clip: float32 = 40.0, tiles: int = 8) -> Image8` | the same for each part of the picture separately |
| `lut(img: Image8, table: [uint8]) -> Image8` | each value `v` replaced by `table[v]` |
| `histogram(img: Image8, channel: int = 0) -> [int]` | how often each of the 256 values occurs |

| Function | Converts |
| --- | --- |
| `to_hsv(img: Image8) -> ImageF`, `from_hsv(f: ImageF) -> Image8` | to hue (0 to 360), saturation and value (0 to 1), and back |
| `to_linear(img: Image8) -> ImageF`, `to_srgb(f: ImageF) -> Image8` | to values proportional to light, and back; for exact mixing |
| `normalize_f(f: ImageF) -> Image8` | any float picture to 0 to 255, to look at it |

Transparency stays as it is in all of these.

## Blur and sharpen

| Function | Gives |
| --- | --- |
| `gaussian_blur<S: Sample>(img: Image<S>, sigma: float32, border: Border = …) -> Image<S>` | soft; the larger `sigma`, the softer |
| `box_blur<S: Sample>(img: Image<S>, r: int, border: Border = …) -> Image<S>` | the average over a square of `2r + 1` pixels; fast for any `r` |
| `median(img: Image8, r: int, border: Border = …) -> Image8` | removes single wrong pixels and keeps edges |
| `bilateral(img: Image8, d: int, sigma_color: float32, sigma_space: float32) -> Image8` | smooths surfaces and keeps edges; `d` is the width it looks at |
| `sharpen<S: Sample>(img: Image<S>, amount: float32 = 1.0, border: Border = …) -> Image<S>` | sharper |
| `unsharp_mask<S: Sample>(img: Image<S>, sigma: float32, amount: float32 = 1.0, threshold: float32 = 0.0) -> Image<S>` | sharper, with more control; differences below `threshold` stay |

A filter of your own is a small table of weights:

| Function | Does |
| --- | --- |
| `kernel(w: int, h: int, data: [float32]) -> Kernel` | makes one, row by row |
| `convolve<S: Sample>(img: Image<S>, k: Kernel, border: Border = …) -> Image<S>` | applies it |
| `convolve_sep<S: Sample>(img: Image<S>, kx: [float32], ky: [float32], border: Border = …) -> Image<S>` | applies one weight list along the rows, one along the columns; faster |

## Two pictures

```myla
import std.image as image
import std.image.imgproc as imgproc
from std.image import Image8, Layout

fun main() {
    let a: Image8 = image.new(20, 20, Layout.Gray, 100)
    var b = a
    b[(5, 5, 0)] = 130
    if let Ok(difference) = imgproc.abs_diff(a, b) {
        let at = imgproc.min_max(difference.map((v) => v as float32))
        print(f"largest difference {at.max} at {at.max_x}, {at.max_y}")
    }
    let small: Image8 = image.new(5, 5, Layout.Gray, 0)
    if let Err(e) = imgproc.abs_diff(a, small) { print(e) }
}
// output:
// largest difference 30 at 5, 5
// mismatch: abs_diff: 20x20 gray and 5x5 gray
```

| Function | Gives |
| --- | --- |
| `abs_diff<S: Sample>(a: Image<S>, b: Image<S>) -> Result<Image<S>, ImageError>` | the difference of each value |
| `blend<S: Sample>(a: Image<S>, b: Image<S>, alpha: float32) -> Result<Image<S>, ImageError>` | a mix: `alpha` 0 is `a`, 1 is `b` |
| `apply_mask<S: Sample>(img: Image<S>, mask: Image8) -> Result<Image<S>, ImageError>` | black where the mask is 0 |
| `mse(a, b) -> Result<float64, ImageError>` | the average squared difference, 0 for equal pictures |
| `psnr(a, b) -> Result<float64, ImageError>` | likeness in decibels; above 40 you hardly see a difference |
| `ssim(a, b) -> Result<float64, ImageError>` | likeness as people see it: 1 is equal |
| `min_max(f: ImageF, channel: int = 0) -> Extremes` | the smallest and largest value and their places: `min`, `max`, `min_x`, `min_y`, `max_x`, `max_y` |

Pictures of different sizes or layouts give `ImageError.Mismatch`.

## Find a small picture in a big one

```myla
import std.image as image
import std.image.imgproc as imgproc
from std.image import Image8, Layout

fun main() {
    var screen: Image8 = image.new(30, 20, Layout.Gray, 50)
    var button: Image8 = image.new(4, 4, Layout.Gray, 200)
    button[(1, 1, 0)] = 0
    screen.paste(button, 17, 8)
    if let Ok(scores) = imgproc.match_template(screen, button) {
        let best = imgproc.min_max(scores)
        print(f"{best.max:.2} at {best.max_x}, {best.max_y}")
    }
}
// output:
// 1.00 at 17, 8
```

`match_template<S: Sample>(img: Image<S>, t: Image<S>, method: Match = Match.Zncc) -> Result<ImageF, ImageError>` gives a score for each position. `Match.Zncc` is best at 1 and ignores brightness and contrast, `Ncc` is best at 1 too, `Ssd` is best at 0. It finds only the same size and direction; for others, see [features](#features).

## Black and white

Separate objects from the background by brightness or colour. The result has 255 for "yes" and 0 for "no", ready for the next section.

| Function | Gives |
| --- | --- |
| `threshold(img: Image8, t: uint8, mode: Threshold = Threshold.Binary, max: uint8 = 255) -> Image8` | `max` where the value is above `t`, else 0 |
| `otsu(img: Image8) -> uint8` | a good `t` for a picture with light and dark parts |
| `adaptive_threshold(img: Image8, block: int, c: float32, method: Adaptive = Adaptive.Mean) -> Image8` | compares each pixel with its surroundings (`block` pixels wide, an odd number) minus `c`; for uneven light |
| `in_range(img: Image8, lo: Color, hi: Color) -> Image8` | where the colour lies between two |

`Threshold` has also `BinaryInv` (the opposite), `Trunc` (nothing brighter than `t`), `ToZero` and `ToZeroInv` (black below, above `t`). `Adaptive.Gaussian` counts near pixels more than `Mean` does.

To clean up such a picture, grow or shrink the white parts:

| Function | Gives |
| --- | --- |
| `dilate(img: Image8, se: Element) -> Image8`, `erode(img: Image8, se: Element) -> Image8` | white parts larger, smaller |
| `morph(img: Image8, op: Morph, se: Element) -> Image8` | `Morph.Open` removes small dots, `Close` fills small holes, `Gradient` leaves the outline, `TopHat` and `BlackHat` what `Open` and `Close` removed |
| `rect(w: int, h: int) -> Element`, `cross(w, h)`, `ellipse(w, h)` | the shape and size to grow or shrink by |

## Shapes

```myla
import std.image as image
import std.image.imgproc as imgproc
from std.image import Image8, Layout

fun main() {
    var picture: Image8 = image.new(16, 10, Layout.Gray, 20)
    let square: Image8 = image.new(4, 4, Layout.Gray, 220)
    picture.paste(square, 2, 2)
    picture.paste(square, 9, 5)
    let found = imgproc.components(imgproc.threshold(picture, imgproc.otsu(picture)))
    for i in 1..found.count + 1 {
        let shape = found.stats[i]
        print(f"{shape.area} pixels at {shape.bbox.x}, {shape.bbox.y}")
    }
}
// output:
// 16 pixels at 2, 2
// 16 pixels at 9, 5
```

`components(img: Image8, connectivity: int = 8) -> Components` finds the white parts and numbers them from 1. A `Components` has the `count`, for each number a `Region` in `stats` (`area`, `bbox`, `centroid`; number 0 is the background), and for each pixel its number in `labels` (with `width` and `height`). `mask(l: int) -> Image8` shows one part alone. With `connectivity` 4, parts that touch only at a corner are separate.

For the outline of a shape, use contours:

```myla
import std.draw as draw
import std.image as image
import std.image.imgproc as imgproc
from std.draw import Paint

fun main() {
    var c = draw.blank(40, 30, image.rgb(0, 0, 0))
    c.fill_rect(5.0, 5.0, 20.0, 10.0, Paint.Solid(image.rgb(255, 255, 255)))
    for contour in imgproc.find_contours(imgproc.gray(c.image)) {
        let box = imgproc.bounding_rect(contour.points)
        let corners = imgproc.approx_poly(contour.points, 1.0)
        print(f"{box.w} x {box.h} with {corners.len()} corners")
    }
}
// output:
// 20 x 10 with 4 corners
```

`find_contours(img: Image8, mode: RetrievalMode = RetrievalMode.Tree) -> [Contour]` gives each border as a `Contour`: its `points`, whether it surrounds a `hole`, and `parent`, the number of the border around it (-1 for none). `RetrievalMode.External` gives only the outermost ones, `List` all without `parent`.

What to ask of a list of points:

| Function | Gives |
| --- | --- |
| `bounding_rect(points: [(int, int)]) -> Rect` | the upright rectangle around it |
| `min_area_rect(points) -> RotatedRect` | the smallest rectangle, turned if necessary: `center`, `size`, `angle` in degrees, and `corners() -> [Vec2]` |
| `contour_area(points, oriented: bool = false) -> float64`, `arc_length(points, closed: bool = true) -> float64` | area, length of the border; `oriented` areas are negative for outer borders |
| `approx_poly(points, epsilon: float32, closed: bool = true) -> [(int, int)]` | fewer points, at most `epsilon` away: 4 for a rectangle, 3 for a triangle |
| `convex_hull(points) -> [(int, int)]` | as if a rubber band were put around it |
| `point_in_polygon(points, p: Vec2) -> int`, `polygon_distance(points, p: Vec2) -> float64` | 1 inside, 0 on the border, -1 outside; the distance to the border, negative outside |
| `moments(points) -> Moments`, `image_moments(img: Image8, binary: bool = false) -> Moments` | numbers about position and form: the area is `m00`, the centre `m10 / m00` and `m01 / m00` |
| `hu_moments(m: Moments) -> [float64]` | seven numbers that stay the same when the shape is moved, turned or resized |

A `Moments` has the fields `m00`, `m10`, `m01`, `m20`, `m11`, `m02`, `m30`, `m21`, `m12`, `m03`, the same relative to the centre (`mu20`, `mu11`, `mu02`, `mu30`, `mu21`, `mu12`, `mu03`), and those independent of the size (`nu20`, `nu11`, `nu02`, `nu30`, `nu21`, `nu12`, `nu03`).

Other ways to separate areas:

| Function | Gives |
| --- | --- |
| `flood_fill(img: Image8, x: int, y: int, value: Color, tolerance: int = 0, connectivity: int = 4) -> Image8` | the area of similar colour around a point filled, like the paint bucket of a drawing program |
| `watershed(img: Image8, markers: [int32]) -> [int32]` | grows the areas you marked with numbers until they meet; -1 at the borders |
| `distance_transform(img: Image8) -> ImageF` | for each white pixel, how far the next black one is |

## Edges, lines, circles

| Function | Finds |
| --- | --- |
| `canny(img: Image8, low: float32, high: float32) -> Image8` | edges, as thin white lines. Blur first. Larger numbers give fewer edges |
| `hough_segments(img: Image8, rho: float32, theta: float32, threshold: int, min_length: int, max_gap: int, seed: uint64 = 1) -> [Segment]` | pieces of straight lines in an edge picture: `x0`, `y0`, `x1`, `y1` |
| `hough_lines(img: Image8, rho: float32, theta: float32, threshold: int) -> [Line]` | endless straight lines: the distance `rho` from the corner, the angle `theta`, the `votes` |
| `hough_circles(img: Image8, min_radius: int, max_radius: int, min_dist: float32, canny_high: float32 = 100.0, threshold: int = 20, support: float32 = 0.3) -> [Circle]` | circles: `center`, `radius`, `votes` |

`rho` and `theta` are the steps to try: 1 pixel and one degree (`1.0.to_radians()`) are usual. `threshold` is how many pixels must agree. The strongest result comes first.

The brightness change itself, as an `ImageF` with signs:

| Function | Gives |
| --- | --- |
| `sobel<S: Sample>(img: Image<S>, dx: int, dy: int, size: int = 3, border: Border = …) -> ImageF` | the change to the right (`dx` 1, `dy` 0) or down (0, 1); `size` 1, 3, 5 or 7 |
| `scharr<S: Sample>(img: Image<S>, dx: int, dy: int, border: Border = …) -> ImageF` | the same, more exact in direction |
| `laplacian<S: Sample>(img: Image<S>, size: int = 1, border: Border = …) -> ImageF` | how much a pixel differs from its neighbours |
| `gradients<S: Sample>(img: Image<S>, border: Border = …) -> (ImageF, ImageF)` | strength and direction (in radians) of the change |

## Features

A *feature* is a place that can be recognized again, usually a corner. With features you find an object that is turned or has another size, or join photos to a panorama: find features in both pictures, match them, and compute the change between them.

```myla fragment
let a = imgproc.orb(first)
let b = imgproc.orb(second)
let pairs = imgproc.match_features(a, b)
let from_points = pairs.map((p) => a[p.a].keypoint.pt)
let to_points = pairs.map((p) => b[p.b].keypoint.pt)
if let Some((m, good)) = imgproc.find_homography(from_points, to_points) {
    let aligned = imgproc.warp_perspective(first, m, second.width, second.height)
}
```

| Function | Gives |
| --- | --- |
| `orb(img: Image8, n: int = 500) -> [Feature]` | up to `n` features, each with a `keypoint` and a `descriptor` to compare it by |
| `match_features(a: [Feature], b: [Feature], cross_check: bool = true) -> [FeatureMatch]` | which belong together: the positions `a` and `b` in the lists, and the `distance` (0 is equal) |
| `hamming(a: [uint64], b: [uint64]) -> int` | the distance of two descriptors |
| `find_homography(src: [Vec2], dst: [Vec2], threshold: float32 = 3.0, seed: uint64 = 1, max_iters: int = 2000) -> Option<(Mat3, [bool])>` | the change from one set of points to the other, ignoring wrong pairs, and which pairs were good |
| `find_affine(src, dst, threshold: float32 = 3.0, seed: uint64 = 1, max_iters: int = 2000) -> Option<(Mat3, [bool])>` | the same without perspective |
| `optical_flow(prev: Image8, next: Image8, points: [Vec2], window: int = 21, levels: int = 3) -> Result<[(Vec2, bool)], ImageError>` | where points went from one frame of a video to the next, and whether each was found |

Corners only:

| Function | Gives |
| --- | --- |
| `good_features<S: Sample>(img: Image<S>, max_corners: int, quality: float32 = 0.01, min_distance: float32 = 10.0, block: int = 3) -> [Vec2]` | the clearest corners, good for `optical_flow` |
| `fast(img: Image8, threshold: int, nms: bool = true) -> [Keypoint]` | corners, found very quickly; `nms` keeps only the best of neighbours |
| `harris<S: Sample>(img: Image<S>, block: int = 3, k: float32 = 0.04, border: Border = …) -> ImageF` | for each pixel, how much it is a corner |

A `Keypoint` has `pt` (its place), `score`, `angle` and `octave`.

## Building blocks

| Function | Gives |
| --- | --- |
| `integral<S: Sample>(img: Image<S>, channel: int = 0) -> Integral` | a table with which `sum(r: Rect) -> float64` gives the sum over any rectangle at once (`sums` holds the table) |
| `pyr_down<S: Sample>(img: Image<S>, border: Border = …) -> Image<S>`, `pyr_up(…)` | half, double the size, smoothed |

## At the border

A filter looks at neighbours that don't exist at the edge of the picture. `Border` says what to take instead. For a row `abcdefgh`:

| Border | Continues with |
| --- | --- |
| `Reflect101`, the default of the filters | `dcb` before `abcdefgh`, `gfe` after it |
| `Reflect` | `cba`, `hgf` |
| `Replicate` | `aaa`, `hhh` |
| `Wrap` | `fgh`, `abc` |
| `Constant(v)`, the default of `pad` and the warps with 0 | the value `v` |

## Pitfalls

- **Many functions want a gray or black-and-white picture.** Use `gray` and `threshold` first.
- **Making a picture smaller** needs a good filter: `Area` or `Lanczos3`, not `Nearest`.
- **Transparent edges get a dark or coloured rim** when you resize. Use `img.premultiplied()` before and `unpremultiplied()` after.
- **A wrong argument stops the program**, for example an even `block`. Pictures that don't fit together give an `Err`.
- **Interpreted programs are slow** at this. Build them.

## See also

[[Language/Standard-library/Image]], [[Language/Standard-library/Imageio]], [[Language/Standard-library/Draw]].
