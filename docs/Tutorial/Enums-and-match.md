# Enums and match

Chapter 4 of the [[Tutorial]].

## Enums with data

```myla
enum Shape {
    Circle(float),
    Rect(float, float),
    Dot,
}

fun area(s: Shape) -> float {
    return match s {
        Circle(r) => 3.0 * r * r
        Rect(w, h) => w * h
        Dot => 0.0
    }
}

fun main() {
    let shapes = [Shape.Circle(1.0), Shape.Rect(2.0, 3.5), Shape.Dot]
    var total = 0.0
    for s in shapes {
        total += area(s)
    }
    print(total)
}
// output:
// 10
```

- A variant may carry values. It is built with a dot, `Shape.Circle(1.0)`, and taken apart in a `match` arm, `Circle(r)`.
- A `match` must cover every variant: add one to the enum and the checker shows each `match` that forgot it.
- Variants are separated by commas, as fields are.

## `Option`: a value or none

```myla
fun find_even(xs: [int]) -> Option<int> {
    for x in xs {
        if x % 2 == 0 { return Some(x) }
    }
    return None
}

fun main() {
    match find_even([3, 5, 8, 9]) {
        Some(x) => print(f"found {x}"),
        None => print("none"),
    }
    if let Some(x) = find_even([1, 3]) {
        print(x)
    } else {
        print("no even number")
    }
    print(find_even([7]).unwrap_or(-1))
}
// output:
// found 8
// no even number
// -1
```

Where another language returns `null`, Myla returns an `Option<T>`: `Some(value)` or `None`, and the type says the caller must look. `if let` handles one case, `unwrap_or` gives a default.

## `Result` and `?`: errors as values

```myla
enum ParseError {
    Empty,
    NotADigit(char),
}

fun digit_sum(s: str) -> Result<int, ParseError> {
    if s.len() == 0 { return Err(ParseError.Empty) }
    var sum = 0
    for c in s {
        if c < '0' || c > '9' { return Err(ParseError.NotADigit(c)) }
        sum += c - '0'
    }
    return Ok(sum)
}

fun twice(s: str) -> Result<int, ParseError> {
    let n = digit_sum(s)?
    return Ok(2 * n)
}

fun main() {
    for s in ["123", "", "4x"] {
        match twice(s) {
            Ok(n) => print(n),
            Err(Empty) => print("empty"),
            Err(NotADigit(c)) => print(f"not a digit: {c}"),
        }
    }
}
// output:
// 12
// empty
// not a digit: x
```

A function that can fail returns a `Result<T, E>`. `?` after a call hands an `Err` straight back to the caller and unwraps an `Ok`; there are no exceptions. A `panic("…")` is for what can't happen: it ends the program.

Next: [[Tutorial/Collections-and-text]].
