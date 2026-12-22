# std.map

Methods for maps: reading safely, updating, going through the entries. They work on every map in every program, without an import. Only the function `counts` needs one.

```myla
from std.map import counts

fun main() {
    var stock = ["pears": 4, "figs": 0]
    print(stock.get_or("kiwis", 0))
    stock.update("pears", 0, (n) => n - 1)
    for (fruit, n) in stock.items() { print(f"{fruit}: {n}") }

    let letters = counts("banana".chars())
    print(letters['a'])
}
// output:
// 0
// pears: 3
// figs: 0
// 3
```

The built-in `m[k]`, `len`, `contains`, `keys` and `remove` are on [[Language/Collections-and-strings#maps]]. A map gives its entries in the order in which the keys were first added.

| Method | Does |
| --- | --- |
| `m.get(k: K) -> Option<V>` | the value of `k`, or `None` |
| `m.get_or(k: K, default: V) -> V` | the value of `k`, or `default` |
| `m.update(k: K, default: V, f: (V) -> V)` | replaces the value by `f` of it; a missing key starts from `default` |
| `m.values() -> [V]` | the values |
| `m.items() -> [(K, V)]` | the entries as pairs |
| `m.iter() -> ListIter<(K, V)>` | an iterator over the pairs, for [[Language/Standard-library/Iter]] |
| `m.merge(other: [K: V])` | adds all entries of `other`; its values win |
| `counts(xs: [T]) -> [T: int]` | how often each element of a list occurs |

`update` and `merge` need a `var`.

## Pitfalls

- **`m[k]` of a missing key** stops the program. Use `get` or `get_or`.
- **`m.get_or(k, [])` gives a copy.** Pushing to it doesn't change the map; use `m.update(k, [], (xs) => xs + …)`, or read, change, and store again.
- **To sort a map by key**, sort `m.keys()`, or use a `SortedMap` from [[Language/Standard-library/Btree]].

## See also

[[Language/Standard-library/Set]], [[Language/Standard-library/Cache]], the lesson [[Tutorial/Maps-and-sets]].
