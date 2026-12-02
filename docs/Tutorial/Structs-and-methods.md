# Structs and methods

Chapter 3 of the [[Tutorial]].

## A struct and its methods

```myla
struct Point {
    x: int,
    y: int,
}

impl Point {
    fun manhattan(self) -> int {
        return self.x.abs() + self.y.abs()
    }

    fun shifted(self, dx: int, dy: int) -> Point {
        return Point { x: self.x + dx, y: self.y + dy }
    }

    fun move_by(var self, dx: int) {
        self.x += dx
    }
}

fun origin() -> Point {
    return Point { x: 0, y: 0 }
}

fun main() {
    var p = origin().shifted(3, -4)
    print(p.manhattan())
    p.move_by(10)
    print(f"({p.x}, {p.y})")
}
// output:
// 7
// (13, -4)
```

- Fields are separated by commas; a struct literal names every field.
- Methods live in an `impl` block. `self` is a copy the method may read; `var self` lets it change the value it was called on, which must then be a `var`.
- There are no constructors or static methods: a free function such as `origin()` makes values.

## Values, not references

```myla
struct Counter {
    n: int,
}

fun main() {
    var a = Counter { n: 1 }
    var b = a
    b.n = 5
    print(f"{a.n} {b.n}")

    let xs = [1, 2]
    var ys = xs
    ys.push(3)
    print(f"{xs.len()} {ys.len()}")
}
// output:
// 1 5
// 2 3
```

Assigning a struct or a list makes a new value: changing `b` leaves `a` as it was. There are no references, no borrowing and no `null`. Copies are cheap: a list is copied only when one of its holders changes it (copy-on-write).

## Equality

```myla
#derive(Eq)
struct Card {
    rank: int,
    suit: char,
}

fun main() {
    let a = Card { rank: 12, suit: 'h' }
    let b = Card { rank: 12, suit: 'h' }
    print(a == b)
}
// output:
// true
```

`#derive(Eq)` gives a struct `==`; `#derive(Eq, Hash)` makes it a map key too.

Next: [[Tutorial/Enums-and-match]].
