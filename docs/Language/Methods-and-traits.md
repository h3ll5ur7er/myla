# Methods and traits

A method is a function that belongs to a type and is called on a value: `p.length()`. A trait is a list of methods that several types can have, so that one function can work with all of them. Traits also give your types operators, a printed form, and a place in `for` loops.

[TOC]

## Methods

Methods stand in an `impl` block for the type:

```myla
struct Counter {
    count: int,
}

impl Counter {
    fun doubled(self) -> int {
        return self.count * 2
    }

    fun add(var self, n: int) {
        self.count += n
    }
}

fun new_counter() -> Counter {
    return Counter { count: 0 }
}

fun main() {
    var c = new_counter()
    c.add(5)
    print(c.count)
    print(c.doubled())
}
// output:
// 5
// 10
```

- `self` is the value the method is called on, read-only. It is always the first parameter.
- With `var self`, the method can change the value it was called on, which must then be a `var` (or a part of one).
- There are no constructors or static methods. Write a function that builds the value, such as `new_counter()`.
- A type can have several `impl` blocks, in any file. Each method name exists once per type; there is no overloading. (Another package may have its own method of that name: [[Language/Modules#two-methods-with-one-name]].)
- A generic type names its parameters: `impl<T> Box<T> { … }`.
- A method may have the same name as a field: `c.count` is the field, `c.count()` the method.
- Methods can't be kept as values. Wrap the call in a lambda: `() => c.doubled()`.
- `priv fun` hides a method from other packages ([[Language/Modules#private-fields-and-methods]]).

### Methods for built-in types and enums

`impl` works for enums, numbers, strings, lists and maps as well:

```myla
impl int {
    fun is_even(self) -> bool { return self % 2 == 0 }
}

impl [int] {
    fun total(self) -> int {
        var sum = 0
        for x in self { sum += x }
        return sum
    }
}

enum Light { Red, Green }

impl Light {
    fun switch(var self) {
        self = match self { .Red => Light.Green, .Green => Light.Red }
    }
}

fun main() {
    print(4.is_even())
    print([1, 2, 3].total())
    var light = Light.Red
    light.switch()
    print(match light { .Red => "stop", .Green => "go" })
}
// output:
// true
// 6
// go
```

On these types, a `var self` method may assign `self` as a whole. A method that the built-in type already has can't be defined again.

## Traits

```myla
trait Shape {
    fun area(self) -> float
    fun name(self) -> str
}

struct Square { side: float }
struct Circle { radius: float }

impl Shape for Square {
    fun area(self) -> float { return self.side * self.side }
    fun name(self) -> str { return "square" }
}

impl Shape for Circle {
    fun area(self) -> float { return 3.0 * self.radius * self.radius }
    fun name(self) -> str { return "circle" }
}

fun describe<T: Shape>(s: T) -> str {
    return f"a {s.name()} of {s.area()}"
}

fun main() {
    print(describe(Square { side: 2.0 }))
    print(describe(Circle { radius: 1.0 }))
}
// output:
// a square of 4
// a circle of 3
```

- A trait lists the methods without bodies. `impl Trait for Type` must give every one of them, with the same parameters and results.
- `Self` in a trait means the type that implements it: `fun bigger(self, other: Self) -> bool`. In the `impl`, write the type's name.
- You can implement any trait for any type, also a trait of yours for `int`, or a library's trait for your struct.
- A trait can have type parameters: `trait Source<T> { fun next(var self) -> Option<T> }`, implemented as `impl Source<int> for Lines`. A type implements such a trait once.
- A trait isn't a type: there is no list of "any `Shape`". For values of different kinds in one list, use an enum.

### Functions without self

A trait can also ask for a function that is called on the type instead of a value:

```myla
trait Zero {
    fun zero() -> Self
}

impl Zero for int {
    fun zero() -> int { return 0 }
}

impl Zero for float {
    fun zero() -> float { return 0.0 }
}

fun total<T: Zero + Add>(xs: [T]) -> T {
    var sum = T.zero()
    for x in xs { sum = sum + x }
    return sum
}

fun main() {
    print(int.zero())
    print(total([1.5, 2.5]))
}
// output:
// 0
// 4
```

- Call it as `int.zero()`, `Money.zero()`, or `T.zero()` in generic code.
- For a generic type, write the name alone, `Box.zero()`; its arguments come from the expected type.
- Only traits can have such functions.

## Bounds

In a generic function, a type parameter `T` can be anything, so nothing can be done with it but passing it on. A **bound** says what `T` must be able to do:

| Bound | Allows |
| --- | --- |
| `T: Eq` | `==`, `!=` |
| `T: Ord` | `<`, `<=`, `>`, `>=` |
| `T: Add`, `Sub`, `Mul`, `Div`, `Rem`, `Neg` | the operator between two `T` |
| `T: Mul<float>` | `x * 2.0`, giving a `T` |
| `C: Index<int, float>` | `c[0]`, giving a `float` |
| `T: Format` | `print(x)`, `f"{x}"` |
| `T: Eq + Hash` | being a map key |
| `I: Iterator<T>` | `for x in it`, `it.next()` |
| `T: Shape` | the methods of your trait |

- `+` joins several: `T: Shape + Format`.
- A trait of a module is written with the module's name: `T: json.ToJson`.
- A generic trait needs its arguments: `I: Iterator<T>`, not `I: Iterator`.
- Numbers, `char` and `str` meet the bounds of their own operators.
- Bounds go on functions, methods and `impl` blocks, not on `struct` or `enum` declarations.

## Operator overloading

Implement one of these traits to use an operator with your type:

| Trait | Method | Gives |
| --- | --- | --- |
| `Add` `Sub` `Mul` `Div` `Rem` | `add` `sub` `mul` `div` `rem` `(self, other) -> …` | `+` `-` `*` `/` `%`, and `+=` … |
| `Neg` | `neg(self)` | `-x` |
| `Eq` | `eq(self, other) -> bool` | `==`, `!=` |
| `Ord` | `cmp(self, other) -> int`: negative, 0 or positive | `<` `<=` `>` `>=`, sorting |
| `Index<I, O>` | `index(self, i: I) -> O` | `x[i]` |
| `IndexSet<I, V>` | `set_index(var self, i: I, v: V)` | `x[i] = v` |

```myla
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

impl Mul<Vec2, Vec2> for float {
    fun mul(self, v: Vec2) -> Vec2 { return v * self }
}

fun main() {
    var pos = Vec2 { x: 1.0, y: 2.0 }
    let speed = Vec2 { x: 0.5, y: -1.0 }
    pos += speed * 2.0
    let far = 10.0 * pos
    print(f"{pos.x} {pos.y} {far.x}")
}
// output:
// 2 0 20
```

- `Mul` alone is "with my own type, giving my own type". `Mul<float>` takes a `float` on the right; `Mul<Vec2, float>` takes a `Vec2` and gives a `float`. A type can have several, told apart by the right side.
- For a number on the left, implement the trait for the number: `impl Mul<Vec2, Vec2> for float`.
- `Eq` and `Ord` compare two values of the same type.
- Call the operator, not the method: `a * 2.0`, not `a.mul(2.0)`.
- The operators between numbers can't be changed, and the bitwise ones can't be overloaded.

Sorting needs `Ord`:

```myla
struct Player {
    name: str,
    score: int,
}

impl Ord for Player {
    fun cmp(self, other: Player) -> int {
        return other.score - self.score     // the highest score first
    }
}

fun main() {
    let players = [Player { name: "Ann", score: 3 }, Player { name: "Bob", score: 8 }]
    for p in players.sorted() { print(p.name) }
}
// output:
// Bob
// Ann
```

## Printing your own type

`Format` says how a value looks in `print` and in an f-string:

```myla
struct Money {
    cents: int,
}

impl Format for Money {
    fun format(self, spec: str) -> str {
        return f"${self.cents / 100}.{self.cents % 100:02}"
    }
}

fun main() {
    let price = Money { cents: 1250 }
    print(price)
    print(f"It costs {price}.")
}
// output:
// $12.50
// It costs $12.50.
```

`spec` is what the hole says after a colon, `""` without one; `fmt.pad(text, spec)` from [[Language/Standard-library/Fmt]] applies a width and an alignment. Lists and maps can't have a `Format`.

## Derived traits

`#derive(…)` above a struct or enum writes the implementation for you:

| Derive | Gives |
| --- | --- |
| `#derive(Eq)` | `==` and `!=`: all fields equal |
| `#derive(Eq, Hash)` | also a map key |
| `#derive(Json)` | `json.encode` and `json.decode` ([[Language/Standard-library/Json#typed-values]]) |
| `#derive(Toml)` | `toml.encode` and `toml.decode` ([[Language/Standard-library/Toml#your-own-types]]) |

```myla
#derive(Eq, Hash)
struct Card {
    rank: int,
    suit: char,
}

fun main() {
    let a = Card { rank: 12, suit: 'h' }
    print(a == Card { rank: 12, suit: 'h' })
    var seen: [Card: int] = [:]
    seen[a] = 1
    print(seen.contains(a))
}
// output:
// true
// true
```

- Every field must have the trait itself. A generic type has it when its type arguments do.
- `Hash` needs `Eq`. `Ord` and `Format` can't be derived: write them.
- A type can't both derive a trait and implement it.

## Hash

To decide yourself when two keys are the same, write both traits. Values that are equal must add the same things to the hasher:

```myla
struct Tag {
    text: str,
}

impl Eq for Tag {
    fun eq(self, other: Tag) -> bool {
        return self.text.to_lower() == other.text.to_lower()
    }
}

impl Hash for Tag {
    fun hash(self, h: Hasher) -> Hasher {
        return h.add(self.text.to_lower())
    }
}

fun main() {
    var seen: [Tag: int] = [:]
    seen[Tag { text: "Red" }] = 1
    seen[Tag { text: "RED" }] = 2
    print(seen.len())
}
// output:
// 1
```

`h.add(x)` takes any value that has `Hash` itself and gives the next hasher, so several fields are chained: `h.add(self.x).add(self.y)`. More on [[Language/Standard-library/Hash]].

## Iterators

A type with an `impl Iterator<T>` can be walked by `for`. Its `next` gives `Some` value each time, then `None`:

```myla
struct Countdown {
    n: int,
}

impl Iterator<int> for Countdown {
    fun next(var self) -> Option<int> {
        if self.n == 0 { return None }
        self.n -= 1
        return Some(self.n + 1)
    }
}

fun total<I: Iterator<int>>(it: I) -> int {
    var sum = 0
    for x in it { sum += x }
    return sum
}

fun main() {
    for x in (Countdown { n: 3 }) { print(x) }
    print(total(Countdown { n: 4 }))
}
// output:
// 3
// 2
// 1
// 10
```

- The loop works on a copy, so the iterator you gave it stays where it was.
- `std.iter` has functions that take, filter, combine and sum up iterators: [[Language/Standard-library/Iter]].

## Pitfalls

- **`fun new() -> P` inside `impl P`**: `function 'new' in 'impl P' has no 'self': only a trait's functions go without one`. Make it a function outside the `impl`.
- **`p.add(1)` with `let p`**: `cannot call the mutating method 'add' on an immutable receiver (declare it with 'var')`.
- **Changing a field in a method with plain `self`**: `cannot assign to an immutable binding`. Write `var self`.
- **A body in a trait**: `expected a method signature ('fun ...') in trait body, found '{'`. There are no default methods; write a function with a bound.
- **`Self` in an `impl`**: `'Self' is only valid inside a trait declaration`. Write the type's name.
- **A value without the trait a function asks for**: `type 'int32' does not satisfy the bound 'L: Labelled' required by 'text'`. When only a few types have the trait, the message lists them; where one of them is `str`, it suggests an f-string: `f"{clicks}"`.
- **`v * 2` with `Mul<float>`**: `operator '*' is not defined for 'Vec2' and 'int32'`. Write `2.0`.
- **`a > b` on a `T`**: `operator '>' on a value of type parameter 'T' requires the bound 'T: Ord'`.
- **`for` over a type with a `next` method only**: it needs `impl Iterator<T> for …`.
- **Methods of async code**: a trait's method can't be `async`.

- **A method that an imported module already has on that type**: `duplicate method 'store' for type '[T]'`, with a note that names the other one. Rename yours ([[Language/Modules#two-methods-with-one-name]]).

## See also

[[Language/Generics]], [[Language/Structs-enums-and-match]], [[Language/Attributes-and-testing]], the lessons [[Tutorial/Structs-and-methods]] and [[Tutorial/Generics-and-traits]].
