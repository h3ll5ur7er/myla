# std.quaternion

A quaternion describes a rotation in space. Use one to turn 3D objects, to combine turns, and to move smoothly from one direction to another. `std.quaternion` works in `float64`, `std.quaternion32` in `float32`, with the same names.

| Make one with | |
| --- | --- |
| `from_axis_angle(axis, angle)` | a turn around an axis of length 1, in radians |
| `from_rotation_x(angle)`, `from_rotation_y(angle)`, `from_rotation_z(angle)` | a turn around one of the axes |
| `from_euler_xyz(x, y, z)` | three turns: around x, then y, then z |
| `Quat.identity()` | no turn |
| `quat(x, y, z, w)` | from its parts, which are also the fields |

`q * v` turns the vector `v`. `a * b` is one turn that does `b` first, then `a`.

```myla
import std.float as float
from std.vector import vec3
from std.quaternion import Quat, from_axis_angle

fun main() {
    let q = from_axis_angle(vec3(0.0, 0.0, 1.0), float.PI / 2.0)
    let v = q * vec3(1.0, 0.0, 0.0)
    print(f"{v.x.round()} {v.y.round()} {v.z}")
    let half = Quat.identity().slerp(q, 0.5)
    let w = half * vec3(1.0, 0.0, 0.0)
    print((w.x - (float.PI / 4.0).cos()).abs() < 1e-12)
    let (axis, angle) = q.to_axis_angle()
    print(f"{axis.z} {(angle - float.PI / 2.0).abs() < 1e-12}")
}
// output:
// 0 1 0
// true
// 1 true
```

Methods: `dot`, `length`, `length_squared`, `normalized`, `conjugate`, `inverse`, `slerp(end, t)` (the shorter arc, at a constant angular speed), `to_mat3`, `to_mat4`, `to_axis_angle`, `to_f32`; operators `*` (by a quaternion, a `Vec3`, a scalar), `s * q`, `+`, `-`, `-q`. The rotation methods expect a unit quaternion, which every constructor but `quat` gives. `length` and `normalized` scale a quaternion whose squares would over- or underflow first, and a quaternion prints as `(x, y, z, w)`, a spec applied to each component.

A quaternion is the JSON array `[x, y, z, w]`, as glTF writes a node's `"rotation"` ([[Language/Standard-library/Matrix#json]]); a decoded one isn't normalized.

## Pitfalls

- **Angles are in radians**: `90.0.to_radians()`.
- **`quat(…)`** doesn't check that its length is 1. Call `normalized()` when you made it by hand or read it from a file.
- **The order matters**: `a * b` and `b * a` are different turns.

## See also

[[Language/Standard-library/Matrix]], [[Language/Standard-library/Vector]].
