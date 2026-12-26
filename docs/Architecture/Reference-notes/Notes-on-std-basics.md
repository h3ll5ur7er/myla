# Notes on std basics

What [[Architecture/Reference-notes]] describes, for the pages named below.

[TOC]

## Standard library

From [[Language/Standard-library]].

**Standard library**

- Myla has built-in functions known to the checker, and a small standard library written in Myla under [[lib/std/io.my|lib/std/]]. Both work without libc: natively they rest on the platform layer `std.platform`, raw Linux system calls on x86-64 and aarch64 and WASI's imports on wasm32 ([[Architecture/Native-backend]]), and so does the interpreter, which is a native program itself. What a target lacks shows as an error of its own, `Unsupported` (D129, D132): on wasm32 `run`, `run_async` and `command(…).run()` fail with `SpawnError.Unsupported`, as there are no processes. What each target can do (processes, suspending input, the file system it sees, the working directory) is on [[Language/Targets]].

**Built-in functions**

- These names are reserved: no declaration may reuse them. The ones on a receiver are methods only ([[MYLA-221]]).
- `print(x)`: one integer, float, `char`, `bool` or `str`, or a value whose type implements `Format` (D159): Writes the value and a newline to stdout
- The low-level primitives `__write`, `__read`, `__write_bytes`, `__read_bytes` (the same with a `[uint8]`, D177), `__poll`, `__exit`, `__args`, `__read_file`, `__write_file`, `__list_dir`, `__mkdir`, `__stat`, `__getcwd`, `__getenv`, `__sqrt`, `__f64_bits`, `__f64_from_bits`, `__unlink`, `__rmdir`, `__rename`, `__io_errno`, `__run`, `__run_stderr`, `__run_exit_code`, `__run_signal`, `__run_errno`, `__task_cancelled`, `__tasks_waiting` (-1 without tasks, else whether other tasks wait for a worker, [[MYLA-548]]), `__plain_size(xs)` (the bytes of an element of the list `xs`, a constant of its type; 0 where it can't be copied as bytes: it holds a reference to the heap, has no size, or the program is interpreted, [[MYLA-2270]]) and `__heap_trim()` (the big cells the workers keep given back to the system, [[MYLA-2271]]; nothing in the interpreter), and the primitives behind `std.time`, `std.task`'s timers, `std.process`'s child processes, `std.net`'s sockets, `std.term`'s terminal and `std.signal`'s signals (`__clock_ns`, `__sleep`, `__spawn`, `__sock_open`, `__term_raw`, `__signal_listen`, …) exist for the standard library; call the `std` functions instead. A call of one from a program outside the standard library compiles, with the warning `primitive` (D100, [[MYLA-186]]): it is for code that knows what it does, such as a new std function in the making, which says so with `#allow(primitive)` or `#allow(primitive(__poll))` (D161, [[Language/Attributes-and-testing#warnings-and-allow]]). The standard library is the files under the library root's `std/` (`--stdlib`, `MYLA_STDLIB`, or the library the toolchain carries): a program's own `std/` directory is the program's, so its calls of a primitive get the warning and its calls of a raw-memory one (D152) are type errors ([[MYLA-584]]).

**Modules**

- One page per module (D164). A new module adds its row here. `lib/ui`, the UI framework, is a library root beside `std` rather than a part of it ([[MYLA-1181]]): its reference is [[Language/UI-library]].
- The conventions (D164): operations on built-in types are methods (`s.split(",")`, `xs.sorted()`), and `std.str`, `std.char`, `std.int`, `std.float` (D199), `std.list`, `std.option` and `std.map` are seen by every program without an import, and `std.hash`, whose methods and impls the `Hash` trait builds on (D163, D166, [[MYLA-313]]) ([[MYLA-320]], [[Language/Modules#implicit-imports]]: their methods, not their functions, which need an import; not in the modules of `std`, which import what they use); everything else is a function of its module (`path.join(a, b)`). Strings are bytes and character classes ASCII. A function that can fail returns a `Result` with its module's error: a bare enum when the variants carry different data, a struct with a `kind` enum when every error has the same position (D168). A map keyed by a type parameter writes `T: Eq + Hash` (D167).
- `std.ioerror`: [[Language/Standard-library/Ioerror]]: `IoError`, the cause codes and `from_cause` (D209), `from_errno`, `io_error_name`, which `std.fs` re-exports in part
- `std.system_error`: [[Language/Standard-library/Ioerror#system-codes]]: `error_text(n)`, the words for a system's own error code, one module per target ([[MYLA-716]])
- `std.float`: [[Language/Standard-library/Float]]: Methods on `float64` and `float32` (implicit, D199): rounding, `sqrt`, `cbrt`, `pow`, `powi`, the trigonometric and hyperbolic functions, `lerp`, `total_cmp`, `to_bits`; the constants
- `std.window`: [[Language/Standard-library/Window]]: Windows, their events and a surface (D314): `open` (X11 on Linux) or `headless` (in memory, every target, `MYLA_WINDOW=headless`), `await w.next_event()` (`Event`: close, resize with scale, frame, key, text, pointer, scroll, focus), `present(img, damage)` of an RGBA `Image8`, frames on request, an injected frame clock, the events' text form

## Str

From [[Language/Standard-library/Str]].

**std.str**

- Methods on `str` for searching, splitting, trimming, case and replacing ([[MYLA-321]]). They are in an `impl str`, so a call reads like a built-in one: `line.split(",")`. Every program sees them without an import ([[MYLA-320]]).
- Strings are bytes (D164). A position or a length counts bytes, as `s[i]` and `s.len()` do. Whitespace is ASCII: space, `\t`, `\n`, `\v`, `\f` and `\r`. Case is ASCII too: `to_upper` changes only `a` to `z`, and every other byte stays as it is. The methods take any bytes, not only UTF-8: a piece may start or end inside a character, where a slice `s[a:b]` stops with an error if the character is well-formed (D174).

**Search**

- A search takes time linear in the length of the text, whatever the needle ([[MYLA-420]], the review's M25). It scans for the needle's first byte and compares the rest there, which is the fastest way for the needles text has; one that spends more than 256 comparisons, plus four for each byte scanned, on partial matches (`"aaa…ab"` in `"aaaa…"`) goes on with the two-way search of Crochemore and Perrin, as musl's `strstr` has it: `rfind` runs it over the text reversed. `split`, `splitn`, `count`, `contains`, `replace` and `replacen` search with `find_from`. Natively, a needle of 40,001 bytes in a text of 80,000 took 2,745 ms before and takes 1 ms; `find`, `count`, `split`, `rfind` and `replace` of short words in 10 MB of text take what they took (12 to 30 ms, 2026-11-10).

**Split**

- An empty separator splits into characters, as `chars()` does, but as strings: `"aé".split("")` is `["a", "é"]`. `join` is a method of `[str]`, in `std.list` ([[MYLA-323]]).

**Trim, case and padding**

- `repeat(n: int) -> str`: The string `n` times; `""` for `n <= 0`. The result's room is taken at once, and past 16 copies they go in as a run of copies up to 4,096 bytes long, so a million copies are a few hundred appends ([[MYLA-546]]); more than a `str` holds (2,147,483,647 bytes) is a runtime error naming `n` (D184)
- `pad_start(width: int, fill: char) -> str`, `pad_end(width: int, fill: char) -> str`: At least `width` characters, with `fill` added in front or behind; a longer string is never cut, and any width at most its length gives it back. The width counts characters, as a format spec's does; a result longer than a `str` holds is a runtime error naming `width` (D184)

**Bytes**

- `bytes() -> [uint8]`: The string's bytes, in one copy (D180): text goes to any stream as `w.write(line.bytes())`, without an import. `std.bytes`'s `to_str(b)` is the way back

## Char

From [[Language/Standard-library/Char]].

**std.char**

- Character classes, case and digits, as methods on `char` ([[MYLA-322]]). They are ASCII (D164 (2)): a character outside ASCII is in no class, and the case mappings leave it as it is. Every program sees the methods without an import ([[MYLA-320]]); the one free function, `from_digit`, needs one (`from std.char import from_digit`). It imports nothing itself.

## Int

From [[Language/Standard-library/Int]].

**std.int**

- Methods on every integer type, `int8` to `int64` and `uint8` to `uint64` ([[MYLA-322]]): the arithmetic helpers, the bit counts ([[MYLA-376]]), the checked, saturating and overflowing forms of the operators, and modular arithmetic. The wrapping forms of `+`, `-`, `*` and unary `-` are the language's own methods (D175), in every module whether it imports this one or not. The names and meanings are Rust's (D164 (4)). Every program sees them without an import ([[MYLA-320]]). It imports nothing itself.
- `wrapping_add`, `wrapping_sub`, `wrapping_mul`, `wrapping_neg`: Modulo 2^bits: builtin methods of every integer type, not this module's (D175); one instruction natively, never checked

**Overflow**

- An operator whose result doesn't fit its type is the runtime error `integer overflow` where overflow is checked (`myla run`, `myla interp`, `myla test`, `myla build --checked`), and wraps in a plain build (D175, [[Language/Expressions-and-operators]]). `pow`, `abs`, `gcd`, `lcm` and `div_euclid`, which overflow as the operators do, are the same: `2.pow(31)` is an error where overflow traps, and -2147483648 in a plain build. The checked, saturating and overflowing ones decide overflow by comparisons that can't overflow, before they compute; the wrapping ones use the builtin `wrapping_*` methods, so none of them traps.
- The builtin `wrapping_add`, `wrapping_sub`, `wrapping_mul` and `wrapping_neg` are how code that means to wrap says so: hashes, random generators, checksums. They are the compiler's, not this module's, so that the standard library's own modules, which don't get the implicit ones, can use them without an import (an import costs little since [[MYLA-396]] left an imported module's cases unparsed), and so that natively each is the one instruction of the plain operator, inlined where it stands.

### How it's written

Myla has no bound that means "an integer type", so `lib/std/int.my` holds one `impl` block per width, generated by `scripts/gen_std_int.py` from one template: change the generator and run it (`--check` tells whether the file is current). Its `#test` cases, 1826 of them, are computed by Python's exact integers, an independent model of every operation, and pass interpreted and natively (`test_std_modules`).

## Float

From [[Language/Standard-library/Float]].

**std.float**

- Methods on `float64` and `float32` (D199, [[MYLA-585]]), as [[Language/Standard-library/Int]] gives the integers theirs: every program sees them without an import (D164), so numeric code reads left to right, `(a - b).abs().sqrt()` rather than `math.sqrt(math.abs(a - b))`. Its constants and free functions need an import, `import std.float as float` (a built-in type's name stays the type where a type stands, so `float` is still the type there). It imports [[Language/Standard-library/Math]], whose functions do the work.
- Other: `lerp(b, t)` (`self + (b - self) * t`), `is_nan`, `is_infinite`, `is_finite`, `to_bits` (`uint64`, a `float32`'s `uint32`; every NaN's are the one quiet NaN's, D128)
- A `float32` method computes in `float64` and rounds its result: exact for `sqrt` and the rounding methods, within the `float64` function's error for the rest. Every program sees these methods, but only one that calls a method of one of their names (or has an impl on a float type) loads the module and std.math, so it costs the others nothing (D258). A program's own method of one of these names on a float is a duplicate naming this module; another name is fine (`impl float64 { fun half(self) -> float64 { … } }`).

## List

From [[Language/Standard-library/List]].

**std.list**

- Methods on lists ([[MYLA-323]], D164): building, higher-order operations taking closures, sorting, searching a sorted list, and combinatorics. They are in `impl<T> [T]` blocks, so every list has them once the module is imported; the ones that compare elements need `T: Eq`, `T: Ord` or `T: Add`, and `join` is a method of `[str]` only. The receiver is a copy, so a method that returns a new list copies the elements only when the list is shared (copy-on-write). A method that changes its list is a `var self` method and needs a `var` place (`xs.sort()`); one that returns a new list has a past participle or a noun (`xs.sorted()`). The names are Rust's, where Rust has the operation.
- A lambda's parameter types can be left out: the receiver's element type gives them (`xs.map((x) => x * 2)`, [[MYLA-356]]).

**Building**

- `copy_within(var self, dst: int, src: int, n: int)`: Copies the `n` elements from `src` on over those from `dst` on, as if through a copy (the ranges may overlap either way, C's `memmove`); a range outside the list fails at the call. Natively, elements that hold no heap cell move as one block (MYLA-1225): 7.3 MB in about 0.3 ms

**Higher-order operations**

- `sum(zero: T) -> T`, `T: Add`: The elements added to `zero`: `xs.sum(0)`, `xs.sum(0.0)`. Myla has no zero of a generic `T`, so the caller gives it. The sum overflows as the element's `+` does (D175): `[2147483647, 1].sum(0)` is the runtime error `integer overflow` interpreted, under `myla test` and in a `--checked` build, and `-2147483648` in a plain build; for a wider sum, map to `int64` first, `xs.map((x) => x as int64).sum(0i64)`

**An iterator**

- `iter() -> ListIter<T>`: An iterator over the elements, first to last (D171): the source of a lazy pipeline of [[Language/Standard-library/Iter]], `xs.iter() |> iter.map(f) |> iter.sum(0)`. `ListIter<T>` implements `Iterator<T>`; it holds the list, which costs nothing unless one of them changes, and the next index
- The methods above stay eager (D171): `xs.map(f)` builds its list at once. Natively a pipeline of `std.iter` is faster and needs no list for each step; interpreted the eager methods are faster ([[Language/Standard-library/Iter#speed]]). A function that returns a list's iterator names its type through the module: `import std.list as list`, then `-> list.ListIter<int>` (D170).

**Sorting**

- Sorting 1 million `int`s natively (x86-64, 4 cores of a shared Xeon at 2.3 GHz, the numbers of `benchmarks/quicksort`, 2026-11-07). The times are the medians of three sets of 5 runs, which differed by up to 15 %; the instructions are exact:

### Tests

`#test` can't take a generic function or a method of a generic impl (D116), so the module's cases are test functions (D162) that call the methods on concrete lists: `myla test lib/std/list.my`, interpreted and with `--native`. The module doesn't import `std.test`, which would come into every program with it.

## Map

From [[Language/Standard-library/Map]].

**std.map**

- Methods on maps `[K: V]`, and `counts`, which counts a list's elements ([[MYLA-324]], D164). A map keeps its keys in insertion order (D105): a key written again keeps its place, one removed and added again goes last. `values` and `items` follow that order, as `keys()` and `for k in m` do. The builtin methods `len`, `contains`, `keys` and `remove` stay the builtins' (D151, [[Language/Collections-and-strings#Maps]]). `m.get(k)`, which gives an `Option`, is here: until [[MYLA-393]] it was the prelude's free function `get(m, k)`, which a file's own `get` clashed with.
- `m.iter() -> ListIter<(K, V)>`: An iterator over the same pairs, in the same order (D171): the source of a lazy pipeline of [[Language/Standard-library/Iter]], `m.iter() |> iter.filter((kv) => kv.1 > 0)`. It is `items()`'s list as `std.list`'s `ListIter`, so it holds a copy of the entries the map had when it was made
- `m.get_or(k, 0)` reads what `match m.get(k) { Some(v) => v, None => 0 }` says, the most common use of `get` in the Advent of Code solutions (14 of 29, [[MYLA-318]]). `update`'s function takes its parameter's type from the map (`(n) => n + 1`), as the value type is known from the receiver. A loop over `items()` takes each pair apart in its head, `for (k, v) in m.items()` ([[MYLA-390]]).

## Option

From [[Language/Standard-library/Option]].

**std.option**

- Methods on the prelude's `Option<T>` and `Result<T, E>` ([[MYLA-324]], D164): Rust's combinators, with Rust's names. Every one takes `self` and gives a new value; none changes its receiver. A function argument is called at most once, and only when the value is the one it is for: `unwrap_or_else`'s fallback runs only for a `None`, `map`'s function only for a `Some` or an `Ok`.

**Option**

- `o.expect(msg: str) -> T`: The value; a `None` fails with `msg`, as `panic(msg)` does, at the call: the error's position is the program's `expect(` (`#track_caller`, [[Language/Attributes-and-testing#track_caller]], [[MYLA-435]])

**Notes**

- **Lambdas:** a lambda passed to `map`, `and_then` or `map_err` takes its parameter's type from the receiver, `o.map((n) => n * 2)`, though the method's own type parameter (`U`, `F`) is still open ([[MYLA-356]]); the result fixes it. Writing the type, `(n: int64) => n * 2`, works too.

## Hash

From [[Language/Standard-library/Hash]].

**std.hash**

- The `Hasher`'s methods and wyhash ([[MYLA-327]]); the checksums, FNV-1a, CRC-32 and Adler-32, are [[Language/Standard-library/Checksum]]'s since [[MYLA-359]] (D166), as every program checks this module. The `Hasher` is what the `Hash` trait passes through (D163, [[MYLA-313]]): the struct and the trait are the prelude's, so every module can name them, and this module, which every program outside `std` has without an import (as std.str is, D164), gives the hasher its methods and the built-in types their `Hash` impls. The module imports nothing.
- `new() -> Hasher`: A hasher with the fixed seed, `with_seed(0)`
- `with_seed(seed: uint64) -> Hasher`: A hasher with its own seed
- `wyhash(s, seed: uint64) -> uint64`, `wyhash_bytes(b, seed)`: The Hasher's algorithm at once: `with_seed(seed).add_str(s).finish()`

**The Hash trait**

- A float is `Hash` (D198, [[MYLA-586]]): it adds the bits of its value as a float64, `-0.0` as `0.0`, which it equals; hashing a NaN panics with `cannot hash NaN`, and a map with a float key calls that `hash` (natively too) for exactly that check and fold. A map operation finds a NaN key first, itself or in a tuple's or a derived struct's member, and reports `cannot hash NaN` at its key in the program, interpreted and natively alike ([[MYLA-850]]); std.map's `get`, `get_or`, `update` and `counts`, and std.set's `of`, `insert`, `remove` and `contains` report it at their call (`#track_caller`). A NaN inside a list or an enum key, and `x.hash(h)` that a program calls, panic in std.hash's `hash`. A map doesn't hash its keys through the `Hasher`: an integer, `char`, `bool` or `str` key has std.rt's own hash, and natively a compound key is hashed by its parts, a type's written `hash` called (the interpreter does the same); the order of a map is its insertion order (D105), so no hash shows.

**The Hasher**

- The seed is fixed, so a hash is the same in every run, in the interpreter and natively on each target. Don't store hashes, though: once maps get a seed of their own, `new()` may change. None of these hashes is cryptographic, and with a fixed seed none resists inputs made to collide; [[MYLA-328]]'s `std.digest` has the cryptographic ones.

**Why wyhash and not SipHash-1-3**

- wyhash is about twice as fast on the integer keys that a `Hash` impl adds most, and faster on strings and long input too, where reading the bytes one at a time costs both the same. Its state is one word, while SipHash keeps four, a partial word and a length: seven words to pass back from every `add`, and the measured SipHash hasher handled only whole words. SipHash's strength is resisting collisions made on purpose, but only with a secret random key; with the fixed seed it has none, so it buys nothing here. Both versions measured gave the values of a model in Python, whose wyhash passes Zig's test vectors and whose SipHash rounds pass the reference implementation's 64 vectors of SipHash-2-4.

### How it works

The algorithm is wyhash, final version 4 (Wang Yi's, public domain; Zig's `std.hash.Wyhash` is the same). Its step is a *folded multiplication*: multiply two 64-bit words to 128 bits and xor the two halves. The state is one word:

- `with_seed(seed)` sets it up as wyhash does, `seed ^ mix(seed ^ S0, S1)`.
- `add_u64(x)` is one folded multiplication, `mix(state ^ x, S1)`, the construction of foldhash, the default hasher of Rust's hashbrown.
- `add_str(s)` runs wyhash over `s`, seeded with the state. So `with_seed(k).add_str(s).finish()` is exactly wyhash's value for `s` and `k`, and Zig's test vectors for wyhash check the Hasher as well.
- `finish()` gives the state, which a folded multiplication has just mixed.

Myla has no 128-bit integer, so the product is built from four 32 × 32-bit ones.

### Speed

Natively on x86-64, the best of five runs over 100 MB (100,000,000 bytes), on a machine shared with other work:

| Function | `str` | `[uint8]` |
| --- | --- | --- |
| The Hasher, `add_str` / `add_bytes` (wyhash) | 1496 MB/s | 1496 MB/s |

A key of two `int32`s takes 8.7 ns from `new()` to `finish()`, a 13-byte string 16.1 ns (2026-11-07, `2583648`). Every byte is read with a bounds check. std.checksum's FNV-1a, measured the same way, runs at about 950 MB/s.

### Tests

The vectors are published ones, Zig's tests of wyhash. A model of wyhash in Python, checked against those vectors, gives the rest: wyhash across its 16- and 48-byte boundaries, at every length up to 130, and over 10,000 bytes. Test functions check that the `str` and `[uint8]` forms agree and that the Hasher gives wyhash. The module's 65 cases (std.checksum has the checksums' 32) pass interpreted and natively.

## Iter

From [[Language/Standard-library/Iter]].

**std.iter**

- Lazy adapters and consumers over the prelude's `Iterator<T>` ([[MYLA-381]], D171). They are functions that take the iterator first, so a pipeline chains them with `|>` (`x |> f(y)` is `f(x, y)`). An adapter wraps the iterator before it and asks it for a value only when it needs one, so nothing is built until a consumer such as `to_list` or `sum` runs the pipeline. The sources of the built-in types are methods of the implicit modules: `xs.iter()` of [[Language/Standard-library/List]] and `m.iter()` of [[Language/Standard-library/Map]]. `range`, `repeat` and `from_fn` are here. Any type with `impl Iterator<T>` gets every adapter as soon as it has `next` ([[Language/Methods-and-traits#iterators]]).

**Sources**

- `s.iter()`, `d.iter()`, `h.iter()`, `m.iter()` of a `Set`, `Deque`, `Heap`, `SortedMap` or `SortedSet`: Their elements: a set's in insertion order, a deque's front to back, a heap's in `pop`'s order, a sorted map's or set's in key order ([[Language/Standard-library/Set]], [[Language/Standard-library/Deque]], [[Language/Standard-library/Heap]], [[Language/Standard-library/Btree]], [[MYLA-425]])
- `from_fn<S, T>(state: S, step: (S) -> Option<(T, S)>) -> FromFn<S, T>`: The values `step` gives from a state: `step(s)` is `Some((value, next state))`, or `None` to end. A closure can't change what it captures (D48, D93), so the state goes in and comes back out: `iter.from_fn((0, 1), (s) => Some((s.0, (s.1, s.0 + s.1))))` are the Fibonacci numbers
- There is no lazy iterator over a string's characters. `for c in s` loops over them without a list (D165), and a pipeline starts from `s.chars().iter()`, which makes the list of `char`s once. A lazy one in `std.str` would decode UTF-8 again in Myla, which the runtime does already for `for c in s` and `s.chars()`, and `std.str` is checked with every program ([[MYLA-359]]). Interpreted it would also be slower than `s.chars()`, which decodes in one call.

**Consumers**

- `sum(it, zero: T) -> T`, `T: Add`: The values added to `zero`: `iter.sum(0)`, `iter.sum(0.0)`, `iter.sum(V2 { x: 0, y: 0 })`. Myla has no zero of a generic `T`, so the caller gives it, as for `xs.sum(0)`. It overflows as `T`'s `+` does (D175): a trap, `integer overflow`, interpreted, under `myla test` and in a `--checked` build, a wrapped sum in a plain build; `iter.map((x) => x as int64)` before it makes the sum wider

**Types**

- A local needs no annotation, but a pipeline's type is a nest of generics, and a function that returns one spells it, through the modules' names (D170):
- There are no trait objects, so a list can't hold iterators of different kinds. A list or a map isn't an iterator itself: `xs |> iter.map(f)` is an error, "type '[int32]' does not satisfy the bound 'I: Iterator<T>' required by 'iter.map'", with the help "'[int32]' is not an Iterator: write 'xs.iter()'" ([[MYLA-383]]). `std.list`'s own methods stay eager (D171), and a thin wrapper type with methods (`iter.of(xs).map(f)`) can be added if someone asks for it.

### How it works

An adapter is a generic struct that holds the iterator it wraps and its closure, with a bounded impl, `impl<I: Iterator<T>, T, U> Iterator<U> for Map<I, T, U>`; its `next` calls the inner `next`. A closure can't keep state of its own, so what an adapter counts (`Take`'s `left`, `Enumerate`'s index, `FlatMap`'s current inner iterator) is a field of its struct. Natively each instance is compiled for its concrete types ([[Architecture/Monomorphization]]), so a pipeline is a nest of direct calls, one indirect call per closure per value.

An adapter's `next` loops with `while let Some(v) = self.inner.next()`, since a `for` would work on a copy of `self.inner` and leave it where it was. A `for` over an iterator costs only the function it is in: the checker rebuilds the bodies holding one, after the check, and leaves the rest as they are (`fill_in`, [[MYLA-382]]), so the tests of `std.list` and `std.map`, which every program checks, use `for`.

### Speed

MYLA-353's pipeline, the sum of `3x` over the even `3x` for `x` in `0..n`, `int64`, best of five on x86-64 (4 cores, 2026-11-08):

```myla fragment
iter.range(0, n) |> iter.map((x) => (x as int64) * 3) |> iter.filter((x) => x % 2 == 0) |> iter.sum(0)
```

| | Hand-written `while` loop | `iter.range(0, n) \|> …` | `xs.iter() \|> …` | Eager `xs.map(…).filter(…).sum(0)` | Building `xs` alone |
| --- | --- | --- | --- | --- | --- |
| Native, n = 10 M | 38 ms, 9 MB | 90 ms, 9 MB | 215 ms, 144 MB | 346 ms, 233 MB | 118 ms, 144 MB |
| Interpreted, n = 300 k | 1.09 s, 45 MB | 21.3 s, 45 MB | 23.6 s, 75 MB | 4.99 s, 118 MB | 1.94 s, 75 MB |

The two columns over `xs` include building the list of `n` `int64`s. Natively the pipeline over a list takes 97 ms beyond building it, the eager methods 228 ms (2.4 times as long) and 89 MB more for their two lists; from `range` it needs no list at all and is 2.4 times the hand-written loop. Interpreted it is the other way round: the pipeline from `range` takes 20 times the loop and 4.3 times the eager methods with their list built; over the list, beyond building it, the pipeline takes 21.7 s and the eager methods 3.0 s. Each `next` is an interpreted method call with its `var self` copied back, once per adapter, where the eager `map` and `filter` loop inside one call each. So `std.list`'s methods stay eager (D171), and a pipeline pays off in compiled code, or where the lists would be large or a consumer stops early.

### Tests

`#test` can't take a generic function (D116), so the module's cases are test functions (D162) that run the adapters on concrete iterators: `myla test lib/std/iter.my`, interpreted and with `--native`, on x86-64, aarch64 and wasm32. A `Strict` iterator of the tests gives 1 to `n` and fails when it is asked for one more, so `take`, `skip`, `take_while`, `zip`, `chain`, `any` and `find` are seen to ask for no value they don't need. The module imports `std.list`, `std.map` and `std.option` for its tests, all three implicit anyway, and not `std.test`.

## Set

From [[Language/Standard-library/Set]].

**std.set**

- `Set<T>`, a set of values that keeps the order in which they were inserted ([[MYLA-330]]). It is a map from its elements to `()`, so it has the map's order (D105) and its average constant time for `insert`, `remove` and `contains` ([[MYLA-310]]). The module imports nothing.
- `s.iter() -> ListIter<T>`: An iterator over the elements, in insertion order (D171)
- The order is the map's: an element inserted again keeps its place, one removed and inserted again goes last. `==` and `!=` compare two sets by their elements, in any order: `set.of([1, 2]) == set.of([2, 1])` ([[MYLA-425]]). A `Set` isn't `Hash`, so it isn't a map key or an element of another set.

**Elements**

- An element is what a map key can be: a type that is `Eq` and `Hash` (D163, [[MYLA-313]]): an integer, `char`, `bool`, `str`, a tuple or list of such, or a struct or enum that derives or implements both. The functions and methods say so, `T: Eq + Hash`.

**Making one**

- A set's element type comes from where the set goes ([[MYLA-315]]): an annotation (`var s: Set<int> = set.new()`), a field, a parameter or a return type. With nothing expected, `let s = set.new()` is an error, "cannot infer type parameter(s) T": annotate the binding. `set.of(xs)` takes its type from `xs`, unless `xs` is `[]`.

**Visiting the elements**

- `for x in s.iter()` visits the elements in insertion order, and `s.iter()` starts a pipeline of [[Language/Standard-library/Iter]] (D171, [[MYLA-425]]): `s.iter() |> iter.filter((x) => x > 2) |> iter.count()`. The iterator holds the elements as `s.items()` gives them, as a map's `iter()` holds its pairs, so changing the set afterwards doesn't change what it visits; a copy of an iterator keeps its own position. `for x in s` without `iter()` isn't a loop over the set: a `Set` isn't an iterator itself.

### Speed

Measured natively on x86-64, best of five runs:

| Work | Time |
| --- | --- |
| 1 million `insert`, then 1 million `remove`, of random `int` | 148 ms (a bare `[int: ()]` map: 153 ms) |
| Breadth-first search of a 1000×1000 grid, `Deque` and a `Set<int>` of the cells seen | 156 ms (a bare map: 141 ms) |
| The same search with a `[bool]` per cell | 19 ms |

The set costs what its map costs. When the elements are small integers, such as the cells of a grid, a `[bool]` of them is eight times faster.

## Slice

From [[Language/Standard-library/Slice]].

**std.slice**

- What a slice takes (D142, D143): the index arithmetic the interpreter and the code generator share, so every runner takes the same elements.
- `take<T>(xs: [T], …) -> [T]`, `take_str(s: str, …) -> str`, `str_whole(s: str, …) -> bool`: The elements taken, and whether a string's slice takes whole characters, no bound strictly inside a well-formed one (D174; what the interpreter and the compiler call)

## Fmt

From [[Language/Standard-library/Fmt]].

**std.fmt**

- Format specs (D139, [[Language/Collections-and-strings]]): the code every runner formats a hole's spec with, so the interpreter and every target print the same bytes, and a helper for a type implementing `Format`.
- `pad(text: str, spec: str) -> str`: `text` with the fill, alignment (left by default) and width of `spec`: `pad("x", "^5")` is `"  x  "`. A spec that isn't one is a runtime error. A gap of more than 16 characters, as a number's zeros, is filled in bulk by std.str's `repeat` ([[MYLA-546]])
- `spec_error(s: str) -> str`: Why `s` isn't a spec, `""` when it is: what native code checked at `x.format(spec)` before `spec_misfit`, kept for the seeds' code ([[MYLA-565]])
- `spec_misfit(s: str, class: int32, found: str) -> str`: Why `s` isn't a spec for a value of the class (`spec_need`'s) and the type named `found`, `""` when it fits: what native code and the interpreter check at `x.format(spec)` on a primitive `T: Format`, so a spec given at run time that isn't one or doesn't fit is reported at the call with the hole's message, `the format spec 'x' needs an integer, found 'float64'` ([[MYLA-565]], [[MYLA-792]])

## Text

From [[Language/Standard-library/Text]].

**std.text**

- What hand-written parsers and reports need beyond `split` ([[MYLA-341]]): a `Scanner` that reads a text piece by piece, `ints`, which finds every integer in a line, and text layout: word wrap, aligned columns, `indent` and `dedent`. Strings are bytes (D164): positions count bytes, and character classes are ASCII. The module builds on [[Language/Standard-library/Num]].

**Errors**

- `ScanError { kind: ScanErrorKind, pos: int, line: int, col: int }` says what wasn't found and where (D168): `pos` is the byte offset, and line and column count from 1, the column in characters, as for `std.data.json`'s and `std.data.csv`'s errors. `e.message()` gives the reason in words, and the `Format` impl writes `line:col: message`, as in the example. The line and column are counted when the error is made, so reading costs nothing for them.

**The integers in a line**

- A number out of the type's range is an `Overflow` error at the number's first byte, `1:7: integer out of range`, as the scanner's `int` gives (D184: a parser of outside input returns its error; until [[MYLA-426]] it was a runtime error). `longs` reads up to `int64`'s range. A program whose input is known to fit writes `text.ints(line)?` in a function that returns a `Result` with a `ScanError`, or `text.ints(line).expect("a line of numbers")`.

**Layout**

- `wrap` fills each line greedily. Words are the runs between ASCII whitespace, line ends included, and one space joins them, so runs of spaces and blank lines become one space. The width counts characters, as `columns`, `pad_start` and format specs do, so `"öö öö"` fits a width of 5 ([[MYLA-426]]; it counted bytes before). A word longer than the width isn't broken: it stands on a line of its own, longer than the width. A width below 1 is a runtime error. Up to the joining spaces, this is Python's `textwrap.wrap` with `break_long_words=False` and `break_on_hyphens=False`, and the comparison found the same lines for 4,000 random texts and widths.

### Speed

Natively, on a 10 MB text of 330,235 lines such as `p=<-3123,45> v=<7,-891002>` (1,320,940 integers), best of five runs:

| What | Time | Throughput |
| --- | --- | --- |
| `ints` over the whole text | 45 ms | 220 MB/s |
| `ints` over each line of `s.lines()` | 57 ms | 175 MB/s |
| A `Scanner` reading the four numbers of each line with `expect`, `long` and `skip_space` | 69 ms | 146 MB/s |
| `s.lines()` alone, for comparison | 29 ms | 340 MB/s |
| Python 3.13, `int` of each `re.findall` match | 505 ms | 20 MB/s |

A number of up to 9 digits (18 for `long` and `longs`) always fits, so these are added up in place. A longer one is handed to `std.num`, which knows the range exactly. Handing every number to `std.num` took `ints` 138 ms, as each needed a slice and a `Result`.

## What std keeps private

The standard library is a package of its own ([[Language/Modules#private-fields-and-methods]], D395): what its types keep for themselves is `priv` ([[MYLA-1484]]), so a program can't read or write it, call it, nor build such a type by a struct literal; it takes one from the module's functions (`cache.new(4)`, `net.connect(…)`). Private are

- handles and what goes with them: `task.Notifier`, `Listener`, `Channel` and `Group`, `net`'s sockets and listeners, `signal.Signals`, `window.Window` and its backends, `dbus.Bus` and `Subscription`, `process.Command` and `Child`;
- a collection's storage: `Deque`, `Heap`, `KeyedHeap`, `Set`, `SortedMap`, `SortedSet`, `BitSet`, `Lru`, `Memo`, `UnionFind`, `BigInt`, and every iterator's state;
- the state of readers, writers and hashers: `io.Buffered`, `BufferedWriter`, `MemoryStream`, the streams of `std.compress`, `std.data.csv`, `std.archive` and `std.data.xml`, `net.LineReader`, `std.digest`'s hashers;
- what a program compiles or builds step by step: `regex.Regex`, `glob.Pattern`, `args.Spec`, `http.Router`, `font.Font`'s table offsets, `i18n.Catalog`, `draw.Canvas`'s scratch and layers;
- the steps of a public method (`Heap.sift_down`, `Lru.unlink`, `Buffered.take_line`).

These stay public although a program seldom needs them: the bit and byte readers' and writers' `data`, `pos`, `next`, `acc`, `n` and `out` (a hot loop's, [[Language/Standard-library/Bytes#single-bits]]), `http.Headers.items`, `net.Resolver`'s settings, `text.Scanner`'s `text` and `pos`, the descriptors `fs.File.fd` and `io.FdStream.fd`, `draw.Path.segs`, `draw.Canvas`'s `image`, `transform`, `clip` and `masked`, `font.Font.data` and `lookups`, `i18n.Locale.data`, `imgproc.Integral.sums`, `process.Command.argv`, `task.TaskId.n`, `window.Waker.n`. Types that are plain data (`http.Request`, `time.DateTime`, `image.Image`, an error's position) have no private field.
