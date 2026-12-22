# std.option

Methods for `Option` and `Result`: take the value out, give a default, or work on it without a `match`. They work in every program without an import.

```myla
import std.num as num

fun port(text: str) -> Result<int64, str> {
    return num.parse_int(text).ok_or(f"'{text}' is not a number")
}

fun main() {
    print(port("8080").unwrap_or(80))
    print(port("eighty").unwrap_or(80))
    let doubled = num.parse_int("21").map((n) => n * 2)
    print(doubled.expect("21 is a number"))
}
// output:
// 8080
// 80
// 42
```

What the types mean is on [[Language/Types#option-and-result]].

## Option

| Method | Gives |
| --- | --- |
| `o.unwrap_or(default: T) -> T` | the value, or `default` |
| `o.unwrap_or_else(f: () -> T) -> T` | the value, or the result of `f`, called only when needed |
| `o.expect(msg: str) -> T` | the value; `None` stops the program with `msg` |
| `o.is_some() -> bool`, `o.is_none() -> bool` | which one it is |
| `o.map(f: (T) -> U) -> Option<U>` | `Some(f(value))`; `None` stays `None` |
| `o.and_then(f: (T) -> Option<U>) -> Option<U>` | the next step that may give nothing either |
| `o.or_else(f: () -> Option<T>) -> Option<T>` | another try when there is nothing |
| `o.ok_or(err: E) -> Result<T, E>` | `Ok(value)`, or `Err(err)` |

## Result

| Method | Gives |
| --- | --- |
| `r.unwrap_or(default: T) -> T` | the value, or `default` |
| `r.expect(msg: str) -> T` | the value; an `Err` stops the program with `msg` |
| `r.is_ok() -> bool`, `r.is_err() -> bool` | which one it is |
| `r.map(f: (T) -> U) -> Result<U, E>` | `Ok(f(value))`; an `Err` stays |
| `r.map_err(f: (E) -> F) -> Result<T, F>` | an `Err` with another error; an `Ok` stays |
| `r.and_then(f: (T) -> Result<U, E>) -> Result<U, E>` | the next step that may fail |
| `r.ok() -> Option<T>`, `r.err() -> Option<E>` | the value, or the error, as an `Option` |

## Errors of different types

`?` doesn't convert errors. `map_err` turns one into the type your function returns:

```myla
import std.fs as fs

fun load(path: str) -> Result<str, str> {
    let text = fs.read_to_string(path).map_err((e) => f"{path}: {e}")?
    return Ok(text.trim())
}

fun main() {
    print(load("missing.txt").err().unwrap_or(""))
}
// output:
// missing.txt: not found (NotFound)
```

## Pitfalls

- **There is no `unwrap()`.** Use `expect("why it can't be missing")`, which says what went wrong.
- **`let r = Ok(8)`** doesn't say what the error type is: `let r: Result<int, str> = Ok(8)`.
- **`expect` is for what can't happen.** For input from outside, use `match` or `?`.

## See also

[[Language/Statements#if-let-while-let]], [[Language/Expressions-and-operators#the-question-mark-operator]], the lesson [[Tutorial/Missing-values-and-errors]].
