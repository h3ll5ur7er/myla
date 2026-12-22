# Missing values and errors

Lesson 13 of the [[Tutorial]].

Searching can find nothing. Text can turn out not to be a number. A file can be missing. In Myla a function says in its type that this can happen, so you can't forget it. Two enums from the library do the work: `Option` and `Result`.

## `Option`: a value or nothing

```myla
fun find(names: [str], wanted: str) -> Option<int> {
    for i in 0..names.len() {
        if names[i] == wanted { return Some(i) }
    }
    return None
}

fun main() {
    let names = ["Ann", "Bob", "Cem"]
    match find(names, "Bob") {
        Some(i) => print(f"at position {i}")
        None => print("not found")
    }
    match find(names, "Zoe") {
        Some(i) => print(f"at position {i}")
        None => print("not found")
    }
}
// output:
// at position 1
// not found
```

`Option<int>` means "maybe an `int`". It is an enum with two variants: `Some(value)` and `None`. (`<int>` says what is inside.) Because the result isn't a plain number, you have to look before you can use it.

## Shorter ways to look

```myla
fun main() {
    let ages = ["Ann": 31]

    // a default for None
    print(ages.get("Bob").unwrap_or(0))

    // only when there is something
    if let Some(age) = ages.get("Ann") {
        print(f"Ann is {age}")
    }
}
// output:
// 0
// Ann is 31
```

- `m.get(key)` gives an `Option`.
- `unwrap_or(d)` takes the value out, or `d` when there is none.
- `if let Some(age) = …` runs its block when there is a value, and names it. It may have an `else`.

`let … else` is for the case where you can't go on without the value:

```myla
fun birthday(ages: [str: int], name: str) -> str {
    let Some(age) = ages.get(name) else {
        return f"I don't know {name}"
    }
    return f"{name} turns {age + 1}"
}

fun main() {
    print(birthday(["Ann": 31], "Ann"))
    print(birthday(["Ann": 31], "Bob"))
}
// output:
// Ann turns 32
// I don't know Bob
```

## `Result`: a value or an error

`None` doesn't say why. When there is something to explain, use a `Result`: `Ok(value)` or `Err(error)`.

```myla
fun check_age(age: int) -> Result<int, str> {
    if age < 0 { return Err("an age can't be negative") }
    if age > 150 { return Err(f"nobody is {age} years old") }
    return Ok(age)
}

fun main() {
    for age in [30, -5, 200] {
        match check_age(age) {
            Ok(a) => print(f"{a} is fine")
            Err(why) => print(f"error: {why}")
        }
    }
}
// output:
// 30 is fine
// error: an age can't be negative
// error: nobody is 200 years old
```

`Result<int, str>` means "an `int`, or a `str` that says what went wrong". The error can be any type. An enum is a good choice when the caller should react differently to different errors.

## Passing an error on: `?`

Often a function can't deal with an error itself and hands it to its caller. A `?` after the call does that:

```myla
import std.num as num

fun read_number(text: str) -> Result<int64, str> {
    return num.parse_int(text).ok_or(f"'{text}' is not a number")
}

fun add(a: str, b: str) -> Result<int64, str> {
    let x = read_number(a)?
    let y = read_number(b)?
    return Ok(x + y)
}

fun main() {
    match add("2", "40") {
        Ok(sum) => print(sum)
        Err(why) => print(why)
    }
    match add("2", "forty") {
        Ok(sum) => print(sum)
        Err(why) => print(why)
    }
}
// output:
// 42
// 'forty' is not a number
```

`read_number(a)?` takes the value out of an `Ok`. For an `Err`, the function `add` ends right there and returns that error. So the lines of `add` read as if nothing could go wrong.

(`ok_or(e)` turns an `Option` into a `Result`: `None` becomes `Err(e)`.)

`?` works on an `Option` too, in a function that returns an `Option`.

## Mistakes in the program: `panic`

Some things must never happen. If they do, the program itself is wrong, and it is best to stop:

```myla
fun percent(part: int, whole: int) -> int {
    assert(whole > 0, "the whole must be positive")
    return part * 100 / whole
}

fun main() {
    print(percent(1, 4))
}
// output:
// 25
```

`assert(condition, message)` stops the program when the condition is `false`; `panic(message)` stops it always. Nothing can catch that. Use them for mistakes in the program, and a `Result` for things that can happen to a correct program.

## Try it

Write `parse_score(text: str) -> Result<int64, str>` that accepts numbers from 0 to 100 and explains what is wrong with anything else. Try it on `"85"`, `"120"` and `"abc"`.

<details><summary>Solution</summary>

```myla
import std.num as num

fun parse_score(text: str) -> Result<int64, str> {
    let n = num.parse_int(text).ok_or(f"'{text}' is not a number")?
    if n < 0 || n > 100 {
        return Err(f"{n} is not between 0 and 100")
    }
    return Ok(n)
}

fun main() {
    for text in ["85", "120", "abc"] {
        match parse_score(text) {
            Ok(n) => print(f"score {n}")
            Err(why) => print(why)
        }
    }
}
// output:
// score 85
// 120 is not between 0 and 100
// 'abc' is not a number
```

</details>

## Common mistakes

- **Using an `Option` as its value**: `operator '+' is not defined for 'Option<int32>'`. Take the value out first.
- **`x.unwrap()`** from other languages doesn't exist. Write `unwrap_or(…)`, `match`, `if let`, or `expect("why it is there")`, which panics on `None`.
- **`?` in `main`**: `'?' on an Option requires the enclosing function to return an Option`. Use `match` in `main`.
- **Ignoring a `Result`**: Myla warns, `this 'Result' is dropped: an error would go unnoticed`.
- **`null`** doesn't exist. Use `Option`.

## Summary

- `Option<T>` is `Some(value)` or `None`; `Result<T, E>` is `Ok(value)` or `Err(error)`.
- `match`, `if let`, `let … else` and `unwrap_or` get at the value.
- `?` passes an error to the caller.
- `assert` and `panic` stop the program.

## Look it up

[[Language/Types#option-and-result]], [[Language/Standard-library/Option]], [[Language/Expressions-and-operators#the-question-mark-operator]], [[Language/Statements#let-else]].

Next: [[Tutorial/Generics-and-traits]].
