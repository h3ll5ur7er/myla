"""Generated chains of `become await` (D946, MYLA-2493):
`tests/burn/test_generated_becomes.py`.

A case has a result type and functions `(n: int, loud: bool, …)` to it, all
async: functions, methods of a struct, methods of a trait that one type meets
with an `async fun` and another with a plain one (through a bound and on an
object), those of a trait that the actor meets too, a struct with a plain
method and a text (on an object, MYLA-2491), methods of an actor (async, plain,
changing its state), async lambdas
and function values, and the `var self` methods of a struct, which go on among
themselves. A body builds some values, may wait (a turn, a sleep, a channel, an
actor, a child, a time limit), may defer something, and ends in a call by
`become await` or `return await` of any of them. `n` counts down, so a chain
ends; the endless ones end by a cancel or a time limit.

What a chain gives doesn't depend on the order of the tasks: an actor's answer
is made of what it is given and its name, its state only written; what isn't
the case's own chain is not `loud` and prints nothing. The runners are held to
each other, and the heap to be empty at the end.
"""
from __future__ import annotations

import random

DATA = ["int", "str", "str", "[str]", "S", "S", "Option<str>", "any T", "any W"]
RESULTS = ["str", "str", "int", "S", "Option<str>", "[str]"]


class Case:
    def __init__(self, k: int, seed: str):
        self.k = k
        self.rng = rng = random.Random(f"{seed}:{k}:chains")
        self.ret = rng.choice(RESULTS)
        shape = lambda: tuple(rng.choice(DATA) for _ in range(rng.choice([0, 1, 1, 2, 3])))
        # the shape of the function values too, so that a named one fits
        self.fn_shape = shape()
        self.funs = [(f"f{k}_0", self.fn_shape)] + [(f"f{k}_{i}", shape()) for i in range(1, rng.randint(3, 5))]
        self.methods = [(f"m{k}_{i}", shape()) for i in range(2)]
        self.changing = [(f"c{k}_{i}", shape()) for i in range(2)]
        self.trait = [(f"t{k}_{i}", shape()) for i in range(2)]
        self.actor = [(f"a{k}_{i}", shape()) for i in range(2)]
        self.plain = (f"p{k}", shape())
        self.endless = [f"e{k}_{i}" for i in range(2)]
        self.names = 0
        self.depth = 0

    def fresh(self, stem: str) -> str:
        self.names += 1
        return f"{stem}{self.names}"

    def ty(self, t: str) -> str:
        return {"any T": f"any T{self.k}", "any W": f"any W{self.k}", "A": f"A{self.k}"}.get(t, self.fn_type() if t == "fn" else t)

    def fn_type(self) -> str:
        return f"async ({', '.join(['int', 'bool'] + [self.ty(t) for t in self.fn_shape])}) -> {self.ret}"

    # --- values ------------------------------------------------------------------

    def value(self, t: str, ctx: list) -> str:
        rng = self.rng
        have = [x for x, u in ctx if u == t]
        if have and (rng.random() < 0.6 or t == "A"):
            return rng.choice(have)
        num = rng.choice([x for x, u in ctx if u == "int"] or ["7"])
        text = rng.choice([x for x, u in ctx if u == "str"] or ['"e"'])
        if t == "int":
            return rng.choice([str(rng.randint(0, 9)), f"({num} % 50 + {rng.randint(1, 5)})"])
        if t == "str":
            return rng.choice([f'f"{{{num}}}{rng.choice("abc")}"', f'({text}[:5] + "{rng.choice("xyz")}")', f'"{rng.choice("pq")}"'])
        if t == "[str]":
            lists = [x for x, u in ctx if u == "[str]"]
            return rng.choice([f"[{self.value('str', ctx)}, {text}]", f"{rng.choice(lists)}[:3].concat([{text}])" if lists else "[]"])
        if t == "S":
            return f"S {{ n: {num}, s: {self.value('str', ctx)}, xs: {self.value('[str]', ctx)} }}"
        if t == "Option<str>":
            return f"Some({self.value('str', ctx)})" if rng.random() < 0.7 else "none()"
        if t == "any T":
            return f"({rng.choice([self.value('S', ctx), self.value('str', ctx)])} as any T{self.k})"
        if t == "any W":
            return f"({self.value(rng.choice(['A', 'A', 'A', 'S', 'str']), ctx)} as any W{self.k})"
        if t == "A":
            return f"A{self.k} {{ name: {self.value('str', ctx)}, kept: {self.value('[str]', ctx)} }}"
        return self.function(ctx)

    def function(self, ctx: list) -> str:
        """An async function value."""
        if self.depth > 1 or self.rng.random() < 0.4:
            return self.funs[0][0]
        ps = [(self.fresh("a"), t) for t in self.fn_shape]
        n, loud = self.fresh("n"), self.fresh("l")
        self.depth += 1
        body = self.body(n, loud, ps + self.rng.sample(ctx, min(len(ctx), 4)))
        self.depth -= 1
        head = ", ".join([f"{n}: int", f"{loud}: bool"] + [f"{x}: {self.ty(t)}" for x, t in ps])
        return f"async ({head}) => {{\n" + "\n".join("    " + x for b in body for x in b.split("\n")) + "\n}"

    # --- bodies ------------------------------------------------------------------

    def said(self, x: str, t: str) -> str:
        return {"int": f'f"{{{x}}}"', "str": x, "[str]": f'(f"{{{x}.len()}}" + {x}.concat(["-"])[0])', "S": f'({x}.s + f"{{{x}.xs.len()}}")',
                "Option<str>": f'{x}.unwrap_or("0")', "any T": f"{x}.tag{self.k}()", "any W": '"W"', "A": '"A"', "fn": '"F"'}[t]

    def result(self, n: str, ctx: list) -> str:
        s = " + ".join([f'f"{{{n}}}"'] + [self.said(x, t) for x, t in self.rng.sample(ctx, min(len(ctx), 3))])
        return {"str": s, "int": f"({s}).len()", "S": f"S {{ n: 1, s: {s}, xs: [\"r\"] }}", "Option<str>": f"Some({s})", "[str]": f"[{s}, \"r\"]"}[self.ret]

    def told(self, x: str) -> str:
        return {"int": f'f"{{{x}}}"', "str": x, "[str]": f'{x}.join(",")', "S": f'(f"{{{x}.n}}" + {x}.s + f"{{{x}.xs.len()}}")', "Option<str>": f'{x}.unwrap_or("-")'}[self.ret]

    def waits(self, n: str, ctx: list) -> list[str]:
        """Statements that wait; what they give goes into `ctx`."""
        rng = self.rng
        x = self.fresh("w")
        how = rng.choice(["turn", "sleep", "channel", "actor", "child", "child", "call", "limit"])
        if how == "turn":
            return ["await task.yield()"]
        if how == "sleep":
            return [f"await task.sleep({n} % 2)"]
        if how == "channel":
            c = self.fresh("ch")
            v = self.value("str", ctx)
            ctx.append((x, "str"))
            if rng.random() < 0.5:
                return [f"let {c} = task.channel<str>(1)", f"let {c}s = await {c}.send({v})", f'let {x} = (await {c}.recv()).unwrap_or("none")']
            return [f"let {c} = task.channel<str>(0)", f"async let {c}s = {c}.send({v})", f'let {x} = (await {c}.recv()).unwrap_or("none")']
        if how == "actor":
            a = self.value("A", ctx)
            v, l = self.value("str", ctx), self.value("[str]", ctx)
            ctx.append((x, "[str]"))
            return [f"let {x} = await {a}.keep{self.k}({v}, {l})"]
        call = self.call(f"{n} / 2 - 1", "false", ctx)
        if how == "call":
            ctx.append((x, "str"))
            return [f"let {x}r = await {call}", f"let {x} = {self.told(x + 'r')}[:6]"]
        if how == "limit":
            ctx.append((x, "bool"))
            ctx.pop()
            return [f"let {x} = match await task.timeout(60000, async () => {{ become await {call} }}) {{ Some(r) => {self.told('r')}, None => \"late\" }}",
                    f"assert({x} != \"late\")"]
        ctx.append((x, "str"))
        if rng.random() < 0.3:      # its value read by nobody
            ctx.pop()
            return [f"async let {x} = {call}"]
        return [f"async let {x}c = {call}", *(["await task.yield()"] if rng.random() < 0.3 else []), f"let {x}r = await {x}c", f"let {x} = {self.told(x + 'r')}[:6]"]

    def body(self, n: str, loud: str, ctx: list, own: str = "") -> list[str]:
        """The statements of a function whose count is `n`. `own`: "self" in a
        `var self` method, which goes on only with others on `self`; "actor" in
        an actor's method."""
        rng = self.rng
        ctx = list(ctx)
        out = []
        if rng.random() < 0.3:
            out.append(f'defer {{ if {loud} {{ print(f"~{{{n}}}") }} }}')
        if own == "self" and rng.random() < 0.4:
            out.append(f'defer {{ self.xs = self.xs.concat([f"d{{{n}}}"])[:9] }}')
        out.append(f"if {n} <= 0 {{ return {self.result(n, ctx)} }}")
        for _ in range(rng.choice([1, 1, 2, 3])):
            if rng.random() < 0.45:
                if len(out) < 12:
                    out += self.waits(n, ctx)
                    if own == "actor" and rng.random() < 0.3:
                        # what the actor holds goes to another; the answer
                        # depends on who wrote it last
                        out.append(f"let {self.fresh('k')} = await {self.value('A', ctx)}.keep{self.k}(self.name, self.kept)")
                continue
            t = rng.choice(DATA + ["fn", "A"])
            x = self.fresh("v")
            v = self.value(t, ctx)
            out.append(f"let {x}: {self.ty(t)} = {v}")
            ctx.append((x, t))
        if rng.random() < 0.25:
            out.append(f"if {n} % {rng.randint(2, 3)} == 0 {{\n    {self.end(n, loud, ctx, own)}\n}}")
        elif rng.random() < 0.2:
            # (a deferred block that reads what the match took apart)
            late = f"defer {{ if {loud} {{ print(\"late \" + z) }} }}\n        " if rng.random() < 0.5 else ""
            out.append(f"match {self.value('Option<str>', ctx)} {{\n    Some(z) => {{ {late}{self.end(n, loud, ctx + [('z', 'str')], own)} }}\n    None => {{ {self.end(n, loud, ctx, own)} }}\n}}")
            return out
        elif rng.random() < 0.2:
            out.append(f"for i in 0..{n} {{\n    async let q = {self.funs[0][0]}(0, false{''.join(', ' + self.value(t, ctx) for t in self.fn_shape)})\n    if i == 1 {{ {self.end(n, loud, ctx, own)} }}\n}}")
        out.append(self.end(n, loud, ctx, own))
        return out

    def end(self, n: str, loud: str, ctx: list, own: str) -> str:
        if own == "actor" and self.rng.random() < 0.4:
            x, s = self.rng.choice(self.actor)
            return f"become await self.{x}({self.args(f'{n} - 1', loud, s, ctx + [('self.name', 'str')])})"
        if own == "self":
            x, s = self.rng.choice(self.changing)
            if self.rng.random() < 0.15:
                return f"return await {self.call(f'{n} - 1', loud, ctx)}"
            return f"become await self.{x}({self.args(f'{n} - 1', loud, s, ctx)})"
        return f"{'become' if self.rng.random() < 0.9 else 'return'} await {self.call(f'{n} - 1', loud, ctx)}"

    def args(self, n: str, loud: str, s: tuple, ctx: list) -> str:
        return ", ".join([n, loud] + [self.value(t, ctx) for t in s])

    def call(self, n: str, loud: str, ctx: list) -> str:
        rng = self.rng
        how = rng.choice(["named", "named", "method", "object", "service", "service", "bound", "actor", "actor", "plain", "value", "value"])
        if how == "value":
            fs = [x for x, t in ctx if t == "fn"]
            if fs:
                return f"{rng.choice(fs)}({self.args(n, loud, self.fn_shape, ctx)})"
        if how == "method":
            x, s = rng.choice(self.methods)
            return f"{self.value('S', ctx)}.{x}({self.args(n, loud, s, ctx)})"
        if how == "object":
            x, s = rng.choice(self.trait)
            return f"{self.value('any T', ctx)}.{x}({self.args(n, loud, s, ctx)})"
        if how == "service":
            return f"{self.value('any W', ctx)}.w{self.k}({self.args(n, loud, self.trait[1][1], ctx)})"
        if how == "bound":
            x, s = self.trait[0]
            return f"by{self.k}({self.value(rng.choice(['S', 'str']), ctx)}, {self.args(n, loud, s, ctx)})"
        if how in ("actor", "plain"):
            x, s = rng.choice(self.actor) if how == "actor" else self.plain
            return f"{self.value('A', ctx)}.{x}({self.args(n, loud, s, ctx)})"
        x, s = rng.choice(self.funs)
        return f"{x}({self.args(n, loud, s, ctx)})"

    # --- the program -------------------------------------------------------------

    def fun(self, name: str, s: tuple, recv: str = "", of: str = "") -> list[str]:
        ps = [(self.fresh("p"), t) for t in s]
        n, loud = self.fresh("n"), self.fresh("l")
        head = ", ".join(([recv] if recv else []) + [f"{n}: int", f"{loud}: bool"] + [f"{x}: {self.ty(t)}" for x, t in ps])
        changes = recv == "var self" and of == "V"
        ctx = ps + ([("self", of)] if of in ("S", "str") else [("named", "str"), ("me", "A")] if of == "A" else [("self.s", "str"), ("self.xs", "[str]")] if changes else [])
        body = self.body(n, loud, ctx, "self" if changes else "actor" if of == "A" else "")
        if changes:
            body = ["self.n += 1", f'self.xs = self.xs.concat(["{name[-1]}"])[:9]', 'self.s = self.s[:3] + "k"'] + body
        if of == "A" and recv == "var self":
            body = ([f"self.kept = {self.value('[str]', ps)}"] if self.rng.random() < 0.6 else ['self.kept.push("m")']) + body
        if of == "A":
            # (`self` itself reaches no child task and no lambda)
            body = ["let me = self", "let named = self.name"] + body
        return [f"async fun {name}({head}) -> {self.ret} {{", *("    " + x for b in body for x in b.split("\n")), "}"]

    def build(self) -> tuple[str, str]:
        k, rng = self.k, self.rng
        sig = lambda s: ", ".join(["n: int", "loud: bool"] + [f"p{i}: {self.ty(t)}" for i, t in enumerate(s)])
        out = [f"actor A{k} {{ name: str, kept: [str] }}", f"struct V{k} {{ n: int, s: str, xs: [str] }}", f"trait T{k} {{"]
        out += [f"    async fun {x}(self, {sig(s)}) -> {self.ret}" for x, s in self.trait] + [f"    fun tag{k}(self) -> str", "}"]
        ind = lambda ls: ["    " + x for x in ls]
        # an object is made of both, so both have async methods, here and
        # there one that never waits
        for of in ("S", "str"):
            out.append(f"impl T{k} for {of} {{")
            for x, s in self.trait:
                out += ind(self.fun(x, s, "self", of))
            out += [f"    fun tag{k}(self) -> str {{ return {'self.s' if of == 'S' else 'self'} }}", "}"]
        # a bound takes a plain method too
        out.append(f"trait U{k} {{ async fun u{k}(self, {sig(self.trait[0][1])}) -> {self.ret} }}")
        out.append(f"impl U{k} for S {{")
        out += ind(self.fun(f"u{k}", self.trait[0][1], "self", "S")) + ["}"]
        ctx = [(f"p{i}", t) for i, t in enumerate(self.trait[0][1])]
        out += [f"impl U{k} for str {{", f"    fun u{k}(self, {sig(self.trait[0][1])}) -> {self.ret} {{", f"        if loud {{ print(\"plain {k}\") }}",
                f"        return {self.result('n', ctx + [('self', 'str')])}", "    }", "}"]
        # an actor's, a plain and an async method behind one object
        sw = self.trait[1][1]
        out += [f"trait W{k} {{ async fun w{k}(self, {sig(sw)}) -> {self.ret} }}", f"impl W{k} for A{k} {{", *ind(self.fun(f"w{k}", sw, rng.choice(["self", "var self"]), "A")), "}",
                f"impl W{k} for str {{", *ind(self.fun(f"w{k}", sw, "self", "str")), "}",
                f"impl W{k} for S {{", f"    fun w{k}(self, {sig(sw)}) -> {self.ret} {{ return {self.result('n', [(f'p{i}', t) for i, t in enumerate(sw)] + [('self', 'S')])} }}", "}"]
        names = ", ".join(["n", "loud"] + [x for x, _ in ctx])
        out.append(f"async fun by{k}<X: U{k}>(x: X, {sig(self.trait[0][1])}) -> {self.ret} {{\n    let y = x\n    defer {{ if loud {{ print(\"by\") }} }}\n    become await y.u{k}({names})\n}}")
        out.append("impl S {")
        for x, s in self.methods:
            out += ind(self.fun(x, s, "self", "S"))
        out += ["}", f"impl V{k} {{"]
        for x, s in self.changing:
            out += ind(self.fun(x, s, "var self", "V"))
        out += ["}", f"impl A{k} {{"]
        for x, s in self.actor:
            out += ind(self.fun(x, s, rng.choice(["self", "var self", "var self"]), "A"))
        ctx = [(f"p{i}", t) for i, t in enumerate(self.plain[1])]
        out += [f"    fun {self.plain[0]}(var self, {sig(self.plain[1])}) -> {self.ret} {{", f"        self.kept.push({self.value('str', ctx)})",
                f"        return {self.result('n', ctx + [('self.name', 'str')])}", "    }",
                f"    fun keep{k}(var self, s: str, xs: [str]) -> [str] {{", "        self.kept = xs", "        self.kept.push(s)", "        return self.kept", "    }", "}"]
        for x, s in self.funs:
            out += self.fun(x, s)
        # chains without an end: until somebody asks
        for i, x in enumerate(self.endless):
            other = self.endless[1 - i]
            wait = rng.choice(["await task.sleep(1)", "await task.yield()", f"let w = await a.keep{k}(s, xs)"])
            to = rng.choice([f"{other}(n + 1, s, a, xs)", f'{other}(n + 1, s[:4] + f"{{n % 7}}", a, xs[:3].concat([s]))'])
            out.append(f"async fun {x}(n: int, s: str, a: A{k}, xs: [str]) -> {self.ret} {{\n    let mine = xs.concat([\"x\"])\n    defer {{ let gone = mine.len() }}\n"
                       f"    if task.cancelled() {{ return {self.result('1', [])} }}\n    {wait}\n    become await {to}\n}}")
        main = [f'let s0 = S {{ n: 2, s: f"s{{{k}}}", xs: ["1", "2"] }}', f'let a0 = A{k} {{ name: "act", kept: ["0"] }}']
        ctx = [("s0", "S"), ("a0", "A")]
        for i in range(4):
            x = self.fresh("r")
            count = str(rng.choice([1, 5, 9, 12]))
            how = rng.choice(["call", "call", "child", "group", "limit"])
            loud = "true" if how in ("call", "limit") else "false"
            call = self.call(count, loud, ctx)
            if how == "call":
                main.append(f"let {x} = await {call}")
            elif how == "child":
                main += [f"async let {x}c = {call}", f"let {x}o = await {self.call('4', 'true', ctx)}", f"print({self.told(x + 'o')})", f"let {x} = await {x}c"]
            elif how == "limit":
                main.append(f"let {x} = (await task.timeout(60000, async () => {{ become await {call} }})).expect(\"in time\")")
            else:
                main.append(f"let {x} = (await task.all([async () => {{ become await {call} }}, async () => await {self.call('3', 'false', ctx)}]))[0]")
            main.append(f"print({self.told(x)})")
        # the `var self` chain, and its receiver afterwards
        x, s = rng.choice(self.changing)
        main += [f'var v = V{k} {{ n: 0, s: "v", xs: ["0"] }}', "let before = v", f"let vr = await v.{x}({self.args('9', 'true', s, ctx)})",
                 f"print({self.told('vr')})", 'print(f"{v.n} {before.n} {before.xs.len()} " + v.s + v.xs.join(","))']
        e = rng.choice(self.endless)
        main += [f'async let stopped = {e}(0, "e", a0, [])', f"await task.sleep({rng.randint(0, 3)})", "task.cancel(stopped)", "let st = await stopped", f"print({self.told('st')})",
                 f'print(if (await task.timeout({rng.randint(1, 4)}, async () => {{ become await {rng.choice(self.endless)}(0, "t", a0, ["y"]) }})).is_none() {{ "late" }} else {{ "early" }})']
        return "\n".join(out), "\n".join(main)


PRELUDE = """import std.task as task
struct S { n: int, s: str, xs: [str] }
fun none() -> Option<str> { return None }"""


def case(index: int, seed: str) -> tuple[str, str]:
    """The case `index` of `seed`: (declarations, statements)."""
    return Case(index, seed).build()
