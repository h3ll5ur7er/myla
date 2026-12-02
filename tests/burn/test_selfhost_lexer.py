"""Differential burn test for the self-hosted lexer (self-hosting v0.6a).

`selfhost/lex_main.my` drives the Myla-written lexer. This test asserts that,
for every example and error-corpus file, its canonical token dump is
byte-for-byte its pinned one (`tests/burn/data/expected/tokens/`,
`tests/burn/_expected.py`, MYLA-288), which carries the retired Python lexer's
answers forward: the pins were written where the recordings agreed with the
self-hosted lexer on every file they answer. The smaller cases are pinned too
(`expected/tokens/cases/lexer/`): this module asks no recording.

The Myla lexer runs as a *native binary* built by the self-hosted compiler, so
the test needs a host that can build one (x86-64 Linux with `as`/`ld`). (It
fell back to the Python interpreter elsewhere; the self-hosted interpreter is
itself a native binary, so there is no fallback any more.)
"""
from __future__ import annotations

import os
import subprocess
import tempfile
import unittest

from ._expected import corpus, expected, expected_case, missing_message, stray
from ._native import CAN_BUILD_NATIVE, SKIP_REASON
from ._tools import selfhost_tool

_REPO = os.path.abspath(
    os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)
)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class SelfHostedLexerParity(unittest.TestCase):
    _binary: str | None = None

    @classmethod
    def setUpClass(cls) -> None:
        cls._binary = selfhost_tool("lex_main")

    def _myla_lex(self, path: str) -> str:
        proc = subprocess.run(
            [self._binary, path], capture_output=True, text=True
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return proc.stdout.rstrip("\n")

    def _pinned(self, name: str, source: str) -> str:
        """The token dump of `source`, held to its pin
        (`expected/tokens/cases/lexer/<name>.tokens`): the retired Python
        lexer's recorded answer until MYLA-288 pinned it."""
        # (newline="": the source as given, not made CRLF on Windows)
        with tempfile.NamedTemporaryFile("w", suffix=".my", encoding="utf-8", newline="", delete=False) as fh:
            fh.write(source)
        try:
            actual = self._myla_lex(fh.name)
        finally:
            os.unlink(fh.name)
        want = expected_case("tokens", "lexer", name, actual)
        self.assertIsNotNone(want, f"the case {name} has no pin: run it with MYLA_PIN_EXPECTATIONS=1")
        self.assertEqual(actual, want)
        return want

    def test_big_integer_literals(self) -> None:
        # the token dump shows the value of literals of 2^63 and above (MYLA-73)
        from .test_selfhost_parser import BIG_LITERALS

        self._pinned("big_literals", BIG_LITERALS)

    def test_a_byte_order_mark_is_skipped(self) -> None:
        # a UTF-8 BOM at the start takes no column; one elsewhere is an error
        # in both lexers (MYLA-178)
        for name, source in (("bom_first", "\ufefffun main() {\n    print(1)\n}\n"),
                             ("bom_inside", "fun main() {\n    \ufeff\n}\n")):
            with self.subTest(source=source):
                self._pinned(name, source)

    def test_unicode_identifiers_and_escapes(self) -> None:
        # XID identifiers and the escapes strings share with chars (MYLA-84, MYLA-86)
        source = ("fun größe(π: int, x\u0301: int, a\u00b7b: int) -> int {\n"
                  "    let 日本 = \"\\r\\n\\0\\'\\u{41}\\u{1F600}\"\n"
                  "    let s = f\"\\u{7B}{π}\\r\"\n"
                  "    let c = '\\\"'\n"
                  "    return π + Ⅻ + ℘\n"
                  "}\n")
        self.assertIn("größe", self._pinned("unicode", source))

    def test_corpus_tokens(self) -> None:
        # every example and error-corpus file against its pinned token dump
        # (MYLA-288, tests/burn/_expected.py): an edited or a new file is held
        # to a pin of its own, where the recordings had no answer for it
        checked = 0
        for path in corpus():
            with self.subTest(file=os.path.relpath(path, _REPO)):
                actual = self._myla_lex(path)
                want = expected("tokens", path, actual)
                if want is None:
                    self.fail(missing_message("tokens", path))
                self.assertEqual(actual, want)
                checked += 1
        # the floor: every file of the corpus compared, none skipped
        self.assertEqual(checked, len(corpus()))
        self.assertGreater(checked, 400)

    def test_no_stray_token_pins(self) -> None:
        self.assertEqual(stray("tokens"), [])


if __name__ == "__main__":
    unittest.main()
