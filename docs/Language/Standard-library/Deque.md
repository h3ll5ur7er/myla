# std.deque

A list that is fast at both ends. Use it as a queue (first in, first out: `push_back`, `pop_front`), for the last few values of a series, or whenever you would insert at the start of a list.

```myla
import std.deque as deque
from std.deque import Deque

// The order in which a breadth-first search from 0 reaches the nodes.
fun bfs(edges: [[int]]) -> [int] {
    var seen: [bool] = []
    for i in 0..edges.len() {
        seen.push(false)
    }
    var order: [int] = []
    var todo: Deque<int> = deque.new()
    todo.push_back(0)
    seen[0] = true
    while let Some(u) = todo.pop_front() {
        order.push(u)
        for v in edges[u] {
            if !seen[v] {
                seen[v] = true
                todo.push_back(v)
            }
        }
    }
    return order
}

fun main() {
    print(bfs([[1, 2], [3], [3, 4], [], [0]]).map((u) => f"{u}").join(" "))
    var d: Deque<str> = deque.of(["b", "c"])
    d.push_front("a")
    d.push_back("d")
    d.set(1, "B")
    print(d.get(1).unwrap_or("-"))
    print(d.get(9).unwrap_or("-"))
    print(f"{d.items().join(",")} {d.len()}")
    print(d.pop_back().unwrap_or("-"))
    print(d.front().unwrap_or("-"))
}
// output:
// 0 1 2 3 4
// B
// -
// a,B,c,d 4
// d
// a
```

| Function | Result |
| --- | --- |
| `new<T>() -> Deque<T>` | An empty deque |
| `with_capacity<T>(n: int) -> Deque<T>` | An empty deque whose first push makes room for `n` elements, so that it doesn't grow again before it holds more. A negative `n` or one past 2^30 (1073741824, the most elements a deque holds) is a runtime error naming it |
| `of<T>(xs: [T]) -> Deque<T>` | The elements of `xs`, `xs[0]` at the front |

| Method | Result |
| --- | --- |
| `d.push_back(v: T)`, `d.push_front(v: T)` | Adds `v` at the back, at the front. Needs a `var` place |
| `d.pop_back() -> Option<T>`, `d.pop_front() -> Option<T>` | Takes the element at the back, at the front; `None` when the deque is empty. Needs a `var` place |
| `d.back() -> Option<T>`, `d.front() -> Option<T>` | The element at the back, at the front, left in place |
| `d.get(i: int) -> Option<T>` | The element `i` places from the front (0 is the front); `None` for an `i` out of bounds |
| `d.set(i: int, v: T)` | Sets the element `i` places from the front to `v`. An `i` out of bounds is a failure, as it is for a list. Needs a `var` place |
| `d.len() -> int`, `d.is_empty() -> bool` | The number of elements; whether there are none |
| `d.items() -> [T]` | The elements, front to back |
| `d.iter() -> DequeIter<T>` | An iterator over the elements, front to back |

A deque's element type comes from where it goes: an annotation (`var q: Deque<int> = deque.new()`), a field, a parameter or a return type. With nothing expected, `let d = deque.new()` is an error: write `deque.new<int>()` or annotate the binding. `for x in d.iter()` visits the elements front to back without making a list, and `d.iter()` starts a pipeline of [[Language/Standard-library/Iter]]; the iterator holds the deque as it was when `iter()` was called, and a copy of it keeps its own position. A deque holds at most 2^30 elements, the most slots a power of two in an `int` gives: a push past them is a runtime error. `grow`, a method of `Deque`, is the deque's own step, which a push takes when every slot is taken; a program has no need of it.

## Pitfalls

- **`pop_front()` gives an `Option`**: `while let Some(x) = q.pop_front() { … }`.
- **`q[0]`** doesn't work: write `q.get(0)`, which gives an `Option`.
- **`xs.remove_at(0)` on a list** does the same job slowly.

## See also

[[Language/Standard-library/List]], [[Language/Standard-library/Heap]], [[Language/Standard-library/Graph]].
