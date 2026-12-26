"""Programs of nothing but control flow (MYLA-2296), made from a seed: `for`,
`while`, `if`, `match` and `while let` inside one another, left by `break`,
`continue`, `return`, `?` and `become`, with `defer` blocks, closures and
owned values on the way out, and an index or a division here and there that
traps. Each value a program computes is mixed into the number it prints, so a
block run once too often, or not, shows. The first argument picks a case."""
from __future__ import annotations

import random

HEAD = """import std.process as process

enum Shape {
    Dot,
    Line(int),
    Rect(int, int),
    Named(str, [int]),
}

fun shape(k: int) -> Shape {
    if k % 4 == 0 { return Shape.Dot }
    if k % 4 == 1 { return Shape.Line(k) }
    if k % 4 == 2 { return Shape.Rect(k, k + 3) }
    return Shape.Named(f"s{k}", [k, k * 2, 5])
}

fun mix(h: int, v: int) -> int { return h.wrapping_mul(31).wrapping_add(v) }
fun some(k: int) -> Option<int> { return if k % 5 == 3 { None } else { Some(k.wrapping_mul(3)) } }
fun tried(k: int) -> Result<int, str> { return if k % 7 == 4 { Err(f"no {k}") } else { Ok(k.wrapping_add(1)) } }
fun twice(f: (int) -> int, x: int) -> int { return f(f(x)) }
"""


class FlowPrograms:
    """The program of a seed: a few functions of random nesting, each returning
    a number, an Option or a Result, and a `main` with one case a function and
    argument."""

    def __init__(self, seed: int) -> None:
        self.r = random.Random(seed)
        self.names = 0

    def name(self, prefix: str) -> str:
        self.names += 1
        return f"{prefix}{self.names}"

    def value(self, vars_: list[str], depth: int = 0) -> str:
        """An expression of type `int`."""
        r = self.r
        if depth > 1 or r.random() < 0.45:
            return r.choice(vars_ + [str(r.randrange(0, 12))])
        a, b = self.value(vars_, depth + 1), self.value(vars_, depth + 1)
        kind = r.randrange(9)
        if kind < 4:
            return f"{r.choice(['mix', 'mix', 'less'])}({a}, {b})"
        if kind == 4:
            return f"(if {self.test(vars_)} {{ {a} }} else {{ {b} }})"
        if kind == 5:
            return f"twice((q: int) => mix(q, {r.choice(vars_)}), {a})"
        if kind == 6:
            return f"some({a}).unwrap_or({b})"
        if kind == 7:
            return f"xs[({a}).rem_euclid({r.choice([5, 5, 5, 6])})]"
        return f"({a}) / ({r.choice(vars_)} % 5 + {r.choice([5, 5, 4])})"

    def test(self, vars_: list[str], depth: int = 0) -> str:
        r = self.r
        if depth < 2 and r.random() < 0.3:
            return f"({self.test(vars_, depth + 1)}) {r.choice(['&&', '||'])} ({self.test(vars_, depth + 1)})"
        return f"{r.choice(vars_)} % {r.randrange(2, 6)} {r.choice(['==', '!=', '<', '>'])} {r.randrange(0, 4)}"

    def out(self, vars_: list[str]) -> str:
        """What a function returns, by its kind."""
        v = self.value(vars_)
        return {"int": v, "option": self.r.choice([f"Some({v})"] * 4 + ["None"]),
                "result": self.r.choice([f"Ok({v})"] * 4 + [f'Err("e{self.r.randrange(9)}")'])}[self.kind]

    def block(self, vars_: list[str], depth: int, loop: bool, at: str, deferred: bool = False) -> list[str]:
        """Statements in a block; `loop`: a `break` may stand here."""
        r, out, vars_ = self.r, [], list(vars_)
        for _ in range(r.randrange(1, 5 if depth < 3 else 3)):
            k = r.random()
            if k < 0.22 or depth > 4:
                out.append(f"{at}h = mix(h, {self.value(vars_)})")
            elif k < 0.30:
                v = self.name("v")
                out.append(f"{at}let {v} = {self.value(vars_)}")
                vars_.append(v)
            elif k < 0.34:
                v = self.name("s")
                out += [f'{at}let {v} = f"{{{r.choice(vars_)}}}-{r.randrange(99)}"', f"{at}h = mix(h, {v}.len())"]
            elif k < 0.42 and not deferred:
                out += [f"{at}defer {{", *self.block(vars_, 5, False, at + "    ", True), f"{at}}}"]
            elif k < 0.58:
                out += [f"{at}if {self.test(vars_)} {{", *self.block(vars_, depth + 1, loop, at + "    ", deferred)]
                if r.random() < 0.5:
                    out += [f"{at}}} else {{", *self.block(vars_, depth + 1, loop, at + "    ", deferred)]
                out.append(f"{at}}}")
            elif k < 0.70:
                i = self.name("i")
                head = r.choice([f"0..{r.randrange(1, 6)}", f"{r.choice(vars_)} % 3..4", "xs"])
                out += [f"{at}for {i} in {head} {{", *self.block(vars_ + [i], depth + 1, True, at + "    ", deferred), f"{at}}}"]
            elif k < 0.78:
                w = self.name("w")
                out += [f"{at}var {w} = {r.randrange(0, 5)}", f"{at}while {w} < {r.randrange(3, 9)} {{", f"{at}    {w} += 1",
                        *self.block(vars_ + [w], depth + 1, True, at + "    ", deferred), f"{at}}}"]
            elif k < 0.82:
                w, v = self.name("w"), self.name("v")
                out += [f"{at}var {w} = {r.randrange(5, 9)}", f"{at}while let Some({v}) = some({w}) {{", f"{at}    {w} -= 1",
                        *self.block(vars_ + [w, v], depth + 1, True, at + "    ", deferred), f"{at}}}"]
            elif k < 0.90:
                a, b, c, d = (self.name("p") for _ in range(4))
                inner = at + "        "
                out += [f"{at}match shape(({self.value(vars_)}).rem_euclid(1000)) {{",
                        f"{at}    Dot => {{", *self.block(vars_, depth + 1, loop, inner, deferred), f"{at}    }}",
                        f"{at}    Line({a}) if {a} % 3 != 1 => {{", *self.block(vars_ + [a], depth + 1, loop, inner, deferred), f"{at}    }}",
                        f"{at}    Rect({b}, {c}) => {{", *self.block(vars_ + [b, c], depth + 1, loop, inner, deferred), f"{at}    }}",
                        f"{at}    Named(_, {d}) => {{ h = mix(h, {d}[{r.randrange(3)}]) }}",
                        f"{at}    _ => {{", *self.block(vars_, depth + 1, loop, inner, deferred), f"{at}    }}", f"{at}}}"]
            elif k < 0.95 and self.kind != "int" and not deferred:
                v = self.name("v")
                out.append(f"{at}let {v} = {'some' if self.kind == 'option' else 'tried'}({self.value(vars_)})?")
                vars_.append(v)
            else:
                out.append(f"{at}h = mix(h, {self.value(vars_)})")
        if depth > 0 and r.random() < 0.35:
            ways = (["break", "continue"] * 2 if loop else []) + ([f"return {self.out(vars_)}"] if not deferred else [])
            if ways:
                out.append(at + r.choice(ways))
        return out

    def function(self, name: str) -> list[str]:
        self.kind = self.r.choice(["int", "int", "option", "result"])
        gives = {"int": "int", "option": "Option<int>", "result": "Result<int, str>"}[self.kind]
        lines = [f"fun {name}(n: int, acc: int, xs: [int]) -> {gives} {{", "    var h = acc", *self.block(["n", "h"], 0, False, "    ")]
        if self.r.random() < 0.6:
            lines.append(f"    if n > 0 {{ become {name}(n - {self.r.randrange(1, 4)}, h, xs) }}")
        return [*lines, f"    return {self.out(['n', 'h'])}", "}"]

    def program(self) -> str:
        """The whole program: `main` runs the case of its first argument."""
        lines = [HEAD, "fun less(a: int, b: int) -> int { return if a < b { a } else { b - 1 } }"]
        cases = []
        for k in range(CASES // 3):
            name = f"f{k}"
            lines += self.function(name)
            shown = {"int": f"{name}(n, 7, xs)", "option": f"{name}(n, 7, xs).unwrap_or(-1)",
                     "result": f'(match {name}(n, 7, xs) {{ Ok(v) => f"{{v}}", Err(e) => e }})'}[self.kind]
            cases += [f"        {len(cases) + j} => {{\n            let n = {self.r.randrange(0, 9)}\n            print({shown})\n        }}"
                      for j in range(3)]
        lines += ["fun main() {", "    let xs = [3, 1, 4, 1, 5]", "    match process.args()[1].len() {", *cases, "        _ => {}", "    }", "}"]
        return "\n".join(lines) + "\n"


# the cases of a program: the length of its first argument picks one
CASES = 12
