"""Burn tests of parts moved at their last use (MYLA-2070, partmoves.my): a
field, a tuple's element, an enum's payload or a whole value read for the last
time is handed over, not copied, so the write that follows copies nothing.

- `Values`: hand-written programs that move parts out of locals, places behind
  a `var self`, matches, loops, early returns and async functions, and ones
  that must not (something still reads the part): the same text interpreted,
  built and built with `-g`; and programs made from seeds (`_part_programs`).
- `References`: how many references each function takes (`retain` in its IR):
  none where the part moves, one where it must stay.
- `Copies`: page faults of a program that passes on pictures of 20 MiB, each
  copy of which is fresh memory from the kernel. Counts, so a loaded machine
  doesn't matter.
"""
from __future__ import annotations

import os
import re
import subprocess
import tempfile
import unittest

from ._native import BUILD_TARGET, CAN_BUILD_NATIVE, SKIP_REASON, Program, native_build, run_argv, selfhost_run, write_program
from ._part_programs import Programs
from ._tools import STDLIB_ROOT, selfhost_tool

TYPES = """
struct Pic { w: int, data: [int] }
struct Layer { parent: Pic, name: str, n: int }
struct Canvas { image: Pic, layers: [Layer], n: int }
enum Backend {
    X11(Canvas)
    Two(Pic, str)
    Other(int)
}
struct Win { backend: Backend, other: Backend, n: int }
enum Tree { Leaf(Pic), Node(Tree, Tree) }

fun pic(k: int) -> Pic { return Pic { w: k, data: [k, k + 1] } }
fun layer(k: int) -> Layer { return Layer { parent: pic(k), name: f"l{k}", n: k } }
fun canvas(k: int) -> Canvas { return Canvas { image: pic(k), layers: [layer(k + 1), layer(k + 2)], n: k } }
fun sum(p: Pic) -> int { return p.w * 100 + p.data[0] * 10 + p.data[1] }
"""

# Functions that move a part, and `main`, which prints what each leaves behind.
MOVES = TYPES + """
impl Canvas {
    fun end_layer(var self) -> int {
        if self.layers.len() == 0 { return -1 }
        let l = self.layers.pop()
        let src = self.image
        self.image = l.parent
        if l.n == 3 { return src.w }
        self.image.data[0] += src.data[1]
        return l.n
    }

    fun swap_top(var self) {
        let l = self.layers.pop()
        let mine = self.image
        self.image = l.parent
        self.layers.push(Layer { parent: mine, name: l.name, n: l.n })
    }
}

impl Win {
    fun present(var self) {
        match self.backend {
            X11(xw) => {
                var st = xw
                st.image.data[1] = 3
                self.backend = Backend.X11(st)
            }
            Two(p, s) => {
                var q = p
                q.data[0] += s.len()
                self.backend = Backend.Two(q, s)
            }
            Other(n) => { self.n = n }
        }
    }
}

fun of_tuple(k: int) -> [int] {
    let t = (pic(k), f"t{k}", [k])
    var d = t.0.data
    d.push(k)
    return d
}

// two buffers that change places, each written in place
fun buffers(n: int) -> int {
    var a = [0, 1, 2]
    var b = [3, 4, 5]
    for i in 0..n {
        let t = a
        a = b
        b = t
        b[i % 3] += a[0]
    }
    return a[0] + b[0] + b[2]
}

fun in_branches(k: int, c: bool) -> Pic {
    let l = layer(k)
    if c {
        var p = l.parent
        p.data[0] = 7
        return p
    }
    return l.parent
}

fun main() {
    var c = canvas(1)
    print(c.end_layer())
    print(sum(c.image))
    c.swap_top()
    print(sum(c.image))
    print(sum(c.layers[0].parent))
    print(c.end_layer())
    print(c.end_layer())
    print(sum(c.image))
    let before = c
    var w = Win { backend: Backend.X11(c), other: Backend.Two(pic(4), "four"), n: 0 }
    w.present()
    print(match w.backend { X11(x) => sum(x.image), _ => 0 })
    print(sum(before.image))
    w.backend = w.other
    w.present()
    print(match w.backend { Two(p, s) => sum(p), _ => 0 })
    print(match w.other { Two(p, s) => sum(p), _ => 0 })
    w.backend = Backend.Other(5)
    w.present()
    print(w.n)
    print(of_tuple(6).len())
    print(buffers(5))
    print(sum(in_branches(3, true)) + sum(in_branches(3, false)))
}
"""
MOVES_OUTPUT = "1\n334\n223\n334\n2\n-1\n364\n363\n364\n485\n445\n5\n3\n14\n708\n"
MOVED = {"Canvas.end_layer": 0, "Canvas.swap_top": 0, "Win.present": 0, "of_tuple": 0, "buffers": 0, "in_branches": 0}

# Functions whose part something still reads, or that would leave with it gone
# from their caller's value: how many references each keeps.
STAYS = TYPES + """
impl Canvas {
    // `d` still reads the list the picture takes along
    fun borrowed(var self) -> int {
        let l = self.layers.pop()
        let d = l.parent.data
        self.image = l.parent
        self.image.data[0] = 9
        return d[0]
    }

    // read again by the caller
    fun kept(var self) -> int {
        var p = self.image
        p.data[0] = 9
        return p.data[0]
    }

    // assigned on one path only
    fun sometimes(var self, c: bool) -> int {
        var p = self.image
        p.data[0] = 9
        if c { self.image = p }
        return p.data[0]
    }

    // a method that may read the picture is called in between
    fun called(var self) -> int {
        var p = self.image
        p.data[0] = 9
        let n = self.first()
        self.image = p
        return n
    }

    fun first(self) -> int { return self.image.data[0] }
}

// taken again in the next turn
fun repeated(k: int) -> int {
    let l = layer(k)
    var total = 0
    for i in 0..3 {
        var p = l.parent
        p.data[0] += i
        total += p.data[0]
    }
    return total
}

fun main() {
    var c = canvas(1)
    print(c.borrowed())
    print(sum(c.image))
    print(c.kept())
    c.image.data[0] = 4
    print(c.kept())
    print(sum(c.image))
    print(c.sometimes(false))
    print(sum(c.image))
    print(c.called())
    print(sum(c.image))
    print(c.sometimes(true))
    print(repeated(2))
}
"""
STAYS_OUTPUT = "3\n394\n9\n9\n344\n9\n344\n4\n394\n9\n9\n"
STAYED = {"Canvas.borrowed": 1, "Canvas.kept": 1, "Canvas.sometimes": 2, "Canvas.called": 1, "repeated": 1}

# Builder methods (MYLA-1390): each keeps its `self`, which a receiver that
# nobody reads afterwards is handed over to (the entry `$$moved`); what is left
# to hold takes its reference.
BUILDERS = TYPES + """
struct Lists<T> { xs: [T], n: int }

impl Pic {
    fun with(self, k: int) -> Pic {
        var p = self
        p.data.push(k)
        return p
    }
    fun twice(self, k: int) -> Pic { return self.with(k).with(k + 1) }
    fun wide(self) -> Pic {
        if self.w > 3 { return self }
        var p = self
        p.w += self.data.len()
        return p.with(p.w)
    }
    // the list goes along with the picture, and is read by the call that gets it
    fun again(self) -> Pic {
        let d = self.data
        return self.added(d)
    }
    fun added(self, d: [int]) -> Pic {
        var p = self
        for x in d { p.data.push(x) }
        return p
    }
}
impl<T> Lists<T> {
    fun and(self, x: T) -> Lists<T> {
        var l = self
        l.xs.push(x)
        return l
    }
}

fun of(p: Pic) -> str { return p.data.map((x) => f"{x}").join(" ") }
fun turned(k: int) -> Pic {
    var p = pic(k).with(3)
    for i in 0..3 { p = p.with(i) }
    if k > 1 { p = p.twice(k).with(9) }
    return p.with(k)
}
fun kept(k: int) -> (Pic, Pic) {
    let p = pic(k)
    return (p, p.with(4))
}

trait Rows { fun row(self, x: int) -> [int] fun two(self) -> [int] }
impl Rows for [int] {
    fun row(self, x: int) -> [int] {
        var xs = self
        xs.push(x)
        return xs
    }
    fun two(self) -> [int] { return self.row(1).row(2) }
}
fun rows(k: int) -> [int] {
    var xs = [k]
    xs = xs.row(3)
    return xs.two()
}

fun main() {
    print(rows(5).len())
    for k in 0..4 {
        let t = turned(k)
        print(f"{t.w} {of(t)}")
        let (a, b) = kept(k)
        print(f"{of(a)} {of(b)} {of(a.wide())} {kept(k).1.wide().w} {of(pic(k).again())}")
    }
    let l = Lists { xs: ["a"], n: 1 }.and("b").and("c")
    print(f"{l.and("d").xs.join("")} {l.xs.join("")}")
}
"""
BUILDERS_OUTPUT = "".join(f"{line}\n" for line in (
    "4", "0 0 1 3 0 1 2 0", "0 1 0 1 4 0 1 2 3 0 1 0 1",
    "1 1 2 3 0 1 2 1", "1 2 1 2 4 1 2 3 4 1 2 1 2",
    "2 2 3 3 0 1 2 2 3 9 2", "2 3 2 3 4 2 3 4 5 2 3 2 3",
    "3 3 4 3 0 1 2 3 4 9 3", "3 4 3 4 4 3 4 5 6 3 4 3 4",
    "abcd abc"))
BUILT = {"Pic.with$$moved": 0, "Pic.twice$$moved": 0, "Pic.wide$$moved": 1, "Pic.again$$moved": 1, "Lists.and__4.str$$moved": 1, "turned": 0, "kept": 1,
         "__list.row$$moved": 0, "__list.two$$moved": 0, "rows": 0}

# A recursion whose last word is a call on its own `self` (a `return` alone or
# through another method) runs in one frame: it has no entry that owns `self`,
# which would keep the receiver of the next call in each frame.
DEEP = TYPES + """
impl Pic {
    fun down(self, n: int) -> Pic {
        if n == 0 { return self }
        return self.down(n - 1)
    }
    fun even(self, n: int) -> Pic {
        if n == 0 { return self }
        return self.odd(n - 1)
    }
    fun odd(self, n: int) -> Pic { return self.even(n - 1) }
}
fun main() {
    print(sum(pic(1).down(3000000)))
    print(sum(pic(2).even(3000000)))
}
"""

# The rest of what holds a part: boxed members, function values, maps,
# options, generic types, `?`, `defer`, async functions and actors.
OTHERS = TYPES + """
struct Box<T> { it: T, name: str }
struct Job { run: (int) -> int, args: [int], at: Option<Pic> }

impl<T> Box<T> {
    fun swapped(var self, x: T) -> T {
        let old = self.it
        self.it = x
        return old
    }
}

fun left_of(t: Tree) -> Tree {
    return match t {
        Leaf(p) => t
        Node(a, b) => a
    }
}

fun rotate(t0: Tree) -> Tree {
    var t = t0
    match t {
        Leaf(p) => {
            var q = p
            q.data[0] += 1
            t = Tree.Leaf(q)
        }
        Node(a, b) => { t = Tree.Node(b, a) }
    }
    return t
}

fun total(t: Tree) -> int {
    return match t { Leaf(p) => sum(p), Node(a, b) => total(a) * 2 + total(b) }
}

fun job(k: int) -> Job {
    let d = [k, k * 2]
    return Job { run: (x: int) => x + d[1], args: d, at: if k > 2 { Some(pic(k)) } else { None } }
}

fun run_of(k: int) -> (int) -> int {
    let j = job(k)
    return j.run
}

fun part_of(k: int) -> Option<Pic> {
    let j = job(k)
    var p = j.at?
    p.data[1] = j.args[0]
    return Some(p)
}

fun into_map(n: int) -> [str: Pic] {
    var m: [str: Pic] = [:]
    for i in 0..n {
        let l = layer(i % 3)
        m[l.name] = l.parent
        m[l.name].data[0] += i
    }
    return m
}

fun deferred(k: int) -> Pic {
    let l = layer(k)
    defer { print(l.name) }
    var p = l.parent
    p.data[0] = 8
    return p
}

actor Holder { image: Pic, n: int }

impl Holder {
    fun change(var self, by: int) -> int {
        var p = self.image
        p.data[0] += by
        self.image = p
        return sum(self.image)
    }

    fun give(var self, p: Pic) -> Pic {
        let old = self.image
        self.image = p
        return old
    }
}

async fun later(l: Layer, h: Holder) -> Pic {
    let mine = l
    var p = mine.parent
    p.data[1] = await h.change(mine.n)
    let q = await h.give(p)
    return q
}

#main
async fun main() {
    var b = Box { it: pic(1), name: "b" }
    var o = b.swapped(pic(2))
    o.data[0] = 9
    print(sum(o) + sum(b.it))
    var bs = Box { it: "x", name: "s" }
    print(bs.swapped("y") + bs.it)
    let t = Tree.Node(Tree.Leaf(pic(1)), Tree.Node(Tree.Leaf(pic(2)), Tree.Leaf(pic(3))))
    print(total(left_of(t)))
    print(total(rotate(t)))
    print(total(rotate(rotate(left_of(t)))))
    print(total(t))
    print(run_of(4)(1))
    print(match part_of(3) { Some(p) => sum(p), None => 0 })
    print(match part_of(2) { Some(p) => sum(p), None => 0 })
    let m = into_map(7)
    for k in m { print(f"{k} {sum(m[k])}") }
    print(sum(deferred(2)))
    let h = Holder { image: pic(5), n: 0 }
    let l = layer(2)
    // (one after the other: what each gives depends on the order)
    async let x = later(l, h)
    print(sum(await x))
    async let y = later(l, h)
    print(sum(await y))
    print(sum(l.parent))
    print(await h.change(1))
}
"""

# Payloads taken out and put back under nested patterns, guards and `|`; a
# `while let` over the place it assigns; tuples, maps, `become` and `?`.
PATTERNS = """
struct P { d: [int], s: str }
enum A { X(P), Y(P, int), Z }
enum B { One(A, P), Two(A), Nil }
struct W { b: B, a: A, ps: [P], m: [str: P], t: (P, P), o: Option<P> }
fun p(k: int) -> P { return P { d: [k, k], s: f"{k}" } }
fun sp(x: P) -> str { return f"{x.d[0]}/{x.d[1]}/{x.s}" }
fun sa(a: A) -> str { return match a { X(q) => "X" + sp(q), Y(q, n) => f"Y{sp(q)}{n}", Z => "Z" } }
fun sb(b: B) -> str { return match b { One(a, q) => "1" + sa(a) + sp(q), Two(a) => "2" + sa(a), Nil => "N" } }
impl W {
    fun nested(var self, c: int) {
        match self.b {
            One(X(q), r) if c > 1 => {
                var z = q
                z.d[0] += 1
                self.b = B.One(A.Y(z, 3), r)
            }
            One(Y(q, n), r) => {
                var z = q
                z.d[1] += n
                var y = r
                y.d[0] = 8
                self.b = B.One(A.X(y), z)
            }
            One(a, r) => { self.a = a; self.b = B.Two(A.X(r)) }
            Two(X(q) | Y(q, _)) => { var z = q; z.d[0] += 5; self.b = B.One(A.Y(z, 1), q) }
            Two(a) => { self.b = B.Nil; self.a = a }
            Nil => { self.b = B.Two(self.a) }
        }
    }
    fun opt(var self) -> int {
        while let Some(q) = self.o {
            var z = q
            z.d[0] -= 1
            if z.d[0] < 0 { self.o = None } else { self.o = Some(z) }
        }
        return 1
    }
    fun tup(var self) {
        let (a, b) = self.t
        var c = a
        c.d[0] += 1
        self.t = (b, c)
    }
    fun maps(var self) {
        let q = self.m.remove("k")
        let old = self.ps
        self.ps = [p(9)]
        self.ps.push(old[0])
        self.m["k"] = self.ps[0]
        self.m["k"].d[0] = 77
        self.m["j"] = old[0]
    }
}
fun last(xs: [P], n: int) -> P {
    if n == 0 { return xs[0] }
    var ys = xs
    ys[0].d[0] += 1
    become last(ys, n - 1)
}
fun fails(w: W) -> Option<P> {
    let v = w
    let q = v.o?
    let t = v.t
    var r = t.0
    r.s = q.s
    return Some(r)
}
fun main() {
    for round in 0..3 {
        for c in 0..4 {
            var w = W { b: B.One(A.X(p(1)), p(2)), a: A.Y(p(3), 4), ps: [p(5), p(6)], m: ["k": p(7)], t: (p(1), p(2)), o: Some(p(3)) }
            let w0 = w
            for i in 0..8 { w.nested((c + i) % 3); print(sb(w.b) + " " + sa(w.a)) }
            w.tup(); w.tup(); w.tup()
            print(sp(w.t.0) + sp(w.t.1))
            w.maps()
            print(sp(w.m["k"]) + sp(w.m["j"]) + sp(w.ps[0]) + sp(w.ps[1]))
            print(match fails(w) { Some(q) => sp(q), None => "-" })
            print(w.opt())
            print(match fails(w) { Some(q) => sp(q), None => "-" })
            print(sp(last(w.ps, 3)) + sp(w.ps[0]))
            print(sb(w0.b) + sa(w0.a) + sp(w0.t.0) + sp(w0.m["k"]) + sp(w0.ps[0]) + (match w0.o { Some(q) => sp(q), None => "-" }))
        }
    }
}
"""

# What takes a picture of 20 MiB from one owner to the next, by the argument.
BIG = """import std.process as process
import std.num as num

struct Pic { w: int, data: [uint8] }
impl Pic {
    fun marked(self, i: int) -> Pic {
        var p = self
        p.data[i] = 9u8
        return p
    }
    fun marked_twice(self, i: int) -> Pic { return self.marked(i).marked(i + 1) }
}
struct Layer { parent: Pic, n: int }
enum Backend { Shown(Pic, int), Gone }
struct Canvas { image: Pic, layers: [Layer], back: Backend, n: int }

impl Canvas {
    fun layer(var self) {
        self.layers.push(Layer { parent: self.image, n: self.n })
        self.image = Pic { w: 0, data: [] }
    }

    fun end_layer(var self) {
        if self.layers.len() == 0 { return }
        let l = self.layers.pop()
        self.image = l.parent
        self.n = l.n + 1
        if self.n < 0 { return }
        self.image.data[self.n] = 7u8
    }

    fun present(var self) {
        match self.back {
            Shown(p, n) => {
                var st = p
                st.data[n] += 1u8
                self.back = Backend.Shown(st, n + 1)
            }
            Gone => {}
        }
    }
}

fun main() {
    let args = process.args()
    let n = num.parse_int(args[1]).expect("a number") as int
    var data: [uint8] = []
    for i in 0..20 * 1048576 { data.push(i as uint8) }
    var c = Canvas { image: Pic { w: 1, data: data }, layers: [], back: Backend.Gone, n: 0 }
    data = []
    if args[2] == "match" {
        c.back = Backend.Shown(c.image, 0)
        c.image = Pic { w: 0, data: [] }
    }
    if args[2] == "build" {
        var p = c.image
        c.image = Pic { w: 0, data: [] }
        for i in 0..n { p = p.marked_twice(i).marked(i + 2) }
        print(p.data.len())
        return
    }
    for i in 0..n {
        if args[2] == "match" { c.present() } else {
            c.layer()
            c.end_layer()
        }
    }
    print(c.n + c.image.data.len() + (match c.back { Shown(p, k) => k + p.data.len(), Gone => 0 }))
}
"""


def references(tmp: str, source: str) -> dict[str, int]:
    """The `retain`s of each function of `source`."""
    path = write_program(tmp, source, "refs.my")
    ir = subprocess.run([selfhost_tool("gen_main"), path, STDLIB_ROOT, "--emit-ir"], capture_output=True, text=True,
                        check=True).stdout
    return {name: len(re.findall(r"^  retain ", body, re.M))
            for name, body in re.findall(r"^fun myla_(\S+)(.*?)^}", ir, re.M | re.S)}


class References(unittest.TestCase):
    def test_references_taken(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for source, want in ((MOVES, MOVED), (STAYS, STAYED), (BUILDERS, BUILT)):
                got = references(tmp, source)
                self.assertEqual({name: got[name] for name in want}, want)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class Values(unittest.TestCase):
    maxDiff = None

    def same(self, source: str, want: str | None = None) -> None:
        """What `source` prints interpreted, built and built with `-g` is one
        text (`want`)."""
        with tempfile.TemporaryDirectory() as tmp:
            path, binary = write_program(tmp, source), os.path.join(tmp, "prog")
            out, err, code = selfhost_run(path)
            self.assertEqual((err, code), ("", 0))
            if want is not None:
                self.assertEqual(out, want)
            for debug in (False, True) if BUILD_TARGET.startswith("x86_64") else (False,):    # (the targets with `-g`)
                with self.subTest(debug=debug):
                    native_build(Program(path), binary, debug=debug)
                    argv, exe = run_argv(binary)
                    p = subprocess.run(argv, executable=exe, capture_output=True, text=True, timeout=120)
                    self.assertEqual((p.stderr, p.returncode), ("", 0))
                    self.assertEqual(p.stdout, out)

    def test_parts_that_move(self) -> None:
        self.same(MOVES, MOVES_OUTPUT)

    def test_parts_that_stay(self) -> None:
        self.same(STAYS, STAYS_OUTPUT)

    def test_builders(self) -> None:
        self.same(BUILDERS, BUILDERS_OUTPUT)

    @unittest.skipUnless(BUILD_TARGET.startswith("x86_64"), "only x86-64's back end makes such a call a jump without `become`")
    def test_a_recursion_on_self_runs_in_one_frame(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            binary = os.path.join(tmp, "prog")
            native_build(Program(write_program(tmp, DEEP)), binary)
            argv, exe = run_argv(binary)
            p = subprocess.run(argv, executable=exe, capture_output=True, text=True, timeout=120)
            self.assertEqual((p.stdout, p.stderr, p.returncode), ("112\n223\n", "", 0))

    def test_other_holders(self) -> None:
        self.same(OTHERS)

    def test_patterns(self) -> None:
        self.same(PATTERNS)

    def test_generated_programs(self) -> None:
        for seed in range(12):
            with self.subTest(seed=seed):
                self.same(Programs(seed).program().replace("ROUNDS", "1"))


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(BUILD_TARGET == "x86_64-linux", "counts this machine's page faults")
class Copies(unittest.TestCase):
    def test_a_picture_passed_on_is_not_copied(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            binary = os.path.join(tmp, "big")
            native_build(Program(write_program(tmp, BIG)), binary)
            for what in ("layer", "match", "build"):
                with self.subTest(what=what):
                    few, many = self.faults(binary, 2, what), self.faults(binary, 12, what)
                    # one copy of the picture is 5120 pages
                    self.assertLess((many - few) / 10, 100, f"page faults a turn ({few} for 2, {many} for 12)")

    def faults(self, binary: str, n: int, what: str) -> int:
        pid = os.posix_spawn(binary, [binary, str(n), what], os.environ,
                             file_actions=[(os.POSIX_SPAWN_OPEN, 1, os.devnull, os.O_WRONLY, 0)])
        _, status, usage = os.wait4(pid, 0)
        self.assertEqual(os.waitstatus_to_exitcode(status), 0)
        return usage.ru_minflt


if __name__ == "__main__":
    unittest.main()
