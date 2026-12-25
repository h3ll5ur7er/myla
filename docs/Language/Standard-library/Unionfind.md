# std.collections.unionfind

Keeps track of which things belong together while you connect them one pair at a time: computers in a network, cells of a maze, cities joined by roads. The things are numbered from 0. Joining two and asking whether two are connected are both very fast.

```myla
import std.collections.unionfind as unionfind

fun main() {
    var computers = unionfind.new(5)
    computers.union(0, 1)
    computers.union(1, 4)
    print(computers.same(0, 4))
    print(computers.same(0, 3))
    print(computers.sets())
    for group in computers.groups() { print(group.map((i) => f"{i}").join(" ")) }
}
// output:
// true
// false
// 3
// 0 1 4
// 2
// 3
```

[TOC]

## Functions

`new(n: int) -> UnionFind` makes the numbers 0 to `n - 1`, each in a group of its own.

| Method | Does |
| --- | --- |
| `union(a: int, b: int) -> bool` | joins the groups of `a` and `b`; `false` if they were one already |
| `same(a: int, b: int) -> bool` | whether both are in one group |
| `size_of(x: int) -> int` | how many are in the group of `x` |
| `groups() -> [[int]]` | all groups, each sorted |
| `sets() -> int` | how many groups there are |
| `len() -> int` | how many numbers there are |
| `add() -> int` | adds one more number in its own group and gives it |
| `find(x: int) -> int` | the number that stands for the group: equal for two in the same group |

(`check` is what the methods use to test a number.)

`union` tells whether it joined something. That is all you need to connect every city with the cheapest roads: take the roads from cheap to expensive and skip those that join nothing.

```myla
import std.collections.unionfind as unionfind

fun main() {
    var roads = [(4, 0, 1), (8, 1, 2), (2, 2, 3), (6, 0, 2), (5, 1, 3)]
    roads.sort_by((a, b) => a.0 < b.0)
    var cities = unionfind.new(4)
    var total = 0
    for (price, a, b) in roads {
        if cities.union(a, b) { total += price }
    }
    print(total)
}
// output:
// 11
```

## Pitfalls

- **`let u = …`**: even `same` needs a `var`, because it tidies up while it looks.
- **Things can't be separated again.**
- **Names instead of numbers**: keep a map from each name to its number.
- **A number that doesn't exist** stops the program: `unionfind.find: element 3 is out of range for 3 elements`.

## See also

[[Language/Standard-library/Graph]], [[Language/Standard-library/Grid]].
