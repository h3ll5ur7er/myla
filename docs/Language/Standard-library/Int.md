# std.int

Methods for whole numbers of every size: absolute value, powers, greatest common divisor, bits, and arithmetic that says what happens on overflow. They work in every program without an import.

```myla
fun main() {
    print((-5).abs())
    print(2.pow(10))
    print(12.gcd(18))
    print(15.clamp(0, 10))
    print((-7).rem_euclid(3))
    let x: int8 = 120
    match x.checked_add(10) {
        Some(v) => print(v)
        None => print("too big for an int8")
    }
}
// output:
// 5
// 1024
// 6
// 10
// 2
// too big for an int8
```

`T` below is the type the method is called on; the other operand has the same type.

| Method | Gives |
| --- | --- |
| `abs()`, `signum()` | the absolute value; -1, 0 or 1 (signed types only) |
| `min(other)`, `max(other)`, `clamp(lo, hi)` | the smaller, the larger, the number held between two limits |
| `pow(exp: uint32)` | the power |
| `gcd(other)`, `lcm(other)` | greatest common divisor, least common multiple |
| `div_euclid(other)`, `rem_euclid(other)` | division whose remainder is never negative: `(-7).rem_euclid(3)` is 2, where `-7 % 3` is -1 |
| `count_ones()`, `leading_zeros()`, `trailing_zeros()` | bits set; zero bits at the top; at the bottom |

## When the result doesn't fit

An ordinary `+` that overflows is a runtime error (or wraps in a plain `myla build`, see [[Language/Expressions-and-operators#overflow]]). These say what you want instead:

| Methods | Give |
| --- | --- |
| `checked_add`, `checked_sub`, `checked_mul`, `checked_div`, `checked_rem`, `checked_pow`, `checked_neg`, `checked_abs` | `Some(result)`, or `None` when it doesn't fit or divides by 0 |
| `saturating_add`, `saturating_sub`, `saturating_mul`, `saturating_pow` | the largest or smallest value of the type |
| `wrapping_add`, `wrapping_sub`, `wrapping_mul`, `wrapping_neg`, `wrapping_pow` | the result wrapped around |
| `overflowing_add`, `overflowing_sub`, `overflowing_mul`, `overflowing_neg`, `overflowing_pow` | the wrapped result, and whether it overflowed: `(int, bool)` |

## Modular arithmetic

| Method | Gives |
| --- | --- |
| `mulmod(other, m)` | `self * other` modulo `m`, right even when the product doesn't fit |
| `powmod(exp, m)` | `self` to the power `exp`, modulo `m` |
| `modinv(m) -> Option<T>` | the number whose product with `self` is 1 modulo `m`, if there is one |

`m` must be positive.

## Pitfalls

- **`-5.abs()`** is `-(5.abs())`, so -5. Write `(-5).abs()`.
- **`x.pow(n)` with an `int` variable**: the exponent is a `uint32`: `x.pow(n as uint32)`.
- **`2.pow(31)`** doesn't fit an `int`. Write `2i64.pow(31)`.
- **`%` of a negative number** is negative. For positions in a circle, use `rem_euclid`.

## See also

[[Language/Standard-library/Num]] for text to number, [[Language/Standard-library/Bigint]] for numbers of any size, [[Language/Types#numbers]].
