# std.checksum

A checksum is a short number computed from data, to notice whether the data was damaged on the way. This module has the ones that zip, gzip and PNG files contain.

```myla
import std.checksum as checksum

fun main() {
    print(f"{checksum.crc32("some data"):#x}")
    print(f"{checksum.crc32("some date"):#x}")
}
// output:
// 0xd9c2e91e
// 0xdeaf2d07
```

[TOC]

## Functions

Each takes a text; the one with `_bytes` takes a `[uint8]`.

| Function | Gives |
| --- | --- |
| `crc32(s: str) -> uint32`, `crc32_bytes(b)` | CRC-32: zip, gzip, PNG |
| `adler32(s: str) -> uint32`, `adler32_bytes(b)` | Adler-32: zlib |
| `fnv1a32(s: str) -> uint32`, `fnv1a32_bytes(b)`, `fnv1a64(s: str) -> uint64`, `fnv1a64_bytes(b)` | FNV-1a, a simple hash that is the same in every program and every run |

For data in pieces, pass the result so far to the `_update` form:

```myla
import std.checksum as checksum

fun main() {
    var crc = 0u32
    for piece in ["some ", "data"] { crc = checksum.crc32_update(crc, piece) }
    print(crc == checksum.crc32("some data"))
}
// output:
// true
```

| Function | Start with |
| --- | --- |
| `crc32_update(crc: uint32, s: str) -> uint32`, `crc32_update_bytes(crc, b)` | 0 |
| `adler32_update(adler: uint32, s: str) -> uint32`, `adler32_update_bytes(adler, b)` | 1 |

## Pitfalls

- **Not for security.** Someone can change data so that the checksum stays the same. Use [[Language/Standard-library/Digest]].
- **Different starts**: 0 for `crc32_update`, 1 for `adler32_update`.

## See also

[[Language/Standard-library/Digest]], [[Language/Standard-library/Hash]].
