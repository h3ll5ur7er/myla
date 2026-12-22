# Text

Lesson 5 of the [[Tutorial]].

Most programs read, build or change text. In this lesson you ask a string questions, change it, cut it up, and print neat columns.

## Asking and changing

Strings have many methods. Each gives a new value; the string itself never changes:

```myla
fun main() {
    let title = "  The Hobbit "
    let clean = title.trim()
    print(clean)
    print(clean.len())
    print(clean.to_upper())
    print(clean.contains("Hob"))
    print(clean.starts_with("The"))
    print(clean.replace("Hobbit", "Rabbit"))
}
// output:
// The Hobbit
// 10
// THE HOBBIT
// true
// true
// The Rabbit
```

| Method | Gives |
| --- | --- |
| `s.len()` | the length |
| `s.trim()` | the text without spaces at both ends |
| `s.to_upper()`, `s.to_lower()` | capitals, small letters |
| `s.contains(t)`, `s.starts_with(t)`, `s.ends_with(t)` | `true` or `false` |
| `s.replace(a, b)` | the text with every `a` replaced by `b` |
| `s.repeat(n)` | the text `n` times |

You can call one after the other: `title.trim().to_upper()`.

## Special characters

Inside quotes, a backslash begins a special character:

```myla
fun main() {
    print("one\ntwo")
    print("She said \"hi\".")
}
// output:
// one
// two
// She said "hi".
```

`\n` is a new line, `\t` a tab, `\"` a quote, `\\` a backslash.

## A part of a text

Positions count from 0. `s[a:b]` takes the part from position `a` up to, but not including, `b`:

```myla
fun main() {
    let s = "programming"
    print(s[0:7])
    print(s[7:])
    print(s[:4])
}
// output:
// program
// ming
// prog
```

Positions and `len()` count **bytes**, the units text is stored in. An English letter takes one byte, but `é` takes two and an emoji four. To count characters, write `s.chars().len()`:

```myla
fun main() {
    let word = "café"
    print(word.len())
    print(word.chars().len())
}
// output:
// 5
// 4
```

## Neat output

After a colon in an f-string you say how a value is shown:

```myla
fun main() {
    let pi = 3.14159265
    print(f"{pi:.2}")
    print(f"{"tea":<8}{2.5:>6.2}")
    print(f"{"coffee":<8}{12.0:>6.2}")
    print(f"{7:03}")
}
// output:
// 3.14
// tea       2.50
// coffee   12.00
// 007
```

- `.2`: two digits after the point, rounded.
- `<8`: at least 8 wide, on the left. `>6`: at least 6 wide, on the right. `^` centres.
- `03`: 3 wide, filled with zeros.

## Try it

1. From `let name = "ada lovelace"`, print the name in capitals with a line of `=` below it that is exactly as long.
2. Print the last three letters of `"elephant"`, using `len()`.

<details><summary>Solution</summary>

```myla
fun main() {
    let name = "ada lovelace"
    print(name.to_upper())
    print("=".repeat(name.len()))

    let animal = "elephant"
    print(animal[animal.len() - 3:])
}
// output:
// ADA LOVELACE
// ============
// ant
```

`animal[^3:]` does the same: `^3` counts from the end.

</details>

## Common mistakes

- **`s.length`** or `s.len`: `type 'str' has no fields`. Methods need parentheses: `s.len()`.
- **Expecting `s.trim()` to change `s`**: it gives a new text. Keep it: `let t = s.trim()`.
- **`"é"[0:1]`** stops the program: `a slice bound inside a character`.
- **`"a" + 'b'`**: a string and a character don't add. Write `f"a{c}"`.

## Summary

- String methods give new strings.
- `s[a:b]` takes a part; positions start at 0.
- `len()` counts bytes, `chars().len()` characters.
- `{x:.2}`, `{x:<8}` and `{x:03}` shape the output.

## Look it up

[[Language/Standard-library/Str]] for all methods, [[Language/Collections-and-strings#strings]], [[Language/Collections-and-strings#format-specs]].

Next: [[Tutorial/Decisions]].
