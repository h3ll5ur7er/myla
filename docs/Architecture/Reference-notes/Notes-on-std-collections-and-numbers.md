# Notes on std collections and numbers

What [[Architecture/Reference-notes]] describes, for the pages named below.

[TOC]

## Deque

From [[Language/Standard-library/Deque]].

**std.deque**

- `Deque<T>`, a double-ended queue ([[MYLA-330]]): it adds and takes elements at both ends in constant time, and reaches any element by its index in constant time. It is the queue too: `push_back` and `pop_front` are a queue's push and pop, and `push_back` and `pop_back` a stack's. The module imports nothing.
- `with_capacity<T>(n: int) -> Deque<T>`: An empty deque whose first push makes room for `n` elements, so that it doesn't grow again before it holds more. A negative `n` or one past 2^30 (1073741824, the most elements a deque holds) is a runtime error naming it (D184)
- `d.iter() -> DequeIter<T>`: An iterator over the elements, front to back (D171)
- A deque's element type comes from where it goes ([[MYLA-315]]): an annotation (`var q: Deque<int> = deque.new()`), a field, a parameter or a return type. With nothing expected, `let d = deque.new()` is an error, "cannot infer type parameter(s) T": annotate the binding. `for x in d.iter()` visits the elements front to back without making a list, and `d.iter()` starts a pipeline of [[Language/Standard-library/Iter]] (D171, [[MYLA-425]]); the iterator holds the deque as it was when `iter()` was called, and a copy of it keeps its own position. A deque holds at most 2^30 elements, the most slots a power of two in an `int` gives: a push past them is a runtime error. `grow`, a method of `Deque`, is the deque's own step, which a push takes when every slot is taken; a program has no need of it.

**Speed**

- Measured natively on x86-64, best of five runs (2026-11-07, `90177ad`):

## Heap

From [[Language/Standard-library/Heap]].

**std.heap**

- Binary heaps, the priority queues ([[MYLA-330]]). `Heap<T>` holds values of an ordered type and gives the least first, or the greatest; `KeyedHeap<T>` holds values of any type by an `int64` priority, as Dijkstra's algorithm and A* want them. The module imports nothing.
- `h.iter() -> HeapIter<T>`: An iterator over the elements in the order `pop` gives them, lazily: each step pops a copy of the heap, in O(log n), and `h` stays as it is (D171)
- Values of equal priority, or equal values, come out in no set order. A keyed heap gives the least priority first; for the greatest, push `-priority`. `sift_down`, a method of `Heap`, is the heap's own step, which `pop` and `of` take; a program has no need of it. `for x in h.iter()` visits the elements least first (greatest first for a max-heap), and `h.iter() |> iter.take(k)` gives the `k` least in O(n + k log n) without sorting the rest ([[MYLA-425]]): the iterator pops its own copy of the heap, which the first step copies as the heap is shared until then.
- A heap's element type comes from where it goes ([[MYLA-315]]): an annotation (`var h: Heap<int> = heap.new()`), a field, a parameter or a return type. With nothing expected, `let h = heap.new()` is an error, "cannot infer type parameter(s) T": annotate the binding. Expecting a `Heap<P>` of a type `P` without `Ord` is an error too, as `T: Ord` is checked against what the expected type fixes. A struct can't carry a bound, so the bound is on the functions and on the methods' `impl`.

**Elements**

- A `Heap<T>` takes the integers, the floats, `char`, `str` (byte-wise, [[MYLA-318]]) and any type that implements `Ord` (`fun cmp(self, other: Self) -> int`). A `KeyedHeap<T>` holds values of any type by a priority.

**A max-heap**

- a generic `impl<T: Ord> Ord for Reverse<T>` didn't link natively when the heap was built (an operator on a generic impl, fixed by [[MYLA-367]]); it works now, but the flag needs no wrapper type.

**Speed**

- Measured natively on x86-64, best of five runs, against the `Heap` of the Advent of Code solutions (a keyed heap that swaps; 2026-11-07, `90177ad`):

## Btree

From [[Language/Standard-library/Btree]].

**std.btree**

- A sorted map and a sorted set ([[MYLA-343]]). `SortedMap<K, V>` keeps its keys in order, so it finds the greatest key below a value, the least above it, or every key in a range; `SortedSet<T>` is a sorted map to `()`. Both are B+ trees, and their keys are of any ordered type (`K: Ord`). The module imports std.list and std.option.
- `m.iter() -> SortedMapIter<K, V>`: An iterator over the keys with their values, in order (D171)
- `s.iter() -> SortedSetIter<T>`: An iterator over the elements, in order (D171)
- A range is half-open, as Myla's ranges are: `m.range(10, 20)` holds 10 and not 20. `for x in s.iter()` and `for (k, v) in m.iter()` visit the tree in order, a leaf at a time, without making a list ([[MYLA-425]]): over a million entries natively 7 to 9 ms against 12 to 16 ms for `items()`. `iter()` starts a pipeline of [[Language/Standard-library/Iter]] (D171); the iterator holds the tree as it was when `iter()` was called, and a copy of it keeps its own position.

**Keys**

- A key is of any type that is `Ord`: the integers, the floats, `char`, `str` (byte by byte, D165), and a type with an `impl Ord` of its own (`fun cmp(self, other: Self) -> int`). Two keys are the same key when neither is less than the other, so a type's own `cmp` decides it: a `cmp` that returns 0 for two different values makes them one key, and `insert` replaces the value (the key stays the first one inserted). A float NaN is neither less nor greater than anything, so don't use it as a key.

**Making one**

- A map's types come from where it goes ([[MYLA-315]]): an annotation (`var m: SortedMap<str, int> = btree.new()`), a field, a parameter or a return type. With nothing expected, `let m = btree.new()` is an error, "cannot infer type parameter(s) K, V": annotate the binding. `of` and `set_of` take their types from their list, unless it is `[]`. A sorted map or set is a value: a copy changes on its own, and its first change copies the list of nodes, then each node it writes.

**Speed**

- Measured natively on x86-64, best of five runs, with a million random `int` keys (a few repeat), 2026-11-08, `d0e4f0c`:

## Bitset

From [[Language/Standard-library/Bitset]].

**std.bitset**

- `BitSet`, a set of small non-negative integers that takes a bit for each ([[MYLA-342]]). The integer `i` is bit `i % 64` of the word `i / 64`, a `uint64`, so a set of the integers below n takes n / 8 bytes and the set operations work 64 integers at a time. A set is growable, making room for whatever is inserted, or fixed, holding 0 to n - 1. The module imports `std.int`, for `leading_zeros` and `trailing_zeros`.
- `used`, `past`, `trim` and `reserve` are the set's own steps (the words in use; whether the set can't hold an integer; the zero words dropped; room made), public only because a method can't be private yet ([[MYLA-433]]); a program has no need of them.

**Visiting the integers**

- `for i in b.iter()` visits them in order, without the list `b.items()` makes ([[MYLA-553]]): `b.iter()` is a `BitSetIter`, an `Iterator<int>` (D171) that holds the set as it was and a copy of which keeps its own position, so it goes into a pipeline of [[Language/Standard-library/Iter|std.iter]] too, `b.iter() |> iter.filter((i) => i % 2 == 0) |> iter.count()`. `next_from` does without either:
- `for i in b` isn't possible: a `BitSet` isn't an iterator itself (D171), and the checker's message says to write `b.iter()` (`help: 'bitset.BitSet' is not an Iterator: write 'b.iter()'`).

**Speed**

- Measured natively on x86-64, best of five runs (2026-11-08, `38c1555`):
- A `[bool]` is faster for one bit at a time, where each `BitSet` call checks its bounds; the bit set takes a bit per integer (1.25 MB for 10 million) and does the set operations a word at a time. The highest and lowest bits of a word are std.int's `leading_zeros` and `trailing_zeros` ([[MYLA-396]]). The counting is a SWAR popcount, the module's own: std.int's `count_ones` is the same, but the native backend inlines only a module's own functions, and through a call to it `popcount` took a quarter longer (156 against 125 ms for 2^26 words, [[MYLA-368]]).

## Graph

From [[Language/Standard-library/Graph]].

**std.graph**

- Searches of a graph given by its neighbour function ([[MYLA-342]]): breadth-first and depth-first search, Dijkstra's algorithm, A*, topological sort and connected components. No graph is stored. A search asks `next(u)` for the nodes the edges from `u` lead to, when it reaches `u`, so the graph can be a grid, a puzzle's states or a list of edges, and only the part a search reaches is made. The module imports `std.deque`, `std.heap` and `std.list`.
- `GraphError`: `Cycle`: no topological order exists. It has `message()` and implements `Format` (D168)

**Nodes and edges**

- A node is any type a map key can be, `T: Eq + Hash` (D163, D167): an integer, a string, a tuple such as a grid position `(x, y)` or a state `((x, y), dir)`, or a struct that derives both. A weighted edge is a `(node, weight)` pair. A weight is an `int64`: a path's cost is a sum, which can pass the 2³¹ of an `int`, and [[Language/Standard-library/Heap]]'s `KeyedHeap` orders by `int64`. Weights must not be negative: a negative one is a failure in `dijkstra`, `dijkstra_path`, `astar` and `dijkstra_dense` (`dijkstra: edge weight -3 is negative`), where a cycle of negative cost made the search go on for ever ([[MYLA-425]]). A path whose cost passes `int64`'s range is a failure too, and so is a cost plus `h` that does in `astar` (D184).

**The orders**

- `bfs` and `dijkstra` return maps in the order they settle the nodes (D105): `d.keys()` lists the nodes by distance.

**Dense nodes**

- `bfs` and `dijkstra` keep a map keyed by node, which costs a hash and a probe per edge. `bfs_dense` and `dijkstra_dense` take nodes numbered 0 to n - 1 and keep lists instead. A `start` or a neighbour outside them is a failure that names it (`bfs_dense: node 2 has a neighbour 3, out of range for 3 nodes`), and so is a negative `n` (D184, [[MYLA-550]]); with no nodes the result is empty whatever the start. On a grid, [[Language/Standard-library/Grid]]'s `index` and `pos` number the cells; a state such as a cell and a direction numbers as `index(p) * 4 + dir`.

**Speed**

- Measured natively on x86-64, best of five runs, on a 1000×1000 grid (2026-11-08, `38c1555`):

## Grid

From [[Language/Standard-library/Grid]].

**std.grid**

- `Grid<T>`, a two-dimensional array of cells with a width and a height ([[MYLA-342]]). It reads a grid from text and prints it back, reaches a cell by its position with a bounds check, and gives the 4 or 8 neighbours of a cell. The searches of [[Language/Standard-library/Graph]] take it as their graph. The module imports std.list and std.option.
- `new<T>(width: int, height: int, fill: T) -> Grid<T>`: A grid of `width` by `height` cells, each `fill`. A negative size, or more than 2147483647 cells, is a failure (D184)
- `g.iter() -> ListIter<T>`: An iterator over the cells, row by row (D171, [[MYLA-553]]): `for c in g.iter()`, or a pipeline of [[Language/Standard-library/Iter: std.iter]]; the `i`th cell is at `g.pos(i)`. It is `g.cells.iter()`, holding the grid as it was
- `g.row(y: int) -> [T]`, `g.column(x: int) -> [T]`: The cells of a row, left to right; of a column, top to bottom. A `y` or an `x` out of bounds is a failure, for both alike ([[MYLA-425]])
- `GridError` has `message()` and implements `Format`, so `print(e)` shows the message (D168).
- `Grid<T>` derives `Eq` and `Hash` ([[MYLA-379]]): `a == b` when the sizes and the cells are equal (`T: Eq`), and a grid of `Hash` cells is a map key, a search's state of a whole grid (`[Grid<char>: int]`).

**Positions**

- A position is an `(int, int)` tuple `(x, y)`. `x` counts columns from the left, `y` rows from the top, so "up" is `y - 1`, as the text reads. A tuple is a map key and a `Set` element as it is (D163), it is written and taken apart without an import (`(x + 1, y)`, `let (x, y) = p`), and it is the node a search of `std.graph` over the grid wants.
- A `#derive(Eq, Hash)` struct `Pos { x, y }` was the other choice. It gives names (`p.x`) and could have methods, but its literal `Pos { x: 1, y: 2 }` needs a `from std.grid import Pos` (D170 covers types, not literals), and it isn't faster: a breadth-first search over a 1000×1000 grid keyed by each took 461 to 477 ms with tuples and 465 to 504 ms with the struct.

**Limits**

- `print(g)` and `f"{g}"` aren't possible: a `Format` impl on the generic `Grid<T>` doesn't link natively ([[MYLA-367]]); write `print(g.text())`.
- `for c in g` isn't possible: a grid isn't an iterator itself (D171), and the checker's message says to write `g.iter()` for the cells; `for p in g.positions()` visits the positions.

## Unionfind

From [[Language/Standard-library/Unionfind]].

**std.unionfind**

- `UnionFind`, disjoint sets of the integers 0 to n - 1 ([[MYLA-342]]). It joins two sets and tells whether two integers are in the same one, in nearly constant time each. The module imports nothing.
- Every method but `len` and `sets` needs a `var` place (see below). An integer outside 0 to `len() - 1` is a failure that names the method and the integer, `unionfind.find: element 3 is out of range for 3 elements`, and `new` of a negative number is one too (D184, [[MYLA-550]]; they were a list's index error).

**Speed**

- Measured natively on x86-64, best of five runs: `new(1000000)`, a million `union`s of random pairs, then a `find` of each integer: 82 ms (2026-11-08, `38c1555`).

## Cache

From [[Language/Standard-library/Cache]].

**std.cache**

- An LRU cache, `Lru<K, V>`, and memoising, `Memo<K, V>` ([[MYLA-404]]). A key is what a map key can be: a type that is `Eq` and `Hash` (D163), so `K: Eq + Hash`. The module imports `std.map`.

**`Lru<K, V>`**

- `c.iter() -> LruIter<K, V>`: An iterator over the entries in that order, without the list `items()` makes (D171, [[MYLA-553]]): `for (k, v) in c.iter()`, or a pipeline of [[Language/Standard-library/Iter: std.iter]]. Visiting isn't using: the order stays. It holds the cache as it was, and a copy keeps its own position

**`Memo<K, V>`**

- The step can be written where it is given, as a block after the call (D320) holding a lambda whose parameters' types then come from `recursive`'s, once its type arguments are named (from a block alone they aren't inferred):

**How it works**

- An `Lru` is a doubly linked list of indices, as Myla has no references: an entry lives in a slot of four lists (its key, its value, and the slots before and after it in the recency order, -1 at the ends), a map takes a key to its slot, and `head` and `tail` are the most and the least recently used slot. `get` moves the slot to the head; `put` of a new key into a full cache takes the tail's slot, `remove` puts its slot on a free list for the next `put`. Each is one or two map operations and a few index writes: constant time on average ([[MYLA-310]]'s removal). The slots never outnumber the capacity, and a slot keeps its old key and value until it is written again: a generic `V` has nothing else to fill it with.
- Measured natively on x86-64 with [[Language/Standard-library/Bench]] (median of 5, 1 million operations on random keys, 2026-11-09, `4cdb0af`):

## Num

From [[Language/Standard-library/Num]].

**std.num**

- Numbers from text and back ([[MYLA-79]], [[MYLA-331]]). Integers are read in any radix from 2 to 36 and for `int32`, `int64` and `uint64`, with a `ParseIntError` that says why a string isn't one; they are written in any radix, hex and binary with a width. The float conversions are exact, computed in integers, so every implementation gives the same result; the self-hosted compiler converts its float literals with the same code. A decimal is read by its first 19 significant digits and a 128-bit approximation of its power of ten (the Eisel–Lemire algorithm, as Go's, Rust's and fast_float's), with one float64 multiplication or division when both factors are exact (Clinger's fast path, `parse_float` only), and in big integers only where those can't decide the rounding: within about 2^-64 of a halfway point between two floats ([[MYLA-843]]).

**Integers from text**

- `e.message()` says it in words: `no digits`, `not a digit at byte 1`, `out of range`; `f"{e}"` writes the same (D168, [[MYLA-425]]).

**Integers to text**

- A number with more digits than the width keeps them all; a long padding goes in 4,096 zeros at a time, into a string made for it ([[MYLA-546]]); a negative width is a runtime error, `to_hex: width -3 is negative` (D184, [[MYLA-425]]). There is no prefix: write `"0x" + num.to_hex(n)`. Zero is `0`. A radix outside 2 to 36 is a runtime error. `format("{:x}", n)` and `format("{:08b}", n)` do the same for hex and binary ([[Language/Standard-library/Fmt]]), but write a negative number in two's complement (`ffffffffffffff01` for an `int64` -255), where `to_radix` writes `-ff`.

**Floats**

- `format_fixed(x: float64, prec: int32) -> str`: `x` with `prec` digits after the point, rounded on its exact binary value, ties to even: `2.67` for `(2.675, 2)` (D139). A negative `prec` is a runtime error
- `decimal_bits(m: uint64, e: int32) -> uint64`: The bits of the float64 nearest `m` × 10^`e`: `f64_literal_bits` without the text, which std.rt's printing reads its candidate digits back by ([[MYLA-849]])
- `shortest_digits(bits: uint64) -> (uint64, int32)`: The shortest decimal `(m, e)`, `m` × 10^`e` without trailing zeros in `m`, of a positive finite float64's bits (`(0, 0)` for zero): the fewest digits that read back, the nearest of them, the even one of two as near, as Python's repr; by Schubfach, a 126-bit power of ten with sticky rounding and no reading back ([[MYLA-911]]): `(3800032974362635, -324)` for the bits 769135236653079
- `shortest_digits32(bits: uint32) -> (uint64, int32)`: The same for a positive finite float32's bits, a decimal read back by rounding it to the float32 directly (Java's `Float.toString`, numpy's repr): `(1, -1)` for `0.1f32`'s bits 1036831949. `print` writes these digits but for two of the 2^31 float32s, where D155's reading (as a float64, then rounded) makes them read back otherwise ([[MYLA-1080]])
- `format("{}", x)` writes a float as `print` does, in its shortest round-trip form (`0.1`, `1e300`, D155); `format_float` is Python's `repr` of it (`1.0`, `1e+300`), with `print`'s digits ([[MYLA-849]]: it rounded the exact decimal to each count of digits and so wrote 17 where 16 read back, for a power of two whose nearest 16 digits are below it and read back as the float below).

**Speed**

- `json.parse` of 300 kB of one number repeated, natively, before and after [[MYLA-843]] (2026-11-18, over 3add216; a shared machine):
- Printing a float of random bits took 3.4 M instructions natively and takes 7,500 now (callgrind, 200 floats: 674.6 M before, 1.94 M after, 0.44 M of them the program's own, same date and commit; [[MYLA-849]]).

## Math

From [[Language/Standard-library/Math]].

**std.math**

- Mathematical functions on `float64` ([[MYLA-248]]). Every program also has them as methods of both float types, `x.sqrt()`, `y.atan2(x)`, without an import: [[Language/Standard-library/Float]] (D199). `sqrt` is the processor's correctly rounded square root. The rest is written in Myla after fdlibm (the reference implementation behind most C math libraries), so the interpreter and native code give bit-identical results. `tests/burn/test_math.py` holds each to its stated error against the C library, NaN, the infinities and signed zeros included.
- `exp(x)`, `ln(x)`, `log2(x)`, `log10(x)`, `pow(x, y)`: Within 1 ulp; `log2` is exact for powers of two, `log10` for powers of ten up to 10²² (FreeBSD's `log10`, which keeps its digits near 1, [[MYLA-796]]), `ln(0)` is `-inf`, `ln(-1)` NaN
- `sinh(x)`, `cosh(x)`, `tanh(x)`: Within 2 ulp, from `expm1`; `sinh` and `cosh` finite up to 710.4758600739439, `tanh` ±1 from ±22 on; zeros keep their sign ([[MYLA-796]])
- `abs(x)`, `copysign(x, s)`, `trunc(x)`, `floor(x)`, `ceil(x)`, `round(x)`: Exact; `round` takes halves away from zero, zeros keep their sign; `copysign` reads a NaN `s` as positive (D128)
- `ldexp(x, k)`: x·2^k, in at most three steps whatever `k` (past ±2100 the result is the overflow or the underflow, as fdlibm's `scalbn` has it, [[MYLA-580]])
- `to_bits(x) -> uint64`, `from_bits(b) -> float64`: The IEEE 754 bits of a float and back; every NaN gives `0x7FF8000000000000`, so its sign and payload, which differ between processors, can't be seen (D128)

## Bigint

From [[Language/Standard-library/Bigint]].

**std.bigint**

- Integers of any size ([[MYLA-345]]). A `BigInt` is a sign and a magnitude of 32-bit limbs. It has the operators `+ - * / %` and `< <= > >=`, `==`, a hash, so it can be a map key, and `Format`. It is read and written in any radix from 2 to 36, and big numbers are multiplied, divided, read and written faster than in quadratic time. The module imports [[Language/Standard-library/Fmt]], and std.list (`filled`, `extend`).

**Arithmetic**

- A number holds at most 2^26 - 1 limbs of 32 bits (2,147,483,616 bits, 256 MiB), so its bit length, and the position of any of its bits, is an `int` ([[MYLA-550]]: `from_int(5i64).shl(2147483646).bit_len()` was -2147483647 in a plain build and an overflow checked). An operation whose result would be larger is a runtime error (D184): `shl` and `pow` say so before they compute, naming the shift or the exponent (`bigint.shl: a shift of 2147483646 makes more than 2147483616 bits`), a product of operands that are together too long is `bigint: a product of more than 2147483616 bits`, and any other result `bigint: a number of more than 2147483616 bits`.

**Comparing, hashing, converting**

- `a.mag_u64()`, the low 64 bits of the magnitude, is the step `to_uint64` and `hash` share, public only because a method can't be private yet ([[MYLA-433]]); a program has no need of it.

## Random

From [[Language/Standard-library/Random]].

**std.random**

- Pseudo-random numbers from a seeded generator ([[MYLA-337]]). An `Rng` is a value: a program that wants the same numbers on every run seeds it, `random.seeded(42)`, and one that wants others each time seeds it from the system, `random.from_os()`. It isn't for secrets: anyone who sees four of its numbers can work out the rest. The module imports nothing; [[Language/Standard-library/Uuid]] builds on it.
- `seeded(seed: uint64) -> Rng`: A generator whose state SplitMix64 makes from `seed`: the same seed gives the same numbers, on every target and in the interpreter. Any seed is good, 0 too
- `from_os() -> Rng`: A generator seeded from 32 bytes of the system's entropy (`__random_bytes`: getrandom(2), WASI's `random_get`), so other numbers on every run. A system that gives none is a failure, not an `Err`: no program can go on without entropy, as with Rust's `thread_rng` and Python's `os.urandom` (an exception to D164 (3), the owner's choice, [[MYLA-337]])

**How it works**

- `seeded(n)` fills the four words with four outputs of SplitMix64 started at `n`, as xoshiro's authors recommend: a seed of a few bits still gives a state of well-mixed bits, never all zero. `from_os()` takes the words from the system; an all-zero state, the one xoshiro can't leave, has a chance of 2^-256 and becomes `seeded(0)`.
- The tests pin the outputs of the reference C code (`splitmix64.c`, `xoshiro256starstar.c`): SplitMix64's first five numbers for the seed 1234567, xoshiro256**'s first ten for the state 1, 2, 3, 4 (as the Rust crate `rand_xoshiro` pins them too), and for `seeded`, `int_in`, `float`, `boolean` and `shuffled`, the numbers of a port of that code. Test functions check that a shuffle is a permutation, that the orders of three elements, the faces of a die and `choice`'s elements come up as often as each other over many draws, and that `int_in` puts a third of its draws in the first third of a range of 3 × 2^30, where a modulo would put half.

**Speed**

- Measured natively on x86-64, best of five runs (2026-11-08, `a1e0269`):

## Algebra

From [[Language/Standard-library/Algebra]].

**std.algebra**

- The traits of a type's distinguished values (D201, [[MYLA-587]]): `Zero` (`fun zero() -> Self`, the additive identity), `One` (`fun one() -> Self`, the multiplicative one; a vector's all ones) and `Identity` (`fun identity() -> Self`, what `*` leaves unchanged for a matrix or a rotation). They are functions without `self` (D172), called on a type, `int.zero()`, `Vec3.zero()`, `Mat4.identity()`, or on a type parameter bounded by the trait, `T.zero()`. Every integer and float type implements `Zero` and `One` here; [[Language/Standard-library/Vector]], [[Language/Standard-library/Matrix]] and [[Language/Standard-library/Quaternion]] implement them for theirs. `sum(xs)` and `product(xs)` fold a list from `T.zero()` and `T.one()`.

## Vector

From [[Language/Standard-library/Vector]].

**std.vector**

- Vectors of `float64` (D201, [[MYLA-587]]); `std.vector32` is the same module in `float32` (`vector32.Vec3`), both generated from one template by `scripts/gen_std_linalg.py`. `Vec2`, `Vec3` and `Vec4` have the fields `x`, `y`, `z`, `w` and are made by `vec3(x, y, z)`, `splat3(s)`, `Vec3.zero()` and `Vec3.one()` ([[Language/Standard-library/Algebra]]); `Vector` has any length, made by `vector([…])`, `zeros(n)` or `filled(n, v)`, and its operators check that the lengths agree (`vector lengths differ: 2 and 3`).
- Operators (D200): `+ - * /` between two vectors by component, `v * s`, `s * v`, `v / s`, `-v`, `v[i]`, `v[i] = s`, and the compound forms
- Vectors are `Eq` and `Hash` (map keys, D198) and print as `(1, 2, 3)`, a `Vector` as `[1, 2, 3]`.

**JSON**

- Vectors are JSON arrays, as glTF writes them (D206): a `Vec3` is `[1.0, 2.0, 3.0]`, a `Vector` the array of its elements. So a `#derive(Json)` struct with a `Vec3` field reads a document's `"translation": [1, 2, 3]`. An array of another length, or an element that isn't a number, is an error with its path ([[Language/Standard-library/Json]]); a `null` reads as NaN, which std.json writes as `null`, as JavaScript does ([[MYLA-796]]). A vector prints as `(1, 2, 3)`, a spec applied to each component (`f"{v:.2}"` is `(1.00, 2.00, 3.00)`); a `Vector`'s index outside it is a runtime error that names both (`index 5 out of range for a vector of 2`).

**Speed**

- `benchmarks/linalg_std.my` times the library against the same work written by hand with `std.bench`, natively on x86-64 (2026-11-13, `3bcafb0`, the fastest run of each; this 4-core machine was shared with other work, and its medians varied by up to a third between runs):

## Matrix

From [[Language/Standard-library/Matrix]].

**std.matrix**

- Matrices of `float64` (D201, [[MYLA-587]]); `std.matrix32` is the same module in `float32`. `Mat2`, `Mat3` and `Mat4` are **column-major**: their fields are the columns, `x_axis`, `y_axis`, `z_axis`, `w_axis` (vectors of [[Language/Standard-library/Vector]]), and a matrix multiplies a **column vector**, `m * v`, so in `a * b * v` the transform `b` comes first. `m[(row, col)]` is an element, `m[i]` a column (D200). They are made by `mat3(c0, c1, c2)` (columns), `mat3_from_rows(r0, r1, r2)`, `Mat3.identity()` and `Mat3.zero()` ([[Language/Standard-library/Algebra]]), and the transforms below, all right-handed. `Matrix` has any shape, its elements in one column-major list, its operators checking the shapes (`matrix shapes don't fit: 2x3 * 2x3`).

**JSON**

- `MatN.inverse` is the adjugate over the determinant, `None` when the determinant is 0 or the inverse isn't finite ([[MYLA-796]]): an exactly singular matrix of small integers has a determinant of exactly 0, which elimination, whose pivots round, didn't see (a `Mat4` of rank 3 got elements of -4.5e15). Where the determinant under- or overflows, the matrix is first scaled by a power of two that brings its largest element near 1, so the identity times 1e-200 has its inverse; a `std.matrix32` matrix is inverted in float64. A matrix singular only by its elements' rounding may still get one of huge elements, as in every library that inverts by the determinant (glam) or by its pivots (LAPACK).
- A `Matrix`'s shape is counted in int64: `matrix`, `zero_matrix`, `identity` and `*` give a runtime error for a shape past what a list holds (`a 65536x65536 matrix takes 4294967296 elements, more than a list holds`), and JSON's an error at `$.data` (D184). Matrices print by rows, a spec applied to each element (`f"{m:.1}"`).
- A matrix is the JSON array of its elements column by column, as glTF writes a node's `"matrix"` (D206): a `Mat4` is 16 numbers, the translation in the 13th to 15th. A `Matrix` is `{"rows": 2, "cols": 3, "data": […]}`, its data column by column too; data that doesn't fit the shape is an error at `$.data`.

**Speed**

- `benchmarks/linalg_std.my`, natively on x86-64 (2026-11-13, `3bcafb0`, the fastest run of each, on a shared 4-core machine):

## Quaternion

From [[Language/Standard-library/Quaternion]].

**std.quaternion**

- Rotations of 3D space as `float64` quaternions (D201, [[MYLA-587]]); `std.quaternion32` is the same module in `float32`. `Quat` has the fields `x`, `y`, `z` (the vector part) and `w`, and is made by `from_axis_angle(axis, angle)`, `from_rotation_x/y/z(angle)`, `from_euler_xyz(x, y, z)` (x first, then y, then z), `quat(x, y, z, w)` and `Quat.identity()` ([[Language/Standard-library/Algebra]]). `a * b` rotates by `b` first, as matrices do ([[Language/Standard-library/Matrix]]), and `q * v` rotates the `Vec3` `v`.
- A quaternion is the JSON array `[x, y, z, w]`, as glTF writes a node's `"rotation"` (D206, [[Language/Standard-library/Matrix#json]]); a decoded one isn't normalized.
