"""Burn test: an element's bounds check and its access (MYLA-2033).

- An index that is negative, the length, past it or far past it traps with the
  interpreter's message at the index's `[`, whatever the element's type (each
  has its own stride and its own load and store), the index's type and the
  access: a read, a write, `+=`, a member, outside a loop and in one, by the
  counter and by an offset from it, by a constant index, with the list and the index in registers and, with many
  values alive, in the frame.
- The accesses that are in bounds print the same natively and interpreted.
- On x86-64 a check is a compare with the length in memory and a branch to a
  trap after the function, and a float goes straight into its %xmm register."""
import os
import re
import subprocess
import tempfile
import unittest

from tests.burn._native import CAN_BUILD_NATIVE, SKIP_REASON, READS_X86, X86_REASON
from tests.burn._tools import STDLIB_ROOT, selfhost_tool

# an element's type: (three values, one that is written, what one shows as)
TYPES = {
    "int8": ("-1i8, 2i8, 100i8", "-7i8", "{}"),
    "uint8": ("1u8, 2u8, 200u8", "7u8", "{}"),
    "int16": ("-1i16, 2i16, 3000i16", "-7i16", "{}"),
    "uint16": ("1u16, 2u16, 60000u16", "7u16", "{}"),
    "int32": ("-1, 2, 2000000000", "-7", "{}"),
    "uint32": ("1u32, 2u32, 4000000000u32", "7u32", "{}"),
    "int64": ("-1i64, 2i64, 5000000000i64", "-7i64", "{}"),
    "uint64": ("1u64, 2u64, 10000000000000000000u64", "7u64", "{}"),
    "float32": ("-1.5f32, 2.25f32, 0.1f32", "7.5f32", "{}"),
    "float64": ("-1.5, 2.25, 0.1", "7.5", "{}"),
    "bool": ("true, false, true", "true", "{}"),
    "char": ("'a', 'é', '😀'", "'z'", "{}"),
    "str": ('"a", "bc", "def"', '"xyz"', "{}"),
    "Pair": ("Pair { a: 1, b: 2.5 }, Pair { a: 3, b: 4.5 }, Pair { a: 5, b: 6.5 }", "Pair { a: 7, b: 8.5 }", "{}.b"),
    "Three": ("Three { a: 1, b: 2, c: 3 }, Three { a: 4, b: 5, c: 6 }, Three { a: 7, b: 8, c: 9 }",
              "Three { a: 10, b: 11, c: 12 }", "{}.c"),
}
NUMBERS = [t for t in TYPES if t not in ("bool", "char", "str", "Pair", "Three")]
INDEX_TYPES = ["int8", "uint8", "int16", "uint16", "uint32", "int64", "uint64"]
FAR = 2000000000  # an int32 whose offset in a list of 8-byte elements isn't one
IN_LOOPS = ("loop", "fill", "offset", "shift")
SMALL = {"int8": 100, "uint8": 200, "int16": 30000, "uint16": 60000}


class Program:
    """A program whose first argument picks a case and whose second is the
    index; `cases` holds each case's position in the text."""

    def __init__(self) -> None:
        self.lines = ["import std.num as num", "import std.process as process", "",
                      "struct Pair { a: int32, b: float64 }", "", "struct Three { a: int64, b: int64, c: int64 }", ""]
        self.main: list[str] = []
        self.cases: dict[str, tuple[str, str]] = {}  # name: (position, "list" or "string")

    def add(self, name: str, body: str, call: str, what: str = "list") -> None:
        """A function whose access to check is marked by `@` before its `[`."""
        for line in body.splitlines():
            if "@" in line:
                self.cases[name] = (f"{len(self.lines) + 1}:{line.index('@') + 1}", what)
                line = line.replace("@", "")
            self.lines.append(line)
        self.lines.append("")
        self.main.append(f'    if name == "{name}" {{ {call} }}')

    def text(self) -> str:
        return "\n".join(self.lines + ["fun main() {", "    let args = process.args()", "    let name = args[1]",
                                       "    let i64s = num.parse_int(args[2]).unwrap_or(0i64)", "    let i = i64s as int",
                                       *self.main, "}", ""])


def program() -> Program:
    p = Program()
    for t, (values, new, shown) in TYPES.items():
        xs = f"let xs: [{t}] = [{values}]; "
        p.add(f"read_{t}", f"fun read_{t}(xs: [{t}], i: int) -> {t} {{\n    return xs@[i]\n}}",
              f"{xs}print({shown.format(f'read_{t}(xs, i)')})")
        p.add(f"write_{t}", f"fun write_{t}(given: [{t}], i: int, v: {t}) -> [{t}] {{\n    var xs = given\n    xs@[i] = v\n    return xs\n}}",
              f"{xs}for x in write_{t}(xs, i, {new}) {{ print({shown.format('x')}) }}")
        # in a loop from 1 up to and with `i`, and from `i` when it is negative
        p.add(f"loop_{t}", f"fun loop_{t}(xs: [{t}], a: int, b: int) -> {t} {{\n    var last = xs[0]\n"
              f"    for k in a..b {{ last = xs@[k] }}\n    return last\n}}",
              f"{xs}let a = if i < 0 {{ i }} else {{ 1 }}; print({shown.format(f'loop_{t}(xs, a, i + 1)')})")
        p.add(f"fill_{t}", f"fun fill_{t}(given: [{t}], a: int, b: int, v: {t}) -> [{t}] {{\n"
              f"    var xs = given\n    for k in a..b {{ xs@[k] = v }}\n    return xs\n}}",
              f"{xs}let a = if i < 0 {{ i }} else {{ 1 }}; "
              f"for x in fill_{t}(xs, a, i + 1, {new}) {{ print({shown.format('x')}) }}")
        # the same by an offset and the counter, whose checks a loop makes
        # before it when both ends are good (MYLA-1919)
        first = "let a = if i < 0 { i } else { 0 }; let n = if i < 0 { 1 } else { i + 1 }"
        p.add(f"offset_{t}", f"fun offset_{t}(xs: [{t}], a: int, n: int) -> {t} {{\n    var last = xs[0]\n"
              f"    for k in 0..n {{ last = xs@[a + k] }}\n    return last\n}}",
              f"{xs}{first}; print({shown.format(f'offset_{t}(xs, a, n)')})")
        p.add(f"shift_{t}", f"fun shift_{t}(given: [{t}], a: int, n: int, v: {t}) -> [{t}] {{\n"
              f"    var xs = given\n    var k = 0\n    while k < n {{\n        xs@[k + a] = v\n        k += 1\n    }}\n    return xs\n}}",
              f"{xs}{first}; for x in shift_{t}(xs, a, n, {new}) {{ print({shown.format('x')}) }}")
        p.add(f"constant_{t}", f"fun constant_{t}(xs: [{t}]) -> {t} {{\n    return xs@[2]\n}}",
              f"{xs}print({shown.format(f'constant_{t}(xs[0:i])')})")
        p.add(f"far_{t}", f"fun far_{t}(xs: [{t}]) -> {t} {{\n    return xs@[{FAR}]\n}}",
              f"{xs}print({shown.format(f'far_{t}(xs)')})")
    for t in NUMBERS:
        one = {"int32": "1", "float64": "1.0"}.get(t, "1" + t.replace("uint", "u").replace("int", "i").replace("float", "f"))
        p.add(f"add_{t}", f"fun add_{t}(given: [{t}], i: int, v: {t}) -> [{t}] {{\n    var xs = given\n    xs@[i] += v * v\n    return xs\n}}",
              f"let xs: [{t}] = [{TYPES[t][0]}]; for x in add_{t}(xs, i, {one}) {{ print(x) }}")
    for t in INDEX_TYPES:
        p.add(f"by_{t}", f"fun by_{t}(xs: [float64], i: {t}) -> float64 {{\n    return xs@[i] + 0.5\n}}",
              f"print(by_{t}([1.0, 2.0, 3.0], i64s as {t}))")
    p.add("member", "fun member(given: [Three], i: int) -> int64 {\n    var ts = given\n    ts@[i].b += 1i64\n    return ts[i].b\n}",
          "print(member([Three { a: 1, b: 2, c: 3 }, Three { a: 4, b: 5, c: 6 }, Three { a: 7, b: 8, c: 9 }], i))")
    p.add("string", "fun string(s: str, i: int) -> uint8 {\n    return s@[i]\n}", 'print(string("abc", i))', "string")
    p.add("string_loop", "fun string_loop(s: str, a: int, b: int) -> int {\n    var n = 0\n"
          "    for k in a..b { n = 2 * n + (s@[k] as int) }\n    return n\n}",
          'let a = if i < 0 { i } else { 1 }; print(string_loop("abc", a, i + 1))', "string")
    # more values alive than there are registers: lists, indexes and values
    # in the frame
    names = [f"v{k}" for k in range(14)]
    p.add("crowded", "fun crowded(xs: [float64], ys: [float64], zs: [uint8], i: int, n: int) -> float64 {\n"
          + "".join(f"    var {v} = n + {k}\n    var f{k} = (n as float64) * {k}.5\n" for k, v in enumerate(names))
          + "    var out = ys\n    for k in 0..3 {\n        out[k] = xs[k] * ys[k] + (zs[k] as float64)\n"
          "        out[k] += xs[2 - k]\n"
          + "".join(f"        {v} += k * {k + 1}\n        f{k} = f{k} * xs[k] + f{(k + 1) % 14}\n" for k, v in enumerate(names))
          + "        if k == 2 { out@[i + k - 2] = f3 - f4 }\n    }\n    return out[0] + out[1] + out[2] + "
          + " + ".join(f"({v} as float64)" for v in names) + " + " + " + ".join(f"f{k}" for k in range(14)) + "\n}",
          "print(crowded([1.5, 2.5, 3.5], [0.25, 0.5, 0.75], [1u8, 2u8, 3u8], i, 3))")
    return p


def runs(p: Program) -> list[tuple[str, int, str]]:
    """(case, index, the runtime error's text or "" when it is in bounds)."""
    out = []
    for name, (_, what) in p.cases.items():
        kind, _, t = name.partition("_")
        if kind == "constant":
            out += [(name, 3, ""), (name, 2, "list index 2 out of bounds (len 2)"),
                    (name, 0, "list index 2 out of bounds (len 0)")]
            continue
        if kind == "far":
            out.append((name, 0, f"list index {FAR} out of bounds (len 3)"))
            continue
        bad = [-1, 3, 4, SMALL.get(t, FAR) if kind == "by" else FAR]
        if kind in IN_LOOPS or name == "string_loop":
            bad = [-1, 3, 7]
        for i in [0, 1, 2]:
            out.append((name, i, ""))
        for i in bad:
            shown = i
            if kind == "by" and i < 0 and t.startswith("uint"):
                shown = i + 2 ** int(t[4:])
            # a loop reaches the length first
            if i > 3 and (kind in IN_LOOPS or name == "string_loop"):
                shown = 3
            out.append((name, i, f"{what} index {shown} out of bounds (len 3)"))
    return out


# What the hot loop of each is on x86-64.
_LOOPS = """fun dot(a: [float64], b: [float64]) -> float64 {
    var s = 0.0
    for i in 0..a.len() { s += a[i] * b[i] }
    return s
}

fun narrow(a: [float32], b: [float32]) -> float32 {
    var s: float32 = 0.0
    for i in 0..a.len() { s += a[i] * b[i] }
    return s
}

fun scale(given: [float64], ys: [float64], n: int) -> [float64] {
    var xs = given
    for i in 0..n { xs[i] = 0.5 * ys[i] }
    return xs
}

fun sum(xs: [uint8], at: [int]) -> int {
    var n = 0
    for i in at { n += xs[i] as int }
    return n
}

fun first(xs: [int64]) -> int64 {
    return xs[0]
}

fun main() {
    print(dot([1.0, 2.0], [3.0, 4.0]))
    print(narrow([1.0f32, 2.0f32], [3.0f32, 4.0f32]))
    print(scale([1.0, 2.0], [3.0, 4.0], 2)[1])
    print(sum([1u8, 2u8], [1, 1, 0]))
    print(first([5i64]))
}
"""


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class ElementChecks(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def write(self, name: str, text: str) -> str:
        path = os.path.join(self.tmp.name, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        return path

    def build(self, path: str, *flags: str) -> str:
        exe = path[:-3]
        built = subprocess.run([selfhost_tool("main"), "build", path, "-o", exe, "--stdlib", STDLIB_ROOT, *flags],
                               capture_output=True, text=True)
        self.assertEqual(built.returncode, 0, built.stderr)
        return exe

    def test_out_of_bounds_traps_everywhere(self):
        p = program()
        path = self.write("elements.my", p.text())
        exe = self.build(path)
        for name, i, error in runs(p):
            with self.subTest(name, index=i):
                ran = subprocess.run([selfhost_tool("main"), "interp", path, name, str(i)], capture_output=True, text=True)
                native = subprocess.run([exe, name, str(i)], capture_output=True, text=True)
                self.assertEqual((native.stdout, native.returncode), (ran.stdout, ran.returncode), native.stderr)
                if not error:
                    self.assertEqual((native.stderr, ran.returncode), ("", 0), ran.stderr)
                    self.assertNotEqual(ran.stdout, "")
                    continue
                self.assertEqual(ran.returncode, 1, ran.stderr)
                for err in (native.stderr, ran.stderr):
                    lines = err.splitlines()
                    self.assertEqual(lines[0], "runtime error: " + error)
                    self.assertRegex(lines[1], rf"^  --> .*elements\.my:{p.cases[name][0]}$")

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_other_builds_trap_the_same(self):
        # -g keeps every value in the frame; a checked build adds its own
        # traps after the function
        p = program()
        path = self.write("elements.my", p.text())
        picked = [r for r in runs(p) if r[0] in ("read_float32", "write_Three", "add_uint8", "loop_float64", "far_int64",
                                                 "by_uint32", "string_loop", "crowded", "offset_float32", "shift_Three")]
        for flag in ("-g", "--checked"):
            exe = self.build(path, flag)
            for name, i, error in picked:
                with self.subTest(flag, name=name, index=i):
                    native = subprocess.run([exe, name, str(i)], capture_output=True, text=True)
                    if not error:
                        self.assertEqual((native.stderr, native.returncode), ("", 0))
                        continue
                    lines = native.stderr.splitlines()
                    self.assertEqual(lines[0], "runtime error: " + error)
                    self.assertRegex(lines[1], rf"^  --> .*elements\.my:{p.cases[name][0]}$")

    def function(self, name: str) -> tuple[str, str]:
        """The x86-64 code of `name` in _LOOPS: up to its `ret`, and after it."""
        asm = subprocess.run([selfhost_tool("gen_main"), self.write("loops.my", _LOOPS), STDLIB_ROOT],
                             capture_output=True, text=True, check=True).stdout
        m = re.search(rf"^myla_{name}:\n(.*?\n\tret\n)(.*?)(?=^myla_[\w.$]+:|\Z)", asm, re.S | re.M)
        if not m:
            raise AssertionError(f"no function {name}")
        return m.group(1), m.group(2)

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_the_check_compares_with_memory_and_traps_out_of_line(self):
        for name in ("dot", "narrow", "scale", "sum"):
            with self.subTest(name):
                body, after = self.function(name)
                self.assertNotIn("__trap_lindex", body)
                self.assertRegex(body, r"\tcmpq \(%r\w+\), %r\w+\n\tjae \.L", body)
                self.assertRegex(after, r"\tmovq \(%r\w+\), %rdx\n\tmovslq %\w+, %rsi\n\tleaq \.L\w+\(%rip\), %rdi\n"
                                 r"\tcall __trap_lindex\n", after)

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_an_element_is_reached_by_one_addressing_mode(self):
        body, _ = self.function("dot")
        self.assertNotIn("%rax,", body)
        self.assertRegex(body, r"\tmov(sd|q) 16\(%r\w+,%r\w+,8\), (%xmm\d+)\n\tcmpq [^\n]*\n\tjae [^\n]*\n"
                         r"\tmulsd 16\(%r\w+,%r\w+,8\), \2\n\taddsd \2, (%xmm\d+)\n", body)
        body, _ = self.function("scale")
        self.assertRegex(body, r"\tmovq %xmm\d+, 16\(%r\w+,%r\w+,8\)\n", body)
        body, _ = self.function("sum")
        self.assertRegex(body, r"movzbl 16\(%r\w+,%r\w+,1\)", body)

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_a_constant_index_is_part_of_the_address(self):
        body, after = self.function("first")
        self.assertRegex(body, r"\tcmpq \$0, \((%r\w+)\)\n\tjbe [^\n]*\n\tmovq 16\(\1\), %rax\n", body)
        self.assertIn("\tmovq $0, %rsi\n", after)


if __name__ == "__main__":
    unittest.main()
