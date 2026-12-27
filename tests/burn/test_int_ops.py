"""Burn tests of std.int's methods that the compiler has an instruction for
(MYLA-2240, D780): `rotate_left`, `leading_zeros` and the others of
selfhost/int_ops.my. Their cases in lib/std/int.my hold the bodies to exact
integers; here the instructions are held to the bodies, on every target, and
the code is read for them."""
from __future__ import annotations

import os
import re
import tempfile
import unittest

from ._native import CAN_BUILD_NATIVE, READS_X86, SKIP_REASON, X86_REASON, Program, native_build, selfhost_run, write_program
from .test_simd import assembly, build, run

WIDTHS = [(kind, bits) for kind in ("int", "uint") for bits in (8, 16, 32, 64)]


def methods(kind: str, bits: int) -> list[str]:
    """The calls on `x`, with `y` of its type and `n` an int."""
    calls = ["x.count_ones() as int64", "x.leading_zeros() as int64", "x.trailing_zeros() as int64", "x.rotate_left(n) as int64",
             "x.rotate_right(n) as int64", *(f"x.rotate_{way}({k}) as int64" for way in ("left", "right") for k in (0, 1, 7, bits - 1, bits, -3))]
    if bits > 8:
        calls.append("x.swap_bytes() as int64")
    if bits == 64:
        calls.append("x.mul_high(y) as int64")
    if (kind, bits) == ("uint", 64):
        for op in ("add_carry", "sub_borrow"):
            for c in ("n % 2 == 0", "true", "false"):
                calls.append(f"flagged(x.{op}(y, {c}))")
    return calls


def program() -> str:
    """Each method on every pair of awkward numbers: its results folded into a
    line, and an expression of several, for results that are used where they
    are made."""
    out = ["fun flagged(r: (uint64, bool)) -> int64 { return if r.1 { (r.0 as int64).wrapping_mul(-3) } else { r.0 as int64 } }"]
    main = ["fun main() {"]
    for kind, bits in WIDTHS:
        t = f"{kind}{bits}"
        top = (1 << bits - 1) if kind == "int" else 1 << bits
        values = sorted({0, 1, 2, 0x5A, 0x34, top - 1, top // 2, top // 2 - 1, top - 2, *((-1, -2, -top, -top + 1, -0x35) if kind == "int" else ()),
                         0x0123456789ABCDEF % top, 0xFEDCBA9876543210 % top, 1 << bits // 2, (1 << bits // 2) - 1})
        for k, call in enumerate(methods(kind, bits)):
            out += [f"fun {t}_{k}(x: {t}, y: {t}, n: int) -> int64 {{ return {call} }}"]
            main += [f"    h = 0", f"    for x in {t}s {{ for y in {t}s {{ for n in [0, 1, 5, 31, 32, 33, 63, 64, -1, -40] {{ h = h.wrapping_mul(31).wrapping_add({t}_{k}(x, y, n)) }} }} }}",
                     f'    print(f"{t} {call}: {{h}}")']
        # many at once: more values than registers, and results written over
        # what they came from
        out += [f"fun {t}_all(xs: [{t}]) -> int64 {{", "    var h: int64 = 0", "    for i in 0..xs.len() {", "        var x = xs[i]",
                "        let a = x.rotate_left(i)", "        x = x.rotate_left(3)", "        x = x.rotate_right(i)", *(["        x = x.swap_bytes()"] if bits > 8 else []),
                "        let (c, d, e) = (x.leading_zeros(), a.trailing_zeros(), x.count_ones())",
                f"        if x.trailing_zeros() + d > c {{ x = x.wrapping_add(1) }}",
                "        h = h.wrapping_mul(33).wrapping_add((x ^ a) as int64) ^ ((c * 65536 + d * 256 + e) as int64)", "    }", "    return h", "}"]
        main.insert(1, f"    let {t}s: [{t}] = [{', '.join(str(v) if v != -(1 << 63) else '-9223372036854775807 - 1' for v in values)}]")
        main += [f'    print(f"{t}: {{{t}_all({t}s)}}")']
    return "\n".join([*out, "fun main() {", "    var h: int64 = 0", *main[1:], "}", ""])


# the instructions of each method where it has one: (the call on an `x`, its
# type, x86-64's, aarch64's)
INSTRUCTIONS = [("x.rotate_left(7)", "uint32", r"roll \$7,", r"ror w\d+, w\d+, #25"), ("x.rotate_right(7)", "uint64", r"rolq \$57,", r"ror x\d+, x\d+, #7"),
                ("x.swap_bytes()", "int32", "bswapl", r"rev w"), ("x.swap_bytes()", "uint64", "bswapq", r"rev x"),
                ("x.leading_zeros() as int64", "int64", "bsrq", r"clz x"), ("x.trailing_zeros() as uint32", "uint32", "bsfl", r"rbit w"),
                ("x.mul_high(x)", "uint64", "mulq", "umulh"), ("x.mul_high(x)", "int64", "imulq", "smulh"),
                ("x.count_ones() as int64", "int64", "", r"cnt v0\.8b")]

# a call of one of the methods' own
BODY = r"\bmyla_u?int\d+\.\w+"


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class Same(unittest.TestCase):
    maxDiff = 4000

    def test_the_instructions_and_the_bodies(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, program())
            want = selfhost_run(path)
            self.assertEqual(want[1:], ("", 0))
            self.assertGreater(len(want[0].splitlines()), 150)
            native_build(Program(path), os.path.join(tmp, "prog"))
            self.assertEqual(run(os.path.join(tmp, "prog")), want)
            for name, flags in (("checked", ["--checked"]), ("bodies", ["--bodies"]), ("calls", ["--no-inline"])):
                self.assertEqual(run(build(path, os.path.join(tmp, name), *flags)), want, name)


class Code(unittest.TestCase):
    def read(self, target: list[str], instruction: int) -> None:
        lines = [f"fun f{k}(x: {t}) -> {'uint32' if 'uint32' in call else 'int64' if 'as int64' in call else t} {{ return {call} }}"
                 for k, (call, t, *_) in enumerate(INSTRUCTIONS)]
        # called with what the compiler doesn't know, and too often to be copied
        text = "\n".join([*lines, "fun main() {", "    for i in 0..3 {",
                          *(f"        print(f{k}(i as {t}))" for k, (_, t, *_) in enumerate(INSTRUCTIONS)), "    }", "}", ""])
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, text)
            asm = assembly(path, "--no-inline", target=target)
            bodies = assembly(path, "--no-inline", "--bodies", target=target)
        for k, case in enumerate(INSTRUCTIONS):
            with self.subTest(case[0], type=case[1]):
                body = re.search(rf"^myla_f{k}:\n(.*?)\n\tret\n", asm, re.S | re.M).group(1)
                if case[instruction]:
                    self.assertRegex(body, case[instruction])
                    self.assertNotRegex(body, BODY)
                else:
                    self.assertRegex(body, BODY)
                self.assertRegex(re.search(rf"^myla_f{k}:\n(.*?)\n\tret\n", bodies, re.S | re.M).group(1), BODY)

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_x86_64(self) -> None:
        self.read(["--target", "x86_64-linux"], 2)

    def test_aarch64(self) -> None:
        self.read(["--target", "aarch64-linux"], 3)

    def test_the_body_is_copied(self) -> None:
        # D817: `add_carry` and `sub_borrow` have no instruction, and no call
        # either; their `if` value leaves a trap that no path reaches (MYLA-2350)
        text = "\n".join(["fun sum(xs: [uint64], ys: [uint64]) -> uint64 {", "    var (h, up, down) = (0u64, false, false)", "    for i in 0..xs.len() {",
                          "        let (a, c) = xs[i].add_carry(ys[i], up)", "        let (b, d) = a.sub_borrow(xs[i], down)", "        up = c", "        down = d",
                          "        h = h ^ b", "    }", "    return h", "}", "fun main() { print(sum([1, 2], [3, 4])) }", ""])
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, text)
            for target in ("x86_64-linux", "aarch64-linux", "wasm32-wasi"):
                for flags in ([], ["--checked"]):
                    with self.subTest(target=target, flags=flags):
                        asm = assembly(path, *flags, target=["--target", target])
                        self.assertIn("sum", asm)
                        self.assertNotRegex(asm, r"uint64\W{1,3}(add_carry|sub_borrow)")
                        self.assertRegex(assembly(path, "--no-inline", *flags, target=["--target", target]), r"uint64\W{1,3}add_carry")


if __name__ == "__main__":
    unittest.main()
