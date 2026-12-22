# std.matrix

Matrices for graphics and calculations: move, turn, scale and project points, multiply, invert. `Mat2`, `Mat3` and `Mat4` are square and of fixed size, `Matrix` has any shape. `std.matrix` works in `float64`, `std.matrix32` in `float32`, with the same names.

- `mat3(c0, c1, c2)` makes one from its columns, `mat3_from_rows(r0, r1, r2)` from its rows; the same for 2 and 4. `Mat3.identity()` changes nothing, `Mat3.zero()` is all zeros.
- The columns are the fields `x_axis`, `y_axis`, `z_axis`, `w_axis`; `m[(row, col)]` is one element, `m[i]` a column.
- `m * v` applies the matrix to a vector.

```myla
import std.float as float
from std.vector import Vec3, vec3
from std.matrix import Mat4, translation, rotation_z, scaling

fun main() {
    let m = translation(vec3(1.0, 0.0, 0.0)) * rotation_z(float.PI / 2.0) * scaling(vec3(2.0, 2.0, 2.0))
    let p = m.transform_point3(vec3(1.0, 0.0, 0.0))
    print(f"{p.x.round()} {p.y.round()} {p.z}")
    print(m.determinant().round())
    match m.inverse() {
        Some(inv) => print((inv * m).to_list().len()),
        None => print("singular"),
    }
    var e = Mat4.identity()
    e[(0, 3)] = 5.0
    print(e.transform_point3(Vec3.zero()))
}
// output:
// 1 2 0
// 8
// 16
// (5, 0, 0)
```

| Group | |
| --- | --- |
| Operators | `a * b`, `m * v`, `m * s`, `s * m`, `+`, `-`, `-m`, `m[(r, c)]`, `m[(r, c)] = s`, `m[i]`, `m[i] = col` |
| Methods | `col(i)`, `row(i)` (outside the matrix a runtime error that names both: `row 2 out of range for a Mat2`), `transpose`, `determinant`, `inverse` (an `Option`, below), `trace`, `to_list` (column by column, as a GPU takes them), `to_matrix`, `to_f32`, `is_finite` |
| `Mat3` | `to_mat4`; as a 2D affine transform, `transform_point2`, `transform_vector2` |
| `Mat4` | `upper_left` (the 3x3 part), `transform_point3` (with the translation, no divide), `transform_vector3`, `project_point3` (divided by `w`) |
| 2D | `rotation2(angle) -> Mat2`; `translation2d(v)`, `rotation2d(angle)`, `scaling2d(v)` give affine `Mat3`s |
| 3D | `translation(v)`, `scaling(v)`, `rotation_x/y/z(angle)`, `rotation_axis(axis, angle)`, `look_at_rh(eye, center, up)` |
| Projections | `perspective_rh_gl(fov_y, aspect, near, far)` and `orthographic_rh_gl(l, r, b, t, n, f)` (depth to OpenGL's -1..1), `perspective_rh` and `orthographic_rh` (0..1: Vulkan, Metal, Direct3D, WebGPU) |
| `Matrix` | `matrix(rows, cols, data)`, `from_rows([[…]])`, `zero_matrix(r, c)`, `identity(n)`; `*` by a `Matrix`, a `Vector` or a scalar, `+`, `-`, `m[(r, c)]`, `row`, `col`, `transpose`, `determinant`, `inverse` (Gauss-Jordan with partial pivoting, None only for a pivot of 0, as LAPACK's `getrf` says a matrix is singular) |

Angles are in radians, rotations counterclockwise looking at the origin from the axis' positive side. Matrices are `Eq` and `Hash`, and print by rows: `[(1, 0), (0, 1)]` (a `Matrix`, `[[1, 0], [0, 1]]`).

## JSON

`MatN.inverse` is the adjugate over the determinant, `None` when the determinant is 0 or the inverse isn't finite: an exactly singular matrix of small integers has a determinant of exactly 0, which elimination, whose pivots round, didn't see (a `Mat4` of rank 3 got elements of -4.5e15). Where the determinant under- or overflows, the matrix is first scaled by a power of two that brings its largest element near 1, so the identity times 1e-200 has its inverse; a `std.matrix32` matrix is inverted in float64. A matrix singular only by its elements' rounding may still get one of huge elements, as in every library that inverts by the determinant (glam) or by its pivots (LAPACK).

A `Matrix`'s shape is counted in int64: `matrix`, `zero_matrix`, `identity` and `*` give a runtime error for a shape past what a list holds (`a 65536x65536 matrix takes 4294967296 elements, more than a list holds`), and JSON's an error at `$.data`. Matrices print by rows, a spec applied to each element (`f"{m:.1}"`).

A matrix is the JSON array of its elements column by column, as glTF writes a node's `"matrix"`: a `Mat4` is 16 numbers, the translation in the 13th to 15th. A `Matrix` is `{"rows": 2, "cols": 3, "data": […]}`, its data column by column too; data that doesn't fit the shape is an error at `$.data`.

```myla
import std.json as json
from std.vector import Vec3, vec3
from std.matrix import Mat4, translation
from std.quaternion import Quat, quat

#derive(Json)
struct Node {
    name: str,
    translation: Vec3,
    rotation: Quat,
    matrix: Mat4,
}

fun main() {
    let node = Node { name: "box", translation: vec3(1.0, 2.0, 3.0), rotation: quat(0.0, 0.0, 0.0, 1.0), matrix: translation(vec3(7.0, 8.0, 9.0)) }
    let text = json.encode(node)
    print(text)
    match json.decode<Node>(text) {
        Ok(back) => print(back.matrix == node.matrix)
        Err(e) => print(f"{e}")
    }
}
// output:
// {"name":"box","translation":[1.0,2.0,3.0],"rotation":[0.0,0.0,0.0,1.0],"matrix":[1.0,0.0,0.0,0.0,0.0,1.0,0.0,0.0,0.0,0.0,1.0,0.0,7.0,8.0,9.0,1.0]}
// true
```

## Pitfalls

- **The order matters**: `a * b * v` applies `b` first, then `a`.
- **`m * 2`** is an error: write `m * 2.0`.
- **A matrix without an inverse**: `inverse` can't give one, look at `determinant()` when you aren't sure.
- **Angles are in radians.**

## See also

[[Language/Standard-library/Vector]], [[Language/Standard-library/Quaternion]].
