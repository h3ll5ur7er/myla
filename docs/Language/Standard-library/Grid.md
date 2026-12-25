# std.collections.grid

A rectangle of cells: a board, a map, a maze, a picture made of characters. Read one from text, look at cells and their neighbours, and print it again.

```myla
import std.collections.grid as grid

fun main() {
    var board = grid.parse("#.#\n..#\n###").expect("a grid")
    print(f"{board.width} by {board.height}")
    if let Some(cell) = board.at((1, 0)) { print(cell) }
    board.set((1, 1), 'o')
    print(board.text())
}
// output:
// 3 by 3
// .
// #.#
// .o#
// ###
```

**A position is `(x, y)`**: first the column, then the row, both from 0. `(0, 0)` is at the top left, and `y` grows downwards.

[TOC]

## Make one

| Function | Gives |
| --- | --- |
| `parse(text: str) -> Result<Grid<char>, GridError>` | each line a row, each character a cell |
| `parse_with<T>(text: str, f: (char) -> T) -> Result<Grid<T>, GridError>` | the same, each character turned into something else |
| `new<T>(width: int, height: int, fill: T) -> Grid<T>` | all cells the same |
| `of<T>(rows: [[T]]) -> Result<Grid<T>, GridError>` | from a list of rows |

The rows must have the same length. Otherwise you get the error `GridError.Ragged(row, cells, first)`, which prints as `row 2 has 1 cell, row 1 has 2` (also `message()`).

```myla
import std.collections.grid as grid

fun main() {
    let numbers = grid.parse_with("123\n456", (c) => c - '0').expect("digits")
    print(numbers.row(1).sum(0))
    if let Err(e) = grid.parse("ab\nc") { print(e) }
}
// output:
// 15
// row 2 has 1 cell, row 1 has 2
```

## Cells

| Method or field | Does |
| --- | --- |
| `at(p: (int, int)) -> Option<T>` | the cell; `None` outside the grid |
| `set(p: (int, int), v: T)` | changes a cell; outside the grid it stops the program |
| `in_bounds(p: (int, int)) -> bool` | whether the position is in the grid |
| `width: int`, `height: int` | the size |
| `find(v: T) -> Option<(int, int)>` | the first position with this value, row by row |
| `find_all(v: T) -> [(int, int)]` | all of them |
| `row(y: int) -> [T]`, `column(x: int) -> [T]` | a row, a column, as a list |

## Neighbours

| Method | Gives |
| --- | --- |
| `neighbours4(p: (int, int)) -> [(int, int)]` | the positions above, right, below and left |
| `neighbours8(p: (int, int)) -> [(int, int)]` | those and the four at the corners, clockwise from above |

Positions outside the grid are left out, so you needn't check the edges.

```myla
import std.collections.grid as grid

fun main() {
    let field = grid.parse("*..\n...\n.*.").expect("a field")
    var mines = 0
    for p in field.neighbours8((1, 1)) {
        if field.at(p) == Some('*') { mines += 1 }
    }
    print(mines)
}
// output:
// 2
```

## The whole grid

| Method | Gives |
| --- | --- |
| `positions() -> [(int, int)]` | all positions, row by row: `for p in g.positions()` |
| `iter()` | all cells, row by row: `for cell in g.iter()` |
| `map<U>(f: (T) -> U) -> Grid<U>` | a grid of the same size, each cell changed by `f` |
| `transposed() -> Grid<T>` | rows and columns swapped |
| `text() -> str` | the grid as text, for printing |

Two grids can be compared with `==`, and a grid can be a map key.

The cells are stored row by row in the list `cells`. `index(p) -> int` gives the place of a position in it, `pos(i: int) -> (int, int)` goes back.

## Pitfalls

- **`x` first, then `y`**: `(3, 0)` is in the top row.
- **`g.at(p)` gives an `Option`**, because `p` may lie outside. `g.set(p, v)` outside stops the program.
- **`print(g)`** doesn't work: write `print(g.text())`.
- **`parse` fails when rows differ in length.** Pad them first.
- **`for c in g`**: write `for c in g.iter()`, or `for p in g.positions()` for the positions.

## See also

[[Language/Standard-library/Graph]] to find ways through it, [[Language/Standard-library/Bitset]].
