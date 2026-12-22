# Functions

Lesson 8 of the [[Tutorial]].

A function is a piece of code with a name. You write it once and call it wherever you need it. Functions keep programs short, and good names make them read like a description of what they do. You have used functions from the start: `main` is one, `print` is another.

## Writing and calling one

```myla
fun greet() {
    print("Hello!")
    print("Nice to see you.")
}

fun main() {
    greet()
    greet()
}
// output:
// Hello!
// Nice to see you.
// Hello!
// Nice to see you.
```

`fun greet() { … }` describes the function; nothing happens yet. `greet()` calls it: the program jumps into the function, runs it, and comes back.

The order in the file doesn't matter. `greet` could stand below `main`.

## Parameters: giving values in

```myla
fun greet(name: str, times: int) {
    for i in 0..times {
        print(f"Hello, {name}!")
    }
}

fun main() {
    greet("Ada", 1)
    greet("Grace", 2)
}
// output:
// Hello, Ada!
// Hello, Grace!
// Hello, Grace!
```

`name` and `times` are parameters: names for what the caller hands over. Each needs its type. In the call, the values stand in the same order.

## `return`: giving a value back

```myla
fun area(width: int, height: int) -> int {
    return width * height
}

fun main() {
    let kitchen = area(3, 4)
    let hall = area(2, 6)
    print(kitchen + hall)
    print(area(5, 5))
}
// output:
// 24
// 25
```

`-> int` says that the function gives back an `int`; `return` does it and ends the function. A call can then stand anywhere a number can.

`return` can also leave early:

```myla
fun shipping(total: int) -> int {
    if total >= 50 {
        return 0
    }
    return 5
}

fun main() {
    print(shipping(80))
    print(shipping(20))
}
// output:
// 0
// 5
```

Every way through the function must end in a `return`. Leave out the last one and Myla says `function 'shipping' may finish without returning a 'int32'`.

## Default values

A parameter can have a default, for when the caller doesn't say:

```myla
fun box(text: str, frame: str = "*", width: int = 1) -> str {
    let edge = frame.repeat(width)
    return f"{edge} {text} {edge}"
}

fun main() {
    print(box("sale"))
    print(box("sale", "#"))
    print(box("sale", width: 3))
}
// output:
// * sale *
// # sale #
// *** sale ***
```

In the last call the argument is named, `width: 3`, so that `frame` can be left out.

## Parameters are copies

A function works with its own copy. It can't change the caller's variable, and it can't change a parameter either:

```myla
fun next_even(n: int) -> int {
    var m = n
    if m % 2 == 1 {
        m += 1
    }
    return m
}

fun main() {
    let start = 7
    print(next_even(start))
    print(start)
}
// output:
// 8
// 7
```

To work on a parameter, copy it into a `var` first, as `m` here. To hand back a result, return it.

## A function that calls itself

This is called recursion. It fits problems that contain a smaller version of themselves: the factorial of 4 is 4 times the factorial of 3.

```myla
fun factorial(n: int) -> int {
    if n <= 1 {
        return 1
    }
    return n * factorial(n - 1)
}

fun main() {
    print(factorial(5))
}
// output:
// 120
```

There must be a case that doesn't call itself, here `n <= 1`. Otherwise the program ends with `stack overflow`.

## Try it

1. Write `max(a: int, b: int) -> int`, which gives the larger number. Use it to find the largest of three numbers.
2. Write `is_prime(n: int) -> bool`: `true` when only 1 and `n` itself divide `n`. Print all primes below 30.

<details><summary>Solution</summary>

```myla
fun max(a: int, b: int) -> int {
    return if a > b { a } else { b }
}

fun is_prime(n: int) -> bool {
    if n < 2 { return false }
    for d in 2..n {
        if n % d == 0 { return false }
    }
    return true
}

fun main() {
    print(max(max(3, 9), 5))
    var line = ""
    for n in 0..30 {
        if is_prime(n) { line += f"{n} " }
    }
    print(line.trim())
}
// output:
// 9
// 2 3 5 7 11 13 17 19 23 29
```

</details>

## Common mistakes

- **No `return`**: in `fun double(n: int) -> int { n * 2 }` the result is lost. Write `return n * 2`.
- **`fun f(x)`**: `expected ':', found ')'`. Write the type: `x: int`.
- **Too few or too many values**: `function 'area' expects 2 argument(s), got 1`.
- **`area` without parentheses** doesn't call the function.
- **Printing instead of returning**: a function that prints its result can't be used in a calculation.

## Summary

- `fun name(parameter: type) -> type { … }` describes a function, `name(value)` calls it.
- `return` gives a value back and ends the function.
- Parameters are copies and can have defaults.

## Look it up

[[Language/Functions-and-closures]], [[Language/Statements#return]].

Next: [[Tutorial/Lists]].
