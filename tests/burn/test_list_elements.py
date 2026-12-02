"""Burn test: `if` and `for` as elements of a list literal (D316, MYLA-988).

In a list literal an element may be an `if` without a final `else` (no
element when no branch holds) or a `for` (its block's value once a turn); a
block's value may itself be such an `if` (a filter). A branch's or block's
value is one element, never spread; an `if` with a final `else` is the value
it always was. The parser rewrites the literal into pushes inside a `match`
arm's block, so `?`, `await` and `return` inside an element act as in the
surrounding function, and the element type is inferred from the elements as
a literal's is (MYLA-401). The self-hosted interpreter and native code
agree."""
import os
import subprocess
import tempfile
import unittest

from tests.burn._native import CAN_BUILD_NATIVE, SKIP_REASON, run_source_both_now
from tests.burn._tools import STDLIB_ROOT, selfhost_tool

PROGRAM = """from std.io import println
import std.task as task

fun join(xs: [str]) -> str {
    var out = ""
    for x in xs {
        if out.len() > 0 { out = out + " " }
        out = out + x
    }
    return out
}

fun nums(xs: [int64]) -> str {
    var out = ""
    for x in xs { out = out + f"{x}," }
    return out
}

fun view(editing: bool, items: [str]) -> [str] {
    return ["header", if editing { "toolbar" }, for item in items { "row " + item }, "footer"]
}

fun grade(n: int) -> [str] {
    return [if n > 90 { "a" } else if n > 80 { "b" }, if n > 50 { "pass" } else { "fail" }]
}

fun parsed(words: [str]) -> Option<[int]> {
    return Some([0, for w in words {
        let v = digit(w)?
        v * 10
    }])
}

fun digit(w: str) -> Option<int> {
    if w == "1" { return Some(1) }
    if w == "2" { return Some(2) }
    return None
}

fun first_big(xs: [int]) -> [int] {
    let ys = [0, for x in xs {
        if x > 100 { return [x] }
        x
    }]
    return ys
}

async fun double(x: int) -> int {
    await task.yield()
    return x * 2
}

async fun doubled(xs: [int]) -> [int] {
    return [-1, for x in xs { await double(x) }, if xs.len() > 2 { await double(100) }]
}

// MYLA-996: the checker types the list from what is pushed onto it and
// the type expected of it, so these need no other element to go by
fun bytes(c: bool) -> [uint8] {
    let b: [uint8] = [1, if c { 2 }]
    return b
}

fun wide(c: bool) -> [int64] {
    return [if c { 4000000000 }, 7]
}

fun only_q(words: [str]) -> Option<[int]> {
    return Some([for w in words { digit(w)? }])
}

async fun only_await(xs: [int]) -> [int] {
    return [for x in xs { await double(x) }]
}

fun running(xs: [int]) -> [int] {
    var n = 0
    return [for x in xs {
        n += x
        n
    }]
}

fun maybe(c: bool) -> int {
    let os = [None, if c { Some(5) }]
    return match os[os.len() - 1] { Some(v) => v, None => 0 }
}

#main
async fun main() {
    println(join(view(true, ["a", "b"])))
    println(join(view(false, [])))
    println(join(grade(95)))
    println(join(grade(85)))
    println(join(grade(10)))
    let big: int64 = 5000000000
    println(nums([1, if big > 0 { big }, for i in 0..3 { i as int64 }]))
    let squares = [for i in 1..5 { i * i }]
    println(f"{squares.len()} {squares[3]}")
    let evens = [for x in [1, 2, 3, 4, 5, 6] { if x % 2 == 0 { x } }]
    println(f"{evens.len()} {evens[0]} {evens[2]}")
    let pairs = [(1, "one"), (2, "two")]
    println(join([for (n, name) in pairs {
        let s = f"{n}={name}"
        s
    }]))
    match parsed(["1", "2"]) {
        Some(vs) => println(f"{vs[1]} {vs[2]}"),
        None => println("none"),
    }
    match parsed(["1", "x"]) {
        Some(vs) => println("some"),
        None => println("none"),
    }
    println(f"{first_big([1, 2]).len()} {first_big([1, 200, 3])[0]}")
    let ds = await doubled([1, 2, 3])
    println(f"{ds.len()} {ds[0]} {ds[3]} {ds[4]}")
    let nested = [[for c in "ab" { c }], if true { ['z'] }]
    println(f"{nested.len()} {nested[0].len()} {nested[1][0]}")
    let none = [if false { 1 }, for x in [7] { if x > 9 { x } }]
    println(f"{none.len()}")
    let words = ["x", "y"]
        .map((w: str) => w + "!")
    println(join([for w in words { w }]))
    let bs = bytes(true)
    println(f"{bs.len()} {bs[1] + 250}")
    let ws = wide(true)
    println(f"{ws[0] + ws[1]}")
    match only_q(["2", "1"]) {
        Some(vs) => println(f"{vs.len()} {vs[0]}"),
        None => println("none"),
    }
    let os = await only_await([4, 5])
    println(f"{os[0]} {os[1]}")
    let rs = running([1, 2, 3])
    println(f"{rs[2]}")
    println(f"{maybe(true)} {maybe(false)}")
}
"""

WANT = ("header toolbar row a row b footer\n"
        "header footer\n"
        "a pass\n"
        "b pass\n"
        "fail\n"
        "1,5000000000,0,1,2,\n"
        "4 16\n"
        "3 2 6\n"
        "1=one 2=two\n"
        "10 20\n"
        "none\n"
        "3 200\n"
        "5 -1 6 200\n"
        "2 2 z\n"
        "0\n"
        "x! y!\n"
        "2 252\n"
        "4000000007\n"
        "2 2\n"
        "8 10\n"
        "6\n"
        "5 0\n")


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class ListElements(unittest.TestCase):
    def test_in_the_interpreter_and_natively(self):
        self.assertEqual(run_source_both_now(PROGRAM), (WANT, "", 0))

    def check(self, src: str) -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bad.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(src)
            return subprocess.run([selfhost_tool("main"), "check", path, "--stdlib", STDLIB_ROOT],
                                  capture_output=True, text=True)

    def test_errors(self):
        cases = [
            # the elements' type, from every element as in a literal
            ("fun main() {\n    let c = true\n    let xs = [1, if c { \"a\" }]\n}\n",
             "type error: type mismatch: 'int32' vs 'str'", "3:15"),
            ("fun main() {\n    let xs = [1, for x in [true] { x }]\n}\n",
             "type error: type mismatch: 'int32' vs 'bool'", "2:15"),
            # outside a list literal an `if` value still needs its `else`
            ("fun main() {\n    let c = true\n    let x = if c { 1 }\n}\n",
             "parse error: an 'if' used as a value needs an 'else'", "3:13"),
            # `if let` and `while` aren't elements
            ("fun main() {\n    let o = Some(1)\n    let xs = [if let Some(v) = o { v }]\n}\n",
             "parse error: an 'if' used as a value needs an 'else'", "3:15"),
            ("fun main() {\n    let xs = [while true { 1 }]\n}\n",
             "parse error: expected an expression, found 'while'", "2:15"),
            # the type expected of the list is its elements' (MYLA-996)
            ("fun main() {\n    let c = true\n    let b: [uint8] = [1, if c { 300 }]\n}\n",
             "type error: integer literal 300 does not fit in 'uint8'", "3:33"),
            ("fun main() {\n    let n: int64 = 1\n    let b: [int32] = [for i in 0..2 { n }]\n}\n",
             "type error: cannot assign value of type '[int64]' to binding of type '[int32]'", "3:5"),
            # a list of only elements whose values nothing gives a type to
            ("fun main() {\n    let xs = [for x in [1] { [] }]\n}\n",
             "type error: cannot infer the element type of an empty list", "2:30"),
            # a block that gives no value
            ("fun main() {\n    let xs = [for x in [1] { let y = x }]\n}\n",
             "parse error: a 'for' element's block ends with the element's value", "2:30"),
            # a nested `for` is no value: elements aren't spread
            ("fun main() {\n    let xs = [for x in [1] { for y in [2] { y } }]\n}\n",
             "parse error: a 'for' element's block ends with the element's value", "2:30"),
        ]
        for src, want, pos in cases:
            with self.subTest(src=src):
                proc = self.check(src)
                self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                self.assertIn(want, proc.stderr)
                self.assertIn(f"bad.my:{pos}", proc.stderr)


if __name__ == "__main__":
    unittest.main()
