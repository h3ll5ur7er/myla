# Making a loop faster

Most loops are fast enough. Now and then one loop does the same small calculation on a million numbers, and the program waits for it. Your processor can add or multiply several numbers in one step, and the module `std.simd` lets you say so.

In this lesson you take one plain loop and turn it into one that works on four numbers at a time.

## The plain loop

Recorded sound is a long list of numbers between -1 and 1. This function makes it louder. What would go above 1 stays at 1.

```myla
fun louder(track: [float32], by: float32) -> [float32] {
    var out = track
    for i in 0..out.len() { out[i] = (out[i] * by).min(1.0) }
    return out
}

fun main() {
    for x in louder([0.125, 0.25, 0.5, 0.75, 0.375], 2.0) { print(x) }
}
// output:
// 0.25
// 0.5
// 1
// 1
// 0.75
```

`float32` is a smaller `float`. It is exact enough for sound, and four of them fit where two `float`s would.

## Four numbers in one value

A `float32x4` holds four `float32` side by side. They are called its **lanes**, numbered 0 to 3.

```myla
from std.simd import Vector, float32x4

fun main() {
    let track: [float32] = [0.125, 0.25, 0.5, 0.75, 0.375]
    let four = float32x4.load(track, 0)
    let twice = four * float32x4.splat(2.0)
    let kept = twice.min(float32x4.splat(1.0))
    print(f"{kept.lane(0)} {kept.lane(1)} {kept.lane(2)} {kept.lane(3)}")
}
// output:
// 0.25 0.5 1 1
```

- `load(track, 0)` takes four elements of the list, from index 0 on.
- `splat(2.0)` puts the same number into every lane.
- `*` multiplies lane by lane, and `min` picks the smaller of each two.
- `lane(2)` is one of the numbers again.

`Vector` is the trait that `load`, `splat` and `lane` belong to.

## The loop, and its rest

Now the whole list. The first loop takes steps of four. A list of five has one full step and one number left over, so a plain loop does the rest.

```myla
from std.simd import Vector, float32x4

fun louder(track: [float32], by: float32) -> [float32] {
    var out = track
    let n = out.len()
    let bys = float32x4.splat(by)
    let most = float32x4.splat(1.0)
    for q in 0..n / 4 {
        let four = float32x4.load(out, 4 * q)
        out.store(4 * q, (four * bys).min(most))
    }
    // the rest: none to three numbers
    for i in n / 4 * 4..n { out[i] = (out[i] * by).min(1.0) }
    return out
}

fun main() {
    for x in louder([0.125, 0.25, 0.5, 0.75, 0.375], 2.0) { print(x) }
}
// output:
// 0.25
// 0.5
// 1
// 1
// 0.75
```

- `n / 4` is the number of full steps: 1 for a list of 5. Dividing whole numbers cuts off the fraction.
- `4 * q` is where step `q` begins: 0, 4, 8 and so on.
- `out.store(i, v)` is the opposite of `load`: it writes the four lanes into the list.
- `n / 4 * 4` is where the full steps end: 4 for a list of 5.

`bys` and `most` are made once, before the loop, as they never change.

## A program that is also interpreted

In a built program each of these operations is one instruction of the processor, or a few. `myla interp` and `myla test` have no such instructions. They calculate lane by lane, and there your new loop is slower than the plain one.

`native()` tells which it is. Take the big steps only where it is `true`. The plain loop does what is left, which is everything if no big step was taken:

```myla
from std.simd import Vector, float32x4, native

fun plain(track: [float32], by: float32) -> [float32] {
    var out = track
    for i in 0..out.len() { out[i] = (out[i] * by).min(1.0) }
    return out
}

fun louder(track: [float32], by: float32) -> [float32] {
    var out = track
    let n = out.len()
    var done = 0
    if native() {
        let bys = float32x4.splat(by)
        let most = float32x4.splat(1.0)
        for q in 0..n / 4 {
            let four = float32x4.load(out, 4 * q)
            out.store(4 * q, (four * bys).min(most))
        }
        done = n / 4 * 4
    }
    for i in done..n { out[i] = (out[i] * by).min(1.0) }
    return out
}

fun main() {
    // every length from 0 to 20, so every rest too
    var wrong = 0
    for n in 0..21 {
        let track: [float32] = [for i in 0..n { i as float32 / 16.0 }]
        if louder(track, 1.5) != plain(track, 1.5) { wrong += 1 }
    }
    print(f"{wrong} wrong")
}
// output:
// 0 wrong
```

Keep the plain loop for a test, as `main` does here. Try lengths that aren't multiples of four: that is where mistakes hide. A test under `myla test` runs only the plain way; run the program itself, or `myla test --native`, to test the other.

## Was it worth it?

Measure, on a list as long as your real ones. Put this in place of `main`, with `import std.bench as bench` at the top, and build the program with `myla build`:

```myla fragment
fun main() {
    let track: [float32] = [for i in 0..100000 { (i % 100) as float32 / 100.0 }]
    print(bench.run("one at a time", () => plain(track, 1.5)).line())
    print(bench.run("four at a time", () => louder(track, 1.5)).line())
}
```

The second line shows a much shorter time. If yours doesn't, keep the plain loop: it is easier to read.

## Adding up

A sum needs a second look. With four running sums, one in each lane, the numbers are added in another order. Each addition of floats rounds a little, so another order gives other last digits:

```myla
from std.simd import Vector, float32x4

fun main() {
    let xs: [float32] = [for i in 0..1000 { 1.0f32 / ((i + 1) as float32) }]

    var one_by_one = 0.0f32
    for x in xs { one_by_one += x }

    var sums = float32x4.splat(0.0)
    for q in 0..xs.len() / 4 { sums = sums + float32x4.load(xs, 4 * q) }

    print(one_by_one)
    print(sums.sum())
}
// output:
// 7.4854784
// 7.4854727
```

Neither is wrong. Myla never changes the order by itself; you chose it by writing it this way. If a function has both ways and asks `native()`, both must add in the same order. Otherwise the built program and the interpreter disagree.

Whole numbers don't round, but they have a limit. Vectors of whole numbers never stop with `integer overflow`: past the largest number they go on at the smallest.

## Try it

1. Write `quieter(track, by)`, which divides every number by `by`, four at a time.
2. Sound can also go below -1. Change `louder` so that it keeps every number at -1 or above.

<details><summary>Solutions</summary>

```myla
from std.simd import Vector, float32x4

fun quieter(track: [float32], by: float32) -> [float32] {
    var out = track
    let n = out.len()
    let bys = float32x4.splat(by)
    for q in 0..n / 4 { out.store(4 * q, float32x4.load(out, 4 * q) / bys) }
    for i in n / 4 * 4..n { out[i] = out[i] / by }
    return out
}

fun main() {
    for x in quieter([1.0, 0.5, -0.5, 0.0, 0.25], 2.0) { print(x) }
}
// output:
// 0.5
// 0.25
// -0.25
// 0
// 0.125
```

For the second, make `let least = float32x4.splat(-1.0)` before the loop, and write `(four * bys).min(most).max(least)` in it. The rest changes in the same way: `(out[i] * by).min(1.0).max(-1.0)`.

</details>

## Common mistakes

- **Forgetting the rest.** The last one to three numbers stay as they were, and only some lengths show it.
- **`list index 7 out of bounds (len 5)`**: a `load` or `store` needs all four elements in the list. The loop must end at `n / 4`, not at `n`.
- **`operator '*' requires both operands to have the same type`**: `four * 2.0`. Write `four * float32x4.splat(2.0)`.
- **`expected '[float32]', found '[float64]'`**: `let xs = [1.0, 2.0]` is a list of `float`. Write `let xs: [float32] = [1.0, 2.0]`.
- **`print() cannot print a value of type 'simd.float32x4'`**: print its lanes, `v.lane(0)`.

## Summary

- A vector holds several numbers, its lanes, and one operation works on all of them.
- `load` four, calculate, `store` four, and do the rest with a plain loop.
- `native()` keeps the plain way for the interpreter.
- Adding floats in another order gives other last digits.
- Measure before and after.

## Look it up

[[Language/Standard-library/Simd]] has all the types and operations: sixteen bytes at a time for pictures, comparisons, conversions. [[Language/Standard-library/Bench]] explains the measurements.

This was the last lesson. From here: the [[Language]] reference, the [[Language/Standard-library]], and the example programs listed in [[Getting started#the-examples-in-reading-order]].
