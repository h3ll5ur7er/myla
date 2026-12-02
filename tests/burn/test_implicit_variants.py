"""Burn test: a variant by its name alone where its enum is expected (D318,
MYLA-989).

`.Name` and `.Name(args)` where an expression starts construct a variant of
the enum the context expects: a parameter's type, an annotated `let` or
`var`, a struct literal's field, a `return`, an assignment's target, a list's
element type, the other side of `==`. The checker names the enum, so the
interpreter and native code see `E.Name` and agree."""
import os
import subprocess
import tempfile
import unittest

from tests.burn._native import CAN_BUILD_NATIVE, SKIP_REASON, run_source_both_now
from tests.burn._tools import STDLIB_ROOT, selfhost_tool

PROGRAM = """#derive(Eq)
enum Font {
    Body
    Title
    Sized(int)
}

#derive(Eq)
enum Align {
    Leading
    Center
    Trailing
}

struct Text {
    s: str,
    font: Font,
    align: Align,
}

fun font_name(f: Font) -> str {
    return match f {
        .Body => "body"
        .Title => "title"
        .Sized(n) => f"{n}pt"
    }
}

fun text(s: str, font: Font = .Body, align: Align = .Leading) -> Text {
    return Text { s: s, font: font, align: align }
}

fun default_align() -> Align {
    return .Center
}

fun maybe(n: int) -> Option<int> {
    if n > 0 {
        return .Some(n)
    }
    return .None
}

impl Text {
    fun with_font(self, f: Font) -> Text {
        return Text { s: self.s, font: f, align: self.align }
    }
}

fun main() {
    print(font_name(.Title))
    print(font_name(.Sized(14)))
    let a: Align = .Leading
    var f: Font = .Body
    f = .Sized(9)
    print(font_name(f))
    let t = Text { s: "hi", font: .Title, align: .Trailing }
    print(font_name(t.font))
    print(t.align == .Trailing)
    print(.Leading == a)
    print(a != .Center)
    print(default_align() == .Center)
    let fonts: [Font] = [.Body, .Sized(20), .Title]
    for x in fonts {
        print(font_name(x))
    }
    let u = text("x", font: .Sized(3))
    print(font_name(u.with_font(.Title).font))
    print(u.align == Align.Leading)
    print(maybe(4).unwrap_or(0))
    print(maybe(-1).unwrap_or(0))
    let big = if u.s == "x" { Font.Title } else { .Body }
    print(font_name(big))
    let g: Font = match a {
        .Leading => .Sized(1)
        _ => .Body
    }
    print(font_name(g))
}
"""

WANT = ("title\n14pt\n9pt\ntitle\ntrue\ntrue\ntrue\ntrue\nbody\n20pt\ntitle\ntitle\ntrue\n4\n0\ntitle\n1pt\n")


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class ImplicitVariants(unittest.TestCase):
    def test_in_the_interpreter_and_natively(self):
        self.assertEqual(run_source_both_now(PROGRAM), (WANT, "", 0))

    def test_errors(self):
        e = "enum Font {\n    Body\n    Title\n}\n\n"
        cases = {
            "no_expected": (e + "fun main() {\n    let x = .Title\n}\n",
                            "'.Title' is a variant of the enum its context expects, but none is expected here"),
            "not_an_enum": (e + "fun main() {\n    let x: int = .Title\n}\n",
                            "'.Title' is a variant of the enum its context expects, but a 'int32' is expected here"),
            "no_such_variant": (e + "fun main() {\n    let x: Font = .Bold\n}\n", "enum 'Font' has no variant 'Bold'"),
            "statement_start": (e + "fun main() {\n    .Title\n}\n", "a statement can't start with '.'"),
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

    def test_the_fix_names_the_enum(self):
        src = "enum Font {\n    Body\n    Title\n}\n\nfun main() {\n    let x = .Title\n}\n"
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "fix.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(src)
            proc = subprocess.run([selfhost_tool("main"), "check", path, "--stdlib", STDLIB_ROOT],
                                  capture_output=True, text=True)
            self.assertIn("help: write 'Font.Title'", proc.stderr)


if __name__ == "__main__":
    unittest.main()
