# std.text

Read structured text piece by piece, pick the numbers out of a line, and lay text out: wrap it, indent it, put it into columns.

```myla
import std.text as text
from std.text import Align

fun main() {
    match text.ints("move 3 from 1 to -9") {
        Ok(ns) => print(ns.sum(0))
        Err(e) => print(f"{e}")
    }
    for line in text.wrap("The quick brown fox jumps over the lazy dog", 16) { print(line) }
    print(text.columns([["tea", "2.50"], ["coffee", "12.00"]], [Align.Left, Align.Right]))
}
// output:
// -5
// The quick brown
// fox jumps over
// the lazy dog
// tea      2.50
// coffee  12.00
```

[TOC]

## The numbers in a line

| Function | Gives |
| --- | --- |
| `ints(line: str) -> Result<[int], ScanError>` | every whole number in the line |
| `longs(line: str) -> Result<[int64], ScanError>` | the same as `int64` |

Everything between the numbers is skipped. A `-` directly before a digit is a sign, unless a letter or digit stands before it: `x=-3` gives -3, but `5-3` gives 5 and 3, and `2026-12-24` gives 2026, 12, 24. The error is a number that doesn't fit.

## The scanner

A `Scanner` reads a text from left to right. Each call takes something off the front or says that it isn't there:

```myla
import std.text as text
from std.text import ScanError

fun point(line: str) -> Result<int, ScanError> {
    var sc = text.scanner(line)
    sc.expect("x=")?
    let x = sc.int()?
    sc.expect(", y=")?
    let y = sc.int()?
    return Ok(x + y)
}

fun main() {
    for line in ["x=2, y=-18", "x=2; y=3"] {
        match point(line) {
            Ok(n) => print(n)
            Err(e) => print(f"{e}")
        }
    }
}
// output:
// -16
// 1:4: expected ', y='
```

| Method | Does |
| --- | --- |
| `expect(lit: str) -> Result<(), ScanError>` | reads `lit`, which must come next |
| `eat(lit: str) -> bool` | reads `lit` if it comes next |
| `int()`, `long()` | reads a number: `Result<int, ScanError>`, `Result<int64, ScanError>` |
| `ident() -> Result<str, ScanError>` | reads a name: a letter or `_`, then letters, digits, `_` |
| `peek() -> Option<char>`, `next() -> Option<char>` | looks at the next character; reads it |
| `take_while(test: (char) -> bool) -> str` | reads the characters that pass |
| `skip_space()` | reads past spaces and line breaks |
| `at_end() -> bool`, `rest() -> str` | whether all is read; what is left |
| `error(kind: ScanErrorKind) -> ScanError` | an error of your own at this position |

The scanner is a `var`. Its field `pos` is the position in bytes; set it back to try another way. After an error it hasn't moved.

`ScanError` has `kind`, `pos`, `line` and `col`; `f"{e}"` writes `line:column: message`. The kinds are `Expected(text)`, `NoInt`, `Overflow`, `NoIdent` and `Other(message)`.

## Layout

| Function | Gives |
| --- | --- |
| `wrap(text: str, width: int) -> [str]` | the words in lines of at most `width` characters; a longer word keeps a line of its own |
| `fill(text: str, width: int) -> str` | the same as one text |
| `columns(rows: [[str]], align: [Align], sep: str = "  ") -> str` | rows of cells as aligned columns |
| `indent(text: str, prefix: str) -> str` | `prefix` before every line that isn't blank |
| `dedent(text: str) -> str` | without the indentation all lines share |

## Pitfalls

- **`sc.int()` doesn't skip spaces.** Call `sc.skip_space()` first.
- **`ints("1.5")`** gives 1 and 5: it knows whole numbers only. Use `num.parse_float` on the pieces.
- **`wrap` joins lines and paragraphs.** Wrap each paragraph by itself to keep them apart.

## See also

[[Language/Standard-library/Str]], [[Language/Standard-library/Regex]], [[Language/Standard-library/Num]].
