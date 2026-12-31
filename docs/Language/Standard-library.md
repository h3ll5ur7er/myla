# Standard library

What comes with every Myla installation: the built-in functions, which are always there, and the modules, which you import. Look here for what exists; each module has a page with examples and all its functions. New to it? Start with [[Tutorial/Standard-library-tour]].

[TOC]

## Using a module

```myla
import std.math as math
from std.random import seeded

fun main() {
    print(math.sqrt(16.0))
    var dice = seeded(1)
    print(dice.int_in(1, 7) <= 6)
    print("a,b".split(",").len())    // methods of built-in types need no import
}
// output:
// 4
// true
// 2
```

- `import std.x as x` makes the module available as `x`; `from std.x import f` takes single names ([[Language/Modules#imports]]).
- Modules of one kind share a folder: pictures (`std.image.png`), data formats (`std.data.json`), collections (`std.collections.deque`), vectors and matrices (`std.linalg.vector`). `std.image` is a module too.
- The methods of text, numbers, lists, maps, `Option` and `Result` are always there.
- A function that can fail returns an `Option` or a `Result`. Every error type has `message()` and works in an f-string: `f"{e}"`.
- Positions in text count bytes.
- What doesn't exist on a target fails with `Unsupported` ([[Language/Targets]]).

## Built-in functions

They need no import, and their names can't be used for your own functions.

| Function | Does |
| --- | --- |
| `print(x)` | writes a number, `bool`, `char`, `str` or a value with `Format`, and a new line |
| `format("{} of {}", a, b)` | text with values in it; `f"{a} of {b}"` is the shorter form ([[Language/Collections-and-strings#format-and-f-strings]]) |
| `assert(cond)`, `assert(cond, msg)` | stops the program when `cond` is false |
| `panic(msg)`, `unreachable()` | stops the program ([[Language/Attributes-and-testing#assert-panic-unreachable]]) |
| `StringBuilder()`, `StringBuilder(n)` | a text under construction, with room for `n` bytes ([[Language/Collections-and-strings#stringbuilder]]) |

And these methods:

| Method | On |
| --- | --- |
| `x.len()` | lists, maps, strings, builders |
| `xs.push(v)`, `xs.pop()` | lists |
| `m.contains(k)`, `m.keys()`, `m.remove(k)` | maps |
| `s.chars()` | strings |
| `sb.append(s)`, `sb.append_char(c)`, `sb.append_byte(b)`, `sb.build()` | builders |
| `a.wrapping_add(b)`, `wrapping_sub`, `wrapping_mul`, `wrapping_neg` | integers |

Functions whose names start with `__` belong to the library itself. Don't call them; the checker warns.

## What is private

Many types of the library hide their inside: a set's storage, a socket's handle, a compiled pattern. You can't read or change such a field, and you can't build the value with a literal. Take it from the module's functions, `set.new<int>()`, `net.connect(…)`, `regex.compile(…)`, and use its methods. Otherwise the checker says, for example, `field 'items' of 'heap.Heap' is private to the standard library`.

Some modules are how the library works, such as `std.rt`, the runtime: a program can't import them (`the module is internal to the standard library`, [[Language/Modules#internal-modules]]). Everything in the table below can be imported, but for `std.rt`.

Types that are plain data are open: an `http.Request`, a `time.DateTime`, an `image.Image`, the position in an error.

## Modules

| Module | Page | Holds |
| --- | --- | --- |
| `std.str` | [[Language/Standard-library/Str]] | Text: search, split, trim, replace, upper and lower case |
| `std.char` | [[Language/Standard-library/Char]] | Characters: letter, digit or space? |
| `std.int` | [[Language/Standard-library/Int]] | Whole numbers: powers, greatest common divisor, bits, arithmetic without overflow |
| `std.float` | [[Language/Standard-library/Float]] | Numbers with a fraction: rounding, roots, powers, angles |
| `std.list` | [[Language/Standard-library/List]] | Lists: sort, search, `map`, `filter`, `fold` |
| `std.map` | [[Language/Standard-library/Map]] | Maps: read with a default, update, entries |
| `std.option` | [[Language/Standard-library/Option]] | `Option` and `Result`: defaults, `map`, `expect` |
| `std.hash` | [[Language/Standard-library/Hash]] | Hash values of your own types |
| `std.io` | [[Language/Standard-library/Io]] | Input and output, reading lines, streams |
| `std.fs` | [[Language/Standard-library/Fs]] | Files and folders |
| `std.path` | [[Language/Standard-library/Path]] | File paths: join, split, extensions |
| `std.glob` | [[Language/Standard-library/Glob]] | Find files by a pattern such as `*.txt` |
| `std.process` | [[Language/Standard-library/Process]] | Arguments, environment, exit status, running other programs |
| `std.args` | [[Language/Standard-library/Args]] | Options and subcommands on the command line, with help text |
| `std.term` | [[Language/Standard-library/Term]] | The terminal: colours, size, single keys, line editing |
| `std.signal` | [[Language/Standard-library/Signal]] | Reacting to Ctrl+C |
| `std.log` | [[Language/Standard-library/Log]] | Log messages with a time and a level |
| `std.time` | [[Language/Standard-library/Time]] | Measuring time, dates, durations, time zones |
| `std.ioerror` | [[Language/Standard-library/Ioerror]] | `IoError`, why reading or writing failed |
| `std.system_error` | [[Language/Standard-library/Ioerror#system-codes]] | The system's words for its error numbers |
| `std.text` | [[Language/Standard-library/Text]] | Read structured text, find the numbers in a line, wrap and align |
| `std.fmt` | [[Language/Standard-library/Fmt]] | Helpers for a type's own printed form |
| `std.regex` | [[Language/Standard-library/Regex]] | Search and replace by a pattern |
| `std.unicode` | [[Language/Standard-library/Unicode]] | Text in all scripts: case, width, what a reader sees as one character |
| `std.normalize` | [[Language/Standard-library/Normalize]] | One form for text that can be written in several ways, to compare and search it |
| `std.collate` | [[Language/Standard-library/Collate]] | Sort names and titles as people expect |
| `std.num` | [[Language/Standard-library/Num]] | Text to number and number to text, in any base |
| `std.data.json` | [[Language/Standard-library/Json]] | JSON, also straight from and to your structs |
| `std.data.toml` | [[Language/Standard-library/Toml]] | TOML configuration files |
| `std.data.yaml` | [[Language/Standard-library/Yaml]] | YAML files |
| `std.data.xml` | [[Language/Standard-library/Xml]] | XML files |
| `std.data.csv` | [[Language/Standard-library/Csv]] | Tables as comma-separated text |
| `std.data.ini` | [[Language/Standard-library/Ini]] | INI configuration files |
| `std.bytes` | [[Language/Standard-library/Bytes]] | Raw bytes: text to bytes, binary formats, single bits |
| `std.encoding` | [[Language/Standard-library/Encoding]] | Hexadecimal and Base64 |
| `std.url` | [[Language/Standard-library/Url]] | Web addresses and their parts |
| `std.uuid` | [[Language/Standard-library/Uuid]] | Unique identifiers |
| `std.i18n` | [[Language/Standard-library/I18n]] | Programs in several languages: messages, numbers and dates |
| `std.locale.de`, `std.locale.de_ch`, `std.locale.en_gb`, `std.locale.en_us`, `std.locale.fr`, `std.locale.fr_ch`, `std.locale.it`, `std.locale.it_ch`, `std.locale.vi` | [[Language/Standard-library/Locale]] | How a language writes numbers and dates |
| `std.set` | [[Language/Standard-library/Set]] | Values without duplicates |
| `std.iter` | [[Language/Standard-library/Iter]] | Work through values one at a time |
| `std.collections.deque` | [[Language/Standard-library/Deque]] | A queue with two ends |
| `std.collections.heap` | [[Language/Standard-library/Heap]] | Always the smallest (or largest) first |
| `std.collections.btree` | [[Language/Standard-library/Btree]] | Maps and sets in the order of their keys |
| `std.collections.bitset` | [[Language/Standard-library/Bitset]] | Sets of small numbers |
| `std.collections.grid` | [[Language/Standard-library/Grid]] | Two-dimensional grids of cells |
| `std.collections.graph` | [[Language/Standard-library/Graph]] | Shortest paths and other searches |
| `std.collections.unionfind` | [[Language/Standard-library/Unionfind]] | Which things are connected? |
| `std.collections.cache` | [[Language/Standard-library/Cache]] | Remember results, forget the oldest |
| `std.math` | [[Language/Standard-library/Math]] | Mathematical functions and constants |
| `std.bigint` | [[Language/Standard-library/Bigint]] | Whole numbers of any size |
| `std.random` | [[Language/Standard-library/Random]] | Random numbers, shuffling |
| `std.linalg.vector`, `std.linalg.vector32` | [[Language/Standard-library/Vector]] | Vectors for geometry and graphics |
| `std.linalg.matrix`, `std.linalg.matrix32` | [[Language/Standard-library/Matrix]] | Matrices and transformations |
| `std.linalg.quaternion`, `std.linalg.quaternion32` | [[Language/Standard-library/Quaternion]] | Rotations in space |
| `std.linalg.algebra` | [[Language/Standard-library/Algebra]] | Zero and one of any number type, for generic code |
| `std.simd` | [[Language/Standard-library/Simd]] | Several numbers in one step, for the loops that count |
| `std.task` | [[Language/Standard-library/Task]] | Several tasks at once, time limits, channels |
| `std.net` | [[Language/Standard-library/Net]] | TCP and UDP connections, looking up names |
| `std.http` | [[Language/Standard-library/Http]] | Web requests and web servers |
| `std.dbus` | [[Language/Standard-library/Dbus]] | Talking to the Linux desktop |
| `std.compress` | [[Language/Standard-library/Compress]] | gzip, zlib and other compression |
| `std.archive` | [[Language/Standard-library/Archive]] | tar and zip archives |
| `std.digest` | [[Language/Standard-library/Digest]] | SHA-256 and other digests |
| `std.checksum` | [[Language/Standard-library/Checksum]] | CRC-32 and other checksums |
| `std.image.imageio` | [[Language/Standard-library/Imageio]] | Load and save pictures of any format |
| `std.image` | [[Language/Standard-library/Image]] | Pictures in memory: crop, paste, convert |
| `std.image.imgproc` | [[Language/Standard-library/Imgproc]] | Resize, blur, find edges and shapes |
| `std.draw` | [[Language/Standard-library/Draw]] | Draw lines, shapes and text into a picture |
| `std.font` | [[Language/Standard-library/Font]] | TrueType fonts |
| `std.image.png` | [[Language/Standard-library/Png]] | PNG pictures |
| `std.image.jpeg` | [[Language/Standard-library/Jpeg]] | JPEG pictures |
| `std.image.gif` | [[Language/Standard-library/Gif]] | GIF pictures and animations |
| `std.image.bmp` | [[Language/Standard-library/Bmp]] | Windows bitmaps |
| `std.image.tiff` | [[Language/Standard-library/Tiff]] | TIFF pictures |
| `std.image.pnm` | [[Language/Standard-library/Pnm]] | PBM, PGM and PPM pictures |
| `std.image.qoi` | [[Language/Standard-library/Qoi]] | QOI pictures |
| `std.window` | [[Language/Standard-library/Window]] | A bare window with its events |
| `std.test` | [[Language/Standard-library/Test]] | Checks for tests |
| `std.bench` | [[Language/Standard-library/Bench]] | Measuring speed |
| `std.slice` | [[Language/Standard-library/Slice]] | How slices are computed |
| `std.rt` | [[Language/Standard-library/Rt]] | The runtime; not for programs |

Programs with buttons and text fields use the UI library, which comes with Myla as well: [[Language/UI-library]]. Neural networks are a package beside the library: [[Language/Neural-networks]].
