"""Burn test: default parameter values (D136, MYLA-255).

A function's or method's trailing parameters may have defaults; a call may
leave out a suffix of them, and the caller evaluates each default it leaves
out, at each call. Defaults belong to the declaration: a function value takes
every argument. The self-hosted interpreter and native code agree."""
import os
import subprocess
import tempfile
import unittest

from tests.burn._native import CAN_BUILD_NATIVE, SKIP_REASON, run_argv, target_flags
from tests.burn._tools import STDLIB_ROOT, selfhost_tool

_PROGRAM = """struct Conn {
    host: str,
    port: int,
    retries: int,
}

fun connect(host: str, port: int = 80, retries: int = 3) -> Conn {
    return Conn { host: host, port: port, retries: retries }
}

fun shown(c: Conn) -> str {
    return f"{c.host}:{c.port} x{c.retries}"
}

const BASE: int = 10

fun scaled(x: int, by: int = BASE * 2) -> int {
    return x * by
}

fun greet(name: str = "world") -> str {
    return "hello " + name
}

struct Counter {
    n: int,
}

impl Counter {
    fun add(self, k: int = 1) -> Counter {
        return Counter { n: self.n + k }
    }
}

fun count_down(n: int, acc: int = 0) -> int {
    if n == 0 {
        return acc
    }
    become count_down(n - 1, acc + n)
}

fun count_from(n: int) -> int {
    become count_down(n)
}

fun nested(x: int = scaled(2)) -> int {
    return x + 1
}

async fun fetch(id: int, tries: int = 2) -> int {
    return id * 10 + tries
}

#main
async fun main() {
    print(shown(connect("example.org")))
    print(shown(connect("example.org", 8080)))
    print(shown(connect("example.org", 8080, 5)))
    print(scaled(3))
    print(scaled(3, 2))
    print(greet())
    print(greet("myla"))
    let c = Counter { n: 1 }
    print(c.add().add(5).n)
    print(count_from(10))
    print(nested())
    print(nested(7))
    let f = connect
    print(shown(f("h", 1, 2)))
    print(3 |> scaled())
    async let a = fetch(1)
    print(await a)
    print(await fetch(2, 7))
}
"""

_WANT = ("example.org:80 x3\nexample.org:8080 x3\nexample.org:8080 x5\n60\n6\nhello world\nhello myla\n7\n55\n41\n8\n"
         "h:1 x2\n60\n12\n27\n")


# D530, MYLA-1701: a parameter typed by a type parameter alone; left out, the
# type parameter is the default's own type
_GENERIC = """import std.task as task

trait Labelled { fun said(self) -> str }
impl Labelled for str { fun said(self) -> str { return self } }
impl Labelled for int { fun said(self) -> str { return f"no {self}" } }
struct Msg { key: str }
impl Labelled for Msg { fun said(self) -> str { return "msg:" + self.key } }

// called before it is declared
fun early() -> str { return progress(1.0) + progress(2.0, 5) + progress(3.0, label: Msg { key: "k" }) }

fun progress<L: Labelled>(value: float, label: L = "(none)") -> str {
    return f"[{value} {label.said()}]"
}

// a default that calls a function with such a default, declared later
fun two<A: Labelled, B: Labelled>(a: A = 7, b: B = Msg { key: later() }, times: int = 1) -> str {
    return a.said() + "/" + b.said() + f"x{times}"
}
fun later<T: Labelled>(x: T = "late") -> str { return x.said() }
fun same<T>(x: T = 41) -> T { return x }
fun apply<F: Labelled, U>(f: (int) -> U, label: F = first()) -> U {
    print(label.said())
    return f(2)
}
fun first() -> str { return later() + "!" }
fun chosen<G>(g: G = (x: int) => x + 1) -> G { return g }

struct Box<T> { v: T }
impl<T> Box<T> {
    fun tagged<L: Labelled>(self, tag: L = "tag", n: int = 3) -> str { return tag.said() + f"{n}" }
}
fun outer<T: Labelled>(t: T) -> str { return progress(9.0) + two(t) + two(b: t) }
fun spin<L: Labelled>(n: int, acc: int = 0, l: L = Msg { key: "a" }) -> str {
    if n == 0 { return f"{acc}" + l.said() }
    return spin(n - 1, acc + n)
}
fun tail<L: Labelled>(n: int, l: L = Msg { key: "a" }) -> str { return f"{n}" + l.said() }
fun to_tail(n: int, m: int) -> str { become tail(n) }
async fun waits<L: Labelled>(l: L = "w") -> str {
    await task.yield()
    return l.said()
}

#test(progress(1.0))["[1 (none)]"]
fun id(s: str) -> str { return s }

#main
async fun main() {
    print(early())
    print(two())
    print(two("A"))
    print(two("A", "B", 2))
    print(two(b: "B"))
    print(two(times: 5))
    print(two(b: 1, times: 5))
    let n: int = same()
    let big: int64 = same(5)
    print(n)
    print(big)
    print(apply((x: int) => x * 3))
    print(apply((x: int) => f"{x}", 4))
    print(chosen()(4))
    let b = Box { v: 2.5 }
    print(b.tagged())
    print(b.tagged(n: 4))
    print(b.tagged(8))
    print(b.tagged<str>())
    print(outer("o") + outer(3))
    print(spin(4))
    print(to_tail(4, 5))
    print(await waits())
    print(await waits(6))
    print(3.0 |> progress())
}
"""

_GENERIC_WANT = """[1 (none)][2 no 5][3 msg:k]
no 7/msg:latex1
A/msg:latex1
A/Bx2
no 7/Bx1
no 7/msg:latex5
no 7/no 1x5
41
5
late!
6
no 4
2
5
tag3
tag4
no 83
tag3
[9 (none)]o/msg:latex1no 7/ox1[9 (none)]no 3/msg:latex1no 7/no 3x1
10msg:a
4msg:a
w
no 6
[3 (none)]
"""

_BECOME = """struct Msg { key: str }
fun tail(n: int, l: Msg = Msg { key: "a" }, m: [int] = [1, 2], s: str = f"{1 + 1}") -> str { return f"{n}" + l.key + f"{m.len()}" + s }
fun to_tail(n: int, m: int) -> str { become tail(n) }
fun named(n: int, m: int) -> str { become tail(n: n, m: [3]) }
fun reordered(n: int, m: int) -> str { become tail(l: Msg { key: "z" }, n: 1) }
struct C { n: int }
impl C {
    fun shown(self, l: [str] = ["q"]) -> str { return f"{self.n}" + l[0] }
    fun go(self) -> str { become self.shown() }
}
fun main() {
    print(to_tail(4, 5))
    print(named(1, 2))
    print(reordered(1, 2))
    print(C { n: 3 }.go())
}
"""


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class DefaultParams(unittest.TestCase):
    def setUp(self) -> None:
        self.myla = selfhost_tool("main")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def write(self, name: str, src: str) -> str:
        path = os.path.join(self.tmp.name, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(src)
        return path

    def test_in_the_interpreter_and_natively(self):
        self.runs_as("defaults.my", _PROGRAM, _WANT)

    def test_of_a_type_parameter(self):
        path = self.runs_as("generic.my", _GENERIC, _GENERIC_WANT)
        for flags in ([], ["--native"]):
            proc = subprocess.run([self.myla, "test", *flags, path, "--stdlib", STDLIB_ROOT], capture_output=True, text=True, timeout=120)
            self.assertEqual((proc.stdout, proc.returncode), ("PASS  id #1\n\n1/1 passed.\n", 0), proc.stderr)

    def test_of_a_type_parameter_in_another_module(self):
        self.write("bar.my", "pub trait Named { fun name(self) -> str }\nimpl Named for str { fun name(self) -> str { return self } }\n"
                             "const EMPTY: str = \"none\"\nfun made() -> str { return EMPTY }\n"
                             "pub fun bar<L: Named>(n: int, label: L = made()) -> str { return f\"{n} {label.name()}\" }\n")
        self.runs_as("uses.my", "from .bar import bar\nfun main() {\n    print(bar(1))\n    print(bar(2, \"two\"))\n}\n", "1 none\n2 two\n")

    def test_become_hands_over_defaults(self):
        # MYLA-1800: `myla build` stopped with an internal error
        self.runs_as("become.my", _BECOME, "4a22\n1a12\n1z22\n3q\n")

    def runs_as(self, name: str, src: str, want: str) -> str:
        """`src` interpreted and natively prints `want`; its path."""
        path = self.write(name, src)
        proc = subprocess.run([self.myla, "interp", path, "--stdlib", STDLIB_ROOT], capture_output=True, text=True,
                              timeout=60)
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), (want, "", 0))
        exe = os.path.join(self.tmp.name, "exe")
        built = subprocess.run([self.myla, "build", path, "-o", exe, "--stdlib", STDLIB_ROOT, *target_flags()], capture_output=True,
                               text=True)
        self.assertEqual(built.returncode, 0, built.stderr)
        proc = subprocess.run(run_argv(exe, exe)[0], capture_output=True, text=True, timeout=60)
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), (want, "", 0))
        return path

    def test_a_split_ge_before_a_default(self):
        # `Option<int>= None`: the `>=` splits, the `=` starts a default (it
        # was a syntax error before D136)
        path = self.write("split.my", "fun f(x: Option<int>= None) -> int {\n    return match x { Some(v) => v, None => -1 }\n}\n\n"
                                      "fun main() {\n    print(f())\n    print(f(Some(4)))\n}\n")
        proc = subprocess.run([self.myla, "interp", path, "--stdlib", STDLIB_ROOT], capture_output=True, text=True)
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("-1\n4\n", "", 0))

    def test_calls_in_test_cases_leave_out_defaults(self):
        # MYLA-972: a call inside a `#test` argument or expected value that
        # leaves out a defaulted parameter crashed the interpreted runner
        # (`list index 1 out of bounds (len 1)` in `enter_func`)
        src = ("struct Box {\n    v: int,\n}\n\nfun boxed(v: int, extra: int = 0) -> Box {\n    return Box { v: v + extra }\n}\n\n"
               "impl Box {\n    #test(boxed(2))[2]\n    #test(boxed(2, 3))[boxed(5).get()]\n    fun get(self) -> int {\n"
               "        return self.v\n    }\n}\n\n#test(boxed(3).v)[boxed(1, 2).get()]\n#test(1)[boxed(1).v]\n"
               "fun same(n: int) -> int {\n    return n\n}\n\nfun main() {\n}\n")
        path = self.write("cases.my", src)
        want = "PASS  Box.get #1\nPASS  Box.get #2\nPASS  same #1\nPASS  same #2\n\n4/4 passed.\n"
        for flags in ([], ["--native"]):
            with self.subTest(flags=flags):
                proc = subprocess.run([self.myla, "test", *flags, path, "--stdlib", STDLIB_ROOT], capture_output=True,
                                      text=True, timeout=120)
                self.assertEqual((proc.stdout, proc.stderr, proc.returncode), (want, "", 0))

    def test_errors(self):
        cases = {
            "too_few": ("fun f(a: int, b: int = 2) -> int {\n    return a + b\n}\n\nfun main() {\n    print(f())\n}\n",
                        "type error: function 'f' expects 1 to 2 argument(s), got 0"),
            "too_many": ("fun f(a: int = 1) -> int {\n    return a\n}\n\nfun main() {\n    print(f(1, 2))\n}\n",
                         "type error: function 'f' expects 0 to 1 argument(s), got 2"),
            "not_trailing": ("fun f(a: int = 1, b: int) -> int {\n    return a + b\n}\n\nfun main() {\n    print(f(1, 2))\n}\n",
                             "type error: parameter 'b' needs a default: the parameters after one with a default have one too"),
            "wrong_type": ("fun f(a: int = \"x\") -> int {\n    return a\n}\n\nfun main() {\n    print(f())\n}\n",
                           "type error"),
            "names_a_parameter": ("fun f(a: int, b: int = a) -> int {\n    return b\n}\n\nfun main() {\n    print(f(1))\n}\n",
                                  "type error: unknown name 'a'"),
            "generic": ("fun f<T>(x: T, y: [T] = []) -> int {\n    return y.len()\n}\n\nfun main() {\n    print(f(1))\n}\n",
                        "type error: parameter 'y' can't have a default: its type mentions a type parameter"),
            "function_value": ("fun f(a: int, b: int = 2) -> int {\n    return a + b\n}\n\nfun main() {\n    let g = f\n    print(g(1))\n}\n",
                               "type error: this function value expects 2 argument(s), got 1"),
            "trait": ("trait T {\n    fun m(self, k: int = 1) -> int\n}\n\nfun main() {\n}\n",
                      "type error: the methods of a trait can't have default values"),
            # the messages name the defaults the caller left (MYLA-293)
            "test_case": ("#test(1)[3]\nfun k(a: int, b: int = 2) -> int {\n    return a + b\n}\n\nfun main() {\n}\n",
                          "type error: '#test' expects 2 argument(s), got 1: a case gives every argument, "
                          "the defaults of 'b' too"),
            "become_words": ("fun g(a: int64, b: int64, c: int64, d: int64, e: int64, f: int64, x: int64 = 1, y: int64 = 2)"
                             " -> int64 {\n    return a + x + y\n}\n\n"
                             "fun h(a: int64, b: int64, c: int64, d: int64, e: int64, f: int64) -> int64 {\n"
                             "    become g(a, b, c, d, e, f)\n}\n\nfun main() {\n    print(h(1, 2, 3, 4, 5, 6))\n}\n",
                             "type error: 'become' passes 8 argument words, 2 of them on the stack, but 'h' received 0"
                             " there, counting the defaults of 'x' and 'y' the call leaves out"),
        }
        for name, (src, want) in cases.items():
            with self.subTest(case=name):
                path = self.write(name + ".my", src)
                proc = subprocess.run([self.myla, "check", path, "--stdlib", STDLIB_ROOT], capture_output=True,
                                      text=True)
                self.assertEqual(proc.returncode, 1, proc.stderr)
                self.assertIn(want, proc.stderr)


if __name__ == "__main__":
    unittest.main()
