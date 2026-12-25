"""Burn test: slots and the scopes they live in (MYLA-2090). Variables of
scopes never open at once share a frame cell (MYLA-183), so a slot written
before its own scope opens is lost to any scope opened in between: `for k in
19..(if c { 28 } else { 29 })` started at 0, the end's branches writing over
the start. Each construct that keeps a value in a slot while it evaluates an
expression that opens scopes, hand-written and generated: interpreted, built,
and built with `-g`, where every variable has a cell. The IR's verifier holds
every program's slots to the same rule (`verify_scopes`).
"""
from __future__ import annotations

import os
import subprocess
import tempfile
import unittest

from ._native import BUILD_TARGET, CAN_BUILD_NATIVE, SKIP_REASON, Program, native_build, run_argv, selfhost_run, write_program
from .test_registers import Generator

# A range's end that opens scopes, its start not 0.
RANGE_ENDS = """
import std.task as task

enum Size { Small, Wide(int, int), Named(str) }

fun if_end(frame: bool) -> str {
    var out = ""
    for k in 19..(if frame { 22 } else { 23 }) { out = out + f"{k} " }
    return out
}

fun else_if_end(n: int) -> str {
    var out = ""
    for k in 5..(if n < 0 { 6 } else if n == 0 { 7 } else { let twice = n * 2; twice + 5 }) { out = out + f"{k} " }
    return out
}

fun match_end(s: Size) -> str {
    var out = ""
    for k in 7..(match s { Small => 9, Wide(a, b) => a * b, Named(n) => n.len() }) { out = out + f"{k} " }
    return out
}

// several variables, some of them owning, in the end's block
fun block_end(n: int) -> str {
    var out = ""
    for k in 3..(if n > 0 {
        let a = n + 100
        let b = a * 2
        let s = f"{a}{b}"
        let c = b - a
        s.len() + c - 100
    } else {
        let t = f"minus {n}"
        t.len()
    }) { out = out + f"{k} " }
    return out
}

// a range loop, itself with such an end, inside the end's branch
fun nested_end(n: int) -> str {
    var out = ""
    for k in 11..(if n > 2 {
        var sum = 0
        for j in 2..(if n > 5 { 4 } else { 5 }) { for i in j..n { sum += i } }
        sum
    } else { 13 }) { out = out + f"{k} " }
    return out
}

fun start_and_end(a: bool, s: Size) -> str {
    var out = ""
    for k in (if a { let x = 4; x + 1 } else { 6 })..(match s { Wide(x, y) => { let z = x + y; z }, _ => 8 }) { out = out + f"{k} " }
    for k in (match s { Wide(x, y) => x - y, _ => 2 })..(if a { let x = 1; x } else { 4 }) { out = out + f"{k} " }
    return out
}

fun other_widths(b: bool) -> str {
    var out = ""
    let lo: int64 = 50
    for k in lo..(if b { let up = lo + 2; up } else { lo + 1 }) { out = out + f"{k} " }
    let c: uint8 = 250
    for k in c..(if b { let up: uint8 = 253; up } else { 252 }) { out = out + f"{k} " }
    return out
}

// more values live across the loop than x86-64 has registers, so the
// variable gets none in a plain build either, nor does the end's tuple
fun crowded(p: int, q: int, c: bool) -> int {
    var a = p + 1; var b = p * 3; var d = q - 2; var e = q * 5; var f = p - q; var g = p + q; var h = p * q; var i = q + 9
    var j = p + 11; var l = q + 12; var m = p - 13; var n = q - 14; var o = p + 15; var r = q + 16
    // (the inner loop's uses count more than `k`'s)
    for k in 19..(if c { let x = (p, 28); x.1 + x.0 - p } else { let y = (q, 29); y.1 + y.0 - q }) {
        a += touch(k)
        for w in 0..3 {
            a += b; b += d; d += e; e += f; f += g; g += h; h += i; i += j; j += l; l += m; m += n; n += o; o += r; r += a % 1000
            a = a % 1000; b = b % 1000; d = d % 1000; e = e % 1000; f = f % 1000; g = g % 1000; h = h % 1000
            i = i % 1000; j = j % 1000; l = l % 1000; m = m % 1000; n = n % 1000; o = o % 1000; r = r % 1000
        }
    }
    return a + b + d + e + f + g + h + i + j + l + m + n + o + r
}

fun touch(n: int) -> int {
    if n > 1000 { return touch(n / 2) }
    return n * 7
}

// an async function's variables live in its heap frame, never in a register
async fun awaited(b: bool) -> str {
    var out = ""
    for k in 19..(if b { let up = 21; up } else { 22 }) {
        await task.yield()
        out = out + f"{k} "
    }
    return out
}

async fun main() {
    print(await awaited(true))
    print(await awaited(false))
    print(if_end(true))
    print(if_end(false))
    for n in [-1, 0, 2] { print(else_if_end(n)) }
    for s in [Size.Small, Size.Wide(2, 5), Size.Named("twelve chars")] { print(match_end(s)) }
    print(block_end(2))
    print(block_end(-3))
    for n in [1, 4, 6] { print(nested_end(n)) }
    print(start_and_end(true, Size.Wide(3, 4)))
    print(start_and_end(false, Size.Small))
    print(other_widths(true))
    print(other_widths(false))
    print(crowded(3, 5, true))
    print(crowded(4, 6, false))
}
"""

RANGE_ENDS_OUTPUT = """19 20 
19 20 21 
19 20 21 
19 20 21 22 
5 
5 6 
5 6 7 8 
7 8 
7 8 9 
7 8 9 10 11 
3 4 5 6 7 
3 4 5 6 7 
11 12 

11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 
5 6 -1 0 
6 7 2 3 
50 51 250 251 252 
50 250 251 
"""

# The other places a value waits in a slot while an expression that opens
# scopes is evaluated: loops over lists, maps and strings, `while let`,
# `if let`, bindings beside a guard, a `match`'s value, arguments, compound
# assignment and its places, the parts of structs, tuples, lists and strings,
# `&&` and `||`, slices, `?`, `defer`, let-else, `async let`, `await`.
OTHERS = """import std.task as task

struct P { x: int, y: int }

impl P {
    fun grow(var self, n: int) { self.x += n }
}

impl Add for P {
    fun add(self, other: P) -> P { return P { x: self.x + other.x, y: self.y + other.y } }
}

enum E { A(int), B(int, P), C }

fun pick(b: bool, n: int) -> E {
    if b { return E.B(n, P { x: n, y: n + 1 }) }
    return E.C
}

fun three(a: int, p: P, s: str) -> str { return f"{a} {p.x} {p.y} {s}" }

fun list_loop(b: bool) -> str {
    var out = ""
    for v in (if b { let q = (4, 5); [q.0, q.1] } else { let r = (6, 7); [r.1] }) {
        for w in [v, if b { let z = (v, 9); z.1 } else { 8 }] { out = out + f"{v}{w} " }
    }
    return out
}

fun map_loop(b: bool) -> str {
    var out = ""
    for k in (if b { let q = (4, 5); [q.0: "a", q.1: "b"] } else { [7: "c"] }) { let m = (k, k); out = out + f"{m.0 + m.1} " }
    for (k, v) in (if b { let q = (4, "x"); [q.0: q.1] } else { [7: "c"] }).items() { out = out + f"{k}{v} " }
    for c in (if b { let q = ("hé", 1); q.0 } else { "z" }) { let m = (c, c); out = out + f"{m.0}{m.1} " }
    return out
}

fun while_let(n: int) -> str {
    var out = ""
    var i = n
    while let B(a, p) = pick(if i > 0 { let q = (i, 1); q.1 == 1 } else { false }, match i { 1 => { let t = (9, 9); t.0 }, _ => i }) {
        let m = (a, p.y)
        out = out + f"{m.0} {p.x} {m.1} "
        i -= 1
    }
    return out
}

fun if_let(b: bool) -> str {
    if let B(a, p) = pick(b, if b { let q = (3, 4); q.0 + q.1 } else { 0 }) {
        let r = (a, p.x, p.y)
        return f"{r.0} {r.1} {r.2}"
    } else { let s = (5, 6); return f"{s.0}{s.1}" }
}

// a guard that opens scopes after the arm's bindings were stored
fun guards(e: E, k: int) -> str {
    return match e {
        A(n) if (if k > 1 { let q = (k, 7); q.0 == n } else { let r = (8, 9); r.0 == n }) == true => f"g{n}"
        A(n) => { let q = (n, n); f"a{q.0}{q.1}" }
        B(n, p) if (match p { P { x: 0, y } => { let q = (y, 1); q.0 > 0 }, P { x, y } => { let q = (x, y); q.0 > q.1 } }) == true => f"h{n} {p.x} {p.y}"
        B(n, P { x, y }) => f"b{n} {x} {y}"
        C => "c"
    }
}

fun nested_value(e: E, b: bool) -> str {
    let p = match e {
        A(n) => if b { let q = P { x: n, y: 1 }; q } else { let r = P { x: 2, y: n }; r }
        B(n, p) => { let s = p; match s { P { x, y } => { let t = P { x: y, y: x }; t } } }
        C => P { x: 0, y: 0 }
    }
    return f"{p.x} {p.y}"
}

fun arguments(b: bool) -> str {
    return three(
        if b { let q = (1, 2); q.0 } else { let r = (3, 4); r.1 },
        match pick(b, 5) { B(n, p) => { let s = p; s }, _ => { let t = P { x: 9, y: 8 }; t } },
        if b { let u = ("yes", 1); u.0 + "!" } else { let v = ("no", 2); v.0 }
    )
}

fun compound(b: bool) -> str {
    var xs = [10, 20, 30]
    var m: [str: int] = ["a": 1, "b": 2]
    var ps = [P { x: 1, y: 2 }, P { x: 3, y: 4 }]
    var n = 100
    n += if b { let q = (1, 2); q.1 } else { let r = (3, 4); r.0 }
    xs[if b { let q = (1, 2); q.0 } else { 2 }] += match b { true => { let t = (5, 6); t.1 }, false => { let u = (7, 8); u.0 } }
    m[if b { let q = ("a", 2); q.0 } else { "b" }] += if b { let q = (1, 2); q.1 } else { 9 }
    ps[if b { let q = (1, 2); q.0 } else { 0 }].y = if b { let q = (50, 60); q.1 } else { 70 }
    ps[if b { let q = (1, 2); q.0 } else { 0 }].grow(if b { let q = (50, 60); q.1 } else { 70 })
    xs.push(if b { let q = (1, 2); q.1 } else { 3 })
    return f"{n} {xs[0]} {xs[1]} {xs[2]} {xs[3]} {m["a"]} {m["b"]} {ps[0].x} {ps[0].y} {ps[1].x} {ps[1].y}"
}

fun parts(b: bool) -> str {
    let p = P { x: if b { let q = (1, 2); q.0 } else { 3 }, y: if b { let r = (4, 5); r.1 } else { 6 } }
    let t = (p, if b { let q = P { x: 7, y: 8 }; q } else { p }, [if b { let q = (1, 2); q.1 } else { 9 }])
    let e = E.B(if b { let q = (1, 2); q.1 } else { 9 }, if b { let r = P { x: 4, y: 5 }; r } else { p })
    let v = P { x: 1, y: 1 } + (if b { let r = P { x: 4, y: 5 }; r } else { p })
    let s = f"{if b { let q = (1, 2); q.1 } else { 9 }} {if b { let q = ("s", 2); q.0 } else { "t" }}"
    let f = (z: int) => z + (if b { let q = (1, 2); q.1 } else { 9 }) + p.x
    let c = ("a" + (if b { let q = ("s", 2); q.0 } else { "t" })) + (match e { B(n, w) => { let q = (n, w.x); f"{q.0}{q.1}" }, _ => "-" })
    return f"{t.0.x} {t.0.y} {t.1.x} {t.1.y} {t.2[0]} {guards(e, 1)} {v.x} {v.y} {s} {f(3)} {c}"
}

fun shorts(b: bool, n: int) -> str {
    let x = n > 1 && (if b { let q = (n, 3); q.0 == q.1 } else { let r = (n, 4); r.0 == r.1 }) || (match n { 5 => { let s = (n, b); s.1 }, _ => false })
    let xs = [1, 2, 3, 4, 5, 6]
    let ys = xs[(if b { let q = (1, 2); q.0 } else { 0 }):(if b { let r = (3, 4); r.1 } else { 2 })]
    return f"{x} {ys.len()} {ys[0]}"
}

fun question(b: bool) -> Option<int> {
    let v = (if b { let q = (Some(4), 1); q.0 } else { None })?
    defer { let d = (v, 1); print(d.0 + d.1) }
    let Some(w) = (if b { let q = (Some(5), 1); q.0 } else { None }) else { return None }
    return Some(v * 10 + (if b { let q = (w, 1); q.0 } else { 0 }))
}

async fun later(n: int) -> int {
    await task.yield()
    return n * 2
}

async fun asynchronous(b: bool) -> str {
    var out = ""
    async let l = later(if b { let q = (3, 1); q.0 } else { 4 })
    async let r = later(match pick(b, 6) { B(n, p) => { let s = (n, p.y); s.1 }, _ => { let t = (1, 2); t.0 } })
    for v in (if b { let q = (4, 5); [q.0, q.1] } else { [6] }) { out = out + f"{await later(v)} " }
    for c in (if b { let q = ("hi", 5); q.0 } else { "o" }) { await task.yield(); out = out + f"{c} " }
    let m = match pick(b, if b { let q = (3, 1); q.0 } else { 4 }) {
        B(n, p) if (if n > 1 { let q = (n, 3); q.0 == q.1 } else { false }) == true => { let k = await later(n); k + p.y }
        _ => 0
    }
    while let B(a, p) = pick(out.len() < 40, if b { let q = (3, 1); q.0 } else { 4 }) { out = out + f"{await later(a)}{p.y} " }
    return out + f"{await l} {await r} {m}"
}

async fun main() {
    for b in [true, false] {
        print(list_loop(b))
        print(map_loop(b))
        print(if_let(b))
        print(nested_value(E.A(5), b))
        print(arguments(b))
        print(compound(b))
        print(parts(b))
        for n in [1, 3, 4, 5] { print(shorts(b, n)) }
        print(question(b).unwrap_or(-1))
        print(await asynchronous(b))
    }
    print(while_let(3))
    print(nested_value(E.B(1, P { x: 2, y: 3 }), true))
    for e in [E.A(8), E.A(2), E.B(1, P { x: 0, y: 5 }), E.B(1, P { x: 5, y: 4 }), E.B(1, P { x: 4, y: 5 }), E.C] {
        print(guards(e, 1))
        print(guards(e, 2))
    }
}
"""

OTHERS_OUTPUT = """44 49 55 59 
8 10 4x hh éé 
7 7 8
5 1
1 5 6 yes!
102 10 26 30 2 3 2 1 2 63 60
1 5 7 8 2 b2 4 5 5 6 2 s 6 as24
false 3 2
true 3 2
false 3 2
true 3 2
5
45
8 10 h i 64 64 64 64 64 64 64 64 64 64 64 6 14 10
77 78 
14 7c zz 
56
2 5
4 9 8 no
103 10 20 37 3 1 11 71 70 3 4
3 6 3 6 9 b9 3 6 4 7 9 t 15 at93
false 2 1
false 2 1
true 2 1
false 2 1
-1
12 o 85 85 85 85 85 85 85 85 85 85 85 85 8 2 0
3 3 4 2 2 3 9 9 10 
3 2
g8
a88
a22
g2
h1 0 5
h1 0 5
h1 5 4
h1 5 4
b1 4 5
b1 4 5
c
c
"""


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class SlotScopes(unittest.TestCase):
    def outputs(self, source: str) -> dict[str, tuple[str, str, int]]:
        """What `source` gives interpreted, built, and built with `-g`."""
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, source)
            out = {"interpreted": selfhost_run(path)}
            ways = [("built", False)]
            if BUILD_TARGET.startswith("x86_64"):    # (the targets with `-g`)
                ways.append(("built with -g", True))
            for way, debug in ways:
                binary = os.path.join(tmp, "prog")
                native_build(Program(path), binary, debug=debug)
                argv, exe = run_argv(binary)
                p = subprocess.run(argv, executable=exe, capture_output=True, text=True, timeout=60)
                out[way] = (p.stdout, p.stderr, p.returncode)
        return out

    maxDiff = None

    def same(self, source: str, want: str = "") -> None:
        """The three ways agree, and begin with `want`."""
        out = self.outputs(source)
        for way, (stdout, stderr, code) in out.items():
            with self.subTest(way=way):
                self.assertEqual((stderr, code), ("", 0))
                self.assertEqual(stdout, out["interpreted"][0])
                self.assertEqual(stdout[:len(want)], want)

    def test_a_range_end_that_opens_scopes(self):
        self.same(RANGE_ENDS, RANGE_ENDS_OUTPUT)

    def test_other_values_kept_while_scopes_open(self):
        self.same(OTHERS, OTHERS_OUTPUT)

    def test_generated_programs(self):
        # (test_registers' generator, whose ranges end in `if`s and `match`es;
        # other seeds, and `-g`)
        for seed in range(100, 116):
            with self.subTest(seed=seed):
                self.same(Generator(seed).program())


if __name__ == "__main__":
    unittest.main()
