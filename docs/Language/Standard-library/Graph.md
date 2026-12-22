# std.graph

Find the shortest way, everything that can be reached, or an order in which things can be done. You don't build a graph: you give a function that says which places can be reached from one place. That works for a maze, a road map, or the states of a puzzle.

| To find | Use |
| --- | --- |
| the fewest steps | `bfs`, `bfs_path` |
| the cheapest way, when steps cost something | `dijkstra`, `dijkstra_path`; faster with a good guess, `astar` |
| everything reachable | `bfs`, `dfs` |
| an order where each thing comes after what it needs | `topo_sort` |
| groups that hang together | `components` |

```myla
import std.graph as graph
import std.grid as grid

fun main() {
    let maze = grid.parse("S.#.....\n.##.##.#\n....#..E").expect("a maze")
    let start = maze.find('S').unwrap_or((0, 0))
    let end = maze.find('E').unwrap_or((0, 0))
    let open = (p: (int, int)) => maze.neighbours4(p).filter((q) => maze.at(q).unwrap_or('#') != '#')

    // Fewest steps, and the way
    let d = graph.bfs(start, open)
    print(f"{d.len()} cells reached, E in {d[end]} steps")
    match graph.bfs_path(start, (p) => p == end, open) {
        Some(path) => {
            var m = maze
            for p in path.nodes[1:path.nodes.len() - 1] {
                m.set(p, 'o')
            }
            print(m.text())
        }
        None => print("no way")
    }

    // Each step costs 1, and 5 more to go up
    let cost = (p: (int, int)) => {
        let (x, y) = p
        return open(p).map((q) => {
            let (qx, qy) = q
            return (q, if qy < y { 6i64 } else { 1i64 })
        })
    }
    let cheap = graph.dijkstra(start, cost)
    print(f"E costs {cheap[end]}")
    let (ex, ey) = end
    let h = (p: (int, int)) => {
        let (x, y) = p
        return ((ex - x).abs() + (ey - y).abs()) as int64
    }
    match graph.astar(start, (p) => p == end, cost, h) {
        Some(path) => print(f"A*: {path.cost} in {path.nodes.len() - 1} steps")
        None => print("no way")
    }

    // Dense nodes: the cells numbered by the grid
    let dense = graph.bfs_dense(maze.cells.len(), maze.index(start), (i) => open(maze.pos(i)).map((q) => maze.index(q)))
    print(dense[maze.index(end)])

    // Order and components
    let deps = (s: str) => match s {
        "shirt" => ["tie", "jacket"]
        "tie" => ["jacket"]
        "trousers" => ["shoes", "jacket"]
        _ => []
    }
    let order = graph.topo_sort(["shirt", "socks", "trousers"], deps).expect("no cycle")
    print(order.join(" "))
    let parts = graph.components([1, 2, 3, 4, 5, 6], (n) => if n % 3 == 0 { [n / 3] } else { [] })
    print(parts.map((c) => c.map((n) => f"{n}").join(",")).join(" "))
}
// output:
// 17 cells reached, E in 13 steps
// S.#oooo.
// o##o##o#
// oooo#.oE
// E costs 23
// A*: 23 in 13 steps
// 13
// shirt socks trousers tie jacket shoes
// 1,3 2,6 4 5
```

| Function | Result |
| --- | --- |
| `bfs<T: Eq + Hash>(start: T, next: (T) -> [T]) -> [T: int]` | The number of edges of a shortest path from `start` to each node it reaches, in the order the search reaches them, `start` first at 0 |
| `bfs_path<T: Eq + Hash>(start: T, goal: (T) -> bool, next: (T) -> [T]) -> Option<Path<T>>` | A path of the fewest edges to a node for which `goal` is true; `start` alone if it is one; `None` if none is reachable |
| `dfs<T: Eq + Hash>(start: T, next: (T) -> [T]) -> [T]` | The nodes reachable from `start` in depth-first preorder, the neighbours in the order `next` gives them |
| `dijkstra<T: Eq + Hash>(start: T, next: (T) -> [(T, int64)]) -> [T: int64]` | The cost of a cheapest path to each node reached, in the order Dijkstra's algorithm settles them, cheapest first |
| `dijkstra_path<T: Eq + Hash>(start: T, goal: (T) -> bool, next: (T) -> [(T, int64)]) -> Option<Path<T>>` | A cheapest path to a goal: Dijkstra's algorithm, stopping at the first goal it settles |
| `astar<T: Eq + Hash>(start: T, goal: (T) -> bool, next: (T) -> [(T, int64)], h: (T) -> int64) -> Option<Path<T>>` | A cheapest path to a goal by A*, `h(u)` the estimate of the cost from `u` to a goal |
| `topo_sort<T: Eq + Hash>(nodes: [T], next: (T) -> [T]) -> Result<[T], GraphError>` | `nodes` and every node their edges reach, each before the nodes its edges lead to; `Err(Cycle)` if there is no such order |
| `components<T: Eq + Hash>(nodes: [T], next: (T) -> [T]) -> [[T]]` | The connected components of `nodes` and every node their edges reach, an edge joining its ends whichever way it points |
| `bfs_dense(n: int, start: int, next: (int) -> [int]) -> [int]` | `bfs` over the nodes 0 to n - 1, a list of distances, -1 where it doesn't reach |
| `dijkstra_dense(n: int, start: int, next: (int) -> [(int, int64)]) -> [int64]` | `dijkstra` over the nodes 0 to n - 1, a list of costs, -1 where it doesn't reach |

| Type | Holds |
| --- | --- |
| `Path<T>` | `nodes: [T]`, from the start to the goal, both included; `cost: int64`, the sum of its edges' weights (the number of edges, for `bfs_path`) |
| `GraphError` | `Cycle`: no topological order exists. It has `message()` and implements `Format` |

## Nodes and edges

A node is any type a map key can be, `T: Eq + Hash`: an integer, a string, a tuple such as a grid position `(x, y)` or a state `((x, y), dir)`, or a struct that derives both. A weighted edge is a `(node, weight)` pair. A weight is an `int64`: a path's cost is a sum, which can pass the 2³¹ of an `int`, and [[Language/Standard-library/Heap]]'s `KeyedHeap` orders by `int64`. Weights must not be negative: a negative one is a failure in `dijkstra`, `dijkstra_path`, `astar` and `dijkstra_dense` (`dijkstra: edge weight -3 is negative`), where a cycle of negative cost made the search go on for ever. A path whose cost passes `int64`'s range is a failure too, and so is a cost plus `h` that does in `astar`.

A goal is a predicate, not a node, so a search can stop at any node that qualifies (`(s) => s.keys == all`), and `(p) => p == end` stops at one.

## The orders

- `bfs` and `dijkstra` return maps in the order they settle the nodes: `d.keys()` lists the nodes by distance.
- `dfs` visits a node's neighbours in the order `next` gives them, as a recursive search does, but with a list for a stack: a chain of 200 000 nodes is no deeper than one.
- `topo_sort` takes, of the nodes that may come next, the one that comes first in `nodes`, then those found through edges in the order they were found. With `nodes` sorted, it gives the least order, as Advent of Code 2018's day 7 asks.
- `components` gives each component's nodes in breadth-first order from its first node, and the components in the order of their first nodes in `nodes`.

## A*

`h(u)` estimates the cost from `u` to the nearest goal. The path found is a cheapest one when `h` never estimates more than the true cost, as the Manhattan distance doesn't on a grid whose steps cost at least 1. A node whose cost improves after it was taken from the heap is taken again, so an `h` that is admissible but not consistent still gives a cheapest path. With `h` always 0, A* is Dijkstra's algorithm; `dijkstra_path` is that.

## Dense nodes

`bfs` and `dijkstra` keep a map keyed by node, which costs a hash and a probe per edge. `bfs_dense` and `dijkstra_dense` take nodes numbered 0 to n - 1 and keep lists instead. A `start` or a neighbour outside them is a failure that names it (`bfs_dense: node 2 has a neighbour 3, out of range for 3 nodes`), and so is a negative `n`; with no nodes the result is empty whatever the start. On a grid, [[Language/Standard-library/Grid]]'s `index` and `pos` number the cells; a state such as a cell and a direction numbers as `index(p) * 4 + dir`.

## Pitfalls

- **Costs are `int64`**: write `1i64`.
- **Negative costs** stop the program.
- **`d[end]` when `end` can't be reached** is a missing key: use `d.get(end)`.
- **A search without an end**: if there are endlessly many places, `bfs` never finishes. Use `bfs_path`, which stops at the goal.
- **An estimate that is too high** makes `astar` miss the cheapest way.

## See also

[[Language/Standard-library/Grid]], [[Language/Standard-library/Heap]], [[Language/Standard-library/Unionfind]].
