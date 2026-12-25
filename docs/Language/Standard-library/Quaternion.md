# std.linalg.quaternion

A quaternion describes a rotation in space. Use one to turn 3D objects, to combine turns, and to move smoothly from one direction to another. You needn't know the mathematics behind it.

```myla
from std.linalg.vector import vec3
from std.linalg.quaternion import from_axis_angle

fun main() {
    let turn = from_axis_angle(vec3(0.0, 0.0, 1.0), 90.0.to_radians())
    print(f"{turn * vec3(1.0, 0.0, 0.0):.1}")
}
// output:
// (0.0, 1.0, 0.0)
```

`std.linalg.quaternion` calculates in `float64`, `std.linalg.quaternion32` has the same names in `float32`.

[TOC]

## Make one

Angles are in radians: `90.0.to_radians()`.

| Function | Gives |
| --- | --- |
| `from_axis_angle(axis: Vec3, angle) -> Quat` | a turn around an axis of length 1 |
| `from_rotation_x(angle)`, `from_rotation_y(angle)`, `from_rotation_z(angle)` | a turn around one of the three axes |
| `from_euler_xyz(x, y, z) -> Quat` | three turns, around x, then y, then z |
| `Quat.identity()` | no turn |
| `quat(x, y, z, w) -> Quat` | from its four numbers, which are also the fields |

## Use it

| Operation or method | Does |
| --- | --- |
| `q * v` | turns the vector `v` |
| `a * b` | one turn that does `b` first, then `a` |
| `inverse()`, `conjugate()` | the turn back |
| `slerp(end: Quat, t) -> Quat` | a turn on the way to `end`: `t` 0 is here, 1 is there |
| `to_axis_angle() -> (Vec3, float64)` | the axis and the angle |
| `to_mat3() -> Mat3`, `to_mat4() -> Mat4` | the same turn as a [[Language/Standard-library/Matrix]] |
| `normalized()`, `length()`, `length_squared()`, `dot(o)` | with length 1; its length; the square of it; the dot product |
| `to_f32()` | for `std.linalg.quaternion32` (there it is `to_f64()`) |
| `a + b`, `a - b`, `-a`, `q * 2.0`, `2.0 * q` | number by number; rarely needed |

Halfway between two directions:

```myla
from std.linalg.vector import vec3
from std.linalg.quaternion import Quat, from_rotation_z

fun main() {
    let start = Quat.identity()
    let end = from_rotation_z(90.0.to_radians())
    let (axis, angle) = start.slerp(end, 0.5).to_axis_angle()
    print(f"{angle.to_degrees():.1} degrees around {axis:.0}")
}
// output:
// 45.0 degrees around (0, 0, 1)
```

A quaternion prints as `(x, y, z, w)`. In JSON it is a list of four numbers.

## Pitfalls

- **Angles are in radians.**
- **`quat(…)`** doesn't check that its length is 1, and neither does reading one from JSON. Call `normalized()`.
- **The order matters**: `a * b` and `b * a` are different turns.

## See also

[[Language/Standard-library/Matrix]], [[Language/Standard-library/Vector]].
