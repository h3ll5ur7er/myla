# std.digest

A digest is a short fingerprint of data: the same data always gives the same one, and other data practically never does. Use SHA-256 to check that a download is complete, to compare files, or to name content.

```myla
import std.digest as digest

fun main() {
    print(digest.sha256_hex("abc"))
    print(digest.sha256("abc".bytes()).len())
}
// output:
// ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad
// 32
```

[TOC]

## Which one?

| Of a text, as hexadecimal text | Of bytes, as bytes | Length | Use it |
| --- | --- | --- | --- |
| `sha256_hex(s: str) -> str` | `sha256(data: [uint8]) -> [uint8]` | 32 bytes | the usual choice |
| `sha512_hex(s)` | `sha512(data)` | 64 bytes | when something asks for it |
| `sha384_hex(s)`, `sha224_hex(s)` | `sha384(data)`, `sha224(data)` | 48, 28 bytes | when something asks for it |
| `sha1_hex(s)` | `sha1(data)` | 20 bytes | not secure; old formats only |
| `md5_hex(s)` | `md5(data)` | 16 bytes | not secure; old formats only |

## Large data, in pieces

A hasher takes the data piece by piece, so a big file needn't fit into memory:

```myla
import std.digest as digest
import std.fs as fs
from std.fs import IoError

fun file_digest(path: str) -> Result<str, IoError> {
    var file = fs.open(path)?
    defer { let _ = file.close() }
    var h = digest.new_sha256()
    var piece = file.read(65536)?
    while piece.len() > 0 {
        h.update(piece)
        piece = file.read(65536)?
    }
    return Ok(h.finish_hex())
}

fun main() {
    let _ = fs.write_to_file("abc.txt", "abc")
    print(file_digest("abc.txt").unwrap_or("")[:16])
}
// output:
// ba7816bf8f01cfea
```

Start with `new_sha256()`, `new_sha224()` (both a `Sha256`), `new_sha512()`, `new_sha384()` (both a `Sha512`), `new_sha1()` (a `Sha1`) or `new_md5()` (an `Md5`).

| Method | Does |
| --- | --- |
| `update(data: [uint8])`, `update_str(s: str)` | adds data |
| `finish() -> [uint8]`, `finish_hex() -> str` | the digest of all data so far; you may add more afterwards |
| `block_size() -> int` | the size of the blocks it works in: 64 or 128 bytes |

They all implement the trait `Digest` (`update`, `finish`, `block_size`), so a function `fun f<D: Digest>(d: D)` takes any of them.

## With a secret key

An HMAC is a digest that only someone with the key can make. Send it along with a message, and the receiver, who has the same key, can check that the message comes from you and wasn't changed.

```myla
import std.digest as digest

fun main() {
    let sent = digest.hmac_sha256_hex("secret key", "pay 10 euros")
    print(sent == digest.hmac_sha256_hex("secret key", "pay 10 euros"))
    print(sent == digest.hmac_sha256_hex("secret key", "pay 1000 euros"))
}
// output:
// true
// false
```

| Function | Gives |
| --- | --- |
| `hmac_sha256_hex(key: str, msg: str) -> str`, `hmac_sha512_hex`, `hmac_sha1_hex`, `hmac_md5_hex` | the HMAC of a text, as hexadecimal text |
| `hmac_sha256(key: [uint8], msg: [uint8]) -> [uint8]`, `hmac_sha512`, `hmac_sha1`, `hmac_md5` | the same for bytes |
| `hmac<D: Digest>(d: D, key: [uint8], msg: [uint8]) -> [uint8]` | with any digest: `hmac(new_sha384(), key, msg)` |

## Pitfalls

- **MD5 and SHA-1 are not secure.** Use them only where an old format asks for them.
- **Passwords**: a plain digest is not enough to store them safely.
- **Comparing**: the `_hex` functions give small letters. Convert a digest in capitals before you compare.

## See also

[[Language/Standard-library/Checksum]], [[Language/Standard-library/Encoding]].
