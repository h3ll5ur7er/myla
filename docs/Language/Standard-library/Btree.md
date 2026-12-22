# std.btree

A map and a set that keep their keys sorted. Use them when you need the smallest or largest key, the next key after a value, or all keys in a range: appointments by time, scores, prices. If you only look up single keys, an ordinary map is faster.

```myla
import std.btree as btree
from std.btree import SortedMap, SortedSet

fun main() {
    var events: SortedMap<int, str> = btree.new()
    events.insert(930, "standup")
    events.insert(1300, "lunch")
    events.insert(1100, "review")
    events.insert(1600, "retro")
    print(events.keys().map((t) => f"{t}").join(" "))
    // The event under way at 12:15, and the next one
    print(events.floor(1215).map((e) => e.1).unwrap_or("-"))
    print(events.ceiling(1215).map((e) => e.1).unwrap_or("-"))
    print(events.range(1000, 1400).map((e) => e.1).join(", "))
    print(events.pop_first().map((e) => e.1).unwrap_or("-"))
    print(events.len())
    let a: SortedSet<str> = btree.set_of(["pear", "fig", "apple", "fig"])
    let b: SortedSet<str> = btree.set_of(["fig", "kiwi"])
    print(a.items().join(" "))
    print(a.union(b).items().join(" "))
    print(a.difference(b).items().join(" "))
}
// output:
// 930 1100 1300 1600
// review
// lunch
// review, lunch
// standup
// 3
// apple fig pear
// apple fig kiwi pear
// apple pear
```

| Function | Result |
| --- | --- |
| `new<K: Ord, V>() -> SortedMap<K, V>` | An empty sorted map |
| `of<K: Ord, V>(pairs: [(K, V)]) -> SortedMap<K, V>` | The map of the pairs; of a key given twice, the later value |
| `set_new<T: Ord>() -> SortedSet<T>` | An empty sorted set |
| `set_of<T: Ord>(xs: [T]) -> SortedSet<T>` | The set of the elements of `xs` |

| Method of `SortedMap<K, V>` | Result |
| --- | --- |
| `m.insert(k: K, v: V) -> Option<V>` | Sets `k` to `v`, in O(log n); the value `k` had, if it was there. Needs a `var` place |
| `m.get(k: K) -> Option<V>` | The value of `k`, in O(log n) |
| `m.contains(k: K) -> bool` | Whether `k` is there |
| `m.remove(k: K) -> Option<V>` | Removes `k`, in O(log n); the value it had. Needs a `var` place |
| `m.len() -> int`, `m.is_empty() -> bool` | The number of keys; whether there are none |
| `m.first() -> Option<(K, V)>`, `m.last() -> Option<(K, V)>` | The least key and its value; the greatest |
| `m.floor(k: K) -> Option<(K, V)>` | The greatest key not greater than `k`, and its value |
| `m.ceiling(k: K) -> Option<(K, V)>` | The least key not less than `k`, and its value |
| `m.range(lo: K, hi: K) -> [(K, V)]` | The keys from `lo` up to but not including `hi`, with their values, in order; none when `hi` isn't greater than `lo`. O(log n) and then the keys found |
| `m.keys() -> [K]`, `m.values() -> [V]`, `m.items() -> [(K, V)]` | The keys in order, the values in their keys' order, both together |
| `m.iter() -> SortedMapIter<K, V>` | An iterator over the keys with their values, in order |
| `m.pop_first() -> Option<(K, V)>`, `m.pop_last() -> Option<(K, V)>` | Takes the least key and its value; the greatest. Need a `var` place |

| Method of `SortedSet<T>` | Result |
| --- | --- |
| `s.insert(x: T) -> bool` | Adds `x`; true if it wasn't there. Needs a `var` place |
| `s.remove(x: T) -> bool` | Removes `x`; true if it was there. Needs a `var` place |
| `s.contains(x: T) -> bool` | Whether `x` is in the set |
| `s.len() -> int`, `s.is_empty() -> bool` | The number of elements; whether there are none |
| `s.first() -> Option<T>`, `s.last() -> Option<T>` | The least element; the greatest |
| `s.floor(x: T) -> Option<T>`, `s.ceiling(x: T) -> Option<T>` | The greatest element not greater than `x`; the least not less than `x` |
| `s.range(lo: T, hi: T) -> [T]` | The elements from `lo` up to but not including `hi`, in order |
| `s.items() -> [T]` | The elements, in order |
| `s.iter() -> SortedSetIter<T>` | An iterator over the elements, in order |
| `s.pop_first() -> Option<T>`, `s.pop_last() -> Option<T>` | Takes the least element; the greatest. Need a `var` place |
| `s.union(other) -> SortedSet<T>` | The elements of either, in O(n + m) |
| `s.intersection(other) -> SortedSet<T>` | The elements of both, in O(n + m) |
| `s.difference(other) -> SortedSet<T>` | The elements of `s` that `other` hasn't, in O(n + m) |
| `s.is_subset(other) -> bool` | Whether every element of `s` is in `other` |

A range is half-open, as Myla's ranges are: `m.range(10, 20)` holds 10 and not 20. `iter()` starts a pipeline of [[Language/Standard-library/Iter]]; the iterator holds the tree as it was when `iter()` was called, and a copy of it keeps its own position.

## Keys

A key is of any type that is `Ord`: the integers, the floats, `char`, `str` (byte by byte), and a type with an `impl Ord` of its own (`fun cmp(self, other: Self) -> int`). Two keys are the same key when neither is less than the other, so a type's own `cmp` decides it: a `cmp` that returns 0 for two different values makes them one key, and `insert` replaces the value (the key stays the first one inserted). A float NaN is neither less nor greater than anything, so don't use it as a key.

## Making one

A map's types come from where it goes: an annotation (`var m: SortedMap<str, int> = btree.new()`), a field, a parameter or a return type. With nothing expected, `let m = btree.new()` is an error: annotate the binding. `of` and `set_of` take their types from their list, unless it is `[]`. A sorted map or set is a value: a copy changes on its own.

## Pitfalls

- **Your own key type needs `impl Ord`.**
- **`m[k]`** doesn't work: write `m.get(k)`.
- **`range(lo, hi)` leaves out `hi`.**
- **`for x in m`**: write `for (k, v) in m.iter()`.

## See also

[[Language/Standard-library/Map]], [[Language/Standard-library/Set]], [[Language/Standard-library/Heap]].
