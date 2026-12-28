# Lexical structure

How the text of a program is read: where a statement ends, what a name may look like, how numbers, characters and strings are written.

[TOC]

## Source files

A program is one or more text files (UTF-8) with the ending `.my`. A file contains declarations only: `fun`, `struct`, `enum`, `impl`, `trait`, `actor`, `const`, `typealias`, `view` and imports, in any order. Statements such as `print(1)` or `let x = 1` belong inside a function.

## Comments

```myla
// a comment to the end of the line
fun main() {
    /* a comment
       over several lines */
    print(1)  // after code
}
// output:
// 1
```

`/* … */` comments don't nest: the first `*/` ends the comment.

## Statements and lines

A new line ends a statement. A `;` does the same, so short statements can share a line; one at the end of a line is harmless.

```myla
const WIDTH: int = 3; const HEIGHT: int = 4

fun main() {
    let area = WIDTH * HEIGHT; print(area)
}
// output:
// 12
```

`;` is only allowed where a line break would end something: between statements, declarations and methods. Between arguments, list elements, fields and match arms, write commas.

### Long statements

A statement goes on over the next line

- inside `( )` and `[ ]`;
- after a line that ends with an operator, `=`, `=>`, `->` or `,`;
- before a line that starts with `.name` or with an operator **other than `-`**.

```myla
fun main() {
    let words = ["a", "bb", "ccc"]
        .filter((w: str) => w.len() > 1)
        .len()
    let ok = words > 1
        && words < 10
    let sum = 10 +
        20
    print(f"{words} {ok} {sum}")
}
// output:
// 2 true 30
```

A line that starts with `-`, `!`, `(` or `[` is a statement of its own. To subtract over two lines, leave the `-` at the end of the first line.

### Trailing commas

The last element of any comma-separated list may be followed by a comma: arguments, parameters, list elements, fields, imports. A tuple with one element needs it: `(1,)` is a tuple, `(1)` is the number 1.

### Braces

The `{` of a function, an `if` or a loop stands on the same line as its head. `else` may follow the `}` or start the next line.

## Names

A name starts with a letter or `_` and goes on with letters, digits and `_`. Letters of any script work: `größe`, `π`, `日本`. Upper and lower case are different. By convention, types are written `PascalCase` and everything else `snake_case`.

Names that start with `__myla_` are reserved for the tools.

## Keywords

These words can't be used as names:

```
let var fun return become actor async await struct enum impl trait self match typealias as pub
import from const break continue if else while for in true false
bool str int8 int16 int32 int64 uint8 uint16 uint32 uint64
```

`defer`, `priv`, `any`, `view`, `state`, `body`, `key` and `action` are keywords only in the place where they have a meaning; elsewhere they are ordinary names.

`int`, `float`, `float32`, `float64`, `char`, `StringBuilder`, `Option`, `Result`, `Some`, `None`, `Ok` and `Err` are names that every program has. `_` alone means "anything" in a pattern, and an open argument in a call ([[Language/Expressions-and-operators#pipelines-composition-partial-application]]).

## Integer literals

```myla
fun main() {
    print(1_000_000)    // _ between digits makes long numbers readable
    print(0xFF)         // hexadecimal
    print(0b1010)       // binary
    print(0o755)        // octal
    print(255u8)        // with its type: i8 i16 i32 i64 u8 u16 u32 u64
}
// output:
// 1000000
// 255
// 10
// 493
// 255
```

- Without a suffix, a literal takes the type its place expects (`let n: int64 = 5`, `big + 1`), else it is an `int`.
- The number must fit the type: `let b: uint8 = 300` is an error.
- `-5` is the literal `5` with a minus sign; `-128i8` works, `128i8` doesn't.

## Float literals

A number with a fraction (`1.5`), an exponent (`2e10`, `1.5e-3`) or a suffix (`2f32`, `0.1f64`) is a float. Both sides of the point need a digit: write `1.0`, not `1.`. Without a suffix it takes the float type its place expects, else it is a `float` (`float64`).

## Character literals

One character between single quotes: `'a'`, `'é'`, `'😀'`. Its type is `char`. A character of the ASCII range also fits where an integer is expected, so `s[i] == 'a'` compares a byte with 97.

### Escapes

The same in characters and strings:

| Escape | Means |
| --- | --- |
| `\n` `\t` `\r` | new line, tab, carriage return |
| `\\` `\"` `\'` | the character itself |
| `\0` | the character with code 0 |
| `\u{1F600}` | the character with this Unicode number, 1 to 6 hexadecimal digits |

## String literals

Text between double quotes, on one line: `"Hello"`, `"line one\nline two"`. Its type is `str`.

## Interpolated strings

`f"…"` puts values into text. Each `{ }` holds an expression; `{{` and `}}` are plain braces.

```myla
fun main() {
    let name = "Ada"
    let n = 3
    print(f"{name} has {n * 2} points {{final}}")
    print(f"{3.14159:.2}")
}
// output:
// Ada has 6 points {final}
// 3.14
```

After a `:` comes how the value is formatted ([[Language/Collections-and-strings#format-specs]]).

## Pitfalls

- **A line that starts with `-` doesn't continue the line before.** `let x = a` followed by a line `- 2` leaves `x` at `a`. The checker warns: `a line that starts with '-' is a statement of its own`. End the first line with `-`.
- **Text in single quotes**, as in Python or JavaScript: `'abc'` gives `char literal must contain exactly one character`. Use double quotes.
- **A string over two lines** gives `unterminated string literal`. Write `\n`, or join several strings with `+`.
- **`fn`, `func`, `def`, `function`**: `expected a declaration (…), found 'fn'`. The keyword is `fun`.
- **`str` as a variable name**: `expected variable name, found 'str'`. It is a keyword; `bool` and `int32` are too.
- **`255_u8`**: `_` goes only between digits. Write `255u8`.

## See also

[[Language/Types]], [[Language/Statements]], [[Language/Grammar]] for the exact rules, the lesson [[Tutorial/Running-a-program]].
