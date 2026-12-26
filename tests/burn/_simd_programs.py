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
        if T == "int32x4":
            op("to_float32x4", "a.to_float32x4()", "x as float32", "float32x4")
    if T == "float32x4":
        op("to_int32x4", "a.to_int32x4()", "x as int32", "int32x4")
    compares = [("eq", "==")] + ([("lt", "<"), ("le", "<=")] if t.bits <= 32 or t.kind == "float" else [])
    for name, o in compares:
        op(f"select {name}", f"a.select(a.{name}(b), b)", f"if x {o} y {{ x }} else {{ y }}")
        op(f"select {name} of others", f"b.select(c.{name}(a), c)", f"if xs[j + i % 3 + k] {o} x {{ y }} else {{ xs[j + i % 3 + k] }}")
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
    print("done")
}
"""
ERROR_CASES = [(which, at, n)
               for which in ("load", "store", "generic", "bytes")
               for at, n in ((0, 16), (1, 16), (12, 16), (13, 16), (15, 16), (16, 16), (99, 16), (-1, 16), (-4, 16), (-3, 16), (0, 0), (0, 3), (0, 4),
                             (2147483647, 16), (2147483645, 16), (-2147483648, 16))] \
    + [(which, at, 4) for which in ("lane", "splat_lane") for at in (0, 3, 4, -1)] \
    + [(which, at, n) for which in ("total", "doubled") for at, n in ((0, 16), (1, 17), (1, 16), (4, 16), (-4, 16), (0, 11), (0, 8), (0, 3), (2147483640, 16))] \
    + [("passed_on", 0, 4), ("passed_on", 1, 4)]
