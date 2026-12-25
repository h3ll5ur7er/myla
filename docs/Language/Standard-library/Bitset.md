# std.collections.bitset

A set of small whole numbers from 0 up, which takes one bit for each. For numbers up to a few million it is much smaller and faster than a `Set<int>`. Good for "which of these are done?" and for finding primes.

```myla
import std.collections.bitset as bitset

fun main() {
    var done = bitset.new()
    done.insert(3)
    done.insert(70)
    print(done.contains(3))
    print(done.popcount())
    for i in done.iter() { print(i) }
}
// output:
// true
// 2
// 3
// 70
```

[TOC]

## Make one

| Function | Gives |
| --- | --- |
| `new() -> BitSet` | an empty set that grows as needed |
| `of(xs: [int]) -> BitSet` | a growing set with these numbers |
| `fixed(n: int) -> BitSet` | an empty set for the numbers 0 to `n - 1` only |

## Use it

| Method | Does |
| --- | --- |
| `insert(i: int) -> bool` | adds a number; `true` if it is new |
| `remove(i: int) -> bool` | takes it out; `true` if it was there |
| `toggle(i: int) -> bool` | the opposite of what it was; gives whether it is there now |
| `contains(i: int) -> bool` | whether it is there |
| `popcount() -> int`, `is_empty() -> bool` | how many; whether there are none |
| `iter() -> BitSetIter`, `items() -> [int]` | all numbers from small to large, for a loop or as a list |
| `next_from(i: int) -> Option<int>` | the first number that is `i` or larger |
| `capacity() -> int` | how many numbers fit before it must grow |
| `cleared() -> BitSet` | an empty set of the same kind |

## Combine two sets

| Method | Gives |
| --- | --- |
| `union(other: BitSet) -> BitSet` | what is in one or the other |
| `intersection(other: BitSet) -> BitSet` | what is in both |
| `difference(other: BitSet) -> BitSet` | what is only in the first |
| `symmetric_difference(other: BitSet) -> BitSet` | what is in exactly one of them |
| `complemented() -> BitSet` | what is missing; for a fixed set only |
| `is_subset(other: BitSet) -> bool`, `is_disjoint(other: BitSet) -> bool` | whether all is in the other; whether nothing is |

The result is of the same kind (growing or fixed) as the first set.

The primes below 30, by crossing out multiples:

```myla
import std.collections.bitset as bitset

fun main() {
    var prime = bitset.fixed(30).complemented()   // all of 0 to 29
    prime.remove(0)
    prime.remove(1)
    for p in 2..6 {
        if prime.contains(p) {
            var multiple = p * p
            while multiple < 30 {
                prime.remove(multiple)
                multiple += p
            }
        }
    }
    print(prime.items().map((i) => f"{i}").join(" "))
}
// output:
// 2 3 5 7 11 13 17 19 23 29
```

Sets can be compared with `==` and used as map keys. A fixed set equals only a fixed set of the same size with the same numbers. To compare a fixed with a growing one, compare their `items()`.

## Pitfalls

- **Negative numbers** stop the program, and so does a number too big for a fixed set.
- **One huge number** makes a growing set huge. Use [[Language/Standard-library/Set]] for scattered numbers.
- **`for i in b`**: write `for i in b.iter()`.
- **The size** is `popcount()`, not `len()`.

## See also

[[Language/Standard-library/Set]], [[Language/Standard-library/Unionfind]].
