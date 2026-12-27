"""Burn tests of control flow (MYLA-2296): what a function's blocks become.

- `Generated`: programs of loops, matches, `defer`, `?` and tail calls in one
  another from seeds (`_flow_programs`): the same output, message and position
  interpreted, built and built with `--checked`, on every target.
- `WasmShape`: on wasm32 a function's blocks are nested loops and blocks and its
  plain variables locals; only an async function that suspends has the
  dispatch, a loop around a `br_table`.
- `WasmTypes`: a loop after a call of a function value, which LLVM 18's
  assembler gives the call's type.
"""
from __future__ import annotations

import concurrent.futures
import os
import re
import subprocess
import tempfile
import unittest

from ._flow_programs import CASES, FlowPrograms
from ._native import CAN_BUILD_NATIVE, SKIP_REASON, TEST_TARGET, Program, native_build, run_argv, selfhost_run, write_program
from ._tools import STDLIB_ROOT
from .test_wasm import HAVE_WASM, NODE, WASM_SKIP, build_wasm, native_compiler

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SEEDS = 16

LOOPS = """import std.task as task
from std.process import args

fun count(n: int) -> int {
    var s = 0
    for i in 0..n { if i % 3 == 1 { s += i } }
    return s
}
fun nested(xs: [int], n: int) -> int {
    var s = 0
    var i = 0
    while i < n {
        i += 1
        for x in xs {
            if x == i { continue }
            if x > 90 { break }
            if s > 100000 { return s }
            s += x * i
        }
    }
    return s
}
fun add(a: int, b: int) -> int { return a * b + 1 }
async fun at_once(n: int) -> int {
    var s = 0
    for i in 0..n { s += i }
    return s
}
async fun later(n: int) -> int {
    var s = 0
    for i in 0..n {
        await task.yield()
        s += i
    }
    return s
}
#main
async fun main() {
    let n = args().len() + 9
    print(count(n))
    print(nested([1, 2, 3, 95], n))
    print(add(n, 2))
    async let a = at_once(n)
    async let b = later(n)
    print(await a + await b)
}
"""


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class Generated(unittest.TestCase):
    maxDiff = 4000

    def test_programs_from_seeds(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, concurrent.futures.ThreadPoolExecutor() as pool:
            def told(result: tuple[str, str, int]) -> tuple[str, list[str], int]:
                # (the interpreter shows the line too)
                return result[0], result[1].splitlines()[:2], result[2]

            def one(seed: int) -> list[tuple[object, object, object]]:
                path = write_program(tmp, FlowPrograms(seed).program(), f"p{seed}.my")
                exes = [path + ".plain", path + ".checked"]
                for exe in exes:
                    native_build(Program(path), exe, checked=exe.endswith("checked"))
                got = []
                for case in range(CASES):
                    results = [selfhost_run(path, ["x" * case])]
                    for exe in exes:
                        argv, executable = run_argv(exe, path, ["x" * case])
                        p = subprocess.run(argv, executable=executable, capture_output=True, text=True, timeout=600)
                        results.append((p.stdout, p.stderr, p.returncode))
                    got.append(tuple(map(told, results)))
                return got

            ends = set()
            for seed, got in enumerate(pool.map(one, range(SEEDS))):
                for case, (interpreted, plain, checked) in enumerate(got):
                    with self.subTest(seed=seed, case=case):
                        self.assertEqual(plain, interpreted)
                        self.assertEqual(checked, interpreted)
                    ends.add(interpreted[1][0].split(" out of")[0] if interpreted[2] else "")
            self.assertEqual(ends, {"", "runtime error: list index 5", "runtime error: division by zero"})


@unittest.skipUnless(CAN_BUILD_NATIVE and HAVE_WASM and TEST_TARGET in ("", "wasm32-wasi"), WASM_SKIP)
class WasmShape(unittest.TestCase):
    def functions(self, source: str) -> dict[str, list[str]]:
        """The instructions of each function of a program for wasm32."""
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, source)
            asm = subprocess.run([native_compiler(), path, STDLIB_ROOT, "--no-inline", "--target", "wasm32-wasi"],
                                 capture_output=True, text=True, check=True, cwd=ROOT).stdout
        found = re.findall(r"^myla_(\S+):\n(.*?)\n\tend_function$", asm, re.M | re.S)
        self.assertGreater(len(found), 50)
        return {name: [line.strip() for line in body.splitlines()] for name, body in found}

    def test_loops(self) -> None:
        functions = self.functions(LOOPS)
        for name, loops in (("add", 0), ("count", 1), ("nested", 2)):
            with self.subTest(name):
                body = functions[name]
                ops = [line.split()[0] for line in body]
                self.assertEqual((ops.count("loop"), ops.count("br_table")), (loops, 0), body)
                # a jump back is a `br` to the loop, no number stored
                self.assertGreaterEqual(ops.count("br") + ops.count("br_if"), loops)
                if name != "nested":
                    # no variable in memory, no frame
                    self.assertEqual([line for line in body if re.search(r"\.(load|store)|__stack_pointer", line)], [])

    def test_who_keeps_the_dispatch(self) -> None:
        functions = self.functions(LOOPS)
        kept = {name for name, body in functions.items() if any(line.startswith("br_table") for line in body)}
        # one that resumes in the middle looks up where
        resumes = {name for name, body in functions.items() if "\ni32.wrap_i64\ni64.load 16\ni64.const 1\ni64.eq\nif\n" in "\n".join(body)}
        self.assertEqual(kept, resumes)
        self.assertLessEqual({"later", "main"}, kept)
        self.assertNotIn("at_once", kept)


# a loop entered while the assembler still holds a call's type
AFTER_A_CALL = """fun each(xs: [int], f: (int) -> int, g: (int, int) -> int) -> int {
    var s = f(3)
    for x in xs {
        if x == 2 { continue }
        if x == 9 { break }
        s = s * 3 + x
    }
    var i = g(s, 1)
    while i % 7 != 0 {
        if i % 5 == 3 { i += 2 } else { i += 1 }
    }
    return s + i
}
fun main() {
    let k = 4
    print(each([1, 2, 5, 9, 7], (x) => x * k, (a, b) => a - b))
}
"""


@unittest.skipUnless(CAN_BUILD_NATIVE and HAVE_WASM and TEST_TARGET in ("", "wasm32-wasi"), WASM_SKIP)
class WasmTypes(unittest.TestCase):
    def test_a_loop_after_a_call_of_a_function_value(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, AFTER_A_CALL)
            build_wasm(path, os.path.join(tmp, "prog.wasm"))
            got = subprocess.run([*NODE, os.path.join(tmp, "prog.wasm")], capture_output=True, text=True)
            self.assertEqual((got.stdout, got.stderr, got.returncode), selfhost_run(path))


if __name__ == "__main__":
    unittest.main()
