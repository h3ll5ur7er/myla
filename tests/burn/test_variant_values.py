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


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class VariantValues(unittest.TestCase):
    def test_in_the_interpreter_and_natively(self):
        self.assertEqual(run_source_both_now(PROGRAM), (WANT, "", 0))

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
