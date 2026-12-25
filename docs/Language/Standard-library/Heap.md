# std.collections.heap

A heap gives you the smallest value first, however you put them in. Use it as a priority queue: the next event, the nearest place, the most urgent job.

```myla
import std.collections.heap as heap
from std.collections.heap import Heap

fun main() {
    var h: Heap<int> = heap.of([5, 1, 4])
    h.push(2)
    while let Some(x) = h.pop() { print(x) }
}
// output:
// 1
// 2
// 4
// 5
```

[TOC]

## Values in order

A `Heap<T>` compares the values themselves: numbers, `char`, `str`, or a type of yours with `impl Ord`.

| Function | Gives |
| --- | --- |
| `new<T: Ord>() -> Heap<T>`, `of<T: Ord>(xs: [T]) -> Heap<T>` | the smallest first: empty, or with the items of a list |
| `max_new<T: Ord>() -> Heap<T>`, `max_of<T: Ord>(xs: [T]) -> Heap<T>` | the largest first |

| Method | Does |
| --- | --- |
| `push(x: T)` | adds a value |
| `pop() -> Option<T>` | takes the first one out; `None` when empty |
| `peek() -> Option<T>` | looks at it without taking it out |
| `len() -> int`, `is_empty() -> bool` | how many; whether there are none |
| `iter() -> HeapIter<T>` | for a loop in order that leaves the heap as it is |
| `into_sorted() -> [T]` | all values as a list, in order |

## Anything, with a number

A `KeyedHeap<T>` holds values of any type. You give each a number, and the smallest number comes first:

```myla
import std.collections.heap as heap
from std.collections.heap import KeyedHeap

fun main() {
    var jobs: KeyedHeap<str> = heap.keyed_new()
    jobs.push(30, "water the plants")
    jobs.push(1, "put out the fire")
    jobs.push(20, "answer mail")
    while let Some((priority, job)) = jobs.pop() { print(f"{priority} {job}") }
}
// output:
// 1 put out the fire
// 20 answer mail
// 30 water the plants
```

| Function or method | Does |
| --- | --- |
| `keyed_new<T>() -> KeyedHeap<T>` | an empty one |
| `push(priority: int64, value: T)` | adds a value with its number |
| `pop() -> Option<(int64, T)>`, `peek() -> Option<(int64, T)>` | takes out, or looks at, the first number and its value |
| `len() -> int`, `is_empty() -> bool` | how many; whether there are none |

For the largest number first, push `-priority`.

## Pitfalls

- **`pop()` gives an `Option`**: `while let Some(x) = h.pop() { … }`.
- **An empty heap needs its type**: `var h: Heap<int> = heap.new()`.
- **Your own type needs `impl Ord`**, or use a `KeyedHeap` with a number.
- **Equal values** come out in no particular order.

## See also

[[Language/Standard-library/Btree]], [[Language/Standard-library/Graph]], [[Language/Methods-and-traits#operator-overloading]].
