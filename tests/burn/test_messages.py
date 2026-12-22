"""Burn test: what the tools say to a user names nothing only this repository
has (D540, MYLA-1785): no decision (`(D315)`), no task (`MYLA-12`), none of
its scripts and files. Read from the sources, each string literal of the
compiler's, the CLI's and the language server's outside comments and `#test`
cases, so that a new message is held to it too."""
from __future__ import annotations

import glob
import os
import re
import unittest

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))
_NAMED = re.compile(r"\b(D\d{1,3}|MYLA-\d+)\b|\bscripts/|\bselfhost/|\btests/burn\b|\bdocs/")
# a `#test` function's `assert`s speak to whoever runs the toolchain's own tests
_OWN_TESTS = re.compile(r"^\s*(assert|expect\w*)\(")


def literals(line: str) -> list[str]:
    """The string literals of a line of Myla, its comment left out."""
    out: list[str] = []
    i = 0
    while i < len(line):
        if line.startswith("//", i):
            break
        if line[i] == '"':
            m = re.compile(r'"((?:\\.|[^"\\])*)"').match(line, i)
            if m is None:
                break
            out.append(m.group(1))
            i = m.end()
            continue
        if line[i] == "'":
            m = re.compile(r"'(\\[^']+|[^'\\])'").match(line, i)
            if m is not None:
                i = m.end()
                continue
        i += 1
    return out


class Messages(unittest.TestCase):
    def test_literals(self) -> None:
        self.assertEqual(literals('    f("a // b", \'"\', "c\\"d") // "e"'), ["a // b", 'c\\"d'])

    def test_they_name_nothing_of_this_repository(self) -> None:
        # (the embedded library is lib/'s text; tools/grammar, tools/embed
        # and tools/doc are run in the repository only)
        files = [f for f in glob.glob(os.path.join(_REPO, "selfhost", "*.my")) if not f.endswith("embedded_std.my")]
        files += glob.glob(os.path.join(_REPO, "tools", "lsp", "*.my"))
        self.assertGreater(len(files), 50)
        found = []
        for path in sorted(files):
            with open(path, encoding="utf-8") as fh:
                for n, line in enumerate(fh, 1):
                    if line.lstrip().startswith("#test") or _OWN_TESTS.match(line):
                        continue
                    for text in literals(line):
                        if _NAMED.search(text):
                            found.append(f"{os.path.relpath(path, _REPO)}:{n}: {text[:160]}")
        self.assertEqual(found, [])


if __name__ == "__main__":
    unittest.main()
