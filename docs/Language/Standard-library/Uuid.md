# std.uuid

A UUID is an identifier that is unique without asking anybody, such as `017f22e2-79b0-7cc3-98c4-dc0c0c07398f`.

```myla
import std.uuid as uuid

fun main() {
    let id = uuid.v4()
    print(id.to_str().len())
    match uuid.parse("017F22E2-79B0-7CC3-98C4-DC0C0C07398F") {
        Ok(u) => print(f"{u} has version {u.version()}")
        Err(e) => print(e)
    }
}
// output:
// 36
// 017f22e2-79b0-7cc3-98c4-dc0c0c07398f has version 7
```

[TOC]

## Make one

| Function | Gives |
| --- | --- |
| `v7() -> Uuid` | one that contains the time: later ones sort after earlier ones. Good for records in a database |
| `v4() -> Uuid` | a completely random one, which doesn't tell when it was made |
| `nil() -> Uuid`, `max() -> Uuid` | all zeros, all `f`: as markers for "none" or "the last" |

In a test, you want the same identifiers in every run. A `Generator` takes its random numbers from you:

```myla
import std.random as random
import std.uuid as uuid

fun main() {
    var g = uuid.generator(random.seeded(1))
    print(g.v4())
    print(g.v7(1645557742000).unix_ms().unwrap_or(0))
}
// output:
// b3f2af6d-0fc7-40c5-853b-559647364cea
// 1645557742000
```

| Function or method | Gives |
| --- | --- |
| `generator(rng: Rng) -> Generator` | a generator with this source of random numbers ([[Language/Standard-library/Random]]) |
| `g.v4() -> Uuid` | the next random one |
| `g.v7(unix_ms: int64) -> Uuid` | one for this time, in milliseconds since 1970 |

## Read and use

| Function or method | Gives |
| --- | --- |
| `parse(s: str) -> Result<Uuid, UuidError>` | the UUID in a text |
| `from_bytes(b: [uint8]) -> Result<Uuid, UuidError>` | the UUID of 16 bytes |
| `to_str() -> str` | its text; `print(u)` and `f"{u}"` write the same |
| `bytes() -> [uint8]` | its 16 bytes |
| `version() -> int` | 4, 7, or another number for one from elsewhere |
| `unix_ms() -> Option<int64>` | the time in a version 7, in milliseconds since 1970 |
| `cmp(other: Uuid) -> int` | -1, 0 or 1: its order, the same as that of the texts |

A `Uuid` can be compared, sorted, and used as a map key. It is stored in two numbers, `hi` and `lo`.

A `UuidError` is `Length(n)` (the text has `n` characters instead of 36), `Syntax(at)` (a wrong character at this position) or `ByteLength(n)` (not 16 bytes). `message()` says it in words.

## Pitfalls

- **`g.v7(…)`** of a generator needs the time from you. `uuid.v7()` takes it from the clock.
- **`parse` accepts only the usual form** with hyphens: no braces, no `urn:uuid:`.
- **`let g = uuid.generator(…)`**: drawing needs a `var`.

## See also

[[Language/Standard-library/Random]], [[Language/Standard-library/Time]].
