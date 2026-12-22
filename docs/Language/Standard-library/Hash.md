# std.hash

What turns a value into a hash, the number by which maps and sets find their keys. You need this page to write `impl Hash` for a type of your own; usually `#derive(Eq, Hash)` is enough ([[Language/Methods-and-traits#derived-traits]]).

The type `Hasher` and the trait `Hash` are there without an import. The functions `hash.new()` and `hash.wyhash(…)` need `import std.hash as hash`.

```myla
import std.hash as hash

struct Point {
    x: int,
    y: int,
}

fun point_hash(p: Point) -> uint64 {
    return hash.new().add_i32(p.x).add_i32(p.y).finish()
}

fun main() {
    var h = hash.new()
    h = h.add_str("apple")
    h = h.add_u8(3)
    print(h == hash.new().add_str("apple").add_u8(3))
    print(point_hash(Point { x: 1, y: 2 }) == point_hash(Point { x: 2, y: 1 }))
    print(f"{hash.wyhash("abc", 2):#x}")
}
// output:
// true
// false
// 0x32dd92e4b2915153
```

`wyhash` takes a `str`, and its `_bytes` form a `[uint8]`; the two give the same result for the same bytes.

| Function | Result |
| --- | --- |
| `new() -> Hasher` | A new hasher |
| `with_seed(seed: uint64) -> Hasher` | A hasher whose results differ from one starting number to another |
| `wyhash(s: str, seed: uint64) -> uint64`, `wyhash_bytes(b: [uint8], seed: uint64) -> uint64` | The hash of a text or of bytes at once |

## The Hash trait

```myla
import std.hash as hash

#derive(Eq, Hash)
struct Point {
    x: int,
    y: int,
}

fun digest<T: Hash>(x: T) -> uint64 {
    return hash.new().add(x).finish()
}

fun main() {
    print(digest(Point { x: 1, y: 2 }) == hash.new().add_i32(1).add_i32(2).finish())
    print(digest((1, 2)) == digest(Point { x: 1, y: 2 }))
    print(digest([1, 2]) == digest([1, 2]) && digest([1, 2]) != digest([2, 1]))
}
// output:
// true
// true
// true
```

`trait Hash { fun hash(self, h: Hasher) -> Hasher }` and `struct Hasher { state: uint64 }` are in the prelude; this module gives `Hasher` its methods, among them `add<T: Hash>(x) -> Hasher`, which is `x.hash(h)` and is what a `Hash` impl calls for each field: `h.add(self.x).add(self.y)`. So `Hasher` is a name of every module, and `hash.Hasher` isn't one ([[Language/Methods-and-traits#hash]] has the trait, `#derive(Hash)` and the rules).

| Type | Its `hash(h)` |
| --- | --- |
| the integers | `h.add_i8(x)` … `h.add_u64(x)`: the value widened to 64 bits |
| `char`, `bool` | `h.add_char(x)`, `h.add_bool(x)` |
| `str` | `h.add_str(x)` |
| `[T]`, `T: Hash` | its length as a `uint64`, then each element's `hash`, so `([1], [2, 3])` and `([1, 2], [3])` differ |
| a tuple of `Hash` elements | each element's `hash` in turn (the language's own, as no impl can name a tuple) |
| `#derive(Hash)` | its fields in order; an enum's variant index as a `uint64`, then its payload |

A float is `Hash`: it adds the bits of its value as a float64, `-0.0` as `0.0`, which it equals; hashing a NaN panics with `cannot hash NaN`, and a map with a float key calls that `hash` (natively too) for exactly that check and fold. A map operation finds a NaN key first, itself or in a tuple's or a derived struct's member, and reports `cannot hash NaN` at its key in the program, interpreted and natively alike; std.map's `get`, `get_or`, `update` and `counts`, and std.set's `of`, `insert`, `remove` and `contains` report it at their call (`#track_caller`). A NaN inside a list or an enum key, and `x.hash(h)` that a program calls, panic in std.hash's `hash`.

## The Hasher

A `Hasher` is a value. Myla has no `var` parameters, so each `add` takes the hasher and gives back a new one: `h = h.add_u64(x)`, or a chain, `hash.new().add_u64(a).add_str(s).finish()`. A hasher can be finished, added to and finished again.

| Method | Adds |
| --- | --- |
| `add_u64(x: uint64) -> Hasher` | A 64-bit word. The other integer adds widen to it |
| `add_u8`, `add_u16`, `add_u32`, `add_i8`, `add_i16`, `add_i32`, `add_i64` | The integer widened to 64 bits, a signed one sign-extended, so `add_u8(255)` is `add_u64(255)` and `add_i8(-1)` is `add_i64(-1)` |
| `add_bool(x)`, `add_char(x)` | 1 or 0; the code point |
| `add_str(s)`, `add_bytes(b)` | The bytes and their length |
| `finish() -> uint64` | The hash of what was added |

Equal values added in the same order give equal hashes. A different order gives a different hash, and so does the same text split differently between strings: the length of each string goes into its hash, so `add_str("ab").add_str("c")` isn't `add_str("a").add_str("bc")`. An integer type isn't added, only the value: `add_u8(1)` and `add_u64(1)` are equal. A `Hash` impl that adds a type's fields in order is right as long as equal values add equal fields. Floats have no `add`: a hand-written impl may add `math.to_bits(x)`.

## Pitfalls

- **Equal values must hash equally.** If your `Eq` ignores something, your `Hash` must ignore it too.
- **`h.add(x)` gives a new hasher.** Chain the calls or keep the result: `h = h.add(x)`.
- **Don't store hashes** in files that others read later: they aren't meant to stay the same between versions. Use [[Language/Standard-library/Digest]] or [[Language/Standard-library/Checksum]].
- **NaN can't be hashed**: `cannot hash NaN`.

## See also

[[Language/Methods-and-traits#hash]], [[Language/Collections-and-strings#keys]].
