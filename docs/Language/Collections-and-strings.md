# Collections and strings

[TOC]

## Lists

```myla
fun main() {
    var xs = [3, 1, 2]
    let empty: [str] = []
    xs.push(4)
    xs[0] = 10
    let last = xs.pop()          // 4
    print(xs.len())              // 3
    print(xs[0] + last)
    print(empty.len())
    for x in xs { print(x) }
}
// output:
// 3
// 14
// 0
// 10
// 1
// 2
```

| Operation | Notes |
| --- | --- |
| `[a, b, c]` | Elements unify to one type; an expected element type flows into the literals (`let b: [uint8] = [1, 2]`). Without one, unsuffixed literals take the type a later element fixes: `[1, 2, x]` with `x: int64` is an `[int64]`, and so is `[4000000000, x]`, whose first literal doesn't fit the `int32` a lone literal would be ([[MYLA-417]], [[MYLA-449]]); a map's keys and values alike |
| `[]` | Needs an expected type |
| `xs.len()` | `int` |
| `xs[i]` | Any integer index; out of bounds is a runtime error |
| `xs[i] = v` | Needs a `var` place |
| `xs.push(v)`, `xs.pop()` | Need a `var` place; `pop` returns the last element, and popping an empty list is a runtime error |
| `for x in xs` | Visits a snapshot of the elements |
| `xs == ys`, `xs != ys` | The same length and equal elements in turn, each compared as `==` compares it; for lists whose elements are `Eq` (D163). Tuples compare the same way. A list is compared element by element even with itself, or with a copy that shares its storage: `[nan] == [nan]` and `xs == xs` with a NaN in it are `false`, and a type's own `eq` runs ([[MYLA-415]]) |

### `if` and `for` as elements

In a list literal an element may be an `if` without a final `else` or a `for` (D316, [[MYLA-988]]): the `if` gives its branch's value when a branch holds and no element when none does (`else if` arms included), the `for` gives its block's value once a turn. A block ends with its value, as a match arm's block does, after any statements; that value may itself be an `if` without a final `else`, which filters. A value is one element, never spread: a block can't end with a `for`. An `if` with a final `else` is the ordinary value it always was.

```myla
fun view(editing: bool, items: [str]) -> [str] {
    return ["header", if editing { "toolbar" }, for item in items { "row " + item }, "footer"]
}

fun main() {
    for line in view(true, ["a", "b"]) { print(line) }
    let evens = [for x in [1, 2, 3, 4, 5, 6] {
        let half = x / 2
        if half * 2 == x { x }
    }]
    print(evens.len())
    let big: int64 = 5000000000
    let mixed = [1, if big > 0 { big }]     // an [int64], as [1, big] would be
    print(mixed[1])
}
// output:
// header
// toolbar
// row a
// row b
// footer
// 3
// 5000000000
```

- The literal is built by pushes in the function it stands in, so `?`, `await` and `return` inside an element act as they do around it: `[0, for w in words { parse(w)? }]` gives up on the first word that doesn't parse.
- The element type is inferred from the elements as a literal's is (MYLA-401): each `if`'s values and each `for`'s values stand as elements. Two limits until the checker types these lists itself ([[MYLA-996]]): a type expected of the list doesn't reach its elements (`let b: [uint8] = [1, if c { 2 }]` is an error: write `1u8`), and a list of only `for`s whose values need `?` or `await`, or whose block does more than `let` before its value, can't be typed (`cannot infer the element type of an empty list`): add an element outside the `for`, or build it with `push`.
- `if let`, `while` and `match` aren't such elements (`match` is an ordinary value); a map literal takes none of them.

## Slices and indexes from the end

`^n` counts from the end, in an index and in a slice's bounds: `xs[^1]` is the last element (D142, [[MYLA-280]]). A slice `xs[a:b]` is a new list of the elements from `a` up to, not including, `b`; `xs[a:]`, `xs[:b]` and `xs[:]` leave a bound out, and `xs[a:b:step]` takes every `step`-th, backwards for a negative step.

```myla
fun main() {
    let xs = [10, 20, 30, 40, 50]
    print(xs[^1])
    print(xs[1:^1].len())
    print(xs[::-1][0])
    print(xs[2:99].len())
    let s = "hello, world"
    print(s[7:])
    print(s[::-1])
}
// output:
// 50
// 3
// 50
// 3
// world
// dlrow ,olleh
```

- A slice's bounds are clamped to the list: `xs[2:99]` is the rest, `xs[5:2]` is empty. A plain negative bound is the runtime error `index out of bounds`, as a negative index is (`xs[1:-1]`: write `xs[1:^1]`, D154); only `^` counts from the end. A single index out of range is still an error, `xs[^0]` and `xs[^6]` of five elements too (D143).
- The step is a signed integer, not 0 (`slice step is zero` when the program runs). With a negative step the bounds left out are the end and the start, as in Python: `xs[^1:0:-2]` is `[50, 30]`.
- A `str` is sliced by bytes, as `s[i]` and `s.len()` count them: a slice whose bound falls strictly inside a well-formed character (a lead byte with its continuation bytes, as `s.chars()` decodes it) is a runtime error (`a slice bound inside a character`); a bound beside a byte that belongs to no well-formed sequence is allowed, so a `str` holding binary data or broken text can be sliced anywhere such bytes are (D174, [[MYLA-390]]). With a step other than 1 every byte taken must be a whole character (ASCII).
- `xs[^1] = v` assigns as any index does; a slice is a value to read: assigning to one (`xs[1:3] = ys`) isn't part of the language yet. Maps have no slices.

## Maps

```myla
fun main() {
    var ages: [str: int] = [:]
    ages["ann"] = 31
    ages["bob"] = 27
    print(ages["ann"])
    print(ages.contains("cy"))
    match ages.get("bob") {
        Some(a) => print(a)
        None => print("unknown")
    }
    ages.remove("bob")
    print(ages.keys().len())
}
// output:
// 31
// false
// 27
// 1
```

| Operation | Notes |
| --- | --- |
| `[k: v, …]`, `[:]` | A key is of any type that is `Eq` and `Hash` (below); `[:]` needs an expected type. A key given twice keeps its first place and takes the last value, as `m[k] = v` would |
| `m[k]` | A missing key is a runtime error; use `m.get(k) -> Option<V>` ([[Language/Standard-library/Map]], [[MYLA-393]]) to ask safely |
| `m[k] = v` | Inserts or replaces; needs a `var` place |
| `m.contains(k)`, `m.keys() -> [K]`, `m.len()` | `keys` gives the keys in the order `for` visits them |
| `m.remove(k)` | Needs a `var` place; removing a missing key does nothing. Like `m[k]`, `m[k] = v` and `contains`, it takes constant time on average ([[MYLA-310]]), and a map emptied by removals shrinks, so walking it costs the keys it has left ([[MYLA-429]]) |
| `for k in m` | Visits the keys in the order they were first inserted: replacing a value keeps its key's place, removing a key and inserting it again moves it to the end (D105, [[MYLA-179]]) |

### Keys

A map's key type is any type that is `Eq` and `Hash` (D163, [[MYLA-313]]): the integers, the floats (D198), `char`, `bool` and `str`; a tuple or a list whose elements are; a struct or enum with `#derive(Eq, Hash)` or with impls written for it ([[Language/Methods-and-traits]]). A float key is found by `==`, so `-0.0` and `0.0` are one key; a NaN, unequal to itself, would be a key no lookup finds, so hashing one is the runtime error `cannot hash NaN` ([[MYLA-586]]). A key is a value, so a key in a map never changes.

```myla
#derive(Eq, Hash)
struct Pos {
    x: int,
    y: int,
}

fun main() {
    var dist: [(int, int): int] = [:]
    dist[(0, 0)] = 0
    dist[(0, 1)] = 1
    print(dist[(0, 1)])
    var walls: [Pos: bool] = [Pos { x: 2, y: 3 }: true]
    print(walls.contains(Pos { x: 2, y: 3 }))
    let paths: [[str]: int] = [["a", "b"]: 2]
    print(paths[["a", "b"]])
}
// output:
// 1
// true
// 2
```

- A generic `[K: V]` needs `K: Eq + Hash`, written where the type parameter is declared (D167): `fun counts<K: Eq + Hash>(xs: [K]) -> [K: int]`, `impl<K: Eq + Hash, V> [K: V]`, `fun distinct<T: Eq + Hash>(xs: [T]) -> int`. Without it, a map keyed by the type parameter, in the signature or the body, is the error `map key type must be Eq and Hash, found 'K': it needs the bound 'K: Eq + Hash'`; with it, a caller must give such a type (`type 'P' does not satisfy the bound 'K: Eq' required by 'counts'`).
- A map finds a key among those of the same hash and compares them with `==`, so a type's own `Eq` decides which keys are the same; its `Hash` must give equal keys equal hashes.
- The integers', `char`'s, `bool`'s and `str`'s maps keep their hash; any other key is hashed by its parts natively (a type's written `hash` called), and by its parts or that `hash` in the interpreter. Neither is the value `hash` gives, which a map doesn't show: the order is the order of insertion. Keys whose hashes are equal are compared with `==` (a written `eq`) oldest first, on both runners, so a written `eq` runs as often and in the same order ([[MYLA-546]]).

## Methods of the builtin types

The builtin collection and string operations are methods (D103, [[MYLA-221]]).

| Method | Of |
| --- | --- |
| `len()` | lists, maps, strings, `StringBuilder` |
| `push(v)`, `pop()` | lists (a `var` place) |
| `contains(k)`, `keys()`, `remove(k)` | maps (`remove`: a `var` place) |
| `chars()` | strings |
| `append(s)`, `append(s, start, end)`, `append_byte(b)`, `append_char(c)`, `build()` | `StringBuilder` (`append`, `append_byte`, `append_char`: a `var` place) |

These names are the builtins' on their kinds of value: an `impl` can't define one there (`impl str { fun len(self) … }` is the error "'len' is a builtin method of 'str': an impl can't define it", D151), while a struct's own `len` is its own; and a local named `chars` doesn't hide `s.chars()`. They have no function form: `push(xs, v)` is the error "'push' is a method: call it as 'x.push(…)'" (the function forms went once the repository had moved, D103; `scripts/to_methods.py` rewrites a file). The names stay reserved, so a program can't declare a function `push` of its own, but a local closure of that name is called as one.

## Value semantics and copy-on-write

Lists, maps and builders behave like every other value: `let b = a` makes an independent copy, and changing `b` never changes `a` (D38). Natively a copy shares the heap cell and bumps its reference count; the first write through a copy whose cell is shared clones the cell first. A `let` list can't be changed at all, not even its elements (D14).

## Strings

`str` is an immutable sequence of bytes, normally UTF-8 (D21, D42). A string read from a file or built with `append_byte` can hold any bytes; every operation below works on the bytes, and `print` writes them unchanged ([[MYLA-12]]).

| Operation | Result |
| --- | --- |
| `s.len()` | Number of **bytes** |
| `s[i]` | The byte at `i`, as a `uint8`; out of bounds is a runtime error; strings can't be assigned into |
| `a + b` | A new string |
| `a == b`, `a != b` | Byte-wise equality |
| `a < b`, `<=`, `>`, `>=` | Byte-wise order: the first byte that differs decides, unsigned, and a string that begins another comes first (`"ab" < "abc"`, `"Z" < "a"`, `"z" < "é"`), the order `list_dir` sorts in; `str` is `Ord`, so `xs.sort()` and a `Heap<str>` work ([[MYLA-318]]) |
| `s.chars()` | `[char]`, one element per Unicode scalar; each byte that isn't part of a well-formed UTF-8 sequence (a stray or truncated byte, an overlong form, an encoded surrogate) gives U+FFFD |
| `for c in s` | Visits the characters, each a `char`, as `s.chars()` gives them, without making the list ([[MYLA-318]]); the bytes are `s[i]` for `i` in `0..s.len()`, or the list `bytes.from_str(s)` ([[Language/Standard-library/Bytes]]) |
| `format("{} of {}", a, b)` | See below |

Byte comparisons with ASCII char literals type-check directly: `if s[i] == ' ' { … }`.

## format and f-strings

`format(fmt, args…) -> str` replaces each `{}` in `fmt` by the next argument rendered as `print` would (or as a spec says, `{:>8}`, below); `{{` and `}}` are literal braces. `fmt` must be a string literal, and the number of `{}` must match the number of arguments (checked at compile time). Arguments may be integers, floats, `char`, `bool` and `str`. `f"…{expr}…"` is shorthand for `format` ([[Language/Lexical-structure]]).

How values are rendered:

- integers in decimal, unsigned ones without a sign;
- `bool` as `true`/`false`; `char` as its UTF-8 glyph;
- floats in the fewest significant digits that read back as the same value, a `float32`'s as that `float32` (D155): `6.0` prints `6`, `0.5` prints `0.5`, `0.1` prints `0.1`, `0.1 + 0.2` prints `0.30000000000000004`, and `0.1f32 + 0.2f32` prints `0.3`; of the decimals with the fewest digits, the nearest, a `float32`'s too (D334, [[MYLA-1080]]). In plain positional decimal from 1e-4 up to 1e16, outside it the digits with a point after the first and the exponent: `1.5e-7`, `1e16`, `1e300`, `3.4028235e38`. Special values print `nan`, `inf`, `-inf` and `-0`.

### Format specs

A hole may carry a spec after a `:`, `{x:spec}` in an f-string or `{:spec}` in `format`'s string (D139, [[MYLA-277]]). It is Rust's: `[[fill]align][sign][#][0][width][.precision][kind]`, checked against the value's type when the program is compiled.

```myla
fun main() {
    let pi = 3.14159265
    print(f"{pi:.2} [{42:>6}] [{42:<6}] [{"ab":^6}] {7:03} {-7:04} {7:+}")
    print(f"{255:x} {255:X} {255:b} {255:o} {255:#06x} {5:08b} {-1i8:x}")
    print(f"{2.675:.2} {0.125:.2} {2.5:.0} [{3.5:*>8.2}]")
}
// output:
// 3.14 [    42] [42    ] [  ab  ] 007 -007 +7
// ff FF 11111111 377 0x00ff 00000101 ff
// 2.67 0.12 2 [****3.50]
```

| Part | Meaning | On |
| --- | --- | --- |
| `fill` `align` | `<` left, `>` right, `^` centred, after an optional fill character (a space by default); numbers align right and text left unless the spec says otherwise | every printable type |
| `width` | the least number of characters (Unicode scalars); a longer value is never cut | every printable type |
| `+` | a sign on a value that isn't negative | integers, floats |
| `#` | the prefix of a kind, `0x`, `0b` or `0o`, counted in the width | integers with a kind |
| `0` | zeros between the sign (and prefix) and the digits, up to the width | integers, floats |
| `.precision` | that many digits after the point, rounded on the exact binary value to nearest, ties to even: `2.675` (2.67499… in binary) gives `2.67`, `0.125` gives `0.12` | floats |
| `kind` | `x` `X` hexadecimal, `b` binary, `o` octal; a negative signed value as its two's complement at its type's width (`{-1i8:x}` is `ff`) | integers |

Anything else is a compile-time error at the value: `the format spec '.2' needs a float, found 'int32'`, `invalid format spec 'q'`. A hole's spec may not contain `{` or `}`. A spec known only when the program runs, `x.format(spec)` on a primitive `x: T` with `T: Format`, is checked there: one that isn't a spec is the runtime error `invalid format spec 'q'` at the call, on every runner (D183, [[MYLA-565]]), and so is one that doesn't fit the value's type, with the hole's message: `show(2.5, "x")` is `the format spec 'x' needs an integer, found 'float64'` ([[MYLA-792]]; it was ignored).

A type of the program can give itself a form by implementing the prelude's `Format` trait: `{x}` calls `x.format("")`, `{x:spec}` passes the spec's text as it is, read when the program runs (it isn't checked before), and `std.fmt.pad(text, spec)` applies fill, alignment and width ([[Language/Standard-library]]).

```myla
import std.fmt as fmt

struct Date {
    y: int,
    m: int,
    d: int,
}

impl Format for Date {
    fun format(self, spec: str) -> str {
        return match spec {
            "" => f"{self.y:04}-{self.m:02}-{self.d:02}"
            "dmy" => f"{self.d:02}.{self.m:02}.{self.y}"
            _ => fmt.pad(self.format(""), spec)
        }
    }
}

fun main() {
    let d = Date { y: 2026, m: 11, d: 5 }
    print(f"{d} {d:dmy} [{d:>12}]")
}
// output:
// 2026-11-05 05.11.2026 [  2026-11-05]
```

A generic function prints a `T: Format` the same way, `f"<{x}>"` ([[Language/Methods-and-traits#bounds]]). `print(x)` of a value with its own form prints `x.format("")` and a newline, as `print(f"{x}")` does (D159): a struct or enum implementing `Format`, or a `T: Format`. A struct without one is still an error: `print() cannot print a value of type 'P'`.

The interpreter and the native backend share the float algorithm and constant tables, so their output is byte-identical (D56, [[Architecture/Native-backend]]).

## StringBuilder

```myla
fun join(parts: [str], sep: str) -> str {
    var sb = StringBuilder()
    var first = true
    for p in parts {
        if !first { sb.append(sep) }
        sb.append(p)
        first = false
    }
    return sb.build()
}

fun main() {
    print(join(["a", "b", "c"], ", "))
}
// output:
// a, b, c
```

`StringBuilder()` creates an empty builder; `StringBuilder(n)` (an `int32`) one with room for `n` bytes, so appends up to that many copy only their own bytes, never what is there already ([[MYLA-369]]; a negative `n` is 0; 48 MB of 48-byte appends took 46 to 49 ms natively with the capacity given, 77 to 87 ms without); `sb.append(s)`, `sb.append_byte(b: uint8)` and `sb.append_char(c: char)` (the character's UTF-8 bytes, [[MYLA-390]]) add to it (a `var` place is needed); `sb.len()` is its byte length; `sb.build()` returns a new `str`. Use it instead of `+` in loops, which copies the whole string each time.

`sb.append(s, start, end)` adds the bytes of `s` from `start` up to `end` (both `int32`), which is how to take part of a string ([[MYLA-85]]). The range must lie within `s` (`0 <= start <= end <= s.len()`), else it is a runtime error, like an index out of bounds. A range may split a multi-byte character; the bytes are kept, and joined again they make the same string.

```myla
fun substring(s: str, start: int, end: int) -> str {
    var sb = StringBuilder()
    sb.append(s, start, end)
    return sb.build()
}
```
