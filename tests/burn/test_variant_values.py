"""Burn test: an enum variant with a payload as a function value (D319,
MYLA-991).

Where a function type is expected, a variant with a payload named without
arguments (`Msg.Rename`, `.Rename`, `Some`) is the function that builds it:
the checker puts the lambda `(a) => Msg.Rename(a)` in its place, so the
interpreter and native code see an ordinary lambda and agree."""
import os
import subprocess
import tempfile
import unittest

from tests.burn._native import CAN_BUILD_NATIVE, SKIP_REASON, run_source_both_now
from tests.burn._tools import STDLIB_ROOT, selfhost_tool

PROGRAM = """enum Msg {
    Rename(str)
    Move(int, int)
    Quit
}

struct Ui {
    on_text: (str) -> Msg,
}

fun shown(m: Msg) -> str {
    return match m {
        Rename(s) => f"rename {s}"
        Move(x, y) => f"move {x},{y}"
        Quit => "quit"
    }
}

fun send_text(make: (str) -> Msg, s: str) -> str {
    return shown(make(s))
}

fun send_pair(make: (int, int) -> Msg) -> str {
    return shown(make(3, 4))
}

fun first_some(xs: [int], wrap: (int) -> Option<int>) -> Option<int> {
    if xs.len() == 0 {
        return None
    }
    return wrap(xs[0])
}

fun main() {
    print(send_text(Msg.Rename, "a"))
    print(send_text(.Rename, "b"))
    print(send_pair(Msg.Move))
    let f: (str) -> Msg = Msg.Rename
    print(shown(f("c")))
    let ui = Ui { on_text: .Rename }
    print(shown((ui.on_text)("d")))
    print(first_some([7], Some).unwrap_or(0))
    let wrap: (str) -> Result<str, int> = Ok
    match wrap("e") {
        Ok(s) => print(s),
        Err(n) => print(n),
    }
    let names = ["x", "y"]
    var msgs: [Msg] = []
    for n in names {
        msgs.push(f(n))
    }
    print(shown(msgs[1]))
}
"""

WANT = "rename a\nrename b\nmove 3,4\nrename c\nrename d\n7\ne\nrename y\n"

# A variant as a function value solves a generic call's type parameters as
# a named function does (MYLA-1192): its payload gives `(T) -> Msg`'s `T`; a
# generic enum's variant takes its arguments from what the parameter's type
# knows; a method's (`map` too), a generic struct's field's, a generic
# variant's payload, a variant of several fields', a named argument, and
# `.Name` once another argument fixed the enum.
PROGRAM_GENERIC = """enum Msg {
    Progress(int)
    Found(str)
    Move(int, int)
}

struct Sender<T> {
    post: (T) -> Msg,
}

struct Cx<M> {
    tag: str,
}

impl<M> Cx<M> {
    fun sender<T>(self, f: (T) -> M) -> (T) -> M {
        return f
    }
}

struct Holder<T> {
    make: (T) -> Msg,
}

enum Box<T> {
    Of((T) -> Msg)
}

fun shown(m: Msg) -> str {
    return match m {
        Progress(n) => f"progress {n}"
        Found(s) => f"found {s}"
        Move(x, y) => f"move {x},{y}"
    }
}

fun sender<T>(f: (T) -> Msg) -> Sender<T> {
    return Sender { post: f }
}

fun pair<A, B>(f: (A, B) -> Msg) -> (A, B) -> Msg {
    return f
}

fun apply<T, U>(x: T, f: (T) -> U) -> U {
    return f(x)
}

fun on<M, T>(cx: Cx<M>, f: (T) -> M) -> (T) -> M {
    return f
}

fun wrap<T>(f: (T) -> Option<str>, x: T) -> Option<str> {
    return f(x)
}

fun main() {
    let s = sender(Msg.Progress)
    print(shown((s.post)(1)))
    print(shown((sender(Msg.Found).post)("a")))
    print(shown(pair(Msg.Move)(2, 3)))
    let cx: Cx<Msg> = Cx { tag: "ui" }
    print(shown(cx.sender(Msg.Progress)(4)))
    print(shown(cx.sender(.Found)("b")))
    print(shown(on(cx, .Progress)(6)))
    let h = Holder { make: Msg.Found }
    print(shown((h.make)("c")))
    print(apply(9, Option.Some).unwrap_or(0))
    print(apply("d", Some).unwrap_or(""))
    print(wrap(Some, "e").unwrap_or(""))
    let ms = [11, 12].map(Msg.Progress)
    print(shown(ms[1]))
    print(["f"].map(Some)[0].unwrap_or(""))
    match Box.Of(Msg.Found) {
        Of(f) => print(shown(f("g")))
    }
    print(shown((sender(f: .Found).post)("h")))
}
"""

WANT_GENERIC = "progress 1\nfound a\nmove 2,3\nprogress 4\nfound b\nprogress 6\nfound c\n9\nd\ne\nprogress 12\nf\nfound g\nfound h\n"


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class VariantValues(unittest.TestCase):
    def test_in_the_interpreter_and_natively(self):
        self.assertEqual(run_source_both_now(PROGRAM), (WANT, "", 0))

    def test_solving_a_generic_call_in_the_interpreter_and_natively(self):
        self.assertEqual(run_source_both_now(PROGRAM_GENERIC), (WANT_GENERIC, "", 0))

    def test_generic_errors(self):
        # what a variant's function type can't solve stays an error, at the
        # variant (MYLA-1192)
        e = ("enum Msg {\n    Progress(int)\n}\n\nfun apply<T, U>(x: T, f: (T) -> U) -> U {\n    return f(x)\n}\n\n"
             "fun id<T>(x: T) -> T {\n    return x\n}\n\nfun some<T>(f: (T) -> Option<T>) -> int {\n    return 1\n}\n\n"
             "fun any<M>(f: (int) -> M) -> int {\n    return 1\n}\n\n"
             "fun pair<A, B>(f: (A, B) -> Msg) -> int {\n    return 1\n}\n\n")
        cases = {
            "error_type_open": (e + "fun main() {\n    let r = apply(1, Ok)\n}\n",
                                "26:22", "cannot infer type argument(s) E for 'Result.Ok' as a function: the '(int32) -> U' expected here leaves them open"),
            "nothing_known": (e + "fun main() {\n    print(some(Option.Some))\n}\n",
                              "26:22", "cannot infer type argument(s) T for 'Option.Some' as a function: the '(T) -> Option<T>' expected here leaves them open"),
            "no_function_type": (e + "fun main() {\n    let m = id(Msg.Progress)\n}\n",
                                 "26:19", "variant 'Msg.Progress' takes 1 argument(s); call it like 'Msg.Progress(...)'"),
            "wrong_arity": (e + "fun main() {\n    print(pair(Msg.Progress))\n}\n",
                            "26:19", "variant 'Msg.Progress' takes 1 argument(s); call it like 'Msg.Progress(...)'"),
            "enum_unknown": (e + "fun main() {\n    print(any(.Progress))\n}\n",
                             "26:15", "'.Progress' is a variant of the enum its context expects"),
        }
        myla = selfhost_tool("main")
        with tempfile.TemporaryDirectory() as tmp:
            for name, (src, at, want) in cases.items():
                with self.subTest(case=name):
                    path = os.path.join(tmp, name + ".my")
                    with open(path, "w", encoding="utf-8") as fh:
                        fh.write(src)
                    proc = subprocess.run([myla, "check", path, "--stdlib", STDLIB_ROOT], capture_output=True,
                                          text=True)
                    self.assertEqual(proc.returncode, 1, proc.stderr)
                    self.assertIn(want, proc.stderr)
                    self.assertIn(f"{name}.my:{at}\n", proc.stderr)

    def test_errors(self):
        e = "enum Msg {\n    Rename(str)\n    Quit\n}\n\n"
        cases = {
            "no_function_expected": (e + "fun main() {\n    let f = Msg.Rename\n}\n",
                                     "variant 'Msg.Rename' takes 1 argument(s); call it like 'Msg.Rename(...)'"),
            "wrong_arity": (e + "fun main() {\n    let f: (str, str) -> Msg = Msg.Rename\n}\n",
                            "variant 'Msg.Rename' takes 1 argument(s); call it like 'Msg.Rename(...)'"),
            "wrong_payload": (e + "fun main() {\n    let f: (int) -> Msg = Msg.Rename\n}\n",
                              "variant 'Msg.Rename': expected 'str', found 'int32'"),
        }
        myla = selfhost_tool("main")
        with tempfile.TemporaryDirectory() as tmp:
            for name, (src, want) in cases.items():
                with self.subTest(case=name):
                    path = os.path.join(tmp, name + ".my")
                    with open(path, "w", encoding="utf-8") as fh:
                        fh.write(src)
                    proc = subprocess.run([myla, "check", path, "--stdlib", STDLIB_ROOT], capture_output=True,
                                          text=True)
                    self.assertEqual(proc.returncode, 1, proc.stderr)
                    self.assertIn(want, proc.stderr)


if __name__ == "__main__":
    unittest.main()
