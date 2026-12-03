"""Burn tests: `lib/ui`, a second library the tools carry beside `lib/std`
(MYLA-1181, D350 as proposed).

A program writes `import ui.app as app` as it writes `import std.task as
task`: `ui.…` resolves under the library root's `ui/` only (`--stdlib`,
MYLA_STDLIB, or the copy the tools carry), never under the program. A module
of `ui` has none of std's privileges: it is read and checked whole as a
program's module is, gets the implicit method modules, and a raw-memory
primitive is an error in it. A program's own `ui/` folder or `ui.my` at its
root is refused at the import, as a `std/` one is (D255), and so is a
package named `ui`. A module of `ui` reached by a relative import and by an
absolute one is one module.

The real `lib/ui` is written on another branch; these tests make a library
of their own in a temporary directory: the repository's `std/` copied, beside
a `ui/` of three small modules (`FIXTURE`). The copy the tools carry is
tested with tools built here around such a library (`EmbeddedLibrary`), as
`scripts/bootstrap.sh` builds them around `lib/`.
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

    def test_ui_is_only_the_library_s(self):
        # a program's own `ui/` or `ui.my` at its root is refused at the
        # import that reaches it, as a `std/` is (D255); below the root it is
        # any folder; `ui.…` resolves in the library only
        want = ("module error: cannot import '{}': a folder or file named 'ui' at the program's root is refused, "
                "as 'ui' is the UI library (rename it)\n  --> main.my:1:6\n")
        main = "from {} import f\n\nfun main() {{\n    print(f())\n}}\n"
        mod = "pub fun f() -> int {\n    return 1\n}\n"
        for where, dotted in (("ui/x.my", ".ui.x"), ("ui.my", ".ui"), ("ui/ui.my", ".ui")):
            for cmd in ("check", "run", "build"):
                with self.subTest(where=where, cmd=cmd):
                    d = self.program(main.format(dotted))
                    os.makedirs(os.path.join(d, os.path.dirname(where) or "."), exist_ok=True)
                    write_program(d, mod, where)
                    argv = [cmd, "main.my", "--stdlib", self.lib] + (["-o", "prog" + EXE] if cmd == "build" else [])
                    p = self.myla_in(d, *argv)
                    self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
                    self.assertTrue(p.stderr.startswith(want.format(dotted)), p.stderr)
        # an absolute `ui.x` is the library's: the program's `ui/x.my` is
        # never read
        d = self.program(main.format("ui.x"))
        os.makedirs(os.path.join(d, "ui"))
        write_program(d, mod, "ui/x.my")
        p = self.myla_in(d, "check", "main.my", "--stdlib", self.lib)
        self.assertEqual(p.returncode, 1)
        self.assertTrue(p.stderr.startswith("module error: cannot resolve import 'ui.x'\n"), p.stderr)
        # the library's module wins over the program's of the same path
        d = self.program("from ui.view import width_of\n\nfun main() {\n    print(width_of(\" a \"))\n}\n")
        os.makedirs(os.path.join(d, "ui"))
        write_program(d, "pub fun width_of(t: str) -> int {\n    return 99\n}\n", "ui/view.my")
        p = self.myla_in(d, "run", "main.my", "--stdlib", self.lib)
        self.assertEqual((p.stdout, p.stderr, p.returncode), ("1\n", "", 0))
        # below the root, `ui` is a folder like any other
        d = self.program(main.format(".sub.ui.x"))
        os.makedirs(os.path.join(d, "sub", "ui"))
        write_program(d, mod, "sub/ui/x.my")
        p = self.myla_in(d, "run", "main.my", "--stdlib", self.lib)
        self.assertEqual((p.stdout, p.stderr, p.returncode), ("1\n", "", 0))

    def test_a_package_named_ui_is_refused(self):
        d = self.program("fun main() {\n    print(1)\n}\n")
        os.makedirs(os.path.join(d, "dep"))
        p = self.myla_in(d, "check", "main.my", "--stdlib", self.lib, "--package", "ui=dep")
        self.assertEqual(p.returncode, 1)
        self.assertIn("a package cannot be named 'ui': it is the UI library", p.stderr)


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
    """A project's own modules and dependencies beside `ui`; `myla new`
    refuses the name."""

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
            p = subprocess.run([myla, "new", "ui"], capture_output=True, text=True, cwd=tmp, env=env)
            self.assertEqual(p.returncode, 1)   # (exit 2 for a usage error, 1 for a refused name)
            self.assertIn("'ui' is the UI library and can't be a package name", p.stderr)
            self.assertFalse(os.path.exists(os.path.join(tmp, "ui")))


class LanguageServer(LspRequestHelpers, unittest.TestCase):
    """Go to definition lands in the library's file of `ui`, as in std's."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.binary = myla_tool("tools/lsp/main.my", "lsp")
        cls._lib = tempfile.TemporaryDirectory(prefix="myla_ui_lsp_")
        cls.lib = make_library(cls._lib.name)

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
