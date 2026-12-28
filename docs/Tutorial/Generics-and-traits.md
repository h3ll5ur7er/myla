# Generics and traits

Lesson 14 of the [[Tutorial]].

The function that finds the largest number of a list looks exactly like the one that finds the last word of the alphabet. **Generics** let you write it once, for any type. **Traits** say what a type must be able to do for that.

## One function for many types

```myla
fun last_or<T>(xs: [T], default: T) -> T {
    if xs.len() == 0 { return default }
    return xs[^1]
}

fun main() {
    print(last_or([1, 2, 3], 0))
    print(last_or(["a", "b"], "nothing"))
    let empty: [str] = []
    print(last_or(empty, "nothing"))
}
// output:
// 3
// b
// nothing
```

`<T>` after the name introduces a **type parameter**: a placeholder for a type. In the first call `T` is `int`, in the second `str`; Myla works it out. You have used generic types already: `Option<int>`, `[str]`.

## Asking for an ability

The body above only passes values along. To compare two of them, `T` must be comparable. A **bound** says so:

```myla
fun largest<T: Ord>(xs: [T]) -> T {
    var best = xs[0]
    for x in xs {
        if x > best { best = x }
    }
    return best
}

fun main() {
    print(largest([3, 9, 4]))
    print(largest(["kiwi", "apple", "plum"]))
}
// output:
// 9
// plum
```

`T: Ord` reads "any type `T` that has an order". `Ord` is a trait. Others are `Eq` (has `==`), `Add` (has `+`) and `Format` (can be printed).

## Your own trait

A trait is a list of methods. Every type that has them can take part:

```myla
trait Animal {
    fun name(self) -> str
    fun sound(self) -> str
}

struct Dog {
    name: str,
}

struct Duck {}

impl Animal for Dog {
    fun name(self) -> str { return self.name }
    fun sound(self) -> str { return "woof" }
}

impl Animal for Duck {
    fun name(self) -> str { return "the duck" }
    fun sound(self) -> str { return "quack" }
}

fun introduce<A: Animal>(a: A) -> str {
    return f"{a.name()} says {a.sound()}"
}

fun main() {
    print(introduce(Dog { name: "Rex" }))
    print(introduce(Duck {}))
}
// output:
// Rex says woof
// the duck says quack
```

- `trait Animal { … }` lists the methods, without bodies.
- `impl Animal for Dog { … }` provides them for `Dog`. All must be there.
- `introduce` works for every type with the trait, also for ones written later.

## Teaching a type to print itself

`Format` is a trait of the library. Implement it, and `print` and f-strings accept your type:

```myla
struct Time {
    hours: int,
    minutes: int,
}

impl Format for Time {
    fun format(self, spec: str) -> str {
        return f"{self.hours}:{self.minutes:02}"
    }
}

fun main() {
    let start = Time { hours: 9, minutes: 5 }
    print(start)
    print(f"We start at {start}.")
}
// output:
// 9:05
// We start at 9:05.
```

## Operators for your type

Operators are traits too. `Add` gives `+`, `Ord` gives `<`, `>` and sorting:

```myla
struct Money {
    cents: int,
}

impl Add for Money {
    fun add(self, other: Money) -> Money {
        return Money { cents: self.cents + other.cents }
    }
}

impl Ord for Money {
    fun cmp(self, other: Money) -> int {
        return self.cents - other.cents
    }
}

fun main() {
    let coffee = Money { cents: 250 }
    let cake = Money { cents: 420 }
    print((coffee + cake).cents)
    print(coffee < cake)
}
// output:
// 670
// true
```

`cmp` returns a negative number when `self` comes first, 0 when they are equal, and a positive number otherwise.

## Generic types

Structs and enums can have type parameters too:

```myla
struct Stack<T> {
    items: [T],
}

impl<T> Stack<T> {
    fun put(var self, item: T) {
        self.items.push(item)
    }

    fun take(var self) -> Option<T> {
        if self.items.len() == 0 { return None }
        return Some(self.items.pop())
    }
}

fun main() {
    var plates: Stack<str> = Stack { items: [] }
    plates.put("blue")
    plates.put("red")
    print(plates.take().unwrap_or("none"))
    print(plates.take().unwrap_or("none"))
    print(plates.take().unwrap_or("none"))
}
// output:
// red
// blue
// none
```

## Try it

1. Write `count<T: Eq>(xs: [T], wanted: T) -> int`, which counts how often a value is in a list.
2. Give the struct `Point { x: int, y: int }` a printed form such as `(3, 4)`, and a `+`.

<details><summary>Solution</summary>

```myla
fun count<T: Eq>(xs: [T], wanted: T) -> int {
    var n = 0
    for x in xs {
        if x == wanted { n += 1 }
    }
    return n
}

struct Point {
    x: int,
    y: int,
}

impl Format for Point {
    fun format(self, spec: str) -> str { return f"({self.x}, {self.y})" }
}

impl Add for Point {
    fun add(self, other: Point) -> Point {
        return Point { x: self.x + other.x, y: self.y + other.y }
    }
}

fun main() {
    print(count([1, 2, 1], 1))
    print(count(["a", "b"], "c"))
    print(Point { x: 1, y: 2 } + Point { x: 2, y: 2 })
}
// output:
// 2
// 0
// (3, 4)
```

</details>

## Common mistakes

- **Using `>` on a `T` without a bound**: `operator '>' on a value of type parameter 'T' requires the bound 'T: Ord'`.
- **A method missing in the `impl`**: `impl of trait 'Animal' for 'Dog' is missing method(s): sound`.
- **Writing a body in the trait**: only the first line of each method stands there.
- **A list of different animals**: `[Dog { name: "Rex" }, Duck {}]` alone is a `type mismatch`. The next lesson shows how to keep them together.

## Summary

- `fun f<T>(…)` works for any type, `<T: Trait>` for any type with that ability.
- `trait` lists methods, `impl Trait for Type` provides them.
- `Format`, `Eq`, `Ord` and `Add` connect your types to printing and operators.

## Look it up

[[Language/Generics]], [[Language/Methods-and-traits#traits]], [[Language/Methods-and-traits#operator-overloading]].

Next: [[Tutorial/Values-of-different-types]].
