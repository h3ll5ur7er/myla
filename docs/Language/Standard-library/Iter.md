# std.iter

Work through values one at a time: keep some, change them, combine two sources, stop early. Nothing is stored in between, so this suits long or endless sources. For a few steps on a list, its own methods ([[Language/Standard-library/List]]) are simpler.

```myla
import std.iter as iter

fun main() {
    let xs = [5, 3, 8, 1, 9, 2]
    let sum = xs.iter()
        |> iter.filter((x) => x > 2)
        |> iter.map((x) => x * 10)
        |> iter.sum(0)
    print(sum)

    for (i, x) in xs.iter() |> iter.enumerate() |> iter.take(2) {
        print(f"{i}: {x}")
    }
}
// output:
// 250
// 0: 5
// 1: 3
```

A chain has a source, steps, and an end. The steps run only when the end, or a `for` loop, asks for values. `|>` passes the iterator on as the first argument.

[TOC]

## Sources

| Source | Gives |
| --- | --- |
| `xs.iter()`, `m.iter()` | the elements of a list; the `(key, value)` pairs of a map |
| `s.iter()` of a set, deque, heap, sorted map or sorted set | its elements |
| `iter.range(start: int, end: int)` | `start` up to, not including, `end` |
| `iter.repeat(v)` | `v` again and again, without end |
| `iter.from_fn(state, step)` | what `step(state)` gives: `Some((value, next_state))`, or `None` to end |
| your own type with `impl Iterator<T>` | see [[Language/Methods-and-traits#iterators]] |

```myla
import std.iter as iter

fun main() {
    let powers = iter.from_fn(1, (p) => Some((p, p * 2)))
    for p in powers |> iter.take_while((p) => p < 50) { print(p) }
}
// output:
// 1
// 2
// 4
// 8
// 16
// 32
```

For the characters of a text, start from `s.chars().iter()`.

## Steps

| Function | Gives |
| --- | --- |
| `map(it, f)` | `f` of each value |
| `filter(it, test)` | the values that pass |
| `take(it, n)`, `skip(it, n)` | the first `n` values; the values after them |
| `take_while(it, test)` | the values up to the first that fails |
| `skip_while(it, test)` | the values from the first that fails on |
| `enumerate(it)` | pairs of position and value, from 0 |
| `zip(a, b)` | pairs of one value from each, until one ends |
| `chain(a, b)` | the values of `a`, then those of `b` |
| `flat_map(it, f)` | the values of all iterators that `f` gives |

## Ends

| Function | Gives |
| --- | --- |
| `to_list(it) -> [T]` | the values as a list |
| `count(it) -> int` | how many there are |
| `sum(it, zero) -> T` | the sum, beginning with `zero` |
| `fold(it, start, f) -> A` | all combined: `f(so_far, value)` |
| `any(it, test)`, `all(it, test)` | whether one passes, whether all do; stops as soon as it is clear |
| `find(it, test) -> Option<T>` | the first that passes |
| `min(it)`, `max(it) -> Option<T>` | the smallest and largest; `None` when there are no values |

## Returning a chain

A function that returns a chain must name its type, which shows its steps from the outside in. Often it is simpler to return a list.

```myla fragment
fun evens(n: int) -> iter.Filter<iter.Range, int> {
    return iter.range(0, n) |> iter.filter((x) => x % 2 == 0)
}
```

The types are `Range`, `Repeat`, `FromFn`, `Map`, `Filter`, `Take`, `Skip`, `TakeWhile`, `SkipWhile`, `Enumerate`, `Zip`, `Chain` and `FlatMap`.

## Pitfalls

- **`xs |> iter.map(f)`**: `'[int32]' is not an Iterator: write 'xs.iter()'`.
- **`xs.iter().map(f)`**: iterators have no methods for this. Use `|> iter.map(f)`.
- **A chain without an end** does nothing.
- **An endless source with `to_list`, `count` or `sum`** never finishes. Put `take` or `take_while` in front.
- **An iterator is a value.** Two loops over the same variable both start from the beginning.
- **Interpreted programs** (`myla interp`, `myla test`) run long chains much more slowly than a loop. Built programs don't have this problem.

## See also

[[Language/Standard-library/List]], [[Language/Statements#loops]], the lesson [[Tutorial/Iterators]].
