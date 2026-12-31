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
- a `priv` method on a built-in type is its package's own (MYLA-2391): a
  program's, a package's and std's of one name on one type run side by side,
  each module calling its own, a bound calling the trait's, the cases of
  `myla test` finding theirs; a method of the same package, or two public
  ones where both are seen, still repeat each other;
- two public methods of one name on one type are a duplicate only where the
  module of one sees the other's (MYLA-2435, D894): it imports it, itself or
  passed on, or that one is implicit. Otherwise each package calls its own, a
  third the one it imports, and a call that this doesn't decide is an error
  naming both; std.simd's `store`, which most of std's picture modules load,
  is the case at hand;
- a failing `#test` case whose result holds a package's `priv` field reports
  the same value under `myla test` and `myla test --native` (the harness's
  generated code reads it, as the interpreter's report does);
- a package's name (D400 as the owner revised it, MYLA-1503): `--package
  <dir>` without a name takes its myla.toml's `[package] name`, else its
  folder's (a package's `src/`: the folder above it); a folder whose name is
  no package name is an error there, which says to set one; the program is
  named the same way, so a package reaching its `priv` member is told
  `private to the program '<name>'`, and a program without a name still runs;
- a `--package` of the program's own name is another package, and a message
  about either's `priv` member says which it means (D988, MYLA-1505).
"""
from __future__ import annotations

import os
import subprocess
import tempfile
import unittest

from ._native import CAN_BUILD_NATIVE, SKIP_REASON, run_argv, shown, target_flags
from ._tools import STDLIB_ROOT, selfhost_tool

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))
SHAPES = os.path.join(_REPO, "examples", "errors", "packages", "shapes")

# Modules added to the standard library: a type with `priv` members, another
# module of std that reaches them (D395: std is one package), and one with
# `priv` and public methods on built-in types (MYLA-2391).
STD_FILES = {
    # loads `privlists`, and calls its public `stored`, for itself
    "behind.my": """\
import .privlists as lists

pub fun told() -> str {
    let say = [true].stored()
    return say
}
""",
    # passes it on
    "facade.my": """\
pub from .privlists import list_stored
""",
    "privlists.my": """\
impl [int] {
    priv fun add_ints(var self, k: int, twice: bool = false) {
        for i in 0..self.len() { self[i] += if twice { 2 * k } else { k } }
    }
}

impl<T> [T] {
    priv fun ends<S: Eq>(self, s: S) -> int {
        return if s == s { self.len() as int } else { 0 }
    }

    fun stored(self) -> str {
        return "std's stored"
    }
}

impl str {
    priv fun shout(self, mark: str) -> str {
        return self + mark
    }
}

pub fun raised(xs: [int]) -> [int] {
    var ys = xs
    ys.add_ints(100)
    ys.add_ints(k: 1000, twice: true)
    let add = ys.ends("a")
    ys.push(add)
    let louder = "std".shout(_)
    print(louder("!"))
    print("std".shout("?"))
    return ys
}

pub fun list_stored() -> str {
    return [1].stored()
}
""",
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
import std.data.json as json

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
import std.data.json as json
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

# The standard library's own internals (MYLA-1484): a cache's lists, a
# handle built by hand, a stream's descriptor, a window's backend, a helper.
STD_REFUSED = {
    "cache": ("import std.collections.cache as cache\nfun main() {\n    var c: cache.Lru<str, int> = cache.new(4)\n    c.slot_keys = []\n}\n",
              "field 'slot_keys' of 'cache.Lru' is private to the standard library"),
    "notifier": ("from std.task import Notifier\nfun main() {\n    let n = Notifier { id: 7i64 }\n}\n",
                 "cannot build 'task.Notifier' with a struct literal here: its field 'id' is private to the standard library"),
    "socket": ("from std.net import TcpStream\nfun raw(s: TcpStream) -> int {\n    return s.handle\n}\nfun main() { }\n",
               "field 'handle' of 'net.TcpStream' is private to the standard library"),
    "window": ("import std.window as window\nfun main() {\n    let w = window.headless(4, 4, 1.0)\n    let b = w.backend\n}\n",
               "field 'backend' of 'window.Window' is private to the standard library"),
    "bus": ("from std.dbus import Bus\nfun raw(b: Bus) {\n    let c = b.core\n}\nfun main() { }\n",
            "field 'core' of 'dbus.Bus' is private to the standard library"),
    "helper": ("import std.collections.heap as heap\nfun main() {\n    var h = heap.of([3, 1, 2])\n    h.sift_down(0)\n}\n",
               "method 'sift_down' of 'heap.Heap' is private to the standard library"),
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

# Methods named as std's `priv` ones (`privlists`) and the package's, on the
# same types (MYLA-2391). `stored` is the other way round: std's is public,
# the program's own is `priv`.
SAME_NAMES = """\
import std.privlists as lists
import shapes.words as words

trait Raise {
    fun add_ints(self, k: int) -> int
}

impl Raise for [int] {
    fun add_ints(self, k: int) -> int {
        var sum = k
        for x in self { sum += x }
        return sum
    }
}

impl<T> [T] {
    fun ends(self) -> str {
        return f"{self.len()} of the program's"
    }
}

impl [int] {
    #test([1, 2])["2 stored"]
    #test([7])["1 stored"]
    priv fun stored(self) -> str {
        return f"{self.len()} stored"
    }
}

impl str {
    #test("a", 2)["aa"]
    fun shout(self, times: int) -> str {
        var out = ""
        for _ in 0..times { out += self }
        return out
    }
}

fun through<T: Raise>(x: T) -> int {
    return x.add_ints(5)
}

fun main() {
    for x in lists.raised([1, 2]) { print(x) }
    print([1, 2].add_ints(10))
    print(through([1, 2]))
    print(["a"].ends())
    print("ab".shout(2))
    print(words.loud("ab"))
    print([1, 2, 3].stored())
    print(lists.list_stored())
}
"""

SAME_NAMES_OUT = ("std!\nstd?\n2101\n2102\n2\n13\n8\n1 of the program's\nabab\n<ab>\n"
                  "3 stored\nstd's stored\n")

# The package's module of them.
WORDS = """\
impl str {
    priv fun shout(self) -> str {
        return "<" + self + ">"
    }
}

pub fun loud(s: str) -> str {
    return s.shout()
}
"""

# The program of MYLA-2391: its method has the name of one of
# std.image.imgproc's helpers.
IMGPROC = """\
import std.image as image
import std.image.imgproc as imgproc

impl [int32] {
    fun add_ints(self) -> int {
        var sum = 0
        for x in self { sum += x }
        return sum
    }
}

fun main() {
    print([1, 2, 3].add_ints())
}
"""

# The same on a type of std: `pop` calls std's own `sift_down`.
HEAP = """\
import std.collections.heap as heap
from std.collections.heap import Heap

impl<T: Ord> Heap<T> {
    fun sift_down(self) -> str {
        return f"the program's, of {self.len()}"
    }
}

fun main() {
    var h = heap.of([3, 1, 2])
    print(h.sift_down())
    print(h.pop().unwrap_or(0))
    print(h.pop().unwrap_or(0))
}
"""

# --- two public methods of one name (MYLA-2435) --------------------------------

# A second package, which gives `[int]` a public `total`, as `shapes.sums`
# does; `tally.quiet` calls it without an import of its module.
TALLY = {
    "tally.my": """\
impl [int] {
    fun total(self) -> str {
        return f"tally's, of {self.len()}"
    }
}

pub fun tallied(xs: [int]) -> str {
    return xs.total()
}
""",
    "quiet.my": """\
import .tally as t

pub fun one() -> int {
    return 1
}
""",
}

# The package's modules of them: `sums` a method, `vectors` one that uses
# std.simd for itself.
SUMS = """\
impl [int] {
    fun total(self) -> int {
        var sum = 0
        for x in self { sum += x }
        return sum
    }
}

pub fun summed(xs: [int]) -> int {
    let sum = xs.total()
    return sum
}
"""

VECTORS = """\
from std.simd import float32x4

pub fun doubled(xs: [float32]) -> [float32] {
    var out = xs
    var i = 0
    while i + 4 <= xs.len() {
        let v = float32x4.load(xs, i)
        out.store(i, v + v)
        i += 4
    }
    return out
}

pub fun ones() -> float32x4 {
    return float32x4.splat(1.0f32)
}
"""

# The proposal's program: std.image loads std.simd.
IMAGE_STORE = """\
import std.image as image

impl [int] {
    #test([1, 2])[2]
    #test([])[1]
    fun store(self) -> int { return self.len() }
}

fun main() {
    print([1, 2].store())
}
"""

# std.simd used by a module of a package for itself, beside a method of its
# `store`'s very shape: what the back ends make of the library's call is
# nothing they may make of the program's.
OWN_STORE = """\
import shapes.vectors as vectors
import std.behind as behind

impl<T> [T] {
    fun store<V>(var self, i: int, v: V) -> str {
        return f"put at {i} of {self.len()}"
    }

    fun stored(self) -> str {
        return "the program's"
    }
}

fun main() {
    var xs = [1.0f32, 2.0f32, 3.0f32, 4.0f32, 5.0f32]
    print(xs.store(1, 7))
    for x in vectors.doubled(xs) { print(x) }
    print(xs[1])
    let put = [1].stored()
    print(put)
    print(behind.told())
}
"""

OWN_STORE_OUT = "put at 1 of 5\n2\n4\n6\n8\n5\n2\nthe program's\nstd's stored\n"

# The same by a trait, whose method a bound's call finds; it is given a
# vector, which the program has from the package.
TRAIT_STORE = """\
import shapes.vectors as vectors

trait Keep<V> {
    fun store(var self, i: int, v: V)
}

impl Keep<bool> for [float32] {
    fun store(var self, i: int, v: bool) {
        self[i] = if v { 9.0f32 } else { 0.0f32 }
    }
}

trait Said {
    fun stored(self) -> str
}

impl<T> Said for [T] {
    fun stored(self) -> str { return f"a trait's, of {self.len()}" }
}

fun say<S: Said>(s: S) -> str { return s.stored() }

fun main() {
    var xs = [1.0f32, 2.0f32, 3.0f32, 4.0f32]
    xs.store(1, true)
    for x in vectors.doubled(xs) { print(x) }
    print([1, 2].stored())
    print(say([1, 2, 3]))
}
"""

# A vector given to the program's own method, a trait's: no call of
# std.simd's.
VECTOR_KEPT = """\
import shapes.vectors as vectors

trait Keep<V> {
    fun store(var self, i: int, v: V)
}

impl<T> Keep<T> for [T] {
    fun store(var self, i: int, v: T) {
        print(f"kept {i}")
        self.push(v)
    }
}

fun main() {
    var xs = [vectors.ones()]
    xs.store(7, vectors.ones())
    print(xs.len())
}
"""

# Two packages with a `total`, where the program imports a module of each
# that has none: each package calls its own, and the program one of its own.
TWO_PACKAGES = """\
import tally.quiet as quiet
import shapes.sums as sums

fun main() {
    print([1, 2, 3].total())
    print(sums.summed([4, 5]))
    print(quiet.one())
}
"""

BOTH = ("import tally\nimport shapes.sums as sums\nfun main() {\n    print(tally.tallied([1]))\n    print(sums.summed([4, 5]))\n%s}\n")

# Calls and declarations that are errors, each with its message and what its
# notes have.
UNCLEAR = {
    # it imports both, or neither
    "both_packages": (BOTH % "    print([1].total())\n",
                      "ambiguous method 'total' for type '[T]': package 'tally' and package 'shapes' each have one\n",
                      ["'total' for '[T]' is defined in package 'tally' at ", "'total' for '[T]' is defined in package 'shapes' at ",
                       "help: import only the module whose 'total' this file calls"]),
    "neither": ("import shapes.quiet as quiet\nimport tally.quiet as other\nfun main() {\n    let f = [1].total(_)\n}\n",
                "ambiguous method 'total' for type '[T]': ",
                ["in package 'tally' at ", "in package 'shapes' at ",
                 "help: import the module whose 'total' this file calls"]),
    # both imported: the program's is the duplicate, wherever it stands
    "imports_std_simd": ("import std.simd as simd\nimpl [int] {\n    fun store(self) -> int { return 1 }\n}\nfun main() { }\n",
                         "duplicate method 'store' for type '[T]'\n", ["--> {program}:3:5\n", "'store' for '[T]' is also defined in std.simd at "]),
    "imports_a_package": ("import tally\nimpl [int] {\n    fun total(self) -> int { return 1 }\n}\nfun main() { }\n",
                          "duplicate method 'total' for type '[T]'\n",
                          ["--> {program}:3:5\n", "'total' for '[T]' is also defined in package 'tally' at "]),
    # passed on by the module it imports
    "passed_on": ("import std.facade as facade\nimpl [int] {\n    fun stored(self) -> int { return 1 }\n}\nfun main() { }\n",
                  "duplicate method 'stored' for type '[T]'\n", ["--> {program}:3:5\n", "is also defined in std.privlists at "]),
    # two traits' methods, though neither sees the other: a bound's call
    # finds its method by the name
    "two_traits": ("import shapes.quiet as quiet\ntrait Tag {\n    fun label(self) -> str\n}\nimpl Tag for [int] {\n"
                   "    fun label(self) -> str { return \"\" }\n}\nfun main() { }\n",
                   "duplicate method 'label' for type '[T]'\n",
                   ["--> {program}:6:5\n", "'label' for '[T]' is also defined in package 'shapes' at "]),
    # a name every program sees
    "implicit": ("impl str {\n    fun trim(self) -> str { return self }\n}\nfun main() { }\n",
                 "duplicate method 'trim' for type 'str'\n", ["is first defined in std.str, which every program sees, at "]),
    "prelude": ("impl<T> Option<T> {\n    fun eq(self, k: int) -> int { return k }\n}\nfun main() { }\n",
                "duplicate method 'eq' for type 'Option'\n",
                ["--> {program}:2:5\n", "'eq' for 'Option' is also defined in the prelude, which every program sees\n"]),
    # its arguments are the program's method's, not the library's
    "the_program_s_arguments": ("import std.image as image\nimpl [int] {\n    fun store(self) -> int { return 1 }\n}\nfun main() {\n    print([1].store(1, 2))\n}\n",
                                "method 'store' expects 0 argument(s), got 2\n", []),
}

# Names that still collide, and what a `priv` method still refuses.
STILL_REFUSED = {
    "two_public": ("import std.privlists as lists\nimpl [int] {\n    fun stored(self) -> int { return 1 }\n}\nfun main() { }\n",
                   "duplicate method 'stored' for type '[T]'\n"),
    "one_package": ("impl str {\n    priv fun loud(self) -> int { return 1 }\n    fun loud(self) -> int { return 2 }\n}\nfun main() { }\n",
                    "duplicate method 'loud' for type 'str'\n"),
    "one_package_beside_std": ("import std.privlists as lists\nimpl [int] {\n    priv fun stored(self) -> int { return 1 }\n"
                               "    fun stored(self) -> int { return 2 }\n}\nfun main() { }\n",
                               "duplicate method 'stored' for type '[T]'\n"),
    "std_s_own": ("import std.privlists as lists\nfun main() {\n    print(\"a\".shout(\"!\"))\n}\n",
                  "method 'shout' of 'str' is private to the standard library\n"),
    "the_program_s_arguments": ("import std.privlists as lists\nimpl str {\n    fun shout(self, n: int) { print(n) }\n}\n"
                                "fun main() {\n    \"a\".shout(\"!\")\n}\n",
                                "argument type mismatch in call to 'shout': expected 'int32', found 'str'\n"),
    "a_priv_bound": ("import std.privlists as lists\nstruct P { }\nimpl<T> [T] {\n    priv fun stored<S: Eq>(self, s: S) { }\n}\n"
                     "fun main() {\n    [1].stored(P { })\n}\n",
                     "type 'P' does not satisfy the bound 'S: Eq' required by '[T].stored'"),
}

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
        cls._write(cls.shapes, {"derived.my": DERIVED, "words.my": WORDS, "sums.my": SUMS, "vectors.my": VECTORS,
                                 "quiet.my": "import .sums as s\nimport .labels as l\n",
                                 "labels.my": "trait Labelled {\n    fun label(self) -> str\n}\nimpl Labelled for [bool] {\n"
                                              "    fun label(self) -> str { return \"\" }\n}\n"})
        cls.tally = os.path.join(tmp, "tally")
        cls._write(cls.tally, TALLY)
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
        return ["--stdlib", self.lib, "--package", f"shapes={self.shapes}", "--package", f"tally={self.tally}"]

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
        for name, (source, message) in {**REFUSED, **STD_REFUSED}.items():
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

    # --- methods on built-in types (MYLA-2391) ----------------------------------

    def test_a_priv_method_is_its_package_s_own(self):
        path = self.program("same_names.my", SAME_NAMES)
        self.assertEqual(self.run_both(path), (SAME_NAMES_OUT, "", 0))

    def test_the_cases_of_a_method_beside_std_s(self):
        path = self.program("same_names_tested.my", SAME_NAMES.replace("[\"1 stored\"]", "[\"one\"]"))
        interp = self.myla_cmd("test", path)
        native = self.myla_cmd("test", path, "--native")
        self.assertIn("FAIL  [int32].stored #2: expected 'one', got '1 stored'", interp.stdout + interp.stderr)
        self.assertIn("2/3 passed.", interp.stdout + interp.stderr)
        self.assertEqual((native.stdout, native.returncode), (interp.stdout, interp.returncode), native.stderr)

    def test_a_program_s_method_named_as_a_helper_of_imgproc(self):
        path = self.program("imgproc.my", IMGPROC)
        self.assertEqual(self.run_both(path), ("6\n", "", 0))

    def test_a_program_s_method_named_as_a_helper_of_the_heap(self):
        path = self.program("heap.my", HEAP)
        self.assertEqual(self.run_both(path), ("the program's, of 3\n1\n2\n", "", 0))

    def test_methods_that_still_collide(self):
        for name, (source, message) in STILL_REFUSED.items():
            with self.subTest(program=name):
                proc = self.myla_cmd("check", self.program("collide_" + name + ".my", source))
                self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                self.assertTrue(proc.stderr.startswith("type error: " + message), proc.stderr)
                self.assertNotIn("$", proc.stderr)

    def test_two_public_ones_are_reported_at_the_program_s(self):
        # its modules may be read before the library's
        path = self.program("two_public.my", STILL_REFUSED["two_public"][0])
        proc = self.myla_cmd("check", path)
        self.assertIn(f"  --> {shown(path)}:3:5\n", proc.stderr)
        self.assertIn("note: 'stored' for '[T]' is also defined in std.privlists at ", proc.stderr)
        self.assertNotIn("  --> " + shown(self.lib), proc.stderr)

    # --- two public methods of one name (MYLA-2435) -----------------------------

    def cases_both_ways(self, path: str, passed: str) -> None:
        interp = self.myla_cmd("test", path)
        native = self.myla_cmd("test", path, "--native")
        self.assertIn(passed, interp.stdout + interp.stderr)
        self.assertEqual((native.stdout, native.returncode), (interp.stdout, interp.returncode), native.stderr)

    def test_a_name_of_a_module_loaded_behind_the_program(self):
        for module in ("std.image", "std.draw", "std.font", "std.window", "std.image.png"):
            with self.subTest(module=module):
                source = IMAGE_STORE.replace("std.image as image", module + " as m")
                proc = self.myla_cmd("check", self.program("behind.my", source))
                self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("ok\n", "", 0))
        path = self.program("image_store.my", IMAGE_STORE)
        self.assertEqual(self.run_both(path), ("2\n", "", 0))
        self.cases_both_ways(path, "1/2 passed.")

    def test_a_library_calls_its_own(self):
        path = self.program("own_store.my", OWN_STORE)
        self.assertEqual(self.run_both(path), (OWN_STORE_OUT, "", 0))

    def test_a_trait_s_method_beside_a_library_s(self):
        path = self.program("trait_store.my", TRAIT_STORE)
        self.assertEqual(self.run_both(path), ("2\n18\n6\n8\na trait's, of 2\na trait's, of 3\n", "", 0))

    def test_a_vector_given_to_the_program_s_method(self):
        path = self.program("vector_kept.my", VECTOR_KEPT)
        self.assertEqual(self.run_both(path), ("kept 7\n2\n", "", 0))

    def test_two_packages_of_one_name(self):
        path = self.program("two_packages.my", TWO_PACKAGES)
        self.assertEqual(self.run_both(path), ("6\n9\n1\n", "", 0))
        path = self.program("both_packages.my", BOTH % "")
        self.assertEqual(self.run_both(path), ("tally's, of 1\n9\n", "", 0))

    def test_what_the_imports_don_t_decide(self):
        for name, (source, message, notes) in UNCLEAR.items():
            with self.subTest(program=name):
                path = self.program("unclear_" + name + ".my", source)
                proc = self.myla_cmd("check", path)
                self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                self.assertTrue(proc.stderr.startswith("type error: " + message), proc.stderr)
                self.assertNotIn("$", proc.stderr)
                for note in notes:
                    self.assertIn(note.replace("{program}", shown(path)), proc.stderr)

    def test_a_module_that_imports_what_another_of_its_program_repeats(self):
        # `lists` gives `[int]` a `total`, and `main` imports tally's too
        own = os.path.join(self.app, "seen")
        main = "import .lists as lists\n%sfun main() {\n    print([1, 2].total())\n    print(lists.of([1, 2, 3]))\n%s}\n"
        self._write(own, {"lists.my": "impl [int] {\n    fun total(self) -> int { return self.len() }\n}\n"
                                      "pub fun of(xs: [int]) -> int { return xs.total() }\n",
                          "main.my": main % ("import tally.quiet as quiet\n", "    print(quiet.one())\n"),
                          "both.my": main % ("import tally\n", "")})
        self.assertEqual(self.run_both(os.path.join(own, "main.my")), ("2\n3\n1\n", "", 0))
        proc = self.myla_cmd("check", os.path.join(own, "both.my"))
        self.assertTrue(proc.stderr.startswith("type error: ambiguous method 'total' for type '[T]': "), proc.stderr)
        self.assertIn(f"  --> {shown(os.path.join(own, 'both.my'))}:4:", proc.stderr)
        self.assertIn("at " + shown(os.path.join(own, "lists.my")) + ":2:5\n", proc.stderr)

    def test_a_priv_method_isn_t_suggested_outside_its_package(self):
        source = "import std.privlists as lists\nfun main() {\n    print(\"a\".shuot(1))\n}\n"
        proc = self.myla_cmd("check", self.program("suggest.my", source))
        self.assertTrue(proc.stderr.startswith("type error: type 'str' has no method 'shuot'\n"), proc.stderr)
        self.assertNotIn("did you mean", proc.stderr)
        own = source.replace("fun main", "impl str {\n    fun shout(self, n: int) -> int { return n }\n}\nfun main")
        proc = self.myla_cmd("check", self.program("suggest_own.my", own))
        self.assertIn("help: did you mean 'shout'?\n", proc.stderr)

    # --- a package's name (D400 as the owner revised it, MYLA-1503) -------------

    def bare(self, *args: str, cwd: str = "") -> subprocess.CompletedProcess:
        """`myla` with the test's library root but no `--package`."""
        return subprocess.run([self.myla, *args, "--stdlib", self.lib], capture_output=True, text=True,
                              cwd=cwd or self.app, stdin=subprocess.DEVNULL, timeout=300)

    def copy_shapes(self, folder: str, manifest: str = "", src: bool = False) -> str:
        """A copy of the package `shapes` in `<tmp>/<folder>` (its modules in
        `src/` when `src`), with the manifest `manifest` if given."""
        top = os.path.join(self._tmp.name, folder)
        modules = os.path.join(top, "src") if src else top
        os.makedirs(modules, exist_ok=True)
        for name in os.listdir(self.shapes):
            with open(os.path.join(self.shapes, name), encoding="utf-8") as fh:
                self._write(modules, {name: fh.read()})
        if manifest:
            self._write(top, {"myla.toml": manifest})
        return top

    def test_a_package_directory_given_without_a_name(self):
        # `--package <dir>`: the name of its myla.toml, else of its folder
        refused = REFUSED["package_field"][0]
        named = '[package]\nname = "shapes"\nversion = "1.0.0"\n'
        cases = {
            "folder": self.shapes,                                                 # <tmp>/shapes
            "manifest": self.copy_shapes("geometry-2", named, src=True),           # its src/
            "src": os.path.join(self.copy_shapes("geometry-3", named, src=True), "src"),
            "src_of_the_folder": os.path.join(self.copy_shapes("v5/shapes", src=True), "src"),
        }
        use = "import shapes\nfun main() {\n    print(shapes.circle(\"u\", 1).area())\n}\n"
        for case, where in cases.items():
            with self.subTest(case=case):
                proc = self.bare("run", self.program(f"dir_{case}.my", use), "--package", where)
                self.assertEqual((proc.stdout, proc.returncode), ("3\n", 0), proc.stderr)
                proc = self.bare("check", self.program(f"dir_{case}_refused.my", refused), "--package", where)
                self.assertTrue(proc.stderr.startswith("type error: field 'r' of 'shapes.Circle' is private to package 'shapes'"),
                                proc.stderr)

    def test_a_folder_name_that_is_no_package_name(self):
        # where the name is needed, a folder `my-shapes` without a manifest
        # naming it is an error that says where to set one
        where = self.copy_shapes("my-shapes")
        proc = self.bare("check", self.program("dir_invalid.my", REFUSED["package_field"][0]), "--package", where)
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertEqual(proc.stderr, (
            f"module error: the package in '{shown(where)}' has no name: its folder's name 'my-shapes' is not a valid"
            " package name; set one in its myla.toml ([package] name = \"my_shapes\") or write --package"
            f" name={shown(where)}\n"))
        # a name given with the directory needs none
        proc = self.bare("check", self.program("dir_named.my", "from geo.shapes import circle\nfun main() {\n    print(circle(\"x\", 1).area())\n}\n"),
                         "--package", f"geo={where}")
        self.assertEqual((proc.stdout, proc.returncode), ("ok\n", 0), proc.stderr)

    def program_with_a_peeking_package(self, top: str, src: bool, manifest: str = "") -> tuple[str, str]:
        """A program in `<tmp>/<top>` (in its `src/` when `src`) whose module
        `counter` has a `priv` field, and a package `peek` reading it: the
        entry and the package's directory."""
        base = os.path.join(self._tmp.name, top)
        modules = os.path.join(base, "src") if src else base
        self._write(modules, {"main.my": "import peek\nfrom .counter import counter\nfun main() {\n    print(peek.peek(counter()))\n}\n",
                              "counter.my": OWN_COUNTER})
        if manifest:
            self._write(base, {"myla.toml": manifest})
        peek = os.path.join(self._tmp.name, top + "_peek")
        self._write(peek, {"peek.my": "from counter import Counter\npub fun peek(c: Counter) -> int {\n    return c.n\n}\n"})
        return os.path.join(modules, "main.my"), peek

    def test_the_program_is_a_package_with_a_name(self):
        # a package reaching a `priv` member of the program names the
        # program: by its folder's name, or its myla.toml's
        message = "type error: field 'n' of 'counter.Counter' is private to the program '{}'"
        main, peek = self.program_with_a_peeking_package("inventory", src=False)
        proc = self.bare("check", main, "--package", f"peek={peek}")
        self.assertTrue(proc.stderr.startswith(message.format("inventory")), proc.stderr)
        main, peek = self.program_with_a_peeking_package("genbeya-lite", src=True,
                                                          manifest='[package]\nname = "genbeya_lite"\nversion = "0.1.0"\n')
        proc = self.bare("check", main, "--package", f"peek={peek}")
        self.assertTrue(proc.stderr.startswith(message.format("genbeya_lite")), proc.stderr)
        # a program needs no name to run: in a folder `my-app` without a
        # manifest it runs, and the message names it as before
        main, peek = self.program_with_a_peeking_package("my-app", src=False)
        own = os.path.join(os.path.dirname(main), "own.my")
        self._write(os.path.dirname(main), {"own.my": OWN_MAIN})
        proc = self.bare("run", own)
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("11\n1\n", "", 0))
        proc = self.bare("check", main, "--package", f"peek={peek}")
        self.assertTrue(proc.stderr.startswith("type error: field 'n' of 'counter.Counter' is private to the program"),
                        proc.stderr)

    def test_a_package_of_the_program_s_name(self):
        # `--package app=…` beside a program named `app` (D988, MYLA-1505):
        # each reaches for the other's `priv` field
        main, _ = self.program_with_a_peeking_package("app", src=False)
        package = os.path.join(self._tmp.name, "app_package")
        self._write(package, {"app.my": "from counter import Counter\npub struct P {\n    priv n: int,\n}\npub fun p() -> P {\n    return P { n: 1 }\n}\n"
                                        "pub fun peek(c: Counter) -> int {\n    return c.n\n}\n"})
        self._write(os.path.dirname(main), {"main.my": "import app\nfrom .counter import counter\nfun main() {\n    print(app.peek(counter()))\n    print(app.p().n)\n}\n"})
        proc = self.bare("check", main, "--package", f"app={package}")
        self.assertEqual([line for line in proc.stderr.splitlines() if "error: " in line and "private" in line],
                         ["type error: field 'n' of 'app.P' is private to package 'app'",
                          "type error: field 'n' of 'counter.Counter' is private to the program 'app'"], proc.stderr)

    def test_the_harness_reports_a_priv_field_as_the_interpreter_does(self):
        path = self.program("tested.my", TESTED)
        interp = self.myla_cmd("test", path)
        native = self.myla_cmd("test", path, "--native")
        self.assertEqual(interp.returncode, 1, interp.stdout + interp.stderr)
        self.assertIn("got Option.Some(shapes$shapes$Circle { name: 'c', r: 2 })", interp.stdout)
        self.assertEqual((native.stdout, native.returncode), (interp.stdout, interp.returncode), native.stderr)


if __name__ == "__main__":
    unittest.main()
