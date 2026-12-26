"""Burn tests: two primitives the standard library is to use once the seeds
know them (MYLA-2270, MYLA-2271): `__plain_size(xs)`, the bytes of an element
of the list `xs` that can be copied as bytes, and `__heap_trim()`, which gives
the big cells the workers keep back to the system (what it gives back is
measured in test_big_cells)."""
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

# Cells freed and kept, given back, taken again: nothing is given back twice
# or read after; TASKS or not (the runtime's allocator is another one).
TRIM = """import std.list as list
import std.task as task

fun work(mb: int, v: uint8) -> int {
    let xs = list.filled(mb * 1048576, v)
    return xs[0] as int + xs[xs.len() - 1] as int
}

#allow(primitive)
async fun turns(n: int) -> int {
    var sum = 0
    for i in 0..n {
        sum += work(17 + i % 3, 1u8)
        __heap_trim()
        await task.yield()
        __heap_trim()
    }
    return sum
}

#allow(primitive)
async fun main() {
    __heap_trim()
    let live = list.filled(20 * 1048576, 7u8)
    MANY
    __heap_trim()
    print(live[live.len() - 1])
}
"""
ONE = "print(await turns(12))"
TASKS = "print((await task.all([async () => await turns(4), async () => await turns(4), async () => await turns(4)])).sum(0))"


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

    def test_the_heap_trimmed(self):
        for name, many in (("one", ONE), ("tasks", TASKS)):
            source = TRIM.replace("MANY", many)
            with self.subTest(program=name):
                self.assertEqual(self.interpreted(source), ("24\n7\n", "", 0))
                if CAN_BUILD_NATIVE:
                    self.assertEqual(self.native(source), ("24\n7\n", "", 0))

    def test_what_they_take(self):
        for call, message in (
                ("__plain_size()", "__plain_size() takes 1 argument(s)"),
                ("__plain_size([1], [2])", "__plain_size() takes 1 argument(s)"),
                ("__plain_size(1)", "__plain_size() takes a list, found 'int32'"),
                ('__plain_size("a")', "__plain_size() takes a list, found 'str'"),
                ("__heap_trim(1)", "__heap_trim() takes no arguments")):
            with self.subTest(call=call), tempfile.TemporaryDirectory() as tmp:
                path = write_program(tmp, f"#allow(primitive)\nfun main() {{ {call} }}\n")
                ran = subprocess.run([selfhost_tool("main"), "check", path, "--stdlib", STDLIB_ROOT],
                                     capture_output=True, text=True)
                self.assertEqual(ran.returncode, 1)
                self.assertIn(f"type error: {message}\n", ran.stderr)

    def test_a_program_is_warned(self):
        # as of every primitive that touches no raw memory (D100)
        for call in ("let n = __plain_size([1])", "__heap_trim()"):
            with self.subTest(call=call), tempfile.TemporaryDirectory() as tmp:
                path = write_program(tmp, f"fun main() {{ {call} }}\n")
                ran = subprocess.run([selfhost_tool("main"), "check", path, "--stdlib", STDLIB_ROOT],
                                     capture_output=True, text=True)
                self.assertEqual(ran.returncode, 0, ran.stderr)
                self.assertIn("warning[primitive]: '" + call.split("= ")[-1].split("(")[0] + "'", ran.stderr)


if __name__ == "__main__":
    unittest.main()
