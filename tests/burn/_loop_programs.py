"""Programs of loops that index lists (MYLA-1919), made from a seed: ranges and
counters from and to anything, of every integer type; indexes that are the
counter, sums and products with it, or another list's elements; lists that are
read, written, grown, replaced and shared in the loop, in variables, behind
`var self` (a struct's or the list's own) and in lists; branches, `break`, `continue` and `return`. Whether
such a program traps, where, and what it printed before depends on every index
being tested where it is used. Half the functions have loops that mostly stay in
bounds (`near_loop`), as most of the others' end in their first few turns. The first argument picks a case (one function
and its arguments), as a trap ends the program."""
from __future__ import annotations

import random
import re

HEAD = """import std.process as process

struct Pair { a: int, b: float64, c: int64 }
struct Box { n: int, data: [int], small: [uint8], rows: [[int]], at: int }

fun ints(n: int, k: int) -> [int] {
    var out: [int] = []
    for i in 0..n { out.push(i * 7 + k) }
    return out
}
fun bytes(n: int, k: int) -> [uint8] {
    var out: [uint8] = []
    for i in 0..n { out.push((i * 5 + k) as uint8) }
    return out
}
fun floats(n: int, k: int) -> [float64] {
    var out: [float64] = []
    for i in 0..n { out.push((i * 3 + k) as float64 * 0.5) }
    return out
}
fun pairs(n: int, k: int) -> [Pair] {
    var out: [Pair] = []
    for i in 0..n { out.push(Pair { a: i + k, b: i as float64, c: (k - i) as int64 }) }
    return out
}
fun grid(n: int, m: int) -> [[int]] {
    var out: [[int]] = []
    for i in 0..n { out.push(ints(m, i)) }
    return out
}
// rows that are one list
fun shared(n: int, m: int) -> [[int]] {
    let row = ints(m, 1)
    var out: [[int]] = []
    for i in 0..n { out.push(row) }
    return out
}
fun box(n: int, k: int) -> Box { return Box { n: n, data: ints(n, k), small: bytes(n + 1, k), rows: shared(3, n), at: k } }
fun mix(h: int, v: int) -> int { return h.wrapping_mul(31).wrapping_add(v) }
fun sum(xs: [int]) -> int {
    var h = xs.len()
    for x in xs { h = mix(h, x) }
    return h
}
fun sums(g: [[int]]) -> int {
    var h = g.len()
    for r in g { h = mix(h, sum(r)) }
    return h
}
fun byte_sum(xs: [uint8]) -> int {
    var h = xs.len()
    for x in xs { h = mix(h, x as int) }
    return h
}
fun float_sum(xs: [float64]) -> float64 {
    var h = 0.0
    for x in xs { h = h * 0.5 + x }
    return h
}
fun pair_sum(xs: [Pair]) -> int {
    var h = xs.len()
    for x in xs { h = mix(mix(h, x.a), (x.b as int) + (x.c as int)) }
    return h
}
"""

# offsets that wrap, or that only a product or a second offset brings back
FAR = [2147483647, -2147483648, -2147483645, 1073741824, 2000000000, -7, 40]


class LoopPrograms:
    def __init__(self, seed: int, functions: int = 6, calls: int = 5) -> None:
        self.r = random.Random(seed)
        self.functions, self.calls = functions, calls
        self.names = 0
        self.method = False
        self.of_list = False            # a method of `[int]`, whose list `self` is
        self.places: list[str] = []
        self.olds: list[str] = []       # names for what a list was before a loop
        self.cases = 0

    def fresh(self, stem: str) -> str:
        self.names += 1
        return f"{stem}{self.names}"

    # -- expressions -----------------------------------------------------------

    def term(self, i: str) -> str:
        """An int with the counter `i` in it, mostly."""
        r, k = self.r, self.r.randrange(4)
        if self.places and r.random() < 0.2:
            # a member of a struct, which the loop may change
            p = r.choice(self.places)
            return r.choice([f"{p}.at + {i}", f"{i} + {p}.at", f"{p}.at", f"{p}.n - 1 - {i}", f"{p}.at * 2 + {i}"])
        return r.choice([i, i, i, i, f"{i} + {k}", f"{i} + {k}", f"{i} - {k}", f"{k} + {i}", f"a + {i}", f"{i} + a", f"a + {i} - {k}",
                         f"n - 1 - {i}", f"b - {i}", f"2 * {i}", f"{i} * 2 + {k}", f"({i} << 1) + 1", f"4 * {i} + {k}", f"3 * {i}",
                         f"a * b + {i}", f"(a + 1) * n + {i}", f"{i} * a", f"{i} * a + b", f"a", f"b + {k}", f"a - b", f"{k}",
                         f"f.wrapping_add({i})", f"{i}.wrapping_sub(f)", f"f.wrapping_mul(b).wrapping_add({i})", f"f.wrapping_add(e).wrapping_add({i})",
                         f"{i} / 2", f"{i} % 3", f"{i} & 3"])

    def index(self, counters: list[str]) -> str:
        r = self.r
        text = self.term(r.choice(counters[-2:]))
        if r.random() < 0.05:
            text = f"{text} + (if h % 2 == 0 {{ 1 }} else {{ 0 }})"
        kind = r.random()
        if kind < 0.08:
            return f"({text}) as int64"
        if kind < 0.12:
            return f"(({text}) & 255) as uint8"
        if kind < 0.16:
            return f"(({text}) as int64) + (a as int64)"
        if kind < 0.2:
            return f"xs[{text}] % 7"
        return text

    def value(self, counters: list[str]) -> str:
        """An int read somewhere, maybe out of bounds."""
        r, x = self.r, self.index(counters)
        lists = ["xs", "xs", "ys", "out", "out", *3 * self.olds]
        here = [f"{r.choice(lists)}[{x}]", f"{r.choice(lists)}[{x}]", f"g[{r.choice(['a', 'b', '0', '1'])}][{x}]", f"g[{x}][{r.randrange(3)}]",
                f"(ps[{x}].a + (ps[{x}].c as int))", f"(ds[{x}] as int)", f"(bs[{x}] as int)", f"(text[{x}] as int)", f"it.data[{x}]",
                f"(it.small[{x}] as int)", f"it.rows[{r.choice(['0', 'b'])}][{x}]", "xs.len()", r.choice(counters)]
        for p in self.places:
            here += [f"{p}.data[{x}]", f"{p}.data[{x}]", f"{p}.data[{x}]", f"({p}.small[{x}] as int)", f"{p}.rows[1][{x}]", f"{p}.n", f"{p}.at"]
        # a condition's own 0 or 1 (MYLA-2351), the counter's among them
        here += [f"(if {i} {r.choice(['<', '>=', '=='])} {r.choice(['a', 'b', 'n', '2'])} {{ {yes} }} else {{ {no} }})"
                 for i, (yes, no) in [(r.choice(counters), r.choice([("1", "0"), ("0", "1"), ("-1", "0")]))]]
        # sums that overflow, but where it doesn't get there
        here += [f"(f + {self.term(counters[-1])})", f"({x} - {r.choice('ef')})" if " as " not in x and "xs" not in x else "h"]
        return r.choice(here)

    def condition(self, counters: list[str]) -> str:
        r, i = self.r, self.r.choice(counters)
        return r.choice([f"{i} % {r.randrange(2, 4)} == {r.randrange(2)}", f"{i} > {r.randrange(6)}", f"h % 3 == {r.randrange(3)}",
                         f"{i} + 1 < xs.len()", f"{i} < xs.len()", f"{i} > 0", f"a < {r.randrange(4)}", f"{self.value(counters)} % 5 == 1"])

    def sided(self, i: str) -> list[str]:
        """An element behind a test that says where the counter is, or
        doesn't quite."""
        r, xs = self.r, self.r.choice(["xs", "xs", "out", "ys", "g[b]"])
        k = r.choice(["1", "1", "2", "a", "b"])
        test, x = r.choice([(f"{i} >= {k}", f"{i} - {k}"), (f"{i} > 0", f"{i} - 1"), (f"{i} != 0", f"{i} - 1"), (f"{i} + {k} < {xs}.len()", f"{i} + {k}"),
                            (f"{k} <= {i}", f"{i} - {k}"), (f"{i} < {xs}.len() - 1", f"{i} + 1"), (f"{i} < {xs}.len()", i), (f"{i} < n - {k}", f"{i} + {k}"),
                            (f"{i} - {k} >= 0", f"{i} - {k}"), (f"{i} * 2 < n", f"{i} * 2"), (f"f.wrapping_add({i}) >= 0", f"f.wrapping_add({i})"), (f"n - {i} > 1", f"n - {i} - 2")])
        if r.random() < 0.15:
            x = f"{x} - 1"
        use = r.choice([f"h = mix(h, {xs}[{x}])", f"h = mix(h, {xs}[{x}])", f"out[{x}] = h & 31"])
        shape = r.random()
        if shape < 0.5:
            return [f"if {test} {{ {use} }}"]
        if shape < 0.7:
            return [f"if {test} && {xs}[{x}] != 2 {{ h = mix(h, 5) }}"]
        wrong = {">=": "<", "<=": ">", ">": "<=", "<": ">=", "!=": "=="}
        op = next(o for o in ("!=", ">=", "<=", ">", "<") if f" {o} " in test)
        return [f"if {test.replace(f' {op} ', f' {wrong[op]} ')} {{ h = mix(h, 1) }} else {{ {use} }}"]

    # -- statements ------------------------------------------------------------

    def statement(self, counters: list[str], depth: int, tail: str) -> list[str]:
        """`tail`: what a `continue` has to run first (a `while`'s step)."""
        r = self.r
        if r.random() < 0.12:
            return self.sided(counters[-1])
        kind = r.random()
        if kind < 0.3:
            return [f"h = mix(h, {self.value(counters)})"]
        if kind < 0.36:
            t = self.fresh("t")
            return [f"let {t} = {self.term(counters[-1])}", f"h = mix(h, xs[{t}])", f"out[{t}] = h & 255"]
        if kind < 0.62:
            x, v = self.index(counters), self.value(counters)
            targets = [f"out[{x}] = {v}", f"out[{x}] = {v}", f"out[{x}] = mix(out[{x}], {v})", f"g[{r.choice('ab1')}][{x}] = {v}",
                       f"g[b][{x}] = mix(g[a][{x}], 3)", f"bs[{x}] = ({v} & 127) as uint8", f"ds[{x}] = ds[{x}] * 0.5 + 1.25",
                       f"ps[{x}].b = ps[{x}].b + 0.5", f"ps[{x}].a = {v}", f"ps[{x}] = Pair {{ a: h, b: 1.5, c: 2 }}"]
            for p in self.places:
                targets += [f"{p}.data[{x}] = {v}", f"{p}.data[{x}] = mix({p}.data[{x}], {v})", f"{p}.rows[b][{x}] = {v}",
                            f"{p}.small[{x}] = (h & 63) as uint8"]
            return [r.choice(targets)]
        if kind < 0.68:
            kept = self.fresh("kept")
            changes = [["if out.len() < 90 { out.push(h & 63) }"], ["if out.len() > 2 { h = mix(h, out.pop()) }"], ["out = xs"], [f"let {kept} = out", "out[0] = 5", f"h = mix(h, {kept}[0])"],
                       ["g[1] = g[0]"], ["g[b] = xs"], ["if g.len() < 90 { g.push(out) }"], ["at += 1", "h = mix(h, xs[at])"], ["h = mix(h, xs[at])", "at += 1"],
                       ["h = mix(h, helper(xs, h & 3))"], [f"if h % 7 == 1 {{ at += 1 }}"], ["at += 2", "out[at] = 1"]]
            for p in self.places:
                x = self.index(counters)
                changes += [[f"{p}.at += 1"], [f"{p}.at += 1"], [f"{p}.n -= 1"], [f"if {p}.data.len() < 90 {{ {p}.data.push(3) }}"], [f"{p}.data = out", f"{p}.data[0] = 9", "h = mix(h, out[0])"],
                            [f"h = mix(h, {p}.count(h & 7))"], [f"out = {p}.data", f"{p}.data[{x}] = 1", "h = mix(h, out[0])"],
                            [f"let {kept} = {p}.data", f"{p}.data[{x}] = 5", f"h = mix(h, {kept}[{x}])"], [f"{p}.rows[0] = {p}.rows[b]"]]
            return r.choice(changes)
        if kind < 0.8:
            inner = self.statement(counters, 0, tail)
            other = self.statement(counters, 0, tail) if r.random() < 0.3 else []
            return [f"if {self.condition(counters)} {{", *("    " + line for line in inner), *(["} else {", *("    " + line for line in other)] if other else []), "}"]
        if kind < 0.88:
            leave = r.choice(["break", "return h", "continue"])
            return [f"if {self.condition(counters)} {{ {tail + '; ' if leave == 'continue' and tail else ''}{leave} }}"]
        if depth > 0:
            return self.loop(counters, depth - 1)
        return [f"h = mix(h, {self.value(counters)})"]

    def body(self, counters: list[str], depth: int, tail: str = "") -> list[str]:
        out: list[str] = []
        for _ in range(self.r.choice([1, 1, 2, 2, 3])):
            out += self.statement(counters, depth, tail)
        return ["    " + line for line in out]

    def loop(self, counters: list[str], depth: int) -> list[str]:
        """A loop, sometimes with something right before it that makes what
        was read of the lists before untrue."""
        r = self.r
        if r.random() < 0.25:
            m, xs = self.fresh("m"), r.choice(["out", "out", *[f"{p}.data" for p in self.places]])
            change = r.choice([f"if {xs}.len() > 0 {{ h = mix(h, {xs}.pop()) }}", f"{xs}.push(1)", f"{xs} = ys", "at += 1", f"{xs} = ints(2, 1)"])
            return [f"let {m} = {xs}.len()", change, *self.plain_loop(counters, depth, m)]
        if r.random() < 0.25:
            old, xs = self.fresh("old"), r.choice(["out", "out", *[f"{p}.data" for p in self.places]])
            self.olds.append(old)
            lines = self.plain_loop(counters, depth, f"{old}.len()")
            self.olds.pop()
            return [f"if n > 7 {{ {xs} = ys }}", f"let {old} = {xs}", *lines]
        return self.plain_loop(counters, depth, "n")

    def plain_loop(self, counters: list[str], depth: int, known: str) -> list[str]:
        r, i = self.r, self.fresh("i")
        start = r.choice(["0", "0", "0", "0", "1", "1", "2", "a", "-1", "n - 2"])
        end = r.choice(["n", "n", "xs.len()", "xs.len()", "xs.len() - 1", "out.len()", "n - 1", "xs.len() + 1", "n / 2", "b", "it.n", "5", known, known, known, "g[b].len()", "g[0].len()"])
        kind = r.random()
        if kind < 0.6:
            return [f"for {i} in {start}..{end} {{", *self.body([*counters, i], depth), "}"]
        if kind < 0.7:
            t, s = r.choice([("int64", "i64"), ("uint8", "u8"), ("uint32", "u32"), ("int16", "i16"), ("uint64", "u64")])
            w = self.fresh("w")
            if r.random() < 0.3:
                # a narrow index that wraps, in a list long enough for both
                x = f"{w}.wrapping_{r.choice(['add', 'mul'])}({r.randrange(100, 254) if t == 'uint8' else r.randrange(1, 9)}{s})"
                return [f"let long{i} = ints(300, 1)", f"for {w} in {r.randrange(2)}{s}..({r.randrange(3, 15)}{s}) {{", f"    h = mix(h, long{i}[{x}])", "}"]
            return [f"for {w} in {r.randrange(2)}{s}..((({end}) & 15) as {t}) {{", f"    let {i} = {w} as int", f"    h = mix(h, {r.choice(['xs', 'out'])}[{w}])",
                    *self.body([*counters, i], depth), "}"]
        if kind < 0.8:
            return [f"for {i} in {r.choice(['ys', 'xs', 'g[0]'])} {{", *self.body([*counters, i], depth), "}"]
        if kind < 0.89:
            return self.down_loop(counters, depth, i, end)
        body = self.body([*counters, i], depth, f"{i} += 1")
        by = r.choice(["1", "1", "1", "2", "4", "(b & 3) + 1", "stride"])
        until = r.choice([f"{i} < {end}", f"{i} < {end}", f"{i} < n - {r.randrange(3)}", f"{i} <= {end}", f"{end} > {i}", f"{i} + {by if by.isdigit() else 2} <= {end}"])
        if r.random() < 0.4:
            until = self.two_tests(until, [*counters, i])
        body = [line.replace(f"{i} += 1;", f"{i} += {by};") for line in body]
        # the step at the end, at the start or between
        k = r.choice([len(body), len(body), 0])
        first = [f"let stride = (a & 1) + {r.randrange(1, 4)}"] if by == "stride" else []
        return ["if true {", *("    " + line for line in [*first, f"var {i} = {start}", f"while {until} {{", *body[:k], f"    {i} += {by}", *body[k:], "}"]), "}"]

    def two_tests(self, until: str, counters: list[str]) -> str:
        """`until` and something read, usually behind it."""
        r = self.r
        value = r.choice([self.value(counters), f"xs[{counters[-1]}]", f"out[{counters[-1]}]", f"text[{counters[-1]}]"])
        other = r.choice([f"{value} != {r.randrange(9)}", f"({value} & 3) != 1", f"({value} & 1) == 0 || {self.value(counters)} > 3", f"{counters[-1]} < {r.choice('nb')}"])
        other = f"({other})" if "||" in other else other
        return r.choice([f"{until} && {other}", f"{until} && {other}", f"{until} && {other}", f"{other} && {until}"])

    def down_loop(self, counters: list[str], depth: int, i: str, start: str) -> list[str]:
        r = self.r
        by = r.choice(["1", "1", "1", "2", "3", "(b & 3) + 1", "stride"])
        to = r.choice(["0", "0", "0", "a", "1", "-1", "n - 3"])
        t = r.choice(["int", "int", "int", "int", "int8", "uint8", "uint64", "int64"]) if by.isdigit() else "int"
        if t != "int":
            # another integer type, whose smallest number it may go past
            # (`turns`: and round again)
            s, w = {"int8": "i8", "uint8": "u8", "uint64": "u64", "int64": "i64"}[t], self.fresh("w")
            turns = self.fresh("turns")
            by, x = r.choice([f"{by}{s}", f"{by}{s}", f"{7 * int(by)}{s}"]), r.choice([w, w, f"{w}.wrapping_sub(1{s})", f"{w}.wrapping_add(1{s})", f"({w} as int) + {r.choice([0, 128])}"])
            return ["if true {", f"    let long{i} = ints({r.choice([40, 300])}, 1)", f"    var {w} = ({r.choice([start, '27', '120'])}) as {t}", f"    var {turns} = 0",
                    f"    while {w} {r.choice(['>', '>=', '>='])} {r.choice(['0', '0', '1', '3'])}{s} {{", f"        h = mix(h, long{i}[{x}])", f"        {w} = {w}.wrapping_sub({by})",
                    f"        {turns} += 1", f"        if {turns} > 300 {{ break }}", "    }", "}"]
        until = r.choice([f"{i} > {to}", f"{i} > {to}", f"{i} >= {to}", f"{i} >= {to}", f"{to} < {i}", f"{i} - {by if by.isdigit() else 2} >= {to}"])
        if r.random() < 0.3:
            until = self.two_tests(until, [*counters, i])
        body = [line.replace(f"{i} -= 1;", f"{i} -= {by};") for line in self.body([*counters, i], depth, f"{i} -= 1")]
        k = r.choice([len(body), 0, 0])
        first = [f"let stride = (a & 1) + {r.randrange(1, 4)}"] if by == "stride" else []
        return ["if true {", *("    " + line for line in [*first, f"var {i} = {start}{r.choice(['', '', ' - 1'])}", f"while {until} {{", *body[:k], f"    {i} -= {by}", *body[k:], "}"]), "}"]

    # -- loops that mostly stay in bounds -----------------------------------------

    def near(self, i: str, xs: str) -> str:
        """An index about where the loop is."""
        return self.r.choice([i, i, i, i, f"{i} + 1", f"{i} - 1", f"{i} + a", f"{i} - a", f"{i} - b", f"a + {i} - b", f"2 * {i}", f"n - {i}", f"n - 1 - {i}",
                              f"{xs}.len() - 1 - {i}", f"{i} * a + b", f"{i} * 3 - b",
                              f"{i} * b", f"a + {i} * b", f"{i} * (a + 1) - a", f"({i} - 1) * b + b", f"{i} * a * 2 + 1", f"{i} * b + {i}", f"{i} * (2 - a) + b"])

    def reads(self, i: str) -> list[str]:
        """What a turn does before or behind the counter's step."""
        r, out = self.r, []
        for _ in range(r.choice([1, 1, 2])):
            xs = r.choice(["xs", "xs", "out", "out", "ys", "g[b & 1]", "bs"])
            x, k = self.near(i, xs), r.choice(["1", "2", "a", "b"])
            use = f"h = mix(h, {xs}[{x}]{' as int' if xs == 'bs' else ''})" if r.random() < 0.8 else f"out[{x}] = (h & 7) + {i}"
            guard, y = r.choice([(f"{i} > 0", f"{i} - 1"), (f"{i} != 0", f"{i} - 1"), (f"{i} >= {k}", f"{i} - {k}"), (f"{k} <= {i}", f"{i} - {k}"), (f"{i} + {k} < {xs}.len()", f"{i} + {k}"),
                                 (f"{i} < {xs}.len()", i), (f"{i} < {xs}.len() - {k}", f"{i} + {k}"), (f"{i} - {k} >= 0", f"{i} - {k}"), (f"n - {i} > 1", f"n - {i} - 2"), (f"{i} * 2 < n", f"{i} * 2"),
                                 (f"{i} == {k}", f"{i} + a"), (f"{i} <= {k}", f"{k} - {i}"), (f"{i} < {k}", f"{k} - {i} - 1"), (f"{i}.wrapping_add(f) > e", f"{i} & 7"),
                                 (f"{i}.wrapping_add(f) >= 0", f"{i}.wrapping_add(f)"), (f"{i} < a", x), (f"{i} > b", x)])
            behind = f"h = mix(h, {xs}[{y}]{' as int' if xs == 'bs' else ''})"
            if r.random() < 0.15:
                behind = behind.replace(f"[{y}]", f"[{y} {r.choice('+-')} 1]")
            kind = r.random()
            if kind < 0.45:
                out.append(use)
            elif kind < 0.7:
                out.append(f"if {guard} {{ {behind} }}")
            elif kind < 0.8:
                out.append(f"if {guard} {{ h = mix(h, 1) }} else {{ {use} }}")
            elif kind < 0.9:
                out += [f"if {guard} {{ {behind} }}", use]
            else:
                out += [f"if {guard} && {xs}[{y}] != 3 {{", f"    {use}", "}"]
        return out

    def near_loop(self) -> list[str]:
        r, i = self.r, self.fresh("i")
        xs = r.choice(["xs", "xs", "out", "ys", "text"])
        if r.random() < 0.25:
            return [f"for {i} in {r.choice(['0', '0', '1', 'a'])}..{r.choice(['n', 'n - 1', 'xs.len()', 'out.len()', 'b + 4'])} {{", *("    " + line for line in self.reads(i)), "}"]
        by = r.choice(["1", "1", "1", "1", "2", "3", "b", "(a & 1) + 1"])
        if by == "b":
            # (0 at times: a loop without an end but for its turns)
            by = "stride"
        up = r.random() < 0.55
        if up:
            start, end = r.choice(["0", "0", "1", "a", "a - 1"]), r.choice(["n", "n", "n - 1", "xs.len()", "ys.len()", f"{xs}.len()", "a + 5"])
            until = r.choice([f"{i} < {end}", f"{i} < {end}", f"{i} <= {end}", f"{end} > {i}", f"{i} + 2 < {end}", f"{i} < n && {i} < {end}"])
        else:
            start, end = r.choice(["n", "n - 1", "n + 1", "ys.len()", f"{xs}.len()", f"{xs}.len() - 1", "a + 5"]), r.choice(["0", "0", "0", "1", "a", "b", "-1", "n - 4"])
            until = r.choice([f"{i} > {end}", f"{i} > {end}", f"{i} >= {end}", f"{i} >= {end}", f"{end} < {i}", f"{i} - 2 >= {end}", f"{i} - 1 > {end}", f"{i} > b && {i} > {end}"])
        x = r.choice([i, i, i, self.near(i, xs)])
        value = r.choice([f"{xs}[{x}] != {r.randrange(9, 40)}", f"({xs}[{x}] & 7) != {r.randrange(8)}", f"{xs}[{x}] >= 0" if xs != "text" else f"text[{x}] < 200", f"({xs}[{x}] == 9 || {xs}[{i}] != 16)"])
        kind = r.random()
        test = until if kind < 0.45 else f"{until} && {value}" if kind < 0.9 else f"{value} && {until}"
        step = [f"{i} {'+' if up else '-'}= {by}"]
        split = r.random()
        body = [*self.reads(i), *step] if split < 0.4 else [*step, *self.reads(i)] if split < 0.8 else [*self.reads(i), *step, *self.reads(i)]
        if split > 0.95:
            body = step
        turns = [f"turns{i} += 1", f"if turns{i} > 60 {{ break }}"] if by == "stride" else []
        if kind >= 0.3 and kind < 0.45 and by != "stride":
            # the test at the end, or in the middle, of a turn
            op = next(o for o in (">=", "<=", ">", "<") if f" {o} " in until.split(" && ")[0])
            leave = [f"if {until.split(' && ')[0].replace(f' {op} ', {'>=': ' < ', '<=': ' > ', '>': ' <= ', '<': ' >= '}[op])} {{ break }}"]
            skip = [f"if {i} == {r.choice(['a', 'b', '3', 'n'])} {{ continue }}"] if r.random() < 0.2 else []
            body = [*self.reads(i), *step, *skip, *leave] if r.random() < 0.6 else [*step, *skip, *leave, *self.reads(i)]
            test = "true"
        lines = [f"var {i} = {start}", *(["let stride = b", f"var turns{i} = 0"] if by == "stride" else []), f"while {test} {{", *("    " + line for line in [*body, *turns]), "}", f"h = mix(h, {i})"]
        return ["if true {", *("    " + line for line in lines), "}"]

    # -- the program -----------------------------------------------------------

    def size(self) -> str:
        return self.r.choice(["n", "n + 1", "2 * n + 4", "40", "40"])

    def function(self, k: int) -> list[str]:
        r = self.r
        self.method = r.random() < 0.35
        self.of_list = not self.method and r.random() < 0.3
        head = "var self, " if self.method or self.of_list else ""
        self.places = ["self"] if self.method else []
        local = r.random() < 0.4
        if local:
            self.places.append("own")
        lines = [f"fun f{k}({head}xs: [int], ys: [int], it: Box, text: str, a: int, b: int, n: int, e: int, f: int) -> int {{",
                 "    var h = 17", "    var at = a", "    var out = " + r.choice(["xs", "ints(n, 3)", "ys", "ints(3 * n + 5, 3)", "ints(40, 1)"]), "    var g = " + r.choice(["grid(3, n)", "shared(3, n + 1)", "grid(4, 40)", "shared(12, 12)"]),
                 f"    var bs = bytes({self.size()}, a)", f"    var ds = floats({self.size()}, b)", f"    var ps = pairs({self.size()}, a)",
                 *([f"    var own = box({self.size()}, b)"] if local else []), "    print(h + a)"]
        if r.random() < 0.5:
            # one after the other, each printing what it made
            for _ in range(r.randrange(2, 5)):
                lines += ["    " + line for line in [*self.near_loop(), "print(h)"]]
        else:
            for _ in range(r.randrange(1, 3)):
                lines += ["    " + line for line in self.loop([], r.choice([0, 1, 1, 2]))]
        lines += ["    print(h)", "    print(sum(out))", "    print(sums(g))", "    print(byte_sum(bs))", "    print(float_sum(ds))", "    print(pair_sum(ps))",
                  *(["    print(sum(own.data))", "    print(sums(own.rows))", "    print(own.at)"] if local else []), "    return mix(h, at)", "}"]
        if self.of_list:
            # `out` is the caller's list
            lines = [re.sub(r"\bout\b", "self", line) for line in lines if not line.startswith("    var out = ")]
            return ["impl [int] {", *("    " + line for line in lines), "}"]
        return ["impl Box {", *("    " + line for line in lines), "}"] if self.method else lines

    def program(self) -> str:
        r = self.r
        out, calls = [HEAD, "fun helper(xs: [int], k: int) -> int { return xs[k] + 1 }", "impl Box {",
                      "    fun count(var self, k: int) -> int {", "        self.data[0] = self.data[0] + k", "        return self.data.len()", "    }", "}"], []
        for k in range(self.functions):
            out += self.function(k)
            for _ in range(self.calls):
                n = r.choice([0, 1, 2, 3, 5, 8, 8, 9])
                m = r.choice([n, n, n + 1, max(0, n - 1), 2 * n + 4, 20, 40, 40])
                far = r.choice(FAR)
                xs = f"b{self.cases}" if self.of_list and r.random() < 0.3 else f"ints({m}, 2)"
                args = (f"{xs}, ints({r.choice([n, n + 1, 4, 40])}, 1), box({r.choice([n, n + 2, 3, 40, 40])}, 1), \"{'aé~z' * 4}\", "
                        f"{r.choice([0, 0, 0, 1, 1, 2, -1, 3])}, {r.choice([0, 1, 1, 2, 2, 3, n])}, {n}, {-far if far > -2147483648 else 0}, {far}")
                call = f"b{self.cases}.f{k}({args})" if self.method or self.of_list else f"f{k}({args})"
                first = f"var b{self.cases} = box({r.choice([n, n + 1, 4, 40])}, 4); let before = b{self.cases}.data; " if self.method else ""
                last = f"; print(sum(b{self.cases}.data)); print(sums(b{self.cases}.rows)); print(byte_sum(b{self.cases}.small)); print(sum(before))" if self.method else ""
                if self.of_list:
                    first = f"var b{self.cases} = ints({r.choice([n, n + 1, 3 * n + 5, 40])}, 3); let before = b{self.cases}; "
                    last = f"; print(sum(b{self.cases})); print(sum(before))"
                calls.append(f"    if case == \"{self.cases}\" {{ {first}let r = {call}; print(r){last} }}")
                self.cases += 1
        return "\n".join([*out, "fun main() {", "    let case = process.args()[1]", *calls, "}", ""])
