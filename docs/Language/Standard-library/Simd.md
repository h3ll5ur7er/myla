# std.simd

A vector here is 16 bytes that hold several numbers side by side, its **lanes**: four `float32`, sixteen `uint8`, two `int64`. One operation works on all of them at once. Use it for the few loops where a program spends its time on rows of numbers or pixels.

New to it? Start with [[Tutorial/Making-a-loop-faster]]. For vectors in geometry (`x`, `y`, `z`), see [[Language/Standard-library/Vector]].

Two rules come first:

- **`+`, `-` and `*` of integer vectors wrap**, in every build: past the largest number they go on at the smallest. The `integer overflow` error of single numbers doesn't exist here.
- **The order of a sum is the one you write.** Adding four running sums and then their lanes is another order than one number after the other, and with floats the last digits differ. The compiler never changes your order, so the result is the same on every machine and in the interpreter.

```myla
from std.simd import Vector, float32x4

// ys[i] += k * xs[i]
fun add_scaled(ys0: [float32], k: float32, xs: [float32]) -> [float32] {
    var ys = ys0
    let ks = float32x4.splat(k)
    let n = xs.len()
    for q in 0..n / 4 {
        let i = 4 * q
        ys.store(i, float32x4.load(ys, i) + ks * float32x4.load(xs, i))
    }
    // what is left of the row
    for i in n / 4 * 4..n { ys[i] += k * xs[i] }
    return ys
}

fun main() {
    let ys = add_scaled([1.0, 1.0, 1.0, 1.0, 1.0], 2.0, [1.0, 2.0, 3.0, 4.0, 5.0])
    for y in ys { print(y) }
}
// output:
// 3
// 5
// 7
// 9
// 11
```

[TOC]

## The types

| Lanes | Floats | Signed | Unsigned | Mask |
| --- | --- | --- | --- | --- |
| 16 | | `int8x16` | `uint8x16` | `bool8x16` |
| 8 | | `int16x8` | `uint16x8` | `bool16x8` |
| 4 | `float32x4` | `int32x4` | `uint32x4` | `bool32x4` |
| 2 | `float64x2` | `int64x2` | `uint64x2` | `bool64x2` |

A mask is what a comparison gives: true or false for each lane.

## Make one, take it apart

| Call | Gives |
| --- | --- |
| `float32x4.splat(x)` | `x` in every lane |
| `float32x4_of(a, b, c, d)` | these lanes; every type has such a function |
| `float32x4.load(xs, i)` | the elements of the list `xs` from `i` on |
| `xs.store(i, v)` | nothing; writes the lanes of `v` into the list from `i` on |
| `v.lane(k)` | lane `k` as a number |
| `float32x4.width()` | the number of lanes |

A load or store needs all its elements in the list: otherwise it is an index error, and a store then writes nothing. `lane(k)` stops the program unless `k` is a lane.

`splat`, `load`, `lane` and `width` belong to the trait `Vector<T>`, so a function can take any vector of a lane type. The trait has to be imported to be named:

```myla
from std.simd import Vector, float64x2, int32x4

fun first_sum<T: Add, V: Vector<T>>(xs: [T], v: V) -> T {
    let start = V.load(xs, 0)
    return start.lane(0) + v.lane(0)
}

fun main() {
    print(first_sum([1.5, 2.5], float64x2.splat(10.0)))
    print(first_sum([1, 2, 3, 4], int32x4.splat(5)))
}
// output:
// 11.5
// 6
```

## Calculate

Each works on the lanes of the same place.

| Operation | On | Does |
| --- | --- | --- |
| `a + b`, `a - b` | all numbers | adds, subtracts; integers wrap |
| `a * b` | floats, 16 and 32 bits | multiplies; integers wrap |
| `a / b`, `-a` | floats | divides, changes the sign |
| `a.sqrt()`, `a.abs()` | floats | the square root; without the sign |
| `a.min(b)`, `a.max(b)` | floats, integers up to 32 bits | the smaller, the larger; a NaN gives way to the other number |
| `a.bitand(b)`, `a.bitor(b)`, `a.bitxor(b)` | integers | bit by bit |
| `a.shl(n)`, `a.shr(n)` | integers | shifts all lanes by `n` bits, counted modulo the lane's bits; `shr` keeps the sign of signed lanes |
| `a.add_saturating(b)`, `a.sub_saturating(b)` | integers of 8 and 16 bits | adds, subtracts, and stops at the type's limits |
| `a.sum()` | all numbers | adds up the lanes |

`sum()` of floats adds neighbours first: `(l0 + l1) + (l2 + l3)`. Of 8 and 16 bit lanes it gives an `int`, which holds every such sum; of 32 and 64 bits the lane's type, and it wraps.

There is no division of integers, no product of 8 or 64 bit lanes and no `a * b + c` in one step.

## Compare and choose

| Call | On | Gives |
| --- | --- | --- |
| `a.eq(b)` | all | a mask, true where the lanes are equal |
| `a.lt(b)`, `a.le(b)` | floats, integers up to 32 bits | true where `a`'s lane is less; at most |
| `m.all()`, `m.any()` | masks | whether every lane is true; whether one is |
| `m.bitand(o)`, `m.bitor(o)`, `m.bitxor(o)` | masks of the same type | a mask, true where both are; where one or both are; where exactly one is |
| `a.select(m, b)` | all | `a`'s lane where `m` is true, else `b`'s |

`<` and `==` themselves don't work on vectors, as they would have to be one `bool`.

```myla
from std.simd import Vector, int32x4

fun main() {
    let a = int32x4.load([3, -8, 0, 12], 0)
    let limit = int32x4.splat(5)
    let low = a.lt(limit)
    print(low.all())
    print(low.any())
    // at most 5
    let b = a.select(low, limit)
    print(f"{b.lane(0)} {b.lane(1)} {b.lane(2)} {b.lane(3)}")
}
// output:
// false
// true
// 3 -8 0 5
```

Two conditions at once are two masks and a `bitand`:

```myla
from std.simd import Vector, int32x4

// the numbers from 4 to 9, 0 in place of the others
fun main() {
    let a = int32x4.load([3, 8, 12, 5], 0)
    let inside = int32x4.splat(4).le(a).bitand(a.le(int32x4.splat(9)))
    let b = a.select(inside, int32x4.splat(0))
    print(f"{b.lane(0)} {b.lane(1)} {b.lane(2)} {b.lane(3)}")
}
// output:
// 0 8 0 5
```

There is no "not": swap the two choices of `select`, `b.select(m, a)`.

## Move lanes

For `a` with the lanes `a0 a1 a2 a3` and `b` with `b0 b1 b2 b3`:

| Call | Gives |
| --- | --- |
| `a.zip_low(b)` | `a0 b0 a1 b1` |
| `a.zip_high(b)` | `a2 b2 a3 b3` |
| `a.low_halves(b)` | `a0 a1 b0 b1` (not with two lanes, where it is `zip_low`) |
| `a.high_halves(b)` | `a2 a3 b2 b3` (likewise `zip_high`) |
| `a.splat_lane(k)` | lane `k` in every lane |
| `a.reversed()` | `a3 a2 a1 a0` |

## Convert

| Call | From, to |
| --- | --- |
| `a.low()`, `a.high()` | the first or last half of 8, 16 or 32 bit lanes, twice as wide: `uint8x16` to `uint16x8` |
| `a.narrow(b)` | the lanes of `a`, then those of `b`, half as wide: `uint16x8` to `uint8x16`. What is too large becomes the largest, too small the smallest |
| `a.to_int32x4()` | `float32x4`, as `as int32` does: the fraction cut off, too large the largest, NaN 0 |
| `a.to_float32x4()` | `int32x4`, the nearest `float32` |
| `a.low_to_float64x2()`, `a.high_to_float64x2()` | the first or last two lanes of `float32x4` or `int32x4` as `float64x2`, each exactly |
| `a.to_int32x4(b)` | the lanes of `a`, then those of `b`, `float64x2` to `int32x4`, as `as int32` does: the fraction cut off, too large the largest, too small the smallest, NaN 0 |
| `a.to_float32x4(b)` | the same to `float32x4`: the nearest `float32`; too large is infinite, NaN stays NaN |

There is no conversion between `float64x2` and `int64x2`, which would take a loop over the lanes on x86-64.

These keep the 128 bits and read them as other lanes. The first lane is always the lowest bytes:

| Call | From, to |
| --- | --- |
| `a.bits()` | floats or signed lanes, as unsigned ones of the same width; a NaN gives the same bits each time |
| `a.signed()` | unsigned lanes, as signed ones |
| `a.floats()` | `uint32x4` as `float32x4`, `uint64x2` as `float64x2` |
| `a.bytes()` | unsigned lanes, as `uint8x16` |
| `a.words()` | unsigned lanes, as `uint32x4` |

```myla
from std.simd import Vector, uint8x16, uint16x8

// a grey picture, half as bright, 16 pixels at a time
fun main() {
    let row: [uint8] = [for i in 0..16 { (i * 17) as uint8 }]
    let px = uint8x16.load(row, 0)
    let low = px.low() * uint16x8.splat(128)
    let high = px.high() * uint16x8.splat(128)
    let half = low.shr(8).narrow(high.shr(8))
    print(f"{half.lane(1)} {half.lane(15)}")
}
// output:
// 8 127
```

Numbers rounded to the nearest whole one, halves up, and back:

```myla
from std.simd import Vector, float64x2

fun main() {
    let xs = [2.4, 2.5, 3.0e9, -7.75]
    let half = float64x2.splat(0.5)
    let n = (float64x2.load(xs, 0) + half).to_int32x4(float64x2.load(xs, 2) + half)
    print(f"{n.lane(0)} {n.lane(1)} {n.lane(2)} {n.lane(3)}")
    let back = n.low_to_float64x2() / float64x2.splat(2.0)
    print(f"{back.lane(0)} {back.lane(1)}")
}
// output:
// 2 3 2147483647 -7
// 1 1.5
```

## Speed

- On x86-64 (Linux and Windows), aarch64 and wasm32, each method is one instruction or a few. In the interpreter it is computed lane by lane: the same result, but slower than a plain loop.
- On wasm32 a program that uses vectors needs an engine with WebAssembly SIMD. Today's browsers, Node and Wasmtime have it, but Node and Chrome not on an x86-64 processor without SSE4.1. Without it, `run.mjs` ends the program at once with an error that says so. A program without vectors runs there too. Drawing (`std.draw`, and with it the UI library), `std.image` and the neural networks use vectors.
- `native()` tells a program which of the two it is: `true` where the methods are instructions, `false` in the interpreter. A function that also runs there can keep its plain loop beside the vectors:

```myla
from std.simd import Vector, float32x4, native

fun scale(xs0: [float32], k: float32) -> [float32] {
    var xs = xs0
    var done = 0
    if native() {
        for q in 0..xs.len() / 4 { xs.store(4 * q, float32x4.load(xs, 4 * q) * float32x4.splat(k)) }
        done = xs.len() / 4 * 4
    }
    for i in done..xs.len() { xs[i] *= k }
    return xs
}

fun main() { print(scale([1.0, 2.0, 3.0, 4.0, 5.0], 3.0)[4]) }
// output:
// 15
```

- A loop may be split into small functions of your own: one of a few lines that takes and gives vectors and numbers costs nothing, as if its lines stood in the loop. A longer function, or one with type parameters, is called, and its vectors go through memory.
- Write the index as a multiple of the loop's counter, `4 * q`, and end the loop at `n / 4`. The index checks are then made once, before the loop.
- `lane(k)` and `splat_lane(k)` are fast when `k` is a number in the source, not a variable.
- A list has to be there: there is no pointer and no address. Nothing has to be aligned.

## Pitfalls

- **Two ways, two results.** The vectors and the plain loop that `native()` chooses between must add in the same order, or the interpreter gives other last digits than the built program.
- **The rest of a row.** `n / 4` turns leave up to three numbers, which need a plain loop.
- **`mask.select(a, b)`** doesn't exist: the first choice comes first, `a.select(mask, b)`.
- **`import std.simd` gives every list a `store`.** A `store` method of your own on lists collides with it in a file that imports `std.simd` ([[Language/Modules#two-methods-with-one-name]]).

## See also

[[Tutorial/Making-a-loop-faster]], [[Language/Standard-library/Bench]], [[Language/Standard-library/List]], [[Language/Standard-library/Vector]], [[Language/Types]].
