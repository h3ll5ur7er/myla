# Generics and traits

Chapter 7 of the [[Tutorial]].

## Generic functions and types

```myla
fun largest<T: Ord>(xs: [T]) -> T {
    var best = xs[0]
    for x in xs {
        if x > best { best = x }
    }
    return best
}

struct Pair<A, B> {
    first: A,
    second: B,
}

fun swap<A, B>(p: Pair<A, B>) -> Pair<B, A> {
    return Pair { first: p.second, second: p.first }
}

fun main() {
    print(largest([3, 9, 4]))
    print(largest(["kiwi", "apple", "plum"]))
    let p = swap(Pair { first: 1, second: "one" })
    print(f"{p.first} {p.second}")
}
// output:
// 9
// plum
// one 1
```

A type parameter goes in angle brackets after the name; a bound such as `T: Ord` says what the body may do with a `T` (here, compare it). The checker checks each use: `largest` of a list of functions is an error where it is called.

## Traits

```myla
trait Describe {
    fun describe(self) -> str
}

struct Dog {
    name: str,
}

struct Robot {
    id: int,
}

impl Describe for Dog {
    fun describe(self) -> str {
        return self.name + " the dog"
    }
}

impl Describe for Robot {
    fun describe(self) -> str {
        return f"robot #{self.id}"
    }
}

impl Describe for int {
    fun describe(self) -> str {
        return f"the number {self}"
    }
}

fun introduce<T: Describe>(x: T) -> str {
    return "This is " + x.describe()
}

fun main() {
    print(introduce(Dog { name: "Rex" }))
    print(introduce(Robot { id: 7 }))
    print(introduce(42))
}
// output:
// This is Rex the dog
// This is robot #7
// This is the number 42
```

A trait lists method signatures; an `impl Trait for Type` gives them for a type, built-in types included. A trait has no default bodies.

## Operators

```myla
#derive(Eq)
struct Vec2 {
    x: float,
    y: float,
}

impl Add for Vec2 {
    fun add(self, other: Vec2) -> Vec2 {
        return Vec2 { x: self.x + other.x, y: self.y + other.y }
    }
}

impl Mul<float> for Vec2 {
    fun mul(self, k: float) -> Vec2 {
        return Vec2 { x: self.x * k, y: self.y * k }
    }
}

impl Format for Vec2 {
    fun format(self, spec: str) -> str {
        return f"({self.x}, {self.y})"
    }
}

fun main() {
    let a = Vec2 { x: 1.0, y: 2.0 }
    let b = Vec2 { x: 0.5, y: 0.5 }
    print(a + b * 2.0)
    print(a + b == Vec2 { x: 1.5, y: 2.5 })
}
// output:
// (2, 3)
// true
```

The operators are traits of the prelude: `Add` gives `+`, `Mul<float>` gives `* float`, `Eq` `==`, `Ord` `<` and the rest. `Format` is how a value prints, in `print` and in an f-string's hole.

Next: [[Tutorial/Iterators]].
