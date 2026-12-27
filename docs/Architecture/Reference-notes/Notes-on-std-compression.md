# Notes on std compression

What [[Architecture/Reference-notes]] describes, for the pages named below.

[TOC]

## Compress

From [[Language/Standard-library/Compress]].

**std.compress**

The module is a folder ([[MYLA-2004]]): [[lib/std/compress/compress.my]] only passes on what is public; the parts are internal: `inflate` (the decoder and its streams), `sums` (CRC-32, Adler-32), `deflate` (the compressor and its streams), `lzw` (and PackBits) and `cases` (the tests of the whole, which no program loads).

- DEFLATE decompression ([[MYLA-344]]) and compression ([[MYLA-352]]), and the gzip and zlib formats around them; LZW and PackBits, the codecs of GIF and TIFF ([[MYLA-958]], [below](#lzw-and-packbits)). tar and zip archives are [[Language/Standard-library/Archive]].

**Functions**

- `max_output` bounds the output: a stream that stands for more than `max_output` bytes is `TooLarge` ([[MYLA-423]]). Decoding stops a byte past the limit (a back reference past it copies at most 257 bytes more), so a few kilobytes of input that stand for gigabytes of output, a "decompression bomb", take no more memory than the limit: a caller that decompresses what it was sent passes the most it will take, `compress.gunzip(body, 1 << 20)`. The default is the longest list there is. A `max_output` below 0 is a runtime error, `compress.gunzip: max_output -1 is below 0` (D184). A stream's reader bounds itself: it reads as much as it wants.

**Streams**

- `Decoder`'s `ready` and `fill` (decoding until output waits) and `Encoder`'s `push_out` (what is compressed so far written to the inner stream) are the streams' own steps, public only because a method can't be private yet ([[MYLA-433]]); a program has no need of them.

**LZW and PackBits**

- The codecs inside GIF and TIFF files ([[MYLA-958]], for [[Project/Standard-library-roadmap/Images-vision-and-fonts]]): LZW in GIF's form and in TIFF's, and PackBits. Each works on one stream's bytes, whole; the image formats around them (sub-blocks, strips, predictors) are the image modules' work.

**Errors**

- `CompressError` is a bare enum (D168), with `message()` and `Format`; it is `Eq` (two `Io` errors are equal when their causes are). Corrupt input of every kind is one of them, never a panic or a hang.
- `LengthMismatch`: The output's length isn't the one the gzip trailer gives (modulo 2^32: the length a stream sums wraps, D184)

### How it works

One decoder does the work. It is given compressed bytes and decodes as far as they go: until the output it was asked for is there, the input runs out, or the stream ends. It stops only at a symbol's boundary, so a stream can be cut anywhere: before a symbol it waits for 48 bits, the most a length and a distance take, unless the input has ended, and before a block's header for 1024 bytes, more than a dynamic header takes. The functions give it all their input at once; a `Decoder` gives it each chunk its inner stream reads.

The output is a list the decoder appends to. A back reference copies from it, byte by byte, as a match may overlap itself. A stream hands the list out whole when it is read whole (no copy), and keeps it as the window if it holds 32 KiB, else copies its bytes into a ring of 32 KiB; a back reference that reaches before the list reads the window. The functions never hand the list out, so they keep everything and need no window.

Huffman codes are decoded with a table indexed by the next 10 bits: an entry gives the symbol and its length. A longer code (up to 15 bits) is decoded bit by bit from the code's counts, as `puff` does. The table pays: natively, `gunzip` of the benchmark below takes 1157 ms with no table (every code bit by bit), and with a table of 8, 9, 10 or 11 bits 744, 757, 735 and 746 ms. The widths differ by less than the noise; 10 bits is the fastest, and leaves few codes to the slow path.

CRC-32 and Adler-32 are std.checksum's algorithms ([[Language/Standard-library/Checksum]]), written here over a part of the output, with the CRC's tables kept in the decoder. std.checksum's functions take a whole list and make the tables at each call, while the decoder sums its output a part at a time: slicing each part out for them took `gunzip` of the benchmark from 526 to 802 ms, and `gzip_reader` read 16 KiB at a time from 663 to 868 ms ([[MYLA-376]]). A form over a part of a list in std.checksum would let this module call it.

### The compressor

`Deflate` is zlib's algorithm. A hash of each position's next three bytes (the top 15 bits of their product with Knuth's multiplier) heads a chain of the earlier positions with that hash, in a table of 32768 heads and one of 32768 links, by position modulo 32768. A match search walks the chain, back to 32767 bytes, as far as the level's `chain` entries (a quarter of them once a match is `good`), and stops at a match of `nice` bytes; a candidate is compared byte by byte only once its bytes at the current best length and the one before it match. Levels 1 to 3 take the longest match at each position, and put its strings into the chains only if it is short; levels 4 to 9 match lazily: a match is written only if the next position has no longer one, else its first byte is a literal and the next position's match waits in its turn. A match of three bytes more than 4096 bytes back is a literal (zlib's `TOO_FAR`). The levels' numbers are zlib's table. Unlike zlib, a chain may end at position 0, so the bytes at the very start can be matched.

A block gathers 16383 symbols (a literal, or a length and a distance, each an `int32`), counting their frequencies. Then it is written in the smallest of three forms, each costed in bits: its own Huffman codes (a dynamic block), whose code-length header is run-length coded across the two codes; the fixed codes; or stored, the block's input as it is, in pieces of 65535 bytes, which is why the input of a block is kept. The codes are optimal (two queues over the sorted frequencies) until one is longer than 15 bits (7 for the code-length code); then the lengths are moved up as JPEG's Annex K.3 does, which keeps the code complete. A code of fewer than two symbols gets a second one of length 1, so every decoder takes it.

A writer appends its input to the input it holds, byte by byte, and compresses it once it has 64 KiB more, leaving the 262 bytes a match search wants ahead of it; the end, or a flush, compresses the rest. Once the window and the block start more than 256 KiB into the input it holds, the input before them is dropped and the positions in the chains move down by the same multiple of 32768, so the links keep their places.

### Speed

Natively on x86-64, the best of five runs, decompressing 100 MB (100,000,000 bytes) of mixed text (the repository's sources, pages and tests, repeated), compressed at level 6 to 25 MB, on a machine shared with other work:

| What | Time | Speed |
| --- | --- | --- |
| `gunzip` | 757 ms | 131 MB/s |
| `zlib_decompress` | 704 ms | 142 MB/s |
| `inflate` (no checksum) | 623 ms | 160 MB/s |
| `gzip_reader` over a memory stream, reads of 64 KiB | 859 ms | 116 MB/s |
| `gzip_reader`, reads of 4 KiB | 987 ms | 101 MB/s |
| `gzip_reader(fd_stream(0))`, each `read_str(65536)` (since D177 `read`) written to the standard output, `< file.gz > /dev/null` (the whole program) | 1108 ms | 90 MB/s |
| `gzip -dc < file.gz > /dev/null` (GNU gzip 1.12, the whole program) | 635 ms | 157 MB/s |
| Python's `zlib.decompress(data, 31)` (the whole program, reading the file too) | 464 ms | 215 MB/s |

So `gunzip` is about 1.2 times as slow as `gzip -d`. Most of its time goes to the bytes of back references, a list `push` each, with its check of the capacity; the checksum takes about a tenth. A stream costs the copies a `Read` implies: the inner stream's chunks, the output of each read that isn't all the decoder had, and from a descriptor the conversions between `str` and `[uint8]`.

Compressing the same 100 MB, natively, the best of five runs, in memory (the program's own clock), against GNU gzip 1.12 (the whole program, `gzip -N -c < file > /dev/null`) and Python's `zlib.compress`:

| Level | `gzip(b, level)` | `gzip_writer`, writes of 64 KiB | `gzip -N` | `zlib.compress` | Ratio: `gzip(b, level)` | `gzip -N` |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 1507 ms, 66 MB/s | 2146 ms, 47 MB/s | 1400 ms, 71 MB/s | 1110 ms, 90 MB/s | 31.07 % | 31.22 % |
| 6 | 5068 ms, 20 MB/s | 5639 ms, 18 MB/s | 3962 ms, 25 MB/s | 3451 ms, 29 MB/s | 25.30 % | 25.32 % |
| 9 | 12919 ms, 7.7 MB/s | 13513 ms, 7.4 MB/s | 10127 ms, 9.9 MB/s | 8815 ms, 11.3 MB/s | 25.11 % | 25.12 % |

So `gzip` is 1.1 times as slow as `gzip -1` and 1.3 times as slow as `gzip -6` and `-9`, and its output is a little smaller at each level. At the lazy levels most of the time goes to the chains' walks; checking the byte before the best length too took level 6 from about 650 to about 570 ms on 10 MB. A writer costs the copy of its input into the window, a `push` a byte, and the slides.

### LZW and PackBits

Natively on x86-64, the best of five runs, in memory (the program's own clock; `python3 -m tests.burn.test_lzw --bench`), on 4 MB of each: a picture (2048×2048 indices, smooth with shapes and 5 % noise), the repository's text repeated, random bytes and zeros, on a machine shared with other work (2026-11-24):

| Input | Codec | Size | Encode | Decode |
| --- | --- | --- | --- | --- |
| picture | GIF LZW | 54.5 % | 54 ms, 77 MB/s | 32 ms, 133 MB/s |
| picture | TIFF LZW | 54.5 % | 62 ms, 68 MB/s | 34 ms, 123 MB/s |
| picture | PackBits | 100.8 % | 19 ms, 225 MB/s | 6.4 ms, 655 MB/s |
| text | GIF LZW | 54.9 % | 59 ms, 68 MB/s | 34 ms, 116 MB/s |
| random | GIF LZW | 137.0 % | 66 ms, 61 MB/s | 39 ms, 102 MB/s |
| zeros | GIF LZW | 0.1 % | 28 ms, 142 MB/s | 6.6 ms, 605 MB/s |
| zeros | PackBits | 1.6 % | 4.7 ms, 851 MB/s | 4.2 ms, 951 MB/s |

Pillow on the same picture, saving and loading a file in memory (the C codecs, with Python's overhead around them): its own GIF encoder 46 ms and decoder 29 ms; libtiff's LZW 43 and 16 ms, PackBits 15 and 1.1 ms. So the LZW decoders are as fast as Pillow's GIF one and half as fast as libtiff's, which copies an entry's string with `memcpy` where this module pushes its bytes one by one. The first hash of the encoder, compress(1)'s `(byte << 5) ^ prefix`, clustered on text, whose bytes span few values: 472 ms for the text, Knuth's multiplier 59 ms.

### Tests

The module's cases are vectors made by Python's `zlib` and `gzip` and by hand (the error cases and the edge cases of incomplete and empty codes, each checked to be one Python's `zlib` accepts or rejects alike, for the same reason), and test functions for the streams: read in pieces of 1 to 100 bytes from inner streams that give 1 to 100 bytes a read, back references of 32768 bytes across the window, the bit buffer given back at a trailer, and the errors. `max_output` has cases at and one byte below each output's length, in stored and Huffman blocks, across gzip members and on 100 KB of zeros, and one below 0; a test function sums a gzip length past 2^32 ([[MYLA-423]]). With the compressor's, all 155 cases pass interpreted, natively, on aarch64 under qemu and on wasm32 under Node.

`tests/burn/test_compress.py` compresses text, random bytes, long runs and a mix of them with `gzip -1` to `-9`, `zlib.compress` at levels 0 to 9, raw DEFLATE at every level and with each strategy, smaller windows, a low memory level and several members, and decompresses each natively with the functions, as a stream, and as a stream over 1 to 13 bytes a read in reads of 1 to 997 bytes; a few interpreted. It corrupts 400 of them (a bit flipped, a byte changed or added, the data cut short) and checks that each fails where Python fails, with Python's output where it doesn't.

The compressor's cases (MYLA-352) are outputs checked against Python's `zlib` (the same bytes as zlib's where zlib's chains reach, the empty stream, stored blocks, the headers of each container), the Huffman code's lengths with and without the limit, the run-length coding of a header and the cost of a stored block; and test functions: inputs of six kinds at levels of each kind through every container and back, the sizes of the levels and of stored blocks, a writer given its input in pieces of 1 to 70000 bytes making what the functions make, and flushes. All they pass interpreted, natively, on aarch64 under qemu and on wasm32 under Node, among the module's 155 cases.

`tests/burn/test_archive.py` compresses text, random bytes, long runs, a mix of them and matches exactly 32768 bytes back (and one byte further) at every level, in each container, with the functions and with a writer given pieces of 1 to 9973 bytes, and 3 MB of text, and decompresses each with Python's `zlib`, `gzip -d` and this module; the output may be at most 2 % bigger than zlib's at the same level (it is smaller on text). It gunzips 1 GiB of zeros in 1 MB with a `max_output` of 1 MiB, in a process limited to 256 MiB of address space, built plain and `--checked`: `TooLarge`.

LZW and PackBits ([[MYLA-958]]) have cases on each function: vectors from Pillow's GIF and libtiff's TIFF encoders and by hand (a clear and an end code alone, the entry a code is about to add, no clear code first, no end code, bits after it, a code past the table and an entry right after a clear, minimum code sizes outside 1 to 8, the old LZW of TIFF 5.0, PackBits' -128, its longest repeat and runs cut short), `max_output` at and one byte below the output in a literal and in an entry's string and below 0; and test functions: inputs of six kinds and of every minimum code size from 2 to 8 through both LZWs and PackBits and back, a table that fills up without a clear (the encoder made to defer it), and GIF's LZW with 8 bits read as TIFF's old LZW. All pass interpreted, natively and on wasm32 under Node.

`tests/burn/test_lzw.py` decodes a corpus vendored in `tests/burn/data/lzw/` (`--vendor` makes it again with Pillow, ImageMagick and ffmpeg): the LZW data of GIF images by Pillow (minimum code size 8, interlaced and not) and by ImageMagick (2 to 8), and the LZW and PackBits strips of TIFF images, grey, RGB, random RGB and bilevel, by libtiff (through Pillow) and by ffmpeg; each must give the bytes those tools decode, and `TooLarge` a byte below. It encodes empty input, a byte, random bytes, 200,000 zeros, runs of 1 to 300, periodic bytes, 300 KB of the repository's text, a picture and pairs, for GIF at the minimum code sizes 2, 3, 5, 7 and 8; each must come back through this module, through a decoder written in the test from the specifications, and through Pillow inside a GIF or TIFF file it builds. It mutates the corpus 3,000 times (cut short, bits flipped, bytes changed or added, random bytes, another minimum code size, a small `max_output`): each must give what the test's decoder gives, the same bytes or the same error, built plain and `--checked` alike, never a runtime error. The encoders run interpreted too.

## Archive

From [[Language/Standard-library/Archive]].

**std.archive**

- tar archives, read and written, and zip archives, read ([[MYLA-352]]). The compression around them is [[Language/Standard-library/Compress]].

**Entries**

- `uid`, `gid: int64`; `uname`, `gname: str`: The owner (tar; 0 and empty in zip). An `int64`, as a tar id may be 2^31 or more (`4294967294`, `nobody` on some systems; [[MYLA-423]])

**tar**

- `TarReader`'s `next_entry` and `take` are the steps of its `next`, public only because a method can't be private yet ([[MYLA-433]]); a program has no need of them.
- Reading takes what GNU tar and Python write: ustar and its prefix, pax headers (`x`, and the global `g`, whose records hold for every entry after it), GNU's long names and links (`L`, `K`: `tar --format=gnu`, GNU tar's default) and its base-256 numbers, and the old v7 headers (a file whose name ends with `/` is a directory). A header's checksum is checked, unsigned or signed as old tars summed it, and its number fields (mode, owner, size, time) must be numbers, octal or base 256, in every header, a pax header's and a long name's too, as Python's `tarfile` and GNU tar have them. A pax `size` is the data's length; `mtime` keeps the whole seconds; `size`, `uid` and `gid` are integers. A number that doesn't fit an `int64`, in a header or a pax record (`mtime=99999999999999999999999999`), is `BadHeader`, as GNU tar refuses it (D184; Python's `tarfile` reads a pax time as a float, and a pax number that isn't one as 0). Only files and the types tar doesn't know have data, as in Python's `tarfile`. A pax header or a long name must have an entry after it, and a pax record a key (`7 =abc` is `BadHeader`). An entry of 2^31 bytes or more, up to ustar's 8 GiB - 1, is `TooLarge`: its data would be a list, which holds fewer bytes ([[MYLA-550]]; it was `BadHeader`). The archive ends at a zero block or at the end of the input after a whole entry, whose padding may be missing.

**zip**

- `zip_read(b: [uint8], max_output: int = 0x7FFFFFFF) -> Result<[Entry], ArchiveError>`: Every entry of the archive `b` with its data; a symbolic link's target is its `link`. Entries whose sizes add up to more than `max_output` bytes are `TooLarge`, before any data is read, and each is decompressed as `zip_data` does, so the entries take no more memory than `max_output`: a caller that reads an archive it was sent passes the most it will take, as for `compress.gunzip`. A `max_output` below 0 is a runtime error ([[MYLA-550]]: without the limit, 3 MB that stood for three entries of 1 GiB were `out of memory`)
- `zip_data(b: [uint8], f: ZipFile, max_output: int = 0x7FFFFFFF) -> Result<[uint8], ArchiveError>`: The data of one entry, decompressed, its length and CRC-32 checked. An entry whose `size` is more than `max_output` is `TooLarge`, before its data is read; a deflate entry is decompressed up to its `size` and no further (more data is `LengthMismatch`), so no entry takes more memory than its directory says. A `max_output` below 0 is a runtime error ([[MYLA-423]])
- A zip archive is read from its end: the end of the central directory (after a comment of up to 65535 bytes), then the directory, then each entry's local header and data. Bytes before the archive, as a self-extracting program has, are allowed: the offsets move with them. A deflate entry must be one whole DEFLATE stream (Python's `zipfile` takes one that stops short of its end, if the CRC is right). An entry made on Unix has its mode and kind (a directory, a symbolic link) from the high bits of its external attributes; another one is a directory if its name ends with `/`. The time is an extended-timestamp field's (0x5455, which `zip` writes) if there is one, else the MS-DOS time, which is local time, taken as UTC. A name is its bytes, UTF-8 or not. ZIP64 archives, encrypted entries and methods other than stored and deflate are errors; writing zip isn't there yet. A number of the directory that points outside the archive, whatever its size, is an error (`BadHeader`, `Truncated`), never an overflow (D184).

**Errors**

- `ArchiveError` is a bare enum (D168), with `message()`, `Format` and `Eq` (two errors are equal when their messages are).

### Tests

The module's cases are tar fields and numbers (octal, base 256, pax records and their lengths, the split of a long name), safe and unsafe names, and zip archives written by Python's `zipfile`, whole, cut short and with a byte changed; and test functions: entries of every kind and field, names and a link too long for ustar among them, written and read back whole and from a stream that gives 1 to 700 bytes a read; the bytes of the headers; GNU's long names and a global pax header made by hand; a zip directory, a prefix before the archive, and an encrypted entry and an unknown method. [[MYLA-423]] added numbers at and past `int64`'s ends (base 256, pax records, the review's 26-digit `mtime`), owners of 2^31 and more in GNU's and pax's forms written and read back, headers whose numbers aren't numbers, a pax header with no entry after it, and `zip_data`'s `max_output` and directory numbers out of range; [[MYLA-550]] `zip_read`'s `max_output`, entries of 2^31 bytes and of ustar's largest size, and a pax record without a key. All 118 cases pass interpreted, natively, on aarch64 under qemu and on wasm32 under Node.

`tests/burn/test_archive.py` lists, natively, tar files that GNU tar 1.35 made in the gnu, posix, ustar and v7 formats and that Python's `tarfile` made in its GNU, PAX and USTAR formats, plain and gzipped (those also through `gzip_reader`), and zip files that `zipfile` made, stored and deflated at every level, and that `zip -0`, `-6` and `-9` made; the tree has names longer than 100 and 255 bytes, a non-ASCII name, files of 0, 512 and 513 bytes, an empty directory, and symbolic and hard links. Each listing must be Python's. It writes a tar file, plain and through a gzip writer at four levels, that `tarfile` must read as written and `tar -x` must extract; and changes a bit of 60 zip entries' data, each of which must fail where Python fails. A few run interpreted.

Its fuzz tests ([[MYLA-423]]) run a driver built plain and one built `--checked` on each input, which must give the same output, and a failure must be the driver's own error, not a runtime error (D184): 400 tar files with a field of a header changed (a number, digit by digit, in octal or in base 256; a name, a link, an owner, the type, the prefix, the magic), its checksum made again seven times in eight, or cut short; 250 PAX archives that `tarfile` wrote with records of odd values (numbers past `int64`'s ends, fractions, `1e5`, `+5`, `1_000`, an Arabic digit, empty), every third with a byte of its records changed; 150 zip files with a byte of their central directory changed; and the 60 zip entries above. A tar file std.archive reads, Python's `tarfile` must read with the same listing; std.archive may refuse one `tarfile` reads (a number past `int64`, a number in a looser form, a header after the first that `tarfile` takes for the end of the archive). Python's quirks are left out of the changes: `tarfile` joins a prefix whatever the magic says, takes `S` and `X` for its own formats, gives an extended header's records to the entry after a long name, and after an extended header takes a v7 file whose name ends in `/` for a file and cuts the `/`s off any path. Of 4000 changed headers, none disagreed.

## Checksum

From [[Language/Standard-library/Checksum]].

**std.checksum**

- FNV-1a, CRC-32 and Adler-32 ([[MYLA-327]]). They were std.hash's until [[MYLA-359]] moved them here (D166): std.hash is in every program, as the `Hash` trait builds on it, and a program that wants a checksum imports this module. It imports nothing.
- None of these is cryptographic; [[MYLA-328]]'s `std.digest` has the cryptographic hashes, and std.hash the `Hasher` and wyhash.

### How they work

FNV-1a xors each byte into the state and multiplies by the prime (Fowler, Noll and Vo's), 32 or 64 bits: simple and short, but a byte at a time, so slower than wyhash on long input.

CRC-32 is CRC-32/ISO-HDLC, the one of zlib, gzip, PNG, zip and Ethernet: the reflected polynomial `0xEDB88320`, the register started at and xored with `0xFFFFFFFF`, so `crc32("123456789")` is `0xCBF43926`. It's table-driven. From 2048 bytes on it reads eight bytes at a time ("slicing by 8"), with seven more tables derived from the first when the call starts; below that, one table, a byte at a time.

Adler-32 is zlib's, so `adler32("Wikipedia")` is `0x11E60398`. It reduces its two sums modulo 65521 once every 5552 bytes, the most after which they still fit 32 bits. Note the different starting values of the incremental forms, as in zlib: 0 for `crc32_update`, 1 for `adler32_update`.

### Speed

Natively on x86-64, the best of five runs over 100 MB (100,000,000 bytes), on a machine shared with other work (measured in std.hash, [[MYLA-327]]):

| Function | `str` | `[uint8]` |
| --- | --- | --- |
| `fnv1a32` | 953 MB/s | 952 MB/s |
| `fnv1a64` | 933 MB/s | 948 MB/s |
| `crc32` | 1167 MB/s | 1084 MB/s |
| `adler32` | 1329 MB/s | 1335 MB/s |

A CRC-32 of a short string takes about 60 ns (2026-11-09, `f9dd79f`), most of it building the table, which Myla can't keep in a constant. Every byte is read with a bounds check, which bounds all of these: FNV-1a's chain of multiplications is the slowest. std.compress keeps its own CRC-32 and Adler-32 over a range of a list, as these take a whole one ([[MYLA-376]]).

### Tests

The vectors are published ones: FNV's reference values, the CRC-32 check value and zlib's results; a model of FNV-1a in Python gives the rest. Test functions check that the `str` and `[uint8]` forms agree at every length up to 130 and over 10,000 bytes, that an incremental checksum doesn't depend on how the input is split, that the fast paths agree with the byte-at-a-time ones, and that the CRC table is the register after each byte computed bit by bit.

## Digest

From [[Language/Standard-library/Digest]].

**std.digest**

- Message digests ([[MYLA-328]]): MD5 (RFC 1321), SHA-1, SHA-224, SHA-256, SHA-384 and SHA-512 (FIPS 180-4), and HMAC (RFC 2104) over any of them. A digest takes bytes and gives bytes; the `_hex` functions take a string's bytes and give lower-case hex. MD5 and SHA-1 are broken as signatures: use them for checksums, Git's object ids and puzzles, SHA-256 or SHA-512 for anything an attacker chooses.

**Hashers**

- `compress` and `close`, methods of each hasher, are its own steps (a block taken in; the padding `finish` gives a copy), public only because a method can't be private yet ([[MYLA-433]]); a program has no need of them.

### Speed

Advent of Code's own MD5 dominated three of its six slowest days ([[Project/AoC-2015-2021]]), so the module is tuned for the native code generator as it is: a hasher keeps one block of 16 words and allocates nothing per block, MD5's, SHA-1's and SHA-256's rounds are unrolled onto locals, and no operator in them has two compound operands, which the code generator would keep one of on the stack. Measured natively on x86-64 (a shared 2.1 GHz Xeon, best of five), 100 MB through `update` and the 2016 Day 5 workload of 2 million `md5_hex(f"abc{i}")`:

| | std.digest | coreutils | AoC's `md5.my` |
| --- | --- | --- | --- |
| MD5 | 287 MB/s | 690 MB/s | 178 MB/s |
| SHA-1 | 305 MB/s | 1470 MB/s (SHA-NI) | |
| SHA-256 | 171 MB/s | 1340 MB/s (SHA-NI) | |
| SHA-512 | 214 MB/s | 670 MB/s | |
| 2 million short MD5s, in hex | 730 ms | | 1200 ms |

Python's `hashlib` takes 1100 ms for the 2 million short MD5s; the f-strings alone take 50 ms. Of the instructions left, about a third are the compression and a third the hex digits.
