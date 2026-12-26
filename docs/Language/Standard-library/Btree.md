# std.collections.btree

A map and a set that keep their keys sorted. Use them when you need the smallest or largest key, the next key after a value, or all keys in a range: appointments by time, scores, prices. If you only look up single keys, an ordinary map is faster.

```myla
import std.collections.btree as btree
from std.collections.btree import SortedMap

fun main() {
    var events: SortedMap<int, str> = btree.new()
    let _ = events.insert(1300, "lunch")
    let _ = events.insert(930, "standup")
    let _ = events.insert(1600, "retro")
    for (time, name) in events.iter() { print(f"{time} {name}") }
    if let Some((time, name)) = events.ceiling(1215) { print(f"next: {name}") }
}
// output:
// 930 standup
// 1300 lunch
// 1600 retro
// next: lunch
```

[TOC]

## Sorted map

| Function | Gives |
| --- | --- |
| `new<K: Ord, V>() -> SortedMap<K, V>` | an empty map |
| `of<K: Ord, V>(pairs: [(K, V)]) -> SortedMap<K, V>` | a map of the pairs; for a key that comes twice, the last value |

| Method | Does |
| --- | --- |
| `insert(k: K, v: V) -> Option<V>` | sets the value of a key; gives the old value if there was one |
| `get(k: K) -> Option<V>` | the value of a key |
| `contains(k: K) -> bool` | whether the key is there |
| `remove(k: K) -> Option<V>` | takes a key out; gives its value |
| `len() -> int`, `is_empty() -> bool` | how many keys; whether there are none |
| `iter() -> SortedMapIter<K, V>` | for a loop in the order of the keys |
| `keys() -> [K]`, `values() -> [V]`, `items() -> [(K, V)]` | the same as lists |

The reason to use it, finding keys by their order:

| Method | Gives |
| --- | --- |
| `first() -> Option<(K, V)>`, `last() -> Option<(K, V)>` | the smallest key, the largest key, with its value |
| `pop_first() -> Option<(K, V)>`, `pop_last() -> Option<(K, V)>` | the same, taken out |
| `ceiling(k: K) -> Option<(K, V)>` | the first key that is `k` or larger |
| `floor(k: K) -> Option<(K, V)>` | the last key that is `k` or smaller |
| `range(lo: K, hi: K) -> [(K, V)]` | the keys from `lo` up to, but without, `hi` |

## Sorted set

A set holds each value once, in order:

```myla
import std.collections.btree as btree
from std.collections.btree import SortedSet

fun main() {
    let mine: SortedSet<str> = btree.set_of(["pear", "fig", "apple", "fig"])
    let yours: SortedSet<str> = btree.set_of(["fig", "kiwi"])
    print(mine.items().join(" "))
    print(mine.union(yours).items().join(" "))
    print(mine.difference(yours).items().join(" "))
}
// output:
// apple fig pear
// apple fig kiwi pear
// apple pear
```

| Function | Gives |
| --- | --- |
| `set_new<T: Ord>() -> SortedSet<T>` | an empty set |
| `set_of<T: Ord>(xs: [T]) -> SortedSet<T>` | the set of a list's items |

| Method | Does |
| --- | --- |
| `insert(x: T) -> bool`, `remove(x: T) -> bool` | adds, takes out; `true` if that changed the set |
| `contains(x: T) -> bool`, `len() -> int`, `is_empty() -> bool` | whether it is there; how many; whether there are none |
| `first()`, `last()`, `pop_first()`, `pop_last()`, `floor(x)`, `ceiling(x)` | as for the map, each an `Option<T>` |
| `range(lo: T, hi: T) -> [T]` | the values from `lo` up to, but without, `hi` |
| `iter() -> SortedSetIter<T>`, `items() -> [T]` | all values in order, for a loop or as a list |
| `union(other: SortedSet<T>) -> SortedSet<T>` | what is in one or the other |
| `intersection(other: SortedSet<T>) -> SortedSet<T>` | what is in both |
| `difference(other: SortedSet<T>) -> SortedSet<T>` | what is only in the first |
| `is_subset(other: SortedSet<T>) -> bool` | whether all of it is in the other |

## Keys of your own type

Numbers, `char` and `str` work as keys. For your own type, write `impl Ord` with a `cmp` that says which is smaller. Two values for which `cmp` gives 0 are the same key.

## Pitfalls

- **An empty map needs its type**: `var m: SortedMap<str, int> = btree.new()`.
- **`m[k]`** doesn't work: write `m.get(k)`.
- **`range(lo, hi)` leaves out `hi`.**
- **`for x in m`**: write `for (k, v) in m.iter()`.
- **Texts are compared by their bytes**: `Z` comes before `a`.
- **NaN** has no place in an order: don't use it as a key.

## See also

[[Language/Standard-library/Map]], [[Language/Standard-library/Set]], [[Language/Standard-library/Heap]].
