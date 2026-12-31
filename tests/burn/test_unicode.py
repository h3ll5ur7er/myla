"""Burn tests: `std.unicode` (MYLA-983) against the Unicode conformance files
and Python's `unicodedata`.

The conformance files of Unicode 15.1.0, the version of std.unicode's tables,
are vendored in `tests/burn/data/unicode/` with Unicode's licence
(`LICENSE.txt`): `GraphemeBreakTest.txt` and `WordBreakTest.txt`
(UAX #29, 1,187 and 1,826 cases) and
`LineBreakTest.txt` (UAX #14, 10,274 cases). The driver is
`tests/burn/drivers/unicode_driver.my`.

- **Grapheme clusters**: every case's boundaries, as byte offsets, by
  `next_grapheme` forward, by `prev_grapheme` backward from the end and by
  `grapheme_ranges`.
- **Words**: every case's boundaries by `word_breaks`.
- **Line breaks**: every case's break opportunities by `line_breaks`, the
  end of the text required.
- **Characters**: for every Unicode scalar, `category`, the full case
  mappings (`char_to_upper`, `char_to_lower`, `char_to_title`, `char_fold`)
  against Python's (`unicodedata.category`, `str.upper`, `str.lower`,
  `str.title`, `str.casefold`, which are the UCD's full mappings), the width
  against the rule `char_width` documents (from the category, the East Asian
  width and the Hangul jamo's names) and `is_numeric` against the category.
  It runs only when Python's `unicodedata` is of version 15.1.0. The
  ranges of `is_default_ignorable`, which Python lacks, are written out here.

All of it runs natively, and the conformance files in the self-hosted
interpreter too (about 8 s); the interpreter checks some ranges of
characters, not all 1,112,064 scalars.
"""
from __future__ import annotations

import os
import subprocess
import tempfile
import unicodedata
import unittest

from ._native import CAN_BUILD_NATIVE, SKIP_REASON, check_file, native_build, run_argv
from ._tools import STDLIB_ROOT, selfhost_tool

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "unicode")
DRIVER = os.path.join(HERE, "drivers", "unicode_driver.my")
VERSION = "15.1.0"
# DerivedCoreProperties.txt's Default_Ignorable_Code_Point, neighbours joined
DEFAULT_IGNORABLE = ("AD..AD 34F..34F 61C..61C 115F..1160 17B4..17B5 180B..180F 200B..200F 202A..202E 2060..206F "
                     "3164..3164 FE00..FE0F FEFF..FEFF FFA0..FFA0 FFF0..FFF8 1BCA0..1BCA3 1D173..1D17A E0000..E0FFF")


def cases(name: str) -> list[tuple[list[int], list[int]]]:
    """The cases of a conformance file: the code points and the boundaries
    after the start, as indices of code points."""
    out = []
    with open(os.path.join(DATA, name), encoding="utf-8") as fh:
        for line in fh:
            line = line.split("#")[0].strip()
            if not line:
                continue
            cps: list[int] = []
            breaks: list[int] = []
            for tok in line.split():
                if tok == "÷":
                    if cps:
                        breaks.append(len(cps))
                elif tok != "×":
                    cps.append(int(tok, 16))
            out.append((cps, breaks))
    return out


def byte_offsets(cps: list[int]) -> list[int]:
    """The byte offset of each code point index of `cps`, and of the end."""
    out = [0]
    for c in cps:
        out.append(out[-1] + len(chr(c).encode("utf-8")))
    return out


def driver_input(cs: list[tuple[list[int], list[int]]]) -> str:
    return "".join(" ".join(f"{c:04X}" for c in cps) + "\n" for cps, _ in cs)


def expected_width(c: int) -> int:
    ch = chr(c)
    cat = unicodedata.category(ch)
    if cat in ("Cc", "Mn", "Me", "Zl", "Zp") or (cat == "Cf" and c != 0xAD):
        return 0
    name = unicodedata.name(ch, "")
    if name.startswith("HANGUL JUNGSEONG") or name.startswith("HANGUL JONGSEONG"):
        return 0
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1


def char_answer(c: int) -> str:
    ch = chr(c)

    def m(s: str) -> str:
        return "=" if s == ch else s

    numeric = "1" if unicodedata.category(ch)[0] == "N" else "0"
    return "\t".join([unicodedata.category(ch), m(ch.upper()), m(ch.lower()), m(ch.title()), m(ch.casefold()),
                      str(expected_width(c)), numeric])


class Runner:
    """Runs the driver natively (`binary`) or in the self-hosted interpreter."""

    def __init__(self, binary: str | None, driver: str = DRIVER):
        self.binary = binary
        self.driver = driver

    def run(self, mode: str, text: str) -> list[str]:
        return self.run_bytes(mode, text.encode("utf-8")).decode("utf-8").split("\n")[:-1]

    def run_bytes(self, mode: str, data: bytes) -> bytes:
        if self.binary is not None:
            argv, exe = run_argv(self.binary, args=[mode])
        else:
            argv, exe = [selfhost_tool("main"), "interp", self.driver, mode, "--stdlib", STDLIB_ROOT], None
        proc = subprocess.run(argv, executable=exe, input=data, capture_output=True, timeout=600)
        if proc.returncode != 0:
            raise AssertionError(f"driver {mode} failed ({proc.returncode}): {proc.stderr.decode('utf-8', 'replace')}")
        return proc.stdout


class UnicodeConformance:
    runner: Runner

    def check_graphemes(self) -> int:
        cs = cases("GraphemeBreakTest.txt")
        got = self.runner.run("graphemes", driver_input(cs))
        self.assertEqual(len(got), len(cs))
        bad = []
        for (cps, breaks), line in zip(cs, got):
            offs = byte_offsets(cps)
            want = " ".join(str(offs[b]) for b in breaks)
            if line != f"{want}|{want}|{want}":
                bad.append(f"{' '.join(f'{c:04X}' for c in cps)}: want {want}, got {line}")
        self.assertEqual(bad, [], f"{len(bad)} of {len(cs)} grapheme cases fail")
        return len(cs)

    def check_words(self) -> int:
        cs = cases("WordBreakTest.txt")
        got = self.runner.run("words", driver_input(cs))
        bad = []
        for (cps, breaks), line in zip(cs, got, strict=True):
            offs = byte_offsets(cps)
            want = " ".join(str(offs[b]) for b in breaks)
            if line != want:
                bad.append(f"{' '.join(f'{c:04X}' for c in cps)}: want {want}, got {line}")
        self.assertEqual(bad, [], f"{len(bad)} of {len(cs)} word cases fail")
        return len(cs)

    def check_lines(self) -> int:
        cs = cases("LineBreakTest.txt")
        got = self.runner.run("lines", driver_input(cs))
        self.assertEqual(len(got), len(cs))
        bad = []
        for (cps, breaks), line in zip(cs, got):
            offs = byte_offsets(cps)
            want = " ".join(str(offs[b]) for b in breaks)
            have = line.replace("!", "")
            if have != want or not line.endswith("!"):
                bad.append(f"{' '.join(f'{c:04X}' for c in cps)}: want {want}, got {line}")
        self.assertEqual(bad, [], f"{len(bad)} of {len(cs)} line break cases fail")
        return len(cs)

    def test_bytes_that_are_no_characters(self) -> None:
        # each byte that doesn't start a well-formed character is one
        # character of its own (U+FFFD's properties), copied by the case
        # functions: a lone 0xFF, a cut-short three-byte sequence, a final 0xEF
        got = self.runner.run_bytes("raw", b"a\xff\xc3\xa9\xe2\x82 x\xef\n")
        offsets = b"1 2 4 5 6 7 8 9"
        self.assertEqual(got, b"|".join([offsets, offsets, offsets, b"7 9!", b"A\xff\xc3\x89\xe2\x82 X\xef",
                                         b"A\xff\xc3\x89\xe2\x82 X\xef", b"a\xff\xc3\xa9\xe2\x82 x\xef"]) + b"\n")

    def check_composites(self, cps: range) -> None:
        """`compose` against NFC: each character that decomposes to two or
        more, from all its marks and from what is left of it without each
        mark in turn (`ê` and a dot below: `ệ`)."""
        if unicodedata.unidata_version != VERSION:
            self.skipTest(f"Python's unicodedata is {unicodedata.unidata_version}, not {VERSION}")
        want: dict[str, str] = {}
        for c in cps:
            if 0xD800 <= c <= 0xDFFF:
                continue
            whole = unicodedata.normalize("NFD", chr(c))
            if len(whole) < 2:
                continue
            texts = {whole}
            for i in range(1, len(whole)):
                rest = unicodedata.normalize("NFC", whole[:i] + whole[i + 1:])
                if len(rest) == 1:
                    texts.add(rest + whole[i])
            for t in texts:
                nfc = unicodedata.normalize("NFC", t)
                if len(t) == 2 or len(nfc) == 1:
                    want[" ".join(f"{ord(x):04X}" for x in t)] = " ".join(f"{ord(x):X}" for x in nfc)
        self.assertGreater(len(want), 500)
        got = self.runner.run("compose", "\n".join(want) + "\n")
        bad = [f"{t}: want {w}, got {g}" for (t, w), g in zip(want.items(), got, strict=True) if w != g]
        self.assertEqual(bad[:20], [], f"{len(bad)} of {len(want)} differ from NFC")

    def check_chars(self, ranges: list[tuple[int, int]]) -> None:
        if unicodedata.unidata_version != VERSION:
            self.skipTest(f"Python's unicodedata is {unicodedata.unidata_version}, not {VERSION}")
        text = "".join(f"{a:X} {b:X}\n" for a, b in ranges)
        got = self.runner.run("chars", text)
        cps = [c for a, b in ranges for c in range(a, b + 1) if not 0xD800 <= c <= 0xDFFF]
        self.assertEqual(len(got), len(cps))
        bad = []
        for c, line in zip(cps, got):
            fields = line.split("\t")
            mine = "\t".join(fields[:6] + [fields[6][1]])
            want = char_answer(c)
            if mine != want:
                bad.append(f"U+{c:04X}: want {want!r}, got {mine!r}")
        self.assertEqual(bad[:20], [], f"{len(bad)} of {len(cps)} characters differ")


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestUnicodeNative(UnicodeConformance, unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory()
        binary = os.path.join(cls.tmp.name, "unicode_driver")
        native_build(check_file(DRIVER), binary)
        cls.runner = Runner(binary)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp.cleanup()

    def test_grapheme_break_test(self) -> None:
        self.assertEqual(self.check_graphemes(), 1187)

    def test_word_break_test(self) -> None:
        self.assertEqual(self.check_words(), 1826)

    def test_line_break_test(self) -> None:
        self.assertEqual(self.check_lines(), 10274)

    def test_every_scalar(self) -> None:
        self.check_chars([(0, 0x10FFFF)])

    def test_every_default_ignorable(self) -> None:
        self.assertEqual(self.runner.run("ignorable", "0 10FFFF\n"), [DEFAULT_IGNORABLE])

    def test_every_composite(self) -> None:
        self.check_composites(range(0x110000))


class TestUnicodeInterpreted(UnicodeConformance, unittest.TestCase):
    runner = Runner(None)

    def test_grapheme_break_test(self) -> None:
        self.assertEqual(self.check_graphemes(), 1187)

    def test_word_break_test(self) -> None:
        self.assertEqual(self.check_words(), 1826)

    def test_line_break_test(self) -> None:
        self.assertEqual(self.check_lines(), 10274)

    def test_some_composites(self) -> None:
        self.check_composites(range(0xC0, 0x2000))

    def test_some_scalars(self) -> None:
        self.check_chars([(0, 0x24F), (0x370, 0x3FF), (0x1E00, 0x1FFF), (0xFB00, 0xFB4F), (0x1F600, 0x1F64F)])


if __name__ == "__main__":
    unittest.main()
