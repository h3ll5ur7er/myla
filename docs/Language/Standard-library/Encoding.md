# std.encoding

Write bytes as text and read them back, in hexadecimal or Base64. You need it where only text can pass: in web addresses, JSON, mails, configuration files. The bytes are a `[uint8]`; `s.bytes()` makes them from a text, and `bytes.to_str(b)` from [[Language/Standard-library/Bytes]] goes back.

```myla
import std.bytes as bytes
import std.encoding as enc
from std.encoding import EncodingError

fun main() {
    let data = bytes.from_str("Myla!")
    print(enc.hex_encode(data))
    print(enc.base64_encode(data))
    print(enc.base64_url_encode([251u8, 239u8], false))
    match enc.base64_decode("TXlsYSE=") {
        Ok(b) => print(bytes.to_str(b))
        Err(_) => print("not Base64")
    }
    match enc.hex_decode("4d7") {
        Ok(_) => print("hex")
        Err(EncodingError.BadLength(n)) => print(f"odd length {n}")
        Err(_) => print("not hex")
    }
}
// output:
// 4d796c6121
// TXlsYSE=
// --8
// Myla!
// odd length 3
```

| Function | Result |
| --- | --- |
| `hex_encode(b: [uint8]) -> str` | Two lower-case hex digits a byte |
| `hex_decode(s: str) -> Result<[uint8], EncodingError>` | The bytes of hex digits in either case; an odd number of them is `BadLength` |
| `base64_encode(b: [uint8]) -> str` | Standard Base64 (`+` and `/`), padded with `=` to a multiple of four |
| `base64_url_encode(b: [uint8], pad: bool = true) -> str` | URL-safe Base64 (`-` and `_`), without the padding if `pad` is false |
| `base64_decode(s: str) -> Result<[uint8], EncodingError>` | The bytes of standard Base64; the padding is required |
| `base64_url_decode(s: str) -> Result<[uint8], EncodingError>` | The bytes of URL-safe Base64, padded or not |

Decoding is strict, so a text decodes only if it is what encoding gives. Every byte must be of the alphabet: no line breaks, no spaces, no mix of the two alphabets. A padding must be complete (`Zg==`, not `Zg=`) and only at the end. The bits the last character leaves over must be zero: `Zh==` is an error, though it would give the same byte as `Zg==`.

## Errors

The error says what is wrong and where, as a byte position in the text.

| Variant | Meaning |
| --- | --- |
| `BadLength(int)` | A length no encoding gives: an odd number of hex digits, or Base64 with one character after the last group of four. The position is the length |
| `BadChar(int)` | A byte that isn't a digit of the alphabet |
| `BadPadding(int)` | A padding that is missing (in `base64_decode`), short, superfluous or inside the text; the position is where it starts or should start |
| `TrailingBits(int)` | The last character's unused bits aren't zero |

`EncodingError` derives `Eq`. A bad byte is reported before a bad length: `hex_decode("6x6")` is `BadChar(1)`. `e.message()` says it in words with the position, `not a digit of the alphabet at byte 1`, and `f"{e}"` writes the same.

## Pitfalls

- **It doesn't encrypt.** Anyone can decode it.
- **Line breaks and spaces** in the text are errors. Take them out first: `s.replace("\n", "")`.
- **Two alphabets**: a text with `-` and `_` needs `base64_url_decode`.

## See also

[[Language/Standard-library/Bytes]], [[Language/Standard-library/Url]], [[Language/Standard-library/Digest]].
