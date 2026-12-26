"""Burn test: float32 results to the last bit (MYLA-1020). A `float32` is
held as a single and computed with single-precision instructions; the
interpreter computes in double and rounds. Both, on every target, have to
give what Python's model of IEEE 754 below says: each operation's result
rounded to nearest once, `%` exact, comparisons and casts, for every pair of
the edge values (subnormals, the largest, infinities, NaN, signed zeros). Then
the places a `float32` can be (elements, fields, payloads, keys, arguments on
both sides of the registers, closures, tasks), and generated programs."""
from __future__ import annotations

import ctypes
import math
import random
import re
import struct
import subprocess
import tempfile
import unittest

from ._native import CAN_BUILD_NATIVE, READS_X86, SKIP_REASON, X86_REASON, run_source_both_now, write_program
from ._tools import STDLIB_ROOT, selfhost_tool
from .test_registers import Generator

_rng = random.Random(1020)

# the operands, by their bits
EDGES = [
    0x00000000, 0x80000000, 0x3F800000, 0xBF800000, 0x00000001, 0x80000001, 0x007FFFFF, 0x00800000, 0x7F7FFFFF,
    0xFF7FFFFF, 0x7F800000, 0xFF800000, 0x7FC00000, 0x3DCCCCCD, 0x3EAAAAAB, 0x40400000, 0x4B800000, 0x4B800001,
    0x3F800001, 0x33800000, 0x1A000000, 0x64FFFFFF, 0xC2F6E979,
] + [_rng.getrandbits(32) for _ in range(5)]


def single(x: float) -> float:
    return ctypes.c_float(x).value


def nearest_single(n: int) -> float:
    """The float32 nearest to the integer `n`, ties to even: rounded once,
    in integers (`single(float(n))` rounds 64 bits twice, MYLA-2110)."""
    drop = max(abs(n).bit_length() - 24, 0)
    m, rest = divmod(abs(n), 1 << drop)
    if 2 * rest > 1 << drop or (2 * rest == 1 << drop and m & 1):
        m += 1
    return math.copysign(math.ldexp(m, drop), n)


def of_bits(b: int) -> float:
    return struct.unpack("<f", struct.pack("<I", b))[0]


def bits(x: float) -> int:
    """`x.to_bits()` of a float32: every NaN is the quiet one (D128)."""
    return 0x7FC00000 if x != x else struct.unpack("<I", struct.pack("<f", x))[0]


def bits64(x: float) -> int:
    return 0x7FF8000000000000 if x != x else struct.unpack("<Q", struct.pack("<d", x))[0]


def divide(a: float, b: float) -> float:
    if b != 0 or a != a:
        return a / b if b != 0 else math.nan
    return math.nan if a == 0 else math.copysign(math.inf, a) * math.copysign(1.0, b)


def remainder(a: float, b: float) -> float:
    if a != a or b != b or math.isinf(a) or b == 0:
        return math.nan
    return math.fmod(a, b)


# (each in double and rounded, which is the single operation's result:
# 53 >= 2 * 24 + 2)
BINARY = [lambda a, b: single(a + b), lambda a, b: single(a - b), lambda a, b: single(a * b),
          lambda a, b: single(divide(a, b)), lambda a, b: single(remainder(a, b))]


def compared(a: float, b: float) -> int:
    return sum(1 << i for i, x in enumerate([a == b, a != b, a < b, a <= b, a > b, a >= b]) if x)


def saturated(x: float, lo: int, hi: int) -> int:
    if x != x:
        return 0
    return hi if x >= hi else lo if x <= lo else int(x)


INTS = {"int8": (-2**7, 2**7 - 1), "int16": (-2**15, 2**15 - 1), "int32": (-2**31, 2**31 - 1), "int64": (-2**63, 2**63 - 1),
        "uint8": (0, 2**8 - 1), "uint16": (0, 2**16 - 1), "uint32": (0, 2**32 - 1), "uint64": (0, 2**64 - 1)}

_LIST = "    let xs: [float32] = [" + ", ".join(f"fl.from_bits32({b}u32)" for b in EDGES) + "]\n"

PAIRS = """import std.float as fl

fun flags(a: float32, b: float32) -> int {
    var n = 0
    if a == b { n += 1 }
    if a != b { n += 2 }
    if a < b { n += 4 }
    if a <= b { n += 8 }
    if a > b { n += 16 }
    if a >= b { n += 32 }
    return n
}

// the comparisons as values, not as branches
fun flag_values(a: float32, b: float32) -> [bool] {
    return [a == b, a != b, a < b, a <= b, a > b, a >= b]
}

fun main() {
""" + _LIST + """    for a in xs {
        for b in xs {
            var n = 0
            for (i, f) in flag_values(a, b).enumerate() { if f { n += 1 << i } }
            print(f"{(a + b).to_bits():x} {(a - b).to_bits():x} {(a * b).to_bits():x} {(a / b).to_bits():x} {(a % b).to_bits():x} {flags(a, b)} {n}")
        }
    }
}
"""

ONE = """import std.float as fl
import std.math as math

fun main() {
""" + _LIST + """    for x in xs {
        print(f"{x.to_bits():x} {(-x).to_bits():x} {x.abs().to_bits():x} {x.sqrt().to_bits():x} {math.to_bits(x as float64):x}")
        print(f"{x as int8} {x as int16} {x as int32} {x as int64} {x as uint8} {x as uint16} {x as uint32} {x as uint64}")
    }
}
"""

# integers whose nearest float32 is a matter of rounding: the least and the
# largest, and around the middles between two float32s by 1, and by what a
# float64 of that size has no digits for (rounding to one first makes a
# middle of them, MYLA-2110)
WHOLE = [0, 1, -1, 7, 127, -128, 255, 2**31 - 1, -2**31, 2**32 - 1, 2**53 - 1, 2**53, 2**53 + 1, 2**63 - 1, -2**63, 2**63,
         2**64 - 1, 2**64 - 2**39 - 1, 2**64 - 2**39, 2**63 - 2**38 - 1, 2**63 - 2**38]
for _e in [24, 25, 31, 32, 53, 54, 60, 62, 63]:
    _half = 1 << (_e - 24)    # half the way from one float32 to the next, from 2**_e on
    for _m in [2**_e + _half, 2**_e + 3 * _half, 2**_e + (2 * _rng.getrandbits(22) + 1) * _half]:
        for _d in [0, 1, (_half >> 18) + 1, _half >> 1]:
            WHOLE += [s * (_m + d) for s in [1, -1] for d in [_d, -_d]]
WHOLE += [_rng.getrandbits(64) for _ in range(20)] + [-_rng.getrandbits(63) for _ in range(20)]
WHOLE = list(dict.fromkeys(WHOLE))

# float64s to round: ties, the least past them, over and under the range
WIDE = [0.1, 1 + 2**-24, 1 + 2**-24 + 2**-52, 1 + 3 * 2**-24, -1 - 2**-24, 3.4028235677973366e38, 3.4028235677973362e38,
        1e300, -1e300, 2**-150, 2**-150 * (1 + 2**-52), 2**-149, 1.1754943508222875e-38, 1e-320, -0.0, 5e-324]


def _conversions() -> tuple[str, list[str]]:
    text, want = "import std.float as fl\n\n", []
    shown = "print(f\"{(v as float32).to_bits():x}\")"
    main = "fun main() {\n"
    for t, (lo, hi) in INTS.items():
        vs = [v for v in WHOLE if lo <= v <= hi]
        # (the literal of the least int64 is out of range)
        lits = [str(v) if v != -2**63 else "-9223372036854775807 - 1" for v in vs]
        main += f"    let of_{t}: [{t}] = [{', '.join(lits)}]\n    for v in of_{t} {{ {shown} }}\n"
        want += [f"{bits(nearest_single(v)):x}" for v in vs]
    # constants, and literals cast where they are
    for t, suffix in [("int64", "i64"), ("uint64", "u64")]:
        vs = [v for v in WHOLE if INTS[t][0] <= v <= INTS[t][1] and abs(v) > 2**53 and v != -2**63]
        for i, v in enumerate(vs):
            text += f"const {t.upper()}_{i}: float32 = {v}{suffix} as float32\n"
            main += f"    print(f\"{{{t.upper()}_{i}.to_bits():x}} {{({v}{suffix} as float32).to_bits():x}}\")\n"
            want.append(f"{bits(nearest_single(v)):x} {bits(nearest_single(v)):x}")
    main += f"    let wide: [float64] = [{', '.join(f'fl.from_bits({bits64(v)}u64)' for v in WIDE)}]\n"
    main += "    for v in wide { print(f\"{(v as float32).to_bits():x} {((v as float32) as float64).to_bits():x}\") }\n}\n"
    want += [f"{bits(single(v)):x} {bits64(single(v)):x}" for v in WIDE]
    return text + main, want


# Chains in which rounding once at the end, or a fused operation, would show
CHAINS = """import std.float as fl

const TENTH: float32 = 0.1

fun poly(x: float32) -> float32 { return ((x * 1.1 + 0.7) * x - 3.3) * x + TENTH }

fun dot(a: [float32], b: [float32]) -> float32 {
    var s: float32 = 0.0
    for i in 0..a.len() { s += a[i] * b[i] }
    return s
}

fun axpy(y0: [float32], k: float32, x: [float32]) -> [float32] {
    var y = y0
    for i in 0..y.len() { y[i] += k * x[i] }
    for i in 0..y.len() { y[i] -= x[i] / 3.0 }
    for i in 1..y.len() { y[i] *= y[i - 1] }
    for i in 1..y.len() { y[i] = y[i - 1] - y[i] }
    for i in 1..y.len() { y[i] = 1.0 / y[i] }
    return y
}

fun mixed(xs: [float32]) -> float64 {
    var s = 0.0
    for x in xs { s += (x as float64) * 0.1 + ((s as float32) * x) as float64 }
    return s
}

fun hold(n: int, x: float32) -> float32 {
    // more singles than there are registers, and calls between them
""" + "".join(f"    var v{i} = x * {i}.3f32\n" for i in range(20)) + """    for k in 0..n {
""" + "".join(f"        v{i} = v{(i + 7) % 20} - poly(v{(i + 3) % 20}) * 0.001f32\n" for i in range(0, 20, 3)) + """    }
    return """ + " + ".join(f"v{i}" for i in range(20)) + """
}

fun main() {
    var a: [float32] = []
    var b: [float32] = []
    for i in 0..41 {
        a.push((i as float32) / 7.0)
        b.push((i as float32) * 0.7 + 0.1)
    }
    print(f"{dot(a, b).to_bits():x}")
    for v in axpy(a, 0.3, b) { print(f"{v.to_bits():x}") }
    print(f"{mixed(a).to_bits():x}")
    print(f"{hold(5, 0.77).to_bits():x}")
    for x in b { print(f"{poly(x).to_bits():x} {x} {x:.3}") }
    // 0.1f32 + 0.2f32 kept in double would be less than 0.3f32's double
    print(TENTH + 0.2f32 == 0.3f32)
    print((TENTH as float64) + 0.2 == 0.3)
    let big: float32 = 3e38
    print(big * 10.0 / 10.0)
    var tiny: float32 = 1.0
    for i in 0..150 { tiny = tiny / 2.0 }
    print(tiny == 0.0)
    print(-tiny)
}
"""

PLACES = """import std.float as fl
import std.task as task

#derive(Eq, Hash)
struct P { x: float32, n: int, y: float32 }

#derive(Eq)
enum Shape { Dot, Circle(float32), Box(float32, int8, float32) }

struct Deep { p: P, l: [float32], o: Option<float32>, t: (float32, bool, float32) }

const RATIO: float32 = 1.6180340

fun many(a: float32, b: int, c: float32, d: float64, e: float32, f: uint8, g: float32, h: float32, i: float32, j: float64, k: float32) -> float32 {
    return a - b as float32 * c + d as float32 / e - f as float32 * g + h * i - j as float32 * k
}

fun turn(n: int, a: float32, b: float32, c: float32, d: float32, e: float32, f: float32, g: float32, h: float32) -> float32 {
    if n == 0 { return a - b * c + d / e - f * g + h }
    become turn(n - 1, h, a, b, c, d, e, f + 0.1, g)
}

fun pair(x: float32) -> (float32, float32) { return (x * 0.1, x / 0.3) }

fun largest<T: Ord>(xs: [T]) -> T {
    var m = xs[0]
    for x in xs { if x > m { m = x } }
    return m
}

fun twice<T: Add<T, T>>(x: T) -> T { return x + x }

fun sum(s: Shape) -> float32 {
    return match s {
        Shape.Dot => 0.5,
        Shape.Circle(r) => r * r * 3.1415927,
        Shape.Box(w, n, h) => w * h + n as float32,
    }
}

actor Mean { total: float32, n: int }

impl Mean {
    fun add(var self, x: float32) -> float32 {
        self.total = self.total + x
        self.n += 1
        return self.total / self.n as float32
    }
}

async fun feed(m: Mean, k: float32) -> float32 {
    let a = k * 0.1
    await task.yield()
    let b = await m.add(1.0)
    await task.yield()
    return a + k
}

fun show(x: float32) { print(f"{x.to_bits():x} {x} {x:.4}") }

#main
async fun main() {
    show(many(1.1, 2, 3.3, 4.4, 5.5, 6, 7.7, 8.8, 9.9, 10.1, 11.11))
    for n in 0..9 { show(turn(n, 1.1, 2.2, 3.3, 4.4, 5.5, 6.6, 7.7, 8.8)) }
    let (u, v) = pair(RATIO)
    show(u)
    show(v)
    var ps = [P { x: 0.1, n: 1, y: -0.0 }, P { x: u, n: 2, y: v }]
    ps[0].x += 0.2
    ps[1].y *= ps[0].x
    for p in ps {
        show(p.x)
        show(p.y)
    }
    print(ps[0] == P { x: 0.3, n: 1, y: 0.0 })
    print(ps[0] == P { x: 0.1f32 + 0.2f32, n: 1, y: 0.0 })
    let shapes = [Shape.Dot, Shape.Circle(1.7), Shape.Box(0.1, -7, 0.7)]
    for s in shapes { show(sum(s)) }
    print(shapes[2] == Shape.Box(0.1, -7, 0.7))
    print(shapes[1] == Shape.Circle(1.7000002))
    var d = Deep { p: ps[1], l: [0.1, 0.2, 0.3], o: Some(0.7), t: (1.5, true, 0.6) }
    let old = d
    d.l[1] = d.t.2 * 0.5
    d.o = Some(d.o.unwrap_or(0.0) * 3.0)
    d.t = (d.t.2, false, d.t.0)
    for e in [old, d] {
        for x in e.l { show(x) }
        show(e.o.unwrap_or(-1.0))
        show(e.t.0 - e.t.2)
    }
    print([0.1f32, 0.2] == [0.1f32, 0.2])
    print((0.1f32, 1) == (0.1f32, 1))
    show(largest([0.1f32, 7.7, -3.0]))
    show(twice(0.1f32))
    var sorted = [3.3f32, -1.1, 0.0, 2.2, -0.5]
    sorted.sort()
    for x in sorted { show(x) }
    // keys: 0.0 and -0.0 are one, a float32 isn't its neighbour
    var m: [float32: float32] = [:]
    for i in 0..30 { m[(i % 10) as float32 * 0.1] = i as float32 / 3.0 }
    m[-0.0f32] = 9.5
    print(m.len())
    for (k, x) in m.items() {
        show(k)
        show(x)
    }
    print(f"{m.contains(0.3f32)} {m.contains(0.1f32 * 3.0)}")
    var keyed: [P: int] = [:]
    keyed[ps[0]] = 1
    keyed[P { x: ps[0].x, n: 1, y: 0.0 }] = 2
    print(keyed.len())
    var tupled: [(float32, int): float32] = [:]
    tupled[(0.1, 1)] = 0.4
    tupled[(0.1, 2)] = 0.5
    show(tupled[(0.1, 1)])
    // closures: a captured single, a function value, a partial application
    var k: float32 = 0.1
    let scale = (x: float32) => x * k + 0.3
    k = 100.0
    show(scale(3.3))
    let part = many(_, 2, 3.3, 4.4, 5.5, 6, 7.7, 8.8, _, 10.1, 11.11)
    show(part(1.1, 9.9))
    let fs = [1.5f32, 2.5].map(scale).map((x) => x / 7.0)
    for x in fs { show(x) }
    // tasks, an actor and a channel
    let mean = Mean { total: 0.0, n: 0 }
    async let a = feed(mean, 0.3)
    async let b = feed(mean, 0.7)
    show(await a)
    show(await b)
    show(await mean.add(0.1))
    let c = task.channel<float32>(4)
    let _ = await c.send(0.1)
    let _ = await c.send(-0.0)
    show((await c.recv()).unwrap_or(5.0))
    show((await c.recv()).unwrap_or(5.0))
}
"""


class Singles(Generator):
    """test_registers' generator with most of its values float32, and
    literals over the whole range."""

    TYPES = ["float32"] * 8 + ["float", "float", "int64", "int", "uint64", "uint8"]
    WHOLE = ["0.0", "-0.0", "1.0", "0.1", "-0.3", "1000.25", "16777216.0", "3.4e38", "1e-38", "1e-45", "1e20", "-7e-20"]

    def literal(self, t: str) -> str:
        if t == "float32":
            return f"({self.r.choice(self.WHOLE)}f32)"
        return super().literal(t)


# (programs the interpreter runs in a second or two; others take a minute)
SEEDS = [1, 2, 3, 5, 6, 7, 8, 11, 12, 14, 18, 24, 26, 30, 31, 32, 35, 41, 43, 44, 45, 46, 47, 48]


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class Float32(unittest.TestCase):
    maxDiff = 4000

    def gives(self, source: str, want: list[str]) -> None:
        out, err, code = run_source_both_now(source)    # (which asserts that the two agree)
        self.assertEqual((err, code), ("", 0))
        self.assertEqual(out.splitlines(), want)

    def test_every_operation_on_every_pair(self):
        want = []
        for a in map(of_bits, EDGES):
            for b in map(of_bits, EDGES):
                n = compared(a, b)
                want.append(" ".join(f"{bits(f(a, b)):x}" for f in BINARY) + f" {n} {n}")
        self.gives(PAIRS, want)

    def test_every_operation_on_one(self):
        want = []
        for x in map(of_bits, EDGES):
            root = math.sqrt(x) if x >= 0 else math.nan
            want.append(f"{bits(x):x} {bits(-x):x} {bits(abs(x)):x} {bits(single(root)):x} {bits64(x):x}")
            want.append(" ".join(str(saturated(x, *INTS[t])) for t in INTS))
        self.gives(ONE, want)

    def test_conversions_to_float32(self):
        self.gives(*_conversions())

    def test_chains(self):
        out, err, code = run_source_both_now(CHAINS)
        self.assertEqual((err, code), ("", 0))
        a = [single(i / single(7.0)) for i in range(41)]
        b = [single(single(i * single(0.7)) + single(0.1)) for i in range(41)]
        s = 0.0
        for x, y in zip(a, b):
            s = single(s + single(x * y))
        self.assertEqual(out.splitlines()[0], f"{bits(s):x}")
        self.assertEqual(out.splitlines()[-5:], ["true", "false", "inf", "true", "-0"])

    def test_places(self):
        out, err, code = run_source_both_now(PLACES)
        self.assertEqual((err, code), ("", 0))
        self.assertTrue(out)

    def test_generated_programs(self):
        for seed in SEEDS:
            with self.subTest(seed=seed):
                out, err, code = run_source_both_now(Singles(seed).program())
                self.assertEqual((err, code), ("", 0))


if __name__ == "__main__":
    unittest.main()
