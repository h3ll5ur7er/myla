"""Burn tests of std.simd (MYLA-2241, MYLA-2242): the vector types, whose
methods' bodies in Myla say what they mean (D775, D780).

- `Module`: the module is what its generator writes.
- `Operations`: every operation against its scalar model on awkward numbers,
  and the errors of what isn't there, interpreted and built (and built with
  the bodies called, `--bodies`): the same bits, messages and positions.
- `Generated`: programs of all of them from seeds (`SimdPrograms`), the same.
- `Places`: tests/burn/data/simd_places.my, vectors wherever a value can be.
- `Calls`: tests/burn/data/simd_calls.my, vectors that live across a call, and
  simd_rows.my, rows read beside each other and shifts put together (MYLA-2290).
- `Helpers`: tests/burn/data/simd_helpers.my, small functions of vectors, and
  that a kernel written with some has the loop of one without (MYLA-2281).
- `Kernels`: benchmarks/kernels/probes/simd_kernels.my against plain loops.
- `Instructions`: what those kernels' loops are on x86-64, and that no method
  is left to its body there but those listed.
- `InstructionsA64`: the same of aarch64's, read on every machine.
- `WasmInstructions`: the same on wasm32 (MYLA-2244), and an engine that has no
  simd128.
"""
from __future__ import annotations

import concurrent.futures
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from ._native import (CAN_BUILD_NATIVE, READS_X86, SKIP_REASON, TEST_TARGET, X86_REASON, Program, assemble, native_build, run_argv, selfhost_run,
                      target_flags, shown, write_program)
from ._simd_programs import ERROR_CASES, ERRORS, NANS, SimdPrograms, operations
from ._tools import STDLIB_ROOT, selfhost_tool
from .test_wasm import HAVE_WASM, RUNNER, WASM_SKIP, build_wasm

ROOT = os.path.dirname(STDLIB_ROOT)
KERNELS = os.path.join(ROOT, "benchmarks", "kernels", "probes", "simd_kernels.my")
CASES = os.path.join(ROOT, "tests", "burn", "data", "simd_kernels_cases.my")
SEEDS = 24
# whether the engine takes a function that makes a vector
SIMD_PROBE = "console.log(WebAssembly.validate(new Uint8Array([0, 97, 115, 109, 1, 0, 0, 0, 1, 4, 1, 96, 0, 0, 3, 2, 1, 0, 10, 9, 1, 7, 0, 65, 0, 253, 15, 26, 11])))"

NATIVE = """import std.image as image
import std.simd as simd
from std.simd import native
fun main() {
    print(f"{native()} {simd.native()}")
    var img: image.Image8 = image.new(23, 4, image.Layout.Rgba, 0u8)
    for i in 0..img.data.len() { img.data[i] = (i * 37 % 251) as uint8 }
    for w in 0..23 {
        var h = 0
        for b in image.to_bgra(img, image.rect(1, 1, w, 3), true) { h = h.wrapping_mul(31).wrapping_add(b as int) }
        print(h)
    }
}
"""


def run(binary: str, *args: str) -> tuple[str, str, int]:
    argv, exe = run_argv(binary, args=args)
    proc = subprocess.run(argv, executable=exe, capture_output=True, text=True, timeout=600)
    return proc.stdout, proc.stderr, proc.returncode


def assembly(path: str, *flags: str, target: list[str] = target_flags()) -> str:
    """The code of the program `path` for the target the suite builds for."""
    proc = subprocess.run([selfhost_tool("gen_main"), path, STDLIB_ROOT, *target, *flags], capture_output=True, text=True)
    if proc.returncode:
        raise AssertionError(proc.stdout[-2000:] + proc.stderr[-2000:])
    return proc.stdout


def build(path: str, out: str, *flags: str) -> str:
    """The program `path` built by the code generator with `flags`."""
    with open(out + ".s", "w", encoding="utf-8") as fh:
        fh.write(assembly(path, *flags))
    assemble(out + ".s", out)
    return out


class Module(unittest.TestCase):
    def test_it_is_what_the_generator_writes(self) -> None:
        proc = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "gen_std_simd.py"), "--check"], capture_output=True, text=True)
        self.assertEqual((proc.returncode, proc.stderr), (0, ""))


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class Operations(unittest.TestCase):
    maxDiff = 4000

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name

    def test_every_operation(self) -> None:
        path = write_program(self.tmp, operations())
        with concurrent.futures.ThreadPoolExecutor() as pool:
            interpreted = pool.submit(selfhost_run, path)
            built = os.path.join(self.tmp, "prog")
            native_build(Program(path), built)
            out, err, code = run(built)
            self.assertEqual((err, code), ("", 0))
            self.assertEqual([line for line in out.splitlines() if ": 0 wrong, " not in line], [])
            self.assertGreater(len(out.splitlines()), 500)
            self.assertEqual(interpreted.result(), (out, "", 0))
            bodies = build(path, os.path.join(self.tmp, "bodies"), "--bodies")
            self.assertEqual(run(bodies), (out, "", 0))

    def test_every_nan(self) -> None:
        path = write_program(self.tmp, NANS)
        want = selfhost_run(path)
        self.assertEqual((len(want[0].splitlines()), want[2]), (11 * 11 * 8 + 8 * 8 * 7, 0), want[1])
        nans = {w for w in re.findall(r"\b[0-9a-f]{8}\b", want[0]) if int(w, 16) & 0x7FFFFFFF > 0x7F800000}
        self.assertEqual(nans, {"7fc00000"})
        for name, flags in (("built", []), ("bodies", ["--bodies"])):
            self.assertEqual(run(build(path, os.path.join(self.tmp, name), *flags)), want, name)

    def test_native(self) -> None:
        # whether the instructions are there; the picture goes through
        # std.platform.vectors' load and store, which only std can call
        path = write_program(self.tmp, NATIVE)
        out, err, code = selfhost_run(path)
        self.assertEqual((err, code), ("", 0))
        self.assertTrue(out.startswith("false false\n"), out)
        native_build(Program(path), os.path.join(self.tmp, "prog"))
        self.assertEqual(run(os.path.join(self.tmp, "prog")), (out.replace("false", "true"), "", 0))
        self.assertEqual(run(build(path, os.path.join(self.tmp, "bodies"), "--bodies")), (out, "", 0))

    def test_what_is_not_there(self) -> None:
        path = write_program(self.tmp, ERRORS)
        built = os.path.join(self.tmp, "prog")
        native_build(Program(path), built)

        def case(c: tuple[str, int, int]) -> tuple[tuple, tuple]:
            args = [c[0], str(c[1]), str(c[2])]
            return selfhost_run(path, args), run(built, *args)

        failed = 0
        with concurrent.futures.ThreadPoolExecutor() as pool:
            for c, (interpreted, native) in zip(ERROR_CASES, pool.map(case, ERROR_CASES)):
                with self.subTest(c):
                    self.assertEqual(native[0], interpreted[0])
                    self.assertEqual(native[1].splitlines()[:2], interpreted[1].splitlines()[:2])
                    self.assertEqual(native[2], interpreted[2])
                failed += interpreted[2] != 0
        self.assertGreater(failed, 40)
        self.assertGreater(len(ERROR_CASES) - failed, 20)

    def test_a_position_is_the_programs(self) -> None:
        # a load's error and a store's are their call's, also through a function that passes
        # its own caller's on
        path = write_program(self.tmp, ERRORS)
        for args, error, call in ((["store", "13", "16"], "list index 16 out of bounds (len 16)", "xs.store(i, float32x4.splat(9.0))"),
                                  (["passed_on", "1", "4"], "list index 4 out of bounds (len 4)", "passed_on(floats(n), at)"),
                                  (["load", "13", "16"], "list index 16 out of bounds (len 16)", "float32x4.load(floats(n), at)"),
                                  (["load_passed_on", "1", "4"], "list index 4 out of bounds (len 4)", "load_passed_on(floats(n), at)"),
                                  (["generic", "13", "16"], "list index 16 out of bounds (len 16)", "V.load(xs, i)")):
            with self.subTest(args[0]):
                # a call's position is its opening bracket's
                before = ERRORS[:ERRORS.index(call) + call.index("(")]
                _, err, code = selfhost_run(path, args)
                self.assertEqual(code, 1)
                self.assertEqual(err.splitlines()[:2], [f"runtime error: {error}",
                                                        f"  --> {shown(path)}:{before.count(chr(10)) + 1}:{len(before) - before.rfind(chr(10))}"])


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class Generated(unittest.TestCase):
    maxDiff = 4000

    def test_programs_from_seeds(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, concurrent.futures.ThreadPoolExecutor() as pool:
            def one(seed: int) -> dict[str, tuple[str, str, int]]:
                path = write_program(tmp, SimdPrograms(seed).program(), f"p{seed}.my")
                got = {"interpreted": selfhost_run(path)}
                for name, flags in (("built", []), ("checked", ["--checked"]), ("the bodies", ["--bodies"])):
                    got[name] = run(build(path, os.path.join(tmp, f"p{seed}{name[:3]}"), *flags))
                return got

            for seed, got in enumerate(pool.map(one, range(SEEDS))):
                with self.subTest(seed=seed):
                    self.assertEqual((got["interpreted"][1], got["interpreted"][2]), ("", 0))
                    for name in got:
                        self.assertEqual(got[name], got["interpreted"], name)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class Places(unittest.TestCase):
    def test_wherever_a_value_can_be(self) -> None:
        path = os.path.join(ROOT, "tests", "burn", "data", "simd_places.my")
        want = selfhost_run(path)
        self.assertEqual((want[0].splitlines()[:3], want[2]), (["4321", "14196", "33882"], 0), want[1])
        with tempfile.TemporaryDirectory() as tmp:
            for flags in ([], ["--checked"], ["--bodies"], ["--no-inline"], *([["-g"], ["--ssa"]] if READS_X86 else [])):
                with self.subTest(flags=flags):
                    self.assertEqual(run(build(path, os.path.join(tmp, "prog"), *flags)), want)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class Calls(unittest.TestCase):
    def test_rows_and_shifts(self) -> None:
        path = os.path.join(ROOT, "tests", "burn", "data", "simd_rows.my")
        want = selfhost_run(path)
        self.assertEqual((want[0].splitlines()[-1], want[2]), ("same", 0), want[1])
        with tempfile.TemporaryDirectory() as tmp:
            for flags in ([], ["--checked"], ["--bodies"], ["--no-inline"]):
                with self.subTest(flags=flags):
                    self.assertEqual(run(build(path, os.path.join(tmp, "prog"), *flags)), want)

    def test_vectors_that_live_across_one(self) -> None:
        path = os.path.join(ROOT, "tests", "burn", "data", "simd_calls.my")
        want = selfhost_run(path)
        self.assertEqual((want[0].splitlines()[0], want[2]), ("15129 3090 3042 12954", 0), want[1])
        with tempfile.TemporaryDirectory() as tmp:
            for flags in ([], ["--checked"], ["--bodies"], ["--no-inline"]):
                with self.subTest(flags=flags):
                    self.assertEqual(run(build(path, os.path.join(tmp, "prog"), *flags)), want)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class Helpers(unittest.TestCase):
    maxDiff = 4000
    PATH = os.path.join(ROOT, "tests", "burn", "data", "simd_helpers.my")

    def test_every_shape(self) -> None:
        want = selfhost_run(self.PATH)
        self.assertEqual((want[0].splitlines()[:3], want[2]), (["true"] * 3, 0), want[1])
        with tempfile.TemporaryDirectory() as tmp:
            for flags in ([], ["--checked"], ["--bodies"], ["--no-inline"], *([["-g"], ["--ssa"]] if READS_X86 else [])):
                with self.subTest(flags=flags):
                    self.assertEqual(run(build(self.PATH, os.path.join(tmp, "prog"), *flags)), want)

    def test_a_helper_of_another_module(self) -> None:
        # copied too, one that divides as well, whose error names its own file (MYLA-2392)
        with tempfile.TemporaryDirectory() as tmp:
            write_program(tmp, "from std.simd import Vector, int32x4\n"
                          "pub fun plus(a: int32x4, k: int) -> int32x4 { return a + int32x4.splat(k) }\n"
                          "pub fun over(a: int32x4, k: int) -> int32x4 { return a + int32x4.splat(12 / k) }\n", "helpers.my")
            path = write_program(tmp, "from std.simd import Vector, int32x4\nfrom std.process import args\nfrom .helpers import plus, over\n"
                                 "fun main() {\n    let a = plus(int32x4.splat(3), 4)\n    print(a.sum())\n    print(over(a, args().len() - 1).sum())\n}\n")
            called = set(re.findall(r"\t(?:call|bl) myla_(helpers\S+)", assembly(path)))
            self.assertEqual(called, set())
            binary = build(path, os.path.join(tmp, "prog"))
            self.assertEqual(run(binary, "x", "y"), selfhost_run(path, ["x", "y"]))
            self.assertRegex(run(binary)[1], r"(?s)division by zero.*helpers\.my:3:")

    def same_loops(self, asm: str, of, call: str) -> None:
        # the instructions of the unchecked loop, in whichever order (a
        # helper's arguments are computed before it); an engine puts wasm's
        # locals into registers, so moving one is none
        for name, vectors in (("lerp", r"addps|fadd|f32x4\.add"), ("fade", r"pmullw|mul v|i16x8\.mul"), ("squares", r"mulps|fmul|f32x4\.mul")):
            with self.subTest(name):
                plain, split = (min((lp for lp in of(asm, f"{kind}_{name}") if re.search(vectors, "\n".join(lp))), key=len) for kind in ("plain", "split"))
                ops = [sorted(op for op in (line.split()[0] for line in lp) if not op.startswith("local.")) for lp in (plain, split)]
                self.assertEqual(ops[1], ops[0], "\n".join(split))
        called = set(re.findall(rf"\t{call} myla_(\S+)", asm))
        self.assertIn("long", called)
        self.assertEqual({c for c in called if re.match(r"(lerp|over_255|faded|chosen|number|repeated|below|both|doubled)$|std\$simd\$float32x4", c)}, set())

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_the_loops_of_one_piece(self) -> None:
        self.same_loops(assembly(self.PATH), loops, "call")

    def test_the_loops_of_one_piece_on_aarch64(self) -> None:
        self.same_loops(assembly(self.PATH, target=["--target", "aarch64-linux"]), loops, "bl")

    def test_the_loops_of_one_piece_on_wasm32(self) -> None:
        self.same_loops(assembly(self.PATH, target=["--target", "wasm32-wasi"]), wasm_loops, "call")


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class Kernels(unittest.TestCase):
    def test_the_plain_loops_bits(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for path in (KERNELS, CASES):
                shutil.copy(path, tmp)
            path = os.path.join(tmp, os.path.basename(CASES))
            want = ("128 cases, 0 wrong\n", "", 0)
            self.assertEqual(selfhost_run(path), want)
            for name, flags in (("built", []), ("checked", ["--checked"])):
                self.assertEqual(run(build(path, os.path.join(tmp, name), *flags)), want, name)


def loops(asm: str, function: str) -> list[list[str]]:
    """The instructions of each innermost loop of a function, in its order."""
    body = re.search(rf"^myla_{re.escape(function)}:\n(.*?)\n\tret\n", asm, re.S | re.M).group(1)
    lines = body.splitlines()
    label = {line[:-1]: k for k, line in enumerate(lines) if line.endswith(":")}
    backs = [(label[m.group(1)], k) for k, line in enumerate(lines)
             if (m := re.match(r"\t(?:j\w+|b\.\w+|cbn?z \w+,) (\.L\S+)$", line)) and label.get(m.group(1), k) < k]
    return [[line.strip() for line in lines[a:b + 1] if line.startswith("\t")] for a, b in backs
            if sum(a <= c and d <= b for c, d in backs) == 1]


@unittest.skipUnless(READS_X86, X86_REASON)
class Instructions(unittest.TestCase):
    maxDiff = 4000

    def test_the_kernels(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for path in (KERNELS, CASES):
                shutil.copy(path, tmp)
            asm = assembly(os.path.join(tmp, os.path.basename(CASES)))
        self.assertNotIn("call myla_std$simd$", asm)
        # what the unchecked loop has of vectors, and how many instructions
        # it takes in all
        for name, want, most in (
                ("Tensor.add_row", {"mulps": 1, "addps": 1, "movups": 3}, 10),
                ("Tensor.add_rows4", {"mulps": 4, "addps": 4, "movups": 6}, 19),
                ("Tensor.fade_and_add", {"mulps": 2, "addps": 1, "movups": 3}, 11),
                ("Tensor.step_down", {"mulps": 2, "sqrtps": 1, "addps": 1, "divps": 1, "subps": 1, "movups": 4}, 16),
                ("Tensor.add_dots", {"mulps": 4, "addps": 4, "movups": 5, "unpcklps": 2, "unpckhps": 2, "unpcklpd": 2, "unpckhpd": 2, "pshufd": 4}, 39),
                ("Pixels.blend", {"pmullw": 2, "packuswb": 1, "pcmpeqd": 1, "movups": 2}, 34),
                ("Pixels.set_swapped", {"pslld": 1, "psrld": 1, "movups": 2}, 19)):
            with self.subTest(name):
                fast = next(lp for lp in loops(asm, "simd_kernels$" + name) if any(line.startswith("movups") for line in lp))
                text = "\n".join(fast)
                ops = [line.split()[0] for line in fast]
                self.assertEqual({op: ops.count(op) for op in want}, want, text)
                # the step's compare alone: no element's check, no call
                self.assertEqual([ops.count("cmpq"), ops.count("call"), sum(op[0] == "j" for op in ops)], [1, 0, 1], text)
                self.assertNotRegex(text, r"\b\w+(ss|sd) ", text)
                self.assertLessEqual(len(fast), most, text)

    def test_no_method_is_left_to_its_body(self) -> None:
        # (a lane whose number is no constant, D780: the body is right, only
        # slower; not copied here, so that a call shows it)
        with tempfile.TemporaryDirectory() as tmp:
            asm = assembly(write_program(tmp, operations()), "--no-inline")
        called = {re.sub(r"^\w+\.", "", c) for c in re.findall(r"call myla_std\$simd\$(\S+)", asm)}
        self.assertEqual(called, {"lane", "splat_lane"})
        self.assertNotIn("call myla___list.store", asm)

    def test_what_a_copy_of_a_list_keeps(self) -> None:
        # the loop's constants, in registers from before the list's own
        # copy is made: that is a call, which may use them (on Windows)
        with tempfile.TemporaryDirectory() as tmp:
            for path in (KERNELS, CASES):
                shutil.copy(path, tmp)
            asm = assembly(os.path.join(tmp, os.path.basename(CASES)))
        body = re.search(r"^myla_simd_kernels\$Tensor\.add_row:\n(.*?)\n\tret\n", asm, re.S | re.M).group(1)
        copy = re.search(r"\tpushq %rcx\n(.*?)\tcall __clone_list_\.f32\n(.*?)\tpopq %rcx\n", body, re.S)
        saved = re.findall(r"movups (%xmm\d+), (\d+)\(%rsp\)", copy.group(1))
        self.assertGreater(len(saved), 0)
        self.assertEqual([(reg, at) for at, reg in re.findall(r"movups (\d+)\(%rsp\), (%xmm\d+)", copy.group(2))], saved)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class InstructionsA64(unittest.TestCase):
    maxDiff = 4000
    A64 = ("--target", "aarch64-linux")

    def kernels(self) -> str:
        with tempfile.TemporaryDirectory() as tmp:
            for path in (KERNELS, CASES):
                shutil.copy(path, tmp)
            return assembly(os.path.join(tmp, os.path.basename(CASES)), *self.A64)

    def test_the_kernels(self) -> None:
        asm = self.kernels()
        self.assertNotIn("bl myla_std$simd$", asm)
        # what the unchecked loop has of vectors, and how many instructions
        # it takes in all
        for name, want, most in (
                ("Tensor.add_row", {"fmul": 1, "fadd": 1, "ldr": 2, "str": 1}, 8),
                ("Tensor.add_rows4", {"fmul": 4, "fadd": 4, "ldr": 5, "str": 1}, 17),
                ("Tensor.fade_and_add", {"fmul": 2, "fadd": 1, "ldr": 2, "str": 1}, 9),
                ("Tensor.step_down", {"fmul": 2, "fsqrt": 1, "fadd": 1, "fdiv": 1, "fsub": 1, "ldr": 3, "str": 1}, 13),
                ("Tensor.add_dots", {"fmul": 4, "fadd": 4, "ldr": 5, "zip1": 4, "zip2": 4, "dup": 0}, 24),
                ("Pixels.blend", {"mul": 2, "uxtl": 1, "uxtl2": 1, "usra": 2, "ushr": 2, "uzp1": 1, "cmeq": 1, "ldr": 1, "str": 1}, 19),
                ("Pixels.set_swapped", {"rev32": 1, "shl": 0, "ushr": 0, "ldr": 1, "str": 1}, 11)):
            with self.subTest(name):
                fast = next(lp for lp in loops(asm, "simd_kernels$" + name) if any(re.match(r"ldr q", line) for line in lp))
                text = "\n".join(fast)
                ops = [line.split()[0] for line in fast]
                self.assertEqual({op: ops.count(op) for op in want}, want, text)
                # the step's compare alone: no element's check, no call, no
                # address computed, no number by itself, nothing in the frame
                self.assertEqual([ops.count("cmp"), ops.count("bl"), sum(op[:2] == "b." for op in ops)], [1, 0, 1], text)
                self.assertEqual([line for line in fast if line.startswith("add x")], [line for line in fast if re.match(r"add (x\d+), \1, #1$", line)], text)
                self.assertNotRegex(text, r"\b[sd]\d|\[sp", text)
                self.assertLessEqual(len(fast), most, text)

    def test_no_method_is_left_to_its_body(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            asm = assembly(write_program(tmp, operations()), "--no-inline", *self.A64)
        called = {re.sub(r"^\w+\.", "", c) for c in re.findall(r"bl myla_std\$simd\$(\S+)", asm)}
        self.assertEqual(called, {"lane", "splat_lane"})
        self.assertNotIn("bl myla___list.store", asm)

    def test_what_a_copy_of_a_list_keeps(self) -> None:
        body = re.search(r"^myla_simd_kernels\$Tensor\.add_row:\n(.*?)\n\tret\n", self.kernels(), re.S | re.M).group(1)
        copy = re.search(r"\tb\.ls \S+\n(.*?)\tbl __clone_list_\.f32\n(.*?)\tstr x0", body, re.S)
        saved = re.findall(r"st[rp] (q\d+.*, \[sp, #\d+\])", copy.group(1))
        self.assertGreater(len(saved), 0)
        self.assertEqual(re.findall(r"ld[rp] (q\d+.*, \[sp, #\d+\])", copy.group(2)), saved)
        down, up = re.search(r"sub sp, sp, #(\d+)", copy.group(1)), re.search(r"add sp, sp, #(\d+)", copy.group(2))
        self.assertEqual(down.group(1), up.group(1))

    def test_rows_beside_each_other(self) -> None:
        # a row read at `i + 4` starts there before the loop: no turn adds it
        asm = assembly(os.path.join(ROOT, "tests", "burn", "data", "simd_rows.my"), *self.A64)
        for name, accesses, most in (("two", 6, 14), ("dot", 8, 20), ("three", 4, 9), ("later", 2, 6), ("turned", 2, 8)):
            with self.subTest(name):
                fast = min((lp for lp in loops(asm, name) if any(re.match(r"ldr q", line) for line in lp)), key=len)
                text = "\n".join(fast)
                self.assertEqual(len([line for line in fast if re.match(r"(ldr|str) q\d+, \[x\d+, x\d+(, lsl #4)?\]$", line)]), accesses, text)
                self.assertLessEqual(len(fast), most, text)

    def test_no_vector_in_what_a_call_keeps_half_of(self) -> None:
        # d8 to d15: only their low halves survive a call, so a vector there
        # would have to live across none
        asm = assembly(os.path.join(ROOT, "tests", "burn", "data", "simd_calls.my"), *self.A64)
        body = re.search(r"^myla_turns:\n(.*?)\n\tret\n", asm, re.S | re.M).group(1)
        self.assertRegex(body, r"\bd(8|9|1[0-5])\b")
        self.assertNotRegex(body, r"\b[qv](8|9|1[0-5])\b")


WASM = ["--target", "wasm32-wasi"]
# V8 has simd128 only where the processor has these; off, it stands in for an
# engine without
NO_SIMD = ["node", "--no-enable-sse4-1", "--no-enable-ssse3", "--no-enable-sse3"]
SIMD_LACKS = subprocess.run([*NO_SIMD, "-e", SIMD_PROBE], capture_output=True, text=True).stdout == "false\n" if HAVE_WASM else False


def wasm_loops(asm: str, function: str) -> list[list[str]]:
    """The instructions of each innermost loop of a function for wasm32."""
    body = re.search(rf"^myla_{re.escape(function)}:\n(.*?)\n\tend_function\n", asm, re.S | re.M).group(1)
    return [[line.strip() for line in lp.splitlines()] for lp in re.findall(r"\tloop\n((?:(?!\tloop\n).)*?)\tend_loop\n", body, re.S)]


@unittest.skipUnless(CAN_BUILD_NATIVE and HAVE_WASM and TEST_TARGET in ("", "wasm32-wasi"), WASM_SKIP)
class WasmInstructions(unittest.TestCase):
    maxDiff = 4000

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name

    def module(self, source: str, *flags: str) -> str:
        path = write_program(self.tmp, source)
        if flags:
            with open(path + ".s", "w", encoding="utf-8") as fh:
                fh.write(assembly(path, *flags, target=WASM))
            return path + ".s"
        build_wasm(path, os.path.join(self.tmp, "prog.wasm"))
        return os.path.join(self.tmp, "prog.wasm")

    def test_the_kernels(self) -> None:
        for path in (KERNELS, CASES):
            shutil.copy(path, self.tmp)
        asm = assembly(os.path.join(self.tmp, os.path.basename(CASES)), target=WASM)
        self.assertNotIn("call myla_std$simd$", asm)
        # what the unchecked loop has of vectors; a row's address comes to 8
        # instructions of numbers
        for name, want in (
                ("Tensor.add_row", {"f32x4.mul": 1, "f32x4.add": 1, "v128.load": 2, "v128.store": 1}),
                ("Tensor.add_rows4", {"f32x4.mul": 4, "f32x4.add": 4, "v128.load": 5, "v128.store": 1}),
                ("Tensor.fade_and_add", {"f32x4.mul": 2, "f32x4.add": 1, "v128.load": 2, "v128.store": 1}),
                ("Tensor.step_down", {"f32x4.mul": 2, "f32x4.sqrt": 1, "f32x4.add": 1, "f32x4.div": 1, "f32x4.sub": 1, "v128.load": 3, "v128.store": 1}),
                ("Tensor.add_dots", {"f32x4.mul": 4, "f32x4.add": 4, "v128.load": 5, "i8x16.shuffle": 12}),
                ("Pixels.blend", {"i16x8.extend_low_i8x16_u": 1, "i16x8.extend_high_i8x16_u": 1, "i16x8.mul": 2, "i16x8.add": 4, "i16x8.shr_u": 4,
                                  "i8x16.narrow_i16x8_u": 1, "i32x4.eq": 1, "v128.or": 1, "v128.bitselect": 1, "v128.load": 1, "v128.store": 1}),
                ("Pixels.set_swapped", {"i32x4.shl": 1, "i32x4.shr_u": 1, "v128.and": 3, "v128.or": 3, "v128.load": 1, "v128.store": 1})):
            with self.subTest(name):
                fast = next(lp for lp in wasm_loops(asm, "simd_kernels$" + name) if any(line.startswith("v128.load") for line in lp))
                text = "\n".join(fast)
                ops = [line.split()[0] for line in fast]
                self.assertEqual({op: ops.count(op) for op in set(ops) if re.match(r"v128|[if]\d+x", op)}, want, text)
                # the step's compare alone, no element's check, no call; every
                # variable in a local, none in the frame; back by a `br`
                self.assertEqual([op for op in ops if re.match(r"i64\.(lt|le|gt|ge|eq|ne|load|store)|if|call|br_table", op)], ["i64.lt_s"], text)
                self.assertLessEqual(len([op for op in ops if not op.startswith(("local", "v128", "f32x4", "i8x16", "i16x8", "i32x4"))]),
                                     10 + 8 * (want["v128.load"] + want.get("v128.store", 0)) + (6 if name == "Pixels.blend" else 2), text)

    def test_no_method_is_left_to_its_body(self) -> None:
        asm = assembly(write_program(self.tmp, operations()), "--no-inline", target=WASM)
        called = {re.sub(r"^\w+\.", "", c) for c in re.findall(r"call myla_std\$simd\$(\S+)", asm)}
        self.assertEqual(called, {"lane", "splat_lane"})
        self.assertNotIn("call myla___list.store", asm)

    def test_a_program_without_vectors(self) -> None:
        # has none of it, imported or not; nor has one that calls the bodies
        plain = "import std.simd as simd\nfun main() { for i in 0..3 { print(i * 2) } }\n"
        with open(self.module(plain, "--no-inline"), encoding="utf-8") as fh:
            self.assertNotRegex(fh.read(), r"\t(v128|[if]\d+x\d+)\.")
        with open(self.module(operations(), "--bodies"), encoding="utf-8") as fh:
            self.assertNotRegex(fh.read(), r"\t(v128|[if]\d+x\d+)\.")

    @unittest.skipUnless(SIMD_LACKS, "needs node on x86-64, whose simd128 can be switched off")
    def test_an_engine_without_simd128(self) -> None:
        def result(module: str) -> tuple[str, str, int]:
            proc = subprocess.run([*NO_SIMD, RUNNER, module], capture_output=True, text=True, timeout=600)
            return proc.stdout, proc.stderr, proc.returncode

        # a program without vectors runs as it did
        self.assertEqual(result(self.module("import std.simd as simd\nfun main() { print(6 * 7) }\n")), ("42\n", "", 0))
        out, err, code = result(self.module("from std.simd import int32x4\nfun main() { print(int32x4.splat(6).sum()) }\n"))
        self.assertEqual((out, code), ("", 1))
        self.assertRegex(err, r"^error: this engine has no WebAssembly SIMD, which a program with std\.simd's vectors needs \(.+\)\n$")


if __name__ == "__main__":
    unittest.main()
