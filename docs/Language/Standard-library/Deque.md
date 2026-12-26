# std.collections.deque

A list that is fast at both ends. Use it as a queue (first in, first out), for the last few values of a series, or whenever you would insert at the start of a list.

```myla
import std.collections.deque as deque
from std.collections.deque import Deque

fun main() {
    var waiting: Deque<str> = deque.new()
    waiting.push_back("Ada")
    waiting.push_back("Bob")
    waiting.push_front("Eve, urgent")
    while let Some(name) = waiting.pop_front() { print(name) }
}
// output:
// Eve, urgent
// Ada
// Bob
```

[TOC]

## Make one

| Function | Gives |
| --- | --- |
| `new<T>() -> Deque<T>` | an empty one |
| `of<T>(xs: [T]) -> Deque<T>` | one with the items of a list, the first at the front |
| `with_capacity<T>(n: int) -> Deque<T>` | an empty one with room for `n` items, a little faster when you know the number |

An empty deque doesn't know what it will hold. Say it: `var q: Deque<int> = deque.new()` or `deque.new<int>()`.

## Use it

| Method | Does |
| --- | --- |
| `push_back(v: T)`, `push_front(v: T)` | adds at the back, at the front |
| `pop_back() -> Option<T>`, `pop_front() -> Option<T>` | takes one out; `None` when empty |
| `back() -> Option<T>`, `front() -> Option<T>` | looks at it without taking it out |
| `get(i: int) -> Option<T>` | the item at a position, 0 at the front |
| `set(i: int, v: T)` | replaces the item there; a position that doesn't exist stops the program |
| `len() -> int`, `is_empty() -> bool` | how many; whether there are none |
| `iter() -> DequeIter<T>` | for a loop from front to back: `for x in q.iter()` |
| `items() -> [T]` | all items as a list |

The last three values of a series:

```myla
import std.collections.deque as deque
from std.collections.deque import Deque

fun main() {
    var recent: Deque<int> = deque.new()
    for value in [4, 8, 15, 16, 23] {
        recent.push_back(value)
        if recent.len() > 3 { let _ = recent.pop_front() }
    }
    for value in recent.iter() { print(value) }
}
// output:
// 15
// 16
// 23
```

## Pitfalls

- **`pop_front()` gives an `Option`**: `while let Some(x) = q.pop_front() { … }`.
- **`q[0]`** doesn't work: write `q.get(0)`, which gives an `Option`.
- **`xs.remove_at(0)` on a list** does the same job slowly.
- **`for x in q`**: write `for x in q.iter()`.

## See also

[[Language/Standard-library/List]], [[Language/Standard-library/Heap]], [[Language/Standard-library/Graph]].
