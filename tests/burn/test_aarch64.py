"""The aarch64 Linux backend (MYLA-163): programs built with `--target
aarch64-linux` (selfhost/ir_a64.my, selfhost/runtime_a64.my and
lib/std/platform/linux_calls_aarch64.my under its platform.my, MYLA-758),
assembled by clang, linked by ld.lld and run,
give what the same programs built for x86-64 give (stdout, stderr and the
exit code). The x86-64 build is the reference: its own tests hold it to the
interpreter.

CI has no emulator (D940), so this is split by what each part needs
(MYLA-2558):

- `Aarch64Code` only builds: on any Linux machine with clang and ld.lld.
- `Aarch64Parity` runs the programs: on an aarch64 machine as they are, held
  to x86-64's answers in `data/aarch64_answers.json`, which `Answers` holds
  to x86-64 on an x86-64 machine; elsewhere under qemu-aarch64, against the
  x86-64 build itself. `MYLA_RECORD=1 python3 -m unittest
  tests.burn.test_aarch64.Answers` on an x86-64 machine writes the file.
- The rest runs under qemu-aarch64 alone, on a developer's machine: on an
  aarch64 machine the suites they borrow from run natively
  (`_local_only.py` names each).
"""
from __future__ import annotations

import glob
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from ._hang import run_watched
from ._native import CAN_BUILD_NATIVE, HOST_TARGET, SKIP_REASON, assemble, linux_only
from ._tools import STDLIB_ROOT, native_compiler
from . import test_builtin_impls, test_named_args, test_implicit_variants, test_variant_values, test_trailing_blocks, test_collecting_blocks, test_defer, test_format_specs, test_float_keys, test_float_methods, test_linalg, test_loop_overhead, test_operator_traits, test_register_args, test_router, test_slices, test_time, test_unit_type

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))

ON_A64 = HOST_TARGET == "aarch64-linux"
HAVE_A64_TOOLS = all(shutil.which(t) for t in ("clang", "ld.lld"))
A64_TOOLS_SKIP = "building for aarch64 needs clang and ld.lld"
HAVE_A64 = HAVE_A64_TOOLS and shutil.which("qemu-aarch64") is not None
A64_SKIP = "the aarch64 tests need clang, ld.lld and qemu-aarch64"
QEMU_USER = "qemu-user, which runs the aarch64 programs, is Linux's"
ANSWERS = os.path.join(_REPO, "tests", "burn", "data", "aarch64_answers.json")


@linux_only(QEMU_USER)
@unittest.skipUnless(os.environ.get("MYLA_REQUIRE_TARGETS"), "MYLA_REQUIRE_TARGETS is not set")
class Aarch64Tools(unittest.TestCase):
    """CI sets MYLA_REQUIRE_TARGETS, so a missing tool that builds for the
    target fails there instead of going unnoticed (MYLA-268). Not
    qemu-aarch64: CI runs no emulator (D940)."""

    def test_the_tools_are_there(self):
        self.assertTrue(HAVE_A64_TOOLS, A64_TOOLS_SKIP)

# examples that need what the backend doesn't have yet
NOT_YET: set[str] = set()


def build_x86(src: str, out: str) -> None:
    """`src` built for the machine itself, the reference the other targets'
    runs are compared with: x86-64's on an x86-64 machine (the name's), the
    machine's own on an aarch64 one or on Windows (MYLA-926; `out` ends in
    `EXE` there). (With no MYLA_TEST_TARGET, as these modules run.)"""
    with open(out + ".s", "wb") as fh:
        subprocess.run([native_compiler(), src, STDLIB_ROOT], stdout=fh, check=True, cwd=_REPO)
    assemble(out + ".s", out)


def build_a64(src: str, out: str, stdlib: str = STDLIB_ROOT) -> None:
    with open(out + ".s", "wb") as fh:
        subprocess.run([native_compiler(), src, stdlib, "--target", "aarch64-linux"], stdout=fh, check=True, cwd=_REPO)
    subprocess.run(["clang", "--target=aarch64-linux-gnu", "-c", "-o", out + ".o", out + ".s"], check=True)
    subprocess.run(["ld.lld", "-static", "-o", out, out + ".o"], check=True)


def run(cmd: list[str], stdin: str = "") -> tuple[str, str, int]:
    p = subprocess.run(cmd, input=stdin.encode(), capture_output=True, timeout=120, cwd=_REPO)
    return p.stdout.decode(errors="replace"), p.stderr.decode(errors="replace"), p.returncode


# Programs for what the examples reach little: every integer width's
# wrapping, the traps and their positions, shifts, floats and their casts,
# calls with words on the stack (a `become` too), partial applications with
# a value passed by copy, a map's `remove`.
PROGRAMS = {
    "widths": """
fun main() {
    var a: int8 = 120
    a = a + 10
    var b: uint8 = 250
    b = b + 10
    var c: int16 = 32767
    c = c + 1
    var d: uint16 = 3
    d = d - 4
    var e: uint32 = 0
    e = e - 1
    var f: int64 = 9223372036854775807
    f = f + 1
    var g: uint64 = 0
    g = g - 1
    print(f"{a} {b} {c} {d} {e} {f} {g}")
    let x: int = -7
    var sh = 33
    print(f"{x / 2} {x % 2} {x >> 1} {(x as uint32) >> 28} {x << 29} {x << sh} {x >> sh}")
    let y: uint64 = 18446744073709551615
    print(f"{y / 3} {y % 10} {y > 5}")
    let m: int = -2147483648
    print(f"{m / -1} {m * -1} {-m}")
    print(f"{1 << 31} {1i64 << 33} {255 as int8} {-1 as uint16} {70000 as int16}")
    print(f"{3 & 5} {3 | 5} {3 ^ 5} {~3} {!true}")
}
""",
    "floats": """
fun main() {
    let a = 1.5
    let b = 0.1
    print(f"{a + b} {a - b} {a * b} {a / b} {7.5 % 2.0} {-a}")
    let f: float32 = 0.1
    print(f"{f} {f * 3.0} {f as float}")
    print(f"{3.99 as int} {-3.99 as int} {1e20 as int} {-1e20 as int} {300.5 as uint8} {-5.0 as uint32}")
    let nan = 0.0 / 0.0
    print(f"{nan == nan} {nan != nan} {nan < 1.0} {nan as int} {1.0 / 0.0} {-1.0 / 0.0}")
    print(f"{7 as float / 2.0} {(2 as float) < 3.0} {2.5 <= 2.5} {2.5 >= 3.0}")
    print(f"{18446744073709551615u64 as float} {-1 as float}")
    let big = 1e20
    let tiny: float32 = 5.5
    print(f"{big % 3.0} {-1e300 % 7.25} {-7.5 % 2.0} {1.0 % 0.0} {tiny % 2.0}")
}
""",
    # D128: a NaN's sign and payload can't be seen; every NaN reads as the
    # canonical one (x86-64's 0.0 / 0.0 is 0xFFF8..., aarch64's 0x7FF8...)
    "nan_bits": """
import std.math as math

fun main() {
    let z = 0.0
    let n = z / z
    print(f"{math.to_bits(n)} {math.to_bits(-n)} {math.to_bits(math.sqrt(-1.0))}")
    print(f"{math.copysign(1.0, n)} {math.copysign(1.0, -n)} {math.to_bits(math.abs(-n))}")
    print(f"{math.to_bits(math.from_bits(0xFFF0000000000001u64))} {math.is_nan(math.from_bits(0x7FF0000000000001u64))}")
    print(math.to_bits(math.copysign(n, -1.0)))
}
""",
    "calls": """
fun ten(a: int, b: int, c: int, d: int, e: int, f: int, g: int, h: int, i: int, j: int) -> int {
    return a + 2 * b + 3 * c + 4 * d + 5 * e + 6 * f + 7 * g + 8 * h + 9 * i + 10 * j
}

fun count(n: int, a: int, b: int, c: int, d: int, e: int, f: int, g: int, h: int, acc: int) -> int {
    if n == 0 { return acc + h }
    become count(n - 1, a, b, c, d, e, f, g, h + 1, acc + a)
}

struct P { x: int, y: int, name: str }

fun show(p: P, k: int) -> str {
    return format("{}:{}:{}:{}", p.name, p.x, p.y, k)
}

fun pick(a: str, b: str, c: str) -> str {
    return a + b + c
}

fun main() {
    print(ten(1, 2, 3, 4, 5, 6, 7, 8, 9, 10))
    print(count(100000, 1, 2, 3, 4, 5, 6, 7, 0, 0))
    let p = P { x: 1, y: 2, name: "p" }
    let f = show(p, _)
    print(f(3) + " " + f(4))
    let g = pick("a", _, "c")
    print(g("b"))
    let h = show(_, 9)
    print(h(P { x: 5, y: 6, name: "q" }))
    let fs = [ten, ten]
    print(fs[1](1, 1, 1, 1, 1, 1, 1, 1, 1, 1))
}
""",
    "maps": """
struct V { s: str, xs: [int] }

fun main() {
    var m: [str: V] = [:]
    var i = 0
    while i < 20 {
        m[format("k{}", i)] = V { s: format("v{}", i), xs: [i, i + 1] }
        i = i + 1
    }
    m.remove("k3")
    m.remove("k17")
    m.remove("absent")
    let copy = m
    m.remove("k0")
    print(f"{m.len()} {copy.len()} {m.contains(\"k3\")} {copy.contains(\"k0\")}")
    for k in m.keys() { print(f"{k} {m[k].s} {m[k].xs[1]}") }
    var n: [int: int] = [1: 10, 2: 20, 3: 30]
    n.remove(2)
    for k in n.keys() { print(f"{k}={n[k]}") }
}
""",
    "strings": """
fun main() {
    let s = "héllo, wörld"
    var sb = StringBuilder()
    sb.append(s, 0, 3)
    sb.append_byte(33)
    sb.append(format("{}", 42))
    print(f"{sb.build()} {s.len()} {s[1]} {s == \"héllo, wörld\"}")
    var parts: [str] = []
    for w in ["a", "bb", "ccc"] { parts.push(w + w) }
    let last = parts.pop()
    print(f"{parts[0]} {last} {parts.len()}")
}
""",
    "trap_div": """
fun div(a: int, b: int) -> int {
    return a / b
}

fun main() {
    print(div(7, 2))
    print(div(1, 0))
}
""",
    "trap_index": """
fun main() {
    let xs = [1, 2, 3]
    var i = 0
    while i < 5 {
        print(xs[i])
        i = i + 1
    }
}
""",
    "trap_key": """
fun main() {
    let m = ["a": 1]
    print(m["a"])
    print(m["b"])
}
""",
    "panic": """
fun main() {
    print("before")
    panic("stop here")
}
""",
    "exit": """
from std.process import exit

fun main() {
    print("leaving")
    exit(3)
}
""",
}


# the unit type (D138): values without size in lists, maps, enums and tasks
PROGRAMS["unit"] = test_unit_type.PROGRAM
PROGRAMS["void_is_unit"] = test_unit_type.VOID
# format specs (D139): the formatting is std.fmt on every target
PROGRAMS["format_specs"] = test_format_specs.PROGRAM
# f-strings beside a variable named `format` (MYLA-954)
PROGRAMS["format_shadowed"] = test_format_specs.SHADOWED
# a `become` passing its parameters on (MYLA-253)
PROGRAMS["become_params"] = test_register_args.BECOME_PARAMS
# impl blocks on lists, maps, char and float64 (MYLA-221)
PROGRAMS["builtin_impls"] = test_builtin_impls.PROGRAM
# slices and ^ from the end (D142, D143)
PROGRAMS["slices"] = test_slices.PROGRAM
# `defer` (D135): every way a scope ends, in plain and async functions
PROGRAMS["defer"] = test_defer.PROGRAM
# named arguments (D317)
PROGRAMS["named_args"] = test_named_args.PROGRAM
# a variant by its name alone where its enum is expected (D318)
PROGRAMS["implicit_variants"] = test_implicit_variants.PROGRAM
# a variant with a payload as a function value (D319)
PROGRAMS["variant_values"] = test_variant_values.PROGRAM
PROGRAMS["variant_values_generic"] = test_variant_values.PROGRAM_GENERIC
# a call's trailing block as its last argument, a lambda (D320)
PROGRAMS["trailing_blocks"] = test_trailing_blocks.PROGRAM
# a trailing block that collects into a list (D321)
PROGRAMS["collecting_blocks"] = test_collecting_blocks.PROGRAM
# operators between different types, `Neg`, `Index`, `IndexSet` (D200)
PROGRAMS["operator_traits"] = test_operator_traits.PROGRAM
# floats' methods (D199) and floats as map keys (D198)
PROGRAMS["float_methods"] = test_float_methods.PROGRAM
PROGRAMS["float_keys"] = test_float_keys.PROGRAM
# std.linalg.vector, std.linalg.matrix, std.linalg.quaternion and their float32 twins (D201)
PROGRAMS["linalg"] = test_linalg.PROGRAM
# std.http's router (D202): patterns, mounts, middleware, JSON endpoints
PROGRAMS["router"] = test_router.PROGRAM
# long statements over several lines without parentheses (D315, MYLA-589)
from . import test_line_continuation  # noqa: E402 (kept beside its use, apart from the shared import line)
PROGRAMS["long_statements"] = test_line_continuation.PROGRAM
# `if` and `for` as elements of a list literal (D316, MYLA-988)
from . import test_list_elements  # noqa: E402
PROGRAMS["list_elements"] = test_list_elements.PROGRAM
# counting loops at INT32_MAX: a `<` loop's step done on 64 bits, a `<=`
# loop's still wrapping (MYLA-251)
PROGRAMS["counting_at_the_limit"] = test_loop_overhead._LIMITS
# a function value of a function taking a struct by copy, which a `become`
# hands over (D88): its adapter copies the words (MYLA-282)
PROGRAMS["function_value_taking_a_copy"] = """
struct Pair { a: int, b: str }

fun step(p: Pair, n: int) -> int {
    if n == 0 {
        return p.a + p.b.len()
    }
    become step(Pair { a: p.a + 1, b: p.b }, n - 1)
}

fun main() {
    let f = step
    let label = "ab" + "c"
    print(f(Pair { a: 1, b: label }, 100000))
    let g: (Pair, int) -> int = step
    print(g(Pair { a: 7, b: "" }, 0))
}
"""
# async functions' values (their adapters, a `become` of `__new`, as IR,
# MYLA-263), one of them with an aggregate result, which wasm32 refused to
# build; a closure crossing into a child task (its environment's deep copy,
# found through its record)
PROGRAMS["async_function_values"] = """import std.task as task

struct Pair {
    a: int,
    b: str,
}

async fun make(n: int, s: str) -> Pair {
    return Pair { a: n * 2, b: s + "!" }
}

async fun twice(n: int) -> int {
    return n * 2
}

#main
async fun main() {
    let f = make
    let g = twice
    let p = await f(21, "hi")
    print(f"{p.a} {p.b}")
    print(await g(5))
    let words = ["a", "b"]
    let h = (x: int) => x + words.len()
    async let r = task_using(h)
    print(await r)
}

async fun task_using(h: (int) -> int) -> int {
    return h(40)
}
"""
# calls in tail position, a million deep without `become`: each jumps, as on
# x86-64 (MYLA-283); a function without a result calling one, and one whose
# result it drops, in tail position too
PROGRAMS["tail_calls_jump"] = """
fun count_down(n: int, acc: int) -> int {
    if n == 0 {
        return acc
    }
    return count_down(n - 1, acc + 1)
}

fun is_even(n: int) -> bool {
    if n == 0 {
        return true
    }
    return is_odd(n - 1)
}

fun is_odd(n: int) -> bool {
    if n == 0 {
        return false
    }
    return is_even(n - 1)
}

fun label(n: int, s: str) -> str {
    if n == 0 {
        return s
    }
    return label(n - 1, s + "x")
}

fun tick(n: int) -> int {
    return n + 1
}

fun quietly(n: int) {
    if n > 0 {
        print(n)
    }
    let t = tick(n)
}

fun main() {
    print(count_down(1000000, 0))
    print(is_even(1000001))
    print(label(3, "a"))
    quietly(5)
}
"""
# a `become` through a partial application's thunk, a million deep: the thunk
# jumps to its function (D87, MYLA-130, MYLA-268)
PROGRAMS["become_through_a_thunk"] = """
struct Machine { step: int, next: (Machine, int, int) -> int }

fun hop(k: int, m: Machine, n: int, acc: int) -> int {
    if n == 0 {
        return acc
    }
    become m.next(m, n - 1, acc + k)
}

fun main() {
    let m = Machine { step: 0, next: hop(3, _, _, _) }
    print(m.next(m, 1000000, 0))
}
"""

# a struct of some 33 KB: frames, copies and offsets past what one
# instruction reaches
_FIELDS = 4200
PROGRAMS["big"] = (
    "struct Big { " + ", ".join(f"f{i}: int64" for i in range(_FIELDS)) + ", flag: bool, tag: uint8 }\n\n"
    + "fun make(k: int64) -> Big {\n    return Big { " + ", ".join(f"f{i}: k + {i}" for i in range(_FIELDS)) + ", flag: true, tag: 7 }\n}\n\n"
    + "fun total(b: Big) -> int64 {\n    return b.f0 + b.f2100 + b.f4199 + b.tag as int64\n}\n\n"
    + "fun main() {\n    let a = make(3)\n    let b = a\n    var c = b\n    c.f4199 = 1\n    c.tag = 9\n"
    + "    let xs = [a, c]\n    print(f\"{total(a)} {total(c)} {c.flag} {xs[1].tag} {total(xs[0])}\")\n}\n"
)

# blocks further apart than a conditional branch reaches (1 MiB, MYLA-1021):
# over an `if`'s branch, back around a loop, to a loop's end; not in PROGRAMS,
# as Node takes minutes to compile so long a function (test_wasm)
FAR_BRANCHES = (
    "fun far(n: int, k: int64) -> int64 {\n    var x = k\n    for i in 0..n {\n        if i % 2 == 0 {\n"
    + "".join(f"            x = (x ^ {j * 40503 + 0x123456789ABCDEF}i64).wrapping_mul({j * 2 + 0x23456789ABCDEF1}i64)\n" for j in range(30000))
    + "        } else { x = x + 1 }\n    }\n    return x\n}\n\nfun main() {\n    print(far(5, 7))\n    print(far(0, 7))\n}\n"
)

# structs of every size around what a copy's parts are on aarch64 (32, 16 and
# 8 bytes, a loop past 256, MYLA-1734), copied into the middle of
# another: each word arrives, and its neighbours stay
_COPIED = [1, 2, 3, 4, 5, 6, 7, 8, 9, 15, 16, 31, 32, 33, 34, 35, 36, 39, 64, 67, 100]
PROGRAMS["copies"] = (
    "".join("struct W%d { %s }\nstruct T%d { a: int64, w: W%d, b: int64 }\n" % (n, ", ".join(f"f{i}: int64" for i in range(n)), n, n)
            + "fun make%d(k: int64) -> W%d {\n    return W%d { %s }\n}\n"
            % (n, n, n, ", ".join(f"f{i}: k * {3 * i + 1}" for i in range(n)))
            + "fun sum%d(w: W%d) -> int64 {\n    var s: int64 = 0\n%s    return s\n}\n"
            % (n, n, "".join(f"    s = s % 1000003 * 31 + w.f{i}\n" for i in range(n)))
            for n in _COPIED)
    + "fun main() {\n"
    + "".join(f"    let a{n} = make{n}({n})\n    var t{n} = T{n} {{ a: 1, w: make{n}(0), b: 2 }}\n    t{n}.w = a{n}\n"
              f"    let b{n} = t{n}\n    print(f\"{n} {{b{n}.a}} {{sum{n}(b{n}.w)}} {{b{n}.b}} {{sum{n}(a{n})}}\")\n"
              for n in _COPIED)
    + "}\n"
)

# a program whose library directory has no `std/` files (MYLA-243, MYLA-268)
LIBRARY_WITHOUT_THE_RUNTIME = "fun main() {\n    var xs = [\"a\"]\n    xs.push(f\"b{xs.len()}\")\n    print(xs[1])\n}\n"


# what is held to x86-64's answers: PROGRAMS, and the one built to be long
WITH_ANSWERS = {**PROGRAMS, "far_branches": FAR_BRANCHES}


def answer_of(build, name: str, runner: list[str]) -> list:
    """What the program `name` prints and exits with, built by `build` and
    run by `runner`; its own path, in a runtime error's position, `NAME.my`."""
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, name + ".my")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(WITH_ANSWERS[name].lstrip())
        exe = os.path.join(tmp, "prog")
        build(path, exe)
        out, err, code = run([*runner, exe])
        return [out, err.replace(tmp + os.sep, ""), code]


def answers() -> dict[str, list]:
    with open(ANSWERS, encoding="utf-8") as fh:
        return json.load(fh)


@unittest.skipUnless(HOST_TARGET == "x86_64-linux" and CAN_BUILD_NATIVE, "the answers are an x86-64 Linux machine's")
class Answers(unittest.TestCase):
    """x86-64's answers, which the aarch64 machine's are held to."""

    def test_the_answers_are_x86_64_s(self):
        got = {name: answer_of(build_x86, name, []) for name in WITH_ANSWERS}
        if os.environ.get("MYLA_RECORD"):
            with open(ANSWERS, "w", encoding="utf-8") as fh:
                json.dump(got, fh, indent=1, ensure_ascii=False)
                fh.write("\n")
        want = answers()
        self.assertEqual(sorted(want), sorted(got))
        for name in got:
            with self.subTest(program=name):
                self.assertEqual(want[name], got[name])


@linux_only("the code is the same whatever machine compiles it")
@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(HAVE_A64_TOOLS, A64_TOOLS_SKIP)
class Aarch64Code(unittest.TestCase):
    """What the assembly alone shows, or its assembler."""

    def test_blocks_out_of_a_conditional_branch_s_reach(self):
        # a branch to a block further than it reaches doesn't assemble
        # ("fixup value out of range"); Aarch64Parity runs the program
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "far.my")
            with open(path, "w") as fh:
                fh.write(FAR_BRANCHES)
            exe = os.path.join(tmp, "far")
            build_a64(path, exe)
            with open(exe + ".s", encoding="utf-8") as fh:
                far = fh.read().split("\nmyla_far:\n", 1)[1].split("\n\tret\n", 1)[0]
        # (it is that long: a conditional branch reaches 1 MiB, 262,144 instructions)
        self.assertGreater(far.count("\n\t"), 262_144)

    def test_a_copy_is_as_long_as_it_must_be(self):
        # MYLA-1734: two instructions a word made copies a quarter of a
        # lib/ui program; a struct of 1000 words is a loop's few lines
        source = ("struct W { " + ", ".join(f"f{i}: int64" for i in range(1000)) + " }\n"
                  "fun put(xs: [W], w: W) -> [W] {\n    var ys = xs\n    ys[0] = w\n    return ys\n}\n"
                  "fun main() {\n    let xs: [W] = []\n    print(xs.len())\n    if xs.len() > 0 { print(put(xs, xs[0]).len()) }\n}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w") as fh:
                fh.write(source)
            asm = subprocess.run([native_compiler(), path, STDLIB_ROOT, "--target", "aarch64-linux", "--no-inline"],
                                 capture_output=True, text=True, check=True, cwd=_REPO).stdout
        body = asm.split("\nmyla_put:\n", 1)[1].split("\n\tret\n", 1)[0].splitlines()
        self.assertLess(len(body), 200, "\n".join(body))
        self.assertIn("\tldp q0, q1, [x11], #32", body)


@linux_only(QEMU_USER)
@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(HAVE_A64 or ON_A64 and HAVE_A64_TOOLS, A64_SKIP + ", or an aarch64 machine")
class Aarch64Parity(unittest.TestCase):
    RUNNER = [] if ON_A64 else ["qemu-aarch64"]

    @unittest.skipIf(ON_A64, "test_examples_run runs them here")
    def test_examples(self):
        for path in sorted(glob.glob(os.path.join(_REPO, "examples", "*.my"))):
            name = os.path.splitext(os.path.basename(path))[0]
            if name in NOT_YET:
                continue
            with self.subTest(example=name), tempfile.TemporaryDirectory() as tmp:
                xb, ab = os.path.join(tmp, "x86"), os.path.join(tmp, "a64")
                build_x86(path, xb)
                build_a64(path, ab)
                self.assertEqual(run([*self.RUNNER, ab]), run([xb]))

    def test_programs(self):
        recorded = answers()
        for name in WITH_ANSWERS:
            with self.subTest(program=name):
                want = recorded[name] if ON_A64 else answer_of(build_x86, name, [])
                self.assertEqual(answer_of(build_a64, name, self.RUNNER), want)

    def test_a_library_without_the_runtime(self):
        # the runtime and the platform module the tools carry, for aarch64
        # (MYLA-268): a library directory without them takes theirs
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "lib", "std"))
            path = os.path.join(tmp, "prog.my")
            with open(path, "w") as fh:
                fh.write(LIBRARY_WITHOUT_THE_RUNTIME)
            exe = os.path.join(tmp, "a64")
            build_a64(path, exe, os.path.join(tmp, "lib"))
            self.assertEqual(run([*self.RUNNER, exe]), ("b1\n", "", 0))

    @unittest.skipIf(ON_A64, "the module job compares the machines' compilers (scripts/play-module.py)")
    def test_compiler(self):
        # the compiler built for aarch64 makes the same assembly as the one
        # built for x86-64, for either target; without --target, for its own
        # (the machine it runs on, D127)
        with tempfile.TemporaryDirectory() as tmp:
            gen = os.path.join(tmp, "gen")
            build_a64("selfhost/gen_main.my", gen)
            for extra, ref in (([], ["--target", "aarch64-linux"]),
                               (["--target", "aarch64-linux"], ["--target", "aarch64-linux"]),
                               (["--target", "x86_64-linux"], [])):
                with self.subTest(target=extra):
                    src = os.path.join(_REPO, "examples", "maps.my")
                    want = run([native_compiler(), src, STDLIB_ROOT] + ref)
                    got = run(["qemu-aarch64", gen, src, STDLIB_ROOT] + extra)
                    self.assertEqual(got[2], 0, got[1])
                    self.assertEqual(got, want)


@linux_only(QEMU_USER)
@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(HAVE_A64, A64_SKIP)
class Aarch64Tasks(unittest.TestCase):
    def test_stress_programs(self):
        # the concurrency stress programs (test_concurrency_stress), built
        # for aarch64, on 1, 4 and 16 workers and in the other orders
        from .test_concurrency_stress import EXPECTED, SCHEDULES, _DIR
        for name, want in EXPECTED.items():
            with self.subTest(program=name), tempfile.TemporaryDirectory() as tmp:
                exe = os.path.join(tmp, name)
                build_a64(os.path.join(_DIR, name + ".my"), exe)
                runs = [{"MYLA_THREADS": w} for w in ("1", "4", "16")]
                runs += [{"MYLA_THREADS": "1", "MYLA_SCHED": sched} for sched in SCHEDULES]
                for extra in runs:
                    # a hang leaves the guest's core (`_hang`, MYLA-418)
                    p = run_watched(["qemu-aarch64", exe], timeout=120, env=dict(os.environ, **extra))
                    self.assertEqual((p.stdout, p.returncode), want, extra)


@linux_only(QEMU_USER)
@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(HAVE_A64, A64_SKIP)
class Aarch64StackOverflow(unittest.TestCase):
    # as test_native_runtime's: running out of the main stack or a worker's
    # is a runtime error. qemu-user maps the guest's stack at a fixed size
    # (8 MiB unless QEMU_STACK_SIZE says otherwise) instead of growing it to
    # the limit the program raises, so the first million calls get 130 MB.
    DOWN = ("fun down(n: int) -> int {\n    if n == 0 {\n        return 0\n    }\n"
            "    return down(n - 1) + 1\n}\n\n")

    def run_a64(self, source: str, **env: str) -> tuple[str, str, int]:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "overflow.my")
            with open(path, "w") as fh:
                fh.write(source)
            exe = os.path.join(tmp, "overflow")
            build_a64(path, exe)
            p = subprocess.run(["qemu-aarch64", exe], capture_output=True, text=True, timeout=120,
                               env=dict(os.environ, **env))
            return p.stdout, p.stderr, p.returncode

    def test_the_main_stack(self):
        source = self.DOWN + "fun main() {\n    print(down(1000000))\n    print(down(100000000))\n}\n"
        self.assertEqual(self.run_a64(source, QEMU_STACK_SIZE="130000000"),
                         ("1000000\n", "runtime error: stack overflow\n", 1))

    def test_a_worker_stack(self):
        source = ("import std.task as task\n\n" + self.DOWN
                  + "async fun deep(k: int) -> int {\n    return down(100000000 + k)\n}\n\n"
                  "#main\nasync fun main() {\n    var fs: [async () -> int] = []\n"
                  "    for k in 0..4 {\n        fs.push(async () => await deep(k))\n    }\n"
                  "    let rs = await task.all(fs)\n    print(rs.len())\n}\n")
        for _ in range(5):
            self.assertEqual(self.run_a64(source, MYLA_THREADS="4"), ("", "runtime error: stack overflow\n", 1))


@linux_only(QEMU_USER + ", through a #!/bin/sh wrapper")
@unittest.skipUnless(HAVE_A64, A64_SKIP)
class Aarch64Time(test_time.Time):
    """test_time's programs (timers, reads that suspend, child processes)
    built for aarch64 and run under qemu (through a script, as the tests run
    the binary)."""

    def test_a_child_process_waited_for_without_blocking_the_worker(self):
        # As test_time's, but on one worker the property, not the exact order:
        # the child's 0.2 s against five 30 ms ticks leaves 50 ms, which qemu's
        # emulated clock reads and polls can use up on a busy machine (one run
        # in the full suite printed the fifth tick after the child's line).
        # A tick before the child's line shows the worker wasn't blocked.
        want = "t\nt\nt\nt\nt\n4 6 3\n5\n200000 200000\nnot found\ntimed out\ntrue\n5\n"
        exe = self.native("process", test_time.PROCESS)
        for workers in ["1", "4"]:
            with self.subTest(workers=workers):
                out, err, code, _ = self.run_timed([exe], MYLA_THREADS=workers)
                self.assertEqual((sorted(out.splitlines()), err, code), (sorted(want.splitlines()), "", 0))
                if workers == "1":
                    self.assertEqual(out.splitlines()[0], "t")

    def native(self, name: str, text: str) -> str:
        exe = os.path.join(self.dir, name)
        build_a64(self.source(name, text), exe + ".a64")
        with open(exe, "w", encoding="utf-8") as fh:
            fh.write(f'#!/bin/sh\nexec qemu-aarch64 "{exe}.a64" "$@"\n')
        os.chmod(exe, 0o755)
        return exe


if __name__ == "__main__":
    unittest.main()
