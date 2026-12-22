# std.cache

Two ways to remember results instead of computing them again:

- `Lru<K, V>` keeps a limited number of entries and forgets the one unused for the longest time.
- `Memo<K, V>` wraps a function and calls it once for each argument.

A key is anything that can be a map key.

```myla
import std.cache as cache
from std.cache import Lru, Memo

// The number of ways to climb `n` steps one or two at a time, as a step: the
// value of `n` once those of `n - 1` and `n - 2` are known, else the key it
// needs first.
fun ways(n: int, known: [int: int64]) -> Result<int64, int> {
    if n < 2 {
        return Ok(1)
    }
    let a = match known.get(n - 1) {
        Some(a) => a,
        None => { return Err(n - 1) },
    }
    let b = match known.get(n - 2) {
        Some(b) => b,
        None => { return Err(n - 2) },
    }
    return Ok(a + b)
}

fun main() {
    var c: Lru<str, int> = cache.new(2)
    c.put("a", 1)
    c.put("b", 2)
    print(c.get("a").unwrap_or(0))
    match c.put("c", 3) {
        Some((k, v)) => print(f"evicted {k}={v}")
        None => print("room")
    }
    print(c.keys().join(" "))
    print(c.contains("b"))

    var lengths: Memo<str, int> = cache.new_memo((s: str) => s.len())
    print(lengths.get("hello") + lengths.get("hello"))
    print(lengths.len())

    var w: Memo<int, int64> = cache.recursive(ways)
    print(w.get(80))
    print(w.len())
}
// output:
// 1
// evicted b=2
// c a
// false
// 10
// 1
// 37889062373143906
// 81
```

## `Lru<K, V>`

| Function | Result |
| --- | --- |
| `new<K: Eq + Hash, V>(capacity: int) -> Lru<K, V>` | An empty cache that holds at most `capacity` entries (none for a `capacity` below 1) |

| Method | Result |
| --- | --- |
| `c.get(k: K) -> Option<V>` | The value of `k`, if it has one, which makes it the most recently used. Needs a `var` place |
| `c.put(k: K, v: V) -> Option<(K, V)>` | Sets the value of `k` and makes it the most recently used. When `k` is new and the cache full, the least recently used entry makes room and is the result; else `None`. A cache of no capacity keeps nothing and gives `(k, v)` back. Needs a `var` place |
| `c.peek(k: K) -> Option<V>` | The value of `k` without making it the most recently used |
| `c.contains(k: K) -> bool` | Whether `k` has an entry; not a use |
| `c.remove(k: K) -> Option<V>` | Takes the entry of `k` out: its value, if it had one. Needs a `var` place |
| `c.clear()` | Takes every entry out; the capacity stays. Needs a `var` place |
| `c.len() -> int`, `c.is_empty() -> bool`, `c.capacity() -> int` | The number of entries; whether there are none; the most it holds |
| `c.keys() -> [K]`, `c.items() -> [(K, V)]` | The keys, the entries, the most recently used first |
| `c.iter() -> LruIter<K, V>` | An iterator over the entries in that order, without the list `items()` makes: `for (k, v) in c.iter()`, or a pipeline of [[Language/Standard-library/Iter | std.iter]]. Visiting isn't using: the order stays. It holds the cache as it was, and a copy keeps its own position |

`unlink` and `link_front`, methods of `Lru`, are the cache's own steps on its recency list; a program has no need of them.

## `Memo<K, V>`

| Function | Result |
| --- | --- |
| `new_memo<K: Eq + Hash, V>(f: (K) -> V) -> Memo<K, V>` | A memo of `f`: `get(k)` is `f(k)`, computed once |
| `recursive<K: Eq + Hash, V>(step: (K, [K: V]) -> Result<V, K>) -> Memo<K, V>` | A memo of a recursive function, given as a step (below) |

| Method | Result |
| --- | --- |
| `m.get(k: K) -> V` | The value of `k`: the one kept, else computed and kept, with the values it needs. Needs a `var` place |
| `m.peek(k: K) -> Option<V>`, `m.contains(k: K) -> bool` | The value kept for `k`, without computing it; whether one is kept |
| `m.set(k: K, v: V)` | Keeps `v` as the value of `k`. Needs a `var` place |
| `m.len() -> int`, `m.clear()` | The number of values kept; forgets them all |

The step can be written where it is given, as a block after the call holding a lambda whose parameters' types then come from `recursive`'s, once its type arguments are named (from a block alone they aren't inferred):

```myla
import std.cache as cache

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

A memo grows without bound; one that should forget is an `Lru` used the same way: `get`, and on `None` compute and `put`.

### Recursion without references

A recursive function would have to call the memo from inside itself, and a closure can't do that: it only has a copy of it. So the memo calls the function instead, one **step** at a time. `step(k, known)` gets the values computed so far. When everything it needs is in `known`, it returns `Ok(v)`; otherwise `Err(j)`, the key it needs first. The memo then computes `j` and asks again. The recursion can be a million deep without a stack overflow. Two keys that need each other stop the program: `a step needs a key that needs it (a cycle)`.

The other way is the one any Myla program has: the cache is the receiver of a `var self` method, which writes the caller's place, so a recursive call `self.at(n - 1)` leaves its values in the cache the outer call reads:

```myla
struct Ways {
    known: [int: int64],
}

impl Ways {
    fun at(var self, n: int) -> int64 {
        if n < 2 {
            return 1
        }
        if let Some(v) = self.known.get(n) {
            return v
        }
        let v = self.at(n - 1) + self.at(n - 2)
        self.known[n] = v
        return v
    }
}

fun main() {
    var w = Ways { known: [:] }
    print(w.at(80))
}
// output:
// 37889062373143906
```

It is twice as fast but is limited by the call stack.

## Pitfalls

- **`let c = cache.new(…)`**: even reading needs a `var`, because it counts as a use.
- **A closure can't use the memo it is in.** For a recursive function, use `cache.recursive` with a step, or a struct with a map.
- **A `Memo` never forgets.** For many different arguments, use an `Lru`.

## See also

[[Language/Standard-library/Map]], [[Language/Functions-and-closures#captures]].
