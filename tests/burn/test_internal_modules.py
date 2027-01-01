"""Burn test: a package's internal modules, `[modules] internal` or, the
other way round, `[modules] public` in its manifest (MYLA-2000, MYLA-2040), and `[modules] except` (MYLA-2041).

A package's `myla.toml` lists the modules no other package may import: an
exact path below the package (`"wire"`, `"parts.gear"`) or everything below
one (`"parts.*"`, which leaves `parts` itself out). An import of one from
another package is a module error that names the package; the package's own
modules import them, and its public modules may re-export from them. A
manifest may instead list, in the same patterns, the modules other packages
can import (`public`): every other one is internal then, but the package's
root module. Beside either list, `except` takes modules out of it again.

Checked here, through the self-hosted CLI (`build/test-tools`), with a
package of the test's own and a library root whose `std` and `ui` have a
module added and lists of the test's own:

- an import from the program and from another package is refused by `check`,
  `interp`, `run`, `build` and `test` alike, whatever its form;
- the package's modules import them, items and modules re-exported by a
  public module are the program's, and a file of the package checked or
  tested as the entry reaches them;
- the pattern `x.*` hides what is below `x` at any depth and not `x`;
- a manifest that isn't right (a list of the wrong type, a pattern that is
  none, TOML that doesn't parse) is reported at its place in the manifest,
  by a program that uses the package and by the project tool;
- the libraries the tools carry obey their lists, as a library root does;
  a library root without a manifest has no internal module;
- every pattern of the repository's own manifests names a module there is;
- a cached program of `myla run` is built anew when a manifest changes;
- with a list of public modules all of this holds for the modules that aren't
  on it (`PublicList`), and a manifest with both lists is an error at the
  second;
- `except` beside either list (`Except`): what it names is public after all,
  or internal; the project tool refuses a pattern of it that the list doesn't
  cover, that names no module, or that names the root module of a list of
  public modules;
- what a public module passes on from an internal one has the public module's
  name in a message, and is in its reference (`PassedOn`, MYLA-2140);
- the documentation tool leaves internal modules out (the language server's
  completion is in _lsp_scenarios.py, `ProjectScenarios`).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import tomllib
import unittest

from ._native import CAN_BUILD_NATIVE, SKIP_REASON, shown, target_flags
from ._tools import STDLIB_ROOT, myla_tool, selfhost_tool

GEAR_MANIFEST = """\
[package]
name = "gears"
version = "1.0.0"

[modules]
internal = ["wire", "parts.*", "deep.inner.tooth"]
"""

# The package: a facade over internal modules, and a module `parts` whose
# folder holds internal ones.
GEAR_FILES = {
    "myla.toml": GEAR_MANIFEST,
    "src/gears.my": """\
from .wire import carry
pub from .wire import Load, load
pub import .parts.tooth as tooth

pub fun turned(n: int) -> int {
    return carry(n) + 1
}
""",
    "src/wire.my": """\
import .parts.tooth as t

pub struct Load { weight: int }

pub fun load(n: int) -> Load {
    return Load { weight: n }
}

#test(2)[6]
pub fun carry(n: int) -> int {
    return n * t.count()
}
""",
    "src/parts/parts.my": "from .tooth import count\n\npub fun all() -> int {\n    return count() * 10\n}\n",
    "src/parts/tooth.my": "from ..wire import Load\n\npub fun count() -> int {\n    return 3\n}\n",
    "src/parts/more/rim.my": "pub fun rim() -> int {\n    return 1\n}\n",
    "src/deep/inner/tooth.my": "pub fun one() -> int {\n    return 1\n}\n",
    "src/deep/inner/other.my": "pub fun two() -> int {\n    return 2\n}\n",
}

PUBLIC = '["parts", "deep.*"]'
PUBLIC_MANIFEST = f"""\
[package]
name = "gears"
version = "1.0.0"

[modules]
public = {PUBLIC}
"""

# What a manifest with both lists is told, at the second's key.
BOTH = "[modules] has 'internal' or 'public', not both: list the modules other packages can't import, or those they can"

EXCEPT_ALONE = "'modules.except' needs 'internal' or 'public' beside it: it takes modules out of that list"

ALLOWED = """\
import gears as gears
import gears.parts as parts
import gears.deep.inner.other as other
from gears import Load, load

fun main() {
    print(gears.turned(2))
    print(load(5).weight)
    print(Load { weight: 1 }.weight)
    print(gears.tooth.count())
    print(parts.all())
    print(other.two())
}
"""
ALLOWED_OUT = "7\n5\n1\n3\n30\n2\n"

# An import from outside the package, and the module the message names.
REFUSED = {
    "from": ("from gears.wire import load", "gears.wire"),
    "import_as": ("import gears.wire as wire", "gears.wire"),
    "import_path": ("import gears.parts.tooth", "gears.parts.tooth"),
    "pub_from": ("pub from gears.wire import load", "gears.wire"),
    "below_a_folder_below": ("import gears.parts.more.rim as rim", "gears.parts.more.rim"),
    "an_exact_path": ("import gears.deep.inner.tooth as tooth", "gears.deep.inner.tooth"),
}


def _write(root: str, files: dict[str, str]) -> None:
    for name, text in files.items():
        path = os.path.join(root, *name.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)


def _env() -> dict[str, str]:
    return {k: v for k, v in os.environ.items() if k != "MYLA_STDLIB"}


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class _Tree(unittest.TestCase):
    """A scratch directory with the package `gears` and a program's folder."""

    @classmethod
    def setUpClass(cls) -> None:
        cls._tmp = tempfile.TemporaryDirectory()
        cls.tmp = os.path.realpath(cls._tmp.name)
        cls.myla = selfhost_tool("main")
        cls.gears = os.path.join(cls.tmp, "gears")
        _write(cls.gears, GEAR_FILES)
        cls.app = os.path.join(cls.tmp, "app")
        os.makedirs(cls.app)

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmp.cleanup()

    def program(self, name: str, source: str) -> str:
        _write(self.app, {name: source})
        return os.path.join(self.app, name)

    def run_myla(self, *args: str, cwd: str = "", env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
        return subprocess.run([self.myla, *args], capture_output=True, text=True, cwd=cwd or self.app,
                              stdin=subprocess.DEVNULL, timeout=300, env=env or _env())

    def with_gears(self, *args: str, package: str = "") -> subprocess.CompletedProcess:
        return self.run_myla(*args, "--stdlib", STDLIB_ROOT, "--package", f"gears={package or os.path.join(self.gears, 'src')}")


class Packages(_Tree):
    def test_the_package_and_what_it_passes_on(self) -> None:
        path = self.program("allowed.my", ALLOWED)
        proc = self.with_gears("interp", path)
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), (ALLOWED_OUT, "", 0))

    def test_the_package_and_what_it_passes_on_built(self) -> None:
        path = self.program("allowed.my", ALLOWED)
        proc = self.with_gears("build", path, "-o", os.path.join(self.app, "prog"), *target_flags())
        self.assertEqual((proc.stderr, proc.returncode), ("", 0))

    def test_an_import_from_the_program_is_refused(self) -> None:
        for name, (line, module) in REFUSED.items():
            with self.subTest(form=name):
                path = self.program(name + ".my", line + "\n\nfun main() { }\n")
                proc = self.with_gears("check", path)
                self.assertEqual((proc.stdout, proc.returncode), ("", 1))
                self.assertTrue(proc.stderr.startswith(
                    f"module error: cannot import '{module}': the module is internal to package 'gears'\n"), proc.stderr)
                self.assertIn(f"{shown(path)}:1:", proc.stderr)

    def test_every_command_refuses_it(self) -> None:
        path = self.program("cmd.my", REFUSED["from"][0] + "\n\n#test(1)[1]\nfun id(n: int) -> int { return n }\n\nfun main() { }\n")
        want = "module error: cannot import 'gears.wire': the module is internal to package 'gears'\n"
        for command in (["check"], ["interp"], ["run"], ["build", "-o", os.path.join(self.app, "x")], ["test"], ["test", "--native"]):
            with self.subTest(command=" ".join(command)):
                proc = self.with_gears(command[0], path, *command[1:])
                self.assertEqual(proc.returncode, 1, proc.stdout)
                self.assertTrue(proc.stderr.startswith(want), proc.stderr)

    def test_an_import_from_another_package_is_refused(self) -> None:
        other = os.path.join(self.tmp, "mill")
        _write(other, {"mill.my": "from gears.wire import load\n\npub fun grind() -> int {\n    return load(1).weight\n}\n"})
        path = self.program("mill_app.my", "import mill\n\nfun main() {\n    print(mill.grind())\n}\n")
        proc = self.run_myla("check", path, "--stdlib", STDLIB_ROOT, "--package", f"gears={self.gears}/src", "--package", f"mill={other}")
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertTrue(proc.stderr.startswith(
            "module error: cannot import 'gears.wire': the module is internal to package 'gears'\n"), proc.stderr)
        self.assertIn("mill.my:1:6", proc.stderr)

    def test_a_file_of_the_package_is_checked_and_tested(self) -> None:
        for name in ("wire.my", "gears.my", "parts/tooth.my"):
            with self.subTest(file=name):
                path = os.path.join(self.gears, "src", *name.split("/"))
                proc = self.with_gears("check", path)
                self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("ok\n", "", 0))
        proc = self.with_gears("test", os.path.join(self.gears, "src", "wire.my"))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(proc.stdout.endswith("1/1 passed.\n"), proc.stdout)

    def test_the_manifest_beside_the_modules(self) -> None:
        # a package without a src/: its manifest is in the --package directory
        flat = os.path.join(self.tmp, "flat")
        _write(flat, {"myla.toml": '[package]\nversion = "1.0.0"\n[modules]\ninternal = ["inside"]\n',
                      "flat.my": "pub from .inside import f\n", "inside.my": "pub fun f() -> int {\n    return 1\n}\n"})
        good = self.program("flat_good.my", "import flat\nfun main() {\n    print(flat.f())\n}\n")
        bad = self.program("flat_bad.my", "import flat.inside as f\nfun main() { }\n")
        for package in (flat, f"flat={flat}"):
            with self.subTest(package=package):
                proc = self.run_myla("check", good, "--stdlib", STDLIB_ROOT, "--package", package)
                self.assertEqual((proc.stdout, proc.returncode), ("ok\n", 0), proc.stderr)
                proc = self.run_myla("check", bad, "--stdlib", STDLIB_ROOT, "--package", package)
                self.assertIn("cannot import 'flat.inside': the module is internal to package 'flat'", proc.stderr)

    def test_a_list_that_is_not_right(self) -> None:
        cases = {
            "not_an_array": ('internal = "wire"\n', "'modules.internal' must be an array of module paths, as [\"wire\", \"parts.*\"]", 5),
            "not_strings": ("internal = [1]\n", "'modules.internal' must be an array of module paths, as [\"wire\", \"parts.*\"]", 5),
            "unknown_key": ('hidden = ["wire"]\n', "unknown key 'hidden' in [modules] (it has internal, public and except)", 5),
            "a_star_alone": ('internal = ["*"]\n', "'*' in 'modules.internal' is no module path: write \"x\" for one module, \"x.*\" for all below it", 5),
            "a_star_inside": ('internal = ["a.*.b"]\n', "'a.*.b' in 'modules.internal' is no module path", 5),
            "a_file": ('internal = ["parts/tooth.my"]\n', "'parts/tooth.my' in 'modules.internal' is no module path", 5),
            "empty": ('internal = [""]\n', "'' in 'modules.internal' is no module path", 5),
            "public_not_an_array": ('public = "wire"\n', "'modules.public' must be an array of module paths, as [\"wire\", \"parts.*\"]", 5),
            "public_not_strings": ("public = [[]]\n", "'modules.public' must be an array of module paths, as [\"wire\", \"parts.*\"]", 5),
            "public_a_star_alone": ('public = ["*"]\n', "'*' in 'modules.public' is no module path: write \"x\" for one module, \"x.*\" for all below it", 5),
            "both": ('internal = ["wire"]\npublic = ["parts"]\n', BOTH, "6:1"),
            "both_the_other_way": ('public = ["parts"]\n\n  internal = ["wire"]\n', BOTH, "7:3"),
            "both_empty": ("public = []\ninternal = []\n", BOTH, "6:1"),
            "except_not_an_array": ('internal = ["parts.*"]\nexcept = "parts.tooth"\n', "'modules.except' must be an array of module paths, as [\"wire\", \"parts.*\"]", 6),
            "except_a_star_alone": ('except = ["*"]\ninternal = ["parts.*"]\n', "'*' in 'modules.except' is no module path", 5),
            "except_alone": ('except = ["parts.tooth"]\n', EXCEPT_ALONE, "5:1"),
            "except_alone_and_empty": ("except = []\n", EXCEPT_ALONE, "5:1"),
            "both_and_except": ('public = ["parts"]\nexcept = []\ninternal = ["wire"]\n', BOTH, "7:1"),
            "no_table": ("", "", 0),
            "syntax": ("internal = [\n", "", 0),
        }
        use = self.program("uses.my", "import gears\nfun main() { }\n")
        for name, (text, message, line) in cases.items():
            with self.subTest(case=name):
                top = os.path.join(self.tmp, "bad", name)
                shutil.copytree(self.gears, top)
                manifest = '[package]\nname = "gears"\nversion = "1.0.0"\n[modules]\n' + text
                _write(top, {"myla.toml": manifest})
                proc = self.with_gears("check", use, package=os.path.join(top, "src"))
                if name == "no_table":
                    self.assertEqual((proc.stdout, proc.returncode), ("ok\n", 0), proc.stderr)
                    continue
                self.assertEqual(proc.returncode, 1, proc.stdout)
                self.assertTrue(proc.stderr.startswith("manifest error: " + message), proc.stderr)
                self.assertIn(shown(os.path.join(top, "myla.toml")) + f":{line or 6}{'' if isinstance(line, str) else ':'}", proc.stderr)
                # the project tool says the same of the project itself
                proc = self.run_myla("check", cwd=top)
                self.assertEqual(proc.returncode, 1, proc.stdout)
                self.assertTrue(proc.stderr.startswith("manifest error: " + message), proc.stderr)

    def test_a_pattern_that_names_no_module(self) -> None:
        # the project tool looks: a misspelt path would hide nothing
        top = os.path.join(self.tmp, "misspelt")
        shutil.copytree(self.gears, top)
        # (the folder's root module is `parts`, not `parts.parts`)
        for pattern in ("wires", "part.*", "wire.*", "gears.wire", "parts.parts"):
            with self.subTest(pattern=pattern):
                _write(top, {"myla.toml": f'[package]\nname = "gears"\nversion = "1.0.0"\n[modules]\ninternal = ["wire", "{pattern}"]\n'})
                proc = self.run_myla("check", cwd=top)
                self.assertEqual(proc.returncode, 1, proc.stdout)
                self.assertTrue(proc.stderr.startswith(f"manifest error: '{pattern}' in 'modules.internal' names no module of the package\n"), proc.stderr)

    def test_a_cached_program_after_the_list_changed(self) -> None:
        top = os.path.join(self.tmp, "cached")
        shutil.copytree(self.gears, top)
        _write(top, {"myla.toml": GEAR_MANIFEST.replace('"wire", ', "")})
        path = self.program("cached.my", "import gears.wire as wire\n\nfun main() {\n    print(wire.load(4).weight)\n}\n")
        env = {**_env(), "XDG_CACHE_HOME": os.path.join(self.tmp, "cache"), "LOCALAPPDATA": os.path.join(self.tmp, "cache")}
        argv = ("run", path, "--stdlib", STDLIB_ROOT, "--package", f"gears={top}/src")
        for _ in range(2):
            proc = self.run_myla(*argv, env=env)
            self.assertEqual((proc.stdout, proc.returncode), ("4\n", 0), proc.stderr)
        _write(top, {"myla.toml": GEAR_MANIFEST})
        proc = self.run_myla(*argv, env=env)
        self.assertEqual((proc.stdout, proc.returncode), ("", 1))
        self.assertIn("internal to package 'gears'", proc.stderr)

    def test_a_project_and_its_dependency(self) -> None:
        proj = os.path.join(self.tmp, "proj")
        _write(proj, {"myla.toml": '[package]\nname = "proj"\nversion = "0.1.0"\n[dependencies]\ngears = { path = "../gears" }\n'
                                   '[modules]\ninternal = ["own"]\n',
                      "src/main.my": "import gears\nfrom .own import x\n\nfun main() {\n    print(gears.turned(x()))\n}\n",
                      "src/own.my": "pub fun x() -> int {\n    return 1\n}\n",
                      # a project's tests are the project's
                      "tests/own_test.my": "import own\n\n#test\nfun it_is_one() {\n    assert(own.x() == 1)\n}\n"})
        proc = self.run_myla("interp", cwd=proj)
        self.assertEqual((proc.stdout, proc.returncode), ("4\n", 0), proc.stderr)
        proc = self.run_myla("test", cwd=proj)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        _write(proj, {"src/main.my": "from gears.wire import load\n\nfun main() { }\n"})
        proc = self.run_myla("check", cwd=proj)
        self.assertIn("module error: cannot import 'gears.wire': the module is internal to package 'gears'", proc.stderr)


class PublicList(_Tree):
    """The package with a list of its public modules: `parts` and all below
    `deep`, and the root module without being named."""

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        _write(cls.gears, {"myla.toml": PUBLIC_MANIFEST})

    def copy(self, name: str, public: str) -> str:
        top = os.path.join(self.tmp, name)
        shutil.copytree(self.gears, top)
        _write(top, {"myla.toml": PUBLIC_MANIFEST.replace(PUBLIC, public)})
        return top

    def refused(self, proc: subprocess.CompletedProcess, module: str, words: str = "package 'gears'") -> None:
        self.assertEqual((proc.stdout, proc.returncode), ("", 1))
        self.assertTrue(proc.stderr.startswith(
            f"module error: cannot import '{module}': the module is internal to {words}\n"), proc.stderr)
        self.assertTrue(proc.stderr.endswith("\nnote: its package's myla.toml doesn't list it under [modules] public\n"), proc.stderr)

    def test_what_is_listed_and_the_root_module(self) -> None:
        path = self.program("allowed.my", "from gears.deep.inner.tooth import one\n" + ALLOWED)
        proc = self.with_gears("interp", path)
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), (ALLOWED_OUT, "", 0))

    def test_what_is_not_listed_is_refused(self) -> None:
        for name in ("from", "import_as", "import_path", "pub_from", "below_a_folder_below"):
            line, module = REFUSED[name]
            with self.subTest(form=name):
                path = self.program(name + ".my", line + "\n\nfun main() { }\n")
                self.refused(self.with_gears("check", path), module)

    def test_every_command_refuses_it(self) -> None:
        path = self.program("cmd.my", REFUSED["from"][0] + "\n\nfun main() { }\n")
        for command in (["interp"], ["run"], ["build", "-o", os.path.join(self.app, "x")], ["test"]):
            with self.subTest(command=command[0]):
                self.refused(self.with_gears(command[0], path, *command[1:]), "gears.wire")

    def test_the_package_s_own_files(self) -> None:
        for name in ("wire.my", "gears.my", "parts/tooth.my"):
            with self.subTest(file=name):
                proc = self.with_gears("check", os.path.join(self.gears, "src", *name.split("/")))
                self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("ok\n", "", 0))
        proc = self.run_myla("test", cwd=self.gears)           # its own build reads the list too
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_an_empty_list_leaves_the_root_module(self) -> None:
        for name, public in (("empty", "[]"), ("root", '["gears"]')):     # and the root module may be named
            with self.subTest(public=public):
                src = os.path.join(self.copy(name, public), "src")
                root = self.program("root.my", "import gears\n\nfun main() {\n    print(gears.turned(2))\n}\n")
                proc = self.with_gears("interp", root, package=src)
                self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("7\n", "", 0))
                parts = self.program("parts.my", "import gears.parts\n\nfun main() { }\n")
                self.refused(self.with_gears("check", parts, package=src), "gears.parts")

    def test_a_pattern_that_names_no_module(self) -> None:
        for i, pattern in enumerate(("part", "part.*", "gears.wire")):
            with self.subTest(pattern=pattern):
                proc = self.run_myla("check", cwd=self.copy(f"misspelt{i}", f'["parts", "{pattern}"]'))
                self.assertEqual(proc.returncode, 1, proc.stdout)
                self.assertTrue(proc.stderr.startswith(f"manifest error: '{pattern}' in 'modules.public' names no module of the package\n"), proc.stderr)
                self.assertIn("myla.toml:6:10", proc.stderr)

    def test_a_project_s_dependency(self) -> None:
        proj = os.path.join(self.tmp, "proj")
        _write(proj, {"myla.toml": '[package]\nname = "proj"\nversion = "0.1.0"\n[dependencies]\ngears = { path = "../gears" }\n',
                      "src/main.my": "import gears\n\nfun main() {\n    print(gears.turned(1))\n}\n"})
        proc = self.run_myla("interp", cwd=proj)
        self.assertEqual((proc.stdout, proc.returncode), ("4\n", 0), proc.stderr)
        _write(proj, {"src/main.my": "from gears.wire import load\n\nfun main() { }\n"})
        self.refused(self.run_myla("check", cwd=proj), "gears.wire")

    def test_a_cached_program_after_the_list_changed(self) -> None:
        top = self.copy("cached", '["wire"]')
        path = self.program("cached.my", "import gears.wire as wire\n\nfun main() {\n    print(wire.load(4).weight)\n}\n")
        env = {**_env(), "XDG_CACHE_HOME": os.path.join(self.tmp, "cache"), "LOCALAPPDATA": os.path.join(self.tmp, "cache")}
        argv = ("run", path, "--stdlib", STDLIB_ROOT, "--package", f"gears={top}/src")
        for _ in range(2):
            proc = self.run_myla(*argv, env=env)
            self.assertEqual((proc.stdout, proc.returncode), ("4\n", 0), proc.stderr)
        _write(top, {"myla.toml": PUBLIC_MANIFEST})
        self.refused(self.run_myla(*argv, env=env), "gears.wire")

    def test_a_library_s_root_module(self) -> None:
        lib = os.path.join(self.tmp, "lib")
        shutil.copytree(os.path.join(STDLIB_ROOT, "std"), os.path.join(lib, "std"))
        _write(lib, {"nn/myla.toml": '[package]\nname = "nn"\nversion = "1.0.0"\n[modules]\npublic = []\n',
                     "nn/sums.my": "pub fun s() -> int {\n    return 3\n}\n",
                     "nn/nn.my": "pub from .sums import s\n"})
        proc = self.run_myla("interp", self.program("nn_root.my", "import nn\nfun main() {\n    print(nn.s())\n}\n"), "--stdlib", lib)
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("3\n", "", 0))
        proc = self.run_myla("check", self.program("nn_sums.my", "import nn.sums\nfun main() { }\n"), "--stdlib", lib)
        self.refused(proc, "nn.sums", "the neural network library")

    def test_the_documentation_tool(self) -> None:
        self.assertEqual(_documented(self.gears), ["gears", "gears.parts", "gears.deep.inner.other"])
        self.assertEqual(_documented(self.copy("doc_empty", "[]")), ["gears"])


class Except(_Tree):
    """`except` beside either list."""

    def package(self, name: str, lists: str) -> str:
        top = os.path.join(self.tmp, name)
        shutil.copytree(self.gears, top, dirs_exist_ok=True)
        _write(top, {"myla.toml": f'[package]\nname = "gears"\nversion = "1.0.0"\n[modules]\n{lists}\n'})
        return top

    def imports(self, top: str, module: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
        path = self.program("one.my", f"import {module} as m\n\nfun main() {{ }}\n")
        return self.run_myla("check" if env is None else "run", path, "--stdlib", STDLIB_ROOT, "--package", f"gears={top}/src", env=env)

    def assert_reached(self, top: str, visible: list[str], hidden: dict[str, str]) -> None:
        for module in visible:
            with self.subTest(visible=module):
                proc = self.imports(top, module)
                self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("ok\n", "", 0))
        for module, why in hidden.items():
            with self.subTest(hidden=module):
                proc = self.imports(top, module)
                self.assertEqual((proc.stdout, proc.returncode), ("", 1))
                self.assertTrue(proc.stderr.startswith(
                    f"module error: cannot import '{module}': the module is internal to package 'gears'\n"), proc.stderr)
                self.assertTrue(proc.stderr.endswith(f"\nnote: its package's myla.toml {why}\n"), proc.stderr)
        proc = self.run_myla("check", cwd=top)                 # the package's own build takes the lists
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("", "", 0))
        self.assertEqual(_documented(top), [m for m in ("gears", "gears.wire", "gears.parts", "gears.parts.tooth", "gears.deep.inner.other") if m in visible])

    def test_out_of_the_internal_modules(self) -> None:
        listed = "lists it under [modules] internal"
        self.assert_reached(self.package("open", 'internal = ["wire", "parts.*", "deep.*"]\nexcept = ["parts.tooth", "deep.inner.*"]'),
                            ["gears", "gears.parts", "gears.parts.tooth", "gears.deep.inner.other", "gears.deep.inner.tooth"],
                            {"gears.wire": listed, "gears.parts.more.rim": listed})

    def test_out_of_the_public_modules(self) -> None:
        self.assert_reached(self.package("closed", 'except = ["parts.more.*", "deep.inner.tooth"]\npublic = ["parts.*", "deep.*"]'),
                            ["gears", "gears.parts.tooth", "gears.deep.inner.other"],
                            {"gears.parts.more.rim": "lists it under [modules] except",
                             "gears.deep.inner.tooth": "lists it under [modules] except",
                             "gears.parts": "doesn't list it under [modules] public",
                             "gears.wire": "doesn't list it under [modules] public"})

    def test_an_empty_except(self) -> None:
        self.assert_reached(self.package("none", 'internal = ["wire"]\nexcept = []'), ["gears", "gears.parts", "gears.parts.tooth", "gears.deep.inner.other"],
                            {"gears.wire": "lists it under [modules] internal"})

    def test_what_the_package_s_own_build_refuses(self) -> None:
        cases = {
            "no_module": ('internal = ["parts.*"]\nexcept = ["parts.teeth"]', "'parts.teeth' in 'modules.except' names no module of the package"),
            "a_folder_s_root": ('internal = ["parts.*"]\nexcept = ["parts.parts"]', "'parts.parts' in 'modules.except' names no module of the package"),
            "not_covered": ('internal = ["parts.*"]\nexcept = ["wire"]', "'wire' in 'modules.except' takes out what isn't listed: no pattern in 'modules.internal' covers it"),
            "the_folder_itself": ('public = ["parts.*"]\nexcept = ["parts"]', "'parts' in 'modules.except' takes out what isn't listed: no pattern in 'modules.public' covers it"),
            "wider_than_the_list": ('internal = ["parts.tooth", "parts.more.*"]\nexcept = ["parts.*"]', "'parts.*' in 'modules.except' takes out what isn't listed: no pattern in 'modules.internal' covers it"),
            "root": ('public = ["parts.*"]\nexcept = ["gears"]', "'gears' in 'modules.except' is the package's root module, which is always public"),
            "root_named": ('public = ["gears"]\nexcept = ["gears"]', "'gears' in 'modules.except' is the package's root module, which is always public"),
        }
        for name, (lists, message) in cases.items():
            with self.subTest(case=name):
                proc = self.run_myla("check", cwd=self.package("bad_" + name, lists))
                self.assertEqual(proc.returncode, 1, proc.stdout)
                self.assertTrue(proc.stderr.startswith("manifest error: " + message), proc.stderr)
                self.assertIn("myla.toml:6:10", proc.stderr)

    def test_the_root_module_of_a_dependency_stays_public(self) -> None:
        # the package's own build says it is wrong; a program that only uses
        # the package gets what the list means
        proc = self.imports(self.package("rooted", 'public = ["gears"]\nexcept = ["gears"]'), "gears")
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("ok\n", "", 0))

    def test_a_cached_program_after_except_changed(self) -> None:
        cache = os.path.join(self.tmp, "cache")
        env = {**_env(), "XDG_CACHE_HOME": cache, "LOCALAPPDATA": cache}
        top = self.package("cached", 'internal = ["parts.*"]\nexcept = ["parts.tooth"]')
        proc = self.imports(top, "gears.parts.tooth", env)
        self.assertEqual((proc.stderr, proc.returncode), ("", 0))
        self.package("cached", 'internal = ["parts.*"]')
        proc = self.imports(top, "gears.parts.tooth", env)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("cannot import 'gears.parts.tooth'", proc.stderr)


class LibraryRoot(_Tree):
    """A library root of the test's own: the repository's `std` with a module
    and a list added, a `ui` and an `nn` of its own."""

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls.lib = os.path.join(cls.tmp, "lib")
        shutil.copytree(os.path.join(STDLIB_ROOT, "std"), os.path.join(cls.lib, "std"))
        manifest = '[package]\nname = "{}"\nversion = "1.0.0"\n[modules]\ninternal = ["{}"]\n'
        _write(cls.lib, {
            "std/myla.toml": manifest.format("std", "hidden"),
            "std/hidden.my": "pub fun h() -> int {\n    return 1\n}\n",
            "std/shows.my": "pub from .hidden import h\n",
            "ui/myla.toml": manifest.format("ui", "cells.*"),
            "ui/cells/cell.my": "import std.shows as shows\npub fun c() -> int {\n    return shows.h()\n}\n",
            "ui/cells/cells.my": "pub from .cell import c\n",
            "ui/peeks.my": "import std.hidden as h\n",
            "nn/myla.toml": manifest.format("nn", "sums"),
            "nn/sums.my": "pub fun s() -> int {\n    return 3\n}\n",
            "nn/nn.my": "pub from .sums import s\n",
        })

    def check(self, source: str, lib: str = "") -> subprocess.CompletedProcess:
        return self.run_myla("check", self.program("x.my", source), "--stdlib", lib or self.lib)

    def test_each_library_s_list(self) -> None:
        for line, name, words in (("import std.hidden as h", "std.hidden", "the standard library"),
                                  ("from ui.cells.cell import c", "ui.cells.cell", "the UI library"),
                                  ("import nn.sums", "nn.sums", "the neural network library")):
            with self.subTest(module=name):
                proc = self.check(line + "\nfun main() { }\n")
                self.assertTrue(proc.stderr.startswith(
                    f"module error: cannot import '{name}': the module is internal to {words}\n"), proc.stderr)
        proc = self.check("import ui.peeks as p\nfun main() { }\n")    # ui is another package than std
        self.assertTrue(proc.stderr.startswith(
            "module error: cannot import 'std.hidden': the module is internal to the standard library\n"), proc.stderr)
        proc = self.check("import std.shows as a\nimport ui.cells as b\nimport nn\nfun main() {\n    print(a.h() + b.c() + nn.s())\n}\n")
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("ok\n", "", 0))

    def test_a_module_of_the_library_as_the_entry(self) -> None:
        for name in ("std/hidden.my", "std/shows.my", "ui/cells/cell.my", "nn/nn.my"):
            with self.subTest(file=name):
                path = os.path.join(self.lib, *name.split("/"))
                for flags in (["--stdlib", self.lib], []):     # and by its own tree
                    proc = self.run_myla("check", path, *flags)
                    self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("ok\n", "", 0))

    def test_a_root_without_manifests(self) -> None:
        bare = os.path.join(self.tmp, "bare")
        shutil.copytree(self.lib, bare)
        for name in ("std", "ui", "nn"):
            os.remove(os.path.join(bare, name, "myla.toml"))
        proc = self.check("import std.hidden as h\nimport ui.cells.cell as c\nimport nn.sums as n\nfun main() { }\n", bare)
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("ok\n", "", 0))

    def test_the_program_s_own_modules_of_a_library_s_name(self) -> None:
        # a program's own `ui/` isn't the UI library
        own = os.path.join(self.app, "own")
        _write(own, {"main.my": "import ui.cells.cell as c\nfun main() {\n    print(c.x())\n}\n",
                     "ui/cells/cell.my": "pub fun x() -> int {\n    return 9\n}\n"})
        proc = self.run_myla("interp", os.path.join(own, "main.my"), "--stdlib", self.lib)
        self.assertEqual((proc.stdout, proc.returncode), ("9\n", 0), proc.stderr)


# A package whose public modules pass items on from internal ones, under
# their names and others, and what a program that uses it wrongly is told.
MAIL_FILES = {
    "myla.toml": '[package]\nname = "mail"\nversion = "1.0.0"\n[modules]\ninternal = ["message", "wire", "box.*"]\n',
    "mail.my": """\
// mail: letters.

pub from .message import Letter, letter, secret, Stamp as Mark
from .wire import Wire, sent
import .box.slot as slot

// How many `l` is.
pub fun count(l: Letter) -> int {
    return sent(l) + slot.room()
}
""",
    "message.my": """\
// mail.message: internal.

from .wire import Wire

// A letter.
#derive(Eq)
pub struct Letter {
    // what it says
    text: str,
    priv seen: bool,
}

// What a program can't name.
pub struct Secret { n: int }

pub enum Stamp { Red, Blue }

impl Letter {
    // Its length.
    #test(Letter { text: "ab", seen: false })[2]
    fun size(self) -> int { return self.text.len() }
}

impl Format for Letter {
    fun format(self, spec: str) -> str { return self.text }
}

impl Wire for Letter {
    fun bytes(self) -> int { return 1 }
}

impl Secret {
    fun it(self) -> int { return self.n }
}

// A letter that says `text`.
#test("a")[Letter { text: "a", seen: false }]
pub fun letter(text: str) -> Letter { return Letter { text: text, seen: false } }

pub fun secret() -> Secret { return Secret { n: 1 } }

pub fun unlisted() { }
""",
    "wire.my": """\
pub from .message import Letter

pub trait Wire { fun bytes(self) -> int }

pub fun sent<T: Wire>(x: T) -> int { return x.bytes() }

impl Letter {
    // Whether it is empty.
    fun blank(self) -> bool { return self.text == "" }
}

impl bool {
    // One for true.
    fun flag(self) -> int { return if self { 1 } else { 0 } }
}

impl Wire for bool {
    fun bytes(self) -> int { return 1 }
}
""",
    "box/box.my": "pub from .slot import Slot\npub from ..message import Letter, Stamp\n",
    "box/slot.my": "pub struct Slot { at: int }\n\npub fun room() -> int { return 0 }\n",
}


class PassedOn(_Tree):
    """What a public module passes on from an internal one is the public
    module's to a program: in a message and in the reference (MYLA-2140)."""

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls.mail = os.path.join(cls.tmp, "mail")
        _write(cls.mail, MAIL_FILES)

    def told(self, source: str, mail: str = "", *flags: str) -> str:
        """The first line of what `check` says of the program `source`."""
        proc = self.run_myla("check", self.program("mail_app.my", source), "--package", f"mail={mail or self.mail}", *flags)
        self.assertEqual((proc.stdout, proc.returncode), ("", 1))
        return proc.stderr.split("\n")[0]

    def test_a_message_names_the_public_module(self) -> None:
        wrong = "cannot assign value of type '{}' to binding of type 'int32'"
        for imports, value, name in (
                ("import mail", 'mail.letter("a")', "mail.Letter"),
                ("import mail", '[mail.letter("a")]', "[mail.Letter]"),
                ("import mail", "mail.Mark.Red", "mail.Mark"),                  # by the name it has there
                ("import mail.box as box", "box.Stamp.Red", "box.Stamp"),       # (`mail` isn't loaded)
                ("import mail.box as box\nimport mail", "box.Stamp.Red", "mail.Mark"),    # the nearest above it, not the first
                ("import mail", "mail.secret()", "message.Secret")):            # none passes it on
            with self.subTest(value=value):
                self.assertEqual(self.told(f"{imports}\n\nfun main() {{\n    let n: int = {value}\n}}\n"),
                                 "type error: " + wrong.format(name))

    def test_a_function_and_a_method(self) -> None:
        self.assertEqual(self.told("import mail\n\nfun main() {\n    let l = mail.letter()\n}\n"),
                         "type error: function 'mail.letter' expects 1 argument(s), got 0")
        self.assertEqual(self.told('import mail\n\nfun main() {\n    mail.letter("a").nope()\n}\n'),
                         "type error: type 'mail.Letter' has no method 'nope'")

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_a_native_case_takes_the_public_module_s_type(self) -> None:
        # MYLA-2355: the harness imports the types of a case's value, from
        # where a program can
        box = "import mail.box as box\n\n#test()[box.Stamp.Blue]\nfun stamp() -> box.Stamp { return box.Stamp.Blue }\n"
        mail = """import mail
from mail import Mark

#test("a")[mail.letter("a")]
#test("a")[mail.letter("b")]
fun a_letter(text: str) -> mail.Letter { return mail.letter(text) }

#test(true)[Some(Mark.Red)]
#test(false)[None]
fun mark(red: bool) -> Option<Mark> { return if red { Some(Mark.Red) } else { None } }
"""
        for name, source, passed in (("by_the_box.my", box, "1/1"), ("by_the_root.my", mail, "3/4")):
            with self.subTest(program=name):
                path = self.program(name, source)
                interp, native = (self.run_myla("test", path, "--package", f"mail={self.mail}", *flags) for flags in ([], ["--native"]))
                self.assertIn(f"{passed} passed.", interp.stdout, interp.stderr)
                self.assertEqual((native.stdout, native.stderr, native.returncode), (interp.stdout, interp.stderr, interp.returncode))

    def both_tests(self, path: str, passed: str, *flags: str) -> str:
        """What `myla test` reports of `path`, native as interpreted."""
        interp, native = (self.run_myla("test", path, *flags, *more) for more in ([], ["--native"]))
        self.assertIn(f"{passed} passed.", interp.stdout, interp.stderr)
        self.assertEqual((native.stdout, native.stderr, native.returncode), (interp.stdout, interp.stderr, interp.returncode))
        return interp.stdout

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_a_native_case_on_a_value_that_holds_a_private_type(self) -> None:
        # MYLA-2356: a field's type that its module doesn't export, and one of
        # an internal module that no public one passes on, compared and shown
        _write(self.app, {"vault.my": """struct Secret { code: int }

enum State { Shut, Open(Secret) }

pub struct Vault { name: str, state: State, codes: [int: Secret] }

pub fun vault(name: str, code: int) -> Vault { return Vault { name: name, state: State.Open(Secret { code: code }), codes: [1: Secret { code: 7 }] } }
"""})
        safe = os.path.join(self.tmp, "safe")
        _write(safe, {"myla.toml": '[package]\nname = "safe"\nversion = "0.1.0"\n[modules]\ninternal = ["inner"]\n',
                      "safe.my": "pub from .inner import Safe, safe\n",
                      "inner.my": "pub enum Lock { Key(int), None }\n\npub struct Safe { lock: Lock }\n\npub fun safe(n: int) -> Safe { return Safe { lock: Lock.Key(n) } }\n"})
        path = self.program("bank.my", """import .vault as vault
import safe

#test("a", 1)[vault.vault("a", 1)]
#test("a", 1)[vault.vault("a", 2)]
fun made(name: str, code: int) -> vault.Vault { return vault.vault(name, code) }

#test(4)[safe.safe(4)]
#test(4)[safe.safe(5)]
fun locked(n: int) -> safe.Safe { return safe.safe(n) }
""")
        shown = self.both_tests(path, "2/4", "--package", f"safe={safe}")
        self.assertIn("got safe$inner$Safe { lock: safe$inner$Lock.Key(4) }", shown)
        self.assertIn("state: vault$State.Open(vault$Secret { code: 2 })", shown)

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_a_native_case_tells_the_library_s_type_from_the_program_s(self) -> None:
        # MYLA-1278: a program's own `ui/geometry.my` beside the library's, a type
        # of one name in each
        home = os.path.join(self.tmp, "own_view")
        _write(home, {"ui/geometry.my": "pub enum HAlign { Top, Bottom(int) }\n",
                      "app.my": """import ui
import ui.geometry as own

#test()[ui.HAlign.Leading]
#test()[ui.HAlign.Trailing]
fun library() -> ui.HAlign { return ui.HAlign.Leading }

#test(1)[own.HAlign.Bottom(1)]
#test(1)[own.HAlign.Top]
fun program(n: int) -> own.HAlign { return own.HAlign.Bottom(n) }
"""})
        shown = self.both_tests(os.path.join(home, "app.my"), "2/4")
        self.assertIn("got ui$$geometry$HAlign.Bottom(1)", shown)

    def test_inside_the_package_a_part_has_its_own_name(self) -> None:
        path = os.path.join(self.tmp, "inside", "mail.my")
        _write(os.path.dirname(path), {**MAIL_FILES, "mail.my": "from .message import letter\n\nfun f() -> int {\n    return letter(\"a\")\n}\n"})
        proc = self.run_myla("check", path)
        self.assertIn("message.Letter", proc.stderr.split("\n")[0])
        self.assertEqual(proc.returncode, 1)

    def test_the_hint_that_names_a_type_s_module(self) -> None:
        lib = os.path.join(self.tmp, "lib")
        shutil.copytree(os.path.join(STDLIB_ROOT, "std"), os.path.join(lib, "std"))
        _write(lib, {"std/myla.toml": '[package]\nname = "std"\nversion = "1.0.0"\n[modules]\ninternal = ["post.*"]\n',
                     "std/post/post.my": "pub from .part import Card\n",
                     "std/post/part.my": "#derive(Eq)\npub struct Card { n: int }\n\nimpl Format for Card {\n    fun format(self, spec: str) -> str { return \"card\" }\n}\n"})
        self.assertEqual(self.told("from std.post import Card\n\nimpl Eq for Card {\n    fun eq(self, other: Card) -> bool { return true }\n}\n\nfun main() { }\n",
                                   "", "--stdlib", lib),
                         "type error: type 'post.Card' derives Eq in std.post: it can't have an explicit 'impl Eq for post.Card'")
        proc = self.run_myla("check", self.program("twice.my", "from std.post import Card\n\nimpl Format for Card {\n    fun format(self, spec: str) -> str { return \"\" }\n}\n\nfun main() { }\n"),
                             "--stdlib", lib)
        self.assertIn("note: the other impl is std.post's, at ", proc.stderr)

    def documented(self, *flags: str) -> dict[str, list[dict]]:
        files = [os.path.join(self.mail, *f.split("/")) for f in ("mail.my", "message.my", "wire.my", "box/box.my", "box/slot.my")]
        proc = subprocess.run([myla_tool("tools/doc/main.my", "doc"), *flags, *files], capture_output=True, text=True, timeout=300)
        self.assertEqual((proc.stderr, proc.returncode), ("", 0))
        return {m["name"]: m["items"] for m in json.loads(proc.stdout)}

    def test_the_reference_lists_what_a_module_passes_on(self) -> None:
        api = self.documented()
        self.assertEqual(list(api), ["mail", "mail.box"])
        shown = [(i["kind"], i["signature"], [m["name"] for m in i["members"]]) for i in api["mail"]]
        self.assertEqual(shown, [
            ("function", "fun count(l: Letter) -> int", []),
            ("struct", "struct Letter", ["text"]),
            ("impl", "impl Letter", ["size"]),
            ("impl", "impl Format for Letter", ["format"]),
            ("impl", "impl Letter", ["blank"]),                  # in another part than the type
            ("function", "fun letter(text: str) -> Letter", []),
            ("function", "fun secret() -> Secret", []),
            ("enum", "enum Mark", ["Red", "Blue"]),              # by the name it has here
            ("impl", "impl bool", ["flag"]),                     # (`impl Wire for bool`: Wire is no program's)
        ])
        letter = api["mail"][1]
        self.assertEqual((letter["doc"], letter["members"][0]["doc"]), ("A letter.", "what it says"))
        # (the tool joins a path with `/`, on Windows too)
        self.assertEqual(letter["path"].replace("\\", "/"), os.path.join(self.mail, "message.my").replace("\\", "/"))
        self.assertEqual(api["mail"][0]["path"], "")             # the module's own file
        self.assertEqual(api["mail"][2]["members"][0]["tests"], ['#test(Letter { text: "ab", seen: false })[2]'])
        self.assertEqual(api["mail"][5]["tests"], ['#test("a")[Letter { text: "a", seen: false }]'])
        self.assertEqual([i["name"] for i in api["mail.box"] if i["kind"] != "impl"], ["Slot", "Letter", "Stamp"])

    def test_the_reference_with_the_internal_modules(self) -> None:
        api = self.documented("--internal")
        self.assertEqual(list(api), ["mail", "mail.message", "mail.wire", "mail.box", "mail.box.slot"])
        self.assertIn("unlisted", [i["name"] for i in api["mail.message"]])


def _patterns(library: str, key: str = "internal") -> list[str]:
    path = os.path.join(STDLIB_ROOT, library, "myla.toml")
    if not os.path.exists(path):
        return []
    with open(path, "rb") as fh:
        return tomllib.load(fh).get("modules", {}).get(key, [])


def _exists(library: str, pattern: str) -> bool:
    base = os.path.join(STDLIB_ROOT, library, *pattern.removesuffix(".*").split("."))
    if pattern.endswith(".*"):
        return os.path.isdir(base)
    return os.path.isfile(base + ".my") or os.path.isfile(os.path.join(base, os.path.basename(base) + ".my"))


def _internal(library: str) -> list[str]:
    """The files of the internal modules of `lib/<library>`."""
    def named(name: str, key: str) -> bool:
        return any(name == p or (p.endswith(".*") and name.startswith(p[:-1])) for p in _patterns(library, key))
    root = os.path.join(STDLIB_ROOT, library)
    out = []
    for folder, _, files in os.walk(root):
        for file in sorted(files):
            if not file.endswith(".my"):
                continue
            path = os.path.join(folder, file)
            parts = os.path.relpath(path, root)[:-3].split(os.sep)
            if len(parts) > 1 and parts[-1] == parts[-2]:
                parts.pop()
            if named(".".join(parts), "internal") and not named(".".join(parts), "except"):
                out.append(path)
    return out


# An `impl` of no trait on a built-in type, and a method in it.
_BUILT_IN_IMPL = re.compile(r"impl(<.*?>)? (\[.*\]|u?int\d*|float\d*|str|char|bool|StringBuilder) \{")
_METHOD = re.compile(r"    (?:async )?fun (\w+)")


def _public_methods(text: str) -> list[str]:
    """The methods without `priv` that a module's text puts on built-in types."""
    out = []
    inside = False
    for line in text.splitlines():
        if line[:1] not in ("", " "):
            inside = _BUILT_IN_IMPL.match(line) is not None
        if inside and (m := _METHOD.match(line)):
            out.append(m.group(1))
    return out


class Carried(_Tree):
    """The libraries of the repository, from its `lib/` and as the tools
    carry them."""

    def test_the_manifests(self) -> None:
        for library in ("std", "ui", "nn"):
            path = os.path.join(STDLIB_ROOT, library, "myla.toml")
            self.assertTrue(os.path.exists(path), path)
            with open(path, "rb") as fh:
                self.assertEqual(tomllib.load(fh)["package"]["name"], library)
            for pattern in _patterns(library) + _patterns(library, "public") + _patterns(library, "except"):
                with self.subTest(library=library, pattern=pattern):
                    self.assertTrue(_exists(library, pattern), f"{pattern} names no module of lib/{library}")
        self.assertIn("rt", _patterns("std"))

    def test_their_methods_on_built_in_types_are_private(self) -> None:
        # a public one could be called by every program that loads the module,
        # none of which can import it (D895, MYLA-2436)
        self.assertEqual(_public_methods("impl<T: Ord> [T] {\n    #inline\n    fun a(self) { }\n\n    priv fun b(self) { }\n}\n"
                                         "impl Eq for [int] {\n    fun c(self) { }\n}\nimpl Box {\n    fun d(self) { }\n}\n"
                                         "impl str {\n    fun e(self) { }\n}\n"), ["a", "e"])
        for library in ("std", "ui", "nn"):
            for path in _internal(library):
                with open(path, encoding="utf-8") as fh:
                    found = _public_methods(fh.read())
                self.assertEqual(found, [], path)
        self.assertGreater(len(_internal("std")), 60)

    def test_a_program_that_calls_one_of_them(self) -> None:
        path = self.program("pixels.my", "import std.image as image\n\nfun main() {\n    var to = [0u8]\n"
                            "    to.copy_runs(0, 1, [1u8], 0, 1, 1, 1)\n}\n")
        for flags in ([], ["--stdlib", STDLIB_ROOT]):
            with self.subTest(flags=flags):
                proc = self.run_myla("check", path, *flags)
                self.assertEqual((proc.stdout, proc.returncode), ("", 1))
                self.assertTrue(proc.stderr.startswith(
                    "type error: method 'copy_runs' of '[uint8]' is private to the standard library\n"), proc.stderr)

    def test_an_internal_module_of_std(self) -> None:
        path = self.program("rt.my", "import std.rt as rt\n\nfun main() { }\n")
        for flags in ([], ["--stdlib", STDLIB_ROOT]):          # carried, and from disk
            with self.subTest(flags=flags):
                proc = self.run_myla("check", path, *flags)
                self.assertEqual((proc.stdout, proc.returncode), ("", 1))
                self.assertTrue(proc.stderr.startswith(
                    "module error: cannot import 'std.rt': the module is internal to the standard library\n"), proc.stderr)

    def test_the_parts_of_a_module_of_std(self) -> None:
        # MYLA-2004: a folder's parts, also of a folder in a folder, whose
        # root and neighbours are public
        for part in ("std.regex.dfa", "std.image.jpeg.tables", "std.http.wire", "std.font.sfnt", "std.i18n.plural",
                     "std.compress.inflate", "std.data.xml.reader", "std.dbus.bus", "std.image.imgproc.pixels", "std.draw.canvas"):
            path = self.program("part.my", f"import {part} as part\n\nfun main() {{ }}\n")
            for flags in ([], ["--stdlib", STDLIB_ROOT]):
                with self.subTest(part=part, flags=flags):
                    proc = self.run_myla("check", path, *flags)
                    self.assertEqual((proc.stdout, proc.returncode), ("", 1))
                    self.assertTrue(proc.stderr.startswith(
                        f"module error: cannot import '{part}': the module is internal to the standard library\n"), proc.stderr)
        path = self.program("whole.my", "import std.regex\nimport std.http\nimport std.font\nimport std.i18n\nimport std.compress\nimport std.data.xml\nimport std.dbus\nimport std.image.jpeg\nimport std.draw\nimport std.image.imgproc\nimport std.image.png\nimport std.image\n\nfun main() { }\n")
        proc = self.run_myla("check", path, "--stdlib", STDLIB_ROOT)
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("ok\n", "", 0))

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_native_cases_with_the_types_of_split_modules(self) -> None:
        # MYLA-2355: each of these types lives in an internal part
        path = self.program("split.my", """import std.http as http
import std.font as font
import std.i18n as i18n
import std.compress as compress
import std.data.xml as xml
import std.dbus as dbus

#test("")[http.HttpError.TimedOut]
fun a(s: str) -> http.HttpError { return http.HttpError.TimedOut }

#test([])[Some(font.FontError.Truncated)]
fun b(f: [uint8]) -> Option<font.FontError> { return match font.parse(f) { Ok(x) => None, Err(e) => Some(e) } }

#test("n")[i18n.message("", "n").with_int("k", 1)]
fun c(key: str) -> i18n.Message { return i18n.message("", key).with_int("k", 1) }

#test([])[Err(compress.CompressError.Truncated)]
fun d(z: [uint8]) -> Result<[uint8], compress.CompressError> { return compress.inflate(z) }

#test("<a>b</a>")[Some(xml.element("a", [], [xml.Node.Text("b")]))]
fun e(s: str) -> Option<xml.Element> { return match xml.parse(s) { Ok(x) => Some(x), Err(e) => None } }

#test("b")[dbus.Value.Str("b")]
fun f(s: str) -> dbus.Value { return dbus.Value.Str(s) }
""")
        for flags in ([], ["--stdlib", STDLIB_ROOT]):          # carried, and from disk
            with self.subTest(flags=flags):
                interp, native = (self.run_myla("test", path, *flags, *more) for more in ([], ["--native"]))
                self.assertIn("6/6 passed.", interp.stdout, interp.stderr)
                self.assertEqual((native.stdout, native.stderr, native.returncode), (interp.stdout, interp.stderr, interp.returncode))


def _documented(package: str, *flags: str) -> list[str]:
    """The modules of the package `gears` in the folder `package` that the
    documentation tool documents."""
    files = [os.path.join(package, "src", *f.split("/")) for f in
             ("gears.my", "wire.my", "parts/parts.my", "parts/tooth.my", "deep/inner/other.my")]
    proc = subprocess.run([myla_tool("tools/doc/main.my", "doc"), *flags, *files], capture_output=True, text=True, timeout=300)
    if (proc.stderr, proc.returncode) != ("", 0):
        raise AssertionError(f"doc exits with {proc.returncode}: {proc.stderr}")
    return [m["name"] for m in json.loads(proc.stdout)]


class DocumentationTool(_Tree):
    def test_the_documentation_tool(self) -> None:
        self.assertEqual(_documented(self.gears), ["gears", "gears.parts", "gears.deep.inner.other"])
        self.assertEqual(_documented(self.gears, "--internal"),
                         ["gears", "gears.wire", "gears.parts", "gears.parts.tooth", "gears.deep.inner.other"])


if __name__ == "__main__":
    unittest.main()
