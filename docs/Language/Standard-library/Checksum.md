# std.checksum

Short numbers computed from data, to notice whether it was damaged on the way: CRC-32 and Adler-32, as zip, gzip and PNG use them, and FNV-1a, a simple hash.

```myla
import std.checksum as checksum

fun main() {
    print(f"{checksum.fnv1a64("foobar"):#x}")
    let crc = checksum.crc32_update(checksum.crc32("1234"), "56789")
    print(f"{crc:#x} {checksum.adler32("Wikipedia"):#x}")
}
// output:
// 0x85944171f73967e8
// 0xcbf43926 0x11e60398
```

Every function takes a `str`, and its `_bytes` form a `[uint8]`; the two give the same result for the same bytes.

| Function | Result |
| --- | --- |
| `fnv1a32(s) -> uint32`, `fnv1a32_bytes(b)` | FNV-1a, 32 bits |
| `fnv1a64(s) -> uint64`, `fnv1a64_bytes(b)` | FNV-1a, 64 bits |
| `crc32(s) -> uint32`, `crc32_bytes(b)` | CRC-32 as zlib, gzip, PNG and zip compute it |
| `crc32_update(crc: uint32, s) -> uint32`, `crc32_update_bytes(crc, b)` | The CRC of more bytes: start from 0, and `crc32_update(crc32(a), b)` is `crc32(a + b)` |
| `adler32(s) -> uint32`, `adler32_bytes(b)` | Adler-32 as zlib computes it (RFC 1950) |
| `adler32_update(adler: uint32, s) -> uint32`, `adler32_update_bytes(adler, b)` | Start from 1, not 0; `adler32_update(adler32(a), b)` is `adler32(a + b)` |

## Pitfalls

- **Not for security.** Someone can change data so that the checksum stays the same. Use [[Language/Standard-library/Digest]].
- **Different starts**: the first `crc` for `crc32_update` is 0, the first `adler` for `adler32_update` is 1.

## See also

[[Language/Standard-library/Digest]], [[Language/Standard-library/Hash]].
