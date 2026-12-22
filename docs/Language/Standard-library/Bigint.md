# std.bigint

Whole numbers without a limit: factorials, large powers, cryptography puzzles. They are slower than `int64`, so use them when a result really doesn't fit.

```myla
import std.bigint as bigint
from std.bigint import BigInt, ParseBigIntError

fun factorial(n: int) -> BigInt {
    var r = bigint.from_int(1)
    for k in 2..n + 1 {
        r = r * bigint.from_int(k as int64)
    }
    return r
}

fun main() {
    print(factorial(30))
    let big = bigint.from_int(2).pow(100)
    print(f"{big:#x}")
    let n = bigint.parse("-170141183460469231731687303715884105727").unwrap_or(bigint.zero())
    let d = bigint.from_int(1000000007)
    print(f"{n / d} {n % d}")
    print(f"{n.div_floor(d)} {n.mod_floor(d)}")
    print(n < big && big.cmp(n) > 0)
    match bigint.parse("12x4") {
        Ok(v) => print(v)
        Err(e) => print(e)
    }
    var seen: [BigInt: str] = [:]
    seen[big] = "2^100"
    print(seen[bigint.from_int(1).shl(100)])
    print(factorial(1000).to_str_radix(36).len())
}
// output:
// 265252859812191058636308480000000
// 0x10000000000000000000000000
// -170141182269480955845320612798 -639816141
// -170141182269480955845320612799 360183866
// true
// invalid digit at byte 2
// 2^100
// 1650
```

Both operands of an operator are `BigInt`s: `n + 1` is written `n + bigint.from_int(1)`. There is no unary minus on a struct, so `-n` is `n.neg()`.

## Making one

| Function | Result |
| --- | --- |
| `zero() -> BigInt` | Zero |
| `from_int(n: int64) -> BigInt` | `n` |
| `from_uint(n: uint64) -> BigInt` | `n` |
| `parse(s: str) -> Result<BigInt, ParseBigIntError>` | The decimal integer in `s` |
| `parse_radix(s: str, radix: int) -> Result<BigInt, ParseBigIntError>` | The integer written in `s` in `radix` |

The text is an optional `+` or `-` and then one or more digits, of any length. A digit past 9 is a letter, in either case. Leading zeros are allowed, and `-0` is zero. Nothing else is: no spaces, no prefix, no `_`. A radix outside 2 to 36 is a runtime error.

```myla fragment
#derive(Eq)
pub enum ParseBigIntError {
    Empty,              // no digits: "", "-" or "+"
    InvalidDigit(int),  // the byte at this index isn't a digit of the radix
}
```

It has `message()` (`"no digits"`, `"invalid digit at byte 2"`) and implements `Format` with it.

## Arithmetic

| Operator or method | Result |
| --- | --- |
| `a + b`, `a - b`, `a * b` | The sum, difference and product |
| `a / b`, `a % b`, `a.div_rem(b) -> (BigInt, BigInt)` | The quotient rounded toward zero, and the remainder with the sign of `a` |
| `a.div_floor(b)`, `a.mod_floor(b)` | The quotient rounded down, and the remainder with the sign of `b` |
| `a.div_euclid(b)`, `a.rem_euclid(b)` | The quotient and remainder of Euclidean division: the remainder is never negative and less than the size of `b` |
| `a.pow(exp: uint32)` | `a` to the power `exp`; zero to the power 0 is 1 |
| `a.neg()`, `a.abs()` | The other sign, no sign |
| `a.shl(n: int)`, `a.shr(n: int)` | `a * 2^n`, and `a / 2^n` rounded down, as Python's `>>`: -1 shifted right stays -1. A negative `n` is a runtime error |
| `a.signum() -> int`, `a.is_zero()`, `a.is_negative()` | -1, 0 or 1; whether it is zero, below zero |
| `a.bit_len() -> int` | The number of bits of the magnitude, 0 for zero |

A number holds at most 2^26 - 1 limbs of 32 bits (2,147,483,616 bits, 256 MiB), so its bit length, and the position of any of its bits, is an `int`. An operation whose result would be larger is a runtime error: `shl` and `pow` say so before they compute, naming the shift or the exponent (`bigint.shl: a shift of 2147483646 makes more than 2147483616 bits`), a product of operands that are together too long is `bigint: a product of more than 2147483616 bits`, and any other result `bigint: a number of more than 2147483616 bits`.

`/` and `%` truncate, as they do on Myla's integers ([[Language/Expressions-and-operators]]): `-7 / 2` is -3 and `-7 % 2` is -1. Python's `//` and `%` round down instead, giving -4 and 1: those are `div_floor` and `mod_floor`. Division by zero is a runtime error, `bigint: division by zero`.

## Comparing, hashing, converting

| Operator or method | Result |
| --- | --- |
| `a == b`, `a != b` | Equality (derived: every value has one form) |
| `a < b` and the others, `a.cmp(b) -> int` | The order of the integers (`Ord`) |
| `a.hash(h)` | Derived `Hash`: a `BigInt` can be a map key or a [[Language/Standard-library/Set]] element |
| `a.to_int64() -> Option<int64>`, `a.to_uint64() -> Option<uint64>` | The value, if it fits |
| `a.to_str_radix(radix: int) -> str` | The digits in `radix`, lower case, after a `-` when negative |
| `f"{a}"`, `format("{:>20}", a)` | `Format`: decimal by default |

The format spec is an integer's ([[Language/Standard-library/Fmt]]): fill, alignment (right by default) and width; `+` for the sign of a number that isn't negative; `0` for zeros after the sign; the kinds `x`, `X`, `b` and `o`, with `#` for the prefix `0x`, `0b` or `0o`. A negative number keeps its `-` in every radix (`-ff`), where `format("{:x}", n)` on an `int64` writes its two's complement. A precision is a runtime error.

## Pitfalls

- **`n + 1`** doesn't work: write `n + bigint.from_int(1)`.
- **`-n`** doesn't work: write `n.neg()`.
- **`/` rounds toward zero**, as for `int`. For rounding down, use `div_floor` and `mod_floor`.
- **From text**: `bigint.parse("123…")`; there is no literal for big numbers.

## See also

[[Language/Standard-library/Int]], [[Language/Standard-library/Num]].
