"""How large a few programs' binaries are (MYLA-1737): a feature every lib/ui
program carries costs each of them its share: the automation server, the AT-SPI
bridge, the browser's mirror and std.i18n made the to-do list 0.8 MB larger
in two rounds before anybody looked (MYLA-1705).

The bounds are the sizes measured, plus five percent. A program past its
bound: see what came with

    python3 scripts/size_report.py examples/ui_todo.my --target <target>
    python3 scripts/size_report.py examples/ui_todo.my --without '<regex>'

and first ask whether it must be there (docs/Architecture/Binary-size.md: what
a binary carries). Where it must, raise the bound on purpose: the new size
and what it is for in SIZES, in the commit that adds it. A change that makes
programs smaller lowers them, so that they keep guarding.

A build is the same bytes each time, so nothing here depends on the machine
but its assembler and linker, a matter of a few bytes."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from ._native import HOST_TARGET, shown
from ._tools import STDLIB_ROOT, native_compiler, selfhost_tool

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))
HELLO = 'fun main() {\n    print("hello")\n}\n'
I18N = "examples/i18n_cli/src/main.my"
TODO = "examples/ui_todo.my"

# (program, target): bytes, as `myla build` writes it (2026-12-22, MYLA-1731
# to MYLA-1735, and without the functions' names, MYLA-1738; the to-do list's with Myla Mono as the font a UI program
# carries, MYLA-1762: four faces, 518 KB deflated, where Fira Code's two were
# 203 KB, and std.compress's inflate; the to-do list and i18n_cli again with
# French, Italian and Vietnamese, and Switzerland's French and Italian,
# MYLA-1831, MYLA-1833: 63 KB of words and numbers in every program with a
# window, 61 KB in i18n_cli)
SIZES = {
    ("hello", "x86_64-linux"): 18_208,
    ("hello", "wasm32-wasi"): 15_365,
    (I18N, "x86_64-linux"): 295_272,
    (I18N, "wasm32-wasi"): 374_991,
    # 108 and 187 KB of them input methods (MYLA-1870): the client of IBus,
    # dead keys and the compose key (std.window.keys), the composition in
    # fields and editors; the rest since the measurement before is lib/ui's
    # animation (MYLA-1850), and 32 to 75 KB on each target a title bar of the
    # program's own (MYLA-1430, MYLA-1431): what a window without the system's
    # frame is asked and says, its edges and buttons in the events; on Linux
    # 156 and 279 KB Wayland (MYLA-1940): the protocol, the keymap's reader and
    # the symbols' names, the title bar where a compositor draws none; 45 to
    # 81 KB what a form, a list and a drag lacked (2026-12-23, MYLA-1220 to
    # MYLA-1378, MYLA-1716): Enter and the focus heard, the close button
    # asked, Tab into rows not built, grids of cells, baselines, long menus
    (TODO, "x86_64-linux"): 3_339_648,
    # (5,410,448 before temporaries had registers, MYLA-1021)
    # 36 KB on each target the fonts found for missing characters, a text's
    # weight and a theme's families (MYLA-1649, MYLA-1412, MYLA-1415), 21 KB
    # lists in sections, letters typed on a list and the disclosure (MYLA-1356,
    # MYLA-1444, MYLA-1445, MYLA-1490); the rest since the measurement before
    # is the menus, Markdown and local time of the same round (2026-12-31;
    # all four targets measured again at its end, 2027-01-01)
    (TODO, "aarch64-linux"): 3_192_608,
    # 71 KB of it the UI Automation bridge (MYLA-1591): ui.uia 53 KB,
    # std.window.com 6 KB, the runtime's stubs 1 KB, what they use of std
    (TODO, "x86_64-windows"): 2_844_160,
    # (3,519,998 before functions had nested loops and locals, MYLA-2296)
    (TODO, "wasm32-wasi"): 2_976_640,
}
MARGIN = 1.05
TOOLS = {"x86_64-linux": ("as", "ld"), "aarch64-linux": ("clang", "ld.lld"), "wasm32-wasi": ("clang", "wasm-ld"),
         "x86_64-windows": ("clang", "llvm-dlltool", "lld-link")}


class BinarySize(unittest.TestCase):
    def test_programs_stay_within_their_bounds(self) -> None:
        myla = selfhost_tool("main")
        with tempfile.TemporaryDirectory() as tmp:
            hello = os.path.join(tmp, "hello.my")
            with open(hello, "w", encoding="utf-8") as fh:
                fh.write(HELLO)
            for (program, target), size in SIZES.items():
                with self.subTest(program=program, target=target):
                    missing = [t for t in TOOLS[target] if not shutil.which(t)]
                    if missing:
                        self.skipTest(f"building for {target} needs {', '.join(missing)}")
                    src = hello if program == "hello" else os.path.join(_REPO, program)
                    out = os.path.join(tmp, "out")
                    proc = subprocess.run([myla, "build", src, "-o", out, "--target", target, "--stdlib", STDLIB_ROOT],
                                          capture_output=True, text=True, cwd=_REPO)
                    self.assertEqual(proc.returncode, 0, proc.stderr)
                    n = os.path.getsize(out)
                    self.assertLessEqual(n, int(size * MARGIN), f"{program} for {target} is {n:,} bytes, {n - size:+,} "
                                         f"over what was measured ({size:,}): what came with is what "
                                         "scripts/size_report.py says (see this test's docstring)")


class Names(unittest.TestCase):
    """The names of a program's functions are in it only on request (D518,
    MYLA-1738): `--symbols` or, where there is one, `-g`."""

    SOURCE = 'fun quite_a_name(n: int) -> int {\n    if n < 2 { return n }\n    return quite_a_name(n - 1) + quite_a_name(n - 2)\n}\nfun main() {\n    print(quite_a_name(9))\n    panic("on purpose")\n}\n'

    def test_names_on_request(self) -> None:
        myla = selfhost_tool("main")
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "prog.my")
            with open(src, "w", encoding="utf-8") as fh:
                fh.write(self.SOURCE)
            for target, tools in TOOLS.items():
                if any(not shutil.which(t) for t in tools):
                    continue
                with self.subTest(target=target):
                    def build(*flags: str) -> bytes:
                        out = os.path.join(tmp, "out")
                        proc = subprocess.run([myla, "build", src, "-o", out, "--target", target, "--stdlib", STDLIB_ROOT, *flags],
                                              capture_output=True, text=True, cwd=tmp)
                        self.assertEqual((proc.returncode, proc.stderr), (0, ""))
                        with open(out, "rb") as fh:
                            return fh.read()
                    def says_name(exe: bytes) -> bool:
                        return b"quite_a_name" in exe
                    plain, named = build(), build("--symbols")
                    self.assertEqual((says_name(plain), says_name(named)), (False, True))
                    self.assertLess(len(plain), len(named))
                    if target.startswith("x86_64"):
                        both = build("-g")
                        self.assertTrue(says_name(both))
                        self.assertTrue(both == build("--symbols", "-g") == build("-g", "--symbols"), "-g has the names")
                    if target != HOST_TARGET:
                        continue
                    # a runtime error's message and position don't need them
                    build()
                    ran = subprocess.run([os.path.join(tmp, "out")], capture_output=True, text=True)
                    self.assertEqual((ran.returncode, ran.stdout), (1, "34\n"))
                    self.assertEqual(ran.stderr, f"runtime error: on purpose\n  --> {shown(src)}:7:10\n")


class SizeReport(unittest.TestCase):
    """scripts/size_report.py on a program whose parts are known."""

    SOURCE = ("fun used(n: int) -> str { return f\"{n} of these\" }\n"
              "fun only_by_used(n: int) -> int { return n * 7 }\n"
              "fun outer(n: int) -> str { return used(only_by_used(n)) }\n"
              "async fun later(n: int) -> int { return n }\n"
              "#main\nasync fun main() {\n    print(outer(await later(3)))\n}\n")

    @unittest.skipUnless(all(shutil.which(t) for t in ("clang", "llvm-nm", "llvm-size", "wasm-ld")),
                         "the report needs clang, llvm-nm, llvm-size and wasm-ld")
    def test_it_adds_up_and_says_why(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(self.SOURCE)

            def report(*args: str) -> str:
                proc = subprocess.run([sys.executable, os.path.join(_REPO, "scripts", "size_report.py"), path, *args],
                                      capture_output=True, text=True, env=dict(os.environ, MYLA_COMPILER=native_compiler()))
                self.assertEqual(proc.returncode, 0, proc.stderr)
                return proc.stdout

            for target in TOOLS:
                with self.subTest(target=target):
                    head, *rest = report("--target", target).splitlines()
                    total = int(head.split("together ")[1].split(" ")[0].replace(",", ""))
                    self.assertGreater(total, 8_000)
                    # the modules' rows add up to the whole
                    rows = rest[2:rest.index("", 2)]
                    self.assertEqual(sum(int(r.split()[2].replace(",", "")) for r in rows), total)
                    self.assertTrue(any(r.endswith("  std.rt") for r in rows) and any(r.endswith("  (the program)") for r in rows), rows)
                    why = report("--target", target, "--why", "outer").splitlines()
                    self.assertTrue(why[0].startswith("_start") and why[-1].strip().startswith("outer "), why)
                    self.assertIn("(the program)", report("--target", target, "--without", "^outer$"))


if __name__ == "__main__":
    unittest.main()
