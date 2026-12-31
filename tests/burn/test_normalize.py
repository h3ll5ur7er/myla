"""Burn tests: `std.normalize` (MYLA-1071) against Unicode's own conformance
file.

`tests/burn/data/unicode/NormalizationTest.txt` is Unicode 15.1.0's (UAX #15,
19,074 cases of five columns: a text and its NFC, NFD, NFKC and NFKD), the
version of the module's tables. The driver is
`tests/burn/drivers/normalize_driver.my`.

- Every column of every case has the forms the file's header says (the forms
  of a form too), and `is_nfc` is right of each.
- A character that no case of the file's part 1 is about is its own four
  forms: the header's second condition, over every scalar.
- Bytes that are no characters are copied, and nothing joins across them.

All of it runs natively; in the self-hosted interpreter part 0 of the file
and every 20th case after it.
"""
from __future__ import annotations

import os
import tempfile
import unittest

from ._native import CAN_BUILD_NATIVE, SKIP_REASON, check_file, native_build
from .test_unicode import DATA, HERE, Runner

DRIVER = os.path.join(HERE, "drivers", "normalize_driver.my")


def read_cases() -> tuple[list[list[str]], dict[str, int]]:
    """The cases, five columns of hex code points each, and the index of each
    part's first."""
    cases: list[list[str]] = []
    parts: dict[str, int] = {}
    with open(os.path.join(DATA, "NormalizationTest.txt"), encoding="utf-8") as fh:
        for line in fh:
            line = line.split("#")[0].strip()
            if line.startswith("@"):
                parts[line] = len(cases)
            elif line:
                cases.append(line.split(";")[:5])
    return cases, parts


class NormalizeConformance:
    runner: Runner

    def check_cases(self, cases: list[list[str]]) -> None:
        want: dict[str, str] = {}
        for c1, c2, c3, c4, c5 in cases:
            for text, nfc, nfd in ((c1, c2, c3), (c2, c2, c3), (c3, c2, c3), (c4, c4, c5), (c5, c4, c5)):
                want[text] = "|".join([nfc, nfd, c4, c5, "yes" if text == nfc else "no"])
        got = self.runner.run("forms", "\n".join(want) + "\n")
        bad = [f"{t}: want {w}, got {g}" for (t, w), g in zip(want.items(), got, strict=True) if w != g]
        self.assertEqual(bad[:20], [], f"{len(bad)} of {len(want)} texts differ")

    def test_bytes_that_are_no_characters(self) -> None:
        # a lone 0xFF between a letter and its accent, a cut-short sequence
        # before one, and a final 0xCC, which starts an accent
        got = self.runner.run_bytes("raw", b"e\xff\xcc\x81\xe2\x84\xcc\x81e\xcc\x81\xcc\n")
        nfd = b"e\xff\xcc\x81\xe2\x84\xcc\x81e\xcc\x81\xcc"
        nfc = b"e\xff\xcc\x81\xe2\x84\xcc\x81\xc3\xa9\xcc"
        self.assertEqual(got, b"|".join([nfc, nfd, nfc, nfd]) + b"\n")


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestNormalizeNative(NormalizeConformance, unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory()
        binary = os.path.join(cls.tmp.name, "normalize_driver")
        native_build(check_file(DRIVER), binary)
        cls.runner = Runner(binary)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp.cleanup()

    def test_every_case(self) -> None:
        cases, _ = read_cases()
        self.assertEqual(len(cases), 19074)
        self.check_cases(cases)

    def test_no_other_character_changes(self) -> None:
        cases, parts = read_cases()
        listed = [c[0] for c in cases[parts["@Part1"]:parts["@Part2"]] if any(form != c[0] for form in c)]
        self.assertGreater(len(listed), 16000)
        self.assertEqual(self.runner.run("changed", "0 10FFFF\n")[0].split(), listed)


class TestNormalizeInterpreted(NormalizeConformance, unittest.TestCase):
    runner = Runner(None, DRIVER)

    def test_some_cases(self) -> None:
        cases, parts = read_cases()
        self.check_cases(cases[:parts["@Part1"]] + cases[parts["@Part1"]::20])


if __name__ == "__main__":
    unittest.main()
