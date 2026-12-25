# Details of files, collections and numbers

What [[Architecture/Reference-notes]] describes, from the second pass over the specialised pages ([[MYLA-1784]]): the sentences and table cells of the reader-facing pages, as they were at `79fd1cf7`, whose substance is on no other page after the pages were rewritten. They are limits, formats, algorithms and behaviour in corner cases, for whoever changes the module.

[TOC]

## Compress

- Make data smaller and unpack it again. `gzip` is for `.gz` files and web servers, `zlib` is used inside other formats such as PNG, `deflate` is the compression both contain. [LZW and PackBits] are for GIF and TIFF pictures. For archives with several files, see [[Language/Standard-library/Archive]].
- Each takes the whole compressed input and gives the whole output. The input must be exactly one stream: bytes after its end are `TrailingData`.
- `inflate(b: [uint8], max_output: int = 0x7FFFFFFF) -> Result<[uint8], CompressError>`: The raw DEFLATE stream `b` (RFC 1951) decompressed
- `gunzip(b: [uint8], max_output: int = 0x7FFFFFFF) -> Result<[uint8], CompressError>`: The gzip data `b` (RFC 1952) decompressed: every member, one after the other. Zero bytes after a member are padding, as for `gzip`
- `zlib_decompress(b: [uint8], max_output: int = 0x7FFFFFFF) -> Result<[uint8], CompressError>`: The zlib stream `b` (RFC 1950) decompressed
- The names are the operations' usual ones; [compressing] has the other direction. A `str` read from a file is turned into bytes with `bytes.from_str` ([[Language/Standard-library/Bytes]]).
- A `Decoder<R>` is a `Read` stream ([[Language/Standard-library/Io]]) of what the compressed stream `R` gives decompressed, so a file or a pipe is decompressed as it is read, in a window of 32 KiB, whatever its length. It owns its inner stream, as `buffered` does, and reads it in chunks of 32 KiB, so the inner stream is read past the end of the compressed data.
- `inflate_reader<R: Read>(r: R) -> Decoder<R>`: Raw DEFLATE; the stream ends where DEFLATE's ends, and the bytes after it are left unread (in the decoder's chunk)
- `gzip_reader<R: Read>(r: R) -> Decoder<R>`: gzip, member after member, to the end of `r`; anything there but another member or zero padding is `TrailingData`
- `zlib_reader<R: Read>(r: R) -> Decoder<R>`: zlib; the stream ends where zlib's ends
- `d.read(n)`: `Read`: up to `n` bytes of the output, `[]` at its end; `io.buffered(d)` reads it as text, by lines
- `d.error() -> Option<CompressError>`: Why a read failed
- `Read` gives an `IoError`, so a read of corrupt data fails with `IoError.InvalidInput`, and `error()` says what was wrong; a failure of the inner stream is its own `IoError` (and `error()` is `Io` of it). A failure stays: every later read gives it again, and output decoded before it isn't given. `read_to_end` gives the `CompressError` itself.
- `io.copy` takes the decoder by value, so the caller's `d` can't say why it failed; a loop over `d.read(n)` can.
- The level is zlib's: 0 stores the bytes as they are, 1 is the fastest, 9 the smallest, 6 the default; a level below 0 is 6 (zlib's -1), one above 9 is 9. Compressing can't fail.
- `deflate(b: [uint8], level: int = 6) -> [uint8]`: The raw DEFLATE stream (RFC 1951) of `b`
- `gzip(b: [uint8], level: int = 6) -> [uint8]`: gzip data (RFC 1952) of `b`: one member, without a name or a time (0), the system "unknown" (255)
- `zlib_compress(b: [uint8], level: int = 6) -> [uint8]`: The zlib stream (RFC 1950) of `b`, without a preset dictionary
- An `Encoder<W>` is a `Write` stream ([[Language/Standard-library/Io]]) that compresses what is written to it and writes the compressed bytes to the stream `W` it owns, so a file is compressed as it is written, whatever its length. It gathers 64 KiB of input before it compresses, and 64 KiB of output before it writes; it keeps the input of the block it is gathering and the 32 KiB window before it. What the functions make and what a writer makes of the same bytes, in pieces of any size, are the same bytes, unless it was flushed.
- `e.write(b)`: `Write`: the bytes taken; an error is the inner stream's. Text through `io.buffered_writer(e)` and its `write_str`, or `bytes.from_str`
- `e.flush()`: `Write`: everything written so far compressed and written, ending with an empty stored block, as zlib's `Z_SYNC_FLUSH` does, so the output so far decodes to all of the input so far; then the inner stream flushed. Each flush costs a few bytes and the block it ends
- `e.finish() -> Result<W, IoError>`: The end of the stream (the last block, the trailer) written, and the inner stream, flushed. Nothing finishes an `Encoder` when the program ends: finish it
- `io.copy` flushes the writer it is given once at its end, which costs five bytes here.
- `lzw_decode_gif(b: [uint8], min_code_size: int, max_output: int = 0x7FFFFFFF) -> Result<[uint8], CompressError>`: The bytes (palette indices) the LZW data `b` of a GIF image stands for: its sub-blocks' bytes joined without their lengths, and the minimum code size the file gives before them (1 to 8, else `BadCodeSize`)
- `lzw_encode_gif(b: [uint8], min_code_size: int) -> [uint8]`: The LZW data of the indices `b` for a GIF image of that minimum code size: 2 to 8, each byte below `1 << min_code_size` (else a runtime error, `compress.lzw_encode_gif: min_code_size 1 is not 2 to 8`, `compress.lzw_encode_gif: byte 4 doesn't fit min_code_size 2`). The file holds it in sub-blocks of at most 255 bytes
- `lzw_decode_tiff(b: [uint8], max_output: int = 0x7FFFFFFF) -> Result<[uint8], CompressError>`: The bytes a TIFF strip or tile compressed with LZW (compression 5) stands for
- `lzw_encode_tiff(b: [uint8]) -> [uint8]`: The LZW data of `b` for a TIFF strip or tile
- `packbits_decode(b: [uint8], max_output: int = 0x7FFFFFFF) -> Result<[uint8], CompressError>`: The bytes the PackBits data `b` (TIFF's compression 32773, also MacPaint's, PSD's and ICNS's) stands for
- `packbits_encode(b: [uint8]) -> [uint8]`: The PackBits data of `b`
- `max_output` bounds each decoder as it bounds `inflate`: more output is `TooLarge`, checked before a string or a run is copied, so a stream that stands for more takes no more memory than the limit. An image decoder passes the size its header gives. Below 0 it is a runtime error (`compress.lzw_decode_gif: max_output -1 is below 0`).
- **LZW.** A code is a literal (below `clear = 1 << min_code_size`, 256 for TIFF), the clear code `clear`, the end code `clear + 1`, or an entry of the table, from `clear + 2` up: each code after the first since a clear adds an entry, the previous code's string and the first byte of its own. A code may be the entry it is about to add (the string of the previous code and its first byte, "KwKwK"); any later code is past the table, `BadCode`, and so is an entry right after a clear. Codes are `min_code_size + 1` bits wide after a clear and grow by a bit, up to 12, once the next entry is `1 << width` (GIF) or one before it (TIFF's "early change"). The two forms differ only there and in the bits' order:
- GIF: TIFF: TIFF 5.0's old LZW
- Bits of a code: the lowest first (LSB): the highest first (MSB): LSB
- A wider code: when the next entry is `1 << width`: one entry earlier: when the next entry is `1 << width`
- Minimum code size: the file's, 1 to 8 (2 to 8 written): 8: 8
- `lzw_decode_tiff` reads the old LZW of TIFF 5.0, which some old files still hold, when the strip's first byte is 0 and its second's lowest bit is 1: that is a clear code (256) written LSB-first, where the MSB-first clear code starts with the byte 0x80. libtiff detects it the same way.
- A decoder takes what the encoders of the wild write. A table full at 4096 entries stays as it is, its codes still in use, until a clear code comes (the "deferred clear"); codes stay 12 bits wide. The data ends with the end code, and whatever follows it in the stream is ignored, or where the input ends, with or without the end code and with the bits of a part code left over, as libtiff and browsers read it; an image decoder that counts its pixels sees a short stream for what it is. A stream needn't start with a clear code.
- The encoders write a clear code first, the longest string the table has at each step, a clear code once the table is full (4096 entries for GIF; for TIFF before the 4094th, as libtiff does, so no code needs 13 bits), and the end code. A pair (an entry, the next byte) is found in a hash of 8192 slots, probed in turn, the hash Knuth's multiplier's top 13 bits; a clear empties it.
- **PackBits.** A header byte `n`, as an `int8`, is followed by `n + 1` bytes as they are (0 to 127) or by one byte to repeat `1 - n` times (-127 to -1); -128 is a byte to skip. A run cut short by the end of the input is `Truncated`. `packbits_encode` writes a run of three or more equal bytes as a repeat of up to 128, a pair as a repeat only where no literal run is pending (inside one it costs as much as a repeat and ends no run), and the rest as literal runs of up to 128 bytes, so its output is never longer than the input and a byte for each 128 bytes of it. TIFF compresses each row on its own: the caller passes one row at a time.
- `Truncated`: The input ended inside the stream (a PackBits run cut short)
- `BadHeader`: Not a gzip or zlib header: the magic bytes, a method other than DEFLATE, reserved gzip flags, zlib's header check, a window over 32 KiB
- `PresetDictionary`: A zlib stream that needs a preset dictionary (FDICT), which this module doesn't take
- `BadBlockType`: A block of the reserved type 3
- `BadStoredLength`: A stored block whose length and its complement don't match
- `BadCodeLengths`: A dynamic block's code lengths: more than 286 or 30 codes, a repeat with nothing to repeat or past the end, lengths that over-subscribe a code, or leave it incomplete but for a single code of length 1, no code for the end of the block. A distance code with no lengths at all is allowed: its block has only literals
- `BadCode`: Bits that aren't a code of the block, or a symbol DEFLATE doesn't define (lengths 286 and 287, distances 30 and 31); an LZW code past its table
- `DistanceTooFar`: A distance back past the start of the output (of the member, for gzip)
- `ChecksumMismatch`: The CRC-32 (gzip) or Adler-32 (zlib) of the output, or gzip's header CRC, isn't the stream's
- `TooLarge`: More output than the function's `max_output`
- `BadCodeSize`: A GIF LZW minimum code size outside 1 to 8
- The rules are zlib's, so `gzip`, Python's `zlib` and this module accept and reject the same streams: the burn test checks 400 corrupted ones, each read three ways. Python's `gzip` module alone is more lenient: it ignores the header's CRC and its reserved flags. A gzip header's fields (name, comment, time, extra field) are checked as far as they have checks and skipped.

## Archive

- An `Entry` is one member of an archive, tar's or zip's. Its fields are public: make one with `file`, `dir` or `symlink`, then set the others.
- `name: str`: The path inside the archive, its parts split by `/` whatever the system, without a `/` at its end for a directory
- `kind: EntryKind`: `File`, `Dir`, `Symlink`, `Hardlink`, or `Other(flag)`: another tar type by its typeflag, a device (`3`, `4`), a FIFO (`6`), GNU's sparse files (`S`)
- `mtime: int64`: The modification time, seconds since 1970 (UTC)
- `data: [uint8]`: A file's bytes (empty for the other kinds)
- `tar_reader<R: Read>(r: R) -> TarReader<R>`: The entries of the archive the stream `r` reads, one at a time: `Iterator<Result<Entry, ArchiveError>>`, an error once, then the end. A `.tar.gz` is `tar_reader(compress.gzip_reader(f))`
- `tar_writer<W: Write>(w: W) -> TarWriter<W>`: A writer of an archive to the stream `w`: `t.add(e) -> Result<(), ArchiveError>` writes an entry, `t.finish() -> Result<W, ArchiveError>` the end of the archive, and gives back `w`, flushed. A `.tar.gz` is `tar_writer(compress.gzip_writer(f, 9))`, then `finish` both
- Writing is POSIX's ustar, as `tar --format=pax` and Python's `tarfile` write it. A directory's name gets its `/`. The archive ends with two zero blocks; it isn't padded to tar's records of 10240 bytes, which no reader needs. A name that is empty or holds a NUL byte, or a link that holds one, is `BadName`.
- `zip_list(b: [uint8]) -> Result<[ZipFile], ArchiveError>`: The central directory: each entry's `name`, `kind`, `mode`, `mtime`, `method` (0 stored, 8 deflate), `flags`, `crc`, `size`, `csize` (compressed) and `offset` (of its local header), without reading its data
- The whole archive must be there before it can be read, because its table of contents is at the end. Entries that are stored or deflated work; encrypted ones, ZIP64 archives and other methods are errors, and writing zip isn't available. Times without a time zone are taken as UTC. A name is given as its bytes, which old programs didn't always write as UTF-8.
- Extracting is the caller's work, through std.path and std.fs, because only the caller knows where and how. Names come from the archive, so a name may try to leave the directory: `../../etc/passwd`, `/etc/passwd`, or on Windows `C:\boot.ini` and `..\x`.
- `is_safe_name(name: str) -> bool`: Whether `name` stays under a directory it is joined to: it isn't empty and holds no NUL byte, doesn't start at a root (`/`, `\`) or with a drive (`C:`), and no part of it is `..`; both `/` and `\` split it into parts, as Windows reads a path
- `safe_path(dir: str, name: str) -> Result<str, ArchiveError>`: `path.join(dir, name)` if the name is safe, else `UnsafeName`
- A symbolic link can still point outside: check its `link` with `is_safe_name` too, or don't make links.
- `Truncated`: The archive ends inside a header or an entry's data
- `BadHeader`: A tar header whose checksum is wrong or whose numbers aren't numbers, a pax record that isn't one, a number past `int64`; a zip record without its signature, or whose lengths point outside the archive
- `BadName`: An entry to write whose name is empty or holds a NUL byte, or whose link holds one
- `Zip64`: A ZIP64 archive (more than 65535 entries, or past 4 GiB)
- `Unsupported(method)`: A zip entry compressed by another method than stored and deflate
- `ChecksumMismatch`: A zip entry's CRC-32 isn't its data's
- `LengthMismatch`: A zip entry's data isn't as long as its directory says
- `Compress(CompressError)`: A zip entry's DEFLATE data that doesn't decompress
- `TooLarge`: `zip_data`: an entry longer than its `max_output`; `zip_read`: entries together longer than its `max_output`; tar: an entry of 2^31 bytes or more, which a list can't hold

## Digest

- The functions that end in `_hex` take a text and give hexadecimal text; the others take and give bytes.
- Each digest is a type, started by a function (Myla has no static methods): `new_md5() -> Md5`, `new_sha1() -> Sha1`, `new_sha256() -> Sha256`, `new_sha224() -> Sha256`, `new_sha512() -> Sha512`, `new_sha384() -> Sha512`. A hasher is a value: copying one copies what it has taken in, so two messages with a common prefix can share its work.
- `h.update(data: [uint8])`: Adds the bytes; needs a `var` place
- `h.finish() -> [uint8]`: The digest of everything added so far; `h` itself doesn't change, so it can take more
- `h.block_size() -> int`: The block HMAC pads its key to: 64 bytes, 128 for SHA-384 and SHA-512
- The trait `Digest` has `update`, `finish` and `block_size`, and all four types implement it: a generic function over digests takes a `D: Digest`.
- `md5(data: [uint8]) -> [uint8]`, `md5_hex(s: str) -> str`: 16 bytes, 32 hex digits
- `hmac(d: D, key: [uint8], msg: [uint8]) -> [uint8]`: The HMAC of `msg` under `key` with the digest of `d`, a new hasher (`D: Digest`): `hmac(new_sha384(), key, msg)`. A key longer than the block is hashed first
- `hmac_md5(key, msg)`, `hmac_sha1`, `hmac_sha256`, `hmac_sha512`: `hmac` with that digest
- `hmac_md5_hex(key: str, msg: str) -> str`, `hmac_sha1_hex`, `hmac_sha256_hex`, `hmac_sha512_hex`: The same of two strings' bytes, in hex
- **Big files**: feed a hasher piece by piece with `update` instead of reading the file whole.
- **Comparing**: `sha256_hex` gives small letters; convert before you compare with a digest written in capitals.

## Checksum

- Every function takes a `str`, and its `_bytes` form a `[uint8]`; the two give the same result for the same bytes.
- `fnv1a32(s) -> uint32`, `fnv1a32_bytes(b)`: FNV-1a, 32 bits
- `fnv1a64(s) -> uint64`, `fnv1a64_bytes(b)`: FNV-1a, 64 bits
- `crc32(s) -> uint32`, `crc32_bytes(b)`: CRC-32 as zlib, gzip, PNG and zip compute it
- `crc32_update(crc: uint32, s) -> uint32`, `crc32_update_bytes(crc, b)`: The CRC of more bytes: start from 0, and `crc32_update(crc32(a), b)` is `crc32(a + b)`
- `adler32(s) -> uint32`, `adler32_bytes(b)`: Adler-32 as zlib computes it (RFC 1950)
- `adler32_update(adler: uint32, s) -> uint32`, `adler32_update_bytes(adler, b)`: Start from 1, not 0; `adler32_update(adler32(a), b)` is `adler32(a + b)`
- **Different starts**: the first `crc` for `crc32_update` is 0, the first `adler` for `adler32_update` is 1.

## Glob

- A pattern is matched one component at a time, the components being what the slashes separate. So a `/` in a path is matched only by a `/` in the pattern, and `*` stays inside one name.
- `?`: One character (a UTF-8 character, not a byte)
- `[abc]`, `[a-z]`: One character of the set; a `]` first and a `-` first or last are members
- `**`: A whole component that is `**`: any number of components, none included. `a/**/z` matches `a/z` and `a/b/c/z`; inside a name, `**` is `*`
- As in shells, a name that starts with `.` is matched only by a component that starts with a literal `.`: `*`, `?` and a set don't match its first character, and `**` doesn't go through such a directory. So `*` doesn't match `.hidden`, `.*` does, and `**/*.my` doesn't match `.git/x.my`. A `[` without its `]` is literal, and so is a `\` at the end.
- Both the pattern and the path must be absolute, or both relative. Empty components don't count, so `a//b/` is `a/b`; `.` and `..` are names like any other (normalize with `std.path` first if you need them resolved).
- `compile(pattern: str) -> Pattern`: The pattern compiled, to match many paths with
- `Pattern.matches(self, path: str) -> bool`: The same as `matches`, without compiling the pattern again
- `walk(dir: str) -> Result<[str], IoError>`: Every path below the directory `dir`, relative to it, hidden ones included. A directory comes before what it holds, and the names of each directory are sorted by their bytes: `a`, `a/b`, `a-c`, `a.txt`. A symbolic link is listed but not gone into. A directory that isn't there, isn't one or can't be read is an error
- `walk_with(dir: str, follow_links: bool) -> Result<[str], IoError>`: `walk`, going into links to directories when `follow_links`, but not into a directory the walk is already in: a link back up is listed, and what is below it isn't
- `glob(pattern: str) -> Result<[str], IoError>`: The paths that match `pattern`, below the working directory, in the order of `walk`. An absolute pattern searches from the root and gives absolute paths

## Deque

- `d.len() -> int`, `d.is_empty() -> bool`: The number of elements; whether there are none

## Heap

- `Heap<T>` orders the values themselves: smallest first, or largest first when made with `max_new` or `max_of`.
- `KeyedHeap<T>` orders any values by a number you give with each.
- `max_new<T: Ord>() -> Heap<T>`: An empty heap that gives the greatest value first
- `h.pop() -> Option<T>`: Takes the least element (the greatest, of a max-heap), in O(log n); `None` when the heap is empty. Needs a `var` place
- `h.peek() -> Option<T>`: The element `pop` would take, left in place
- `h.len() -> int`, `h.is_empty() -> bool`: The number of elements; whether there are none
- `h.into_sorted() -> [T]`: The elements in the order `pop` gives them: ascending, or descending for a max-heap; a heapsort, in O(n log n)
- `k.pop() -> Option<(int64, T)>`: Takes a value of the least priority, with its priority. Needs a `var` place
- `k.peek() -> Option<(int64, T)>`: The entry `pop` would take, left in place
- `k.len() -> int`, `k.is_empty() -> bool`: The number of entries; whether there are none
- `max_new` and `max_of` make a heap that gives the largest first. The values go in and come out as they are.
- **The largest priority first** in a keyed heap: push `-priority`.

## Btree

- `m.insert(k: K, v: V) -> Option<V>`: Sets `k` to `v`, in O(log n); the value `k` had, if it was there. Needs a `var` place
- `m.contains(k: K) -> bool`: Whether `k` is there
- `m.len() -> int`, `m.is_empty() -> bool`: The number of keys; whether there are none
- `m.first() -> Option<(K, V)>`, `m.last() -> Option<(K, V)>`: The least key and its value; the greatest
- `m.floor(k: K) -> Option<(K, V)>`: The greatest key not greater than `k`, and its value
- `m.ceiling(k: K) -> Option<(K, V)>`: The least key not less than `k`, and its value
- `m.range(lo: K, hi: K) -> [(K, V)]`: The keys from `lo` up to but not including `hi`, with their values, in order; none when `hi` isn't greater than `lo`. O(log n) and then the keys found
- `m.keys() -> [K]`, `m.values() -> [V]`, `m.items() -> [(K, V)]`: The keys in order, the values in their keys' order, both together
- `m.pop_first() -> Option<(K, V)>`, `m.pop_last() -> Option<(K, V)>`: Takes the least key and its value; the greatest. Need a `var` place
- `s.insert(x: T) -> bool`: Adds `x`; true if it wasn't there. Needs a `var` place
- `s.remove(x: T) -> bool`: Removes `x`; true if it was there. Needs a `var` place
- `s.len() -> int`, `s.is_empty() -> bool`: The number of elements; whether there are none
- `s.first() -> Option<T>`, `s.last() -> Option<T>`: The least element; the greatest
- `s.floor(x: T) -> Option<T>`, `s.ceiling(x: T) -> Option<T>`: The greatest element not greater than `x`; the least not less than `x`
- `s.pop_first() -> Option<T>`, `s.pop_last() -> Option<T>`: Takes the least element; the greatest. Need a `var` place
- `s.difference(other) -> SortedSet<T>`: The elements of `s` that `other` hasn't, in O(n + m)
- `s.is_subset(other) -> bool`: Whether every element of `s` is in `other`

## Bitset

- A set made by `new()` or `of(…)` grows as needed; one made by `fixed(n)` holds 0 to `n - 1` only.
- `b.insert(i: int) -> bool`: Adds `i`; true if it wasn't there. A growable set grows; a fixed set fails for an `i` it can't hold, and every set for a negative `i`, as a list index out of bounds does. Needs a `var` place
- `b.toggle(i: int) -> bool`: Removes `i` if it is there, else inserts it; true if it is there now. Needs a `var` place
- `b.contains(i: int) -> bool`: Whether `i` is in the set; false for any integer it can't hold
- `b.popcount() -> int`: The number of integers in the set
- `b.capacity() -> int`: What it holds without growing, 0 to `capacity() - 1`: a fixed set's size, or a multiple of 64 above a growable set's greatest integer, at most 2147483647 (a growable set that holds `int`'s maximum has that capacity)
- `b.next_from(i: int) -> Option<int>`: The least integer of the set that is `i` or more
- `b.union(other) -> BitSet`: The integers of either set, in a set of `b`'s kind: a fixed `b` fails if it can't hold them, as `insert` does
- `b.intersection(other) -> BitSet`: The integers of both, in a set of `b`'s kind and size
- `b.difference(other) -> BitSet`: `b`'s integers that `other` hasn't, of `b`'s kind and size
- `b.symmetric_difference(other) -> BitSet`: The integers of one but not both, of `b`'s kind, as for `union`
- `b.complemented() -> BitSet`: The integers below n that a fixed set of size n hasn't. A growable set's complement would have no end: a failure
- `b.is_subset(other) -> bool`, `b.is_disjoint(other) -> bool`: Whether every integer of `b` is in `other`; whether they share none
- A `BitSet` has `#derive(Eq, Hash)`, so it is compared with `==`, is a map key and is a `Set` element: the state of a search over subsets, such as the keys collected in a maze. That works because every set has one form. A growable set ends in a word that isn't zero (`remove` and the operations drop the zero words at the end), and a fixed set of size n has `(n + 63) / 64` words with the bits from n on clear. So:
- two growable sets are equal when they hold the same integers, however they got there;
- a fixed set never equals a growable one: compare `items()` across kinds.
- A written `impl Hash` that skipped the zero words would have let any two sets of the same integers be equal; the one form per set lets the derived `Eq` and `Hash` say the same without one.

## Graph

- `bfs<T: Eq + Hash>(start: T, next: (T) -> [T]) -> [T: int]`: The number of edges of a shortest path from `start` to each node it reaches, in the order the search reaches them, `start` first at 0
- `bfs_path<T: Eq + Hash>(start: T, goal: (T) -> bool, next: (T) -> [T]) -> Option<Path<T>>`: A path of the fewest edges to a node for which `goal` is true; `start` alone if it is one; `None` if none is reachable
- `dfs<T: Eq + Hash>(start: T, next: (T) -> [T]) -> [T]`: The nodes reachable from `start` in depth-first preorder, the neighbours in the order `next` gives them
- `dijkstra<T: Eq + Hash>(start: T, next: (T) -> [(T, int64)]) -> [T: int64]`: The cost of a cheapest path to each node reached, in the order Dijkstra's algorithm settles them, cheapest first
- `topo_sort<T: Eq + Hash>(nodes: [T], next: (T) -> [T]) -> Result<[T], GraphError>`: `nodes` and every node their edges reach, each before the nodes its edges lead to; `Err(Cycle)` if there is no such order
- `components<T: Eq + Hash>(nodes: [T], next: (T) -> [T]) -> [[T]]`: The connected components of `nodes` and every node their edges reach, an edge joining its ends whichever way it points
- `Path<T>`: `nodes: [T]`, from the start to the goal, both included; `cost: int64`, the sum of its edges' weights (the number of edges, for `bfs_path`)
- A goal is a predicate, not a node, so a search can stop at any node that qualifies (`(s) => s.keys == all`), and `(p) => p == end` stops at one.
- `dfs` visits a node's neighbours in the order `next` gives them, as a recursive search does, but with a list for a stack: a chain of 200 000 nodes is no deeper than one.
- `topo_sort` takes, of the nodes that may come next, the one that comes first in `nodes`, then those found through edges in the order they were found. With `nodes` sorted, it gives the least order, as Advent of Code 2018's day 7 asks.
- `components` gives each component's nodes in breadth-first order from its first node, and the components in the order of their first nodes in `nodes`.
- `h(u)` estimates the cost from `u` to the nearest goal. The path found is a cheapest one when `h` never estimates more than the true cost, as the Manhattan distance doesn't on a grid whose steps cost at least 1. A node whose cost improves after it was taken from the heap is taken again, so an `h` that is admissible but not consistent still gives a cheapest path. With `h` always 0, A* is Dijkstra's algorithm; `dijkstra_path` is that.

## Grid

- `of<T>(rows: [[T]]) -> Result<Grid<T>, GridError>`: The grid of `rows`, `rows[y][x]` the cell at `(x, y)`; `Ragged` if a row has another length than the first
- `g.width`, `g.height`, `g.cells`: The fields: the size, and the cells row by row, `(x, y)` at `cells[y * width + x]`
- `g.neighbours4(p) -> [(int, int)]`: The positions next to `p` across an edge, in bounds: up, right, down, left. Of a `p` out of bounds, those of its neighbours that are in bounds
- `g.neighbours8(p) -> [(int, int)]`: Across an edge or a corner, clockwise from up: up, up-right, right, down-right, down, down-left, left, up-left
- `g.index(p) -> int`, `g.pos(i: int) -> (int, int)`: A position's index in `cells`, `y * width + x`, and back: node numbers for `bfs_dense` and `dijkstra_dense`. A `p` or an `i` out of bounds is a failure
- `g.positions() -> [(int, int)]`: Every position, row by row
- `g.map<U>(f: (T) -> U) -> Grid<U>`: The grid of `f` of each cell
- `g.transposed() -> Grid<T>`: The cell at `(x, y)` moved to `(y, x)`: rows become columns
- `g.find_all(v: T) -> [(int, int)]`: Every such position, row by row. `T: Eq`
- `g.text() -> str`: The grid as text, a line a row, each cell as `{}` formats it, no line break after the last row. `T: Format`
- `Ragged(row, cells, first)`: Row `row` (from 1) has `cells` cells, the first row `first`
- `parse` splits `text` at `"\n"`; a `"\r"` before one is dropped, and a line break at the end of the text makes no row of its own. A row has a cell for each character, not each byte, so `'·'` or `'█'` is one cell. Every row must have as many cells as the first, an empty line too; the empty text is the grid of no cells. `parse_with` maps each character as it reads it: `(c) => c - '0'` for a grid of digits, `(c) => c == '#'` for a `Grid<bool>` of walls.
- `text` is `parse`'s inverse for a `Grid<char>`. A grid of another type prints by `map` first: `g.map((wall) => if wall { '#' } else { '.' }).text()`.

## Unionfind

- `u.find(x: int) -> int`: The root of `x`'s set, which stands for the set: two integers are in the same set when `find` gives the same root
- `u.size_of(x: int) -> int`: The number of integers in `x`'s set
- `u.groups() -> [[int]]`: The sets, each ascending, in the order of their least integers
- `u.add() -> int`: Adds an integer in a set of its own: `len()` before the call

## Cache

- `c.put(k: K, v: V) -> Option<(K, V)>`: Sets the value of `k` and makes it the most recently used. When `k` is new and the cache full, the least recently used entry makes room and is the result; else `None`. A cache of no capacity keeps nothing and gives `(k, v)` back. Needs a `var` place
- `c.contains(k: K) -> bool`: Whether `k` has an entry; not a use
- `c.remove(k: K) -> Option<V>`: Takes the entry of `k` out: its value, if it had one. Needs a `var` place
- `c.clear()`: Takes every entry out; the capacity stays. Needs a `var` place
- `c.len() -> int`, `c.is_empty() -> bool`, `c.capacity() -> int`: The number of entries; whether there are none; the most it holds
- `new_memo<K: Eq + Hash, V>(f: (K) -> V) -> Memo<K, V>`: A memo of `f`: `get(k)` is `f(k)`, computed once
- `m.get(k: K) -> V`: The value of `k`: the one kept, else computed and kept, with the values it needs. Needs a `var` place
- `m.peek(k: K) -> Option<V>`, `m.contains(k: K) -> bool`: The value kept for `k`, without computing it; whether one is kept
- `m.len() -> int`, `m.clear()`: The number of values kept; forgets them all
- A memo grows without bound; one that should forget is an `Lru` used the same way: `get`, and on `None` compute and `put`.
- A recursive function would have to call the memo from inside itself, and a closure can't do that: it only has a copy of it. So the memo calls the function instead, one **step** at a time. `step(k, known)` gets the values computed so far. When everything it needs is in `known`, it returns `Ok(v)`; otherwise `Err(j)`, the key it needs first. The memo then computes `j` and asks again. The recursion can be a million deep without a stack overflow. Two keys that need each other stop the program: `a step needs a key that needs it (a cycle)`.
- The other way is the one any Myla program has: the cache is the receiver of a `var self` method, which writes the caller's place, so a recursive call `self.at(n - 1)` leaves its values in the cache the outer call reads:
- It is twice as fast but is limited by the call stack.

## Hash

- What turns a value into a hash, the number by which maps and sets find their keys. You need this page to write `impl Hash` for a type of your own; usually `#derive(Eq, Hash)` is enough ([[Language/Methods-and-traits]]).
- The type `Hasher` and the trait `Hash` are there without an import. The functions `hash.new()` and `hash.wyhash(…)` need `import std.hash as hash`.
- `wyhash` takes a `str`, and its `_bytes` form a `[uint8]`; the two give the same result for the same bytes.
- `with_seed(seed: uint64) -> Hasher`: A hasher whose results differ from one starting number to another
- `trait Hash { fun hash(self, h: Hasher) -> Hasher }` and `struct Hasher { state: uint64 }` are in the prelude; this module gives `Hasher` its methods, among them `add<T: Hash>(x) -> Hasher`, which is `x.hash(h)` and is what a `Hash` impl calls for each field: `h.add(self.x).add(self.y)`. So `Hasher` is a name of every module, and `hash.Hasher` isn't one ([[Language/Methods-and-traits]] has the trait, `#derive(Hash)` and the rules).
- the integers: `h.add_i8(x)` … `h.add_u64(x)`: the value widened to 64 bits
- `char`, `bool`: `h.add_char(x)`, `h.add_bool(x)`
- `[T]`, `T: Hash`: its length as a `uint64`, then each element's `hash`, so `([1], [2, 3])` and `([1, 2], [3])` differ
- a tuple of `Hash` elements: each element's `hash` in turn (the language's own, as no impl can name a tuple)
- `#derive(Hash)`: its fields in order; an enum's variant index as a `uint64`, then its payload
- A `Hasher` is a value. Myla has no `var` parameters, so each `add` takes the hasher and gives back a new one: `h = h.add_u64(x)`, or a chain, `hash.new().add_u64(a).add_str(s).finish()`. A hasher can be finished, added to and finished again.
- `add_u64(x: uint64) -> Hasher`: A 64-bit word. The other integer adds widen to it
- `add_u8`, `add_u16`, `add_u32`, `add_i8`, `add_i16`, `add_i32`, `add_i64`: The integer widened to 64 bits, a signed one sign-extended, so `add_u8(255)` is `add_u64(255)` and `add_i8(-1)` is `add_i64(-1)`
- `add_bool(x)`, `add_char(x)`: 1 or 0; the code point
- `add_str(s)`, `add_bytes(b)`: The bytes and their length
- `finish() -> uint64`: The hash of what was added
- Equal values added in the same order give equal hashes. A different order gives a different hash, and so does the same text split differently between strings: the length of each string goes into its hash, so `add_str("ab").add_str("c")` isn't `add_str("a").add_str("bc")`. An integer type isn't added, only the value: `add_u8(1)` and `add_u64(1)` are equal. A `Hash` impl that adds a type's fields in order is right as long as equal values add equal fields. Floats have no `add`: a hand-written impl may add `math.to_bits(x)`.

## Bigint

- Both operands of an operator are `BigInt`s: `n + 1` is written `n + bigint.from_int(1)`. There is no unary minus on a struct, so `-n` is `n.neg()`.
- The text is an optional `+` or `-` and then one or more digits, of any length. A digit past 9 is a letter, in either case. Leading zeros are allowed, and `-0` is zero. Nothing else is: no spaces, no prefix, no `_`. A radix outside 2 to 36 is a runtime error.
- It has `message()` (`"no digits"`, `"invalid digit at byte 2"`) and implements `Format` with it.
- `a + b`, `a - b`, `a * b`: The sum, difference and product
- `a / b`, `a % b`, `a.div_rem(b) -> (BigInt, BigInt)`: The quotient rounded toward zero, and the remainder with the sign of `a`
- `a.div_floor(b)`, `a.mod_floor(b)`: The quotient rounded down, and the remainder with the sign of `b`
- `a.div_euclid(b)`, `a.rem_euclid(b)`: The quotient and remainder of Euclidean division: the remainder is never negative and less than the size of `b`
- `a.pow(exp: uint32)`: `a` to the power `exp`; zero to the power 0 is 1
- `a.neg()`, `a.abs()`: The other sign, no sign
- `a.shl(n: int)`, `a.shr(n: int)`: `a * 2^n`, and `a / 2^n` rounded down, as Python's `>>`: -1 shifted right stays -1. A negative `n` is a runtime error
- `a.signum() -> int`, `a.is_zero()`, `a.is_negative()`: -1, 0 or 1; whether it is zero, below zero
- `a.bit_len() -> int`: The number of bits of the magnitude, 0 for zero
- `/` and `%` truncate, as they do on Myla's integers ([[Language/Expressions-and-operators]]): `-7 / 2` is -3 and `-7 % 2` is -1. Python's `//` and `%` round down instead, giving -4 and 1: those are `div_floor` and `mod_floor`. Division by zero is a runtime error, `bigint: division by zero`.
- `a == b`, `a != b`: Equality (derived: every value has one form)
- `a.to_int64() -> Option<int64>`, `a.to_uint64() -> Option<uint64>`: The value, if it fits
- `a.to_str_radix(radix: int) -> str`: The digits in `radix`, lower case, after a `-` when negative
- `f"{a}"`, `format("{:>20}", a)`: `Format`: decimal by default
- The format spec is an integer's ([[Language/Standard-library/Fmt]]): fill, alignment (right by default) and width; `+` for the sign of a number that isn't negative; `0` for zeros after the sign; the kinds `x`, `X`, `b` and `o`, with `#` for the prefix `0x`, `0b` or `0o`. A negative number keeps its `-` in every radix (`-ff`), where `format("{:x}", n)` on an `int64` writes its two's complement. A precision is a runtime error.

## Vector

- Measures: `dot`, `length` (of a vector whose squares would over- or underflow, the vector scaled by its largest component first: `(1e200, 1e200, 0)` has one), `length_squared`, `distance`, `distance_squared`, `angle_between` (radians), `min_element`, `max_element`
- New vectors: `normalized` (NaN for a zero vector), `try_normalized` (an `Option`), `lerp(o, t)`, `min`, `max`, `abs`, `reflect(normal)`, `project_onto(o)`
- By size: `Vec2`: `perp` (a quarter turn left), `perp_dot`, `extend(z)`; `Vec3`: `cross`, `extend(w)`, `truncate`; `Vec4`: `truncate`
- Other: `to_list()`, `to_f32()` (`to_f64()` in std.linalg.vector32); `Vector`: `len`, `sum`, `map(f)`, `dot`, `length`, `normalized`, `distance`

## Matrix

- Matrices for graphics and calculations: move, turn, scale and project points, multiply, invert. `Mat2`, `Mat3` and `Mat4` are square and of fixed size, `Matrix` has any shape. `std.linalg.matrix` works in `float64`, `std.linalg.matrix32` in `float32`, with the same names.
- `mat3(c0, c1, c2)` makes one from its columns, `mat3_from_rows(r0, r1, r2)` from its rows; the same for 2 and 4. `Mat3.identity()` changes nothing, `Mat3.zero()` is all zeros.
- `m * v` applies the matrix to a vector.
- Operators: `a * b`, `m * v`, `m * s`, `s * m`, `+`, `-`, `-m`, `m[(r, c)]`, `m[(r, c)] = s`, `m[i]`, `m[i] = col`
- Methods: `col(i)`, `row(i)` (outside the matrix a runtime error that names both: `row 2 out of range for a Mat2`), `transpose`, `determinant`, `inverse` (an `Option`, below), `trace`, `to_list` (column by column, as a GPU takes them), `to_matrix`, `to_f32`, `is_finite`
- `Mat3`: `to_mat4`; as a 2D affine transform, `transform_point2`, `transform_vector2`
- `Mat4`: `upper_left` (the 3x3 part), `transform_point3` (with the translation, no divide), `transform_vector3`, `project_point3` (divided by `w`)
- 2D: `rotation2(angle) -> Mat2`; `translation2d(v)`, `rotation2d(angle)`, `scaling2d(v)` give affine `Mat3`s
- 3D: `translation(v)`, `scaling(v)`, `rotation_x/y/z(angle)`, `rotation_axis(axis, angle)`, `look_at_rh(eye, center, up)`
- Projections: `perspective_rh_gl(fov_y, aspect, near, far)` and `orthographic_rh_gl(l, r, b, t, n, f)` (depth to OpenGL's -1..1), `perspective_rh` and `orthographic_rh` (0..1: Vulkan, Metal, Direct3D, WebGPU)
- `Matrix`: `matrix(rows, cols, data)`, `from_rows([[…]])`, `zero_matrix(r, c)`, `identity(n)`; `*` by a `Matrix`, a `Vector` or a scalar, `+`, `-`, `m[(r, c)]`, `row`, `col`, `transpose`, `determinant`, `inverse` (Gauss-Jordan with partial pivoting, None only for a pivot of 0, as LAPACK's `getrf` says a matrix is singular)
- Angles are in radians, rotations counterclockwise looking at the origin from the axis' positive side. Matrices are `Eq` and `Hash`, and print by rows: `[(1, 0), (0, 1)]` (a `Matrix`, `[[1, 0], [0, 1]]`).
- **A matrix without an inverse**: `inverse` can't give one, look at `determinant()` when you aren't sure.

## Quaternion

- Methods: `dot`, `length`, `length_squared`, `normalized`, `conjugate`, `inverse`, `slerp(end, t)` (the shorter arc, at a constant angular speed), `to_mat3`, `to_mat4`, `to_axis_angle`, `to_f32`; operators `*` (by a quaternion, a `Vec3`, a scalar), `s * q`, `+`, `-`, `-q`. The rotation methods expect a unit quaternion, which every constructor but `quat` gives. `length` and `normalized` scale a quaternion whose squares would over- or underflow first, and a quaternion prints as `(x, y, z, w)`, a spec applied to each component.

## Algebra

- `sum(xs)`, `product(xs)`: the elements of a list added or multiplied; 0 and 1 for an empty list
