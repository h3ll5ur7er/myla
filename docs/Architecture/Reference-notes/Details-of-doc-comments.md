# Details of doc comments

What [[Architecture/Reference-notes]] describes, from the second pass ([[MYLA-1784]]): the doc comments of `lib/std/` and `lib/ui/` as they were at `79fd1cf7`, where the shorter ones that replaced them leave something out.

[TOC]

## std.archive

- `ZipFile`: An entry of a zip archive's central directory: where its data is and how it is stored, before it is read. `method` 0 is stored, 8 deflate; `flags` bit 0 says it is encrypted; `size` and `csize` are its lengths whole and compressed; `offset` is where its local header starts.
- `is_safe_name`: Whether an entry's name, joined to a directory, stays under it: it isn't empty and holds no NUL byte, doesn't start at a root (`/`, `\`) or with a drive (`C:`), and has no part `..`. `/` and `\` both split it into parts, as Windows reads a path.
- `Entry`: An entry of an archive. `name` is relative, its parts split by `/`, without a `/` at its end for a directory; `mode` is the permission bits (0o644); `mtime` seconds since 1970 (UTC); `link` the target of a symbolic or hard link; `data` a file's bytes. zip has no owners: uid and gid are 0 and the names empty.
- `ArchiveError.BadHeader`: A tar header whose checksum is wrong or whose number fields aren't numbers, a pax record that isn't one; a zip record without its signature, or whose lengths point outside the archive

## std.bigint

- `BigInt`: In decimal, or in hex, binary or octal with the kinds `x`, `X`, `b` and `o` (`#` adds the prefix 0x, 0b or 0o); `+` writes the sign of a number that isn't negative, `0` zeros after the sign up to the width; fill, alignment (right by default) and width as for an integer. A precision is a runtime error, as is a spec that isn't one.

## std.collections.bitset

- `BitSet.capacity`: The integers it holds without growing, 0 to `capacity()` - 1: the size of a fixed set; for a growable one, a multiple of 64 above its greatest integer, but at most int's maximum (a set that holds 2147483647 holds it too).

## std.image.bmp

- `encode`: `img` as a BMP file, bottom-up: 24 bits (BI_RGB, a BITMAPINFOHEADER) for a layout without alpha, gray repeated; 32 bits (BI_BITFIELDS with an alpha mask, a BITMAPV4HEADER, sRGB) for one with alpha.

## std.collections.btree

- `SortedSet.difference`: The elements of this set that `other` hasn't, in order, in O(n + m).
- `SortedSet.union`: The elements of either set, in order. A merge of the two, in O(n + m).

## std.bytes

- `LsbBitReader`: Bits read from bytes, each byte's lowest bit first: DEFLATE, GIF's LZW. The fields are the state, as for `MsbBitReader`: the next bit to read is bit 0 of `acc`, the bits of `acc` from `n` up are zeros, and `refill()` loads bytes until `n` is at least 56 or the data ends.
- `MsbBitReader.skip_marker`: JPEG: past the marker where the data ends (a restart marker RSTn), the bits not read before it dropped, and on to the next segment; gives the marker, or `None` (nothing changed) without one.
- `MsbBitReader.marker`: JPEG: the marker (the byte after its 0xFF) where the data ends, as soon as the reader is made or `skip_marker` moved past the last one, before the bits up to it are read; `None` if the data ends without one (and always for `msb_reader`).
- `MsbBitReader.byte_pos`: The position in `data` of the byte that holds the next bit; after `align_byte`, of the next byte. At the end of the data, `data.len()`, or for JPEG the start of the marker's fill bytes.
- `MsbBitReader`: Bits read from bytes, each byte's highest bit first: JPEG, TIFF's LZW, PNG's packed samples. With JPEG's rules (`jpeg_reader`) the data is an entropy-coded segment: 0xFF 0x00 is the byte 0xFF, and 0xFF followed by any other byte (after fill bytes 0xFF) is a marker, where the data ends. The fields are the state, for a hot loop that keeps `acc` and `n` in local variables and stores them back: the next bit to read is bit `n - 1` of `acc`, and `refill()` loads bytes until `n` is at least 56 or the data ends. Leave `jpeg`, `end`, `extra`, `mark` and `mark_pos` to the methods.

## std.collections.cache

- `recursive`: A memo of a recursive function, given as a step: `step(k, known)` is `Ok(v)`, the value of `k`, when the values it needs are in `known`, else `Err(j)`, a key whose value it needs first (which `get` computes, then asks again).
- `Lru.put`: Sets the value of `k` to `v` and makes it the most recently used. When `k` is new and the cache full, the least recently used entry makes room: that entry, else None. A cache of no capacity keeps nothing and gives `(k, v)` back.

## std.checksum

- `adler32_update`: The Adler-32 of the bytes behind `adler` followed by `s`, as zlib's `adler32(adler, buf, len)`: start from 1 (not 0, as for `crc32_update`), and `adler32_update(adler32(a), b) == adler32(a + b)`.
- `adler32`: Adler-32 as zlib computes it (RFC 1950): the sum of the bytes plus 1, and the sum of those sums, each modulo 65521.

## std.compress

- `packbits_encode`: The PackBits data of `b`: runs of three or more equal bytes (two at the start of a literal run) as repeats of up to 128 bytes, the rest as literal runs of up to 128 bytes. It is never longer than `b` and a byte for each 128 of it.
- `packbits_decode`: The bytes the PackBits data `b` (TIFF's compression 32773, Apple's MacPaint format) stands for: a header byte `n` as an `int8` followed by `n + 1` bytes as they are (0 to 127), or by one byte repeated `1 - n` times (-127 to -1); -128 is skipped. A run cut short by the end of the input is `Truncated`, more than `max_output` bytes `TooLarge`.
- `lzw_encode_tiff`: The LZW data of `b` for a TIFF strip or tile (compression 5): MSB-first, with the early change, a clear code first, a clear code before the table's 4094th entry (as libtiff), and the end code.
- `lzw_decode_tiff`: The bytes a TIFF strip or tile compressed with LZW (compression 5) stands for. Codes are read MSB-first, from 9 bits up to 12, one code early ("early change"). A strip whose first byte is 0 and whose second's lowest bit is 1 is in the old LZW of TIFF 5.0 (LSB-first, no early change), as libtiff detects it. The data ends with the end code or with the input. A code past the table is `BadCode`, more than `max_output` bytes `TooLarge`.
- `lzw_encode_gif`: The LZW data of the bytes (palette indices) `b` for a GIF image whose minimum code size is `min_code_size` (2 to 8, else a runtime error; each byte must be below `1 << min_code_size`): a clear code first, a clear code whenever the table is full, and the end code, LSB-first. It goes into the file in sub-blocks of at most 255 bytes, after `min_code_size`.
- `lzw_decode_gif`: The bytes (palette indices) the LZW data `b` of a GIF image stands for: its sub-blocks' bytes joined, without their lengths, and the minimum code size before them. Codes are read LSB-first, from `min_code_size + 1` bits up to 12; a table that fills up without a clear code is kept (the deferred clear). The data ends with the end code (what follows it is ignored) or where the input does. A code past the table is `BadCode`, a `min_code_size` outside 1 to 8 `BadCodeSize`, more than `max_output` bytes `TooLarge`.
- `Encoder`: A stream that compresses what is written to it (`Write`) and writes the compressed bytes to the stream it owns. `flush` ends what it has on a byte, as zlib's sync flush does; `finish` ends the stream and gives the inner stream back. Nothing finishes it when the program ends: finish it.
- `Decoder`: A stream of the decompressed bytes of the stream it reads (`Read`). It reads its inner stream in chunks, so that stream is read past the end of the compressed data. A corrupt stream is `IoError.InvalidInput`, and `error()` says why; a failure of the inner stream is its own `IoError`.
- `gunzip`: The bytes the gzip data `b` (RFC 1952) stands for: every member's, one after the other (zero bytes after one are padding, as for gzip), at most `max_output` of them in all (else `TooLarge`). The header's fields (name, comment, time, extra) are checked as far as they have checks and skipped.
- `CompressError.BadCodeLengths`: A dynamic block's code lengths: too many codes, a repeat with nothing to repeat or past the end, lengths that over-subscribe a code or leave it incomplete (but for a single code of length 1), no code for the end of the block
- `zlib_compress`: The zlib stream (RFC 1950) of `b`, compressed at `level`.
- `gzip`: The gzip data (RFC 1952) of `b`: one member, compressed at `level`, without a name or a time.
- `deflate`: The raw DEFLATE stream (RFC 1951) of `b`, compressed at `level`: 0 stores, 1 is the fastest, 9 the smallest; below 0 is the default, 6.
- `zlib_decompress`: The bytes the zlib stream `b` (RFC 1950) stands for, at most `max_output` of them (else `TooLarge`).
- `inflate`: The bytes the raw DEFLATE stream `b` (RFC 1951, no header) stands for. Bytes after its end are `TrailingData`; more than `max_output` bytes of output are `TooLarge`.

## std.data.csv

- `write`: The records as CSV text, each ended by CRLF. A field is quoted only when it must be: when it holds a `,`, a `"` or a line end, or when it is the only field of its record and empty (a blank line would be no record).
- `CsvStreamReader`: The records of a stream (`std.io`'s `Read`), read one at a time: what `parse_with` gives, the same records and the same errors, without the text in memory. It holds the record it reads and a chunk of the stream. An `Iterator` of `Result<[str], CsvError>`: `Ok` for each record, one `Err` if the text is broken or the stream fails, then nothing.
- `parse_records`: The records after the first, each a map from the first record's names to its fields, in the header's order. Every record must have as many fields as the header, and the header no name twice.

## std.dbus

- `Bus.subscribe`: The signals `r` matches, from now on: the bus is asked to send them (`AddMatch`), and the subscription's `next()` gives them. A subscription holds 1024 signals not yet taken; past that, the next ones are dropped rather than holding up the connection.
- `Bus.call_message`: The method call `m` sent, and its reply, waiting at most `timeout_ms` milliseconds (negative: as long as it takes): the `Return`, or `Remote(name, text)` for an error reply, `TimedOut`, `Closed`.
- `Bus.send`: `m` sent with a new serial, which it gives; no reply waited for. After the reading ended it still goes out while `run` drains what is queued (a handler's reply to a call read before); `Closed` once `run` has returned.
- `Bus.close`: The connection ended: nothing more is read, the calls being answered are answered and what was sent goes out, then `run` shuts the socket and returns `Ok`. A handler may close its connection too.
- `Bus.run`: The connection's task: reads every message until the connection ends, replies to their calls, signals to their subscriptions, method calls to the exported objects (each answered in a task of its own, so a handler may call out itself). `Ok` once `close` ended it; why it ended otherwise (`Closed` when the bus went away, `Malformed` when it sent what is no message, `Io`). It closes the socket when it ends.
- `connect`: A connection to the bus at `address` (`unix:path=…`, `unix:abstract=…`, several separated by `;`, tried in turn): authenticated (`AUTH EXTERNAL` with the process's uid) and named by `Hello`, within `timeout_ms` milliseconds. `Unsupported` on Windows and wasm32.
- `Bus`: A connection to a bus (or a peer): made by `connect`, `session` or `system`, already authenticated and named (`unique_name()`). Run its task, `bus.run()`, while you use it: the task reads every message, so a call gets its reply, a subscription its signals and an exported object its calls only while it runs. Copies are the same connection.
- `Interface`: An interface an exported object serves: what introspection shows, and what calls and properties are checked against before its handler sees them. Built with `interface(name)` and its methods.
- `parse_address`: The sockets an address names, in the order to try them (`;` separates addresses): `unix:path=…` and `unix:abstract=…`, their values `%`-escaped. Transports this module can't use (`tcp:`, `autolaunch:`, …) are left out; `Address` when none is left.
- `decode`: The message in `b`, all of it: the inverse of `encode`, of either byte order. `Malformed` for anything that isn't exactly one message: a byte order, version or type unknown, a length past the limits or past the bytes, a header field of the wrong type, a field its kind needs missing, an invalid signature, values nested too deeply, a body that doesn't fill its length.
- `message_length`: The length of the message that starts `b`, once its first 16 bytes are there (0 before), so a reader knows how much to wait for; `Malformed` for a header no message has, a length past `MAX_MESSAGE` among them.
- `encode`: The bytes of `m` (little-endian), its serial `m.serial` (not 0), its signature its body's. `Invalid` for a message the protocol can't carry: an invalid name or path, a field its kind needs missing, a value that doesn't match its array's signature, more than `MAX_MESSAGE` bytes.
- `Value.Fd`: a Unix file descriptor's index among the message's (`h`); this module passes no descriptors

## std.digest

- `hmac_md5`: HMAC-MD5 (RFC 2202) of `msg` under `key`, 16 bytes.
- `hmac`: The HMAC of `msg` under `key` with the digest of `d`, a new hasher: `hmac(new_sha256(), key, msg)`. A key longer than the digest's block is hashed first, as the RFC says.

## std.draw

- `Canvas.text_bitmap`: Writes `s` in the built-in bitmap font with its first cell's top left corner at `(x, y)`, each font pixel `scale` by `scale` pixels, `color` blended. A `\n` starts a line below; characters outside ASCII 32 to 126 are a box.
- `GLYPH_WIDTH`: The cell of a character of the built-in bitmap font: 6 by 10 pixels, the glyph 5 wide with a column of space after it; capitals and digits on rows 1 to 7, lower case from row 3, descenders on rows 8 and 9.
- `Stroke`: A stroke's style: `width` in user space; a miter longer than `miter_limit` times the width becomes a bevel (SVG's rule); `dash`, if not empty, alternates the lengths drawn and left out (a list of odd length counts twice), starting `dash_offset` into it.
- `Canvas.shadow_mask`: The coverage `shadow` fills with its colour: `path` (user space) moved by `(dx, dy)` pixels and blurred by `blur`, over the canvas's pixels whatever the clip, placed in pixels. `fill_mask(m, Paint.Solid(color))` of it draws what `shadow` draws, to the byte, through any clip: a painter can keep it and draw a shadow again without blurring it again.
- `Canvas.shadow`: A shadow of `path` (user space): its coverage moved by `(dx, dy)` pixels, blurred by a Gaussian of `blur` pixels (its standard deviation, the kernel 3 of them to each side; none for 0) and filled with `color` through the clip. Draw it before the shape it is under.
- `Canvas.end_layer`: Ends the layer of the last `begin_layer` (nothing without one): its buffer composited onto what is under it, source-over with its opacity (the clip already applied when it was drawn), and the transform and the clip of `begin_layer` back.
- `Canvas.begin_layer`: Begins a layer: what is drawn until `end_layer` goes to a transparent buffer over the clip (and `bounds`, pixels, if given), which `end_layer` composites onto the canvas with its alpha times `opacity` (0 to 1), as `draw_image` would. Layers nest; the transform and the clip carry into the layer, and `end_layer` brings back the ones of `begin_layer` (it saves them).
- `Canvas.draw_image_scaled`: Draws `src` scaled into the rectangle `dst` (pixels), sampling the nearest pixel or interpolating between the four nearest (premultiplied, the edges repeated); each pixel of `dst` samples `src` at its centre.
- `Canvas.clip_path`: Narrows the clip to the coverage of `path` (user space) by `rule`, anti-aliased: what is drawn afterwards is multiplied by it. Clips intersect (their coverages multiply), and `save`/`restore` keep them. A path that covers whole pixels only (a rectangle at whole numbers) leaves a rectangle clip, the fast path.
- `Canvas`: An RGBA image to draw on: `transform` takes user space to the image's pixels (paths, strokes and paints go through it), and `clip` is the rectangle of pixels drawing may change. Pixel art, images and masks are placed in pixels, without the transform, and clipped too. `scratch` is the rasteriser's, kept between fills (all zeros). When `masked`, a clip path's coverage `clip_mask` (over a rectangle that holds `clip`) multiplies every drawing's. Inside a layer `image` is the layer's buffer, whose top left pixel is the canvas's `(ox, oy)`, and `layers` holds the images under it; coordinates stay the canvas's. `cleared` is the last image `clear` made whole, of `cleared_color`: the next clear of the whole image to that colour takes it back (copied once, at the first write after it) instead of writing every pixel.
- `Gradient`: A gradient in user space: linear from `start` (offset 0) to `end` (offset 1), or radial around `start` out to `radius`. Before the first stop and after the last, the end colours go on (the "pad" spread); colours are interpolated premultiplied.
- `rasterize`: The coverage of `path` as a mask over the pixels it reaches, which may be anywhere (a glyph's mask is cached and drawn at other places). A path whose box is more than `image.MAX_PIXELS` pixels is a failure: give a clip with `rasterize_clipped`.
- `rasterize_clipped`: The coverage of `path` within `clip`, as a mask over the pixels the path reaches there (an empty mask at the clip's corner if none). A mask of more than `image.MAX_PIXELS` pixels is a failure.
- `Path.arc`: An arc of the circle around `(cx, cy)` of radius `r`, from the angle `start` to `end` (radians; `end < start` goes the other way), as cubic curves. A line joins the current point to the arc's start; with no current point the arc begins a subpath.
- `Path`: An outline: subpaths of lines and quadratic and cubic Bézier curves, each begun by a move. Build one with `path()` and its `var self` methods, or a shape function (`rect`, `circle`, …).

## std.font

- `Canvas.fill_text`: Lays out `text` at `px` and draws it with its top left corner at `(x, y)` in user space, following the transform (as a glyph cache's `masks_on`), each glyph rasterised for this call: a glyph cache's `masks_on` and `fill_masks` reuse them.
- `GlyphCache.with_limit`: A copy that keeps at most about `bytes` bytes of masks (0 for no limit): past it, the least recently used masks go, down to three quarters of the limit so that it isn't sorted for every new mask; the newest stays even when it alone is larger.
- `GlyphCache`: Glyph masks rasterised once per face, glyph, size and quarter-pixel offset. `font` is the first of `fonts`, the faces of a font set. With a `limit` (bytes of mask samples, 0 for none) the least recently used masks go when the masks pass it; `size` is their bytes, `used` when each was last asked for (counted by `tick`, kept only with a limit).
- `find`: `find_in` over a scan of `system_dirs()`: the system's face of `family` (or of its sans serif, for an empty family) nearest the weight and slope. Each call scans the directories again: a program that looks for several faces scans once and calls `find_in`. Load the face with `parse(fs.read_bytes(info.path)?, info.index)`.
- `find_in`: The face of `family` (by its name, ASCII letters of either case) in a scan's `faces` nearest the weight and slope asked for (as `choose` picks), the first of equals; for an empty family, that of the first of `default_families()` there is. `None` when there is none.
- `scan`: The faces of the `.ttf` and `.ttc` files in `dirs` and their subdirectories (8 deep at most), in the order of their paths, each file's faces in its order. Only each file's table directory and its `name`, `OS/2` and `head` tables are read; directories that aren't there and files that aren't fonts are passed over. The scan reads every file: keep its result.
- `choose`: The face of a family's `faces` (regular, bold, italic, bold italic …) nearest the weight (400 regular, 700 bold) and slope asked for, by their OS/2 weight classes and slopes; `None` for no faces.
- `TextLayout.selection_rects`: The rectangles that show the bytes `start` to `end` (either order) selected: one a line the range touches, from the caret at its first character to the caret after its last on that line, a caret's height tall. An empty range gives none.
- `TextLayout.offset_at`: The byte offset nearest the point `(x, y)` (a click, in pixels from the layout's top left corner): on the line whose top is the last at or above `y` (the first line above it, the last below), the caret stop of that line nearest `x`, which is the nearer side of the character under it. A wrapped line's end is its last character's start, since the offset after it stands on the next line.
- `TextLayout.caret`: Where the caret stands before the character at byte `offset`: `(x, y, height)`, its top `(x, y)` from the layout's top left corner, in pixels. An offset inside a character is that character's; one before the text its start, one past it its end. At a wrapped line's break the caret stands at the next line's start; at a `\n` it stands at its line's end, trailing spaces included.
- `TextLayout`: Text laid out: its glyphs (not the spaces, tabs and line breaks), the widest line's advance, the height from the first line's ascender to the last line's descender, the number of lines, and the size. Then where every character is: the lines (one for an empty text too, where its caret stands), a caret stop for every character and one for the text's end, in the order of their offsets, and the font's ascent and descent in pixels (both positive), a caret's extent above and below a baseline. `truncated` says whether lines were left out (`max_lines`) or cut with an ellipsis (the truncation).
- `LayoutOptions`: A layout's options: `max_width` in pixels (0 for no wrapping), the alignment, the line height as a factor of the font's (ascender minus descender plus line gap), a tab's width in spaces, whether the `kern` table's pairs apply, the most lines (0 for any number), where a text that doesn't fit is cut, and whether a word wider than `max_width` is broken inside.
- `render_glyph`: Glyph `g` at `px` pixels to the em, its outline moved right by `dx` pixels (a pen position's fraction), as a coverage mask placed from the pen on the baseline: the mask's top left pixel is `(m.x, m.y)` from it, y down. Unhinted: each pixel gets the exact area of it the outline covers, its curves cut into lines as FreeType's smooth renderer cuts them (`Pen.quad`), so the masks match FreeType's within a few levels. An empty mask (0 by 0) for a glyph without an outline or a size that isn't positive.
- `substitute`: The glyphs `gs` (-1 for a character not in the face) with the lookups of the face's features (`with_features`) applied in turn, each over the whole sequence from its start, as OpenType's shaping does; without features, `gs`. As many glyphs as `gs` has: characters joined into fewer glyphs or split into more keep their own.
- `parse`: The face `index` of a TrueType font (`.ttf`, index 0) or collection (`.ttc`). The tables `head`, `hhea`, `hmtx`, `maxp`, `cmap` (a Unicode subtable of format 4 or 12), `loca` and `glyf` are needed; `kern` (format 0), `name` and `OS/2` are read when there.

## std.image.gif

- `encode`: The image `img` (any layout) as a GIF of one frame. A pixel of alpha below 128 is transparent, the others opaque. An image of at most 256 colours (255 with transparent pixels) keeps them exactly; one of more is reduced by `image.quantize`, dithered if `dither`. More than 65535 pixels wide or high is a failure.
- `composite`: Each frame of `a` as it is shown: the canvas, `Rgba`, `a.width` by `a.height`. The canvas starts as `a.background`; a frame's pixels with alpha 0 leave it as it is, the others replace it (GIF's transparency is all or nothing), clipped to the canvas; then the frame's disposal applies to its rectangle before the next frame: `Background` clears it to `a.background`, `Previous` puts back what it was before the frame.
- `Animation`: An animation: a `width` by `height` canvas, its frames in order, and `loops`, the NETSCAPE2.0 loop count: 0 to loop forever, -1 if the file has no loop extension (shown once). `background` is the canvas before the first frame, and what `Disposal.Background` clears a rectangle to; the decoder sets it as Pillow does: the first frame's transparent colour with alpha 0 if it has one, else the global palette's background colour, opaque. (Browsers clear to transparent: `image.rgba(0, 0, 0, 0)`.)
- `Frame`: A frame: its image (`Rgba` when decoded) drawn with its top left corner at `(x, y)` of the canvas, shown for `delay_ms` milliseconds (GIF stores hundredths of a second), then disposed of by `disposal`.

## std.glob

- `walk_with`: `walk`, going into symbolic links to directories when `follow_links`, but not into a directory the walk is already in (a link to one above it): such a link is listed, and what is below it isn't.
- `walk`: Every path below the directory `dir`, relative to it, in sorted order: a directory comes before what it holds, and the names of a directory are sorted by their bytes (as `fs.list_dir` sorts them). Hidden names are there too. A directory that can't be read is an error; a symbolic link is listed, but not gone into (see the top of the module).
- `Pattern.matches`: Whether the path matches the pattern: both from the same anchor (both absolute, or both relative), and the components matching. Empty components don't count, so `a//b/` is `a/b`; `.` and `..` are names like any other.
- `Pattern`: A compiled pattern, to match many paths with: where it starts (`root`, std.path's anchor: `/`, on Windows also a drive or a UNC share; `""` for a relative pattern) and its components after that.

## std.collections.graph

- `components`: The connected components of the graph of `nodes` and every node their edges reach, an edge joining its two ends whichever way it points: each component's nodes in breadth-first order from its first node, the components in the order of their first nodes in `nodes`.
- `topo_sort`: The nodes of `nodes`, and every node their edges reach, in an order in which each node comes before the nodes its edges lead to; `Cycle` if no such order exists. Of the nodes that may come next, the one first in `nodes` (then in the order they were reached) comes first, so sorted `nodes` give the least order.
- `astar`: A cheapest path from `start` to a node for which `goal` is true, if one is reachable, by A*: `h(u)` estimates the cost from `u` to the nearest goal, and the path is cheapest when it never estimates more than the true cost (the Manhattan distance on a grid of steps that cost at least 1). With `h` always 0 it is Dijkstra's algorithm.
- `dijkstra`: The cost of a cheapest path from `start` to each node it reaches, in the order Dijkstra's algorithm settles them, cheapest first. `next(u)` gives the edges from `u` with their weights.
- `dfs`: The nodes reachable from `start` in depth-first preorder: a node before the nodes reached through it, its neighbours in the order `next` gives them, as a recursive search visits them (without its depth of recursion).

## std.collections.grid

- `Grid.index`: The index of `p` in `cells`, `y * width + x`: a node number for the searches of `std.collections.graph` over integers (`bfs_dense`, `dijkstra_dense`). A `p` out of bounds is a failure, as it is for `set`.

## std.hash

- `Hasher.add_u64`: Adds a 64-bit word: one folded multiplication. Every other integer, `bool` and `char` is widened to one (a signed one sign-extended), so `add_u8(255)` and `add_u64(255)` give the same state.

## std.collections.heap

- `Heap.into_sorted`: The elements in the order `pop` gives them: ascending, or descending for a max-heap. Sorts in place, in O(n log n).

## std.http

- `Router.route`: `handler` for the requests of `method` matching `path` (below the router's base); one for the same method and pattern is replaced. A malformed pattern is a runtime error (`pattern_problem`).
- `serve_with`: Requests on the listener `l` answered by `handler`, as `o` says: up to `o.workers` connections at once, each served by a task, with keep-alive. It stops when `o.max_requests` requests were answered (the connections still open then are closed), when its task is cancelled (`task.cancel`, `task.timeout`), or when accepting fails. The number of requests answered. A request that can't be read is answered with 400, 413, 431, 501 or 505 and its connection closed; the listener stays open.
- `server_options`: The defaults: 64 workers, 1,024 connections kept, no request limit, a head of 64 KiB, a body of 16 MiB, new requests for 60 s, 5 s to begin one, 20 s to read one (a body at 800 bytes a second at least), 30 s to send each 64 KiB.
- `Client.send`: The response to `r`, redirects followed (as many as `r` allows), its body decoded if `r` decompresses. The connection is kept for the next request when the server allows; one kept from before that the server closed meanwhile is opened again, once.
- `format_response`: The response `r` as the server sends it to an HTTP/1.1 client: the status line (`r.reason`, or the status's standard phrase), `r`'s headers but their framing, `Content-Length` (none for 1xx, 204 and 304), or `Transfer-Encoding: chunked` and the trailers when `r` has trailers; then the body.
- `format_request`: The request `r` as a `Client` sends it: the request line with the URL's target, a `Host` header from the URL unless `r` has one, `Accept-Encoding: gzip, deflate` if `r` decompresses and has none, `Content-Length` when there is a body (or the method is `POST`, `PUT` or `PATCH`) and it isn't chunked (one of `r`'s own replaced), then the body. Two `Host` fields are `BadHeader`. `send` adds `Connection: close`. A URL that starts with `/` (or is `*`) is sent as the target as it is, with an empty `Host` unless `r` has one.
- `parse_response`: The response in `text` to a request with the method `method` (a response to `HEAD` has no body): its status line, headers and body (by its `Content-Length`, chunked with trailers, or up to the end of `text`).
- `parse_request`: The request in `text`: its request line, headers and body (by its `Content-Length`, or chunked with trailers). A bare LF ends a line as CRLF does; what follows the request is ignored.
- `request`: A request with the method `method` (`GET`, `POST`, …, as written) for `url`: no headers but those `send` adds, no body, no time limit, up to five redirects followed, compressed bodies asked for and decoded.
- `Request`: An HTTP request. The client sends one (`url` the absolute URL); the server's handler is given one (`url` the request target as it came, `/path?query`, and `peer` the client's address). The fields after `trailers` are the client's: how long the whole exchange may take (milliseconds, negative: no limit), how many redirects it follows (0: none, the 3xx response is given back), whether it asks for and decodes gzip and deflate bodies, and the response's limits.
- `reason`: The standard reason phrase of `status` (RFC 9110), "" for one it doesn't name.
- `HttpError.Unsupported`: What isn't supported: `https`, another scheme, a transfer coding other than chunked, an HTTP version other than 1.x, sockets (wasm32)

## std.i18n

- `untranslated`: The reference's messages (keys) a catalog doesn't translate, in the reference's order: a warning for another language, the expected case for a region of the reference's own (en-US beside en-GB).
- `signatures`: The signatures of the reference's messages (each attribute one of its own, `id.attr`), in the file's order, and the errors that make a generated module impossible: names that are no Myla function's, unknown or conflicting types, references to nothing, cycles.
- `Catalog.text`: The text of `m`: from the first layer that has it, with its arguments in their places, numbers and dates in that layer's locale's way, the variant of each select chosen (an exact key, then the plural category, then the default). A message no layer has shows as `{key}`, one of another domain as `{domain:key}`, an argument it lacks as `{$name}`.
- `catalog_of`: The catalog of `domain` for a reader who asked for the tags `requested`, most wanted first (`qps` first for the pseudo-locale): the best shipped locale (`negotiate`) and the shipped ones along its tag, then the reference's (`reference`, one of `sources`), each with its data. What the generated `catalog(tag)` and `catalog_for(tags)` call.
- `parse_catalog`: The entries of a catalog file and its errors (each with its line, what and how to fix it); an entry with an error is left out, the others kept, so that a broken entry doesn't hide the rest. Line ends may be `\r\n`.
- `Entry`: A message or a term (`term`, its id without the `-`) of a catalog: its value (`has_value` false for a message of attributes only), attributes, line and the comment above it (without the `# `).
- `system_locales`: The languages the user of this process wants, most wanted first, as canonical tags: `MYLA_LOCALE` alone when it is set (a tag, or tags separated by `:`); else GNU's `LANGUAGE` list (unless the locale is `C` or `POSIX`), then the first of `LC_ALL`, `LC_MESSAGES` and `LANG` (`de_CH.UTF-8` → `de-CH`); then what the system says beyond them (Windows' display languages and locale). `C`, `POSIX` and what is no tag are left out, as are repeats; `[]` when nothing names a language. A program passes them to its generated `catalog_for`, which falls back to the reference.
- `relative`: `n` units from now: `yesterday`, `in 3 days`, `2 hours ago`, `vorgestern`; the locale's name for the offset where it has one, else its pattern for the past (`n` < 0) or the future, by `n`'s plural category.
- `number`: `x` in the locale's way, at most `max_fraction` digits after the point (rounded half away from zero), at least `min_fraction`: `1,234.5` in en-GB, `1'234.5` in de-CH, `1 234,5` in fr.
- `NumberOptions`: How a number is written: the least digits before the point, the least and most after it, whether groups are separated, a percent (the number times 100), and a currency's code (`""` for none).
- `negotiate`: The tag of `available` that serves a reader who asked for `requested` (most wanted first) best: for each requested tag in turn, the first available one along its fallbacks (`de-CH-1996` → `de-CH` → `de`); then, for each, the first available one of the same language (`de-AT` → `de-CH`); else `default`. Tags are compared in their canonical form; `qps`, the pseudo-locale, is found only by its name.
- `parse_rules`: The rules of CLDR's syntax, `one: i = 1 and v = 0; few: …`: categories separated by `;`, each `name: condition`, conditions of relations joined by `and` and `or`, a relation `operand [% m] (= | !=) ranges` with the operands n, i, v, w, f, t, e and c (c and e are 0) and ranges `a`, `a..b`, joined by `,`. CLDR's samples (`@integer …`) are ignored.
- `Rules`: A locale's plural rules (cardinal or ordinal), parsed once: each category but `other` with its condition, an `or` of `and`s of relations. The first category whose condition holds is the number's; else `other`.
- `Operands`: CLDR's operands of a number as it is shown: `i` its integer digits, `v` the count of its visible fraction digits and `f` those digits, `w` and `t` the same without trailing zeros, `e` the exponent of a compact number (always 0 here). `n` (the absolute value) is `i` when `f` is 0.

## std.image

- `ansi`: The image as truecolor half blocks for a terminal, two pixels a character cell (`▀`, its top the foreground and its bottom the background), each line ending in a reset and a newline: `print` it. Scaled down to `columns` wide (never up), the height in proportion, each pixel the average of the source pixels it covers, weighted by alpha; one less than half opaque is left to the terminal's background.
- `quantize`: `img` reduced to at most `colors` colours (1 to 256; else a failure): exactly its own colours if it has that few, else a palette by median cut (Heckbert's: the box with the widest channel range split at its median pixel, alpha a channel like the others), every pixel mapped to the nearest colour, with Floyd–Steinberg dithering of red, green and blue if `dither`. Deterministic, in integers.
- `Image.paste`: Copies `src` with its top left corner at `(x, y)`, converted to this image's layout; what falls outside the image is left out. The pixels replace these, alpha included (std.draw blends).
- `check_size`: Whether a decoder may allocate a `width` by `height` image of `channels`: `Ok` if the pixels are at most `max_pixels` and the samples fit a list, else `TooLarge` with the pixels asked for (`Corrupt` for a negative size).
- `Sample.luma`: The BT.601 luma of `r`, `g`, `b`: for the integers in fixed point, (R * 19595 + G * 38470 + B * 7471 + 0x8000) >> 16, which is what Pillow's `convert("L")` computes; for floats 0.299 R + 0.587 G + 0.114 B.
- `Image.unpremultiplied`: The colour samples divided by alpha again (`S.div_alpha`: truncated and clamped for the integers, as Pillow's; unchanged where alpha is 0); an image without alpha unchanged.
- `Image.premultiplied`: The colour samples multiplied by alpha (`S.mul_alpha`: rounded for the integers, as Pillow's "RGBa"); an image without alpha unchanged.
- `Image.rotate270`: The image turned a quarter turn counter-clockwise (Pillow's `Transpose.ROTATE_90`, `rotate(90)`): `height` by `width`.
- `Image.rotate90`: The image turned a quarter turn clockwise (Pillow's `Transpose.ROTATE_270`): `height` by `width`.
- `Image.to_u8`: The image in 8 bits: rounded and clamped from floats, 16 bits rounded as libpng scales them.
- `Image.convert`: The image in `layout`. Colour to gray is BT.601 luma (`S.luma`, as Pillow's and OpenCV's), gray to colour repeats the gray; gaining alpha makes it opaque, losing alpha drops it.
- `Sample.div_alpha`: The sample divided by alpha `a` (unpremultiplying), truncated and clamped for the integers: `v * max / a`, as Pillow's "RGBa" to "RGBA"; unchanged where `a` is 0.
- `uint16.to_unorm8`: Rounded: (v * 255 + 32767) / 65535, as libpng scales 16 bits to 8.
- `uint8.mul_alpha`: Pillow's "RGBa": 200 * 128 / 255 is 100.4
- `uint8.luma`: Pillow's `convert("L")` gives the same for every one of the 2^24 triples (checked with Pillow 13 when this was written).

## std.image.imageio

- `save`: `img` written to the file at `path` (created or replaced) in the format its extension names (`format_of`), as `encode` writes it, JPEG at `quality`. `.pbm`, `.pgm`, `.ppm` and `.pam` write that Netpbm kind (`pnm.encode_as`: PGM and PPM convert to gray or RGB, dropping alpha, PBM to black and white), `.pnm` the image's own. An extension no format has is `Unsupported("extension .webp")`; a file that can't be written `ImageError.Io`.
- `encode16`: `img` with 16-bit samples as a file of `f`: PNG, TIFF and PNM at 16 bits (`encode16`), the others, which hold 8 bits at most, rounded to 8 first (`img.to_u8()`) and written by `encode`.
- `encode`: `img` as a file of the format `f`, written as its codec's `encode` writes it by default: PNG at zlib level 6 with adaptive filters, JPEG at `quality` (1 to 100; the other formats ignore it), GIF dithered to 256 colours if it has more, TIFF with LZW, BMP 24 or 32 bits, Netpbm the image's own kind (PGM, PPM or PAM), QOI. A JPEG side of 0 or past 65535 is a failure; `save` gives `Unsupported` for it instead.
- `load`: The image in the file at `path`, read by its contents whatever its name says (`decode`), and shown upright: a JPEG turned as its EXIF orientation says (`jpeg.apply_orientation`), as viewers and Pillow's `ImageOps.exif_transpose` do. A file that can't be read is `ImageError.Io`.
- `decode16`: The image of the file `b` with 16-bit samples: PNG, TIFF and PNM as their `decode16` give them (fewer bits widened), the other formats, which hold 8 bits at most, decoded and widened by 257.
- `decode`: The image of the file `b`, its format found by `sniff`, with 8-bit samples, as its codec's `decode` gives it: a GIF's first frame as it is shown (`Rgba`), a TIFF's first page, a JPEG's pixels as stored (not turned: `load` turns them), 16 bits rounded to 8. `BadSignature` if no format matches; more than `max_pixels` pixels is `TooLarge`.
- `info`: What the file `b` says of its image without decoding it (its format found by `sniff`), as its codec's `info` gives it: the size, the layout `decode` gives, the bits of a sample as stored, the frames (a GIF's) or pages (a TIFF's), and `format`, `Format.name()`. `BadSignature` if no format matches.
- `format_of`: The format of the file `path` names, by its extension, in any case: `.png`; `.jpg`, `.jpeg`, `.jpe`, `.jfif`; `.gif`; `.tif`, `.tiff`; `.bmp`, `.dib`; `.pbm`, `.pgm`, `.ppm`, `.pnm`, `.pam`; `.qoi`. None for another extension or none.
- `sniff`: The format of the file `b` by its first bytes (its magic number): PNG's signature, FF D8 FF for JPEG, `GIF87a` or `GIF89a`, `II*\0` or `MM\0*` for TIFF (and BigTIFF's `II+\0` and `MM\0+`, which std.image.tiff names as unsupported), `BM` for BMP, `P1` to `P7` and a whitespace byte for the Netpbm formats, `qoif`; None for anything else.
- `Format.lossless`: Whether `encode` keeps every pixel of any 8-bit image: false for JPEG, and for GIF, which keeps 256 colours (and alpha only as full or none). The layout may come back another: PNG writes gray pixels as gray and drops an alpha that is all opaque, BMP and QOI write gray as RGB. 16 bits are written at 8 by all but PNG, TIFF and PNM.

## std.image.imgproc

- `clahe`: Contrast-limited adaptive histogram equalisation (Zuiderveld, as OpenCV's `CLAHE` with `tiles` by `tiles` tiles): each tile's histogram clipped at `clip` times its mean bin (the excess spread evenly), made into an equalising table, and each pixel mapped by the bilinear blend of the four nearest tiles' tables. An image whose size isn't a multiple of `tiles` is extended (`Reflect101`) for the tables, as OpenCV does. Each colour channel alike; alpha stays.
- `watershed`: Meyer's flooding watershed (as OpenCV's `watershed`): `markers` (a label a pixel, row by row) holds the seeds, labels above 0, and 0 where the region is unknown; the unknown pixels are flooded from the seeds in the order of the colour difference (the largest of the colour channels' absolute differences) between each and the neighbour it is reached from, 4-connected. Each gets its region's label, or -1 where two regions meet; the image's outermost pixels are -1 too, as in OpenCV.
- `optical_flow`: Where the `points` of `prev` went in `next`, by Bouguet's pyramidal Lucas and Kanade (as OpenCV's `calcOpticalFlowPyrLK`): on `levels` levels above the image (`pyr_down`, fewer if the image gets smaller than the window), coarse to fine, the motion that best matches each point's `window` by `window` neighbourhood (window odd), refined by Newton steps (Scharr's derivatives of `prev`, bilinear samples, the border replicated; at most 30 steps a level, until one is under 0.01 pixel). Each point's new place and whether it was found: false where its neighbourhood has too little texture (the structure tensor's smaller eigenvalue a pixel under OpenCV's `minEigThreshold` of 10⁻⁴, in its units: unscaled Scharr derivatives of samples of 0 to 255, times 2⁻²⁰) or it left the image. `Err(Mismatch)` if the images' sizes differ.
- `match_features`: Each feature of `a` matched with the feature of `b` nearest it by the Hamming distance (the first of equals), by brute force; with `cross_check` only the pairs that are each other's nearest. In the order of `a`.
- `orb`: ORB's features (Rublee et al.): FAST-9 corners (threshold 20) on a pyramid of eight levels each 1.2 times smaller (each the one before `resize`d, `Bilinear`: round(size / 1.2^level) pixels), at least 20 pixels from each level's edge, the best by Harris's response, `n` in all shared among the levels by their area; each given the orientation of its intensity centroid (a disc of radius 15) and a descriptor of 256 tests between pairs of points of the level blurred (a 7 by 7 Gaussian of σ 2, in integers: weights of 1/4096), the pattern (see `orb_pattern`) turned by the orientation. The keypoints are in the image's pixels.
- `fast`: FAST-9 corners of the gray (Rosten and Drummond, as OpenCV's `FAST`): a pixel at least 3 from the edge is a corner when nine contiguous pixels of the circle of radius 3 around it are all brighter than it by more than `threshold`, or all darker. With `nms` only the corners whose score is above each of their eight neighbours' are kept. Row by row.
- `Keypoint`: A keypoint: where it is (in the image's pixels, (x, y)), its score (FAST's, or Harris's response for `orb`), its orientation in degrees (0 to 360, 0 for `fast`) and the pyramid level it was found at.
- `hough_circles`: Circles by the Hough gradient method: Canny's edges of the gray (thresholds `canny_high` / 2 and `canny_high`) vote for the centres along their gradient, both ways, at every radius from `min_radius` to `max_radius`; a centre with more than `threshold` votes that is a local maximum is a candidate, strongest first. A candidate within `min_dist` of a circle already found is dropped; otherwise its radius is the one most of the edge pixels around it agree on, kept if they cover at least `support` of its circumference, and the centre and radius are refined by a least-squares fit of a circle to those pixels.
- `hough_segments`: Segments of lines through the pixels of a mask whose first channel isn't 0, by the progressive probabilistic Hough transform (Matas, Galambos and Kittler, as OpenCV's `HoughLinesP`): pixels taken in a random order (std.random seeded by `seed`, so the result is reproducible) vote, and once a line has `threshold` votes the segment along it is walked both ways, bridging gaps of up to `max_gap` pixels; it is kept if it spans `min_length` pixels in x or in y, and its pixels are removed.
- `hough_lines`: The lines through the pixels of a mask whose first channel isn't 0 (the standard Hough transform, OpenCV's `HoughLines`): every pixel votes for the lines through it, `rho` and `theta` (radians) the steps of the accumulator, θ from 0 to π. A line is kept where it has more than `threshold` votes and is a local maximum, and the lines come strongest first. It votes as OpenCV does, in float32, so the lines are OpenCV's.
- `approx_poly`: The polygon (`closed`) or polyline simplified by Ramer, Douglas and Peucker: no point of the original is farther than `epsilon` from it. A closed one is split at the point farthest from the first and the point farthest from that one, and starts at the former.
- `convex_hull`: The convex hull of the points (Andrew's monotone chain): its corners without the points along its sides, from the smallest (x, y), in the order whose `contour_area(oriented)` is positive (clockwise on the screen), as OpenCV's `convexHull`'s.
- `contour_area`: The area of a polygon (the shoelace formula, as OpenCV's `contourArea`): with `oriented`, negative for the outer borders of `find_contours` (counterclockwise on the screen) and positive for its holes.
- `find_contours`: The borders of the regions of the pixels whose first channel isn't 0, by Suzuki and Abe's border following (the regions 8-connected, the holes 4-connected; pixels past the edge count as 0), as OpenCV's `findContours` with `CHAIN_APPROX_NONE`: every border pixel, each border starting at its first pixel in raster order, and in OpenCV's order: for `Tree` a depth-first walk of the nesting, of two borders at the same level the one found later first; else the borders found later (in raster order of their first pixels) first.
- `Moments`: The moments of a shape (a polygon's, by Green's theorem, or an image's): the raw moments m_pq = Σ x^p y^q, the central ones mu_pq about the centroid (m10 / m00, m01 / m00) and the normalised ones nu_pq = mu_pq / m00^(1 + (p + q) / 2), as OpenCV's `moments`.
- `RotatedRect`: A rectangle at any angle: its centre, its size (`size.x` along the direction `angle`, `size.y` across it) and `angle` in degrees, 0 to 90 (not 90), from the x axis toward the y axis (clockwise on the screen, where y grows down).
- `Contour`: A border of a region of a mask: its pixels in order (x, y), whether it is the border of a hole, and the index of the border around it in the list `find_contours` gave (-1 for none, and always in `List` and `External` mode). An outer border goes counterclockwise on the screen (down its left side first), a hole's clockwise.
- `RetrievalMode`: Which contours `find_contours` gives: only the outer borders that no other border surrounds (`External`), every border without the nesting (`List`, each `parent` -1), or every border with its parent (`Tree`).
- `ssim`: The structural similarity of Wang, Bovik, Sheikh and Simoncelli (2004): an 11 by 11 Gaussian window of sigma 1.5, K1 0.01, K2 0.03, the mean of the map over the windows inside the image ("valid") and over the channels; 1 for equal images. Both images are at least 11 by 11.
- `flood_fill`: The image with the region around (x, y) set to `value`: the pixels connected to it (4- or 8-) whose every channel is within `tolerance` of the seed's. A seed outside leaves the image as it is.
- `match_template`: How well the template `t` matches at each position of `img` (OpenCV's `matchTemplate`): an `ImageF` of one channel, (W - w + 1) by (H - h + 1), the score of the window whose top left corner is there, over every channel (see `Match`; `Zncc` takes each channel's own mean off, as OpenCV). A flat window or template scores 0 under `Ncc` and `Zncc`.
- `good_features`: Shi and Tomasi's corners of the first channel (OpenCV's `goodFeaturesToTrack`): the pixels whose smaller structure tensor eigenvalue is at least `quality` times the largest and the largest in its 3 by 3 neighbourhood, strongest first (ties row by row), each at least `min_distance` from those before it; at most `max_corners` (all when 0).
- `canny`: Canny's edges of the image's gray (OpenCV's `Canny` with an L2 gradient): 3 by 3 Sobel derivatives (the border replicated), thinned to the local maxima across the edge, then kept where the magnitude is above `high` or joined (8-connected) to such a pixel through pixels above `low` (the two swapped if `low` is the larger, as OpenCV does). 255 on an edge, else 0. Blur first: it doesn't.
- `median`: The median of each (2r + 1) by (2r + 1) square, every channel by itself, by Huang's sliding histogram; the border replicates by default, as Pillow's `MedianFilter(2r + 1)` and OpenCV's `medianBlur`.
- `pyr_up`: The image doubled (OpenCV's `pyrUp`): zeros put between the pixels, then blurred with the binomial kernel times 4; 2w by 2h. `Reflect101` and `Wrap` reflect or wrap the doubled image, as OpenCV does; the other borders extend the image before zeros go between its pixels, so that the zeros alternate past the edge too (a flat image stays flat).
- `rotate`: The image turned `degrees` counterclockwise about its centre, bilinear; `fill` where no source pixel lands. With `expand` the result is large enough to hold the whole turned image, else the size stays.
- `warp_affine`: The image under the affine map `m`, which takes a source pixel's coordinates to the result's (OpenCV's `warpAffine`): a `w` by `h` image whose pixel p is the source sampled at m⁻¹·p. `m` must be invertible.
- `resize`: The image resized to `w` by `h`. For an `Image8` this is Pillow's `Image.resize` pixel for pixel (without its premultiplied alpha: RGBA is resized channel by channel); other sample types are resampled in float64 with the same coefficients. Each pass is skipped when its size doesn't change, and they run in Pillow's order: vertical first when the height shrinks by more than twice the width, else horizontal first.
- `equalize`: Histogram equalisation of each colour channel (OpenCV's formula): `v` becomes round((cdf(v) - cdf_min) * 255 / (pixels - cdf_min)), where cdf_min is the count of the darkest value present; alpha stays.
- `adaptive_threshold`: A local threshold: 255 where the gray sample is above its `block` by `block` neighbourhood's mean (or Gaussian-weighted mean, sigma 0.3 * ((block - 1) / 2 - 1) + 0.8 as OpenCV) minus `c`, else 0; the border replicates. `block` is odd, at least 3.
- `to_hsv`: Hue in degrees (0 to 360), saturation and value (0 to 1) of each pixel, as Python's colorsys computes them: an `ImageF` of three channels. Gray is gray of saturation 0; alpha is dropped.
- `Integral`: A summed-area table: `sums[y * (width + 1) + x]` is the sum of the pixels above and left of (x, y), so any rectangle sums in four reads (none for an image without pixels, whose sums are all 0).
- `Components`: The connected components of a mask: `count` regions labelled 1 to `count` in the order of their first pixel (row by row), `labels` a label a pixel (0 the background), `stats[l]` the region of label `l`, as in OpenCV: `stats[0]` is the background's.
- `Match`: How `match_template` scores a window against the template: the sum of squared differences (`Ssd`, 0 is a perfect match), normalised cross-correlation (`Ncc`, OpenCV's TM_CCORR_NORMED) and zero-mean normalised cross-correlation (`Zncc`, TM_CCOEFF_NORMED, 1 is a perfect match).
- `Morph`: A morphological operation of `morph`: opening (erode, then dilate), closing, gradient (dilate minus erode), top hat (the image minus its opening) and black hat (the closing minus the image).
- `Threshold`: What `threshold` gives for a sample `v` against `t` (OpenCV's types): `Binary` max if v > t else 0, `BinaryInv` 0 if v > t else max, `Trunc` t if v > t else v, `ToZero` v if v > t else 0, `ToZeroInv` 0 if v > t else v.
- `Filter`: A resampling filter. `Nearest`, `Bilinear`, `Bicubic` (a = -0.5) and `Lanczos3` are Pillow's, antialiased when shrinking; `Area` averages the source over each target pixel's footprint (OpenCV's INTER_AREA for shrinking, Pillow's BOX for whole factors).
- `Border`: How a filter or a warp sees the pixels past the edge (OpenCV's set): with an image `abcdefgh`, `Constant(v)` is `vvv|abcdefgh|vvv` (in sample units: 255.0 is white in an `Image8`), `Replicate` `aaa|abcdefgh|hhh`, `Reflect` `cba|abcdefgh|hgf`, `Reflect101` `dcb|abcdefgh|gfe` (the default, as in OpenCV) and `Wrap` `fgh|abcdefgh|abc`.
- `FeatureMatch`: A match of feature `a` of the first list with feature `b` of the second, and the Hamming distance of their descriptors.
- `Feature`: A keypoint and its 256-bit binary descriptor, in four words (bit k of test k in word k / 64, bit k % 64).
- `polygon_distance`: The signed distance from `p` to the polygon's border: positive inside, negative outside (OpenCV's `pointPolygonTest` measuring).
- `point_in_polygon`: Where `p` lies against the polygon: 1 inside, 0 on its border, -1 outside (the even-odd rule, as OpenCV's `pointPolygonTest`).
- `moments`: The moments of a polygon's area (Green's theorem, as OpenCV's `moments` of a contour): the same whichever way it goes round.
- `min_area_rect`: The rectangle of least area around the points (the rotating calipers over their convex hull, as OpenCV's `minAreaRect`, in this module's convention for `RotatedRect`).
- `bounding_rect`: The smallest upright rectangle holding every point (its `w` and `h` count pixels, as OpenCV's `boundingRect`); empty for no points.
- `ellipse`: The ellipse inscribed in `w` by `h` (OpenCV's `MORPH_ELLIPSE`).
- `sobel`: The Sobel derivative of order `dx` in x and `dy` in y (OpenCV's `Sobel`): `size` 1, 3, 5 or 7, unscaled, in sample units, every channel.
- `convolve`: The image correlated with `k` (as OpenCV's `filter2D`: the kernel isn't flipped), anchored at its middle; rounded and clamped for integer samples.
- `pyr_down`: The image blurred with the 5 by 5 binomial kernel and halved (OpenCV's `pyrDown`): (w + 1) / 2 by (h + 1) / 2, the even pixels kept.
- `perspective_from`: The homography that takes the four points `src` to `dst` (OpenCV's `getPerspectiveTransform`), its bottom right 1; None if three of `src` are collinear or they aren't four points.
- `affine_from`: The affine map that takes the three points `src` to `dst` (OpenCV's `getAffineTransform`); None if `src` is collinear or not three points.
- `warp_perspective`: The image under the homography `m` (source to result, as OpenCV's `warpPerspective`), `w` by `h`. `m` must be invertible.
- `gray`: The image in gray, with Pillow's integer luma for colour, L = (R * 19595 + G * 38470 + B * 7471 + 0x8000) >> 16 (ITU-R 601-2); alpha is dropped.

## std.data.ini

- `write`: `doc` as INI text: the keys of "" first, then each section after a blank line, every key as `key = value`. `parse` reads it back as it was unless a name or a value holds a line end, has spaces at an end, a key holds `=` or `:` or starts with `[`, `;` or `#`, or a value starts a line that isn't a key.

## std.image.jpeg

- `encode`: `img` as a baseline JFIF JPEG at `quality` (1 to 100, clamped: IJG's scaling of Annex K's tables) with the chroma sampled as `subsampling` says. Gray and gray + alpha images are one component (gray), RGB and RGBA images YCbCr; alpha is dropped. It is what libjpeg (Pillow, `optimize` off, not progressive) writes with the same settings, byte for byte but its JFIF density: the islow DCT, libjpeg's colour conversion, its downsampling (each chroma sample the mean of its 2 or 4 pixels, rounded alternately up and down), its rounding and the standard Huffman tables. An image JPEG can't hold (no pixels, a side over 65,535) or whose `data` doesn't fit its size gives no bytes.
- `Subsampling`: How `encode` samples a colour image's chroma (Cb and Cr): at every pixel (4:4:4), every other column (4:2:2) or every other column of every other row (4:2:0). The luma (Y) is always kept at every pixel.
- `apply_orientation`: `img` turned as EXIF orientation `o` says, so it shows upright (Pillow's `ImageOps.exif_transpose`): 2 mirrored, 3 turned half a turn, 4 flipped, 5 transposed, 6 turned a quarter clockwise, 7 transverse, 8 a quarter counter-clockwise; 1 or anything else as it is.
- `decode`: The JPEG image `b` decoded: Gray (one component) or Rgb (YCbCr, RGB, and CMYK or YCCK converted), as stored (`apply_orientation` turns it as its EXIF says). An image of more than `max_pixels` pixels is `TooLarge` before anything is allocated.

## std.log

- `logger`: A logger with MYLA_LOG's threshold as it is now.
- `enabled`: Whether MYLA_LOG lets messages of `level` through now: to skip building one that would be dropped.
- `threshold`: The most verbose level a setting of MYLA_LOG lets through, `None` for `off`. Unset, or a value it doesn't know, is `warn`; spaces around it and the case don't matter.

## std.linalg.matrix

- `Matrix.inverse`: The inverse of a square matrix, by Gauss-Jordan elimination with partial pivoting; None when a pivot is 0 (as LAPACK's `getrf` says a matrix is singular), so a matrix singular only by its elements' rounding may give one of huge elements: `Mat4.inverse` of its `to_mat4` tells by the determinant.
- `Mat4.inverse`: The inverse; None for a matrix with no inverse: one whose determinant is 0, or whose inverse isn't finite. Where its determinant under- or overflows, of the matrix scaled by a power of two that brings its largest element near 1, so a well-conditioned matrix of tiny or huge elements has one (`identity * 2^-600`).
- `Mat3.inverse`: The inverse; None for a matrix with no inverse: one whose determinant is 0, or whose inverse isn't finite. Where its determinant under- or overflows, of the matrix scaled by a power of two that brings its largest element near 1, so a well-conditioned matrix of tiny or huge elements has one (`identity * 2^-600`).
- `Mat2.inverse`: The inverse; None for a matrix with no inverse: one whose determinant is 0, or whose inverse isn't finite. Where its determinant under- or overflows, of the matrix scaled by a power of two that brings its largest element near 1, so a well-conditioned matrix of tiny or huge elements has one (`identity * 2^-600`).

## std.linalg.matrix32

- `Matrix.inverse`: The inverse of a square matrix, by Gauss-Jordan elimination with partial pivoting; None when a pivot is 0 (as LAPACK's `getrf` says a matrix is singular), so a matrix singular only by its elements' rounding may give one of huge elements: `Mat4.inverse` of its `to_mat4` tells by the determinant.
- `Mat4.inverse`: The inverse; None for a matrix with no inverse: one whose determinant is 0, or whose inverse isn't finite in float32. Computed in float64, so the determinant of a well-conditioned matrix neither under- nor overflows.
- `Mat3.inverse`: The inverse; None for a matrix with no inverse: one whose determinant is 0, or whose inverse isn't finite in float32. Computed in float64, so the determinant of a well-conditioned matrix neither under- nor overflows.
- `Mat2.inverse`: The inverse; None for a matrix with no inverse: one whose determinant is 0, or whose inverse isn't finite in float32. Computed in float64, so the determinant of a well-conditioned matrix neither under- nor overflows.

## std.net

- `hosts_lookup`: The addresses the hosts file `text` gives `name` (its case ignored), in the file's order. A line is an address and its names; `#` starts a comment; the line ends of Windows' file too.
- `Resolver.lookup`: The addresses of `name`: an address itself; the hosts file's entries for it; `localhost` (and a name below it) the loopback addresses when the hosts file has none for it, or there is none (wasm32; RFC 6761); else what the first name server that answers gives, IPv4's first. `NotFound` when there are none (or no name server to ask), `TimedOut` when no server answered, `InvalidData` when none gave a usable answer, `InvalidInput` for a name DNS can't carry.
- `Resolver`: Where `lookup` looks: the hosts file at `hosts_path` ("" for none), then the name servers `servers`, each asked `attempts` times at most and waited for `timeout_ms` milliseconds a query.
- `unix_connect`: A connection to the socket listening at `path`: `NotFound` when there is no such file, `ConnectionRefused` when nobody listens on it any more (or on an abstract name), `PermissionDenied`, `InvalidInput` for an empty path or one too long.
- `unix_listen`: A socket listening at `path`: it makes the socket file, which stays when the listener closes (remove it with `fs.remove_file`). `AddrInUse` when the file exists, `InvalidInput` for an empty path or one longer than the system takes (107 bytes on Linux), `NotFound` when its directory doesn't exist. Up to 128 connections wait to be accepted.
- `listen`: A socket listening on `a` (port 0: one the system picks, which `local_addr` tells): `AddrInUse` when another listens there, `AddrNotAvailable` for an address that isn't this machine's. Its address is reused while old connections to it linger (SO_REUSEADDR on POSIX). Up to 128 connections wait to be accepted; `listen_with` takes more.
- `parse_ip`: An IPv4 address, `a.b.c.d` (each 0 to 255 in decimal, without leading zeros), or an IPv6 one in RFC 4291's forms: eight hex groups, `::` for a run of zero groups, the last 32 bits in IPv4's form (`::ffff:1.2.3.4`). No zone (`%eth0`) and no brackets.
- `IpAddr`: IPv4 as `a.b.c.d`; IPv6 in RFC 5952's form: lower-case hex without leading zeros, the longest run of two or more zero groups (the first of equal ones) as `::`, an IPv4-mapped address as `::ffff:a.b.c.d`.

## std.image.png

- `encode_indexed`: The palette image `ix` as a PNG, its palette in `PLTE` and its alphas in `tRNS` (up to the last that isn't opaque), its indices at the smallest bit depth that holds them and unfiltered (as libpng advises for palettes), compressed at `level`. An index past the palette is transparent black, as `ix.to_image()` gives it. A palette of more than 256 colours, an image of no pixels or indices that don't fill it is a failure.
- `encode`: The PNG of `img`, compressed at `level` (0 to 9, as zlib's) with rows filtered by `filter`, in the smallest colour type that loses nothing: gray if every pixel is gray, without alpha if every pixel is opaque. An image of no pixels, or whose samples don't fill it, is a failure.
- `decode`: The image of the PNG `b`, with 8-bit samples (16 bits rounded): `Gray`, `GrayAlpha`, `Rgb` or `Rgba`. More than `max_pixels` pixels is `TooLarge`, found before anything is allocated.
- `PngMeta`: What a PNG tells beside its pixels. `gamma` is `gAMA`'s value, the gamma times 100000 (45455 for 1 / 2.2); `srgb` is `sRGB`'s rendering intent (0 to 3); `icc_name` and `icc_profile` are `iCCP`'s name and its profile, decompressed but not applied (empty without one); `phys` is `pHYs`; `text` holds the text chunks in file order. Nothing of it changes the pixels.
- `TextChunk`: A text chunk: `tEXt` and `zTXt` (Latin-1, here as UTF-8) or `iTXt` (UTF-8, with a language tag and a translated keyword). `compressed` says whether it was stored compressed (`zTXt`, or a compressed `iTXt`).

## std.image.pnm

- `encode_as`: `img` as `kind`, plain (ASCII: P1, P2, P3) if `ascii` (PAM has no plain form, so `ascii` is ignored for it). PGM and PPM convert the image to gray or RGB, dropping alpha; PBM writes a sample below 128 (of its gray) as black.

## std.regex

- `Regex.split`: The pieces of `s` between the matches: `n` matches give `n + 1` pieces, empty ones included, as Rust's `Regex::split` gives them.
- `RegexError.message`: The reason in words, mostly as Go's `regexp` words it.

## std.term

- `Editor.read_line`: A line read after `prompt`, edited as `LineEdit.apply` says, the terminal raw while it is; `None` for Ctrl-D on an empty line or the input's end, `Interrupted` for Ctrl-C. The line isn't added to the history (`add_history` does).
- `LineEdit.render`: What redraws the line after `prompt` on a terminal `cols` columns wide, from the start of its row: the prompt, as much of the text as fits with the cursor in view (it scrolls sideways), the rest of the row cleared, the cursor in its place.
- `LineEdit.apply`: The key `k` applied with the history `history` (oldest first): typing inserts at the cursor; Enter accepts; Ctrl-D ends the input on an empty line and deletes otherwise; Ctrl-C cancels. Moves: Left, Right, Home, End and Ctrl-B, F, A, E; Alt-B and Alt-F a word. Deleting: Backspace, Delete, Ctrl-K to the end, Ctrl-U to the start, Ctrl-W the word before the cursor. Up and Down (Ctrl-P, Ctrl-N) go through the history; Tab inserts four spaces.
- `LineEdit`: A line being edited: its characters, the cursor (before `chars[cursor]`), and where in the history it is (`hist` the history's length for the new line, whose text waits in `draft` meanwhile).
- `parse_key`: The first key in the bytes `s` and how many bytes it takes, or `None` when `s` is the start of one cut short (an escape sequence, a character's UTF-8). Control bytes are `Ctrl` of their letter (1 is `Ctrl('a')`, 3 `Ctrl('c')`), CR and LF `Enter`, DEL and BS `Backspace`; `ESC [` and `ESC O` sequences are the arrows, `Home`, `End`, `Insert`, `Delete`, `PageUp`, `PageDown` and `F(1)` to `F(12)`, their modifiers left out; ESC and a character is `Alt` of it.
- `raw_mode`: The terminal on the standard input in raw mode: each key comes as it is typed, not echoed, Ctrl-C and Ctrl-Z as keys rather than signals, special keys as escape sequences (`key_reader`, `parse_key`); output is unchanged. `NotATerminal` when the input isn't one, `Unsupported` on wasm32.
- `colors`: Whether the stream `s` should get colours and styles: it is a terminal that interprets escape sequences (`enable_ansi`), `TERM` isn't `dumb` and `NO_COLOR` is unset or empty (no-color.org).
- `is_tty`: Whether the stream `s` is a terminal (never on wasm32).

## std.image.tiff

- `tags`: Every tag of page `page` of `b`, by number, its values as stored. A tag of a field type TIFF 6 doesn't define, or whose values lie past the end of the file, is left out; of a tag given twice, the first.
- `pages`: Every page of `b`, in order: its size, the layout `decode` gives, the bits of a sample as stored (32 for floats). A loop in the chain of IFDs ends it, and so do IFDs that overlap (`ifds_fit`); a page this module can't decode is an error.
- `decode`: Page `page` (0 the first) of the TIFF file `b` with 8-bit samples: fewer bits scaled up, 16 rounded down, floats from 0..1 rounded and clamped; a palette's colours (the high byte of each of its 16-bit values, as Pillow), WhiteIsZero inverted. Gray, gray and alpha, RGB or RGBA.

## std.data.toml

- `wrong_type`: The error for a value `found` where `expected` (in words: "an integer", "a color") should be, at the value itself (`$`), for a `FromToml` impl written by hand: `Err(toml.wrong_type("a color", t))`.
- `ToToml`: A value with a TOML form. `#derive(Toml)` writes the impl for a struct (a table of its fields, named as written, an `Option` field left out when it is `None`: TOML has no null) and for an enum (`"Red"` for a variant without payload, `{ Dot = x }` for one with one, `{ Line = [a, b] }` for one with more), as `#derive(Json)` does. Writing never fails: a `uint64` beyond `int64` is a float.
- `inline_string`: The TOML text of the value `v` on one line, as it stands on the right of `=`: a string quoted (a literal string when that saves escaping a '"' or a '\', else a basic string with escapes), an integer in decimal, a float in its shortest form (`0.1`, `1e+16`, `inf`, `nan`), a date or time as RFC 3339 writes it (`1979-05-27T07:32:00.5-07:00`, `Z` for a zero offset), an array `[a, b]`, a table `{ k = v }`.
- `to_string`: The TOML text of the document `doc`, a table, one line a key/value pair or a header, a blank line before each header. A value that isn't a table is written as `inline_string` writes it.
- `key_pos`: Where the key of the key path `path` is: the key of a key/value pair (the last part of a dotted key, also inside an inline table), or the header that opened the table (the first header or dotted key on the way to it, if none opened it). Inside an array of tables, its last element's. None if nothing defined it.
- `TomlErrorKind.WrongType`: A value of another kind than its type takes: a string for a number, an array for a struct, a variant with or without a payload it hasn't; also a value `encode` can't make a document of (one that isn't a table)
- `Toml`: A TOML value. A table keeps its keys in the order they were defined (a table that a header like `[a.b]` or a dotted key creates on the way counts from there); an array of tables is an `Array` of `Table`s. Two values are equal when they hold the same, a NaN equal to a NaN, so that a document written and read back equals itself.

## std.unicode

- `line_breaks`: Where a line of `s` may break, in order: the byte offset of each line break opportunity and whether the break is required (after a hard line break, and at the end). The start isn't one; the end is, unless `s` is empty.
- `to_title`: `s` in title case: the first cased character of each word in title case, the others in lower case. A word starts after a character that is neither cased nor case-ignorable, so "o'neil" is "O'neil".
- `char_width`: The columns a terminal gives `c`: 0 for controls, combining and enclosing marks, formats (but the soft hyphen) and the Hangul vowels and final consonants that join a syllable; 2 for East Asian Wide and Fullwidth characters (UAX #11), emoji among them; 1 for the rest, ambiguous characters too.
- `Category.name`: The category's long name, as UAX #44 spells it.

## std.url

- `resolve`: The text of the URI reference `reference` resolved against the URL `base` (RFC 3986, section 5.2, strict): what a link or a redirect's `Location` in a document from `base` points to. The dot segments `.` and `..` of the result's path are removed. An error is `parse`'s, of `base` or of `reference` (its position in that text).
- `parse`: The parts of the URI reference `s` (RFC 3986's `URI-reference`), checked against the RFC's grammar but not changed: nothing is decoded or put in lower case. An empty port (`http://h:/`) is `None`.
- `Url`: A URI reference's parts (RFC 3986, section 3), percent-encoded as written. `host` is `None` without an authority (`mailto:a@b.c`) and `Some("")` for an empty one (`file:///etc`); an IPv6 host is without its brackets. `user_info`, `query` and `fragment` are `None` without their `@`, `?` or `#`; `scheme` is "" for a relative reference.
- `Url.resolve`: The reference `r` resolved against this URL as its base (RFC 3986, section 5.2.2, strict: a reference with a scheme is absolute even when the scheme is the base's).

## std.window

- `Window.set_origin`: A headless window moved to (`x`, `y`) of its imagined screen, as a window manager would move a real one: what `origin` gives then. On the other backends nothing: the user moves their windows.
- `Window.set_selection`: The selection a middle click pastes (X11's `PRIMARY`): `set_clipboard` and `clipboard` of the other one. Where the system has none (Windows, headless) it is the program's own, shared by its windows as the clipboard is.
- `Window.present`: The RGBA picture `img` (std.draw's canvas's `image`; another layout is converted) shown in the window: the rectangles `damage` of it, or all of it for `[]`. `Mismatch` for a picture whose size isn't the window's, `Closed` after `close`.
- `Window.next_event`: The next event, the task waiting for it: `None` once the window is closed. A headless window gives its injected events in order, then a frame if one was asked for, then a `Wake` if its waker was woken; `None` when none is left (it never waits). An X11 or a Windows window's task waits on its socket or event, the other tasks running, until an event, a frame due or a wake; `None` too when the server went away.
- `key_of_vk`: The key of a virtual-key code `vk`, given the character `ch` its key makes unshifted (MapVirtualKeyW's, 0 for none): the named keys by their codes, the number pad's digits and operators, else that character (lower case for a letter), else `Unknown(vk)`.
- `open`: A window titled `title`, of `width` by `height` pixels: the system's (X11 on Linux, from `DISPLAY`; user32 on Windows; on wasm32 the host's canvas, of `width` by `height` CSS pixels at the page's scale), or a headless one when the environment says `MYLA_WINDOW=headless` (at the scale `MYLA_WINDOW_SCALE`, 1 by default, with the events of the file `MYLA_WINDOW_EVENTS`, if set, in `parse_events`' form). `NoDisplay` when there is no display, `Unsupported` on a target without windows.
- `headless`: A window in memory of `width` by `height` pixels at the display scale `scale`, on every target: its first event is `Resize(width, height, scale)`; then the events `inject` gives it, and a `Frame` when one is asked for and no event waits. Its picture starts white. A size below 1 is a runtime error.

## std.data.xml

- `pretty`: The element as text with each child element on a line of its own, indented by `indent` more spaces a level (with 0 or less, not indented). An element that holds text other than whitespace is written as `to_string` writes it, so that its text stays as it is; the whitespace-only text between child elements is dropped.
- `to_string`: The element as XML text, without a declaration: attributes in double quotes, an element without content as `<a/>`, text and attribute values escaped as `escape_text` and `escape_attr` escape them. Names, comments and processing instructions are written as they are: a comment holding `--` or a name that isn't one gives text that doesn't parse.
- `XmlReader.text`: Text from `start` up to the next markup. While a stream feeds the reader, the text up to the end of the bytes so far (but for a reference, a `]` or `]]`, a CR and a character cut there, which need what follows).
- `XmlReader`: A pull reader over a text in memory: `read_event` gives the next event. It is a value: keep it in a `var`. It is an `Iterator` of `Result<Event, XmlError>` too, which ends before `Eof` and after an error.
- `Event`: What the reader finds next. `Start` holds the name and the attributes in order (values with their references replaced), and an empty element `<a/>` gives a `Start` and an `End`. `Text` is character data with its references replaced; whitespace outside the root element gives no event. `Doctype` holds what stands between `<!DOCTYPE` and its `>`, trimmed. After the root element has ended and only comments, processing instructions and whitespace follow, `Eof`; it comes again if asked for.
- `Document`: A whole document: the declaration, the DOCTYPE's text (what stands between `<!DOCTYPE` and its `>`, trimmed), the comments and processing instructions before and after the root element, and the root.
- `Node`: A piece of an element's content. Text holds the characters with the references replaced; CDATA sections and the text around them are one `Text`, and no two `Text`s follow each other.

## std.data.yaml

- `to_string`: `v` as a YAML document in block style, ending with a line break: a map's entries as `key: value`, a list's items as `- item`, each level indented two more spaces, an empty map or list as `{}` or `[]`. A string is plain unless it would read back as something else (a number, `true`, `null`, …, or YAML 1.1's `yes`, `no`, `on` and `off`) or holds a character that plain scalars can't: then it is double-quoted, with escapes. `parse` reads the text back as `v`, except NaN, which isn't equal to itself.
- `Yaml`: A YAML value. A plain scalar is resolved by the core schema: `null`, `~` or nothing is `Null`, `true` and `false` are a `Bool`, a decimal, `0o` or `0x` integer that fits in int64 is an `Int` (a larger one a `Float`), a decimal with a fraction or an exponent, `.inf` or `.nan` is a `Float`, anything else a `Str`; a quoted or block scalar is always a `Str`. A map keeps its entries in order; its keys are the text of scalars, so `1: a` has the key "1".

## ui.access

- `AccessRequest`: What a bridge asks of the loop: to be sent snapshots (it has a client: a screen reader asked something) or not any more, an action on an element by its number (`text`: a value or a text to set), a whole snapshot.
- `Change`: What changed from one snapshot to the next, by element number: what a bridge turns into the platform's events (AT-SPI's `ChildrenChanged`, `PropertyChange`, `StateChanged`, `TextChanged`, `TextCaretMoved`, `Announcement`; UIA's structure, property and notification events; the mirror's DOM).

## ui.app

- `Options.system_frame`: the system's frame left as it is (`system_frame()`), not tinted with the theme
- `Context.map`: The context of a component whose messages are `C`s: what it posts reaches this context wrapped, `wrap(c)` (a variant, `Msg.Sidebar`, or a lambda, `(c) => Msg.Column(i, c)`), and its jobs are this context's jobs. The dependencies are the same.
- `Job`: Work `update` asks for: an async closure run as a task of its own. A job with a key cancels the running job of that key first (the latest wins). A job that says something (`cx.announce`, internal: `say`, `live`) runs nothing: what it says is announced when `update` returns it.

## ui.containers

- `underlined_tab`: The default tab: its title, the secondary colour unless selected, over a line in the accent colour while selected (the border colour while the pointer is over it); ringed while the bar has the focus.
- `split`: Two panes side by side (`.Vertical`: one over the other) with a divider between them, the leading one `at` of the way (`keep: .Ratio`, 0 to 1) or `at` points (`.Leading`: the leading pane's size, `.Trailing`: the trailing's).

## ui.controls

- `track`: A slider's or a progress bar's parts laid out: `thumb` at `fraction` (0 to 1) of the way along, `filled` from the start to the thumb's middle and `rest` from there to the end; each as tall as it is, centred down.

## ui.dnd

- `TestApp.drag_over`: The element `source` dragged over the centre of `to` and held there (`drop_held` lets go): for pictures of a drag under way. A failure when the pointer doesn't reach either centre (`TestApp.aim`).
- `View.reorderable`: On a list: its rows can be dragged to another place in it (and, carrying `kind` and their key, to other targets); a drop in the list fires `on_move(key, index)`, the index the row takes once moved.

## ui.fonts

- `Drawn`: How a style is drawn in a family: the face, its number (0 the regular, 1 the bold, 2 the italic, 3 the bold italic one), and what the face lacks (`strike`: struck twice for bold; `slant`: slanted).

## ui.list

- `grid`: Children in `columns` columns of equal width, `spacing` points apart both ways, left to right and then down; each row as high as its tallest child, each child at the top left of its cell. (Not virtual: every child is built; a long grid in a scroll view costs its length.)

## ui.local

- `local`: The view `build` makes of the slot `name`'s value, a `T` its element keeps: `initial` until a write through the binding changes it, and again once the element is gone (its key changed, its row scrolled away, it left the tree). `name` tells slots of one element's place apart.

## ui.markdown

- `markdown`: A Markdown page, scrolling, of which only the rows that show are built: links (and `[[wiki links]]`, their target as written) fire `on_link` with their target, a task box `on_tick` with its line's number (from 1).
- `Block`: A block: a heading (its level), a paragraph, a code block (its info string and lines), a quote, a list (ordered, its first number, its items), a rule, a table (its columns' alignment, -1 left, 0 centre, 1 right; its rows, the header first), raw HTML (its lines), a table of contents.

## ui.overlay

- `View.alert`: An alert at the window's centre while the binding is true: a title, a message, buttons in a row (none: an OK that closes it). Each button closes it after its action; Enter presses the default one, Escape the cancel one; the window behind is dimmed and takes no input.

## ui.palette

- `View.command_palette`: A command palette over the window while the binding is true: a field filtering `commands` by their titles, the one picked fired by Enter. The commands' shortcuts are active all along (as `.commands(list)`).
- `fuzzy_score`: How well `query` matches `text`: -1 when its letters aren't in `text` in order (ignoring case), else higher the better: a point a letter, more for letters together and at the start of a word, less the later the first one and the longer the text. An empty query matches everything with 0.

## ui.preview

- `Preview`: A preview: a model and its dependencies, erased (`run`, given the slots to start), and what it asks for itself: a theme, a size in points and a scale (0: the host's), and slots started in a state.

## ui.remote

- `RemoteApp.settle`: The jobs run and their messages applied until none runs and the inbox is empty, at most `timeout_ms`: whether that happened (a job that never ends, a file watcher's, never lets it; `wait_for` waits for what a test expects to see instead).
- `RemoteApp`: A program driven through its automation server (`launch`). Its fields are internal. Keep one and call its methods (`var app`): a copy reaches the same program, but each copy keeps its own place in the answers.

## ui.richtext

- `document_rows`: Rows of measured heights that are one document (internal: `markdown`'s page): a selection goes across its paragraphs, their positions the rows' and the paragraphs' numbers (`paragraph_at`), its text from `doc`, which knows the rows not built.
- `measured_rows`: `count` rows, each `build(i)`, scrolling vertically, of which only those that show (and a few more) are built and laid out; `estimate(i, w)` is a row's height at the width `w` until it has been measured, `key` names the rows (when it changes, the heights measured are forgotten).

## ui.test

- `TestApp.expect_picture`: The picture compared with the PNG at `path` (from the folder of the test's file): a failure when it differs or is missing, with `<path>.new.png` and `<path>.diff.png` written; accepted (written to `path`) with `MYLA_PIN_PICTURES=1`.
- `TestApp.announcements`: What was said to assistive technology so far, in order: `cx.announce`'s texts, and each live region's (`.live`) text that changed from one frame to the next (the tree rebuilt first, so a change just made is heard).
- `TestApp.pointer_drag`: The pointer pressed at `(x0, y0)` points, moved to `(x1, y1)` in `steps` steps and released there (with `n` presses: `n - 1` clicks before, a double click's drag for 2); shift held with `shift`.

## ui.textarea

- `text_editor`: An editor of many lines of the binding's text; `placeholder` shows while it is empty. Lines wrap at its width (`.wraps(false)` scrolls sideways instead); `.line_numbers()`, `.monospaced()`, `.read_only()`, `.keeps_indent(false)` and `.text_editor_style(f)` change it.

## ui.view

- `View.live`: A change of the view's text (its label and value, a container's texts inside) announced by a screen reader, politely (when it is done speaking) or at once (`.Assertive`): a status line, a count of items left, an error under a field. ARIA's `aria-live`.
- `View.accessibility_hidden`: The view and what is inside it left out of the semantic tree, but drawn and taking input as before: decoration a screen reader should pass over (an icon beside a text that says the same, a divider drawn with shapes). `hidden()` hides it from the eye too.
- `View.messages`: The catalogs of the messages of `domain` inside, by the tags asked for: a generated module's `catalog_for` (`.messages(msg.DOMAIN, msg.catalog_for)`). lib/ui's own domain, `ui`, has its catalogs; a program that gives others for it adds a locale lib/ui lacks.
- `View`: A view. `kind` and `mods` are what was built; `key`, `id`, `tap` and `priority` attributes; `eid` the element it was matched with (written by the framework; internal, as are all fields: use the functions and methods).

