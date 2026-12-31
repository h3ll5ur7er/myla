# Notes on doc comments

What [[Architecture/Reference-notes]] describes, for the comments of `lib/std/` and `lib/ui/` that the reference shows: the lines that named a decision or a task, as they were before [[MYLA-1781]] (the line numbers are those of `88577e4a`).

[TOC]

## lib/std/linalg/algebra.my

- line 1: std.linalg.algebra: the traits of a type's distinguished values (D201, MYLA-587).
- line 4: (and a vector of ones), `Identity` what `*` leaves unchanged for a matrix or a rotation. They are functions without `self` (D172), called on a type:

## lib/std/archive.my

- line 1: std.archive: tar archives, read and written, and zip archives, read (MYLA-352).
- line 33: Why an archive couldn't be read or written (D168: the variants carry different data, so it is a bare enum).

## lib/std/args.my

- line 1: std.args: command-line arguments (MYLA-333, D164).
- line 29: command, `many` twice or with commands, a command that can't be given) is a panic where it is built, a mistake in the program as an undeclared name is. Both point at the program's call, not into this module: the methods that check report their caller's position (`#track_caller`, MYLA-435).

## lib/std/bench.my

- line 1: std.bench: time a closure over repeated runs (MYLA-403).

## lib/std/bigint.my

- line 1: std.bigint — arbitrary-precision integers (MYLA-345).
- line 1013: bit; 0^0 is 1. A power of more than MAX_BITS bits is a runtime error (D184).
- line 1096: makes more than MAX_BITS bits (D184).

## lib/std/collections/bitset.my

- line 1: std.collections.bitset: sets of small non-negative integers, a bit each (MYLA-342, D164).
- line 215: An iterator over the integers in the set, ascending (D171): `for i in
- line 217: makes. It holds the set as it is now (MYLA-553).

## lib/std/image/bmp.my

- line 1: std.image.bmp: Windows bitmaps (MYLA-960). Reads 1, 4 and 8 bits a pixel with a palette, 16, 24 and 32 bits, bottom-up and top-down, uncompressed (BI_RGB), RLE8, RLE4 and BI_BITFIELDS (with an alpha mask, or BI_ALPHABITFIELDS), in the core (OS/2 1.x), BITMAPINFOHEADER, V2, V3, V4 and V5 headers. Writes 24 bits, or 32 with an alpha mask (a V4 header) when the image has alpha.

## lib/std/collections/btree.my

- line 1: std.collections.btree: a sorted map and a sorted set (MYLA-343, D164).
- line 23: A constructor needs an expected type, which fixes `K` and `V` (MYLA-315): `var m: SortedMap<str, int> = btree.new()`, a field, a parameter or a return type.
- line 725: An iterator over the keys with their values, in order (D171): `for kv in m.iter()`, or a pipeline of `std.iter`. It walks the leaves as it goes and holds the map as it is now.
- line 905: An iterator over the elements, in order (D171), as `SortedMap`'s `iter`.

## lib/std/bytes.my

- line 1: std.bytes: strings and bytes (MYLA-329, D164).
- line 3: A `str` is bytes (D164), so these move between `str` and `[uint8]` as the bytes are, any bytes; `is_utf8`, `utf8_error`, `encode_char` and `decode_char` are where UTF-8 is checked and built.
- line 7: The readers and writers of binary data at the end (MYLA-957) read and write integers of both byte orders, floats, and bit streams of both bit orders, for the codecs.

## lib/std/collections/cache.my

- line 1: std.collections.cache: an LRU cache and memoising (MYLA-404).
- line 5: list is a doubly linked list of indices: an entry lives in a slot (its key, its value, the slots before and after it in the list), a map takes a key to its slot, and the list runs from `head` (the most recently used) to `tail` (the least). `get`, `put`, `remove` and `contains` are a map operation and a few index writes: constant time on average (MYLA-310). A removed entry's slot goes to a free list for the next `put`, so the slots never outnumber the capacity, and a slot keeps its old key and value until it is written again (a generic `V` has nothing else to fill it with).
- line 22: A constructor needs an expected type, which fixes `K` and `V` (MYLA-315): `var c: Lru<str, int> = cache.new(100)`, a field, a parameter or a return type.
- line 187: An iterator over the entries, the most recently used first (D171): `for (k, v) in c.iter()`, or a pipeline of `std.iter`, without the list `items()` makes. Visiting isn't using: the order stays. It holds the cache as it is now (MYLA-553).

## lib/std/char.my

- line 1: std.char: character classes and digits, on `char` (MYLA-322, D164).
- line 3: ASCII only (D164 (2)): a character outside ASCII is in none of the classes, and `to_upper` and `to_lower` leave it as it is. The radix of `to_digit` and `from_digit` is 2 to 36, the digits after 9 being the letters `a` to `z` (either case when read, lower case when written), as in Rust; another radix is a runtime error.
- line 9: Imported into every program by MYLA-320; until then, `import std.char`. It imports nothing, so a program that gets it gets nothing else.

## lib/std/checksum.my

- line 1: std.checksum: FNV-1a, CRC-32 and Adler-32 (MYLA-327, MYLA-359).
- line 7: They were std.hash's, which every program has (D166); a program imports this module. Every operation has a `str` form and a `[uint8]` form (`_bytes`), equal on equal bytes. The integers wrap (D4), which these algorithms rely on.

## lib/std/compress/compress.my

- line 1: std.compress: DEFLATE decompression (MYLA-344) and compression (MYLA-352), and the gzip and zlib formats around it; LZW and PackBits (MYLA-958).
- line 21: Beside DEFLATE, the codecs of GIF and TIFF (MYLA-958): LZW in GIF's form (LSB-first, no early change) and TIFF's (MSB-first, early change, and the old LSB-first form libtiff still reads), and PackBits.
- line 32: Why compressed data couldn't be decompressed (D168: the variants carry no position, so it is a bare enum).

## lib/std/data/csv.my

- line 1: std.data.csv: comma-separated values after RFC 4180 (MYLA-332, D164).
- line 51: The reason in words, without the position (D168).
- line 364: whether the record has ended in them (M17)
- line 441: however few bytes each read gives (M17).

## lib/std/dbus/dbus.my

- line 2: sockets (MYLA-1584, D453): no libdbus, no libc.

## lib/std/collections/deque.my

- line 1: std.collections.deque: a double-ended queue, which is the queue too (MYLA-330, D164).
- line 15: A constructor needs an expected type, which fixes `T` (MYLA-315): `var q: Deque<int> = deque.new()`, a field, a parameter or a return type.
- line 40: is a runtime error (D184).
- line 162: An iterator over the elements, front to back (D171): `for x in d.iter()`, or a pipeline of `std.iter`. It holds the deque as it is now.

## lib/std/digest.my

- line 1: std.digest — message digests: MD5, SHA-1, SHA-2 and HMAC (MYLA-328).

## lib/std/draw/draw.my

- line 1: std.draw: 2D vector drawing (D313, MYLA-968). Paths of lines and Bézier curves, a rasteriser that gives each pixel the exact area of it a path covers (as FreeType's "smooth" renderer and font-rs compute it), by the non-zero or the even-odd rule, and an RGBA canvas that fills, strokes and composites onto an `Image8`.
- line 1549: only, so work done is reused (MYLA-1218): a row whose coverage and pixels are the row above's (as they were) is that row's result; a run of one coverage over pixels all alike is its first pixel's. Shadows and large shapes are mostly such rows and runs.
- line 1991: without blurring it again (MYLA-1218).
- line 2772: within the clip's bounds is walked (MYLA-1061): the walk's pixel after k steps along the longer axis (of length `a`, the shorter's `b`) is k and floor((2bk + a) / 2a), so the walk starts at the clip's edge with that quotient and its remainder, and stops at the other.

## lib/std/encoding.my

- line 1: std.encoding: bytes as hex and Base64 text and back (MYLA-329, D164).
- line 27: The reason in words, with its position (D168).

## lib/std/float.my

- line 1: std.float: the methods of float64 and float32 (D199, MYLA-585).
- line 4: import (D164): `x.sqrt()`, `x.floor()`, `a.atan2(b)`, `x.is_nan()` work on any float. Its free functions and constants need one: `import std.float as
- line 11: within the float64 function's error before the rounding for the rest. `to_bits` reads every NaN as the one quiet NaN, as std.math's does (D128).
- line 327: The IEEE 754 bits; every NaN's are 0x7FF8000000000000 (D128).

## lib/std/fmt.my

- line 1: std.fmt: format specs (D139, MYLA-277).
- line 103: time is reported at the call, as the interpreter does (D183, MYLA-565).
- line 117: error, as a hole's is a type error (the 2026-11-17 review's follow-up of MYLA-565; it was ignored). `spec_error` stays for the seeds' code.

## lib/std/font/font.my

- line 1: std.font: TrueType fonts (D313, MYLA-969). Parsing of `.ttf` files and `.ttc` collections, glyph outlines as std.draw paths, glyph masks rasterised unhinted at a quarter of a pixel, and a simple text layout: characters to glyphs through `cmap`, advances, `kern` pairs, lines broken within a width at Unicode's line-break opportunities and at `\n`, carets at grapheme clusters (std.unicode, MYLA-1050), left, centred or right aligned.
- line 45: Why a font couldn't be read (D168: a bare enum with `message()`).

## lib/std/fs.my

- line 1: std.fs — minimal filesystem access (D29; directories MYLA-88; causes D129).
- line 3: `read_to_string` opens a file, reads it whole, and closes it, returning the contents as a `str` or an `IoError` describing why it failed. Errors are carried in a `Result`, so callers compose them with `?` (D16/D36). The
- line 8: codes the primitives give (`from_cause`, D209).
- line 10: `File` (MYLA-339) is a descriptor opened by path, a stream of `std.io`'s `Read`, `Write` and `Seek`, which this module imports from there; the error both give is std.ioerror's (MYLA-432), so `std.io` doesn't import this module back.
- line 35: Write `contents` to `path`, creating or truncating the file (mode 0644). The bytes are written verbatim (as UTF-8): `Ok(())` once all of them are (D138); on failure (open/write) an `IoError` with the cause, the same in the interpreter and natively (both are std.rt's open/write/close over
- line 49: The bytes of the file at `path`, all of them (MYLA-339's follow-up): `read_to_string`'s, as a list.
- line 92: The working directory, as an absolute path without symbolic links (the kernel's getcwd, through the primitive `__getcwd`, MYLA-98; Windows' own path there, `C:\Users\me`). A directory that was removed is `NotFound`.
- line 257: Whether `path` names a symbolic link (itself, not what it names: a dangling one too), MYLA-363.
- line 346: the program: `defer { let c = f.close() }` right after opening it. A `File` is a value holding a handle into the runtime's table (D181), and a copy holds the same one, the same descriptor with the same cursor (the platform keeps it). `close` closes it for every copy: each later operation through any of them is `Other(9)` (BAD_HANDLE), also once a file opened later got the descriptor, and so is one through a `File` built by hand.
- line 452: Open without waiting for what the path names to be ready (MYLA-842): a FIFO opens at once, with no writer yet, where an open would wait for one (O_NONBLOCK; a regular file reads and writes as ever). Windows has no FIFOs in its file system: nothing changes there.
- line 461: Don't follow a symbolic link at the path's end (MYLA-842): a link there fails the open with `Other(40)` (Linux's ELOOP) on every target (O_NOFOLLOW; on Windows the reparse point opened itself and refused when it is a link). The links before the end are followed.
- line 599: What a path names: `Symlink` only from `symlink_metadata`, which doesn't follow a link (MYLA-363).
- line 615: where it has none, D209) and when it was last changed, in nanoseconds since 1970 (`std.time.from_unix_ns` makes a `DateTime` of it).
- line 649: opening it (MYLA-378): a file the program may not read has its metadata too, and a device, a FIFO or a socket its own. A missing path, or a dangling link, is `NotFound`.
- line 656: The metadata of `path` itself: a symbolic link isn't followed, its kind is `Symlink` and its size the length of the path it holds (MYLA-363).
- line 703: What the symbolic link `path` holds: the path it leads to as written in it (relative to the link's directory, or absolute), without following it (readlink(2); on Windows a symbolic link's or a junction's target, D215's UTF-8). A path that names no link is `InvalidInput`, a missing one `NotFound`.
- line 718: `..` (realpath(3), MYLA-841): a relative path taken from the working directory, each link on the way read and followed (a relative one from its own directory), `..` after a link taken off what the link led to. Everything on the way must be there: a missing part is `NotFound`, a part that isn't a directory before the end `NotADirectory`, more than LINKS_MAX links (a loop) `Other(40)`, Linux's ELOOP, on every target. On Windows it is Windows' own path, as `current_dir` gives it (`C:\www\a.css`, `\\server\share\a.css`; `\x` on the working directory's drive), its names spelled as written: a link that names a directory in another case leads to another spelling of it.

## lib/std/image/gif.my

- line 1: std.image.gif: GIF images and animations (D313, MYLA-964). GIF87a and GIF89a: global and local palettes, transparency, interlacing, the graphic control extension (a frame's delay and disposal) and the NETSCAPE2.0 loop count. The pixel data is LZW (std.compress's `lzw_decode_gif` and `lzw_encode_gif`); the encoder reduces colours with std.image's `quantize`.

## lib/std/glob.my

- line 1: std.glob: glob patterns and directory walks (MYLA-326, D164).
- line 17: goes into a link to a directory (MYLA-363), as bash's globstar doesn't: a link back to a directory above it would be gone round until the path held 40 links (Linux's limit), and two such links make about 2^40 paths. `walk_with(dir, true)` follows links, but not into a directory it is already in (one the device and file number of `__path_stat` name); a component of a pattern that isn't `**` (`link/*`, `link/x`) follows a link, as shells do.
- line 25: On Windows (D215, std.path) a path's `\` separates components as its `/` does, and an absolute pattern starts at its anchor, a drive's (`C:/`) or a UNC share's (`//srv/share/`), matched whatever the case of its letters; a pattern's own separators are `/`, as its `\` makes a character literal.

## lib/std/collections/graph.my

- line 1: std.collections.graph: searches of a graph given by its neighbour function (MYLA-342, D164).
- line 10: `int64`'s range (D184).
- line 12: A node is any type a map key can be, `T: Eq + Hash` (D163, D167): an integer, a string, a tuple such as a grid position `(x, y)`, or a struct that derives both. The searches keep a map keyed by node; `bfs_dense` and `dijkstra_dense` take nodes numbered 0 to n - 1 and keep lists instead, four to ten times faster on a grid (`std.collections.grid`'s `index` and `pos` number its cells).
- line 20: the search settled them (D105), or a `Path` of nodes from the start to a goal with its cost; `None` when no goal is reachable.

## lib/std/collections/grid.my

- line 1: std.collections.grid: a two-dimensional array of cells (MYLA-342, D164).
- line 8: map key and a `Set` element as it is (D163), is written and taken apart without an import (`(x + 1, y)`, `let (x, y) = p`), and is the node a search of `std.collections.graph` over the grid wants. A struct key costs the same (measured, MYLA-342), but its literal needs a `from std.collections.grid import`.
- line 21: `Hash` cells is a map key (MYLA-379).
- line 59: of more cells than an `int` counts, is a failure (D184).
- line 243: An iterator over the cells, row by row (D171): `for c in g.iter()`, or a pipeline of `std.iter`; `g.pos(i)` is the position of the `i`th,
- line 246: is now (MYLA-553).

## lib/std/hash.my

- line 1: std.hash: the Hasher and wyhash (MYLA-327).
- line 11: Every program has this module (D166): the checksums, FNV-1a, CRC-32 and Adler-32, are std.checksum's, which a program imports (MYLA-359).
- line 145: Adds a value of any `Hash` type through its `hash` (D163): what a `Hash` impl calls for each of its fields, `h.add(self.x).add(self.y)`. `h.add(x)` is `x.hash(h)`.

## lib/std/collections/heap.my

- line 1: std.collections.heap: binary heaps, the priority queues (MYLA-330, D164).
- line 20: A constructor needs an expected type, which fixes `T` (MYLA-315): `var h: Heap<int> = heap.new()`, a field, a parameter or a return type.
- line 116: An iterator over the elements in the order `pop` gives them (D171): `for x in h.iter()`, or a pipeline of `std.iter`. It pops a copy of the heap as it is now, O(log n) a step, so `h.iter() |> iter.take(k)` gives the `k` least without sorting the rest; `h` stays as it is.

## lib/std/http/http.my

- line 1: std.http: an HTTP/1.1 client and server over std.net (MYLA-347).
- line 6: any bytes (D164); `text()` gives it as UTF-8, `bytes()` as `[uint8]`.
- line 20: holding no task (MYLA-468). - The router (D202, MYLA-613): `router(base)` with routes by method and
- line 31: primitives (a server's parked connections, MYLA-468), nothing through the platform. The parsing is one incremental `Parser`, which the functions that read a whole message (`parse_request`, `parse_response`) and the connections (sync and async) share.
- line 56: Why a request or response couldn't be sent, read or served (D168: the variants carry different data, so it is a bare enum).
- line 807: body is a `str`, so 2,147,483,647 bytes at most whatever the limit: a longer one is `BodyTooLarge`). A negative limit is a runtime error (D184).
- line 879: The path parameter `name` a router matched (`{id}` in `/users/{id}`, D202), decoded.
- line 908: An HTTP response: the status, its reason phrase, the version, headers, the body and the trailers of a chunked one. The client sets `url` to the URL it came from, after the redirects. A body sent from a file (`static_files`, D260) is `file`, its path, with `body` empty: the server sends the file as it reads it, and `text()` and `bytes()` read it.
- line 2527: `GET url`: `get` by its older name (MYLA-347, MYLA-393).
- line 2560: time limits, in milliseconds, each negative for none (MYLA-422):
- line 2574: the reactor with no task and holds no worker (MYLA-468), and so is one whose request has begun and waits for more of it, its parser kept (MYLA-549), the bodies so kept within `workers` times `max_body_bytes` (past it 503, MYLA-794), and so is one whose response its socket didn't take at once, until it takes more (MYLA-833), the bytes so kept within
- line 2581: doesn't, which parks it within twice that, MYLA-927); a
- line 4316: the file as it is read (D260, MYLA-795). A symbolic link below `dir` is followed when where it leads stays under `dir` (MYLA-841). Anything else is 404: a path that leaves `dir`, a link that leads out of it, a directory, a FIFO or a device, a file that can't be read, a dot file's (`.env`, `.git/`) unless `dot_files`, a link's too, and on Windows a device's name (`nul`, `con.txt`), a name ending in a dot or a space, one with `:` and the like, or a short name's (`~1`); `served_segments` has the rules.

## lib/std/i18n/i18n.my

- line 2: rules, locale tags and formatting by a locale's data (D480 to D488, MYLA-1631, MYLA-1633).
- line 12: - Catalogs are files in a strict subset of Fluent's syntax (D481):
- line 20: - `qps` is the pseudo-locale (D488): the reference's text with accented
- line 567: One locale's data, a CLDR subset (D484), as `scripts/gen_std_cldr.py` writes it into `std.locale.<tag>`: the plural rules in CLDR's syntax;
- line 1214: canonical tags (MYLA-1638): `MYLA_LOCALE` alone when it is set (a tag, or tags separated by `:`); else GNU's `LANGUAGE` list (unless the locale is `C` or `POSIX`), then the first of `LC_ALL`, `LC_MESSAGES` and `LANG`
- line 1301: A message: a value until a catalog makes it text (D480). `domain` names the catalogs it belongs to (a program's, a library's), `key` the message
- line 2679: concatenated text shows (D488).
- line 3114: A locale's catalog checked against the reference's signatures (D482): errors for messages the reference lacks, variables a message isn't given, variables used as their type can't be, references to nothing, cycles and variants a select can't have; warnings for messages not translated, plural keys the locale never chooses and categories it chooses that a select lacks. `ref_file` names the reference in the texts.

## lib/std/image/image.my

- line 2: share (D313, MYLA-959). An `Image<S>` holds its samples interleaved, row by row, without padding: the sample `c` of the pixel `(x, y)` is `data[(y * width + x) * channels + c]`.
- line 344: The errors of every codec, std.image.imageio and std.image.imgproc (D313, D168).

## lib/std/image/imageio.my

- line 2: knows (MYLA-966), the module most programs import. A file's format is found by its contents (`sniff`, the magic bytes), never by its name, when it is read; by its name's extension (`format_of`) when it is written.
- line 93: A format in an f-string's hole is its name (MYLA-953); the spec is ignored.

## lib/std/image/imgproc/imgproc.my

- line 1: std.image.imgproc: image processing over std.image's `Image<S>` (D313, MYLA-967): colour and point operations, geometry, filters, morphology, edges and corners, template matching, connected regions and quality measures; and tier B (MYLA-970, after `empty_images`): contours and shapes, Hough transforms, FAST and ORB features, RANSAC estimation, optical flow, the bilateral filter, the watershed and CLAHE.
- line 2523: work for any `r` (a square wider than the image by sums in closed form, MYLA-1060).
- line 2834: The image blurred by a Gaussian of `sigma` pixels, separably, its kernel ceil(3 sigma) pixels to each side. Integer samples are filtered in fixed point (weights of 1/4096 a pass, rounded once at the end). A kernel wider than the image is folded onto it (`folded_gaussian`): its 6 sigma + 1 weights are computed once, and the filtering costs what the image's size needs; a kernel of more weights than a list holds (sigma past about 3.6e8) is refused (MYLA-1060).
- line 6728: The bilateral filter (Tomasi and Manduchi, as OpenCV's `bilateralFilter`): each sample the mean of the disc of radius `d / 2` around it (round(1.5·sigma_space) if `d` <= 0, at least 1), each neighbour weighted by exp(-r² / 2σs²) for its distance r and exp(-c² / 2σc²) for its colour difference c (the sum of the colour channels' absolute differences), so edges stay sharp. Every channel is filtered with the colour channels' weights; the border is `Reflect101`. It costs about 3.14 r² weights a sample, a radius past the image's size too; a disc or a padded image of more than a list holds is refused (MYLA-1060).

## lib/std/data/ini.my

- line 1: std.data.ini: INI files, read and written (MYLA-332, D164).
- line 32: What is wrong, without the line (D168).

## lib/std/int.my

- line 1: std.int: methods on every integer width (MYLA-322, D164).
- line 18: language's builtin methods (D175), one instruction natively, so that any
- line 25: Imported into every program by MYLA-320; until then, `import std.int`.

## lib/std/io.my

- line 1: std.io — freestanding console/stream I/O (D29; reading MYLA-78; errors D146).
- line 16: them, or the error that stopped it (D146). A closed pipe on the standard output or error ends the program quietly instead, as Unix tools stop in `yes | head`; on another descriptor it is `BrokenPipe`.
- line 29: error: a closed pipe ends the program quietly (D146).
- line 58: What the cause code `code` (`__io_errno`'s, D209) of a failed write means
- line 61: `there is not enough space on the disk` on Windows, MYLA-716); else `errno` and the number `code_number` gives the cause.
- line 206: where it ends the program quietly, as `write` does (D146).
- line 226: tasks running (MYLA-457): the bytes go a piece a pipe with room takes at once (PIPE_BUF bytes), each after a wait for that room if there is none now. `write` waits too, but with its thread blocked, as a blocking
- line 375: Before the start or past 2,147,483,647 is `InvalidInput`, an offset of any size too (D184).
- line 402: pulls bytes and keeps them as text, each read's converted once (D177).
- line 404: The stream is the one element of `src`, and `pull` takes it out for a read and puts it back: a stream that is a plain field would be shared with the copy a read works on, so a read that changes its bytes (an adapter's own buffer) would copy them all each time; and the interpreter can't call the method of a field whose type is a type parameter (`self.inner.read(n)`, MYLA-338's report).
- line 457: where a byte is copied once, not again with the tail on each read (M17).
- line 480: The offset of the first "\n" in the buffer from `start` on, or -1 (by std.str's `find_from`, which the interpreter runs without a step a byte, MYLA-546).
- line 497: The next line, without its "\n" (a "\r" before it is kept); a last line without "\n" counts too. None at the end of the input. A line longer than what is buffered is gathered in a builder: linear in its length however short the reads (M17). A failed read leaves what was read of
- line 536: failed read. Linear in `n` however short the reads (M17); a count far past the input's end isn't allocated (MYLA-550).
- line 643: arrives, the input ends or reading fails (MYLA-80).

## lib/std/ioerror.my

- line 1: std.ioerror — why an I/O operation failed (D129, D173): `IoError`, the cause of a code the standard library's primitives give (`from_cause`), of a Linux errno (`from_errno`), and its name (`io_error_name`).
- line 5: A module of its own (MYLA-432), so that `std.io` doesn't import `std.fs` for it nor `std.fs` `std.io`'s traits back: a program importing `std.io` reads this and `std.io`, not all of `std.fs`. `std.fs` re-exports `IoError`, `from_errno` and `io_error_name`, so `from std.fs import IoError` and `fs.IoError` name the same type as `from std.ioerror import IoError`.
- line 13: every target (D129). `Unsupported`: the target can't do it at all (wasm32 has no processes, D132). `Cancelled`: the task waiting for input was asked to stop (D96). `BrokenPipe`: a write to a pipe whose reading end is closed (D146). `Other` holds the platform's own code for anything else; its numbers are the platform's, not portable. Two are equal when they are the same cause (`Other` with the same number), so an error type may hold one and derive `Eq` (std.process's `SpawnError.WorkingDir`, MYLA-716).
- line 33: the network's (MYLA-346, std.net)
- line 47: --- cause codes (D209) ----------------------------------------------------------
- line 51: platform module maps its system's codes onto them (`std.platform`'s constants of the same names and values, which tests/burn/test_platform_interface.py holds to these), so nothing above it knows Linux's errnos, WASI's or Windows'. 1 to 21 are `IoError`'s causes in its order; 32 to 37 those std.rt, std.net and std.http act on themselves, which an `IoError` shows as `Other` of the number std gives them on every target (`code_number`); a code from OTHER on is OTHER plus the system's own code, `Other(code)`: Linux's errno on Linux and wasm32 (MYLA-426), Windows' own code on Windows (MYLA-716), whose words std.system_error has.
- line 91: waits a little and accepts again (MYLA-716)
- line 96: The cause of the (nonzero) cause code `code` a primitive left (D209).
- line 139: system's own code past OTHER; for a cause the type has no variant for, the one std gives it on every target, Linux's errno, so that `Other(9)` is a closed handle, `Other(24)` too many open and `terminal error 22` an invalid argument wherever the program runs (D129: these numbers are std's, not portable to read).
- line 223: platform's code, as `e.message()` ends (D173). A module's error message may name an `IoError` by it (MYLA-376).
- line 256: The cause in words, its name after it (D173, MYLA-379): `not found (NotFound)`, `error 5 (Other(5))` with the platform's code.
- line 292: `f"{e}"`, `print(e)` and a test's report show the message (D168, D173).

## lib/std/iter.my

- line 1: std.iter: lazy adapters and consumers over the prelude's `Iterator<T>` (MYLA-381, D171).
- line 11: closure can't change what it captures (D48, D93), so all the state of an adapter is in its struct. An iterator is a value: a copy keeps its own position. The sources of the built-in types are methods of the implicit modules: `xs.iter()` (`std.list`) and `m.iter()` (`std.map`).
- line 86: The values `step` gives, starting from `state`: `step(s)` is `Some((value, next state))`, or `None` to end. A closure can't keep state of its own (D48), so the state goes in and comes back out.

## lib/std/image/jpeg/jpeg.my

- line 1: std.image.jpeg: JPEG decoding (MYLA-962) and baseline encoding (MYLA-963).
- line 9: It gives what libjpeg gives with its defaults, bit for bit (D313, decision 7): the IDCT is libjpeg's "islow" (jidctint.c, the integer one with 13 bits of fraction), the chroma is upsampled by its "fancy" triangle filters where

## lib/std/data/json.my

- line 1: std.data.json — JSON values, parsing and serialization (MYLA-79).
- line 4: compactly. Both follow Python's `json` module, which the tests compare them with: the same values, the same error messages and positions (Python 3.13's wording), and `to_string` writes what `json.dumps(v, ensure_ascii=False, separators=(",", ":"))` writes. Like Python, `parse` accepts `NaN`, `Infinity` and `-Infinity`; unlike it, `to_string` writes them as `null`, which JSON has (MYLA-424), and a float reads `null` as NaN (MYLA-851). Unlike Python, a `\u` escape of a lone surrogate is an error, since a Myla string holds UTF-8.
- line 13: Typed values (D172, MYLA-385): `ToJson` and `FromJson`, their impls for the built-in types, and `encode`/`decode<T>` over them; `#derive(Json)` writes a struct's or an enum's impls, calling the helpers below (`members`, `member`, `optional_member`, `variant_of`, `unit_variant`, `payload`, `unknown_variant`) by name, so they keep their signatures.
- line 35: fit the type it is read into (`decode`, `FromJson`, D172).
- line 658: An object with these members, in order (MYLA-332).
- line 938: Writing never fails: a non-finite float is `null` (which a float reads as NaN, MYLA-851), a `uint64` beyond `int64` a float.
- line 962: exactly (`OutOfRange` at its line and column, D184), which an integer type would read without its low bits.
- line 1269: `null` is NaN, as `to_json` writes a NaN and the infinities, so that a float reads back (MYLA-851, as the linear algebra types' components do, D291); an `Option<float64>`'s `null` is still `None`

## lib/std/list.my

- line 1: std.list: methods on lists (MYLA-323, D164).
- line 17: What native code calls for `filled(n, v)` when `v` holds no heap cell (MYLA-949): `stride` is an element's size in a list (not 0). One cell of the final size, the first element stored by a one-element list, then copied over the rest in runs that double up to about 4 KB (the source stays in the cache), where pushing cost about 60 instructions an element. The interpreter never calls it: it builds `filled`'s list itself.
- line 70: (`#track_caller`, MYLA-628).
- line 101: as one block (`copy_within_bytes`, MYLA-1225).
- line 120: heap cell (MYLA-1225), `stride` bytes each: the same checks, then the runtime's block copy. It copies forwards, which is right unless the destination starts inside the source: then from the end in pieces no longer than the distance (the pieces don't overlap), or through a copy of the source when that would take many pieces. The interpreter never calls it.

## lib/std/log.my

- line 1: std.log — messages to the standard error with a time and a level (MYLA-334).
- line 9: (everything) or `off` (nothing), in any case. Myla has no global variables (D28), so each call reads it again: natively about 0.25 µs, a fifth of

## lib/std/map.my

- line 1: std.map: methods on maps, and `counts` (MYLA-324, D164).
- line 3: A map keeps its keys in insertion order (D105): a key written again keeps its place, one removed and added again goes last. `values` and `items` follow that order, as `keys()` and `for k in m` do. The builtins `len`, `contains`, `keys` and `remove` stay the builtins' (D151); `get` is here, the prelude's free `get(m, k)` gone (MYLA-393). The methods that take a key, and `counts`, report a NaN key's `cannot hash NaN` at their call (`#track_caller`, MYLA-850).
- line 59: order (D171): `m.iter()` starts a lazy pipeline of `std.iter`. It holds the pairs `items()` gives.

## lib/std/math.my

- line 1: std.math: mathematical functions on float64 (MYLA-248).
- line 9: result, `sinh`, `cosh` and `tanh` within two (MYLA-796);
- line 17: every NaN as 0x7FF8000000000000 (D128).
- line 35: be seen (D128).
- line 95: `x` with the sign of `s` (a NaN `s` counts as positive, D128).
- line 332: The base-10 logarithm (FreeBSD's e_log10.c, after fdlibm's): ln(1 + f) of the reduced argument in two parts, multiplied by 1/ln(10) in two, so it keeps its digits near 1 (`log10(0.999999)`, MYLA-796); exact for powers of ten up to 10^22.

## lib/std/linalg/matrix.my

- line 1: std.linalg.matrix: square matrices of 2 to 4 and matrices of any shape of float64 (D201, MYLA-587).
- line 12: right-handed). `m[(row, col)]` is an element, `m[i]` a column (D200).
- line 212: elements has one (`identity * 2^-600`, MYLA-796).
- line 437: elements has one (`identity * 2^-600`, MYLA-796).
- line 685: elements has one (`identity * 2^-600`, MYLA-796).
- line 785: or not finite (MYLA-796).
- line 942: that names the shape (D184, MYLA-796).
- line 1146: both (MYLA-796).
- line 1333: (MYLA-796; `json_nan` tests it, as a NaN equals nothing).
- line 1412: matrix whose shape lies (D184, MYLA-796).

## lib/std/linalg/matrix32.my

- line 1: std.linalg.matrix32: square matrices of 2 to 4 and matrices of any shape of float32 (D201, MYLA-587).
- line 12: right-handed). `m[(row, col)]` is an element, `m[i]` a column (D200).
- line 211: overflows (MYLA-796).
- line 418: overflows (MYLA-796).
- line 646: overflows (MYLA-796).
- line 844: that names the shape (D184, MYLA-796).
- line 1048: both (MYLA-796).
- line 1235: (MYLA-796; `json_nan` tests it, as a NaN equals nothing).
- line 1314: matrix whose shape lies (D184, MYLA-796).

## lib/std/net.my

- line 2: lookup (MYLA-346, MYLA-984).
- line 14: that waits with the task suspended, the other tasks running (D124);
- line 86: runtime error (D184).
- line 806: `listen`, with up to `backlog` connections waiting to be accepted (MYLA-548: a burst of connects past the queue is refused or reset by the system). The system may take fewer (Linux: `net.core.somaxconn`, 4096 by default). A `backlog` below 1 is a runtime error (D184).
- line 1333: Lines of text from a TCP stream (D180): `net.line_reader(s)`, then `await r.read_line_async()` in a task, which waits with the task suspended, as `read_async` does, where `io.buffered(s).read_line()` blocks its worker. Write to the stream itself (a copy of `s` is the same connection): `w.write_async(bytes.from_str(line + "\n"))`. The reader owns what it read past the last line it gave; `rest()` hands that over.
- line 1347: the longest line taken, in bytes without its "\n" (-1: any, MYLA-548), and whether the line given last was cut off by the end of the stream
- line 1362: their "\n" (MYLA-548): a longer one is `InvalidData`, as soon as more than `max_line` bytes of it are there, and so is every read after it, so the reader holds no more than about `max_line` and a read's bytes. A negative `max_line` is a runtime error (D184).
- line 1403: Whether the line given last ended at the end of the stream, without a "\n": a peer that closed in the middle of a line (MYLA-548).

## lib/std/num.my

- line 1: std.num — numbers from text (MYLA-79).
- line 7: (`f64_literal_bits`, `f32_round_bits`), so it needs no float arithmetic (MYLA-29). Up to 19 significant digits with a 128-bit approximation of the power of ten (Eisel–Lemire), and in big integers only where that can't decide the rounding (MYLA-843).
- line 1141: trailing zeros in `m`, of the bits `bits` of a positive finite float (`0` gives `(0, 0)`): of the decimals with the fewest digits that read back as it, the nearest, the even one of two as near, as Python's repr writes it. Giulietti's Schubfach (Java's `Double.toString` since 19, but without its second digit for the least subnormals): the float's interval of reading back, scaled by a power of ten rounded up to 126 bits with sticky rounding, holds at most one decimal of one digit fewer than the scaled float has, and else one or two of its digits (MYLA-911).
- line 1173: The shortest decimal of a float32, as `shortest_digits` gives a float64's, of the bits `bits` of a positive finite float32: of the decimals with the fewest digits that read back as it, rounded to a float32 directly, the nearest, the even one of two as near (as Java's `Float.toString`, Ryū's `f2s` and numpy's repr write it). Read as a float64 and then rounded, as a literal is (D155), the same digits read back: the double rounding moves no float32's shortest digits (all 2^31 bit patterns checked, MYLA-1080).
- line 1458: 0), rounded on its exact binary value to nearest, ties to even (D139): "3.14" for (3.14159, 2), "2.67" for (2.675, 2) since 2.675 is 2.67499… in binary, "0.12" for (0.125, 2). "nan", "inf" and "-inf" as format_float writes them; a negative value that rounds to zero keeps its sign.
- line 1542: print's (`f"{x}"`, D155), so std.data.json writes what print does (MYLA-849).
- line 1599: The reason in words, with the byte of a bad digit (D168).
- line 1872: `n` in lower-case hex, with leading zeros up to `width` digits; a negative `width` is a runtime error (D184).

## lib/std/option.my

- line 1: std.option: methods on `Option<T>` and `Result<T, E>` (MYLA-324, D164).
- line 76: (`#track_caller`, MYLA-435).
- line 151: (`#track_caller`, MYLA-435). Unlike Rust's, the message doesn't show the error, which may have no `Format`.

## lib/std/path.my

- line 1: std.path: paths as strings (MYLA-326, D164).
- line 10: `std/path_windows.my` (MYLA-704, D215: the loader's copy for the target, as Python's `os.path` is `ntpath` there), the same functions on Windows' paths: `\` a separator too, a drive or a UNC share before the root.

## lib/std/platform/path_style.my

- line 1: std.platform.path_style: how the target spells a path (MYLA-704, D215), which std.path, std.fs and std.glob read: Linux's and WASI's here. A target whose paths differ has a copy of its own beside its platform module (`path_style_windows.my` beside `platform_windows.my`), which the loader takes for this one, as it takes `std/platform/platform.my`'s (`for_target`). A module this small, so that knowing the target costs a check nothing: std.platform's constant made checking a program that imports std.path 26.2 M → 40.4 M instructions (2026-11-15, against 194c9dc).

## lib/std/platform/path_style_windows.my

- line 1: std.platform.path_style: how the target spells a path (MYLA-704, D215): Windows', the loader's copy of `std/platform/path_style.my` for x86-64 Windows (`for_target`, as `platform_windows.my` is `std/platform/platform.my`'s there).

## lib/std/path_windows.my

- line 1: std.path on Windows' paths (MYLA-704, D215): std.path's functions, with the same names and types, for x86-64 Windows, whose `std/path.my` the loader makes this file (`for_target`), as Python's `os.path` is `ntpath` there; a program on any target may import it as `std.path_windows` to read Windows' paths.

## lib/std/image/png.my

- line 1: std.image.png: PNG images read and written (MYLA-961, D313).

## lib/std/image/pnm.my

- line 1: std.image.pnm: the Netpbm formats (MYLA-960). PBM (P1, P4), PGM (P2, P5), PPM (P3, P6), each in its ASCII ("plain") and binary form, and PAM (P7) with every tuple type of 1 to 4 channels; samples of 1 to 16 bits (any MAXVAL from 1 to 65535). This is the format the image tests write their expected pixels in.

## lib/std/process.my

- line 1: std.process — process control (D29): the command-line arguments, the environment, termination, and child processes (D73, D129, D147).
- line 22: (`""` included), or `None` when there is no such variable (MYLA-243).
- line 33: Linux, which can't fail; D-Bus's `AUTH EXTERNAL` sends it, MYLA-1584); `None` where users have no number: on Windows (a user is a security identifier there) and on wasm32 (WASI has no users).
- line 70: Why a process could not be started (D129): the program isn't there, may not be run, or the target has no processes at all (`Unsupported`, wasm32); `Cancelled`: the task waiting for it was asked to stop (D96); `InvalidInput`: what no process can take, such as an environment variable name with `=` in it (D160) or a NUL byte in the program's name, an argument or the directory; `WorkingDir`: the directory `cwd` gave can't be entered, with why (D189, MYLA-716: `NotFound`, `NotADirectory`, `PermissionDenied`, …, on every target); `Other` holds the platform's own code for anything else.
- line 332: several (D147).
- line 397: The command run with the environment variable `name` set to `value`. A name no variable can have (empty, or holding `=` or a NUL byte) makes `output` fail with `SpawnError.InvalidInput` (D160) and run nothing (MYLA-295).
- line 460: straight from it, as a shell's `a | b` joins them (MYLA-378): `spawn` hands the stream over to the new child and closes this process's end, so it can't be read here after (`Other(9)`), nor given to a second command.
- line 471: The command's standard output a pipe this process reads (`Piped`, as without this), this process's own (`Inherit`) or nothing (`Null`), MYLA-378. A stream that isn't a pipe can't fill up: a child writing much to it never waits for this process. `output` takes it too (an output that isn't a pipe is empty in its `Output`).
- line 722: child's output meanwhile (on one worker a blocked write never let it, MYLA-340's deadlock). `Pollable`, for a wait of one's own. `close` ends the child's input.

## lib/std/image/qoi.my

- line 1: std.image.qoi: the Quite OK Image format (MYLA-960), the whole specification

## lib/std/linalg/quaternion.my

- line 1: std.linalg.quaternion: quaternions of float64 (D201, MYLA-587).
- line 160: underflow (MYLA-796): then of it scaled by its largest component.
- line 261: (MYLA-796; `json_nan` tests it, as a NaN equals nothing).

## lib/std/linalg/quaternion32.my

- line 1: std.linalg.quaternion32: quaternions of float32 (D201, MYLA-587).
- line 160: underflow (MYLA-796): then of it scaled by its largest component.
- line 261: (MYLA-796; `json_nan` tests it, as a NaN equals nothing).

## lib/std/random.my

- line 1: std.random: pseudo-random numbers from a seeded generator (MYLA-337).

## lib/std/regex/regex.my

- line 1: std.regex: regular expressions in linear time (MYLA-335, D164).
- line 14: tests. Strings are bytes (D164): a class matches one byte, `.` matches one byte, case folding is ASCII, and positions are byte offsets.

## lib/std/set.my

- line 1: std.set: a set of values in insertion order (MYLA-330, D164).
- line 4: the order in which the elements were first inserted (D105), and its average constant time for `insert`, `remove` and `contains` (MYLA-310). An element is what a map key can be: a type that is `Eq` and `Hash` (D163, MYLA-313), an integer, `char`, `bool`, `str`, a tuple or list of such, a struct or enum with `#derive(Eq, Hash)`; so `T: Eq + Hash`.
- line 10: A constructor needs an expected type, which fixes `T` (MYLA-315): `var s: Set<str> = set.new()`, a field, a parameter or a return type. `for x in s.iter()` visits the elements (D171); `==` is the same elements in any order.
- line 26: The set of the elements of `xs`, in the order they first occur there. A NaN element is the runtime error `cannot hash NaN` at the call, as for `insert`, `remove` and `contains` (MYLA-850).
- line 75: An iterator over the elements, in insertion order (D171): `for x in s.iter()`, or a pipeline of `std.iter`. It holds the elements `items()` gives, as `std.map`'s `iter` holds its pairs.

## lib/std/signal.my

- line 2: awaits (MYLA-350).
- line 77: The interrupt and terminate signals being caught: what `listen` gives. Its handle is the listener's, an entry of the runtime's table (D181): a copy is the same listener, and one closed or built by hand reaches nothing (no signal, no descriptor's byte, no other listener).
- line 120: copy, does nothing (MYLA-548: it stopped another listener's signals), and so does one of a value built by hand.

## lib/std/str.my

- line 1: std.str: methods on str (MYLA-321, D164).
- line 55: which is fastest for the needles text has; one that spends more than a few comparisons a byte on partial matches goes on with the two-way search (M25), so the time is linear in the length of the text.
- line 318: The bytes of the text, in one copy (D180): what a stream's `write` takes, `w.write(line.bytes())`.

## lib/std/system_error.my

- line 1: std.system_error: the words for a system's own error code (MYLA-716), which std.rt and std.io give a failed write (`write failed: no space left on device`): Linux's errnos here, and WASI's, which wasm32's platform module gives as Linux's (MYLA-426). A target whose codes differ has a copy of its own beside its platform module (`system_error_windows.my` beside `platform_windows.my`, Windows' codes), which the loader takes for this one (`for_target`), as it takes std.platform.path_style's. A module this small, as std.rt is in every program and std.io in most.
- line 10: The code is what an `IoError.Other` holds past the causes (D219): never one of the causes std gives a number of its own (`code_number`).

## lib/std/system_error_windows.my

- line 1: std.system_error for x86-64 Windows (MYLA-716): the words for Windows' own error codes (winerror.h's, and Winsock's WSAE… codes), which the loader takes for `std/system_error.my` there (`for_target`, beside `platform_windows.my`). A failed write says what Windows' own message for the code says (`FormatMessage`'s English text, from a small letter and without its full stop), as Linux's says what `strerror` does.
- line 8: The code is what an `IoError.Other` holds past the causes (D219): Windows' own number, `Other(112)` a full disk.

## lib/std/task.my

- line 1: std.task — running a number of child tasks known only at run time (D89, docs/Language/Concurrency.md), notifiers that park a task until another wakes it (MYLA-387), and on them channels, worker pools and the first of several (MYLA-351, further below).
- line 11: its half: a child's captures are copied (D89), so passing the whole list down would copy it at every level.
- line 49: children) is asked to stop (D96). Only a flag: the child sees it with
- line 58: Whether the running task, or a task above it, was cancelled (D96): false in the program's first task and outside any task.
- line 64: `await task.yield()`: a turn for the other tasks, and nothing else (D107, MYLA-228). The running task goes behind the ready ones (D110) and goes on when its turn comes; a task the end of the program stopped stops here (D97), so a loop that would never wait otherwise (a sibling spinning while another fails) gives the others a turn with it.
- line 74: milliseconds (none for `ms <= 0`), the other tasks running meanwhile (D124). Natively the task waits on the executor's timers, which an idle worker polls. Tasks whose time comes at once go on earliest first (for one deadline, in the order they went to sleep); on a busy program a task whose time came while others ran may go on after a later one. With
- line 86: result, or `None` when `ms` milliseconds passed first (D124). The child is then cancelled (D96: its sleeps end at once, and it stops where it looks at `cancelled()`), and awaited before this returns either way.
- line 168: giving `false`, and it is freed (D181). A later wait or `listen`, through any copy, gives `false` at once (D195); a later wake is a runtime error, and so is a second close.
- line 179: woken, false when the task was asked to stop (D96).
- line 193: whose waits give `false` (D195).
- line 217: without taking a permit (MYLA-1190): what a wait on the listener would end at once for, `notify_one`'s permits aside. False on a closed notifier.
- line 456: the waiting task was asked to stop (D96)
- line 949: one a job), each taking the next job when it has finished one: the results in the order of `jobs`. Each worker gets a copy of `jobs` (D89). The pool doesn't look at `cancelled()` itself: when it is cancelled, `f` is, and decides what to return.
- line 1042: The index and the result of the function of `fs` that finishes first, all of them run as child tasks at once; `None` when `fs` is empty. The others are then cancelled (D96) and awaited, and their results dropped. Each function sends its index to a channel when it has finished, and `first` waits on it: it goes on as soon as the first one sends.
- line 1447: The task `id` asked to stop (D96), or started so when it waits for a turn: false when it had finished. It still runs to its end, and its result comes out of `next`.

## lib/std/term.my

- line 2: styles and colours, escape sequences, keys and a line editor (MYLA-350).
- line 179: bytes of a line and drops the rest, MYLA-548); a read of the input gets the keys as typed, without that editing. `restore` puts the mode back; it ends with the program, signals included, as raw mode does (D187, D192).

## lib/std/test.my

- line 1: std.test — what a test function needs beyond `#test` (D162, MYLA-304).
- line 8: `tests/` (MYLA-306). Every failure is a runtime error, as `assert`'s is: a case fails the way a program fails, and `myla test` is the one place that goes on after one.
- line 100: The path of the project's program, built by `myla test` before the files of `tests/` run (MYLA-306); a runtime error elsewhere.
- line 185: The case `argv` starts a run at, `<harness> --from <n> <nonce>` (MYLA-370); -1 when it names none.
- line 195: The head of the records of the run whose nonce is `nonce` (D191).
- line 206: This process reports its cases with records (D191): their head, from the nonce `argv` names after `--case <n>` or `--from <n>` ("" without one, and then no records), given to the runtime too, which writes the record of a
- line 275: --watch-groups` (MYLA-819): the runner names on its input the group of the case that runs, a line with its ID (0: none runs); when the input ends, so did the runner, and the group named last is killed (a runner killed, or dying with `myla test`, leaves the group of the case it ran, whose child the case's death didn't end). It leads a group of its own, so a Ctrl-C meant for `myla test` doesn't end it first. Else nothing.
- line 389: How a case's process ended as `case_outcome` takes it: its exit status, or minus the signal that ended it. On Windows a status has all 32 bits of the code (D224), and one past 255 is taken modulo 256, as D216 has tests compare it: `exit(-1)`'s 0xFFFFFFFF is 255, not signal 1 (MYLA-943). On Linux a status is 0 to 255 already.
- line 710: (with the records of the run whose head is `head`, D191). A case that ended without one ended outside the runtime: by a signal, or by a trap an
- line 775: A record of a case's end on its stderr (D191): its kind (`P`, `F`, `E`, `X`; "" when there is none), its number, its text, and stderr without it.

## lib/std/text.my

- line 2: text layout (MYLA-341, D164).
- line 481: `int`'s range is an `Overflow` error where it starts (D184; `longs` reads

## lib/std/image/tiff.my

- line 1: std.image.tiff: baseline TIFF files, read and written (MYLA-965, D313).

## lib/std/time.my

- line 1: std.time — the clock (D124, MYLA-230), durations, instants and civil time in UTC (MYLA-334).
- line 102: 292 years either way is a runtime error, in every build (D184).

## lib/std/data/toml.my

- line 1: std.data.toml — TOML 1.0 documents, read and written (MYLA-89, MYLA-402, MYLA-407).
- line 13: checks the document (the project tool, MYLA-93) can point at them.
- line 15: `to_string` writes a document back (MYLA-402), so that `parse` reads it as the same value, keys in the same order (see "Writing" below).
- line 18: Typed values (MYLA-407, as std.data.json's D172): `ToToml` and `FromToml`, their impls for the built-in types, and `encode`/`decode<T>` over them; `#derive(Toml)` writes a struct's or an enum's impls, calling the helpers below (`members`, `member`, `optional_member`, `variant_of`, `unit_variant`, `payload`, `unknown_variant`) by name, so they keep their signatures.

## lib/std/unicode.my

- line 2: general categories and character widths beyond ASCII (MYLA-983).
- line 5: identifier tables (selfhost/unicode.my), by scripts/gen_std_unicode.py: every property of a code point is a record found through a three-stage trie, and the case mappings are runs of code points that move by one delta. The module is imported (`import std.unicode as unicode`), never implicit, so a program that doesn't import it carries none of it (D258).

## lib/std/collections/unionfind.my

- line 1: std.collections.unionfind: disjoint sets of the integers 0 to n - 1 (MYLA-342, D164).
- line 139: A failure of the method `name` if `x` isn't an element (D184).

## lib/std/url.my

- line 1: std.url: percent-encoding, query strings and URLs (MYLA-329, D164).
- line 27: The reason in words, with its position (D168).

## lib/std/uuid.my

- line 1: std.uuid: universally unique identifiers, RFC 9562 (MYLA-337).

## lib/std/linalg/vector.my

- line 1: std.linalg.vector: vectors of float64 (D201, MYLA-587).
- line 11: `v[i]` reads a component and `v[i] = s` writes one (D200); `dot`, `cross`,
- line 13: (map keys, D198), print as `(1, 2, 3)` and are JSON arrays, `[1.0, 2.0, 3.0]`,
- line 153: (MYLA-796): then of the vector scaled by its largest component.
- line 403: (MYLA-796): then of the vector scaled by its largest component.
- line 654: (MYLA-796): then of the vector scaled by its largest component.
- line 948: (MYLA-796): then of the vector scaled by its largest component.
- line 1016: (MYLA-796; `json_nan` tests it, as a NaN equals nothing).
- line 1101: A NaN component is written `null` and reads back as NaN (MYLA-796).

## lib/std/linalg/vector32.my

- line 1: std.linalg.vector32: vectors of float32 (D201, MYLA-587).
- line 11: `v[i]` reads a component and `v[i] = s` writes one (D200); `dot`, `cross`,
- line 13: (map keys, D198), print as `(1, 2, 3)` and are JSON arrays, `[1.0, 2.0, 3.0]`,
- line 153: (MYLA-796): then of the vector scaled by its largest component.
- line 403: (MYLA-796): then of the vector scaled by its largest component.
- line 654: (MYLA-796): then of the vector scaled by its largest component.
- line 948: (MYLA-796): then of the vector scaled by its largest component.
- line 1016: (MYLA-796; `json_nan` tests it, as a NaN equals nothing).
- line 1101: A NaN component is written `null` and reads back as NaN (MYLA-796).

## lib/std/window/window.my

- line 1: std.window — windows, their events and a surface to show pixels on (D314, MYLA-985).
- line 6: std.window.page, MYLA-1145), or a headless one when
- line 18: makes the window's waiting or next `next_event` give `Event.Wake` (MYLA-1190), so a task can wait for "a window event or a message".
- line 74: the window's `Waker` was woken (MYLA-1190): one or more `wake()`s since the last `Wake`
- line 141: Why a window failed (D168).
- line 144: no windows on this target (D132), or not yet
- line 557: answer, in milliseconds (MYLA-1042): a program that is busy or gone can't hang the window for longer.
- line 678: A handle that ends a window's wait (MYLA-1190): `wake()` from any task or actor makes the window's waiting or next `next_event` give `Event.Wake`. Copies reach the same window; wakes before the window looks coalesce into one `Wake`, and none is lost.
- line 697: The pointer's shape over a window (MYLA-1043, MYLA-1141): what a control under it asks for. X11 draws them from its cursor font, Windows from its system cursors; a headless window keeps the last one.
- line 726: The colours of the system's frame around a window (MYLA-1432): a dark frame, and the title bar's, its text's and the border's colours where the platform takes them (`None`: the system's own). Alpha is ignored.
- line 784: the pointer's shape asked for, and the frame's colours (MYLA-1043, MYLA-1432)
- line 1568: The window's waker (MYLA-1190), made at the first call: a handle any task may keep, whose `wake()` makes this window's waiting or next `next_event` give `Event.Wake`. Every call gives the same one.
- line 1582: Whether a wake came since the window last gave `Wake` (MYLA-1190): then the window looks afresh from now on. Wakes that come between the look and the new listener are in this one `Wake` (they happened before it is given, so their messages are there to be read).
- line 2010: `text` put on the system's clipboard (X11's `CLIPBOARD`), for this and other programs to paste, until another program puts something there (MYLA-1042, MYLA-1140; D383, proposed). Async because it may have to wait: on Windows for another program that holds the clipboard open, on a headless window for the clipboard it shares. `Closed` after `close`.
- line 2022: there is none or it holds no text. The task waits for the program that owns it to answer (on X11 a conversation through the server), at most `CLIPBOARD_WAIT_MS`: the events that come meanwhile are kept for `next_event`, in order, and the window goes on answering for its own clipboard (D383). A program that doesn't answer in time is `Protocol`.
- line 2048: this one, which must be headless too (else nothing changes): what one puts there the other reads, as two windows of a program on a display would. A headless window's clipboard is its own (and its copies') until then: Myla has no global variables (D28).
- line 2157: The pointer's shape while it is over the window (MYLA-1043, MYLA-1141; D384, proposed): from now on, until the next call. A shape the system can't show is shown as the nearest it has; nothing fails.
- line 2188: platform takes them (MYLA-1432; D384, proposed): `dark` for a dark title bar, and on Windows 11 the title bar's, its text's and the border's colours (`None`: the system's). A hint: a platform or a window manager that doesn't take it leaves the frame as it was, and nothing fails. `frame_colors()` gives what was asked.
- line 2293: device pixels (MYLA-1590): X11's from the window manager's ConfigureNotify or a TranslateCoordinates round trip, a headless window's where `set_origin` put it ((0, 0) at first). `None` where the system doesn't say: in a page (a browser tells no page where its canvas is on the screen), on Windows until std.platform calls `ClientToScreen` (MYLA-1615), and on a closed window.

## lib/std/window/page.my

- line 1: std.window.page — a window in a web page: the host's canvas (MYLA-1145, D344): what std.window's page backend asks of std.platform and how it reads the canvas's events.
- line 144: The page's accessibility mirror (MYLA-1588, D455): invisible elements the host keeps over the canvas for assistive technology, from what a program sends it (lib/ui's snapshot of its semantic tree, encoded), and the actions a screen reader did to them, as text, for the program to take. Its descriptor is ready, for the poller, while actions wait.

## lib/std/window/windows.my

- line 1: std.window.windows — a window of Windows' own, `user32` and `gdi32` (MYLA-1106): what std.window's Windows backend asks of std.platform and how it reads Windows' messages.
- line 8: [wParam][lParam][extra]` and sets an event (D343, proposed;
- line 21: MYLA-1141), the frame's DWM attributes (`Win.frame`, MYLA-1432).
- line 23: Not here (their own tasks): input methods, drag and drop (MYLA-1142, MYLA-1143).
- line 284: Why std.platform's window failed, as a cause (D209): std.window turns it into a `WindowError`.

## lib/std/window/x11.my

- line 1: std.window.x11 — the X11 core protocol, in Myla (MYLA-986): what std.window's Linux backend says to an X server and how it reads the answers. No primitive: the connection is std.net's Unix-domain socket (MYLA-984), or TCP for a remote display.
- line 19: - The selections (MYLA-1042): `Conn.own` takes `CLIPBOARD` or `PRIMARY`
- line 30: Not here (their own tasks): the shared-memory extension (MYLA-1041), input methods (MYLA-1044), Xcursor's themes.
- line 462: The events a window of std.window selects: key press and release, button press and release, pointer motion, exposure, structure (its size) focus and property changes (INCR's pieces of a selection, MYLA-1042).
- line 919: the window's size, its corner's place (in its parent's coordinates; in the root's in one a window manager sent, MYLA-1590) and whether it was sent (SendEvent)
- line 1092: One read on the connection's stream `s`, then `n` notified (`notify_one`): a window's wait for its socket as a task of its own, so that the window's task can wait on its waker's notifier for both (MYLA-1190). The read's result goes back to `Conn.took_read`, also when the task was cancelled after it read: no byte is dropped. A read the cancel ended notifies no one (its permit would end the window's next wait at once, whose cancel would leave another: a busy loop).
- line 1159: the selections (MYLA-1042): their atoms once interned, the texts this client owns, the transfers by INCR under way
- line 1166: (MYLA-1043)
- line 1173: The atoms of the selections' conversation (MYLA-1042), interned at the first use; PRIMARY (1), ATOM (4), STRING (31) are predefined.
- line 1186: A selection sent by INCR (MYLA-1042): to `requestor`'s `property`, as `kind`, the bytes `data` from `at` on, a piece each time the requestor deletes the property, the empty piece last.
- line 1366: reply's or a generic event's length once its head is there. (Asking for 32 more than there are would wait for the next packet, which may never come: a reply's tail of 8 bytes, MYLA-1042.)
- line 1540: coordinates): TranslateCoordinates, a round trip (MYLA-1590).
- line 1560: The selections' atoms, interned at the first call (MYLA-1042).
- line 1604: The selections' events answered (MYLA-1042): a client's SelectionRequest for a selection this one owns, a requestor's deletion of the property an INCR transfer waits for, the loss of a selection. Whether the event was one of them.
- line 1741: which some window managers read (MYLA-1432).

## lib/std/data/xml/xml.my

- line 1: std.data.xml: a non-validating XML 1.0 parser and writer (MYLA-348, D164).
- line 16: name US-ASCII or ISO-8859-1, which is converted. Strings are bytes (D164), but the parser checks that the text is well-formed UTF-8 and holds only XML's characters.
- line 1483: once a read (MYLA-460). The bytes read before a read that fails are kept, so the next `read_event` goes on where it failed (MYLA-857).

## lib/std/data/yaml.my

- line 1: std.data.yaml: the safe subset of YAML 1.2 (MYLA-349, D164).
- line 88: a float would hold only roughly (D184)

## lib/ui/access.my

- line 1: Accessibility (docs/Architecture/UI.md, "Accessibility"; D450, D451): what assistive technology does to an element by its number, without a pointer (MYLA-1580). The semantic tree says what each element offers (`Semantic.can`); `Runtime.perform` does it the way the keyboard or the element's own handler would, so a screen reader's "activate" reaches a button scrolled out of view, a row of a lazy list or a menu's button alike, and nothing is pressed under a pointer.
- line 9: And what every platform's bridge reads (MYLA-1583, D450, D456): after a frame whose tree changed, while a bridge listens, the loop publishes a `Snapshot` of the tree with the `Change`s since the last one, through each bridge's `AccessPort`; the bridge's requests (listening on or off, an action by element number) come back as the automation server's do, on a channel that wakes the window, and are served between frames.
- line 132: window (its title, its size in points, its scale, the element focused, 0 for none, its language: the tag of the locale its root speaks, `en-GB`, `de-CH`, MYLA-1636) and its elements in order, each with its number and its parent's (0: the window). A bridge answers a screen reader's queries from the latest one without asking the UI task (and gives the language as AT-SPI's `Locale`, the mirror's `lang`; a part in another one says it in its element's `Semantic.lang`, MYLA-1718).
- line 359: why the actions asked since couldn't be done; the window's top-left corner on the screen in pixels (`Window.origin()`, None where the system doesn't say) and whether it has the keyboard's focus (MYLA-1585: AT-SPI's screen coordinates and its window events).
- line 394: A bridge's end of its connection to the UI loop (D450): updates come in, requests go out, each a channel; a request wakes the window, as a post to the inbox does (D361). Copies reach the same connection.
- line 411: Snapshots sent from now on (`on`), or no more: a bridge listens while it has a client (D456); nothing is built while none listens.
- line 470: Whether `MYLA_UI_ACCESSIBILITY` turns every bridge off (D456).
- line 541: tree was rebuilt since the last one, something was said, an action was refused or a whole one was asked for; nothing at all while none listens (D456). `title` is the window's, `origin` its place on the screen, `active` whether it has the keyboard's focus (a change of either is sent too).

## lib/ui/app.my

- line 1: The app loop (MYLA-1184, docs/Architecture/UI.md, D354): a model with messages. One UI task owns the model; one inbox (a `task.Channel`) takes the messages of actions, senders and jobs; the window's events are read by the same task. `update` never waits: work that takes time is a job it returns, run as a task of the run's group. A rebuild and a frame happen only when something changed, and only the damaged rectangles are painted.
- line 71: (`deps`). `inbox`, `waker` (the window's, which every post wakes: MYLA-1190) and `relay` are internal. A component's context, made by `map`, posts through `relay` (its messages wrapped in the parent's), and its `inbox` is one nobody reads.
- line 131: `text` said by a screen reader, though nothing on screen shows it (MYLA-1581): "Saved", "3 results". Returned from `update`, it is announced as `update` returns, politely (when the screen reader is done speaking) or at once (`.Assertive`). A text that is on screen and changes is better a live region (`.live()`).
- line 141: frame showed it (MYLA-1635): for what `update` needs as a string (the clipboard, a file's name). A message kept in the model and shown by a view follows a language switch by itself; a string made here doesn't.
- line 208: program looks the same on every machine (MYLA-1283).
- line 219: the theme (MYLA-1432)
- line 315: `default_families`), with its bold face if it has one. The window's frame (its title bar and border) left in the system's colours: by default it takes the theme's, dark with a dark theme, where the platform allows (MYLA-1432).
- line 325: An accessibility bridge (MYLA-1583, D450): `f` runs as a task of the run's group with its port to the loop, from the loop's start until the window closes; it asks for snapshots with `port.listen()` while it has a client, reads them with `port.next()`, and sends actions with `port.act(eid, a)`. With `listening`, it is sent updates from the first frame without asking (D456: a browser's mirror must exist before a screen reader looks). `MYLA_UI_ACCESSIBILITY=off` starts none.
- line 853: The run speaks the language `o` asks for (MYLA-1635); a title that is a message is made text again when it changes.
- line 864: `.locale(tag)`, MYLA-1636): the tags asked for, and a domain's catalogs.
- line 911: The frame colours of a window showing the theme `t` (MYLA-1432): dark for a dark theme (its window's colour darker than its text's), the title bar in its surface's colour, its title in its text's, the border its border's.

## lib/ui/atspi.my

- line 1: The Linux accessibility bridge: AT-SPI2 spoken in Myla (MYLA-1585, MYLA-1586, D453; docs/Architecture/UI.md, "The AT-SPI2 bridge").
- line 11: registered with the registry, turns listening on (D456: nothing is built before); from then on each update's changes become AT-SPI's events, and the actions a client asks for go back to the loop as `port.act`.
- line 1524: Whether lib/ui starts the AT-SPI bridge by itself (D456, D490): on Linux, unless `MYLA_UI_ACCESSIBILITY=off`; for a headless window only when
- line 1733: The AT-SPI2 bridge (MYLA-1585, D453): a bridge of `Options.bridge`'s kind that lib/ui starts by itself (`atspi_wanted`). It finds the accessibility bus, connects, serves the elements' objects, registers with the registry (`Socket.Embed`), and from a client's first call (or a registered event listener) on takes the loop's updates and emits their events. A bus that isn't there ends it silently; one that refuses, vanishes or sends what is no message, with a line on stderr; never the program.

## lib/ui/audit.my

- line 1: The accessibility audit (MYLA-1582, D457; docs/Architecture/UI.md, "Accessibility"): what a test can find wrong with a window before a screen reader's user does, from the semantic tree and the display list, without pixels.
- line 15: The language audit (MYLA-1641, D488; `language_audit_of`), run in the pseudo-locale `qps`, where every message is bracketed and about 40 % longer:
- line 28: locale, where it takes one (MYLA-1707; in a shipped locale too).
- line 66: answer, MYLA-1582): its rule, query, element number, role's name, box in points and what is wrong.

## lib/ui/automation.my

- line 1: The automation server (MYLA-1282, MYLA-1550; docs/Architecture/UI.md, "The automation server"): any program's run driven from another process.
- line 9: turns each line it sends into a `Request` on a channel, waking the window as a post to the inbox does (D361). The loop serves the requests after it drains the inbox: one at a time, in order, each answered with one line once the frame that followed it is painted.
- line 970: The window events of a run written to a file (MYLA-1553): off, or the file `MYLA_UI_RECORD` names, which gets each event the loop takes but frames and wakes, a line each in std.window's text form (`key tab down`, `button left down 40 30`, `text Tea`; positions in pixels). A headless window replays such a file (`MYLA_WINDOW=headless`, `MYLA_WINDOW_EVENTS=PATH`).

## lib/ui/binding.my

- line 1: Bindings (MYLA-1184, docs/Project/GUI-plan/Data-bindings.md): a value and the action that sets a new one, handed to a control so that it doesn't know where the value lives. `cx.bind(self.name, Msg.Rename)` makes one; `map` converts it both ways.

## lib/ui/by.my

- line 1: Queries of the test driver (MYLA-1185, docs/Architecture/UI.md): which elements of the semantic tree a test means, the way a user finds them. `by.id("save")`, `by.label("+")`, `by.text("3 items")`, `by.role(.Button)`, `by.within(by.id("row-3"), by.role(.Toggle))`.
- line 29: An element whose label (its name) is `s`: a button's or a toggle's text, a text field's placeholder, a text; what `.accessibility_label` names it, in place of any of these (MYLA-1581).
- line 41: An element whose label came from the message `m` (MYLA-1636): its key and its arguments the same, in whatever language the window speaks. A test that finds elements by message runs in every locale.
- line 54: The drag source that carries the text `s` (`.draggable(kind, s)`, MYLA-1670): a to-do's row by its id, whatever it shows. It is no label: a screen reader never says it.

## lib/ui/containers.my

- line 1: Split panes, tabs and trees (MYLA-1305, docs/Architecture/UI.md, "Split panes, tabs and trees").
- line 4: `split(axis: .Horizontal) { a; b }` shows two panes with a divider between them that the pointer drags and the arrows move when it has the focus; each pane keeps the least size it answers to a proposal of none (`.frame(min_width: 120)`), a double click or Enter puts the divider back, and the panes are clipped. Its position is the element's own state (as a scroll view's offset is, D359), or a binding's (`.split_position(b)`); `keep` says what a resize keeps: the proportion, or the leading or the trailing pane's size in points (a sidebar that stays 220 points). Three panes are two splits nested.
- line 15: (its look a function of each tab's state, D357) and only the selected tab's content: the others are not built, and what their elements kept (a scroll offset, a caret) goes with them (D375, proposed). The arrows move between tabs while the bar has the focus.
- line 72: a `str` or a message (MYLA-1635)

## lib/ui/controls.my

- line 1: The controls (MYLA-1186, docs/Architecture/UI.md): toggles and checkboxes, text fields, sliders, steppers, segmented pickers, progress bars, labels and links. Each control's look is a style: a plain function from the control's state (hovered, pressed, focused, enabled, its value) to a `View`, read from the environment (`.toggle_style(f)`, `.text_field_style(f)`, …) the way `.button_style(f)` is (docs/Project/GUI-plan/Styling.md). The built-in styles below are written with the same public API a program would use.
- line 317: `action` on a double click inside the view (MYLA-1216): two presses of the primary button within 500 ms on the frame clock and 4 points of each other. What the presses do anyway (a row selected, a button fired twice) stays; the action comes after the second one's.
- line 325: The focus bound to `b` (MYLA-1478, MYLA-1365, D393): the view takes it when the binding turns true (or appears with it true), and lets it go when the binding turns false; the user moving the focus into the view sets the binding to true, out of it to false. The view's first element that takes focus is the one focused. A change of the binding while a modal layer it isn't in is open is passed over.
- line 335: The pointer's shape over the view (MYLA-1219), in place of the one the framework chooses (an I-beam over text, a hand over a link, the arrow over a disabled control): the innermost `.cursor` wins.
- line 713: What placing a control gives the core's node: its role, label, value, what it does with input, whether it takes focus, and its own drawing; the states the layout knows (`state_bit`s) and a value's range (MYLA-1580).

## lib/ui/dnd.my

- line 1: Drag and drop (MYLA-1304, docs/Architecture/UI.md, "Drag and drop"). A view says what it carries, `.draggable("task", t.id)`, and another what it takes, `.drop_target(accepts: (p) => …, on_drop: (p, at) => cx.send(…))`: the payload is a small erased value (a kind and a text, as a pasteboard holds), and a drop is a message, like every other change (D374, proposed). A press that moves 4 points becomes a drag (a press that doesn't stays a click); the framework holds the pointer, a picture of the dragged view follows it above everything, the source and the targets under the pointer show their state through a function of it (`DragState`, `DropState`, as styles do, D357); Escape or a release over nothing changes nothing. The keyboard does the same: Space picks a focused draggable up, the arrows move it between targets (and rows), Space or Enter drops it, Escape puts it back. Lists reorder their rows (`.reorderable(on_move:)`) and, as targets, report where a row would go, with a gap opened there and the list scrolled near its edges.

## lib/ui/element.my

- line 1: The element tree (MYLA-1183, docs/Architecture/UI.md, D353): what survives a rebuild. Each frame's views are matched with the last frame's elements, by key among siblings or else by position among the unkeyed siblings of the same kind; a matched view takes the element's number (`eid`), which keys everything an element keeps (its box, pressed, hovered, focused, a field's text). Matching also resolves the tree: groups join their container, `with_env` views are made, and a control gets its look from its state.
- line 47: `gone` collects the last tree's elements that no view matched (D392: what they kept goes with them). The slots' values by element (`slots`, lent by the runtime), where their writes go, and the slots it expanded with their first values (`locals`).

## lib/ui/events.my

- line 1: Events (MYLA-1183, docs/Architecture/UI.md): the window's events go to the element tree. Hit testing finds the topmost node that takes input; a press marks it pressed and captures the pointer, the release over it fires it; moving marks the hovered element; Tab moves the focus; keys and typed text go to the focused element. And the semantic tree: what each element is to a test or an assistive tool.
- line 26: presses of a double or triple click (MYLA-1216): 1, 2, 3, then 1 again, the last one's time and place in `click_at`, `click_x`, `click_y`; `by`, `by_lo` and `by_hi` are what a text field's drag extends by (1 a cluster, 2 a word, 3 all) and the word a double click selected.
- line 54: the views' own state (MYLA-1474): the slots' values by element, the queue their writes come through (the runtime's), and the slots the last match expanded, with their first values
- line 68: The editing commands a text view takes (MYLA-1215), for a program's menu or palette (`edit_commands`) and the framework's context menu. `CopyText(t)` puts `t` itself on the clipboard (`copy_action`).
- line 86: The action that puts `text` on the clipboard (MYLA-1215: a menu's "Copy id"), through the runtime of the environment `e` (`with_env`).
- line 148: Every map kept by element (D392, MYLA-1473) without the elements `gone`, which the last match found no view for: a gone element's state goes with it. Removed in place (no copy of a world taken here: a map shared would be copied whole by its first change); the tables the layout writes again each frame (`placed`, `grips`, the sources and targets, the triggers) need nothing. The elements the maps kept by element have an entry for, once a map (MYLA-1481: what a test of D392 checks without reaching the maps, which are the library's own): the state kept across frames and the tables the layout writes each frame.
- line 870: An element as a test or an assistive tool sees it. `selection` is a text's selection, its anchor and its caret as byte offsets in its value (a field's, an editor's text; (-1, -1) for an element without one, and for rich text, whose positions are in its document), `selected` the text selected, its first 1,000 bytes (MYLA-1221).
- line 876: For assistive technology (MYLA-1580, D451): `eid` is the element's number, the same across frames while the element lives (D353), and `parent` its parent's (0: the window, the tree's root); its states are `has(s)` and `states()`, what can be done to it without a pointer `can(a)` and `actions()`; `range` a slider's, a stepper's or a progress bar's numbers, `level` a heading's level (a tree's row's depth from 1; 0: none), `index` and `count` a row's place in its list (from 1; 0: none), `hint` its description, `live` how a change of its text is announced, `chars` its selection as `selection` is, in characters (code points) rather than bytes, as AT-SPI counts.
- line 887: `payload` is the text a drag source carries (`.draggable(kind, text)`, "" for any other element): the program's data, an id often, for a test to find it by (`by.payload`). It is no name, and no bridge says it. `lang` is the tag of the locale it and what is inside it speak where that isn't the one around it (`.locale(tag)`, MYLA-1718; "": the same, and the window's is `Snapshot.lang`).
- line 917: the message its label came from (MYLA-1636), None for a plain text: what `by.message` finds, in any language
- line 986: The test driver's `local` and `set_local` and a preview's `set_local` find a slot so (MYLA-1475, MYLA-1501).
- line 1005: The element of the slot of the view `view`'s state ("" for any view's, D423) around the node `at` (the nearest enclosing it), else the first inside it, as `slot_around` finds a slot by name; 0 for none.

## lib/ui/firacode.my

- line 1: GENERATED by scripts/gen_ui_font.py: don't edit (MYLA-1283).

## lib/ui/fonts.my

- line 1: The faces lib/ui draws text with (MYLA-1283, MYLA-1331, docs/Architecture/UI.md#fonts): a `Typeface` is a regular face and a bold one, and the font the tools carry, Fira Code 6.2's Regular and Bold (a subset, `ui.firacode`, generated by scripts/gen_ui_font.py), is the one a program gets when it names none, so its pictures are the same on every machine. Fira Code has no italic: an italic is the regular face sheared, for every family without an italic face. It is monospaced, so code spans, fenced blocks and the editor's `.monospaced()` use it as it is.

## lib/ui/geometry.my

- line 1: Geometry for the UI framework (MYLA-1182, docs/Architecture/UI.md): sizes, points, rectangles and insets in points (float), the proposal a parent makes to a child, and the alignments of stacks and frames.
- line 5: As much as a child wants: a proposal of this size asks a flexible view to take all it can. Whole points at the API (D352): `frame(max_width: INFINITY)`.

## lib/ui/heights.my

- line 1: Rows of their own heights (MYLA-1226, the proposed D385, docs/Architecture/UI.md, "Lists and grids"): what a list of measured rows keeps by element, and the index that makes a row's top and the row at an offset cost O(log n) at 100,000 rows.

## lib/ui/host.my

- line 1: The host of `myla preview` (MYLA-1264, the proposed D365; the protocol is docs/Project/Editor-plan.md's, version 1; docs/Architecture/UI.md, "Previews and the host"). The program `myla preview` builds is the file
- line 6: `serve` writes `hello`, then runs the preview shown (`preview.my`'s loop) on a headless window it owns, while a task of its own reads the standard input a line at a time: each line, a JSON object, becomes commands posted to the loop, which wakes on the session's notifier as it does on the inbox's posts (D361). After each frame that painted, a `frame` line goes out: the union of the frame's damage as a PNG, in base64. The input's end or `{"quit": true}` ends the process with 0; a runtime error ends it as any program's does, and `myla preview`, which reads the program's stderr, reports it as an `error` line.
- line 409: A `cursor`: the pointer's shape over the preview changed (MYLA-1219; optional, protocol 1: a client that doesn't know it passes it over).
- line 520: A message as the protocol writes it (MYLA-1636): `{"domain": "ui", "key": "copy", "args": [ ["n", {"int": 3}], …]}`, each argument by its type: `int`, `float`, `str` or `time` (Unix seconds).
- line 588: in the display list unknown: -1), or why `j` is none. A protocol 2 node written before MYLA-1580 reads with its states from its flags, no actions and no element numbers.

## lib/ui/lang.my

- line 1: The language a window speaks (MYLA-1635, D480, D483): labels that are messages, and the locale and catalogs that make them text. A view takes a label as a `str` (an f-string too) or as a std.i18n `Message`, through the trait `Labelled`; a message is kept in the view until the matcher makes it text against the environment's `Lang` (the tags asked for and a catalog maker for each domain), so a message kept in a model follows a language switch, and the semantic tree knows which message a text came from. Catalogs are made when a message of their domain is first shown in a locale, and kept by the runtime (`Lang.made`), so a program that shows no message parses none.
- line 68: The domain of lib/ui's own messages (D485).

## lib/ui/layout.my

- line 1: Layout (MYLA-1182, docs/Architecture/UI.md, D352): SwiftUI's protocol. A parent proposes a size, the child answers with the size it takes, the parent places it. Placing also writes the display list: a flat list of nodes in painting order, each with its box and the operations drawn before and after its children.
- line 73: A placed element: its box, the clip it is seen through, its drawing, what it is to the semantic tree and what it does with input. `end` is the index of its last descendant in the list. `states` are the states the layout knows (`state_bit`s: checked, selected, expanded, editable, …; focus, hover and the press are the interaction's), `access` what else it is to assistive technology, None for nothing (MYLA-1580).
- line 137: frames by the views' fingerprints: MYLA-1379), text sizes kept across frames, the nodes written. `keep` keeps answers across frames (tests compare pictures without it); `frame` counts layouts.

## lib/ui/list.my

- line 1: Lists (MYLA-1187, docs/Architecture/UI.md): a scroll view over many items whose rows are views and elements only while they are visible, with a margin. `list(items, key, row)` keeps the items and two closures, not views: the matcher asks for the rows the viewport shows (from the offset and the viewport of the last layout), each a keyed element, so a row's state follows its item; the layout places them at `index * row_height`, or, with `.row_height(estimated: h)`, each row at its own height, measured as it is built (MYLA-1226, the proposed D385: ui/heights.my keeps the heights by key and the index of their sums, and the first row shown is the anchor that corrections above it don't move). A selection goes through a binding of the rows' keys (their text

## lib/ui/local.my

- line 1: A view's own state (MYLA-1474, D390 to D393, docs/Architecture/UI.md): `local(name, initial) { (b) => view }` is a slot its element keeps, as it keeps a scroll offset. The value is stored erased, as std.data.json's `Json`, by element (`Interaction.slots`), and read back typed when the matcher expands the view once its element is known (as `with_env`'s views are made); a value that doesn't decode is the initial one. A write is a request: the binding's action posts the element and the new value to the runtime, which stores it after the event's actions and matches the last views again, without `update` or `body` (as D387's editing commands are carried out).
- line 35: Whether the tag `tag` is the slot of a `view` declaration's state (D419: its slot is named `view:<name>`, `view:<name>#<key>` with a `key`, D422), of the view `view`, or of any view for "".
- line 55: A view's state field as a test or a preview names it (D423): `"field"`, or `"view_name.field"` where the view must be named; the view's name ("" for the nearest view's) and the field.
- line 71: The field `k` of the object `j` (a view's state, D423), None when it has none.
- line 129: What an action block of a `view` that assigns its state lowers to (D421): the view's state `now`, which the block made from the value the view was built with (`b.value`), written as one write when it differs, then the block's `Action` statements in order. A later write in the same event composes with it (D416).
- line 147: What `$f` and `$form.title` lower to (D424): a binding to a part of the view's state `b`, whose value is `value` and whose writes put a new one into the state as `put` does.
- line 174: Two writes to one slot in one event composed (D416 proposed): `w` was worked out from `base`, the value the view was built with, and `cur` is the slot's value after the event's earlier writes. What `w` changed from `base` is taken, the rest kept from `cur`: an object field by field (a field absent, an `Option`'s `None`, is a value too), anything else whole. So an alert's button that writes one field and its dismissal that writes another both take; a field both changed is the later's.

## lib/ui/markdown.my

- line 1: Markdown (MYLA-1306, docs/Architecture/UI.md): the subset this repository's tasks and wiki use, parsed by a pure function into a small document tree, and a view built from the tree as rows of measured heights that scroll (ui/richtext.my), so a long page builds only the rows that show.

## lib/ui/menu.my

- line 1: Menus (MYLA-1303, MYLA-1217, docs/Architecture/UI.md, "Overlays"): a menu is a layer (ui/overlay.my) whose being open is the framework's state by element, as hover and focus are: `menu_button(label) { … }` opens it from a button, `.context_menu { … }` from a secondary click or the menu key, at the pointer; `picker_style(menu_picker)` makes a picker a button that opens a menu of its choices. Its items are views: `item` (with `.checked`, `.disabled`, `.shortcut`), `separator`, and `submenu`, a menu beside its item. The arrows, Home and End move through the items, Enter and Space fire one, Right and Left open and close a submenu, Escape closes, letters typed find an item by its title's start; the pointer highlights and fires. An item fired closes every menu.
- line 81: The framework's context menu of a text view around `v` (MYLA-1215): Cut, Copy, Paste and Select all (`all`; else Copy and Select all, for text that can't be edited), each enabled as `port.can` says, firing the command on the focused text view. `v` itself without a runtime to take the commands.
- line 146: The framework's context menu of a text view (internal, MYLA-1215): its items' shortcuts are shown, not registered (the view takes the keys itself), and a program's own `.context_menu` around the view replaces it.

## lib/ui/mirror.my

- line 1: The browser's accessibility bridge (MYLA-1588, MYLA-1589, D455, D456): in a page a window is a <canvas>, which has no accessibility tree, so the page's host keeps a *mirror* over it, invisible elements with ARIA roles, names and states, one per element of the semantic tree, in each element's box (tools/wasm/mirror.mjs). This bridge keeps it: lib/ui starts it on a page's window that has a mirror (`with_mirror`), listening from the first frame (D456: a screen reader looks before it asks), and copies each update into the page (`encode`) through std.window.mirror's `Mirror`, one import of `myla_window` (`access`); what a screen reader does to a mirror element (a press, a toggle, focus, a field's text) comes back as text (`parse_actions`) and goes to the loop as the port's actions, never as a pointer's events.

## lib/ui/overlay.my

- line 1: The overlay layer (MYLA-1303, docs/Architecture/UI.md, "Overlays", D372): views above all of the window's content. A program presents one with a modifier on the view it belongs to, its *anchor*, open while a binding of its model says so (`.popover(is_presented: b) { … }`, `.dialog`, `.sheet`, `.alert`, `.command_palette`); a menu opened by a button or a secondary click and a tooltip are open by the framework's own state, by element (ui/menu.my). Each is a view of the kind `Kind.Layer(LayerSpec, [View])`: its anchor first, its content after, kept only while it is open.
- line 25: The internal API for a picture that follows the pointer (a dragged view, MYLA-1304): `OverlayWorld` lives in the interaction state (`Interaction.overlay`), and
- line 231: A panel's look around `v`: the surface, a hairline border, rounded as the theme's cards. No shadow: a small one costs a menu 14 ms a frame at scale 2 (std.draw's blur, MYLA-1218; tests/ui/overlay_bench.my).

## lib/ui/paint.my

- line 1: Painting (MYLA-1183, docs/Architecture/UI.md): the display list onto a std.draw canvas at the display's scale, text through a glyph cache, and damage: the rectangles where two frames' lists differ, so only they are cleared, repainted and shown.
- line 25: drawn, MYLA-1379), the text layouts by text, size, width and lines.
- line 503: The nodes painted over the region `region` (device pixels), cleared to `bg` first. Where an opaque rectangle (a pane's background) hides most of the region, the part it hides is painted from that fill on, and the rest as usual: what is under it isn't drawn only to be drawn over (MYLA-1326: a task opened painted its pane three times, the clear, the window's background and the pane's).

## lib/ui/palette.my

- line 1: The command palette (MYLA-1303, docs/Architecture/UI.md, "Shortcuts and commands"): `.command_palette(is_presented: b, commands: list)` on a window's root shows, while the binding is true, a text field over the commands whose titles match what is typed (`fuzzy_score`: the letters in order, best where they are together and start words), each with its shortcut at the right. Up and Down pick a row, Enter fires it, a click fires one, Escape or a press outside closes it; firing closes it. The same commands' shortcuts are active meanwhile and while it is closed: the modifier is `.commands(list)` too.

## lib/ui/preview.my

- line 1: Previews (MYLA-1263, the proposed D364; docs/Architecture/UI.md, "Previews and the host"): a `#preview` function returns a `View` or a `Preview`, which `myla preview` shows in a window its host owns.
- line 6: deps)` keeps an async closure that, given a host's `Session`, runs the app loop of that model (the loop's own, `serve_model`, generic in the model's types) on a headless window, so that the host, which knows no model's type, isn't generic. The closure captures the model and the dependencies by value, and the loop owns them from its start, as `run_on` owns its model. The host can't feed a window it handed over (a window is a value: the loop's copy is its own), so the session carries a channel of commands and a notifier instead: the host posts a command and notifies; the loop, and the jobs' posts to the inbox, wake on that one notifier (the window's waker is made of it, MYLA-1190).
- line 45: another locale (`"de-CH"`, `"qps"`; `""` the reference): taken unless the preview set its own (MYLA-1643)
- line 63: the pointer's shape changed (std.window's `Cursor`, MYLA-1219)
- line 87: A slot a preview starts in a state (`Preview.set_local`, MYLA-1501): the query that finds the element, the slot's name, the value erased.
- line 103: the locale it is shown in, whatever the host's (MYLA-1643)
- line 162: whatever the host's: a preview per locale (MYLA-1643).
- line 187: at `value` (MYLA-1501, D415): set after the first messages, before the first frame, as the test driver's `set_local` sets it, in the order given (a slot inside a layer another one opens comes after it). A slot not found is said on stderr and passed over.
- line 198: around the element `q` finds started at `value` (D423), found as

## lib/ui/record.my

- line 2: (MYLA-1556; docs/Architecture/UI/Automation-protocol.md, "Recording").

## lib/ui/remote.my

- line 1: The automation server's client (MYLA-1282, MYLA-1551; docs/Architecture/UI.md, "The automation server"): a program started in a process of its own and driven through its automation server (`automation.my`) with the in-process driver's calls, so an end-to-end test reads like a `ui.test` one:
- line 69: headless window unless `window`, a minute to start in and `answer_ms` for each answer. Why not when it doesn't start, says it can't be served (on wasm32, where there are no sockets), or doesn't answer; the program is ended then. The program speaks the locale `locale` (`"de-CH"`, `"qps"`), by default its reference locale, never the machine's (MYLA-1636: `MYLA_LOCALE`, which `i18n.system_locales()` reads first).
- line 414: `MYLA_UI_RECORD_REQUESTS` recorded, MYLA-1556), sent in order, each answer waited for: how many there were. A failure, with the tree, for an error answer (an element a wait doesn't find in time); for a file that can't be read or a line that isn't JSON.
- line 522: The locale the window speaks from now on (`"de-CH"`, `"qps"`; `""` the reference), as a preview's panel switches it (MYLA-1636); a
- line 603: didn't end within the answer's time and was killed). What the accessibility audit finds wrong with the window now, as the in-process driver's `audit()` (MYLA-1582), done by the program.

## lib/ui/richtext.my

- line 1: Styled text (MYLA-1306, docs/Architecture/UI.md): runs of text, each with a size, a weight, a slant, a colour, a background, a strike, an underline and an optional link, broken into lines together as one paragraph, and the glyphs' drawing operation the editor (ui/textarea.my) shares.
- line 10: is drawn with the family's bold face (the carried Fira Code has one, MYLA-1331), else twice a fraction of a pixel apart; an italic run's glyph outlines are sheared, as neither Fira Code nor the test font has an italic face ("synthesized", as a browser does without the face).
- line 249: fires `on_link` with its target, Tab reaches it. The text can be selected with the pointer (MYLA-1333): a drag, a double click (a word), a triple click (the paragraph), shift and a click; `.selectable(false)` turns it off.
- line 726: estimated before it is measured (its index, the width), what the rows are (`key`: a change forgets the heights measured), the space between rows, and the first row built (written by the matcher). A list of rows of one height is `list`; this is the one of measured heights (MYLA-1226 can build on it).

## lib/ui/scroll.my

- line 1: Scroll views (MYLA-1187, docs/Architecture/UI.md): content laid out at its own size and seen through a viewport, moved by an offset kept per element. The wheel, a trackpad, keys and the scroll bar move it; a program brings an element into view with `.scroll_to(id)`, and focus moving with Tab brings the focused element into view. Painting moves the pixels already drawn (`Canvas.scroll`) and paints only the strip that comes in and what changed.
- line 51: The scroll views' states and the pointer, kept by the interaction and lent to the matcher and the layout each frame (internal). `drag` is the element whose thumb is held (along y when `drag_y`), grabbed at `grab` points with the offset `grab_offset`; `hot` the scroll views under the pointer, innermost first. A list's settings are in `lists` and the row picked last and the anchor of a range in `picks`, by element; `mods` are the modifier keys held; `again` asks for a second layout when a list's rows don't cover what it shows. `dnd` is a drag's state (ui/dnd.my), `panes` the splits' and trees' (ui/containers.my): lent with the rest. `heights` are the rows' heights of the lists of measured rows, by element (ui/heights.my, MYLA-1226).

## lib/ui/shortcuts.my

- line 1: Keyboard shortcuts and commands (MYLA-1303, docs/Architecture/UI.md, "Shortcuts and commands", D373). A shortcut is a view's: `.shortcut("ctrl+s", action)` is active while the view is placed and enabled, `.commands(list)` gives a window its table, and a menu item's `.shortcut("f2")` shows the keys and fires the item while its menu is closed. A key goes to the focused control first when it is one that control takes (a text field keeps its typing, arrows and ctrl+a), then to the shortcuts: the deepest view's wins, and while a modal layer is open only that layer's count. Two views of one level with one chord are a mistake a test finds (`conflicts`), not the program at run time.
- line 64: a `str` or a message (MYLA-1635)
- line 333: selected rich text: MYLA-1215), for a program's menu or palette, read from the environment (`with_env((e) => menu_from(edit_commands(e)))`): `edit.cut`, `edit.copy`, `edit.paste`, `edit.select_all`, each enabled as the view can (none of the clipboard's where the window has none).

## lib/ui/test.my

- line 1: The test driver (MYLA-1185, docs/Architecture/UI.md): a program's views tested without a display. `ui.test(model, deps)` runs the model's tree in memory; a test finds elements through the semantic tree the way a user does (`by.label("+")`) and acts through the events a user makes. Jobs run only in `settle()` (D355), so a test decides when work happens.
- line 87: The window speaks the locale `tag` (MYLA-1636: `"de-CH"`, `"qps"` the pseudo-locale; `""` each domain's reference). A test runs in the reference locale unless it says so, never in the machine's.
- line 190: A bridge's port to this app, listening (MYLA-1583): after each of the driver's steps that changed the tree (an event, `act`, `settle`, `advance`) an update comes on it, as the run's loop sends them after a frame; the actions the port asks for are done at `settle()`.
- line 201: it, without a pointer (MYLA-1580): `.Press` fires a button, `.Toggle` flips a toggle, `.Increment` steps a slider, `.SetText` replaces a field's text with `text`, `.Expand` opens a tree's row, `.Focus` focuses, `.ScrollIntoView` scrolls it into view; then the messages its actions posted applied. A failure when the element doesn't offer `a` (`Semantic.can`).
- line 229: Two presses and releases at the centre of the element `q`, at one time on the frame clock: a double click (MYLA-1216).
- line 275: The slot `name` (`local`, MYLA-1475, D398) around the element `q` finds (its own view's, the nearest enclosing it), else the first inside it: its value now (the initial one until a write) as a `T`; None when there is no such slot or its value isn't a `T`. For what a test can't read in the semantic tree.
- line 304: The state field `path` of the `view` around the element `q` finds (D423): `"field"` of the nearest view's state enclosing it, else of the first inside it, as `local` finds a slot; `"view_name.field"` of that view's. Its value now as a `T`; None when there is no such view, field or value of that type.
- line 328: starts a view in a state of its own (D423). A failure when there is no such view or field.
- line 367: What an accessibility audit finds wrong with the window now (MYLA-1582, D457): controls and images without a name, text below its contrast (4.5:1, 3:1 from 24 points), targets under 24 by 24 points too close to others, Tab going against the reading order. Each finding names its element by a query, its box and the rule; none is a window that passes.
- line 379: What the window shows that won't survive translation (MYLA-1641): text that is no message, text cut or clipped, elements outside the window. Run it in the pseudo-locale, `.locale("qps")`, whose words are longer and bracketed. In any locale but the reference it also reports a control's label on more lines than in the reference (MYLA-1707): the same window is laid out in the reference beside it. (A body that sets its own `.locale(tag)` is in that language both times.)
- line 398: What was said to assistive technology so far, in order (MYLA-1581):
- line 444: The pointer's shape now (MYLA-1219): what the window was given.

## lib/ui/textarea.my

- line 1: The multi-line text editor (MYLA-1302, docs/Architecture/UI.md): a binding's text as lines, soft-wrapped at the view's width or scrolled sideways, a caret and a selection across lines (the text field's keys and clicks, plus Up and Down keeping the wanted column, the pages, ctrl+Home and ctrl+End, Home and End on the row), Enter keeping the indentation, Tab indenting (Escape then Tab lets the focus go), undo and redo grouped by words and pauses, line numbers, a monospaced grid, a read-only mode, and a style that is a function of its state.

## lib/ui/textfield.my

- line 1: The text field (MYLA-1186, docs/Architecture/UI.md): one line of text with a caret that blinks on the frame clock, a selection made with the pointer (a click places the caret, a drag selects, shift and a click extend) or with the keys (arrows, Home and End, with shift to select and ctrl to go by word; ctrl+a selects all), editing by grapheme cluster (Backspace, Delete) or by word (with ctrl), typed text replacing the selection, scrolling sideways to keep the caret in view, a placeholder, and a secure variant showing a dot for each character. Positions come from std.font's layout: its caret stops (grapheme clusters, MYLA-1050), `caret`, `offset_at` and `selection_rects` (MYLA-976).
- line 16: A double click selects a word (`word_at`), a triple click all, and a drag after a double click extends by words (MYLA-1216).
- line 19: Not yet: the clipboard (std.window has none, MYLA-1215), input methods (MYLA-1044, MYLA-1142).
- line 140: The word a double click at `at` selects, as its start and end: the run of word clusters (letters, digits, `_`) around it, or of spaces, or of other characters; at the text's end, the run before it. std.unicode has no word boundaries yet (UAX #29's, MYLA-1453), so a word is what ctrl and an arrow move over.

## lib/ui/theme.my

- line 1: The theme: tokens a view names by role (MYLA-1182, docs/Architecture/UI.md,

## lib/ui/ui.my

- line 2: lib/ui in one module. A program imports it as `import ui as ui` once `ui` is a library root (MYLA-1181), or relatively until then, and writes `ui.vstack`, `ui.text`, `ui.run`, or imports the names it uses.

## lib/ui/view.my

- line 1: Views: what a program builds (MYLA-1182, docs/Architecture/UI.md). A `View` is one non-generic value (D351): a kind, the modifiers applied to it in order, and a few attributes. Containers take their children last, so a trailing block collects them (`vstack(spacing: 8) { … }`); modifiers are methods that return a changed copy.
- line 41: What an action block lowers to (D421, `action { … }`, a trailing block where an `Action` is expected): `make` runs when the action fires, not when the view is built (D411), and its action fires then.
- line 51: The `Action` statements of an action block that assigns no state, fired in order (D421).
- line 72: A state of an element as assistive technology sees it (MYLA-1580, D451): `Semantic.has(s)`. `Checked` a toggle or a menu item on (`Mixed` neither), `Selected` a row, a tab or a picker's segment chosen, `Expandable` what opens and closes (a tree's row, a menu's button) and `Expanded` while it is open, `Editable` a field or an editor that takes text (`ReadOnly` one that doesn't), `Modal` a dialog's layer (what is under it inert), `Busy` a task under way whose end isn't known.
- line 174: What assistive technology can do to an element without a pointer (MYLA-1580, D451): `Semantic.can(a)`, done by the runtime when a bridge asks (`AccessPort.act`, MYLA-1583). `Press` a button, a link, a menu item, a tab; `Toggle` a toggle; `Increment` and `Decrement` a slider, a stepper, a picker; `Expand` and `Collapse` a tree's row; `ShowMenu` a menu's button; `ScrollIntoView` an element inside a scroll view; `SetValue` a slider (a number); `SetText` a text field; `Focus` what takes focus; `Select` a row.
- line 263: Something said to assistive technology (MYLA-1581): `cx.announce(text)` (element 0), or a live region's text that changed (`.live`, its element), and how.
- line 312: the message its label came from (MYLA-1636): a view made of a message's text, a button whose label is one
- line 315: its text isn't translated on purpose (`.verbatim()`, MYLA-1641): the language audit passes over it
- line 319: (`.locale(tag)`, MYLA-1718); "" for the same
- line 395: (`edit_commands`, MYLA-1215)
- line 399: answers by it (MYLA-1379; written by the layout and `env_with`, internal)
- line 403: messages text (MYLA-1635, `.locale(tag)`, `.messages(domain, f)`)
- line 434: a view made of a message's text (MYLA-1635): the matcher makes the text in the environment's language and the view of it
- line 460: the view's node to assistive technology (MYLA-1580, MYLA-1581): a heading of a level, its name, its description, left out of the tree, its changes announced
- line 468: the message the view's label came from (written by the matcher when it makes a `Said` view: the semantic tree carries it, MYLA-1636)
- line 579: message made text in the language of the environment where it is placed (MYLA-1635).
- line 710: The whole points that `lines` lines of text in the style `f` take in this environment (its face, its theme's sizes and line height, its scale): never less than such a text measures, less than a point more. What a size that holds text is made of (MYLA-1420), read in `with_env`: `e.text_height(.Callout, lines: 2) + 16`, not a number tuned for one font. Everything it reads is in the layout's key of the environment (`Env.fp`).
- line 964: Ligatures on or off for the text inside (MYLA-1283): by default code (Markdown's code spans and blocks, a monospaced editor) takes the face's ligatures (the carried Fira Code's `->`, `!=`, `===`, which keep a caret stop a character) and other text doesn't; `on` gives every editor inside them, `false` none.
- line 973: The view's name to assistive technology (MYLA-1581, SwiftUI's
- line 991: The text inside isn't translated, on purpose (MYLA-1641): user content (a task's title, a file's name), ids, code. The language audit doesn't report it as text that isn't a message.
- line 998: The locales the views inside speak (MYLA-1635): `tag` (`"de-CH"`, `"qps"` for the pseudo-locale); `""` leaves the locale as it is around the view (a model's choice of "the default": the system's in a window, the reference in a test). A message inside is made text in the best of the locales its catalogs ship. At a window's root it is the window's language.
- line 1058: A heading of the level `level` (1 to 6) to assistive technology (MYLA-1580): what a screen reader's heading navigation jumps between. Markdown's headings are; a program's title text can say so.
- line 1072: Identity among its siblings (docs/Architecture/UI.md, D353).
- line 1092: The kind's name: what identity compares (D353).

## What was left (MYLA-2557)

The lines [[MYLA-1781]] missed, taken out on 2026-12-31; a test holds the rest (`test_no_comment_a_reader_sees_names_a_decision_or_a_task` in [[tests/burn/test_website.py]]).

- `lib/std/slice.my`: what a slice takes (D142, D143, [[MYLA-280]]); a plain negative bound is an error, reported as a negative index is (D154); whole characters (D143, D174); `take_bytes`: a run of elements without heap cells copied as one block ([[MYLA-951]]).
- `lib/std/io.my`: waiting for input in a task without blocking the worker (D124).
- `lib/std/hash.my`: the integers wrap (D4).
- `lib/std/locale/*.my`: the locale data (D484, [[MYLA-1632]]); [[scripts/gen_std_cldr.py]] writes them.
- `lib/ui/app.my`: `Runtime.ground` ([[MYLA-1244]]).
- Two cases named a review's finding: `BigInt.shl` (C13) and std.data.yaml's `parse` (B5).
- Cases: `find` of `UnionFind` (D184, [[MYLA-550]]), `rasterize_clipped`, `coverage`, `text_size` and `to_bgra` ([[MYLA-1102]]), `shortest_digits` ([[MYLA-910]]), `pad_start` (D184), std.test's `case_detail` (D183).
