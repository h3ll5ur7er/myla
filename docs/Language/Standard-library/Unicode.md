# std.unicode

Work with text of any script: upper and lower case for `ß` and `É`, letters of every alphabet, what a reader sees as one character, and how wide text is in a terminal. The methods of `str` and `char` themselves know the ASCII letters only.

```myla
import std.unicode as unicode

fun main() {
    print("é".to_upper())
    print(unicode.to_upper("é"))
    print(unicode.to_upper("straße"))
    print(unicode.is_alphabetic('中'))
    print(unicode.grapheme_count("🇩🇪👍🏽"))
}
// output:
// é
// É
// STRASSE
// true
// 2
```

[TOC]

## Upper and lower case

| Function | Gives |
| --- | --- |
| `to_upper(s: str) -> str`, `to_lower(s: str) -> str` | the text in capitals, in small letters |
| `to_title(s: str) -> str` | each word with a capital first letter |
| `fold(s: str) -> str` | a form for comparing: two texts that differ only in case have the same one |
| `char_to_upper(c: char) -> str`, `char_to_lower(c)`, `char_to_title(c)`, `char_fold(c)` | the same for one character; a `str`, because the result can be longer |

```myla
import std.unicode as unicode

fun main() {
    print(unicode.fold("Straße") == unicode.fold("STRASSE"))
    print(unicode.to_title("ada o'neil"))
}
// output:
// true
// Ada O'neil
```

The rules are the same for every language. Turkish has different ones for `i`; they aren't applied.

## Characters as a reader sees them

What looks like one character can be several `char`s: a letter and its accent, a flag, an emoji with a skin colour. Such a unit is called a *grapheme cluster*. Use these functions to cut a text, move a cursor or delete a character:

```myla
import std.unicode as unicode

fun main() {
    let s = "e\u{301}🇩🇪!"
    print(f"{s.len()} bytes, {s.chars().len()} chars, {unicode.grapheme_count(s)} seen")
    let parts = unicode.graphemes(s)
    print(parts[1])
    let last = unicode.prev_grapheme(s, s.len())
    print(s[:last].len())   // without the last one
}
// output:
// 12 bytes, 5 chars, 3 seen
// 🇩🇪
// 11
```

| Function | Gives |
| --- | --- |
| `graphemes(s: str) -> [str]` | the text cut into them |
| `grapheme_count(s: str) -> int` | how many there are |
| `grapheme_ranges(s: str) -> Graphemes` | their start and end in bytes, for a `for` loop: `for (start, end) in …` |
| `next_grapheme(s: str, at: int) -> int` | where the one at `at` ends |
| `prev_grapheme(s: str, at: int) -> int` | where the one before `at` starts |

All positions count bytes, ready for `s[a:b]`.

## Words

`word_breaks(s: str) -> [int]` gives the places, in bytes, where a word ends, or a space or sign between two words. The last is the end of the text. To list the words, keep the pieces that start with a letter or a digit:

```myla
import std.unicode as unicode

fun words(s: str) -> [str] {
    var out: [str] = []
    var start = 0
    for end in unicode.word_breaks(s) {
        let first = s[start:end].chars()[0]
        if unicode.is_alphabetic(first) || unicode.is_numeric(first) {
            out.push(s[start:end])
        }
        start = end
    }
    return out
}

fun main() {
    print(words("Don't pay 3.14 €, naïve reader!").join("|"))
}
// output:
// Don't|pay|3.14|naïve|reader
```

- An apostrophe or a point inside a word or a number belongs to it. So `example.com` is one word.
- Chinese, Japanese and Thai are written without spaces. There, nearly every character counts as a word.

## Join a letter and its accent

`compose(a: char, b: char) -> Option<char>` gives the one character that `a` and the accent `b` after it make: `é` for `'e'` and `'\u{301}'`, `None` where there is none (`x` and an acute). A letter that has an accent takes another, so `ê` with a dot below is `ệ`.

```myla
import std.unicode as unicode

fun main() {
    print(unicode.compose('e', '\u{301}') == Some('é'))
    print(unicode.compose('x', '\u{301}') == None)
}
// output:
// true
// true
```

To join the letters of a whole text, use [[Language/Standard-library/Normalize]].

- Korean syllables written as single letters are joined too.

## What kind of character?

| Function | Tells |
| --- | --- |
| `is_alphabetic(c: char) -> bool` | whether it is a letter, of any script |
| `is_numeric(c: char) -> bool` | whether it is a digit or number, such as `٣` or `½` |
| `is_whitespace(c: char) -> bool` | whether it is a space or line break, the special ones included |
| `is_default_ignorable(c: char) -> bool` | whether it shows nothing by itself, such as a joiner, a direction mark or a soft hyphen |
| `category(c: char) -> Category` | its category in the Unicode standard |

A `Category` prints as its two letters (also `abbrev()`); `name()` gives the long name, such as `Uppercase_Letter`:

| Group | Categories |
| --- | --- |
| letters | `Lu` capital, `Ll` small, `Lt` title, `Lm` modifier, `Lo` other |
| marks (accents) | `Mn`, `Mc`, `Me` |
| numbers | `Nd` digit, `Nl` letter number, `No` other |
| punctuation | `Pc` connector, `Pd` dash, `Ps` open, `Pe` close, `Pi` and `Pf` quotes, `Po` other |
| symbols | `Sm` mathematics, `Sc` currency, `Sk` modifier, `So` other |
| separators | `Zs` space, `Zl` line, `Zp` paragraph |
| others | `Cc` control, `Cf` format, `Cs` surrogate, `Co` private, `Cn` unassigned |

## Width in a terminal

| Function | Gives |
| --- | --- |
| `width(s: str) -> int` | the columns a text takes |
| `char_width(c: char) -> int` | the columns of one character: 2 for Chinese, Japanese and emoji, 0 for accents, else 1 |

`width` doesn't know about colour codes. For text with colours, use the function of the same name in [[Language/Standard-library/Term]].

## Where a line may break

`line_breaks(s: str) -> [LineBreak]` gives the places where a new line may start. A `LineBreak` has `at`, the position, and `required`: whether the line must end there.

```myla
import std.unicode as unicode

fun main() {
    let text = "Hello, world.\nNew"
    for b in unicode.line_breaks(text) {
        print(f"{b.at} {b.required}")
    }
}
// output:
// 7 false
// 14 true
// 17 true
```

The end of the text counts as a required one. To wrap plain text at a width, [[Language/Standard-library/Text]] has a ready function.

`UNICODE_VERSION` is the version of the Unicode data, `"15.1.0"`.

## Pitfalls

- **Three ways to count**: `s.len()` counts bytes, `s.chars().len()` characters of Unicode, `unicode.grapheme_count(s)` what a reader sees.
- **Comparing without regard to case**: compare `fold(a) == fold(b)`, not `to_lower`.
- **`to_upper` can make text longer**: `ß` becomes `SS`.
- **The same `é` can be written in two ways**, as one character or as `e` with an accent. `==` tells them apart. `nfc` of [[Language/Standard-library/Normalize]] makes them equal.
- **`sorted()` puts `é` after `z`**: it compares bytes. For the order people expect, use [[Language/Standard-library/Collate]].

## See also

[[Language/Standard-library/Normalize]], [[Language/Standard-library/Str]], [[Language/Standard-library/Char]], [[Language/Standard-library/I18n]].
