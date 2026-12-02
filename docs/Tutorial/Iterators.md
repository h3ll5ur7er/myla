# Iterators

Chapter 8 of the [[Tutorial]].

## An iterator of your own

```myla
struct Countdown {
    n: int,
}

impl Iterator<int> for Countdown {
    fun next(var self) -> Option<int> {
        if self.n == 0 { return None }
        self.n -= 1
        return Some(self.n + 1)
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

A type with an `impl Iterator<T>` (the prelude's trait: one method, `next(var self) -> Option<T>`) can be looped over. `for x in it` works on a copy of `it`, which keeps its own position. (A struct literal in a `for`, `if`, `while` or `match` head goes in parentheses: its `{` would otherwise open the body.)

## `std.iter`

```myla
import std.iter as iter

fun main() {
    let xs = [4, 7, 1, 8, 6]
    let total = xs.iter() |> iter.map((x: int) => x * 10) |> iter.filter((x: int) => x > 40) |> iter.sum(0)
    print(total)
    for (i, x) in xs.iter() |> iter.enumerate() |> iter.take(2) {
        print(f"{i}: {x}")
    }
    print(iter.range(1, 6) |> iter.fold(1, (acc: int, x: int) => acc * x))
}
// output:
// 210
// 0: 4
// 1: 7
// 120
```

`std.iter`'s functions take the iterator first and chain with `|>`: sources (`xs.iter()`, `iter.range`, `iter.repeat`), adapters (`map`, `filter`, `take`, `skip`, `enumerate`, `zip`, `chain`, `flat_map`) and consumers (`to_list`, `count`, `sum`, `fold`, `any`, `all`, `find`, `min`, `max`). Nothing runs until a consumer or a `for` asks for elements. A list's own methods (`xs.map`, `xs.filter`) build whole lists at once.

Next: [[Tutorial/Modules-tests-and-projects]].
