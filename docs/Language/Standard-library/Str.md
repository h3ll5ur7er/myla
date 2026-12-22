# std.str

Methods for text: searching, cutting, trimming, changing case, replacing. They work on every `str` in every program, without an import.

```myla
fun main() {
    let line = "  name = Ada Lovelace  "
    let parts = line.trim().split(" = ")
    print(parts[0].to_upper())
    print(parts[1].replace("Ada", "A."))
    print(line.contains("Love"))
    if let Some(i) = line.find("=") { print(i) }
}
// output:
// NAME
// A. Lovelace
// true
// 7
```

A string never changes. Each method gives a new one.

**Positions and lengths count bytes**, and case and spaces mean the ASCII ones: `to_upper` leaves `é` alone. For other scripts see [[Language/Standard-library/Unicode]].

[TOC]

## Search

| Method | Gives |
| --- | --- |
| `contains(needle: str) -> bool` | whether `needle` is in the text |
| `starts_with(prefix: str) -> bool`, `ends_with(suffix: str) -> bool` | whether the text begins or ends with it |
| `find(needle: str) -> Option<int>` | the first position, or `None` |
| `rfind(needle: str) -> Option<int>` | the last position |
| `find_from(needle: str, start: int) -> Option<int>` | the first position at or after `start` |
| `count(needle: str) -> int` | how often it occurs, without overlaps |

## Cut into pieces

```myla
fun main() {
    print("a,,b".split(",").len())
    print("  to be   or not ".words().join("|"))
    print("one\ntwo\n".lines().len())
    print("key = a = b".splitn(" = ", 2)[1])
}
// output:
// 3
// to|be|or|not
// 2
// a = b
```

| Method | Gives |
| --- | --- |
| `split(sep: str) -> [str]` | the pieces between the separators, empty ones included; an empty `sep` gives the characters |
| `splitn(sep: str, n: int) -> [str]` | at most `n` pieces, the last with all the rest |
| `words() -> [str]` | the words between spaces, tabs and line breaks; never empty ones |
| `lines() -> [str]` | the lines without their line breaks (`\n` or `\r\n`) |

To put pieces together again: `parts.join(", ")` ([[Language/Standard-library/List]]).

## Trim, case and padding

| Method | Gives |
| --- | --- |
| `trim()`, `trim_start()`, `trim_end()` | the text without spaces at both ends, at the start, at the end |
| `strip_prefix(prefix: str) -> Option<str>`, `strip_suffix(suffix: str) -> Option<str>` | the rest without it, or `None` when it isn't there |
| `to_upper()`, `to_lower()` | capitals, small letters (`a` to `z` only) |
| `repeat(n: int) -> str` | the text `n` times |
| `pad_start(width: int, fill: char) -> str`, `pad_end(width: int, fill: char) -> str` | at least `width` characters, filled in front or behind; a longer text isn't cut |

## Replace

| Method | Gives |
| --- | --- |
| `replace(old: str, new: str) -> str` | every `old` replaced by `new` |
| `replacen(old: str, new: str, n: int) -> str` | only the first `n` |

## Bytes

| Method | Gives |
| --- | --- |
| `bytes() -> [uint8]` | the bytes, for writing to a file or a socket; `bytes.to_str(b)` from [[Language/Standard-library/Bytes]] goes back |

## Pitfalls

- **The result is new.** `s.trim()` alone changes nothing; write `let t = s.trim()`.
- **`"".split(",")`** gives one empty piece, `[""]`, not an empty list. `words()` gives an empty list.
- **`find` gives an `Option`**: take the position out with `if let Some(i) = …`.
- **`s[i]` is a byte.** To go through characters, use `for c in s`.
- **There is no `s.index`, `s.substring` or `s.is_empty`**: write `s.find(…)`, `s[a:b]` and `s.len() == 0`.

## See also

[[Language/Collections-and-strings#strings]], [[Language/Standard-library/Char]], [[Language/Standard-library/Text]] for parsing and layout, [[Language/Standard-library/Regex]] for patterns, the lesson [[Tutorial/Text]].
