# std.vector

Vectors for geometry, physics and graphics. `Vec2`, `Vec3` and `Vec4` have two to four components, `Vector` any number. `std.vector` works in `float64`, `std.vector32` in `float32`, with the same names.

- `Vec2`, `Vec3`, `Vec4` have the fields `x`, `y`, `z`, `w`. Make one with `vec2(x, y)`, `vec3(x, y, z)`, `vec4(x, y, z, w)`, with `splat3(s)` (all the same), `Vec3.zero()` or `Vec3.one()`.
- Make a `Vector` with `vector([…])`, `zeros(n)` or `filled(n, v)`. Its operators need two of the same length: `vector lengths differ: 2 and 3`.

```myla
from std.vector import Vec3, vec3

fun main() {
    let a = vec3(1.0, 2.0, 2.0)
    let b = vec3(0.0, 1.0, 0.0)
    print(a.length())
    print(a + b * 2.0)
    print(2.0 * a - a / 2.0)
    print(a.cross(b))
    print(a.dot(b))
    var p = Vec3.zero()
    p[1] = 5.0
    p += a
    print(p)
    print(vec3(3.0, 4.0, 0.0).normalized())
}
// output:
// 3
// (1, 4, 2)
// (1.5, 3, 3)
// (-2, 0, 1)
// 2
// (1, 7, 2)
// (0.6, 0.8, 0)
```

| Group | |
| --- | --- |
| Operators | `+ - * /` between two vectors by component, `v * s`, `s * v`, `v / s`, `-v`, `v[i]`, `v[i] = s`, and the compound forms |
| Measures | `dot`, `length` (of a vector whose squares would over- or underflow, the vector scaled by its largest component first: `(1e200, 1e200, 0)` has one), `length_squared`, `distance`, `distance_squared`, `angle_between` (radians), `min_element`, `max_element` |
| New vectors | `normalized` (NaN for a zero vector), `try_normalized` (an `Option`), `lerp(o, t)`, `min`, `max`, `abs`, `reflect(normal)`, `project_onto(o)` |
| By size | `Vec2`: `perp` (a quarter turn left), `perp_dot`, `extend(z)`; `Vec3`: `cross`, `extend(w)`, `truncate`; `Vec4`: `truncate` |
| Other | `to_list()`, `to_f32()` (`to_f64()` in std.vector32); `Vector`: `len`, `sum`, `map(f)`, `dot`, `length`, `normalized`, `distance` |

Vectors are `Eq` and `Hash` (map keys) and print as `(1, 2, 3)`, a `Vector` as `[1, 2, 3]`.

## JSON

Vectors are JSON arrays, as glTF writes them: a `Vec3` is `[1.0, 2.0, 3.0]`, a `Vector` the array of its elements. So a `#derive(Json)` struct with a `Vec3` field reads a document's `"translation": [1, 2, 3]`. An array of another length, or an element that isn't a number, is an error with its path ([[Language/Standard-library/Json]]); a `null` reads as NaN, which std.json writes as `null`, as JavaScript does. A vector prints as `(1, 2, 3)`, a spec applied to each component (`f"{v:.2}"` is `(1.00, 2.00, 3.00)`); a `Vector`'s index outside it is a runtime error that names both (`index 5 out of range for a vector of 2`).

```myla
import std.json as json
from std.vector import Vec3, vec3

fun main() {
    print(json.encode(vec3(1.0, 2.5, -3.0)))
    for text in ["[1, 2, 3]", "[1, 2]", "[1, 2, \"x\"]"] {
        match json.decode<Vec3>(text) {
            Ok(v) => print(v)
            Err(e) => print(f"{e}")
        }
    }
}
// output:
// [1.0,2.5,-3.0]
// (1, 2, 3)
// $: expected an array of 3 numbers for 'Vec3', found an array of 2 items
// $[2]: expected a number, found a string
```

## Pitfalls

- **`v * 2`** is an error: write `v * 2.0`.
- **`a * b` multiplies component by component.** For the dot product write `a.dot(b)`, for the cross product `a.cross(b)`.
- **`normalized()` of a zero vector** is NaN. `try_normalized()` gives an `Option`.
- **`vec3(1, 2, 3)`**: the numbers are floats, `vec3(1.0, 2.0, 3.0)`.

## See also

[[Language/Standard-library/Matrix]], [[Language/Standard-library/Quaternion]], [[Language/Standard-library/Math]].
