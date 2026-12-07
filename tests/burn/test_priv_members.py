"""Burn test: `priv` fields and methods, private to their package (D395, MYLA-1480).

A package is the standard library, the UI library (each library root's
folder), a `--package`, or the program's own modules. A `priv` field or
method is reached from every module of its package and from nowhere else:
outside it, a `priv` field can't be read, written or named in a struct
pattern, a type with one can't be built by a struct literal, and a `priv`
method can't be called. Unmarked members stay public; the derives, the
interpreter's report and the native test harness still reach every field.

Checked here, through the self-hosted CLI (`build/test-tools`), with a
`--package` (the error corpus's `shapes`, `examples/errors/packages/shapes`)
and a library root of the test's own, whose `std` is the repository's
standard library with two modules added and whose `ui` is two modules of the
test's own (the real lib/ui marks nothing until MYLA-1481):

- a program using each package's public members runs, interpreted and
  natively alike, and so do the package's own modules reaching each other's
  `priv` members, the derived `Eq`, `Hash` and `Json` of a type with a `priv`
  field included;
- a program reaching a `priv` member of each package is refused, by
  `myla check`, with the message the error corpus pins;
- inside a program, `priv` protects nothing (the program is one package);
- a failing `#test` case whose result holds a package's `priv` field reports
  the same value under `myla test` and `myla test --native` (the harness's
  generated code reads it, as the interpreter's report does).
"""
from __future__ import annotations

import os
import subprocess
import tempfile
import unittest

from ._native import CAN_BUILD_NATIVE, SKIP_REASON, run_argv, target_flags
from ._tools import STDLIB_ROOT, selfhost_tool

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))
SHAPES = os.path.join(_REPO, "examples", "errors", "packages", "shapes")

# Two modules added to the standard library: a type with `priv` members, and
# another module of std that reaches them (D395: std is one package).
STD_FILES = {
    "privdemo.my": """\
pub struct Meter {
    label: str,
    priv count: int,
}

impl Meter {
    fun count(self) -> int {
        return self.count
    }

    fun tick(var self) {
        self.bump(1)
    }

    priv fun bump(var self, by: int) {
        self.count += by
    }
}

pub fun meter(label: str) -> Meter {
    return Meter { label: label, count: 0 }
}
""",
    "privpeek.my": """\
from .privdemo import Meter

// another module of std: it reads and writes `Meter`'s `priv` members
pub fun reset_to(m: Meter, n: int) -> Meter {
    var out = Meter { label: m.label, count: 0 }
    out.bump(n)
    out.count += m.count - m.count
    return out
}
""",
}

# The UI library's folder of the test's library root: a module with `priv`
# members and another one of the library reaching them.
UI_FILES = {
    "cell.my": """\
pub struct Cell {
    priv value: int,
}

impl Cell {
    fun get(self) -> int {
        return self.value
    }

    priv fun set(var self, v: int) {
        self.value = v
    }
}

pub fun cell(v: int) -> Cell {
    return Cell { value: v }
}
""",
    "store.my": """\
from .cell import Cell

pub fun replaced(c: Cell, v: int) -> Cell {
    var d = c
    d.set(v + c.value)
    return d
}
""",
}

# A module of the package `shapes`' kind with derives, written beside the
# corpus's package in a copy of it.
DERIVED = """\
import std.json as json

#derive(Eq, Hash, Json)
pub struct Tag {
    name: str,
    priv weight: int,
}

#derive(Eq, Hash)
pub struct Boxed<T> {
    priv item: T,
}

pub fun tag(name: str, weight: int) -> Tag {
    return Tag { name: name, weight: weight }
}

pub fun boxed<T>(item: T) -> Boxed<T> {
    return Boxed { item: item }
}
"""

ALLOWED = """\
import std.json as json
from std.privdemo import meter
from std.privpeek import reset_to
from ui.cell import cell
from ui.store import replaced
from shapes import Circle, circle
import shapes.rules as rules
from shapes.derived import Tag, tag, boxed

fun describe(c: Circle) -> str {
    return match c {
        Circle { name } => f"{name}: {c.r()}"
    }
}

fun main() {
    var m = meter("door")
    m.tick()
    m.tick()
    print(m.count())
    print(reset_to(m, 7).count())
    print(m.label)
    print(replaced(cell(2), 3).get())
    let c = circle("unit", 1)
    print(c.area())
    print(c.grown(2).r())
    print(rules.radius_of(rules.doubled(c)))
    print(describe(c))
    print(c.name)
    print(tag("a", 1) == tag("a", 1))
    print(tag("a", 1) == tag("a", 2))
    var seen: [Tag: int] = [:]
    seen[tag("b", 2)] = 5
    print(seen.get_or(tag("b", 2), 0))
    print(boxed(3) == boxed(3))
    let text = json.encode(tag("c", 3))
    print(text)
    let back: Result<Tag, json.JsonError> = json.decode<Tag>(text)
    print(match back { Ok(t) => t == tag("c", 3), Err(e) => false })
}
"""

ALLOWED_OUT = "2\n7\ndoor\n5\n3\n3\n2\nunit: 1\nunit\ntrue\nfalse\n5\ntrue\n{\"name\":\"c\",\"weight\":3}\ntrue\n"

# Programs that reach a `priv` member of each package: the message's start.
REFUSED = {
    "std_field": ("from std.privdemo import meter\nfun main() {\n    print(meter(\"x\").count)\n}\n",
                  "field 'count' of 'privdemo.Meter' is private to the standard library"),
    "std_method": ("from std.privdemo import meter\nfun main() {\n    var m = meter(\"x\")\n    m.bump(2)\n}\n",
                   "method 'bump' of 'privdemo.Meter' is private to the standard library"),
    "std_literal": ("from std.privdemo import Meter\nfun main() {\n    let m = Meter { label: \"x\", count: 9 }\n}\n",
                    "cannot build 'privdemo.Meter' with a struct literal here: its field 'count' is private to the standard library"),
    "ui_field": ("from ui.cell import cell\nfun main() {\n    var c = cell(1)\n    c.value = 2\n}\n",
                 "field 'value' of 'cell.Cell' is private to the UI library"),
    "ui_method": ("from ui.cell import cell\nfun main() {\n    var c = cell(1)\n    c.set(2)\n}\n",
                  "method 'set' of 'cell.Cell' is private to the UI library"),
    "package_field": ("import shapes\nfun main() {\n    print(shapes.circle(\"x\", 1).r)\n}\n",
                      "field 'r' of 'shapes.Circle' is private to package 'shapes'"),
    "package_derived_literal": ("from shapes.derived import Tag\nfun main() {\n    let t = Tag { name: \"x\", weight: 1 }\n}\n",
                                "cannot build 'derived.Tag' with a struct literal here: its field 'weight' is private to package 'shapes'"),
    "package_generic_field": ("from shapes.derived import boxed\nfun main() {\n    print(boxed(1).item)\n}\n",
                              "field 'item' of 'derived.Boxed' is private to package 'shapes'"),
}

# Inside a program, `priv` protects nothing: its modules are one package.
OWN_MAIN = """\
from .counter import Counter, counter

fun main() {
    var c = counter()
    c.bump()
    c.n += 10
    print(c.n)
    let d = Counter { n: 1 }
    print(match d { Counter { n } => n })
}
"""
OWN_COUNTER = """\
pub struct Counter {
    priv n: int,
}

impl Counter {
    priv fun bump(var self) {
        self.n += 1
    }
}

pub fun counter() -> Counter {
    return Counter { n: 0 }
}
"""

# A failing case whose result holds a `priv` field of the package: the
# report shows it, interpreted and natively alike.
TESTED = """\
from shapes import Circle, circle

#test(2)[None]
fun maybe(r: int) -> Option<Circle> {
    return Some(circle("c", r))
}
"""


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class PrivMembers(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmp = tempfile.TemporaryDirectory()
        tmp = cls._tmp.name
        cls.myla = selfhost_tool("main")
        # the library root: std's files linked, two added; ui of its own
        cls.lib = os.path.join(tmp, "lib")
        std = os.path.join(cls.lib, "std")
        os.makedirs(std)
        for name in os.listdir(os.path.join(STDLIB_ROOT, "std")):
            os.symlink(os.path.join(STDLIB_ROOT, "std", name), os.path.join(std, name))
        cls._write(std, STD_FILES)
        cls._write(os.path.join(cls.lib, "ui"), UI_FILES)
        # the package: the corpus's `shapes`, with a module of derives
        cls.shapes = os.path.join(tmp, "shapes")
        os.makedirs(cls.shapes)
        for name in os.listdir(SHAPES):
            with open(os.path.join(SHAPES, name), encoding="utf-8") as fh:
                cls._write(cls.shapes, {name: fh.read()})
        cls._write(cls.shapes, {"derived.my": DERIVED})
        cls.app = os.path.join(tmp, "app")
        os.makedirs(cls.app)

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmp.cleanup()

    @staticmethod
    def _write(directory: str, files: dict[str, str]) -> None:
        os.makedirs(directory, exist_ok=True)
        for name, text in files.items():
            with open(os.path.join(directory, name), "w", encoding="utf-8") as fh:
                fh.write(text)

    def flags(self) -> list[str]:
        return ["--stdlib", self.lib, "--package", f"shapes={self.shapes}"]

    def myla_cmd(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([self.myla, *args, *self.flags()], capture_output=True, text=True,
                              cwd=self.app, stdin=subprocess.DEVNULL, timeout=300)

    def program(self, name: str, source: str) -> str:
        path = os.path.join(self.app, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(source)
        return path

    def run_both(self, path: str) -> tuple[str, str, int]:
        """(stdout, stderr, exit) of `myla interp`, which the native build's
        run must equal."""
        interp = self.myla_cmd("interp", path)
        binary = os.path.join(self.app, "prog")
        built = self.myla_cmd("build", path, "-o", binary, *target_flags())
        self.assertEqual(built.returncode, 0, built.stderr)
        argv, exe = run_argv(binary, path)
        native = subprocess.run(argv, executable=exe, capture_output=True, text=True, timeout=120)
        got = (interp.stdout, interp.stderr, interp.returncode)
        self.assertEqual((native.stdout, native.stderr, native.returncode), got)
        return got

    def test_the_public_members_and_the_package_s_own_modules(self):
        path = self.program("allowed.my", ALLOWED)
        self.assertEqual(self.run_both(path), (ALLOWED_OUT, "", 0))

    def test_a_program_can_t_reach_a_priv_member(self):
        for name, (source, message) in REFUSED.items():
            with self.subTest(program=name):
                proc = self.myla_cmd("check", self.program(name + ".my", source))
                self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                self.assertTrue(proc.stderr.startswith("type error: " + message), proc.stderr)
                self.assertIn("is declared 'priv' at ", proc.stderr)

    def test_the_package_s_own_files_check_as_entries(self):
        # an entry in the package is the package's (its path says so)
        for name in sorted(os.listdir(self.shapes)):
            with self.subTest(file=name):
                proc = self.myla_cmd("check", os.path.join(self.shapes, name))
                self.assertEqual((proc.returncode, proc.stdout.strip()), (0, "ok"), proc.stderr)
        for name in sorted(STD_FILES):
            with self.subTest(file=name):
                proc = self.myla_cmd("check", os.path.join(self.lib, "std", name))
                self.assertEqual((proc.returncode, proc.stdout.strip()), (0, "ok"), proc.stderr)

    def test_priv_protects_nothing_inside_a_program(self):
        own = os.path.join(self.app, "own")
        self._write(own, {"main.my": OWN_MAIN, "counter.my": OWN_COUNTER})
        self.assertEqual(self.run_both(os.path.join(own, "main.my")), ("11\n1\n", "", 0))

    def test_the_harness_reports_a_priv_field_as_the_interpreter_does(self):
        path = self.program("tested.my", TESTED)
        interp = self.myla_cmd("test", path)
        native = self.myla_cmd("test", path, "--native")
        self.assertEqual(interp.returncode, 1, interp.stdout + interp.stderr)
        self.assertIn("got Option.Some(shapes$shapes$Circle { name: 'c', r: 2 })", interp.stdout)
        self.assertEqual((native.stdout, native.returncode), (interp.stdout, interp.returncode), native.stderr)


if __name__ == "__main__":
    unittest.main()
