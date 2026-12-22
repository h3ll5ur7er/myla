# std.compress

Make data smaller and unpack it again. `gzip` is for `.gz` files and web servers, `zlib` is used inside other formats such as PNG, `deflate` is the compression both contain. [LZW and PackBits](#lzw-and-packbits) are for GIF and TIFF pictures. For archives with several files, see [[Language/Standard-library/Archive]].

```myla
import std.compress as compress
import std.encoding as encoding
import std.bytes as bytes
from std.io import from_bytes, Read

fun main() {
    // gzip.compress(b"hello, world", mtime=0) in Python
    let gz = encoding.hex_decode("1f8b08000000000002ffcb48cdc9c9d75128cf2fca4901003a72abff0c000000").unwrap_or([])
    match compress.gunzip(gz) {
        Ok(b) => print(bytes.to_str(b))
        Err(e) => print(f"error: {e}")
    }

    // the same as a stream, read five bytes at a time
    var r = compress.gzip_reader(from_bytes(gz))
    while true {
        match r.read(5) {
            Ok(b) => {
                if b.len() == 0 { break }
                print(f"[{bytes.to_str(b)}]")
            }
            Err(_) => {
                print(f"error: {r.error().unwrap_or(compress.CompressError.Truncated)}")
                break
            }
        }
    }

    // zlib.compress(b"abcabcabcabcabcabc", 9), then with its last byte changed
    var z = encoding.hex_decode("78da4b4c4a4e444500417c06e5").unwrap_or([])
    print(bytes.to_str(compress.zlib_decompress(z).unwrap_or([])))
    z[^1] = 0
    match compress.zlib_decompress(z) {
        Ok(_) => print("accepted")
        Err(e) => print(f"error: {e}")
    }
}
// output:
// hello, world
// [hello]
// [, wor]
// [ld]
// abcabcabcabcabcabc
// error: checksum mismatch
```

## Functions

Each takes the whole compressed input and gives the whole output. The input must be exactly one stream: bytes after its end are `TrailingData`.

| Function | Result |
| --- | --- |
| `inflate(b: [uint8], max_output: int = 0x7FFFFFFF) -> Result<[uint8], CompressError>` | The raw DEFLATE stream `b` (RFC 1951) decompressed |
| `gunzip(b: [uint8], max_output: int = 0x7FFFFFFF) -> Result<[uint8], CompressError>` | The gzip data `b` (RFC 1952) decompressed: every member, one after the other. Zero bytes after a member are padding, as for `gzip` |
| `zlib_decompress(b: [uint8], max_output: int = 0x7FFFFFFF) -> Result<[uint8], CompressError>` | The zlib stream `b` (RFC 1950) decompressed |

`max_output` bounds the output: a stream that stands for more than `max_output` bytes is `TooLarge`. Decoding stops a byte past the limit (a back reference past it copies at most 257 bytes more), so a few kilobytes of input that stand for gigabytes of output, a "decompression bomb", take no more memory than the limit: a caller that decompresses what it was sent passes the most it will take, `compress.gunzip(body, 1 << 20)`. The default is the longest list there is. A `max_output` below 0 is a runtime error, `compress.gunzip: max_output -1 is below 0`. A stream's reader bounds itself: it reads as much as it wants.

The names are the operations' usual ones; [compressing](#compressing) has the other direction. A `str` read from a file is turned into bytes with `bytes.from_str` ([[Language/Standard-library/Bytes]]).

## Streams

A `Decoder<R>` is a `Read` stream ([[Language/Standard-library/Io#streams]]) of what the compressed stream `R` gives decompressed, so a file or a pipe is decompressed as it is read, in a window of 32 KiB, whatever its length. It owns its inner stream, as `buffered` does, and reads it in chunks of 32 KiB, so the inner stream is read past the end of the compressed data.

| Item | What it is |
| --- | --- |
| `inflate_reader<R: Read>(r: R) -> Decoder<R>` | Raw DEFLATE; the stream ends where DEFLATE's ends, and the bytes after it are left unread (in the decoder's chunk) |
| `gzip_reader<R: Read>(r: R) -> Decoder<R>` | gzip, member after member, to the end of `r`; anything there but another member or zero padding is `TrailingData` |
| `zlib_reader<R: Read>(r: R) -> Decoder<R>` | zlib; the stream ends where zlib's ends |
| `d.read(n)` | `Read`: up to `n` bytes of the output, `[]` at its end; `io.buffered(d)` reads it as text, by lines |
| `d.read_to_end() -> Result<[uint8], CompressError>` | The rest of the output, or why it couldn't be had |
| `d.error() -> Option<CompressError>` | Why a read failed |
| `d.into_inner() -> R` | The inner stream |

`Read` gives an `IoError`, so a read of corrupt data fails with `IoError.InvalidInput`, and `error()` says what was wrong; a failure of the inner stream is its own `IoError` (and `error()` is `Io` of it). A failure stays: every later read gives it again, and output decoded before it isn't given. `read_to_end` gives the `CompressError` itself.

```myla fragment
import std.compress as compress
import std.io as io

// The decompressed standard input, to the standard output.
fun main() {
    var d = compress.gzip_reader(io.fd_stream(0))
    match io.copy(d, io.fd_stream(1)) {
        Ok(_) => {}
        Err(_) => io.eprintln("not gzip data")
    }
}
```

`io.copy` takes the decoder by value, so the caller's `d` can't say why it failed; a loop over `d.read(n)` can.

## Compressing

```myla
import std.compress as compress
import std.bytes as bytes
import std.io as io

fun main() {
    let text = bytes.from_str("to be or not to be, that is the question: to be or not to be")
    for level in [0, 1, 6, 9] {
        print(f"level {level}: {compress.deflate(text, level).len()} bytes")
    }
    let gz = compress.gzip(text)
    print(bytes.to_str(compress.gunzip(gz).unwrap_or([])))

    // as a stream: what is written is compressed into the stream it owns
    var w = compress.zlib_writer(io.memory_stream(), 9)
    for i in 0..1000 {
        match w.write(bytes.from_str(f"line {i}\n")) {
            Ok(_) => {}
            Err(e) => print("write failed")
        }
    }
    match w.finish() {
        Ok(m) => {
            let z = m.bytes()
            let back = compress.zlib_decompress(z).unwrap_or([])
            print(f"{back.len()} bytes in {z.len()}")
        }
        Err(e) => print("finish failed")
    }
}
// output:
// level 0: 65 bytes
// level 1: 42 bytes
// level 6: 41 bytes
// level 9: 41 bytes
// to be or not to be, that is the question: to be or not to be
// 8890 bytes in 1985
```

The level is zlib's: 0 stores the bytes as they are, 1 is the fastest, 9 the smallest, 6 the default; a level below 0 is 6 (zlib's -1), one above 9 is 9. Compressing can't fail.

| Function | Result |
| --- | --- |
| `deflate(b: [uint8], level: int = 6) -> [uint8]` | The raw DEFLATE stream (RFC 1951) of `b` |
| `gzip(b: [uint8], level: int = 6) -> [uint8]` | gzip data (RFC 1952) of `b`: one member, without a name or a time (0), the system "unknown" (255) |
| `zlib_compress(b: [uint8], level: int = 6) -> [uint8]` | The zlib stream (RFC 1950) of `b`, without a preset dictionary |

An `Encoder<W>` is a `Write` stream ([[Language/Standard-library/Io#streams]]) that compresses what is written to it and writes the compressed bytes to the stream `W` it owns, so a file is compressed as it is written, whatever its length. It gathers 64 KiB of input before it compresses, and 64 KiB of output before it writes; it keeps the input of the block it is gathering and the 32 KiB window before it. What the functions make and what a writer makes of the same bytes, in pieces of any size, are the same bytes, unless it was flushed.

| Item | What it is |
| --- | --- |
| `deflate_writer<W: Write>(w: W, level: int = 6) -> Encoder<W>` | A writer of raw DEFLATE |
| `gzip_writer<W: Write>(w: W, level: int = 6) -> Encoder<W>` | A writer of gzip data, one member |
| `zlib_writer<W: Write>(w: W, level: int = 6) -> Encoder<W>` | A writer of a zlib stream |
| `e.write(b)` | `Write`: the bytes taken; an error is the inner stream's. Text through `io.buffered_writer(e)` and its `write_str`, or `bytes.from_str` |
| `e.flush()` | `Write`: everything written so far compressed and written, ending with an empty stored block, as zlib's `Z_SYNC_FLUSH` does, so the output so far decodes to all of the input so far; then the inner stream flushed. Each flush costs a few bytes and the block it ends |
| `e.finish() -> Result<W, IoError>` | The end of the stream (the last block, the trailer) written, and the inner stream, flushed. Nothing finishes an `Encoder` when the program ends: finish it |

```myla fragment
import std.compress as compress
import std.io as io

// The standard input, gzipped, to the standard output.
fun main() {
    match io.copy(io.fd_stream(0), compress.gzip_writer(io.fd_stream(1), 9)) {
        Ok(w) => {
            match w.finish() {
                Ok(_) => {}
                Err(_) => io.eprintln("write failed")
            }
        }
        Err(_) => io.eprintln("write failed")
    }
}
```

`io.copy` flushes the writer it is given once at its end, which costs five bytes here.

## LZW and PackBits

The codecs inside GIF and TIFF files: LZW in GIF's form and in TIFF's, and PackBits. Each works on one stream's bytes, whole; the image formats around them (sub-blocks, strips, predictors) are the image modules' work.

```myla
import std.compress as compress
import std.encoding as encoding

fun main() {
    // the LZW data of a 4x4 GIF image Pillow wrote, minimum code size 8
    let gif = encoding.hex_decode("00010410304020418305070e0808").unwrap_or([])
    match compress.lzw_decode_gif(gif, 8) {
        Ok(px) => print(f"{px.len()} pixels, the first row {px[0]} {px[1]} {px[2]} {px[3]}")
        Err(e) => print(f"error: {e}")
    }

    // a TIFF strip of 1000 bytes in runs of 100, through LZW and PackBits
    var strip: [uint8] = []
    for i in 0..1000 { strip.push((i / 100) as uint8) }
    let lzw = compress.lzw_encode_tiff(strip)
    print(f"LZW: {lzw.len()} bytes, back: {compress.lzw_decode_tiff(lzw, strip.len()) == Ok(strip)}")
    let pb = compress.packbits_encode(strip)
    print(f"PackBits: {pb.len()} bytes, back: {compress.packbits_decode(pb, strip.len()) == Ok(strip)}")

    // clear, then code 7 at 3 bits: past the table
    match compress.lzw_decode_gif([0x3cu8], 2) {
        Ok(_) => print("decoded")
        Err(e) => print(f"error: {e}")
    }
}
// output:
// 16 pixels, the first row 0 1 2 3
// LZW: 160 bytes, back: true
// PackBits: 20 bytes, back: true
// error: invalid code
```

| Function | Result |
| --- | --- |
| `lzw_decode_gif(b: [uint8], min_code_size: int, max_output: int = 0x7FFFFFFF) -> Result<[uint8], CompressError>` | The bytes (palette indices) the LZW data `b` of a GIF image stands for: its sub-blocks' bytes joined without their lengths, and the minimum code size the file gives before them (1 to 8, else `BadCodeSize`) |
| `lzw_encode_gif(b: [uint8], min_code_size: int) -> [uint8]` | The LZW data of the indices `b` for a GIF image of that minimum code size: 2 to 8, each byte below `1 << min_code_size` (else a runtime error, `compress.lzw_encode_gif: min_code_size 1 is not 2 to 8`, `compress.lzw_encode_gif: byte 4 doesn't fit min_code_size 2`). The file holds it in sub-blocks of at most 255 bytes |
| `lzw_decode_tiff(b: [uint8], max_output: int = 0x7FFFFFFF) -> Result<[uint8], CompressError>` | The bytes a TIFF strip or tile compressed with LZW (compression 5) stands for |
| `lzw_encode_tiff(b: [uint8]) -> [uint8]` | The LZW data of `b` for a TIFF strip or tile |
| `packbits_decode(b: [uint8], max_output: int = 0x7FFFFFFF) -> Result<[uint8], CompressError>` | The bytes the PackBits data `b` (TIFF's compression 32773, also MacPaint's, PSD's and ICNS's) stands for |
| `packbits_encode(b: [uint8]) -> [uint8]` | The PackBits data of `b` |

`max_output` bounds each decoder as it bounds `inflate`: more output is `TooLarge`, checked before a string or a run is copied, so a stream that stands for more takes no more memory than the limit. An image decoder passes the size its header gives. Below 0 it is a runtime error (`compress.lzw_decode_gif: max_output -1 is below 0`).

**LZW.** A code is a literal (below `clear = 1 << min_code_size`, 256 for TIFF), the clear code `clear`, the end code `clear + 1`, or an entry of the table, from `clear + 2` up: each code after the first since a clear adds an entry, the previous code's string and the first byte of its own. A code may be the entry it is about to add (the string of the previous code and its first byte, "KwKwK"); any later code is past the table, `BadCode`, and so is an entry right after a clear. Codes are `min_code_size + 1` bits wide after a clear and grow by a bit, up to 12, once the next entry is `1 << width` (GIF) or one before it (TIFF's "early change"). The two forms differ only there and in the bits' order:

| | GIF | TIFF | TIFF 5.0's old LZW |
| --- | --- | --- | --- |
| Bits of a code | the lowest first (LSB) | the highest first (MSB) | LSB |
| A wider code | when the next entry is `1 << width` | one entry earlier | when the next entry is `1 << width` |
| Minimum code size | the file's, 1 to 8 (2 to 8 written) | 8 | 8 |

`lzw_decode_tiff` reads the old LZW of TIFF 5.0, which some old files still hold, when the strip's first byte is 0 and its second's lowest bit is 1: that is a clear code (256) written LSB-first, where the MSB-first clear code starts with the byte 0x80. libtiff detects it the same way.

A decoder takes what the encoders of the wild write. A table full at 4096 entries stays as it is, its codes still in use, until a clear code comes (the "deferred clear"); codes stay 12 bits wide. The data ends with the end code, and whatever follows it in the stream is ignored, or where the input ends, with or without the end code and with the bits of a part code left over, as libtiff and browsers read it; an image decoder that counts its pixels sees a short stream for what it is. A stream needn't start with a clear code.

The encoders write a clear code first, the longest string the table has at each step, a clear code once the table is full (4096 entries for GIF; for TIFF before the 4094th, as libtiff does, so no code needs 13 bits), and the end code. A pair (an entry, the next byte) is found in a hash of 8192 slots, probed in turn, the hash Knuth's multiplier's top 13 bits; a clear empties it.

**PackBits.** A header byte `n`, as an `int8`, is followed by `n + 1` bytes as they are (0 to 127) or by one byte to repeat `1 - n` times (-127 to -1); -128 is a byte to skip. A run cut short by the end of the input is `Truncated`. `packbits_encode` writes a run of three or more equal bytes as a repeat of up to 128, a pair as a repeat only where no literal run is pending (inside one it costs as much as a repeat and ends no run), and the rest as literal runs of up to 128 bytes, so its output is never longer than the input and a byte for each 128 bytes of it. TIFF compresses each row on its own: the caller passes one row at a time.

## Errors

`CompressError` is a bare enum, with `message()` and `Format`; it is `Eq` (two `Io` errors are equal when their causes are). Corrupt input of every kind is one of them, never a panic or a hang.

| Variant | Meaning |
| --- | --- |
| `Truncated` | The input ended inside the stream (a PackBits run cut short) |
| `BadHeader` | Not a gzip or zlib header: the magic bytes, a method other than DEFLATE, reserved gzip flags, zlib's header check, a window over 32 KiB |
| `PresetDictionary` | A zlib stream that needs a preset dictionary (FDICT), which this module doesn't take |
| `BadBlockType` | A block of the reserved type 3 |
| `BadStoredLength` | A stored block whose length and its complement don't match |
| `BadCodeLengths` | A dynamic block's code lengths: more than 286 or 30 codes, a repeat with nothing to repeat or past the end, lengths that over-subscribe a code, or leave it incomplete but for a single code of length 1, no code for the end of the block. A distance code with no lengths at all is allowed: its block has only literals |
| `BadCode` | Bits that aren't a code of the block, or a symbol DEFLATE doesn't define (lengths 286 and 287, distances 30 and 31); an LZW code past its table |
| `DistanceTooFar` | A distance back past the start of the output (of the member, for gzip) |
| `ChecksumMismatch` | The CRC-32 (gzip) or Adler-32 (zlib) of the output, or gzip's header CRC, isn't the stream's |
| `LengthMismatch` | The output's length isn't the one the gzip trailer gives (modulo 2^32: the length a stream sums wraps) |
| `TrailingData` | Bytes after the end of the stream |
| `TooLarge` | More output than the function's `max_output` |
| `Io(IoError)` | The inner stream failed |
| `BadCodeSize` | A GIF LZW minimum code size outside 1 to 8 |

The rules are zlib's, so `gzip`, Python's `zlib` and this module accept and reject the same streams: the burn test checks 400 corrupted ones, each read three ways. Python's `gzip` module alone is more lenient: it ignores the header's CRC and its reserved flags. A gzip header's fields (name, comment, time, extra field) are checked as far as they have checks and skipped.

## Pitfalls

- **A small file can unpack to gigabytes.** Give `max_output` for data from outside.
- **gzip isn't zip.** `.gz` holds one file, `.zip` many ([[Language/Standard-library/Archive]]).
- **Pictures, music and videos** are compressed already and don't get smaller.
- **Close a writing stream** when all is written, or the end is missing.
- **Bytes in, bytes out**: for text use `s.bytes()` and `bytes.to_str(b)`.

## See also

[[Language/Standard-library/Archive]], [[Language/Standard-library/Bytes]], [[Language/Standard-library/Checksum]].
