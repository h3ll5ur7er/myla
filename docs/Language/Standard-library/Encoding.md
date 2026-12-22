# std.encoding

Write bytes as text and read them back, in hexadecimal or Base64. You need it where only text can pass: in web addresses, JSON, mails, configuration files.

```myla
import std.bytes as bytes
import std.encoding as encoding

fun main() {
    let data = "Myla!".bytes()
    print(encoding.hex_encode(data))
    print(encoding.base64_encode(data))
    match encoding.base64_decode("TXlsYSE=") {
        Ok(b) => print(bytes.to_str(b))
        Err(e) => print(e)
    }
}
// output:
// 4d796c6121
// TXlsYSE=
// Myla!
```

The data is a list of bytes, `[uint8]`. `s.bytes()` makes one from a text, `bytes.to_str(b)` from [[Language/Standard-library/Bytes]] goes back.

[TOC]

## Functions

| Function | Does |
| --- | --- |
| `hex_encode(b: [uint8]) -> str` | two digits for each byte, `0` to `9` and `a` to `f` |
| `hex_decode(s: str) -> Result<[uint8], EncodingError>` | back to bytes; capitals are fine too |
| `base64_encode(b: [uint8]) -> str` | Base64: four characters for three bytes, with `=` at the end where needed |
| `base64_decode(s: str) -> Result<[uint8], EncodingError>` | back to bytes; the `=` must be there |
| `base64_url_encode(b: [uint8], pad: bool = true) -> str` | the form for web addresses, with `-` and `_` instead of `+` and `/`; `pad: false` leaves out the `=` |
| `base64_url_decode(s: str) -> Result<[uint8], EncodingError>` | back to bytes, with or without `=` |

Decoding is strict: anything that encoding wouldn't produce is an error.

## Errors

An `EncodingError` holds a position in the text. Printing it (or `message()`) gives, for example, `not a digit of the alphabet at byte 1`.

| Error | Cause |
| --- | --- |
| `BadChar(int)` | a character that doesn't belong there, also a space or line break |
| `BadLength(int)` | an odd number of hexadecimal digits, or one Base64 character too many |
| `BadPadding(int)` | the `=` at the end are missing, or wrong |
| `TrailingBits(int)` | a last Base64 character that encoding never gives |

## Pitfalls

- **It doesn't encrypt.** Anyone can decode it.
- **Line breaks and spaces** in the text are errors. Take them out first: `s.replace("\n", "")`.
- **Two alphabets**: a text with `-` and `_` needs `base64_url_decode`.

## See also

[[Language/Standard-library/Bytes]], [[Language/Standard-library/Url]], [[Language/Standard-library/Digest]].
