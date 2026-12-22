# std.heap

A heap gives you the smallest value first, however you put them in. Use it as a priority queue: the next event, the nearest place, the most urgent job.

- `Heap<T>` orders the values themselves: smallest first, or largest first when made with `max_new` or `max_of`.
- `KeyedHeap<T>` orders any values by a number you give with each.

```myla
import std.heap as heap
from std.heap import Heap, KeyedHeap

// The length of the shortest path from node 0 to each node, -1 where none.
fun shortest(edges: [[(int, int64)]]) -> [int64] {
    var dist: [int64] = []
    for i in 0..edges.len() {
        dist.push(-1)
    }
    var todo: KeyedHeap<int> = heap.keyed_new()
    todo.push(0, 0)
    while let Some(e) = todo.pop() {
        let (d, u) = e
        if dist[u] >= 0 {
            continue
        }
        dist[u] = d
        for edge in edges[u] {
            let (v, w) = edge
            if dist[v] < 0 {
                todo.push(d + w, v)
            }
        }
    }
    return dist
}

fun main() {
    var h: Heap<int> = heap.of([5, 1, 4])
    h.push(2)
    print(h.peek().unwrap_or(-1))
    print(h.pop().unwrap_or(-1))
    print(h.into_sorted().map((x) => f"{x}").join(" "))
    let top: Heap<int> = heap.max_of([5, 1, 4, 2])
    print(top.into_sorted().map((x) => f"{x}").join(" "))
    let edges = [[(1, 7i64), (2, 2i64)], [(3, 1i64)], [(1, 3i64)], [], []]
    print(shortest(edges).map((d) => f"{d}").join(" "))
}
// output:
// 1
// 1
// 2 4 5
// 5 4 2 1
// 0 5 2 6 -1
```

| Function | Result |
| --- | --- |
| `new<T: Ord>() -> Heap<T>` | An empty heap that gives the least value first |
| `max_new<T: Ord>() -> Heap<T>` | An empty heap that gives the greatest value first |
| `of<T: Ord>(xs: [T]) -> Heap<T>` | A heap of the elements of `xs`, least first, built in O(n) |
| `max_of<T: Ord>(xs: [T]) -> Heap<T>` | The same, greatest first |
| `keyed_new<T>() -> KeyedHeap<T>` | An empty keyed heap |

| Method of `Heap<T>` | Result |
| --- | --- |
| `h.push(x: T)` | Adds `x`, in O(log n). Needs a `var` place |
| `h.pop() -> Option<T>` | Takes the least element (the greatest, of a max-heap), in O(log n); `None` when the heap is empty. Needs a `var` place |
| `h.peek() -> Option<T>` | The element `pop` would take, left in place |
| `h.len() -> int`, `h.is_empty() -> bool` | The number of elements; whether there are none |
| `h.into_sorted() -> [T]` | The elements in the order `pop` gives them: ascending, or descending for a max-heap; a heapsort, in O(n log n) |
| `h.iter() -> HeapIter<T>` | An iterator over the elements in the order `pop` gives them, lazily: each step pops a copy of the heap, in O(log n), and `h` stays as it is |

| Method of `KeyedHeap<T>` | Result |
| --- | --- |
| `k.push(priority: int64, value: T)` | Adds `value` with its priority. Needs a `var` place |
| `k.pop() -> Option<(int64, T)>` | Takes a value of the least priority, with its priority. Needs a `var` place |
| `k.peek() -> Option<(int64, T)>` | The entry `pop` would take, left in place |
| `k.len() -> int`, `k.is_empty() -> bool` | The number of entries; whether there are none |

Values of equal priority, or equal values, come out in no set order. A keyed heap gives the least priority first; for the greatest, push `-priority`. `sift_down`, a method of `Heap`, is the heap's own step, which `pop` and `of` take; a program has no need of it.

A heap's element type comes from where it goes: an annotation (`var h: Heap<int> = heap.new()`), a field, a parameter or a return type. With nothing expected, `let h = heap.new()` is an error: write `heap.new<int>()` or annotate the binding. Expecting a `Heap<P>` of a type `P` without `Ord` is an error too. A struct can't carry a bound, so the bound is on the functions and on the methods' `impl`.

## Elements

A `Heap<T>` takes the integers, the floats, `char`, `str` (byte-wise) and any type that implements `Ord` (`fun cmp(self, other: Self) -> int`). A `KeyedHeap<T>` holds values of any type by a priority.

## A max-heap

`max_new` and `max_of` make a heap that gives the largest first. The values go in and come out as they are.

## Pitfalls

- **`pop()` gives an `Option`**: `while let Some(x) = h.pop() { … }`.
- **Your own type needs `impl Ord`**, or use a `KeyedHeap` with a number.
- **The largest priority first** in a keyed heap: push `-priority`.
- **Equal values** come out in no particular order.

## See also

[[Language/Standard-library/Btree]], [[Language/Standard-library/Graph]], [[Language/Methods-and-traits#operator-overloading]].
