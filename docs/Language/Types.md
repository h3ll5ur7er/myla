# Types

Every value has a type, and every type is known before the program runs. The type says what a value can be and what you can do with it.

[TOC]

## Numbers

| Type | Values |
| --- | --- |
| `int` | whole numbers from -2,147,483,648 to 2,147,483,647; the same type as `int32` |
| `int8` `int16` `int32` `int64` | whole numbers with a sign, of 8 to 64 bits |
| `uint8` `uint16` `uint32` `uint64` | whole numbers from 0 up |
| `float` | numbers with a fraction, about 15 digits; the same type as `float64` |
| `float32` `float64` | 32-bit and 64-bit floating point |

Use `int` and `float` unless you have a reason: `int64` for large counts and money in cents, `uint8` for bytes, `float32` for graphics.

```myla
fun main() {
    let count = 3                    // int
    let price = 2.5                  // float
    let views: int64 = 8_000_000_000
    let byte: uint8 = 255
    print(count as float * price)
    print(views + byte as int64)
}
// output:
// 7.5
// 8000000255
```

- **Two different number types never mix.** Convert one with `as`: `count as float` ([[Language/Expressions-and-operators#casts]]).
- **A literal adapts, a variable doesn't.** `views + 1` works; with `let one = 1`, `views + one` doesn't, because `one` is an `int`.
- **Too big or too small** is the runtime error `integer overflow` under `myla run`, `myla interp`, `myla test` and `myla build --checked`. A plain `myla build` leaves the check out and wraps around ([[Language/Expressions-and-operators#overflow]]).

## Bool

`true` and `false`, type `bool`. A condition must be a `bool`: a number, a string or a list is never "true".

## Text

| Type | Values |
| --- | --- |
| `str` | text; can't be changed in place |
| `char` | one character, such as `'a'` or `'é'` |
| `StringBuilder` | text under construction, to append to |

`s.len()` counts bytes, not characters: `"é"` has length 2. [[Language/Collections-and-strings#strings]] explains how to work with text.

## Lists and maps

- `[T]` is a list of `T`: `[int]`, `[str]`, `[[float]]`.
- `[K: V]` is a map from keys to values: `[str: int]`. The key can be a number, `char`, `bool`, `str`, a tuple or list of such, or a type of your own with `#derive(Eq, Hash)`.

See [[Language/Collections-and-strings]]. More collections (sets, queues, heaps, sorted maps) are in the [[Language/Standard-library]].

## Tuples

A few values in one, without naming them:

```myla
fun min_max(a: int, b: int) -> (int, int) {
    if a < b { return a, b }
    return b, a
}

fun main() {
    let pair = min_max(9, 4)
    print(pair.0)
    let (low, high) = pair
    print(f"{low} to {high}")
}
// output:
// 4
// 4 to 9
```

- `t.0`, `t.1` read an element; `let (a, b) = t` takes the tuple apart, `_` skips an element.
- A tuple with one element is written `(1,)`, its type `(int,)`.
- An element can't be assigned (`t.0 = 5` is an error): build a new tuple.
- Tuples can be compared with `==` when their elements can.

For more than two or three values, a struct with named fields reads better.

## Structs and enums

Your own types: `struct Point { x: int, y: int }` for values with fields, `enum Shape { Circle(float), Dot }` for values that are one of several kinds. See [[Language/Structs-enums-and-match]].

## Option and Result

| Type | Values | Means |
| --- | --- | --- |
| `Option<T>` | `Some(value)`, `None` | a value that may be missing |
| `Result<T, E>` | `Ok(value)`, `Err(error)` | a value, or why there is none |

They take the place of `null` and of exceptions.

```myla
fun half(n: int) -> Option<int> {
    if n % 2 == 0 { return Some(n / 2) }
    return None
}

fun main() {
    match half(10) {
        Some(h) => print(h)
        None => print("odd")
    }
    print(half(7).unwrap_or(0))
    print(half(4) == Some(2))
}
// output:
// 5
// 0
// true
```

- A bare `None`, `Ok(x)` or `Err(e)` needs to know the missing part of its type: from an annotation (`let x: Option<int> = None`), the function's result type, or the other side of `==`.
- Their methods (`map`, `unwrap_or`, `expect`, …) are on [[Language/Standard-library/Option]]; the `?` operator on [[Language/Expressions-and-operators#the-question-mark-operator]].

## Trait objects

`any Shape` is a value of any type that has the trait `Shape`; `any Read + Seek` has both traits. A `[any Shape]` holds values of different types. See [[Language/Methods-and-traits#trait-objects]].

## Function types

`(int, str) -> bool` is a function that takes an `int` and a `str` and gives a `bool`; `() -> int` takes nothing; `(str) -> ()` gives nothing; `async () -> int` is an async one. See [[Language/Functions-and-closures#function-values]].

## The unit type

`()` is the type with a single value, also written `()`. It is what a function without `->` returns, and it fills a place where nothing needs to be said, as in "worked, or an error":

```myla
from std.fs import write_to_file, IoError

fun save(path: str, text: str) -> Result<(), IoError> {
    write_to_file(path, text)?
    return Ok(())
}

fun main() {
    match save("notes.txt", "hi") {
        Ok(()) => print("saved")
        Err(e) => print(f"not saved: {e}")
    }
}
// output:
// saved
```

## Aliases

`typealias` gives a type a second name. It is the same type, not a new one:

```myla
typealias Grid = [[int]]

fun main() {
    let g: Grid = [[1, 2], [3]]
    print(g.len())
}
// output:
// 2
```

An alias takes no type parameters. For a new, separate type, use a struct.

## Type parameters and Self

In a generic declaration, a name such as `T` stands for any type ([[Language/Generics]]). `Self`, inside a `trait`, stands for the type that implements it ([[Language/Methods-and-traits]]).

## Equality and printing by type

What works with which type:

| Type | `==` | `<` | `print` and `{ }` | map key |
| --- | --- | --- | --- | --- |
| integers, floats | yes | yes | yes | yes |
| `char`, `str` | yes | yes | yes | yes |
| `bool` | yes | no | yes | yes |
| struct, enum | with `#derive(Eq)` | with `#derive(Eq, Ord)` or `impl Ord` | with `impl Format` | with `#derive(Eq, Hash)` |
| `Option`, `Result` | when their content has `==` | no | no | when their content can be a key |
| tuple, list | when their elements have `==` | no | no | when their elements can be keys |
| `()` | yes | no | no | yes |
| map, function, `StringBuilder` | no | no | no | no |
| trait object, `any Shape` | no | no | with `Format` among its traits | no |

- Strings are ordered byte by byte, so `"Z" < "a"`.
- A NaN float is unequal to everything, itself included, and can't be a key (`cannot hash NaN`).

## Pitfalls

- **`1.5 * 2`** is an error, unlike in most languages: `type mismatch: 'float64' vs 'int32' (no implicit conversion between numeric types)`. Write `1.5 * 2.0`.
- **`let n = 5000000000`**: `integer literal 5000000000 does not fit in 'int32'`. Give it a type: `let n: int64 = 5000000000`.
- **`"12" as int`**: `as` doesn't parse text. Use `num.parse_int("12")` from [[Language/Standard-library/Num]].
- **`print(xs)` of a list**, tuple, map or `Option`: `print() cannot print a value of type '[int32]'`. Print the elements, or build a string.
- **`null`, `nil`, `undefined`** don't exist: use `Option<T>`.

## See also

[[Language/Expressions-and-operators]], [[Language/Collections-and-strings]], [[Language/Glossary]], the lesson [[Tutorial/Data-types]].
