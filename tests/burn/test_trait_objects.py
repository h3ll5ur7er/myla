"""Burn test: trait objects, `any Shape` and `any Read + Seek` (D897 to
D909, MYLA-2441, MYLA-2442).

Each case of `CASES` is declarations of its own, statements, and what they
print, written by hand. They share `PRELUDE`'s traits and types, and run as
one program (`_differential.driver`), so that one that stops doesn't hide the
others. What is refused is in the error corpus, `examples/errors/type_object_*`.

Each program runs in the interpreter, natively and `--checked` on the
machine's back end, and with MYLA_TEST_TARGET on the target's, and must print
the same (MYLA-2443, MYLA-2444, those with `Format` MYLA-2447).
"""
from __future__ import annotations

import os
import re
import subprocess
import tempfile
import unittest

from ._differential import CHECKED, INTERPRETED, NATIVE, check, driver, ending, run_all
from ._native import (CAN_BUILD_NATIVE, READS_X86, SKIP_REASON, X86_REASON, build_and_run_full, check_file, run_file_both_now,
                      run_source_both_now, selfhost_run, write_program)
from ._tools import STDLIB_ROOT, selfhost_tool

RUNNERS = [INTERPRETED, NATIVE, CHECKED]

PRELUDE = """
import std.io as io
import std.iter as iter
import std.data.csv as csv
import std.bytes as bytes
import std.simd as simd
from std.simd import float32x4
from std.ioerror import IoError

trait Shape {
    fun area(self) -> int
    fun name(self) -> str
}

trait Named {
    fun label(self) -> str
}

trait Counter {
    fun add(var self, n: int)
    fun value(self) -> int
}

trait Source<T> {
    fun next_one(var self) -> Option<T>
}

struct Circle { r: int }
struct Square { side: int, tag: str }

impl Shape for Circle {
    fun area(self) -> int { return 3 * self.r * self.r }
    fun name(self) -> str { return "circle" }
}
impl Shape for Square {
    fun area(self) -> int { return self.side * self.side }
    fun name(self) -> str { return "square " + self.tag }
}
impl Named for Circle { fun label(self) -> str { return f"r{self.r}" } }
impl Format for Circle {
    fun format(self, spec: str) -> str { return f"Circle[{self.r}{spec}]" }
}

// a value of one word, one that owns a list, one that owns strings, built-in
// types, an enum, a generic type, and values that hold objects themselves
struct Steps { n: int }
struct Bag { items: [int] }
struct Diary { text: str, last: int }
enum Switch { On(int), Off }
struct Box<T> { inner: T, seen: int }
struct Twin { left: any Counter, right: any Counter }
struct Group { members: [any Counter] }

impl Counter for Steps {
    fun add(var self, n: int) { self.n += n }
    fun value(self) -> int { return self.n }
}
impl Counter for Bag {
    fun add(var self, n: int) { self.items.push(n) }
    fun value(self) -> int {
        var t = 0
        for x in self.items { t += x }
        return t
    }
}
impl Counter for Diary {
    fun add(var self, n: int) {
        self.text = self.text + f"+{n}"
        self.last = n
    }
    fun value(self) -> int { return self.text.len() }
}
impl Counter for int {
    fun add(var self, n: int) { self = self + n }
    fun value(self) -> int { return self }
}
impl Counter for str {
    fun add(var self, n: int) { self = self + "x".repeat(n) }
    fun value(self) -> int { return self.len() }
}
impl Counter for [str] {
    fun add(var self, n: int) { self.push(f"{n}") }
    fun value(self) -> int { return self.len() }
}
impl Counter for Switch {
    fun add(var self, n: int) {
        self = match self {
            On(k) => Switch.On(k + n)
            Off => Switch.On(n)
        }
    }
    fun value(self) -> int { return match self { On(k) => k, Off => -1 } }
}
impl<T: Counter> Counter for Box<T> {
    fun add(var self, n: int) {
        self.inner.add(n * 2)
        self.seen += 1
    }
    fun value(self) -> int { return self.inner.value() + 1000 * self.seen }
}
impl Counter for Twin {
    fun add(var self, n: int) { self.left.add(n) }
    fun value(self) -> int { return self.left.value() * 100 + self.right.value() }
}
impl Counter for Group {
    fun add(var self, n: int) { for i in 0..self.members.len() { self.members[i].add(n) } }
    fun value(self) -> int {
        var t = 0
        for m in self.members { t += m.value() }
        return t
    }
}

// `n`, then `n - 1`, … 1
struct Down { n: int }
impl Iterator<int> for Down {
    fun next(var self) -> Option<int> {
        if self.n == 0 { return None }
        self.n -= 1
        return Some(self.n + 1)
    }
}
struct Words { left: [str] }
impl Source<str> for Words {
    fun next_one(var self) -> Option<str> {
        if self.left.len() == 0 { return None }
        return Some(self.left.pop())
    }
}

fun describe(s: any Shape) -> str { return f"{s.name()}:{s.area()}" }
fun values(cs: [any Counter]) -> str { return cs.map((c) => f"{c.value()}").join(" ") }
fun every() -> [any Counter] {
    return [Steps { n: 1 }, Bag { items: [1, 1] }, Diary { text: "abc", last: 0 }, 4, "12345", ["a"], Switch.Off,
            Box { inner: 7, seen: 0 }, Twin { left: 8, right: Steps { n: 9 } }, Group { members: [10, 1] }]
}
"""

# (name, declarations, statements, the output)
CASES: list[tuple[str, str, str, str]] = []


def case(name: str, body: str, output: str, decls: str = "") -> None:
    CASES.append((name, decls, body.strip("\n"), output.strip("\n") + "\n" if output else ""))


# --- becoming an object (D899) ----------------------------------------------

case("an_argument", "print(describe(Circle { r: 2 }))\nprint(describe(Square { side: 2, tag: \"a\" }))",
     "circle:12\nsquare a:4")
case("a_let_with_its_type", "let s: any Shape = Circle { r: 1 }\nprint(s.name())", "circle")
case("a_list_s_elements", 'let xs: [any Shape] = [Circle { r: 1 }, Square { side: 3, tag: "b" }]\n'
     "for x in xs { print(describe(x)) }", "circle:3\nsquare b:9")
case("a_list_in_a_list", "let xs: [[any Counter]] = [[1, Steps { n: 2 }], [], [\"abc\"]]\n"
     "for x in xs { print(values(x)) }", "1 2\n\n3")
case("a_map_s_values", 'let m: [str: any Shape] = ["a": Circle { r: 1 }, "b": Square { side: 1, tag: "" }]\n'
     'print(describe(m["a"]))\nprint(describe(m["b"]))', "circle:3\nsquare :1")
case("a_tuple_s_elements", "let t: (any Counter, int, any Counter) = (1, 2, \"abc\")\nprint(t.0.value() + t.1 + t.2.value())", "6")
case("a_variant_s_payload", "let o: Option<any Shape> = Some(Circle { r: 1 })\n"
     "if let Some(s) = o { print(s.name()) }\n"
     "let r: Result<any Counter, str> = Ok(\"four\")\nprint(match r { Ok(c) => c.value(), Err(e) => 0 })", "circle\n4")
case("an_enum_s_payload", 'let n = Node0.Fork(Node0.Leaf(Circle { r: 1 }), Node0.Leaf(Square { side: 2, tag: "x" }))\nprint(names0(n))',
     "circle,square x", """
enum Node0 {
    Leaf(any Shape),
    Fork(Node0, Node0),
}
fun names0(n: Node0) -> str {
    return match n {
        Leaf(s) => s.name()
        Fork(a, b) => names0(a) + "," + names0(b)
    }
}
""")
case("a_field", 'let sc = Scene1 { front: Circle { r: 1 }, rest: [Square { side: 1, tag: "r" }] }\n'
     "print(sc.front.name() + sc.rest[0].name())", "circlesquare r",
     "struct Scene1 { front: any Shape, rest: [any Shape] }")
case("a_generic_field", 'let b: Box<any Shape> = Box { inner: Circle { r: 1 }, seen: 0 }\nprint(b.inner.name())', "circle")
case("a_return_and_each_branch", 'print(pick2(0).name() + pick2(1).name() + pick2(2).name())', "circlesquare 1square 2", """
fun pick2(n: int) -> any Shape {
    if n == 0 { return Circle { r: 1 } }
    return if n == 1 { Square { side: 1, tag: "1" } } else { match n { 2 => Square { side: 1, tag: "2" }, _ => Circle { r: 9 } } }
}
""")
case("a_branch_that_is_one_already", "let a: any Counter = 5\nlet b: any Counter = if a.value() == 5 { a } else { 6 }\nprint(b.value())", "5")
case("an_assignment", "var s: any Shape = Circle { r: 1 }\ns = Square { side: 1, tag: \"now\" }\nprint(s.name())\n"
     "var xs: [any Shape] = [s]\nxs[0] = Circle { r: 1 }\nxs.push(s)\nxs.insert(0, Circle { r: 2 })\nprint(xs.map((x) => x.name()).join(\" \"))",
     "square now\ncircle circle square now")
case("as", "let xs = [Circle { r: 1 }, Circle { r: 2 }].map((c) => c as any Shape)\nprint(xs.map(describe).join(\" \"))",
     "circle:3 circle:12")
case("a_lambda_s_result", "let f: (int) -> any Shape = (n) => Circle { r: n }\nprint(describe(f(3)))", "circle:27")
case("a_function_value_s_argument", "let f: (any Shape) -> str = describe\nprint(f(Circle { r: 1 }))", "circle:3")
case("a_default", 'print(shown3())\nprint(shown3(Square { side: 1, tag: "" }))\nprint(shown3(times: 2))', "circle:3\nsquare :1\ncircle:3circle:3", """
fun shown3(s: any Shape = Circle { r: 1 }, times: int = 1) -> str { return describe(s).repeat(times) }
""")
case("a_question_mark", 'print(match made4(true) { Ok(s) => s.name(), Err(e) => e })\nprint(match made4(false) { Ok(s) => s.name(), Err(e) => e })',
     "circle\nno", """
fun try4(ok: bool) -> Result<Circle, str> { return if ok { Ok(Circle { r: 1 }) } else { Err("no") } }
fun made4(ok: bool) -> Result<any Shape, str> {
    let s: any Shape = try4(ok)?
    return Ok(s)
}
""")
case("a_list_built_with_for_and_if", "let more = true\nlet xs: [any Counter] = [1, if more { \"ab\" }, for n in [3, 4] { Steps { n: n } }]\nprint(values(xs))",
     "1 2 3 4")
case("a_collecting_block", "print(sum5() {\n    3\n    \"ab\"\n    if true { Steps { n: 5 } }\n})", "10",
     "fun sum5(cs: [any Counter]) -> int { return Group { members: cs }.value() }")
case("a_built_in_type", "let xs: [any Counter] = [1, \"ab\", [\"x\", \"y\", \"z\"]]\nprint(values(xs))", "1 2 3")
case("a_call_s_result_once", "print(describe(noted6()))", "made\ncircle:3",
     'fun noted6() -> Circle {\n    print("made")\n    return Circle { r: 1 }\n}')
case("a_private_type", "print(hidden7().name())", "hidden", """
struct Hidden7 { priv n: int }
impl Shape for Hidden7 {
    fun area(self) -> int { return self.n }
    fun name(self) -> str { return "hidden" }
}
fun hidden7() -> any Shape { return Hidden7 { n: 1 } }
""")
case("a_type_alias", "let c: Meter8 = 5\nprint(c.value())\nlet cs: [Meter8] = every()\nprint(cs.len())", "5\n10", "typealias Meter8 = any Counter")

# --- a value (D900) ----------------------------------------------------------

case("a_copy_is_its_own", "for c in every() {\n    var a = c\n    var b = a\n    b.add(5)\n    let x = a.value()\n    let y = b.value()\n"
     "    a.add(3)\n    print(f\"{x} {y} | {a.value()} {b.value()} | {c.value()}\")\n}",
     "1 6 | 4 6 | 1\n2 7 | 5 7 | 2\n3 5 | 5 5 | 3\n4 9 | 7 9 | 4\n5 10 | 8 10 | 5\n1 2 | 2 2 | 1\n-1 5 | 3 5 | -1\n"
     "7 1017 | 1013 1017 | 7\n809 1309 | 1109 1309 | 809\n11 21 | 17 21 | 11")
case("a_shared_element", "let one: any Counter = Bag { items: [1] }\nvar xs = [one, one, one]\nxs[1].add(5)\nprint(values(xs))\nprint(one.value())",
     "1 6 1\n1")
case("a_list_s_copy", "var xs = every()\nlet old = xs\nfor i in 0..xs.len() { xs[i].add(1) }\nprint(values(old))\nprint(values(xs))",
     "1 2 3 4 5 1 -1 7 809 11\n2 3 5 5 6 2 1 1009 909 13")
case("in_a_map", 'var m: [str: any Counter] = ["a": Bag { items: [1] }, "b": 2]\nlet old = m\nm["a"].add(4)\nm["b"].add(4)\n'
     'print(f"{m["a"].value()} {m["b"].value()} {old["a"].value()} {old["b"].value()}")', "5 6 1 2")
case("in_a_struct_in_a_list", "var xs = [Cell9 { c: Bag { items: [1] }, k: 1 }]\nxs.push(xs[0])\nlet old = xs\nxs[0].c.add(9)\n"
     'print(f"{xs[0].c.value()} {xs[1].c.value()} {old[0].c.value()}")', "10 1 1", "struct Cell9 { c: any Counter, k: int }")
case("in_a_tuple_and_an_option", "let t: (any Counter, int) = (Bag { items: [1] }, 0)\nvar c = t.0\nc.add(1)\nprint(f\"{t.0.value()} {c.value()}\")\n"
     "let o: Option<any Counter> = Some(c)\nif let Some(x) = o {\n    var y = x\n    y.add(1)\n    print(f\"{x.value()} {y.value()} {c.value()}\")\n}",
     "1 2\n2 3 2")
case("an_object_in_an_object", "var a: any Counter = Twin { left: Bag { items: [1] }, right: 2 }\nvar b = a\nb.add(4)\nvar c = b\nc.add(4)\n"
     'print(f"{a.value()} {b.value()} {c.value()}")', "102 502 902")
case("deeply_nested", "var a: any Counter = 0\nfor i in 0..200 { a = Group { members: [a, 1] } }\nvar b = a\nb.add(1)\n"
     'print(f"{a.value()} {b.value()}")', "200 401")
case("a_group_of_groups", "var g: any Counter = Group { members: [1, Group { members: [2, Bag { items: [3] }] }] }\nlet old = g\ng.add(10)\n"
     'print(f"{old.value()} {g.value()}")', "6 36")
case("a_parameter_s_copy", "let a: any Counter = Bag { items: [1] }\nlet b = bumped11(a)\nprint(f\"{a.value()} {b.value()}\")", "1 2", """
fun bumped11(c: any Counter) -> any Counter {
    var d = c
    d.add(1)
    return d
}
""")
case("a_capture_s_copy", "var a: any Counter = Bag { items: [1] }\nlet f = () => a.value()\na.add(5)\nprint(f\"{f()} {a.value()}\")", "1 6")
case("a_field_of_self", "var h = Holder12 { c: Diary { text: \"\", last: 0 }, calls: 0 }\nlet old = h\nh.bump()\nh.bump()\n"
     'print(f"{h.c.value()} {h.calls} {old.c.value()}")', "4 2 0", """
struct Holder12 { c: any Counter, calls: int }
impl Holder12 {
    fun bump(var self) {
        self.c.add(self.calls)
        self.calls += 1
    }
}
""")
case("the_place_found_once", 'var xs: [any Counter] = [1, 2]\nxs[at13("i")].add(at13("n") + 1)\nprint(values(xs))', "i\nn\n1 4",
     'fun at13(what: str) -> int {\n    print(what)\n    return 1\n}')
case("an_argument_that_changes_the_receiver", "var h = Swap14 { c: Steps { n: 1 } }\nh.c.add(h.swapped())\nprint(h.c.value())", "7", """
struct Swap14 { c: any Counter }
impl Swap14 {
    // another type in the place of the receiver, before the call is made
    fun swapped(var self) -> int {
        self.c = "1234"
        return 3
    }
}
""")
case("a_method_that_replaces_itself", "var s: any Counter = Switch.Off\ns.add(2)\ns.add(2)\nprint(s.value())", "4")
case("in_a_loop", "var c: any Counter = Bag { items: [] }\nvar seen: [any Counter] = []\nfor i in 0..4 {\n    c.add(i)\n    seen.push(c)\n}\nprint(values(seen))",
     "0 1 3 6")
case("in_a_defer", "print(deferred15())", "last 3\n1", """
fun deferred15() -> int {
    var c: any Counter = 1
    let before = c
    defer { print(f"last {c.value()}") }
    c.add(2)
    return before.value()
}
""")

# --- its methods ---------------------------------------------------------------

case("the_type_inside_picks", "var t = 0\nfor i in 0..4 { t = t * 10 + every()[i].value() }\nprint(t)", "1234")
case("a_generic_type_s_impl", "let xs: [any Holds16] = [Box { inner: 5, seen: 0 }, Box { inner: \"s\", seen: 0 }, Box { inner: 6, seen: 1 }]\n"
     "for x in xs { print(x.what()) }", "<5>\n<s>\n<6>", """
trait Holds16 { fun what(self) -> str }
impl<T: Format> Holds16 for Box<T> { fun what(self) -> str { return wrapped16(self.inner) } }
fun wrapped16<U: Format>(x: U) -> str { return f"<{x}>" }
""")
case("an_object_as_argument_and_result", "let a: any Merges17 = Num17 { n: 1 }\nlet b = a.merged(Num17 { n: 5 })\nprint(b.merged(b).number())", "12", """
trait Merges17 {
    fun merged(self, other: any Merges17) -> any Merges17
    fun number(self) -> int
}
struct Num17 { n: int }
impl Merges17 for Num17 {
    fun merged(self, other: any Merges17) -> any Merges17 { return Num17 { n: self.n + other.number() } }
    fun number(self) -> int { return self.n }
}
""")
case("a_method_named_like_a_builtin", "let b: any Sized18 = Bag { items: [1, 2] }\nprint(f\"{b.len()} {b.contains(1)}\")", "2 true", """
trait Sized18 {
    fun len(self) -> int
    fun contains(self, x: int) -> bool
}
impl Sized18 for Bag {
    fun len(self) -> int { return self.items.len() }
    fun contains(self, x: int) -> bool { return self.items.contains(x) }
}
""")
case("named_and_nested_arguments", 'let s: any Joins19 = Circle { r: 1 }\nprint(s.joined(with: s.joined("a", 1), times: 2))', "aa!!", """
trait Joins19 { fun joined(self, with: str, times: int) -> str }
impl Joins19 for Circle { fun joined(self, with: str, times: int) -> str { return with.repeat(times) + "!".repeat(times - 1) + (if times == 2 { "!" } else { "" }) } }
""")
case("a_become", "print(last20(Circle { r: 1 }, 3))", "circle", """
fun last20(s: any Shape, n: int) -> str {
    if n == 0 { become s.name() }
    become last20(s, n - 1)
}
""")
case("a_become_with_a_new_object", "print(steps21(1, 0))", "3", """
fun steps21(c: any Counter, n: int) -> int {
    if n == 2 { return c.value() }
    become steps21(c.value() + 1, n + 1)
}
""")

# --- how a method takes what the table's caller lends it (MYLA-2443) -----------------

# `put` keeps what it gets, which it takes with a reference of its own where
# it is called by its name; results of every kind, and more words than go in
# registers
SINK35 = """
struct Part35 { a: int, s: str }
struct Store35 { kept: [str], parts: [Part35], lists: [[str]] }
trait Sink35 {
    fun put(var self, s: str, n: int64, f: float32, d: float, c: char, b: bool, p: Part35, xs: [str]) -> Part35
    fun last(self) -> Part35
    fun many(self, a: int, b: int, c: int, d: int, e: int, f: int, g: int, h: int, i: str) -> str
    fun pair(self, o: any Sink35) -> (int, str)
}
impl Sink35 for Store35 {
    fun put(var self, s: str, n: int64, f: float32, d: float, c: char, b: bool, p: Part35, xs: [str]) -> Part35 {
        self.kept.push(s)
        self.kept.push(s + f"{n} {f} {d} {c} {b} {p.a}{p.s} {xs.len()}")
        self.parts.push(p)
        self.lists.push(xs)
        return Part35 { a: self.kept.len(), s: self.kept[^1] }
    }
    fun last(self) -> Part35 { return self.parts[^1] }
    fun many(self, a: int, b: int, c: int, d: int, e: int, f: int, g: int, h: int, i: str) -> str { return f"{a}{b}{c}{d}{e}{f}{g}{h}{i}" }
    fun pair(self, o: any Sink35) -> (int, str) { return (self.kept.len(), o.last().s) }
}
impl Sink35 for str {
    fun put(var self, s: str, n: int64, f: float32, d: float, c: char, b: bool, p: Part35, xs: [str]) -> Part35 {
        self = s
        return p
    }
    fun last(self) -> Part35 { return Part35 { a: 9, s: self } }
    fun many(self, a: int, b: int, c: int, d: int, e: int, f: int, g: int, h: int, i: str) -> str { return self + f"{h}" + i }
    fun pair(self, o: any Sink35) -> (int, str) { return (self.len(), self) }
}
"""
case("what_a_method_keeps", """
for o in [Store35 { kept: [], parts: [Part35 { a: 1, s: f"p{0}" }], lists: [] } as any Sink35, f"t{1}"] {
    var a = o
    let r = a.put(f"s{1}", 5i64, 1.5f32, 2.5, 'x', true, Part35 { a: 3, s: f"q{3}" }, [f"l{1}"])
    let b = a
    print(f"{r.a} {r.s} {a.last().s} {o.last().s}")
    print(b.many(1, 2, 3, 4, 5, 6, 7, 8, f"i{9}"))
    let (n, t) = a.pair(o)
    print(f"{n} {t}")
}
""", "2 s15 1.5 2.5 x true 3q3 1 q3 p0\n12345678i9\n2 p0\n3 q3 s1 t1\ns18i9\n2 s1", SINK35)
case("a_failure_between_two_objects", """
print(match both36(true) { Ok(n) => n, Err(e) => 0 - e })
print(match both36(false) { Ok(n) => n, Err(e) => 0 - e })
""", "9\n-7", """
fun may36(ok: bool) -> Result<str, int> { return if ok { Ok(f"x{12}") } else { Err(7) } }
fun both36(ok: bool) -> Result<int, int> {
    let xs: [any Counter] = [Bag { items: [3] }, may36(true)?, may36(ok)?]
    return Ok(Group { members: xs }.value())
}
""")
case("a_method_that_becomes_itself", 'let p: any Wides37 = Runs37 { k: 8 }\nlet w = Wide37 { a: 1, b: f"b{0}", c: [1], d: 2.0 }\n'
     'print(p.go(2, w, "z"))\nprint(hop37(p, 1000, w, "h").len())\nprint(last37(p, w).b + own37(p).b)', "3b0ww3z21\n1011\nb08new18", """
struct Wide37 { a: int, b: str, c: [int], d: float }
struct Runs37 { k: int }
trait Wides37 {
    fun go(self, n: int, w: Wide37, s: str) -> str
    fun wider(self, w: Wide37) -> Wide37
}
impl Wides37 for Runs37 {
    // `w` is handed over by value here (D88), and lent by who calls through an object
    fun go(self, n: int, w: Wide37, s: str) -> str {
        if n == 0 { return f"{w.a}{w.b}{w.c.len()}{s}" }
        var cs = w.c
        cs.push(n)
        become self.go(n - 1, Wide37 { a: w.a + 1, b: w.b + "w", c: cs, d: 1.0 }, s + f"{n}")
    }
    fun wider(self, w: Wide37) -> Wide37 { return Wide37 { a: w.a, b: w.b + f"{self.k}", c: w.c, d: w.d } }
}
fun hop37(p: any Wides37, n: int, w: Wide37, s: str) -> str {
    if n > 0 { become hop37(p, n - 1, p.wider(w), s) }
    become p.go(3, w, s)
}
fun last37(p: any Wides37, w: Wide37) -> Wide37 { become p.wider(w) }
fun own37(p: any Wides37) -> Wide37 {
    let q = [p, p]
    become q[1].wider(Wide37 { a: 0, b: f"new{1}", c: [], d: 0.0 })
}
""")
case("other_built_in_types", """
let sb = StringBuilder()
let base = 7
var ts: [any Text38] = [sb, 1.25f32, 100u8, true, ["a": 1], Some(5), Some(f"x{1}")]
ts.push(Fun38 { f: (n) => (n + base) as uint8 as any Text38, m: [:] })
let old = ts
for i in 0..ts.len() {
    ts[i].more("k")
    ts[i].more("l")
}
print(ts.map((t) => t.text()).join(" "))
print(old.map((t) => t.text()).join(" "))
""", "kl 2.25 244 true 3 N N k=210l=210\n 1.25 100 true 1 S5 Sx1 ", """
trait Text38 {
    fun more(var self, s: str)
    fun text(self) -> str
}
struct Fun38 { f: (int) -> any Text38, m: [str: any Text38] }
impl Text38 for StringBuilder {
    fun more(var self, s: str) { self.append(s) }
    fun text(self) -> str { return self.build() }
}
impl Text38 for Fun38 {
    fun more(var self, s: str) {
        var x = (self.f)(3)
        x.more(s)
        self.m[s] = x
    }
    fun text(self) -> str { return self.m.keys().map((k) => k + "=" + self.m[k].text()).join("") }
}
impl Text38 for float32 {
    fun more(var self, s: str) { self = self + 0.5f32 }
    fun text(self) -> str { return f"{self}" }
}
impl Text38 for uint8 {
    fun more(var self, s: str) { self = self.wrapping_add(200u8) }
    fun text(self) -> str { return f"{self}" }
}
impl Text38 for bool {
    fun more(var self, s: str) { self = !self }
    fun text(self) -> str { return f"{self}" }
}
impl Text38 for [str: int] {
    fun more(var self, s: str) { self[s] = 1 }
    fun text(self) -> str { return f"{self.len()}" }
}
impl<T: Format> Text38 for Option<T> {
    fun more(var self, s: str) { self = None }
    fun text(self) -> str { return match self { Some(x) => f"S{x}", None => "N" } }
}
""")
case("a_vector", """
let v = simd.float32x4_of(1.0f32, 2.0f32, 3.0f32, 4.0f32)
var ls: [any Lanes39] = [v, Named39 { v: v, s: f"{1}" }]
let old = ls
for i in 0..2 { ls[i].double() }
for l in ls { print(l.total(v)) }
for l in old { print(l.total(v)) }
""", "4\n3\n4\n2", """
trait Lanes39 {
    fun total(self, w: float32x4) -> float32
    fun double(var self)
}
struct Named39 { v: float32x4, s: str }
impl Lanes39 for float32x4 {
    fun total(self, w: float32x4) -> float32 { return (self + w).lane(0) + w.lane(1) }
    fun double(var self) {}
}
impl Lanes39 for Named39 {
    fun total(self, w: float32x4) -> float32 { return (self.v + w).lane(0) }
    fun double(var self) { self.v = self.v + self.v }
}
""")
case("a_trait_without_methods", "let xs: [any Mark40] = [1, Circle { r: 1 }]\nlet y: any Mark40 + Shape = Circle { r: 2 }\nprint(f\"{xs.len()} {y.area()}\")", "2 12",
     "trait Mark40 {}\nimpl Mark40 for int {}\nimpl Mark40 for Circle {}")
case("methods_named_like_the_table_s_routines", "var a: any Copies43 = \"s\"\nlet b = a\nprint(a.copy() + a.env_drop() + a.table())\nprint(b.copy())", "ses1\ns", """
trait Copies43 {
    fun copy(self) -> str
    fun env_drop(var self) -> str
    fun table(self) -> str
}
impl Copies43 for str {
    fun copy(self) -> str { return self }
    fun env_drop(var self) -> str {
        self = self + "1"
        return "e"
    }
    fun table(self) -> str { return self }
}
""")
case("a_recursive_enum_of_objects", """
let leaf: any Tree41 = Node41.Leaf
let t: any Tree41 = Node41.Fork(Node41.Leaf, f"q{1}", Node41.Of(leaf, Node41.Leaf))
var h = Hold41 { t: Node41.Of(t, Node41.Leaf), u: Node41.Leaf }
let old: any Tree41 = h
h.u = h.t
print(old.text())
print((h as any Tree41).text())
""", "[(.q1[..]).]/.\n[(.q1[..]).]/[(.q1[..]).]", """
trait Tree41 { fun text(self) -> str }
enum Node41 { Leaf, Fork(Node41, str, Node41), Of(any Tree41, Node41) }
struct Hold41 { t: Node41, u: Node41 }
impl Tree41 for Node41 {
    fun text(self) -> str {
        return match self {
            Leaf => "."
            Fork(a, s, b) => "(" + a.text() + s + b.text() + ")"
            Of(o, t) => "[" + o.text() + t.text() + "]"
        }
    }
}
impl Tree41 for Hold41 { fun text(self) -> str { return self.t.text() + "/" + self.u.text() } }
""")
case("iterators_of_std", """
let its: [any Iterator<str>] = [["a", "b"].iter() |> iter.map((x) => x + "!"), (iter.range(0, 5) |> iter.filter((x) => x % 2 == 0)) |> iter.map((x) => f"{x}")]
for i in its { print(i |> iter.map((x) => x + "?") |> iter.fold("", (a, x) => a + x)) }
""", "a!?b!?\n0?2?4?")

# --- the receiver and the arguments, in order ----------------------------------------

# an argument that changes the receiver: a `self` method has the receiver of
# before, a `var self` method the one of after; the same for a struct, a
# string, a type parameter and an object
ORDER42 = """
trait Tag42 {
    fun tag(self, n: int) -> str
    fun bump(var self) -> int
    fun paste(var self, s: str)
}
struct Thing42 { t: str, xs: [int] }
impl Tag42 for Thing42 {
    fun tag(self, n: int) -> str { return f"{self.t}{self.xs.len()}:{n}" }
    fun bump(var self) -> int {
        self.xs.push(7)
        self.t = self.t + "b"
        return self.xs.len()
    }
    fun paste(var self, s: str) { self.t = self.t + s }
}
impl Tag42 for str {
    fun tag(self, n: int) -> str { return f"{self}:{n}" }
    fun bump(var self) -> int {
        self = self + "b"
        return self.len()
    }
    fun paste(var self, s: str) { self = self + s }
}
fun bound42<T: Tag42>(o: T) -> str {
    BODY
}
fun object42(o: any Tag42) -> str {
    BODY
}
fun struct42(o: Thing42) -> str {
    BODY
}
fun str42(o: str) -> str {
    BODY
}
""".replace("BODY", """var s = o
    var out = s.tag(s.bump()) + " "
    var ys = [s]
    out = out + ys[0].tag(ys[0].bump()) + " "
    ys[0].paste(ys[0].tag(ys[0].bump()))
    return out + ys[0].tag(0)""")
case("an_argument_that_changes_what_is_read", """
let t = Thing42 { t: "s", xs: [] }
for x in [struct42(t), bound42(t), object42(t), str42("s"), bound42("s"), object42("s")] { print(x) }
""", "s0:1 sb1:2 sbbbsbb2:33:0\n" * 3 + "s:2 sb:3 sbbbsbb:4:0\n" * 3, ORDER42)

# --- bounds (D902) ----------------------------------------------------------------

case("a_bound_s_method", "print(total22(every()))\nprint(total22([1, 2, 3]))", "842\n6", """
fun total22<T: Counter>(xs: [T]) -> int {
    var t = 0
    for x in xs { t += x.value() }
    return t
}
""")
case("a_bound_s_var_self_method", "let a: any Counter = Bag { items: [1] }\nlet b = grown23(a, 3)\nprint(f\"{a.value()} {b.value()} {grown23(1, 3)}\")", "1 4 4", """
fun grown23<T: Counter>(x: T, n: int) -> T {
    var y = x
    y.add(n)
    return y
}
""")
case("not_an_object_in_an_object", "let a: any Shape = Circle { r: 1 }\nlet b = erased24(a)\nprint(b.name())\nprint(erased24(Circle { r: 2 }).area())",
     "circle\n12", "fun erased24<T: Shape>(x: T) -> any Shape { return x as any Shape }")
case("the_result_s_type_is_no_hint", "let s: any Shape = larger25(Circle { r: 1 }, Circle { r: 2 })\nprint(describe(s))\n"
     "let xs: [any Shape] = alone25(Circle { r: 1 })\nprint(describe(xs[0]))", "circle:12\ncircle:3", """
fun larger25<T: Shape + Named>(a: T, b: T) -> T { return if a.area() < b.area() { b } else { a } }
fun alone25<T>(x: T) -> [T] { return [x] }
""")
case("the_first_argument_fixes_the_type", "let xs: [any Counter] = [1]\nprint(values(more26(xs, \"ab\")))", "1 2", """
fun more26<T>(xs: [T], x: T) -> [T] {
    var out = xs
    out.push(x)
    return out
}
""")
case("a_generic_struct_of_objects", "let c: any Counter = 5\nvar b = Box { inner: c, seen: 0 }\nlet old = b\nb.add(1)\nprint(f\"{b.value()} {old.value()} {c.value()}\")",
     "1007 5 5")
case("std_s_lists", "var xs = every()\nxs = xs.filter((c) => c.value() < 10)\nxs.sort_by((a, b) => a.value() > b.value())\nprint(values(xs))\n"
     "print(values(xs[1:3]))\nprint(xs.pop().value())\nprint(match xs.find((c) => c.value() == 2) { Some(c) => c.value(), None => 0 })",
     "7 5 4 3 2 1 1 -1\n5 4\n-1\n2")

# --- several traits (D906) ------------------------------------------------------------

case("two_traits", "let a: any Shape + Named = Circle { r: 3 }\nprint(f\"{a.name()} {a.label()} {a.area()}\")", "circle r3 27")
case("the_order_is_no_matter", "print(both27(named27()))\nlet xs: [any Named + Shape] = [named27()]\nlet ys: [any Shape + Named] = xs\nprint(ys[0].label())",
     "circle r4\nr4", """
fun named27() -> any Shape + Named { return Circle { r: 4 } }
fun both27(x: any Named + Shape) -> str { return x.name() + " " + x.label() }
""")
case("fewer_by_itself_and_with_as", "let a: any Shape + Named = Circle { r: 1 }\nprint(describe(a))\nlet b: any Named = a\nprint(b.label())\n"
     "print((a as any Named).label())\nlet xs: [any Shape] = [a, Square { side: 1, tag: \"\" }]\nprint(xs[0].name())", "circle:3\nr1\nr1\ncircle")
case("fewer_is_a_copy_too", "let a: any Counter + Tag28 = Bag { items: [1] }\nvar b: any Counter = a\nb.add(5)\nprint(f\"{a.value()} {b.value()} {a.tag()}\")",
     "1 6 bag", 'trait Tag28 { fun tag(self) -> str }\nimpl Tag28 for Bag { fun tag(self) -> str { return "bag" } }')
case("bounds_of_several", "let a: any Shape + Named = Circle { r: 1 }\nprint(needs29(a))\nprint(one29(a))", "circle r1\nr1", """
fun needs29<T: Named + Shape>(x: T) -> str { return x.name() + " " + x.label() }
fun one29<T: Named>(x: T) -> str { return x.label() }
""")

# --- generic traits, and std's --------------------------------------------------------------

case("a_generic_trait", 'var s: any Source<str> = Words { left: ["a", "b"] }\nlet t = s\nwhile let Some(w) = s.next_one() { print(w) }\nprint(first30(t))', "b\na\nb", """
fun first30(s: any Source<str>) -> str {
    var c = s
    return c.next_one().unwrap_or("none")
}
""")
case("an_iterator", "let it: any Iterator<int> = Down { n: 3 }\nfor x in it { print(x) }\nprint(it |> iter.map((x) => x * x) |> iter.sum(0))\n"
     "let its: [any Iterator<int>] = [Down { n: 2 }, [7, 8].iter(), iter.range(1, 3)]\nfor i in its { print(i |> iter.fold(0, (a, x) => a * 10 + x)) }",
     "3\n2\n1\n14\n21\n78\n12")
case("an_argument_solves_it", 'print(count31([1, 2, 3].iter()))\nprint(count31(Down { n: 4 }))\nlet w: any Iterator<str> = ["a"].iter()\nprint(count31(w))', "3\n4\n1",
     "fun count31<T>(it: any Iterator<T>) -> int {\n    var n = 0\n    for x in it { n += 1 }\n    return n\n}")
case("std_s_streams", 'let plain: any io.Read = io.from_str("a,b\\n1,2\\n")\nprint(rows32(plain))\nprint(rows32(io.short_reads(io.from_str("a,b\\n1,2\\n3,4\\n"), 1)))', "2\n3", """
fun rows32(r: any io.Read) -> int {
    var rd = csv.stream_reader(r)
    var n = 0
    while let Some(row) = rd.read_record().unwrap_or(None) { n += 1 }
    return n
}
""")
case("std_s_streams_of_two_traits", 'var s: any io.Read + io.Seek = io.from_str("hello")\nlet a = text33(s.read(2))\ns.seek(.Start(1)).expect("seek")\nlet b = text33(s.read(3))\nprint(a + " " + b)', "he ell", """
fun text33(r: Result<[uint8], IoError>) -> str { return bytes.to_str(r.expect("read")) }
""")

# --- printing (D903) -----------------------------------------------------------------------------

case("printed_with_format", 'let c: any Shape + Format = Circle { r: 1 }\nprint(c)\nprint(f"{c} {c:>4}")\nlet xs: [any Format] = [1, 2.5, "s", \'c\', true, Circle { r: 2 }]\n'
     'for x in xs { print(f"[{x}]") }\nprint(xs[0].format(""))\nprint(shown34(xs[0]) + shown34(xs[5]))',
     "Circle[1]\nCircle[1] Circle[1>4]\n[1]\n[2.5]\n[s]\n[c]\n[true]\n[Circle[2]]\n1\n1!Circle[2]!", 'fun shown34<T: Format>(x: T) -> str { return f"{x}!" }')

# the types that have a `format` nobody wrote (MYLA-2447): each value printed
# itself, then through an object, a table's `format` and a bound, by specs
# that fit it
VALUES44 = [("int", "-1234", ["", ">8", "+", "08", "x", "#010x"], "-1234|   -1234|-1234|-0001234|fffffb2e|0xfffffb2e"),
            ("int8", "-7i8", ["", "b", "03"], "-7|11111001|-07"),
            ("int16", "300i16", ["", "o"], "300|454"),
            ("int64", "-9223372036854775808i64", ["", "x"], "-9223372036854775808|8000000000000000"),
            ("uint8", "200u8", ["", "#x", "^7"], "200|0xc8|  200  "),
            ("uint16", "65535u16", ["", "X"], "65535|FFFF"),
            ("uint32", "4000000000u32", ["", "+"], "4000000000|+4000000000"),
            ("uint64", "18446744073709551615u64", ["", "x"], "18446744073709551615|ffffffffffffffff"),
            ("float", "2.125", ["", ".2", "+9.1", "*<7"], "2.125|2.12|     +2.1|2.125**"),
            ("float", "-0.0", ["", ".1"], "-0|-0.0"),
            ("float", "1.0 / zero44()", ["", "6", "06"], "inf|   inf|   inf"),
            ("float", "zero44() / zero44()", ["", "+"], "nan|nan"),
            ("float", "1e300", [""], "1e300"),
            ("float32", "0.1f32", ["", ".3", ">6"], "0.1|0.100|   0.1"),
            ("bool", "true", ["", ">6"], "true|  true"),
            ("char", "'λ'", ["", "^3", "-<2"], "λ| λ |λ-"),
            ("str", 'f"ab{1}"', ["", ">6", "λ^5"], "ab1|   ab1|λab1λ")]

for i, (t, value, specs, output) in enumerate(VALUES44):
    def holes(name: str) -> str:
        return "|".join(f"{{{name}:{s}}}" if s else f"{{{name}}}" for s in specs)
    case(f"the_text_of_{t}_{i}", f'let v: {t} = {value}\nlet o: any Format = v\nlet l: any Loud44_{i} + Format = v\nprint(v)\nprint(o)\n'
         f'print(f"{holes("v")}")\nprint(f"{holes("o")}")\nprint(f"{holes("l")}{{l.loud44_{i}()}}")\n'
         f"print([{', '.join(chr(34) + s + chr(34) for s in specs)}].map((s) => o.format(s) + by44_{i}(l, s) + by44_{i}(v, s)).join(\"|\"))",
         "\n".join([output.split("|")[0]] * 2 + [output] * 2 + [output + "!"] + ["|".join(x * 3 for x in output.split("|"))]),
         f"trait Loud44_{i} {{ fun loud44_{i}(self) -> str }}\nimpl Loud44_{i} for {t} {{ fun loud44_{i}(self) -> str {{ return \"!\" }} }}\n"
         f"fun by44_{i}<T: Format>(x: T, s: str) -> str {{ return x.format(s) }}" + ("\nfun zero44() -> float { return 0.0 }" if i == 10 else ""))

case("format_of_every_kind", """
var xs: [any Format] = [P45 { x: 1, y: 2 }, C45.Of(f"r{1}"), C45.No, W45 { v: 7 }, W45 { v: P45 { x: 3, y: 4 } }, L45 { of: [1, "s", C45.No] }]
for x in xs { print(f"{x}{x:4}") }
xs = [L45 { of: xs }, f"{xs[0]}"]
let one = xs[0]
print(f"{one:>}, {xs[1]:>8}")
let m: [str: any Format] = ["a": 1.5, "b": xs[1]]
print(m.keys().map((k) => f"{k}={m[k]:<8}|").join(""))
let t: (any Format, any Format) = (1u8, one)
let maybe: Option<any Format> = Some(t.0)
print(match maybe { Some(x) => f"{x:03}", None => "" } + f"{t.1}")
let f = () => f"{one}{xs[0]:^}"
xs.pop()
xs[0] = 'c'
print(f() + f"{xs[0]}")
print(made45(3))
print(f"{made45(4):>7}{made45(5)}")
let none: any Format = ""
print(f"[{none}{none:2}]")
""", """
<1,2><1,2:4>
of r1of r1[4]
nono[4]
~7~   7
~<3,4>~<3,4:4>
[1 s no][   1 s    no[4]]
[<1,2:>> of r1[>] no[>] ~7 ~<3,4:>> [1 s no[>]]],    <1,2>
a=1.5     |b=<1,2>   |
001[<1,2> of r1 no ~7 ~<3,4> [1 s no]]
[<1,2> of r1 no ~7 ~<3,4> [1 s no]][<1,2:^> of r1[^] no[^] ~7 ~<3,4:^> [1 s no[^]]]c
<3,3>
      4n5
[  ]
""", """
struct P45 { x: int, y: int }
impl Format for P45 { fun format(self, spec: str) -> str { return f"<{self.x},{self.y}{if spec == "" { "" } else { ":" + spec }}>" } }
enum C45 { Of(str), No }
impl Format for C45 {
    fun format(self, spec: str) -> str { return (match self { Of(s) => "of " + s, No => "no" }) + (if spec == "" { "" } else { "[" + spec + "]" }) }
}
struct W45<T> { v: T }
impl<T: Format> Format for W45<T> { fun format(self, spec: str) -> str { return "~" + self.v.format(spec) } }
struct L45 { of: [any Format] }
impl Format for L45 { fun format(self, spec: str) -> str { return "[" + self.of.map((x) => x.format(spec)).join(" ") + "]" } }
fun made45(n: int) -> any Format { return if n == 3 { P45 { x: n, y: n } } else if n == 4 { n } else { f"n{n}" } }
""")


# --- `become` on an object takes over what it is given (D945, MYLA-2492) --------------

# each kind of value inside, each made here or the caller's; arguments and
# results of every kind; a `become` of a method of its own, of a function, of
# an object inside and of a function value that came along
TAKES57 = """
struct Arg57 { a: int8, s: str, xs: [int] }
enum Kind57 { One(str), Two([int], any Takes57), None57 }
struct Holds57<T> { it: T, tag: str }
trait Takes57 {
    fun run(self, n: int, a: Arg57) -> Arg57
    fun mix(self, b: int8, f: float32, c: char, t: (str, bool)) -> str
    fun pick(self, n: int, o: Option<any Takes57>, e: any Takes57) -> Option<any Takes57>
    fun text(self, s: str) -> str
    fun tell(self, xs: [str])
    fun tally(self, xs: [str: int]) -> int64
    fun by(self, g: (int) -> str, n: int) -> str
    fun like(self, other: Self57) -> Kind57
    fun nine(self, a: int, b: str, c: int, d: int, e: str, f: int, g: int, h: str) -> str
}
typealias Self57 = Kind57
impl Takes57 for str {
    fun run(self, n: int, a: Arg57) -> Arg57 {
        if n == 0 { return Arg57 { a: a.a, s: self + a.s, xs: a.xs } }
        become (a.xs as any Takes57).run(n - 1, Arg57 { a: a.a - 1, s: a.s + "'", xs: a.xs })
    }
    fun mix(self, b: int8, f: float32, c: char, t: (str, bool)) -> str { return f"{self}{b} {f} {c} {t.0}{t.1}" }
    fun pick(self, n: int, o: Option<any Takes57>, e: any Takes57) -> Option<any Takes57> {
        if n == 0 { return Some(self) }
        match o {
            Some(x) => { become x.pick(n - 1, None, self + ",") }
            None => { become e.pick(n - 1, Some(self + ";"), e) }
        }
    }
    fun text(self, s: str) -> str { return self + s }
    fun tell(self, xs: [str]) {
        if xs.len() > 3 { return }
        print(self + xs.join(","))
        var more = xs
        more.push(self)
        become self.tell(more)
    }
    fun tally(self, xs: [str: int]) -> int64 { return if xs.contains(self) { xs[self] as int64 } else { 0i64 - xs.len() as int64 } }
    fun by(self, g: (int) -> str, n: int) -> str { become g(n) }
    fun like(self, other: Self57) -> Kind57 { return other }
    fun nine(self, a: int, b: str, c: int, d: int, e: str, f: int, g: int, h: str) -> str { become nine57(self, a, b, c, d, e, f, g, h) }
}
impl Takes57 for [int] {
    fun run(self, n: int, a: Arg57) -> Arg57 {
        defer { print(f"left {n} {a.s}") }
        for x in self { if x == n { become ("r" as any Takes57).run(0, a) } }
        become nth57(n).run(n - 1, Arg57 { a: a.a, s: a.s + f"{self.len()}", xs: self })
    }
    fun mix(self, b: int8, f: float32, c: char, t: (str, bool)) -> str { become (f"{self.len()}" as any Takes57).mix(b + 1, f, c, (t.0 + "t", !t.1)) }
    fun pick(self, n: int, o: Option<any Takes57>, e: any Takes57) -> Option<any Takes57> { return o }
    fun text(self, s: str) -> str { return self.map((x) => f"{x}" + s).join("") }
    fun tell(self, xs: [str]) { for x in self { print(f"{x}{xs.len()}") } }
    fun tally(self, xs: [str: int]) -> int64 {
        var t = 0i64
        for k in xs.keys() { t += xs[k] as int64 + self.len() as int64 }
        return t
    }
    fun by(self, g: (int) -> str, n: int) -> str { return g(self[n]) }
    fun like(self, other: Self57) -> Kind57 { return Kind57.Two(self, other) }
    fun nine(self, a: int, b: str, c: int, d: int, e: str, f: int, g: int, h: str) -> str { return f"{self.len()}" + b + e + h }
}
impl Takes57 for Kind57 {
    fun run(self, n: int, a: Arg57) -> Arg57 { return a }
    fun mix(self, b: int8, f: float32, c: char, t: (str, bool)) -> str { become t.0.mix(b, f * 2.0, 'k', t) }
    fun pick(self, n: int, o: Option<any Takes57>, e: any Takes57) -> Option<any Takes57> {
        if n == 0 { return o }
        match self {
            Two(xs, x) => { become x.pick(xs.len(), o, x) }
            _ => { become e.pick(n - 1, o, self) }
        }
    }
    fun text(self, s: str) -> str {
        match self {
            One(x) => { become text57(x, s + "1") }
            Two(xs, o) => { become o.text(s + f"{xs.len()}") }
            None57 => { return s }
        }
    }
    fun tell(self, xs: [str]) { print("kind") }
    fun tally(self, xs: [str: int]) -> int64 { return 1 }
    fun by(self, g: (int) -> str, n: int) -> str { become "b".by(g, n + 1) }
    fun like(self, other: Self57) -> Kind57 { return self }
    fun nine(self, a: int, b: str, c: int, d: int, e: str, f: int, g: int, h: str) -> str { become (b as any Takes57).nine(1, e, 2, 3, h, 4, 5, b) }
}
impl<T: Takes57> Takes57 for Holds57<T> {
    fun run(self, n: int, a: Arg57) -> Arg57 { become self.it.run(n, Arg57 { a: a.a, s: a.s + self.tag, xs: a.xs }) }
    fun mix(self, b: int8, f: float32, c: char, t: (str, bool)) -> str { become self.it.mix(b, f, c, t) }
    fun pick(self, n: int, o: Option<any Takes57>, e: any Takes57) -> Option<any Takes57> { become self.it.pick(n, o, e) }
    fun text(self, s: str) -> str { become self.it.text(s + self.tag) }
    fun tell(self, xs: [str]) { become self.it.tell([self.tag]) }
    fun tally(self, xs: [str: int]) -> int64 { become self.it.tally([self.tag: 9]) }
    fun by(self, g: (int) -> str, n: int) -> str { become self.it.by(g, n) }
    fun like(self, other: Self57) -> Kind57 { become self.it.like(Kind57.One(self.tag)) }
    fun nine(self, a: int, b: str, c: int, d: int, e: str, f: int, g: int, h: str) -> str { become self.it.nine(a, b, c, d, e, f, g, h) }
}
fun text57(o: any Takes57, s: str) -> str { become o.text(s) }
fun nine57(o: str, a: int, b: str, c: int, d: int, e: str, f: int, g: int, h: str) -> str { return f"{o}{a}{b}{c}{d}{e}{f}{g}{h}" }
fun nth57(n: int) -> any Takes57 {
    let made: [any Takes57] = [f"s{n}", [n, 1], Kind57.One(f"k{n}"), Kind57.Two([n], f"i{n}"), Kind57.None57, Holds57 { it: f"h{n}", tag: "t" },
                               Holds57 { it: Holds57 { it: [n], tag: "u" } as any Takes57, tag: "v" }, Holds57 { it: "o" as any Takes57, tag: "w" }]
    return made[n]
}
fun kind57(k: Kind57) -> str {
    return match k { One(x) => "one " + x, Two(xs, o) => f"two {xs.len()} " + o.text("!"), None57 => "none" }
}
fun go_run57(n: int) -> Arg57 { become nth57(n).run(3, Arg57 { a: 5, s: f"a{n}", xs: [n, 7] }) }
fun go_mix57(n: int) -> str { become nth57(n).mix(7, 1.5, 'c', (f"t{n}", true)) }
fun go_pick57(n: int) -> Option<any Takes57> { become nth57(n).pick(2, Some(nth57((n + 3) % 8)), nth57((n + 1) % 8)) }
fun go_text57(n: int) -> str { become nth57(n).text(f"!{n}") }
fun go_tell57(n: int) { become nth57(n).tell([f"x{n}"]) }
fun go_count57(n: int) -> int64 { become nth57(n).tally([f"s{n}": 4, "t": 2, f"h{n}": 3, "o": 8]) }
fun go_by57(n: int, g: (int) -> str) -> str { become nth57(n).by(g, 0) }
fun go_like57(n: int) -> Kind57 { become nth57(n).like(Kind57.One(f"l{n}")) }
fun go_nine57(n: int, b: str, c: int, d: int, e: str, f: int, g: int, h: str, i: int) -> str { become nth57(n).nine(n, b, c, d, e, f, g, h) }
"""
case("a_become_takes_every_kind", """
let kept = nth57(5)
for n in 0..8 {
    let r = go_run57(n)
    print(f"{r.a} {r.s} {r.xs.len()} " + go_mix57(n) + " " + (match go_pick57(n) { Some(o) => o.text("?"), None => "-" }))
    print(go_text57(n) + " " + text57(kept, f"{n}") + " " + kept.text("k"))
    print(kind57(go_like57(n)))
    let extra = f"e{n}"
    print(go_by57(n, (x) => extra + f"{x}") + " " + go_nine57(n, "b", 2, 3, f"e{n}", 5, 6, "h", 0))
}
for n in [0, 1, 4, 5, 6] { go_tell57(n) }
for n in [0, 1, 2, 5, 6] { print(go_count57(n)) }
""", """
left 2 a0'
4 a0'2 2 s07 1.5 c t0true i3?
s0!0 h50t h5kt
one l0
e00 s00b23e056h
left 3 a1
5 a12 2 28 1.5 c t1tfalse ?
1!11!1 h51t h5kt
two 2 l1!1
e11 2be1h
5 a2 2 t27 3 k t2true h5?
k2!21 h52t h5kt
one k2
e21 b1e223h45b
5 a3 2 t37 3 k t3true -
i3!31 h53t h5kt
two 1 i3!
e31 b1e323h45b
5 a4 2 t47 3 k t4true o?
!4 h54t h5kt
none
e41 b1e423h45b
left 2 a5t'
4 a5t'2 2 h57 1.5 c t5true h5,?
h5!5t h55t h5kt
one t
e50 h55b23e556h
left 3 a6vu
5 a6vu1 1 18 1.5 c t6tfalse 1?1?
6!6vu h56t h5kt
two 1 u!1
e66 1be6h
left 2 a7w'
4 a7w'2 2 o7 1.5 c t7true o,?
o!7w h57t h5kt
one w
e70 o7b23e756h
s0x0
s0x0,s0
s0x0,s0,s0
11
11
kind
h5t
h5t,h5
h5t,h5,h5
61
4
25
1
-1
10
""", TAKES57)
case("a_become_of_a_bound_s_method", """
let c = Circle { r: 1 }
print(last58(c, 3) + last58(Square { side: 2, tag: f"q{1}" }, 2) + last58(c as any Shape, 1))
print(put58([f"p{1}"], 2, Square { side: 1, tag: f"w{1}" }, f"s{2}") + put58("z", 1, Square { side: 1, tag: "x" }, "y") + c.name())
print(own58([Square { side: 2, tag: f"o{1}" }]) + own58([c]))
print(f"{c} {c:3} " + shown58(c, "a") + shown58(5, ">3") + shown58(c as any Format, "b"))
let xs: [any Puts58] = [[f"p{1}"], "z"]
print(xs[0].shut(Square { side: 1, tag: "m" }, "n") + xs[1].shut(Square { side: 1, tag: "m" }, "n"))
""", """
circlesquare q1circle
p1square w1++s2--zx+y-circle
square o1circle
Circle[1] Circle[13] Circle[1a]  5Circle[1b]
p1square mnzmn
""", """
trait Puts58 { fun shut(self, q: Square, s: str) -> str }
impl Puts58 for [str] { fun shut(self, q: Square, s: str) -> str { return self.join("") + q.name() + s } }
impl Puts58 for str { fun shut(self, q: Square, s: str) -> str { return self + q.tag + s } }
fun last58<T: Shape>(s: T, n: int) -> str {
    if n == 0 { become s.name() }
    become last58(s, n - 1)
}
fun put58<T: Puts58>(x: T, n: int, q: Square, s: str) -> str {
    if n == 0 { become x.shut(q, s) }
    become put58(x, n - 1, Square { side: 0, tag: q.tag + "+" }, s + "-")
}
fun own58<T: Shape>(xs: [T]) -> str {
    let x = xs[0]
    become x.name()
}
fun shown58<T: Format>(x: T, s: str) -> str { become x.format(s) }
""")
case("a_return_of_a_call_in_a_second_entry", """
for n in 0..4 { print(go60(n)) }
""", "x0-0y0 t0 2\nt1! x1-t1!y1\nx2-2y2 t2 2\n7 8 9", """
struct Pair60 { s: str, xs: [int] }
trait Ends60 { fun end(self, n: int, by: str) -> str }
fun parts60(s: str, xs: [int], by: str) -> str { return f"x{xs[0]}-{xs[0]}y{xs[0]}" + " " + s + f" {xs.len()}" + by }
fun whole60(p: Pair60, by: str) -> str { return parts60(p.s, p.xs, by) }
fun text60(s: str, by: str) -> str { return f"{s}! x{by.len() - 1}-{s}!y1" }
fun list60(xs: [int], by: str) -> str { return xs.map((x) => f"{x}").join(" ") + by }
impl Ends60 for Pair60 {
    // each call's arguments are of the object, which goes as the method does
    fun end(self, n: int, by: str) -> str { if n == 0 { return parts60(self.s, self.xs, by) }
        return whole60(self, by) }
}
impl Ends60 for str { fun end(self, n: int, by: str) -> str { return text60(self, "bc") } }
impl Ends60 for [int] { fun end(self, n: int, by: str) -> str { return list60(self, by) } }
fun made60(n: int) -> any Ends60 {
    if n == 1 { return f"t{n}" }
    if n == 3 { return [7, 8, 9] }
    return Pair60 { s: f"t{n}", xs: [n, n] }
}
fun go60(n: int) -> str {
    let o = made60(n)
    become o.end(n, "" + "")
}
""")
case("a_become_of_format", """
for n in 0..7 { print(made59(n, if n == 1 { ".1" } else { ">6" }) + "|") }
""", """
o0>6|
1.2|
     2|
     c|
  true|
    s5|
     7|
""", """
struct Own59 { s: str }
impl Format for Own59 { fun format(self, spec: str) -> str { return self.s + spec } }
fun made59(n: int, s: str) -> str {
    let xs: [any Format] = [Own59 { s: f"o{n}" }, 1.25, n, 'c', true, f"s{n}", 7u8]
    become xs[n].format(s + "")
}
""")

class TraitObjects(unittest.TestCase):
    def held(self, cases: list, runners: list) -> None:
        """Every runner prints what is written for each of the cases."""
        names = [name for name, _, _, _ in cases]
        want = {name: output for name, _, _, output in cases}
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, driver(PRELUDE, [(decls, body) for _, decls, body, _ in cases]), "objects.my")
            checked = subprocess.run([selfhost_tool("main"), "check", path, "--stdlib", STDLIB_ROOT], capture_output=True, text=True)
            self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)
            results = run_all(path, len(names), runners)

        def as_written(name: str, outs: dict[str, str]) -> str | None:
            return None if next(iter(outs.values())) == want[name] else f"expected {want[name]!r}"
        check(self, names, results, {}, as_written)

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_each_rule(self) -> None:
        self.held(CASES, RUNNERS)


TASKS = """
import std.task as task

trait Counter {
    fun add(var self, n: int)
    fun value(self) -> int
}
struct Bag { items: [int] }
impl Counter for Bag {
    fun add(var self, n: int) { self.items.push(n) }
    fun value(self) -> int {
        var t = 0
        for x in self.items { t += x }
        return t
    }
}
struct Pair { a: any Counter, b: any Counter }
impl Counter for Pair {
    fun add(var self, n: int) { self.b.add(n) }
    fun value(self) -> int { return 100 * self.a.value() + self.b.value() }
}

async fun grown(c: any Counter, n: int) -> any Counter {
    var d = c
    for i in 0..n {
        d.add(1)
        await task.yield()
    }
    return d
}

actor Keeper {
    c: any Counter
}
impl Keeper {
    fun add(var self, n: int) -> int {
        self.c.add(n)
        return self.c.value()
    }
    fun taken(self) -> any Counter { return self.c }
}

async fun main() {
    let one: any Counter = Bag { items: [1] }
    let both: any Counter = Pair { a: one, b: one }
    async let x = grown(one, 3)
    async let y = grown(both, 5)
    let inline = await grown(both, 1)
    print(f"{(await x).value()} {(await y).value()} {inline.value()} {one.value()} {both.value()}")
    let k = Keeper { c: both }
    print(await k.add(7))
    var got = await k.taken()
    got.add(1)
    print(f"{got.value()} {(await k.taken()).value()} {both.value()}")
}
"""

# objects that print, made in one task and printed in another (MYLA-2447)
PRINTED_IN_TASKS = """
import std.task as task

struct Row { cells: [any Format], name: str }
impl Format for Row {
    fun format(self, spec: str) -> str { return self.name + self.cells.map((c) => c.format(spec)).join(",") }
}

async fun framed(x: any Format, n: int) -> any Format {
    var cells: [any Format] = [x]
    for i in 0..n {
        cells.push(f"{x:>4}{i}")
        await task.yield()
    }
    return Row { cells: cells, name: f"row{n}:" }
}

actor Log { lines: [any Format] }
impl Log {
    fun add(var self, x: any Format) -> int {
        self.lines.push(x)
        return self.lines.len()
    }
    fun text(self) -> str { return self.lines.map((l) => f"[{l:>3}]").join("") }
    fun all(self) -> [any Format] { return self.lines }
}

async fun main() {
    async let a = framed(1.5f32, 2)
    async let b = framed(f"s{1}", 1)
    async let c = framed('c', 0)
    let (x, y, z) = (await a, await b, await c)
    print(f"{x} {y} {z}")
    let log = Log { lines: [] }
    for v in [x, y, z, 7u8] { print(await log.add(v)) }
    print(await log.text())
    print((await log.all())[3])
}
"""


# a state machine whose next state is a new object at each step, of each kind
# in turn, and a value handed over to a bound's method
FLAT = """
trait State {
    fun step(self, n: int, seen: str, last: [int], p: Point) -> str
    fun size(self) -> int
}
struct Point { x: int, tag: str }
struct Word { text: str }
struct Space { at: int, xs: [int] }
enum Gate { Open(str), Shut }
struct Around { inner: any State }
// the next state, a new object at each step, of each kind in turn
fun after(n: int, s: str) -> any State {
    match n % 7 {
        0 => { return Word { text: f"w{n % 10}" } }
        1 => { return Space { at: n, xs: [n, 1] } }
        2 => { return Gate.Open(s) }
        3 => { return Gate.Shut }
        4 => { return n }
        5 => { return f"s{n % 10}" }
        _ => { return Around { inner: Word { text: s } } }
    }
}
impl State for Word {
    fun step(self, n: int, seen: str, last: [int], p: Point) -> str {
        if n == 0 { return self.text + seen + f"{last.len()}{p.x}{p.tag}" }
        let next = after(n - 1, self.text)
        become next.step(n - 1, self.text, [n], Point { x: p.x + 1, tag: seen })
    }
    fun size(self) -> int { return self.text.len() }
}
impl State for Space {
    fun step(self, n: int, seen: str, last: [int], p: Point) -> str {
        if n == 0 { return seen + f"{self.at}{self.xs.len()}{p.x}" }
        become after(n - 1, seen).step(n - 1, f"{self.at % 10}", self.xs, p)
    }
    fun size(self) -> int { return self.at }
}
impl State for Gate {
    fun step(self, n: int, seen: str, last: [int], p: Point) -> str {
        if n == 0 { return seen }
        match self {
            Open(s) => { become through(after(n - 1, s), n - 1, s, last, p) }
            Shut => { become after(n - 1, "x").step(n - 1, seen, last, p) }
        }
    }
    fun size(self) -> int { return 1 }
}
impl State for int {
    fun step(self, n: int, seen: str, last: [int], p: Point) -> str {
        if n == 0 { return f"{self}" + seen }
        become after(n - 1, seen).step(n - 1, seen, [self], Point { x: p.x, tag: "i" })
    }
    fun size(self) -> int { return self }
}
impl State for str {
    fun step(self, n: int, seen: str, last: [int], p: Point) -> str {
        if n == 0 { return self + seen }
        become after(n - 1, self).step(n - 1, self, last, p)
    }
    fun size(self) -> int { return self.len() }
}
impl State for Around {
    fun step(self, n: int, seen: str, last: [int], p: Point) -> str {
        // an object inside this one, which goes with it
        become self.inner.step(n, seen, last, p)
    }
    fun size(self) -> int { return self.inner.size() }
}
fun through(s: any State, n: int, seen: str, last: [int], p: Point) -> str {
    become s.step(n, seen, last, p)
}
// by a bound, a value handed over at each step (MYLA-2476)
fun bounded<T: State>(s: T, n: int) -> int {
    if n == 0 { become s.size() }
    become bounded(s, n - 1)
}
fun main() {
    print(after(3, "a").step(LEVELS, "b", [], Point { x: 0, tag: "c" }))
    print(bounded(Word { text: "four" }, LEVELS) + bounded(f"s{1}", LEVELS) + bounded(after(6, "abc"), LEVELS))
}
"""


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class Programs(unittest.TestCase):
    def fails(self, source: str, printed: str, error: str, at: str) -> None:
        """`source` prints `printed`, then ends with `error` at `at`; the
        interpreter shows the line as well."""
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, source)
            (out, err, code), native = selfhost_run(path), build_and_run_full(check_file(path))
        self.assertEqual((out, ending(code, err)), (native[0], ending(native[2], native[1])))
        self.assertEqual((out, code), (printed, 1))
        self.assertIn(error, err)
        self.assertIn(at, err)

    def test_tasks_and_actors_get_copies(self) -> None:
        """D900: what a task or an actor's method gets is its own."""
        self.assertEqual(run_source_both_now(TASKS), ("4 106 102 1 101\n108\n109 108 101\n", "", 0))

    def test_a_format_written_for_a_built_in_type(self) -> None:
        """A number's hole is the language's, whatever `impl Format for int`
        says, and `x.format(spec)` calls the impl: of the value and of an
        object alike (MYLA-2447). A builder prints by its impl alone."""
        source = """
impl Format for int { fun format(self, spec: str) -> str { return "mine:" + spec } }
impl Format for StringBuilder { fun format(self, spec: str) -> str { return self.build() + ":" + spec } }
fun hole<T: Format>(x: T) -> str { return f"{x:7}" }
fun main() {
    let o: any Format = 5
    print(5)
    print(o)
    print(f"{o}{o:3} {5}{5:3} {o.format("x")} {5.format("x")} {o.format("")}")
    var made = StringBuilder()
    made.append("s")
    let b: any Format = made
    print(b)
    print(f"{b:2} {b.format("3")} {hole(made)} {hole(5)}{hole(o)}")
}
"""
        self.assertEqual(run_source_both_now(source), ("5\n5\n5  5 5  5 mine:x mine:x mine:\ns:\ns:2 s:3 s:7       5      5\n", "", 0))

    def test_a_task_s_objects_print(self) -> None:
        """MYLA-2447: an object with `Format` in a task's hands and an actor's."""
        self.assertEqual(run_source_both_now(PRINTED_IN_TASKS), (
            "row2:1.5, 1.50, 1.51 row1:s1,  s10 row0:c\n1\n2\n3\n4\n"
            "[row2:1.5, 1.50, 1.51][row1: s1,  s10][row0:  c][  7]\n7\n", "", 0))

    def test_a_spec_that_doesn_t_fit(self) -> None:
        """`o.format(spec)`: a spec that the type inside can't take is the
        caller's mistake, at the call, as for a bound (D183); a hole's is
        ignored, as a hole's of a type parameter is."""
        for made, spec, why in [("5", ".2", "the format spec '.2' needs a float, found 'int32'"),
                                ("5i8", "#3", "the format spec '#3' needs a kind: x, X, b or o, found 'int8'"),
                                ("1.5f32", "x", "the format spec 'x' needs an integer, found 'float32'"),
                                ("true", "+", "the format spec '+' needs a number, found 'bool'"),
                                ("'c'", "zz", "invalid format spec 'zz'"),
                                ('f"s{1}"', "03", "the format spec '03' needs a number, found 'str'")]:
            for how in ("return", "become"):
                with self.subTest(made=made, how=how):
                    source = ("struct Own { n: int }\nimpl Format for Own { fun format(self, spec: str) -> str { return f\"{self.n}{spec}\" } }\n"
                              f"fun shown(o: any Format, s: str) -> str {{\n    {how} o.format(s)\n}}\n"
                              f"fun main() {{\n    let s = \"{spec}\"\n    print(shown(Own {{ n: 1 }}, s))\n    let o: any Format = {made}\n"
                              "    print(shown(o, \"4\"))\n    print(shown(o, s))\n}\n")
                    shown = {"5": "   5", "5i8": "   5", "1.5f32": " 1.5", "true": "true", "'c'": "c   ", 'f"s{1}"': "s1  "}[made]
                    self.fails(source, f"1{spec}\n{shown}\n", "runtime error: " + why, "main.my:4:20")
        # (a bound's `format` with `become`, which only a `T` of the program's had)
        self.fails("fun by<T: Format>(x: T, s: str) -> str { become x.format(s) }\nfun main() {\n    let t = f\"x{1}\"\n"
                   '    print(by(5, ">3") + by(t, "4") + by(1.5, ".2") + t)\n    print(by(5, ".2"))\n}\n',
                   "  5x1  1.50x1\n", "runtime error: the format spec '.2' needs a float, found 'int32'", "main.my:1:57")
        self.assertEqual(run_source_both_now('fun main() {\n    let xs: [any Format] = [5, "s", 1.5]\n    for x in xs { print(f"{x:.2}|{x:x}") }\n}\n'),
                         ("5|5\ns|s\n1.50|1.5\n", "", 0))

    def test_an_error_in_a_method_is_where_it_stands(self) -> None:
        source = ("trait Heads {\n    fun head(self) -> int\n}\n"
                  "impl Heads for [int] {\n    fun head(self) -> int { return self[0] }\n}\n"
                  "fun main() {\n    let none: [int] = []\n    let xs: [any Heads] = [[1], none]\n    for x in xs { print(x.head()) }\n}\n")
        self.fails(source, "1\n", "runtime error: list index 0 out of bounds (len 0)", "main.my:5:40")

    def test_an_index_past_the_end_before_the_call(self) -> None:
        source = ("trait Adds {\n    fun add(var self, n: int)\n}\n"
                  "impl Adds for int {\n    fun add(var self, n: int) { self = self + n }\n}\n"
                  "fun main() {\n    var xs: [any Adds] = [1]\n    xs[1].add(2)\n}\n")
        self.fails(source, "", "runtime error: list index 1 out of bounds (len 1)", "main.my:9:7")

    def test_a_module_s_trait(self) -> None:
        """An object of another module's trait, by the module's name and by
        its own, and one that crosses the modules (D898)."""
        with tempfile.TemporaryDirectory() as tmp:
            write_program(tmp, "pub trait Area {\n    fun area(self) -> int\n}\n"
                               "pub struct Dot { n: int }\n"
                               "impl Area for Dot {\n    fun area(self) -> int { return self.n }\n}\n"
                               "pub fun sum(xs: [any Area]) -> int {\n    var t = 0\n    for x in xs { t += x.area() }\n    return t\n}\n"
                               "pub fun dot() -> any Area { return Dot { n: 1 } }\n", "shapes.my")
            path = write_program(tmp, "import .shapes as shapes\nfrom .shapes import Area\n"
                                      "struct Mine { n: int }\n"
                                      "impl Area for Mine {\n    fun area(self) -> int { return self.n }\n}\n"
                                      "fun main() {\n    let a: any shapes.Area = Mine { n: 5 }\n    let b: any Area = shapes.dot()\n"
                                      "    print(shapes.sum([a, b, Mine { n: 10 }]))\n}\n")
            self.assertEqual(run_file_both_now(path), ("16\n", "", 0))

    def test_nested_without_bound(self) -> None:
        """A chain of objects deeper than any stack is copied, handed to
        tasks and released (MYLA-2445)."""
        source = ("import std.task as task\ntrait Link {\n    fun depth(self) -> int\n    fun top(var self, n: int)\n    fun next(self) -> Option<any Link>\n}\n"
                  "struct End { n: int }\nstruct One { to: any Link, n: int, s: str }\nstruct Many { to: [any Link], n: int }\n"
                  "impl Link for End {\n    fun depth(self) -> int { return self.n }\n    fun top(var self, n: int) { self.n = n }\n"
                  "    fun next(self) -> Option<any Link> { return None }\n}\n"
                  "impl Link for One {\n    fun depth(self) -> int { return self.n }\n    fun top(var self, n: int) { self.n = n }\n"
                  "    fun next(self) -> Option<any Link> { return Some(self.to) }\n}\n"
                  "impl Link for Many {\n    fun depth(self) -> int { return self.n }\n    fun top(var self, n: int) { self.n = n }\n"
                  "    fun next(self) -> Option<any Link> { return Some(self.to[0]) }\n}\n"
                  "fun walked(c: any Link) -> int {\n    var x = c\n    var k = 0\n    while let Some(y) = x.next() {\n        x = y\n        k += 1\n    }\n    return k\n}\n"
                  "async fun turned(c: any Link) -> any Link {\n    var d = c\n    d.top(-1)\n    await task.yield()\n    return d\n}\n"
                  "async fun main() {\n    var c: any Link = End { n: 0 }\n"
                  "    for i in 0..200000 { c = if i % 2 == 0 { One { to: c, n: i, s: \"s\" } } else { Many { to: [c], n: i } } }\n"
                  "    async let a = turned(c)\n    async let b = turned(c)\n    let x = await a\n    let y = await b\n"
                  "    print(f\"{walked(c)} {walked(x)} {walked(y)} {c.depth()} {x.depth()}\")\n}\n")
        self.assertEqual(run_source_both_now(source), ("200000 200000 200000 199999 -1\n", "", 0))

    def test_types_without_end(self) -> None:
        """A method that makes an object of a larger type each time: the
        interpreter runs it, and a build says that it never ends (H5)."""
        source = ("trait V {\n    fun v(self, n: int) -> int\n}\nstruct B<T> { x: T }\n"
                  "impl V for int {\n    fun v(self, n: int) -> int { return n }\n}\n"
                  "impl<T: V> V for B<T> {\n    fun v(self, n: int) -> int {\n        if n == 3 { return self.x.v(n) }\n"
                  "        let o: any V = B { x: self }\n        return o.v(n + 1)\n    }\n}\n"
                  "fun main() {\n    let o: any V = B { x: 1 }\n    print(o.v(0))\n}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, source)
            self.assertEqual(selfhost_run(path), ("3\n", "", 0))
            with self.assertRaisesRegex(RuntimeError, "the instances of 'B.v' nest without end"):
                build_and_run_full(check_file(path))

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_the_method_tables(self) -> None:
        """One table a type: a trait at one place in all of them, a method
        itself where it takes what the call passes, else its adapter (D905)."""
        source = ("trait A {\n    fun a(self) -> int\n}\ntrait B {\n    fun b(self) -> int\n    fun c(var self, s: str)\n}\n"
                  "struct One { n: int }\nstruct Two { s: [str] }\n"
                  "impl A for One {\n    fun a(self) -> int { return self.n }\n}\n"
                  "impl A for Two {\n    fun a(self) -> int { return self.s.len() }\n}\nimpl A for int {\n    fun a(self) -> int { return self }\n}\n"
                  "impl B for Two {\n    fun b(self) -> int { return 2 }\n    fun c(var self, s: str) { self.s.push(s) }\n}\n"
                  "fun main() {\n    let x: any A = One { n: 1 }\n    let y: any B = Two { s: [] }\n    var z: any A + B = Two { s: [] }\n"
                  "    let w: any A = 5\n    z.c(\"\")\n    print(x.a() + y.b() + z.b() + z.a() + w.a())\n}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, source)
            asm = subprocess.run([selfhost_tool("gen_main"), path, STDLIB_ROOT], capture_output=True, text=True, check=True).stdout
        tables = {}
        for m in re.finditer(r"^myla___object_(\S+)_table:\n((?:\t\.quad \S+\n)+)", asm, re.M):
            tables[m[1]] = [w.split()[1].removeprefix("myla_") for w in m[2].splitlines()]
        plain = ["std$rt$free", "0", "0", "__sb_clone"]
        self.assertEqual(tables, {
            "One": [*plain, "One.a"],
            "Two": ["__object_Two_env_drop", "0", "0", "__object_Two_copy", "Two.a", "Two.b", "Two.c"],
            ".i32": [*plain, "__object_.i32.a"]})
        self.assertEqual(run_source_both_now(source), ("11\n", "", 0))

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_the_entries_of_async_methods(self) -> None:
        """An async method's entry makes its frame: the method's own frame
        maker, or a function that loads a word, or lets go of the value a
        `var self` method takes along; one more word moves that back. Without
        tasks each is the method (MYLA-2490)."""
        source = ("async fun nothing() {}\ntrait A {\n    async fun at(self) -> int\n    async fun go(var self) -> int\n    fun now(self) -> int\n}\n"
                  "trait B {\n    async fun size(self) -> int\n}\nstruct One { n: int }\nstruct Two { s: [str] }\n"
                  "impl A for One {\n    async fun at(self) -> int { return self.n }\n    async fun go(var self) -> int { return 1 }\n    fun now(self) -> int { return 1 }\n}\n"
                  "impl A for Two {\n    async fun at(self) -> int { return self.s.len() }\n    async fun go(var self) -> int { return 2 }\n    fun now(self) -> int { return 2 }\n}\n"
                  "impl B for int { async fun size(self) -> int { return self } }\nimpl B for One { async fun size(self) -> int { return 9 } }\n"
                  "async fun main() {\n    var x: any A = One { n: 1 }\n    var y: any A = Two { s: [] }\n    let z: any B = 5\n    let w: any B = One { n: 1 }\n"
                  "    let n = await x.at() + await y.at() + await z.size() + await w.size()MOVED\n    CHILD\n    print(n)\n}\n")
        moved = " + await x.go() + await y.go()"
        child = "async let q = nothing()\n    await q"
        plain, two = ["std$rt$free_tasks", "std$rt$dclone_cell", "std$rt$deep_str"], ["__object_Two_env_drop", "__object_Two_env_clone", "__object_Two_env_deep"]
        for more, tasks, want, said in [
                (moved, child, {"One": [*plain, "__sb_clone", "One.at__new", "One.go__new", "One.now", "One.size__new", "__object_One_back"],
                                "Two": [*two, "__object_Two_copy", "Two.at__new", "__object_Two.go", "Two.now", "0", "__object_Two_back"],
                                ".i32": [*plain, "__sb_clone", "0", "0", "0", "__object_.i32.size"]}, "18\n"),
                ("", child, {"One": [*plain, "0", "One.at__new", "One.go__new", "One.now", "One.size__new"],
                             "Two": [*two, "0", "Two.at__new", "__object_Two.go", "Two.now"],
                             ".i32": [*plain, "0", "0", "0", "0", "__object_.i32.size"]}, "15\n"),
                (moved, "", {"One": ["std$rt$free", "0", "0", "__sb_clone", "One.at", "One.go", "One.now", "One.size"],
                             "Two": [two[0], "0", "0", "__object_Two_copy", "Two.at", "Two.go", "Two.now"],
                             ".i32": ["std$rt$free", "0", "0", "__sb_clone", "0", "0", "0", "__object_.i32.size"]}, "18\n")]:
            with self.subTest(more=more, tasks=tasks), tempfile.TemporaryDirectory() as tmp:
                path = write_program(tmp, source.replace("MOVED", more).replace("CHILD", tasks))
                asm = subprocess.run([selfhost_tool("gen_main"), path, STDLIB_ROOT], capture_output=True, text=True, check=True).stdout
                tables = {m[1]: [w.split()[1].removeprefix("myla_") for w in m[2].splitlines()]
                          for m in re.finditer(r"^myla___object_(\S+)_table:\n((?:\t\.quad \S+\n)+)", asm, re.M)}
                self.assertEqual(tables, want)
                self.assertEqual(run_file_both_now(path), (said, "", 0))

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_the_second_entries(self) -> None:
        """A method that some `become` calls on an object has a second entry
        in every table (D945), whether the type became an object before the
        `become` was met or after; no other method has one."""
        source = ("trait A {\n    fun a(self, s: str) -> str\n    fun b(self) -> int\n}\ntrait C {\n    fun c(self) -> int\n}\n"
                  "struct One { n: int }\nstruct Two { s: [str] }\n"
                  "impl A for One {\n    fun a(self, s: str) -> str { return s }\n    fun b(self) -> int { return 1 }\n}\n"
                  "impl A for Two {\n    fun a(self, s: str) -> str { return s + self.s[0] }\n    fun b(self) -> int { return 2 }\n}\n"
                  "impl C for Two {\n    fun c(self) -> int { return 3 }\n}\n"
                  "fun last(o: any A) -> str { HOW o.a(\"x\") }\nfun late() -> any A { return One { n: 1 } }\n"
                  "fun main() {\n    let y: any C + A = Two { s: [\"y\"] }\n    print(last(y) + last(late()) + f\"{y.b()}{y.c()}\")\n}\n")
        for how, second in (("return", []), ("become", ["a$taken"])):
            with tempfile.TemporaryDirectory() as tmp:
                path = write_program(tmp, source.replace("HOW", how))
                asm = subprocess.run([selfhost_tool("gen_main"), path, STDLIB_ROOT], capture_output=True, text=True, check=True).stdout
            tables = {}
            for m in re.finditer(r"^myla___object_(\S+)_table:\n((?:\t\.quad \S+\n)+)", asm, re.M):
                tables[m[1]] = sorted(w for w in (x.split()[1].removeprefix("myla_") for x in m[2].splitlines()[4:]) if w != "0")
            self.assertEqual(tables, {"One": sorted(["One.a", "One.b", *("One." + x for x in second)]),
                                      "Two": sorted(["Two.a", "Two.b", "Two.c", *("Two." + x for x in second)])})
            self.assertEqual("$taken" in asm, bool(second))
            self.assertEqual(run_source_both_now(source.replace("HOW", how)), ("xyx23\n", "", 0))

    def test_become_keeps_the_stack_flat(self) -> None:
        """`become` on an object made at each step, with arguments made there
        too, and of a bound's method on a value handed over (MYLA-2492,
        MYLA-2476), on the default stack."""
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, FLAT.replace("LEVELS", "200000"))
            self.assertEqual(selfhost_run(path), ("w01257142i\n9\n", "", 0))
            path = write_program(tmp, FLAT.replace("LEVELS", "10000000"))
            for checked in (False, True):
                self.assertEqual(build_and_run_full(check_file(path), checked=checked), ("w0122857142i\n9\n", "", 0))

    def test_an_instance_with_too_many_words(self) -> None:
        """`become` of a bound's method on a value of more words than the
        function received: `check` takes it, `build` refuses the instance as
        it does a function's (MYLA-272), and the interpreter runs it."""
        source = ("trait Runs {\n    fun run(self, n: int) -> int\n}\n"
                  "struct Big { a: int, b: int, c: int, d: int, e: int, f: int }\nstruct Small { a: int }\n"
                  "impl Runs for Big {\n    fun run(self, n: int) -> int { return self.f + n }\n}\n"
                  "impl Runs for Small {\n    fun run(self, n: int) -> int { return self.a + n }\n}\n"
                  "fun start<T: Runs>(x: T) -> int { become x.run(1) }\n"
                  "fun main() {\n    print(start(Small { a: 1 }))\n    BIG\n}\n")
        self.assertEqual(run_source_both_now(source.replace("BIG", "")), ("2\n", "", 0))
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, source.replace("BIG", "print(start(Big { a: 1, b: 2, c: 3, d: 4, e: 5, f: 6 }))"))
            self.assertEqual(selfhost_run(path), ("2\n7\n", "", 0))
            built = subprocess.run([selfhost_tool("main"), "build", path, "-o", os.path.join(tmp, "prog"), "--stdlib", STDLIB_ROOT], capture_output=True, text=True)
        self.assertEqual(built.returncode, 1)
        self.assertEqual(built.stderr.count("error"), 1, built.stderr)
        self.assertIn("type error: 'become' passes 7 argument words, 1 of them on the stack, but 'start' received 0 there", built.stderr)
        self.assertIn("in 'start' with T = Big", built.stderr)

    def test_a_method_that_got_its_object_as_one_word(self) -> None:
        """A bound's `become` hands `Wide.run` seven words, enough for its own
        `become`; one on an object hands it the object's one, and it passes
        its eight on in a cell. What it is given on an object needs no more
        room either (MYLA-2527)."""
        source = ("trait Runs {\n    fun run(self, n: int) -> int\n    fun step(self, n: int, c: Context) -> str\n}\n"
                  "struct Context { a: int, b: str, c: [int], d: int, e: int }\n"
                  "struct Wide { a: int, b: int, c: int, d: int, e: int, f: int, g: int }\n"
                  "impl Wide {\n    fun sum(self, n: int) -> int { return self.a + self.g + n }\n}\n"
                  "impl Runs for Wide {\n    fun run(self, n: int) -> int { become self.sum(n) }\n"
                  "    fun step(self, n: int, c: Context) -> str {\n        if n == 0 { return c.b + f\"{c.a} {c.c.len()} {c.e}\" }\n"
                  "        let o: any Runs = n\n        become o.step(n - 1, Context { a: c.a + 1, b: c.b + \"\", c: c.c, d: c.d, e: n })\n    }\n}\n"
                  "impl Runs for int {\n    fun run(self, n: int) -> int { return n }\n"
                  "    fun step(self, n: int, c: Context) -> str {\n        if n == 0 { return c.b }\n"
                  "        let o: any Runs = Wide { a: 1, b: 2, c: 3, d: 4, e: 5, f: 6, g: 7 }\n        become o.step(n - 1, c)\n    }\n}\n"
                  "fun last<T: Runs>(x: T, n: int) -> int {\n    if n == 0 { become x.run(1) }\n    become last(x, n - 1)\n}\n"
                  "fun main() {\n    let w = Wide { a: 1, b: 2, c: 3, d: 4, e: 5, f: 6, g: 7 }\n    print(last(w, 3))\n"
                  "    print(last(w as any Runs, 3))\n    let c = Context { a: 0, b: f\"b{1}\", c: [1, 2], d: 0, e: 0 }\n    print((w as any Runs).step(100000, c))\n}\n")
        self.assertEqual(run_source_both_now(source), ("9\n9\nb150000 2 2\n", "", 0))

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_the_tables_of_format(self) -> None:
        """The `format` of a type that has none written is made for the types
        that become such an object, and no other; what a spec needs is asked
        only by a program that calls `format` itself (MYLA-2447)."""
        source = ("struct Own { n: int }\nimpl Format for Own { fun format(self, spec: str) -> str { return spec } }\n"
                  "trait Mark { fun mark(self) -> int }\nimpl Mark for bool { fun mark(self) -> int { return 1 } }\n"
                  "fun main() {\n    let xs: [any Format] = [Own { n: 1 }, 5, \"s\"]\n    for x in xs { print(x) }\n"
                  "    let m: any Mark = true\n    print(m.mark())\n    CALL\n}\n")
        for call, misfits in [("", []), ('print(xs[1].format(">3"))', ["__object_fits", "__object_.i32_misfit", "__object_.str_misfit"])]:
            with tempfile.TemporaryDirectory() as tmp:
                path = write_program(tmp, source.replace("CALL", call))
                asm = subprocess.run([selfhost_tool("gen_main"), path, STDLIB_ROOT], capture_output=True, text=True, check=True).stdout
            last = {}
            for m in re.finditer(r"^myla___object_(\S+)_table:\n((?:\t\.quad \S+\n)+)", asm, re.M):
                last[m[1]] = [w.split()[1].removeprefix("myla_") for w in m[2].splitlines()][4:]
            for t in last:
                last[t] = [w for w in last[t] if w != "0"]
            want = {"Own": ["Own.format"], ".i32": ["__object_.i32_format"], ".str": ["__object_.str_format"]}
            for t, misfit in zip(want, misfits):
                want[t] += [*want[t], misfit]
            self.assertEqual({t: sorted(ws) for t, ws in last.items()}, {**{t: sorted(ws) for t, ws in want.items()}, ".bool": ["__object_.bool.mark"]})
            self.assertEqual("spec_misfit:" in asm, bool(misfits))

    def test_a_case_s_arguments(self) -> None:
        """`#test` cases give and nest objects as a call does."""
        source = ("trait Named {\n    fun name(self) -> str\n}\n"
                  "struct Cat { n: int }\nstruct Room { who: [any Named] }\n"
                  'impl Named for Cat {\n    fun name(self) -> str { return f"cat {self.n}" }\n}\n'
                  '#test(Cat { n: 1 })["cat 1"]\n#test(Cat { n: 2 })["dog"]\nfun name_of(x: any Named) -> str { return x.name() }\n'
                  '#test(Room { who: [Cat { n: 1 }, Cat { n: 2 }] })["cat 1cat 2"]\n'
                  'fun names(r: Room) -> str { return r.who.map((w) => w.name()).join("") }\n')
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, source)
            for how in ([], ["--native"]):
                with self.subTest(how=how):
                    proc = subprocess.run([selfhost_tool("main"), "test", path, *how, "--stdlib", STDLIB_ROOT], capture_output=True, text=True)
                    self.assertIn("2/3", proc.stdout + proc.stderr)
                    self.assertIn("cat 2", proc.stdout)

    def test_any_stays_a_name(self) -> None:
        """`any` is a keyword only before a trait's name in a type (D898)."""
        source = ("import std.iter as iter\nfrom std.iter import any\nstruct any2 { any: int }\n"
                  "fun two(a: bool, b: bool) -> int { return if a && b { 1 } else { 0 } }\n"
                  "fun main() {\n    let xs = [1, 2]\n    print(any(xs.iter(), (x) => x == 2))\n    print(xs.iter() |> iter.any((x) => x > 2))\n"
                  "    let a = any2 { any: 3 }\n    let b = 1\n    let c = 2\n    let d = 0\n"
                  "    print(two(a.any < b + c, d > (2)))\n    print(b as int64 + 2)\n}\n")
        self.assertEqual(run_source_both_now(source), ("true\nfalse\n0\n3\n", "", 0))

    def test_type_arguments_with_several_traits(self) -> None:
        """`f<any A + B>(x)`: two names side by side are no expression."""
        source = ("trait A {\n    fun a(self) -> int\n}\ntrait B<T> {\n    fun b(self) -> T\n}\n"
                  "impl A for int {\n    fun a(self) -> int { return 1 }\n}\nimpl B<str> for int {\n    fun b(self) -> str { return \"b\" }\n}\n"
                  "fun size<T>(xs: [T]) -> int { return xs.len() }\n"
                  "fun main() {\n    print(size<any A + B<str>>([1, 2]))\n    print(size<any A>([]))\n    let f: (any B<str> + A) -> str = (x) => x.b()\n    print(f(1))\n}\n")
        self.assertEqual(run_source_both_now(source), ("2\n0\nb\n", "", 0))


if __name__ == "__main__":
    unittest.main()
