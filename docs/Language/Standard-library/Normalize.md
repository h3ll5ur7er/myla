# std.normalize

The same text can be written in several ways: `é` is one character, or an `e` followed by an accent. Both look alike, but `==` tells them apart. This module gives such texts one form, so that they are equal.

```myla
import std.normalize as normalize

fun main() {
    let typed = "café"
    let from_a_file = "cafe\u{301}"
    print(typed == from_a_file)
    print(normalize.nfc(typed) == normalize.nfc(from_a_file))
}
// output:
// false
// true
```

[TOC]

## Which form?

| Function | Gives | Use it to |
| --- | --- | --- |
| `nfc(s: str) -> str` | a letter and its accents as one character, where there is one | store and compare text |
| `nfd(s: str) -> str` | each letter followed by its accents | take accents off |
| `nfkc(s: str) -> str` | as `nfc`, with plain characters in place of `ﬁ`, `²` or `Ａ` | search |
| `nfkd(s: str) -> str` | as `nfd`, with the same plain characters | search without accents |
| `is_nfc(s: str) -> bool` | whether `nfc` would change nothing | check |

When in doubt, use `nfc`. Most text you type or read from the web has this form already. File names on macOS often don't.

## Search text that somebody typed

Fold away upper and lower case as well, with [[Language/Standard-library/Unicode]]:

```myla
import std.normalize as normalize
import std.unicode as unicode

fun key(s: str) -> str {
    return normalize.nfkc(unicode.fold(normalize.nfkc(s)))
}

fun main() {
    print(key("Der Eﬀekt im CAFÉ").contains(key("effekt im cafe\u{301}")))
}
// output:
// true
```

## Take the accents off

```myla
import std.normalize as normalize
import std.unicode as unicode
from std.unicode import Category

fun plain(s: str) -> str {
    let letters = normalize.nfd(s).chars().filter((c) => unicode.category(c) != Category.Mn)
    return letters.map((c) => f"{c}").join("")
}

fun main() {
    print(plain("Crème brûlée, Việt Nam"))
}
// output:
// Creme brulee, Viet Nam
```

## Pitfalls

- **`nfkc` and `nfkd` lose something**: `x²` becomes `x2`. Use them to compare, and keep the original.
- **Letters that only look alike stay different**: the Latin `A` and the Greek `Α`. So do `ß` and `ss`.
- **Two normalised texts joined may not be normalised**: the second can start with an accent. Normalise the result.
- `ø` and `đ` have no accent to take off; they are letters of their own.

## See also

[[Language/Standard-library/Unicode]], [[Language/Standard-library/Str]].
