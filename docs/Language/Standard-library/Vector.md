# std.linalg.vector

Vectors for geometry, physics and graphics: several numbers that belong together, such as a position, a speed or a colour. `Vec2`, `Vec3` and `Vec4` have two to four of them, `Vector` any number.

```myla
from std.linalg.vector import vec2

fun main() {
    var position = vec2(0.0, 10.0)
    let speed = vec2(3.0, 4.0)
    for second in 1..4 { position += speed }
    print(position)
    print(speed.length())
}
// output:
// (9, 22)
// 5
```

`std.linalg.vector` calculates in `float64`. `std.linalg.vector32` has the same names in `float32`, the format of graphics cards.

[TOC]

## Make one

| Function | Gives |
| --- | --- |
| `vec2(x, y)`, `vec3(x, y, z)`, `vec4(x, y, z, w)` | a vector from its parts |
| `splat2(s)`, `splat3(s)`, `splat4(s)` | all parts the same |
| `Vec3.zero()`, `Vec3.one()` | all 0, all 1; for `Vec2` and `Vec4` too |
| `vector(xs: [float64]) -> Vector` | a vector of any length |
| `zeros(n: int) -> Vector`, `filled(n: int, v: float64) -> Vector` | `n` times 0, `n` times `v` |

The parts are the fields `x`, `y`, `z` and `w`, or `v[0]`, `v[1]` and so on. In a `var`, both can be changed.

## Calculate

| Operation | Does |
| --- | --- |
| `a + b`, `a - b`, `-a` | adds, subtracts, turns around |
| `a * 2.0`, `2.0 * a`, `a / 2.0` | makes longer or shorter |
| `a * b`, `a / b` | multiplies, divides each part with the same part of the other |
| `+=`, `-=`, `*=`, `/=` | the same, stored |

| Method | Gives |
| --- | --- |
| `length()`, `length_squared()` | how long it is; the square of that, which is faster |
| `distance(o)`, `distance_squared(o)` | how far two points are apart |
| `normalized()` | the same direction with length 1 |
| `try_normalized() -> Option` | the same, `None` for a vector of length 0 |
| `dot(o)` | the dot product: 0 for a right angle, positive for similar directions |
| `angle_between(o)` | the angle, in radians |
| `lerp(o, t)` | a point on the way to `o`: `t` 0 is here, 1 is there |
| `reflect(normal)` | bounced off a surface with this normal |
| `project_onto(o)` | its shadow on the direction `o` |
| `min(o)`, `max(o)`, `abs()` | part by part |
| `min_element()`, `max_element()` | the smallest, the largest part |
| `to_list()`, `to_f32()` | as a list; for `std.linalg.vector32` (there it is `to_f64()`) |

```myla
from std.linalg.vector import vec3

fun main() {
    let right = vec3(1.0, 0.0, 0.0)
    let up = vec3(0.0, 1.0, 0.0)
    print(right.dot(up))
    print(right.cross(up))
    print(vec3(0.0, 3.0, 4.0).normalized())
}
// output:
// 0
// (0, 0, 1)
// (0, 0.6, 0.8)
```

Only for some sizes:

| Method | Gives |
| --- | --- |
| `Vec3`: `cross(o)` | a vector at right angles to both |
| `Vec2`: `perp()`, `perp_dot(o)` | turned left by 90 degrees; the cross product of two flat vectors, a number |
| `Vec2`: `extend(z)`, `Vec3`: `extend(w)` | with one more part |
| `Vec3`: `truncate()`, `Vec4`: `truncate()` | without the last part |
| `Vector`: `len()`, `sum()`, `map(f)` | how many parts; their sum; each changed by `f` |

A `Vector` has the operators, `dot`, `length`, `normalized`, `distance`, `to_list` and `to_f32`. Its parts are in the field `data`. Two vectors of different lengths can't be combined: `vector lengths differ: 2 and 3`.

## Print, compare, JSON

A vector prints as `(1, 2, 3)`. A format applies to each part: `f"{v:.2}"` gives `(1.00, 2.00, 3.00)`. Vectors can be compared with `==` and used as map keys.

In JSON, a vector is a list of numbers, so a struct with `#derive(Json)` can have vectors as fields:

```myla
import std.data.json as json
from std.linalg.vector import Vec3, vec3

fun main() {
    print(json.encode(vec3(1.0, 2.5, -3.0)))
    match json.decode<Vec3>("[1, 2]") {
        Ok(v) => print(v)
        Err(e) => print(e)
    }
}
// output:
// [1.0,2.5,-3.0]
// $: expected an array of 3 numbers for 'Vec3', found an array of 2 items
```

## Pitfalls

- **`v * 2`** is an error: write `v * 2.0`.
- **`a * b` multiplies part by part.** For the dot product write `a.dot(b)`, for the cross product `a.cross(b)`.
- **`normalized()` of a vector of length 0** is NaN. `try_normalized()` gives an `Option`.
- **`vec3(1, 2, 3)`**: the numbers are floats, `vec3(1.0, 2.0, 3.0)`.

## See also

[[Language/Standard-library/Matrix]], [[Language/Standard-library/Quaternion]], [[Language/Standard-library/Math]].
