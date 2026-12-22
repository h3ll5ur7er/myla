# std.list

Methods for lists: changing, searching, sorting, and applying a function to every element. They work on every list in every program, without an import. Only the function `filled` needs one.

```myla
struct Player {
    name: str,
    score: int,
}

fun main() {
    let xs = [5, 3, 8, 1]
    print(xs.sorted().map((x) => f"{x}").join(" "))
    print(xs.filter((x) => x > 2).len())
    print(xs.sum(0))

    var team = [Player { name: "Ann", score: 3 }, Player { name: "Bob", score: 9 }]
    team.sort_by_key((p) => p.score)
    print(team[^1].name)
}
// output:
// 1 3 5 8
// 3
// 17
// Bob
```

A name that ends in `-ed` gives a new list (`sorted`, `reversed`); the plain verb changes the list itself (`sort`, `insert`) and needs a `var`. The built-in `len`, `push`, `pop` and indexing are on [[Language/Collections-and-strings#lists]].

[TOC]

## Changing a list

| Method | Does |
| --- | --- |
| `insert(i: int, v: T)` | puts `v` at position `i`, moving the rest up |
| `remove_at(i: int) -> T` | takes out the element at `i` and gives it |
| `extend(other: [T])` | adds all elements of `other` |
| `swap(i: int, j: int)` | exchanges two elements |
| `truncate(n: int)` | keeps the first `n` |
| `dedup()` | removes each element equal to the one before it; on a sorted list, all duplicates |
| `copy_within(dst: int, src: int, n: int)` | copies `n` elements from `src` on over those from `dst` on |

A position outside the list is a runtime error.

## New lists

| Method | Gives |
| --- | --- |
| `concat(other: [T]) -> [T]` | the elements of both |
| `reversed() -> [T]` | the elements backwards |
| `list.filled(n: int, v: T) -> [T]` | `n` times `v`; needs `import std.list as list` |
| `chunks(n: int) -> [[T]]` | lists of `n` elements each, the last maybe shorter |
| `windows(n: int) -> [[T]]` | every run of `n` neighbours |
| `zip(other: [U]) -> [(T, U)]` | pairs of elements at the same position |
| `enumerate() -> [(int, T)]` | each element with its position |
| `join(sep: str) -> str` | for a `[str]`: one text with `sep` between the elements |

## Searching

| Method | Gives |
| --- | --- |
| `contains(v: T) -> bool` | whether `v` is in the list |
| `index_of(v: T) -> Option<int>` | its first position |
| `find(test) -> Option<T>` | the first element that passes the test |
| `position(test) -> Option<int>` | the position of that element |
| `any(test) -> bool`, `all(test) -> bool` | whether one passes, whether all do |
| `count(test) -> int` | how many pass |
| `min_by(less) -> Option<T>`, `max_by(less) -> Option<T>` | the smallest and largest by a rule; `None` for an empty list |

A test is a function that gives a `bool`: `(x) => x > 3`. A rule says whether `a` comes before `b`: `(a, b) => a.age < b.age`. For the smallest number of a list, `xs.iter() |> iter.min()` is short too ([[Language/Standard-library/Iter]]).

## Applying a function

```myla
fun main() {
    let words = ["pear", "fig", "banana"]
    print(words.map((w) => w.len()).sum(0))
    print(words.fold("", (acc, w) => acc + w[:1]))
    print(words.flat_map((w) => w.chars()).len())
    print([3, 9, 4].reduce((a, b) => if a > b { a } else { b }).unwrap_or(0))
}
// output:
// 13
// pfb
// 13
// 9
```

| Method | Gives |
| --- | --- |
| `map(f: (T) -> U) -> [U]` | `f` of each element |
| `filter(test) -> [T]` | the elements that pass |
| `fold(start: A, f: (A, T) -> A) -> A` | all combined, beginning with `start` |
| `reduce(f: (T, T) -> T) -> Option<T>` | the same, beginning with the first element; `None` for an empty list |
| `sum(zero: T) -> T` | the sum, beginning with `zero`: `xs.sum(0)`, `xs.sum(0.0)` |
| `flat_map(f: (T) -> [U]) -> [U]` | the lists that `f` gives, joined into one |
| `iter() -> ListIter<T>` | an iterator, for the lazy steps of [[Language/Standard-library/Iter]] |

## Sorting

| Method | Does |
| --- | --- |
| `sort()`, `sorted() -> [T]` | smallest first; equal elements keep their order |
| `sort_by(less)`, `sorted_by(less) -> [T]` | by a rule: `(a, b) => a > b` puts the largest first |
| `sort_by_key(key)` | by a value of each element: `(p) => p.score` |
| `sort_unstable()` | faster, but equal elements may change places |
| `is_sorted() -> bool` | whether it is in order |

`sort` needs elements with an order: numbers, `char`, `str`, or a type with `impl Ord` ([[Language/Methods-and-traits#operator-overloading]]).

## Searching a sorted list

These are much faster than `index_of` on a long list, but the list must be sorted.

| Method | Gives |
| --- | --- |
| `binary_search(v: T) -> Result<int, int>` | `Ok(position)`, or `Err(position)` where `v` would belong |
| `lower_bound(v: T) -> int` | the first position whose element isn't less than `v` |
| `upper_bound(v: T) -> int` | the first position whose element is greater |
| `partition_point(test) -> int` | the first position where the test fails, when it holds for a first part only |

## Orders and choices

| Method | Gives |
| --- | --- |
| `permutations() -> [[T]]` | every order of the elements: 6 for 3 elements, 3,628,800 for 10 |
| `combinations(k: int) -> [[T]]` | every choice of `k` elements |
| `next_permutation() -> bool` | changes the list into the next order; `false` after the last |

(`copy_within_bytes` is for the compiler.)

## Pitfalls

- **`xs.sorted()` alone on a line** does nothing. Use `xs.sort()`, or keep the result.
- **`xs.sort()` on a `let`**: it needs a `var`.
- **`xs.sum()`**: the start value is required, `xs.sum(0)`. The sum has the type of the elements, so many large `int`s can overflow: `xs.map((x) => x as int64).sum(0)`.
- **`xs.sort_by((a, b) => a - b)`** as in JavaScript: the function gives a `bool`, `a < b`.
- **`xs.remove(i)`** is `xs.remove_at(i)`; there is no method that removes by value: `xs.filter((x) => x != v)`.
- **`insert(0, v)` in a loop** is slow on long lists. Use a [[Language/Standard-library/Deque]].

## See also

[[Language/Collections-and-strings#lists]], [[Language/Standard-library/Iter]], the lessons [[Tutorial/Lists]] and [[Tutorial/Functions-as-values]].
