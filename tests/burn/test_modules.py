"""Burn tests for the module system (v0.5.1): a committed multi-file example is
linked, type-checked, and run through both the interpreter and the native
compiler, which must agree (the core parity guarantee, extended to modules).

The interpreter is the self-hosted one (`myla interp`); the native output is also
compared with the retired Python interpreter's recorded answer (MYLA-219)."""
import os
import shutil
import tempfile
import unittest

from ._native import (
    CAN_BUILD_NATIVE,
    EXE,
    SKIP_REASON,
    build_and_run_checker,
    check_file,
    interpret_checker,
    linux_only,
    ON_WINDOWS,
    run_file_both_now,
    selfhost_run,
    write_program,
)

MODULES_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), os.pardir, os.pardir,
                 "examples", "modules")
)

EXPECTED = "7\ndone!\n7\n"


def _check_entry(entry: str):
    return check_file(os.path.join(MODULES_DIR, entry))


class TestModuleExample(unittest.TestCase):
    def test_interpreter(self):
        out, err, code = selfhost_run(os.path.join(MODULES_DIR, "main.my"))
        self.assertEqual((err, code), ("", 0))
        self.assertEqual(out, EXPECTED)

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_native_matches_interpreter(self):
        program = _check_entry("main.my")
        native_out, code = build_and_run_checker(program)
        self.assertEqual(code, 0)
        self.assertEqual(native_out, EXPECTED)
        self.assertEqual(interpret_checker(program), native_out)


# Two modules, each deriving `Eq` for a type declared at the same line and
# column: each keeps its `Eq` (MYLA-364; the checker told derived types
# apart by their position, so one of them lost it).
SAME_PLACE_DUP = (
    "// the same line as main.my's derive\n"
    "#derive(Eq)\npub enum E { A, B }\n"
    "pub fun is_a(e: E) -> bool { return e == E.A }\n"
)
SAME_PLACE_MAIN = (
    "import .dup as dup\n"
    "#derive(Eq)\npub enum E { A, B }\n"
    "pub fun is_a(e: E) -> bool { return e == E.A }\n"
    "fun main() {\n    print(is_a(E.B))\n    print(dup.is_a(dup.E.A))\n}\n"
)


class TestDerivesAtTheSamePlace(unittest.TestCase):
    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_both_keep_their_eq(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_program(tmp, SAME_PLACE_DUP, "dup.my")
            path = write_program(tmp, SAME_PLACE_MAIN)
            self.assertEqual(run_file_both_now(path), ("false\ntrue\n", "", 0))


# A bound names a module's trait as a type names its type (MYLA-398, D170):
# `T: shapes.Area`, a generic one with its arguments, `P: shapes.Pair<T>`, a
# trait function's, `T: shapes.Zero`, and std.data.json's `T: json.ToJson`.
BOUND_SHAPES = (
    "pub trait Area {\n    fun area(self) -> int\n}\n"
    "pub trait Pair<T> {\n    fun first(self) -> T\n}\n"
    "pub trait Zero {\n    fun zero() -> Self\n}\n"
    "pub struct Sq {\n    side: int,\n}\n"
    "impl Area for Sq {\n    fun area(self) -> int { return self.side * self.side }\n}\n"
    "impl Zero for Sq {\n    fun zero() -> Sq { return Sq { side: 0 } }\n}\n"
)
BOUND_MAIN = (
    "import .shapes as shapes\n"
    "import std.data.json as json\n"
    "from .shapes import Sq\n"
    "struct Two {\n    a: str,\n    b: str,\n}\n"
    "impl shapes.Pair<str> for Two {\n    fun first(self) -> str { return self.a }\n}\n"
    "#derive(Eq, Json)\nstruct Pt {\n    x: int,\n}\n"
    "fun total<T: shapes.Area>(xs: [T]) -> int {\n    var n = 0\n    for x in xs { n += x.area() }\n    return n\n}\n"
    "fun head<P: shapes.Pair<T>, T>(p: P) -> T {\n    return p.first()\n}\n"
    "fun none<T: shapes.Zero + shapes.Area>() -> int {\n    return T.zero().area()\n}\n"
    "fun show<T: json.ToJson + Eq>(v: T, w: T) -> str {\n"
    "    if v == w { return json.encode(v) }\n    return \"-\"\n}\n"
    "fun main() {\n"
    "    print(total([Sq { side: 2 }, Sq { side: 3 }]))\n"
    "    print(head(Two { a: \"x\", b: \"y\" }))\n"
    "    print(none<Sq>())\n"
    "    print(show(Pt { x: 4 }, Pt { x: 4 }))\n"
    "}\n"
)


class TestBoundsNameAModulesTrait(unittest.TestCase):
    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_both_run_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_program(tmp, BOUND_SHAPES, "shapes.my")
            path = write_program(tmp, BOUND_MAIN)
            self.assertEqual(run_file_both_now(path), ('13\nx\n0\n{"x":4}\n', "", 0))


class TestModuleIdCollision(unittest.TestCase):
    def test_it_is_reported_at_the_import(self):
        # `proj/up/a.my` and `a.my` above the project root are both `up$a`:
        # the error is at the import that loads the second (MYLA-418; it
        # had no position)
        import subprocess
        from ._tools import STDLIB_ROOT, selfhost_tool
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "proj", "up"))
            write_program(tmp, "pub fun g() -> int {\n    return 1\n}\n", "a.my")
            write_program(os.path.join(tmp, "proj", "up"), "pub fun f() -> int {\n    return 2\n}\n", "a.my")
            write_program(os.path.join(tmp, "proj"),
                          "from .up.a import f\nfrom ..a import g\n\nfun main() {\n    print(f() + g())\n}\n")
            # (the path as the error names it, so spelt with `/` on Windows too, MYLA-926)
            proc = subprocess.run([selfhost_tool("main"), "check", "proj/main.my",
                                   "--stdlib", STDLIB_ROOT], capture_output=True, text=True, cwd=tmp)
            self.assertEqual(proc.returncode, 1)
            self.assertTrue(proc.stderr.startswith(
                "module error: module id collision 'up$a' between proj/up/a.my and a.my\n"
                "  --> proj/main.my:2:6\n"), proc.stderr)


class TestModuleIdsFollowTheResolvedPath(unittest.TestCase):
    def test_the_same_program_from_two_working_directories(self):
        # R8-4 (MYLA-1104): `..a.x` from the entry's own directory took the
        # id `a$x`, its path's without the `..`, and collided with `.a.x`
        # (and `..std.process` passed for the program's own root `std/`,
        # D255), while from the directory above both ran. The id now comes
        # from the path as resolved, the same from every working directory
        import subprocess
        from ._tools import STDLIB_ROOT, selfhost_tool
        main = ("import ..a.x as outer\nimport .a.x as inner\nfrom ..std.process import exit\n\n"
                "fun main() {\n    print(outer.who())\n    print(inner.who())\n    exit(3)\n}\n")
        with tempfile.TemporaryDirectory() as tmp:
            idt = os.path.join(tmp, "idt")
            for d in ("a", "std", os.path.join("sub", "a")):
                os.makedirs(os.path.join(idt, d))
            write_program(os.path.join(idt, "a"), 'pub fun who() -> str {\n    return "outer"\n}\n', "x.my")
            write_program(os.path.join(idt, "sub", "a"), 'pub fun who() -> str {\n    return "inner"\n}\n', "x.my")
            write_program(os.path.join(idt, "std"), "pub fun exit(code: int) {\n    print(code)\n}\n", "process.my")
            write_program(os.path.join(idt, "sub"), main)
            for cwd, path in ((tmp, os.path.join("idt", "sub", "main.my")), (os.path.join(idt, "sub"), "main.my")):
                with self.subTest(cwd=cwd):
                    proc = subprocess.run([selfhost_tool("main"), "interp", path, "--stdlib", STDLIB_ROOT],
                                          capture_output=True, text=True, cwd=cwd)
                    self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("outer\ninner\n3\n", "", 0))
                    if CAN_BUILD_NATIVE:
                        exe = os.path.join(tmp, "prog" + EXE)
                        proc = subprocess.run([selfhost_tool("main"), "build", path, "-o", exe, "--stdlib",
                                               STDLIB_ROOT], capture_output=True, text=True, cwd=cwd)
                        self.assertEqual((proc.stderr, proc.returncode), ("", 0))
                        proc = subprocess.run([exe], capture_output=True, text=True)
                        self.assertEqual((proc.stdout, proc.returncode), ("outer\ninner\n3\n", 0))


# D257 (MYLA-790): any module may implement any trait for any type, an
# operator's included: `extra` gives `geo.V` a `Neg`, and the entry a
# `Mul<str, str>` beside geo's own `Mul<int>`
IMPLS_GEO = 'pub struct V {\n    x: int,\n}\n\nimpl Mul<int> for V {\n    fun mul(self, k: int) -> V {\n        return V { x: self.x * k }\n    }\n}\n'
IMPLS_EXTRA = 'from .geo import V\n\n// any module may implement any trait for any type (D257)\nimpl Neg<int> for V {\n    fun neg(self) -> int {\n        return -self.x\n    }\n}\n\npub fun twice(n: int) -> int {\n    return -(V { x: n * 2 })\n}\n'
IMPLS_MAIN = 'from .geo import V\nfrom .extra import twice\n\n// any module may implement any trait for any type (D257): the type\'s own\n// `Mul<int>` beside this one\nimpl Mul<str, str> for V {\n    fun mul(self, k: str) -> str {\n        return f"{self.x}{k}"\n    }\n}\n\nfun main() {\n    print((V { x: 2 } * 3).x)\n    print(V { x: 2 } * "a")\n    print(twice(1))\n}\n'


class TestImplsAcrossModules(unittest.TestCase):
    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_any_module_may_implement_a_trait(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_program(tmp, IMPLS_GEO, "geo.my")
            write_program(tmp, IMPLS_EXTRA, "extra.my")
            path = write_program(tmp, IMPLS_MAIN)
            self.assertEqual(run_file_both_now(path), ("6\n2a\n-2\n", "", 0))

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_a_type_named_like_a_prelude_trait_implements_it(self):
        # MYLA-953: `impl Format for Format` (std.image.imageio's enum) and a bound
        # `T: Format` in that module named the module's enum, not the
        # prelude's trait, once the module was imported: `unknown trait
        # 'kinds.Format'`
        kinds = ('pub enum Format {\n    A\n    B\n}\n\nimpl Format for Format {\n'
                 '    fun format(self, spec: str) -> str {\n        return match self {\n'
                 '            A => "a"\n            B => "b"\n        }\n    }\n}\n\n'
                 'pub fun show<T: Format>(x: T) -> str {\n    return f"<{x}>"\n}\n')
        main = ('import .kinds as kinds\nfrom .kinds import Format, show\n\n'
                'fun main() {\n    print(Format.A)\n    print(show(kinds.Format.B))\n    print(show(3))\n}\n')
        with tempfile.TemporaryDirectory() as tmp:
            write_program(tmp, kinds, "kinds.my")
            path = write_program(tmp, main)
            self.assertEqual(run_file_both_now(path), ("a\n<b>\n<3>\n", "", 0))

    def test_two_impls_with_the_same_arguments_are_both_named(self):
        # wherever they are: the error at one, a note naming the other, by
        # its file when it is another's, by its module when it is the
        # library's; the error is at the program's impl, not the library's
        import subprocess
        from ._tools import STDLIB_ROOT, selfhost_tool
        again = IMPLS_MAIN.replace("impl Mul<str, str> for V {\n    fun mul(self, k: str) -> str {\n        return f\"{self.x}{k}\"",
                                   "impl Mul<int> for V {\n    fun mul(self, k: int) -> V {\n        return self")
        self.assertNotEqual(again, IMPLS_MAIN)
        vec = ("from std.linalg.vector32 import Vec3\n\nimpl Mul<float32> for Vec3 {\n    fun mul(self, k: float32) -> Vec3 {\n"
               "        return self\n    }\n}\n\nfun main() {\n}\n")
        for main, want in (
            (again, "type error: duplicate impl of trait 'Mul<int32, …>' for type 'geo.V' (one per type of the right "
                    "operand or index)\n  --> geo.my:5:1\n"),
            (vec, "type error: duplicate impl of trait 'Mul<float32, …>' for type 'vector32.Vec3' (one per type of the "
                  "right operand or index)\n  --> main.my:3:1\n"),
        ):
            with self.subTest(want=want), tempfile.TemporaryDirectory() as tmp:
                write_program(tmp, IMPLS_GEO, "geo.my")
                write_program(tmp, IMPLS_EXTRA, "extra.my")
                write_program(tmp, main)
                proc = subprocess.run([selfhost_tool("main"), "check", "main.my", "--stdlib", STDLIB_ROOT],
                                      capture_output=True, text=True, cwd=tmp)
                self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                self.assertTrue(proc.stderr.startswith(want), proc.stderr)
                if main is again:
                    self.assertIn("\nnote: the other impl is at main.my:6:1\n", proc.stderr + "\n")
                else:
                    self.assertRegex(proc.stderr, r"\nnote: the other impl is std\.linalg\.vector32's, at \S*std/linalg/vector32\.my:\d+:1\n")


# The folders modules of the standard library moved into: the locales'
# (MYLA-2003), whose names lost their `locale_`, and those of MYLA-2005.
MOVED_FOLDERS = {"locale": "locale_", "image": "", "data": "", "collections": "", "linalg": ""}


class TestModulesOfTheLibraryThatMoved(unittest.TestCase):
    def test_the_old_name_of_each_gives_the_new_one(self):
        # D714: one path a module, so the old name's import is an error; a
        # module in one of the folders is in the loader's table of them
        import subprocess
        from ._tools import STDLIB_ROOT, selfhost_tool
        with tempfile.TemporaryDirectory() as tmp:
            for folder, prefix in MOVED_FOLDERS.items():
                # (a module is a file, or a folder with its parts, as std.image.jpeg)
                names = sorted(os.path.splitext(f)[0] for f in os.listdir(os.path.join(STDLIB_ROOT, "std", folder)) if f != folder + ".my")
                self.assertGreater(len(names), 5)
                for name in names:
                    with self.subTest(module=name, folder=folder):
                        for path, want in ((f"std.{prefix}{name}", f"module error: cannot import 'std.{prefix}{name}': the module "
                                                                   f"is now 'std.{folder}.{name}'\n  --> main.my:1:8\n"),
                                           (f"std.{folder}.{name}", "")):
                            write_program(tmp, f"import {path} as m\n\nfun main() {{\n}}\n")
                            proc = subprocess.run([selfhost_tool("main"), "check", "main.my", "--stdlib", STDLIB_ROOT],
                                                  capture_output=True, text=True, cwd=tmp)
                            self.assertEqual(proc.returncode, 1 if want else 0, proc.stderr)
                            self.assertTrue(proc.stderr.startswith(want) and (want or not proc.stderr), proc.stderr)
                            self.assertEqual("myla i18n gen" in proc.stderr, bool(want) and folder == "locale", proc.stderr)

    def test_a_library_without_the_folders_keeps_the_plain_error(self):
        import subprocess
        from ._tools import STDLIB_ROOT, selfhost_tool
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(os.path.join(STDLIB_ROOT, "std"), os.path.join(tmp, "lib", "std"))
            os.remove(os.path.join(tmp, "lib", "std", "image", "qoi.my"))
            write_program(tmp, "import std.qoi as qoi\n\nfun main() {\n}\n")
            proc = subprocess.run([selfhost_tool("main"), "check", "main.my", "--stdlib", "lib"], capture_output=True, text=True, cwd=tmp)
            self.assertEqual(proc.returncode, 1)
            self.assertTrue(proc.stderr.startswith("module error: cannot resolve import 'std.qoi'\n"), proc.stderr)


class TestAModuleHasOnePath(unittest.TestCase):
    def test_a_folder_s_root_module_by_its_longer_path(self):
        # D987 (MYLA-2171): the library's, a package's, the program's own,
        # relative too, from the entry and from a module
        import subprocess
        from ._tools import STDLIB_ROOT, selfhost_tool
        root = "pub fun one() -> int {\n    return 1\n}\n"
        cases = {"std.image.image": "std.image", "std.window.window": "std.window", "ui.ui": "ui", "geo.geo": "geo", "geo.bits.bits": "geo.bits",
                 "shapes.shapes": "shapes", ".shapes.shapes": ".shapes"}
        with tempfile.TemporaryDirectory() as tmp:
            for path in ("geo_package/geo.my", "geo_package/bits/bits.my", "shapes/shapes.my", "deep/deep/deep.my"):
                os.makedirs(os.path.join(tmp, os.path.dirname(path)), exist_ok=True)
                write_program(tmp, root, path)
            def check(line: str, entry: str = "main.my") -> tuple[str, int]:
                write_program(tmp, line + "\n\nfun main() {\n}\n", entry)
                proc = subprocess.run([selfhost_tool("main"), "check", "main.my", "--stdlib", STDLIB_ROOT, "--package", "geo=geo_package"],
                                      capture_output=True, text=True, cwd=tmp)
                return proc.stderr, proc.returncode
            for path, short in cases.items():
                with self.subTest(path=path):
                    err, status = check(f"import {path} as m")
                    self.assertEqual((err.split("\n\n")[0].split("\n   |")[0].split("\n  |")[0], status),
                                     (f"module error: cannot import '{path}': the module's path is '{short}'\n  --> main.my:1:8", 1))
                    self.assertEqual(check(f"import {short} as m"), ("", 0))
            self.assertEqual(check("import deep.deep as m"), ("", 0))      # `deep/deep/deep.my`: its only path
            # a module's import, not only the entry's
            write_program(tmp, "from .shapes.shapes import one\n" + root, "part.my")
            err, status = check("import .part as part")
            self.assertTrue(err.startswith("module error: cannot import '.shapes.shapes': the module's path is '.shapes'\n  --> part.my:1:6"), err)


class TestARootStdFolderIsRefused(unittest.TestCase):
    def test_it_is_reported_at_the_import(self):
        # D255 (MYLA-790, MYLA-584): a program's own `std/` folder (or
        # `std.my`) at its root would be named as the library's modules
        # are, `std$process`, and got their privileges: an empty `exit` of
        # its `std/process.my` passed for one that never returns, and its
        # `std/fmt.my` collided with std.fmt in a build. The loader refuses
        # it at the import, for every command; a `std/` below the root is
        # any folder
        import subprocess
        from ._tools import STDLIB_ROOT, selfhost_tool
        cases = (
            ("std/process.my", "pub fun exit(code: int) { }\n",
             "from .std.process import exit\nfun f(n: int) -> str {\n    if n > 0 { return \"pos\" }\n    exit(1)\n}\n"
             "fun main() {\n    print(f(0))\n}\n", ".std.process"),
            ("std/task.my", "pub fun cancel(x: int) -> int {\n    return x + 1\n}\n",
             "from .std.task import cancel\nfun main() {\n    print(cancel(1))\n}\n", ".std.task"),
            ("std/fmt.my", "pub fun fmt_int(a: int) -> int {\n    return a + 1\n}\n",
             "from .std.fmt import fmt_int\nfun main() {\n    let a = 5\n    print(f\"{a:>4}|{fmt_int(a)}\")\n}\n", ".std.fmt"),
            ("std.my", "pub fun one() -> int {\n    return 1\n}\n",
             "from .std import one\nfun main() {\n    print(one())\n}\n", ".std"),
            # its `std/rt.my` checked and ran, and every build failed with
            # `module id collision` (the review of 2026-11-17, MYLA-793)
            ("std/rt.my", "pub fun rt_one() -> int {\n    return 1\n}\n",
             "from .std.rt import rt_one\nfun main() {\n    print(rt_one())\n}\n", ".std.rt"),
        )
        for module, text, main, dotted in cases:
            for cmd in ("check", "interp", "run", "build"):
                with self.subTest(module=module, cmd=cmd), tempfile.TemporaryDirectory() as tmp:
                    os.makedirs(os.path.join(tmp, "std"))
                    write_program(tmp, text, module)
                    write_program(tmp, main)
                    argv = [selfhost_tool("main"), cmd, "main.my", "--stdlib", STDLIB_ROOT]
                    if cmd == "build":
                        argv += ["-o", "prog"]
                    proc = subprocess.run(argv, capture_output=True, text=True, cwd=tmp)
                    self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                    self.assertTrue(proc.stderr.startswith(
                        f"module error: cannot import '{dotted}': a folder or file named 'std' at the program's "
                        "root is refused, as 'std' is the standard library (rename it)\n"
                        "  --> main.my:1:6\n"), proc.stderr)
        # below the root, `std` is a folder like any other
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "sub", "std"))
            write_program(os.path.join(tmp, "sub", "std"), "pub fun exit(code: int) { }\n", "process.my")
            write_program(tmp, "from .sub.std.process import exit\nfun main() {\n    exit(1)\n    print(2)\n}\n")
            proc = subprocess.run([selfhost_tool("main"), "interp", "main.my", "--stdlib", STDLIB_ROOT],
                                  capture_output=True, text=True, cwd=tmp)
            self.assertEqual((proc.returncode, proc.stdout), (0, "2\n"), proc.stderr)
        # and a `sub/std/rt.my` is built as any module
        if CAN_BUILD_NATIVE:
            with tempfile.TemporaryDirectory() as tmp:
                os.makedirs(os.path.join(tmp, "sub", "std"))
                write_program(os.path.join(tmp, "sub", "std"), "pub fun rt_one() -> int {\n    return 1\n}\n", "rt.my")
                write_program(tmp, "from .sub.std.rt import rt_one\nfun main() {\n    print(rt_one())\n}\n")
                proc = subprocess.run([selfhost_tool("main"), "build", "main.my", "-o", "prog" + EXE, "--stdlib",
                                       STDLIB_ROOT], capture_output=True, text=True, cwd=tmp)
                self.assertEqual((proc.returncode, proc.stderr), (0, ""))
                proc = subprocess.run([os.path.join(tmp, "prog" + EXE)], capture_output=True, text=True)
                self.assertEqual(proc.stdout, "1\n")


@linux_only("'<' and '>' aren't allowed in Windows file names")
class TestAProgramInADirectoryNamedAsTheCarriedLibrary(unittest.TestCase):
    def test_it_is_the_programs(self):
        # the review of 2026-11-17 (MYLA-793): `myla check '<myla>/main.my'`
        # took the program's `<myla>/std/helper.my` for the carried
        # library's (`<myla>` is its root's name), read it lazily and didn't
        # refuse it (D255): `ok`, as `cd '<myla>' && myla check main.my` isn't
        import subprocess
        from ._tools import selfhost_tool
        helper = "pub fun ok() -> int {\n    return 1\n}\n\npub fun broken() -> int {\n    return \"not an int\"\n}\n"
        for d, want in (("std", "module error: cannot import '.std.helper': a folder or file named 'std'"),
                        ("sub/std", "type error: return type mismatch: expected 'int32', found 'str'")):
            with self.subTest(dir=d), tempfile.TemporaryDirectory() as tmp:
                os.makedirs(os.path.join(tmp, "<myla>", d))
                write_program(os.path.join(tmp, "<myla>", d), helper, "helper.my")
                write_program(os.path.join(tmp, "<myla>"), f"from .{d.replace('/', '.')}.helper import ok\n\nfun main() {{\n    print(ok())\n}}\n")
                for cwd, path in ((tmp, "<myla>/main.my"), (os.path.join(tmp, "<myla>"), "main.my")):
                    proc = subprocess.run([selfhost_tool("main"), "check", path], capture_output=True, text=True, cwd=cwd)
                    self.assertEqual(proc.returncode, 1, (cwd, proc.stdout))
                    self.assertTrue(proc.stderr.startswith(want), proc.stderr)


class TestALibraryRootThroughASymlink(unittest.TestCase):
    def test_its_module_is_the_roots(self):
        # the review of 2026-11-17 (MYLA-793): a module of the library named
        # through one spelling of its root and `--stdlib` through another (a
        # symbolic link) was a program's module beside the library's, its
        # impls twice: 18 duplicate methods for std.option
        import subprocess
        from ._tools import STDLIB_ROOT, selfhost_tool
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(STDLIB_ROOT, os.path.join(tmp, "libcopy"))
            try:
                os.symlink("libcopy", os.path.join(tmp, "liblink"), target_is_directory=True)
            except OSError as err:
                if not ON_WINDOWS:
                    raise
                self.skipTest(f"Windows makes no symbolic link without the privilege: {err}")   # (MYLA-926)
            for entry, root in (("libcopy", "liblink"), ("liblink", "libcopy"), (os.path.join(tmp, "libcopy"), "liblink")):
                with self.subTest(entry=entry, root=root):
                    proc = subprocess.run([selfhost_tool("main"), "test", f"{entry}/std/option.my", "--stdlib", root],
                                          capture_output=True, text=True, cwd=tmp)
                    self.assertEqual(proc.returncode, 0, proc.stdout[-500:] + proc.stderr[-500:])
                    self.assertRegex(proc.stdout, r"\n(\d+)/\1 passed\.\n$")
                    proc = subprocess.run([selfhost_tool("main"), "check", f"{entry}/std/fs.my", "--stdlib", root],
                                          capture_output=True, text=True, cwd=tmp)
                    self.assertEqual((proc.stdout, proc.stderr), ("ok\n", ""))


# Only the entry file's entry point is the program's: an imported module's
# `#main` function is an ordinary function there, as its `#test` cases are
# skipped (MYLA-1191, D362; MYLA-360). It was taken for the program's own
# entry point, so the importer's `main` was "both a '#main' function and a
# function named 'main'".
ENTRY_LIB = (
    "pub fun twice(x: int) -> int {\n    return 2 * x\n}\n\n"
    "#test(1)[2]\npub fun once(x: int) -> int {\n    return x\n}\n\n"
    "#main\npub fun go() {\n    print(twice(1))\n}\n"
)
ENTRY_LIB_MAIN = (
    "pub fun three() -> int {\n    return 3\n}\n\n"
    "fun main() {\n    print(\"the library's main\")\n}\n"
)


class TestAnImportedModulesEntryPoint(unittest.TestCase):
    def run_both(self, files: dict[str, str]) -> tuple[str, str, int]:
        with tempfile.TemporaryDirectory() as tmp:
            for name, text in files.items():
                write_program(tmp, text, name)
            return run_file_both_now(os.path.join(tmp, "main.my"))

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_a_main_beside_an_imported_main_attribute(self):
        main = "from .lib import twice\n\nfun main() {\n    print(twice(2))\n}\n"
        self.assertEqual(self.run_both({"lib.my": ENTRY_LIB, "main.my": main}), ("4\n", "", 0))

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_a_main_attribute_beside_an_imported_one(self):
        # the imported one is an ordinary function, which the entry may call
        main = "from .lib import twice, go\n\n#main\nfun start() {\n    print(twice(3))\n    go()\n}\n"
        self.assertEqual(self.run_both({"lib.my": ENTRY_LIB, "main.my": main}), ("6\n2\n", "", 0))

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_a_main_attribute_beside_an_imported_main(self):
        main = "import .lib as lib\n\n#main\nfun start() {\n    print(lib.three())\n}\n"
        self.assertEqual(self.run_both({"lib.my": ENTRY_LIB_MAIN, "main.my": main}), ("3\n", "", 0))

    def test_an_imported_entry_point_is_not_the_program_s(self):
        # a file without an entry point of its own has none
        import subprocess
        from ._tools import STDLIB_ROOT, selfhost_tool
        with tempfile.TemporaryDirectory() as tmp:
            write_program(tmp, ENTRY_LIB, "lib.my")
            path = write_program(tmp, "from .lib import twice\n\nfun four() -> int {\n    return twice(2)\n}\n")
            for command in ("interp", "build"):
                with self.subTest(command=command):
                    argv = [selfhost_tool("main"), command, path, "--stdlib", STDLIB_ROOT]
                    if command == "build":
                        argv += ["-o", os.path.join(tmp, "prog")]
                    proc = subprocess.run(argv, capture_output=True, text=True)
                    self.assertNotIn("2\n", proc.stdout)
                    self.assertNotEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_myla_test_of_the_importer(self):
        import subprocess
        from ._tools import STDLIB_ROOT, selfhost_tool
        main = "from .lib import twice\n\n#test(2)[4]\nfun dbl(n: int) -> int {\n    return twice(n)\n}\n\nfun main() {\n    print(dbl(2))\n}\n"
        flags = [[], ["--native"]] if CAN_BUILD_NATIVE else [[]]
        with tempfile.TemporaryDirectory() as tmp:
            write_program(tmp, ENTRY_LIB, "lib.my")
            path = write_program(tmp, main)
            for extra in flags:
                with self.subTest(flags=extra):
                    proc = subprocess.run([selfhost_tool("main"), "test", path, *extra, "--stdlib", STDLIB_ROOT],
                                          capture_output=True, text=True)
                    self.assertEqual((proc.stdout, proc.stderr, proc.returncode),
                                     ("PASS  dbl #1\n\n1/1 passed.\n", "", 0))


if __name__ == "__main__":
    unittest.main()
