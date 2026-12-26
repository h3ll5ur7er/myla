# Low-level Myla

How a program, a package or the standard library writes a loop that uses the processor's vector and bit instructions, without assembly and without a new seed each time. The owner's question of 26 December 2026, measured and written that day at `e791daf4`. The owner accepted it that day as D775 to D784 below. Steps 1 to 7 and 9 are built ([[MYLA-2240]] to [[MYLA-2246]], [[MYLA-2248]]): [[Development/Benchmarks]] has the measurements, [[Architecture/IR#vectors]] and [[Architecture/IR#stdints-bit-operations]] how. The rest of the page is as it was decided on. Part of [[Project/Proposals]]; its other half is [[Project/Proposals/Seeds]].

[TOC]

## The answer

**Does the compiler vectorize by itself, or does every loop need work?** Neither. A loop is written once, in Myla, with vector types: `float32x4`, `uint8x16` and their siblings in a module `std.simd`. It works on every target and in the interpreter with the same bits. The compiler never rewrites a plain loop (section 4 says why that isn't worth it yet).

**Is that a new language?** No, and that is what this round found. The types can be ordinary structs of today's Myla whose methods compute lane by lane. The interpreter runs those as they are. A back end knows each method and puts one instruction in its place. A copy of such a module, 204 lines, checks and runs today without a change to the compiler. The kernels below are written with it and give the plain loops' bits in the interpreter and on x86-64 Linux, aarch64, Windows and wasm32.

**What about the seeds?** A method that has a body in Myla never needs a new seed: an old seed compiles the body. Today's seed, the compiler of 24 December, compiles the module and the kernels below, and they give the right bits. None of the nine steps needs a `Stage:` commit.

**What does it give?** Measured with stand-ins written instruction by instruction as a back end would emit them:

| Milliseconds, the fastest of 25 runs | Plain loops | Lane K1's fixed loops | The proposed form |
| --- | --: | --: | --: |
| An epoch of nn, dense | 145 | 103 | **67** |
| An epoch of nn, convolutional | 162 | 111 | 113 |

The dense network gains more than from K1's loops because the optimizer's three loops can use vectors too, and they are 36 % of it. All variants predict the same number to the last digit.

**Inline assembly or inline IR?** No. Section 5 shows both and what they would cost.

## What exists

- **K1's loops** (MYLA-2034, MYLA-2231 and MYLA-2232 on the branch `claude/k1-nn-float32`, not merged): eight loops in `selfhost/runtime_vectors.my`, 708 lines that write assembly for SSE2, NEON and simd128, as primitives only std may call. They reach C's speed. Each new loop would be another 60 to 100 lines in three instruction sets.
- **D645** put vector types off until three loops are on record that somebody needed and K1's set doesn't cover. They are now: the three of nn's optimizer (`fade_and_add`, `fade_and_add_squares`, `step_down` in [[lib/nn/kernels.my]]). The passes of `gaussian_blur` and `resize` in [[lib/std/image/imgproc.my]] are candidates besides.
- **Functions the compiler knows by name** exist: `list.filled` has a body in [[lib/std/list.my]], and the lowering and the interpreter replace a call of it. The proposal is that mechanism, for more functions.
- **Floats live in registers** on x86-64 (`%xmm2` to `%xmm15`) and aarch64. When [[Project/Proposals/Hardware-acceleration]] estimated vector types at 3,000 to 5,000 lines, the aarch64 half of that was missing. Vectors use the same registers.
- **Element checks leave loops** ([[MYLA-1919]]). The pass already takes an index of the form `start + 4 * q`: for `for q in 0..n / 4 { let j = q * 4; s += xs[y + j] * xs[y + j + 3] }` today's compiler makes one test before the loop and none in it.

The rule over everything is D640: the same bits, interpreted and built, on every target.

## 1. Vector types

### The types

128 bits, as D641 says: what SSE2, NEON and simd128 share, so nothing is detected.

| Lanes | Floats | Signed | Unsigned | Mask |
| --- | --- | --- | --- | --- |
| 16 | | `int8x16` | `uint8x16` | `bool8x16` |
| 8 | | `int16x8` | `uint16x8` | `bool16x8` |
| 4 | `float32x4` | `int32x4` | `uint32x4` | `bool32x4` |
| 2 | `float64x2` | `int64x2` | `uint64x2` | `bool64x2` |

- **Names.** The lane's type and the count, as Myla spells its numbers. They come from `std.simd` by an import, so no program's name is taken.
- **Wider on demand: no.** AVX2 gave nn 2 to 7 % over SSE2. A kernel that writes `Reals.width()` for its step and names its type once in a `typealias` moves to another width by one line.
- **A length as a parameter** (`Simd<T, 4>`) needs number parameters in generics, which Myla lacks. The trait `Vector<T>` covers what such code wants most: one function for `float32` and `float64`.

### The module, in today's Myla

What `std.simd` would say about one type, shortened. This block is a whole program and runs today:

```myla
trait Vector<T> {
    fun width() -> int
    fun splat(x: T) -> Self
    fun load(xs: [T], i: int) -> Self
    fun lane(self, k: int) -> T
}

struct float32x4 { priv l0: float32, priv l1: float32, priv l2: float32, priv l3: float32 }

impl Vector<float32> for float32x4 {
    fun width() -> int { return 4 }
    fun splat(x: float32) -> float32x4 { return float32x4 { l0: x, l1: x, l2: x, l3: x } }
    fun load(xs: [float32], i: int) -> float32x4 {
        return float32x4 { l0: xs[i], l1: xs[i + 1], l2: xs[i + 2], l3: xs[i + 3] }
    }
    fun lane(self, k: int) -> float32 {
        return match k { 0 => self.l0, 1 => self.l1, 2 => self.l2, 3 => self.l3, _ => panic("no such lane") }
    }
}

impl Add for float32x4 {
    fun add(self, o: float32x4) -> float32x4 {
        return float32x4 { l0: self.l0 + o.l0, l1: self.l1 + o.l1, l2: self.l2 + o.l2, l3: self.l3 + o.l3 }
    }
}

impl float32x4 {
    // neighbours first
    fun sum(self) -> float32 { return (self.l0 + self.l1) + (self.l2 + self.l3) }
}

impl<T> [T] {
    fun store<V: Vector<T>>(var self, i: int, v: V) {
        // the last one first, so that a vector past the end writes nothing
        self[i + V.width() - 1] = v.lane(V.width() - 1)
        for k in 0..V.width() - 1 { self[i + k] = v.lane(k) }
    }
}

fun main() {
    var xs: [float32] = [1.0, 2.0, 3.0, 4.0, 5.0]
    xs.store(1, float32x4.load(xs, 1) + float32x4.splat(10.0))
    print(f"{xs[1]} {xs[4]} {float32x4.load(xs, 0).sum()}")
}
// output:
// 12 15 40
```

- **Built as it stands it is slow**: 6 to 53 times a plain loop's time, as each lane is a field in memory. So a back end must know the types. All three can.
- **`std.simd` would be generated**, as `std.int` and the linear algebra are ([[MYLA-2241]]).

### The operations

| | Operations | Remarks |
| --- | --- | --- |
| Make | `splat(x)`, `float32x4_of(a, b, c, d)`, `load(xs, i)` | |
| Take apart | `lane(k)`, `xs.store(i, v)` | |
| Floats | `+ - * /`, `-v`, `sqrt()`, `abs()`, `min`, `max` | exact to the last bit on every target |
| Integers | `+ -`, `*` of 16- and 32-bit lanes, `shl(n)`, `shr(n)`, `bitand`, `bitor`, `bitxor`, `add_saturating`, `sub_saturating` of 8- and 16-bit lanes, `min`, `max` | `&` and `\|` have no operator trait today; one can come later |
| Compare | `eq`, `lt`, `le` | give a mask; `<` itself must be a `bool` |
| Masks | `all()`, `any()`, `v.select(mask, w)` | `v`'s lane where the mask is true, else `w`'s |
| Convert | `v.to_int32x4()`, `v.to_float32x4()`, `bytes.low()`, `bytes.high()`, `a.narrow(b)` | as `as` does for one number: too large is the largest, NaN is 0 |
| The same bits | `words()`, `bytes()`, `bits()` | the first byte lowest, on every target |
| Move lanes | `zip_low`, `zip_high`, `low_halves`, `high_halves`, `splat_lane(k)`, `reversed()` | |
| Add up | `sum()` | |

**Left out, each for a reason:**

- A shuffle by any indexes of bytes: SSE2 has no such instruction (`pshufb` is SSSE3). The named moves are one instruction or two everywhere.
- Integer division, products of 64-bit lanes, a shift count for each lane: at least one target would go lane by lane.
- `mul_add` and the estimates `rcp` and `rsqrt`: see below.

### Which sums keep the bits

A float addition rounds, so the order counts. The numbers 1/1 to 1/1000 added in `float32`, one after the other and in four lanes:

```myla
fun main() {
    let xs: [float32] = [for i in 0..1000 { 1.0f32 / ((i + 1) as float32) }]
    var line = 0.0f32
    for x in xs { line += x }
    var (a, b, c, d) = (0.0f32, 0.0f32, 0.0f32, 0.0f32)
    for q in 0..250 {
        a += xs[4 * q]
        b += xs[4 * q + 1]
        c += xs[4 * q + 2]
        d += xs[4 * q + 3]
    }
    print(line)
    print((a + b) + (c + d))
}
// output:
// 7.4854784
// 7.4854727
```

- **The compiler never chooses the order; the source does.** Whoever writes `sums = sums + v` has chosen four sums, and gets the same bits everywhere. That isn't the plain loop's result, and the code shows it.
- **`sum()` has one fixed order**, neighbours first: `(l0 + l1) + (l2 + l3)`. It is `faddp` twice on NEON, two shuffles and two additions on the others.
- **Integer sums** may be split in any way.
- **`min` and `max`** follow the scalar methods of `std.float`: a NaN gives way to the other number. On x86-64 that is four or five instructions, on NEON `fminnm` (with zeros of either sign to be checked). Who wants the single instruction writes `a.select(a.lt(b), b)`.
- **The bits of a NaN** that a computation makes follow the processor, as they do for single numbers today ([[Architecture/IR]]).

### Integers wrap in every build

`+`, `-` and `*` of integer vectors wrap under `myla run` too, where `int` traps. A check in each lane would cost more than the operation. This is the one place where a vector differs from its lanes' operators, so the page must say it first. The other way is to have only `wrapping_add` and its siblings; it is safer to read and heavier to write. **Open question 1.**

### Loads, stores and their checks

- `float32x4.load(xs, i)` is one check, of `i` to `i + 3`, and one `movups`. An index outside is the usual index error.
- In a loop the check moves in front of it by [[MYLA-1919]]'s pass, which has to learn that an access may be 16 bytes wide.
- **It matters:** 0.071 ns a step for four rows added with the check before the loop, 0.160 with it inside.
- **No alignment.** `movups`, `ldr q` and `v128.load` take any address. The API doesn't mention it, and spilled vectors need no aligned frame.
- **The rest of a row** is a plain loop after the vector loop. `load_part(xs, i, n)`, with zeros for what is missing, can come later.

### What each tool does

| | |
| --- | --- |
| Checker | nothing: structs, traits and methods |
| Interpreter | nothing: runs the bodies, about as slow as the plain loop |
| IR | a vector type: 16 bytes wherever it is stored, one temporary; one intrinsic, `vec <op>`, with the operation as its argument |
| x86-64 | the float registers it already hands out, with 16-byte spills; one SSE2 instruction or a fixed sequence for each operation |
| aarch64 | the same with `v` registers |
| wasm32 | a local of type `v128`; clang gets `-msimd128` (D644) |
| Calls | nothing new: a vector is passed and returned through memory, as a struct is. Kernels keep them in locals |
| A target without vectors | compiles the bodies: right, but slower than a plain loop. No target planned lacks them; macOS has NEON or SSE2 |
| Language server | nothing: hover and completion read the module |

**Vectors must be in registers from the first step.** Keeping each in the frame between two operations would be the small change, and it gains next to nothing (the table below): 0.29 ns a step for four rows where the plain loop takes 0.35, and 0.46 to 0.69 for the dot products where it takes 0.25.

### K1's kernels and the optimizer in the new form

This is the whole source, 158 lines with its comments, in place of 708 lines of assembly writers. It uses nothing from outside today's language except the module. In the scratch copy it checks and gives the plain loops' bits in 128 cases (rows of 0 to 17 numbers, `-0.0` among them, pixels that aren't opaque) in the interpreter, on x86-64 Linux, on aarch64 under qemu, on Windows under Wine and on wasm32 under Node. With two additions of `add_rows4` swapped, the same cases report 5 wrong.

```myla fragment
from std.simd import float32x4, uint8x16, uint16x8, uint32x4, float32x4_of, uint16x8_of, Vector

typealias Real = float32
typealias Reals = float32x4

pub struct Tensor { data: [Real] }

impl Tensor {
    // self[to + j] += k * ys[y + j]      (K1's __vec_row)
    fun add_row(var self, to: int, ys: [Real], y: int, n: int, k: Real) {
        let lanes = Reals.width()
        let ks = Reals.splat(k)
        for q in 0..n / lanes {
            let j = q * lanes
            self.data.store(to + j, Reals.load(self.data, to + j) + ks * Reals.load(ys, y + j))
        }
        for j in n / lanes * lanes..n { self.data[to + j] += k * ys[y + j] }
    }

    // four rows of `n` numbers at once      (__vec_rows4)
    fun add_rows4(var self, to: int, ys: [Real], y: int, n: int, k0: Real, k1: Real, k2: Real, k3: Real) {
        let lanes = Reals.width()
        let (v0, v1, v2, v3) = (Reals.splat(k0), Reals.splat(k1), Reals.splat(k2), Reals.splat(k3))
        let (y1, y2, y3) = (y + n, y + 2 * n, y + 3 * n)
        for q in 0..n / lanes {
            let j = q * lanes
            let sum = v0 * Reals.load(ys, y + j) + v1 * Reals.load(ys, y1 + j) + v2 * Reals.load(ys, y2 + j) + v3 * Reals.load(ys, y3 + j)
            self.data.store(to + j, Reals.load(self.data, to + j) + sum)
        }
        for j in n / lanes * lanes..n {
            self.data[to + j] += k0 * ys[y + j] + k1 * ys[y1 + j] + k2 * ys[y2 + j] + k3 * ys[y3 + j]
        }
    }

    // self = keep * self + k * a
    fun fade_and_add(var self, keep: Real, a: Tensor, k: Real) {
        let lanes = Reals.width()
        let n = self.data.len()
        let (keeps, ks) = (Reals.splat(keep), Reals.splat(k))
        for q in 0..n / lanes {
            let i = q * lanes
            self.data.store(i, keeps * Reals.load(self.data, i) + ks * Reals.load(a.data, i))
        }
        for i in n / lanes * lanes..n { self.data[i] = keep * self.data[i] + k * a.data[i] }
    }

    // self = keep * self + k * a * a
    fun fade_and_add_squares(var self, keep: Real, a: Tensor, k: Real) {
        let lanes = Reals.width()
        let n = self.data.len()
        let (keeps, ks) = (Reals.splat(keep), Reals.splat(k))
        for q in 0..n / lanes {
            let i = q * lanes
            let x = Reals.load(a.data, i)
            self.data.store(i, keeps * Reals.load(self.data, i) + ks * x * x)
        }
        for i in n / lanes * lanes..n { self.data[i] = keep * self.data[i] + k * a.data[i] * a.data[i] }
    }

    // self -= rate * a / (sqrt(share * squares) + epsilon)
    fun step_down(var self, rate: Real, a: Tensor, squares: Tensor, share: Real, epsilon: Real) {
        let lanes = Reals.width()
        let n = self.data.len()
        let (rates, shares, epsilons) = (Reals.splat(rate), Reals.splat(share), Reals.splat(epsilon))
        for q in 0..n / lanes {
            let i = q * lanes
            let root = (shares * Reals.load(squares.data, i)).sqrt()
            self.data.store(i, Reals.load(self.data, i) - rates * Reals.load(a.data, i) / (root + epsilons))
        }
        for i in n / lanes * lanes..n { self.data[i] -= rate * a.data[i] / ((share * squares.data[i]).sqrt() + epsilon) }
    }

    // self[to + r] += xs[x..] · row r of ys, for the `rows` rows of `n`      (__vec_dots)
    //
    // The lanes hold the sums of four different rows, so each sum adds in
    // its own order; the rows are turned four by four.
    fun add_dots(var self, to: int, xs: [Real], x: int, ys: [Real], y: int, n: int, rows: int) {
        for group in 0..rows / 4 {
            let r0 = y + 4 * group * n
            let (r1, r2, r3) = (r0 + n, r0 + 2 * n, r0 + 3 * n)
            var sums = float32x4.splat(0.0)
            for q in 0..n / 4 {
                let p = 4 * q
                let a = float32x4.load(ys, r0 + p)
                let b = float32x4.load(ys, r1 + p)
                let c = float32x4.load(ys, r2 + p)
                let d = float32x4.load(ys, r3 + p)
                let (ab, cd) = (a.zip_low(b), c.zip_low(d))
                let (ab2, cd2) = (a.zip_high(b), c.zip_high(d))
                let v = float32x4.load(xs, x + p)
                sums = sums + v.splat_lane(0) * ab.low_halves(cd)
                sums = sums + v.splat_lane(1) * ab.high_halves(cd)
                sums = sums + v.splat_lane(2) * ab2.low_halves(cd2)
                sums = sums + v.splat_lane(3) * ab2.high_halves(cd2)
            }
            for p in n / 4 * 4..n {
                sums = sums + float32x4.splat(xs[x + p]) * float32x4_of(ys[r0 + p], ys[r1 + p], ys[r2 + p], ys[r3 + p])
            }
            self.data.store(to + 4 * group, float32x4.load(self.data, to + 4 * group) + sums)
        }
        for r in rows / 4 * 4..rows {
            var s: Real = 0.0
            for p in 0..n { s += xs[x + p] * ys[y + r * n + p] }
            self.data[to + r] += s
        }
    }
}


pub struct Pixels { data: [uint8] }

impl Pixels {
    // A colour of alpha `a` over the opaque pixels among `n` from `at` on     (__vec_blend)
    fun blend(var self, at: int, n: int, r: int, g: int, b: int, a: int) {
        let keep = uint16x8.splat((255 - a) as uint16)
        // the colour's part of each channel and the rounding: r g b a r g b a
        let (ra, ga, ba, aa) = ((r * a + 128) as uint16, (g * a + 128) as uint16, (b * a + 128) as uint16, (255 * a + 128) as uint16)
        let add = uint16x8_of(ra, ga, ba, aa, ra, ga, ba, aa)
        let colours = uint32x4.splat(0x00FFFFFF)
        let ones = uint32x4.splat(0xFFFFFFFF)
        for q in 0..n / 4 {
            let i = at + 16 * q
            let px = uint8x16.load(self.data, i)
            if px.words().bitor(colours).eq(ones).all() {
                let low = px.low() * keep + add
                let high = px.high() * keep + add
                self.data.store(i, (low + low.shr(8)).shr(8).narrow((high + high.shr(8)).shr(8)))
            } else {
                for p in 0..4 { self.blend_one(i + 4 * p, r, g, b, a) }
            }
        }
        for p in n / 4 * 4..n { self.blend_one(at + 4 * p, r, g, b, a) }
    }

    fun blend_one(var self, i: int, r: int, g: int, b: int, a: int) {
        if self.data[i + 3] != 255 { return }
        self.data[i] = ((((self.data[i] as int) * (255 - a) + r * a + 128) * 257) >> 16) as uint8
        self.data[i + 1] = ((((self.data[i + 1] as int) * (255 - a) + g * a + 128) * 257) >> 16) as uint8
        self.data[i + 2] = ((((self.data[i + 2] as int) * (255 - a) + b * a + 128) * 257) >> 16) as uint8
    }

    // RGBA to BGRX, the fourth byte 255      (__vec_swap_rb)
    fun set_swapped(var self, src: [uint8]) {
        let (ends, green, opaque) = (uint32x4.splat(0x00FF00FF), uint32x4.splat(0x0000FF00), uint32x4.splat(0xFF000000))
        for q in 0..src.len() / 16 {
            let v = uint8x16.load(src, 16 * q).words()
            let rb = v.bitand(ends)
            self.data.store(16 * q, rb.shl(16).bitor(rb.shr(16)).bitand(ends).bitor(v.bitand(green)).bitor(opaque).bytes())
        }
        for p in src.len() / 16 * 4..src.len() / 4 {
            self.data[4 * p] = src[4 * p + 2]
            self.data[4 * p + 1] = src[4 * p + 1]
            self.data[4 * p + 2] = src[4 * p]
            self.data[4 * p + 3] = 255
        }
    }
}
```

What the source gains over fixed loops: a `typealias` changes the width of all of it, nn needs no public module of row operations in std, and the next loop is one more function here.

### How fast

Nanoseconds a step (a multiply-add, a number, a pixel), x86-64, the fastest of many runs. The proposed form is C with one SSE2 intrinsic for each operation of the source above, in the source's order, not unrolled (`gcc -O1`): what a back end gives that maps one method to one instruction.

| Loop | Plain Myla | K1's loops | The form, checks before the loop | checks in it | vectors in memory |
| --- | --: | --: | --: | --: | --: |
| four rows added, `float32` | 0.354 | 0.064 | 0.071 | 0.160 | 0.286 |
| dot products, `float32`, four rows at once | 0.245 | | 0.173 | 0.208 | 0.685 |
| the same, eight rows at once | | 0.173 | 0.173 | 0.203 | 0.456 |
| blend of a pixel | 3.54 | 0.540 | 0.598 | 0.611 | 2.00 |
| RGBA to BGRX | 0.619 | 0.246 | 0.303 | 0.401 | 0.971 |
| `fade_and_add` | 0.693 | none | 0.176 | 0.267 | 0.455 |
| `fade_and_add_squares` | 0.811 | none | 0.175 | 0.276 | 0.573 |
| `step_down` (a root and a division) | 3.39 | none | 0.517 | 0.517 | 0.860 |

- **K1's loops stay 0 to 23 % faster**, by hand-kept pointers. That is the price of the general form.
- **The epochs** at the top of the page were measured in nn itself: K1's branch with its patch, the runtime's loops and the optimizer's three replaced by the same C, 3,000 images (dense) and 300 (convolutional). The dot products took eight rows at once there, as K1's do; the source above takes four. A single row added stayed K1's loop.
- **Not measured:** a real back end, whose registers and addresses will be somewhat worse than gcc's; times on aarch64 and wasm32. K1 counted 23 % and 39 % fewer instructions for the two networks on aarch64 with its loops. The machine ran about a quarter slower than on K1's day (its dense epoch then: 120 plain, 86 with its loops), so only numbers of one table compare.

**Alternatives for section 1**

| | For | Against |
| --- | --- | --- |
| **Structs with bodies that back ends know** (recommended) | no change to checker, interpreter or grammar; no seed; the body is the specification | the compiler holds a table of names that must match the module, which a test checks |
| Builtin types like `int32` | operators and `as` could work as for numbers | a type in the checker, some 100 builtins, the interpreter written by hand, `Stage:` commits |
| K1's way: more fixed loops | the fastest | assembly for three machines for each loop, and only std can add one |
| `Simd<T, N>` | one name for all | number parameters in generics first |

## 2. Bit and arithmetic operations

`std.int` has `count_ones`, `leading_zeros`, `trailing_zeros`, and `saturating_*`, `checked_*` and `overflowing_*` for every integer type, all in Myla. The builtin `wrapping_*` are one instruction. What is missing is some operations, and the instruction behind the ones that exist.

| Method | Today | x86-64 (always there) | aarch64 | wasm32 |
| --- | --- | --- | --- | --- |
| `x.rotate_left(n)`, `rotate_right` | **new** | `rol`, `ror` | `ror` | `rotl`, `rotr` |
| `x.swap_bytes()` | **new** | `bswap` | `rev` | the body |
| `x.mul_high(y)` of 64-bit integers | **new** | `mul`, `imul` | `umulh`, `smulh` | the body |
| `x.add_carry(y, c)`, `sub_borrow` (the result and the carry) | **new** | `adc`, `sbb` | `adcs`, `sbcs` | the body |
| `x.leading_zeros()`, `trailing_zeros()` | body | `bsr`, `bsf` and a test for 0 | `clz`, `rbit` with `clz` | `clz`, `ctz` |
| `x.count_ones()` | body | the body: `popcnt` came later | `cnt` with `addv` | `popcnt` |
| `x.saturating_add(y)` and the like | body | the body | the body | the body |
| `x.to_bits()`, `float.from_bits(b)` | one instruction | done | done | done |

- **Where they live:** methods of the integer types, in `std.int`, beside their siblings and with no import. A module `std.bits` would split one family in two.
- **Not offered: the fused multiply-add.** It rounds once where `a * b + c` rounds twice, so the last bit differs. In [[Project/Proposals/Hardware-acceleration]] nn's prediction changed with it. x86-64 has it only since AVX2 and simd128 doesn't, so a version with the same bits everywhere would be computed in software, slower than the two operations.
- **`popcnt` on x86-64** would take 0.39 ns where today's body takes 1.8. D641's "nothing is detected" rules it out, and only `std.image.imgproc`'s feature matching would notice.

The bodies are ordinary Myla. This one runs today, and would move to `std.int`:

```myla
impl uint32 {
    // The bits moved `n` places up, those pushed out coming in below.
    fun rotate_left(self, n: int) -> uint32 {
        let k = (n & 31) as uint32
        return (self << k) | (self >> ((32 - k) & 31))
    }
}

impl uint64 {
    // The high 64 bits of the 128-bit product.
    fun mul_high(self, other: uint64) -> uint64 {
        let (a, b) = (self & 0xffffffff, self >> 32)
        let (c, d) = (other & 0xffffffff, other >> 32)
        let mid = ((a * c) >> 32) + ((a * d) & 0xffffffff) + ((b * c) & 0xffffffff)
        return b * d + ((a * d) >> 32) + ((b * c) >> 32) + (mid >> 32)
    }
}

fun main() {
    print(f"{0x80000001u32.rotate_left(4):#x} {0x80000001u32.rotate_left(0):#x}")
    print(0xffffffffffffffffu64.mul_high(0xffffffffffffffff) == 0xfffffffffffffffe)
}
// output:
// 0x18 0x80000001
// true
```

### Who uses them today

| Where | By hand now | With the method |
| --- | --- | --- |
| [[lib/std/digest.my]], SHA-256, 224 times in the unrolled rounds | the word doubled to 64 bits, then shifted | two or three rotations |
| the same, MD5 and SHA-1 | `t = a >> 25u32; a = (a << 7u32) \| t` | `a.rotate_left(7)` |
| [[lib/std/random.my]] | `(x << 7) \| (x >> 57)`, and a `mul_hi` of its own | `x.rotate_left(7)`, `x.mul_high(n)` |
| [[lib/std/image/imgproc.my]] | its own `popcount64` | `count_ones`, which `std.int` has |
| [[lib/std/bigint.my]] | 32-bit limbs in `uint64` sums, seven loops | 64-bit limbs with `add_carry` and `mul_high`: a rewrite, a task of its own |
| [[lib/std/rt.my]] | the primitives `__rotl`, `__bsr64` | stay: the seed compiles them |

SHA-256's Σ1, before:

```myla fragment
x = e as uint64; x = (x << 32u64) | x; y = x >> 6u64; y = (x >> 11u64) ^ y; y = (x >> 25u64) ^ y; t = y as uint32
```

and after (proposed; the method doesn't exist yet):

```myla fragment
t = e.rotate_right(6) ^ e.rotate_right(11) ^ e.rotate_right(25)
```

**What it gives.** Measured by C beside Myla: the generator's `next_u64` 2.9 ns today, 1.2 in C with `rol`; `mul_hi` 4.6 against 2.1; `leading_zeros` 3.7 against 0.9; `trailing_zeros` 2.1 against 0.7. For SHA-256, C with rotations takes 14 % less than C that doubles the word, so I estimate 6.3 ms a MiB instead of 7.3. The C numbers hold gcc's better code around the instruction as well: they are bounds, not forecasts.

**Alternatives.** The compiler could recognise `(x << k) \| (x >> (32 - k))`, as C compilers do. That speeds up existing code with no new name, but nobody can see whether it worked. The method is clearer, and the pattern can be added later.

## 3. Raw memory and system calls outside std

Today a program's `__load64` is a type error (D152), and `std.platform` can't be imported. A package that drives a device, maps a file or shares memory with C can't be written.

**The shape I would fix now, to build when a package needs it:** a module `std.raw`, and a consent on both sides in the manifests. The package says why it needs it; the program that depends on it allows it.

```toml
# gpu/myla.toml, the package (proposed)
[package]
name = "gpu"
raw = "maps the driver's buffers"

# the program's myla.toml (proposed)
[dependencies]
gpu = { path = "../gpu", raw = true }
```

```myla fragment
// proposed: std.raw doesn't exist
import std.raw as raw

fun first_word(fd: int64, size: int) -> Result<uint32, raw.RawError> {
    let page = raw.map_file(fd, size)?      // a Block: an address and a length
    defer { page.close() }
    return Ok(page.load32(0))               // checked against the block's length
}
```

| | |
| --- | --- |
| Allowed | `Block`s from `alloc`, `map_file` and `at(address, length)`; loads, stores and copies in them, each checked against the length; `raw.syscall(number, [arguments])` |
| Stays std's | everything that touches ownership or a task's frame: `__list_of`, `__str_of`, `__rt_…`, `__run_frame`, `__call_code`. A mistake there breaks the program far from its cause |
| Interpreter | has no memory to give: `raw memory needs a built program`. `myla run` builds, `myla test` needs `--native` |
| `myla check` | names the packages: `ok (raw memory: gpu)` |

The errors would read (proposed):

```text
module error: cannot import 'std.raw': package 'gpu' doesn't ask for raw memory
help: raw = "<why>" under [package] in its myla.toml

manifest error: package 'gpu' uses raw memory ("maps the driver's buffers")
help: raw = true in this dependency allows it
```

**Not now.** Nobody has needed it so far, and calling C ([[MYLA-166]]) needs the same consent, the same `Block` and the same words in `myla check`. Designing the two together costs less than two gates.

**Alternatives.** An attribute on the function (`#allow(raw)`) is seen by whoever reads the function, not by whoever adds the dependency. A flag of `myla build` is forgotten in a script. Leaving it closed for good keeps every package safe and sends such code into std.

## 4. Vectorizing plain loops

**What could be done without changing a bit:** loops whose turns don't depend on each other (`out[i] = a[i] * k + b[i]`, floats included) and sums of integers. Two lists can't overlap in Myla, so the check C compilers insert isn't needed. **What can't:** sums of floats, and so every dot product; loops that leave early, look things up in tables or grow a list.

**How much there is.** Every innermost loop of `lib/std`, `lib/nn` and `lib/ui` outside tests, sorted by its text (a script, so roughly):

| 3,608 innermost loops | |
| --- | --: |
| `while` loops | 1,536 |
| over a list or an iterator | 973 |
| grow a list, string or map | 299 |
| have an `if` | 202 |
| **element by element** | **186** |
| leave early or `match` | 169 |
| call something | 98 |
| a running value, sums among them | 68 |
| others (strides, tables) | 77 |

- **5 % of the loops**, and 68 of the 186 only fill or copy a list, which a block copy does better.
- Of the rest, 68 are in `imgproc` and 11 in nn. Those are the ones the vector types would rewrite by hand in any case. Many others run over the three or four samples of a pixel.
- **Of the time:** in the table of [[Project/Proposals/Hardware-acceleration#where-the-time-goes]] it would reach nn's four rows and its optimizer, the blur's passes and a fifth of `resize`. It wouldn't reach the dot products, the blend, `deflate`, `inflate`, the hashes, `std.regex` or the compiler.

**What it needs:** the vector operations of section 1 in all back ends; [[MYLA-1919]]'s second version of a loop, which has the analysis and the checks; the rest loop; and a test that a loop has no way out. I estimate 700 to 1,200 lines.

**Recommendation: not now.** After section 1 the loops that matter are written with vectors. It comes back when three loops outside `imgproc` and nn are on record that are element by element, slow, and that nobody wants to write by hand. What a back end should do before that is fill and copy loops as block operations.

## 5. A block of assembly or IR

What the friend asked about could look like this (none of it exists):

```myla fragment
// assembly: one text for each machine
fun rotate(x: uint64, n: uint64) -> uint64 {
    return asm {
        x86_64  "movq {n}, %rcx; rolq %cl, {x}"
        aarch64 "neg {n}, {n}; ror {x}, {x}, {n}"
        wasm32  "local.get {x}; local.get {n}; i64.rotl; local.set {x}"
    }
}

// the compiler's IR: one text for all
fun rotate(x: uint64, n: uint64) -> uint64 {
    return ir(x, n) {
        %r = intr rotl(%x, %n)
        ret %r
    }
}
```

**Assembly** is out by the rules we have. The interpreter can't run it, nothing holds the three texts to the same result, and each new target breaks every program with such a block.

**The IR** is one text and could be interpreted, but:

1. **It isn't stable enough to be a language.** `selfhost/ir.my` has been changed by 42 commits since 27 October. On 25 December the meaning of a `float32` temporary changed from a double to a single's 32 bits (D690): every block with a `float32` written before would have compiled and computed something else. D85 promises stability to our back ends, which change in the same commit, not to programs.
2. **What is dangerous stays dangerous.** The IR says who owns a value and when a slot is open. The verifier learned the second rule on 24 December, when moves made it matter ([[MYLA-2090]], D686). And K1 found by accident that a call's last argument was loaded too late ([[MYLA-2230]]): the assumptions between instructions are ours to break, and a program's to be broken by.
3. **The interpreter runs the syntax tree, not the IR.** It would need a second interpreter. The IR has a printer and no parser, which would come too.

**A restricted form**, with only arithmetic on numbers and vectors, no memory, no jumps and no ownership, avoids all three. What is left are the operations of sections 1 and 2 in another notation: `intr rotl(%x, %n)` for `x.rotate_left(n)`. It adds no speed, because the back end sees the same operations in both, and it loses the checker's messages, completion and reading order. So it adds nothing.

**The answer to the friend:** no inline assembly; vector types and bit operations that are methods, the same on every machine, and run in the interpreter too.

## 6. Cost and order

Sizes are changed or new lines, judged by what stands beside them: K1's loops (708 lines), `float32` in three back ends (about 400), [[MYLA-1919]]'s pass. No part was built.

| | Task | Lines | Touches | `Stage:` |
| --- | --- | --: | --- | --- |
| 1 | [[MYLA-2240]] Functions a back end knows, first the bit operations | 500–800 | lowering, `ir.my`, three back ends, `std.int` | no |
| 2 | [[MYLA-2241]] `std.simd` in Myla, generated, internal at first | 300 of generator, 3,000 generated | `lib/std`, `scripts` | no |
| 3 | [[MYLA-2242]] Vectors in the IR and on x86-64 | 900–1,400 | `ir.my`, lowering, `ir_x86.my` | no |
| 4 | [[MYLA-2243]] on aarch64 | 500–800 | `ir_a64.my` | no |
| 5 | [[MYLA-2244]] on wasm32 | 400–600 | `ir_wasm.my`, clang's flag | no |
| 6 | [[MYLA-2245]] Their checks before the loop | 150–300 | `loopchecks.my` | no |
| 7 | [[MYLA-2246]] nn, `std.pixels` and `std.draw` rewritten and measured | 300–400 | `lib` | no |
| 8 | [[MYLA-2247]] `std.simd` public: its page, the tutorial's, the skill | texts | `docs` | no |
| 9 | [[MYLA-2248]] `std.digest` and `std.random` with the bit operations | 300, most of them shorter | `lib/std` | no |
| | [[MYLA-2249]] blur, `resize` and others of `imgproc` with vectors | 300–600 | `lib/std` | no |
| later | [[MYLA-2250]] Plain loops vectorized | 700–1,200 | IR passes | no |
| later | [[MYLA-2251]] Raw memory for packages, with [[MYLA-166]] | 600–900 | manifest, checker, `lib/std` | only if std's own sources use it |

Vector types come to about 2,300 to 3,500 lines written by hand, less than the 3,000 to 5,000 estimated on 24 December, because the checker, the interpreter and the calls are untouched and aarch64 has registers for floats.

**Why no `Stage:` commit.** D207 asks for one when the sources the seed compiles use something it doesn't know. An old seed that meets `x.rotate_left(7)` in `std.digest` compiles the body, slower and right. So I propose it as a rule for every such function: **a body in Myla first, the instruction second.** Of the seven commits of seeds since 16 November four were for new primitives (`__read_link`, `__clock_ts`, calls of Windows' windows). System calls have no body to fall back on, so the rule doesn't end `Stage:` commits. It keeps optimizations out of them.

**What holds the two together.** The compiler gets a debugging flag, like `--no-inline`, that calls the bodies. One test runs every operation both ways, on every target, over ordinary and awkward numbers (NaN, both zeros, the largest and smallest) and compares bits.

### What becomes of K1's loops

They are finished, tested and measured, and stay on their branch as the yardstick (D781, in place of the proposals D767 and D768; D771 is dropped).

| | For | Against |
| --- | --- | --- |
| **Not merged; kept on the branch until [[MYLA-2246]] has matched them** (recommended) | nothing public to take back; no assembly to maintain | nn's dense epoch stays at 120 ms, not 86, until then |
| Merged now, replaced later | the gain at once | nn is no part of std, so its use needs the public module `std.linalg.rows`, which would then be there for good or break somebody's program |
| Merged and kept for good | the last 0 to 23 % | two ways of doing one thing |

- **nn in `float32`** is a commit of its own (`cc1e05fb`) and doesn't depend on the loops. It should be merged now: 146 to 120 ms on K1's day, half the memory.
- **K1's cases** (`tests/burn/data/vector_loops.my`) and its probes move to [[MYLA-2246]] as the yardstick.
- **If vector types are declined or put off for longer**, K1's loops should be merged, `std.linalg.rows` with them.

## What was measured, and what wasn't

On the Xeon at 2.1 GHz of the earlier pages, 4 virtual cores, other work now and then, times the fastest of several runs.

- **Measured:** the tables of nanoseconds, the epochs, the sameness of the bits on five hosts, the count of loops, the versions with vectors in memory and checks in the loop.
- **Stand-ins:** the proposed form is gcc's code for the same operations, not Myla's.
- **Estimated:** every number of lines; SHA-256 with rotations.
- **Not tried:** times on aarch64 and wasm32; vectors under the debugger (a lane's place in memory changes, so [[selfhost/dwarf.my]] has to know); programs with hundreds of live vectors.

The prototype is in no branch. Its essential parts, the module's shape and the kernels, are on this page in full.

## Proposed decisions

| | Proposal | Recommendation | Reason | Alternatives |
| --- | --- | --- | --- | --- |
| **D775** | Vector types: 128-bit vectors as ordinary structs in a public module `std.simd`, each method with a body in Myla that defines it, and an instruction in its place in every back end. Ends D645's waiting | **Yes** | Its condition is met; no change to checker, interpreter, grammar or seeds; within 0 to 23 % of hand-written loops | builtin types; more fixed loops; `Simd<T, N>` after number parameters |
| **D776** | Names: `float32x4`, `uint8x16`, …, masks `bool32x4`, a trait `Vector<T>`; loads and stores by a list's index, checked; only the moves of lanes that every target does in an instruction or two | **Yes** | Myla's own number names; no raw memory in a program's kernel | `F32x4`; a general `shuffle` that is slow on x86-64 |
| **D777** | Exactness: every operation gives the same bits everywhere; `sum()` adds neighbours first; no fused multiply-add, no estimates; `min`, `max` and conversions as for one number | **Yes** | D640; the source chooses the order, the compiler never does | a "fast" mode, declined in D640 |
| **D778** | `+ - *` of integer vectors wrap in every build | **Yes** | a check in each lane costs more than the operation | only `wrapping_add` and its siblings, no operators |
| **D779** | Bit operations as methods in `std.int`: `rotate_left`, `rotate_right`, `swap_bytes`, `mul_high`, `add_carry`, `sub_borrow` new; the instruction behind the ones that exist | **Yes** | std writes them by hand in five modules | a module `std.bits`; recognising the pattern |
| **D780** | A body first: what a back end computes by an instruction of its own is a function with a body in Myla, and a test holds the two to the same bits | **Yes** | an old seed compiles the body, so an optimization needs no `Stage:` commit; the interpreter needs no twin | primitives without a body, as today |
| **D781** | K1: nn in `float32` is merged now; its vector loops and `std.linalg.rows` aren't, and serve as the yardstick until the kernels are rewritten | **Yes, if D775 is** | no public module and no assembly to take back | merge now and replace; merge for good |
| **D782** | Raw memory for packages: the shape above (`std.raw`, a reason in the package's manifest, the consent in the program's), built with the C interface ([[MYLA-166]]) and not before | **Yes** | no package needs it yet, and C needs the same gate | an attribute; a flag; never |
| **D783** | Plain loops aren't vectorized yet; it comes back with three slow loops on record outside `imgproc` and nn | **Yes** | 5 % of the library's loops, and no sum of floats | directly after D775 |
| **D784** | No inline assembly and no inline IR, in any form | **Yes** | assembly isn't the same on every target; the IR's meaning last changed on 25 December; a safe subset is D775 and D779 in another notation | the restricted form |

The order is that of section 6: 1 to 9, with 4 and 5 side by side after 3.

## Open questions

1. **Integer vectors that wrap** (D778): is one place where `+` doesn't trap under `myla run` acceptable, if the page says it first? Without it a blend reads `low.wrapping_mul(keep).wrapping_add(add)`.
2. **Who is `std.simd` for?** I assume every program. If only std and nn should use it at first, it stays internal after step 7, but nn, a package of its own, then needs a way in.
3. **`popcnt` and AVX2.** Both would need a check of the processor at the start, or a build option such as `--cpu x86-64-v3`. D641 says no; the option wouldn't touch the default build. Is it wanted one day?
