# Notes on std collections and numbers

What [[Architecture/Reference-notes]] describes, for the pages named below.

[TOC]

## Deque

From [[Language/Standard-library/Deque]].

**std.collections.deque**

- `Deque<T>`, a double-ended queue ([[MYLA-330]]): it adds and takes elements at both ends in constant time, and reaches any element by its index in constant time. It is the queue too: `push_back` and `pop_front` are a queue's push and pop, and `push_back` and `pop_back` a stack's. The module imports nothing.
- `with_capacity<T>(n: int) -> Deque<T>`: An empty deque whose first push makes room for `n` elements, so that it doesn't grow again before it holds more. A negative `n` or one past 2^30 (1073741824, the most elements a deque holds) is a runtime error naming it (D184)
- `d.iter() -> DequeIter<T>`: An iterator over the elements, front to back (D171)
- A deque's element type comes from where it goes ([[MYLA-315]]): an annotation (`var q: Deque<int> = deque.new()`), a field, a parameter or a return type. With nothing expected, `let d = deque.new()` is an error, "cannot infer type parameter(s) T": annotate the binding. `for x in d.iter()` visits the elements front to back without making a list, and `d.iter()` starts a pipeline of [[Language/Standard-library/Iter]] (D171, [[MYLA-425]]); the iterator holds the deque as it was when `iter()` was called, and a copy of it keeps its own position. A deque holds at most 2^30 elements, the most slots a power of two in an `int` gives: a push past them is a runtime error. `grow`, a method of `Deque`, is the deque's own step, which a push takes when every slot is taken; a program has no need of it.

### How it works

A deque is a ring buffer: a list of slots whose length is a power of two, the slot of the front element and the number of elements. The element `i` places from the front is in the slot `(head + i) & (slots - 1)`, so the elements can wrap around the end of the list. When every slot is taken, the next push doubles the slots, in amortized constant time.

A generic `T` has no value to fill an empty slot with, so the slots of a new buffer hold copies of the first element pushed, and a doubling appends a copy of the slots as they are, which also puts the elements that wrapped around after the others again. A slot keeps its value until it is written again: what a deque holds on to is bounded by its slots, as what a list holds is by its capacity. The first growth makes 4 slots, or the power of two that `with_capacity(n)` asks for.

A ring buffer was measured against two stacks (a reversed list for the front, a list for the back, half of one moved to the other when it runs out): the stacks were faster at filling a deque with a million elements and emptying it (8 against 11 ms, best of five), the ring buffer at the steady traffic of a search, where elements come and go (a million pops and pushes with a thousand in the queue: 4 against 6 ms, with strings 7 against 11 ms). The ring buffer also reaches an element by index without a branch, and a search is what a deque is for.

### Speed

Measured natively on x86-64, best of five runs (2026-11-07, `90177ad`):

| Work | Time |
| --- | --- |
| 1 million `push_back`, then `pop_front` until empty | 7 ms |
| 1 million `push_front`, then `pop_front` until empty | 6 ms |
| The list and head index that Advent of Code solutions used as a queue, the same work | 6 ms |
| Breadth-first search of a 1000×1000 grid with a `[bool]` per cell | 19 ms (the Advent of Code queue: 19 ms) |

## Heap

From [[Language/Standard-library/Heap]].

**std.collections.heap**

- Binary heaps, the priority queues ([[MYLA-330]]). `Heap<T>` holds values of an ordered type and gives the least first, or the greatest; `KeyedHeap<T>` holds values of any type by an `int64` priority, as Dijkstra's algorithm and A* want them. The module imports nothing.
- `h.iter() -> HeapIter<T>`: An iterator over the elements in the order `pop` gives them, lazily: each step pops a copy of the heap, in O(log n), and `h` stays as it is (D171)
- Values of equal priority, or equal values, come out in no set order. A keyed heap gives the least priority first; for the greatest, push `-priority`. `sift_down`, a method of `Heap`, is the heap's own step, which `pop` and `of` take; a program has no need of it. `for x in h.iter()` visits the elements least first (greatest first for a max-heap), and `h.iter() |> iter.take(k)` gives the `k` least in O(n + k log n) without sorting the rest ([[MYLA-425]]): the iterator pops its own copy of the heap, which the first step copies as the heap is shared until then.
- A heap's element type comes from where it goes ([[MYLA-315]]): an annotation (`var h: Heap<int> = heap.new()`), a field, a parameter or a return type. With nothing expected, `let h = heap.new()` is an error, "cannot infer type parameter(s) T": annotate the binding. Expecting a `Heap<P>` of a type `P` without `Ord` is an error too, as `T: Ord` is checked against what the expected type fixes. A struct can't carry a bound, so the bound is on the functions and on the methods' `impl`.

**Elements**

- A `Heap<T>` takes the integers, the floats, `char`, `str` (byte-wise, [[MYLA-318]]) and any type that implements `Ord` (`fun cmp(self, other: Self) -> int`). A `KeyedHeap<T>` holds values of any type by a priority.

**A max-heap**

- a generic `impl<T: Ord> Ord for Reverse<T>` didn't link natively when the heap was built (an operator on a generic impl, fixed by [[MYLA-367]]); it works now, but the flag needs no wrapper type.

### How it works

A heap is a list in which each element comes before its children, at `2i + 1` and `2i + 2`, so the first element is the one `pop` takes. `push` appends and moves the parents that the new element comes before one level down until its place is found; `pop` takes the first element and does the same from the root with the last one. Both move a hole rather than swap, one write per level. `of` is Floyd's construction: each element that has children is sifted down, the last first, which is O(n) in all. A `KeyedHeap` keeps its priorities and values in two lists side by side, so the comparisons read only `int64`s: faster than one list of `(int64, T)` pairs for small values (242 against 262 ms for a million pushes and pops of `int`) and the same for strings.

### Speed

Measured natively on x86-64, best of five runs, against the `Heap` of the Advent of Code solutions (a keyed heap that swaps; 2026-11-07, `90177ad`):

| Work | Time |
| --- | --- |
| 1 million random `int`s: `push` each, then `pop` until empty, `Heap<int>` | 183 ms |
| The same, a max-heap | 179 ms |
| `of` the million, then `into_sorted` | 177 ms |
| The same million pushes and pops, `KeyedHeap<int>` | 235 ms (Advent of Code's: 293 ms) |
| Dijkstra on a random graph of 100 000 nodes and 1 million edges, `KeyedHeap<int>` | 111 ms (Advent of Code's: 135 ms) |
| The same with a `Heap<Step>`, a struct with its own `cmp` | 169 ms |

## Btree

From [[Language/Standard-library/Btree]].

**std.collections.btree**

- A sorted map and a sorted set ([[MYLA-343]]). `SortedMap<K, V>` keeps its keys in order, so it finds the greatest key below a value, the least above it, or every key in a range; `SortedSet<T>` is a sorted map to `()`. Both are B+ trees, and their keys are of any ordered type (`K: Ord`). The module imports std.list and std.option.
- `m.iter() -> SortedMapIter<K, V>`: An iterator over the keys with their values, in order (D171)
- `s.iter() -> SortedSetIter<T>`: An iterator over the elements, in order (D171)
- A range is half-open, as Myla's ranges are: `m.range(10, 20)` holds 10 and not 20. `for x in s.iter()` and `for (k, v) in m.iter()` visit the tree in order, a leaf at a time, without making a list ([[MYLA-425]]): over a million entries natively 7 to 9 ms against 12 to 16 ms for `items()`. `iter()` starts a pipeline of [[Language/Standard-library/Iter]] (D171); the iterator holds the tree as it was when `iter()` was called, and a copy of it keeps its own position.

**Keys**

- A key is of any type that is `Ord`: the integers, the floats, `char`, `str` (byte by byte, D165), and a type with an `impl Ord` of its own (`fun cmp(self, other: Self) -> int`). Two keys are the same key when neither is less than the other, so a type's own `cmp` decides it: a `cmp` that returns 0 for two different values makes them one key, and `insert` replaces the value (the key stays the first one inserted). A float NaN is neither less nor greater than anything, so don't use it as a key.

**Making one**

- A map's types come from where it goes ([[MYLA-315]]): an annotation (`var m: SortedMap<str, int> = btree.new()`), a field, a parameter or a return type. With nothing expected, `let m = btree.new()` is an error, "cannot infer type parameter(s) K, V": annotate the binding. `of` and `set_of` take their types from their list, unless it is `[]`. A sorted map or set is a value: a copy changes on its own, and its first change copies the list of nodes, then each node it writes.

### How it works

A B+ tree: the keys and values are in the leaves, which are linked in key order, and an inner node holds keys that only route a search, one fewer than its children. Every leaf is at the same depth. A node has at most 63 keys (`ORDER` is 64 children), and every node but the root has at least 31, so a million keys take four levels.

Myla has no references, so the tree is an arena: the nodes are a list, and an inner node names its children by their index there. A node's keys, values and children are lists of their own. An update changes the nodes on its path in place, since each is the only copy of itself; a node that a removal frees goes on a list of free slots, which the next new node takes.

Updates are top-down, in one pass: an insert splits a full child before it enters it, and a removal gives a child at the minimum a key from a sibling that can spare one, or merges the two, before it enters it. So the leaf it ends at has room, or a key to spare, and nothing travels back up. A search within a node halves its range down to 8 keys and then goes on one key at a time, which branches more predictably than halving to the end.

`union`, `intersection` and `difference` merge the two sets' elements and build the result's tree from the sorted list, level by level, in O(n + m).

### Speed

Measured natively on x86-64, best of five runs, with a million random `int` keys (a few repeat), 2026-11-08, `d0e4f0c`:

| Work | Time |
| --- | --- |
| 1 million `insert`, `SortedMap<int, int>` | 369 ms (`[int: int]`: 148 ms) |
| 1 million `get` of them | 253 ms (`[int: int]`: 34 ms) |
| 1 million `range` of about 10 keys each | 421 ms |
| 1 million `remove` | 502 ms (`[int: int]`: 32 ms) |
| 1 million `insert`, `SortedSet<int>` | 345 ms (std.set's `Set<int>`: 132 ms) |
| 1 million `contains` | 243 ms (`Set<int>`: 26 ms) |

The hash map is seven times as fast to look up in: it reaches a key in one probe, the tree in a search per level, four levels of nodes spread over memory. Take a sorted map for what a hash map can't do: the keys in order, `floor`, `ceiling` and `range`.

What was measured on the way, for 1 million inserts and gets of `int`:

| Layout | Insert | Get |
| --- | --- | --- |
| The arena of this module, `ORDER` 64 | 335 ms | 246 ms |
| A nested tree of enum values, `enum Tree { Leaf([int], [int]), Inner([int], [Tree]) }`, each update copying its path | 1636 ms | 283 ms |
| A flat arena: every node's keys in one list, `MAX_KEYS` slots per node | 284 ms | 193 ms |

The flat arena is a sixth faster to insert into and a fifth to look up in, but its free slots must hold something, and a generic `K` or `V` has no empty value: they would hold copies of keys and values that are gone, as a deque's free slots do, and keep them alive. The node lists keep only what is in the map.

`ORDER`, the most children of a node, tuned by the same measurement with a remove of each key after:

| `ORDER` | Insert | Get | Remove |
| --- | --- | --- | --- |
| 32 | 377 ms | 293 ms | 515 ms |
| 48 | 344 ms | 258 ms | 498 ms |
| 64 | 360 ms | 251 ms | 503 ms |
| 96 | 369 ms | 249 ms | 554 ms |
| 128 | 383 ms | 252 ms | 570 ms |

A search to the end by halving took 279 ms for the million gets, one by one from 8 keys 244 ms, one by one through the whole node 235 ms; 8 keeps the number of comparisons low for a key that is expensive to compare, such as a `str`. Halving with `(lo + hi) / 2` instead of `>> 1` cost a fifth of a lookup, as the native backend divides by 2 with `idiv`. An insert takes the node's lists out of the node before it shifts them, so that each write goes to the list and not through the node: 420 ms became 351.

## Bitset

From [[Language/Standard-library/Bitset]].

**std.collections.bitset**

- `BitSet`, a set of small non-negative integers that takes a bit for each ([[MYLA-342]]). The integer `i` is bit `i % 64` of the word `i / 64`, a `uint64`, so a set of the integers below n takes n / 8 bytes and the set operations work 64 integers at a time. A set is growable, making room for whatever is inserted, or fixed, holding 0 to n - 1. The module imports `std.int`, for `leading_zeros` and `trailing_zeros`.
- `used`, `past`, `trim` and `reserve` are the set's own steps (the words in use; whether the set can't hold an integer; the zero words dropped; room made), public only because a method can't be private yet ([[MYLA-433]]); a program has no need of them.

**Visiting the integers**

- `for i in b.iter()` visits them in order, without the list `b.items()` makes ([[MYLA-553]]): `b.iter()` is a `BitSetIter`, an `Iterator<int>` (D171) that holds the set as it was and a copy of which keeps its own position, so it goes into a pipeline of [[Language/Standard-library/Iter|std.iter]] too, `b.iter() |> iter.filter((i) => i % 2 == 0) |> iter.count()`. `next_from` does without either:
- `for i in b` isn't possible: a `BitSet` isn't an iterator itself (D171), and the checker's message says to write `b.iter()` (`help: 'bitset.BitSet' is not an Iterator: write 'b.iter()'`).

### Speed

Measured natively on x86-64, best of five runs (2026-11-08, `38c1555`):

| Work | Time |
| --- | --- |
| The sieve above, to 10 million, with a fixed `BitSet` | 107 ms |
| The same with a `[bool]` | 81 ms |
| `union`, `intersection` and their `popcount`s, of two sets of a million bits, 100 times | 11 ms |

A `[bool]` is faster for one bit at a time, where each `BitSet` call checks its bounds; the bit set takes a bit per integer (1.25 MB for 10 million) and does the set operations a word at a time. The highest and lowest bits of a word are std.int's `leading_zeros` and `trailing_zeros` ([[MYLA-396]]). The counting is a SWAR popcount, the module's own: std.int's `count_ones` is the same, but the native backend inlines only a module's own functions, and through a call to it `popcount` took a quarter longer (156 against 125 ms for 2^26 words, [[MYLA-368]]).

## Graph

From [[Language/Standard-library/Graph]].

**std.collections.graph**

- Searches of a graph given by its neighbour function ([[MYLA-342]]): breadth-first and depth-first search, Dijkstra's algorithm, A*, topological sort and connected components. No graph is stored. A search asks `next(u)` for the nodes the edges from `u` lead to, when it reaches `u`, so the graph can be a grid, a puzzle's states or a list of edges, and only the part a search reaches is made. The module imports `std.collections.deque`, `std.collections.heap` and `std.list`.
- `GraphError`: `Cycle`: no topological order exists. It has `message()` and implements `Format` (D168)

**Nodes and edges**

- A node is any type a map key can be, `T: Eq + Hash` (D163, D167): an integer, a string, a tuple such as a grid position `(x, y)` or a state `((x, y), dir)`, or a struct that derives both. A weighted edge is a `(node, weight)` pair. A weight is an `int64`: a path's cost is a sum, which can pass the 2³¹ of an `int`, and [[Language/Standard-library/Heap]]'s `KeyedHeap` orders by `int64`. Weights must not be negative: a negative one is a failure in `dijkstra`, `dijkstra_path`, `astar` and `dijkstra_dense` (`dijkstra: edge weight -3 is negative`), where a cycle of negative cost made the search go on for ever ([[MYLA-425]]). A path whose cost passes `int64`'s range is a failure too, and so is a cost plus `h` that does in `astar` (D184).

**The orders**

- `bfs` and `dijkstra` return maps in the order they settle the nodes (D105): `d.keys()` lists the nodes by distance.

**Dense nodes**

- `bfs` and `dijkstra` keep a map keyed by node, which costs a hash and a probe per edge. `bfs_dense` and `dijkstra_dense` take nodes numbered 0 to n - 1 and keep lists instead. A `start` or a neighbour outside them is a failure that names it (`bfs_dense: node 2 has a neighbour 3, out of range for 3 nodes`), and so is a negative `n` (D184, [[MYLA-550]]); with no nodes the result is empty whatever the start. On a grid, [[Language/Standard-library/Grid]]'s `index` and `pos` number the cells; a state such as a cell and a direction numbers as `index(p) * 4 + dir`.

### Speed

Measured natively on x86-64, best of five runs, on a 1000×1000 grid (2026-11-08, `38c1555`):

| Work | Time |
| --- | --- |
| `bfs` over the open grid, nodes `(x, y)`, `next` from `neighbours4` | 426 ms |
| `bfs_dense` over it, `next` through `pos`, `neighbours4` and `index` | 93 ms |
| `bfs_dense` over it, `next` computing the indices | 42 ms |
| `dijkstra` over the grid with weights 1 to 9, nodes `(x, y)` | 1008 ms |
| `dijkstra_dense` over it | 187 ms |
| `dijkstra_path` from one corner to the other | 1069 ms |
| `astar` from one corner to the other, `h` the Manhattan distance | 1046 ms |

The maps keyed by node make `bfs` and `dijkstra` four to ten times slower than the dense searches, so a grid's searches go dense. `astar` with the Manhattan distance saves little on a grid of weights 1 to 9, where it underestimates by far.

## Grid

From [[Language/Standard-library/Grid]].

**std.collections.grid**

- `Grid<T>`, a two-dimensional array of cells with a width and a height ([[MYLA-342]]). It reads a grid from text and prints it back, reaches a cell by its position with a bounds check, and gives the 4 or 8 neighbours of a cell. The searches of [[Language/Standard-library/Graph]] take it as their graph. The module imports std.list and std.option.
- `new<T>(width: int, height: int, fill: T) -> Grid<T>`: A grid of `width` by `height` cells, each `fill`. A negative size, or more than 2147483647 cells, is a failure (D184)
- `g.iter() -> ListIter<T>`: An iterator over the cells, row by row (D171, [[MYLA-553]]): `for c in g.iter()`, or a pipeline of [[Language/Standard-library/Iter: std.iter]]; the `i`th cell is at `g.pos(i)`. It is `g.cells.iter()`, holding the grid as it was
- `g.row(y: int) -> [T]`, `g.column(x: int) -> [T]`: The cells of a row, left to right; of a column, top to bottom. A `y` or an `x` out of bounds is a failure, for both alike ([[MYLA-425]])
- `GridError` has `message()` and implements `Format`, so `print(e)` shows the message (D168).
- `Grid<T>` derives `Eq` and `Hash` ([[MYLA-379]]): `a == b` when the sizes and the cells are equal (`T: Eq`), and a grid of `Hash` cells is a map key, a search's state of a whole grid (`[Grid<char>: int]`).

**Positions**

- A position is an `(int, int)` tuple `(x, y)`. `x` counts columns from the left, `y` rows from the top, so "up" is `y - 1`, as the text reads. A tuple is a map key and a `Set` element as it is (D163), it is written and taken apart without an import (`(x + 1, y)`, `let (x, y) = p`), and it is the node a search of `std.collections.graph` over the grid wants.
- A `#derive(Eq, Hash)` struct `Pos { x, y }` was the other choice. It gives names (`p.x`) and could have methods, but its literal `Pos { x: 1, y: 2 }` needs a `from std.collections.grid import Pos` (D170 covers types, not literals), and it isn't faster: a breadth-first search over a 1000×1000 grid keyed by each took 461 to 477 ms with tuples and 465 to 504 ms with the struct.

### Limits

- `print(g)` and `f"{g}"` aren't possible: a `Format` impl on the generic `Grid<T>` doesn't link natively ([[MYLA-367]]); write `print(g.text())`.
- `for c in g` isn't possible: a grid isn't an iterator itself (D171), and the checker's message says to write `g.iter()` for the cells; `for p in g.positions()` visits the positions.

## Unionfind

From [[Language/Standard-library/Unionfind]].

**std.collections.unionfind**

- `UnionFind`, disjoint sets of the integers 0 to n - 1 ([[MYLA-342]]). It joins two sets and tells whether two integers are in the same one, in nearly constant time each. The module imports nothing.
- Every method but `len` and `sets` needs a `var` place (see below). An integer outside 0 to `len() - 1` is a failure that names the method and the integer, `unionfind.find: element 3 is out of range for 3 elements`, and `new` of a negative number is one too (D184, [[MYLA-550]]; they were a list's index error).

### How it works

The sets are a forest: each integer points at a parent, a root at itself, and the root stands for its tree's set. `find` follows the parents to the root, then points every integer it passed straight at the root (path compression). `union` hangs the root of the lower tree under the root of the other (union by rank, a rank being an upper bound of a tree's height). With both, any run of m operations on n integers takes O(m α(n)) time, α the inverse of Ackermann's function, below 5 for any n that fits in memory.

`find` changes the forest, so it takes `var self`, and so do `union`, `same`, `size_of` and `groups`, which call it. A union-find is a value: a copy has its own forest, and its compressed paths are part of it.

The integers are what the sets hold. Other values are numbered first, with a `[T: int]` map from each to its number; [[Language/Standard-library/Graph]]'s `components` does that for the nodes of a graph.

### Speed

Measured natively on x86-64, best of five runs: `new(1000000)`, a million `union`s of random pairs, then a `find` of each integer: 82 ms (2026-11-08, `38c1555`).

## Cache

From [[Language/Standard-library/Cache]].

**std.collections.cache**

- An LRU cache, `Lru<K, V>`, and memoising, `Memo<K, V>` ([[MYLA-404]]). A key is what a map key can be: a type that is `Eq` and `Hash` (D163), so `K: Eq + Hash`. The module imports `std.map`.

**`Lru<K, V>`**

- `c.iter() -> LruIter<K, V>`: An iterator over the entries in that order, without the list `items()` makes (D171, [[MYLA-553]]): `for (k, v) in c.iter()`, or a pipeline of [[Language/Standard-library/Iter: std.iter]]. Visiting isn't using: the order stays. It holds the cache as it was, and a copy keeps its own position

**`Memo<K, V>`**

- The step can be written where it is given, as a block after the call (D320) holding a lambda whose parameters' types then come from `recursive`'s, once its type arguments are named (from a block alone they aren't inferred):

### How it works

An `Lru` is a doubly linked list of indices, as Myla has no references: an entry lives in a slot of four lists (its key, its value, and the slots before and after it in the recency order, -1 at the ends), a map takes a key to its slot, and `head` and `tail` are the most and the least recently used slot. `get` moves the slot to the head; `put` of a new key into a full cache takes the tail's slot, `remove` puts its slot on a free list for the next `put`. Each is one or two map operations and a few index writes: constant time on average ([[MYLA-310]]'s removal). The slots never outnumber the capacity, and a slot keeps its old key and value until it is written again: a generic `V` has nothing else to fill it with.

Measured natively on x86-64 with [[Language/Standard-library/Bench]] (median of 5, 1 million operations on random keys, 2026-11-09, `4cdb0af`):

| Work | `[int: int]` | `Lru<int, int>` |
| --- | --- | --- |
| `put`, 64k keys, capacity 64k | 23.0 ms | 45.2 ms |
| `put`, 128k keys, capacity 64k (evicting) | – | 124 ms |
| half `get`, half `put`, and a `get` of another key each, 128k keys | 68.1 ms | 92.4 ms (capacity 64k), 91.5 ms (256k) |
| `Memo` by `recursive`, Fibonacci 1 million deep | – | 486 ms |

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

### Speed

`parse_int_radix(s, 10)` reads 10 million decimal strings of 1 to 19 digits in about 315 ms natively, about 32 ns each (best of 7 runs, on a machine shared with other work); `parse_int` takes about 510 ms for the same strings, as it scans each one three times.

`json.parse` of 300 kB of one number repeated, natively, before and after [[MYLA-843]] (2026-11-18, over 3add216; a shared machine):

| Item | Before | After |
| --- | --- | --- |
| `"abcdefghi"` (a string) | 3 ms | 4 ms |
| `12345` | 10 ms | 9 ms |
| `12345.678` | 259 ms | 7 ms |
| `1.5` | 279 ms | 14 ms |
| `0.30000000000000004` | 148 ms | 5 ms |
| `1e-300` | 3,512 ms | 11 ms |
| `2.5e-320` (subnormal) | 2,914 ms | 11 ms |

Printing a float of random bits took 3.4 M instructions natively and takes 7,500 now (callgrind, 200 floats: 674.6 M before, 1.94 M after, 0.44 M of them the program's own, same date and commit; [[MYLA-849]]).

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

- Integers of any size ([[MYLA-345]]). A `BigInt` is a sign and a magnitude of 64-bit limbs. It has the operators `+ - * / %` and `< <= > >=`, `==`, a hash, so it can be a map key, and `Format`. It is read and written in any radix from 2 to 36, and big numbers are multiplied, divided, read and written faster than in quadratic time. The module imports [[Language/Standard-library/Fmt]], and std.list (`filled`, `extend`).

**Arithmetic**

- A number holds at most 2,147,483,616 bits (2^31 - 32, 256 MiB), so its bit length, and the position of any of its bits, is an `int` ([[MYLA-550]]: `from_int(5i64).shl(2147483646).bit_len()` was -2147483647 in a plain build and an overflow checked). An operation whose result would be larger is a runtime error (D184): `shl` and `pow` say so before they compute, naming the shift or the exponent (`bigint.shl: a shift of 2147483646 makes more than 2147483616 bits`), a product of operands that are together too long is `bigint: a product of more than 2147483616 bits`, and any other result `bigint: a number of more than 2147483616 bits`.

**Comparing, hashing, converting**

- `a.mag_u64()`, the low 64 bits of the magnitude, is the step `to_uint64` and `hash` share, public only because a method can't be private yet ([[MYLA-433]]); a program has no need of it.

### How it works

The magnitude is a `[uint64]`, least significant limb first, with no high zero limbs. Zero is the empty list and never negative, so every value has exactly one form.

- **The limbs** had 32 bits until [[MYLA-2306]]. A row of limbs is multiplied by halves: four products a limb, whose sums need no carry. With `mul_high` and the carry from the sums' top bits (`carry_of`) a row is up to 1.5 times as fast on x86-64 and aarch64, but on wasm32, where `mul_high` is its body, a product took up to three times as long as with 32-bit limbs ([[MYLA-2352]]). Carries and borrows are computed without a branch: they are random, so half of the branches would be foreseen wrongly, which made the division of 32-bit limbs three times slower than it needed to be.
- **Multiplication** is schoolbook while the shorter operand has fewer than 32 limbs, and Karatsuba's above; a square is schoolbook below 64 limbs, where the products of two different limbs are made once. An operand more than twice as long as the other is cut into pieces of the other's length.
- **Division** is Knuth's algorithm D (TAOCP 4.3.1). A quotient limb is estimated by two multiplications with the reciprocal of the divisor's top limb (Möller and Granlund, "Improved division by invariant integers", 2011), as no processor's 128-bit division is at hand. When the divisor and the quotient both have 40 limbs or more it is Burnikel and Ziegler's recursive division ("Fast recursive division", 1998), which costs a small multiple of a multiplication.
- **Text** is split by divide and conquer on the powers radix^(k·2^i), where radix^k is the largest power of the radix in a limb (10^19 for decimal). Writing divides a number by the power with about half its limbs and writes the quotient and the remainder; reading multiplies the value of the high digits by a power and adds the low ones'. Small pieces, below 20 limbs or 360 digits, are written by repeated division by radix^k and read by repeated multiplication. A radix that is a power of two is read off the bits.

The results were checked against Python's integers on random cases: 5,000 natively, 2,000 on wasm32, 1,000 on aarch64 and 300 interpreted, each a sum, difference, product, square, division, two shifts and text in three radixes, on operands of up to 1,200 words of 32 bits (dividends of up to 2,400), with zero, both signs, limbs of all ones and divisors next to the dividend. The same cases pass with the thresholds set to 1 or 2 limbs and 19 digits, which takes each recursion down to its smallest pieces. The module's cases pin a representative set, and the edges of limbs of both 32 and 64 bits.

### Speed

Natively on x86-64, best of 40 runs, on a machine shared with other work (runs vary by about 5 %); Python 3.13 on the same machine for comparison (2026-12-27, [[MYLA-2306]], which has more sizes and targets):

| Operation | std.bigint | with 32-bit limbs, before | Python |
| --- | --- | --- | --- |
| Multiplying two 10,000-digit numbers | 0.35 ms | 0.41 ms | 0.38 ms |
| `pow(3, 100000)` | 1.3 ms | 1.4 ms | 1.4 ms |
| Dividing a 20,000-digit number by a 10,000-digit one | 0.70 ms | 1.3 ms | 0.79 ms |
| Reading 100,000 digits | 15 ms | 17 ms | 12 ms |
| Writing 100,000 digits | 29 ms | 49 ms | 27 ms |

Karatsuba's threshold is high because each level of it makes several new lists, which cost more in Myla than in C.

## Random

From [[Language/Standard-library/Random]].

**std.random**

- Pseudo-random numbers from a seeded generator ([[MYLA-337]]). An `Rng` is a value: a program that wants the same numbers on every run seeds it, `random.seeded(42)`, and one that wants others each time seeds it from the system, `random.from_os()`. It isn't for secrets: anyone who sees four of its numbers can work out the rest. The module imports nothing; [[Language/Standard-library/Uuid]] builds on it.
- `seeded(seed: uint64) -> Rng`: A generator whose state SplitMix64 makes from `seed`: the same seed gives the same numbers, on every target and in the interpreter. Any seed is good, 0 too
- `from_os() -> Rng`: A generator seeded from 32 bytes of the system's entropy (`__random_bytes`: getrandom(2), WASI's `random_get`), so other numbers on every run. A system that gives none is a failure, not an `Err`: no program can go on without entropy, as with Rust's `thread_rng` and Python's `os.urandom` (an exception to D164 (3), the owner's choice, [[MYLA-337]])

### How it works

The generator is xoshiro256** (Blackman and Vigna, "Scrambled linear pseudorandom number generators", 2018; [prng.di.unimi.it](https://prng.di.unimi.it/)): four 64-bit words of state, a period of 2^256 - 1, and each number made of shifts, rotations, xors and two multiplications. It passes the statistical test suites (BigCrush, PractRand), and its 256 bits of state are plenty for shuffles. PCG64 was the other choice: its state moves on by a 128-bit multiplication, which is four 64-bit ones here, as Myla has no 128-bit integers.

`seeded(n)` fills the four words with four outputs of SplitMix64 started at `n`, as xoshiro's authors recommend: a seed of a few bits still gives a state of well-mixed bits, never all zero. `from_os()` takes the words from the system; an all-zero state, the one xoshiro can't leave, has a chance of 2^-256 and becomes `seeded(0)`.

`int_in`, `int64_in` and `below` have no modulo bias. Taking a random word modulo the size of the range would make some results more likely: with a range of 3 × 2^30, a 32-bit word modulo it lands in the first third half of the time. They use Lemire's method ("Fast random integer generation in an interval", 2019): multiply a random word by the size of the range and keep the high half, the result; when the low half lies among the few values that would favour some results, draw again. That takes a division only in that rare case, and a second draw almost never. `int_in` draws 32 bits (the high half of a `next_u64`), `int64_in` and `below` 64.

`float` is the top 53 bits of a `next_u64` divided by 2^53. `shuffled` is Fisher and Yates's shuffle in Durstenfeld's form: from the last place to the second, swap the element there with one at a place up to it, by `int_in`.

The tests pin the outputs of the reference C code (`splitmix64.c`, `xoshiro256starstar.c`): SplitMix64's first five numbers for the seed 1234567, xoshiro256**'s first ten for the state 1, 2, 3, 4 (as the Rust crate `rand_xoshiro` pins them too), and for `seeded`, `int_in`, `float`, `boolean` and `shuffled`, the numbers of a port of that code. Test functions check that a shuffle is a permutation, that the orders of three elements, the faces of a die and `choice`'s elements come up as often as each other over many draws, and that `int_in` puts a third of its draws in the first third of a range of 3 × 2^30, where a modulo would put half.

### Speed

Measured natively on x86-64, best of five runs (2026-11-08, `a1e0269`):

| Work | Time |
| --- | --- |
| 100 million `next_u64` | 290 ms: 345 million numbers a second (the reference C code at `gcc -O2`: 126 ms, 790 million) |
| 10 million `int_in(1, 7)` | 50 ms: 195 million a second |

## Algebra

From [[Language/Standard-library/Algebra]].

**std.linalg.algebra**

- The traits of a type's distinguished values (D201, [[MYLA-587]]): `Zero` (`fun zero() -> Self`, the additive identity), `One` (`fun one() -> Self`, the multiplicative one; a vector's all ones) and `Identity` (`fun identity() -> Self`, what `*` leaves unchanged for a matrix or a rotation). They are functions without `self` (D172), called on a type, `int.zero()`, `Vec3.zero()`, `Mat4.identity()`, or on a type parameter bounded by the trait, `T.zero()`. Every integer and float type implements `Zero` and `One` here; [[Language/Standard-library/Vector]], [[Language/Standard-library/Matrix]] and [[Language/Standard-library/Quaternion]] implement them for theirs. `sum(xs)` and `product(xs)` fold a list from `T.zero()` and `T.one()`.

## Vector

From [[Language/Standard-library/Vector]].

**std.linalg.vector**

- Vectors of `float64` (D201, [[MYLA-587]]); `std.linalg.vector32` is the same module in `float32` (`vector32.Vec3`), both generated from one template by `scripts/gen_std_linalg.py`. `Vec2`, `Vec3` and `Vec4` have the fields `x`, `y`, `z`, `w` and are made by `vec3(x, y, z)`, `splat3(s)`, `Vec3.zero()` and `Vec3.one()` ([[Language/Standard-library/Algebra]]); `Vector` has any length, made by `vector([…])`, `zeros(n)` or `filled(n, v)`, and its operators check that the lengths agree (`vector lengths differ: 2 and 3`).
- Operators (D200): `+ - * /` between two vectors by component, `v * s`, `s * v`, `v / s`, `-v`, `v[i]`, `v[i] = s`, and the compound forms
- Vectors are `Eq` and `Hash` (map keys, D198) and print as `(1, 2, 3)`, a `Vector` as `[1, 2, 3]`.

**JSON**

- Vectors are JSON arrays, as glTF writes them (D206): a `Vec3` is `[1.0, 2.0, 3.0]`, a `Vector` the array of its elements. So a `#derive(Json)` struct with a `Vec3` field reads a document's `"translation": [1, 2, 3]`. An array of another length, or an element that isn't a number, is an error with its path ([[Language/Standard-library/Json]]); a `null` reads as NaN, which std.data.json writes as `null`, as JavaScript does ([[MYLA-796]]). A vector prints as `(1, 2, 3)`, a spec applied to each component (`f"{v:.2}"` is `(1.00, 2.00, 3.00)`); a `Vector`'s index outside it is a runtime error that names both (`index 5 out of range for a vector of 2`).

### Speed

`benchmarks/linalg_std.my` times the library against the same work written by hand with `std.bench`, natively on x86-64 (2026-11-13, `3bcafb0`, the fastest run of each; this 4-core machine was shared with other work, and its medians varied by up to a third between runs):

| Work | The library | By hand |
| --- | --- | --- |
| `Vec4.dot` | 3.4 ns | |
| `Vector.dot`, 1000 elements | 1.08 µs | 0.95 µs, a loop over two `[float]` |
| `Vector + Vector`, 1000 elements | 2.03 µs | 2.04 µs, the same loop pushing to a `[float]` |

`Vector`'s operators are loops over its list; before `3bcafb0` they called a closure for each element and `Vector + Vector` took half as long again as the loop by hand (3.12 µs). `Vector.dot` checks the lengths before its loop.

## Matrix

From [[Language/Standard-library/Matrix]].

**std.linalg.matrix**

- Matrices of `float64` (D201, [[MYLA-587]]); `std.linalg.matrix32` is the same module in `float32`. `Mat2`, `Mat3` and `Mat4` are **column-major**: their fields are the columns, `x_axis`, `y_axis`, `z_axis`, `w_axis` (vectors of [[Language/Standard-library/Vector]]), and a matrix multiplies a **column vector**, `m * v`, so in `a * b * v` the transform `b` comes first. `m[(row, col)]` is an element, `m[i]` a column (D200). They are made by `mat3(c0, c1, c2)` (columns), `mat3_from_rows(r0, r1, r2)`, `Mat3.identity()` and `Mat3.zero()` ([[Language/Standard-library/Algebra]]), and the transforms below, all right-handed. `Matrix` has any shape, its elements in one column-major list, its operators checking the shapes (`matrix shapes don't fit: 2x3 * 2x3`).

**JSON**

- `MatN.inverse` is the adjugate over the determinant, `None` when the determinant is 0 or the inverse isn't finite ([[MYLA-796]]): an exactly singular matrix of small integers has a determinant of exactly 0, which elimination, whose pivots round, didn't see (a `Mat4` of rank 3 got elements of -4.5e15). Where the determinant under- or overflows, the matrix is first scaled by a power of two that brings its largest element near 1, so the identity times 1e-200 has its inverse; a `std.linalg.matrix32` matrix is inverted in float64. A matrix singular only by its elements' rounding may still get one of huge elements, as in every library that inverts by the determinant (glam) or by its pivots (LAPACK).
- A `Matrix`'s shape is counted in int64: `matrix`, `zero_matrix`, `identity` and `*` give a runtime error for a shape past what a list holds (`a 65536x65536 matrix takes 4294967296 elements, more than a list holds`), and JSON's an error at `$.data` (D184). Matrices print by rows, a spec applied to each element (`f"{m:.1}"`).
- A matrix is the JSON array of its elements column by column, as glTF writes a node's `"matrix"` (D206): a `Mat4` is 16 numbers, the translation in the 13th to 15th. A `Matrix` is `{"rows": 2, "cols": 3, "data": […]}`, its data column by column too; data that doesn't fit the shape is an error at `$.data`.

### Speed

`benchmarks/linalg_std.my`, natively on x86-64 (2026-11-13, `3bcafb0`, the fastest run of each, on a shared 4-core machine):

| Work | The library | By hand |
| --- | --- | --- |
| `Mat4 * Vec4` | 19.7 ns | 19.5 ns, the 16 products written on the fields |
| `Mat4 * Mat4` | 76 ns | 142 ns, the triple loop over two `[float]` of 16 |
| `Matrix * Matrix`, 4x4 | 160 ns | 142 ns, the same loop |

`MatN * VecN` sums each component's products; before `1abd660` it added the scaled columns, building a vector for each, and `Mat4 * Vec4` took 26 ns (`Mat4 * Mat4`, four of them, 101 ns).

## Quaternion

From [[Language/Standard-library/Quaternion]].

**std.linalg.quaternion**

- Rotations of 3D space as `float64` quaternions (D201, [[MYLA-587]]); `std.linalg.quaternion32` is the same module in `float32`. `Quat` has the fields `x`, `y`, `z` (the vector part) and `w`, and is made by `from_axis_angle(axis, angle)`, `from_rotation_x/y/z(angle)`, `from_euler_xyz(x, y, z)` (x first, then y, then z), `quat(x, y, z, w)` and `Quat.identity()` ([[Language/Standard-library/Algebra]]). `a * b` rotates by `b` first, as matrices do ([[Language/Standard-library/Matrix]]), and `q * v` rotates the `Vec3` `v`.
- A quaternion is the JSON array `[x, y, z, w]`, as glTF writes a node's `"rotation"` (D206, [[Language/Standard-library/Matrix#print-compare-json]]); a decoded one isn't normalized.
