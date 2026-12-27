"""Burn test: what a register allocator can get wrong (MYLA-1021): more live
values than registers, values live across calls, recursion, panics and task
switches, integers and floats of every width mixed, arguments that trade
places. Hand-written programs and generated ones (from fixed seeds), each
interpreted and built for the target, which must print the same.
"""
from __future__ import annotations

import os
import random
import subprocess
import tempfile
import unittest

from ._native import CAN_BUILD_NATIVE, SKIP_REASON, run_source_both_now, target_flags
from ._targets import target
from ._tools import STDLIB_ROOT, selfhost_tool

_NAMES = [f"v{i}" for i in range(24)]

# 24 integers and 24 floats live across a call, in a loop, changed on the way
MANY = (
    "fun step(a: int64, b: float) -> int64 {\n    if a > 1000 { return step(a / 2, b) }\n    return a + (b as int64)\n}\n\n"
    "fun half(x: float) -> float {\n    if x > 100.0 { return half(x / 4.0) }\n    return x / 2.0\n}\n\n"
    "fun many(n: int64, x: float) -> int64 {\n"
    + "".join(f"    var {v}: int64 = n * {3 * i + 1}\n    var f{v}: float = x * {i}.25\n" for i, v in enumerate(_NAMES))
    + "    for i in 0..9 {\n"
    + "".join(f"        {v} = {v} + step({_NAMES[(i * 7 + 1) % 24]} % 5000, f{_NAMES[(i * 5 + 2) % 24]})\n"
              f"        f{v} = half(f{v} + f{_NAMES[(i * 11 + 3) % 24]})\n" for i, v in enumerate(_NAMES))
    + "    }\n    var s: int64 = 0\n    var t = 0.0\n"
    + "".join(f"    s = (s * 31 + {v}) % 1000000007\n    t = t * 0.5 + f{v}\n" for v in _NAMES)
    + "    return s + ((t * 1000.0) as int64)\n}\n\n"
    "fun main() {\n    print(many(3, 1.5))\n    print(many(-7, 0.1))\n}\n"
)

# the same without a call: every register, then the frame
LEAF = (
    "fun leaf(n: int64, x: float) -> int64 {\n"
    + "".join(f"    var {v}: int64 = n + {i}\n    var f{v}: float = x + {i}.5\n" for i, v in enumerate(_NAMES * 1))
    + "".join(f"    var w{i}: float = x - {i}.5\n" for i in range(12))
    + "    for i in 0..50 {\n"
    + "".join(f"        {v} = ({v} * 3 + {_NAMES[(i + 5) % 24]}) % 65537\n"
              f"        f{v} = f{v} * 0.25 + f{_NAMES[(i + 7) % 24]} + w{i % 12}\n" for i, v in enumerate(_NAMES))
    + "    }\n    var s: int64 = 0\n    var t = 0.0\n"
    + "".join(f"    s = (s * 31 + {v}) % 1000000007\n    t = t * 0.5 + f{v}\n" for v in _NAMES)
    + "    return s + ((t * 100.0) as int64)\n}\n\nfun main() {\n    print(leaf(3, 1.5))\n    print(leaf(1000, 0.0))\n}\n"
)

# arguments that trade registers with each other, in cycles, and words that
# travel on the stack; by a call, by a tail call and by `become`
TRADES = """
fun show(a: int, b: float, c: int64, d: uint8, e: bool, f: float32, g: int, h: int64, i: float, j: int) -> str {
    return f"{a} {b} {c} {d} {e} {f} {g} {h} {i} {j}"
}

fun turn(n: int, a: int64, b: int64, c: int64, d: int64, e: int64, f: int64, g: int64) -> int64 {
    if n == 0 { return a + 10 * b + 100 * c + 1000 * d + 10000 * e + 100000 * f + 1000000 * g }
    if n % 3 == 0 { return turn(n - 1, g, f, e, d, c, b, a) }
    return turn(n - 1, b, c, a, e, d, g, f)
}

fun wheel(n: int, a: int64, b: float, c: int64, d: float, e: int64, f: float, g: int64, h: int64, i: int64, j: float) -> float {
    if n == 0 { return a as float + b * 2.0 + c as float * 3.0 + d * 4.0 + e as float * 5.0 + f * 6.0 + g as float * 7.0 + h as float * 8.0 + i as float * 9.0 + j }
    become wheel(n - 1, i, j, a, b, c, d, e, g, h, f)
}

fun swap(f: (int64, int64) -> int64, a: int64, b: int64, n: int) -> int64 {
    let x = f(b, a)
    if n == 0 { return x - f(a, b) }
    return swap(f, x, a, n - 1) + b
}

fun main() {
    print(show(1, 2.5, 3, 4u8, true, 5.5, 6, 7, 8.25, 9))
    for n in 0..9 { print(turn(n, 1, 2, 3, 4, 5, 6, 7)) }
    for n in 0..12 { print(wheel(n, 1, 2.5, 3, 4.5, 5, 6.5, 7, 8, 9, 10.5)) }
    let k: int64 = 7
    print(swap((x: int64, y: int64) => x * 2 - y + k, 3, 5, 9))
}
"""

# deep recursion with values live across both calls, owned ones among them
RECURSION = """
struct P { a: int64, b: float, s: str }

fun walk(n: int, x: int64, y: float, s: str) -> P {
    if n == 0 { return P { a: x, b: y, s: s + "." } }
    let l = walk(n - 1, x + 1, y * 0.5, s)
    let k = x % 1000 * 3 - l.a
    let r = walk(n - 1, k, y + l.b, l.s)
    return P { a: (l.a * 7 + r.a * x + k) % 100003, b: l.b + r.b * 0.25 - y, s: if r.s.len() > 20 { s } else { r.s } }
}

fun depth(n: int, a: int64, b: int64, c: float) -> int64 {
    if n == 0 { return a }
    let d = a % 7 + b
    return depth(n - 1, b, a + 1, c + 1.0) + d + (c as int64)
}

fun main() {
    let p = walk(12, 5, 1.5, "x")
    print(f"{p.a} {p.b} {p.s}")
    print(depth(2000, 1, 2, 0.5))
}
"""

# containers grown, read and shared beside live values: the operations that
# call the runtime on one path only (append, copy on write, a string's build)
CONTAINERS = """
struct V { x: float, y: float32, n: int, t: str }

fun fill(n: int, k: int64, f: float) -> int64 {
    var xs: [int64] = []
    var vs: [V] = []
    var bs: [uint8] = []
    var m: [int: float] = [:]
    var sb = StringBuilder()
    var a = k
    var b = f
    for i in 0..n {
        a = (a * 31 + i as int64) % 10007
        xs.push(a)
        b = b * 0.5 + a as float
        vs.push(V { x: b, y: b as float32, n: i, t: f"{i}" })
        bs.push(a as uint8)
        m[i % 13] = b
        sb.append(f"{a % 10}")
        let old = vs
        vs[i / 2].x = b + 1.0
        vs[i / 2].n += old[i / 3].n
        if i % 5 == 4 {
            let v = vs.pop()
            a += v.n as int64 + v.t.len() as int64
            xs[^1] = a - old.len() as int64
        }
    }
    let s = sb.build()
    var h: int64 = 7
    for x in xs { h = (h * 33 + x) % 1000003 }
    for v in vs { h = (h * 33 + (v.x + v.y as float) as int64 + v.n as int64) % 1000003 }
    for c in bs { h = (h * 33 + c as int64) % 1000003 }
    for (i, x) in m.items() { h = (h * 33 + i as int64 + x as int64) % 1000003 }
    for i in 0..s.len() { h = (h * 33 + s[i] as int64) % 1000003 }
    return h + a
}

fun main() {
    print(fill(200, 3, 0.5))
    print(fill(37, 99, -4.0))
}
"""

# values live over `await`s: kept in the task's heap frame, not in registers,
# with workers running other tasks' code between; an actor's calls; a plain
# function with every saved register in use calling into the runtime
TASKS = """
import std.task as task

actor Sum { n: int64, f: float }

impl Sum {
    fun add(var self, k: int64, x: float) -> int64 {
        self.n = self.n + k
        self.f = self.f + x
        return self.n - self.n + k * 2
    }
    fun total(self) -> str { return f"{self.n} {self.f}" }
}

fun busy(a: int64, b: int64, x: float) -> int64 {
    var p = a
    var q = b
    var r = a + b
    var y = x
    for i in 0..40 {
        p = (p * 3 + q) % 10007
        q = (q * 5 + r) % 10009
        r = (r * 7 + p) % 10037
        y = y * 0.5 + (p as float)
    }
    return p + q + r + y as int64
}

async fun work(s: Sum, k: int64) -> int64 {
    let a = busy(k, 1, 0.5)
    let x = k as float * 0.25
    await task.yield()
    let b = await s.add(k, x)
    var c = a * 2 + b
    for i in 0..5 {
        let d = busy(c % 100, a % 100, x)
        await task.yield()
        c = c + d * (i as int64) + await s.add(0, 0.0)
    }
    if k % 4 == 0 { await task.sleep(1) }
    return a + b * 3 + c * 5 + (x * 8.0) as int64
}

async fun tree(s: Sum, n: int, k: int64) -> int64 {
    if n == 0 { return await work(s, k) }
    let u = busy(k, n as int64, 1.0)
    async let l = tree(s, n - 1, 2 * k)
    async let r = tree(s, n - 1, 2 * k + 1)
    let v = busy(u % 1000, k, 2.0)
    return (await l * 3 + await r * 5 + u + v) % 1000000007
}

async fun main() {
    let s = Sum { n: 0, f: 0.0 }
    print(await tree(s, 6, 1))
    print(await s.total())
}
"""

# a failure in the middle of live values, which the runner reports before it
# goes on with the next case
CASES = """from std.process import exit

#test(0)[0]
#test(5)[panic("five of 60 at 1.5")]
#test(3)[66]
#test(6)[exit(9)]
#test(4)[88]
fun guarded(n: int) -> int {
    let a = n * 2
    let b = n * 3
    let c = n * 7
    let x = n as float * 0.3
    let k = deeper(n, a + b)
    if n == 6 { exit(n + 3) }
    if n == 5 { panic(f"five of {a + b + c} at {x}") }
    return a + b + c + k
}

fun deeper(n: int, m: int) -> int {
    if n == 0 { return m * 2 }
    return deeper(n - 1, m + 1) - 2
}
"""


class Generator:
    """A program of functions over scalars of every width: locals changed in
    nested loops and branches, ranges whose ends are `if`s and `match`es with
    variables of their own, calls of the functions before. Integers wrap by
    name (`wrapping_add`), so the interpreter's overflow check stays quiet."""

    TYPES = ["int64", "int64", "int", "int", "uint32", "uint64", "uint8", "int16", "float", "float", "float32"]
    SUFFIX = {"int64": "i64", "int": "i32", "uint32": "u32", "uint64": "u64", "uint8": "u8", "int16": "i16"}

    def __init__(self, seed: int):
        self.r = random.Random(seed)
        self.functions: list[tuple[str, list[str], str]] = []

    def literal(self, t: str) -> str:
        r = self.r
        if t.startswith("float"):
            return f"{r.choice(['0.0', '1.0', '0.5', '-2.0', '3.75', '0.1', '1000.25', '-0.3'])}{'f32' if t == 'float32' else ''}"
        top = {"uint8": 255, "int16": 32767, "int": 2**31 - 1, "uint32": 2**32 - 1, "uint64": 2**64 - 1, "int64": 2**63 - 1}[t]
        v = r.choice([0, 1, 2, 7, 8, 100, 255, 4095, 4096, 4097, 65535, 65536, 0x12345678, 0xFFFF0000, 0x123456789ABCDEF, top]) % (top + 1)
        if not t.startswith("u") and r.random() < 0.3:
            return f"(-{v}{self.SUFFIX[t]})"
        return f"{v}{self.SUFFIX[t]}"

    def expr(self, t: str, names: dict[str, str], depth: int) -> str:
        r = self.r
        same = [n for n, u in names.items() if u == t]
        if depth == 0 or r.random() < 0.2:
            return r.choice(same) if same and r.random() < 0.8 else self.literal(t)
        kind = r.random()
        if kind < 0.15:
            n = r.choice(list(names))
            return f"({n} as {t})"
        if kind < 0.3 and self.functions:
            usable = [f for f in self.functions if f[2] == t]
            if usable:
                name, params, _ = r.choice(usable)
                return f"{name}({', '.join(self.expr(p, names, min(depth - 1, 1)) for p in params)})"
        a, b = self.expr(t, names, depth - 1), self.expr(t, names, depth - 1)
        if kind < 0.35:
            return f"(if {self.condition(names)} {{ {a} }} else {{ {b} }})"
        if kind < 0.42 and not t.startswith("float"):
            # a condition's own 0 or 1 (MYLA-2351), a side of another at times
            yes, no = r.choice([("1", "0"), ("0", "1"), *([] if t.startswith("u") else [("-1", "0"), ("0", "-1")])])
            flag = f"if {self.condition(names)} {{ {yes}{self.SUFFIX[t]} }} else {{ {no}{self.SUFFIX[t]} }}"
            return f"({flag})" if r.random() < 0.6 else f"(if {self.condition(names)} {{ {flag} }} else {{ {a} }})"
        if t.startswith("float"):
            return f"({a} {r.choice(['+', '-', '*', '/'])} {b})"
        op = r.choice(["add", "sub", "mul", "&", "|", "^", ">>", "<<", "%", "/"])
        if op in ("add", "sub", "mul"):
            return f"({a}).wrapping_{op}({b})"
        if op in (">>", "<<"):
            bits = {"uint8": 7, "int16": 15, "int": 31, "uint32": 31}.get(t, 63)
            n = f"({b} & {bits})" if r.random() < 0.5 else str(r.randint(0, bits))
            return f"({a} {op} {n})"
        if op in ("%", "/"):
            # (never by -1: the minimum by it overflows)
            return f"({a} {op} (({b} & 63) + 1))"
        return f"({a} {op} {b})"

    def condition(self, names: dict[str, str]) -> str:
        t = self.r.choice(self.TYPES)
        if t.startswith("float") and self.r.random() < 0.15:
            # a NaN on one side
            c = f"((0.0 / 0.0) as {t}) {self.r.choice(['<', '<=', '>', '>=', '==', '!='])} {self.expr(t, names, 1)}"
            return f"!({c})" if self.r.random() < 0.5 else f"({c})"
        c = f"{self.expr(t, names, 1)} {self.r.choice(['<', '<=', '>', '>=', '==', '!='])} {self.expr(t, names, 1)}"
        return f"!({c})" if self.r.random() < 0.2 else f"({c})"

    def range_end(self, names: dict[str, str]) -> str:
        """A range's end, 1 to 8: a literal, or an `if` or `match` whose
        branches have variables of their own (MYLA-2090)."""
        r = self.r

        def branch() -> str:
            if r.random() < 0.3:
                return str(r.randint(1, 6))
            t, u = r.choice(self.TYPES), r.choice(["int", "int64", "uint8"])
            inner = {**names, "e0": t}
            pair = f"e2 = (e0, e1); (((e2.1 as int) & 7) + 1)" if r.random() < 0.5 else "e2 = e1 & 7; ((e2 as int) + 1)"
            return f"let e0 = {self.expr(t, names, 1)}; let e1 = {self.expr(u, inner, 1)}; let {pair}"

        kind = r.random()
        if kind < 0.4:
            return str(r.randint(1, 5))
        if kind < 0.7:
            return f"(if {self.condition(names)} {{ {branch()} }} else {{ {branch()} }})"
        t = r.choice(["int", "int64", "uint8"])
        return f"(match {self.expr(t, names, 1)} & 3 {{ 0 => {{ {branch()} }}, 1 => {{ {branch()} }}, e3 => {{ {branch()} }} }})"

    def block(self, names: dict[str, str], changed: list[str], depth: int, loops: int, pad: str) -> str:
        r, out = self.r, ""
        for _ in range(r.randint(2, 7)):
            kind = r.random()
            n = r.choice(changed)
            if kind < 0.12 and depth > 0:
                out += f"{pad}if {self.condition(names)} {{\n{self.block(names, changed, depth - 1, loops, pad + '    ')}{pad}}}"
                out += f" else {{\n{self.block(names, changed, depth - 1, loops, pad + '    ')}{pad}}}\n" if r.random() < 0.5 else "\n"
            elif kind < 0.24 and depth > 0 and loops > 0:
                i = f"i{loops}"
                out += f"{pad}for {i} in {r.randint(0, 3)}..{self.range_end(names)} {{\n"
                out += self.block({**names, i: "int"}, changed, depth - 1, loops - 1, pad + "    ") + f"{pad}}}\n"
            else:
                out += f"{pad}{n} = {self.expr(names[n], names, r.randint(1, 3))}\n"
        return out

    def function(self, k: int) -> str:
        r = self.r
        params = [r.choice(self.TYPES) for _ in range(r.randint(1, 11))]
        result = r.choice(self.TYPES)
        names = {f"p{i}": t for i, t in enumerate(params)}
        text = f"fun f{k}({', '.join(f'{n}: {t}' for n, t in names.items())}) -> {result} {{\n"
        changed = []
        for i in range(r.randint(2, 26)):
            t = r.choice(self.TYPES)
            text += f"    var x{i}: {t} = {self.expr(t, names, 1)}\n"
            names[f"x{i}"] = t
            changed.append(f"x{i}")
        text += self.block(names, changed, 3, 2, "    ")
        text += f"    var h: int64 = 17\n"
        for n, t in names.items():
            v = f"std_bits({n} as float)" if t.startswith("float") else f"({n} as int64)"
            text += f"    h = h.wrapping_mul(31).wrapping_add({v})\n"
        text += f"    return {'std_small(h) as ' + result if result.startswith('float') else 'h as ' + result}\n}}\n\n"
        self.functions.append((f"f{k}", params, result))
        return text

    def program(self) -> str:
        text = ("import std.math as math\n\n"
                "fun std_bits(x: float) -> int64 {\n    return math.to_bits(x) as int64\n}\n\n"
                "fun std_small(h: int64) -> float {\n    return (h % 100000) as float * 0.125\n}\n\n")
        for k in range(6):
            text += self.function(k)
        text += "fun main() {\n"
        for name, params, _ in self.functions:
            for _ in range(3):
                text += f"    print({name}({', '.join(self.literal(p) for p in params)}))\n"
        return text + "}\n"


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class Registers(unittest.TestCase):
    def same(self, source: str) -> None:
        out, err, code = run_source_both_now(source)    # (which asserts that the two agree)
        self.assertEqual((err, code), ("", 0))
        self.assertTrue(out)

    def test_more_values_than_registers_across_calls(self):
        self.same(MANY)

    def test_more_values_than_registers_without_a_call(self):
        self.same(LEAF)

    def test_arguments_trading_places(self):
        self.same(TRADES)

    def test_deep_recursion(self):
        self.same(RECURSION)

    def test_containers_beside_live_values(self):
        self.same(CONTAINERS)

    def test_values_live_across_task_switches(self):
        self.same(TASKS)

    def test_generated_programs(self):
        for seed in range(1, 25):
            with self.subTest(seed=seed):
                self.same(Generator(seed).program())

    @unittest.skipIf(target() == "wasm32-wasi", "a case that exits ends the module: test_test_native has wasm32's runs")
    def test_a_failure_among_live_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cases.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(CASES)
            p = subprocess.run([selfhost_tool("main"), "test", path, "--native", "--stdlib", STDLIB_ROOT, *target_flags()],
                               capture_output=True, text=True)
            self.assertIn("5/5 passed", p.stdout, p.stdout + p.stderr)


if __name__ == "__main__":
    unittest.main()
