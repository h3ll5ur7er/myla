"""Programs that take values apart (MYLA-2070), made from a seed: structs,
tuples and enums that hold lists and strings, whose parts are bound, assigned,
matched, returned, changed in place and put back, in every order. What such a
program prints depends on no part being changed or freed while something else
still reads it."""
from __future__ import annotations

import random

TYPES = """struct P { d: [int], s: str, n: int }
struct L { a: P, b: P, t: (str, [int]), n: int }
enum E { One(P), Two(P, str), Three(int), Four(L) }
struct W { e: E, f: E, p: P, q: P, l: L, xs: [L], name: str, n: int }

fun mk(k: int) -> P { return P { d: [k, k + 1], s: f"s{k}", n: k } }
fun mkl(k: int) -> L { return L { a: mk(k), b: mk(k + 10), t: (f"t{k}", [k]), n: k } }
fun mke(k: int) -> E {
    if k % 4 == 0 { return E.One(mk(k)) }
    if k % 4 == 1 { return E.Two(mk(k), f"e{k}") }
    if k % 4 == 2 { return E.Three(k) }
    return E.Four(mkl(k))
}
fun mkw(k: int) -> W { return W { e: mke(k), f: mke(k + 1), p: mk(k), q: mk(k + 1), l: mkl(k), xs: [mkl(1), mkl(2)], name: f"w{k}", n: k } }
fun ints(d: [int]) -> str {
    var o = ""
    for x in d { o = o + f"{x}," }
    return o
}
fun p_(p: P) -> str { return f"<{ints(p.d)} {p.s} {p.n}>" }
fun l_(l: L) -> str { return f"({p_(l.a)}{p_(l.b)}{l.t.0} {ints(l.t.1)}{l.n})" }
fun e_(e: E) -> str { return match e { One(p) => "1" + p_(p), Two(p, s) => f"2{p_(p)}{s}", Three(n) => f"3 {n}", Four(l) => "4" + l_(l) } }
fun w_(w: W) -> str {
    var o = f"{e_(w.e)} {e_(w.f)} {p_(w.p)}{p_(w.q)}{l_(w.l)} {w.name} {w.n}"
    for x in w.xs { o = o + "|" + l_(x) }
    return o
}
impl P {
    fun bump(var self, k: int) { self.d[0] = self.d[0] + k; self.s = self.s + "!" }
}
"""

FIELDS = {
    "P": {"d": "D", "s": "S", "n": "I"},
    "L": {"a": "P", "b": "P", "t.0": "S", "t.1": "D", "n": "I"},
    "W": {"e": "E", "f": "E", "p": "P", "q": "P", "l": "L", "name": "S", "n": "I"},
}
SHOW = {"P": "p_", "L": "l_", "E": "e_", "D": "ints", "W": "w_"}


class Programs:
    def __init__(self, seed: int) -> None:
        self.r = random.Random(seed)
        self.names = 0
        self.vars: list[list[tuple[str, str, bool]]] = []    # name, type, whether it can change

    def fresh(self) -> str:
        self.names += 1
        return f"v{self.names}"

    def places(self, ty: str, changing: bool = False) -> list[str]:
        out: list[str] = []

        def walk(path: str, t: str) -> None:
            if t == ty:
                out.append(path)
            for f, ft in FIELDS.get(t, {}).items():
                if not (changing and f.startswith("t.")):
                    walk(f"{path}.{f}", ft)
        for scope in self.vars:
            for name, t, var in scope:
                if var or not changing:
                    walk(name, t)
        return out

    def value(self, ty: str) -> str:
        r, places = self.r, self.places(ty)
        if places and r.random() < 0.8:
            # as often of a local as of `self`, which has more places
            local = [p for p in places if not p.startswith("self.")]
            return r.choice(local if local and r.random() < 0.6 else places)
        k = r.randrange(9)
        if ty == "P":
            return r.choice([f"mk({k})", f"P {{ d: {self.value('D')}, s: {self.value('S')}, n: {k} }}"])
        if ty == "L":
            return r.choice([f"mkl({k})", f"L {{ a: {self.value('P')}, b: {self.value('P')}, t: ({self.value('S')}, {self.value('D')}), n: {k} }}"])
        if ty == "E":
            return r.choice([f"mke({k})", f"E.One({self.value('P')})", f"E.Two({self.value('P')}, {self.value('S')})", f"E.Four({self.value('L')})"])
        return {"D": f"[{k}, {k + 2}]", "S": f'"q{k}"', "I": str(k), "W": f"mkw({k})"}[ty]

    def shown(self, name: str, ty: str) -> str:
        return f"print({SHOW[ty]}({name}))" if ty in SHOW else f"print({name})"

    def block(self, depth: int, n: int, names: list[tuple[str, str, bool]] = [], loop: bool = False) -> list[str]:
        self.vars.append(list(names))
        out: list[str] = []
        for _ in range(n):
            out += self.statement(depth, loop)
        self.vars.pop()
        return ["    " + line for line in out]

    def take(self, part: str) -> list[str]:
        """A part of the `P` at `part` bound, that put somewhere and changed there."""
        a, b, (f, ty) = self.fresh(), self.r.choice(self.places("P", True)), self.r.choice([("", "P"), (".d", "D"), (".s", "S")])
        return [f"let {a} = {part}{f}", f"{b} = {part}", f"{b}.bump(2)", self.shown(a, ty)]

    def statement(self, depth: int, loop: bool) -> list[str]:
        r = self.r
        kind = r.choice(["bind"] * 4 + ["assign"] * 6 + ["change"] * 4 + ["show", "show", "swap", "take", "take", "pop", "pop", "return"]
                        + (["match"] * 4 + ["if", "loop"] if depth > 0 else []))
        if kind == "bind":
            ty, name = r.choice("PPPLLEEDSW"), self.fresh()
            v = self.value(ty)
            var = r.random() < 0.6
            self.vars[-1].append((name, ty, var))
            return [f"{'var' if var else 'let'} {name} = {v}"]
        if kind == "assign":
            ty = r.choice("PPPLLEEEDDS")
            return [f"{r.choice(self.places(ty, True))} = {self.value(ty)}"]
        if kind == "change":
            d, p, s = (r.choice(self.places(t, True)) for t in "DPS")
            return [r.choice([f"{d}[0] = {d}[0] + {r.randrange(1, 5)}", f"if {d}.len() < 6 {{ {d}.push({r.randrange(9)}) }}",
                              f"{p}.bump({r.randrange(1, 5)})", f"if {s}.len() < 20 {{ {s} = {s} + \"+\" }}"])]
        if kind == "show":
            name, ty, _ = r.choice(r.choice([v for v in self.vars[1:] if v] or self.vars[:1]))
            return [self.shown(name, ty)]
        if kind == "swap":
            ty = r.choice("PPLED")
            a, b, t = r.choice(self.places(ty, True)), r.choice(self.places(ty, True)), self.fresh()
            return [f"let {t} = {a}", f"{a} = {b}", f"{b} = {t}"]
        if kind == "take":
            whole = [p for p in self.places("P") if not p.startswith("self.")]
            return self.take(r.choice(whole)) if whole else []
        if kind == "pop":
            name = self.fresh()
            first = ["    " + line for line in self.take(f"{name}.{r.choice('ab')}")] if r.random() < 0.6 else []
            return ["if self.xs.len() > 0 {", f"    {r.choice(['let', 'let', 'var'])} {name} = self.xs.pop()", *first,
                    *self.block(0, r.randrange(0, 4), [(name, "L", False)], loop), "}",
                    f"if self.xs.len() < 3 {{ self.xs.push({self.value('L')}) }}"]
        if kind == "return":
            return [f"if self.n % {r.randrange(2, 7)} == {r.randrange(2)} {{ return {self.value('P')} }}"]
        if kind == "if":
            return [f"if {self.value('I')} > {r.randrange(9)} {{", *self.block(depth - 1, r.randrange(1, 4), [], loop), "} else {",
                    *self.block(depth - 1, r.randrange(0, 3), [], loop), "}"]
        if kind == "loop":
            return [f"for {self.fresh()} in 0..{r.randrange(1, 4)} {{", *self.block(depth - 1, r.randrange(1, 5), [], True),
                    *(["    if self.n > 5 { break }"] if r.random() < 0.3 else []), "}"]
        place = r.choice(self.places("E", r.random() < 0.8))
        out = [f"match {place} {{"]
        for variant, types in (("One", "P"), ("Two", "PS"), ("Three", "I"), ("Four", "L")):
            names = [(self.fresh(), t, False) for t in types]
            body: list[str] = []
            if variant != "Three" and r.random() < 0.7:
                # taken out, changed and put back
                st, (inner, ty, _) = self.fresh(), names[0]
                body = [f"var {st} = {inner}", f"{st}{'.a' if ty == 'L' else ''}.bump(1)"]
                back = f"E.{variant}({', '.join([st] + [n for n, _, _ in names[1:]])})"
                targets = self.places("E", True)
                target = place if place in targets and r.random() < 0.8 else r.choice(targets)
                put = [f"{target} = {back}"]
                if r.random() < 0.3:
                    put = [f"if self.n > {r.randrange(9)} {{ {put[0]} }}"]
                if r.random() < 0.3:
                    put.append(self.shown(st, ty))
                body = ["    " + line for line in body] + self.block(0, r.randrange(0, 2), names + [(st, ty, True)], loop) + ["    " + line for line in put]
            body += self.block(depth - 1, r.randrange(0, 3), names, loop)
            out += [f"    {variant}({', '.join(n for n, _, _ in names)}) => {{", *("    " + line for line in body), "    }"]
        return out + ["}"]

    def program(self) -> str:
        r = self.r
        out = [TYPES, "impl W {"]
        methods = r.randrange(2, 5)
        for m in range(methods):
            out += [f"    fun m{m}(var self, p0: P, l0: L) -> P {{",
                    *("    " + line for line in self.block(2, r.randrange(4, 10), [("self", "W", True), ("p0", "P", False), ("l0", "L", False)])),
                    f"        return {r.choice(['self.p', 'self.l.b', 'l0.a', 'p0', 'mk(1)'])}", "    }"]
        out += ["}", "fun main() {", "    for k in 0..ROUNDS {", "        for i in 0..6 {", "            var w = mkw(i)", "            let first = w"]
        for _ in range(methods + 3):
            m = r.randrange(methods)
            out += [f"            w.n = w.n + {r.randrange(1, 4)}", f"            print(p_(w.m{m}({r.choice(['w.q', 'mk(7)', 'first.p'])}, {r.choice(['w.l', 'mkl(6)', 'first.l'])})))",
                    "            print(w_(w))"]
        out += ["            print(w_(first))", "        }", "    }", "}"]
        return "\n".join(out) + "\n"
