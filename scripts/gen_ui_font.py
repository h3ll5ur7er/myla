#!/usr/bin/env python3
"""Generate a font module for lib/ui: `lib/ui/mylamono.my`, the font it draws
with when a program names none (MYLA-1761, MYLA-1762), and, with `--family`
and `--out`, one of another family for a program of its own.

    python3 scripts/gen_ui_font.py --fetch /tmp/monaspace       # download, then write lib/ui/mylamono.my
    python3 scripts/gen_ui_font.py --src /tmp/monaspace         # write it
    python3 scripts/gen_ui_font.py --src /tmp/monaspace --check # fail if it isn't current
    python3 scripts/gen_ui_font.py --src /tmp/monaspace --cases # and tests/ui/mylamono_test.my
    python3 scripts/gen_ui_font.py --family argon --coverage latin --faces regular,bold \\
        --src /tmp/monaspace --out my_font.my                   # a module of a program's own
    python3 scripts/gen_ui_font.py --family firacode --fetch /tmp/firacode --out firacode.my

The program imports the module's function and names it as its typeface:

    from .my_font import myla_mono_humanist
    ui.run_with(options().typeface(myla_mono_humanist()), …)

`--cases` also writes `tests/ui/mylamono_test.my`: for each string of `CASES`
and `MONO_CASES`, the glyphs HarfBuzz (`pip install uharfbuzz`) gives it in
the four faces, as text (`calt`) and as code (the ligatures too), which
std.font's GSUB must give as well.

It needs fontTools (`pip install fonttools`); the output is the same for the
same fontTools version (the module names it), which the subset's bytes can
depend on. The releases aren't vendored: their files' hashes are here, and
the carried font's in `lib/ui/fonts/README.md`.

Monaspace (`--family neon`, the default, `argon`, `xenon`, `radon`,
`krypton`) comes from its release 1.400, two of its archives checked by their
SHA-256. The static faces have CFF outlines, which std.font doesn't read, and
the "frozen" ones TrueType outlines but every stylistic set merged into one
feature; so a face is the frozen face's outlines with the static face's
`GSUB` (the same glyphs by name). `--coverage` is `latin` (`UNICODES`: Basic
Latin, Latin-1 Supplement, Latin Extended-A, general punctuation, the euro
sign, arrows, mathematical operators, miscellaneous technical, box drawing,
block elements, geometric shapes, miscellaneous symbols, dingbats),
`vietnamese` (Latin Extended-B's and Additional's letters too) or `full`
(Greek and Cyrillic too, the default); `--faces` the faces. The features kept
are `calt` (texture healing), `liga` and `ss01` to `ss10` (ligatures). The
line gap is put half above and half below the line (`fold_gap`), so that a
line is as high alone as among others. Its licence declares the Reserved Font
Names "Monaspace", "Neon", "Argon", "Xenon", "Radon" and "Krypton", so the
subset is renamed (`rename`): "Myla Mono" and a word for the four others.

Fira Code (`--family firacode`, Regular and Bold) is its release 6.2, the
archive and the two TrueType files checked by their SHA-256, cut to
`UNICODES` and the glyphs of its `calt` ligatures. It declares no Reserved
Font Name, so the subset keeps its name and says in its version string that
it is a subset.

Of every face the tables std.font reads are kept, plus `GSUB` and `GDEF`; no
hinting (std.font doesn't hint) and no `GPOS` (a monospaced face needs no
kerning, and std.font composes a letter and its accents). The `name` table
keeps the copyright (name 0) and the licence (names 13 and 14), and the
module's header the licence's text (SIL Open Font License 1.1).

How the bytes are stored (Myla's constants hold scalars and strings, and a
string literal holds UTF-8 text): a face is deflated (raw DEFLATE), then each
four bytes, big-endian, are five digits in base 95, the byte `32 + digit`
(printable ASCII; `"` and `\\` escaped in the source), the last group padded
with zeros, each face one literal on one line; `REGULAR_LEN` and its like are
the deflated lengths in bytes. `ui.fonts` decodes a face once, when text
first needs it.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import os
import sys
import urllib.request
import zipfile
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OFL = os.path.join(ROOT, "scripts", "OFL-firacode.txt")
VERSION = "6.2"
URL = f"https://github.com/tonsky/FiraCode/releases/download/{VERSION}/Fira_Code_v{VERSION}.zip"
ARCHIVE_SHA256 = "0949915ba8eb24d89fd93d10a7ff623f42830d7c5ffc3ecbf960e4ecad3e3e79"
FACES = {
    "regular": ("ttf/FiraCode-Regular.ttf", "5992ab9640e2df491b2f609467b1de60e8bc39b2c28db184342a0592d98f6117"),
    "bold": ("ttf/FiraCode-Bold.ttf", "41f6554e845e2f5b70adad3950122334b866aac436793b7742ade600067701be"),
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

MONO_VERSION = "1.400"
MONO_URL = f"https://github.com/githubnext/monaspace/releases/download/v{MONO_VERSION}/"
MONO_ARCHIVES = {
    f"monaspace-static-v{MONO_VERSION}.zip": "ab66d71be751495f679727332a3345597943bd4d7beebca03f5cde04bf994de7",
    f"monaspace-frozen-v{MONO_VERSION}.zip": "f4a846421d1d6bb1233e5cb748d2afb85c7111b3da994a200504eaffd97a3a05",
}
MONO_OFL = os.path.join(ROOT, "lib", "ui", "fonts", "OFL-monaspace.txt")
MODULE = os.path.join(ROOT, "lib", "ui", "mylamono.my")
CASES_FILE = os.path.join(ROOT, "tests", "ui", "mylamono_test.my")
# Monaspace's families and the subset's names, which use no reserved one
MONO_FAMILIES = {
    "neon": "Myla Mono",
    "argon": "Myla Mono Humanist",
    "xenon": "Myla Mono Slab",
    "radon": "Myla Mono Script",
    "krypton": "Myla Mono Angular",
}
MONO_FACES = {"regular": "Regular", "bold": "Bold", "italic": "Italic", "bold_italic": "BoldItalic"}
MONO_LIGATURES = ["liga"] + [f"ss{i:02}" for i in range(1, 11)]
VIETNAMESE = [
    (0x01A0, 0x01A1), (0x01AF, 0x01B0),  # Ơ ơ Ư ư
    (0x0218, 0x021B),  # Romanian's Ș ș Ț ț
    (0x1E00, 0x1EFF),  # Latin Extended Additional
    (0x20AB, 0x20AB),  # the dong sign
]
GREEK_CYRILLIC = [
    (0x0370, 0x03FF),  # Greek and Coptic
    (0x0400, 0x052F),  # Cyrillic and its supplement
]
COVERAGES = {
    "latin": UNICODES,
    "vietnamese": UNICODES + VIETNAMESE,
    "full": UNICODES + VIETNAMESE + GREEK_CYRILLIC,
}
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
# Words whose letters texture healing moves, and the scripts of `full`.
MONO_CASES = [
    "mill", "wimp", "window", "swimming", "filming", "millimetre", "Minimum", "WILLIAM", "immer im Wald",
    "[]", "..=", "=/=", "/=", "<~>", "~=", "####", "&&=", "<<<", ">>>=", "@_", "-|-", "fi fl ffi",
    "Tiếng Việt", "Những miền đất", "Ελληνικά", "μήλο", "Съешь ещё", "Жили-были", "Größe, Maß, Öl, müssen",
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
    from fontTools.ttLib import TTFont

    font = TTFont(io.BytesIO(data), recalcTimestamp=False)
    cut(font, UNICODES, FEATURES)
    for rec in font["name"].names:
        if rec.nameID == 5:
            rec.string = rec.toUnicode() + "; a subset for Myla's lib/ui"
    return saved(font)


def cut(font, unicodes: list[tuple[int, int]], features: list[str]) -> None:
    """`font` cut to the characters and features, without hinting."""
    from fontTools import subset as fts

    opts = fts.Options()
    opts.layout_features = features
    opts.hinting = False
    opts.drop_tables += ["GPOS", "DSIG", "gasp"]
    opts.name_IDs = ["*"]
    opts.name_languages = ["*"]
    opts.notdef_outline = True
    opts.glyph_names = False
    sub = fts.Subsetter(options=opts)
    sub.populate(unicodes=[c for lo, hi in unicodes for c in range(lo, hi + 1)])
    sub.subset(font)


def saved(font) -> bytes:
    out = io.BytesIO()
    font.save(out, reorderTables=True)
    return out.getvalue()


def mono_archives(directory: str, download: bool) -> dict[str, zipfile.ZipFile]:
    """Monaspace's archives in `directory`, downloaded or not, checked."""
    out = {}
    os.makedirs(directory, exist_ok=True)
    for name, digest in MONO_ARCHIVES.items():
        path = os.path.join(directory, name)
        if download:
            urllib.request.urlretrieve(MONO_URL + name, path)
        with open(path, "rb") as fh:
            data = fh.read()
        if sha256(data) != digest:
            sys.exit(f"gen_ui_font: {path} has SHA-256 {sha256(data)}, not {digest} (Monaspace {MONO_VERSION}'s)")
        out[name.split("-")[1]] = zipfile.ZipFile(io.BytesIO(data))
    return out


def mono_face(archives: dict[str, zipfile.ZipFile], family: str, face: str, coverage: str) -> bytes:
    """A Monaspace face cut to `coverage`, renamed (the module's docstring)."""
    from fontTools.ttLib import TTFont

    cap = family.title()
    style = MONO_FACES[face]
    frozen = archives["frozen"].read(f"Frozen Fonts/Monaspace {cap}/Monaspace{cap}Frozen-{style}.ttf")
    static = archives["static"].read(f"Static Fonts/Monaspace {cap}/Monaspace{cap}-{style}.otf")
    font = TTFont(io.BytesIO(frozen), recalcTimestamp=False)
    rules = TTFont(io.BytesIO(static), recalcTimestamp=False)
    if set(font.getGlyphOrder()) != set(rules.getGlyphOrder()) or font.getBestCmap() != rules.getBestCmap():
        sys.exit(f"gen_ui_font: {cap} {style}'s frozen and static faces have other glyphs")
    rules["GSUB"].ensureDecompiled(recurse=True)
    font["GSUB"] = rules["GSUB"]
    # read again, so that the table is in this face's glyph order
    font = TTFont(io.BytesIO(saved(font)), recalcTimestamp=False)
    cut(font, COVERAGES[coverage], ["calt"] + MONO_LIGATURES)
    fold_gap(font)
    rename(font, MONO_FAMILIES[family], style)
    return saved(font)


def fold_gap(font) -> None:
    """The line gap put half above and half below the line."""
    hhea, os2 = font["hhea"], font["OS/2"]
    gap = hhea.lineGap
    if gap != os2.sTypoLineGap or hhea.ascent != os2.sTypoAscender or hhea.descent != os2.sTypoDescender:
        sys.exit("gen_ui_font: hhea and OS/2 give other line metrics")
    hhea.ascent = os2.sTypoAscender = hhea.ascent + gap - gap // 2
    hhea.descent = os2.sTypoDescender = hhea.descent - gap // 2
    hhea.lineGap = os2.sTypoLineGap = 0


def rename(font, family: str, style: str) -> None:
    """The names a user sees without the licence's reserved ones; its
    copyright, designers and licence stay."""
    names = font["name"]
    spaced = {"BoldItalic": "Bold Italic"}.get(style, style)
    postscript = family.replace(" ", "") + "-" + style
    with open(MONO_OFL, encoding="utf-8") as fh:
        copyright = " ".join(fh.read().split("\n\n")[0].split("\n"))
    keep = {n: names.getDebugName(n) for n in (7, 8, 9, 11, 12, 13)}
    names.names = []
    texts = {0: copyright, 1: family, 2: spaced, 3: f"{MONO_VERSION};{postscript}", 4: f"{family} {spaced}",
             5: f"Version {MONO_VERSION}; a subset for Myla's lib/ui", 6: postscript,
             14: "https://scripts.sil.org/OFL", **keep}
    for name_id, text in sorted(texts.items()):
        if text:
            names.setName(text, name_id, 3, 1, 0x409)


def deflated(data: bytes) -> bytes:
    """`data` as raw DEFLATE, as std.compress's `inflate` reads it."""
    c = zlib.compressobj(9, zlib.DEFLATED, -15)
    return c.compress(data) + c.flush()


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


def module(family: str, coverage: str, faces: dict[str, bytes], path: str) -> str:
    """The module of a family's faces and its typeface, for `path`: lib/ui's
    own, or one of a program's."""
    import fontTools

    fira = family == "firacode"
    with open(OFL if fira else MONO_OFL, encoding="utf-8") as fh:
        licence = fh.read().rstrip("\n").split("\n")
    name = "Fira Code" if fira else MONO_FAMILIES[family]
    function = name.lower().replace(" ", "_")
    own = os.path.abspath(path) == MODULE
    module_name = os.path.basename(path).removesuffix(".my")
    if fira:
        origin = [f"// {name} {VERSION} (github.com/tonsky/FiraCode), a subset made with fontTools",
                  f"// {fontTools.version}. A program that imports this module draws with it:"]
    else:
        origin = [f"// {name}: a subset ({coverage}) of Monaspace {family.title()} {MONO_VERSION} by GitHub and Lettermatic",
                  f"// (github.com/githubnext/monaspace), made with fontTools {fontTools.version} and renamed, as its",
                  "// licence asks. " + ("lib/ui draws with it when a program names no font" if own
                                         else "A program that imports this module draws with it") + (" (`ui.fonts`)." if own else ":")]
    out = ["// GENERATED by scripts/gen_ui_font.py: don't edit.", "//", *origin, "//"]
    if not own:
        out += [f"//     from .{module_name} import {function}",
                f"//     ui.run_with(options().typeface({function}()), …)", "//"]
    out += [
        "// Each face is deflated, then each four bytes five base-95 digits, the byte",
        "// `32 + digit`, big-endian; `_LEN` is the deflated length in bytes.",
        "//",
        "// The font's licence, which goes with it:",
        "//",
    ]
    out += [("// " + line).rstrip() for line in licence]
    out += ["", f"from {'.' if own else 'ui.'}fonts import Typeface, packed, packed_typeface", ""]
    for key, data in faces.items():
        deflate = deflated(data)
        const = key.upper()
        out.append(f"// {MONO_FACES[key]}: {len(data)} bytes, SHA-256 {sha256(data)}")
        out.append(f"const {const}_LEN: int = {len(deflate)}")
        # one literal on one line: the checker folds a constant of 2,000
        # lines joined by `+` at about six times the cost of lexing it
        out.append(f"const {const}: str = {literal(encode(deflate))}")
        out.append("")
    healing = [] if fira else ["calt"]
    ligatures = ["calt"] if fira else ["calt"] + MONO_LIGATURES
    tags = lambda ts: "[" + ", ".join(f'"{t}"' for t in ts) + "]"
    rows = [f"packed({list(MONO_FACES).index(key)}, {key.upper()}, {key.upper()}_LEN, {tags(healing)})" for key in faces]
    out += [
        f"// {name}: the regular face decoded (keep it: about 2 ms natively), the",
        "// others when text first needs them; " + ("the ligatures in code." if fira else "texture healing (`calt`) in all"),
        *([] if fira else ["// text, the ligatures in code."]),
        f"pub fun {function}() -> Typeface {{",
        "    return packed_typeface([" + ",\n                            ".join(rows) + "],",
        f"                           {tags(ligatures)})",
        "}",
        "",
    ]
    return "\n".join(out)


def shaped(hb, font, text: str, features: list[str]) -> list[int]:
    """HarfBuzz's glyphs of `text` with `features` alone, one a character."""
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    on = {tag: False for tag in ["calt", "liga", "kern", "ccmp", "locl", "rlig", "clig"]}
    on.update({tag: True for tag in features})
    hb.shape(font, buf, on)
    if len(buf.glyph_infos) != len(text):
        sys.exit(f"gen_ui_font: {text!r} doesn't keep a glyph a character")
    return [i.codepoint for i in buf.glyph_infos]


def cases_module(faces: dict[str, bytes]) -> str:
    """tests/ui/mylamono_test.my: HarfBuzz's glyphs for `CASES` and
    `MONO_CASES`, which are the same in the four faces."""
    import uharfbuzz as hb

    fonts = [hb.Font(hb.Face(hb.Blob(data))) for data in faces.values()]
    rows = []
    for text in CASES + MONO_CASES:
        lists = []
        for features in (["calt"], ["calt"] + MONO_LIGATURES):
            ids = [shaped(hb, f, text, features) for f in fonts]
            if any(i != ids[0] for i in ids):
                sys.exit(f"gen_ui_font: {text!r} has other glyphs in other faces")
            lists.append(", ".join(str(i) for i in ids[0]))
        rows.append(f"        ({myla_string(text)}, [{lists[0]}], [{lists[1]}]),")
    return "\n".join([
        "// GENERATED by scripts/gen_ui_font.py --cases: don't edit.",
        "//",
        f"// The glyphs HarfBuzz (uharfbuzz {hb.__version__}) gives each string in Myla Mono, the same in its",
        "// four faces: with texture healing alone, as text is drawn, and with the",
        "// ligatures too, as code is. std.font's GSUB must give them.",
        "",
        "import std.font as font",
        "from ui.mylamono import myla_mono",
        "",
        "fun cases() -> [(str, [int], [int])] {",
        "    return [",
        *rows,
        "    ]",
        "}",
        "",
        "#test",
        "fun the_faces_and_their_glyphs() {",
        "    let t = myla_mono().unpacked()",
        "    var wrong: [str] = []",
        "    for (face, weight, italic) in [(t.regular, 400, false), (t.bold, 700, false), (t.italic, 400, true), (t.bold_italic, 700, true)] {",
        '        let f = face.expect("a face")',
        '        assert(f.family == "Myla Mono" && f.weight == weight && f.italic == italic && f.line_gap == 0)',
        "        // every script it is for has its letters",
        '        for c in "ßẞșƯỷễ€₫ΆωЁщҐ┌█✓→" {',
        '            assert(f.glyph(c) != 0, f"no {c}")',
        "        }",
        "        let code = f.with_features(t.ligatures)",
        "        for (text, healed, joined) in cases() {",
        "            if font.glyphs_of(f, text) != healed || font.glyphs_of(code, text) != joined {",
        '                wrong.push(f"{f.style}: {text}")',
        "            }",
        "        }",
        "    }",
        "    assert(t.monospaced)",
        '    let which = wrong.join(" | ")',
        '    assert(wrong.len() == 0, f"{wrong.len()} differ from HarfBuzz: {which}")',
        "}",
        "",
    ])


def myla_string(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--family", choices=["firacode", *MONO_FAMILIES], default="neon", help="the family (default: neon)")
    p.add_argument("--fetch", metavar="DIR", help="download the release into DIR, then write")
    p.add_argument("--src", metavar="DIR", help="a directory holding Monaspace's archives, or FiraCode-Regular.ttf and FiraCode-Bold.ttf")
    p.add_argument("--coverage", choices=list(COVERAGES), default="full", help="a Monaspace family's characters (default: full)")
    p.add_argument("--faces", default=",".join(MONO_FACES), help="a Monaspace family's faces (default: all four)")
    p.add_argument("--out", metavar="FILE", help="where to write the module (needed for all but the one lib/ui holds)")
    p.add_argument("--check", action="store_true", help="exit 1 if the module isn't what the sources give")
    p.add_argument("--cases", action="store_true", help="also write tests/ui/mylamono_test.my (needs uharfbuzz)")
    a = p.parse_args()
    directory = a.fetch or a.src
    if not directory:
        p.error("--fetch DIR or --src DIR")
    names = [n for n in MONO_FACES if n in a.faces.split(",")]
    whole = a.coverage == "full" and len(names) == len(MONO_FACES)
    if set(a.faces.split(",")) - set(MONO_FACES) or "regular" not in names:
        p.error(f"--faces takes {', '.join(MONO_FACES)}, regular among them")
    if not a.out and not (a.family == "neon" and whole):
        p.error("--out FILE: lib/ui holds neon's four faces in full only")
    if a.cases and a.out:
        p.error("--cases is for the module lib/ui holds")
    if a.family == "firacode":
        if not whole:
            p.error("--coverage and --faces are for Monaspace's families")
        if a.fetch:
            fetch(a.fetch)
        faces = {key: subset(source_face(directory, key)) for key in FACES}
    else:
        archives = mono_archives(directory, bool(a.fetch))
        faces = {key: mono_face(archives, a.family, key, a.coverage) for key in names}
    path = a.out or MODULE
    text = module(a.family, a.coverage, faces, path)
    current = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
    if a.check:
        if current != text:
            sys.exit(f"gen_ui_font: {path} isn't current: run scripts/gen_ui_font.py --family {a.family} --src DIR")
        return
    if current != text:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        print(f"gen_ui_font: wrote {path}")
    for key, data in faces.items():
        print(f"{key}: {len(data)} bytes, sha256 {sha256(data)}")
    if a.cases:
        with open(CASES_FILE, "w", encoding="utf-8") as fh:
            fh.write(cases_module(faces))
        print(f"gen_ui_font: wrote {CASES_FILE}")


if __name__ == "__main__":
    main()
