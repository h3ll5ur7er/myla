# Notes on std compression

What [[Architecture/Reference-notes]] describes, for the pages named below.

[TOC]

## Compress

From [[Language/Standard-library/Compress]].

**std.compress**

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

**How it works**

- CRC-32 and Adler-32 are std.checksum's algorithms ([[Language/Standard-library/Checksum]]), written here over a part of the output, with the CRC's tables kept in the decoder. std.checksum's functions take a whole list and make the tables at each call, while the decoder sums its output a part at a time: slicing each part out for them took `gunzip` of the benchmark from 526 to 802 ms, and `gzip_reader` read 16 KiB at a time from 663 to 868 ms ([[MYLA-376]]). A form over a part of a list in std.checksum would let this module call it.

**The compressor**

- `Deflate` is zlib's algorithm. A hash of each position's next three bytes (the top 15 bits of their product with Knuth's multiplier) heads a chain of the earlier positions with that hash, in a table of 32768 heads and one of 32768 links, by position modulo 32768. A match search walks the chain, back to 32767 bytes, as far as the level's `chain` entries (a quarter of them once a match is `good`), and stops at a match of `nice` bytes; a candidate is compared byte by byte only once its bytes at the current best length and the one before it match. Levels 1 to 3 take the longest match at each position, and put its strings into the chains only if it is short; levels 4 to 9 match lazily: a match is written only if the next position has no longer one, else its first byte is a literal and the next position's match waits in its turn. A match of three bytes more than 4096 bytes back is a literal (zlib's `TOO_FAR`). The levels' numbers are zlib's table. Unlike zlib, a chain may end at position 0, so the bytes at the very start can be matched.

**Speed**

- `gzip_reader(fd_stream(0))`, each `read_str(65536)` (since D177 `read`) written to the standard output, `< file.gz > /dev/null` (the whole program): 1108 ms: 90 MB/s

**LZW and PackBits**

- Natively on x86-64, the best of five runs, in memory (the program's own clock; `python3 -m tests.burn.test_lzw --bench`), on 4 MB of each: a picture (2048×2048 indices, smooth with shapes and 5 % noise), the repository's text repeated, random bytes and zeros, on a machine shared with other work (2026-11-24):

**Tests**

- The module's cases are vectors made by Python's `zlib` and `gzip` and by hand (the error cases and the edge cases of incomplete and empty codes, each checked to be one Python's `zlib` accepts or rejects alike, for the same reason), and test functions for the streams: read in pieces of 1 to 100 bytes from inner streams that give 1 to 100 bytes a read, back references of 32768 bytes across the window, the bit buffer given back at a trailer, and the errors. `max_output` has cases at and one byte below each output's length, in stored and Huffman blocks, across gzip members and on 100 KB of zeros, and one below 0; a test function sums a gzip length past 2^32 ([[MYLA-423]]). With the compressor's, all 155 cases pass interpreted, natively, on aarch64 under qemu and on wasm32 under Node.
- The compressor's cases (MYLA-352) are outputs checked against Python's `zlib` (the same bytes as zlib's where zlib's chains reach, the empty stream, stored blocks, the headers of each container), the Huffman code's lengths with and without the limit, the run-length coding of a header and the cost of a stored block; and test functions: inputs of six kinds at levels of each kind through every container and back, the sizes of the levels and of stored blocks, a writer given its input in pieces of 1 to 70000 bytes making what the functions make, and flushes. All they pass interpreted, natively, on aarch64 under qemu and on wasm32 under Node, among the module's 155 cases.
- LZW and PackBits ([[MYLA-958]]) have cases on each function: vectors from Pillow's GIF and libtiff's TIFF encoders and by hand (a clear and an end code alone, the entry a code is about to add, no clear code first, no end code, bits after it, a code past the table and an entry right after a clear, minimum code sizes outside 1 to 8, the old LZW of TIFF 5.0, PackBits' -128, its longest repeat and runs cut short), `max_output` at and one byte below the output in a literal and in an entry's string and below 0; and test functions: inputs of six kinds and of every minimum code size from 2 to 8 through both LZWs and PackBits and back, a table that fills up without a clear (the encoder made to defer it), and GIF's LZW with 8 bits read as TIFF's old LZW. All pass interpreted, natively and on wasm32 under Node.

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

**Tests**

- The module's cases are tar fields and numbers (octal, base 256, pax records and their lengths, the split of a long name), safe and unsafe names, and zip archives written by Python's `zipfile`, whole, cut short and with a byte changed; and test functions: entries of every kind and field, names and a link too long for ustar among them, written and read back whole and from a stream that gives 1 to 700 bytes a read; the bytes of the headers; GNU's long names and a global pax header made by hand; a zip directory, a prefix before the archive, and an encrypted entry and an unknown method. [[MYLA-423]] added numbers at and past `int64`'s ends (base 256, pax records, the review's 26-digit `mtime`), owners of 2^31 and more in GNU's and pax's forms written and read back, headers whose numbers aren't numbers, a pax header with no entry after it, and `zip_data`'s `max_output` and directory numbers out of range; [[MYLA-550]] `zip_read`'s `max_output`, entries of 2^31 bytes and of ustar's largest size, and a pax record without a key. All 118 cases pass interpreted, natively, on aarch64 under qemu and on wasm32 under Node.
- Its fuzz tests ([[MYLA-423]]) run a driver built plain and one built `--checked` on each input, which must give the same output, and a failure must be the driver's own error, not a runtime error (D184): 400 tar files with a field of a header changed (a number, digit by digit, in octal or in base 256; a name, a link, an owner, the type, the prefix, the magic), its checksum made again seven times in eight, or cut short; 250 PAX archives that `tarfile` wrote with records of odd values (numbers past `int64`'s ends, fractions, `1e5`, `+5`, `1_000`, an Arabic digit, empty), every third with a byte of its records changed; 150 zip files with a byte of their central directory changed; and the 60 zip entries above. A tar file std.archive reads, Python's `tarfile` must read with the same listing; std.archive may refuse one `tarfile` reads (a number past `int64`, a number in a looser form, a header after the first that `tarfile` takes for the end of the archive). Python's quirks are left out of the changes: `tarfile` joins a prefix whatever the magic says, takes `S` and `X` for its own formats, gives an extended header's records to the entry after a long name, and after an extended header takes a v7 file whose name ends in `/` for a file and cuts the `/`s off any path. Of 4000 changed headers, none disagreed.

## Checksum

From [[Language/Standard-library/Checksum]].

**std.checksum**

- FNV-1a, CRC-32 and Adler-32 ([[MYLA-327]]). They were std.hash's until [[MYLA-359]] moved them here (D166): std.hash is in every program, as the `Hash` trait builds on it, and a program that wants a checksum imports this module. It imports nothing.
- None of these is cryptographic; [[MYLA-328]]'s `std.digest` has the cryptographic hashes, and std.hash the `Hasher` and wyhash.

**Speed**

- Natively on x86-64, the best of five runs over 100 MB (100,000,000 bytes), on a machine shared with other work (measured in std.hash, [[MYLA-327]]):
- A CRC-32 of a short string takes about 60 ns (2026-11-09, `f9dd79f`), most of it building the table, which Myla can't keep in a constant. Every byte is read with a bounds check, which bounds all of these: FNV-1a's chain of multiplications is the slowest. std.compress keeps its own CRC-32 and Adler-32 over a range of a list, as these take a whole one ([[MYLA-376]]).

## Digest

From [[Language/Standard-library/Digest]].

**std.digest**

- Message digests ([[MYLA-328]]): MD5 (RFC 1321), SHA-1, SHA-224, SHA-256, SHA-384 and SHA-512 (FIPS 180-4), and HMAC (RFC 2104) over any of them. A digest takes bytes and gives bytes; the `_hex` functions take a string's bytes and give lower-case hex. MD5 and SHA-1 are broken as signatures: use them for checksums, Git's object ids and puzzles, SHA-256 or SHA-512 for anything an attacker chooses.

**Hashers**

- `compress` and `close`, methods of each hasher, are its own steps (a block taken in; the padding `finish` gives a copy), public only because a method can't be private yet ([[MYLA-433]]); a program has no need of them.
