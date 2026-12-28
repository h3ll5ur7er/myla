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
| `select(cond: bool, other)` | the number itself if `cond` is true, else `other` ([below](#choosing-without-a-branch)) |
| `pow(exp: uint32)` | the power |
| `gcd(other)`, `lcm(other)` | greatest common divisor, least common multiple |
| `div_euclid(other)`, `rem_euclid(other)` | division whose remainder is never negative: `(-7).rem_euclid(3)` is 2, where `-7 % 3` is -1 |
| `count_ones()`, `leading_zeros()`, `trailing_zeros()` | bits set; zero bits at the top; at the bottom |

## Bits and longer numbers

| Method | Gives |
| --- | --- |
| `rotate_left(n)`, `rotate_right(n)` | the bits moved `n` places, those pushed out coming in at the other end; `n` counts modulo the type's bits |
| `swap_bytes()` | the bytes in the opposite order (types of 16 bits and more) |
| `mul_high(other)` | the high 64 bits of the 128-bit product (`int64`, `uint64`); `wrapping_mul` gives the low ones |
| `add_carry(other, carry)`, `sub_borrow(other, borrow)` | the sum or difference with one more or one less for `true`, wrapped, and whether it didn't fit: `(uint64, bool)` (`uint64`) |

The last three calculate with numbers longer than 64 bits, piece by piece from the lowest:

```myla
// two numbers of 128 bits, the low half first
fun main() {
    let (low, carry) = 0xffffffffffffffffu64.add_carry(2, false)
    let (high, _) = 5u64.add_carry(7, carry)
    print(f"{high} {low}")
    print(f"{0x12345678u32.rotate_left(8):#x} {0x12345678u32.swap_bytes():#x}")
}
// output:
// 13 1
// 0x34567812 0x78563412
```

Rotations, bit counts, `swap_bytes` and `mul_high` are one processor instruction or a few in a built program, where the processor has them.

## Choosing without a branch

`a.select(cond, b)` is the value of `if cond { a } else { b }`. Integers, floats and `char` have it. Two things differ:

- **Both values are always computed**, whatever `cond` is. So `(10 / n).select(n != 0, 0)` stops the program when `n` is 0. An `if` computes only the side it takes.
- **A built program doesn't branch.** It computes both values and keeps one.

```myla
// how many of the sorted `xs` are smaller than `x`
fun smaller(xs: [int], x: int) -> int {
    var at = 0
    var n = xs.len()
    while n > 1 {
        let half = n / 2
        at = (at + half).select(xs[at + half - 1] < x, at)
        n -= half
    }
    return if n == 1 && xs[at] < x { at + 1 } else { at }
}

fun main() {
    print(smaller([1, 3, 5, 7, 9], 6))
    let level = 130
    print(level.select(level < 100, 100))
}
// output:
// 3
// 100
```

The result is the same as with `if`; only the speed differs. A processor guesses which way a branch goes and works ahead. A wrong guess throws that work away, which costs more than a comparison and a few additions.

| The condition | Faster |
| --- | --- |
| is as good as random: a search in a sorted list, numbers half of which are outside their limits | `select`, up to three times in a small loop |
| nearly always comes out the same: a limit seldom reached, the smallest number so far | `if`, up to twice as fast: the next step needn't wait for the comparison |
| saves work: one side is a call or a long calculation | `if` |

Write `if` first. Try `select` in a loop where the program spends its time, and measure both on data like the real one ([[Language/Standard-library/Bench]]). The interpreter branches either way.

The condition itself can branch: `a && b` and `a || b` look at `b` only when they need it. Two conditions without a branch are two choices: `x.select(x > lo, lo)`, then the same for `hi`.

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

- **`cond.select(a, b)`** doesn't exist: the first choice comes first, `a.select(cond, b)`, as with vectors in [[Language/Standard-library/Simd]].
- **`-5.abs()`** is `-(5.abs())`, so -5. Write `(-5).abs()`.
- **`x.pow(n)` with an `int` variable**: the exponent is a `uint32`: `x.pow(n as uint32)`.
- **`2.pow(31)`** doesn't fit an `int`. Write `2i64.pow(31)`.
- **`%` of a negative number** is negative. For positions in a circle, use `rem_euclid`.

## See also

[[Language/Standard-library/Num]] for text to number, [[Language/Standard-library/Bigint]] for numbers of any size, [[Language/Types#numbers]].
