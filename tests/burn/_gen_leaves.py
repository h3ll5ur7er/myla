"""Generated expressions whose later operand leaves (MYLA-2533):
`tests/burn/test_generated_leaves.py`.

A case is one expression of the shape its name says (a call, a literal, an
operator, …), whose operands are random expressions of the same shapes. Some of
the operands leave the function by `?` or `return`, or the loop by `break` or
`continue`, each when `at` is its own number; at least one of them stands after
an operand that made a value. The case runs with `at` at every number, and at
none, so what was made for the operands before it has to be released at each of
them. Now and then a later operand changes the variable an earlier one reads.

There is no model: the runners are held to each other, and the heap to be empty
at the end. (A `panic` ends the program, so nothing is left to release.)
"""
from __future__ import annotations

import random

# the types of the operands, and what shows a value `{}` of each
SHOWN = {
    "str": "{}", "[str]": '{}.join(",")', "S": "{}.shown()", "E": "{}.shown()", "R": "{}.shown()", "Option<str>": '{}.unwrap_or("-")',
    "(str, [str])": "shown_pair({})", "[str: str]": "shown_map({})", "any T": "{}.shown()", "(str) -> str": '{}("f")', "int": 'f"{{{}}}"',
}
# a value of each type made of a string `{}`
MADE = {
    "str": "({} + \"m\")", "[str]": "[{}]", "S": 'S {{ a: {}, b: ["s"] }}', "E": "E.One({})", "R": "R.Node(R.Leaf, {}, R.Leaf)", "Option<str>": "Some({})",
    "(str, [str])": '({}, ["t"])', "[str: str]": '["k": {}]', "any T": "({} as any T)", "(str) -> str": "after({}, _)", "int": "{}.len()",
}

# (the case's name, the result's type, the operands' types, the expression)
FORMS = [
    ("kept", "S", ["str", "[str]"], "kept({}, {})"),                           # takes both owned
    ("kept_three", "S", ["str", "str", "str"], "kept_three({}, {}, {})"),
    ("kept_generic", "[str]", ["str", "str"], "listed({}, {})"),
    ("kept_generic_struct", "[S]", ["S", "S"], "listed({}, {})"),
    ("lent", "str", ["str", "[str]"], "lent({}, {})"),
    ("handed", "str", ["S", "str"], "handed({}, {})"),                         # by value (D88)
    ("handed_both", "str", ["S", "E"], "handed_both({}, {})"),
    ("method", "S", ["S", "str"], "{}.with({})"),
    ("method_handed", "str", ["S", "S"], "{}.joined({})"),
    ("method_changing", "str", ["str", "[str]"], "box.put({}, {})"),
    ("object_method", "str", ["any T", "str"], "{}.told({})"),
    ("function_value", "str", ["(str) -> str", "str"], "{}({})"),
    ("function_value_two", "S", ["str", "[str]"], "keeper({}, {})"),
    ("struct", "S", ["str", "[str]"], "S {{ a: {}, b: {} }}"),
    ("struct_nested", "Deep", ["S", "str", "R"], "Deep {{ s: {}, t: {}, r: {} }}"),
    ("variant", "E", ["str", "[str]"], "E.Two({}, {})"),
    ("variant_of_structs", "E", ["S", "Option<str>"], "E.More({}, {})"),
    ("recursive", "R", ["R", "str", "R"], "R.Node({}, {}, {})"),
    ("tuple", "(str, [str])", ["str", "[str]"], "({}, {})"),
    ("list", "[str]", ["str", "str", "str"], "[{}, {}, {}]"),
    ("list_of_structs", "[S]", ["S", "S"], "[{}, {}]"),
    ("list_of_boxes", "[R]", ["R", "R"], "[{}, {}]"),
    ("map", "[str: str]", ["str", "str", "str", "str"], "[{}: {}, {}: {}]"),
    ("map_of_structs", "[str: S]", ["str", "S"], "[{}: {}]"),
    ("object", "any T", ["str", "[str]"], "(S {{ a: {}, b: {} }} as any T)"),
    ("partial", "(str) -> str", ["str", "str"], "between({}, _, {})"),
    ("partial_method", "(str) -> str", ["S", "str"], "{}.about({}, _)"),
    ("partial_value", "(str) -> str", ["str", "str"], "middle({}, _, {})"),
    ("partial_called", "(str) -> str", ["(str) -> str", "str"], "through({}, _, {})"),
    ("composed", "(str) -> str", ["(str) -> str", "(str) -> str"], "({} >> {})"),
    ("concat", "str", ["str", "str"], "({} + {})"),
    ("hole", "str", ["str", "str"], "format(\"{{}}/{{}}\", {}, {})"),
    ("equal", "int", ["S", "S"], "(if ({} == {}) {{ 1 }} else {{ 0 }})"),
    ("equal_handed", "int", ["Eqs", "Eqs"], "(if ({} == {}) {{ 1 }} else {{ 0 }})"),
    ("index", "str", ["[str]", "int"], "{}[{} % 1]"),
    ("map_value", "str", ["[str: str]", "str"], "{}.get_or({}, \"none\")"),
    ("pushed", "[str]", ["str", "str"], "(match i {{ _ => {{\n    var xs = [\"x\"]\n    xs.push(kept_three(\"a\", {}, {}).a)\n    xs\n}} }})"),
    ("stored", "[str: str]", ["str", "str"], "(match i {{ _ => {{\n    var m = [\"x\": \"y\"]\n    m[{}] = {}\n    m\n}} }})"),
    ("replaced", "[S]", ["str", "[str]", "int"], "(match i {{ _ => {{\n    var ss = [s]\n    ss[0] = S {{ a: {}, b: {} }}\n    ss[{} % 1].a = \"n\"\n    ss\n}} }})"),
    ("pipe", "str", ["str", "[str]"], "({} |> lent({}))"),
    ("actor", "A", ["str", "[str]"], "A {{ name: {}, kept: {} }}"),
]
# those of an async function: what is called is awaited
AWAITED = [
    ("awaited", "S", ["str", "[str]"], "(await waits({}, {}))"),
    ("awaited_struct", "str", ["S", "S"], "(await waits_struct({}, {}))"),
    ("awaited_method", "str", ["S", "str"], "(await {}.later({}))"),
    ("awaited_object", "str", ["any L", "str"], "(await {}.later({}))"),
    ("awaited_value", "S", ["str", "[str]"], "(await waiter({}, {}))"),
    ("actor_plain", "str", ["str", "[str]"], "(await act.keep({}, {}))"),
    ("actor_async", "str", ["str", "S"], "(await act.keep_later({}, {}))"),
    ("actor_made", "str", ["str", "[str]", "str"], "(await A {{ name: {}, kept: {} }}.keep({}, []))"),
]
SHOWN |= {"[S]": '{}.map((s) => s.shown()).join(";")', "[R]": '{}.map((r) => r.shown()).join(";")', "[str: S]": "{}.values()[0].shown()",
          "Deep": "{}.shown()", "Eqs": "{}.a", "A": '"actor"', "any L": '"L"'}
MADE |= {"Eqs": "Eqs {{ a: {} }}", "any L": "(S {{ a: {}, b: [] }} as any L)"}

PRELUDE = """
#derive(Eq)
struct S { a: str, b: [str] }
enum E { One(str), Two(str, [str]), More(S, Option<str>) }
enum R { Leaf, Node(R, str, R) }
struct Deep { s: S, t: str, r: R }
struct Eqs { a: str }
struct Box { kept: [str], text: str }
trait T { fun shown(self) -> str fun told(self, x: str) -> str }
actor A { name: str, kept: [str] }

fun gate<V>(leaves: bool, v: V) -> Option<V> { return if leaves { None } else { Some(v) } }
fun kept(a: str, b: [str]) -> S { return S { a: a, b: b } }
fun kept_three(a: str, b: str, c: str) -> S { return S { a: a, b: [b, c] } }
fun listed<V>(a: V, b: V) -> [V] { return [a, b] }
fun lent(a: str, b: [str]) -> str { return f"{a.len()}:{b.len()}" }
fun handed(s: S, x: str) -> str {
    if x.len() > 3 { become handed(S { a: x[1:], b: s.b }, x[2:]) }
    return s.shown() + x
}
fun handed_both(s: S, e: E) -> str {
    if s.a.len() > 3 { become handed_both(S { a: s.a[2:], b: s.b }, E.More(s, None)) }
    return s.shown() + e.shown()
}
fun after(a: str, b: str) -> str { return a + ">" + b }
fun between(a: str, b: str, c: str) -> str { return a + "<" + b + ">" + c }
fun through(f: (str) -> str, a: str, b: str) -> str { return f(a) + b }
fun shown_pair(p: (str, [str])) -> str { return p.0 + p.1.join(",") }
fun shown_map(m: [str: str]) -> str {
    var out = ""
    for k in m { out += k + ":" + m[k] + "," }
    return out
}

impl S {
    fun with(self, x: str) -> S { return S { a: x, b: self.b.concat([self.a]) } }
    fun joined(self, o: S) -> str {
        if o.a.len() > 3 { become S { a: o.a[2:], b: o.b }.joined(self.cut()) }
        return self.shown() + o.shown()
    }
    fun cut(self) -> S { return S { a: self.a[:2], b: self.b } }
    fun about(self, x: str, y: str) -> str { return self.a + x + y }
}
impl T for S {
    fun shown(self) -> str { return self.a + "(" + self.b.join(",") + ")" }
    fun told(self, x: str) -> str { return x + self.a }
}
impl T for str {
    fun shown(self) -> str { return "'" + self }
    fun told(self, x: str) -> str { return self + x }
}
impl E {
    fun shown(self) -> str {
        return match self { One(a) => "1" + a, Two(a, b) => "2" + a + b.join(","), More(s, o) => "3" + s.shown() + o.unwrap_or("-") }
    }
}
impl R {
    fun shown(self) -> str { return match self { Leaf => ".", Node(l, x, r) => "[" + l.shown() + x + r.shown() + "]" } }
}
impl Deep { fun shown(self) -> str { return self.s.shown() + self.t + self.r.shown() } }
impl Eq for Eqs {
    fun eq(self, o: Eqs) -> bool {
        if o.a.len() > 3 { become Eqs { a: self.a[1:] }.eq(Eqs { a: o.a[1:] }) }
        return self.a == o.a
    }
}
impl Box {
    fun put(var self, a: str, b: [str]) -> str {
        self.kept = b
        self.text = a
        return self.text + self.kept.join(",")
    }
    // a new value in place of what an operand before it read
    fun turn(var self) -> str {
        self.kept = [f"t{self.kept.len()}"]
        self.text = f"u{self.text.len()}"
        return self.text
    }
}
"""

AWAITING = """
import std.task as task
trait L { async fun later(self, x: str) -> str }
impl L for S {
    async fun later(self, x: str) -> str {
        await task.yield()
        return self.a + x
    }
}
async fun waits(a: str, b: [str]) -> S {
    await task.yield()
    return S { a: a, b: b }
}
async fun waits_struct(s: S, t: S) -> str {
    await task.yield()
    return s.shown() + t.shown()
}
impl A {
    fun keep(var self, a: str, b: [str]) -> str {
        self.name = a
        self.kept = b
        return self.name + self.kept.join(",")
    }
    async fun keep_later(var self, a: str, s: S) -> str {
        await task.yield()
        return a + s.shown()
    }
}
"""


class Case:
    def __init__(self, k: int, seed: str, awaits: bool):
        self.k, self.awaits = k, awaits
        self.forms = AWAITED + FORMS if awaits else FORMS
        self.rng = random.Random(f"{seed}:{k}:{awaits}")
        self.leaves = 0

    def operand(self, t: str, depth: int) -> str:
        """An expression of type `t` that leaves nowhere, unless one inside
        does."""
        rng = self.rng
        named = {"str": ["text", "box.text", "words[0]"], "[str]": ["words", "box.kept"], "S": ["s"]}.get(t, [])
        r = rng.random()
        if named and r < 0.3:
            return rng.choice(named)
        if depth and r < 0.75:
            made = [f for f in FORMS if f[1] == t]
            if made:
                return self.form(rng.choice(made), depth - 1, 0.25)
        if t == "str":
            return rng.choice(['f"{at}x"', 'f"{i}yz"', "(text + words[1])", "box.turn()"])
        return MADE[t].format(self.operand("str", 0))

    def leaving(self, v: str) -> str:
        """`v`, or out of here."""
        p = self.leaves
        self.leaves += 1
        how = self.rng.choice(["try", "try", "return", "break", "continue"])
        if how == "try":
            return f"gate(at == {p}, {v})?"
        away = {"return": f'return Some(out + "r{p}")'}.get(how, how)
        return f"(match i {{ _ => {{\n    if at == {p} {{ {away} }}\n    {v}\n}} }})"

    def form(self, form: tuple, depth: int, often: float, must: bool = False) -> str:
        _, _, types, text = form
        sure = self.rng.randrange(1, len(types)) if must else -1
        out = []
        for i, t in enumerate(types):
            v = self.operand(t, depth)
            out.append(self.leaving(v) if i == sure or self.rng.random() < often else v)
        return text.format(*out)

    def build(self) -> tuple[str, str, str]:
        """The case's name, its declarations and the statements that run it."""
        form = self.forms[self.k % len(self.forms)]
        value = self.form(form, 2, 0.2, must=True)
        fun, wait = ("async fun", "await ") if self.awaits else ("fun", "")
        name = f"{form[0]}_{self.k}"
        decls = [f"{fun} case{self.k}(at: int) -> Option<str> {{", '    var out = ""', '    let text = f"t{at}"', '    let words = [f"w{at}", "v"]',
                 '    let s = S { a: f"s{at}", b: words }', "    let keeper = kept", "    let middle = between"]
        if self.awaits:
            decls += ["    let waiter = waits", '    let act = A { name: "n", kept: [] }']
        decls += ["    for i in 0..2 {", '        var box = Box { kept: [f"k{i}", "l"], text: f"b{i}" }',
                  f"        let v = {value}".replace("\n", "\n        "), f"        out += {SHOWN[form[1]].format('v')} + box.text",
                  "    }", "    return Some(out)", "}"]
        run = f"for at in 0..{self.leaves + 1} {{\n    print(({wait}case{self.k}(at)).unwrap_or(\"none\"))\n}}"
        return name, "\n".join(decls), run


def case(k: int, seed: str, awaits: bool = False) -> tuple[str, str, str]:
    return Case(k, seed, awaits).build()
