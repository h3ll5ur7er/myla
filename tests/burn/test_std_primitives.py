"""Burn tests: a primitive the standard library is to use once the seeds know
it (MYLA-2270): `__plain_size(xs)`, the bytes of an element of the list `xs`
that can be copied as bytes."""
import os
import subprocess
import tempfile
import unittest

from ._native import (CAN_BUILD_NATIVE, SKIP_REASON, STDLIB_ROOT, Program, build_and_run_full, check_file,
                      selfhost_run, write_program)
from ._tools import selfhost_tool

# Each kind of element with its size, 0 for one that holds a reference to the
# heap or has no size; asked by a generic function, by a method and of a list
# with elements, whose size its cell shows too.
SIZES = """struct Pixel { r: uint8, g: uint8 }
struct Place { x: int, y: int, z: float }
struct Named { name: str, at: int }
struct Nothing {}
struct Pair<A, B> { a: A, b: B }
enum Side { Left, Right }
enum Shape { Dot, Circle(float), Box(int, int) }
enum Tree { Leaf, Node(Tree, Tree) }

#allow(primitive)
fun size<T>(xs: [T]) -> int64 {
    return __plain_size(xs)
}

impl<T> [T] {
    #allow(primitive)
    fun plain(self) -> int64 { return __plain_size(self) }
}

fun of<T>(name: str, xs: [T]) {
    var none: [T] = []
    print(f"{name} {size(xs)} {size(none)} {xs.plain()}")
}

#allow(primitive)
fun main() {
    of("bool", [true])
    of("uint8", [1u8, 2u8])
    of("int8", [1i8])
    of("uint16", [1u16])
    of("int", [1])
    of("char", ['a'])
    of("float32", [1.0f32])
    of("int64", [1i64])
    of("float", [1.0])
    of("Pixel", [Pixel { r: 1, g: 2 }])
    of("Place", [Place { x: 1, y: 2, z: 3.0 }])
    of("(int, bool)", [(1, true)])
    of("Pair<int, float>", [Pair { a: 1, b: 2.0 }])
    of("Side", [Side.Left])
    of("Shape", [Shape.Dot, Shape.Box(1, 2)])
    of("Option<int>", [Some(1), None])
    of("()", [()])
    of("Nothing", [Nothing {}])
    of("str", ["a"])
    of("[uint8]", [[1u8]])
    of("[int: int]", [[1: 2]])
    of("Named", [Named { name: "a", at: 1 }])
    of("Pair<int, str>", [Pair { a: 1, b: "b" }])
    of("Option<str>", [Some("a")])
    of("Tree", [Tree.Leaf])
    of("() -> int", [() => 1])
    // the list is a value like another: evaluated once
    var n = 0
    let fs = [() => [n]]
    print(f"{__plain_size(fs[0]())} {__plain_size([1, 2, 3].map((x) => x as uint16))}")
}
"""

NATIVE = {"bool": 1, "uint8": 1, "int8": 1, "uint16": 2, "int": 4, "char": 4, "float32": 4, "int64": 8, "float": 8,
          "Pixel": 16, "Place": 24, "(int, bool)": 16, "Pair<int, float>": 16, "Side": 8, "Shape": 24, "Option<int>": 16,
          "()": 0, "Nothing": 0, "str": 0, "[uint8]": 0, "[int: int]": 0, "Named": 0, "Pair<int, str>": 0,
          "Option<str>": 0, "Tree": 0, "() -> int": 0}

class StdPrimitives(unittest.TestCase):
    maxDiff = None

    def interpreted(self, source: str) -> tuple[str, str, int]:
        with tempfile.TemporaryDirectory() as tmp:
            return selfhost_run(write_program(tmp, source))

    def native(self, source: str) -> tuple[str, str, int]:
        with tempfile.TemporaryDirectory() as tmp:
            return build_and_run_full(check_file(write_program(tmp, source)))

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_the_plain_size_natively(self):
        want = "".join(f"{name} {n} {n} {n}\n" for name, n in NATIVE.items()) + "4 2\n"
        self.assertEqual(self.native(SIZES), (want, "", 0))

    def test_the_plain_size_interpreted(self):
        # its lists hold values, not bytes: nothing to copy as bytes
        want = "".join(f"{name} 0 0 0\n" for name in NATIVE) + "0 0\n"
        self.assertEqual(self.interpreted(SIZES), (want, "", 0))

    def test_what_they_take(self):
        for call, message in (
                ("__plain_size()", "__plain_size() takes 1 argument(s)"),
                ("__plain_size([1], [2])", "__plain_size() takes 1 argument(s)"),
                ("__plain_size(1)", "__plain_size() takes a list, found 'int32'"),
                ('__plain_size("a")', "__plain_size() takes a list, found 'str'")):
            with self.subTest(call=call), tempfile.TemporaryDirectory() as tmp:
                path = write_program(tmp, f"#allow(primitive)\nfun main() {{ {call} }}\n")
                ran = subprocess.run([selfhost_tool("main"), "check", path, "--stdlib", STDLIB_ROOT],
                                     capture_output=True, text=True)
                self.assertEqual(ran.returncode, 1)
                self.assertIn(f"type error: {message}\n", ran.stderr)

    def test_a_program_is_warned(self):
        # as of every primitive that touches no raw memory (D100)
        for call in ("let n = __plain_size([1])",):
            with self.subTest(call=call), tempfile.TemporaryDirectory() as tmp:
                path = write_program(tmp, f"fun main() {{ {call} }}\n")
                ran = subprocess.run([selfhost_tool("main"), "check", path, "--stdlib", STDLIB_ROOT],
                                     capture_output=True, text=True)
                self.assertEqual(ran.returncode, 0, ran.stderr)
                self.assertIn("warning[primitive]: '" + call.split("= ")[-1].split("(")[0] + "'", ran.stderr)


if __name__ == "__main__":
    unittest.main()
