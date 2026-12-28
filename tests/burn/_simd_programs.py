"""Programs of std.simd's operations (MYLA-2241, MYLA-2242).

- `operations()`: every operation of every type against its scalar model, over
  windows of awkward numbers. The model is written here from what the reference
  page says, not from std.simd's bodies (scripts/gen_std_simd.py).
- `ERRORS`: loads, stores and lanes that aren't there, by the number of a case.
- `SimdPrograms`: programs of loads, stores, operations, branches, loops and
  calls from a seed, to be held to the same bits built with the instructions,
  built from the bodies and interpreted."""
from __future__ import annotations

import random


class Vec:
    """A type of std.simd: `n` lanes of `lane`."""

    def __init__(self, kind: str, bits: int) -> None:
        self.kind, self.bits, self.n = kind, bits, 128 // bits
        self.lane = kind + str(bits)
        self.name = f"{self.lane}x{self.n}"
        self.mask = f"bool{bits}x{self.n}"

    def __repr__(self) -> str:
        return self.name


TYPES = [Vec("float", 32), Vec("float", 64)] + [Vec(k, b) for k in ("int", "uint") for b in (8, 16, 32, 64)]
BY_NAME = {t.name: t for t in TYPES}


def edges(t: Vec) -> list[str]:
    """Awkward numbers of the lane type, enough for windows of `t.n`."""
    if t.kind == "float":
        w = t.bits
        big = "3.4028234663852886e38" if w == 32 else "1.7976931348623157e308"
        tiny, small = ("1.401298464324817e-45", "1.1754943508222875e-38") if w == 32 else ("5e-324", "2.2250738585072014e-308")
        s = "f32" if w == 32 else ""
        # (no word for them in the source: made by a division)
        special = [f"1.0{s} / zero{w}()", f"-1.0{s} / zero{w}()", f"zero{w}() / zero{w}()"]
        plain = ["0.0", "-0.0", "1.0", "-1.5", big, "-" + big, tiny, "-" + tiny, small, "0.1", "3.7", "-3.7", "2147483520.0",
                 "2147483648.0", "-2147483648.0", "-2147483904.0", "16777216.0", "8388607.5", "2.5", "1e-20", "-1e20"]
        if w == 64:     # about an int32's ends, and where a float32 is rounded, too large or too small
            plain += ["2147483647.0", "2147483647.9", "2147483646.5", "-2147483648.9", "-2147483649.0", "16777217.0", "16777219.0", "1.0000000596046448",
                      "3.4028235677973366e38", "3.402823567797336e38", "-3.4028235677973366e38", "7.006492321624085e-46", "7.1e-46", "1.1754943157898257e-38"]
        plain = [p + s for p in plain]
        return plain[:3] + special + plain[3:] + special[2:] + plain[:2]
    top = (1 << (t.bits - 1)) - 1 if t.kind == "int" else (1 << t.bits) - 1
    low = -top - 1 if t.kind == "int" else 0
    half = 1 << (t.bits // 2)
    first = [0, 1, top, low, 2, top - 1, low + 1, half - 1, half, half + 1, top // 2, top // 2 + 1, 3, 100, 85, 51]
    if t.kind == "int":
        first += [-1, -2, -half, -half - 1, -100, half // 2 - 1, half // 2, -half // 2, -half // 2 - 1]
    first += [(k * 2654435761 >> 7) % (top - low + 1) + low for k in range(1, 24)]
    return [str(v) for v in first]


def scalar_ops(t: Vec) -> list[tuple[str, str, str, str]]:
    """(name, the operation on vectors a, b, c, the vector type of its result,
    its lane k from the scalars x = a's, y = b's, and xs, ys the lists with a
    from i on and b from j on)"""
    T, L, n, h = t.name, t.lane, t.n, t.n // 2
    ops = []

    def op(name: str, vec: str, lane: str, to: str = "") -> None:
        ops.append((name, vec, to or T, lane))

    if t.kind == "float":
        for name, o in (("add", "+"), ("sub", "-"), ("mul", "*"), ("div", "/")):
            op(name, f"a {o} b", f"x {o} y")
        op("neg", "-a", "-x")
        op("sqrt", "a.sqrt()", "x.sqrt()")
        op("abs", "a.abs()", "x.abs()")
        op("min", "a.min(b)", "x.min(y)")
        op("max", "a.max(b)", "x.max(y)")
        u = f"uint{t.bits}x{n}"
        op("bits", "a.bits()", "x.to_bits()", u)
        op("back", "a.bits().floats()", "x")
    else:
        u = f"uint{t.bits}"
        op("add", "a + b", "x.wrapping_add(y)")
        op("sub", "a - b", "x.wrapping_sub(y)")
        if t.bits in (16, 32):
            op("mul", "a * b", "x.wrapping_mul(y)")
        for name, o in (("bitand", "&"), ("bitor", "|"), ("bitxor", "^")):
            op(name, f"a.{name}(b)", f"x {o} y")
        for c in (0, 1, 3, t.bits - 1, t.bits, t.bits + 1, -1):
            m = c % t.bits
            op(f"shl {c}", f"a.shl({c})", f"x << {m}")
            op(f"shr {c}", f"a.shr({c})", f"x >> {m}")
        op("shl by i", "a.shl(i)", f"x << ((i & {t.bits - 1}) as {L})")
        op("shr by i", "a.shr(i)", f"x >> ((i & {t.bits - 1}) as {L})")
        if t.bits <= 16:
            op("add_saturating", "a.add_saturating(b)", "x.saturating_add(y)")
            op("sub_saturating", "a.sub_saturating(b)", "x.saturating_sub(y)")
        if t.bits <= 32:
            op("min", "a.min(b)", "x.min(y)")
            op("max", "a.max(b)", "x.max(y)")
        if t.kind == "int":
            op("bits", "a.bits()", f"x as {u}", f"uint{t.bits}x{n}")
        else:
            op("signed", "a.signed()", f"x as int{t.bits}", f"int{t.bits}x{n}")
            if t.bits != 8:
                per = t.bits // 8
                op("bytes", "a.bytes()", f"(xs[i + k / {per}] >> ((8 * (k % {per})) as {L})) as uint8", "uint8x16")
            if t.bits == 64:
                op("words", "a.words()", "(xs[i + k / 2] >> ((32 * (k % 2)) as uint64)) as uint32", "uint32x4")
            if t.bits < 32:
                per = 32 // t.bits
                parts = " | ".join(f"((xs[i + {per} * k + {p}] as uint32) << {p * t.bits})" for p in range(per))
                op("words", "a.words()", parts, "uint32x4")
        if t.bits <= 32:
            w = f"{t.kind}{2 * t.bits}"
            op("low", "a.low()", f"xs[i + k] as {w}", f"{w}x{h}")
            op("high", "a.high()", f"xs[i + {h} + k] as {w}", f"{w}x{h}")
        if t.bits in (16, 32):
            s = f"{t.kind}{t.bits // 2}"
            top = (1 << (t.bits // 2 - (1 if t.kind == "int" else 0))) - 1
            clamp = f"(if k < {n} {{ xs[i + k] }} else {{ ys[j + k - {n}] }}).max({-top - 1 if t.kind == 'int' else 0}).min({top}) as {s}"
            op("narrow", "a.narrow(b)", clamp, f"{s}x{2 * n}")
            for c in (0, 1, t.bits // 2):       # (an instruction less once the top bits are 0)
                op(f"narrow shr {c}", f"a.shr({c}).narrow(b.shr({c}))", clamp.replace("}).max", f"}} >> {c}).max"), f"{s}x{2 * n}")
        if T == "int32x4":
            op("to_float32x4", "a.to_float32x4()", "x as float32", "float32x4")
    if T == "float32x4":
        op("to_int32x4", "a.to_int32x4()", "x as int32", "int32x4")
    if T == "float64x2":
        for to in ("int32", "float32"):
            op(f"to_{to}x4", f"a.to_{to}x4(b)", f"(if k < 2 {{ xs[i + k] }} else {{ ys[j + k - 2] }}) as {to}", f"{to}x4")
            op(f"to_{to}x4 of one", f"b.to_{to}x4(b)", f"ys[j + k % 2] as {to}", f"{to}x4")
    if T in ("float32x4", "int32x4"):
        op("low_to_float64x2", "a.low_to_float64x2()", "x as float64", "float64x2")
        op("high_to_float64x2", "a.high_to_float64x2()", "xs[i + 2 + k] as float64", "float64x2")
    compares = [("eq", "==")] + ([("lt", "<"), ("le", "<=")] if t.bits <= 32 or t.kind == "float" else [])
    for name, o in compares:
        op(f"select {name}", f"a.select(a.{name}(b), b)", f"if x {o} y {{ x }} else {{ y }}")
        op(f"select {name} of others", f"b.select(c.{name}(a), c)", f"if xs[j + i % 3 + k] {o} x {{ y }} else {{ xs[j + i % 3 + k] }}")
    first, second = compares[len(compares) // 2], compares[-1]      # (lt and le, or eq twice)
    for name, o in (("bitand", "&&"), ("bitor", "||"), ("bitxor", "!=")):
        both = f"(x {first[1]} y) {o} (y {second[1]} xs[j + i % 3 + k])"
        op(f"masks' {name}", f"a.select(a.{first[0]}(b).{name}(b.{second[0]}(c)), a.reversed())", f"if {both} {{ x }} else {{ xs[i + {n - 1} - k] }}")
    op("zip_low", "a.zip_low(b)", "if k % 2 == 0 { xs[i + k / 2] } else { ys[j + k / 2] }")
    op("zip_high", "a.zip_high(b)", f"if k % 2 == 0 {{ xs[i + {h} + k / 2] }} else {{ ys[j + {h} + k / 2] }}")
    if n > 2:
        op("low_halves", "a.low_halves(b)", f"if k < {h} {{ x }} else {{ ys[j + k - {h}] }}")
        op("high_halves", "a.high_halves(b)", f"if k < {h} {{ xs[i + {h} + k] }} else {{ y }}")
    for c in sorted({0, 1, n - 2, n - 1}):
        op(f"splat_lane {c}", f"a.splat_lane({c})", f"xs[i + {c}]")
    op("splat_lane of i", f"a.splat_lane(i % {n})", f"xs[i + i % {n}]")
    op("reversed", "a.reversed()", f"xs[i + {n - 1} - k]")
    op("splat", f"{T}.splat(xs[i + 1])", "xs[i + 1]")
    op("of", f"simd.{T}_of({', '.join(f'ys[j + {n - 1 - k}]' for k in range(n))})", f"ys[j + {n - 1} - k]")
    # the operands the same, or the result one of them
    op("both the same", "a.zip_low(a)", "xs[i + k / 2]")
    op("twice", "(a - b) - (b - a)",
       "(x - y) - (y - x)" if t.kind == "float" else "x.wrapping_sub(y).wrapping_sub(y.wrapping_sub(x))")
    return ops


def tree(xs: list[str]) -> str:
    while len(xs) > 1:
        xs = [f"({xs[k]} + {xs[k + 1]})" for k in range(0, len(xs), 2)]
    return xs[0]


def scalars(t: Vec) -> list[tuple[str, str, str]]:
    """(name, a scalar got from vectors, the model)"""
    n = t.n
    out = [(f"lane {k}", f"a.lane({k})", f"xs[i + {k}]") for k in range(n)]
    out.append(("lane of i", f"a.lane(i % {n})", f"xs[i + i % {n}]"))
    lanes = [f"xs[i + {k}]" for k in range(n)]
    if t.kind == "float":
        out.append(("sum", "a.sum()", tree(lanes)))
    elif t.bits >= 32:
        total = lanes[0]
        for x in lanes[1:]:
            total = f"{total}.wrapping_add({x})"
        out.append(("sum", "a.sum()", total))
    else:
        out.append(("sum", "a.sum()", " + ".join(f"({x} as int)" for x in lanes)))
    compares = [("eq", "==")] + ([("lt", "<"), ("le", "<=")] if t.bits <= 32 or t.kind == "float" else [])
    for name, o in compares:
        pairs = [f"xs[i + {k}] {o} ys[j + {k}]" for k in range(n)]
        out.append((f"all {name}", f"a.{name}(b).all()", " && ".join(pairs)))
        out.append((f"any {name}", f"a.{name}(b).any()", " || ".join(pairs)))
    out.append(("all of itself", "a.bitor(a).eq(a).all()" if t.kind != "float" else "(a + a).eq(a + a).all()",
                "true" if t.kind != "float" else " && ".join(f"{x} + {x} == {x} + {x}" for x in lanes)))
    return out


HEAD = """import std.simd as simd
from std.simd import Vector, {names}
from std.process import args

fun zero32() -> float32 {{ return if args().len() > 1000 {{ 1.0f32 }} else {{ 0.0f32 }} }}
fun zero64() -> float64 {{ return if args().len() > 1000 {{ 1.0 }} else {{ 0.0 }} }}
fun bits_float32(x: float32) -> uint64 {{ return x.to_bits() as uint64 }}
fun bits_float64(x: float64) -> uint64 {{ return x.to_bits() }}
fun bits_bool(x: bool) -> uint64 {{ return if x {{ 1u64 }} else {{ 0u64 }} }}
"""


def head(types: list[Vec]) -> str:
    out = HEAD.format(names=", ".join(t.name for t in types))
    for k in ("int", "uint"):
        for b in (8, 16, 32, 64):
            out += f"fun bits_{k}{b}(x: {k}{b}) -> uint64 {{ return x as uint64 }}\n"
    return out


def operations(types: list[Vec] = TYPES) -> str:
    """A program that prints each operation's name, how many of its lanes are
    not the model's, and a hash of all of them."""
    out = [head(TYPES)]
    calls = []
    for t in types:
        xs = edges(t)
        out.append(f"fun edges_{t.name}() -> [{t.lane}] {{ return [{', '.join(xs)}] }}")
        last = len(xs) - t.n - 3    # (c starts up to two after b)
        for at, (name, vec, to, lane) in enumerate(scalar_ops(t)):
            r = BY_NAME[to]
            out.append(f"""fun op_{t.name}_{at}(xs: [{t.lane}], ys: [{t.lane}]) {{
    var out: [{r.lane}] = [for _ in 0..{r.n + 2} {{ {'0.0' if r.kind == 'float' else '0'} }}]
    var (bad, h) = (0, 7u64)
    for i in 0..{last + 1} {{
        for turn in 0..3 {{
            let j = (i * 7 + turn * 5) % {last + 1}
            let (a, b) = ({t.name}.load(xs, i), {t.name}.load(ys, j))
            let c = {t.name}.load(xs, j + i % 3)
            out.store(1, {vec})
            for k in 0..{r.n} {{
                let (x, y) = (xs[i + k % {t.n}], ys[j + k % {t.n}])
                let want: {r.lane} = {lane}
                let got = bits_{r.lane}(out[k + 1])
                if got != bits_{r.lane}(want) {{ bad += 1 }}
                h = h.wrapping_mul(1099511628211).wrapping_add(got)
            }}
        }}
    }}
    if bits_{r.lane}(out[0]) != 0 || bits_{r.lane}(out[{r.n + 1}]) != 0 {{ bad += 1 }}
    print(f"{t.name} {name}: {{bad}} wrong, {{h:x}}")
}}""")
            calls.append(f"op_{t.name}_{at}(edges_{t.name}(), edges_{t.name}())")
        for at, (name, vec, model) in enumerate(scalars(t)):
            ty = "bool" if "&&" in model or "||" in model or model == "true" else ("int32" if name == "sum" and t.bits <= 16 else t.lane)
            if name.startswith(("all", "any")):
                ty = "bool"
            out.append(f"""fun of_{t.name}_{at}(xs: [{t.lane}], ys: [{t.lane}]) {{
    var (bad, h) = (0, 7u64)
    for i in 0..{last + 1} {{
        for turn in 0..3 {{
            let j = if turn == 2 {{ i }} else {{ (i * 7 + turn * 5) % {last + 1} }}
            let (a, b) = ({t.name}.load(xs, i), {t.name}.load(ys, j))
            let got = bits_{ty}({vec})
            let want: {ty} = {model}
            if got != bits_{ty}(want) {{ bad += 1 }}
            h = h.wrapping_mul(1099511628211).wrapping_add(got)
        }}
    }}
    print(f"{t.name} {name}: {{bad}} wrong, {{h:x}}")
}}""")
            calls.append(f"of_{t.name}_{at}(edges_{t.name}(), edges_{t.name}())")
    out.append("fun main() {\n    " + "\n    ".join(calls) + "\n}")
    return "\n".join(out) + "\n"


# Every kind of NaN beside other numbers through the operations that take
# floats: which one comes out is the processor's or the engine's business, and
# `bits` shows the same one everywhere (D128, D777).
NANS = """from std.simd import Vector, float32x4, uint32x4, float64x2, uint64x2

fun show32(name: str, v: float32x4) {
    let b = v.bits()
    print(f"{name}: {b.lane(0):x} {b.lane(1):x} {b.lane(2):x} {b.lane(3):x}")
}
fun show64(name: str, v: float64x2) { print(f"{name}: {v.bits().lane(0):x} {v.bits().lane(1):x}") }

fun main() {
    // quiet and signaling ones of either sign, with and without more bits
    let xs: [uint32] = [0x7FC00000, 0xFFC00000, 0x7F800001, 0xFFFFFFFF, 0x7F800000, 0x80000000, 0, 0x3F800000, 0xFF812345, 0xBF800000, 0x7F7FFFFF, 0x7FFFFFFF, 1, 0x807FFFFF]
    let ys: [uint64] = [0x7FF8000000000000, 0xFFF8000000000000, 0x7FF0000000000001, 0, 0xFFFFFFFFFFFFFFFF, 0x3FF0000000000000, 0x8000000000000000, 0x7FF0000000000000, 0xFFF0000000000001]
    for i in 0..xs.len() - 3 {
        for j in 0..xs.len() - 3 {
            let (a, b) = (uint32x4.load(xs, i).floats(), uint32x4.load(xs, j).floats())
            show32(f"{i} {j} min", a.min(b))
            show32("max", a.max(b))
            show32("arithmetic", (a + b) * a - b / a)
            show32("roots", (-a).sqrt() + b.abs())
            show32("chosen", a.select(a.lt(b), b))
            show32("moved", a.zip_low(b).high_halves(b.reversed()))
            show64("wider", a.low_to_float64x2() + a.high_to_float64x2())
            let t = a.to_int32x4()
            print(f"{t.sum()} {a.eq(b).all()} {a.le(b).any()} {a.sum().to_bits():x} {b.lane(1).to_bits():x}")
        }
    }
    for i in 0..ys.len() - 1 {
        for j in 0..ys.len() - 1 {
            let (a, b) = (uint64x2.load(ys, i).floats(), uint64x2.load(ys, j).floats())
            show64(f"{i} {j} min", a.min(b))
            show64("max", a.max(b))
            show64("arithmetic", (a + b) * a - b / a)
            show64("chosen", b.select(a.le(b), -a))
            show32("narrower", a.to_float32x4(b))
            let t = a.to_int32x4(b)
            print(f"{t.lane(0)} {t.lane(1)} {t.lane(2)} {t.lane(3)}")
            print(f"{a.eq(b).any()} {a.sum().to_bits():x}")
        }
    }
}
"""

# A program whose argument picks what fails: each prints first what a loop did
# before.
ERRORS = """import std.simd as simd
from std.simd import Vector, float32x4, uint8x16, float64x2, int16x8
from std.num import parse_int
from std.process import args

fun number(s: str) -> int { return parse_int(s).unwrap_or(0i64) as int }
fun floats(n: int) -> [float32] { return [for i in 0..n { i as float32 }] }
fun bytes(n: int) -> [uint8] { return [for i in 0..n { i as uint8 }] }

fun total(xs: [float32], y: int, n: int) -> float32 {
    var s = float32x4.splat(0.0)
    for q in 0..n {
        s = s + float32x4.load(xs, y + 4 * q)
        if q < 3 { print(f"{q}: {s.lane(0)}") }
    }
    return s.sum()
}
fun doubled(xs: [float32], y: int, n: int) -> [float32] {
    var out = xs
    for q in 0..n {
        let j = y + q * 4
        out.store(j, float32x4.load(out, j) + float32x4.load(xs, j))
        if q < 3 { print(f"{q}: {out[j]}") }
    }
    return out
}
// one that wrote before it failed shows it
fun written(xs0: [float32], i: int) {
    var xs = xs0
    print(xs[xs.len() - 1])
    xs.store(i, float32x4.splat(9.0))
    print(xs[xs.len() - 1])
}
fun generic<V: Vector<float32>>(xs: [float32], i: int) -> float32 { return V.load(xs, i).lane(V.width() - 1) }
#track_caller
fun passed_on(xs0: [float32], i: int) {
    var xs = xs0
    xs.store(i, float32x4.splat(1.0))
}
#track_caller
fun load_passed_on(xs: [float32], i: int) -> float32 { return (float32x4.load(xs, i) + float32x4.splat(1.0)).sum() }

fun main() {
    let a = args()
    let (which, at, n) = (a[1], number(a[2]), number(a[3]))
    if which == "load" { print(float32x4.load(floats(n), at).sum()) }
    if which == "bytes" { print(uint8x16.load(bytes(n), at).sum()) }
    if which == "store" { written(floats(n), at) }
    if which == "lane" { print(float32x4.load(floats(4), 0).lane(at)) }
    if which == "splat_lane" { print(float32x4.load(floats(4), 0).splat_lane(at).lane(0)) }
    if which == "generic" { print(generic<float32x4>(floats(n), at)) }
    if which == "total" { print(total(floats(n), at, 4)) }
    if which == "doubled" { print(doubled(floats(n), at, 4)[n - 1]) }
    if which == "passed_on" { passed_on(floats(n), at) }
    if which == "load_passed_on" { print(load_passed_on(floats(n), at)) }
    print("done")
}
"""
ERROR_CASES = [(which, at, n)
               for which in ("load", "store", "generic", "bytes", "load_passed_on")
               for at, n in ((0, 16), (1, 16), (12, 16), (13, 16), (15, 16), (16, 16), (99, 16), (-1, 16), (-4, 16), (-3, 16), (0, 0), (0, 3), (0, 4),
                             (2147483647, 16), (2147483645, 16), (-2147483648, 16))] \
    + [(which, at, 4) for which in ("lane", "splat_lane") for at in (0, 3, 4, -1)] \
    + [(which, at, n) for which in ("total", "doubled") for at, n in ((0, 16), (1, 17), (1, 16), (4, 16), (-4, 16), (0, 11), (0, 8), (0, 3), (2147483640, 16))] \
    + [("passed_on", 0, 4), ("passed_on", 1, 4)]


HELPERS = """struct Pair { v: {A}, n: int, w: {B} }
fun mix_{A}(a: {A}, b: {A}) -> {A} { return a.select(a.eq(b), b) + a }
fun bend_{A}(a: {A}, b: {A}, k: int) -> {A} {
    if k == 2 { return b }
    var x = mix_{A}(b, a)
    if k > 0 { x = x - b }
    return x + a
}
fun halves<V: Vector<{a}>>(xs: [{a}], i: int, s: V) -> {a} { return V.load(xs, i).lane(V.width() / 2) }
"""


class SimdPrograms:
    """One program from a seed: some functions of vectors in variables, fields,
    lists, tuples and closures, loops over lists, branches on masks."""

    def __init__(self, seed: int) -> None:
        self.r = random.Random(seed)
        self.types = self.r.sample(TYPES, 3)
        self.names = 0
        self.depth = 0

    def fresh(self, stem: str) -> str:
        self.names += 1
        return f"{stem}{self.names}"

    def number(self, t: Vec) -> str:
        r = self.r
        if t.kind == "float":
            return r.choice(["0.0", "-0.0", "1.5", "-2.25", "1e30", "3.0", "0.1", "-1e-30"]) + ("f32" if t.bits == 32 else "")
        low = -(1 << (t.bits - 1)) if t.kind == "int" else 0
        high = (1 << (t.bits - 1)) - 1 if t.kind == "int" else (1 << t.bits) - 1
        return str(r.choice([0, 1, 2, high, low, r.randint(low, high), r.randint(0, 100)]))

    def index(self, t: Vec) -> str:
        """An index that a vector of `t` fits at, in a list of 40."""
        r = self.r
        if self.loops and r.random() < 0.7:
            q, n = r.choice(self.loops)
            step = r.choice([1, (40 - t.n) // max(n - 1, 1)] if n > 1 else [1])
            if r.random() < 0.3 and step == 1:
                return f"base + {q}"      # (base is 0 to 3)
            return f"{q} * {step}"
        return r.choice([str(r.randint(0, 40 - t.n)), "base", f"n - {t.n}"])

    def scalar(self, t: Vec, depth: int) -> str:
        r = self.r
        if depth > 0 and r.random() < 0.6:
            v = self.vector(t, depth - 1)
            return r.choice([f"{v}.lane({r.randrange(t.n)})", f"{v}.lane((base + 1) % {t.n})"] + ([f"{v}.sum()"] if t.bits >= 32 or t.kind == "float" else []))
        return r.choice([self.number(t), f"{self.lists[t.name]}[{r.randrange(40)}]"])

    def condition(self, depth: int) -> str:
        r = self.r
        t = r.choice(self.types)
        ops = ["eq"] + (["lt", "le"] if t.kind == "float" or t.bits <= 32 else [])
        a, b = self.vector(t, depth), self.vector(t, depth)
        mask = f"{a}.{r.choice(ops)}({b})"
        if r.random() < 0.4:        # two masks of one width
            u = r.choice([u for u in self.types if u.bits == t.bits])
            mask += f".{r.choice(['bitand', 'bitor', 'bitxor'])}({self.vector(u, 0)}.eq({self.vector(u, 0)}))"
        return f"{mask}.{r.choice(['all', 'any'])}()"

    def vector(self, t: Vec, depth: int) -> str:
        r = self.r
        names = [n for n, u in self.vars if u.name == t.name]
        if depth == 0 or r.random() < 0.15:
            if names and r.random() < 0.7:
                return r.choice(names)
            return r.choice([f"{t.name}.splat({self.number(t)})", f"{t.name}.load({self.lists[t.name]}, {self.index(t)})"])
        a, b = (lambda: self.vector(t, depth - 1)), (lambda: self.vector(t, depth - 1))
        ops = ["+", "-", "zip_low", "zip_high", "select", "reversed", "splat_lane", "splat", "load", "of", "if", "match"]
        if t.n > 2:
            ops += ["low_halves", "high_halves"]
        if t.kind == "float":
            ops += ["*", "/", "neg", "abs", "min", "max", "sqrt"]
        else:
            ops += ["bitand", "bitor", "bitxor", "shl", "shr", "shl", "shr", "turn", "add_shr"]
            if t.bits in (16, 32):
                ops += ["*"]
            if t.bits <= 32:
                ops += ["min", "max"]
            if t.bits <= 16:
                ops += ["add_saturating", "sub_saturating"]
        for u in self.types:        # from another type
            ops += [(u, c) for c in self.conversions(u, t)] * 3
        if t.name == self.types[0].name:
            ops += ["mix", "bend", "field"]
        op = r.choice(ops)
        if isinstance(op, tuple):
            x = self.vector(op[0], depth - 1)
            return f"{x}.{op[1]}({self.vector(op[0], depth - 1)})" if op[1] == "narrow" or (op[1][:3] == "to_" and op[0].n == 2) else f"{x}.{op[1]}()"
        if op in "+-*/":
            return f"({a()} {op} {b()})"
        if op == "neg":
            return f"(-{a()})"
        if op == "select":
            c = r.choice(["eq"] + (["lt", "le"] if t.kind == "float" or t.bits <= 32 else []))
            return f"{a()}.select({a()}.{c}({b()}), {b()})"
        if op in ("reversed", "abs", "sqrt"):
            return f"{a()}.{op}()"
        if op == "splat_lane":
            return f"{a()}.splat_lane({r.choice([str(r.randrange(t.n)), f'n % {t.n}'])})"
        if op in ("shl", "shr"):
            return f"{a()}.{op}({r.choice([str(r.randrange(t.bits + 2)), 'base', 'n + base'])})"
        if op == "splat":
            return f"{t.name}.splat({self.scalar(t, depth - 1)})"
        if op == "load":
            return f"{t.name}.load({self.lists[t.name]}, {self.index(t)})"
        if op == "of":
            return f"simd.{t.name}_of({', '.join(self.scalar(t, 0) for _ in range(t.n))})"
        if op == "if":
            return f"(if {self.condition(0)} {{ {a()} }} else {{ {b()} }})"
        if op == "match":
            return f"(match base {{ 0 => {a()}, 1 => {b()}, _ => {a()} }})"
        if op == "mix":
            return f"mix_{t.name}({a()}, {b()})"
        if op == "bend":
            return f"bend_{t.name}({a()}, {b()}, {r.choice(['base', 'n', '1'])})"
        if op in ("turn", "add_shr"):
            # what aarch64 has an instruction for, and what looks like it
            v = r.choice(names) if names else f"{t.name}.splat({self.number(t)})"
            k = r.randrange(1, t.bits)
            if op == "add_shr":
                w = r.choice([v, a()])
                return r.choice([f"({w} + {v}.shr({k}))", f"({v}.shr({k}) + {w})"])
            k = r.choice([k, t.bits // 2])
            up, down = f"{v}.shl({k})", f"{v}.shr({r.choice([t.bits - k] * 4 + [k])})"
            join = r.choice(["{}.bitor({})", "{}.bitxor({})", "({} + {})"])
            return join.format(*r.sample([up, down], 2))
        if op == "field":
            return "held.v"
        return f"{a()}.{op}({b()})"

    @staticmethod
    def conversions(u: Vec, t: Vec) -> list[str]:
        out = []
        if u.kind == t.kind and u.kind != "float":
            if t.bits == 2 * u.bits:
                out += ["low", "high"]
            if u.bits == 2 * t.bits and u.bits <= 32:
                out.append("narrow")
        if u.bits == t.bits and t.kind == "uint" and u.kind != "uint":
            out.append("bits")
        if u.bits == t.bits and u.kind == "uint" and t.kind != "uint" and (t.kind == "int" or t.bits >= 32):
            out.append("signed" if t.kind == "int" else "floats")
        if t.name == "uint8x16" and u.kind == "uint" and u.bits > 8:
            out.append("bytes")
        if t.name == "uint32x4" and u.kind == "uint" and u.bits != 32:
            out.append("words")
        if (u.name, t.name) in (("float32x4", "int32x4"), ("int32x4", "float32x4")):
            out.append("to_" + t.name)
        if u.name == "float64x2" and t.name in ("int32x4", "float32x4"):
            out.append("to_" + t.name)
        if t.name == "float64x2" and u.name in ("int32x4", "float32x4"):
            out += ["low_to_float64x2", "high_to_float64x2"]
        return out

    def block(self, indent: str, n: int) -> list[str]:
        out = []
        known = len(self.vars)
        for _ in range(n):
            out += [indent + line for line in self.statement()]
        del self.vars[known:]
        return out

    def statement(self) -> list[str]:
        r = self.r
        t = r.choice(self.types)
        kinds = ["let", "set", "set", "store", "store", "pair", "number", "field", "push", "print", "share"]
        if self.depth < 2:
            kinds += ["for", "for", "if"]
        kind = r.choice(kinds)
        if kind == "let":
            name = self.fresh("v")
            line = f"let {name} = {self.vector(t, 2)}"
            self.vars.append((name, t))
            return [line]
        if kind == "pair":
            a, b = self.fresh("p"), self.fresh("p")
            line = f"let ({a}, {b}) = ({self.vector(t, 1)}, {self.vector(self.types[0], 1)})"
            self.vars += [(a, t), (b, self.types[0])]
            return [line]
        if kind == "set":
            return [f"{self.sets[t.name]} = {self.vector(t, 3)}"]
        if kind == "store":
            return [f"{self.lists[t.name]}.store({self.index(t)}, {self.vector(t, 2)})"]
        if kind == "number":
            return [f"{self.lists[t.name]}[{r.randrange(40)}] = {self.scalar(t, 2)}"]
        if kind == "share":     # the next store copies the list
            return [f"rows.push({self.lists[self.types[0].name]})"]
        if kind == "field":
            u = self.types[r.choice([0, 1])]
            return [f"held.{'v' if u is self.types[0] else 'w'} = {self.vector(u, 2)}", "held.n += 1"]
        if kind == "push":
            t = self.types[0]
            return [f"many.push({self.vector(t, 1)})", f"{self.sets[t.name]} = many[many.len() - 1] - many[0]"]
        if kind == "print":
            return [f'print({self.condition(1)})'] if self.depth == 0 else ["held.n += 1"]
        self.depth += 1
        if kind == "for":
            q, n = self.fresh("q"), r.choice([1, 3, 6])
            self.loops.append((q, n))
            body = self.block("    ", r.randint(1, 4))
            self.loops.pop()
            out = [f"for {q} in 0..{n} {{", *body, "}"]
        else:
            out = [f"if {self.condition(1)} {{", *self.block("    ", r.randint(1, 3)), "} else {", *self.block("    ", r.randint(1, 2)), "}"]
        self.depth -= 1
        return out

    def program(self) -> str:
        r = self.r
        first, second = self.types[0], self.types[1]
        out = [head(TYPES)]
        for t in self.types:
            out.append(f"fun list_{t.name}() -> [{t.lane}] {{ return [{', '.join((edges(t) * 2)[(k * 3) % len(edges(t))] for k in range(40))}] }}")
        out.append(HELPERS.replace("{A}", first.name).replace("{B}", second.name).replace("{a}", first.lane))
        calls = []
        for f in range(3):
            self.loops: list[tuple[str, int]] = []
            self.vars: list[tuple[str, Vec]] = [("given", first)]
            self.lists = {t.name: f"xs{k}" for k, t in enumerate(self.types)}
            self.sets = {t.name: f"s{k}" for k, t in enumerate(self.types)}
            body = [f"fun f{f}(given: {first.name}, base: int, n: int) -> uint64 {{"]
            for t in self.types:
                body.append(f"    var {self.lists[t.name]} = list_{t.name}()")
            for t in self.types:
                body.append(f"    var {self.sets[t.name]} = {t.name}.load({self.lists[t.name]}, base)")
                self.vars.append((self.sets[t.name], t))
            body.append(f"    var held = Pair {{ v: given, n: 0, w: {self.sets[second.name]} }}")
            body.append(f"    var many = [given, {self.sets[first.name]}]")
            body.append(f"    var rows = [{self.lists[first.name]}]")
            body += self.block("    ", r.randint(4, 8))
            # what a closure keeps, a generic function's load and a loop over vectors
            body.append(f"    let later = (k: int) => (given + {self.sets[first.name]}).lane(k % {first.n})")
            body.append(f"    var h = bits_{first.lane}(later(n)) ^ (bits_{first.lane}(halves({self.lists[first.name]}, base, given)) << 1) ^ held.n as uint64")
            body.append(f"    for row in rows {{ for x in row {{ h = h.wrapping_mul(1099511628211).wrapping_add(bits_{first.lane}(x)) }} }}")
            for k, t in enumerate(self.types):
                body.append(f"    {self.lists[t.name]}.store(3, {self.sets[t.name]})")
                body.append(f"    for x in {self.lists[t.name]} {{ h = h.wrapping_mul(1099511628211).wrapping_add(bits_{t.lane}(x)) }}")
            body.append(f"    for v in many {{ h = h.wrapping_mul(31).wrapping_add(bits_{first.lane}((v - held.v).lane({r.randrange(first.n)}))) }}")
            body.append(f"    h = h.wrapping_mul(31).wrapping_add(bits_{second.lane}(held.w.lane({r.randrange(second.n)})))")
            body += ["    return h", "}"]
            out += body
            calls += [f"print(f{f}({first.name}.load(list_{first.name}(), {k}), {b}, {n}))" for k, b, n in ((0, 0, 40), (3, 1, 40), (5, 3, 40))]
        out.append("fun main() {\n    " + "\n    ".join(calls) + "\n}")
        return "\n".join(out) + "\n"
