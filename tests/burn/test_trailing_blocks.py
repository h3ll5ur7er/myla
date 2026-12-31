"""Burn test: a call's trailing block (D320, MYLA-990 step 1).

A block on the call's line after its argument list is its last argument:
when the last parameter has a function type, `f(args) { body }` is
`f(args, () => body)` (an async lambda for an async function type), and the
parameters of one that takes some are written first, `f(xs) { (x) => … }`.
Without other arguments the parentheses may be left out, `name { … }`. The
checker turns the block into that lambda, so the interpreter and native code
see an ordinary call and agree."""
import os
import subprocess
import tempfile
import unittest

from tests.burn._native import CAN_BUILD_NATIVE, SKIP_REASON, run_source_both_now
from tests.burn._tools import STDLIB_ROOT, selfhost_tool

PROGRAM = """import std.task as task

struct Point {
    x: int,
    y: int,
}

fun twice(f: () -> int) -> int {
    return f() + f()
}

fun run(label: str, body: () -> ()) {
    print(f"<{label}>")
    body()
    print(f"</{label}>")
}

fun each(xs: [int], f: (int) -> ()) {
    for x in xs {
        f(x)
    }
}

fun fold(xs: [int], start: int, step: (int, int) -> int) -> int {
    var acc = start
    for x in xs {
        acc = step(acc, x)
    }
    return acc
}

fun nothing() -> str {
    return "none"
}

fun later(tag: str, sep: str = ": ", make: () -> str = nothing) -> str {
    return tag + sep + make()
}

struct Button {
    label: str,
}

impl Button {
    fun on_click(self, action: () -> str) -> str {
        return f"{self.label} -> {action()}"
    }
}

async fun fetch(n: int) -> int {
    return n * 2
}

#main
async fun main() {
    let k = 20
    print(twice() { k + 1 })
    print(twice { 3 })
    run("a") {
        print("inside")
        print(k)
    }
    each([1, 2, 3]) { (x) => print(x * 10) }
    print(fold([1, 2, 3, 4], 0) { (acc, x) => acc + x })
    print(later("t") { "made" })
    print(later("t", " = ") { "made" })
    print(later("u"))
    let b = Button { label: "Save" }
    print(b.on_click() { "saved" })
    let r = await task.timeout(500) { await fetch(21) }
    print(r.unwrap_or(0))
    let p = Point { x: 1, y: 2 }
    print(p.x + p.y)
    if (twice { 1 }) == 2 {
        print("heads still work")
    }
}
"""

WANT = ("42\n6\n<a>\ninside\n20\n</a>\n10\n20\n30\n10\nt: made\nt = made\nu: none\nSave -> saved\n42\n3\n"
        "heads still work\n")


# A generic function's block whose annotated parameters solve its type
# parameters, which its result then takes (`Ok`'s error type), as a lambda's in
# the parentheses do; a method's; a part known, a part annotated (MYLA-1112)
GENERIC = """import std.collections.cache as cache

struct Box<A> { a: A }
impl<A> Box<A> {
    fun with<B, C>(self, f: (A, B) -> Result<C, B>, b: B) -> Result<C, B> { return f(self.a, b) }
    fun same<B>(self, b: B, f: (B) -> B) -> B { return f(b) }
}
fun last<B, C>(b: int, f: (int, B) -> Result<C, B>) -> bool { return b > 0 }

fun main() {
    var fib = cache.recursive() { (n: int, known: [int: int64]) => {
        if n < 2 { return Ok(n as int64) }
        let Some(a) = known.get(n - 1) else { return Err(n - 1) }
        let Some(b) = known.get(n - 2) else { return Err(n - 2) }
        return Ok(a + b)
    } }
    print(fib.get(60))
    var sq = cache.recursive((n: int, known: [int: int]) => { return Ok(n * n) })
    print(sq.get(7))
    let r: Result<bool, str> = Box { a: 3 }.with((x, y: str) => if x > 2 { Err(y) } else { Ok(true) }, "big")
    print(r == Err("big"))
    print(Box { a: 3 }.same(4) { (x) => x * 2 })
    print(last(1) { (x, y: str) => { if x > 2 { return Err(y) }; return Ok(true) } })
}
"""


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TrailingBlocks(unittest.TestCase):
    def test_in_the_interpreter_and_natively(self):
        self.assertEqual(run_source_both_now(PROGRAM), (WANT, "", 0))

    def test_annotated_parameters_solve_a_generic_call(self):
        self.assertEqual(run_source_both_now(GENERIC), ("1548008755920\n49\ntrue\n8\ntrue\n", "", 0))

    def test_errors(self):
        f = "fun g(n: int) -> int {\n    return n\n}\n\nfun each(xs: [int], f: (int) -> ()) {\n}\n\n"
        cases = {
            "not_a_function": (f + "fun main() {\n    print(g() { 1 })\n}\n",
                               "a block after a call is its last argument, a function or a list, but 'int32' is expected there"),
            "parameters_missing": (f + "fun main() {\n    each([1]) { print(1) }\n}\n",
                                   "the block is a function of 1 parameter(s): write them first, '{ (a) => … }'"),
            "type_arguments_open": ("fun step<K, V>(n: int, f: (K, [K: V]) -> V) {\n}\n\nfun main() {\n    step(1) { (n: int, known) => n }\n}\n",
                                    "the '(K, [K: V]) -> V' expected there leaves K, V open: write its parameters with their types, "
                                    "'{ (a: …, b: …) => … }', or give the call its type arguments"),
            "in_a_head": (f + "fun main() {\n    if g(1) { 1 } == 1 {\n    }\n}\n", "parse error"),
            "builtin": ("fun main() {\n    print(1) { 2 }\n}\n", "a block after a call is its last argument"),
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
