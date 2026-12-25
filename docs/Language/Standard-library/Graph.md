# std.collections.graph

Find the shortest way, everything that can be reached, or an order in which things can be done. You don't build a graph: you give a function that says where you can go from one place. That works for a maze, a road map, or the states of a puzzle.

```myla
import std.collections.graph as graph

fun roads(town: str) -> [str] {
    return match town {
        "Ulm" => ["Augsburg", "Stuttgart"]
        "Augsburg" => ["Ulm", "Munich"]
        "Stuttgart" => ["Ulm"]
        _ => []
    }
}

fun main() {
    match graph.bfs_path("Ulm", (t) => t == "Munich", roads) {
        Some(way) => print(f"{way.nodes.join(" -> ")}, {way.cost} roads")
        None => print("no way")
    }
}
// output:
// Ulm -> Augsburg -> Munich, 2 roads
```

A place (a *node*) can be anything that works as a map key: a number, a text, a position `(x, y)`, or a struct with `#derive(Eq, Hash)`.

[TOC]

## Which function?

| To find | Use |
| --- | --- |
| the way with the fewest steps | `bfs_path` |
| how far everything is, in steps | `bfs` |
| the cheapest way, when steps cost something | `dijkstra_path`; faster with a good guess, `astar` |
| the cheapest cost to everything | `dijkstra` |
| everything that can be reached | `dfs`, or `bfs` |
| an order where each thing comes after what it needs | `topo_sort` |
| groups that hang together | `components` |

## Fewest steps

| Function | Gives |
| --- | --- |
| `bfs_path<T>(start: T, goal: (T) -> bool, next: (T) -> [T]) -> Option<Path<T>>` | a shortest way to the first place for which `goal` is true; `None` if there is none |
| `bfs<T>(start: T, next: (T) -> [T]) -> [T: int]` | a map from each place that can be reached to its distance, nearest first |
| `dfs<T>(start: T, next: (T) -> [T]) -> [T]` | the places that can be reached, following each way to its end before the next one |

A `Path` has `nodes`, all places from start to goal, and `cost`, the number of steps (or the sum of the costs).

In a maze, [[Language/Standard-library/Grid]] gives the neighbours of a cell:

```myla
import std.collections.graph as graph
import std.collections.grid as grid

fun main() {
    let maze = grid.parse("S.#.\n..#.\n...E").expect("a maze")
    let start = maze.find('S').expect("a start")
    let end = maze.find('E').expect("an end")
    let steps = graph.bfs(start, (p: (int, int)) =>
        maze.neighbours4(p).filter((q) => maze.at(q) != Some('#')))
    print(steps[end])
}
// output:
// 5
```

## Cheapest way

Here `next` gives pairs: a place and what it costs to go there. Costs are `int64` and can't be negative.

```myla
import std.collections.graph as graph

fun trains(town: str) -> [(str, int64)] {
    return match town {
        "Berlin" => [("Hamburg", 60), ("Leipzig", 35)]
        "Leipzig" => [("Hamburg", 20)]
        _ => []
    }
}

fun main() {
    if let Some(way) = graph.dijkstra_path("Berlin", (t) => t == "Hamburg", trains) {
        print(f"{way.nodes.join(" -> ")} for {way.cost}")
    }
}
// output:
// Berlin -> Leipzig -> Hamburg for 55
```

| Function | Gives |
| --- | --- |
| `dijkstra_path<T>(start: T, goal: (T) -> bool, next: (T) -> [(T, int64)]) -> Option<Path<T>>` | a cheapest way to a goal |
| `dijkstra<T>(start: T, next: (T) -> [(T, int64)]) -> [T: int64]` | the lowest cost for each place, cheapest first |
| `astar<T>(start: T, goal: (T) -> bool, next: (T) -> [(T, int64)], h: (T) -> int64) -> Option<Path<T>>` | like `dijkstra_path`, but looks in the right direction first |

For `astar`, `h` guesses the cost from a place to the goal. The guess must never be too high. On a grid where a step costs at least 1, `(x1 - x2).abs() + (y1 - y2).abs()` is a good one.

## An order of tasks

```myla
import std.collections.graph as graph

fun before(item: str) -> [str] {
    return match item {
        "shirt" => ["tie", "jacket"]
        "tie" => ["jacket"]
        "trousers" => ["shoes"]
        _ => []
    }
}

fun main() {
    match graph.topo_sort(["shirt", "trousers"], before) {
        Ok(order) => print(order.join(", "))
        Err(e) => print(e)
    }
    print(graph.topo_sort([1, 2], (n) => [3 - n]).is_err())
}
// output:
// shirt, trousers, tie, jacket, shoes
// true
```

`topo_sort<T>(nodes: [T], next: (T) -> [T]) -> Result<[T], GraphError>` puts each thing before everything that `next` gives for it. If two things wait for each other, there is no order: the error is `GraphError.Cycle` (`message()` says it in words).

## Groups

`components<T>(nodes: [T], next: (T) -> [T]) -> [[T]]` gives the groups of places that are connected in some way, whichever direction the steps have:

```myla
import std.collections.graph as graph

fun main() {
    let friends = (p: str) => match p {
        "Ada" => ["Bob"]
        "Cem" => ["Bob"]
        _ => []
    }
    for group in graph.components(["Ada", "Cem", "Dora"], friends) { print(group.join(" ")) }
}
// output:
// Ada Bob Cem
// Dora
```

## Faster, with numbers

If your places are the numbers 0 to `n - 1`, these are faster. They give a list with the result for each number, -1 where it can't be reached:

- `bfs_dense(n: int, start: int, next: (int) -> [int]) -> [int]`
- `dijkstra_dense(n: int, start: int, next: (int) -> [(int, int64)]) -> [int64]`

The methods `index` and `pos` of a [[Language/Standard-library/Grid]] turn positions into such numbers and back.

## Pitfalls

- **Costs are `int64`**, not `int`: convert with `as int64`.
- **Negative costs** stop the program: `dijkstra: edge weight -3 is negative`.
- **`d[end]` when `end` can't be reached** is a missing key: use `d.get(end)`.
- **A search without an end**: if there are endlessly many places, `bfs` never finishes. Use `bfs_path`, which stops at the goal.
- **A guess that is too high** makes `astar` miss the cheapest way.

## See also

[[Language/Standard-library/Grid]], [[Language/Standard-library/Heap]], [[Language/Standard-library/Unionfind]].
