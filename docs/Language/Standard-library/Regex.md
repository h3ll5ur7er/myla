# std.regex

A regular expression is a pattern that describes text: `[0-9]+` is one or more digits, `\w+@\w+` something like a mail address. With this module you test whether a text fits a pattern, find the places, take out parts, and replace.

```myla
import std.regex as regex

fun main() {
    let re = regex.compile("[0-9]+").expect("a valid pattern")
    let text = "3 apples and 12 pears"
    print(re.is_match(text))
    for m in re.find_all(text) { print(f"{m.text} at {m.start}") }
    print(re.replace_all(text, "many"))
}
// output:
// true
// 3 at 0
// 12 at 13
// many apples and many pears
```

[TOC]

## Compile a pattern

A pattern must be compiled before you use it. It can be wrong, so `compile` gives a `Result`:

```myla
import std.regex as regex

fun main() {
    match regex.compile("a(b") {
        Ok(re) => print(re.as_str())
        Err(e) => print(e)
    }
}
// output:
// missing closing ) at 1
```

| Function or method | Gives |
| --- | --- |
| `compile(pattern: str) -> Result<Regex, RegexError>` | the pattern, ready to use |
| `escape(s: str) -> str` | a pattern that fits exactly the text `s`, with every special character escaped |
| `as_str() -> str` | the pattern of a `Regex` as you wrote it |

Compile once and keep the `Regex`, rather than compiling inside a loop.

## Test and find

A `Match` has the `text` that was found and its place: `start`, and `end` just behind it, both in bytes.

| Method of `Regex` | Gives |
| --- | --- |
| `is_match(s: str) -> bool` | whether the pattern fits somewhere in `s` |
| `find(s: str) -> Option<Match>` | the first match |
| `find_at(s: str, start: int) -> Option<Match>` | the first match at or after `start` |
| `find_all(s: str) -> [Match]` | all matches, from left to right, without overlaps |
| `split(s: str) -> [str]` | the pieces between the matches |

```myla
import std.regex as regex

fun main() {
    let comma = regex.compile("\\s*,\\s*").expect("pattern")
    print(comma.split("red , green,blue").join("|"))
    let zip = regex.compile("^[0-9]{5}$").expect("pattern")
    print(zip.is_match("80331"))
    print(zip.is_match("code 80331"))
}
// output:
// red|green|blue
// true
// false
```

## Take out parts

Parentheses make a group. `captures` gives the text of each group: number 0 is the whole match, 1 the first pair of parentheses, and so on. `(?P<name>…)` gives a group a name.

```myla
import std.regex as regex

fun main() {
    let re = regex.compile("(?P<year>\\d+)-(\\d+)-(\\d+)").expect("pattern")
    if let Some(c) = re.captures("born 1815-12-10") {
        print(c.text(0))
        print(c.text(2))
        if let Some(year) = c.name("year") { print(year.text) }
    }
}
// output:
// 1815-12-10
// 12
// 1815
```

| Method | Gives |
| --- | --- |
| `captures(s: str) -> Option<Captures>` | the groups of the first match |
| `captures_all(s: str) -> [Captures]` | the groups of every match |
| `group_count() -> int` | how many groups the pattern has, not counting the whole match |

| Method of `Captures` | Gives |
| --- | --- |
| `text(i: int) -> str` | the text of group `i`, `""` if it wasn't part of the match |
| `get(i: int) -> Option<Match>` | the same with its place, or `None` |
| `name(n: str) -> Option<Match>` | the group with this name |
| `len() -> int` | the number of groups, the whole match included |

## Replace

In the replacement, `$1` or `${1}` stands for group 1, `$name` or `${name}` for a named group, `$$` for a `$`:

```myla
import std.regex as regex

fun main() {
    let re = regex.compile("(\\w+) (\\w+)").expect("pattern")
    print(re.replace("Ada Lovelace", "$2, $1"))
}
// output:
// Lovelace, Ada
```

| Method | Replaces |
| --- | --- |
| `replace(s: str, with: str) -> str` | the first match |
| `replace_all(s: str, with: str) -> str` | all matches |
| `replacen(s: str, with: str, limit: int) -> str` | the first `limit` matches; all for -1 |

## Patterns

What fits one character:

| Pattern | Fits |
| --- | --- |
| `a` | the letter `a` |
| `.` | anything but a line break |
| `[abc]`, `[a-z]` | one of these |
| `[^a-z]` | anything except these |
| `\d`, `\w`, `\s` | a digit; a letter, digit or `_`; a space, tab or line break |
| `\D`, `\W`, `\S` | anything that isn't one |
| `\.`, `\\`, `\(` | the character itself, without its special meaning |

How often:

| Pattern | Repeats |
| --- | --- |
| `x*`, `x+`, `x?` | any number of times, at least once, once or not at all |
| `x{3}`, `x{3,}`, `x{3,5}` | exactly 3, at least 3, 3 to 5 times (at most 1000) |
| `x*?`, `x+?`, `x??`, `x{3,5}?` | the same, but as few as possible |

Where, and how parts combine:

| Pattern | Means |
| --- | --- |
| `^`, `$` | the start, the end of the text |
| `\b`, `\B` | the edge of a word; not the edge of a word |
| `x\|y` | `x` or `y`; the first that fits is taken |
| `(…)`, `(?P<name>…)`, `(?<name>…)` | a group; a named group |
| `(?:…)` | parentheses that only hold things together |

Flags at the start of a pattern change its meaning: `(?i)` ignores the difference between capitals and small letters, `(?m)` lets `^` and `$` fit at every line, `(?s)` lets `.` fit line breaks too, `(?U)` makes repetitions short unless a `?` follows. `(?i-s)` turns one on and another off, `(?i:…)` is for one group only.

Less common:

| Pattern | Fits |
| --- | --- |
| `\t`, `\n`, `\r`, `\f`, `\v`, `\a` | tab, line breaks, form feed, vertical tab, bell |
| `\x41`, `\x{41}`, `\101` | the byte with this number, hexadecimal or octal |
| `[[:alpha:]]`, `[[:^alpha:]]` | a class by name, or its opposite: `alnum`, `alpha`, `ascii`, `blank`, `cntrl`, `digit`, `graph`, `lower`, `print`, `punct`, `space`, `upper`, `xdigit` |
| `\A`, `\z` | the start and end of the text, whatever the flags |
| `\C` | any one byte |

References back (`\1` in a pattern) and lookaround (`(?=…)`) don't exist. In exchange, a search is fast for every pattern and every text.

## Letters outside ASCII

A pattern works on bytes, and `é` is two of them. As plain text it is fine: `é+` finds `éé`. But `.` fits only half of it, `\w` doesn't fit it, `(?i)` doesn't change its case, and it can't stand in brackets. Write `(?:é|è)` instead of `[éè]`.

## Errors

A `RegexError` has a `kind`, the place `pos` in the pattern, and `message()`. Printing it shows both.

| Kind (`ErrorKind`) | Example |
| --- | --- |
| `MissingParen`, `UnexpectedParen`, `MissingBracket` | `(a`, `a)`, `[a` |
| `InvalidEscape` | `\q`, `\1` |
| `InvalidClassRange`, `InvalidPosixClass`, `NonAsciiInClass` | `[z-a]`, `[[:foo:]]`, `[é]` |
| `MissingRepeatArgument`, `InvalidNestedRepeat`, `InvalidRepeatCount` | `*a`, `a**`, `a{3,2}` |
| `InvalidGroup`, `InvalidGroupName`, `DuplicateGroupName`, `InvalidFlags` | `(?=a)`, `(?P<a b>x)`, the same name twice, `(?z)` |
| `NestingTooDeep`, `TooLarge` | more than 100 groups inside each other; a huge pattern |

## Pitfalls

- **Backslashes are written twice** in a Myla string: `"\\d+"`.
- **`is_match` finds the pattern anywhere.** For the whole text, write `^…$`.
- **`.*` takes as much as it can.** In `<a><b>`, `<.*>` fits everything and `<.*?>` only `<a>`.
- **A dot fits anything.** Escape it in a name: `example\\.org`.
- **`$1x` means a group named `1x`.** Write `${1}x`.
- **`$` doesn't fit before a last `\n`.** Trim the line first.

## See also

[[Language/Standard-library/Str]] for simple searches, [[Language/Standard-library/Text]], [[Language/Standard-library/Glob]] for file names.
