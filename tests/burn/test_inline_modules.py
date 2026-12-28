"""Burn tests of small functions copied into another module's functions
(MYLA-2392): the code of all three back ends is read for a call that isn't
there, and a runtime error inside a copy names the file, line and column the
interpreter names, which are the copied function's own."""
from __future__ import annotations

import os
import re
import tempfile
import unittest

from ._native import CAN_BUILD_NATIVE, SKIP_REASON, TEST_TARGET, selfhost_run, write_program
from .test_simd import assembly, build, run

TARGETS = ("x86_64-linux", "aarch64-linux", "wasm32-wasi")

DEEP = """
pub fun per(a: int, b: int) -> int { return a / b }
pub fun sum(a: int, b: int) -> int { return a + b }
// (calls what tells the character, so it stays a call)
pub fun letter(n: uint32) -> char { return n as char }
pub fun held(v: int, lo: int, hi: int) -> int {
    if v < lo { return lo }
    if v > hi { return hi }
    return v
}
pub fun single(x: float64) -> float64 {
    return (x as float32) as float64
}
"""
SHAPES = """from .deep import per, sum
pub struct Box { v: int }
pub fun box(v: int) -> Box { return Box { v: v } }
impl Box {
    fun rest(self, k: int) -> int {
        return self.v % k
    }
    fun part(self, k: int) -> int {
        return per(self.v, k)
    }
    fun grown(self, k: int) -> int {
        return sum(self.v, k)
    }
    fun left(self, k: int) -> int {
        return self.v << k
    }
    fun must(self, x: Option<int>) -> int {
        return x.expect("nothing there") + self.v
    }
}
"""
MAIN = """from .pkg.deep import per, sum, letter, held, single
from .pkg.shapes import box
from std.process import args
fun go(which: int, a: int, b: int) -> int {
    var h = 0
    for i in 0..3 {
        h += held(i * a, 1, 4) + (single(i as float64) as int)
        if which == 0 { h += per(a, b) }
        if which == 1 { h += sum(a, 2147483647 + b) }
        if which == 2 { h += letter(55296u32 + (b as uint32)) as int }
        if which == 3 { h += box(a).rest(b) }
        if which == 4 { h += box(a).part(b) }
        if which == 5 { h += box(a).grown(2147483647 + b) }
        if which == 6 { h += box(a).left(32 + b) }
        if which == 7 { h += box(a).must(if b == 0 { None } else { Some(b) }) }
        if which == 8 { h += a / b }
    }
    return h
}
fun main() {
    let given = args()
    var which = 0
    for c in given[given.len() - 1] { which = which * 10 + (c - '0') }
    print(go(9, 7, 2))
    print(go(which, 7, 0))
}
"""
# the errors, by the number that asks for each: the module and what a plain
# build doesn't check
ERRORS = {0: ("deep", False), 1: ("deep", True), 2: ("deep", False), 3: ("shapes", False), 4: ("deep", False),
          5: ("deep", True), 6: ("shapes", True), 7: ("shapes", False), 8: ("main", False)}

def interpreted(path: str, *args: str) -> tuple[str, str, int]:
    """The interpreter's answer as a binary gives it: the error without the
    source line under its place."""
    out, err, code = selfhost_run(path, list(args))
    return out, "".join(err.splitlines(keepends=True)[:2]), code


def written(tmp: str, main: str, **modules: str) -> str:
    os.mkdir(os.path.join(tmp, "pkg"))
    for name, text in modules.items():
        write_program(os.path.join(tmp, "pkg"), text, f"{name}.my")
    return write_program(tmp, main)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class Errors(unittest.TestCase):
    maxDiff = 4000

    def test_an_error_in_a_copy_names_its_own_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = written(tmp, MAIN, deep=DEEP, shapes=SHAPES)
            exes = {name: build(path, os.path.join(tmp, name), *flags)
                    for name, flags in (("plain", []), ("checked", ["--checked"]), ("calls", ["--no-inline"]), ("bodies", ["--bodies"]),
                                        # -g is x86-64's alone
                                        *([("debug", ["-g"])] if TEST_TARGET.startswith("x86_64") else []))}
            for which, (module, checked) in ERRORS.items():
                want = interpreted(path, str(which))
                self.assertEqual(want[2], 1, want)
                self.assertRegex(want[1], rf"--> .*{module}\.my:\d+:\d+\n")
                for name, exe in exes.items():
                    if checked and name != "checked":
                        continue
                    with self.subTest(which=which, build=name):
                        self.assertEqual(run(exe, str(which)), want)

    def test_the_same_place_in_two_files(self) -> None:
        # what tells two errors of a function apart is the file as well: an
        # out-of-line trap is shared by its kind and position
        deep = "pub fun sum(a: int, b: int)->int {return a + b }\npub fun per(a: int, b: int)->int {return a / b }\n"
        # the caller's own sum and division at the places of the module's
        main = ("fun two(a: int, b: int) -> int { let c = a + b; return c * 0 + sum(a - 1, b + 1) }\n"
                "fun one(a: int, b: int) -> int { let c = a / b; return c * 0 + per(a, b - 1) }\n"
                "from .pkg.deep import per, sum\n"
                "from std.process import args\n"
                "fun main() {\n"
                "    let given = args()\n"
                "    let how = given[given.len() - 1]\n"
                "    if how == \"0\" { print(two(2147483647, 1)) }\n"
                "    if how == \"1\" { print(two(2147483647, -2147483647) + sum(2147483647, 1)) }\n"
                "    if how == \"2\" { print(one(5, 0)) }\n"
                "    print(one(5, 1))\n"
                "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = written(tmp, main, deep=deep)
            places = set()
            exe = build(path, os.path.join(tmp, "checked"), "--checked")
            for how in "0123":
                want = interpreted(path, how)
                self.assertEqual(want[2], 1, want)
                places.add(re.search(r"(\w+)\.my:(\d+:\d+)", want[1]).groups())
                self.assertEqual(run(exe, how), want)
            self.assertEqual({(f, p) for f in ("main", "deep") for p in ("1:44", "2:44")}, places)


class Code(unittest.TestCase):
    def test_no_call_is_left(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = written(tmp, MAIN, deep=DEEP, shapes=SHAPES)
            for target in TARGETS:
                for flags in ([], ["--checked"]):
                    with self.subTest(target=target, flags=flags):
                        asm = assembly(path, *flags, target=["--target", target])
                        calls = assembly(path, "--no-inline", *flags, target=["--target", target])
                        named = [name for name in ("deep$per", "deep$sum", "deep$held", "deep$single", "shapes$Box.rest",
                                                    "shapes$Box.part", "shapes$Box.grown", "shapes$Box.left") if f"myla_pkg${name}" in calls]
                        self.assertEqual(len(named), 8)
                        self.assertEqual([name for name in named if f"myla_pkg${name}" in asm], [])

    def test_a_black_box_stays_a_call(self) -> None:
        # std.bench's, generic, is what keeps a benchmark's work from going
        text = "import std.bench as bench\nfun main() { print(bench.black_box(3) + 1) }\n"
        with tempfile.TemporaryDirectory() as tmp:
            for target in TARGETS:
                with self.subTest(target=target):
                    self.assertRegex(assembly(write_program(tmp, text), target=["--target", target]), r"call\S* \"?myla_std\$bench\$black_box|bl myla_std\$bench\$black_box")

    def test_debug_information_has_no_copies(self) -> None:
        # a line table names one file a function, so under -g a call stays
        with tempfile.TemporaryDirectory() as tmp:
            path = written(tmp, MAIN, deep=DEEP, shapes=SHAPES)
            self.assertRegex(assembly(path, "-g", target=["--target", "x86_64-linux"]), r"myla_pkg\W?\$deep\W?\$held")


if __name__ == "__main__":
    unittest.main()
