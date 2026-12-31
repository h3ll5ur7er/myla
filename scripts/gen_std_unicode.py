#!/usr/bin/env python3
"""Generate the tables of std.unicode (MYLA-983) from the Unicode Character
Database, version 15.1.0: the version `selfhost/unicode.my` uses.

The tables are the part of `lib/std/unicode.my` between the lines
`// --- BEGIN GENERATED TABLES` and `// --- END GENERATED TABLES`; the rest of
the module is written by hand. The script reads these UCD files from a
directory (`--ucd DIR`), or downloads them into one first (`--fetch DIR`):

    UnicodeData.txt  SpecialCasing.txt  CaseFolding.txt  PropList.txt
    DerivedCoreProperties.txt  LineBreak.txt  EastAsianWidth.txt
    auxiliary/GraphemeBreakProperty.txt  emoji/emoji-data.txt
    CompositionExclusions.txt

    python3 scripts/gen_std_unicode.py --fetch /tmp/ucd           # download, then write
    python3 scripts/gen_std_unicode.py --ucd /tmp/ucd             # write the tables
    python3 scripts/gen_std_unicode.py --ucd /tmp/ucd --check     # fail if they aren't current

The UCD files are not vendored (4.5 MB); the conformance files the burn test
reads are (`tests/burn/data/unicode/`).

How the tables are stored (Myla's constants hold scalars and strings only):
every table is a `str` constant of digits in base 95, one byte each, the byte
`32 + digit` (printable ASCII; `"` and `\\` are escaped in the source).

- Character properties: a three-stage trie. `STAGE1[cp >> 9]` is a block of
  `STAGE2`, whose entry `(cp >> 3) & 63` is a block of `STAGE3`, whose entry
  `cp & 7` is a record. Every index is two digits. A record (`RECORDS`, five
  digits) is the general category; the grapheme cluster break property
  times 4 plus Indic_Conjunct_Break; the line break class; the East Asian
  width; and flags (Extended_Pictographic 1, Alphabetic 2, White_Space 4,
  Cased 8, Case_Ignorable 16, Default_Ignorable_Code_Point 32).
- Case mappings: runs of code points `start, start + stride, ...` that map
  to themselves plus one delta (`UPPER`, `LOWER`, `TITLE` where the title
  case differs from the upper case, `FOLD`): eight digits a run, the start
  (3), `(count - 1) * 2 + stride - 1` (2) and the delta plus 428687 (3),
  sorted by start. The mappings to several characters (SpecialCasing.txt's
  unconditional ones, CaseFolding.txt's status F) are `*_FULL` (six digits
  an entry: the code point (3), the byte offset into `*_FULL_TEXT` (2) and
  the length in bytes (1)) and the text they index.
- Canonical composition (`compose`): the primary composites by the mark that
  ends them. `COMPOSE_MARKS` has seven digits a mark, sorted: the mark (3),
  its canonical combining class (2) and where its entries start in `COMPOSE`
  (2), a last one for the end; `COMPOSE` six digits an entry, sorted by the
  first character within a mark: the first character (3) and the composite
  (3). Hangul's syllables are computed, not in the table.
"""
from __future__ import annotations

import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODULE = os.path.join(ROOT, "lib", "std", "unicode.my")
VERSION = "15.1.0"
BASE_URL = f"https://www.unicode.org/Public/{VERSION}/ucd/"
FILES = ["UnicodeData.txt", "SpecialCasing.txt", "CaseFolding.txt", "PropList.txt",
         "DerivedCoreProperties.txt", "LineBreak.txt", "EastAsianWidth.txt",
         "auxiliary/GraphemeBreakProperty.txt", "emoji/emoji-data.txt",
         "CompositionExclusions.txt"]
BEGIN = "// --- BEGIN GENERATED TABLES"
END = "// --- END GENERATED TABLES"
N = 0x110000

# The orders the module's code knows (its enum `Category` and constants).
GC = ["Lu", "Ll", "Lt", "Lm", "Lo", "Mn", "Mc", "Me", "Nd", "Nl", "No", "Pc", "Pd", "Ps", "Pe",
      "Pi", "Pf", "Po", "Sm", "Sc", "Sk", "So", "Zs", "Zl", "Zp", "Cc", "Cf", "Cs", "Co", "Cn"]
GCB = ["Other", "CR", "LF", "Control", "Extend", "ZWJ", "Regional_Indicator", "Prepend",
       "SpacingMark", "L", "V", "T", "LV", "LVT"]
GCB_CONST = ["OTHER", "CR", "LF", "CONTROL", "EXTEND", "ZWJ", "RI", "PREPEND", "SPACING_MARK",
             "L", "V", "T", "LV", "LVT"]
INCB = ["None", "Consonant", "Extend", "Linker"]
LB = ["XX", "AI", "AK", "AL", "AP", "AS", "B2", "BA", "BB", "BK", "CB", "CJ", "CL", "CM", "CP",
      "CR", "EB", "EM", "EX", "GL", "H2", "H3", "HL", "HY", "ID", "IN", "IS", "JL", "JT", "JV",
      "LF", "NL", "NS", "NU", "OP", "PO", "PR", "QU", "RI", "SA", "SG", "SP", "SY", "VF", "VI",
      "WJ", "ZW", "ZWJ"]
EAW = ["N", "A", "H", "W", "F", "Na"]
BASE = 95
SHIFT1, SHIFT2 = 9, 3
DELTA_BIAS = BASE ** 3 // 2


def fetch(directory: str) -> None:
    os.makedirs(directory, exist_ok=True)
    for f in FILES:
        dest = os.path.join(directory, os.path.basename(f))
        if not os.path.exists(dest):
            with urllib.request.urlopen(BASE_URL + f) as r, open(dest, "wb") as out:
                out.write(r.read())


class Ucd:
    def __init__(self, directory: str) -> None:
        self.dir = directory
        self.gc = ["Cn"] * N
        self.upper: dict[int, int] = {}
        self.lower: dict[int, int] = {}
        self.title: dict[int, int] = {}
        self.ccc: dict[int, int] = {}
        pairs: dict[int, tuple[int, int]] = {}
        prev = 0
        for line in self.lines("UnicodeData.txt", strip_comments=False):
            f = line.split(";")
            cp = int(f[0], 16)
            if f[1].endswith(", Last>"):
                for c in range(prev + 1, cp):
                    self.gc[c] = f[2]
            self.gc[cp] = f[2]
            prev = cp
            if f[3] != "0":
                self.ccc[cp] = int(f[3])
            if f[5] and "<" not in f[5] and " " in f[5]:
                a, b = (int(x, 16) for x in f[5].split())
                pairs[cp] = (a, b)
            if f[12]:
                self.upper[cp] = int(f[12], 16)
            if f[13]:
                self.lower[cp] = int(f[13], 16)
            if f[12] or f[14]:
                self.title[cp] = int(f[14], 16) if f[14] else self.upper[cp]
        # the primary composites: what an excluded or a non-starter's
        # decomposition gives is never composed (UAX #15)
        excluded = {int(line, 16) for line in self.lines("CompositionExclusions.txt")}
        self.composites = {cp: p for cp, p in pairs.items()
                           if cp not in excluded and cp not in self.ccc and p[0] not in self.ccc}
        self.gcb = self.prop("GraphemeBreakProperty.txt", "Other")
        self.lb = self.prop("LineBreak.txt", "XX")
        self.eaw = self.prop("EastAsianWidth.txt", "N")
        self.incb = self.prop("DerivedCoreProperties.txt", "None", "InCB")
        self.ep = self.flag("emoji-data.txt", "Extended_Pictographic")
        self.alpha = self.flag("DerivedCoreProperties.txt", "Alphabetic")
        self.space = self.flag("PropList.txt", "White_Space")
        self.cased = self.flag("DerivedCoreProperties.txt", "Cased")
        self.ignorable = self.flag("DerivedCoreProperties.txt", "Case_Ignorable")
        self.invisible = self.flag("DerivedCoreProperties.txt", "Default_Ignorable_Code_Point")
        # unconditional full mappings of SpecialCasing.txt
        self.full_lower: dict[int, list[int]] = {}
        self.full_title: dict[int, list[int]] = {}
        self.full_upper: dict[int, list[int]] = {}
        for line in self.lines("SpecialCasing.txt"):
            f = [x.strip() for x in line.split(";")]
            if f[4]:
                continue  # a condition: Final_Sigma is done in code, the rest is language-specific
            cp = int(f[0], 16)
            for i, table in ((1, self.full_lower), (2, self.full_title), (3, self.full_upper)):
                table[cp] = [int(x, 16) for x in f[i].split()]
        self.fold: dict[int, int] = {}
        self.full_fold: dict[int, list[int]] = {}
        for line in self.lines("CaseFolding.txt"):
            f = [x.strip() for x in line.split(";")]
            cp = int(f[0], 16)
            if f[1] == "C":
                self.fold[cp] = int(f[2], 16)
            elif f[1] == "F":
                self.full_fold[cp] = [int(x, 16) for x in f[2].split()]

    def lines(self, name: str, strip_comments: bool = True):
        with open(os.path.join(self.dir, name), encoding="utf-8") as fh:
            for line in fh:
                if strip_comments:
                    line = line.split("#")[0]
                line = line.strip()
                if line:
                    yield line

    def ranges(self, name: str):
        for line in self.lines(name):
            parts = [p.strip() for p in line.split(";")]
            a, _, b = parts[0].partition("..")
            yield int(a, 16), int(b or a, 16), parts[1:]

    def prop(self, name: str, default: str, key: str | None = None) -> list[str]:
        out = [default] * N
        for lo, hi, rest in self.ranges(name):
            if key is not None:
                if rest[0] != key:
                    continue
                rest = rest[1:]
            out[lo:hi + 1] = [rest[0]] * (hi - lo + 1)
        return out

    def flag(self, name: str, key: str) -> bytearray:
        out = bytearray(N)
        for lo, hi, rest in self.ranges(name):
            if rest[0] == key:
                out[lo:hi + 1] = b"\x01" * (hi - lo + 1)
        return out


def digits(n: int, width: int) -> list[int]:
    assert 0 <= n < BASE ** width, (n, width)
    out = []
    for _ in range(width):
        out.append(n % BASE)
        n //= BASE
    return out[::-1]


def literal(ds: list[int]) -> str:
    """The digits as the text of Myla string literals, joined with `+`."""
    chunks = []
    line = []
    for d in ds:
        ch = chr(32 + d)
        line.append("\\" + ch if ch in "\"\\" else ch)
        if len(line) == 100:
            chunks.append('"' + "".join(line) + '"')
            line = []
    if line or not chunks:
        chunks.append('"' + "".join(line) + '"')
    return " +\n    ".join(chunks)


def myla_text(cps: list[int]) -> str:
    return "".join(chr(c) if 32 <= c < 127 and chr(c) not in "\"\\{}" else f"\\u{{{c:x}}}" for c in cps)


def runs(mapping: dict[int, int]) -> list[tuple[int, int, int, int]]:
    """(start, count, stride, delta) runs covering `mapping` exactly."""
    keys = sorted(mapping)
    out = []
    i = 0
    while i < len(keys):
        start = keys[i]
        delta = mapping[start] - start
        best = (1, 1)
        for stride in (1, 2):
            n = 1
            while i + n < len(keys) and keys[i + n] == start + n * stride and mapping[keys[i + n]] - keys[i + n] == delta:
                n += 1
            if n > best[0]:
                best = (n, stride)
        n, stride = best
        out.append((start, n, stride, delta))
        i += n
    return out


def run_table(mapping: dict[int, int]) -> list[int]:
    ds: list[int] = []
    for start, n, stride, delta in runs(mapping):
        ds += digits(start, 3) + digits((n - 1) * 2 + stride - 1, 2) + digits(delta + DELTA_BIAS, 3)
    return ds


def full_table(mapping: dict[int, list[int]]) -> tuple[list[int], str, int]:
    ds: list[int] = []
    text = []
    offset = 0
    for cp in sorted(mapping):
        s = "".join(chr(c) for c in mapping[cp])
        n = len(s.encode("utf-8"))
        ds += digits(cp, 3) + digits(offset, 2) + digits(n, 1)
        text.append(myla_text(mapping[cp]))
        offset += n
    return ds, "".join(text), offset


def tables(u: Ucd) -> tuple[str, dict[str, int]]:
    flags = [u.ep[c] | u.alpha[c] << 1 | u.space[c] << 2 | u.cased[c] << 3 | u.ignorable[c] << 4 | u.invisible[c] << 5
             for c in range(N)]
    recs: dict[tuple, int] = {}
    ids = []
    for c in range(N):
        r = (GC.index(u.gc[c]), GCB.index(u.gcb[c]) * 4 + INCB.index(u.incb[c]), LB.index(u.lb[c]),
             EAW.index(u.eaw[c]), flags[c])
        ids.append(recs.setdefault(r, len(recs)))
    b3: dict[tuple, int] = {}
    mid = []
    size3 = 1 << SHIFT2
    for i in range(0, N, size3):
        mid.append(b3.setdefault(tuple(ids[i:i + size3]), len(b3)))
    b2: dict[tuple, int] = {}
    top = []
    size2 = 1 << (SHIFT1 - SHIFT2)
    for i in range(0, len(mid), size2):
        top.append(b2.setdefault(tuple(mid[i:i + size2]), len(b2)))
    stage1 = [d for x in top for d in digits(x, 2)]
    stage2 = [d for blk in b2 for x in blk for d in digits(x, 2)]
    stage3 = [d for blk in b3 for x in blk for d in digits(x, 2)]
    records = [d for r in recs for d in digits(r[0], 1) + digits(r[1], 1) + digits(r[2], 1) + digits(r[3], 1) + digits(r[4], 1)]

    # simple mappings, without the identities
    upper = {c: t for c, t in u.upper.items() if t != c}
    lower = {c: t for c, t in u.lower.items() if t != c}
    title = {c: t for c, t in u.title.items() if t != upper.get(c, c)}
    fold = dict(u.fold)

    def multi(table: dict[int, list[int]], simple: dict[int, int]) -> dict[int, list[int]]:
        return {c: m for c, m in table.items() if not (len(m) == 1 and m[0] == simple.get(c, c))}

    full_upper = multi(u.full_upper, upper)
    full_lower = multi(u.full_lower, lower)
    title_simple = {c: u.title.get(c, c) for c in u.full_title}
    full_title = multi(u.full_title, title_simple)
    full_fold = dict(u.full_fold)
    for t in (full_upper, full_lower, full_title, full_fold):
        assert all(len(m) > 1 for m in t.values()), "a full mapping to one character that isn't the simple one"
    assert all(c < BASE ** 3 for t in (upper, lower, title, fold) for c in t)

    out = []
    sizes = {}

    def const(name: str, ds: list[int], comment: str) -> None:
        sizes[name] = len(ds)
        out.append(f"// {comment} ({len(ds)} bytes)\nconst {name}: str = {literal(ds)}\n")

    out.append(f'// The version of the Unicode Character Database the tables are from.\npub const UNICODE_VERSION: str = "{VERSION}"\n')
    consts = [f"const GB_{n}: int = {i}" for i, n in enumerate(GCB_CONST)]
    consts += [f"const INCB_{n.upper()}: int = {i}" for i, n in enumerate(INCB)]
    consts += [f"const LB_{n}: int = {i}" for i, n in enumerate(LB)]
    consts += [f"const EAW_{n.upper()}: int = {i}" for i, n in enumerate(EAW)]
    out.append("// The values of the records' fields.\n" + "\n".join(consts) + "\n")
    const("STAGE1", stage1, f"{len(top)} blocks of STAGE2, one per 512 code points")
    const("STAGE2", stage2, f"{len(b2)} blocks of 64 blocks of STAGE3")
    const("STAGE3", stage3, f"{len(b3)} blocks of 8 records")
    const("RECORDS", records, f"{len(recs)} records of 5 digits")
    for name, m in (("UPPER", upper), ("LOWER", lower), ("TITLE", title), ("FOLD", fold)):
        const(name, run_table(m), f"{len(runs(m))} runs of simple {name.lower()} case mappings")
    for name, m in (("UPPER", full_upper), ("LOWER", full_lower), ("TITLE", full_title), ("FOLD", full_fold)):
        ds, text, nbytes = full_table(m)
        const(name + "_FULL", ds, f"{len(m)} full {name.lower()} case mappings")
        sizes[name + "_FULL_TEXT"] = nbytes
        out.append(f"const {name}_FULL_TEXT: str = \"{text}\"\n")
    by_mark = sorted((b, a, cp) for cp, (a, b) in u.composites.items())
    marks = sorted({b for b, _, _ in by_mark})
    starts = {b: i for i, (b, _, _) in reversed(list(enumerate(by_mark)))}
    ends = [d for b in marks for d in digits(b, 3) + digits(u.ccc.get(b, 0), 2) + digits(starts[b], 2)]
    const("COMPOSE_MARKS", ends + digits(0, 5) + digits(len(by_mark), 2), f"{len(marks)} marks that compose, and the end")
    const("COMPOSE", [d for _, a, cp in by_mark for d in digits(a, 3) + digits(cp, 3)], f"{len(by_mark)} composites by their marks")
    return "\n".join(out), sizes


def render(u: Ucd) -> str:
    with open(MODULE, encoding="utf-8") as fh:
        src = fh.read()
    head, rest = src.split(BEGIN + "\n", 1)
    _, tail = rest.split(END + "\n", 1)
    body, sizes = tables(u)
    note = (f"// Generated by scripts/gen_std_unicode.py from the Unicode Character Database\n"
            f"// {VERSION}: don't edit, run the script. {sum(sizes.values())} bytes of tables.\n\n")
    return head + BEGIN + "\n" + note + body + END + "\n" + tail


def main() -> int:
    args = sys.argv[1:]
    check = "--check" in args
    if "--fetch" in args:
        directory = args[args.index("--fetch") + 1]
        fetch(directory)
    elif "--ucd" in args:
        directory = args[args.index("--ucd") + 1]
    else:
        print(__doc__, file=sys.stderr)
        return 2
    text = render(Ucd(directory))
    with open(MODULE, encoding="utf-8") as fh:
        current = fh.read()
    if check:
        if current != text:
            print("stale (run python3 scripts/gen_std_unicode.py --ucd DIR): lib/std/unicode.my", file=sys.stderr)
            return 1
        return 0
    if current != text:
        with open(MODULE, "w", encoding="utf-8") as fh:
            fh.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
