# std.collections.cache

Remember results instead of computing or loading them again:

- `Lru<K, V>` keeps a limited number of entries and forgets the one unused for the longest time.
- `Memo<K, V>` wraps a function and calls it once for each argument.

```myla
import std.collections.cache as cache
from std.collections.cache import Memo

fun slow_square(n: int) -> int {
    print(f"computing {n}")
    return n * n
}

fun main() {
    var squares: Memo<int, int> = cache.new_memo(slow_square)
    print(squares.get(12))
    print(squares.get(12))
}
// output:
// computing 12
// 144
// 144
```

A key is anything that can be a map key.

[TOC]

## A limited cache: `Lru`

```myla
import std.collections.cache as cache
from std.collections.cache import Lru

fun main() {
    var pages: Lru<str, str> = cache.new(2)
    pages.put("a", "page A")
    pages.put("b", "page B")
    print(pages.get("a").unwrap_or("not there"))
    pages.put("c", "page C")            // no room: "b" was unused for longest
    print(pages.get("b").unwrap_or("not there"))
}
// output:
// page A
// not there
```

`new<K, V>(capacity: int) -> Lru<K, V>` makes an empty cache for at most `capacity` entries.

| Method | Does |
| --- | --- |
| `get(k: K) -> Option<V>` | the value; the entry counts as used now |
| `put(k: K, v: V) -> Option<(K, V)>` | adds or replaces a value; gives the entry that had to go |
| `peek(k: K) -> Option<V>`, `contains(k: K) -> bool` | looks without counting as used |
| `remove(k: K) -> Option<V>`, `clear()` | takes one entry out; all of them |
| `len() -> int`, `is_empty() -> bool`, `capacity() -> int` | how many entries; whether there are none; how many fit |
| `iter() -> LruIter<K, V>` | for a loop, the entry used last first: `for (k, v) in c.iter()` |
| `keys() -> [K]`, `items() -> [(K, V)]` | the same as lists |

## A function with memory: `Memo`

`new_memo<K, V>(f: (K) -> V) -> Memo<K, V>` wraps a function.

| Method | Does |
| --- | --- |
| `get(k: K) -> V` | the result, computed the first time |
| `peek(k: K) -> Option<V>`, `contains(k: K) -> bool` | the result if it is known, without computing it |
| `set(k: K, v: V)` | stores a result you know |
| `len() -> int`, `clear()` | how many results are known; forgets them |

### Recursive functions

Many functions call themselves with smaller arguments and compute the same things over and over. With `recursive`, each is computed once.

The function you give gets the argument and a map of the results known so far. If a result it needs is missing, it returns `Err(argument)`; the memo computes that one and asks again:

```myla
import std.collections.cache as cache

fun main() {
    var fib = cache.recursive<int, int64>() { (n, known) => {
        if n < 2 { return Ok(n as int64) }
        let Some(a) = known.get(n - 1) else { return Err(n - 1) }
        let Some(b) = known.get(n - 2) else { return Err(n - 2) }
        return Ok(a + b)
    } }
    print(fib.get(90))
}
// output:
// 2880067194370816120
```

`recursive<K, V>(step: (K, [K: V]) -> Result<V, K>) -> Memo<K, V>` works for any depth. The types can also stand at the function's parameters: `cache.recursive() { (n: int, known: [int: int64]) => … }`. If two arguments need each other, the program stops: `a step needs a key that needs it (a cycle)`.

If the depth is at most some thousands, a struct with a map is simpler and faster:

```myla
struct Fib { known: [int: int64] }

impl Fib {
    fun at(var self, n: int) -> int64 {
        if n < 2 { return n as int64 }
        if let Some(v) = self.known.get(n) { return v }
        let v = self.at(n - 1) + self.at(n - 2)
        self.known[n] = v
        return v
    }
}

fun main() {
    var fib = Fib { known: [:] }
    print(fib.at(90))
}
// output:
// 2880067194370816120
```

## Pitfalls

- **`let c = cache.new(…)`**: even reading needs a `var`, because it counts as a use.
- **A closure can't use the memo it is in.** For a recursive function, use `cache.recursive` or a struct with a map.
- **A `Memo` never forgets.** For many different arguments, use an `Lru`.
- **Only for functions that always give the same result.** A function that reads a file or the clock would be asked only once.

## See also

[[Language/Standard-library/Map]], [[Language/Functions-and-closures#captures]].
