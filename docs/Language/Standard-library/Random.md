# std.random

Random numbers, shuffling, choosing. A generator started with a seed gives the same numbers in every run, which is what tests and games with levels want; one started by the system gives new ones.

```myla
import std.random as random

fun main() {
    var r = random.seeded(42)
    print(r.int_in(1, 7))                       // a die
    print(r.float() < 1.0)
    print(r.shuffled(["a", "b", "c", "d"]).len())
    print(r.choice(["red", "green", "blue"]).is_some())

    var fresh = random.from_os()
    let x = fresh.int_in(0, 100)
    print(x >= 0 && x < 100)
}
// output:
// 1
// true
// 4
// true
// true
```

| Function | Gives |
| --- | --- |
| `random.seeded(seed: uint64) -> Rng` | a generator that always gives the same numbers for the same seed |
| `random.from_os() -> Rng` | a generator that gives others in every run |

| Method | Gives |
| --- | --- |
| `r.int_in(lo: int, hi: int) -> int` | a number from `lo` up to, not including, `hi` |
| `r.int64_in(lo: int64, hi: int64) -> int64` | the same for `int64` |
| `r.float() -> float` | a number from 0.0 up to, not including, 1.0 |
| `r.boolean() -> bool` | heads or tails |
| `r.choice(xs: [T]) -> Option<T>` | one element; `None` for an empty list |
| `r.shuffled(xs: [T]) -> [T]` | the elements in a random order |
| `r.below(n: uint64) -> uint64` | a number below `n` |
| `r.next_u64() -> uint64`, `r.next_u32() -> uint32` | raw random bits |

## Passing a generator on

A generator is a value: each call moves it on. A function that gets one as a parameter works with a copy, and the caller's stays where it was, so both get the same numbers. Keep the generator in a struct and draw in its methods:

```myla
import std.random as random
from std.random import Rng

struct Game {
    dice: Rng,
    score: int,
}

impl Game {
    fun roll(var self) {
        self.score += self.dice.int_in(1, 7)
    }
}

fun main() {
    var g = Game { dice: random.seeded(7), score: 0 }
    g.roll()
    g.roll()
    print(g.score >= 2 && g.score <= 12)
}
// output:
// true
```

## Pitfalls

- **`let r = random.seeded(1)`**: drawing needs a `var`.
- **`int_in(1, 6)`** never gives 6. A die is `int_in(1, 7)`.
- **An empty range**, `int_in(5, 5)`, stops the program.
- **Not for passwords or keys**: the numbers can be predicted.

## See also

[[Language/Standard-library/Uuid]], the lesson [[Tutorial/Standard-library-tour]].
