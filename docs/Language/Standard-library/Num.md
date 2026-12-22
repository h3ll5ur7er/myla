# std.num

Turn text into numbers, and numbers into text in any base.

```myla
import std.num as num

fun main() {
    print(num.parse_int("42").unwrap_or(0) + 1)
    print(num.parse_float("2.5").unwrap_or(0.0) * 2.0)
    match num.parse_int32("12x") {
        Ok(n) => print(n)
        Err(e) => print(e.message())
    }
    print(num.to_hex(255))
    print(num.to_binary(5, 8))
}
// output:
// 43
// 5
// not a digit at byte 2
// ff
// 00000101
```

[TOC]

## Text to number

| Function | Gives |
| --- | --- |
| `parse_int(s: str) -> Option<int64>` | a whole number, or `None` |
| `parse_float(s: str) -> Option<float64>` | a number such as `2.5`, `-1e10` or `3` |
| `parse_int32(s: str) -> Result<int32, ParseIntError>` | an `int`, or why not |
| `parse_uint64(s: str) -> Result<uint64, ParseIntError>` | a number without sign |
| `parse_int_radix(s: str, radix: int) -> Result<int64, ParseIntError>` | in another base: `parse_int_radix("ff", 16)` is 255 |
| `parse_uint64_radix(s: str, radix: int) -> Result<uint64, ParseIntError>` | the same without sign |

The text may have one sign, then only digits: no spaces, no `_`, no `0x`. Trim it first. The base is 2 to 36.

`ParseIntError` is `Empty`, `InvalidDigit(position)` or `Overflow`; `e.message()` says it in words.

## Number to text

`f"{n}"` is enough for ordinary output, and format specs do hexadecimal and fixed digits ([[Language/Collections-and-strings#format-specs]]).

| Function | Gives |
| --- | --- |
| `to_hex(n: uint64, width: int = 0) -> str` | hexadecimal, with zeros in front up to `width` |
| `to_binary(n: uint64, width: int = 0) -> str` | binary |
| `to_radix(n: int64, radix: int) -> str`, `to_radix_u64(n: uint64, radix: int) -> str` | in any base from 2 to 36; a negative number gets a `-` |
| `format_fixed(x: float64, prec: int32) -> str` | with `prec` digits after the point |
| `format_float(x: float64) -> str` | like `print`, but always with a point or exponent: `1.0`, `1e+16` |

## For special needs

These work on the bits of a float: `pow2(k)` (2^k), `shortest_digits(bits)` and `shortest_digits32(bits)` (the digits `print` shows, and their power of ten), `decimal_bits(m, e)` (the float nearest to m · 10^e), `f64_literal_bits(text)`, `f32_round_bits(bits)` and `float_from_bits(bits)`.

## Pitfalls

- **`"42" as int`** doesn't work: `as` never reads text.
- **`parse_int` gives an `int64`.** For an `int`, use `parse_int32`, or add `as int`.
- **`parse_int(" 42")`** is `None`: write `s.trim()` first. The same goes for a line that ends in `\r`.
- **`to_hex` takes a `uint64`**: `num.to_hex(n as uint64)`.

## See also

[[Language/Standard-library/Text]] for all numbers in a line, [[Language/Standard-library/Bigint]], [[Language/Expressions-and-operators#casts]].
