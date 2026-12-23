# Iterators

Lesson 16 of the [[Tutorial]].

An iterator hands out values one after the other, when they are asked for. A list needs all its values at once; an iterator can work through a million without storing them, or stop after the first that fits.

## Chaining steps

The library module `std.iter` works on iterators. `xs.iter()` turns a list into one:

```myla
import std.iter as iter

fun main() {
    let xs = [4, 7, 1, 8, 6]
    let sum = xs.iter()
        |> iter.filter((x) => x > 4)
        |> iter.map((x) => x * 10)
        |> iter.sum(0)
    print(sum)
}
// output:
// 210
```

Read it from top to bottom: take the elements, keep those over 4, multiply by 10, add up. `|>` hands each result to the next step ([[Tutorial/Functions-as-values]]). `iter.sum(0)` starts at 0.

Nothing happens until the last step asks for values. Then one value at a time runs through the whole chain, without lists in between.

## Useful steps

```myla
import std.iter as iter

fun main() {
    let names = ["Ann", "Bob", "Cem"]
    for (i, name) in names.iter() |> iter.enumerate() {
        print(f"{i + 1}. {name}")
    }

    let points = [12, 7, 9]
    for (name, p) in names.iter() |> iter.zip(points.iter()) {
        print(f"{name}: {p}")
    }

    let square = iter.range(1, 1000000)
        |> iter.map((n) => n * n)
        |> iter.find((s) => s > 50)
    print(square.unwrap_or(0))
}
// output:
// 1. Ann
// 2. Bob
// 3. Cem
// Ann: 12
// Bob: 7
// Cem: 9
// 64
```

- `enumerate` adds the position to each value.
- `zip` pairs up two iterators.
- `iter.range(a, b)` gives the numbers from `a` to `b - 1`.
- `find` gives the first value that fits, as an `Option`, and stops there: it looked at 8 numbers, not at a million.

| Kind | Functions |
| --- | --- |
| Start | `xs.iter()`, `iter.range(a, b)`, `iter.repeat(v)` |
| In between | `map`, `filter`, `take(n)`, `skip(n)`, `take_while`, `skip_while`, `enumerate`, `zip`, `chain`, `flat_map` |
| End | `to_list`, `count`, `sum(zero)`, `fold`, `any`, `all`, `find`, `min`, `max`, or a `for` loop |

## An iterator of your own

A type is an iterator when it implements the trait `Iterator<T>`. It has one method, `next`, which gives `Some(value)` each time and `None` at the end:

```myla
struct Countdown {
    n: int,
}

impl Iterator<int> for Countdown {
    fun next(var self) -> Option<int> {
        if self.n == 0 { return None }
        let value = self.n
        self.n -= 1
        return Some(value)
    }
}

fun main() {
    for x in (Countdown { n: 3 }) {
        print(x)
    }
}
// output:
// 3
// 2
// 1
```

`for` calls `next` until it gives `None`. All functions of `std.iter` work with it too.

The parentheses around `Countdown { n: 3 }` are needed because the `{` would otherwise be taken for the start of the loop's block.

## List method or iterator?

`xs.map(f)` and `xs.filter(f)` give a new list at once. They are the simplest choice for small steps on a list. Use `std.iter` when you chain many steps, when the data is big, or when you may stop early.

## Try it

1. Add up the first 10 numbers that are divisible by 7, starting from 1.
2. Print the lines of `"a\nb\nc"` with their numbers.

<details><summary>Solution</summary>

```myla
import std.iter as iter

fun main() {
    print(iter.range(1, 1000) |> iter.filter((n) => n % 7 == 0) |> iter.take(10) |> iter.sum(0))
    for (i, line) in "a\nb\nc".lines().iter() |> iter.enumerate() {
        print(f"{i + 1}: {line}")
    }
}
// output:
// 385
// 1: a
// 2: b
// 3: c
```

</details>

## Common mistakes

- **`xs.iter().map(f)`**: iterators have no such methods. Write `xs.iter() |> iter.map(f)`.
- **Forgetting the end**: a chain without a last step does nothing. Add `to_list()`, `count()`, or a `for`.
- **Only a `next` method**: ``it needs 'impl Iterator<T> for Countdown'``.

## Summary

- An iterator gives values on demand; `std.iter` chains steps with `|>`.
- `for` accepts any iterator.
- `impl Iterator<T>` with `next` makes your own.

## Look it up

[[Language/Standard-library/Iter]], [[Language/Methods-and-traits#iterators]].

Next: [[Tutorial/Modules-and-packages]].
