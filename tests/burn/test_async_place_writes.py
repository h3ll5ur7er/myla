"""Burn test: a write to a place in async code against its sync twin (H5, M11
of the review of 2026-11-17, MYLA-791, MYLA-809).

Every runner agreed on the wrong answer here, so runners compared with each
other never saw it: in an async function, a mutating method on a place
(`g[i + 1].push(await f())`, `c.rows[await f()].push(x)`) changed a copy of
the place, as std.anf's `Norm.callee` put a receiver that wasn't a name or
`name[literal]` into a temporary when the call had an `await` (26 of the
review's 36 forms differed). The expectation is the twin: the same statement
in a function that isn't async, with the awaited calls plain ones. Each form
is run both ways in one program, which prints `same <form>` when the two
leave the same state, and that program must print the same interpreted and
natively (`MYLA_TEST_TARGET` picks the target).

The forms are the review's (`repro-r6/native/generators/mkaw.py`), with a
place counted from the end, an order the twin records (`c.tick`) and the
awaited slice bounds of M11.
"""
from __future__ import annotations

import os
import tempfile
import unittest

from ._native import (CAN_BUILD_NATIVE, HOST_TARGET, READS_X86, SKIP_REASON, TEST_TARGET, Program, build_and_run_full, native_build,
                      selfhost_run, write_program)
from .test_check_cost import COUNTER, instructions
from .test_generated_objects import cells_left

_DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

# (name, statement): `{i0}`, `{i1}` an index, `{v}` an int and `{s}` a str
# value, awaited in the async twin
FORMS = [
    ('local_1', 'g[{i1}].push(9)'), ('field_1', 'c.g[{i1}].push(9)'), ('local_lit_aw', 'gg[0][{i1}].push(9)'),
    ('local_aw_lit', 'gg[{i1}][0].push(9)'), ('local_aw_aw', 'gg[{i0}][{i1}].push(9)'), ('field_put', 'c.g[{i1}].put(9)'),
    ('field_struct_method', 'c.ins[{i1}].set(9)'), ('field_struct_field_push', 'c.ins[{i1}].xs.push(9)'),
    ('map_elem', 'c.m[{i1}].push(9)'), ('local_map_elem', 'm[{i1}].push(9)'), ('sb', 'c.sb[{i1}].append("x")'),
    ('assign', 'c.g[{i1}][0] = 9'), ('cmpd', 'c.g[{i1}][0] += 9'), ('cmpd_local', 'g[{i1}][0] += 9'),
    ('iter', 'let z = c.it[{i1}].next()'), ('enum', 'c.e[{i1}].flip(9)'), ('str_bump', 'c.ss[{i1}].bump("x")'),
    ('str_cmpd', 'c.ss[{i1}] += "x"'), ('arg_aw_place', 'c.g[1].push({v})'), ('arg_aw_expr_index', 'c.g[one + 0].push({v})'),
    ('arg_aw_local_expr_index', 'g[one + 0].push({v})'), ('arg_aw_len_index', 'g[g.len() - 1].push({v})'),
    ('arg_aw_put', 'c.g[one + 0].put({v})'), ('arg_aw_struct', 'c.ins[one + 0].set({v})'),
    ('arg_aw_map', 'c.m[one + 0].push({v})'), ('arg_aw_sb', 'c.sb[one + 0].append({s})'),
    ('arg_aw_name_index', 'g[one].push({v})'), ('arg_aw_insert', 'g[one + 0].insert(0, {v})'),
    ('arg_aw_extend', 'g[one + 0].extend([{v}])'), ('arg_aw_enum', 'c.e[one + 0].flip({v})'),
    ('arg_aw_nested_field', 'c.ins[one + 0].xs.push({v})'), ('pop', 'let z = c.g[{i1}].pop()'),
    ('remove', 'c.mm[{i1}].remove(0)'), ('local_pop_expr', 'let z = gg[0][{i1}].pop()'),
    ('field_len_only', 'let z = c.g[{i1}].len()'), ('method_on_call_index', 'g[idx(one)].push({v})'),
    # a place counted from the end (D142)
    ('from_end_index', 'g[^{i1}].push(9)'), ('from_end_arg', 'c.g[^(one + 0)].push({v})'),
    # the place's indices first, left to right, then the arguments (D193)
    ('order_index_arg', 'c.g[c.tick(1)].push({v})'), ('order_index_index', 'gg[c.tick(1)][{i0}].push(c.tick(2))'),
    ('order_assign', 'gg[c.tick(1)][{i1}] = [c.tick(3)]'), ('order_map_key', 'c.m[c.tick(1)].push({v})'),
    # an awaited slice bound or step (M11)
    ('slice_step', 'g[0] = g[1][::{i1}]'), ('slice_step_neg', 'g[0] = g[1][::0 - {i1}]'),
    ('slice_bounds', 'g[0] = g[1][{i0}:{i1}]'), ('slice_from_end', 'g[0] = g[1][:^{i1}]'),
    ('slice_read', 'c.g[0].push(g[1][{i0}:][0])'),
]

PRELUDE = '''from std.io import println
import std.task as task
struct In { xs: [int], n: int }
enum En { A(int), B([int]) }
struct Ctr { i: int }
impl Iterator<int> for Ctr {
    fun next(var self) -> Option<int> {
        self.i += 1
        return Some(self.i)
    }
}
struct C { g: [[int]], m: [int: [int]], mm: [int: [int: int]], sb: [StringBuilder], ins: [In], e: [En], ss: [str], it: [Ctr], k: int }
fun fresh() -> C {
    return C { g: [[1, 2], [3, 4]], m: [0: [1], 1: [2]], mm: [0: [0: 1], 1: [0: 2, 1: 3]], sb: [StringBuilder(), StringBuilder()],
        ins: [In { xs: [1], n: 1 }, In { xs: [2], n: 2 }], e: [En.A(1), En.B([2])], ss: ["a", "b"], it: [Ctr { i: 0 }, Ctr { i: 5 }], k: 0 }
}
fun idx(i: int) -> int { return i }
fun li(xs: [int]) -> str {
    var sb = StringBuilder()
    for x in xs { sb.append(f"{x},") }
    return sb.build()
}
fun lli(g: [[int]]) -> str {
    var sb = StringBuilder()
    for x in g { sb.append(li(x) + ";") }
    return sb.build()
}
impl [int] {
    fun put(var self, v: int) { self.push(v) }
}
impl str {
    fun bump(var self, o: str) { self = self + o }
}
impl In {
    fun set(var self, v: int) { self.n = v }
}
impl C {
    // the order of the calls, as digits
    fun tick(var self, i: int) -> int {
        self.k = self.k * 10 + i
        return i % 2
    }
}
impl En {
    fun flip(var self, v: int) {
        match self {
            A(n) => { self = En.B([n, v]) }
            B(l) => { self = En.A(l.len() + v) }
        }
    }
}
fun dump(c: C, g: [[int]], gg: [[[int]]], m: [int: [int]]) -> str {
    var sbs = ""
    for b in c.sb {
        var x = b
        sbs = sbs + x.build() + ";"
    }
    var es = ""
    for x in c.e {
        es = es + match x {
            A(n) => f"A{n};"
            B(l) => "B" + li(l) + ";"
        }
    }
    var ins = ""
    for x in c.ins { ins = ins + li(x.xs) + f"/{x.n};" }
    var its = ""
    for x in c.it { its = its + f"{x.i};" }
    return f"c.g={lli(c.g)} c.m={li(c.m[0])}|{li(c.m[1])} c.mm={c.mm[0].len()}|{c.mm[1].len()} sb={sbs} ins={ins} e={es} ss={c.ss.join(",")} it={its} k={c.k} g={lli(g)} gg={lli(gg[0])}|{lli(gg[1])} m={li(m[0])}|{li(m[1])}"
}
fun at(i: int) -> int { return i }
fun val(v: int) -> int { return v }
fun sval(s: str) -> str { return s }
async fun aat(i: int) -> int {
    await task.yield()
    return i
}
async fun aval(v: int) -> int {
    await task.yield()
    return v
}
async fun asval(s: str) -> str {
    await task.yield()
    return s
}
'''

# awaited `var self` methods on a map's element in an actor's state: a struct,
# an object with an async method and one with a plain one, under a string, a
# number and a struct as the key, the key removed, replaced and the map grown
# while the methods wait at the gate
IN_A_MAP = """import std.task as task
trait Source {
    async fun read(var self, n: int) -> int
    fun text(self) -> str
}
// a method says that it has begun, and waits until it may go on
struct Gate { began: task.Channel<int>, go: task.Channel<int> }
struct Nums { xs: [str], n: int, gate: Gate }
impl Source for Nums {
    async fun read(var self, n: int) -> int {
        self.xs.push(f"r{n}")
        let said = await self.gate.began.send(n)
        let may = await self.gate.go.recv()
        self.n += n
        return self.n
    }
    fun text(self) -> str { return self.xs.join("+") + f"={self.n}" }
}
struct Plain { t: str }
impl Source for Plain {
    fun read(var self, n: int) -> int {
        self.t += f"p{n}"
        return n
    }
    fun text(self) -> str { return self.t }
}
#derive(Eq, Hash)
struct Key { a: str, b: int }
struct Slot { s: Nums }
fun nums(x: str, gate: Gate) -> Nums { return Nums { xs: [x], n: 1, gate: gate } }
fun gate() -> Gate { return Gate { began: task.channel(4), go: task.channel(4) } }

actor Hub { nums: [str: Nums], any_of: [int: any Source], keyed: [[Key: Nums]], slots: [str: Slot], gate: Gate }
#allow(reentrancy)
impl Hub {
    async fun of_nums(var self, k: str, n: int) -> int { return await self.nums[k + ""].read(n) }
    async fun of_any(var self, k: int, n: int) -> int { return await self.any_of[k].read(n) }
    async fun of_keyed(var self, k: Key, n: int) -> int { return await self.keyed[^1][k].read(n) }
    async fun of_slots(var self, k: str, n: int) -> int { return await self.slots[k].s.read(n) }
    fun forget(var self) {
        self.nums.remove("a")
        self.any_of.remove(1)
        self.keyed[0].remove(Key { a: "k", b: 1 })
    }
    fun grow(var self) {
        for i in 0..100 {
            self.nums[f"g{i}"] = nums("g", self.gate)
            self.any_of[i + 10] = nums("g", self.gate)
            self.keyed[0][Key { a: "g", b: i }] = nums("g", self.gate)
            self.slots[f"g{i}"] = Slot { s: nums("g", self.gate) }
        }
    }
    fun replace(var self) {
        self.nums["a"] = nums("new", self.gate)
        self.any_of[1] = Plain { t: "new" }
        self.keyed[0][Key { a: "k", b: 1 }] = nums("new", self.gate)
        self.slots["a"] = Slot { s: nums("new", self.gate) }
    }
    fun text(self) -> str {
        return f"{self.nums.len()} {self.any_of.len()} {self.keyed[0].len()} {self.slots.len()}: " +
            self.nums["a"].text() + " " + self.any_of[1].text() + " " + self.keyed[0][Key { a: "k", b: 1 }].text() + " " + self.slots["a"].s.text()
    }
}
async fun all(h: Hub, g: Gate, n: int, meanwhile: int) -> str {
    async let a = h.of_nums("a", n)
    async let b = h.of_any(1, n)
    async let c = h.of_keyed(Key { a: "k", b: 1 }, n)
    async let d = h.of_slots("a", n)
    for i in 0..4 { let begun = await g.began.recv() }
    if meanwhile == 1 { await h.forget() }
    if meanwhile == 2 { await h.grow() }
    if meanwhile == 3 { await h.replace() }
    for i in 0..4 { let sent = await g.go.send(1) }
    return f"{await a} {await b} {await c} {await d}"
}
async fun main() {
    let g = gate()
    let kept = nums("k", g)
    let h = Hub { nums: ["a": kept, "b": kept], any_of: [1: kept, 2: Plain { t: "t" }], keyed: [[Key { a: "k", b: 1 }: kept]], slots: ["a": Slot { s: kept }], gate: g }
    for meanwhile in 0..4 {
        print(await all(h, g, meanwhile + 1, meanwhile))
        print(await h.text())
    }
    print(await h.of_any(2, 7))
    print(kept.text())
}
"""
# (the write-back wins over what another call put there, D99)
IN_A_MAP_SAYS = """2 2 2 2
2 2 1 1: k+r1=2 k+r1=2 k+r1=2 k+r1=2
4 4 4 4
2 2 1 1: k+r1+r2=4 k+r1+r2=4 k+r1+r2=4 k+r1+r2=4
7 7 7 7
102 102 101 101: k+r1+r2+r3=7 k+r1+r2+r3=7 k+r1+r2+r3=7 k+r1+r2+r3=7
11 11 11 11
102 102 101 101: k+r1+r2+r3+r4=11 k+r1+r2+r3+r4=11 k+r1+r2+r3+r4=11 k+r1+r2+r3+r4=11
7
k=1
"""

TWINS = (
    ('sync', dict(i0='at(0)', i1='at(1)', v='val(9)', s='sval("x")')),
    ('async', dict(i0='await aat(0)', i1='await aat(1)', v='await aval(9)', s='await asval("x")')),
)


def program() -> str:
    out = [PRELUDE]
    calls = []
    for name, form in FORMS:
        for kind, sub in TWINS:
            a = 'async ' if kind == 'async' else ''
            out.append(f'''{a}fun {kind}_{name}() -> str {{
    var c = fresh()
    var g = [[1, 2], [3, 4]]
    var gg = [[[1, 2], [3, 4]], [[5], [6]]]
    var m = [0: [1], 1: [2]]
    let one = 1
    {form.format(**sub)}
    return dump(c, g, gg, m)
}}''')
        calls.append(f'''    if true {{
        let s = sync_{name}()
        let a = await async_{name}()
        if s == a {{ println("same {name}") }} else {{
            println("DIFFERENT {name}")
            println("    sync  " + s)
            println("    async " + a)
        }}
    }}''')
    out.append('#main\nasync fun main() {\n' + '\n'.join(calls) + '\n}')
    return '\n'.join(out) + '\n'


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class AsyncPlaceWrites(unittest.TestCase):
    def test_every_form_leaves_what_its_sync_twin_leaves(self):
        want = "".join(f"same {name}\n" for name, _ in FORMS)
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, program())
            interp = selfhost_run(path)
            native = build_and_run_full(Program(path))
        self.assertEqual(interp, (want, "", 0))
        self.assertEqual(native, (want, "", 0))

    def test_an_awaited_slice_step(self):
        # M11: `xs[::await one()]` had length 1 interpreted, and was `main
        # can't be lowered to the IR` at build
        src = ("import std.task as task\n\nasync fun one() -> int {\n    await task.yield()\n    return 1\n}\n\n"
               "#main\nasync fun main() {\n    let xs = [1, 2, 3]\n    print(xs[::await one()].len())\n"
               "    print(xs[::0 - await one()][0])\n    print(xs[^(await one() + 1):][0])\n}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, src)
            self.assertEqual(selfhost_run(path), ("3\n3\n2\n", "", 0))
            self.assertEqual(build_and_run_full(Program(path)), ("3\n3\n2\n", "", 0))

    def test_the_result_has_the_receiver_s_name(self):
        # `let r = await r.take()` wrote the receiver back to the result: an
        # internal error for a struct
        src = ("import std.task as task\n\ntrait Takes { async fun take(var self) -> [int] }\n\nstruct Bag { xs: [int] }\n\n"
               "impl Takes for Bag {\n    async fun take(var self) -> [int] {\n        await task.yield()\n        return [self.xs.pop()]\n    }\n}\n\n"
               "async fun left(b: OF) -> int {\n    var r = b\n    if true {\n        let r = await r.take()\n        print(r[0])\n    }\n"
               "    let more = await r.take()\n    return more[0]\n}\n\n"
               "async fun main() {\n    async let n = left(Bag { xs: [1, 2, 3] })\n    print(await n)\n}\n")
        for of in ("Bag", "any Takes"):
            with self.subTest(of=of), tempfile.TemporaryDirectory() as tmp:
                path = write_program(tmp, src.replace("OF", of))
                self.assertEqual(selfhost_run(path), ("3\n2\n", "", 0))
                self.assertEqual(build_and_run_full(Program(path)), ("3\n2\n", "", 0))

    def test_a_map_s_element_is_the_receiver(self):
        # `main can't be lowered to the IR` at build
        with open(os.path.join(_DATA, "async_map_receivers.my"), encoding="utf-8") as fh:
            src = fh.read()
        for of in ("A", "any Adds"):
            with self.subTest(of=of), tempfile.TemporaryDirectory() as tmp:
                path = write_program(tmp, src.replace("any Adds", of))
                want = ("1\n2\n1\n2 0 1 0 0\n", "", 0)
                self.assertEqual(selfhost_run(path), want)
                self.assertEqual(build_and_run_full(Program(path)), want)

    def test_a_receiver_is_right_after_its_method(self):
        # MYLA-2487: moved into the method's frame and back, seen by nobody:
        # a variable, a field, a list's element, in an actor's state; the
        # method suspends, is cancelled, times out, ends by `?`
        path = os.path.join(_DATA, "async_receivers.my")
        with open(os.path.join(_DATA, "async_receivers.out"), encoding="utf-8") as fh:
            want = fh.read()
        self.assertEqual(selfhost_run(path), (want, "", 0))
        for _ in range(5):
            self.assertEqual(build_and_run_full(Program(path)), (want, "", 0))

    def test_a_map_s_element_in_an_actor_s_state(self):
        # MYLA-2539: `myla build` said `internal error`. Written back as
        # `m[k] = v` writes, whatever became of the map while the method ran
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, IN_A_MAP)
            self.assertEqual(selfhost_run(path), (IN_A_MAP_SAYS, "", 0))
            self.assertEqual(build_and_run_full(Program(path)), (IN_A_MAP_SAYS, "", 0))
        if READS_X86:
            # nothing left of the values put back, or of those they replace:
            # the same after three times the rounds
            more = IN_A_MAP.replace("for meanwhile in 0..4", "for round in 0..12").replace("meanwhile + 1, meanwhile))", "round + 1, round % 4))")
            self.assertNotEqual(more, IN_A_MAP)
            self.assertEqual(cells_left(more), cells_left(IN_A_MAP))

    def test_a_key_that_isn_t_there(self):
        # before the method, and for a place inside the element after it, as
        # `m[k].s = v` would say
        for call, spoil in (('self.nums["q"]', ""), ('self.slots["a"].s', "self.slots.remove(\"a\")")):
            src = IN_A_MAP[:IN_A_MAP.index("actor Hub")] + f"""actor Hub {{ nums: [str: Nums], slots: [str: Slot] }}
#allow(reentrancy)
impl Hub {{
    async fun go(var self) -> int {{ return await {call}.read(1) }}
    fun spoil(var self) {{ {spoil} }}
}}
async fun main() {{
    let g = gate()
    let h = Hub {{ nums: [:], slots: ["a": Slot {{ s: nums("s", g) }}] }}
    async let got = h.go()
    let begun = await g.began.recv()
    await h.spoil()
    let sent = await g.go.send(1)
    print(await got)
}}
"""
            with self.subTest(call=call), tempfile.TemporaryDirectory() as tmp:
                path = write_program(tmp, src)
                for out, err, code in (selfhost_run(path), build_and_run_full(Program(path))):
                    self.assertEqual((out, code), ("", 1))
                    self.assertIn(f"runtime error: map key '{'q' if 'q' in call else 'a'}' not found", err)

    @unittest.skipUnless(COUNTER and TEST_TARGET in ("", HOST_TARGET), "no instruction counter (valgrind or perf) here")
    def test_a_call_costs_the_same_however_long_the_receiver(self):
        # MYLA-2487: the frame's copy shared the receiver's list, so each push
        # copied it: four times the instructions for twice the calls
        src = ("import std.task as task\n\nstruct Buf { b: [uint8] }\n\nstruct Desk { buf: Buf, n: int }\n\n"
               "impl Buf {\n    async fun put(var self, x: uint8) { self.b.push(x) }\n}\n\n"
               "async fun main() {\n    async let q = task.yield()\n    await q\n"
               "    var s = Buf { b: [] }\n    var d = Desk { buf: s, n: 0 }\n    var l = [s, s]\n"
               "    for i in 0..CALLS { await PLACE.put(1u8) }\n    print(PLACE.b.len())\n}\n")
        # MYLA-2490: and so do those of an object
        behind = src.replace("struct Buf", "trait Sink {\n    async fun put(var self, x: uint8)\n    fun size(self) -> int\n}\n\nstruct Buf").replace(
            "buf: Buf, n", "buf: any Sink, n").replace("impl Buf {", "impl Sink for Buf {\n    fun size(self) -> int { return self.b.len() }").replace(
            "var s =", "var s: any Sink =").replace("PLACE.b.len()", "PLACE.size()")
        # MYLA-2491: a plain method behind one
        plain = behind.replace("    async fun put(var self, x: uint8) {", "    fun put(var self, x: uint8) {")
        self.assertNotEqual(plain, behind)
        for src, place in [(src, "s"), (src, "d.buf"), (src, "l[1]"), (behind, "s"), (behind, "d.buf"), (behind, "l[1]"), (plain, "s"), (plain, "d.buf"), (plain, "l[1]")]:
            with self.subTest(receiver=place, behind=src is behind, plain=src is plain), tempfile.TemporaryDirectory() as tmp:
                counts = []
                for calls in (10000, 20000):
                    path = write_program(tmp, src.replace("CALLS", str(calls)).replace("PLACE", place), f"p{calls}.my")
                    exe = os.path.join(tmp, f"p{calls}")
                    native_build(Program(path), exe)
                    counts.append(instructions([exe], tmp))
                self.assertLess(counts[1], 2.3 * counts[0], counts)


if __name__ == "__main__":
    unittest.main()
