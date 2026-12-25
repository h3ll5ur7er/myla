# std.linalg.matrix

A matrix is a table of numbers that describes a change of points: moving, turning, scaling, projecting onto a screen. You also need them for systems of equations.

```myla
from std.linalg.vector import vec3
from std.linalg.matrix import translation, scaling

fun main() {
    // first twice as large, then moved to the right by 10
    let change = translation(vec3(10.0, 0.0, 0.0)) * scaling(vec3(2.0, 2.0, 2.0))
    print(change.transform_point3(vec3(1.0, 2.0, 3.0)))
}
// output:
// (12, 4, 6)
```

`Mat2`, `Mat3` and `Mat4` have a fixed size and are fast. `Matrix` has any size. `std.linalg.matrix` calculates in `float64`; `std.linalg.matrix32` has the same names in `float32`, the format of graphics cards.

[TOC]

## Move, turn, scale

**Read products from right to left**: `a * b` does `b` first, then `a`. Angles are in radians: `90.0.to_radians()`.

In space, as a `Mat4`:

| Function | Makes |
| --- | --- |
| `translation(v: Vec3)` | a move by `v` |
| `scaling(v: Vec3)` | larger or smaller, for each axis |
| `rotation_x(angle)`, `rotation_y(angle)`, `rotation_z(angle)` | a turn around an axis, counterclockwise when the axis points at you |
| `rotation_axis(axis: Vec3, angle)` | a turn around any axis of length 1 |

In the plane, as a `Mat3`: `translation2d(v: Vec2)`, `rotation2d(angle)`, `scaling2d(v: Vec2)`. `rotation2(angle)` is only the turn, as a `Mat2`.

To apply it:

| Method | Does |
| --- | --- |
| `Mat4`: `transform_point3(p: Vec3) -> Vec3` | changes a position |
| `Mat4`: `transform_vector3(v: Vec3) -> Vec3` | changes a direction, which a move leaves alone |
| `Mat4`: `project_point3(p: Vec3) -> Vec3` | changes a position with a projection, see below |
| `Mat3`: `transform_point2(p: Vec2)`, `transform_vector2(v: Vec2)` | the same in the plane |
| `m * v` | with a vector of the matrix's size |

```myla
from std.linalg.vector import vec2
from std.linalg.matrix import rotation2d, translation2d

fun main() {
    let turn = rotation2d(90.0.to_radians())
    let p = turn.transform_point2(vec2(1.0, 0.0))
    print(f"{p:.1}")
    let around = translation2d(vec2(5.0, 5.0)) * turn * translation2d(vec2(-5.0, -5.0))
    print(f"{around.transform_point2(vec2(6.0, 5.0)):.1}")
}
// output:
// (0.0, 1.0)
// (5.0, 6.0)
```

The second matrix turns around the point (5, 5): move it to the origin, turn, move back.

## A camera

| Function | Makes |
| --- | --- |
| `look_at_rh(eye: Vec3, center: Vec3, up: Vec3)` | the view from `eye` towards `center` |
| `perspective_rh(fov_y, aspect, near, far)` | far things look smaller; for Vulkan, Metal, Direct3D and WebGPU |
| `orthographic_rh(left, right, bottom, top, near, far)` | without that, as in a plan |
| `perspective_rh_gl(…)`, `orthographic_rh_gl(…)` | the same for OpenGL |

`fov_y` is the angle you see from top to bottom, `aspect` the width divided by the height.

## Build one yourself

| Function | Makes |
| --- | --- |
| `Mat4.identity()`, `Mat4.zero()` | one that changes nothing; all zeros. The same for `Mat2` and `Mat3` |
| `mat2(c0, c1)`, `mat3(c0, c1, c2)`, `mat4(c0, c1, c2, c3)` | from its **columns** |
| `mat2_from_rows(r0, r1)`, `mat3_from_rows(r0, r1, r2)`, `mat4_from_rows(r0, r1, r2, r3)` | from its rows, as you write it on paper |
| `matrix(rows: int, cols: int, data: [float64]) -> Matrix` | any size, column by column |
| `from_rows(rows: [[float64]]) -> Matrix` | any size, from its rows |
| `zero_matrix(rows: int, cols: int) -> Matrix`, `identity(n: int) -> Matrix` | all zeros; one that changes nothing |

`m[(row, col)]` is one number, `m[i]` a column; in a `var`, both can be changed. The columns are also the fields `x_axis`, `y_axis`, `z_axis` and `w_axis`. A `Matrix` has the fields `rows`, `cols` and `data`.

## Calculate

`a * b`, `m * v`, `m * 2.0`, `2.0 * m`, `a + b`, `a - b` and `-m` work for every kind.

| Method | Gives |
| --- | --- |
| `inverse() -> Option` | the matrix that undoes this one, `None` if there is none |
| `determinant()` | the determinant; 0 if there is no inverse |
| `transpose()` | rows and columns swapped |
| `row(i)`, `col(i)` | a row, a column |
| `to_list()` | the numbers, column by column, as graphics cards want them |
| `to_f32()` | for `std.linalg.matrix32` (there it is `to_f64()`) |
| `trace()`, `is_finite()`, `to_matrix()` | not for `Matrix`: the sum of the diagonal; whether no number is NaN or infinite; as a `Matrix` |
| `Mat3`: `to_mat4()`, `Mat4`: `upper_left()` | a turn as a `Mat4`; the turning part as a `Mat3` |

Two equations, x + 2y = 5 and 3x + 4y = 11:

```myla
from std.linalg.vector import vector
from std.linalg.matrix import from_rows

fun main() {
    let m = from_rows([[1.0, 2.0], [3.0, 4.0]])
    match m.inverse() {
        Some(inverse) => {
            let solution = inverse * vector([5.0, 11.0])
            print(f"{solution:.3}")
        }
        None => print("no single solution")
    }
}
// output:
// [1.000, 2.000]
```

## Print, compare, JSON

A matrix prints by rows: `[(1, 0), (0, 1)]`. A format applies to each number. Matrices can be compared with `==`.

In JSON, `Mat2`, `Mat3` and `Mat4` are one list of numbers, column by column. A `Matrix` is `{"rows": 2, "cols": 3, "data": […]}`.

## Pitfalls

- **The order matters**: `a * b * v` applies `b` first, then `a`.
- **`mat3(…)` takes columns.** When you copy a matrix from a book, use `mat3_from_rows`.
- **`m * 2`** is an error: write `m * 2.0`.
- **Not every matrix has an inverse**, so `inverse` gives an `Option`.
- **Angles are in radians.**
- **A row or column that doesn't exist** stops the program: `row 2 out of range for a Mat2`.

## See also

[[Language/Standard-library/Vector]], [[Language/Standard-library/Quaternion]].
