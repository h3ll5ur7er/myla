# std.float

Mathematical methods for `float` (`float64`) and `float32`: rounding, roots, powers, angles. The methods work in every program without an import; the constants and functions need `import std.float as float`.

```myla
import std.float as float

fun main() {
    let x = -2.75
    print(f"{x.abs()} {x.floor()} {x.round()} {x.trunc()}")
    print(3.0.hypot(4.0))
    print(2.0.powi(10))
    print((float.PI / 2.0).sin())
    print(0.0.lerp(10.0, 0.25))
}
// output:
// 2.75 -3 -3 -2
// 5
// 1024
// 1
// 2.5
```

| Group | Methods |
| --- | --- |
| Rounding | `floor()` down, `ceil()` up, `round()` to the nearest (halves away from zero), `trunc()` toward zero, `fract()` the part after the point |
| Sign | `abs()`, `signum()` (1.0 or -1.0), `copysign(s)` (this size with the sign of `s`) |
| Comparing | `min(o)`, `max(o)`, `clamp(lo, hi)`, `approx_eq(o, eps)` (at most `eps` apart), `total_cmp(o)` (-1, 0 or 1, for sorting; NaN last) |
| Choosing | `select(cond, o)`: this if `cond` is true, else `o`, without a branch; both are always computed ([[Language/Standard-library/Int#choosing-without-a-branch]]) |
| Powers and roots | `sqrt()`, `cbrt()`, `hypot(o)` (√(a² + b²)), `pow(y)`, `powi(n)` (whole exponent), `exp()`, `ln()`, `log2()`, `log10()`, `log(base)` |
| Angles, in radians | `sin()`, `cos()`, `tan()`, `asin()`, `acos()`, `atan()`, `y.atan2(x)`, `sinh()`, `cosh()`, `tanh()`, `to_degrees()`, `to_radians()` |
| Other | `lerp(b, t)` (from this to `b`: 0.0 is this, 1.0 is `b`), `is_nan()`, `is_infinite()`, `is_finite()`, `to_bits()` |
| Constants | `PI`, `TAU`, `E`, `LN2`, `LN10`, `SQRT2`, `EPSILON`, `MAX`, `MIN_POSITIVE` |
| Functions | `nan()`, `infinity()`, `from_bits(b: uint64)`, `from_bits32(b: uint32)` |

Results have the type they were called on.

## Pitfalls

- **Whole numbers have none of these.** `2.sqrt()` is an error; write `2.0.sqrt()` or `(n as float).sqrt()`.
- **`0.1 + 0.2 == 0.3` is `false`**, as in every language with binary floats. Compare with `a.approx_eq(b, 0.000001)`.
- **`round()` gives a float.** For an `int`, add `as int`: `x.round() as int`.
- **`-2.0.abs()`** is `-(2.0.abs())`. Write `(-2.0).abs()`.
- **NaN** (such as `0.0 / 0.0`) is unequal to itself. Test with `is_nan()`.
- **Angles in degrees**: convert first, `90.0.to_radians().sin()`.

## See also

[[Language/Standard-library/Math]] for the same as functions, [[Language/Standard-library/Int]], [[Language/Types#numbers]].
