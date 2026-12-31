"""Burn tests of std.int's methods that the compiler has an instruction for
(MYLA-2240, D780): `rotate_left`, `leading_zeros` and the others of
selfhost/int_ops.my. Their cases in lib/std/int.my hold the bodies to exact
integers; here the instructions are held to the bodies, on every target, and
the code is read for them. `select`, which floats and chars have too, is held
to the `if` value it stands for (MYLA-2400)."""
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


# The values `select` chooses between (MYLA-2400), beside the integers'.
OTHERS = {"float32": ["0.0", "-0.0", "1.5", "-1.5", "none32()", "1e30"], "float64": ["0.0", "-0.0", "1.5", "-1.5", "none64()", "1e300"], "char": ["'a'", "'z'", "'é'", "'0'"]}
# Each way a choice by `x op y` is written: with the comparison beside it or
# kept, of what it compares or of others, constants, memory, a value it
# overwrites; and what the same `if` value gives.
CHOICES = ["x.select(x {op} y, y)", "y.select(x {op} y, x)", "x.select(x {op} y, zs[i])", "zs[i].select(y {op} x, x)", "x.select(x {op} {k}, {k})", "{k}.select(y {op} x, x)",
           "x.select(!(x {op} y), y)", "x.select(ps[i], y)", "x.select(x {op} y, y).select(y {op} zs[i], zs[i])", "x.select(ks[i] < i, y)", "x.select(fs[i] < 1.5, y)",
           "x.select(ds[i] != 1.5, y)", "{k}.select(ds[i] <= 1.5, {k2})"]


def as_ifs(text: str) -> str:
    """The choices of `text` written as `if` values."""
    while ".select(" in text:
        at = text.index(".select(")
        depth, comma, end = 0, 0, at + 8
        while depth >= 0:
            depth += (text[end] in "([") - (text[end] in ")]")
            comma = end if text[end] == "," and depth == 0 else comma
            end += 1
        text = f"(if {text[at + 8:comma]} {{ {text[:at]} }} else {{{text[comma + 1:end - 1]} }}){text[end:]}"
    return text


def choices() -> str:
    """Every choice of every type, over all pairs of a few values: how many
    aren't the `if` value's, and a hash of the bits."""
    out = ["import std.float as float", "fun none64() -> float64 { return float.nan() }", "fun none32() -> float32 { return float.nan() as float32 }",
           *(f"fun bits_{kind}{bits}(x: {kind}{bits}) -> uint64 {{ return x as uint64 }}" for kind, bits in WIDTHS),
           "fun bits_float32(x: float32) -> uint64 { return x.to_bits() as uint64 }", "fun bits_float64(x: float64) -> uint64 { return x.to_bits() }",
           "fun bits_char(x: char) -> uint64 { return x as uint64 }"]
    main = []
    values = {f"{kind}{bits}": ["0", "1", "5", str((1 << bits - 1) - 1), *(["-1", "-5"] if kind == "int" else [str((1 << bits) - 1)])] for kind, bits in WIDTHS} | OTHERS
    for t, vs in values.items():
        k, k2 = {"char": ("'z'", "'a'"), "float32": ("1.5f32", "-0.0f32"), "float64": ("1.5", "0.0")}.get(t, (f"5{t[0]}{t.lstrip('uint')}", f"1{t[0]}{t.lstrip('uint')}"))
        for n, choice in enumerate(CHOICES):
            for o, op in enumerate(("<", "<=", ">", ">=", "==", "!=") if "{op}" in choice else ("<",)):
                vec = choice.format(op=op, k=k, k2=k2).replace("-0.0f32.", "(-0.0f32).")
                name = f"{t}_{n}_{o}"
                out.append(f"""fun {name}(xs: [{t}], zs: [{t}], ps: [bool], ks: [int], fs: [float32], ds: [float64]) {{
    var (bad, h) = (0, 7u64)
    var last: {t} = xs[0]
    for a in 0..xs.len() {{ for b in 0..xs.len() {{ for i in 0..zs.len() {{
        let (x, y) = (xs[a], xs[b])
        let got = {vec}
        let want: {t} = {as_ifs(vec)}
        if bits_{t}(got) != bits_{t}(want) {{ bad += 1 }}
        last = last.select(ps[i], got)
        h = h.wrapping_mul(31).wrapping_add(bits_{t}(got)).wrapping_mul(3).wrapping_add(bits_{t}(last))
    }} }} }}
    print(f"{t} {vec.replace('{', '(').replace('}', ')')}: {{bad}} {{h:x}}")
}}""")
                main.append(f"    {name}(some_{t}(), some_{t}(), ps, ks, fs, ds)")
        out.append(f"fun some_{t}() -> [{t}] {{ return [{', '.join(vs)}] }}")
    # more of them at once than there are registers, and across a call
    out.append("""fun many(xs: [int], ys: [float64]) -> float64 {
    var (a, b, c, d, e, f, g, k) = (0, 1, 2, 3, 4, 5, 6, 7)
    var (p, q, r, s, t, u, v, w) = (0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0)
    for i in 0..xs.len() {
        let (x, y) = (xs[i], ys[i])
        a = a.select(x < a, x)
        b = x.select(x > b, b)
        c = (x + a).select(y < p, c)
        d = d.select(a < b, c + 1)
        e = 9.select(d < c, e)
        f = f.select(x == 3, e + d)
        g = (g + f).select(f != g, k)
        k = k.select(g <= k, 0)
        p = p.select(y < p, y)
        q = y.select(y >= q, q)
        r = (y + p).select(x < 3, r)
        s = s.select(p == q, r + 1.0)
        t = 0.0.select(s > r, t)
        u = u.select(x < a, t + s)
        v = (v + u).select(u != v, w)
        w = w.select(w <= v, 0.5)
        if i % 7 == 6 { print(f"{a} {b} {c} {d} {e} {f} {g} {k} {p} {q} {r} {s} {t} {u} {v} {w}") }
    }
    return p + q + r + s + t + u + v + w + (a + b + c + d + e + f + g + k) as float64
}""")
    main.append("    print(many([for i in 0..50 { (i * 7919) % 23 - 9 }], [for i in 0..50 { ((i * 104729) % 31) as float64 / 4.0 - 3.0 }]))")
    head = "    let (ps, ks) = ([true, false, false, true, false, true], [0, 5, 1, 3, 4, 9])\n    let fs: [float32] = [0.0, none32(), 1.5, 2.5, -0.0, 1.0]\n    let ds = [0.0, 1.5, none64(), 1e300, 1.0, 2.0]"
    return "\n".join([*out, "fun main() {", head, *main, "}", ""])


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
                ("x.count_ones() as int64", "int64", "", r"cnt v0\.8b"),
                # the comparison sets the flags for the choice, which is made in
                # the register where the result is wanted
                ("x.select(x < 100, 100)", "int32", r"cmpq \$100, (%\w+)\n\t(.*\n\t)?(cmovgeq? |cmovlq? \1)", r"cmp x\d+, #100\n\t(mov .*\n\t)?csel x\d+, x\d+, x\d+, lt"),
                ("x.select(x != 7, 9) as int64", "uint8", r"cmpq \$7, (%\w+)\n\t(.*\n\t)?(cmoveq? |cmovneq? \1)", r"cmp x\d+, #7\n\t(mov .*\n\t)?csel x\d+, x\d+, x\d+, ne")]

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


    def test_a_choice(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, choices())
            want = selfhost_run(path)
            self.assertEqual(want[1:], ("", 0))
            self.assertEqual([line for line in want[0].splitlines() if ": " in line and ": 0 " not in line], [])
            self.assertGreater(len(want[0].splitlines()), 11 * 50)
            native_build(Program(path), os.path.join(tmp, "prog"))
            self.assertEqual(run(os.path.join(tmp, "prog")), want)
            for name, flags in (("checked", ["--checked"]), ("bodies", ["--bodies"]), ("calls", ["--no-inline"]), *([("debug", ["-g"]), ("ssa", ["--ssa"])] if READS_X86 else [])):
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

    def test_a_choice_has_no_branch(self) -> None:
        # of floats too, and by any condition that has none itself
        kinds = {"int64": "x.select(y < x, y)", "float64": "x.select(y < x, y)", "float32": "x.select(y != x, y)", "char": "x.select(y > x, y)",
                 "uint8": "x.select(p, y)", "int8": "x.select(!p, y)", "float": "x.select(p, 0.0)"}
        text = "\n".join([*(f"fun f{k}(x: {t}, y: {t}, p: bool) -> {t} {{ return {call} }}" for k, (t, call) in enumerate(kinds.items())), "fun main() {",
                          *(f"    print(f{k}({v}, {v}, true))" for k, v in enumerate(["1", "1.0", "1.0f32", "'a'", "1", "1", "1.0"])), "}", ""])
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, text)
            for target, choice in (("x86_64-linux", r"\tcmov|\tandnpd|\tmaxs[ds]"), ("aarch64-linux", r"\tf?csel "), ("wasm32-wasi", r"\ti64\.select")):
                asm = assembly(path, "--no-inline", target=["--target", target])
                for k, t in enumerate(kinds):
                    with self.subTest(target=target, type=t):
                        body = re.search(rf"^myla_f{k}:\n(.*?)\n\t(ret|end_function)\n", asm, re.S | re.M).group(1)
                        self.assertRegex(body, choice)
                        self.assertNotRegex(body, r"\t(j|b\.|cbn?z|tbn?z|br_if|if|call|bl )")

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
