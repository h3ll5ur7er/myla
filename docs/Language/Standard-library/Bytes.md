# std.bytes

Work with raw bytes: turn text into bytes and back, and read and write binary formats such as pictures and network messages.

```myla
import std.bytes as bytes

fun main() {
    let b = bytes.from_str("né")
    print(b.len())
    print(bytes.to_str(b))
}
// output:
// 3
// né
```

Bytes are a list of `uint8`. A character outside ASCII takes two to four of them.

[TOC]

## Text and bytes

| Function | Gives |
| --- | --- |
| `from_str(s: str) -> [uint8]` | the bytes of a text |
| `to_str(b: [uint8]) -> str` | the text of the bytes, without a check |
| `is_utf8(b: [uint8]) -> bool` | whether the bytes are valid text |
| `utf8_error(b: [uint8]) -> Option<int>` | the position of the first wrong byte, `None` if all is well |
| `encode_char(c: char) -> [uint8]` | the bytes of one character |
| `decode_char(b: [uint8], at: int) -> Option<(char, int)>` | the character at a position, and how many bytes it has |

## Read binary data

A `ByteReader` walks through the bytes and gives numbers. Each read returns an `Option`: `None` means that too few bytes are left, and nothing was read.

```myla
import std.bytes as bytes

fun main() {
    // a small format: "MY", a version (1 byte), a width (2 bytes)
    var r = bytes.reader([77, 89, 3, 1, 44])
    print(r.eat(bytes.from_str("MY")))
    print(r.u8().unwrap_or(0))
    print(r.u16_be().unwrap_or(0))
    print(r.u8().is_none())
}
// output:
// true
// 3
// 300
// true
```

**Big or little endian.** A number of several bytes can start with its largest part (`_be`, big-endian: network, PNG, JPEG) or its smallest (`_le`, little-endian: Windows formats, GIF). The format's description says which.

| Method of `ByteReader` | Reads |
| --- | --- |
| `u8()`, `i8()` | one byte, without or with a sign |
| `u16_be()`, `u16_le()`, `i16_be()`, `i16_le()` | two bytes |
| `u24_be()`, `u24_le()` | three bytes, as a `uint32` |
| `u32_be()`, `u32_le()`, `i32_be()`, `i32_le()` | four bytes |
| `u64_be()`, `u64_le()`, `i64_be()`, `i64_le()` | eight bytes |
| `f32_be()`, `f32_le()`, `f64_be()`, `f64_le()` | a `float32`, a `float64` |
| `take(n: int) -> Option<[uint8]>` | the next `n` bytes |
| `take_rest() -> [uint8]` | all that is left |
| `eat(sig: [uint8]) -> bool` | these exact bytes; if others come, it reads nothing and gives `false` |
| `peek_u8() -> Option<uint8>` | the next byte, without moving on |

| Function or method | Does |
| --- | --- |
| `reader(data: [uint8]) -> ByteReader` | starts at the first byte |
| `skip(n: int) -> bool`, `seek(p: int) -> bool` | moves on by `n`, or to position `p`; `false` if that is outside |
| `remaining() -> int`, `has(n: int) -> bool`, `at_end() -> bool` | how much is left |

The fields are `data` and `pos`, the current position.

## Write binary data

A `ByteWriter` collects bytes. Its methods are named like the reader's, with `put_` in front:

```myla
import std.bytes as bytes

fun main() {
    var w = bytes.writer()
    w.put_str("MY")
    w.put_u32_be(0)              // the length, filled in below
    w.put_str("some content")
    w.set_u32_be(2, w.len() as uint32)
    let data = w.finish()
    print(data.len())
    print(data[5])
}
// output:
// 18
// 18
```

| Function or method | Does |
| --- | --- |
| `writer() -> ByteWriter` | an empty writer |
| `put_u8(v)`, `put_i8(v)` | one byte |
| `put_u16_be(v)`, `put_u16_le(v)`, `put_i16_be(v)`, `put_i16_le(v)` | two bytes |
| `put_u24_be(v)`, `put_u24_le(v)` | the lower three bytes of a `uint32` |
| `put_u32_be(v)`, `put_u32_le(v)`, `put_i32_be(v)`, `put_i32_le(v)` | four bytes |
| `put_u64_be(v)`, `put_u64_le(v)`, `put_i64_be(v)`, `put_i64_le(v)` | eight bytes |
| `put_f32_be(v)`, `put_f32_le(v)`, `put_f64_be(v)`, `put_f64_le(v)` | a `float32`, a `float64` |
| `put_bytes(b: [uint8])`, `put_str(s: str)`, `put_zeros(n: int)` | bytes, text, `n` zeros |
| `set_u8(at: int, v)`, `set_u16_be(at, v)`, `set_u16_le(at, v)`, `set_u32_be(at, v)`, `set_u32_le(at, v)` | replaces bytes written before, from position `at` |
| `len() -> int`, `finish() -> [uint8]` | how many bytes so far; the bytes |

The bytes are also in the field `out`. A `set_…` outside what was written stops the program.

## Single bits

Compressed formats pack values of a few bits. A bit reader gives them one after another:

```myla
import std.bytes as bytes

fun main() {
    // write 3, 14 and 15 with 5 bits each, and read them back
    var w = bytes.msb_writer()
    for v in [3, 14, 15] { w.put_bits(v as uint32, 5) }
    let packed = w.finish()
    print(packed.len())

    var r = bytes.msb_reader(packed)
    print(r.bits(5).unwrap_or(0))
    print(r.bits(5).unwrap_or(0))
    print(r.bits_left())
}
// output:
// 2
// 3
// 14
// 6
```

There are two kinds, because formats differ in which bit of a byte comes first: `MsbBitReader` starts with the highest (JPEG, PNG, TIFF), `LsbBitReader` with the lowest (GIF, ZIP).

| Function or method | Does |
| --- | --- |
| `msb_reader(data: [uint8], start: int = 0) -> MsbBitReader`, `lsb_reader(data: [uint8], start: int = 0) -> LsbBitReader` | reads bits from byte `start` on |
| `bits(k: int) -> Option<uint32>` | the next `k` bits, 0 to 32; `None` if fewer are left |
| `peek(k: int) -> uint32` | the same without moving on; bits past the end are 0 |
| `skip_bits(k: int) -> bool` | moves on by `k` bits |
| `align_byte()` | moves on to the next whole byte |
| `bits_left() -> int64`, `byte_pos() -> int` | how many bits are left; which byte comes next |
| `refill()` | loads bytes in advance; the reads do it themselves |

| Function or method | Does |
| --- | --- |
| `msb_writer() -> MsbBitWriter`, `lsb_writer() -> LsbBitWriter` | an empty bit writer |
| `put_bits(v: uint32, k: int)` | the lowest `k` bits of `v` |
| `align_byte()` | fills up the current byte |
| `put_bytes(b: [uint8])` | fills up the current byte, then writes whole bytes |
| `bit_len() -> int64`, `finish() -> [uint8]` | how many bits so far; the bytes |

The fields of the bit readers and writers (`data`, `next`, `acc`, `n`, `out`) are for their own use.

### Bits in JPEG files

In a JPEG's picture data, a byte `0xFF` is followed by `0x00`, and `0xFF` with anything else is a *marker*, which ends the data. This pair does both for you:

```myla
import std.bytes as bytes

fun main() {
    var r = bytes.jpeg_reader([0xFF, 0x00, 0x12, 0xFF, 0xD0, 0x34])
    print(f"{r.bits(16).unwrap_or(0):#x}, {r.bits_left()} bits left")
    print(f"{r.skip_marker().unwrap_or(0):#x}")
    print(f"{r.bits(8).unwrap_or(0):#x}")
}
// output:
// 0xff12, 0 bits left
// 0xd0
// 0x34
```

| Function or method | Does |
| --- | --- |
| `jpeg_reader(data: [uint8], start: int = 0) -> MsbBitReader` | reads bits up to the next marker |
| `marker() -> Option<uint8>`, `marker_pos() -> int` | the marker that ends the data, and where it is |
| `skip_marker() -> Option<uint8>` | goes past the marker and on with the data behind it |
| `jpeg_writer() -> MsbBitWriter` | writes such data |
| `put_marker(code: uint8)` | writes a marker |

## Pitfalls

- **`to_str` doesn't check anything.** Ask `is_utf8` when the bytes come from outside.
- **Wrong, huge numbers** usually mean the wrong order of bytes: try `_le` for `_be`.
- **For one text, `s.bytes()`** is enough, without an import.
- **A reader changes as it reads**, so it needs a `var`. A parameter can't change: keep the reader in a struct with `var self` methods, or return the position.

## See also

[[Language/Standard-library/Encoding]], [[Language/Standard-library/Io]], [[Language/Collections-and-strings#strings]].
