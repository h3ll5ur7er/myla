# Decisions

Lesson 6 of the [[Tutorial]].

So far every line ran. With `if`, a program does one thing or another, depending on a condition.

## `if`

```myla
fun main() {
    let age = 20
    if age >= 18 {
        print("You may vote.")
    }
    print("Done.")
}
// output:
// You may vote.
// Done.
```

The condition is an expression that gives `true` or `false`. When it is `true`, the block in `{ }` runs; otherwise it is skipped. Change `age` to 16 and only `Done.` is left.

## `else`

```myla
fun main() {
    let temperature = 12
    if temperature > 25 {
        print("hot")
    } else if temperature > 15 {
        print("pleasant")
    } else {
        print("cool")
    }
}
// output:
// cool
```

Myla tries the conditions from top to bottom and runs the first block that fits. `else` takes everything that is left. You can have as many `else if` as you need.

Combine conditions with `&&` (and), `||` (or) and `!` (not):

```myla
fun main() {
    let day = "Sunday"
    let raining = false
    if (day == "Saturday" || day == "Sunday") && !raining {
        print("Let's go out!")
    }
}
// output:
// Let's go out!
```

## `if` as a value

An `if` with an `else` can give a value, which you can store:

```myla
fun main() {
    let apples = 1
    let word = if apples == 1 { "apple" } else { "apples" }
    print(f"{apples} {word}")
}
// output:
// 1 apple
```

## `match`: one value, many cases

When you compare one value with several others, `match` is easier to read than a chain of `else if`:

```myla
fun main() {
    let day = 6
    let name = match day {
        1 => "Monday"
        2 => "Tuesday"
        3 | 4 | 5 => "midweek"
        6 | 7 => "weekend"
        _ => "no such day"
    }
    print(name)
}
// output:
// weekend
```

- Each line is `value => result`. The first that fits is taken.
- `|` means "or".
- `_` fits everything. A number can be anything, so Myla insists on it: without the last line you get `non-exhaustive match on 'int32': add a '_' arm`.

`match` can do much more; you will see in lesson 12.

## Try it

1. For `let n = 15`, print `even` or `odd`. (Remember `%`.)
2. Write a price check: children under 6 are free, up to 17 they pay 5, adults pay 9, and from 65 on 7. Print the price for an `age`.

<details><summary>Solution</summary>

```myla
fun main() {
    let n = 15
    if n % 2 == 0 {
        print("even")
    } else {
        print("odd")
    }

    let age = 70
    let price = if age < 6 {
        0
    } else if age < 18 {
        5
    } else if age < 65 {
        9
    } else {
        7
    }
    print(price)
}
// output:
// odd
// 7
```

</details>

## Common mistakes

- **`if n = 5`**: comparing takes two equal signs, `==`.
- **`if n { … }`**: `if condition must be 'bool', found 'int32'`. Say what you ask: `if n != 0`.
- **`if a > 1 and b > 1`**: `expected '{', found 'and'`. Write `&&`.
- **`if 0 < n < 10`**: ask two questions: `0 < n && n < 10`.
- **The order**: with `age > 0` tested before `age > 65`, the second is never reached.

## Summary

- `if condition { … } else { … }` picks a block; `else if` adds cases.
- With `else`, an `if` can give a value.
- `match` compares one value with many; `_` takes the rest.

## Look it up

[[Language/Statements#if-else]], [[Language/Structs-enums-and-match#match]], [[Language/Expressions-and-operators]].

Next: [[Tutorial/Loops]].
