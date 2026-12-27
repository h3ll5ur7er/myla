# std.char

Methods for single characters: is it a letter, a digit, a space? They work in every program without an import and know the ASCII characters only; for all scripts see [[Language/Standard-library/Unicode]].

```myla
fun main() {
    var letters = 0
    var digits = 0
    for c in "Hello, World 42" {
        if c.is_alpha() { letters += 1 }
        if c.is_digit() { digits += 1 }
    }
    print(f"{letters} letters, {digits} digits")
    print('q'.to_upper())
    print('7'.to_digit(10).unwrap_or(0) + 1)
}
// output:
// 10 letters, 2 digits
// Q
// 8
```

| Method | Gives |
| --- | --- |
| `c.is_alpha()`, `c.is_digit()`, `c.is_alnum()` | letter `a`–`z` or `A`–`Z`; digit `0`–`9`; either |
| `c.is_upper()`, `c.is_lower()` | capital; small letter |
| `c.is_space()` | space, tab, line break |
| `c.to_upper()`, `c.to_lower()` | the letter in the other case; other characters unchanged |
| `c.select(cond: bool, other: char)` | `c` if `cond` is true, else `other`, without a branch; both are always computed ([[Language/Standard-library/Int#choosing-without-a-branch]]) |
| `c.to_digit(radix: int) -> Option<int>` | the value of a digit, letters counting from 10: `'f'.to_digit(16)` is `Some(15)` |
| `from_digit(d: int, radix: int) -> Option<char>` | the character of a digit; needs `from std.char import from_digit` |

The radix is from 2 to 36.

## Pitfalls

- **`'7' as int`** is 55, the character's number. Its value as a digit is `'7'.to_digit(10)` or `'7' - '0'`.
- **`'é'.is_alpha()`** is `false`: use `std.unicode`'s `is_alphabetic`.
- **A `char` isn't a `str`**: `f"{c}"` makes one.

## See also

[[Language/Standard-library/Str]], [[Language/Expressions-and-operators#characters]].
