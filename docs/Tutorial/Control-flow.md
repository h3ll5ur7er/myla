# Control flow

Chapter 2 of the [[Tutorial]].

## `if`

```myla
fun sign(n: int) -> str {
    if n < 0 {
        return "negative"
    } else if n == 0 {
        return "zero"
    }
    return "positive"
}

fun main() {
    print(sign(-3))
    let n = 7
    let parity = if n % 2 == 0 { "even" } else { "odd" }
    print(f"{n} is {parity}")
}
// output:
// negative
// 7 is odd
```

The condition needs no parentheses, the braces are always there. Used as a value, an `if` must have an `else`, and each branch gives one value.

## Loops

```myla
fun main() {
    var total = 0
    for i in 0..5 {
        total += i
    }
    print(total)

    var n = 27
    var steps = 0
    while n != 1 {
        n = if n % 2 == 0 { n / 2 } else { 3 * n + 1 }
        steps += 1
    }
    print(steps)

    for word in ["one", "two", "three"] {
        if word == "two" { continue }
        print(word)
    }
}
// output:
// 10
// 111
// one
// three
```

- `for` walks a range (`0..5` is 0 to 4: the end is left out) or anything with elements: a list, a string's characters, a map's keys, an iterator ([[Tutorial/Iterators]]).
- `while cond { … }` repeats while the condition holds; `while true { … }` with a `break` is the endless loop.
- `break` and `continue` work on the innermost loop.

## `match` on values

```myla
fun describe(n: int) -> str {
    return match n {
        0 => "nothing"
        1 | 2 => "a few"
        _ => "many"
    }
}

fun main() {
    for n in [0, 2, 9] {
        print(describe(n))
    }
}
// output:
// nothing
// a few
// many
```

A `match` tries its arms in order and must cover every value: here `_` takes the rest. Its real strength is on enums, in [[Tutorial/Enums-and-match]].

Next: [[Tutorial/Structs-and-methods]].
