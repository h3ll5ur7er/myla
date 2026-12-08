"""Burn tests: `lib/ui`, a second library the tools carry beside `lib/std`
(MYLA-1181, D350 as proposed).

A program writes `import ui.app as app` as it writes `import std.task as
task`, with nothing to fetch: the library root's `ui/` (`--stdlib`,
MYLA_STDLIB, or the copy the tools carry). A module of `ui` has none of
std's privileges: it is read and checked whole as a program's module is,
gets the implicit method modules, and a raw-memory primitive is an error in
it. A module of `ui` reached by a relative import and by an absolute one is
one module.

`ui` is an ordinary name (the owner's decision of 2026-12-03, replacing
D350 (3)): `ui.…` is looked up as any import, the program's root first, then
its packages, then the library root, each for the whole path; a program's
own `ui/` folder, `ui.my` and a package named `ui` are allowed. A program's
module of a library module's full name is the program's, kept apart from
the library's (both can be in one program), and an error that follows from
the import says so (`RealLibrary`).

Most tests make a library of their own in a temporary directory: the
repository's `std/` copied, beside a `ui/` of three small modules
(`FIXTURE`); `RealLibrary` uses the repository's `lib/ui`. The copy the
tools carry is tested with tools built here around such a library
(`EmbeddedLibrary`), as `scripts/bootstrap.sh` builds them around `lib/`.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import unittest

from ._native import CAN_BUILD_NATIVE, EXE, SKIP_REASON, assemble, write_program
from ._tools import _REPO, STDLIB_ROOT, myla_tool, native_compiler, selfhost_tool
from ._lsp_scenarios import LspRequestHelpers, _uri

# The library's `ui/`: `view` (a type, a function that calls an implicit
# module's method, a test case), `app` (the same type by a relative and by an
# absolute import), `widgets/button` (two dots up).
FIXTURE = {
    "view.my": (
        "pub struct View { name: str, width: int }\n\n"
        "// the implicit std.str's `trim`: a module of `ui` has the implicit\n"
        "// modules, as a program's has\n"
        "#test(\"  ab \")[2]\n"
        "pub fun width_of(text: str) -> int {\n    return text.trim().len()\n}\n\n"
        "pub fun label(text: str) -> View {\n"
        "    return View { name: text.trim(), width: width_of(text) }\n}\n"
    ),
    "app.my": (
        "from .view import View\n"
        "import ui.view as view\n\n"
        "pub fun run(v: View) -> int {\n    return v.width\n}\n\n"
        "// the absolute path's `View` is the relative one's\n"
        "pub fun both() -> int {\n    let v: view.View = view.label(\" abc \")\n    return run(v)\n}\n"
    ),
    "widgets/button.my": (
        "from ..view import View, label\n\n"
        "pub fun button(text: str) -> View {\n    return label(text)\n}\n"
    ),
}

PROGRAM = (
    "import ui.app as app\n"
    "from ui.view import View, label\n"
    "import ui.widgets.button as button\n\n"
    "#test(\"hey\")[3]\n"
    "fun wide(text: str) -> int {\n    return app.run(label(text))\n}\n\n"
    "fun main() {\n"
    "    let v: View = button.button(\"ok\")\n"
    "    print(app.run(v))\n"
    "    print(app.both())\n"
    "    print(label(\" xyz\").name)\n"
    "    print(wide(\"four\"))\n"
    "}\n"
)
OUTPUT = "2\n3\nxyz\n4\n"


def make_library(root: str, ui: dict[str, str] = FIXTURE) -> str:
    """A library root under `root`: the repository's `std/` and `debug/`
    copied, and a `ui/` of the files `ui`; its path."""
    lib = os.path.join(root, "lib")
    shutil.copytree(STDLIB_ROOT, lib)
    for rel, text in ui.items():
        path = os.path.join(lib, "ui", rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
    return lib


def env_without_stdlib(**more: str) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k != "MYLA_STDLIB"}
    env.update(more)
    return env


def run_all(test: unittest.TestCase, myla: str, cwd: str, args: list[str], env: dict[str, str]) -> None:
    """`check`, `run`, `build` (and its program), and `test` of `main.my` in
    `cwd` with `args`: each as PROGRAM promises."""
    def go(*argv):
        return subprocess.run([myla, *argv, *args], capture_output=True, text=True, cwd=cwd, env=env)
    p = go("check", "main.my")
    test.assertEqual((p.stdout, p.stderr, p.returncode), ("ok\n", "", 0))
    p = go("run", "main.my")
    test.assertEqual((p.stdout, p.stderr, p.returncode), (OUTPUT, "", 0))
    if CAN_BUILD_NATIVE:
        p = go("build", "main.my", "-o", "prog" + EXE)
        test.assertEqual((p.stderr, p.returncode), ("", 0))
        p = subprocess.run([os.path.join(cwd, "prog" + EXE)], capture_output=True, text=True)
        test.assertEqual((p.stdout, p.returncode), (OUTPUT, 0))
    p = go("test", "main.my")
    test.assertEqual(p.returncode, 0, p.stdout + p.stderr)
    test.assertIn("1/1 passed.", p.stdout)


class LibraryRoot(unittest.TestCase):
    """`ui.…` with a library named by `--stdlib` and by MYLA_STDLIB."""

    @classmethod
    def setUpClass(cls) -> None:
        cls._tmp = tempfile.TemporaryDirectory(prefix="myla_ui_")
        cls.lib = make_library(cls._tmp.name)
        cls.myla = selfhost_tool("main")

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmp.cleanup()

    def program(self, text: str = PROGRAM, name: str = "main.my") -> str:
        d = tempfile.mkdtemp(prefix="myla_ui_prog_")
        self.addCleanup(shutil.rmtree, d, True)
        write_program(d, text, name)
        return d

    def myla_in(self, cwd: str, *argv: str, env: dict[str, str] | None = None):
        return subprocess.run([self.myla, *argv], capture_output=True, text=True, cwd=cwd,
                              env=env if env is not None else env_without_stdlib())

    def test_with_stdlib_and_with_the_environment(self):
        d = self.program()
        run_all(self, self.myla, d, ["--stdlib", self.lib], env_without_stdlib())
        run_all(self, self.myla, d, [], env_without_stdlib(MYLA_STDLIB=self.lib))

    def test_a_ui_module_s_own_cases(self):
        # `myla test lib/ui/view.my`: the module is its library's, its
        # relative imports and an absolute one the same modules
        # (and with neither --stdlib nor MYLA_STDLIB, the library on disk is
        # the entry's, as `myla test lib/std/x.my` takes lib/'s std)
        for rel in ("ui/view.my", "ui/app.my", "ui/widgets/button.my"):
            for args in (["--stdlib", self.lib], ["--stdlib", "lib"], []):
                with self.subTest(rel=rel, args=args):
                    p = self.myla_in(self._tmp.name, "check", os.path.join("lib", rel), *args)
                    self.assertEqual((p.stdout, p.stderr), ("ok\n", ""))
                    p = self.myla_in(os.path.join(self._tmp.name, "lib", "ui"), "check", rel[3:], *args)
                    if args == ["--stdlib", "lib"]:
                        continue   # (`lib` isn't there from lib/ui)
                    self.assertEqual((p.stdout, p.stderr), ("ok\n", ""))
        p = self.myla_in(self._tmp.name, "test", "lib/ui/view.my", "--stdlib", "lib")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("1/1 passed.", p.stdout)

    def test_the_repl(self):
        p = subprocess.run([self.myla, "repl", "--stdlib", self.lib], input="import ui.view as view\nview.width_of(\" ab \")\n",
                           capture_output=True, text=True, cwd=self._tmp.name, env=env_without_stdlib())
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("2", p.stdout)

    def runs(self, d: str, want: str, *more: str) -> None:
        """`main.my` in `d` checks, and prints `want` on both runners (`interp`,
        `run`) and built, with `--stdlib` the fixture and `more`."""
        args = ["--stdlib", self.lib, *more]
        p = self.myla_in(d, "check", "main.my", *args)
        self.assertEqual((p.stdout, p.stderr, p.returncode), ("ok\n", "", 0))
        for cmd in ("interp", "run"):
            p = self.myla_in(d, cmd, "main.my", *args)
            self.assertEqual((p.stdout, p.stderr, p.returncode), (want, "", 0), cmd)
        if CAN_BUILD_NATIVE:
            p = self.myla_in(d, "build", "main.my", "-o", "prog" + EXE, *args)
            self.assertEqual((p.stderr, p.returncode), ("", 0))
            p = subprocess.run([os.path.join(d, "prog" + EXE)], capture_output=True, text=True)
            self.assertEqual((p.stdout, p.returncode), (want, 0))

    def test_a_program_s_own_ui_is_an_ordinary_module(self):
        # (the owner's decision of 2026-12-03, replacing D350 (3)): a
        # program's own `ui/` folder or `ui.my` is looked up as any other
        # module, the program's root first, relatively or absolutely
        main = "from {} import f\n\nfun main() {{\n    print(f())\n}}\n"
        mod = "pub fun f() -> int {{\n    return {}\n}}\n"
        for where, dotted in (("ui/x.my", ".ui.x"), ("ui/x.my", "ui.x"), ("ui.my", ".ui"), ("ui.my", "ui"),
                              ("ui/ui.my", "ui"), ("sub/ui/x.my", ".sub.ui.x")):
            with self.subTest(where=where, dotted=dotted):
                d = self.program(main.format(dotted))
                os.makedirs(os.path.join(d, os.path.dirname(where) or "."), exist_ok=True)
                write_program(d, mod.format(7), where)
                self.runs(d, "7\n")

    def test_lookup_is_by_the_module_s_full_path(self):
        # the program's `ui/views.my` is the program's, and `ui.app` and
        # `ui.widgets.button`, which the program's `ui/` doesn't have, are the
        # library's: a folder present without the module falls through
        d = self.program("import ui.views as views\nimport ui.app as app\nimport ui.widgets.button as button\n"
                         "from ui.view import label\n\n"
                         "fun main() {\n    print(views.five())\n    print(app.run(label(\" abc \")))\n"
                         "    print(app.run(button.button(\"ab\")))\n}\n")
        os.makedirs(os.path.join(d, "ui"))
        write_program(d, "pub fun five() -> int {\n    return 5\n}\n", "ui/views.my")
        self.runs(d, "5\n3\n2\n")

    def test_the_program_s_module_and_the_library_s_of_one_name(self):
        # the program's own `ui/view.my` is what `ui.view` names in the
        # program; the library's `ui.widgets.button` still reaches the
        # library's own `view` (relatively, `..view`): two modules of one name
        # in one program, kept apart on both runners and in native code
        # (their functions and types have one name each in the source). (An
        # absolute `ui.view` inside the library would be the program's, as
        # the fixture's `app.my` has: `lib/ui` imports itself relatively.)
        d = self.program(
            "import ui.view as mine\nimport ui.widgets.button as button\n\n"
            "#test(\"q\")[99]\n"
            "fun own(t: str) -> int {\n    return mine.width_of(t)\n}\n\n"
            "fun main() {\n"
            "    print(mine.width_of(\" a \"))\n"
            "    let b = button.button(\" abcd \")\n"
            "    print(f\"{b.name} {b.width}\")\n"
            "    let v: mine.View = mine.label(\"x\")\n"
            "    print(v.tag)\n"
            "    print(own(\"z\"))\n"
            "}\n")
        os.makedirs(os.path.join(d, "ui"))
        write_program(d, "pub struct View { tag: int }\n\n"
                         "#test(\"never\")[0]\n"
                         "pub fun width_of(t: str) -> int {\n    return 99\n}\n\n"
                         "pub fun label(t: str) -> View {\n    return View { tag: 42 }\n}\n", "ui/view.my")
        self.runs(d, "99\nabcd 4\n42\n99\n")
        # only the entry's cases are the program's: the program's
        # `ui/view.my`'s case (which fails) isn't run
        p = self.myla_in(d, "test", "main.my", "--stdlib", self.lib)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("1/1 passed.", p.stdout)
        if CAN_BUILD_NATIVE:
            p = self.myla_in(d, "test", "--native", "main.my", "--stdlib", self.lib)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertIn("1/1 passed.", p.stdout)

    def test_a_package_named_ui(self):
        # a package may be named `ui` (`--package`): its modules are what
        # `ui.…` names, and a module it doesn't have is the library's
        d = self.program("import ui\nimport ui.extra as extra\nimport ui.app as app\nfrom ui.view import label\n\n"
                         "fun main() {\n    print(ui.four())\n    print(extra.six())\n"
                         "    print(app.run(label(\"abc\")))\n}\n")
        os.makedirs(os.path.join(d, "dep"))
        write_program(os.path.join(d, "dep"), "pub fun four() -> int {\n    return 4\n}\n", "ui.my")
        write_program(os.path.join(d, "dep"), "pub fun six() -> int {\n    return 6\n}\n", "extra.my")
        self.runs(d, "4\n6\n3\n", "--package", "ui=dep")

class NoPrivileges(unittest.TestCase):
    """A module of `ui` is a program's module: raw memory is refused in it,
    imported or checked as the entry, and a primitive warns."""

    def test_raw_memory_is_refused(self):
        raw = "pub fun peek(p: int64) -> int64 {\n    return __load64(p)\n}\n"
        with tempfile.TemporaryDirectory(prefix="myla_ui_raw_") as tmp:
            lib = make_library(tmp, {"raw.my": raw})
            write_program(tmp, "import ui.raw as raw\n\nfun main() {\n    print(raw.peek(0))\n}\n")
            want = "type error: '__load64' reads or writes raw memory: only the standard library may call it\n"
            # (the module has no `main` to run)
            for entry, cmds in (("main.my", ("check", "run", "test")), ("lib/ui/raw.my", ("check", "test"))):
                for cmd in cmds:
                    with self.subTest(entry=entry, cmd=cmd):
                        p = subprocess.run([selfhost_tool("main"), cmd, entry, "--stdlib", lib], capture_output=True,
                                           text=True, cwd=tmp, env=env_without_stdlib())
                        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
                        self.assertTrue(p.stderr.startswith(want), p.stderr)
                        self.assertIn("ui/raw.my:2:12\n", p.stderr)

    def test_a_primitive_warns_and_a_body_is_checked_uncalled(self):
        ui = {
            "clock.my": "pub fun now() -> int64 {\n    return __clock_ns()\n}\n",
            "broken.my": "pub fun fine() -> int {\n    return 1\n}\n\npub fun never() -> int {\n    return \"x\"\n}\n",
        }
        with tempfile.TemporaryDirectory(prefix="myla_ui_prim_") as tmp:
            lib = make_library(tmp, ui)
            write_program(tmp, "import ui.clock as clock\n\nfun main() {\n    let t = clock.now()\n    print(1)\n}\n")
            p = subprocess.run([selfhost_tool("main"), "check", "main.my", "--stdlib", lib], capture_output=True,
                               text=True, cwd=tmp, env=env_without_stdlib())
            self.assertEqual((p.stdout, p.returncode), ("ok\n", 0), p.stderr)
            self.assertIn("warning[primitive]: '__clock_ns' is a primitive of the standard library", p.stderr)
            # read whole, as a program's module (D179 (3)): a body nobody
            # calls is checked
            write_program(tmp, "import ui.broken as b\n\nfun main() {\n    print(b.fine())\n}\n")
            p = subprocess.run([selfhost_tool("main"), "check", "main.my", "--stdlib", lib], capture_output=True,
                               text=True, cwd=tmp, env=env_without_stdlib())
            self.assertEqual(p.returncode, 1, p.stdout)
            self.assertTrue(p.stderr.startswith("type error: return type mismatch: expected 'int32', found 'str'\n"),
                            p.stderr)
            self.assertIn("ui/broken.my:6:5\n", p.stderr)


class ProjectWithUi(unittest.TestCase):
    """A project's own modules and dependencies beside `ui`; a project and a
    dependency named `ui`."""

    def test_a_project_imports_ui_beside_its_dependency(self):
        myla = selfhost_tool("main")
        with tempfile.TemporaryDirectory(prefix="myla_ui_proj_") as tmp:
            lib = make_library(tmp)
            env = env_without_stdlib(MYLA_STDLIB=lib)
            for args in (["new", "--lib", "geo"], ["new", "app"]):
                p = subprocess.run([myla, *args], capture_output=True, text=True, cwd=tmp, env=env)
                self.assertEqual(p.returncode, 0, p.stderr)
            app = os.path.join(tmp, "app")
            with open(os.path.join(app, "myla.toml"), "w", encoding="utf-8") as fh:
                fh.write('[package]\nname = "app"\nversion = "0.1.0"\n\n[dependencies]\ngeo = { path = "../geo" }\n')
            write_program(os.path.join(tmp, "geo", "src"), "pub fun twice(n: int) -> int {\n    return 2 * n\n}\n", "geo.my")
            write_program(os.path.join(app, "src"), "pub fun three() -> int {\n    return 3\n}\n", "own.my")
            write_program(os.path.join(app, "src"),
                          "import geo\nimport .own as own\nimport ui.app as ui_app\nfrom ui.view import label\n\n"
                          "fun main() {\n    print(geo.twice(ui_app.run(label(\"ab\"))) + own.three())\n}\n")
            p = subprocess.run([myla, "run"], capture_output=True, text=True, cwd=app, env=env)
            self.assertEqual((p.stdout, p.stderr, p.returncode), ("7\n", "", 0))
            lock = os.path.join(app, "myla.lock")
            if os.path.exists(lock):
                with open(lock, encoding="utf-8") as fh:
                    self.assertNotIn("ui", fh.read())
            # `ui` is an ordinary name (the owner, 2026-12-03): a project and
            # a dependency may be named so, and the library's modules the
            # dependency doesn't have stay reachable
            p = subprocess.run([myla, "new", "--lib", "ui"], capture_output=True, text=True, cwd=tmp, env=env)
            self.assertEqual(p.returncode, 0, p.stderr)
            write_program(os.path.join(tmp, "ui", "src"), "pub fun nine() -> int {\n    return 9\n}\n", "ui.my")
            with open(os.path.join(app, "myla.toml"), "w", encoding="utf-8") as fh:
                fh.write('[package]\nname = "app"\nversion = "0.1.0"\n\n[dependencies]\n'
                         'geo = { path = "../geo" }\nui = { path = "../ui" }\n')
            write_program(os.path.join(app, "src"),
                          "import ui\nimport ui.app as ui_app\nfrom ui.view import label\n\n"
                          "fun main() {\n    print(ui.nine() + ui_app.run(label(\"ab\")))\n}\n")
            p = subprocess.run([myla, "run"], capture_output=True, text=True, cwd=app, env=env)
            self.assertEqual((p.stdout, p.stderr, p.returncode), ("11\n", "", 0))


class LanguageServer(LspRequestHelpers, unittest.TestCase):
    """Go to definition lands in the library's file of `ui`, as in std's."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.binary = myla_tool("tools/lsp/main.my", "lsp")
        cls._lib = tempfile.TemporaryDirectory(prefix="myla_ui_lsp_")
        # resolved, as the documents' URIs are (`_uri`): Windows' temporary
        # directory is an 8.3 short name (`C:\Users\RUNNER~1\...`), and the
        # server answers for a file not open in a URI of the path it was
        # given, which `_uri` of the long name would never equal
        cls.lib = make_library(os.path.realpath(cls._lib.name))

    @classmethod
    def tearDownClass(cls) -> None:
        cls._lib.cleanup()

    def server_command(self) -> list[str]:
        return [self.binary, "--stdlib", self.lib]

    def test_definition_and_completion(self):
        uri = self.open("import ui.app as app\nfrom ui.view import label\n\nfun main() {\n    print(app.run(label(\"x\")))\n}\n")
        found = self.at("textDocument/definition", uri, 4, 15)
        found = found[0] if isinstance(found, list) else found
        self.assertEqual(found["uri"], _uri(os.path.join(self.lib, "ui", "app.my")))
        self.assertEqual(found["range"]["start"]["line"], 3)
        found = self.at("textDocument/definition", uri, 4, 19)
        found = found[0] if isinstance(found, list) else found
        self.assertEqual(found["uri"], _uri(os.path.join(self.lib, "ui", "view.my")))
        uri = self.open("import u\n", "two.my")
        labels = [i["label"] for i in self.at("textDocument/completion", uri, 0, 8)["items"]]
        self.assertIn("ui", labels)
        uri = self.open("import ui.\n", "three.my")
        labels = [i["label"] for i in self.at("textDocument/completion", uri, 0, 10)["items"]]
        # the library given and the copy the server carries are both offered
        # (as for std): since lib/ui exists, the carried one has modules of
        # its own beside this fixture's three
        self.assertLessEqual({"app", "view", "widgets"}, set(labels))
        self.assertEqual(len(labels), len(set(labels)), "a module offered twice")

    def test_the_program_s_own_ui_first(self):
        # the server resolves as the loader does (the owner's decision of
        # 2026-12-03): the program's own `ui/views.my` and `ui/view.my`, the
        # library's `ui.app`; `import ui.` offers the program's modules first,
        # then the library's, each once
        os.makedirs(os.path.join(self.root, "ui"))
        own = self.write(os.path.join("ui", "views.my"), "pub fun five() -> int {\n    return 5\n}\n")
        mine = self.write(os.path.join("ui", "view.my"), "pub fun label(t: str) -> int {\n    return 1\n}\n")
        uri = self.open("import ui.views as views\nimport ui.app as app\nfrom ui.view import label\n\n"
                        "fun main() {\n    print(views.five() + app.both() + label(\"x\"))\n}\n")
        found = self.at("textDocument/definition", uri, 5, 17)
        found = found[0] if isinstance(found, list) else found
        self.assertEqual(found["uri"], _uri(own))
        found = self.at("textDocument/definition", uri, 5, 31)
        found = found[0] if isinstance(found, list) else found
        self.assertEqual(found["uri"], _uri(os.path.join(self.lib, "ui", "app.my")))
        found = self.at("textDocument/definition", uri, 5, 42)
        found = found[0] if isinstance(found, list) else found
        self.assertEqual(found["uri"], _uri(mine))
        uri = self.open("import ui.\n", "four.my")
        labels = [i["label"] for i in self.at("textDocument/completion", uri, 0, 10)["items"]]
        self.assertEqual(labels[:2], ["view", "views"], labels)
        self.assertLessEqual({"app", "widgets"}, set(labels))
        self.assertEqual(len(labels), len(set(labels)), "a module offered twice")
        # `from ui.views import` offers the program's module's names
        uri = self.open("from ui.views import \n", "five.my")
        labels = [i["label"] for i in self.at("textDocument/completion", uri, 0, 21)["items"]]
        self.assertIn("five", labels)


# The program of the guide's counter, by the library's modules, and its
# output: `ui.test` lays the views out with the library's `ui.layout`.
COUNTER = (
    "import ui.test as uitest\n"
    "import ui.by as by\n"
    "from ui.app import Model, Context, Job\n"
    "from ui.view import View, vstack, text, button\n"
    "import ui.layout as mine\n\n"
    "enum Msg { Increment }\n\n"
    "struct Counter {\n    count: int,\n}\n\n"
    "impl Model<Msg, ()> for Counter {\n"
    "    fun update(var self, msg: Msg, cx: Context<Msg, ()>) -> [Job] {\n"
    "        self.count += 1\n        return []\n    }\n\n"
    "    fun body(self, cx: Context<Msg, ()>) -> View {\n"
    "        return vstack(spacing: 8) {\n"
    "            text(f\"{self.count}\")\n"
    "            button(\"+\", cx.send(.Increment))\n"
    "        }\n    }\n}\n\n"
    "#main\nasync fun main() {\n"
    "    var app = uitest.test(Counter { count: 0 }, ())\n"
    "    await app.press(by.label(\"+\"))\n"
    "    print(app.model().count)\n"
    "    print(app.tree())\n"
    "    print(mine.layout_of())\n"
    "}\n"
)
COUNTER_OUTPUT = "1\nvstack\n  text \"1\"\n  button \"+\" [focused]\nmine\n"


class RealLibrary(unittest.TestCase):
    """The repository's `lib/ui` beside a program's own modules of `ui`."""

    def program(self, files: dict[str, str]) -> str:
        d = tempfile.mkdtemp(prefix="myla_ui_real_")
        self.addCleanup(shutil.rmtree, d, True)
        for rel, text in files.items():
            os.makedirs(os.path.join(d, os.path.dirname(rel) or "."), exist_ok=True)
            write_program(d, text, rel)
        return d

    def myla_in(self, cwd: str, *argv: str):
        return subprocess.run([selfhost_tool("main"), *argv, "--stdlib", STDLIB_ROOT], capture_output=True,
                              text=True, cwd=cwd, env=env_without_stdlib())

    def test_the_library_can_t_be_hijacked(self):
        # the program's own `ui/layout.my` is the program's `ui.layout`; the
        # library's modules import each other relatively, so `ui.test` still
        # lays out with the library's own `layout`
        d = self.program({"main.my": COUNTER,
                          "ui/layout.my": "pub fun layout_of() -> str {\n    return \"mine\"\n}\n"})
        for cmd in ("interp", "run"):
            p = self.myla_in(d, cmd, "main.my")
            self.assertEqual((p.stdout, p.stderr, p.returncode), (COUNTER_OUTPUT, "", 0), cmd)
        if CAN_BUILD_NATIVE:
            p = self.myla_in(d, "build", "main.my", "-o", "prog" + EXE)
            self.assertEqual((p.stderr, p.returncode), ("", 0))
            p = subprocess.run([os.path.join(d, "prog" + EXE)], capture_output=True, text=True)
            self.assertEqual((p.stdout, p.returncode), (COUNTER_OUTPUT, 0))

    def test_the_library_s_modules_import_each_other_relatively(self):
        # so that a program's own module of `ui` never replaces one inside
        # the library
        for name in sorted(os.listdir(os.path.join(STDLIB_ROOT, "ui"))):
            if not name.endswith(".my"):
                continue
            with open(os.path.join(STDLIB_ROOT, "ui", name), encoding="utf-8") as fh:
                for n, line in enumerate(fh, 1):
                    words = line.split()
                    if words[:1] == ["pub"]:
                        words = words[1:]
                    if words[:1] in (["import"], ["from"]) and len(words) > 1:
                        self.assertFalse(words[1] == "ui" or words[1].startswith("ui."), f"ui/{name}:{n}: {line}")

    def test_the_library_s_internals_are_private(self):
        # MYLA-1481: lib/ui is a package of its own (D395), its internals
        # `priv`: a field of a view, of the runtime, a struct literal of a
        # type with private fields, a helper method of the interaction
        cases = {
            "fun main() {\n    let v = ui.text(\"a\")\n    let k = v.kind\n}\n": "field 'kind' of 'view.View' is private to the UI library",
            "fun main() {\n    var app = ui.test(Still { n: 0 }, ())\n    let p = app.rt.painter\n}\n": "field 'painter' of 'app.Runtime' is private to the UI library",
            "fun main() {\n    var app = ui.test(Still { n: 0 }, ())\n    app.rt.ui.forget([1])\n}\n": "method 'forget' of 'events.Interaction' is private to the UI library",
            "fun main() {\n    let q = Query { what: \"id\", text: \"x\", role: ui.Role.Group, outer: [] }\n}\n": "cannot build 'by.Query' with a struct literal here: its field 'what' is private to the UI library",
        }
        head = ("import ui\nfrom ui import Model, Context, Job, View, text\nfrom ui.by import Query\n\n"
                "struct Still {\n    n: int,\n}\n\n"
                "impl Model<(), ()> for Still {\n"
                "    fun update(var self, msg: (), cx: Context<(), ()>) -> [Job] {\n        return []\n    }\n\n"
                "    fun body(self, cx: Context<(), ()>) -> View {\n        return text(\"still\")\n    }\n}\n\n")
        for main, error in cases.items():
            with self.subTest(error=error):
                d = self.program({"main.my": head + main})
                p = self.myla_in(d, "check", "main.my")
                self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
                self.assertIn("type error: " + error, p.stderr)
        # what a program reads stays readable: the driver's runtime, a node
        d = self.program({"main.my": head + "fun main() {\n    var app = ui.test(Still { n: 0 }, ())\n"
                          "    app.fresh()\n    print(app.rt.nodes[0].tag)\n    print(app.rt.bodies)\n}\n"})
        p = self.myla_in(d, "run", "main.my")
        self.assertEqual((p.stdout, p.returncode), ("text\n1\n", 0), p.stderr)

    def check_error(self, files: dict[str, str], first: str, note: str | None) -> None:
        d = self.program(files)
        for cmd in ("check", "interp"):
            p = self.myla_in(d, cmd, "main.my")
            self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
            self.assertTrue(p.stderr.startswith(first + "\n"), p.stderr)
            notes = [l for l in p.stderr.splitlines() if l.startswith("note: ")]
            self.assertEqual(notes, [note] if note else [], p.stderr)

    def test_a_clash_gets_a_hint(self):
        own_ui = {"ui.my": "pub fun hello() -> int {\n    return 1\n}\n"}
        missing = "module error: module 'ui' does not export '{}' (declarations are private unless marked 'pub')"
        note = "note: 'ui' here is this program's ui.my; the UI library's 'text' is in 'ui.view'"
        # the program's `ui.my` against the facade `ui`: an item imported
        self.check_error({**own_ui, "main.my": "from ui import text\n\nfun main() {\n    print(1)\n}\n"},
                         missing.format("text"), note)
        # ... a member
        self.check_error({**own_ui, "main.my": "import ui\n\nfun main() {\n    let v = ui.text(\"x\")\n}\n"},
                         missing.format("text"), note)
        # ... a type
        self.check_error({**own_ui, "main.my": "import ui\n\nfun f(c: ui.Color) {}\n\nfun main() {}\n"},
                         "module error: module 'ui' does not export a type 'Color' (declarations are private unless marked 'pub')",
                         "note: 'ui' here is this program's ui.my; the UI library's 'Color' is in 'ui.theme'")
        own_theme = {"ui/theme.my": "pub fun mine() -> int {\n    return 1\n}\n"}
        missing = "module error: module 'ui.theme' does not export '{}' (declarations are private unless marked 'pub')"
        # the program's `ui/theme.my` against `ui.theme`: the facade has it
        self.check_error({**own_theme, "main.my": "from ui.theme import light\n\nfun main() {}\n"},
                         missing.format("light"),
                         "note: 'ui.theme' here is this program's ui/theme.my; the UI library's 'light' is in 'ui'")
        # only the module the program's hides has it
        self.check_error({**own_theme, "main.my": "from ui.theme import Colors\n\nfun main() {}\n"},
                         missing.format("Colors"),
                         "note: 'ui.theme' here is this program's ui/theme.my; the UI library's 'ui.theme', which has "
                         "'Colors', can't be reached under this name: rename ui/theme.my")
        # the library has it nowhere
        self.check_error({**own_theme, "main.my": "from ui.theme import nowhere\n\nfun main() {}\n"},
                         missing.format("nowhere"),
                         "note: 'ui.theme' here is this program's ui/theme.my, not the UI library's module of that name")
        # no clash, no note: the library has no `ui.views`
        self.check_error({"ui/views.my": "pub fun mine() -> int {\n    return 1\n}\n",
                          "main.my": "from ui.views import text\n\nfun main() {}\n"},
                         "module error: module 'ui.views' does not export 'text' (declarations are private unless marked 'pub')",
                         None)
        # silent where everything checks
        d = self.program({**own_ui, "main.my": "import ui\nfrom ui.view import text\n\nfun main() {\n    print(ui.hello())\n}\n"})
        p = self.myla_in(d, "check", "main.my")
        self.assertEqual((p.stdout, p.stderr, p.returncode), ("ok\n", "", 0))


def build_with_library(work: str, lib: str, relpath: str, name: str) -> str:
    """The tool `relpath` of a copy of the repository's `selfhost/` and
    `tools/lsp/` under `work`, built carrying the library `lib` (as
    `scripts/bootstrap.sh` builds the tools around `lib/`: `tools/embed`
    writes the copy's `selfhost/embedded_std.my`); its path."""
    if not os.path.isdir(os.path.join(work, "selfhost")):
        shutil.copytree(os.path.join(_REPO, "selfhost"), os.path.join(work, "selfhost"))
        shutil.copytree(os.path.join(_REPO, "tools", "lsp"), os.path.join(work, "tools", "lsp"))
        embed = myla_tool("tools/embed/main.my", "embed")
        subprocess.run([embed, lib, os.path.join(work, "selfhost", "embedded_std.my")], check=True,
                       capture_output=True)
    out = os.path.join(work, name + EXE)
    with open(out + ".s", "wb") as fh:
        subprocess.run([native_compiler(), relpath, STDLIB_ROOT], cwd=work, stdout=fh, check=True)
    assemble(out + ".s", out)
    return out


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class EmbeddedLibrary(unittest.TestCase):
    """The copy the tools carry: `ui/` embedded beside `std/` by
    `tools/embed`, read from memory, with nothing on disk."""

    @classmethod
    def setUpClass(cls) -> None:
        cls._tmp = tempfile.TemporaryDirectory(prefix="myla_ui_embed_")
        lib = make_library(os.path.join(cls._tmp.name, "src"))
        work = os.path.join(cls._tmp.name, "work")
        cls.myla = build_with_library(work, lib, "selfhost/main.my", "myla")
        cls.lsp = build_with_library(work, lib, "tools/lsp/main.my", "myla-lsp")
        # the library exists only in the tools from here on
        shutil.rmtree(os.path.join(cls._tmp.name, "src"))

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmp.cleanup()

    def test_a_program_imports_it(self):
        with tempfile.TemporaryDirectory(prefix="myla_ui_prog_") as d:
            write_program(d, PROGRAM)
            run_all(self, self.myla, d, [], env_without_stdlib())

    def test_it_is_carried_as_text(self):
        with open(os.path.join(self._tmp.name, "work", "selfhost", "embedded_std.my"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn('        "ui/widgets/button.my",\n', text)
        self.assertIn('if path == "ui/view.my" { return file_ui_view_my() }', text)
        self.assertNotIn("cache_ui_", text)

    def test_go_to_definition_in_the_carried_library(self):
        from ._lsp_scenarios import _Client
        with tempfile.TemporaryDirectory(prefix="myla_ui_lsp_") as root:
            client = _Client([self.lsp])
            self.addCleanup(client.close)
            rid = client.send("initialize", {"processId": None, "rootUri": _uri(root), "capabilities": {}}, request=True)
            client.response(rid)
            client.send("initialized", {})
            path = os.path.join(root, "doc.my")
            text = "import ui.app as app\n\nfun main() {\n    print(app.both())\n}\n"
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
            client.send("textDocument/didOpen", {"textDocument": {"uri": _uri(path), "languageId": "myla",
                                                                  "version": 1, "text": text}})
            rid = client.send("textDocument/definition", {"textDocument": {"uri": _uri(path)},
                                                          "position": {"line": 3, "character": 15}}, request=True)
            found = client.response(rid)["result"]
            found = found[0] if isinstance(found, list) else found
            self.assertEqual(found["uri"], "myla-std:/ui/app.my", json.dumps(found))


if __name__ == "__main__":
    unittest.main()
