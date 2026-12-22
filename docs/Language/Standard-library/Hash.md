# std.hash

A hash is a number computed from a value, by which maps and sets find their keys. Usually you never see it: `#derive(Eq, Hash)` above a type makes it usable as a key.

```myla
#derive(Eq, Hash)
struct Point { x: int, y: int }

fun main() {
    var names: [Point: str] = [:]
    names[Point { x: 1, y: 2 }] = "home"
    print(names[Point { x: 1, y: 2 }])
}
// output:
// home
```

You need this page only when some fields must not count.

[TOC]

## Your own `Hash`

Here two names are equal if they differ only in capitals, so they must have the same hash too:

```myla
struct Name { text: str }

impl Eq for Name {
    fun eq(self, other: Name) -> bool {
        return self.text.to_lower() == other.text.to_lower()
    }
}

impl Hash for Name {
    fun hash(self, h: Hasher) -> Hasher {
        return h.add(self.text.to_lower())
    }
}

fun main() {
    var ages: [Name: int] = [:]
    ages[Name { text: "Ada" }] = 36
    print(ages[Name { text: "ADA" }])
}
// output:
// 36
```

`hash` gets a `Hasher`, adds what counts, and returns the new one. For several parts, chain the calls: `h.add(self.x).add(self.y)`.

`Hash` and `Hasher` are there without an import.

## Compute a hash yourself

```myla
import std.hash as hash

fun main() {
    let a = hash.new().add("apple").add(3).finish()
    let b = hash.new().add("apple").add(3).finish()
    let c = hash.new().add(3).add("apple").finish()
    print(a == b)
    print(a == c)
}
// output:
// true
// false
```

| Function | Gives |
| --- | --- |
| `new() -> Hasher` | an empty hasher |
| `with_seed(seed: uint64) -> Hasher` | one that gives other hashes for each `seed` |
| `wyhash(s: str, seed: uint64) -> uint64`, `wyhash_bytes(b: [uint8], seed: uint64) -> uint64` | the hash of a text or of bytes in one call |

| Method of `Hasher` | Adds |
| --- | --- |
| `add<T: Hash>(x: T) -> Hasher` | any value that has a hash |
| `add_u8`, `add_u16`, `add_u32`, `add_u64`, `add_i8`, `add_i16`, `add_i32`, `add_i64`, `add_bool`, `add_char`, `add_str` | a value of this type; `add` does the same |
| `add_bytes(b: [uint8]) -> Hasher` | bytes |
| `finish() -> uint64` | nothing: it gives the hash |

What has a hash: whole numbers, floats, `bool`, `char`, `str`, and lists and tuples of such values. The type of a whole number doesn't matter: `3` as an `int` and as a `uint8` have the same hash.

## Pitfalls

- **Equal values must hash equally.** If your `Eq` ignores something, your `Hash` must ignore it too.
- **`h.add(x)` gives a new hasher.** Chain the calls or keep the result: `h = h.add(x)`.
- **Don't store hashes** in files that others read later: they aren't meant to stay the same between versions. Use [[Language/Standard-library/Digest]] or [[Language/Standard-library/Checksum]].
- **NaN can't be hashed**: `cannot hash NaN`.

## See also

[[Language/Methods-and-traits#hash]], [[Language/Collections-and-strings#keys]].
