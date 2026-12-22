# std.regex

A regular expression is a pattern that describes text: `[0-9]+` is one or more digits, `\w+@\w+` something like a mail address. With this module you test whether a text fits, find the places, take out parts, and replace.

The search is fast for every pattern and text. In exchange, two features of some other languages are missing: backreferences (`\1` inside a pattern) and lookaround (`(?=…)`).

```myla
import std.regex as regex

fun main() {
    match regex.compile("(?P<user>\\w+)@(?P<host>\\w+)\\.com") {
        Ok(re) => {
            let text = "ann@example.com, bob@test.com"
            print(re.is_match(text))
            for m in re.find_all(text) {
                print(f"{m.start}-{m.end} {m.text}")
            }
            if let Some(c) = re.captures(text) {
                print(c.text(1) + " at " + c.text(2))
            }
            print(re.replace_all(text, "${host}:$user"))
        }
        Err(e) => print(f"{e}")
    }
    match regex.compile("a(b") {
        Ok(_) => print("compiled")
        Err(e) => print(f"{e}")
    }
    if let Ok(comma) = regex.compile("\\s*,\\s*") {
        print(comma.split("a , b,c").len())
    }
}
// output:
// true
// 0-15 ann@example.com
// 17-29 bob@test.com
// ann at example
// example:ann, test:bob
// missing closing ) at 1
// 3
```

[TOC]

## Functions and types

| Item | Meaning |
| --- | --- |
| `compile(pattern: str) -> Result<Regex, RegexError>` | The pattern compiled, or why it doesn't compile |
| `escape(s: str) -> str` | `s` with every byte that means something in a pattern escaped: a pattern that matches `s` itself |
| `struct Match { start: int, end: int, text: str }` | A match: its byte offsets in the text, and its text |

The methods of `Regex`:

| Method | Result |
| --- | --- |
| `is_match(s: str) -> bool` | Whether `s` has a match |
| `find(s: str) -> Option<Match>` | The leftmost-first match |
| `find_at(s: str, start: int) -> Option<Match>` | The first match that starts at `start` or later; the text before `start` still counts for `^` and `\b` |
| `find_all(s: str) -> [Match]` | Every match, left to right, none overlapping the one before |
| `captures(s: str) -> Option<Captures>` | The groups of the leftmost-first match |
| `captures_all(s: str) -> [Captures]` | The groups of every match `find_all` finds |
| `replace(s: str, with: str) -> str` | `s` with its first match replaced by `with`, expanded (below) |
| `replace_all(s: str, with: str) -> str` | `s` with every match replaced |
| `replacen(s: str, with: str, limit: int) -> str` | `s` with its first `limit` matches replaced, every one for -1: `replace` is `replacen(s, with, 1)`, `replace_all` is `replacen(s, with, -1)` |
| `split(s: str) -> [str]` | The pieces between the matches: `n` matches give `n + 1` pieces, empty ones included, as `str.split` gives them |
| `group_count() -> int` | The number of groups, the whole match not counted |
| `as_str() -> str` | The pattern |

`searcher` and `all_slots` are the matcher's own steps

The methods of `Captures`:

| Method | Result |
| --- | --- |
| `get(i: int) -> Option<Match>` | Group `i`'s match, `None` if it didn't take part in the match or doesn't exist; group 0 is the whole match |
| `name(n: str) -> Option<Match>` | The match of the group named `n` |
| `text(i: int) -> str` | Group `i`'s text, `""` if it didn't take part |
| `len() -> int` | The number of groups, the whole match included |

## Syntax

| Pattern | Matches |
| --- | --- |
| `a`, `\.`, `\\` | The byte itself; a `\` before any ASCII punctuation (or a space) makes it literal |
| `\t \n \r \f \v \a` | Tab, newline, carriage return, form feed, vertical tab, bell |
| `\x41`, `\x{41}`, `\101` | A byte in hexadecimal or octal (`\0` and up to three octal digits; `\1` alone would be a backreference, and is an error) |
| `.` | Any byte but `\n`; any byte with the `s` flag |
| `\C` | Any byte |
| `[abc]`, `[a-z]`, `[^a-z]` | A byte of the class, or not of it. A `]` first in a class is literal, and so is a `-` first or last |
| `\d \w \s` | `[0-9]`, `[0-9A-Za-z_]`, `[\t\n\f\r ]` (RE2's `\s`, without `\v`); `\D \W \S` the bytes outside them. They work in classes too: `[\d.]` |
| `[[:alpha:]]` | A POSIX class: `alnum`, `alpha`, `ascii`, `blank`, `cntrl`, `digit`, `graph`, `lower`, `print`, `punct`, `space`, `upper`, `xdigit`; `[[:^alpha:]]` for the bytes outside one |
| `^`, `$` | The start and the end of the text; of a line too with the `m` flag (`$` before a `\n`). Without `m`, `$` doesn't match before a final `\n`, unlike Python's |
| `\A`, `\z` | The start and the end of the text, whatever the flags |
| `\b`, `\B` | A boundary between a word byte (`\w`) and another byte or an end of the text, and a position that isn't one |
| `(re)`, `(?P<name>re)`, `(?<name>re)` | A group, numbered from 1 by its `(`; a named one, whose name is letters, digits and `_` |
| `(?:re)` | A group that isn't captured |
| `x\|y` | `x`, else `y` |
| `x*`, `x+`, `x?` | Zero or more, one or more, zero or one |
| `x{n}`, `x{n,}`, `x{n,m}` | Exactly `n`, at least `n`, from `n` to `m` (counts up to 1000). A `{` that doesn't start a count is literal: `a{,3}` |
| `x*?`, `x+?`, `x??`, `x{n,m}?` | The same, as few as possible |
| `(?i)`, `(?m)`, `(?s)`, `(?U)` | Flags for the rest of the group: ASCII case folding, multi-line `^` and `$`, `.` matching `\n`, and lazy repetitions by default (`x*?` greedy). `(?i-s)` sets one and clears another; `(?i:re)` sets them for `re` only |

Two repetitions in a row (`a**`, `x{2}{3}`) are an error, as in Go; write `(?:a*)*`.

## Matches

A search finds the leftmost-first match, as RE2, Go, Rust and Perl do: the match that starts first, and among those starting there the one an alternative or a repetition prefers. `a|ab` finds `a` in `ab`, `a+` takes as much as it can and `a+?` as little. A group inside a repetition holds its last iteration, and one that didn't take part in the match is `None`. The cases of RE2's own search tests give the same matches and groups here (below).

`find_all` takes Go's and Rust's rule for empty matches: an empty match right after a match doesn't count, so `a*` on `baaac` finds 0-0, 1-4 and 5-5. After an empty match the next search starts a character on, a whole UTF-8 sequence. `split` gives the pieces around what `find_all` finds.

In the replacement of `replace` and `replace_all`, `$1` or `${1}` is group 1's text, `$name` or `${name}` a named group's, and `$$` a `$`. A name is the longest run of letters, digits and `_`, so `$1x` names a group `1x`; write `${1}x`. A group that doesn't exist or didn't take part gives nothing, and a `$` that starts no name stays as it is.

## Bytes and UTF-8

Strings are bytes, and so are patterns:

- A class and `.` match one byte. `.` on `é`, two bytes in UTF-8, matches half of it: `a.b` doesn't match `aéb`, `a..b` does. A class can't hold a non-ASCII character (`[é]` is the error `NonAsciiInClass`), but bytes: `[\x80-\xff]+` matches runs of non-ASCII characters.
- A non-ASCII character in a pattern outside a class is the sequence of its bytes, repeated as one: `é+` matches `éé`.
- Positions are byte offsets, and a match may start or end inside a character. Its `text` keeps the bytes, as `StringBuilder.append(s, start, end)` does, where a slice `s[a:b]` would stop with an error inside a well-formed character.
- Case folding, `\w`, `\b` and the POSIX classes are ASCII.

## Errors

`compile` gives one of these for a pattern that doesn't compile.

| Item | Meaning |
| --- | --- |
| `struct RegexError { kind: ErrorKind, pos: int }` | The reason, and the byte offset in the pattern of the construct at fault. `e.message()` is the reason in words, and `f"{e}"` gives `missing closing ) at 1` |
| `enum ErrorKind` | `MissingParen`, `UnexpectedParen`, `MissingBracket`, `InvalidEscape`, `InvalidClassRange`, `InvalidPosixClass`, `NonAsciiInClass`, `MissingRepeatArgument`, `InvalidNestedRepeat` (`a**`), `InvalidRepeatCount` (above 1000, or `{3,2}`), `InvalidGroup` (lookaround, `(?P=n)`), `InvalidGroupName`, `DuplicateGroupName`, `InvalidFlags`, `NestingTooDeep` (groups more than 100 deep), `TooLarge` (a program of more than 100,000 instructions, `((a{1000}){1000})`) |

## Pitfalls

- **Backslashes are written twice** in a Myla string: `"\\d+"`.
- **`compile` gives a `Result`**, because a pattern can be wrong. Compile once, outside the loop.
- **`is_match` finds the pattern anywhere.** For the whole text, write `^…$`.
- **`.*` takes as much as it can.** `.*?` takes as little.
- **A dot in a name** must be escaped: `example\\.org`.
- **Positions are bytes**, ready for `text[m.start:m.end]`.

## See also

[[Language/Standard-library/Str]] for simple searches, [[Language/Standard-library/Text]], [[Language/Standard-library/Glob]] for file names.
