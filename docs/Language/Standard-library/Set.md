# std.set

A set holds values without duplicates and answers at once whether it has one. Use it to remember what you have seen, or to compare groups.

```myla
import std.set as set

fun main() {
    var seen = set.new<str>()
    for w in ["to", "be", "or", "not", "to", "be"] {
        if !seen.insert(w) { print(f"again: {w}") }
    }
    print(seen.len())

    let a = set.of([1, 2, 3])
    let b = set.of([2, 3, 4])
    print(a.intersection(b).items().map((x) => f"{x}").join(" "))
}
// output:
// again: to
// again: be
// 4
// 2 3
```

A set keeps the order in which its values were inserted.

| Function | Gives |
| --- | --- |
| `set.new<T>() -> Set<T>` | an empty set |
| `set.of(xs: [T]) -> Set<T>` | a set of the list's elements |

| Method | Does |
| --- | --- |
| `s.insert(x: T) -> bool` | adds `x`; `false` when it was there already |
| `s.remove(x: T) -> bool` | removes `x`; `false` when it wasn't there |
| `s.contains(x: T) -> bool` | whether `x` is in it |
| `s.len() -> int`, `s.is_empty() -> bool` | its size |
| `s.items() -> [T]` | the values as a list |
| `s.iter() -> ListIter<T>` | an iterator: `for x in s.iter()` |
| `s.union(other) -> Set<T>` | the values in either |
| `s.intersection(other) -> Set<T>` | the values in both |
| `s.difference(other) -> Set<T>` | the values of `s` that aren't in `other` |
| `s.is_subset(other) -> bool` | whether `other` has all values of `s` |

`==` compares two sets whatever their order. The values must be able to be map keys ([[Language/Collections-and-strings#keys]]). Changing a set needs a `var`.

## Pitfalls

- **`let s = set.new()`**: `cannot infer type parameter(s) T`. Write `set.new<int>()`.
- **`for x in s`** doesn't work: write `for x in s.iter()`.
- **The type is written `set.Set<int>`**, or `Set<int>` after `from std.set import Set`.
- **A set can't be in another set** or be a map key.

## See also

[[Language/Standard-library/Map]], [[Language/Standard-library/Btree]] for a sorted set, [[Language/Standard-library/Bitset]] for small numbers, the lesson [[Tutorial/Maps-and-sets]].
