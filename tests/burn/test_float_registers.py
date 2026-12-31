"""Burn test: float values in xmm registers (MYLA-249).

A float temporary whose interval holds no call lives in one of %xmm2..%xmm15,
and float arithmetic, comparisons and `sqrt` work on it there, instead of
moving every operand from a general-purpose register into %xmm0/%xmm1 and the
result back. The mandelbrot loop shows it in its code; programs of floats
(float32 rounding, NaN, signed zeros, casts, sqrt, values across calls and
loops) print the same natively as in the interpreter."""
import os
import re
import subprocess
import tempfile
import unittest

from tests.burn._native import CAN_BUILD_NATIVE, SKIP_REASON, READS_X86, X86_REASON
from tests.burn._tools import STDLIB_ROOT, selfhost_tool

_MANDEL = """fun inside(cr: float64, ci: float64) -> bool {
    var zr = 0.0
    var zi = 0.0
    var i = 0
    while i < 50 {
        let tr = zr * zr - zi * zi + cr
        zi = 2.0 * zr * zi + ci
        zr = tr
        if zr * zr + zi * zi > 4.0 {
            return false
        }
        i += 1
    }
    return true
}

fun main() {
    print(inside(0.1, 0.2))
}
"""

_DOT32 = """fun dot(a: [float32], b: [float32]) -> float32 {
    var s: float32 = 0.0
    for i in 0..a.len() {
        s += a[i] * b[i]
    }
    return s
}

fun main() {
    var a: [float32] = []
    var b: [float32] = []
    for i in 0..10 {
        a.push((i as float32) / 7.0f32)
        b.push((i as float32) * 0.7f32 + 0.1f32)
    }
    print(dot(a, b))
}
"""

_PROGRAM = """from std.math import sqrt, to_bits

fun dist(x: float64, y: float64) -> float64 {
    return sqrt(x * x + y * y)
}

fun mixed(a: float64, n: int) -> float64 {
    var s = a
    for i in 0..n {
        s = s * 1.5 - (i as float64) / 3.0
        if s > 1000.0 {
            s = s / 7.0
        }
    }
    return s
}

fun narrow(a: float32, b: float32) -> float32 {
    let c = a * b + a / b
    return c - b
}

fun main() {
    print(dist(3.0, 4.0))
    print(mixed(0.7, 40))
    print(narrow(1.1f32, 2.3f32))
    let z = 0.0
    let nz = -z
    print(to_bits(nz * 2.0))
    let nan = z / z
    print(nan < 1.0)
    print(nan != nan)
    print(nan == nan)
    print(1.0 / nz < 0.0)
    // float comparisons that branch, NaN on either side
    var hits = 0
    for v in [0.5, 1.0, 1.5, nan, -0.0, 0.0] {
        if v > 1.0 { hits += 1 }
        if v >= 1.0 { hits += 10 }
        if v < 1.0 { hits += 100 }
        if v <= 1.0 { hits += 1000 }
        if 1.0 < v { hits += 10000 }
        if v <= nan { hits += 100000 }
    }
    print(hits)
    var total = 0.0
    for k in 1..2000 {
        total += dist(k as float64, 1.0 / (k as float64))
    }
    print(total)
    let big = 1.0e300 * 1.0e10
    print(big > 1.0e308)
    print((mixed(2.5, 7) * 100.0) as int64)
}
"""

# negations and conversions to integers (MYLA-2080): `every` gives a value `as`
# each integer type, from a float64 and a float32
_INTS = ["int8", "uint8", "int16", "uint16", "int32", "uint32", "int64", "uint64"]
_CONVERSIONS = """import std.math as math
from std.math import to_bits

fun negated(xs: [float64]) -> float64 {
    var s = 0.0
    for x in xs { s = s * 0.5 + -x }
    return s
}
fun negated32(xs: [float32]) -> float32 {
    var s = 0.0f32
    for x in xs { s = s * 0.5f32 + -x }
    return s
}
fun whole(xs: [float64]) -> int64 {
    var s: int64 = 0
    for x in xs { s += x as int64 }
    return s
}
fun whole32(xs: [float64]) -> int64 {
    var s: int64 = 0
    for x in xs { s += x as int32 as int64 }
    return s
}
fun every(x: float64) -> str {
    let y = x as float32
    return f"{EVERY64} | {EVERY32}"
}
// a value that a call leaves in a callee-saved register or a cell
fun kept(x: float64, y: float32) -> str {
    let before = every(x)
    return f"{-x} {-y} {to_bits(-x)} {x as int32} {y as uint8} {before.len()}"
}

fun main() {
    print(negated([1.5, -2.25, 0.0, 1.0e300]))
    print(negated32([1.5f32, -2.25f32, 3.0f32]))
    print(whole([1.9, -2.9, 1.0e19, -1.0e19, 0.0 / 0.0]))
    print(whole32([1.9, -2.9, 1.0e19, -3.0e9, 0.0 / 0.0]))
    print(to_bits(-0.0) != to_bits(0.0))
    for bits in [7, 8, 15, 16, 31, 32, 53, 63, 64] {
        let p = math.pow(2.0, bits as float64)
        for v in [p, p - 1.0, p - 0.5, p + 0.5, p + 1.0, p * 1.5, p * (1.0 - 1.0 / 4503599627370496.0)] {
            print(every(v))
            print(every(-v))
            print(kept(v, v as float32))
        }
    }
    for v in [0.0, -0.0, 0.5, -0.5, 0.999, -0.999, 1.0, -1.0, 5.0e-324, 1.0e308, -1.0e308, 1.0 / 0.0, -1.0 / 0.0, 0.0 / 0.0] {
        print(every(v))
        print(kept(v, v as float32))
    }
}
"""
_CONVERSIONS = _CONVERSIONS.replace("EVERY64", "} {".join(f"x as {t}" for t in _INTS)).replace("EVERY32", "} {".join(f"y as {t}" for t in _INTS))


def _function(asm: str, name: str) -> str:
    m = re.search(rf"^myla_{name}:\n(.*?)(?=^myla_\w+:|\Z)", asm, re.S | re.M)
    if not m:
        raise AssertionError(f"no function {name}")
    return m.group(1)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(READS_X86, X86_REASON)
class FloatRegisters(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def write(self, name: str, text: str) -> str:
        path = os.path.join(self.tmp.name, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        return path

    def test_the_loop_computes_in_xmm_registers(self):
        path = self.write("mandel.my", _MANDEL)
        asm = subprocess.run([selfhost_tool("gen_main"), path, STDLIB_ROOT], capture_output=True, text=True,
                             check=True).stdout
        body = _function(asm, "inside")
        # operands moved between general-purpose and xmm registers: only for
        # constants (and none per variable use); the parameters come in
        # general-purpose registers (D119, until floats get %xmm0-%xmm7)
        crossings = re.findall(r"movq %r(?!di|si|dx|cx|8|9)\w+, %xmm[0-9]+", body)
        self.assertLessEqual(len(crossings), 6, "\n".join(crossings))
        homes = re.findall(r"(?:addsd|subsd|mulsd|divsd|ucomisd) %xmm([2-9]|1[0-5]),", body)
        self.assertGreaterEqual(len(homes), 4, body)

    def test_constants_come_from_memory(self):
        # MYLA-249: a float constant goes into an %xmm register from the
        # constant pool (`movsd .Lfc…(%rip)`), +0.0 by `xorpd`, not through a
        # general-purpose register (`movabsq`, then `movq` across); the
        # program prints what the interpreter does
        path = self.write("mandel.my", _MANDEL)
        asm = subprocess.run([selfhost_tool("gen_main"), path, STDLIB_ROOT], capture_output=True, text=True,
                             check=True).stdout
        body = _function(asm, "inside")
        self.assertNotIn("movabsq", body, body)
        self.assertRegex(body, r"movsd \.Lfc[0-9a-f]+\(%rip\), %xmm\d+")
        self.assertRegex(body, r"xorpd (%xmm\d+), \1")
        self.assertRegex(asm, r"\.Lfc4000000000000000:\n\t\.quad 4611686018427387904\n")   # 2.0, named by its bits (MYLA-552)
        myla = selfhost_tool("main")
        exe = os.path.join(self.tmp.name, "mandel")
        subprocess.run([myla, "build", path, "-o", exe, "--stdlib", STDLIB_ROOT], check=True)
        native = subprocess.run([exe], capture_output=True, text=True)
        ran = subprocess.run([myla, "interp", path, "--stdlib", STDLIB_ROOT], capture_output=True, text=True)
        self.assertEqual((native.stdout, native.returncode), (ran.stdout, 0))

    def test_float32_elements_are_computed_as_singles(self):
        # MYLA-1020: a `float32` element is loaded by `movss` or read by the
        # instruction itself, and computed with `mulss` and `addss`: nothing
        # is converted to double and back, which made each iteration wait 13
        # cycles for the previous one's sum
        path = self.write("dot.my", _DOT32)
        asm = subprocess.run([selfhost_tool("gen_main"), path, STDLIB_ROOT], capture_output=True, text=True,
                             check=True).stdout
        body = _function(asm, "dot").split("\tret\n")[0]
        self.assertNotIn("cvt", body)
        self.assertRegex(body, r"movss 16\([^)]*,4\), (%xmm\d+)\n[^:]*mulss 16\([^)]*,4\), \1\n\taddss \1, %xmm\d+\n")
        myla = selfhost_tool("main")
        exe = os.path.join(self.tmp.name, "dot")
        subprocess.run([myla, "build", path, "-o", exe, "--stdlib", STDLIB_ROOT], check=True)
        native = subprocess.run([exe], capture_output=True, text=True)
        ran = subprocess.run([myla, "interp", path, "--stdlib", STDLIB_ROOT], capture_output=True, text=True)
        self.assertEqual((native.stdout, native.returncode), (ran.stdout, 0))
        self.assertEqual(ran.stdout, "29.142857\n")

    def test_negations_and_conversions_to_integers_stay_in_xmm_registers(self):
        # MYLA-2080: each turn moved the float to %rax and back
        path = self.write("conversions.my", _CONVERSIONS)
        asm = subprocess.run([selfhost_tool("gen_main"), path, STDLIB_ROOT], capture_output=True, text=True,
                             check=True).stdout
        for name in ("negated", "negated32", "whole", "whole32"):
            with self.subTest(function=name):
                body = _function(asm, name).split("\tret\n")[0]
                self.assertNotRegex(body, r"movq %xmm\d+, %rax\n(?!\.L\w+_ret:)")
                self.assertNotRegex(body, r"movq %r\w+, %xmm")
        # a value in range is converted, compared with itself, and done
        self.assertRegex(_function(asm, "whole32").split("\tret\n")[0], r"cvttsd2si %xmm0, %rax\n\tmovq %rax, %rcx\n\tmovslq %eax, %rax\n\tcmpq %rcx, %rax\n\tje ")
        myla = selfhost_tool("main")
        ran = subprocess.run([myla, "interp", path, "--stdlib", STDLIB_ROOT], capture_output=True, text=True)
        self.assertEqual((ran.stderr, ran.returncode), ("", 0))
        exe = os.path.join(self.tmp.name, "conversions")
        for mode in ([], ["--checked"], ["-g"]):
            subprocess.run([myla, "build", path, "-o", exe, "--stdlib", STDLIB_ROOT, *mode], check=True)
            self.assertEqual(subprocess.run([exe], capture_output=True, text=True).stdout, ran.stdout, mode)
        lines = ran.stdout.splitlines()
        self.assertEqual(lines[:6], ["-1e300", "-2.25", "-2", "-2", "true", " | ".join(["127" + " 128" * 7] * 2)])
        self.assertEqual(lines[-2], " | ".join(["0 0 0 0 0 0 0 0"] * 2))           # NaN

    def test_floats_print_the_same_natively_and_interpreted(self):
        path = self.write("floats.my", _PROGRAM)
        myla = selfhost_tool("main")
        ran = subprocess.run([myla, "interp", path, "--stdlib", STDLIB_ROOT], capture_output=True, text=True)
        self.assertEqual(ran.returncode, 0, ran.stderr)
        exe = os.path.join(self.tmp.name, "floats")
        built = subprocess.run([myla, "build", path, "-o", exe, "--stdlib", STDLIB_ROOT], capture_output=True,
                               text=True)
        self.assertEqual(built.returncode, 0, built.stderr)
        native = subprocess.run([exe], capture_output=True, text=True)
        self.assertEqual((native.stdout, native.returncode), (ran.stdout, 0))
        self.assertIn("5\n", ran.stdout)


if __name__ == "__main__":
    unittest.main()
