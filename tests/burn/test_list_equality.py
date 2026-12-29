"""Burn tests of `==` and `!=` on lists (MYLA-1400): integers, `bool` and
`char` compare as one block (`__equal_bytes`, std.rt), 32 and eight bytes at a
time; every length and every place of the one element that differs gives the
interpreter's answer. Floats keep their `==`."""
from __future__ import annotations

import os
import re
import subprocess
import tempfile
import unittest

from ._native import CAN_BUILD_NATIVE, READS_X86, SKIP_REASON, X86_REASON, Program, native_build, run_argv, selfhost_run, write_program
from ._tools import STDLIB_ROOT, selfhost_tool

# The type, an element from the number `i` and one that differs from it, as
# little as it can (in its highest bit, too).
TYPES = {
    "uint8": ("i as uint8", "x ^ 1u8", "x ^ 128u8"),
    "int16": ("(i * 257) as int16", "x ^ 1i16", "x ^ (-32767i16 - 1i16)"),
    "int32": ("i * 65537", "x ^ 1", "x ^ (-2147483647 - 1)"),
    "uint64": ("i as uint64 * 72340172838076673u64", "x ^ 1u64", "x ^ 9223372036854775808u64"),
    "bool": ("i % 3 == 0", "!x", "!x"),
    "char": ("'a' + i", "x + 1", "x + 256"),
}


def program() -> str:
    out = []
    for t, (make, low, high) in TYPES.items():
        out.append(f"""fun make_{t}(n: int) -> [{t}] {{
    var out: [{t}] = []
    for i in 0..n {{ out.push({make}) }}
    return out
}}
fun low_{t}(x: {t}) -> {t} {{ return {low} }}
fun high_{t}(x: {t}) -> {t} {{ return {high} }}
fun wrong_{t}() -> int {{
    var wrong = 0
    for n in 0..75 {{
        let a = make_{t}(n)
        let b = make_{t}(n)
        if a != b || !(a == b) || !(a == a) {{ wrong += 1 }}
        if a == make_{t}(n + 1) || make_{t}(n + 1) == a {{ wrong += 1 }}
        for k in 0..n {{
            var c = a
            c[k] = low_{t}(c[k])
            if a == c || c == a || !(a != c) {{ wrong += 1 }}
            c[k] = high_{t}(a[k])
            if a == c {{ wrong += 1 }}
            c[k] = a[k]
            if a != c {{ wrong += 1 }}
        }}
    }}
    return wrong
}}""")
    return "\n".join(out) + """
fun floats() -> int {
    let nan = 0.0 / 0.0
    let a = [1.0, 0.0]
    var bits = 0
    if a == [1.0, -0.0] { bits += 1 }
    if [nan] == [nan] { bits += 2 }
    let ns = [nan]
    if ns == ns { bits += 4 }
    if [0.0f32] == [-0.0f32] { bits += 8 }
    if [nan as float32] != [nan as float32] { bits += 16 }
    if [[1, 2], [3]] == [[1, 2], [3]] { bits += 32 }
    if [[1, 2], [3]] == [[1, 2], [4]] { bits += 64 }
    if [(1, 'a')] == [(1, 'a')] { bits += 128 }
    return bits
}
fun main() {
""" + "\n".join(f"    print(wrong_{t}())" for t in TYPES) + "\n    print(floats())\n}\n"


class ListEquality(unittest.TestCase):
    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_every_length_and_place(self) -> None:
        want = "0\n" * len(TYPES) + "185\n"
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, program())
            self.assertEqual(selfhost_run(path, []), (want, "", 0))
            for checked in (False, True):
                binary = os.path.join(tmp, f"program{checked}")
                native_build(Program(path), binary, checked=checked)
                argv, exe = run_argv(binary)
                p = subprocess.run(argv, executable=exe, capture_output=True, text=True, timeout=120)
                self.assertEqual((p.stdout, p.stderr, p.returncode), (want, "", 0))

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_which_lists_compare_as_a_block(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            asm = subprocess.run([selfhost_tool("gen_main"), write_program(tmp, program()), STDLIB_ROOT], capture_output=True, text=True,
                                 check=True).stdout
        bodies = dict(re.findall(r"^myla___eq_\.(\S+):\n(.*?)\n\tret\n", asm, re.S | re.M))
        block = {name for name, body in bodies.items() if "__equal_bytes" in body}
        self.assertEqual(block, {"L3.u8", "L4.i16", "L4.i32", "L4.u64", "L5.bool", "L5.char"})
        for name in block:    # no loop beside it
            self.assertNotIn("\taddq $1,", bodies[name])
        self.assertLessEqual({"L4.f64", "L4.f32"}, set(bodies))


if __name__ == "__main__":
    unittest.main()
