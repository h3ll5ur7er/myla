"""Burn test: `become await f(x)`, the tail call of async functions (D946,
MYLA-2493).

The awaited call takes the place of its caller's frame, so a chain of any
length holds one: 2,000,000 calls of each kind in flat memory. What a function
has to end before it (children, `defer`) ends first, on every runner alike; a
chain hears a cancel and a time limit at each step; and under actors, channels
and sleeps on 1, 4 and 16 workers, built `--checked`, no frame is used after it
is freed and none is left. The generated chains are in
`test_generated_becomes.py`, the errors in the error corpus."""
from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import unittest

from ._native import CAN_BUILD_NATIVE, READS_X86, SKIP_REASON, TEST_TARGET, Program, native_build, run_argv, run_source_both_now, write_program
from ._tools import STDLIB_ROOT, selfhost_tool
from .test_generated_objects import cells_left

DEEP = '''// MYLA-2493: 2,000,000 calls by `become await` of every kind, one after another
import std.task as task

async fun loop(n: int, k: int) -> int {
    if n == 0 { return k }
    become await loop(n - 1, k + 1)
}

// two in turn, one with more parameters, both with something that owns memory
async fun even(n: int, s: str) -> str {
    if n == 0 { return "even" + s }
    become await odd(n - 1, s, [n])
}

async fun odd(n: int, s: str, xs: [int]) -> str {
    if n == 0 { return f"odd{s} {xs[0]}" }
    become await even(n - 1, if xs[0] % 4 == 0 { s[1:] + "x" } else { s })
}

struct Sum { n: int64, last: str }

// a method that changes `self`, which goes on in the next call; a struct as
// the result; no result
struct Walk { left: int, seen: int, log: [int] }

impl Walk {
    async fun run(var self, step: int) -> Sum {
        self.seen += step
        if self.left % 1000000 == 0 { self.log.push(self.left) }
        if self.left <= 0 { return Sum { n: self.seen as int64, last: f"{self.log.len()}" } }
        self.left -= 1
        become await self.run(step)
    }

    async fun down(self, n: int) {
        if n == 0 {
            print(f"down {self.log.len()}")
            return
        }
        become await self.down(n - 1)
    }
}

// through a bound, on an object that each call makes, by a function value and
// from one async lambda to the next
trait Step {
    async fun step(self, n: int) -> str
}

struct Left { s: str }
struct Right { s: str, k: int }

impl Step for Left {
    async fun step(self, n: int) -> str {
        if n == 0 { return "left " + self.s }
        let next: any Step = Right { s: self.s, k: n }
        become await next.step(n - 1)
    }
}

impl Step for Right {
    async fun step(self, n: int) -> str {
        if n == 0 { return f"right {self.s} {self.k}" }
        let next: any Step = Left { s: if self.k % 2 == 0 { self.s[1:] + "y" } else { self.s } }
        become await next.step(n - 1)
    }
}

struct Same { s: str }

impl Step for Same {
    async fun step(self, n: int) -> str {
        if n == 0 { return self.s }
        become await by(Same { s: self.s }, n - 1)
    }
}

async fun by<S: Step>(s: S, n: int) -> str {
    become await s.step(n)
}

struct Fn { f: async (Fn, int) -> int }

async fun value(f: Fn, n: int) -> int {
    if n == 0 { return 7 }
    let g = f.f
    become await g(f, n - 1)
}

actor Count { n: int, log: [str] }

impl Count {
    async fun run(var self, left: int, s: str) -> str {
        self.n += 1
        if left == 0 { return f"{self.n} {s} {self.log.len()}" }
        if left % 1000000 == 0 { self.log.push(s) }
        become await self.run(left - 1, s)
    }

    async fun over(var self, other: Count, left: int) -> int {
        self.n += 1
        if left == 0 { return self.n }
        become await other.over(self, left - 1)
    }
}

#main
async fun main() {
    let deep = 2000000
    print(await loop(deep, 0))
    print(await even(deep, "abc"))
    var w = Walk { left: deep, seen: 0, log: [] }
    let s = await w.run(3)
    print(f"{s.n} {s.last} {w.left} {w.seen} {w.log.len()}")
    await w.down(deep)
    print(await Left { s: "uvw" }.step(deep))
    print(await by(Same { s: "same" }, deep / 2))
    print(await value(Fn { f: value }, deep))
    let own = Fn { f: async (f, n) => {
        if n == 0 { return 8 }
        become await f.f(f, n - 1)
    } }
    print(await own.f(own, deep))
    let c = Count { n: 0, log: [] }
    let d = Count { n: 0, log: [] }
    print(await c.run(deep, "s"))
    print(await c.over(d, deep / 2))
    async let child = loop(deep, 5)
    print(await child)
}
'''

DEEP_OUT = """2000000
evenxxx
6000003 3 0 6000003 3
down 3
left yyy
same
7
8
2000001 s 2
2500002
2000005
"""

ORDER = '''// MYLA-2493: what runs before the call of a `become await`
import std.task as task

async fun child(n: int) -> int {
    await task.sleep(n)
    print(f"child {n}")
    return n
}

async fun quiet() -> int {
    await task.yield()
    return 0
}

async fun said(s: str) -> str {
    print(f"called with {s}")
    await task.yield()
    return s + "!"
}

fun note(s: str) -> str {
    print("argument " + s)
    return s
}

async fun waits(n: int) -> str {
    async let a = child(n)
    defer { print("the last defer") }
    async let b = child(1)
    defer { print("a defer") }
    become await said(note(f"{await b}"))
}

async fun rounds(n: int, s: str) -> str {
    defer { print(f"round {n} left") }
    async let a = quiet()
    if n == 0 { return s }
    for i in 0..3 {
        defer { print(f"turn {i}") }
        if i == 1 {
            match Some(s) {
                Some(x) => { become await rounds(n - 1, x + f"{i}") }
                None => {}
            }
        }
    }
    return "never"
}

// a `var self` method: what a deferred block changes, the next one sees
struct Log { xs: [str] }

impl Log {
    async fun first(var self, n: int) -> int {
        defer { self.xs.push(f"left {n}") }
        async let c = child(0)
        self.xs.push(f"in {n}")
        if n == 0 { return self.xs.len() }
        become await self.second(n)
    }

    async fun second(var self, n: int) -> int {
        self.xs.push(f"second sees {self.xs.len()}")
        await task.yield()
        if n > 1 { become await self.first(n - 1) }
        become await self.first(0)
    }
}

// a plain method that meets a trait's async one, and an actor's plain method
trait Read {
    async fun read(self, s: str) -> str
}

struct Memory { s: str }
struct Slow { s: str }

impl Read for Memory {
    fun read(self, s: str) -> str {
        print("read " + s)
        return self.s + s
    }
}

impl Read for Slow {
    async fun read(self, s: str) -> str {
        print("slow " + s)
        await task.sleep(1)
        return self.s + s
    }
}

actor Desk { xs: [str] }

impl Desk {
    fun take(var self, s: str) -> [str] {
        print("desk " + s)
        self.xs.push(s)
        return self.xs
    }

    async fun later(var self, s: str) -> [str] {
        defer { self.xs.push("deferred") }
        await task.yield()
        become await self.done(s)
    }

    async fun done(var self, s: str) -> [str] {
        self.xs.push(s)
        return self.xs
    }

    async fun hand(var self, to: Desk, s: str) -> [str] {
        defer { self.xs.push("handed") }
        become await to.take(self.xs[0] + s)
    }
}

async fun read_by<R: Read>(r: R, s: str) -> str {
    let t = r
    defer { print("before the read") }
    become await t.read(note(s))
}

async fun ask(d: Desk, s: str) -> [str] {
    let own = d
    defer { print("before the desk") }
    become await own.take(note(s))
}

async fun nothing(n: int) {
    defer { print(f"nothing {n}") }
    if n > 0 { become await nothing(n - 1) }
}

async fun ends() {
    defer { print("the task's last defer") }
    become await nothing(2)
}

#main
async fun main() {
    print(await waits(50))
    print(await rounds(2, "s"))
    var l = Log { xs: [] }
    let keep = l
    print(await l.first(2))
    print(f"{keep.xs.len()}")
    for x in l.xs { print(x) }
    print(await read_by(Memory { s: "m" }, "1"))
    print(await read_by(Slow { s: "s" }, "2"))
    let o: any Read = Slow { s: "o" }
    print(await read_by(o, "3"))
    let d = Desk { xs: [] }
    print(f"{(await ask(d, "a")).len()}")
    print(f"{(await d.later("b")).len()}")
    let e = Desk { xs: [] }
    print((await d.hand(e, "c"))[0])
    print(f"{(await d.take("last")).len()}")
    async let whole = nothing(1)
    await whole
    let started: async () -> str = async () => {
        let own = "own"
        defer { print("a task's first call") }
        become await said(own)
    }
    async let first = started()
    print(await first)
    defer { print("main's defer") }
    become await ends()
}
'''

ORDER_OUT = """child 1
argument 1
child 50
a defer
the last defer
called with 1
1!
turn 0
turn 1
round 2 left
turn 0
turn 1
round 1 left
round 0 left
s11
child 0
child 0
child 0
7
0
in 2
left 2
second sees 2
in 1
left 1
second sees 5
in 0
left 0
argument 1
before the read
read 1
m1
argument 2
before the read
slow 2
s2
argument 3
before the read
slow 3
o3
argument a
before the desk
desk a
1
3
desk ac
ac
desk last
5
nothing 1
nothing 0
a task's first call
called with own
own!
main's defer
the task's last defer
nothing 2
nothing 1
nothing 0
"""

EVERY = '''// MYLA-2493: functions of a type, defaults, recursive enums, generic actors
import std.task as task
enum List { Nil, Cons(str, List) }
trait Make { async fun make(n: int, s: str) -> Self  async fun grow(self, n: int) -> str }
struct A { s: str }
struct B { n: int }
impl Make for A {
    async fun make(n: int, s: str) -> A {
        if n == 0 { return A { s: s } }
        await task.yield()
        become await A.make(n - 1, s + "a")
    }
    async fun grow(self, n: int) -> str {
        if n == 0 { return self.s }
        become await A { s: self.s + "g" }.grow(n - 1)
    }
}
impl Make for B {
    fun make(n: int, s: str) -> B { return B { n: s.len() + n } }
    fun grow(self, n: int) -> str { return f"{self.n + n}" }
}
async fun made<T: Make>(n: int, s: str) -> T {
    if n > 2 { become await made(n - 1, s + "!") }
    become await T.make(n, s)
}
async fun grown<T: Make>(x: T, n: int) -> str { become await x.grow(n) }
#allow(early_defer)
async fun list(n: int, l: List) -> List {
    defer { let k = l }
    if n == 0 { return l }
    if n % 100 == 0 { await task.yield() }
    become await list(n - 1, List.Cons(f"{n}", l))
}
async fun opt(n: int) -> Option<List> {
    if n == 0 { become await wrap(List.Cons("w", List.Nil)) }
    become await opt(n - 1)
}
async fun wrap(l: List) -> Option<List> { return Some(l) }
fun length(l: List) -> int {
    var n = 0
    var at = l
    while true {
        match at { Nil => { return n }, Cons(_, r) => { n += 1
            at = r } }
    }
    unreachable()
}
enum Light { Red(int), Green(int, [str]) }
impl Light {
    async fun turn(var self, n: int, log: [str]) -> int {
        await task.yield()
        if n == 0 { return log.len() }
        become await self.again(log: log.concat(["t"]), n: n - 1)
    }
    async fun again(var self, n: int, log: [str]) -> int {
        self.flip(log)
        become await self.turn(n, log)
    }
    fun flip(var self, log: [str]) {
        self = match self { Red(k) => Light.Green(k + 1, log), Green(k, x) => if x.len() > 3 { Light.Red(k) } else { Light.Green(k + 1, x) } }
    }
}
async fun named(n: int, step: int = 2, tag: str = "z") -> str {
    if n <= 0 { return tag }
    become await named(n: n - step, tag: tag + f"{n}")
}
actor Cell<T> { v: T, n: int }
impl<T> Cell<T> {
    async fun put(var self, v: T, times: int) -> T {
        self.v = v
        self.n += 1
        if times == 0 { return self.v }
        become await self.put(self.v, times - 1)
    }
    async fun swap(var self, other: Cell<T>, times: int) -> T {
        let old = self.v
        if times == 0 { return old }
        become await other.put(old, times)
    }
}
#main
async fun main() {
    let a: A = await made(5, "s")
    print(a.s)
    let b: B = await made(5, "s")
    print(f"{b.n}")
    print(await grown(a, 3) + await grown(b, 4))
    print(f"{length(await list(3000, List.Nil))}")
    let o = await opt(10)
    print(f"{length(o.unwrap_or(List.Nil))}")
    async let c = list(500, List.Nil)
    print(f"{length(await c)}")
    var l = Light.Red(0)
    print(f"{await l.turn(9, [])}")
    match l { Red(k) => print(f"red {k}"), Green(k, x) => print(f"green {k} {x.len()}") }
    print(await named(9))
    let p: Cell<List> = Cell { v: List.Cons("p", List.Nil), n: 0 }
    let q: Cell<List> = Cell { v: List.Nil, n: 0 }
    print(f"{length(await p.swap(q, 7))} {length(await q.put(List.Nil, 0))}")
    print(match await task.timeout(1000, async () => { become await grown(A { s: "l" }, 2) }) { Some(s) => s, None => "late" })
}
'''

EVERY_OUT = """s!!!aa
6
s!!!aaggg10
3000
1
500
9
green 9 1
z97531
1 0
lgg
"""

CANCEL = '''// MYLA-2493: a chain of `become await` under a cancel, a time limit, in a group
import std.task as task

async fun chain(name: str, n: int) -> int {
    defer { if n < 2 { print(f"{name} left {n}") } }
    if task.cancelled() {
        print(f"{name} cancelled")
        return 0 - 1
    }
    await task.sleep(1)
    if n % 2 == 0 { become await other(name, n + 1) }
    become await chain(name, n + 1)
}

async fun other(name: str, n: int) -> int {
    if task.cancelled() {
        print(f"{name} cancelled")
        return 0 - 1
    }
    become await chain(name, n)
}

// asleep for ever, but for the cancel
async fun long(n: int) -> str {
    if n > 3 {
        await task.sleep(60000)
        if task.cancelled() { return "woken" }
        return "slept"
    }
    become await long(n + 1)
}

#main
async fun main() {
    async let c = chain("c", 0)
    await task.sleep(100)
    task.cancel(c)
    print(await c)
    match await task.timeout(100, async () => await chain("t", 0)) {
        Some(n) => print(f"in time {n}")
        None => print("out of time")
    }
    match await task.timeout(50, async () => { become await long(4 - 4 + 0 - 0) }) {
        Some(s) => print("in time " + s)
        None => print("out of time")
    }
}
'''

CANCEL_OUT = """c left 0
c left 1
c cancelled
-1
t left 0
t left 1
t cancelled
out of time
out of time
"""

STRESS = '''// MYLA-2493: chains of `become await` that wait: on actors that call each
// other, on channels, on sleeps, beside children and in a group
import std.task as task

actor Ring { name: str, seen: [str] }

impl Ring {
    // round the ring, each leaving its state's strings with the next
    async fun pass(var self, all: [Ring], left: int, bag: [str]) -> [str] {
        let k = left % all.len()
        var more = bag
        if self.seen.len() < 20 { self.seen.push(f"{self.name}{left}") }
        if more.len() > 30 { more = more[25:] }
        more.push(self.seen[left % self.seen.len()])
        if left == 0 { return more }
        if left % 7 == 0 { await task.yield() }
        if left % 3 == 0 { become await self.pass(all, left - 1, more) }
        become await all[k].pass(all, left - 1, more)
    }

    fun count(self) -> int { return self.seen.len() }

    async fun size(self) -> int { become await relay(self, 3) }
}

async fun relay(r: Ring, n: int) -> int {
    if n == 0 { become await r.count() }
    become await relay(r, n - 1)
}

trait Source {
    async fun next(self) -> Option<int>
}

struct Queue { ch: task.Channel<int> }
struct Counter { n: int }

impl Source for Queue {
    async fun next(self) -> Option<int> { become await self.ch.recv() }
}

impl Source for Counter {
    async fun next(self) -> Option<int> {
        await task.yield()
        return if self.n == 0 { None } else { Some(self.n) }
    }
}

async fun drain(s: any Source, sum: int, log: [int]) -> (int, [int]) {
    let Some(x) = await s.next() else { return (sum, log) }
    become await drain(s, sum + x, if log.len() < 5 { log.concat([x]) } else { log })
}

async fun count_down(s: Counter, sum: int) -> int {
    let Some(x) = await s.next() else { return sum }
    async let halves = half(x)
    defer { let done = x }
    become await count_down(Counter { n: x - 1 }, sum + await halves)
}

async fun half(x: int) -> int {
    if x % 16 == 0 { await task.sleep(1) }
    return x / 2
}

async fun feed(ch: task.Channel<int>, n: int) {
    if n == 0 {
        await ch.close()
        return
    }
    let sent = await ch.send(n)
    become await feed(ch, n - 1)
}

struct Buffer { xs: [str], n: int }

impl Buffer {
    async fun fill(var self, n: int) -> int {
        self.xs.push(f"x{n}")
        if n % 5 == 0 { await task.yield() }
        if n == 0 { return self.xs.len() }
        if n % 2 == 0 { become await self.trim(n) }
        become await self.fill(n - 1)
    }

    async fun trim(var self, n: int) -> int {
        if self.xs.len() > 9 { self.xs = self.xs[4:] }
        self.n += 1
        become await self.fill(n - 1)
    }
}

async fun one_round(k: int) -> str {
    var rings: [Ring] = []
    for i in 0..4 { rings.push(Ring { name: f"r{i}-", seen: [] }) }
    let ch = task.channel<int>(2)
    async let fed = feed(ch, 60)
    async let a = rings[0].pass(rings, 90, ["a"])
    async let b = rings[1].pass(rings, 80, ["b"])
    async let sum = drain(Queue { ch: ch }, 0, [])
    async let down = count_down(Counter { n: 40 }, 0)
    var buf = Buffer { xs: ["first"], n: 0 }
    let left = await buf.fill(50 + k)
    let (total, log) = await sum
    let sizes = await rings[2].size()
    return f"{(await a).len()} {(await b).len()} {total} {log.len()} {await down} {left} {buf.xs.len()} {buf.n} {sizes <= 20}"
}

#main
async fun main() {
    let out = await task.group(async (g: task.Group<str>) => {
        for k in 0..6 { await g.spawn(async () => { become await one_round(k) }) }
        var lines: [str] = []
        while let Some(x) = await g.next() { lines.push(x.1) }
        lines.sort()
        return lines
    })
    for l in out { print(l) }
}
'''

STRESS_OUT = """17 7 1830 5 400 10 10 26 true
17 7 1830 5 400 11 11 26 true
17 7 1830 5 400 8 8 25 true
17 7 1830 5 400 8 8 27 true
17 7 1830 5 400 9 9 25 true
17 7 1830 5 400 9 9 27 true
"""

# how often each number of workers runs a stress program
RUNS = int(os.environ.get("MYLA_STRESS_RUNS", "10"))

# through objects with actors inside, whose methods the compiler awaits by a
# function of its own (MYLA-2491)
OBJECTS = """// MYLA-2491, MYLA-2493: `become await` on objects with actors and plain methods
// inside: a chain through them keeps no frame, and the results come through
import std.task as task
trait Step {
    async fun step(self, n: int, seen: [int]) -> (str, [int])
    async fun quiet(self, n: int)
}
struct Last { s: str }
impl Step for Last {
    fun step(self, n: int, seen: [int]) -> (str, [int]) { return (self.s + f"{n}", seen) }
    fun quiet(self, n: int) { print(f"quiet {self.s}") }
}
actor End { calls: int }
impl Step for End {
    fun step(var self, n: int, seen: [int]) -> (str, [int]) {
        self.calls += 1
        return (f"end {self.calls} ", seen)
    }
    fun quiet(self, n: int) { print(f"quiet end {self.calls}") }
}
// an actor that goes on to another by an object, both in turn
actor Relay { next: [any Step], count: int, last: any Step }
impl Relay { fun link(var self, s: any Step) { self.next = [s] } }
impl Step for Relay {
    async fun step(var self, n: int, seen: [int]) -> (str, [int]) {
        self.count += 1
        if n == 0 { become await self.last.step(self.count, seen) }
        become await self.next[0].step(n - 1, [n, seen.len()])
    }
    async fun quiet(self, n: int) {
        if n == 0 { become await self.last.quiet(self.count) }
        become await self.next[0].quiet(n - 1)
    }
}
struct Wrap { inner: any Step }
impl Step for Wrap {
    async fun step(self, n: int, seen: [int]) -> (str, [int]) { become await self.inner.step(n, seen) }
    async fun quiet(self, n: int) { become await self.inner.quiet(n) }
}
async fun start(s: any Step, n: int) -> (str, [int]) { become await s.step(n, [0]) }
async fun main() {
    async let q = task.yield()
    await q
    for last in [Last { s: "last " } as any Step, End { calls: 0 }] {
        let a = Relay { next: [], count: 0, last: last }
        let b = Relay { next: [Wrap { inner: a }], count: 0, last: last }
        await a.link(b)
        for n in [0, 1, 2, LEVELS] {
            let (s, xs) = await start(a, n)
            print(f"{s} {xs.len()} {xs[0]}")
        }
        let o: any Step = b
        await o.quiet(LEVELS)
        async let child = start(o, 3)
        print((await child).0)
    }
}
"""


# a process's peak counts what forked it, so a small one starts the program
_PEAK = ("import os, subprocess, sys\n"
         "run = subprocess.Popen(sys.argv[1:])\n"
         "_, status, used = os.wait4(run.pid, 0)\n"
         "print(status, used.ru_maxrss // 1024)\n")


def peak(argv: list[str]) -> tuple[str, int]:
    """What `argv` prints and the most memory it held, in megabytes."""
    run = subprocess.run([sys.executable, "-S", "-c", _PEAK, *argv], capture_output=True, text=True, timeout=600)
    *lines, last = run.stdout.splitlines()
    status, megabytes = last.split()
    return "\n".join([*lines, ""]) + ("" if status == "0" else f"!! status {status}: {run.stderr}"), int(megabytes)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class BecomeAwait(unittest.TestCase):
    def built(self, source: str, checked: bool = False) -> tuple[list[str], str | None]:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        binary = os.path.join(tmp.name, "prog")
        native_build(Program(write_program(tmp.name, source)), binary, checked=checked)
        return run_argv(binary)

    def test_two_million_calls_in_flat_memory(self) -> None:
        for checked in (False, True):
            argv, exe = self.built(DEEP, checked)
            if TEST_TARGET or not hasattr(os, "wait4"):
                # (an emulator's memory says nothing; a chain that kept its
                # frames would take gigabytes)
                run = subprocess.run(argv, executable=exe, capture_output=True, text=True, timeout=600)
                self.assertEqual(run.stdout + run.stderr, DEEP_OUT)
                continue
            out, megabytes = peak([exe or argv[0], *argv[1:]])
            self.assertEqual(out, DEEP_OUT)
            self.assertLess(megabytes, 40)

    @unittest.skipUnless(hasattr(os, "wait4"), "it reads a process's peak memory")
    @unittest.skipIf(TEST_TARGET, "it runs the interpreter alone")
    def test_two_million_calls_interpreted(self) -> None:
        # (one kind at that depth: the interpreter takes microseconds a call)
        with tempfile.TemporaryDirectory() as tmp:
            for source, want in ((DEEP.replace("deep = 2000000", "deep = 0").replace("print(await loop(deep, 0))", "print(await loop(2000000, 0))"), "2000000"),
                                 (DEEP.replace("deep = 2000000", "deep = 40000"), "40000")):
                out, megabytes = peak([selfhost_tool("main"), "interp", write_program(tmp, source), "--stdlib", STDLIB_ROOT])
                self.assertEqual(out.split("\n")[0], want)
                self.assertNotIn("!!", out)
                self.assertLess(megabytes, 60)

    def test_through_actors_behind_objects(self) -> None:
        def printed(levels: int) -> str:
            return (f"last 1 1 0\nlast 1 2 1\nlast 4 2 1\nlast {levels // 2 + 5} 2 1\nquiet last \nlast {levels // 2 + 7}\n"
                    "end 1  1 0\nend 2  2 1\nend 3  2 1\nend 4  2 1\nquiet end 4\nend 5 \n")
        self.assertEqual(run_source_both_now(OBJECTS.replace("LEVELS", "20000")), (printed(20000), "", 0))
        argv, exe = self.built(OBJECTS.replace("LEVELS", "2000000"))
        if TEST_TARGET or not hasattr(os, "wait4"):
            run = subprocess.run(argv, executable=exe, capture_output=True, text=True, timeout=600)
            self.assertEqual(run.stdout + run.stderr, printed(2000000))
            return
        # (518 where each call by an object kept the function that awaits it)
        out, megabytes = peak([exe or argv[0], *argv[1:]])
        self.assertEqual(out, printed(2000000))
        self.assertLess(megabytes, 40)

    def test_what_ends_before_the_call(self) -> None:
        self.assertEqual(run_source_both_now(ORDER), (ORDER_OUT, "", 0))

    def test_calls_of_every_kind(self) -> None:
        self.assertEqual(run_source_both_now(EVERY), (EVERY_OUT, "", 0))

    def test_a_chain_hears_a_cancel_and_a_time_limit(self) -> None:
        self.assertEqual(run_source_both_now(CANCEL), (CANCEL_OUT, "", 0))

    def test_beside_actors_channels_and_sleeps(self) -> None:
        self.assertEqual(run_source_both_now(STRESS), (STRESS_OUT, "", 0))
        argv, exe = self.built(STRESS, checked=True)
        for workers in ("1", "4", "16"):
            for _ in range(RUNS):
                run = subprocess.run(argv, executable=exe, capture_output=True, text=True, timeout=120, env=dict(os.environ, MYLA_THREADS=workers))
                self.assertEqual((run.stdout, run.stderr, run.returncode), (STRESS_OUT, "", 0), f"{workers} workers")

    @unittest.skipUnless(READS_X86, "it counts in the x86-64 assembly")
    def test_no_frame_is_left(self) -> None:
        # as many as with `return await` (`await` where nothing is returned)
        shallow = DEEP.replace("2000000", "2000").replace("1000000", "1000")
        for source in (shallow, EVERY, STRESS):
            plain = re.sub(r"become await (feed|self\.down)\b", r"await \1", source).replace("become await", "return await")
            self.assertNotIn("become", re.sub("//.*", "", plain))
            self.assertEqual(cells_left(source), cells_left(plain))
        self.assertEqual(cells_left(OBJECTS.replace("LEVELS", "500")), cells_left(OBJECTS.replace("LEVELS", "4")))


if __name__ == "__main__":
    unittest.main()
