"""Burn test: line continuation (D104 (3), MYLA-224).

A newline inside `( )` or `[ ]` (but not inside a `{ }` block within them)
and a newline after a binary operator that ends a line don't end the
statement; a line that starts with an operator still starts a new one, and
a line that ends in `>` (which also closes a generic type) still ends. The
self-hosted interpreter and native code agree."""
import os
import subprocess
import tempfile
import unittest

from tests.burn._native import CAN_BUILD_NATIVE, SKIP_REASON, run_source_both_now
from tests.burn._tools import STDLIB_ROOT, selfhost_tool

_PROGRAM = """struct Box<T> {
    v: T,
}

typealias Num = Box<int>
fun inc(x: int) -> int {
    return x + 1
}

fun mul(x: int, k: int) -> int {
    return x * k
}

fun add3(
    a: int,
    b: int,
    c: int
) -> int {
    return a + b + c
}

fun apply(f: (int) -> int, x: int) -> int {
    return f(x)
}

fun main() {
    let x = 1 +
        2 *
        3
    print(x)
    let ok = x > 5 &&
        x < 10
    print(ok)
    let y = 5 |>
        inc |>
        mul(3)
    print(y)
    let z = (1
        + 2
        - 10)
    print(z)
    print(add3(
        1,
        2,
        3
    ))
    let xs = [10, 20, 30]
    print(xs[
        1
    ])
    let t = (1,
        "two")
    print(t.1)
    let w = apply((v: int) => {
        let u = v + 1
        return u * 2
    }, 3)
    print(w)
    print(match w {
        8 => "eight"
        _ => "other"
    })
    let n: Num = Box { v: 4 }
    print(n.v)
    var b = 10
    - 3
    print(b)
}
"""

_WANT = "7\ntrue\n18\n-7\n6\n20\ntwo\n8\neight\n4\n10\n"


# Long statements over several lines without parentheses (MYLA-589, D315):
# a line that starts with `.name` (or `.0`) or with a binary operator that can't begin
# an expression continues the line before it; a line that ends with `=`,
# `=>`, `->` or a `,` outside brackets continues on the next. A line that
# starts with `.Name` and has a `=>` of its own outside brackets is a match
# arm's pattern. Blank lines and comments between don't matter.
PROGRAM = """from std.io import println,
    eprintln

enum Color {
    Red,
    Green,
    Blue,
}

struct P {
    x: int,
    y: int,
}

impl P {
    fun moved(self, d: int) -> P {
        return P { x: self.x + d, y: self.y + d }
    }

    fun sum(self) -> int {
        return self.x
            + self.y
    }
}

fun pair(a: int, b: int) -> (int, int) {
    return a,
        b
}

fun pick(c: Color, xs: [int]) -> int {
    return match c {
        .Red => xs
            .len()
        .Green =>
            2
        Color.Blue => xs
            .map((x: int) => x * 10)
            .filter((x: int) => x > 10)
            .len() * 100
    }
}

fun twice(x: int, f: (int) ->
    int) -> int {
    return f(f(x))
}

fun main() {
    let xs = [1, 2, 3]
    let ys = xs
        .map((x: int) => x * 10)
        .filter((x: int) => x > 10)
    println(f"{ys.len()} {ys[0]}")
    let total =
        xs.len()
            * 2
            + 1
    println(f"{total}")
    let ok = total > 3
        && total < 10
        || false
    println(f"{ok}")
    let same = total
        == 7
    println(f"{same}")
    let big = total
        as int64
        << 40
    println(f"{big}")
    let piped = 5
        |> twice((v: int) =>
            v + 1)
    println(f"{piped}")
    let p = P { x: 1, y: 2 }
        // a comment between the lines
        .moved(3)

        .moved(1)
    println(f"{p.sum()}")
    println(f"{pick(Color.Red, xs)} {pick(Color.Green, xs)} {pick(Color.Blue, xs)}")
    let (a, b) = pair(4, 5)
    println(f"{a} {b}")
    let second = pair(6, 7)
        .1
    println(f"{second}")
    println(
        f"{xs.len()}"
    )
    var n = 10
    - 3
    println(f"{n}")
    let bits = 6
        & 3
        | 8
        ^ 1
    println(f"{bits}")
    let shown = " ab "
        .trim()
        .to_upper()
    eprintln(shown)
}
"""

WANT = "2 20\n7\ntrue\ntrue\n7696581394432\n7\n11\n3 2 200\n4 5\n7\n3\n10\n11\n"


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class LongStatements(unittest.TestCase):
    def test_in_the_interpreter_and_natively(self):
        self.assertEqual(run_source_both_now(PROGRAM), (WANT, "AB\n", 0))

    def check(self, src: str) -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bad.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(src)
            return subprocess.run([selfhost_tool("main"), "check", path, "--stdlib", STDLIB_ROOT],
                                  capture_output=True, text=True)

    def test_what_stays_an_error(self):
        cases = [
            # a compound assignment is no binary operator
            ("fun main() {\n    var x = 1\n    x\n        += 1\n}\n", "expected an expression, found '+'"),
            # `..` is no `.name`
            ("fun main() {\n    for i in 0\n        ..3 {\n    }\n}\n", "parse error"),
            # a line that ends with `=` before a declaration
            ("fun main() {\n    let x =\n}\n", "expected an expression, found '}'"),
        ]
        for src, want in cases:
            with self.subTest(src=src):
                proc = self.check(src)
                self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                self.assertIn(want, proc.stderr)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class LineContinuation(unittest.TestCase):
    def test_continued_lines_in_the_interpreter_and_natively(self):
        myla = selfhost_tool("main")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cont.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(_PROGRAM)
            proc = subprocess.run([myla, "interp", path, "--stdlib", STDLIB_ROOT], capture_output=True, text=True)
            self.assertEqual((proc.stdout, proc.stderr, proc.returncode), (_WANT, "", 0))
            exe = os.path.join(tmp, "cont")
            built = subprocess.run([myla, "build", path, "-o", exe, "--stdlib", STDLIB_ROOT], capture_output=True,
                                   text=True)
            self.assertEqual(built.returncode, 0, built.stderr)
            proc = subprocess.run([exe], capture_output=True, text=True)
            self.assertEqual((proc.stdout, proc.stderr, proc.returncode), (_WANT, "", 0))

    def test_an_operator_at_the_end_of_the_file(self):
        myla = selfhost_tool("main")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "open.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("fun main() {\n    let x = 1 +\n}\n")
            proc = subprocess.run([myla, "check", path, "--stdlib", STDLIB_ROOT], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 1)
            self.assertIn("parse error: expected an expression, found '}'", proc.stderr)


if __name__ == "__main__":
    unittest.main()
