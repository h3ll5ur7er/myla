"""Burn tests of element checks made once, before a loop (MYLA-1919,
loopchecks.my, and `hoist_cows` for a list behind `var self`).

- `Shape`: the IR of the loops of benchmarks/kernels and of ones that must
  keep their checks: which checks, sums and copy-on-write checks each version
  of a loop has.
- `Traps`: hand-written loops, each with one reason why an index tested before
  it would tell something else than one tested in it: the same output, message
  and position interpreted, built and built with `--checked`.
- `Generated`: programs of such loops from seeds (`_loop_programs`).
- `Instructions`: what a step of the kernels takes on x86-64.
"""
from __future__ import annotations

import concurrent.futures
import os
import re
import subprocess
import tempfile
import unittest

from ._loop_programs import LoopPrograms
from ._native import (BUILD_TARGET, CAN_BUILD_NATIVE, HOST_TARGET, READS_X86, SKIP_REASON, X86_REASON, Program, native_build, run_argv,
                      selfhost_run, write_program)
from ._tools import STDLIB_ROOT, selfhost_tool

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KERNELS = os.path.join(ROOT, "benchmarks", "kernels", "kernels.my")

# Loops for `Shape`; `main` only calls them.
LOOPS = """struct Row { data: [float64], n: int, other: [float64] }
impl Row {
    fun through_self(var self, k: float64) {
        for i in 0..self.data.len() { self.data[i] += k }
    }
    fun counted(var self, a: Row, from_a: int) {
        for i in 0..a.n {
            self.data[i] = a.data[from_a + i]
            self.n += 1
        }
    }
    fun handed_on(var self) {
        for i in 0..self.data.len() {
            self.data[i] = 1.0
            self.other = self.data
        }
    }
}
impl [float64] {
    fun of_a_list(var self, a: int, n: int, k: float64) {
        for i in 0..n { self[a + i] += k }
    }
    fun replaced(var self, k: float64) {
        for i in 0..self.len() {
            self[i] = k
            self = [k]
        }
    }
}
fun reversed(xs: [int], ys: [int], n: int) -> int {
    var s = 0
    for i in 0..n { s += xs[n - 1 - i] * ys[2 * i + 1] }
    return s
}
fun rows(given: [[int]], y: int, w: int) -> [[int]] {
    var g = given
    var x = 1
    while x < w {
        g[y][x] += g[y - 1][x - 1]
        x += 1
    }
    return g
}
fun own_counter(xs: [int], ys: [int]) -> int {
    var s = 0
    var at = 0
    for x in xs {
        s += x * ys[at + 1]
        at += 1
    }
    return s
}
fun bytes_of(s: str, a: int, n: int) -> int {
    var h = 0
    for i in 0..n { h = h * 31 + (s[a + i] as int) }
    return h
}
fun of_elements(xs: [int], ys: [int], n: int) -> int {
    var s = 0
    for i in 0..n { s += xs[ys[i]] }
    return s
}
fun grows(xs: [int], n: int) -> int {
    var out = xs
    var s = 0
    for i in 0..n {
        out.push(i)
        s += out[i + 1]
    }
    return s
}
fun calls(xs: [int], n: int) -> int {
    var s = 0
    for i in 0..n {
        print(i)
        s += xs[i + 1]
    }
    return s
}
fun below(xs: [int]) -> int {
    var s = 0
    for i in 0..xs.len() { if i > 0 { s += xs[i - 1] } }
    return s
}
fun strides(n: int) -> [bool] {
    var out = [false, false, false, false]
    for by in 1..n {
        var j = by
        while j < n {
            out[j] = true
            j += by
        }
    }
    return out
}
fun scan(xs: [int], a: int, n: int) -> int {
    var i = a
    while i < n && xs[i] != 0 { i += 1 }
    return i
}
fun blanks(s: str, a: int) -> int {
    var i = a
    while i < s.len() && (s[i] == ' ' || s[i] == '\\t') { i += 1 }
    return i
}
fun down(xs: [int], n: int) -> int {
    var s = 0
    var i = n
    while i > 0 {
        i -= 1
        s = s * 3 + xs[i]
    }
    return s
}
fun down_to_0(xs: [int], n: int) -> int {
    var s = 0
    var i = n - 1
    while i >= 0 {
        s = s * 3 + xs[i]
        i -= 1
    }
    return s
}
fun lagged(xs: [int], a: int) -> int {
    var s = 0
    for i in 0..xs.len() { if i >= a { s += xs[i - a] } }
    return s
}
fun ahead(xs: [int]) -> int {
    var s = 0
    for i in 0..xs.len() { if i + 1 < xs.len() { s += xs[i + 1] } }
    return s
}
fun column(xs: [float64], src: int, across: int, n: int) -> float64 {
    var s = 0.0
    for p in 0..n { s += xs[src + p * across] }
    return s
}
fun transposed(given: [float64], xs: [float64], down: int, across: int, n: int) -> [float64] {
    var out = given
    for i in 0..n { out[i * down + 1] += xs[i * across * 2] }
    return out
}
fun late(xs: [int], a: int, n: int) -> int {
    var i = a
    while xs[i] != 0 && i < n { i += 1 }
    return i
}
fun main() {
    if strides(4)[1] { print(1) }
    print(scan([1, 0], 0, 2) + blanks(" a", 0) + down([1, 2], 2) + down_to_0([1, 2], 2) + lagged([1, 2], 1) + ahead([1, 2]) + late([1, 0], 0, 1))
    print(column([1.0, 2.0], 0, 1, 2) + transposed([1.0, 2.0], [1.0], 1, 1, 1)[0])
    var r = Row { data: [1.0], n: 1, other: [] }
    r.through_self(1.0)
    r.counted(r, 0)
    r.handed_on()
    r.data.of_a_list(0, 1, 1.0)
    r.data.replaced(1.0)
    print(reversed([1], [1, 2], 1) + rows([[1, 2], [3, 4]], 1, 2)[1][1] + own_counter([1], [1, 2]) + bytes_of("ab", 1, 1))
    print(of_elements([1], [0], 1) + grows([1], 1) + calls([1, 2], 1) + below([1, 2]))
}
"""


def functions(path: str, *flags: str) -> dict[str, str]:
    ir = subprocess.run([selfhost_tool("gen_main"), path, STDLIB_ROOT, "--emit-ir", *flags], capture_output=True, text=True,
                        check=True).stdout
    return dict(re.findall(r"^fun myla_(\S+)(.*?)^}", ir, re.M | re.S))


def innermost(body: str) -> list[str]:
    """The innermost loops of a function's IR, in order: the text from a block
    to the last one that jumps back to it."""
    blocks = re.findall(r"^(L\d+):\n(.*?)(?=^L\d+:|\Z)", body, re.M | re.S)
    at = {name: k for k, (name, _) in enumerate(blocks)}
    loops: dict[int, int] = {}
    for k, (_, text) in enumerate(blocks):
        for to in re.findall(r"L\d+", text.rstrip().splitlines()[-1]):
            if at.get(to, k + 1) <= k:
                loops[at[to]] = k
    return ["".join(text for _, text in blocks[a:b + 1]) for a, b in sorted(loops.items())
            if sum(a <= c and d <= b for c, d in loops.items()) == 1]


def counts(loop: str) -> tuple[int, int, int]:
    """(checked elements, copy-on-write checks, int32 sums and checks of ones)"""
    return (len(re.findall(r" = elem .* @\d+:\d+$", loop, re.M)), len(re.findall(r" = cow ", loop)),
            len(re.findall(r" = [-+*] int32 .*@|^  check ", loop, re.M)))


class Shape(unittest.TestCase):
    maxDiff = None

    def loops(self, *flags: str) -> dict[str, list[tuple[int, int, int]]]:
        with tempfile.TemporaryDirectory() as tmp:
            got = functions(write_program(tmp, LOOPS), *flags)
        return {name: [counts(lp) for lp in innermost(body)] for name, body in got.items()}

    def test_the_kernels(self) -> None:
        for flags in ((), ("--checked",)):
            got = functions(KERNELS, *flags)
            for name, checks in (("dot64", 1), ("dot32", 1), ("Frame64.product", 2), ("Frame32.product", 2), ("Frame64.smooth", 10),
                                 ("Frame32.smooth", 10), ("Pixels.blur", 4), ("Pixels.blend", 1)):
                with self.subTest(name, flags=flags):
                    fast, slow = [counts(lp) for lp in innermost(got[name])][-2:]
                    self.assertEqual((fast[0], slow[0]), (0, checks))
                    self.assertEqual((fast[1], slow[1]), (0, 0))
                    if not name.startswith("Pixels"):    # (whose bytes are summed, too)
                        self.assertEqual(fast[2], 0)

    def test_which_loops(self) -> None:
        got = self.loops()
        # the unchecked version, then the one that was there
        for name, checks in (("Row.through_self", 1), ("Row.counted", 2), ("__list.of_a_list", 1), ("reversed", 2), ("rows", 4), ("own_counter", 1), ("bytes_of", 1),
                             ("strides", 1), ("scan", 1), ("blanks", 1), ("down", 1), ("down_to_0", 1), ("below", 1), ("lagged", 1), ("ahead", 1), ("late", 1), ("column", 1), ("transposed", 2)):
            with self.subTest(name):
                self.assertEqual([lp[0] for lp in got[name]], [0, checks])
        self.assertEqual([lp[0] for lp in got["of_elements"]], [1, 2])
        # what it can't know, or knows to fail
        for name in ("grows", "calls"):
            with self.subTest(name):
                self.assertEqual([lp[0] for lp in got[name]], [1])

    def test_a_variable_stride(self) -> None:
        """The place goes up by the stride, with no product in the loop."""
        for flags in ((), ("--checked",)):
            with tempfile.TemporaryDirectory() as tmp:
                got = functions(write_program(tmp, LOOPS), *flags)
            for name in ("column", "transposed"):
                with self.subTest(name, flags=flags):
                    fast, slow = innermost(got[name])
                    self.assertEqual((len(re.findall(r" = \* int", fast)), counts(fast)[0]), (0, 0))
                    self.assertIn(" = * int", slow)

    def test_copy_on_write(self) -> None:
        got = self.loops()
        self.assertEqual([lp[1] for lp in got["Row.through_self"]], [0, 0])
        self.assertEqual([lp[1] for lp in got["Row.counted"]], [0, 0])
        self.assertEqual([lp[1] for lp in got["__list.of_a_list"]], [0, 0])
        self.assertEqual([lp[:2] for lp in got["__list.replaced"]], [(1, 1)])
        # a row: only once its index is known to be good
        self.assertEqual([lp[1] for lp in got["rows"]], [0, 1])
        self.assertEqual({lp[1] for lp in got["Row.handed_on"]}, {1})

    def test_checked_sums(self) -> None:
        got = self.loops("--checked")
        self.assertEqual(got["Row.counted"][0], (0, 0, 1))    # self.n += 1 stays
        self.assertEqual(got["rows"][0], (0, 0, 1))           # the elements' sum
        self.assertEqual(got["own_counter"][0][0], 0)
        self.assertEqual(got["own_counter"][0][2], 2)         # s += x * y

    @unittest.skipIf(HOST_TARGET == "aarch64-linux", "no debug information for aarch64 (`-g` is refused there)")
    def test_no_second_version_with_debug_information(self) -> None:
        self.assertEqual([lp[0] for lp in self.loops("-g")["reversed"]], [2])


# One function a case, called by name with two numbers. Each says why the
# first and the last turn don't tell all.
CASES = {
    # what the loop did before the trap shows: nothing but the position
    "first_bad": ("""fun first_bad(xs: [int], ys: [int], a: int, n: int) -> int {
    var s = 0
    for i in 0..n { s += xs[a + i] * ys[i] }
    return s
}""", "first_bad([1, 2, 3, 4], [5, 6, 7], a, b)", [(0, 3), (1, 3), (2, 3), (-1, 3), (0, 4), (0, 0), (9, 0), (-9, 0), (9, -5), (2147483647, 1), (2147483647, 2)]),
    # leaves before it gets there
    "leaves": ("""fun leaves(xs: [int], stop: int, n: int) -> int {
    var s = 0
    for i in 0..n {
        if i == stop { break }
        s = s * 3 + xs[i + 1]
    }
    return s
}""", "leaves([1, 2, 3, 4], a, b)", [(2, 9), (3, 9), (4, 9), (9, 9), (9, 3)]),
    "returns": ("""fun returns(xs: [int], stop: int, n: int) -> int {
    for i in 0..n { if xs[i] == stop { return i } }
    return -1
}""", "returns([1, 2, 3, 4], a, b)", [(3, 99), (4, 99), (5, 99), (5, 4)]),
    # behind a test
    "guarded": ("""fun guarded(xs: [int], a: int, n: int) -> int {
    var s = 0
    for i in 0..n {
        if i >= a { s = s * 3 + xs[i - a] }
        if i + 1 < xs.len() { s += xs[i + 1] }
    }
    return s
}""", "guarded([1, 2, 3, 4], a, b)", [(0, 4), (2, 4), (2, 6), (2, 7), (0, 5), (-1, 4)]),
    # the counter goes on before, between and after its uses
    "steps": ("""fun steps(xs: [int], a: int, n: int) -> int {
    var s = 0
    var i = a
    while i < n {
        s = s * 3 + xs[i]
        i += 1
        s = s * 5 + xs[i]
    }
    return s
}""", "steps([1, 2, 3, 4], a, b)", [(0, 3), (0, 4), (-1, 3), (3, 4), (4, 4), (5, 4)]),
    # counters that go by more than 1, up to an end or beyond it, or wrap
    "strides": ("""fun strides(xs: [int], by: int, n: int) -> int {
    var s = 0
    var j = 1
    while j < n {
        s = s * 3 + xs[j]
        j += by
    }
    return s
}""", "strides([1, 2, 3, 4, 5, 6, 7, 8, 9], a, b)", [(3, 9), (3, 10), (3, 11), (2, 9), (8, 9), (2147483647, 9), (2147483646, 9), (9, 1), (-2, 9), (-1, 1)]),
    "fours": ("""fun fours(xs: [int], a: int, n: int) -> int {
    var s = 0
    var i = a
    while i + 4 <= n {
        s = s * 3 + xs[i] * 1000 + xs[i + 1] * 100 + xs[i + 2] * 10 + xs[i + 3]
        i += 4
    }
    while i <= n {
        s = s * 5 + xs[i]
        i += 1
    }
    return s
}""", "fours([1, 2, 3, 4, 5, 6, 7, 8, 9], a, b)", [(0, 8), (0, 9), (1, 8), (0, 12), (0, 13), (-1, 8), (9, 8), (9, 9), (2147483647, 2147483647)]),
    "sometimes": ("""fun sometimes(xs: [int], ys: [int], n: int) -> int {
    var s = 0
    var at = 0
    for i in 0..n {
        s = s * 3 + ys[at]
        if xs[i] > 2 { at += 1 }
    }
    return s * 100 + at
}""", "sometimes([1, 5, 1, 5, 5, 5], [7, 8, 9, 10, 11, 12][0:a], b)", [(3, 5), (3, 6), (2, 4), (2, 5), (6, 5)]),
    # sums that wrap, back into the list among others
    "wraps": ("""fun wraps(xs: [int], f: int, n: int) -> int {
    var s = 0
    for i in 0..n { s = s * 3 + xs[f.wrapping_mul(2).wrapping_add(i)] }
    return s
}""", "wraps([1, 2, 3, 4], a, b)", [(1073741824, 1), (-2147483648, 4), (-2147483648, 5), (1073741825, 2), (-1, 4), (0, 4)]),
    "narrow": ("""fun narrow(xs: [int], f: uint8, n: uint8) -> int {
    var s = 0
    for i in 0u8..n { s = s * 3 + xs[i.wrapping_add(f)] }
    return s % 1000
}""", "narrow(up_to(if a > 200 { 300 } else { 4 }), a as uint8, b as uint8)", [(0, 4), (0, 5), (254, 4), (254, 2), (250, 7), (1, 4)]),
    # an index of 8 or 16 bits that wraps to a negative one, or to one that is
    # in the list, while the sum it wrapped from is in the list as well
    "wraps8": ("""fun wraps8(xs: [int], f: int8, n: int8) -> int {
    var s = 0
    for i in 0i8..n { s = (s * 3 + xs[f.wrapping_add(i)]) % 1000003 }
    return s
}""", "wraps8(up_to(300), a as int8, b as int8)", [(120, 8), (120, 9), (127, 1), (127, 2), (0, 127), (-128, 1)]),
    "counts8": ("""fun counts8(xs: [int], f: int8, n: int) -> int {
    var s = 0
    var at = f
    for i in 0..n {
        s = (s * 3 + xs[at]) % 1000003
        at = at.wrapping_add(1i8)
    }
    return s
}""", "counts8(up_to(300), a as int8, b)", [(100, 28), (100, 29), (0, 128), (0, 129), (-1, 3)]),
    "closed8": ("""fun closed8(xs: [int], a: int8, n: int8) -> int {
    var s = 0
    var i = a
    while i <= n {
        s = (s * 3 + xs[i]) % 1000003
        i = i.wrapping_add(1i8)
    }
    return s
}""", "closed8(up_to(300), a as int8, b as int8)", [(100, 126), (100, 127), (127, 127), (0, 5)]),
    "wraps16": ("""fun wraps16(xs: [int], f: uint16, n: uint16) -> int {
    var s = 0
    for i in 0u16..n { s = (s * 3 + xs[i.wrapping_add(f)]) % 1000003 }
    return s
}""", "wraps16(up_to(if a == 65535 { 9 } else { 65600 }), a as uint16, b as uint16)", [(65530, 6), (65530, 9), (0, 300), (65535, 2)]),
    "wide": ("""fun wide(xs: [int], f: int64, n: int64) -> int {
    var s = 0
    for i in f - 1i64..n { s = s * 3 + xs[i + 1i64] }
    return s
}""", "wide([1, 2, 3, 4], a as int64 * 4611686018427387904i64, b as int64)", [(0, 3), (0, 4), (2, 3), (-2, 3)]),
    "unsigned": ("""fun unsigned(xs: [int], f: uint32, n: uint32) -> int {
    var s = 0
    for i in 0u32..n { s = s * 3 + xs[i.wrapping_sub(f)] }
    return s
}""", "unsigned([1, 2, 3, 4], a as uint32, b as uint32)", [(0, 4), (0, 5), (1, 3), (-1, 3), (-1, 4)]),
    # a sum that overflows (in a checked build), where it does
    "overflows": ("""fun overflows(xs: [int], f: int, n: int) -> int {
    var s = 0
    for i in 0..n {
        let far = f + i * 4
        s = (s * 3 + xs[i] + (far & 7)) & 1023
    }
    return s
}""", "overflows([1, 2, 3, 4], a, b)", [(0, 4), (2147483639, 3), (2147483639, 4), (2147483639, 5), (-2147483648, 4)]),
    # members the loop changes
    "members": ("""struct M { data: [int], at: int, n: int }
impl M {
    fun members(var self, a: int, n: int) -> int {
        var s = 0
        for i in 0..n {
            s = s * 3 + self.data[self.at + a]
            self.at += 1
            self.data[i] = s & 15
        }
        return s
    }
    fun others(var self, a: int) -> int {
        for i in 0..self.n {
            self.at += self.data[a + i]
            if self.at > 6 { self.n = 0 }
        }
        return self.at + self.n
    }
}
fun members(a: int, b: int) -> int {
    var m = M { data: [1, 2, 3, 4], at: 0, n: b }
    let before = m.data
    let s = m.members(a, b)
    return s * 1000 + before[0] * 10 + m.others(a)
}""", "members(a, b)", [(0, 4), (0, 3), (1, 3), (1, 4), (-1, 2)]),
    # lists that get longer, shorter or are others
    "shrinks": ("""fun shrinks(given: [int], a: int) -> int {
    var xs = given
    let n = xs.len()
    let last = xs.pop()
    var s = last
    for i in 0..n {
        if i == a { break }
        s = s * 3 + xs[i]
    }
    return s
}""", "shrinks([1, 2, 3, 4], a)", [(0, 0), (3, 0), (4, 0)]),
    # a list behind `self` that something else holds, from some turn on
    "kept": ("""struct K { data: [int], old: [int] }
impl K {
    fun kept(var self, a: int, n: int) -> int {
        var s = 0
        for i in 0..n {
            if i == a { self.old = self.data }
            self.data[i] = s + i
            s = s * 3 + self.old[0] + self.data[i]
        }
        return s
    }
}
fun kept(a: int, n: int) -> int {
    var k = K { data: [1, 2, 3, 4], old: [9] }
    let first = k.data
    let s = k.kept(a, n)
    var h = s
    for x in [first, k.data, k.old] { for v in x { h = (h * 31 + v) % 1000003 } }
    return h
}""", "kept(a, b)", [(0, 4), (1, 3), (2, 4), (9, 4), (1, 5)]),
    "replaced": ("""fun replaced(xs: [int], ys: [int], a: int, n: int) -> int {
    var out = xs
    var s = 0
    for i in 0..n {
        s = s * 3 + out[i]
        if i == a { out = ys }
        out[0] = i
    }
    return s + xs[0] * 1000 + ys[0] * 10000
}""", "replaced([1, 2, 3, 4], [5, 6, 7], a, b)", [(9, 4), (1, 3), (1, 4), (0, 4), (9, 5)]),
    "renamed": ("""fun renamed(ys: [int], n: int) -> int {
    var xs = up_to(4)
    if n > 9 { xs = ys }
    let first = xs
    var s = 0
    for i in 0..n {
        s = s * 3 + first[i]
        xs = ys
    }
    return s + xs.len() * 100000
}""", "renamed([5, 6][0:a], b)", [(2, 4), (1, 3), (2, 5), (0, 0)]),
    # a list that is `self`
    "itself": ("""impl [int] {
    fun mark(var self, a: int, n: int) -> int {
        let before = self
        for i in 0..n { self[a + i] += before[i] }
        return before[0] + self[0]
    }
}
fun itself(a: int, n: int) -> int {
    var xs = [1, 2, 3, 4]
    let keep = xs
    var s = xs.mark(a, n) * 100 + keep[0]
    for v in xs { s = (s * 31 + v) % 1000003 }
    return s
}""", "itself(a, b)", [(0, 4), (1, 3), (1, 4), (-1, 2)]),
    "longer": ("""fun longer(given: [int], n: int) -> int {
    var out = given
    var i = 0
    var s = 0
    while i < out.len() {
        if out.len() < n { out.push(out[i] + 1) }
        s = s * 3 + out[i]
        i += 1
    }
    return s
}""", "longer([1, 2], a)", [(0, 0), (6, 0)]),
    # rows that are one list, or become one
    "one_row": ("""fun one_row(a: int, b: int) -> int {
    let row = [1, 2, 3, 4]
    var g = [row, row, [5, 6]]
    var s = 0
    var x = 0
    while x < g[b].len() {
        g[b][x] = 9 - x
        s = s * 3 + g[b][x] + g[a][x]
        x += 1
    }
    for r in g { for v in r { s = (s * 7 + v) % 100003 } }
    return s + row[0]
}""", "one_row(a, b)", [(0, 1), (1, 1), (1, 0), (2, 2), (2, 0), (3, 0), (0, 3), (-1, 1)]),
    "rows_change": ("""fun rows_change(a: int, n: int) -> int {
    var g = [[1, 2, 3, 4], [5, 6]]
    var s = 0
    for i in 0..n {
        s = s * 3 + g[1][i]
        if i == a { g[1] = g[0] }
        g[0][i] = s & 7
    }
    return s
}""", "rows_change(a, b)", [(0, 4), (1, 4), (1, 5), (2, 3), (0, 2)]),
    "row_kept": ("""fun row_kept(a: int, n: int) -> int {
    var g = [[1, 2, 3, 4], [5, 6, 7, 8]]
    var s = 0
    for i in 0..n {
        let old = g[a]
        g[a][i] = s & 7
        s = s * 3 + old[i] * 2 + g[a][i]
    }
    return s
}""", "row_kept(a, b)", [(0, 4), (1, 3), (1, 5), (2, 1), (2, 0)]),
    # one counter beside another, which goes by more
    "beside": ("""fun beside(xs: [int], a: int, n: int) -> int {
    var s = 0
    var at = a
    var i = 0
    while i < n {
        s = s * 3 + xs[at]
        at += 1
        i += 2
    }
    for j in a..n {
        s = s * 3 + xs[at - 2]
        at += 2
    }
    return s * 100 + at
}""", "beside([1, 2, 3, 4, 5, 6, 7, 8], a, b)", [(0, 4), (1, 4), (0, 6), (5, 6), (6, 7), (7, 6), (2, 0), (1, 0)]),
    # a loop in a loop, whose ends the outer one changes
    "nested": ("""fun nested(xs: [int], w: int, n: int) -> int {
    var out = xs
    for y in 0..n {
        for x in 0..w - y { out[y * w + x] = out[y * w + x] * 3 + xs[x * w + y] }
        out[y] += 1
    }
    var s = 0
    for v in out { s = (s * 31 + v) % 1000003 }
    return s
}""", "nested([1, 2, 3, 4, 5, 6, 7, 8, 9], a, b)", [(3, 3), (3, 4), (2, 3), (4, 2), (3, 0)]),
    "strings": ("""fun strings(s: str, a: int, n: int) -> int {
    var h = 0
    for i in 0..n { h = (h * 31 + (s[a + i] as int)) % 1000003 }
    return h
}""", 'strings("héllo", a, b)', [(0, 6), (0, 7), (1, 5), (1, 6), (-1, 2)]),
    # tests of two parts, the second reading an element the first allows
    "scans": ("""fun scans(xs: [int], a: int, n: int) -> int {
    var i = a
    while i < n && xs[i] != 0 { i += 1 }
    var s = i
    while i < n && xs[i] != 7 {
        s = s * 3 + xs[i]
        i += 2
    }
    return s * 100 + i
}""", "scans([1, 2, 3, 0, 5, 6], a, b)", [(0, 6), (0, 3), (0, 9), (4, 6), (4, 7), (-1, 6), (6, 6), (7, 6), (7, 9), (-3, -3), (2147483647, 2147483647), (2147483645, 2147483647)]),
    # the other way round: the end is read before it is known to be one
    "reads_first": ("""fun reads_first(xs: [int], a: int, n: int) -> int {
    var i = a
    while xs[i] != 0 && i < n { i += 1 }
    return i
}""", "reads_first([1, 2, 3, 4], a, b)", [(0, 3), (0, 4), (0, 5), (4, 0), (-1, 0)]),
    "blanks": ("""fun blanks(s: str, a: int) -> int {
    var i = a
    while i < s.len() && (s[i] == ' ' || s[i] == '\\t') { i += 1 }
    var j = i
    while j < s.len() && !(s[j] == ' ') && s[j + 1] != 'z' { j += 1 }
    return i * 100 + j
}""", 'blanks(if b > 0 { "  \\t ab z" } else { "\\t  \\tab" }, a)', [(0, 0), (0, 1), (3, 0), (6, 1), (-1, 0), (5, 1), (4, 1), (9, 1)]),
    # reads in the body too, before the step and after it
    "scan_body": ("""fun scan_body(xs: [int], a: int, n: int) -> int {
    var s = 0
    var i = a
    while i < n && xs[i] != 0 {
        s = s * 3 + xs[i] + xs[i + 1]
        i += 1
        s = s * 5 + xs[i]
    }
    return s
}""", "scan_body([1, 2, 3, 4], a, b)", [(0, 3), (0, 4), (1, 9), (3, 4), (4, 4), (-1, 2)]),
    # one end, then another, and the end that moves
    "two_ends": ("""fun two_ends(xs: [int], ys: [int], n: int) -> int {
    var s = 0
    var i = 0
    while i < n && i < ys.len() {
        s = s * 3 + xs[i] * ys[i]
        i += 1
    }
    var m = n
    i = 0
    while i < m && xs[i] != 9 {
        if xs[i] == 2 { m += 1 }
        i += 1
    }
    return s * 100 + i
}""", "two_ends([1, 2, 3, 4], [1, 1, 1, 1, 1, 1][0:a], b)", [(4, 4), (4, 9), (3, 9), (6, 5), (6, 3), (0, 3), (2, 0)]),
    # counters that go down
    "downs": ("""fun downs(xs: [int], a: int, n: int) -> int {
    var s = 0
    var i = n
    while i > a {
        i -= 1
        s = (s * 3 + xs[i]) % 1000003
    }
    i = n - 1
    while i >= a {
        s = (s * 3 + xs[i]) % 1000003
        i -= 1
    }
    return s * 100 + i
}""", "downs([1, 2, 3, 4], a, b)", [(0, 4), (0, 5), (-1, 4), (1, 3), (4, 4), (5, 4), (0, 0), (9, 0), (-2147483648, 2), (-2147483648, -2147483648)]),
    "downs_by": ("""fun downs_by(xs: [int], by: int, n: int) -> int {
    var s = 0
    var i = n
    while i > 0 {
        s = (s * 3 + xs[i]) % 1000003
        i -= by
    }
    i = n
    while i - 2 >= 0 {
        s = (s * 5 + xs[i] * 10 + xs[i - 1]) % 1000003
        i -= 2
    }
    var at = 0
    i = n
    while i > 0 {
        i -= 1
        s = (s * 7 + xs[at] + xs[n - i]) % 1000003
        at += 2
    }
    return s * 100 + i
}""", "downs_by([1, 2, 3, 4, 5, 6, 7, 8, 9], a, b)", [(1, 4), (3, 4), (3, 5), (2, 8), (2, 9), (9, 3), (-1, 3), (2147483647, 2), (1, 0), (0, -5)]),
    # past the smallest number of its type and round again
    "down8": ("""fun down8(xs: [int], a: int8, n: int8) -> int {
    var s = 0
    var turns = 0
    var i = a
    while i >= n {
        s = (s * 3 + xs[(i as int) + 128]) % 1000003
        i = i.wrapping_sub(1i8)
        turns += 1
        if turns > 400 { return s }
    }
    return s * 100 + turns
}""", "down8(up_to(if a > 100 { 256 } else { 200 }), a as int8, b as int8)", [(5, -127), (5, -128), (-128, -128), (101, 0), (101, -128), (71, -127), (72, 0)]),
    "down_unsigned": ("""fun down_unsigned(xs: [int], a: uint64, n: uint64) -> int {
    var s = 0
    var i = a
    while i >= n {
        s = (s * 3 + xs[i]) % 1000003
        i = i.wrapping_sub(1u64)
    }
    var j = a as uint8
    while j.wrapping_sub(4u8) > 3u8 {
        s = (s * 3 + xs[j]) % 1000003
        j = j.wrapping_sub(3u8)
    }
    return s
}""", "down_unsigned(up_to(250), a as uint64, b as uint64)", [(3, 1), (3, 0), (0, 1), (250, 249), (40, 2), (-1, 3), (10, 1), (12, 1)]),
    "down_kept": ("""fun down_kept(a: int, n: int) -> int {
    var xs = [1, 2, 3, 4]
    let old = xs
    var i = n
    while i > 0 {
        i -= 1
        xs[i] = xs[i - a] + old[i]
    }
    var s = old[0]
    for v in xs { s = s * 31 + v }
    return s
}""", "down_kept(a, b)", [(0, 4), (0, 5), (1, 4), (-1, 3), (-1, 4), (1, 0)]),
    # behind tests that say where the counter is
    "sides": ("""fun sides(xs: [int], a: int, n: int) -> int {
    var s = 0
    for i in 0..n {
        if i > 0 { s = s * 3 + xs[i - 1] }
        if i != 0 { s += xs[i - 1] }
        if i == 0 { s += 1 } else { s = (s * 5 + xs[i - 1]) % 1000003 }
        if i >= a { s = (s * 3 + xs[i - a]) % 1000003 }
        if a > i { s += 2 } else { s = (s * 7 + xs[i - a]) % 1000003 }
        if i + 2 < xs.len() { s = (s + xs[i + 2]) % 1000003 }
        if i < 2 { s += xs[i + 2] }
    }
    return s
}""", "sides([1, 2, 3, 4], a, b)", [(0, 4), (2, 4), (3, 5), (1, 5), (1, 6), (-1, 3), (-1, 4), (9, 5), (2147483647, 5), (0, 0)]),
    "down_ahead": ("""fun down_ahead(xs: [int], a: int8, n: int8) -> int {
    var s = 0
    var i = a
    while i.wrapping_sub(3i8) >= n {
        s = (s * 3 + xs[(i as int) + 128]) % 1000003
        i = i.wrapping_sub(1i8)
    }
    return s
}""", "down_ahead(up_to(200), a as int8, b as int8)", [(5, -100), (5, -128), (5, -125), (71, 0), (72, 0)]),
    # beside a counter that goes down, one that does too and one that goes up
    "beside_down": ("""fun beside_down(xs: [int], a: int, n: int) -> int {
    var s = 0
    var at = a
    var i = n
    while i > 0 {
        s = (s * 3 + xs[at]) % 1000003
        at -= 1
        i -= 1
    }
    var up = a
    i = n
    while i > 0 {
        i -= 1
        s = (s * 5 + xs[up + 1]) % 1000003
        up += 1
    }
    return s * 100 + at
}""", "beside_down([1, 2, 3, 4, 5, 6, 7, 8], a, b)", [(3, 4), (2, 4), (4, 3), (4, 4), (0, 1), (-1, 0)]),
    # a first turn that no test allowed, behind a test of something else
    "at_least_once": ("""fun at_least_once(xs: [int], a: int, n: int) -> int {
    var s = 0
    if s < n {
        var i = a
        while true {
            s = s * 3 + xs[i]
            i += 1
            if i >= n { break }
        }
        i = a
        while true {
            s = (s * 3 + xs[i]) % 1000003
            i -= 1
            if i <= 1 { break }
        }
    }
    return s
}""", "at_least_once([1, 2, 3, 4], a, b)", [(0, 4), (0, 5), (3, 2), (4, 2), (9, 4), (-3, 1), (0, 0), (0, 1)]),
    # turns that go round without the test
    "skips_test": ("""fun skips_test(xs: [int], a: int, n: int) -> int {
    var s = 0
    var i = 0
    while true {
        s = s * 3 + xs[i]
        i += 1
        if i == a { continue }
        if i >= n { break }
        s += 1
    }
    return s
}""", "skips_test([1, 2, 3, 4], a, b)", [(9, 4), (4, 4), (3, 3), (5, 5), (0, 0)]),
    # a test whose sum wrapped, and is so where the numbers say it isn't
    "wrapped_test": ("""fun wrapped_test(xs: [int], f: int, g: int64) -> int {
    var s = 0
    for i in -3..3 { if i.wrapping_add(f) > 0 { s = s * 3 + xs[i] } }
    for i in 0..5 { if i.wrapping_add(f) < 3 { s = s * 3 + xs[3 - i] } }
    for i in 0i64..5i64 { if i.wrapping_add(g) < 3i64 { s = s * 3 + xs[3i64 - i] } }
    return s
}""", "wrapped_test([1, 2, 3, 4], a, if b > 0 { 9223372036854775805i64 } else { 0i64 })", [(0, 0), (-2147483648, 0), (2147483645, 0), (-9, 0), (9, 0), (2147483647, 0), (-1, 1), (0, 1)]),
    # an element one further than the test says
    "one_off": ("""fun one_off(xs: [int], a: int, n: int) -> int {
    var s = 0
    if n > 9 { for i in 0..4 { if i >= a { s = s * 3 + xs[i - a - 1] } } }
    if n > 8 { for i in 0..4 { if i <= a { s = s * 3 + xs[a - i - 1] } } }
    if n > 7 { for i in 0..4 { if i != 2 { s = s * 3 + xs[i - 3] } } }
    if n > 6 { for i in 0..4 { if 3 - i > a { s = s * 3 + xs[i - 1] } } }
    if n > 5 { for i in 0..xs.len() { if i + 2 <= xs.len() { s = s * 3 + xs[i + 2] } } }
    if n > 4 { for i in 0..4 { if i == a { s = s * 3 + xs[i - 1] } } }
    return s
}""", "one_off([1, 2, 3, 4], a, b)", [(5, 10), (1, 10), (9, 9), (1, 9), (9, 8), (9, 7), (0, 7), (9, 6), (9, 5), (0, 5), (3, 5)]),
    # a stride that is a variable: none, back, so long that the sum wraps
    "by_stride": ("""fun by_stride(xs: [int], by: int, n: int) -> int {
    var s = 0
    for p in 0..n { s = (s * 3 + xs[1 + p * by]) % 1000003 }
    return s
}""", "by_stride(up_to(20), a, b)", [(1, 19), (1, 20), (3, 7), (3, 6), (0, 5), (0, 0), (-1, 1), (-1, 2), (-1, 3), (19, 1), (19, 2), (1073741824, 2), (2147483647, 1), (2147483647, 2), (65536, 3)]),
    "strides_wrap": ("""fun strides_wrap(xs: [int], a: int, n: int) -> int {
    var s = 0
    for p in 0..n { s = (s * 3 + xs[p.wrapping_mul(a)]) % 1000003 }
    for p in 0..n { s = (s * 3 + xs[(p.wrapping_mul(a)).wrapping_add(p * 2)]) % 1000003 }
    for p in 0u32..(n as uint32) { s = (s * 3 + xs[p.wrapping_mul(a as uint32)]) % 1000003 }
    return s
}""", "strides_wrap(up_to(20), a, b)", [(-2147483648, 3), (1073741824, 5), (1073741824, 4), (2147483647, 3), (-1, 1), (-1, 3), (6, 3), (6, 4)]),
    "two_strides": ("""fun two_strides(given: [int], xs: [int], a: int, n: int) -> int {
    var out = given
    let b = a + 1
    var i = 1
    while i < n {
        out[i * a + 2] += xs[i * b] + xs[i * a * 2 + 1] + xs[i * a + i * b]
        i += 2
    }
    i = n
    while i > 0 {
        i -= 1
        out[i * b + 1] += out[i * b] * 3 + xs[a + i * b - i]
    }
    var s = 0
    for v in out { s = (s * 31 + v) % 1000003 }
    return s
}""", "two_strides(up_to(20), up_to(30), a, b)", [(1, 4), (2, 5), (2, 6), (3, 5), (3, 6), (4, 4), (-1, 3), (0, 9), (0, 20), (5, 4), (0, 0)]),
    # strides behind tests, and one that the loop changes
    "strides_guarded": ("""fun strides_guarded(xs: [int], a: int, n: int) -> int {
    var s = 0
    for i in 0..n { if i > 0 { s = (s * 3 + xs[(i - 1) * a]) % 1000003 } }
    for i in 0..n { if i * a < xs.len() { s = (s * 3 + xs[i * a]) % 1000003 } }
    for i in 0..n { if i >= a { s = (s * 5 + xs[i * a - a * a]) % 1000003 } }
    var by = a
    for i in 0..n {
        s = (s * 3 + xs[i * by]) % 1000003
        if s % 7 == 3 { by = 1 }
    }
    var i = 1
    while i < i * a {
        s = (s * 3 + xs[i]) % 1000003
        i += 3
    }
    return s
}""", "strides_guarded(up_to(20), a, b)", [(1, 9), (3, 7), (3, 8), (3, 9), (2, 13), (-1, 1), (-1, 2), (0, 9), (65536, 2)]),
    # five times this product is 2^64 + 4: the last turn's index, on 64 bits
    "strides_far": ("""fun strides_far(xs: [int], a: int, b: int, n: int) -> int {
    var s = 0
    for p in 0..n { s = (s * 3 + xs[p.wrapping_mul(a.wrapping_mul(b))]) % 1000003 }
    return s
}""", "strides_far(up_to(20), a, if b == 6 { 1718039348 } else { 2 }, b)", [(2147418113, 6), (2147418113, 1), (2, 5), (2, 6), (1, 9)]),
    "strides_wide": ("""fun strides_wide(xs: [int], a: int64, n: int64) -> int {
    var s = 0
    for i in 0i64..n { s = (s * 3 + xs[i.wrapping_mul(a)]) % 1000003 }
    for i in 0..(n as int) { s = (s * 3 + xs[(i as int64).wrapping_mul(a)]) % 1000003 }
    return s
}""", "strides_wide(up_to(20), if a == 9 { -9223372036854775807i64 - 1i64 } else if a == 8 { 4611686018427387904i64 } else { a as int64 }, if b == 47 { 140737488355329i64 } else { b as int64 })",
        [(131072, 47), (2, 9), (2, 11), (9, 1), (9, 2), (9, 3), (8, 5), (8, 3), (-1, 2), (4, 5)]),
    "sides_unsigned": ("""fun sides_unsigned(xs: [int], a: uint64, n: uint64, b: uint64) -> int {
    var s = 0
    for i in 0u64..n.wrapping_sub(b) { if i < a { s = s * 3 + xs[5u64.wrapping_sub(i)] } }
    for i in 0u64..n { if i > a { s = s * 3 + xs[i - a] } }
    return s
}""", "sides_unsigned([1, 2, 3, 4, 5, 6], a as uint64, b as uint64, 1u64)", [(3, 4), (7, 6), (7, 7), (7, 8), (-1, 8), (-1, 6), (0, 6), (1, 7)]),
    # one that says nothing, or what isn't so: past the step, of a sum that
    # wrapped, of a number that changes
    "no_sides": ("""fun no_sides(xs: [int], f: int, n: int) -> int {
    var s = 0
    var i = 0
    while i < n {
        if i > 0 { s += 1 }
        s = s * 3 + xs[i]
        if i + 1 < n {
            i += 1
            s += xs[i]
        } else { i += 1 }
    }
    for i in 0..n {
        if f.wrapping_add(i) > 0 { s = (s * 3 + xs[f.wrapping_add(i).wrapping_sub(1)]) % 1000003 }
        if i.wrapping_add(f) < 3 { s = (s * 5 + xs[(i.wrapping_add(f)) & 3]) % 1000003 }
    }
    var at = 0
    for i in 0..n {
        if i >= at { s = (s * 3 + xs[i - at]) % 1000003 }
        at += s & 1
    }
    return s
}""", "no_sides([1, 2, 3, 4], a, b)", [(0, 4), (1, 4), (2, 4), (2147483645, 4), (2147483647, 3), (-2147483648, 2), (-1, 4), (0, 5)]),
    # a variable whose scope closed before the loop, whose cell the loop's own
    # may have, among more than there are registers for
    "closed": ("""struct Two { x: int, y: int }
fun more(n: int) -> int { return n + 1 }
fun closed(p: Two, xs: [int], n: int) -> int {
    var m = 0
    var s = more(p.y)
    var v0 = n + 0
    var v1 = n + 1
    var v2 = n + 2
    var v3 = n + 3
    var v4 = n + 4
    var v5 = n + 5
    var v6 = n + 6
    var v7 = n + 7
    var v8 = n + 8
    var v9 = n + 9
    var v10 = n + 10
    var v11 = n + 11
    var v12 = n + 12
    var v13 = n + 13
    var v14 = n + 14
    var v15 = n + 15
    match p {
        Two { x, y } => {
            var twice = x
            if y > 1 { twice = x * 2 }
            m = twice
        }
    }
    match p {
        Two { x, y } => {
            let first = s * 7
            let second = s * 9
            for i in 0..m {
                s = s * 3 + xs[i + 1]
                v0 += s & 1
                v1 += s & 2
                v2 += s & 3
                v3 += s & 4
                v4 += s & 5
                v5 += s & 6
                v6 += s & 7
                v7 += s & 8
                v8 += s & 9
                v9 += s & 10
                v10 += s & 11
                v11 += s & 12
                v12 += s & 13
                v13 += s & 14
                v14 += s & 15
                v15 += s & 16
            }
            s += first + second * x + y
        }
    }
    return s + v0 + v1 + v2 + v3 + v4 + v5 + v6 + v7 + v8 + v9 + v10 + v11 + v12 + v13 + v14 + v15
}""", "closed(Two { x: b, y: 2 }, up_to(a), 5)", [(5, 2), (5, 3), (9, 0)]),
    # a payload read only where the tag says there is one
    "tagged": ("""enum T { Nums([int]), Num(int) }
struct S { t: T, k: int }
fun tagged(v: S, a: int, n: int) -> int {
    var s = 0
    for i in 0..n {
        match v.t {
            Nums(xs) => { s = s * 3 + xs[a + i] }
            Num(k) => { s += k }
        }
    }
    return s
}""", "tagged(S { t: if a > 5 { T.Num(b) } else { T.Nums([1, 2, 3]) }, k: 1 }, a, b)", [(0, 3), (0, 4), (1, 2), (6, 5)]),
}


def case_program(cases: dict[str, tuple[str, str, list[tuple[int, int]]]] = CASES) -> str:
    lines = ["import std.num as num", "import std.process as process", "", "fun up_to(n: int) -> [int] {", "    var out: [int] = []",
             "    for i in 0..n { out.push(i) }", "    return out", "}", ""]
    for body, _, _ in cases.values():
        lines += [body, ""]
    lines += ["fun main() {", "    let args = process.args()", "    let a = num.parse_int(args[2]).unwrap_or(0i64) as int",
              "    let b = num.parse_int(args[3]).unwrap_or(0i64) as int", '    print("before")']
    lines += [f'    if args[1] == "{name}" {{ print({call}) }}' for name, (_, call, _) in cases.items()]
    return "\n".join([*lines, "}", ""])


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class Same(unittest.TestCase):
    """Programs that print and trap the same interpreted and built."""
    maxDiff = None

    def compare(self, source: str, argvs: list[list[str]]) -> dict[tuple[str, ...], tuple[str, str]]:
        """What the interpreter printed for each of `argvs`, and its error's
        first two lines (the message and the position)."""
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, source)
            native_build(Program(path), os.path.join(tmp, "plain"))
            native_build(Program(path), os.path.join(tmp, "checked"), checked=True)

            def shown(out: str, err: str, code: int) -> tuple[str, str, int]:
                return out, "\n".join(err.splitlines()[:2]), code

            def run(binary: str, args: list[str]) -> tuple[str, str, int]:
                argv, exe = run_argv(binary, args=args)
                p = subprocess.run(argv, executable=exe, capture_output=True, text=True, timeout=120)
                return shown(p.stdout, p.stderr, p.returncode)

            def runs(args: list[str]) -> list[tuple[str, str, int]]:
                return [shown(*selfhost_run(path, args)), run(os.path.join(tmp, "plain"), args), run(os.path.join(tmp, "checked"), args)]

            with concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as pool:
                got = {}
                for args, (interp, plain, checked) in zip(argvs, pool.map(runs, argvs)):
                    with self.subTest(args=args):
                        self.assertEqual(checked, interp)
                        if "integer overflow" not in interp[1]:
                            self.assertEqual(plain, interp)
                        elif READS_X86:
                            # a plain build wraps, as one with `-g` does, whose
                            # loops keep their checks
                            debug = os.path.join(tmp, "debug")
                            if not os.path.exists(debug):
                                native_build(Program(path), debug, debug=True)
                            self.assertEqual(plain, run(debug, args))
                    got[tuple(args)] = interp[:2]
                return got


class Traps(Same):
    def test_hand_written_loops(self) -> None:
        argvs = [[name, str(a), str(b)] for name, (_, _, numbers) in CASES.items() for a, b in numbers]
        got = self.compare(case_program(), argvs)
        # every case has runs that end and runs that don't
        for name in CASES:
            errors = [e for (n, _, _), (_, e) in got.items() if n == name]
            self.assertTrue(any(errors) or name == "longer", name)
            self.assertFalse(all(errors), name)
        self.assertIn("list index 4 out of bounds (len 4)", got["first_bad", "2", "3"][1])
        self.assertIn("integer overflow", got["overflows", "2147483639", "4"][1])

    def test_a_list_longer_than_an_int32_counts(self) -> None:
        """The index 2147483640 + i wraps to a negative one while the sum is
        still in the list, so the loop must run checked. Its elements take no
        memory, and the interpreter would take minutes to make it: what it
        prints is written down."""
        source = """import std.process as process

fun far(xs: [()], r: int, n: int) -> int {
    var s = 0
    for i in 0..n {
        xs[SUM]
        s += 1
    }
    return s
}

fun main() {
    var xs: [()] = []
    for i in 0..2147483647 { xs.push(()) }
    for i in 0..50 { xs.push(()) }
    print(far(xs, 2147483640, 8))
    print(far(xs, 2147483640, 20))
}
"""
        for checked, total, error in ((False, "r.wrapping_add(i)", "list index -2147483648 out of bounds (len 2147483697)"),
                                      (True, "r + i", "integer overflow")):
            with self.subTest(checked=checked), tempfile.TemporaryDirectory() as tmp:
                binary = os.path.join(tmp, "long")
                native_build(Program(write_program(tmp, source.replace("SUM", total))), binary, checked=checked)
                argv, exe = run_argv(binary)
                p = subprocess.run(argv, executable=exe, capture_output=True, text=True, timeout=600)
                self.assertEqual((p.stdout, p.stderr.splitlines()[:1], p.returncode), ("8\n", ["runtime error: " + error], 1))

    def test_async_functions(self) -> None:
        source = """import std.process as process
import std.task as task

async fun total(xs: [int], a: int, n: int) -> int {
    var out = xs
    var s = 0
    for i in 0..n {
        s = s * 3 + xs[a + i]
        out[i] = s & 7
        if i == 1 { await task.yield() }
    }
    for i in 0..n { s = s * 5 + out[i + a] }
    return s
}

async fun main() {
    let bad = process.args()[1] == "bad"
    async let one = total([1, 2, 3, 4], 0, 4)
    async let two = total([5, 6, 7, 8], 1, 3)
    print(await one + await two)
    print(await total([1, 2, 3], 1, if bad { 3 } else { 2 }))
}
"""
        got = self.compare(source, [["good"], ["bad"]])
        self.assertEqual(got["good",][1], "")
        self.assertIn("list index 3 out of bounds (len 3)", got["bad",][1])


class Generated(Same):
    def test_generated_programs(self) -> None:
        # (emulators start a program slowly)
        for seed in range(24 if BUILD_TARGET == "x86_64-linux" else 6):
            with self.subTest(seed=seed):
                programs = LoopPrograms(seed)
                source = programs.program()
                self.compare(source, [[str(k)] for k in range(programs.cases)])


@unittest.skipUnless(READS_X86, X86_REASON)
class Instructions(unittest.TestCase):
    def test_a_step_of_the_kernels(self) -> None:
        """Instructions of the unchecked innermost loops, those of gcc -O2
        without vectors being 6, 8 and 27."""
        asm = subprocess.run([selfhost_tool("gen_main"), KERNELS, STDLIB_ROOT], capture_output=True, text=True, check=True).stdout
        for name, most in (("dot64", 6), ("dot32", 6), ("Frame64.product", 8), ("Frame32.product", 8), ("Frame64.smooth", 23), ("Frame32.smooth", 23)):
            with self.subTest(name):
                body = re.search(rf"^myla_{name}:\n(.*?)\n\tret\n", asm, re.S | re.M).group(1)
                lines = body.splitlines()
                label = {line[:-1]: k for k, line in enumerate(lines) if line.endswith(":")}
                backs = [(label[m.group(1)], k) for k, line in enumerate(lines)
                         if (m := re.match(r"\tj\w+ (\.L\S+)$", line)) and label.get(m.group(1), k) < k]
                loops = [lines[a:b + 1] for a, b in backs if sum(a <= c and d <= b for c, d in backs) == 1]
                fast = min((lp for lp in loops if any("\tmuls" in line for line in lp)), key=len)
                n = sum(line.startswith("\t") for line in fast)
                self.assertLessEqual(n, most, "\n".join(fast))


if __name__ == "__main__":
    unittest.main()
