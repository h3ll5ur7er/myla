"""Burn test: named arguments (D317, MYLA-987).

A call's argument may be `name: value`, the parameter's name: positional
arguments first, named ones after them in any order, and a parameter with a
default may be left out anywhere once the ones after it are named. The checker
reorders the arguments and fills the defaults where it fills them for a
positional call (`fill_in`), so the interpreter and native code see a whole
positional call and agree."""
import os
import subprocess
import tempfile
import unittest

from tests.burn._native import CAN_BUILD_NATIVE, SKIP_REASON, run_source_both_now
from tests.burn._tools import STDLIB_ROOT, selfhost_tool

PROGRAM = """trait Shape {
    fun scaled(self, by: int, plus: int) -> int
}

struct Sq {
    side: int,
}

impl Shape for Sq {
    fun scaled(self, k: int, plus: int) -> int {
        return self.side * k + plus
    }
}

impl Sq {
    fun grown(self, by: int = 1, twice: bool = false) -> Sq {
        var s = self.side + by
        if twice {
            s += by
        }
        return Sq { side: s }
    }
}

fun slider(value: float, lo: float = 0.0, to: float = 1.0, step: float = 0.0) -> str {
    return f"{value} in {lo}..{to} by {step}"
}

fun trace(tag: str, v: int) -> int {
    print(f"  {tag}")
    return v
}

fun three(a: int, b: int, c: int) -> int {
    return a * 100 + b * 10 + c
}

fun pick<T>(first: T, second: T, take_second: bool = false) -> T {
    if take_second {
        return second
    }
    return first
}

fun shape_twice<S: Shape>(s: S) -> int {
    return s.scaled(plus: 1, by: 2)
}

async fun fetch(id: int, tries: int = 2, wait: int = 0) -> int {
    return id * 100 + tries * 10 + wait
}

fun count(n: int, acc: int = 0, step: int = 1) -> int {
    if n == 0 {
        return acc
    }
    become count(n - 1, step: step, acc: acc + step)
}

#main
async fun main() {
    print(slider(0.5, to: 100.0, step: 1.0))
    print(slider(0.5, step: 2.0))
    print(slider(value: 0.25))
    print(slider(0.5, 0.1, step: 0.5))
    print(three(c: 3, a: 1, b: 2))
    print(three(1, c: 3, b: 2))
    // the arguments run in their parameters' order, as the positional call does
    print(three(c: trace("c", 3), a: trace("a", 1), b: trace("b", 2)))
    let s = Sq { side: 2 }
    print(s.grown(twice: true).side)
    print(s.grown(by: 3).side)
    print(s.scaled(k: 3, plus: 4))
    print(shape_twice(s))
    print(pick(1, 2, take_second: true))
    print(pick(second: "b", first: "a"))
    print(await fetch(1, wait: 5))
    async let a = fetch(id: 2, tries: 4)
    print(await a)
    print(count(4, step: 2))
}
"""

WANT = ("0.5 in 0..100 by 1\n0.5 in 0..1 by 2\n0.25 in 0..1 by 0\n0.5 in 0.1..1 by 0.5\n123\n123\n"
        "  a\n  b\n  c\n123\n4\n5\n10\n5\n2\na\n125\n240\n8\n")


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class NamedArguments(unittest.TestCase):
    def test_in_the_interpreter_and_natively(self):
        self.assertEqual(run_source_both_now(PROGRAM), (WANT, "", 0))

    def test_errors(self):
        f = "fun f(a: int, b: int = 2, c: int = 3) -> int {\n    return a + b + c\n}\n\n"
        cases = {
            "unknown_name": (f + "fun main() {\n    print(f(1, d: 4))\n}\n", "function 'f' has no parameter 'd'"),
            "twice": (f + "fun main() {\n    print(f(1, b: 4, b: 5))\n}\n", "argument 'b' is given twice"),
            "positional_and_named": (f + "fun main() {\n    print(f(1, a: 4))\n}\n", "argument 'a' is given twice"),
            "positional_after_named": (f + "fun main() {\n    print(f(b: 4, 1))\n}\n",
                                       "a positional argument can't follow a named one"),
            "missing": (f + "fun main() {\n    print(f(c: 4))\n}\n", "function 'f' needs an argument for parameter 'a'"),
            "function_value": (f + "fun main() {\n    let g = f\n    print(g(1, b: 2))\n}\n",
                               "named argument 'b': a function value, a variant or a builtin takes its arguments by position"),
            "builtin": ("fun main() {\n    var xs = [1]\n    xs.push(v: 2)\n}\n",
                        "named argument 'v': a function value, a variant or a builtin takes its arguments by position"),
            "partial": (f + "fun main() {\n    let g = f(_, c: 2)\n}\n",
                        "named argument 'c': a function value, a variant or a builtin takes its arguments by position"),
            "wrong_type": (f + "fun main() {\n    print(f(1, c: \"x\"))\n}\n",
                           "argument type mismatch in call to 'f': expected 'int32', found 'str'"),
            "method": ("struct P {\n    x: int,\n}\n\nimpl P {\n    fun m(self, k: int) -> int {\n        return k\n    }\n}\n\n"
                       "fun main() {\n    print(P { x: 1 }.m(j: 1))\n}\n", "method 'm' has no parameter 'j'"),
        }
        myla = selfhost_tool("main")
        with tempfile.TemporaryDirectory() as tmp:
            for name, (src, want) in cases.items():
                with self.subTest(case=name):
                    path = os.path.join(tmp, name + ".my")
                    with open(path, "w", encoding="utf-8") as fh:
                        fh.write(src)
                    proc = subprocess.run([myla, "check", path, "--stdlib", STDLIB_ROOT], capture_output=True,
                                          text=True)
                    self.assertEqual(proc.returncode, 1, proc.stderr)
                    self.assertIn(want, proc.stderr)


if __name__ == "__main__":
    unittest.main()
