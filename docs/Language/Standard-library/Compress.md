# std.compress

Make data smaller and unpack it again.

```myla
import std.compress as compress
import std.bytes as bytes

fun main() {
    let text = "to be or not to be, that is the question\n".repeat(20)
    let packed = compress.gzip(text.bytes())
    print(f"{text.len()} bytes become {packed.len() < 100}")
    match compress.gunzip(packed) {
        Ok(b) => print(bytes.to_str(b) == text)
        Err(e) => print(e)
    }
}
// output:
// 820 bytes become true
// true
```

For `.zip` and `.tar` archives with several files, see [[Language/Standard-library/Archive]].

[TOC]

## Pack and unpack

| Format | Pack | Unpack | Where it is used |
| --- | --- | --- | --- |
| gzip | `gzip(b: [uint8], level: int = 6) -> [uint8]` | `gunzip(b)` | `.gz` files, web servers |
| zlib | `zlib_compress(b: [uint8], level: int = 6) -> [uint8]` | `zlib_decompress(b)` | inside PNG and other formats |
| deflate | `deflate(b: [uint8], level: int = 6) -> [uint8]` | `inflate(b)` | inside gzip, zlib and zip |

Packing can't fail. The `level` goes from 1 (fast) to 9 (small); 0 doesn't compress.

The unpacking functions all look like `gunzip(b: [uint8], max_output: int = 2147483647) -> Result<[uint8], CompressError>`. **Give `max_output` for data from outside**: a small file can unpack to gigabytes. More than that is the error `TooLarge`.

```myla
import std.compress as compress

fun main() {
    let bomb = compress.gzip("0".repeat(1000000).bytes())
    print(bomb.len() < 2000)
    if let Err(e) = compress.gunzip(bomb, max_output: 65536) { print(e) }
}
// output:
// true
// output longer than max_output
```

## Files too large for the memory

A writer compresses what you write to it and passes it on to a file. A reader does the reverse:

```myla
import std.compress as compress
import std.fs as fs
from std.fs import IoError
from std.io import buffered, buffered_writer

fun save(path: str) -> Result<(), IoError> {
    var out = buffered_writer(compress.gzip_writer(fs.create(path)?))
    for i in 1..1001 { out.write_str(f"line {i}\n")? }
    let packer = out.into_inner()?
    var file = packer.finish()?
    return file.close()
}

fun count(path: str) -> Result<int, IoError> {
    var lines = buffered(compress.gzip_reader(fs.open(path)?))
    var n = 0
    while let Some(line) = lines.read_line()? { n += 1 }
    return Ok(n)
}

fun main() {
    print(save("lines.gz").is_ok())
    print(count("lines.gz").unwrap_or(-1))
}
// output:
// true
// 1000
```

| Function or method | Does |
| --- | --- |
| `gzip_writer<W: Write>(w: W, level: int = 6) -> Encoder<W>`, `zlib_writer`, `deflate_writer` | packs into a stream |
| `finish() -> Result<W, IoError>` | writes the end and gives your stream back. **Without it, the file is incomplete** |
| `write(b)`, `flush()` | the methods of every stream you can write to; `flush` passes on what is waiting |
| `gzip_reader<R: Read>(r: R) -> Decoder<R>`, `zlib_reader`, `inflate_reader` | unpacks from a stream |
| `read(n)` | the method of every stream you can read from |
| `read_to_end() -> Result<[uint8], CompressError>` | everything that is left |
| `error() -> Option<CompressError>` | what was wrong, after a read gave `InvalidInput` |
| `into_inner() -> R` | your stream back |

## Compression in pictures

GIF and TIFF files use older methods. You need them only when you read or write such files yourself; [[Language/Standard-library/Imageio]] does it for you.

| Function | Does |
| --- | --- |
| `lzw_encode_gif(b: [uint8], min_code_size: int) -> [uint8]`, `lzw_decode_gif(b: [uint8], min_code_size: int, max_output: int = 2147483647)` | LZW as GIF has it; `min_code_size` is in the file, 2 to 8 when packing, 1 to 8 when unpacking |
| `lzw_encode_tiff(b: [uint8]) -> [uint8]`, `lzw_decode_tiff(b: [uint8], max_output: int = 2147483647)` | LZW as TIFF has it |
| `packbits_encode(b: [uint8]) -> [uint8]`, `packbits_decode(b: [uint8], max_output: int = 2147483647)` | PackBits: runs of equal bytes, also in PSD files |

The decoders give a `Result<[uint8], CompressError>`.

## Errors

A `CompressError` can be printed and compared; `message()` says it in words.

| Error | Cause |
| --- | --- |
| `BadHeader` | it isn't data of this format |
| `Truncated` | the end is missing |
| `ChecksumMismatch`, `LengthMismatch` | the data was damaged |
| `BadBlockType`, `BadStoredLength`, `BadCodeLengths`, `BadCode`, `DistanceTooFar` | damaged too: something impossible inside |
| `TrailingData` | more bytes after the end |
| `TooLarge` | more than `max_output` |
| `PresetDictionary` | a rare kind of zlib data that isn't read |
| `BadCodeSize` | a wrong `min_code_size` in a GIF |
| `Io(IoError)` | reading the stream failed |

`code() -> int32` gives each error a number.

## Pitfalls

- **gzip isn't zip.** `.gz` holds one file, `.zip` many ([[Language/Standard-library/Archive]]).
- **Pictures, music and videos** are compressed already and don't get smaller.
- **`finish` a writing stream** when all is written, or the end is missing.
- **Bytes in, bytes out**: for text use `s.bytes()` and `bytes.to_str(b)`.

## See also

[[Language/Standard-library/Archive]], [[Language/Standard-library/Bytes]], [[Language/Standard-library/Checksum]].
