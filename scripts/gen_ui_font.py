#!/usr/bin/env python3
"""Generate `lib/ui/firacode.my`, the font lib/ui draws with when a program
names none (MYLA-1283, MYLA-1331): a subset of Fira Code 6.2, Regular and
Bold, as two `str` constants of base-95 digits.

The source is Fira Code's release 6.2 from its GitHub project, checked by
its SHA-256 (the archive and the two TrueType files taken from it):

    python3 scripts/gen_ui_font.py --fetch /tmp/firacode     # download, then write
    python3 scripts/gen_ui_font.py --src /tmp/firacode       # write the module
    python3 scripts/gen_ui_font.py --src /tmp/firacode --check   # fail if it isn't current
    python3 scripts/gen_ui_font.py --src /tmp/firacode --cases   # and tests/ui/ligatures_test.my

`--cases` also writes `tests/ui/ligatures_test.my`: for each string of
`CASES`, the glyphs HarfBuzz (`pip install uharfbuzz`) gives it in each
subset face with `calt` on, which std.font's GSUB must give too.

It needs fontTools (`pip install fonttools`); the output is the same for the
same fontTools version (the module names it), which the subset's bytes can
depend on. The release isn't vendored (2.4 MB): its files' hashes are here
and in `lib/ui/fonts/README.md`.

What is kept of each face (`subset`): the characters of `UNICODES` (Basic
Latin, Latin-1 Supplement, Latin Extended-A, general punctuation, the euro
sign, arrows, mathematical operators, miscellaneous technical, box drawing,
block elements, geometric shapes, miscellaneous symbols, dingbats), the
glyphs Fira Code's `calt` and `liga` features substitute for them (its
ligatures), and the tables std.font reads (`cmap`, `glyf`, `loca`, `hmtx`,
`hhea`, `head`, `maxp`, `OS/2`, `name`, `post` as format 3) plus `GSUB` and
`GDEF`; no hinting (std.font doesn't hint) and no `GPOS` (a monospaced face
needs no kerning; its mark positioning is for combining accents, which the
subset's precomposed letters don't need). The `name` table keeps every
record, the copyright (name 0) and the licence (names 13 and 14) among them,
and its version (name 5) says it is this subset.

The licence: the SIL Open Font License 1.1, whose text the module carries in
its header and `lib/ui/fonts/OFL.txt` beside it. Fira Code declares no
Reserved Font Name (its copyright line is "Copyright (c) 2014, The Fira Code
Project Authors (https://github.com/tonsky/FiraCode)" with none after it), so
the subset, a Modified Version, may keep the name; it says it is a subset in
its version string.

How the bytes are stored (Myla's constants hold scalars and strings, and a
string literal holds UTF-8 text): each four bytes, big-endian, as five digits
in base 95, the byte `32 + digit` (printable ASCII; `"` and `\\` escaped in
the source), the last group padded with zeros, each face one literal on
one line; `REGULAR_LEN` and `BOLD_LEN`
are the faces' lengths in bytes. `ui.fonts` decodes a face once, at its
first use.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import os
import sys
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODULE = os.path.join(ROOT, "lib", "ui", "firacode.my")
OFL = os.path.join(ROOT, "lib", "ui", "fonts", "OFL.txt")
VERSION = "6.2"
URL = f"https://github.com/tonsky/FiraCode/releases/download/{VERSION}/Fira_Code_v{VERSION}.zip"
ARCHIVE_SHA256 = "0949915ba8eb24d89fd93d10a7ff623f42830d7c5ffc3ecbf960e4ecad3e3e79"
FACES = {
    "REGULAR": ("ttf/FiraCode-Regular.ttf", "5992ab9640e2df491b2f609467b1de60e8bc39b2c28db184342a0592d98f6117"),
    "BOLD": ("ttf/FiraCode-Bold.ttf", "41f6554e845e2f5b70adad3950122334b866aac436793b7742ade600067701be"),
}
UNICODES = [
    (0x0020, 0x007E),  # Basic Latin
    (0x00A0, 0x00FF),  # Latin-1 Supplement
    (0x0100, 0x017F),  # Latin Extended-A
    (0x2000, 0x206F),  # General Punctuation
    (0x20AC, 0x20AC),  # the euro sign
    (0x2190, 0x21FF),  # Arrows
    (0x2200, 0x22FF),  # Mathematical Operators
    (0x2300, 0x23FF),  # Miscellaneous Technical (⌘, ⌥, ⏎)
    (0x2500, 0x257F),  # Box Drawing
    (0x2580, 0x259F),  # Block Elements
    (0x25A0, 0x25FF),  # Geometric Shapes
    (0x2600, 0x26FF),  # Miscellaneous Symbols
    (0x2700, 0x27BF),  # Dingbats (✓, ✕)
]
FEATURES = ["calt", "liga"]
CASES_FILE = os.path.join(ROOT, "tests", "ui", "ligatures_test.my")
# Operators and the runs around them that Fira Code's contextual rules tell
# apart (`====` is no `===` and `=`), code, and text with no ligature.
CASES = [
    "a -> b => c != d >= e === f // www", "->", "=>", ">=", "<=", "!=", "==", "===", "!==", "====", "=====",
    "//", "///", "////", "/*", "*/", "/**/", "<!--", "-->", "<->", "<=>", "<==>", "||", "|||", "&&", "&&&",
    "|>", "<|", "<|>", "::", ":::", "...", "..", "..<", "++", "+++", "--", "---", "#{", "#[", "#(", "#_",
    "www", "wwww", "0xFF", "0x1F", "1x2", "fi", "fl", "<<", ">>", ">>>", "<<=", ">>=", "=<<", "~>", "~~",
    "**", "***", "%%", "?:", ":=", "=:=", "=!=", "!!", "??", "?.", ".?", "<>", "</", "/>", "</>", "-<",
    ">-", ">->", "->>", "<<-", "<-->", "|-", "-|", "|=", "=|", "!===", "x->y", "a==b", "a===b", "a=>b=>c",
    "f(x) -> y", "if a >= b && c <= d { x |> f }", "fun f() -> int { return a != b }", "// a comment",
    "/* block */", "== =", "= ==", "1..10", "a ... b", "[[wiki]]", "{{x}}", "__init__", "www.example.com",
    "a\\b", "\\\\", '"quoted"', "Hello, world!", "The quick brown fox", "|--|", "+--+", "=====>", "<=====",
    "-------", "======", "#!", "#?", ";;", "^=", "$>", "<$", "<$>", "<+>", "<*>", "*>", "<*", ".=", "..=",
    "┌──┐ │ └──┘ ▶ █▓▒░",
]
BASE = 95


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def fetch(directory: str) -> None:
    """Download the release into `directory` and keep its two faces there."""
    os.makedirs(directory, exist_ok=True)
    with urllib.request.urlopen(URL) as r:
        data = r.read()
    if sha256(data) != ARCHIVE_SHA256:
        sys.exit(f"gen_ui_font: {URL} has SHA-256 {sha256(data)}, not {ARCHIVE_SHA256}")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for name, _ in FACES.values():
            with open(os.path.join(directory, os.path.basename(name)), "wb") as out:
                out.write(z.read(name))


def source_face(directory: str, key: str) -> bytes:
    name, digest = FACES[key]
    path = os.path.join(directory, os.path.basename(name))
    with open(path, "rb") as fh:
        data = fh.read()
    if sha256(data) != digest:
        sys.exit(f"gen_ui_font: {path} has SHA-256 {sha256(data)}, not {digest} (Fira Code {VERSION}'s)")
    return data


def subset(data: bytes) -> bytes:
    """The face `data` cut to what lib/ui carries (the module's docstring)."""
    from fontTools import subset as fts
    from fontTools.ttLib import TTFont

    font = TTFont(io.BytesIO(data), recalcTimestamp=False)
    opts = fts.Options()
    opts.layout_features = FEATURES
    opts.hinting = False
    opts.drop_tables += ["GPOS", "DSIG", "gasp"]
    opts.name_IDs = ["*"]
    opts.name_languages = ["*"]
    opts.notdef_outline = True
    opts.glyph_names = False
    sub = fts.Subsetter(options=opts)
    sub.populate(unicodes=[c for lo, hi in UNICODES for c in range(lo, hi + 1)])
    sub.subset(font)
    for rec in font["name"].names:
        if rec.nameID == 5:
            rec.string = rec.toUnicode() + "; a subset for Myla's lib/ui"
    out = io.BytesIO()
    font.save(out, reorderTables=True)
    return out.getvalue()


def encode(data: bytes) -> str:
    """`data` as base-95 digits, four bytes to five digits."""
    padded = data + bytes(-len(data) % 4)
    digits = []
    for i in range(0, len(padded), 4):
        v = int.from_bytes(padded[i:i + 4], "big")
        group = []
        for _ in range(5):
            group.append(chr(32 + v % BASE))
            v //= BASE
        digits.extend(reversed(group))
    return "".join(digits)


def literal(digits: str) -> str:
    return '"' + digits.replace("\\", "\\\\").replace('"', '\\"') + '"'


def module(faces: dict[str, bytes]) -> str:
    import fontTools

    with open(OFL, encoding="utf-8") as fh:
        licence = fh.read().rstrip("\n").split("\n")
    out = [
        "// GENERATED by scripts/gen_ui_font.py: don't edit (MYLA-1283).",
        "//",
        f"// Fira Code {VERSION} (github.com/tonsky/FiraCode), Regular and Bold, a subset",
        f"// (made with fontTools {fontTools.version}): the face lib/ui draws with when a program",
        "// names none (`ui.fonts`). Each four bytes are five base-95 digits, the byte",
        "// `32 + digit`, big-endian; the lengths are the faces' in bytes.",
        "//",
        "// The font's licence, which goes with it (lib/ui/fonts/OFL.txt):",
        "//",
    ]
    out += [("// " + line).rstrip() for line in licence]
    out.append("")
    for key, data in faces.items():
        digits = encode(data)
        out.append(f"// {key.title()}: {len(data)} bytes, SHA-256 {sha256(data)}")
        out.append(f"pub const {key}_LEN: int = {len(data)}")
        # one literal on one line: the checker folds a constant of 2,000
        # lines joined by `+` at about six times the cost of lexing it
        out.append(f"pub const {key}: str = {literal(digits)}")
        out.append("")
    return "\n".join(out)


def myla_string(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def cases_module(faces: dict[str, bytes]) -> str:
    """tests/ui/ligatures_test.my: HarfBuzz's glyphs for `CASES`."""
    import uharfbuzz as hb

    fonts = {key: hb.Font(hb.Face(hb.Blob(data))) for key, data in faces.items()}
    rows = []
    for text in CASES:
        ids = []
        for key in faces:
            buf = hb.Buffer()
            buf.add_str(text)
            buf.guess_segment_properties()
            hb.shape(fonts[key], buf, {"calt": True, "liga": False, "kern": False})
            infos = buf.glyph_infos
            if len(infos) != len(text):
                sys.exit(f"gen_ui_font: {text!r} doesn't keep a glyph a character")
            ids.append(", ".join(str(i.codepoint) for i in infos))
        rows.append(f"        ({myla_string(text)}, [{ids[0]}], [{ids[1]}]),")
    return "\n".join([
        "// GENERATED by scripts/gen_ui_font.py --cases: don't edit (MYLA-1283).",
        "//",
        f"// The glyphs HarfBuzz (uharfbuzz {hb.__version__}) gives each string in the carried faces of",
        "// Fira Code (Regular, Bold) with `calt` on: std.font's GSUB must give the",
        "// same, a glyph a character (Fira Code's ligatures keep the advances).",
        "",
        "import std.font as font",
        "from ui.fonts import carried",
        "",
        "fun cases() -> [(str, [int], [int])] {",
        "    return [",
        *rows,
        "    ]",
        "}",
        "",
        "#test",
        "fun the_ligatures_are_harfbuzz_s() {",
        "    let t = carried()",
        '    let r = t.regular.expect("a regular face").with_features(["calt"])',
        '    let b = t.bold.expect("a bold face").with_features(["calt"])',
        "    var wrong: [str] = []",
        "    for (text, want_r, want_b) in cases() {",
        "        if font.glyphs_of(r, text) != want_r || font.glyphs_of(b, text) != want_b {",
        "            wrong.push(text)",
        "        }",
        "    }",
        '    let which = wrong.join(" | ")',
        '    assert(wrong.len() == 0, f"{wrong.len()} differ from HarfBuzz: {which}")',
        "}",
        "",
    ])


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--fetch", metavar="DIR", help="download the release into DIR, then write")
    p.add_argument("--src", metavar="DIR", help="a directory holding FiraCode-Regular.ttf and FiraCode-Bold.ttf")
    p.add_argument("--check", action="store_true", help="exit 1 if the module isn't what the sources give")
    p.add_argument("--cases", action="store_true", help="also write tests/ui/ligatures_test.my (needs uharfbuzz)")
    a = p.parse_args()
    directory = a.fetch or a.src
    if not directory:
        p.error("--fetch DIR or --src DIR")
    if a.fetch:
        fetch(a.fetch)
    faces = {key: subset(source_face(directory, key)) for key in FACES}
    text = module(faces)
    current = open(MODULE, encoding="utf-8").read() if os.path.exists(MODULE) else ""
    if a.check:
        if current != text:
            sys.exit(f"gen_ui_font: {MODULE} isn't current: run scripts/gen_ui_font.py --src DIR")
        return
    if current != text:
        with open(MODULE, "w", encoding="utf-8") as fh:
            fh.write(text)
        print(f"gen_ui_font: wrote {MODULE}")
    for key, data in faces.items():
        print(f"{key}: {len(data)} bytes, sha256 {sha256(data)}")
    if a.cases:
        with open(CASES_FILE, "w", encoding="utf-8") as fh:
            fh.write(cases_module(faces))
        print(f"gen_ui_font: wrote {CASES_FILE}")


if __name__ == "__main__":
    main()
