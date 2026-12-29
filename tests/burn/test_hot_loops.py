"""Burn tests of what a loop doesn't do again every turn (MYLA-1401):
extending a narrow sum (lowbits.my), loading a list from a struct
(fieldloads.my), checking an index it has checked (rechecks.my), loading a
list it has made its own (hoist.my), and on x86-64 a float `==` as a value
before the branch on it.

- `Steps`: what a turn of the common loops takes on x86-64.
- `Traps`: hand-written loops, each with one reason why such work can't go:
  the same output, message and position interpreted, built and built with
  `--checked`.
- `Generated`: loops of narrow integers from seeds, whose every step wraps.
"""
from __future__ import annotations

import random
import re
import subprocess
import tempfile
import unittest

from . import test_loop_checks as loop_checks
from ._native import BUILD_TARGET, READS_X86, X86_REASON, write_program
from ._tools import STDLIB_ROOT, selfhost_tool

# A function each, and the instructions of its innermost loop.
STEPS = {
    "over": (5, "fun over(xs: [int]) -> int { var s = 0; for i in 0..xs.len() { s += xs[i] }; return s }", "over([1])"),
    "each": (5, "fun each(xs: [int]) -> int { var s = 0; for x in xs { s += x }; return s }", "each([1])"),
    "while_": (5, "fun while_(xs: [int], n: int) -> int { var s = 0; var i = 0; while i < n { s += xs[i]; i += 1 }; return s }", "while_([1], 1)"),
    "rows": (5, "fun rows(m: [[int]]) -> int { var s = 0; for i in 0..m.len() { for j in 0..m[i].len() { s += m[i][j] } }; return s }", "rows([[1]])"),
    "field": (5, "fun field(b: Box) -> int { var s = 0; for i in 0..b.xs.len() { s += b.xs[i] }; return s }", "field(Box { k: 1, xs: [1] })"),
    "captured": (6, "fun captured(xs: [int], n: int) -> int { let f = (k: int) => { var s = 0; for i in 0..n { s += xs[i] * k }; return s }; return f(2) }", "captured([1], 1)"),
    "text": (5, "fun text(s: str) -> int { var n = 0; for i in 0..s.len() { n += s[i] as int }; return n }", 'text("a")'),
    "indirect": (8, "fun indirect(xs: [int], at: [int]) -> int { var s = 0; for i in 0..at.len() { s += xs[at[i]] }; return s }", "indirect([1], [0])"),
    "swapped": (13, "fun swapped(ys: [int]) -> int { var xs = ys; var i = 0; var j = xs.len() - 1; while i < j { let t = xs[i]; xs[i] = xs[j]; xs[j] = t; i += 1; j -= 1 }; return xs[0] }", "swapped([1])"),
    "nonzero": (9, "fun nonzero(xs: [float]) -> int { var n = 0; for x in xs { if x != 0.0 { n += 1 } }; return n }", "nonzero([1.0])"),
}

# One function a case, called with two numbers (`loop_checks.CASES`).
CASES = {
    # the first of two checks of one index traps, at its own position
    "swaps": ("""fun swaps(ys: [int], a: int, b: int) -> int {
    var xs = ys
    var i = a
    var j = b
    while i < j {
        let t = xs[i]
        xs[i] = xs[j]
        xs[j] = t
        i += 1
        j -= 1
    }
    return xs[0] * 10 + xs[3]
}""", "swaps([1, 2, 3, 4], a, b)", [(0, 3), (0, 4), (-1, 3), (2, 9), (-3, -1), (3, 0)]),
    # an index that changes between
    "steps_between": ("""fun steps_between(xs: [int], a: int, n: int) -> int {
    var s = 0
    var i = a
    var k = 0
    while k < n {
        s = s * 3 + xs[i]
        i += 1
        s = s * 5 + xs[i]
        if xs[i] > 2 { s += xs[i] }
        k += 1
    }
    return s
}""", "steps_between([1, 2, 3, 4], a, b)", [(0, 3), (0, 4), (3, 1), (-1, 1), (1, 2), (1, 3)]),
    # a list that gets shorter between
    "pops": ("""fun pops(ys: [int], a: int, n: int) -> int {
    var xs = ys
    var s = 0
    var k = 0
    while k < n {
        s += xs[a]
        s += xs.pop()
        s += xs[a]
        k += 1
    }
    return s
}""", "pops([1, 2, 3, 4], a, b)", [(0, 2), (0, 3), (0, 4), (0, 5), (3, 1), (1, 3), (2, 2)]),
    # or longer, or is another one
    "replaced": ("""fun replaced(ys: [int], zs: [int], a: int, n: int) -> int {
    var xs = ys
    var s = 0
    for k in 0..n {
        s = s * 3 + xs[a]
        if k == 1 { xs = zs }
        if k == 3 { xs.push(9) }
        s = s * 3 + xs[a]
    }
    return s
}""", "replaced([1, 2, 3, 4], [5, 6], a, b)", [(0, 5), (1, 5), (2, 1), (2, 2), (3, 5), (4, 1)]),
    # two lists written at one index, made their own every turn, and two rows
    "two_lists": ("""fun slow(x: int) -> int { return if x > 3 { slow(x - 3) } else { x } }
fun two_lists(us: [int], vs: [int], m: [[int]], a: int, n: int) -> int {
    var xs = us
    var ys = vs
    var g = m
    var s = 0
    for k in 0..n {
        let t = slow(s + k)
        xs[a] = t
        ys[a] = t + 1
        s = s * 3 + xs[a] + ys[a]
        s += g[0][a] * g[k][a]
        g[k][a] += slow(g[k][a])
    }
    return s
}""", "two_lists([1, 2, 3, 4], [5, 6, 7], [[1, 2, 3], [4, 5], [6]], a, b)", [(0, 3), (0, 4), (1, 2), (1, 3), (2, 1), (2, 2), (3, 1), (4, 1)]),
    # a call that changes the list of a struct
    "shrinks": ("""struct Stack { xs: [int], n: int }
impl Stack {
    fun drop_last(var self) -> int {
        self.n += 1
        if self.n > 100 { self.n = self.drop_last() }
        return self.xs.pop()
    }
    fun run(var self, a: int, n: int) -> int {
        var s = 0
        for k in 0..n { s = s * 3 + self.xs[a] + self.drop_last() * self.xs[a] }
        return s
    }
}
fun shrinks(a: int, n: int) -> int {
    var st = Stack { xs: [1, 2, 3, 4], n: 0 }
    return st.run(a, n) + st.xs.len()
}""", "shrinks(a, b)", [(0, 2), (0, 3), (0, 4), (3, 1), (3, 0), (1, 3), (5, 1)]),
    # a member the loop writes, and one it doesn't
    "members": ("""struct Two { xs: [int], ys: [int] }
impl Two {
    fun turn(var self, a: int, n: int) -> int {
        var s = 0
        for k in 0..n {
            s = s * 3 + self.xs[a] + self.ys[k & 1]
            if k == 2 { self.xs = self.ys }
            self.ys[1] += 1
        }
        return s
    }
}
fun members(a: int, n: int) -> int {
    var t = Two { xs: [1, 2, 3], ys: [4, 5] }
    let u = t
    return t.turn(a, n) * 100 + u.ys[1] * 10 + t.ys[1]
}""", "members(a, b)", [(0, 2), (1, 6), (2, 3), (2, 4), (3, 1), (3, 0)]),
    # a local struct's, written as a whole
    "whole": ("""struct Pair { xs: [int], n: int }
fun whole(a: int, n: int) -> int {
    var p = Pair { xs: [1, 2, 3], n: 0 }
    let q = Pair { xs: [7], n: 1 }
    var s = 0
    for k in 0..n {
        s = s * 3 + p.xs[a]
        if k == 1 { p = q }
    }
    return s
}""", "whole(a, b)", [(0, 4), (1, 2), (1, 3), (2, 2), (3, 1)]),
    # a loop that runs no turn, or leaves before the element
    "leaves": ("""struct Held { xs: [int], stop: int }
fun leaves(h: Held, a: int, n: int) -> int {
    var s = 0
    for k in 0..n {
        if k == h.stop { return s * 2 }
        s += h.xs[a + k]
    }
    return s
}""", "leaves(Held { xs: [1, 2, 3], stop: 2 }, a, b)", [(0, 0), (9, 0), (1, 5), (2, 5), (0, 9)]),
    # a sum that passes its type's limit and is read in the loop, or after it
    "sums": ("""fun sums(xs: [int], a: int, n: int) -> int {
    var s = a
    var most = a
    for k in 0..n {
        s += xs[k & 3]
        if s > most { most = s }
    }
    var t = a
    for k in 0..n { t += xs[k & 3] }
    if t != s { return -1 }
    return most / 3 + t % 7
}""", "sums([1, 2, 3, 4], a, b)", [(0, 4), (2147483640, 3), (2147483640, 9), (-5, 6)]),
    # floats: a NaN equals nothing, 0.0 is -0.0
    "floats": ("""fun floats(a: int, n: int) -> int {
    let nan = 0.0 / (a - a) as float
    let xs = [0.0, -0.0, nan, 1.5]
    let ys = [0.0f32, -0.0f32, nan as float32, 1.5f32]
    var s = 0
    for k in 0..n {
        s = s * 2
        if xs[k] == 0.0 { s += 1 }
        s = s * 2
        if xs[k] != xs[k] { s += 1 } else { s += 0 }
        s = s * 2
        if ys[k] != 0.0f32 { s += 1 }
        s = s * 2
        if ys[k] == ys[(k + a) & 3] { s += 1 }
        var m = 0
        while xs[k] == 0.0 && m < 2 { m += 1 }
        s = s * 2 + m
    }
    return s
}""", "floats(a, b)", [(0, 4), (1, 4), (2, 3), (0, 5)]),
}


@unittest.skipUnless(READS_X86, X86_REASON)
class Steps(unittest.TestCase):
    def test_a_turn(self) -> None:
        source = "struct Box { k: int, xs: [int] }\n" + "\n".join(f for _, f, _ in STEPS.values())
        source += "\nfun main() {\n" + "\n".join(f"    print({call})" for _, _, call in STEPS.values()) + "\n}\n"
        with tempfile.TemporaryDirectory() as tmp:
            asm = subprocess.run([selfhost_tool("gen_main"), write_program(tmp, source), STDLIB_ROOT], capture_output=True, text=True,
                                 check=True).stdout
        for name, (most, _, _) in STEPS.items():
            with self.subTest(name):
                fn = name if name != "captured" else r"captured__lam\d+"
                lines = re.search(rf"^myla_{fn}:\n(.*?)\n\tret\n", asm, re.S | re.M).group(1).splitlines()
                label = {line[:-1]: k for k, line in enumerate(lines) if line.endswith(":")}
                backs = [(label[m.group(1)], k) for k, line in enumerate(lines)
                         if (m := re.match(r"\tj\w+ (\.L\S+)$", line)) and label.get(m.group(1), k) < k]
                loops = [lines[a:b + 1] for a, b in backs if sum(a <= c and d <= b for c, d in backs) == 1]
                turns = [sum(line.startswith("\t") for line in lp) for lp in loops]
                self.assertLessEqual(min(turns), most, "\n".join(lines))


class Traps(loop_checks.Same):
    def test_hand_written_loops(self) -> None:
        argvs = [[name, str(a), str(b)] for name, (_, _, numbers) in CASES.items() for a, b in numbers]
        got = self.compare(loop_checks.case_program(CASES), argvs)
        for name in CASES:
            errors = [e for (n, _, _), (_, e) in got.items() if n == name]
            self.assertTrue(any(errors), name)
            self.assertFalse(all(errors), name)


TYPES = {"int8": "i8", "int16": "i16", "int32": "i32", "uint8": "u8", "uint16": "u16", "uint32": "u32", "int64": "i64", "uint64": "u64"}


class Narrow:
    """A program of loops over variables of the integer types, from a seed:
    sums, products, shifts, bitwise operations and casts of them, read by each
    other, by what needs their value (a comparison, a division, an index, a
    wider cast) and after the loop."""

    def __init__(self, seed: int) -> None:
        self.rng = random.Random(seed)

    def value(self, t: str, depth: int) -> str:
        r = self.rng
        if depth == 0 or r.random() < 0.15:
            names = [v for v, vt in self.vars if vt == t]
            return r.choice(names) if names and r.random() < 0.8 else f"{r.choice([1, 3, 7, 100, 127])}{TYPES[t]}"
        a = self.value(t, depth - 1)
        k = r.randrange(15)
        if k < 5:
            return f"{a}.wrapping_{r.choice(['add', 'sub', 'mul'])}({self.value(t, depth - 1)})"
        if k < 8:
            return f"({a} {r.choice('&|^')} {self.value(t, depth - 1)})"
        if k == 8:
            return f"(~{a})"
        if k in (9, 10):
            bits = int(re.sub(r"\D", "", t))
            return f"({a} {r.choice(['<<', '>>'])} {r.randrange(bits)})"
        if k == 11:
            return f"({a} {r.choice('/%')} {r.choice([3, 7, 10])}{TYPES[t]})"
        if k == 12 and t in ("uint32", "uint64"):
            return f"{a}.rotate_left({r.randrange(31)})"
        other = r.choice(list(TYPES))
        if k == 13:
            return f"(xs[({self.value(other, depth - 1)} & 7{TYPES[other]}) as int] as {t})"
        return f"({self.value(other, depth - 1)} as {t})"

    def function(self, name: str) -> str:
        r = self.rng
        types = r.sample(list(TYPES), 2)
        self.vars = [(f"v{k}", r.choice(types)) for k in range(r.randrange(2, 6))]
        lines = [f"fun {name}(xs: [int], n: int) -> uint64 {{"]
        lines += [f"    var {v}: {t} = {r.randrange(100)}" for v, t in self.vars]
        own = self.vars[:]
        self.vars = [*own, ("k", "int32")]
        lines.append("    for k in 0..n {")
        for _ in range(r.randrange(2, 7)):
            v, t = r.choice(own)
            line = f"{v} = {self.value(t, r.randrange(1, 4))}"
            if r.random() < 0.6:     # (what a variable was goes on in it)
                line = f"{v} = {v}.wrapping_{r.choice(['add', 'sub', 'mul'])}({self.value(t, r.randrange(1, 4))})"
            if r.random() < 0.3:
                w, wt = r.choice(self.vars)
                line = f"if {w} {r.choice(['<', '>', '==', '!='])} {self.value(wt, 1)} {{ {line} }}"
            lines.append("        " + line)
        lines += ["    }", "    var h = 0u64"]
        lines += [f"    h = h.wrapping_mul(31).wrapping_add({v} as uint64)" for v, _ in own]
        return "\n".join([*lines, "    return h", "}"])

    def program(self, functions: int) -> str:
        out = [self.function(f"f{k}") for k in range(functions)]
        calls = [f"        print(f{k}([3, -1, 2147483647, 0, -2147483647, 77, 65535, 128], n))" for k in range(functions)]
        return "\n".join([*out, "fun main() {", "    for n in [0, 1, 2, 9] {", *calls, "    }", "}", ""])


class Generated(loop_checks.Same):
    def test_narrow_integers(self) -> None:
        # (emulators start a program slowly)
        for seed in range(12 if BUILD_TARGET == "x86_64-linux" else 4):
            with self.subTest(seed=seed):
                self.compare(Narrow(seed).program(12), [[]])


if __name__ == "__main__":
    unittest.main()
