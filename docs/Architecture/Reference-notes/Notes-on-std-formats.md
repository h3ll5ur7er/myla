# Notes on std formats

What [[Architecture/Reference-notes]] describes, for the pages named below.

[TOC]

## Regex

From [[Language/Standard-library/Regex]].

**std.regex**

- Regular expressions that match in linear time ([[MYLA-335]]), after RE2: the syntax is RE2's and Go's `regexp`'s, and a search takes time proportional to the length of the text, whatever the pattern. There are no backreferences and no lookaround, which no linear-time matcher can have.

**Functions and types**

- `searcher` and `all_slots` are the matcher's own steps (a search over the DFAs or the Pike VM; the groups' offsets of successive matches), public only because a method can't be private yet ([[MYLA-433]]); a program has no need of them.

**Bytes and UTF-8**

- Strings are bytes (D164), and so are patterns:
- Positions are byte offsets, and a match may start or end inside a character. Its `text` keeps the bytes, as `StringBuilder.append(s, start, end)` does, where a slice `s[a:b]` would stop with an error inside a well-formed character (D174).

### How it matches

The module is a folder ([[MYLA-2004]]): [[lib/std/regex/regex.my]] has everything public and chooses the engine; the parts are internal: `syntax` (the parser and the tree), `program` (the instructions), `dfa`, `pike`, and `cases` (the tests, which no program loads).

A pattern is parsed to a tree and compiled to a Thompson NFA, a program of byte tests, splits, jumps, saves and assertions (`x{2,5}` becomes `xx(x(x(x)?)?)?`, as Go expands it). Three engines run it:

- **The Pike VM** walks the text once with a list of threads in priority order, at most one per instruction, each with the positions of its groups. It finds the groups, and it is the whole search on a text of fewer than 96 bytes.
- **A forward DFA**, built lazily from the program with `.*?` in front: a state is the ordered list of threads of the Pike VM without their groups, plus the class of the byte read last (for `^`, `$` and `\b`), and its transitions are made the first time the text needs them. A match drops the threads after it, so it finds the end of the leftmost-first match. `is_match` stops at the first match it sees. An assertion is decided only on the next byte, when both sides are known; a state whose threads hold one keeps the instructions they were followed from instead, and its transition follows them again in one pass, as the Pike VM does at that position. Followed on from the assertion alone, a repetition around it (`(^|a)+`, `(\b|b)*`) could go round once more through instructions the Pike VM had already visited, and give the threads another order (MYLA-421).
- **A reverse DFA** of the reversed pattern runs back from that end and finds the start: the longest match backwards.

With both ends known, `find` is done; `captures` runs the Pike VM from the start only. The DFAs keep up to 2,000 states per search; past that the search goes on in the Pike VM. A pattern that starts with literal bytes skips to them before each search.

### Measured

Natively on the development container (4 cores of a Xeon at 2.3 GHz, shared), the best of five runs, measured by a program outside the suite (2026-11-07, `cc6687f`).

| Search | Time | Throughput |
| --- | ---: | ---: |
| A literal, `needle`, over 10 MB (at the end) | 7.4 ms | 1.35 GB/s |
| `\w+@\w+\.com` over 10 MB of words, `find_all` (29,706 matches) | 42 ms | 238 MB/s |
| The same with the Pike VM alone | 551 ms | 18 MB/s |
| `\w+@\w+\.org`, `is_match`, no match in 10 MB | 30 ms | 328 MB/s |
| The same with the Pike VM alone | 445 ms | 22 MB/s |
| 100 alternatives (`bob0@\|bob37@\|…`), `find_all` over 10 MB | 39 ms | 257 MB/s |

Compiling the 100 alternatives (867 bytes) takes 65 µs.

The pathological patterns, which a backtracking matcher takes exponential time on, in linear time:

| `a` × n, no match | `(a*)*b`, Pike VM | `(a*)*b`, DFA | `(a\|a)*b`, Pike VM | `(a\|a)*b`, DFA |
| --- | ---: | ---: | ---: | ---: |
| 10,000 | 1.1 ms | 39 µs | 1.4 ms | 39 µs |
| 100,000 | 11.7 ms | 381 µs | 13.7 ms | 368 µs |
| 1,000,000 | 115 ms | 3.7 ms | 110 ms | 3.7 ms |

### Tests

The module's cases (`myla test lib/std/regex/cases.my`, interpreted and `--native`) are:

- RE2's `re2-search.txt`, as Go's `regexp/testdata` carries it: its leftmost-first column, 1,660 cases of pattern, text and the spans of every group. Left out are the patterns with `\p`, `\Q` or `\C` (which Go doesn't have) and the cases with text outside ASCII, where Go's characters and these bytes differ.
- About 160 cases of the rest of the syntax (POSIX classes, flags, lazy and counted repetitions, named groups, anchors), with the results Go's `regexp` gave, and cases on bytes, which Go can't give.
- Every one of them is also searched by the DFAs and the Pike VM alone, which must agree: the groups, and the whole match as `find` searches it.
- Cases on texts of 96 bytes and more, searched as a caller searches them (the DFAs first): `find`, `captures`, `is_match`, `find_all` and the Pike VM alone must agree, and Go gave the results. Among them the assertions inside a repetition of MYLA-421.
- Errors with their positions, `find_all`'s empty matches, replacements, `split`, and the pathological patterns on 10,000 bytes.

The burn test `tests/burn/test_regex.py` is a differential job against Go's `regexp` and Python's `re` (MYLA-421): random patterns of the whole syntax, nested three deep, on texts mostly of 96 bytes and more; `is_match`, `find`, `find_all` and `captures` must give the oracle's answers. Go checks all of it and skips when `go` isn't installed; Python's `re`, which backtracks, checks the patterns where no repetition can match empty. 40,000 cases against Go natively, 10,000 against Python, and a few hundred interpreted.

## Bytes

From [[Language/Standard-library/Bytes]].

**std.bytes**

- Strings and bytes ([[MYLA-329]]), and binary data ([[MYLA-957]]). A `str` is bytes (D164), so a string becomes a `[uint8]` and back as its bytes are, whatever they are. UTF-8 is checked and built here, where it matters: `is_utf8`, `utf8_error`, `encode_char` and `decode_char`. The [second half](#binary-data) reads and writes binary formats: integers and floats of either byte order ([ByteReader](#bytereader), [ByteWriter](#bytewriter)) and bit streams of either bit order ([bit readers](#bit-readers), [bit writers](#bit-writers)), for the image codecs, fonts and anything else with a file format.
- UTF-8 is what the Unicode Standard's table 3-7 calls well-formed: the shortest form of each character, no surrogates (U+D800 to U+DFFF), nothing past U+10FFFF. So `[192u8, 128u8]`, an overlong NUL, isn't UTF-8, and neither is `[237u8, 160u8, 128u8]`, the surrogate U+D800. A sequence cut short is wrong at its first byte: `utf8_error([104u8, 226u8, 130u8])` is `Some(1)`.
- `from_str` and `to_str` are one allocation and one copy each, on every target and in the interpreter: the primitives `__str_to_bytes` and `__bytes_to_str` ([[MYLA-369]]), which a library module calls (a program's call is the primitive warning, D100). Natively on x86-64 each converts 50 MB in 25 to 26 ms, about 2 GB a second, where `to_str` through a `StringBuilder` a byte at a time took 180 to 209 ms and `from_str` a push a byte 123 to 156 ms; interpreted, 2 MB in 0.07 and 0.12 s, where they took 9.5 and 12 s (2026-11-09).

**ByteWriter**

- `w.put_f32_be(v: float32)`, `put_f32_le`, `put_f64_be(v: float64)`, `put_f64_le`: The IEEE 754 bits; a NaN is written as the quiet NaN (D128)

### In a hot loop

Every read is a call: the compiler doesn't inline a function of another module, and keeps a struct's fields in memory rather than registers. In a decoder's innermost loop that costs about twice the time of the same loop with its bit buffer in local variables ([Speed](#speed)). The bit readers' fields are their documented state, so a loop that needs the speed can copy `acc`, `n` and `next` into locals, load `data[next]` itself, and store them back after the loop:

- `MsbBitReader`: the next bit to read is bit `n - 1` of `acc` (`n` is at most 63); a byte goes in at the bottom, `acc = (acc << 8) | byte`, `n += 8`, `next += 1`; a read of `k` bits is `n -= k`, then `(acc >> n) & mask`. With `jpeg_reader`, leave loading to `refill()`: the fields `end` (where the data ends), `extra` (bytes of stuffing before it), `mark` and `mark_pos` are the methods' business.
- `LsbBitReader`: the next bit is bit 0 of `acc`, and its bits from `n` up are zeros; a byte goes in at the top, `acc |= byte << n`, `n += 8`, `next += 1`; a read is `acc & mask`, then `acc >>= k`, `n -= k`.

Using the fields without locals, with a call of `refill()` only when they run low, gains about 15 %. Checking `has(n)` before a run of `ByteReader` reads gains nothing, as each read checks anyway; the `Option` itself costs nothing measurable.

### Speed

`benchmarks/bytes_std.my`, natively on x86-64, the best of five runs over 100 MiB (104,857,600 bytes, 64,527,753 codes of 13 bits) of pseudo-random bytes, on a machine shared with other work (2026-11-24). Each library loop is beside the same loop written by hand, its state in local variables:

| What | Library | By hand | Ratio |
| --- | --- | --- | --- |
| The data as `u32_be`s, `while let Some(v) = r.u32_be()` | 136 ms, 770 MB/s | 78 ms, 1340 MB/s | 1.7 |
| The same, `while r.has(4)` first | 181 ms | | 2.3 |
| 13-bit codes, MSB first, `bits(13)` | 405 ms, 159 M codes/s | 153 ms | 2.6 |
| 13-bit codes, LSB first, `bits(13)` | 483 ms, 134 M codes/s | 216 ms | 2.2 |
| The same with the reader's fields in the loop, `refill()` when low | 411 ms | | 1.9 |
| A Huffman step: `peek(16)`, then `skip_bits` of 1 to 16 bits | 1090 ms | | |
| 13-bit codes written, MSB first, `put_bits` | 508 ms | 298 ms | 1.7 |

So the task's aim, within 20 % of the hand-written loop, isn't reached: the readers take 1.7 to 2.6 times as long. The time goes to the shape, not to the checks: the same reader declared in the benchmark's own module is as slow, so is a `bits` without the `Option` (-1 past the end), and the fields used inline still take 1.9 times as long. Each read is a call that loads and stores the buffer through a pointer, where the hand-written loop keeps it in registers. Inlining across modules, or keeping a struct's fields in registers through a loop, is compiler work that would help every library type, not this one alone. Until then a codec whose bit reading dominates (JPEG's Huffman decoding, inflate) can keep the buffer in locals as [In a hot loop](#in-a-hot-loop) says; header parsing, chunk walking and table reading don't need to.

### Tests

The module's 183 cases pass interpreted, natively (where they run checked) and on wasm32 under Node: `#test` cases on every method with values to compare, and test functions for each bit reader against a bit-by-bit reference (reads of every width from 0 to 32, skips and alignments, from a start inside the data, in both orders), the writers round-tripping through the readers (400 values of random widths, in both orders and JPEG's), every integer and float type both ways, the position after reads that don't fit, and JPEG's stuffing, fill bytes, markers and restarts. A fuzz test runs 300 random sequences of every operation, with invalid widths and starts among them, on random bytes rich in 0xFF, 0x00 and markers, against a byte-at-a-time reference of the segment; natively, 200,000 such sequences (12 million operations) pass, built plain and `--checked`.

## Encoding

From [[Language/Standard-library/Encoding]].

**std.encoding**

- Bytes as hex and Base64 text, and back ([[MYLA-329]]), after RFC 4648. The bytes are a `[uint8]`; [[Language/Standard-library/Bytes]] turns a string into one and back.

**Errors**

- `EncodingError` derives `Eq`. A bad byte is reported before a bad length: `hex_decode("6x6")` is `BadChar(1)`. `e.message()` says it in words with the position, `not a digit of the alphabet at byte 1`, and `f"{e}"` writes the same (D168, [[MYLA-425]]).

### Speed

On x86-64, best of three runs on 100 MB of random bytes (2026-11-07, `5068dfb`): `base64_encode` takes 0.55 s (180 MB a second), `base64_decode` of its 133 MB of text 0.45 s (220 MB of bytes a second), `hex_encode` 0.61 s (160 MB a second) and `hex_decode` of its 200 MB of text 0.73 s (140 MB of bytes a second). The decoders look each digit up in a table, which is more than twice as fast as comparing ranges. The encoders spend most of their time in `StringBuilder.append_byte`, about 3 ns a byte.

## Json

From [[Language/Standard-library/Json]].

**std.data.json**

- JSON values, parsing and writing ([[MYLA-79]]), following Python's `json` module: the burn tests compare them on thousands of random and broken texts.
- `parse(text: str) -> Result<Json, JsonError>`: One value, with whitespace around it allowed. A number of any length reads in time linear in its length: past 800 significant digits the rest only count as whether one isn't 0, which rounds to the same float64 ([[MYLA-795]]; a number of 64,000 digits took 11 s, now under 1 ms, 2026-11-18 at e659342)
- Like Python, `parse` reads `NaN`, `Infinity` and `-Infinity`; unlike Python, `to_string` and `pretty` write them as `null`, as JavaScript's `JSON.stringify` does, since a text with them isn't JSON and most readers refuse it (Python writes them, Go's `encoding/json` fails; [[MYLA-424]]). Unlike Python, a `\u` escape of a lone surrogate is an error, since a Myla string holds UTF-8, and nesting is limited to 200 levels (what every implementation's stack takes: the interpreters run the parser's recursion on their own).

**Building, reading and printing values**

- The constructors, the getters, paths and the pretty printer came with [[MYLA-332]].

**Typed values**

- `#derive(Json)` on a struct or an enum writes its `impl ToJson` and `impl FromJson` ([[MYLA-385]], D172); `json.encode(v)` and `json.decode<T>(text)` go through them.
- `trait FromJson { fun from_json(j: Json) -> Result<Self, JsonError> }`: A value read from its JSON form, a function without `self` (D172): `Point.from_json(j)`, or `T.from_json(j)` under `T: FromJson`
- `decode<T: FromJson>(text: str) -> Result<T, JsonError>`: `parse`, then `T.from_json`. The type comes from explicit type arguments, `json.decode<Point>(text)`, or from where the result goes (`let p: Result<Point, JsonError> = json.decode(text)`, D169). Unlike `parse`, it refuses an integer beyond `int64`, below 2^64 in size, that a float64 doesn't hold exactly: `1:8: 9223372036854775809 can't be read exactly: beyond int64's range a number is a float64` (`OutOfRange`, at its line and column; D184)
- **Fields and payloads** must be `ToJson` and `FromJson` themselves, or the derive names the one that isn't: `cannot derive Json for struct 'Edge': field 'ends' has type '(int32, int32)', which isn't ToJson and FromJson (a tuple has no JSON form: make it a struct)`. A recursive type works (`struct Tree { kids: [Tree] }`). A type that derives `Json` can't also write either impl. A generic type derives it too ([[MYLA-379]]): `#derive(Json) struct Page<T> { items: [T], next: Option<str> }` gives `impl<T: ToJson> ToJson for Page<T>` and `impl<T: FromJson> FromJson for Page<T>`, so `json.decode<Page<Point>>(text)` works and `json.encode` of a `Page<Pos>` whose `Pos` has no JSON form is `type 'Page<Pos>' does not satisfy the bound 'T: ToJson' required by 'encode': 'Pos' isn't ToJson`. A program that derives it imports `std.data.json` (`cannot derive Json for 'P': std.data.json isn't imported (write 'import std.data.json as json')`).
- `uint64`: a number; above `int64`'s range the nearest float, `1.8446744073709552e+19`: the same, or a whole `Float` below 2^64. Above 2^63 only a value a float64 holds (a multiple of 2048) comes back as itself: `decode` refuses an integer in the text that would lose its low bits, and the largest values, whose float is 2^64, are out of range; but `encode` of `9223372036854775809` writes the float `9.223372036854776e+18`, which reads back as `9223372036854775808` ([[MYLA-424]])
- `float64`, `float32`: a number; NaN and the infinities `null`: a `Float` or an `Int`; `null` is NaN, so a NaN reads back and an infinity comes back as NaN ([[MYLA-851]], as a vector's component, D291); a finite number beyond `float32`'s range `OutOfRange`. A `float32` is written in its shortest form, `0.1` and not `0.10000000149011612`
- The impls of the built-in types are trait impls in `std.data.json` itself, not methods of the implicit modules (D164): only a program that imports `std.data.json`, directly or through another module, has them, and a program that doesn't pays nothing for them. They add about 5 ms to the check of every program that imports it (a hello world: 65 ms before, 71 ms after with the embedded library).

**YAML and TOML**

- [[Language/Standard-library/Toml]] has a derive of its own, `#derive(Toml)` ([[MYLA-407]], [[Language/Standard-library/Toml#your-own-types]]), which maps structs and enums as this one does; a type may derive both, `#derive(Json, Toml)`.

## Toml

From [[Language/Standard-library/Toml]].

**std.data.toml**

- TOML 1.0 documents, read and written ([[MYLA-89]], [[MYLA-402]], [[MYLA-407]]), and typed values through `#derive(Toml)`: strings (basic, literal and both multi-line kinds), integers in decimal, hexadecimal, octal and binary, floats (with `inf` and `nan`), booleans, offset and local date-times, local dates and times, arrays of any values, inline tables, dotted keys, tables and arrays of tables. Until [[MYLA-407]] it read D73's subset of `myla.toml`; the project tool now gets all of TOML and refuses what a manifest has no use for itself ([[Architecture/Project-tool]]). The burn tests compare it with Python's `tomllib` on thousands of random and broken documents and run the toml-test suite: every valid TOML 1.0 file read and written back, every invalid one refused.
- `struct TomlError { kind: TomlErrorKind, msg: str, line: int32, col: int32, path: str }`: A text that isn't TOML is a `Syntax` error with its line and column (counting from 1, the column in characters) and no path; a value that doesn't fit its type (`decode`) has its path, `$.servers[2].ip`, and a line and column of 0. `message()` and `{e}` (`2:1: 'a' is defined twice`, `$.port: 70000 is out of range for uint16`), as D168 asks
- `parse_doc(text: str) -> Result<TomlDoc, TomlError>`: The document's table (`root`) with where each key path was defined, so a program that checks a document can point at what is wrong ([[MYLA-93]])

**Reading**

- **Strings** are UTF-8 (the whole text must be: `invalid UTF-8`). Basic strings take the escapes `\b \t \n \f \r \" \\ \uXXXX \UXXXXXXXX` (a Unicode scalar value); literal strings none. In the multi-line kinds (`"""`, `'''`) a line break right after the opening quotes is left out, a line break is `"\n"` whether the text has `\n` or `\r\n`, one or two quotes may stand before the closing three, and in a basic one a `\` at the end of a line leaves out the white space and line breaks after it. Control characters other than tab are errors, but for line breaks in the multi-line kinds. A one-line string that a line break ends, `\n` or `\r\n` alike, is `unterminated string` ([[MYLA-934]]; a `\r` alone is a control character).
- **Nesting** is limited to 100 levels of tables and arrays, the document's own table not counted: each table a header or a dotted key goes through, an array of tables (its array and its element), each array and each inline table. A container past them is the syntax error `tables and arrays nested too deeply (more than 100 levels)` at that container, as std.data.json (200) and std.data.yaml (100) limit theirs: the parser recurses a level at a time, and the interpreters run it on their own stack. Without the limit 80 KB of nested inline tables took 28 s and 3 GB (2026-11-11, `b4512cf`) and 10^5 `[` overflowed the stack ([[MYLA-424]]); a document reads in time linear in its length.

**Typed values**

- `#derive(Toml)` on a struct or an enum writes its `impl ToToml` and `impl FromToml` ([[MYLA-407]]), as `#derive(Json)` writes std.data.json's (D176, after D172 and [[MYLA-385]]): source the checker writes and checks with the program. `toml.encode(v)` and `toml.decode<T>(text)` go through them.
- `trait FromToml { fun from_toml(t: Toml) -> Result<Self, TomlError> }`: A value read from its TOML form, a function without `self` (D172): `Point.from_toml(t)`, or `T.from_toml(t)` under `T: FromToml`
- `decode<T: FromToml>(text: str) -> Result<T, TomlError>`: `parse`, then `T.from_toml`. The type comes from explicit type arguments, `toml.decode<Config>(text)`, or from where the result goes (D169)
- **Fields and payloads** must be `ToToml` and `FromToml` themselves (`(a tuple has no TOML form: make it a struct)`, `(a map is a table only with 'str' keys)`). A recursive type works; a generic type derives it bounded per parameter, as [[MYLA-379]] does for `Eq`, `Hash` and `Json`: `#derive(Toml) struct Page<T> { items: [T] }` gives `impl<T: ToToml> ToToml for Page<T>` and `impl<T: FromToml> FromToml for Page<T>`. A type that derives `Toml` can't also write either impl; a program that derives it imports `std.data.toml` (`cannot derive Toml for 'P': std.data.toml isn't imported (write 'import std.data.toml as toml')`); `toml.decode<Point>` of a type without the impls names the derive in its help. A type may derive both formats, `#derive(Json, Toml)`.
- The impls of the built-in types are trait impls in `std.data.toml` itself, as std.data.json's are (D164): only a program that imports `std.data.toml` has them.

### Tests

[[tests/burn/test_toml.py]] generates TOML 1.0 documents from a seed, every construct above with random spacing, comments and CRLF, and broken ones (a character deleted, inserted or doubled, the text cut short): `parse` must refuse what `tomllib` refuses and read the rest as `tomllib` does, keys in order (3000 documents, 4000 broken ones, natively; 60 interpreted), and what `to_string` writes must read back, with `parse` and `tomllib`, as the original. It also writes 2000 random values (arrays of tables, floats, dates among them) and reads them with `tomllib`. The [toml-test](https://github.com/toml-lang/toml-test) suite's TOML 1.0 files are in [[tests/burn/data/toml_test_1.0.json]] (MIT, its commit named there; `python3 -m tests.burn.test_toml --vendor <checkout>` makes the file again, `MYLA_TOML_TEST=<checkout>` runs a checkout instead): all 208 valid files read as their JSON says and written back, all 509 invalid ones refused (2026-11-09). `lib/std/data/toml.my`'s `#test` cases cover each construct and error, interpreted, natively and on aarch64.

## Yaml

From [[Language/Standard-library/Yaml]].

**std.data.yaml**

- The safe subset of YAML 1.2 ([[MYLA-349]]): block and flow mappings and sequences, plain and quoted scalars, literal and folded block scalars, comments. What the subset leaves out (anchors, aliases, tags, directives, a second document) is an error that names it, never a silent misreading. Values are a `Yaml` enum shaped like `std.data.json`'s `Json`, and convert to and from it.

**The core schema**

- `0o[0-7]+`, `0x[0-9a-fA-F]+`: `Int`; outside int64, where a float would hold a mask only roughly, `parse` refuses it as a value with `OutOfRange` (D184, [[MYLA-550]]; a key is its text, and `resolve` alone gives the nearest `Float`)
- YAML 1.1, which many parsers still follow (PyYAML among them), reads some of these differently. Here `yes`, `no`, `on`, `off`, `y` and `n` are strings, not booleans; `012` is twelve, not octal ten (YAML 1.2 writes `0o12`); `0b101`, `1_000` and `1:20` (sexagesimal) are strings; `<<` is a plain key, not a merge. `to_string` quotes every string 1.1 would take for something else, so its text means the same to both ([[MYLA-424]]): its booleans (`y`, `yes`, `on`, `off`, in their cases), its integers in base 2 (`0b101`), base 8 (`017`), with `_` (`1_000`) and in base 60 (`1:30`), its floats with `_` or in base 60 (`1:30.5`), its timestamps (`2001-12-14`, `2001-12-14 21:59:43.10 -5`), and the merge and value keys `<<` and `=`. It errs towards quoting: a few strings 1.1 reads as strings too (`09`, an exponent without a sign) are quoted.

**Writing**

- `to_string(v)` writes a map's entries as `key: value` lines and a list's items as `- item` lines, a nested collection on the lines below its key indented two more spaces, a map or list inside a list in the compact form (`- key: v`), and an empty map or list as `{}` or `[]`. A string is plain when it reads back as the same string: not empty, no leading or trailing space, no indicator first, no `: ` or ` #`, no control character, and not one that would resolve to another type (`"123"`, `"true"`, `"null"`) or that YAML 1.1 reads as something else (`"no"`, `"1_000"`, `"2001-12-14"`). Any other string is double-quoted, with escapes for `"`, `\`, control characters, C1 controls, U+2028, U+2029 and U+FEFF. Floats are written in their shortest form, and as `.inf`, `-.inf` and `.nan`.

### Tests

The module's cases run interpreted, natively, on aarch64 and on wasm32. `tests/burn/test_yaml.py` runs the 402 cases of the YAML test suite's data release `data-2022-01-17` (it clones the release once, or reads `$MYLA_YAML_TEST_SUITE`), taking what each case means from its parse events:

- 198 cases in the subset give the value the events describe, with the core schema, and written by `to_string` read back the same.
- 98 cases that use a left-out feature are refused with the error that names one of their features, 11 with an explicit key (which the events don't show) with `ExplicitKey`, and 1 that repeats a key with `DuplicateKey`.
- The 94 texts that aren't YAML are all refused.
- 4,000 of the suite's texts with a character deleted, inserted or doubled, or cut short, are read or refused without a crash, and what is read is written back the same.
- 6,000 strings made of the pieces of YAML 1.1's numbers, booleans, timestamps and keys are written by `to_string`, as an item and as a key, and PyYAML (a YAML 1.1 reader) reads every one back as the same string (skipped without PyYAML; 56 were misread when only the booleans were quoted).

A float read is converted with `to_json` as any other, and `std.data.json` writes NaN and the infinities as `null`.

### Speed

Natively, `parse` reads a 10 MB document of 18,217 records (block maps and lists, flow collections, quoted, plain and block scalars, comments) at 23 MB/s, best of five runs; `std.data.json` parses the same values as JSON at 30 MB/s, and PyYAML's pure-Python `SafeLoader` the YAML at 0.4 MB/s. `to_string` writes it at 11 MB/s, two thirds of that time in `std.num`'s `format_float`.

## Xml

From [[Language/Standard-library/Xml]].

**std.data.xml**

The module is a folder ([[MYLA-2004]]): [[lib/std/data/xml/xml.my]] only passes on what is public; the parts are internal: `tree` (the errors and the tree), `parse` (a text to a tree), `reader` (the pull reader), `stream` (the reader over a stream), `text` (characters and names), `write` and `cases` (the tests of the whole, which no program loads).

- A non-validating XML 1.0 parser, to a tree and as a pull reader, and a writer ([[MYLA-348]]). It checks that a document is well-formed; it reads no DTD and knows no namespaces.

**What it reads**

- **Encodings.** The text is UTF-8, with or without a byte order mark. A declaration may name UTF-8, US-ASCII or ISO-8859-1 (also `latin1`), which is converted to UTF-8 first; any other, or a text in UTF-16, is `UnsupportedEncoding`. Strings are bytes (D164), so the names, text and values the parser gives are UTF-8 bytes.

**The pull reader**

- `stream_reader(r)` is an `XmlStreamReader<R>` over a stream `r` (`std.io`'s `Read`, such as a `File` or a decompressing `std.compress` reader), with the same `read_event` and the same iterator. It reads chunks of 64 KiB, and more while one event needs more. An event a read cut is read again once the bytes after it may end it (a `>` outside an attribute's quotes, a comment's `-->`, a CDATA section's `]]>`, a processing instruction's `?>`, a DOCTYPE's `>` outside its literals and its internal subset, a reference's `;`), or once they at least match what was held back, however few bytes a read gives (a pipe, a socket): so an event whole in the bytes read is given before the reader reads again, which on a pipe whose sender waits for an answer could block, and a long event costs a few passes, not one a read ([[MYLA-460]]: a 1 MB attribute over 16-byte reads takes 21 ms natively, 49 s before). A text may come as several `Text` events, split where a chunk ended: all of it the bytes read hold is given but for what the next bytes may change, a reference without its `;`, a `]` or `]]` at their end (which may start a `]]>`), a CR there (which may start a CRLF) and a character they cut ([[MYLA-797]]: `<log>value [1]\n` gave `value [1` until the next read, and a read that cut the `ö` of `Gruesse aus Köln<m/>` held back the text and `<m/>` until the read after the rest). An error is given once the stream has ended, at its place in the document (the rest of the stream is read first, as more bytes might have completed what stood at the end of a chunk). A failure of the stream itself is an error of kind `Io`, and `r.io_error() -> Option<IoError>` gives the cause. The reader keeps what it read before the failure, so `read_event` may be called again, and goes on where it stopped: after a read that would block, say ([[MYLA-857]]: it lost the bytes of the reads before a failed one in the same pass).
- `XmlReader`'s `begin`, `start_tag`, `attr_value`, `end_tag`, `close`, `scan_comment`, `scan_pi`, `pi`, `scan_until`, `special_char` and `name_error`, and `XmlStreamReader`'s `fill`, are the readers' own steps, which `read_event` takes, public only because a method can't be private yet ([[MYLA-433]]); a program has no need of them.

**Writing**

- Nesting has no limit in the module: the reader, the tree builder and the writer loop over stacks, not recursions. A document nested a million levels deep is read and written back on x86-64, on aarch64 and on wasm32: the runtime releases such a tree in a bounded stack on every target ([[MYLA-389]]).

**Errors**

- `XmlError { kind: XmlErrorKind, line: int, col: int }` says what is wrong and where (D168): line and column count from 1, the column in characters, as `std.data.json`'s and `std.data.csv`'s errors do; a line ends at LF, CRLF or a lone CR. `e.message()` says it in words, and its `Format` impl writes `line:col: message`, as in the example.

### Tests

The module's 118 cases cover parsing and every kind of error with its position, the tree's methods, the writer and the escapes, and test functions for the pull reader and its iterator, whole documents, ISO-8859-1, bytes that aren't UTF-8, round trips through `to_string` and `pretty`, the stream reader over streams that give 1 to 64 bytes a read (every event as the text reader gives it), a 250,000-byte attribute over reads of 1 to 16 bytes, events given before a stream that fails after them (each kind of markup, cut in pieces of 1 to 64 bytes), every event the bytes read hold given before a failure and nothing lost to it (`stream_every_cut`: seven documents of every kind of event, each cut in two at every byte and in pieces of every size, a failure after each part, against what the text reader gives of the bytes so far), a bound on the reader's work, the bytes it lexes again, over reads of 1 to 16 bytes, which the machine's load doesn't change (`stream_work_is_linear`: below four times the document for a long event of each kind), a failing stream, nesting and a tag of 41 attributes. They pass interpreted, natively, on aarch64 under qemu and on wasm32 under Node.

### Speed

Natively on x86-64, over a document of 10 MB (36,072 records of an element with three attributes, a title, an empty element with two attributes, a note of a few dozen words with references and non-ASCII letters, and a comment; 613,228 events), against Python 3.13's `xml.etree.ElementTree` (expat, in C). The best of five runs, and of three such sessions on a machine shared with other work, where the runs varied by about a tenth:

| What | Time | Speed |
| --- | --- | --- |
| `parse` (the tree) | 152 ms | 66 MB/s |
| `reader`, every event read | 130 ms | 77 MB/s |
| `stream_reader` over a `File`, every event read | 183 ms | 55 MB/s |
| Python `ElementTree.fromstring` | 271 ms | 37 MB/s |
| Python `XMLPullParser`, start and end events | 404 ms | 25 MB/s |

Most of the time goes to the values an event is made of (a string per name, text and value, a list of attributes), not to scanning: a loop over the bytes alone takes 14 ms. The stream reader copies each chunk once more, into the bytes not yet read.

## Ini

From [[Language/Standard-library/Ini]].

**std.data.ini**

- INI files, read and written ([[MYLA-332]]). The module imports nothing.

**The dialect**

- Lines end at LF or CRLF. Keys before the first header belong to the section "". Names are case-sensitive. A value is taken as written: no quotes are removed, there are no escapes, and a `;` or `#` after a value is part of it (`color = #fff`). A section given twice is one section; a key given twice keeps its first place and its last value. Sections and keys keep the order they came in, since maps keep insertion order (D105).

**Reading and changing**

- `IniError { kind: IniErrorKind, line: int }` names what is wrong and the line, counted from 1 (D168). `e.message()` is what is wrong, `a line without '=' or ':'`, and its `Format` impl writes the line before it, `3: a line without '=' or ':'`. Any text gives a document or an error: a header of any bytes, `[é` too, is `BadSection`, not a runtime error ([[MYLA-420]], the review's H9).

## Csv

From [[Language/Standard-library/Csv]].

**std.data.csv**

- Comma-separated values, read and written after RFC 4180 ([[MYLA-332]]). `parse` and its kin read a text in memory, `stream_reader` the records of a stream one at a time ([[#Reading a stream]]). The module imports `std.io`'s `Read` and `std.ioerror`'s `IoError` (which `std.fs` re-exports).

**Reading a stream**

- `stream_reader(r)` reads the records of any stream `r: R` with `R: Read` (`std.io`, [[MYLA-338]]: a `File`, the standard input's `FdStream`, a `MemoryStream`, a decompressor), one at a time and without reading the stream whole: it holds the record it reads and a chunk of the stream (64 KiB at first, doubled while one record needs more). It is an `Iterator` of `Result<[str], CsvError>`.
- `fill` and `take_more`, methods of `CsvStreamReader`, are the reader's own steps (the next chunk read; the bytes a waiting record gathered handed to the reader), public only because a method can't be private yet ([[MYLA-433]]); a program has no need of them.
- A record is given once its line end is in, without another read first: a stream of lines that come one at a time (a socket, a terminal) gets each record when its line comes. A record that reaches the end of the bytes read so far waits: the reads after it are scanned, each byte once, for the end of the record (a line end outside quotes, or a byte that is an error) and kept aside, and then the record is read again, once ([[MYLA-420]], the review's M17). Before, it was read again after each read, so a long record over short reads took quadratic time: natively, a quoted field of 200,000 bytes over reads of 16 bytes took 1,860 ms, and takes 2 ms now (25,000 bytes: 24 ms, now 7). A line number past 2,147,483,647 stays there (D184). A header row is the first record; map the rest by it as `parse_records` does, if you want maps.
- Natively it reads a 50 MB file (359,208 records of nine fields, random ones written by Python's `csv.writer`, about a quarter of the fields quoted) at 93 MB/s in 8.6 MB of memory, where `fs.read_to_string` and `parse` take 97 MB/s and 240 MB (the best of five runs each; peak resident memory). The waiting records didn't change that: another 50 MB file (427,723 records) took 786 to 943 ms with them and 809 to 828 ms before, on a busier machine (2026-11-10).

**Errors**

- `CsvError { kind: CsvErrorKind, line: int, col: int }` says what is wrong and where (D168): line and column count from 1, the column in characters, as `std.data.json`'s errors do. `e.message()` says it in words ([[MYLA-405]]), and its `Format` impl writes `line:col: message`, as in the example.

### Speed

Natively, `parse` reads a 50 MB file of 673,133 records of nine fields (a fifth of them quoted, some with doubled quotes or line ends) at 96 MB/s, best of five runs; Python 3.13's `csv.reader` takes the same text at 42 MB/s.

## Url

From [[Language/Standard-library/Url]].

**std.url**

- Percent-encoding, query strings and URLs ([[MYLA-329]]), after RFC 3986.

**URLs**

- `parse(s: str) -> Result<Url, UrlError>` splits a URI reference (RFC 3986's `URI-reference`) into its parts and checks each against the RFC's grammar. It changes nothing: a part stays percent-encoded and in the case it was written in. A relative reference such as `../g?y` parses too, with the scheme "". `Url.to_str()` puts the parts back together; it gives back the text that was parsed, but for an empty port (`http://h:/`), which `parse` reads as none. A port with a leading zero (`http://h:080/`) is `BadPort`: the RFC's grammar allows it, but the port is kept as a number, and `to_str` couldn't give the zero back ([[MYLA-422]]).

**Errors**

- The position is a byte index in the text: `parse("http://exa mple.com/")` is `Err(UrlError.BadChar(10))`. `e.message()` says it in words with the position, `a byte not allowed there at byte 10`, and `f"{e}"` writes the same (D168, [[MYLA-425]]). `UrlError` derives `Eq`, and `Url` derives `Eq` and `Hash` ([[MYLA-488]]), so a URL compares and is a map key: field by field, and parsing lower-cases nothing, so `HTTP://a/` and `http://a/` differ.

## Uuid

From [[Language/Standard-library/Uuid]].

**std.uuid**

- UUIDs of RFC 9562 ([[MYLA-337]]): version 4, random, and version 7, a Unix time in milliseconds and random bits, read and written in the canonical 8-4-4-4-12 form. `uuid.v4()` and `uuid.v7()` take their random bits from the system and v7's time from the wall clock; a `Generator` takes them from an `Rng` of [[Language/Standard-library/Random]] and v7's time from its caller, so that a seeded one makes the same UUIDs on every run. The module imports `std.random` and `std.time`.
- A `Uuid` is a struct of two `uint64`s, `hi` (the first eight bytes, most significant first) and `lo` (the last eight), with `#derive(Eq, Hash)`: a map key or a `Set` element. A `UuidError` is a bare enum (D168) with `message()` and `Format`: `Length(n)`, a text of `n` bytes, not 36; `Syntax(at)`, no hex digit or no hyphen at the byte `at`; `ByteLength(n)`, a list of `n` bytes, not 16.

### How it works

Both versions put the version in the four bits after the 48th (the third group's first hex digit) and the variant of RFC 9562, the bits `10`, at the top of the fourth group. A v4 UUID's other 122 bits are random. A v7 UUID has the Unix time in milliseconds in its first 48 bits, then the version, 12 random bits, the variant and 62 random bits (RFC 9562's layout without its optional counter). A UUID of a later millisecond sorts after one of an earlier, as bytes, as text and with `cmp`, which keeps database indexes in order; two of the same millisecond are in a random order.

`uuid.v4()` reads 16 bytes of the system's entropy for every UUID, as Python's `uuid4` does, rather than drawing from a generator, so that a UUID can't be worked out from others. A `Generator`'s UUIDs come from xoshiro256**, which is fine for identifiers but not for secrets.

The tests pin RFC 9562's examples (A.3 for version 4, `919108f7-52d1-4320-9bac-f847db4148a8`; A.6 for version 7, `017f22e2-79b0-7cc3-98c4-dc0c0c07398f`), the UUIDs of `generator(random.seeded(1))` checked with Python's `uuid` module, `parse`'s errors, and that UUIDs of the system and of the clock have their version, variant and time and read back from their text and bytes.

### Speed

Measured natively on x86-64, best of five runs: a million `g.v4().to_str()` take 220 ms (2026-11-08, `a1e0269`).

## I18n

From [[Language/Standard-library/I18n]].

**std.i18n**

The module is a folder ([[MYLA-2004]]): [[lib/std/i18n/i18n.my]] only passes on what is public; the parts are internal: `plural` (categories and rules), `tags` (locale tags, the system's locales), `format` (a locale's data; numbers, dates, lists), `syntax` (messages, the catalogs' language), `catalog` (and the pseudo-locale), `checks` (what `myla i18n check` finds) and `cases` (the tests of the whole, which no program loads).

- Messages as values, catalogs in a strict subset of Fluent's syntax, CLDR's plural rules, locale tags and formatting by a locale's data: what a program needs to speak more than one language, a command-line tool as much as a window ([[Project/Proposals/Internationalization]], D480 to D488; [[MYLA-1631]], [[MYLA-1633]], [[MYLA-1638]]). A program's messages are usually made by the module `myla i18n gen` writes from its catalogs ([[Architecture/Project-tool#message-catalogs-myla-i18n]], the walk-through in [[Tutorial/Translating-a-program]]); this page is the library under it. The data of each locale is a module of its own, `std.locale.en_gb` and its siblings ([[Language/Standard-library/Locale]]), so a program carries only the locales it ships. The module imports `std.num`, `std.time` and `std.process`; a program that doesn't import it pays nothing.

**Messages and catalogs**

- A `Message` is a struct of a `domain` (whose catalogs it belongs to: a program's, a library's), a `key` (`files_deleted`, or `search.placeholder` for an attribute) and `args`, a list of `(name, Arg)`; `Arg` is `Int(int64)`, `Float(float)`, `Str(str)` or `Time(int64)` (Unix seconds of the date and time to show, a `Zoned`'s `local` for a place's). Both derive `Eq` and `Hash`: a message can be kept in a model, compared and used as a map key, and becomes text only where it is shown (D480).

**The catalog syntax**

- Catalogs are files `locales/<tag>.ftl` in a strict subset of Fluent's syntax 1.0 (D481), so translators' tools read them:
- Refused, each with an error that says what to write instead: term parameters and term attributes (`-brand.gender`) as selectors, functions other than `NUMBER` and `DATETIME`, a placeable directly inside another (`{ { … } }`), selects on a message, a term or a literal, and Fluent's bidi isolation marks, which the runtime never inserts. Fluent's runtime errors as fallbacks are replaced by the check (D482).

**The check**

- What `myla i18n check` reports is computed here, so a program loading catalogs at run time ([[MYLA-1646]]) can check them the same way:

**Locales and formatting**

- The output is the same bytes on every target (D484): Myla's own formatting, tested against ICU 78.3 (CLDR 48) over 10,008 cases in nine locales, interpreted and natively (`tests/burn/test_i18n.py`). Where ICU's `Intl.DateTimeFormat.format` in V8 replaces the narrow no-break space before `AM`/`PM` with a space for old web pages, std.i18n keeps CLDR's U+202F, as `formatToParts` does.

**Tags and the system's locales**

- `system_locales() -> [str]`: The user's languages, most wanted first ([[MYLA-1638]]): `MYLA_LOCALE` alone when set (tags separated by `:`); else GNU's `LANGUAGE` list (ignored under the `C` locale), then the first of `LC_ALL`, `LC_MESSAGES` and `LANG`; then the system's own: on Windows the display languages (`GetUserPreferredUILanguages`) and the user's locale (`GetUserDefaultLocaleName`), kernel32's. Canonical tags, without `C`, `POSIX` and repeats; `[]` when nothing names one
- Under WASI the host's environment counts (Node's runner passes its own). A page in the browser has no import for `navigator.languages` yet ([[MYLA-1655]]).

**The pseudo-locale**

- `qps` (D488): the reference's text with every letter that has an accented look-alike in Latin-1 or Latin Extended-A (the carried font's) made one, about 40 % longer (a `·` for every 2.5 letters) and each message in brackets, so that untranslated, clipped and concatenated text shows without a translator: `[Ñö fíĺéš ďéĺéťéď······]`. Arguments are left as they are. `pseudo_text(t)` does it to a text. `qps-rtl` waits for right-to-left (D486).

### Not yet

Catalogs loaded at run time ([[MYLA-1646]]), time zones ([[MYLA-1639]]), compact numbers, currency names, skeletons (`yMMMd`), other calendars, collation ([[MYLA-1654]]), bidi.

## Locale

From [[Language/Standard-library/Locale]].

**std.locale.***

- The data of each shipped locale, one module a locale (D484, [[MYLA-1632]]): `std.locale.en_gb` (the owner's reference locale), `std.locale.en_us`, `std.locale.de_ch`, `std.locale.de` (what de-CH's catalogs fall back to), `std.locale.fr`, `std.locale.it` and `std.locale.vi`; `std.locale.fr_ch` and `std.locale.it_ch` ([[MYLA-1830]]), whose amounts showed that a locale may have a decimal sign of its own for money (`currency_decimal`). Each has `locale() -> i18n.Locale`, the data with its plural rules parsed, which [[Language/Standard-library/I18n]]'s formatting functions and a catalog's layers take, and `data() -> i18n.LocaleData`, the record as it is. A program carries the modules it imports and nothing else, and a `myla check` of one that imports none reads none.

**What a record holds**

- A module is about 5 to 6 KB of source; in a binary the first locale with its formatting costs about 116 KB (std.i18n's code, the shortest-decimal conversion of std.num), each further one about 9.5 KB (hello world 24,400 bytes, one locale's `number` 140,472, all seven 206,816; 2026-12-10, on `bc9881db`'s tools).

**Where the data comes from**

- A locale is added by adding its tag to `LOCALES` in the generator (and its language's rules to `RULES`), to `data_tags` in [[selfhost/i18n_cmd.my]] (a test checks the two lists agree), running the generator and `--oracle`, and bootstrapping.

## Unicode

From [[Language/Standard-library/Unicode]].

**std.unicode**

- Text beyond ASCII ([[MYLA-983]]): grapheme clusters (UAX #29), line break opportunities (UAX #14), the full case mappings, general categories, a few binary properties and the columns a character takes. The data is the Unicode Character Database 15.1.0, the version of the compiler's identifier tables ([[selfhost/unicode.my]]), turned into tables by [[scripts/gen_std_unicode.py]]. The module is imported, never implicit: a program that doesn't import it carries none of its tables (D258), and the implicit methods of [[Language/Standard-library/Str]] and [[Language/Standard-library/Char]] stay ASCII.

**Properties**

- `char_width` is not [[Language/Standard-library/Term]]'s `char_width`, which is a short list of ranges: the two differ on 11,054 scalars (10,964 of them assigned), so std.term keeps its own until a decision says otherwise ([[MYLA-1070]]).
- [[Language/Standard-library/Font]]'s layouts use `grapheme_ranges` for their caret stops and `line_breaks` for where a wrapped line may end ([[MYLA-1050]]).

### The tables

Myla's constants hold scalars and strings, so every table is a `str` constant of base-95 digits, a printable byte each, read with `s[i]`:

- the properties of a code point are a record (its general category, grapheme cluster break property, Indic_Conjunct_Break, line break class, East Asian width and six flags: Extended_Pictographic, Alphabetic, White_Space, Cased, Case_Ignorable, Default_Ignorable_Code_Point, and its word break property) found through a three-stage trie: `STAGE1[cp >> 9]`, then `STAGE2`, then `STAGE3[cp & 7]`, two digits an entry, 311 records of six digits;
- each simple case mapping is a run of code points `start, start + stride, …` that move by one delta, eight digits a run, found by binary search; the mappings to several characters (SpecialCasing.txt's unconditional ones, CaseFolding.txt's F) are a small sorted table each and the UTF-8 text it points into.

| Table | Bytes |
| --- | --- |
| `STAGE1` (2,176 entries), `STAGE2` (118 blocks of 64), `STAGE3` (1,173 blocks of 8) | 4,352 + 15,232 + 18,768 |
| `RECORDS` (311) | 1,866 |
| Simple upper, lower, title (where it isn't the upper), fold: 200, 182, 14 and 195 runs | 1,600 + 1,456 + 112 + 1,560 |
| Full upper (102), lower (1), title (48), fold (104) mappings, and their text | 612 + 6 + 288 + 624, and 1,182 |
| Composites (941) and their marks | 6,094 |
| All | 53,712 |

A lookup is six byte reads and no search; a case mapping beyond ASCII is two binary searches over a few hundred entries. Measured on x86-64 Linux (December 2026): `myla check` of a program that calls `unicode.to_upper` takes 10 ms, of one that uses every part 13 ms, where hello world takes 6; the module adds 53 KB to a binary that calls `to_upper`, 69 KB to one that uses every part. A case mapping alone still carries the property trie, which Final_Sigma and title case read. The same trie as functions that return list literals checked in 39 ms against 15 (both from `lib/`), made a binary of 219 KB against 65 and ran 900 times slower, interpreted 45 times slower, because a list literal is built again at every call.

The tables are generated: `python3 scripts/gen_std_unicode.py --fetch DIR` downloads the UCD files the script names into `DIR` and rewrites the part of `lib/std/unicode.my` and `lib/std/normalize.my` between `// --- BEGIN GENERATED TABLES` and `// --- END GENERATED TABLES`; `--ucd DIR` uses files already there, `--check` fails if a module isn't what they give. The UCD files aren't in the repository.

### Normalisation

`std.normalize` ([[MYLA-1071]]) is a module of its own, so that std.unicode's users don't parse its tables; what the two share (reading a character at a byte offset, the tables' digits) is the internal `std.codepoints`. It keeps the whole decomposition of each character, canonical ones (2,061 in 231 runs of neighbours) apart from the compatibility ones that differ (3,812 in 194 runs), a rank for each combining class (388 runs) and std.unicode's composites; Hangul is arithmetic. 35,124 bytes of tables, of which a program that calls only `nfc` or `nfd` carries 16,635. Measured on x86-64 Linux: `nfc` makes a binary 37 KB larger, all four forms 55 KB. Text before U+0300 passes `nfc` at 2 ns a byte, Vietnamese and Chinese take 0.3 to 0.5 µs a character. There are no quick-check tables: `is_nfc` compares. `NormalizationTest.txt` is vendored beside the other conformance files; a form is right for all of it natively, and for part 0 and every 20th case interpreted.

### Sorting for people

`std.collate` ([[MYLA-1654]], D993, and D1010 as proposed) has no table of weights. A text's key is a string that sorts by its bytes: the letters (`fold`, then `nfd`, marks left out; a number as `0`, its count of digits as one character, its digits; signs as `!` and themselves), then the accents letter by letter, then where the capitals are, then the text. A language's own letters (Spanish `ñ`, Vietnamese `ă â đ ê ô ơ ư`, and `й` everywhere) are the base letter and U+10FFFF, once for each place after it. Checked against ICU 78 (`Intl.Collator` with `numeric`) on the words of the Hunspell dictionaries, 2026-12-31: in German (71,990), Vietnamese (6,632) and Spanish (54,971) no two neighbours are the other way round, in French 364 of 82,327: 356 beside words with superscript or subscript characters (`2ᵉ`, `Ac₂O₃`), 8 by the order of signs (an apostrophe is before a hyphen here). 72,000 words sort in 0.2 s; `key` adds 98 KB to a binary, std.unicode's and the canonical decompositions' tables. `å ä ö æ ø` have no places of their own (Danish, Norwegian, Swedish, Finnish): each language is some lines in `place`.

### Not here yet

A dictionary for the words of Chinese, Japanese and Thai (`word_breaks` parts them after each character, as the standard says), and sentence boundaries (the rest of UAX #29), the bidirectional algorithm, CLDR's collation, scripts and a language's tailorings.
