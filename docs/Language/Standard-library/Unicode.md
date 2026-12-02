# std.unicode

Text beyond ASCII ([[MYLA-983]]): grapheme clusters (UAX #29), line break opportunities (UAX #14), the full case mappings, general categories, a few binary properties and the columns a character takes. The data is the Unicode Character Database 15.1.0, the version of the compiler's identifier tables ([[selfhost/unicode.my]]), turned into tables by [[scripts/gen_std_unicode.py]]. The module is imported, never implicit: a program that doesn't import it carries none of its tables (D258), and the implicit methods of [[Language/Standard-library/Str]] and [[Language/Standard-library/Char]] stay ASCII.

Strings are UTF-8 bytes, so every position here is a byte offset. A byte that doesn't start a well-formed character counts as one character of its own with the properties of U+FFFD, and the case mappings copy it unchanged.

```myla
import std.unicode as unicode

fun main() {
    let s = "e\u{301}👍🏽🇩🇪!"
    print(f"{s.len()} bytes, {s.chars().len()} characters, {unicode.grapheme_count(s)} clusters")
    for g in unicode.graphemes(s) {
        print(f"{g.chars().len()} characters, {g.len()} bytes")
    }
    for (start, end) in unicode.grapheme_ranges(s) {
        print(f"{start}..{end}")
    }
    print(unicode.prev_grapheme(s, s.len()))

    print(unicode.to_upper("straße"))
    print(unicode.to_lower("ΟΔΟΣ"))
    print(unicode.to_title("ǆungla o'neil"))
    print(unicode.fold("Straße") == unicode.fold("STRASSE"))
    print(unicode.char_to_upper('ŉ'))

    print(f"{unicode.category('ß')} {unicode.category('٣').name()}")
    print(f"{unicode.is_alphabetic('中')} {unicode.is_numeric('½')} {unicode.is_whitespace('\u{3000}')}")
    print(f"{unicode.char_width('中')} {unicode.width("日本語 ok")}")

    var line = ""
    for b in unicode.line_breaks("Hello, world.\nNew line") {
        line += f"{b} "
    }
    print(line.trim_end())
}
// output:
// 20 bytes, 7 characters, 4 clusters
// 2 characters, 3 bytes
// 2 characters, 8 bytes
// 2 characters, 8 bytes
// 1 characters, 1 bytes
// 0..3
// 3..11
// 11..19
// 19..20
// 19
// STRASSE
// οδος
// ǅungla O'neil
// true
// ʼN
// Ll Decimal_Number
// true true true
// 2 9
// 7 14! 18 22!
```

## Grapheme clusters

A grapheme cluster is what a reader takes for one character: a letter with its accents, a flag of two regional indicators, an emoji with its skin tone or a family joined by ZWJs, a Hangul syllable of jamo, `\r\n`. These are UAX #29's *extended* grapheme clusters, the Indic conjunct rule GB9c included. A text cursor moves by them, and a deletion takes one away.

| Function | Result |
| --- | --- |
| `graphemes(s: str) -> [str]` | The clusters of `s`, in order |
| `grapheme_ranges(s: str) -> Graphemes` | The same as byte ranges `(start, end)`, lazily: an `Iterator<(int, int)>` |
| `grapheme_count(s: str) -> int` | How many clusters `s` has |
| `next_grapheme(s: str, at: int) -> int` | Where the cluster that starts at `at` ends; `s.len()` from the end. `at` should be a boundary |
| `prev_grapheme(s: str, at: int) -> int` | Where the cluster that ends at `at` starts; 0 from the start. It looks back only to the nearest boundary no context can undo (a break that needs no regional indicators, ZWJ or Indic conjunct before it), then forward |

## Line breaks

`line_breaks(s: str) -> [LineBreak]` gives the offsets where a line may start, in order, with `required` true where it must: after a hard line break (`\n`, `\r\n`, `\r`, U+0085, U+2028, U+2029, form feed, vertical tab) and at the end of the text. The start is never one; an empty string has none. `LineBreak { at: int, required: bool }` is `Eq`, and `f"{b}"` writes `7` or `14!`.

The rules are UAX #14's default ones (LB1 to LB31, revision 51), with the regular expression for numbers of its Example 7 in place of LB25, which is what the conformance file expects: `$(12.35)` and `12.54¢` stay whole. Classes the algorithm leaves to an implementation are resolved as LB1 suggests: AI, SG and XX to AL, SA to CM when it is a mark (Mn, Mc) and to AL otherwise, CJ to NS. A line breaker that fits text to a width takes the last opportunity that fits; that layout is left to the caller (see [[Language/Standard-library/Text]] for ASCII word wrap).

## Case mapping

The full mappings of the UCD, without a language's tailoring: `to_upper("ß")` is `"SS"`, `to_lower("İ")` is `"i\u{307}"`. Lithuanian, Turkish and Azeri rules (the dotted and dotless i) are not applied.

| Function | Result |
| --- | --- |
| `to_upper(s: str) -> str` | `s` in upper case |
| `to_lower(s: str) -> str` | `s` in lower case; a capital sigma that ends a word (a cased letter before it, none after it, case-ignorable characters skipped) becomes `ς` (Final_Sigma) |
| `to_title(s: str) -> str` | The first cased character of each word in title case, the rest in lower case. A word starts after a character that is neither cased nor case-ignorable, so an apostrophe stays inside one: `"o'neil"` is `"O'neil"`, and `"2nd"` is `"2Nd"` as in Python |
| `fold(s: str) -> str` | `s` case-folded (CaseFolding.txt's statuses C and F): two strings equal but for case fold to the same string. It is not a normalisation: `"é"` and `"e\u{301}"` stay different |
| `char_to_upper(c: char) -> str`, `char_to_lower`, `char_to_title`, `char_fold` | The same for one character, as a string: a full mapping may be several characters (`'ŉ'` is `"ʼN"`). A lone capital sigma lowers to `σ` |

## Properties

| Function | Result |
| --- | --- |
| `category(c: char) -> Category` | The general category: an enum of the 30 two-letter values (`Lu`, `Ll`, `Lt`, `Lm`, `Lo`, `Mn`, `Mc`, `Me`, `Nd`, `Nl`, `No`, `Pc`, `Pd`, `Ps`, `Pe`, `Pi`, `Pf`, `Po`, `Sm`, `Sc`, `Sk`, `So`, `Zs`, `Zl`, `Zp`, `Cc`, `Cf`, `Cs`, `Co`, `Cn`), `Eq` and `Hash`. `f"{c}"` and `c.abbrev()` give the two letters, `c.name()` the long name (`Uppercase_Letter`). A `char` is never a surrogate, so `Cs` doesn't come back; unassigned code points are `Cn` |
| `is_alphabetic(c: char) -> bool` | The derived property Alphabetic: letters, letter numbers and the marks that are part of a letter (Devanagari's vowel signs) |
| `is_numeric(c: char) -> bool` | Of the categories Nd, Nl or No, as Rust's `char::is_numeric`; CJK ideographs that have numeric values in Unihan are not |
| `is_whitespace(c: char) -> bool` | The property White_Space (25 characters: ASCII's, U+0085, the no-break and typographic spaces, U+2028, U+2029, U+3000); U+200B isn't one |
| `char_width(c: char) -> int` | The columns a terminal gives `c`: 0 for controls, nonspacing and enclosing marks, formats (but the soft hyphen U+00AD) and the Hangul vowels and final consonants that join a syllable; 2 for East Asian Wide and Fullwidth characters (UAX #11), the emoji of Emoji_Presentation among them; 1 for the rest, ambiguous characters too |
| `width(s: str) -> int` | The sum of the characters' widths, as `wcswidth` counts; a byte that is no character takes 1 |
| `UNICODE_VERSION` | `"15.1.0"` |

`char_width` is not [[Language/Standard-library/Term]]'s `char_width`, which is a short list of ranges: the two differ on 11,054 scalars (10,964 of them assigned), so std.term keeps its own until a decision says otherwise ([[MYLA-1070]]).

[[Language/Standard-library/Font]]'s layouts use `grapheme_ranges` for their caret stops and `line_breaks` for where a wrapped line may end ([[MYLA-1050]]).

## The tables

Myla's constants hold scalars and strings, so every table is a `str` constant of base-95 digits, a printable byte each, read with `s[i]`:

- the properties of a code point are a record (its general category, grapheme cluster break property, Indic_Conjunct_Break, line break class, East Asian width and five flags: Extended_Pictographic, Alphabetic, White_Space, Cased, Case_Ignorable) found through a three-stage trie: `STAGE1[cp >> 9]`, then `STAGE2`, then `STAGE3[cp & 7]`, two digits an entry, 286 records of five digits;
- each simple case mapping is a run of code points `start, start + stride, …` that move by one delta, eight digits a run, found by binary search; the mappings to several characters (SpecialCasing.txt's unconditional ones, CaseFolding.txt's F) are a small sorted table each and the UTF-8 text it points into.

| Table | Bytes |
| --- | --- |
| `STAGE1` (2,176 entries), `STAGE2` (118 blocks of 64), `STAGE3` (1,158 blocks of 8) | 4,352 + 15,104 + 18,528 |
| `RECORDS` (286) | 1,430 |
| Simple upper, lower, title (where it isn't the upper), fold: 200, 182, 14 and 195 runs | 1,600 + 1,456 + 112 + 1,560 |
| Full upper (102), lower (1), title (48), fold (104) mappings, and their text | 612 + 6 + 288 + 624, and 1,182 |
| All | 46,814 |

A lookup is six byte reads and no search; a case mapping beyond ASCII is two binary searches over a few hundred entries. Measured on x86-64 Linux (December 2026): `myla check` of a program that calls `unicode.to_upper` takes 10 ms, of one that uses every part 13 ms, where hello world takes 6; the module adds 53 KB to a binary that calls `to_upper`, 69 KB to one that uses every part. A case mapping alone still carries the property trie, which Final_Sigma and title case read. The same trie as functions that return list literals checked in 39 ms against 15 (both from `lib/`), made a binary of 219 KB against 65 and ran 900 times slower, interpreted 45 times slower, because a list literal is built again at every call.

The tables are generated: `python3 scripts/gen_std_unicode.py --fetch DIR` downloads the nine UCD files the script names into `DIR` and rewrites the part of `lib/std/unicode.my` between `// --- BEGIN GENERATED TABLES` and `// --- END GENERATED TABLES`; `--ucd DIR` uses files already there, `--check` fails if the module isn't what they give. The UCD files aren't in the repository.

## Conformance

`tests/burn/test_unicode.py` runs the conformance files of Unicode 15.1.0, vendored in `tests/burn/data/unicode/` with Unicode's licence: all 1,187 cases of `GraphemeBreakTest.txt` (forward, backward with `prev_grapheme`, and through `grapheme_ranges`) and all 10,274 of `LineBreakTest.txt` pass, natively and in the interpreter. Natively it also compares every one of the 1,112,064 scalars with Python's `unicodedata` 15.1.0: the category, the four full case mappings, the width by the rule above and `is_numeric`.

## Not here yet

Normalisation (NFC, NFD, NFKC, NFKD), word and sentence boundaries (the rest of UAX #29), the bidirectional algorithm, collation, scripts and a language's tailorings. [[MYLA-983]] keeps normalisation as an open box.
