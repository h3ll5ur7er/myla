"""Generated programs that call function values by `become` (MYLA-2495):
`tests/burn/test_generated_becomes.py`.

A case has a result type and a few shapes of functions, each `(int, …)` to
that result, whose other parameters are numbers, strings, lists, structs (one
of more words than there are argument registers), options, objects and function
values of the shapes. Of each shape it has functions, methods of a struct,
methods of a trait and, where they are made, lambdas, partial applications of
functions, methods (one that changes its receiver) and function values, and
compositions. A body builds some values, may call something and may defer a
line, and ends in a call by `become` or `return` of any of them: a name, a
parameter, what a lambda captured, a field, a list's element, a value made
there. The first parameter counts down, so every program ends.

There is no model: the runners are held to each other, and the heap to be
empty at the end.
"""
from __future__ import annotations

import random

# the words of a value handed over (D88)
WORDS = {"int": 1, "str": 1, "[int]": 1, "S": 3, "W": 7, "Option<str>": 2, "any T": 1, "H": 3}
DATA = ["int", "str", "str", "[int]", "S", "S", "W", "Option<str>", "any T"]
RESULTS = ["str", "str", "int", "S", "Option<str>"]


class Case:
    def __init__(self, k: int, seed: str, tasks: bool):
        self.k, self.tasks = k, tasks
        self.rng = rng = random.Random(f"{seed}:{k}:{tasks}")
        self.ret = rng.choice(RESULTS)
        self.shapes = [("int", *(rng.choice(DATA) for _ in range(rng.choice([0, 0, 1, 1, 2, 3])))) for _ in range(rng.randint(1, 3))]
        # function values as parameters, of the shapes before
        for i in range(rng.randint(1, 2)):
            of = [self.fn(s) for s in self.shapes]
            self.shapes.append(("int", *(rng.choice(of + ([] if i else []) + DATA[:4]) for _ in range(rng.randint(1, 3))), rng.choice(of)))
        self.names = 0
        self.funs = [(f"f{k}_{i}", rng.choice(self.shapes)) for i in range(rng.randint(3, 5))]
        for s in self.shapes:
            if all(s != t for _, t in self.funs):
                self.funs.append((f"f{k}_{len(self.funs)}", s))
        self.methods = [(f"m{k}_{i}", rng.choice(self.shapes)) for i in range(2)]
        self.changing = (f"c{k}", rng.choice(self.shapes))
        self.trait = [(f"t{k}_{i}", rng.choice(self.shapes)) for i in range(2)]
        self.depth = 0          # of the lambdas around what is made
        self.size = 0

    def fn(self, shape: tuple) -> str:
        return f"({', '.join(shape)}) -> {self.ret}"

    def shape_of(self, t: str):
        return next((s for s in self.shapes if self.fn(s) == t), None)

    def fresh(self, stem: str) -> str:
        self.names += 1
        return f"{stem}{self.names}"

    def ty(self, t: str) -> str:
        return t.replace("any T", f"any T{self.k}").replace("H", f"H{self.k}") if t != "H" else f"H{self.k}"

    # --- values: `ctx` is [(text, type)], what is in scope -------------------------

    def value(self, t: str, ctx: list, deep: int = 0) -> str:
        rng = self.rng
        have = [x for x, u in ctx if u == t]
        if have and rng.random() < 0.65:
            return rng.choice(have)
        text = lambda: rng.choice([x for x, u in ctx if u == "str"] or ['"e"'])
        num = lambda: rng.choice([x for x, u in ctx if u == "int"] or ["7"])
        if t == "int":
            return rng.choice([str(rng.randint(0, 9)), f"{num()} + {rng.randint(1, 5)}"])
        if t == "str":
            return rng.choice([f'f"{{{num()}}}{rng.choice("abc")}"', f'{text()}[:3] + "{rng.choice("xyz")}"', f'"{rng.choice("pq")}"', f'f"<{{{text()}.len()}}>"'])
        if t == "[int]":
            return f"[{num()}, {rng.randint(0, 9)}]"
        if t == "S":
            return f"S {{ n: {num()}, s: {self.value('str', ctx)}, xs: {self.value('[int]', ctx)} }}"
        if t == "W":
            return f"W {{ a: {num()}, b: {self.value('str', ctx)}, c: {self.value('S', ctx)}, d: 4, e: {num()} }}"
        if t == "Option<str>":
            return f"Some({self.value('str', ctx)})" if rng.random() < 0.7 else "none()"
        if t == "any T":
            return f"(({rng.choice([self.value('S', ctx), self.value('str', ctx)])}) as any T{self.k})"
        return self.function(self.shape_of(t), ctx, deep)

    def function(self, s: tuple, ctx: list, deep: int = 0) -> str:
        """A function value of the shape."""
        rng = self.rng
        have = [x for x, u in ctx if u == self.fn(s)]
        if have and rng.random() < 0.4:
            return rng.choice(have)
        self.size += 1
        named = [n for n, t in self.funs if t == s]
        how = rng.choice(["named", "lambda", "lambda", "lambda", "partial", "partial", "value", "method", "change", "compose"])
        if self.depth > 2 or self.size > 60 or deep > 2:
            how = "named"
        if how == "lambda":
            return self.lam(s, ctx)
        if how == "compose" and s == ("int",):
            return f"(({self.fresh('q')}: int) => {'q' + str(self.names)} - 1) >> {self.atom(s, ctx, deep)}"
        if how in ("partial", "value"):
            # a longer shape with some of its arguments given
            longer = [(n, t) for n, t in self.funs if len(t) > len(s) and self.leaves(t, s)]
            if longer:
                n, t = rng.choice(longer)
                if how == "value":
                    n = self.atom(t, ctx, deep + 1)
                    if not n.replace("_", "").isalnum():
                        n = rng.choice([x for x, u in self.funs if u == t])
                return f"{n}({self.given(t, s, ctx, deep)})"
        if how in ("method", "change"):
            m = [(n, t) for n, t in (self.methods if how == "method" else [self.changing]) if self.leaves(t, s)]
            on = [x for x, u in ctx if u == "S" and x.isidentifier()]
            if m and on:
                n, t = rng.choice(m)
                return f"{rng.choice(on)}.{n}({self.given(t, s, ctx, deep)})"
        return rng.choice(named)

    def atom(self, s: tuple, ctx: list, deep: int) -> str:
        have = [x for x, u in ctx if u == self.fn(s)] + [n for n, t in self.funs if t == s]
        return self.rng.choice(have)

    @staticmethod
    def leaves(t: tuple, s: tuple):
        """Which of `t`'s parameters are left open for a value of `s`: the
        first of each type in turn; None when `s` isn't in it."""
        at, out = 0, []
        for i, x in enumerate(t):
            if at < len(s) and s[at] == x:
                out.append(i)
                at += 1
        return out if at == len(s) else None

    def given(self, t: tuple, s: tuple, ctx: list, deep: int) -> str:
        open_ = self.leaves(t, s)
        return ", ".join("_" if i in open_ else self.value(x, ctx, deep + 1) for i, x in enumerate(t))

    def lam(self, s: tuple, ctx: list) -> str:
        ps = [(self.fresh("n" if i == 0 else "a"), t) for i, t in enumerate(s)]
        self.depth += 1
        body = self.body(ps[0][0], ps[1:] + self.rng.sample(ctx, min(len(ctx), 4)), None)
        self.depth -= 1
        return "(" + ", ".join(f"{n}: {self.ty(t)}" for n, t in ps) + ") => {\n" + "\n".join("    " + x for b in body for x in b.split("\n")) + "\n}"

    # --- bodies --------------------------------------------------------------------

    def result(self, ctx: list, n: str) -> str:
        rng = self.rng
        some = rng.sample(ctx, min(len(ctx), 3))
        s = " + ".join([f'f"{{{n}}}"'] + [self.said(x, t) if t in DATA else f"told{self.k}({x}(0{''.join(', ' + self.plain(u) for u in self.shape_of(t)[1:])}))"
                                          for x, t in some if t in DATA or (self.shape_of(t) and all(u in DATA for u in self.shape_of(t)))])
        return self.of_text(s)

    def said(self, x: str, t: str) -> str:
        return {"int": f'f"{{{x}}}"', "str": x, "[int]": f'f"{{{x}.len()}}"', "S": f"{x}.s", "W": f"({x}.b + {x}.c.s)", "Option<str>": f'{x}.unwrap_or("0")', "any T": f"{x}.tag{self.k}()"}[t]

    def of_text(self, s: str) -> str:
        return {"str": s, "int": f"({s}).len()", "S": f"S {{ n: 1, s: {s}, xs: [2] }}", "Option<str>": f"Some({s})"}[self.ret]

    def plain(self, t: str) -> str:
        return {"int": "3", "str": '"g"', "[int]": "[1]", "S": 'S { n: 0, s: "h", xs: [] }', "Option<str>": "none()", "any T": f'("o" as any T{self.k})',
                "W": 'W { a: 1, b: "i", c: S { n: 0, s: "j", xs: [] }, d: 2, e: 3 }'}[t]

    def body(self, n: str, ctx: list, room) -> list[str]:
        """The statements of a function whose count is `n`; `room`: the words
        a `become` of a function by its name may pass (None: any, D119)."""
        rng = self.rng
        ctx = list(ctx)
        out = []
        if rng.random() < 0.15 and not self.tasks:      # (a task prints when it runs)
            out.append(f'defer {{ print(f"~{{{n}}}") }}')
        out.append(f"if {n} <= 0 {{ return {self.result(ctx, n)} }}")
        for _ in range(rng.choice([0, 1, 1, 2])):
            t = rng.choice(DATA + [self.fn(s) for s in self.shapes] * 2)
            x = self.fresh("v")
            v = self.value(t, ctx)
            out.append(f"let {x}{': ' + self.ty(t) if t in DATA or '=>' in v or rng.random() < 0.5 else ''} = {v}")
            ctx.append((x, t))
        if rng.random() < 0.25:
            # function values in a list, in an option, in a struct
            s = rng.choice(self.shapes)
            x = self.fresh("fs")
            out.append(f"let {x}: [{self.ty(self.fn(s))}] = [{self.function(s, ctx)}, {self.function(s, ctx)}]")
            ctx.append((f"{x}[{n} % 2]", self.fn(s)))
        if rng.random() < 0.2:
            x = self.fresh("h")
            out.append(f"let {x} = H{self.k} {{ f: {self.function(self.shapes[0], ctx)}, s: {self.value('str', ctx)} }}")
            ctx += [(f"{x}.f", self.fn(self.shapes[0])), (f"{x}.s", "str")]
        if rng.random() < 0.2:
            x = self.fresh("r")
            out.append(f"let {x} = told{self.k}({self.call(f'{n} / 2 - 1', ctx, None)[0]})[:4]")
            ctx.append((x, "str"))
        if self.ret == "Option<str>" and rng.random() < 0.2:
            x = self.fresh("w")
            out.append(f"let {x} = ({self.call(f'{n} / 2 - 1', ctx, None)[0]})?")
            ctx.append((x, "str"))
        if rng.random() < 0.3:
            out.append(f"if {n} % {rng.randint(2, 3)} == 0 {{ {self.end(n, ctx, room)} }}")
        elif rng.random() < 0.2:
            out.append(f"match {self.value('Option<str>', ctx)} {{\n    Some(z) => {{ {self.end(n, ctx + [('z', 'str')], room)} }}\n    None => {{ {self.end(n, ctx, room)} }}\n}}")
            return out
        out.append(self.end(n, ctx, room))
        return out

    def end(self, n: str, ctx: list, room) -> str:
        call, jumps = self.call(f"{n} - 1", ctx, room)
        return f"{'become' if jumps and self.rng.random() < 0.9 else 'return'} {call}"

    def call(self, n: str, ctx: list, room) -> tuple:
        """A call with the count `n`, and whether `become` may make it."""
        rng = self.rng
        args = lambda s: ", ".join([n] + [self.value(t, ctx) for t in s[1:]])
        words = lambda s: sum(WORDS.get(t, 1) for t in s) + (self.ret in ("S", "Option<str>"))
        fits = lambda w: room is None or w <= 6
        values = [(x, self.shape_of(t)) for x, t in ctx if self.shape_of(t)]
        how = rng.choice(["value", "value", "value", "named", "named", "method", "object", "made", "passed"])
        if how == "value" and values:
            x, s = rng.choice(values)
            return f"{x}({args(s)})", True
        if how == "made":
            s = rng.choice(self.shapes)
            return f"is{self.k}_{self.shapes.index(s)}({self.function(s, ctx)})({args(s)})", True
        if how == "method":
            x, s = rng.choice(self.methods)
            return f"{self.receiver('S', ctx)}.{x}({args(s)})", fits(words(s) + 3)
        if how == "object":
            x, s = rng.choice(self.trait)
            return f"({self.value('any T', ctx)}).{x}({args(s)})", True
        if how == "passed" and values:
            # by a generic function, which calls it in its turn
            x, s = rng.choice(values)
            if len(s) == 2:
                return f"by{self.k}({x}, {args(s)})", fits(9)
        x, s = rng.choice(self.funs)
        return f"{x}({args(s)})", fits(words(s))

    def receiver(self, t: str, ctx: list) -> str:
        x = self.value(t, ctx)
        return x if x.isidentifier() else f"({x})"

    # --- the program -----------------------------------------------------------------

    def fun(self, name: str, s: tuple, self_as: str = "") -> list[str]:
        ps = [(self.fresh("n" if i == 0 else "p"), t) for i, t in enumerate(s)]
        ctx = ps[1:] + ([("self", "S")] if self_as in ("self", "var self") else [])
        self.size = 0
        head = ", ".join(([self_as] if self_as and self_as != "str" else ["self"] if self_as else []) + [f"{n}: {self.ty(t)}" for n, t in ps])
        body = self.body(ps[0][0], ctx + ([("self", "str")] if self_as == "str" else []), 6)
        if self_as == "var self":
            body = ["self.n += 1", 'self.s = self.s[:3] + "k"'] + body
        return [f"fun {name}({head}) -> {self.ret} {{", *("    " + x for b in body for x in b.split("\n")), "}"]

    def build(self) -> tuple[str, str]:
        k, rng = self.k, self.rng
        out = [f"struct H{k} {{ f: {self.ty(self.fn(self.shapes[0]))}, s: str }}", f"trait T{k} {{"]
        for x, s in self.trait:
            out.append(f"    fun {x}(self, " + ", ".join(f"p{i}: {self.ty(t)}" for i, t in enumerate(s)) + f") -> {self.ret}")
        out.append(f"    fun tag{k}(self) -> str")
        out.append("}")
        for of in ("S", "str"):
            out.append(f"impl T{k} for {of} {{")
            for x, s in self.trait:
                out += ["    " + x for x in self.fun(x, s, "self" if of == "S" else "str")]
            out += [f"    fun tag{k}(self) -> str {{ return {'self.s' if of == 'S' else 'self'} }}", "}"]
        out.append("impl S {")
        for x, s in self.methods:
            out += ["    " + x for x in self.fun(x, s, "self")]
        out += ["    " + x for x in self.fun(*self.changing, "var self")]
        out.append("}")
        for x, s in self.funs:
            out += self.fun(x, s)
        out.append(f"fun by{k}<X>(f: (int, X) -> {self.ret}, n: int, x: X) -> {self.ret} {{ {'become' if self.ret in ('str', 'int') else 'return'} f(n, x) }}")
        told = {"str": "r", "int": 'f"{r}"', "S": 'f"{r.n}" + r.s + f"{r.xs.len()}"', "Option<str>": 'r.unwrap_or("-")'}[self.ret]
        out.append(f"fun told{k}(r: {self.ret}) -> str {{ return {told} }}")
        for i, s in enumerate(self.shapes):
            out.append(f"fun is{k}_{i}(f: {self.ty(self.fn(s))}) -> {self.ty(self.fn(s))} {{ return f }}")
        main = [f'let s0 = S {{ n: 2, s: f"s{{{k}}}", xs: [1, 2] }}']
        ctx = [("s0", "S")]
        for i in range(4):
            s = rng.choice(self.shapes)
            x = self.fresh("g")
            self.size = 0
            main.append(f"let {x}: {self.ty(self.fn(s))} = {self.function(s, ctx)}")
            args = ", ".join([str(rng.choice([0, 1, 5, 9, 12]))] + [self.value(t, ctx) for t in s[1:]])
            if self.tasks and rng.random() < 0.6:
                # called by a child task, which gets a copy of its own
                c = self.fresh("c")
                ps = [(f"p{j}", t) for j, t in enumerate(s)]
                out.append(f"async fun {c}_{k}(f: {self.ty(self.fn(s))}, " + ", ".join(f"{n}: {self.ty(t)}" for n, t in ps) + f") -> {self.ret} {{\n    await task.yield()\n"
                           f"    return f({', '.join(n for n, _ in ps)})\n}}")
                main += [f"async let {c} = {c}_{k}({x}, {args})", f"let {c}r = {x}({args})", f"print(told{k}({c}r))", f"print(told{k}(await {c}))"]
            else:
                main.append(f"print(told{k}({x}({args})))")
            ctx.append((x, self.fn(s)))
        return "\n".join(out), "\n".join(main)


PRELUDE = """struct S { n: int, s: str, xs: [int] }
struct W { a: int, b: str, c: S, d: int, e: int }
fun none() -> Option<str> { return None }"""


def case(index: int, seed: str, tasks: bool = False) -> tuple[str, str]:
    """The case `index` of `seed`: (declarations, statements)."""
    return Case(index, seed, tasks).build()
