# std.bigint

Whole numbers without a limit: factorials, large powers, cryptography puzzles. They are slower than `int64`, so use them when a result really doesn't fit.

```myla
import std.bigint as bigint
from std.bigint import BigInt

fun factorial(n: int64) -> BigInt {
    var result = bigint.from_int(1)
    for k in 2..n + 1 { result = result * bigint.from_int(k) }
    return result
}

fun main() {
    print(factorial(30))
    print(bigint.from_int(2).pow(100))
}
// output:
// 265252859812191058636308480000000
// 1267650600228229401496703205376
```

[TOC]

## Make one

| Function | Gives |
| --- | --- |
| `from_int(n: int64) -> BigInt`, `from_uint(n: uint64) -> BigInt` | an ordinary number as a big one |
| `zero() -> BigInt` | 0 |
| `parse(s: str) -> Result<BigInt, ParseBigIntError>` | the number in a text: digits, with a `+` or `-` in front if you like |
| `parse_radix(s: str, radix: int) -> Result<BigInt, ParseBigIntError>` | the same in another base, 2 to 36: `parse_radix("ff", 16)` |

A `ParseBigIntError` is `Empty` (no digits) or `InvalidDigit(position)`. `message()` says it in words.

## Calculate

`+`, `-`, `*`, `/`, `%`, `==`, `<` and the others work between two `BigInt`s.

```myla
import std.bigint as bigint

fun main() {
    let a = bigint.parse("100000000000000000000").expect("a number")
    let b = bigint.from_int(7)
    print(a / b)
    print(a % b)
    print(a > b)
    print(a.neg() + b)
}
// output:
// 14285714285714285714
// 2
// true
// -99999999999999999993
```

| Method | Gives |
| --- | --- |
| `pow(exp: uint32) -> BigInt` | the power |
| `neg()`, `abs()` | with the other sign, without sign |
| `div_rem(other: BigInt) -> (BigInt, BigInt)` | `/` and `%` in one step |
| `div_floor(other)`, `mod_floor(other)` | division rounded down, and its remainder |
| `div_euclid(other)`, `rem_euclid(other)` | division with a remainder that is never negative |
| `shl(n: int)`, `shr(n: int)` | times 2ⁿ; divided by 2ⁿ, rounded down |
| `signum() -> int`, `is_zero() -> bool`, `is_negative() -> bool` | -1, 0 or 1; whether it is 0; whether it is below 0 |
| `cmp(other: BigInt) -> int` | negative, 0 or positive: which is larger |
| `bit_len() -> int` | how many bits it needs |

`/` rounds towards 0, as for `int`: -7 / 2 is -3 with the remainder -1. `div_floor` gives -4, with the remainder 1.

Dividing by 0 stops the program: `bigint: division by zero`. So does a result of more than about 640 million digits.

## Convert and print

| Method | Gives |
| --- | --- |
| `to_int64() -> Option<int64>`, `to_uint64() -> Option<uint64>` | the ordinary number, `None` if it doesn't fit |
| `to_str_radix(radix: int) -> str` | the digits in another base |

`print(n)` writes the decimal digits. In an f-string, the formats of whole numbers work: `f"{n:>40}"`, `f"{n:#x}"`.

A `BigInt` can be a map key.

## Pitfalls

- **`n + 1`** doesn't work: write `n + bigint.from_int(1)`.
- **`-n`** doesn't work: write `n.neg()`.
- **`/` rounds toward zero**, as for `int`. For rounding down, use `div_floor` and `mod_floor`.
- **There is no literal for big numbers**: write `bigint.parse("123…")`.

## See also

[[Language/Standard-library/Int]], [[Language/Standard-library/Num]].
