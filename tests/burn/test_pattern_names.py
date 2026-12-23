"""Burn test: a name in a pattern that is nearly a variant's (D542, MYLA-1785).

`Gren => …` in a match on an enum with `Green` is a new name, which matches
every value; the checker warns of it, and of no name a program chooses for
the rest (`other`, `err`)."""
import os
import subprocess
import tempfile
import unittest

from ._native import shown
from ._tools import STDLIB_ROOT, selfhost_tool

HEAD = "enum Color { Red\n    Green\n    Custom(int) }\n\n"


def matching(arms: str, on: str = "c", ty: str = "Color") -> str:
    return HEAD + f"fun name(c: {ty}) -> str {{\n    return match {on} {{\n{arms}    }}\n}}\n\nfun main() {{\n}}\n"


class PatternNames(unittest.TestCase):
    def check(self, src: str) -> tuple[int, str]:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "p.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(src)
            proc = subprocess.run([selfhost_tool("main"), "check", path, "--stdlib", STDLIB_ROOT], capture_output=True, text=True)
            return proc.returncode, proc.stderr.replace(shown(path), "p.my")

    def test_a_near_variant_is_warned_of(self) -> None:
        self.assertEqual(self.check(matching('        .Red => "r"\n        Gren => "g"\n')), (0,
            "warning: 'Gren' is no variant of 'Color' but a new name, which matches every value here\n"
            "  --> p.my:8:9\n   |\n8  |         Gren => \"g\"\n   |         ^^^^\n"
            "help: did you mean '.Green'? To match every value, write '_' or another name\n\n".replace("   |", "  |").replace("8  |", "8 |")))
        for arms, ty, want in (('        Some(Gren) => "g"\n        None => "n"\n', "Option<Color>", "'.Green'"),
                               ('        green => "g"\n', "Color", "'.Green'"),
                               ('        Custm => "g"\n', "Color", "'.Custom(…)'"),
                               ('        none => "n"\n', "Option<Color>", "'.None'")):
            with self.subTest(arms=arms):
                code, err = self.check(matching(arms, ty=ty))
                self.assertEqual((code, err.count("warning:")), (0, 1), err)
                self.assertIn(f"did you mean {want}?", err)

    def test_other_names_are_not(self) -> None:
        for arms, ty in (('        .Red => "r"\n        other => "o"\n', "Color"), ('        custom => "c"\n', "Color"),
                         ('        gren => "c"\n', "Color"), ('        Everything => "c"\n', "Color"),
                         ('        Ok(v) => "v"\n        err => "e"\n', "Result<int, str>"), ('        c2 => "c"\n', "Color")):
            with self.subTest(arms=arms):
                self.assertEqual(self.check(matching(arms, ty=ty)), (0, ""))

    def test_beside_the_error_it_leads_to(self) -> None:
        code, err = self.check(matching('        Gren => "g"\n        .Red => "r"\n        _ => "o"\n'))
        self.assertEqual(code, 1)
        self.assertIn("help: 'Gren' is a new name, which matches everything: did you mean '.Green'?", err)
        self.assertIn("unreachable match arm", err)


if __name__ == "__main__":
    unittest.main()
