#!/usr/bin/env python3
"""Generate lib/std/simd.my, the 128-bit vector types of std.simd (MYLA-2241).

Each type is an ordinary struct and each method has a body that computes it
lane by lane. The body is what the method means: the interpreter runs it, an
old seed compiles it, and the instructions a back end puts in its place
(selfhost/vectors.my knows them by name) must give the same bits, which
tests/burn/test_simd.py holds them to.

    python3 scripts/gen_std_simd.py           # writes lib/std/simd.my
    python3 scripts/gen_std_simd.py --check   # fails if lib/std/simd.my isn't current
"""
from __future__ import annotations

import os
import sys
from typing import Callable

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "lib", "std", "simd.my")


class Lanes:
    """A vector type: `n` lanes of `bits` bits, `kind` "float", "int" or
    "uint" ("mask" for the results of comparisons, whose lanes are the signed
    integers 0 and -1)."""

    def __init__(self, kind: str, bits: int) -> None:
        self.kind = kind
        self.bits = bits
        self.n = 128 // bits
        self.lane = {"mask": "int"}.get(kind, kind) + str(bits)
        self.name = ("bool" if kind == "mask" else kind) + f"{bits}x{self.n}"

    @property
    def fields(self) -> list[str]:
        return [f"l{k}" for k in range(self.n)]

    @property
    def signed(self) -> bool:
        return self.kind == "int"

    @property
    def floating(self) -> bool:
        return self.kind == "float"


FLOATS = [Lanes("float", 32), Lanes("float", 64)]
SIGNED = [Lanes("int", b) for b in (8, 16, 32, 64)]
UNSIGNED = [Lanes("uint", b) for b in (8, 16, 32, 64)]
MASKS = [Lanes("mask", b) for b in (8, 16, 32, 64)]
VECTORS = FLOATS + SIGNED + UNSIGNED


def named(kind: str, bits: int) -> Lanes:
    return Lanes(kind, bits)


def lit(t: Lanes, lanes: list[str]) -> str:
    """The struct literal of `t` with the given lanes."""
    assert len(lanes) == t.n
    return f"{t.name} {{ " + ", ".join(f"{f}: {x}" for f, x in zip(t.fields, lanes)) + " }"


def each(t: Lanes, lane: Callable[[str], str], to: Lanes | None = None) -> str:
    """The literal whose lane k is `lane("lk")`."""
    return lit(to or t, [lane(f) for f in t.fields])


def tree(op: str, xs: list[str]) -> str:
    """The sum of `xs`, neighbours first."""
    while len(xs) > 1:
        xs = [f"({xs[k]} {op} {xs[k + 1]})" for k in range(0, len(xs), 2)]
    return xs[0][1:-1]


def method(comment: str, head: str, body: str) -> list[str]:
    return [f"    // {line}" for line in comment.split("\n")] + [f"    fun {head} {{ return {body} }}"]


def operator(trait: str, name: str, t: Lanes, lane: Callable[[str], str]) -> list[str]:
    if trait == "Neg":
        return [f"impl Neg for {t.name} {{ fun neg(self) -> {t.name} {{ return {each(t, lane)} }} }}"]
    return [f"impl {trait} for {t.name} {{ fun {name}(self, o: {t.name}) -> {t.name} {{ return {each(t, lane)} }} }}"]


def struct(t: Lanes) -> str:
    return f"pub struct {t.name} {{ " + ", ".join(f"priv {f}: {t.lane}" for f in t.fields) + " }"


def joined(t: Lanes, to: Lanes) -> list[str]:
    """The lanes of `to`, each made of the bits of narrower ones of `t`, the
    first lowest."""
    per = t.n // to.n
    return [" | ".join(f"((self.l{per * k + j} as {to.lane}) << {t.bits * j})" if j else f"(self.l{per * k} as {to.lane})" for j in range(per))
            for k in range(to.n)]


def split(t: Lanes, to: Lanes) -> list[str]:
    """The lanes of `to`, each a part of the bits of wider ones of `t`."""
    per = to.n // t.n
    return [f"(self.l{k // per} >> {to.bits * (k % per)}) as {to.lane}" if k % per else f"self.l{k // per} as {to.lane}" for k in range(to.n)]


def view(t: Lanes, to: Lanes) -> list[str]:
    return split(t, to) if t.n < to.n else joined(t, to)


def methods(t: Lanes) -> list[str]:
    """The `impl` of what isn't an operator or the trait's."""
    T = t.name
    mask = named("mask", t.bits)
    out: list[str] = []

    def add(comment: str, head: str, body: str) -> None:
        out.extend(method(comment, head, body))

    if t.floating:
        add("The square root of each lane.", f"sqrt(self) -> {T}", each(t, lambda f: f"self.{f}.sqrt()"))
        add("Each lane without its sign.", f"abs(self) -> {T}", each(t, lambda f: f"self.{f}.abs()"))
        add("The smaller of each two lanes; a NaN gives way to the other number.", f"min(self, o: {T}) -> {T}", each(t, lambda f: f"smaller{t.bits}(self.{f}, o.{f})"))
        add("The larger of each two lanes; a NaN gives way to the other number.", f"max(self, o: {T}) -> {T}", each(t, lambda f: f"larger{t.bits}(self.{f}, o.{f})"))
    else:
        for name, op, what in (("bitand", "&", "The bits both have"), ("bitor", "|", "The bits either has"), ("bitxor", "^", "The bits one of the two has")):
            add(f"{what}, in each lane.", f"{name}(self, o: {T}) -> {T}", each(t, lambda f, op=op: f"self.{f} {op} o.{f}"))
        count = f"n & {t.bits - 1}"
        add(f"Each lane shifted up by `n` bits, counted modulo {t.bits}.", f"shl(self, n: int) -> {T}", each(t, lambda f: f"self.{f} << (({count}) as {t.lane})"))
        add(f"Each lane shifted down by `n` bits, counted modulo {t.bits}" + (", the sign staying." if t.signed else "."), f"shr(self, n: int) -> {T}", each(t, lambda f: f"self.{f} >> (({count}) as {t.lane})"))
        if t.bits <= 16:
            wide = f"{t.kind}{2 * t.bits}"
            add("The sum of each two lanes, at most the type's largest number" + (" and at least its smallest." if t.signed else "."), f"add_saturating(self, o: {T}) -> {T}", each(t, lambda f: f"to_{t.lane}((self.{f} as {wide}) + (o.{f} as {wide}))"))
            add("The difference of each two lanes, " + ("at most the type's largest number and at least its smallest." if t.signed else "at least 0."), f"sub_saturating(self, o: {T}) -> {T}", each(t, lambda f: f"to_{t.lane}((self.{f} as {wide}) - (o.{f} as {wide}))" if t.signed else f"if self.{f} > o.{f} {{ self.{f} - o.{f} }} else {{ 0 }}"))
        if t.bits <= 32:
            add("The smaller of each two lanes.", f"min(self, o: {T}) -> {T}", each(t, lambda f: f"if self.{f} < o.{f} {{ self.{f} }} else {{ o.{f} }}"))
            add("The larger of each two lanes.", f"max(self, o: {T}) -> {T}", each(t, lambda f: f"if self.{f} > o.{f} {{ self.{f} }} else {{ o.{f} }}"))
    compares = [("eq", "==", "is equal to")]
    if t.floating or t.bits <= 32:
        compares += [("lt", "<", "is less than"), ("le", "<=", "is at most")]
    for name, op, what in compares:
        add(f"Where a lane {what} `o`'s.", f"{name}(self, o: {T}) -> {mask.name}", each(t, lambda f, op=op: f"if self.{f} {op} o.{f} {{ -1 }} else {{ 0 }}", mask))
    add("Its own lanes where `m` is true, `o`'s where it isn't.", f"select(self, m: {mask.name}, o: {T}) -> {T}", each(t, lambda f: f"if m.{f} != 0 {{ self.{f} }} else {{ o.{f} }}"))

    # moves of lanes
    h = t.n // 2
    pairs = lambda at: [x for k in range(at, at + h) for x in (f"self.l{k}", f"o.l{k}")]
    add("The lanes of the first halves in turns: its first, `o`'s first, its second, …", f"zip_low(self, o: {T}) -> {T}", lit(t, pairs(0)))
    add("The lanes of the second halves in turns.", f"zip_high(self, o: {T}) -> {T}", lit(t, pairs(h)))
    if t.n > 2:
        add("Its first half, then `o`'s.", f"low_halves(self, o: {T}) -> {T}", lit(t, [f"self.l{k}" for k in range(h)] + [f"o.l{k}" for k in range(h)]))
        add("Its second half, then `o`'s.", f"high_halves(self, o: {T}) -> {T}", lit(t, [f"self.l{k}" for k in range(h, t.n)] + [f"o.l{k}" for k in range(h, t.n)]))
    add(f"Lane `k` in every lane; it stops the program unless `k` is 0 to {t.n - 1}.", f"splat_lane(self, k: int) -> {T}", f"{T}.splat(self.lane(k))")
    add("The lanes from the last to the first.", f"reversed(self) -> {T}", lit(t, [f"self.l{t.n - 1 - k}" for k in range(t.n)]))

    # the sum
    lanes = [f"self.{f}" for f in t.fields]
    if t.floating:
        add("All lanes added up, neighbours first: " + tree("+", t.fields) + ".", f"sum(self) -> {t.lane}", tree("+", lanes))
    elif t.bits >= 32:
        total = lanes
        while len(total) > 1:
            total = [f"{total[k]}.wrapping_add({total[k + 1]})" for k in range(0, len(total), 2)]
        add("All lanes added up; it wraps as `+` does.", f"sum(self) -> {t.lane}", total[0])
    else:
        add("All lanes added up, as an `int`, which holds every sum.", "sum(self) -> int", tree("+", [f"(self.{f} as int)" for f in t.fields]))

    # wider and narrower lanes
    if not t.floating and t.bits <= 32:
        w = named(t.kind, 2 * t.bits)
        add(f"The first {h} lanes, each as an `{w.lane}`.", f"low(self) -> {w.name}", lit(w, [f"self.l{k} as {w.lane}" for k in range(h)]))
        add(f"The last {h} lanes, each as an `{w.lane}`.", f"high(self) -> {w.name}", lit(w, [f"self.l{k} as {w.lane}" for k in range(h, t.n)]))
    if not t.floating and t.bits in (16, 32):
        s = named(t.kind, t.bits // 2)
        add(f"Its lanes, then `high`'s, each as an `{s.lane}`; one that is too large becomes the largest" + (", one that is too small the smallest." if t.signed else "."),
            f"narrow(self, high: {T}) -> {s.name}", lit(s, [f"to_{s.lane}(self.{f})" for f in t.fields] + [f"to_{s.lane}(high.{f})" for f in t.fields]))
    if T == "float32x4":
        add("Each lane as an `int32`, as `as int32` gives it: without its fraction, too large the\nlargest, too small the smallest, NaN 0.", "to_int32x4(self) -> int32x4", each(t, lambda f: f"self.{f} as int32", named("int", 32)))
    if T == "int32x4":
        add("Each lane as the nearest `float32`.", "to_float32x4(self) -> float32x4", each(t, lambda f: f"self.{f} as float32", named("float", 32)))

    if T in ("float32x4", "int32x4"):
        d = named("float", 64)
        for half, at in (("first", 0), ("last", 2)):
            add(f"The {half} two lanes as `float64`, which holds each exactly.", f"{'low' if at == 0 else 'high'}_to_float64x2(self) -> float64x2", lit(d, [f"self.l{at + k} as float64" for k in range(2)]))
    if T == "float64x2":
        both = lambda to: lit(named(to, 32), [f"{v}.{f} as {to}32" for v in ("self", "high") for f in t.fields])
        add("Its lanes, then `high`'s, each as an `int32`, as `as int32` gives it: without its\nfraction, too large the largest, too small the smallest, NaN 0.", "to_int32x4(self, high: float64x2) -> int32x4", both("int"))
        add("Its lanes, then `high`'s, each as the nearest `float32`; one too large for it is infinite.", "to_float32x4(self, high: float64x2) -> float32x4", both("float"))

    # the same bits as another type
    u = named("uint", t.bits)
    if t.floating:
        add(f"The same bits as `{u.lane}` lanes, a NaN always those of the one quiet NaN.", f"bits(self) -> {u.name}", each(t, lambda f: f"self.{f}.to_bits()", u))
    if t.signed:
        add(f"The same bits as `{u.lane}` lanes.", f"bits(self) -> {u.name}", each(t, lambda f: f"self.{f} as {u.lane}", u))
    if t.kind == "uint":
        i = named("int", t.bits)
        add(f"The same bits as `{i.lane}` lanes.", f"signed(self) -> {i.name}", each(t, lambda f: f"self.{f} as {i.lane}", i))
        if t.bits >= 32:
            f_ = named("float", t.bits)
            add(f"The same bits as `{f_.lane}` lanes.", f"floats(self) -> {f_.name}", each(t, lambda f: f"float.{'from_bits32' if t.bits == 32 else 'from_bits'}(self.{f})", f_))
        if t.bits != 8:
            add("The same bits as 16 bytes, the lowest of the first lane first.", "bytes(self) -> uint8x16", lit(named("uint", 8), view(t, named("uint", 8))))
        if t.bits != 32:
            add("The same bits as four `uint32`, the first lanes lowest.", "words(self) -> uint32x4", lit(named("uint", 32), view(t, named("uint", 32))))
    return out


def vector(t: Lanes) -> list[str]:
    T = t.name
    out = ["", f"// {t.n} lanes of `{t.lane}`.", struct(t)]
    names = ", ".join(f"{f}: {t.lane}" for f in t.fields)
    out += ["// The vector of these lanes.", f"pub fun {T}_of({names}) -> {T} {{ return {each(t, lambda f: f)} }}"]
    arms = ", ".join(f"{k} => self.l{k}" for k in range(t.n))
    out += [f"impl Vector<{t.lane}> for {T} {{",
            f"    fun width() -> int {{ return {t.n} }}",
            f"    fun splat(x: {t.lane}) -> {T} {{ return {each(t, lambda f: 'x')} }}",
            "    #track_caller",
            f"    fun load(xs: [{t.lane}], i: int) -> {T} {{",
            f"        check_lanes(xs.len(), i, {t.n})",
            f"        return {lit(t, [f'xs[i + {k}]' if k else 'xs[i]' for k in range(t.n)])}",
            "    }",
            f"    fun lane(self, k: int) -> {t.lane} {{ return match k {{ {arms}, _ => panic(f\"lane {{k}} of {t.n}\") }} }}",
            "}"]
    if t.floating:
        for trait, name, op in (("Add", "add", "+"), ("Sub", "sub", "-"), ("Mul", "mul", "*"), ("Div", "div", "/")):
            out += operator(trait, name, t, lambda f, op=op: f"self.{f} {op} o.{f}")
        out += operator("Neg", "neg", t, lambda f: f"-self.{f}")
    else:
        ops = [("Add", "add"), ("Sub", "sub")] + ([("Mul", "mul")] if t.bits in (16, 32) else [])
        for trait, name in ops:
            out += operator(trait, name, t, lambda f, name=name: f"self.{f}.wrapping_{name}(o.{f})")
    return out + [f"impl {T} {{"] + methods(t) + ["}"]


def mask(t: Lanes) -> list[str]:
    alls = " && ".join(f"self.{f} != 0" for f in t.fields)
    anys = " || ".join(f"self.{f} != 0" for f in t.fields)
    out = ["", f"// What comparing {t.n} lanes of {t.bits} bits gives: true or false for each.", struct(t), f"impl {t.name} {{"]
    out += method("Whether every lane is true.", "all(self) -> bool", alls)
    out += method("Whether a lane is true.", "any(self) -> bool", anys)
    for name, op, what in (("bitand", "&", "both masks are"), ("bitor", "|", "one of the two masks is, or both are"), ("bitxor", "^", "exactly one of the two masks is")):
        out += method(f"True where {what}.", f"{name}(self, o: {t.name}) -> {t.name}", each(t, lambda f, op=op: f"self.{f} {op} o.{f}"))
    return out + ["}"]


HEADER = """\
// std.simd: vectors of 128 bits, and their operations.
//
// GENERATED by scripts/gen_std_simd.py: change that and run it, don't edit this
// file.
//
// Each body says what the method means, lane by lane. The interpreter runs it;
// a built program has an instruction in its place where the target's back end
// knows one (selfhost/vectors.my), with the same bits. A mask's lane is 0 or
// -1, all bits of it alike, as the instructions make it.
import .float as float

// Whether this program computes with the processor's vectors. The interpreter
// doesn't: there a method takes longer than the plain loop over its lanes, so
// a function that has both ways asks here. Both must give the same result.
// (False where the bodies run; the compiler puts true in the place of a call.)
pub fun native() -> bool { return false }

// What the vector types have in common: `width()` lanes of `T`.
pub trait Vector<T> {
    // The number of lanes.
    fun width() -> int
    // `x` in every lane.
    fun splat(x: T) -> Self
    // The `width()` elements of `xs` from `i` on; an index error unless all are in the list.
    fun load(xs: [T], i: int) -> Self
    // Lane `k`; it stops the program unless `k` is 0 to `width() - 1`.
    fun lane(self, k: int) -> T
}

impl<T> [T] {
    // Puts the lanes of `v` into the elements from `i` on; an index error unless all are in the
    // list, and then none is written.
    #track_caller
    fun store<V: Vector<T>>(var self, i: int, v: V) {
        check_lanes(self.len(), i, V.width())
        for k in 0..V.width() { self[i + k] = v.lane(k) }
    }
}

// The index error unless the elements `i` to `i + width - 1` are among `n`:
// the last one looked at first.
#track_caller
fun check_lanes(n: int, i: int, width: int) {
    let last = i.wrapping_add(width - 1)
    if last < 0 || last >= n { panic(f"list index {last} out of bounds (len {n})") }
    if i < 0 { panic(f"list index {i} out of bounds (len {n})") }
}
"""


def helpers() -> list[str]:
    out = ["", "// --- one lane " + "-" * 65, ""]
    for bits in (32, 64):
        t = f"float{bits}"
        out += [f"#test(2.0{'f32' if bits == 32 else ''}, 1.0{'f32' if bits == 32 else ''})[1.0{'f32' if bits == 32 else ''}]",
                f"fun smaller{bits}(a: {t}, b: {t}) -> {t} {{ return if b != b {{ a }} else if a < b {{ a }} else {{ b }} }}",
                f"#test(2.0{'f32' if bits == 32 else ''}, 1.0{'f32' if bits == 32 else ''})[2.0{'f32' if bits == 32 else ''}]",
                f"fun larger{bits}(a: {t}, b: {t}) -> {t} {{ return if b != b {{ a }} else if a > b {{ a }} else {{ b }} }}"]
    for bits in (16, 32):
        top = (1 << (bits // 2)) - 1
        out += [f"#test({top + 1})[{top}]", f"fun to_uint{bits // 2}(x: uint{bits}) -> uint{bits // 2} {{ return if x > {top} {{ {top} }} else {{ x as uint{bits // 2} }} }}"]
        hi = top // 2
        out += [f"#test({-hi - 2})[{-hi - 1}]",
                f"fun to_int{bits // 2}(x: int{bits}) -> int{bits // 2} {{ return if x > {hi} {{ {hi} }} else if x < {-hi - 1} {{ {-hi - 1} }} else {{ x as int{bits // 2} }} }}"]
    return out


def generate() -> str:
    parts = [HEADER.rstrip()]
    for t in VECTORS:
        parts += vector(t)
    for t in MASKS:
        parts += mask(t)
    return "\n".join(parts + helpers()) + "\n"


def main() -> int:
    text = generate()
    if "--check" in sys.argv:
        with open(OUT, encoding="utf-8") as fh:
            if fh.read() != text:
                print(f"{OUT} is not current: run python3 scripts/gen_std_simd.py", file=sys.stderr)
                return 1
        return 0
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
