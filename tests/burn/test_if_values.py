"""Burn tests of `if c { 1 } else { 0 }` (MYLA-2351): an `if` value whose sides
are 1 and 0, or -1 and 0, either way round, is its condition's own 0 or 1, not
a branch. The code is read on every target; the values are the interpreter's,
for every type of number and comparison, NaN's among them."""
from __future__ import annotations

import os
import re
import tempfile
import unittest

from ._native import CAN_BUILD_NATIVE, READS_X86, SKIP_REASON, Program, native_build, selfhost_run, write_program
from .test_simd import assembly, build, run

INTEGERS = [f"{kind}{bits}" for kind in ("int", "uint") for bits in (8, 16, 32, 64)]
COMPARISONS = ["<", "<=", ">", ">=", "==", "!="]
TARGETS = ("x86_64-linux", "aarch64-linux", "wasm32-wasi")

# a jump that a condition decides (wasm32: any structure at all, as the
# functions read here are straight)
BRANCH = {"x86_64-linux": r"\n\tj(?!mp)\w+ ", "aarch64-linux": r"\n\t(b\.\w+|cbn?z|tbn?z) ", "wasm32-wasi": r"\n\t(br_if|br_table|if|block|loop)\b"}
COMPARED = {"x86_64-linux": r"\n\tset\w+ ", "aarch64-linux": r"\n\tcset ", "wasm32-wasi": r"\n\t[if]\d\d\.(eq|ne|[lg][te])"}


def sides(t: str) -> list[tuple[str, str]]:
    return [("1", "0"), ("0", "1"), *((("-1", "0"), ("0", "-1")) if t.startswith("i") else ())]


def function(asm: str, name: str) -> str:
    """The code of `name`, as every target ends a function."""
    return re.search(rf"^myla_{name}:\n(.*?)(?=^\tend_function|^[\w$]+:|\Z)", asm, re.S | re.M).group(1)


class Code(unittest.TestCase):
    maxDiff = 4000

    def read(self, functions: list[tuple[str, str]], has_branch: bool) -> None:
        """`functions`: the parameters and the result, and the body of each."""
        text = "\n".join([*(f"fun f{k}({head} {{ {body} }}" for k, (head, body) in enumerate(functions)), "fun main() {",
                          *(f"    print(f{k}({', '.join(self.argument(p) for p in re.findall(r': ([^,)]+)', head.split('->')[0]))}))"
                            for k, (head, _) in enumerate(functions)), "}", ""])
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, text)
            for target in TARGETS:
                for flags in ([], ["--checked"]):
                    asm = assembly(path, "--no-inline", *flags, target=["--target", target])
                    for k, case in enumerate(functions):
                        with self.subTest(case, target=target, flags=flags):
                            body = "\n" + function(asm, f"f{k}")
                            if has_branch:
                                self.assertRegex(body, BRANCH[target])
                            else:
                                self.assertRegex(body, COMPARED[target])
                                self.assertNotRegex(body, BRANCH[target])

    @staticmethod
    def argument(t: str) -> str:
        return {"bool": "true", "str": '"a"'}.get(t, "1.5" if t.startswith("float") else "1")

    def test_no_branch(self) -> None:
        cases = [(f"a: {u}, b: {u}) -> {t}", f"return if a {op} b {{ {yes} }} else {{ {no} }}")
                 for t in INTEGERS for yes, no in sides(t)
                 for u, op in [("uint64", "<"), ("int", ">="), ("float", "<"), ("float32", ">"), ("uint8", "==")]]
        self.read([*cases, *self.IN_EXPRESSIONS], False)

    IN_EXPRESSIONS = [
        # a carry, a count, one that is changed, a side that is a cast's, two of them
        ("a: uint64, b: uint64) -> uint64", "let s = a.wrapping_add(b); return s ^ if s < a { 1 } else { 0 }"),
        ("a: int, b: int) -> int64", "return (if !(a < b) { 1 } else { 0 }) as int64"),
        ("a: int, b: int, c: float) -> int", "return (if a < b { 1 } else { 0 }) | (if c < 2.5 { -1 } else { 0 })"),
        ("a: int, b: int) -> bool", "return if a < b { false } else { true }"),
        ("a: int, b: int) -> bool", "return if a < b { true } else { false }"),
    ]

    def test_other_sides_branch(self) -> None:
        # a side that isn't one of those numbers, and one that may trap
        self.read([("a: int, b: int) -> int", "return if a < b { a / b } else { 0 }"), ("a: int, b: int) -> int", "return if a < b { 1 } else { 5000 }")], True)

    def test_a_branch_compares_once(self) -> None:
        # any other `if` value goes by its condition, not by a 0 or 1 made of it
        text = "\n".join(["fun f(a: int, b: int, c: float) -> int {", "    let x = if a < b { a } else { 7 }", "    return if c < 1.5 || a == 3 { x * 2 } else { b }", "}",
                          "fun main() { print(f(1, 2, 3.0)) }", ""])
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, text)
            for target in TARGETS[:2]:
                with self.subTest(target=target):
                    self.assertNotRegex("\n" + function(assembly(path, "--no-inline", target=["--target", target]), "f"), COMPARED[target])


def program() -> str:
    """Every pair of sides of every type under every comparison of every type,
    alone, in a sum, in a loop, and as the condition of another."""
    out, main = [], ["fun main() {", "    let nan = 0.0 / 0.0", "    let big = 1.0 / 0.0"]
    values = {t: ["0", "1", "2", "7", str((1 << int(t.removeprefix("uint"))) - 1), str(1 << int(t.removeprefix("uint")) - 1)] if t[0] == "u"
              else ["0", "1", "-1", "7", str((1 << int(t.removeprefix("int")) - 1) - 1), f"-{(1 << int(t.removeprefix('int')) - 1) - 1} - 1"] for t in INTEGERS}
    values["float"] = ["0.0", "-0.0", "1.5", "nan", "big", "-big"]
    values["float32"] = [f"({v}) as float32" for v in values["float"]]
    values["char"] = ["'a'", "'b'", "'\\u{1F600}'"]
    values["str"] = ['"a"', '"b"', '"ab"', '""']
    for u, vs in values.items():
        main.append(f"    let {u}s: [{u}] = [{', '.join(vs)}]")
    for k, u in enumerate(values):
        t = INTEGERS[k % len(INTEGERS)]
        for m, op in enumerate(COMPARISONS):
            for n, (yes, no) in enumerate([("1", "0"), ("0", "1"), ("-1", "0"), ("0", "-1")]):
                r = t if yes + no in ("10", "01") else INTEGERS[(k + m) % 4]
                name, value = f"{u}_{m}_{n}", f"if a {op} b {{ {yes} }} else {{ {no} }}"
                # by itself; what a loop adds up; of `!`, `&&` and `||`; a condition of another; one in a side of another
                out += [f"fun {name}(a: {u}, b: {u}) -> {r} {{ return {value} }}",
                        f"fun {name}_all(xs: [{u}], b: {u}) -> int64 {{", "    var (n, h, i) = (0i64, 7i64, 0)", "    for a in xs {",
                        f"        let x: {r} = {value}", "        n += x as int64", f"        let y: {r} = if !(a {op} b) && i != 2 || i == 4 {{ {yes} }} else {{ {no} }}",
                        f"        let z: {r} = if {name}(a, b) == 0 {{ {no} }} else {{ {yes} }}",
                        f"        let w: {r} = if i % 2 == 0 {{ {value} }} else {{ if b {op} a {{ {yes} }} else {{ {no} }} }}",
                        "        h = h.wrapping_mul(31).wrapping_add(x as int64 + y as int64 * 3 + z as int64 * 9 + w as int64 * 27)", "        i += 1", "    }",
                        "    return h.wrapping_mul(1000).wrapping_add(n)", "}"]
                main += ["    print(\"" + name + "\")", f"    for b in {u}s {{", "        var line = \"\"", f"        for a in {u}s {{ line = line + f\" {{{name}(a, b)}}\" }}",
                         f"        print(f\"{{line}} {{{name}_all({u}s, b)}}\")", "    }"]
    return "\n".join([*out, *main, "}", ""])


# what the condition does is done, once, and in its place
EFFECTS = """fun told(s: str, b: bool) -> bool {
    print(s)
    return b
}
fun twice(s: str) -> str { return s + s }
struct P { n: int, s: str }
fun flags(xs: [int], p: P) -> int {
    var ys = xs
    let a = if told("a", ys.pop() > 2) { 1 } else { 0 }
    let b = if told("b", a == 1) || told("c", true) { 0 } else { 1 }
    let c = if told("d", false) && told("e", true) { -1 } else { 0 }
    let d = if twice(p.s) == "xx" { 1 } else { 0 }
    let e = if twice(p.s).len() > ys.len() { "more" } else { twice("less") }
    ys[if d == 1 { 0 } else { 1 }] = if ys.len() == 2 { 1 } else { 0 }
    print(f"{a} {b} {c} {d} {e} {ys[0]} {ys[1]}")
    return a * 1000 + b * 100 + c * 10 + d
}
fun main() {
    print(flags([1, 2, 3], P { n: 1, s: "x" }))
    print(flags([4, 5, 1], P { n: 1, s: "yy" }))
    print(if [1, 2][if "a" < "b" { 1 } else { 0 }] == 2 { 1 } else { 0 })
}
"""


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class Same(unittest.TestCase):
    maxDiff = 4000

    def same(self, text: str) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, text)
            want = selfhost_run(path)
            self.assertEqual(want[1:], ("", 0))
            native_build(Program(path), os.path.join(tmp, "prog"))
            self.assertEqual(run(os.path.join(tmp, "prog")), want)
            for name, flags in (("checked", ["--checked"]), ("calls", ["--no-inline"]), *([("debug", ["-g"])] if READS_X86 else [])):
                self.assertEqual(run(build(path, os.path.join(tmp, name), *flags)), want, name)

    def test_every_type_and_comparison(self) -> None:
        self.same(program())

    def test_what_the_condition_does(self) -> None:
        self.same(EFFECTS)


if __name__ == "__main__":
    unittest.main()
