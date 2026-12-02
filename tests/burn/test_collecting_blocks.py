"""Burn test: a call's trailing block that collects (D321, MYLA-990 step 2).

Where the last parameter is a list `[T]`, a trailing block collects: each
expression statement of type `T` is added to the list, one of type `[T]`
adds its elements, one without a value stays a statement; `let`, `if`,
`for`, `while` and `match` are ordinary statements whose blocks collect too.
The checker makes the block a function that builds the list, so the
interpreter and native code see an ordinary call and agree."""
import os
import subprocess
import tempfile
import unittest

from tests.burn._native import CAN_BUILD_NATIVE, SKIP_REASON, run_source_both_now
from tests.burn._tools import STDLIB_ROOT, selfhost_tool

PROGRAM = """enum View {
    Text(str)
    Stack(str, [View])
}

fun text(s: str) -> View {
    return View.Text(s)
}

fun vstack(spacing: int = 0, children: [View] = []) -> View {
    return View.Stack(f"v{spacing}", children)
}

fun hstack(children: [View]) -> View {
    return View.Stack("h", children)
}

fun shown(v: View) -> str {
    return match v {
        Text(s) => s
        Stack(kind, cs) => {
            var out = kind + "["
            var first = true
            for c in cs {
                if !first {
                    out = out + " "
                }
                out = out + shown(c)
                first = false
            }
            out + "]"
        }
    }
}

fun numbers(xs: [int]) -> int {
    var total = 0
    for x in xs {
        total = total * 10 + x
    }
    return total
}

fun main() {
    let count = 12
    let tags = ["a", "b"]
    let v = vstack(spacing: 8) {
        text("title")
        hstack() {
            text("-")
            text("+")
        }
        if count > 9 {
            text("big")
        } else {
            text("small")
        }
        let label = f"n={count}"
        text(label)
        print("a statement without a value stays one")
        for t in tags {
            text(t)
        }
        match count % 2 {
            0 => text("even")
            _ => text("odd")
        }
        [text("x"), text("y")]
    }
    print(shown(v))
    print(shown(vstack() { }))
    print(numbers() {
        1
        var i = 2
        while i < 5 {
            i
            i += 1
        }
    })
}
"""

WANT = ("a statement without a value stays one\n"
        "v8[title h[- +] big n=12 a b even x y]\nv0[]\n1234\n")


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class CollectingBlocks(unittest.TestCase):
    def test_in_the_interpreter_and_natively(self):
        self.assertEqual(run_source_both_now(PROGRAM), (WANT, "", 0))

    def test_errors(self):
        f = "fun total(xs: [int]) -> int {\n    return xs.len()\n}\n\n"
        cases = {
            "wrong_type": (f + "fun main() {\n    print(total() {\n        \"x\"\n    })\n}\n",
                           "a statement of a block collecting '[int32]' gives a 'str'"),
            "return": (f + "fun g() -> int {\n    return total() {\n        return 1\n    }\n}\n\nfun main() {\n}\n",
                       "a collecting block can't 'return'"),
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
