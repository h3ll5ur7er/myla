# std.math

Mathematical functions on `float`. The same operations are methods of every float (`x.sqrt()`, [[Language/Standard-library/Float]]); this module has them as functions, for formulas that read better that way and for passing to `map`.

```myla
from std.math import sqrt, sin, pow, PI

fun main() {
    print(sqrt(2.0))
    print(sin(PI / 2.0))
    print(pow(2.0, 10.0))
    print([1.0, 4.0, 9.0].map(sqrt).sum(0.0))
}
// output:
// 1.4142135623730951
// 1
// 1024
// 6
```

| Functions | |
| --- | --- |
| `PI`, `TAU`, `E`, `LN2`, `LN10`, `SQRT2` | constants |
| `sqrt(x)`, `cbrt(x)`, `hypot(x, y)` | square root, cube root, √(x² + y²) |
| `exp(x)`, `expm1(x)`, `ln(x)`, `log2(x)`, `log10(x)`, `pow(x, y)` | powers and logarithms; `expm1` is e^x - 1, exact near 0; `ln(0.0)` is `-inf`, `ln(-1.0)` is NaN |
| `sin(x)`, `cos(x)`, `tan(x)`, `asin(x)`, `acos(x)`, `atan(x)`, `atan2(y, x)` | angles in radians |
| `sinh(x)`, `cosh(x)`, `tanh(x)` | hyperbolic functions |
| `floor(x)`, `ceil(x)`, `round(x)`, `trunc(x)` | rounding; `round` takes halves away from zero |
| `abs(x)`, `copysign(x, s)`, `min(a, b)`, `max(a, b)` | sign and comparison; `min` and `max` ignore a NaN |
| `ldexp(x, k)` | x · 2^k |
| `is_nan(x)`, `is_infinite(x)`, `is_finite(x)`, `infinity()`, `nan()` | special values |
| `to_bits(x) -> uint64`, `from_bits(b) -> float64` | the bits of a float and back |

`sqrt` and the rounding functions are exact; the others are off by a few units in the last digit at most. Every target and the interpreter give the same digits.

## Pitfalls

- **Whole numbers** need a conversion: `sqrt(n as float)`. For the absolute value or a power of an `int`, use its methods: `n.abs()`, `n.pow(3)`.
- **`atan2(y, x)`** takes `y` first.
- **Degrees**: `x.to_radians()` first.

## See also

[[Language/Standard-library/Float]], [[Language/Standard-library/Int]], [[Language/Standard-library/Vector]].
