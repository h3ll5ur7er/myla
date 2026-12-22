# Data types

Lesson 4 of the [[Tutorial]].

Every value is of a certain kind, its **type**: a whole number, a text, a yes or no. The type decides what you can do with the value: you can multiply numbers, but not texts. Myla knows the type of everything before the program starts. That is how it finds mistakes such as "text times number" early.

## The basic types

| Type | For | Examples |
| --- | --- | --- |
| `int` | whole numbers | `42`, `-7`, `1_000_000` |
| `float` | numbers with a fraction | `3.14`, `-0.5`, `2.0` |
| `bool` | yes or no | `true`, `false` |
| `str` | text ("string") | `"hello"`, `""` |
| `char` | a single character | `'a'`, `'?'` |

So far you never wrote a type: Myla sees that `4` is an `int`. You can write it, after a colon:

```myla
fun main() {
    let age: int = 36
    let height: float = 1.68
    let member: bool = true
    let name: str = "Ada"
    let grade: char = 'A'
    print(f"{name}, {age}, {height}, {member}, {grade}")
}
// output:
// Ada, 36, 1.68, true, A
```

A variable keeps its type. `age = 37` would be fine for a `var`, `age = "old"` is an error.

## Types don't mix

```myla error
fun main() {
    let hours = 3
    print(hours * 1.5)
}
```

```text
type error: type mismatch: 'int32' vs 'float64' (no implicit conversion between numeric types)
```

(`int32` is the exact name of `int`, `float64` that of `float`.) Myla never converts a number behind your back. You say what you want, with `as`:

```myla
fun main() {
    let hours = 3
    print(hours as float * 1.5)
    let average = 7 as float / 2.0
    print(average)
    print(average as int)
}
// output:
// 4.5
// 3.5
// 3
```

`as int` cuts off the fraction; it doesn't round. For rounding, floats have methods: `average.round()`, `average.floor()`, `average.ceil()`.

A method is a function you call on a value, with a dot. You will meet many.

## From text to number and back

A number becomes text in an f-string: `f"{42}"`. The other way can fail, because `"hello"` is no number. The library module `std.num` does it. `import` makes a module available; it stands at the top of the file:

```myla
import std.num as num

fun main() {
    let good = num.parse_int("42").unwrap_or(0)
    let bad = num.parse_int("hello").unwrap_or(0)
    print(good + 1)
    print(bad)
}
// output:
// 43
// 0
```

`unwrap_or(0)` means "and if that isn't a number, take 0". Lesson 13 explains what is behind it.

## Big numbers

An `int` goes from about minus two billion to plus two billion. For more, use `int64`:

```myla
fun main() {
    let people: int64 = 8_100_000_000
    print(people)
    print(people + 1)
}
// output:
// 8100000000
// 8100000001
```

When a result gets too big for its type, the program stops with `runtime error: integer overflow` rather than going on with a wrong number.

There are more sizes, such as `uint8` for numbers from 0 to 255. You need them for special jobs only.

## Try it

1. Three friends share a bill of 47 euros. Print what each pays, with its fraction.
2. The text `"19"` holds a price. Add 5 to it as a number and print the result.

<details><summary>Solution</summary>

```myla
import std.num as num

fun main() {
    let bill = 47
    let friends = 3
    print(f"{bill as float / friends as float:.2}")

    let price = num.parse_int("19").unwrap_or(0)
    print(price + 5)
}
// output:
// 15.67
// 24
```

`:.2` shows two digits after the point; the next lesson has more of these.

</details>

## Common mistakes

- **`"42" as int`**: `cannot cast from 'str' to 'int32'`. `as` converts numbers only; use `num.parse_int`.
- **`7 / 2 as float`** is `type mismatch`: `as` belongs to the `2` alone. Convert both: `7 as float / 2 as float`.
- **`let x: float = 2`**: an integer isn't a float. Write `2.0`.
- **`let n = 5000000000`**: `integer literal 5000000000 does not fit in 'int32'`. Write `let n: int64 = …`.

## Summary

- `int`, `float`, `bool`, `str` and `char` are the everyday types.
- Myla works out the type of a variable; you can write it after a colon.
- Nothing converts by itself: `as` for numbers, f-strings for text, `num.parse_int` from text.

## Look it up

[[Language/Types]], [[Language/Expressions-and-operators#casts]], [[Language/Standard-library/Num]], [[Language/Standard-library/Float]].

Next: [[Tutorial/Text]].
