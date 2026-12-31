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
- `describe` is called with one type at a time. For values of different types in one list, write `any Shape`: [[#trait-objects]].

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

### Async methods

A trait can declare an `async fun`: a method that may wait ([[Language/Concurrency]]). A type implements it with an `async fun`, or with a plain `fun` when it has nothing to wait for:

```myla
import std.task as task

trait Source {
    async fun read(var self, n: int) -> str
}

struct Memory {
    text: str,
}

impl Source for Memory {
    fun read(var self, n: int) -> str {              // everything is there
        let part = self.text[:n]
        self.text = self.text[n:]
        return part
    }
}

struct Slow {
    source: Memory,
}

impl Source for Slow {
    async fun read(var self, n: int) -> str {
        await task.sleep(5)
        return self.source.read(n)
    }
}

async fun words<S: Source>(s: S) -> str {
    var source = s
    let first = await source.read(4)                   // `await`, whatever `S` is
    return first + "|" + await source.read(4)
}

async fun main() {
    let text = Memory { text: "tea time" }
    print(await words(text))
    print(await words(Slow { source: text }))
}
// output:
// tea |time
// tea |time
```

- The trait decides about the `await`. In generic code every call of an async method needs one, and so the calling function is async too.
- A plain `fun` in the trait can only be implemented by a plain `fun`.
- On a value whose type you know, the type's own method counts: `read` of a `Memory` needs no `await`. One is allowed, so the line needs no change when the `Memory` becomes a `Slow`.
- A function without `self` can be async as well: `async fun open(path: str) -> Self` is called `await T.open(path)`.
- `any Source` works as well, whichever way the type inside implements the method: [[#objects-that-wait]].
- The operators' traits, `Eq`, `Ord`, `Hash`, `Format` and `Iterator` have plain methods only.

### Actors with traits

An actor ([[Language/Concurrency#actors]]) can implement a trait whose methods are all async, because every call into an actor is awaited. Generic code then works with the actor, which its callers share, as well as with a struct, which everybody has a copy of:

```myla
trait Store {
    async fun load(self, key: str) -> Option<str>
    async fun save(self, key: str, value: str)
}

actor Memory {
    rows: [str: str],
}

impl Store for Memory {
    fun load(self, key: str) -> Option<str> { return self.rows.get(key) }

    fun save(var self, key: str, value: str) { self.rows[key] = value }
}

struct Nothing {}                                      // keeps nothing: for a test

impl Store for Nothing {
    fun load(self, key: str) -> Option<str> { return None }

    fun save(self, key: str, value: str) {}
}

async fun greet<S: Store>(store: S, name: str) -> str {
    if let Some(old) = await store.load("name") { return f"{name}, after {old}" }
    await store.save("name", name)
    return f"{name} is the first"
}

async fun main() {
    let memory = Memory { rows: [:] }
    print(await greet(memory, "Ada"))
    print(await greet(memory, "Bob"))                  // the same actor
    print(await greet(Nothing {}, "Ada"))
    print(await greet(Nothing {}, "Bob"))
}
// output:
// Ada is the first
// Bob, after Ada
// Ada is the first
// Bob is the first
```

- The actor's methods can be plain ones, although their callers wait. A plain method runs to its end before the actor serves the next call; an `async` one lets others in at each `await`.
- Where the trait says `self`, an actor's method may say `var self` and change the actor's fields. The caller's handle stays the same, so it can be in a `let`. A struct's method must say what the trait says.
- A function without `self` in the trait can be a plain `fun`: it is called on the type, not on an actor.
- Inside the actor, `await self.load(key)` of a plain method is allowed. It is an ordinary call: no other call comes in between.
- An `any Store` can hold the actor as well: [[#one-object-for-all]].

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

## Trait objects

`any Shape` is a type: a value of any type that has the trait `Shape`. Such a value is called a **trait object**, or object for short. With it, one list or one field can hold values of different types:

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

fun total(shapes: [any Shape]) -> float {
    var sum = 0.0
    for s in shapes { sum += s.area() }
    return sum
}

fun main() {
    let shapes: [any Shape] = [Square { side: 2.0 }, Circle { radius: 1.0 }]
    for s in shapes { print(s.name()) }
    print(total(shapes))
}
// output:
// square
// circle
// 7
```

- An object has the methods of its trait and nothing else. The call runs the method of the type inside.
- `any Shape` can stand wherever a type can: a parameter, a result, a field, a list's elements, a map's values, `Option<any Shape>`.
- An async method of the trait is awaited on the object too: [[#objects-that-wait]].
- A trait with type parameters needs its arguments: `any Iterator<int>`. A module's trait is written with the module's name: `any io.Read`.
- An object can hold others: `struct Group { items: [any Shape] }` may have the trait `Shape` itself.
- `any` is a keyword only here, before a trait's name. Elsewhere it is an ordinary name.

### Object, generics or enum

| Use | When | Example |
| --- | --- | --- |
| a bound, `<S: Shape>` | each call works with one type, known where the call is written | sorting, a function that measures one shape |
| `any Shape` | the types are mixed, or known only when the program runs; anyone can add a type | a list of different shapes, a stream that is a file or a compressed file |
| an enum | you know all the kinds and want to treat each differently | the parts of a message, the states of a game |

An object costs more than a bound. A call through one takes about twice as long as a call in a generic function, which shows only when the method does very little. Turning a value into an object allocates memory, every time. So take a bound in a loop that runs millions of times, and an object where it makes the program simpler.

If a value has only one thing to do, you need no trait: a function value such as `(str) -> int` does it ([[Language/Functions-and-closures#function-values]]).

### How a value becomes an object

By itself, wherever the type is written as an object. Everywhere else, with `as`:

```myla
trait Pet {
    fun sound(self) -> str
}

struct Dog {}
struct Cat { hungry: bool }

impl Pet for Dog {
    fun sound(self) -> str { return "woof" }
}

impl Pet for Cat {
    fun sound(self) -> str { return if self.hungry { "MEOW" } else { "purr" } }
}

fun hear(p: any Pet) { print(p.sound()) }

fun choose(quiet: bool) -> any Pet {
    return if quiet { Cat { hungry: false } } else { Dog {} }    // a result
}

fun main() {
    hear(Dog {})                                          // an argument
    let first: any Pet = Cat { hungry: true }             // a variable with its type
    var pets: [any Pet] = [first, Dog {}]                 // the elements of a list
    pets.push(choose(true))
    let cats = [Cat { hungry: true }, Cat { hungry: false }]
    pets.extend(cats.map((c) => c as any Pet))            // nothing says it here: `as`
    print(pets.map((p) => p.sound()).join(" "))
}
// output:
// woof
// MEOW woof purr MEOW purr
```

A list, a map or an option that exists already isn't converted as a whole, as each element would have to be:

```myla error
trait Pet {
    fun sound(self) -> str
}

struct Cat {}

impl Pet for Cat {
    fun sound(self) -> str { return "purr" }
}

fun hear_all(pets: [any Pet]) {
    for p in pets { print(p.sound()) }
}

fun main() {
    let cats = [Cat {}, Cat {}]
    hear_all(cats)
}
```

```text
type error: argument type mismatch in call to 'hear_all': expected '[any Pet]', found '[Cat]'
help: a list isn't converted as a whole; write 'cats.map((x) => x as any Pet)'
```

### An object is a value

In Java, C# or Python, two variables can refer to the same object. In Myla an object is a value like any other: assigning it, passing it or putting it into a struct gives a copy, and changing one leaves the others as they are. Two screens that get the same store have two stores:

```myla
trait Store {
    fun save(var self, note: str)
    fun count(self) -> int
}

struct Memory { notes: [str] }

impl Store for Memory {
    fun save(var self, note: str) { self.notes.push(note) }
    fun count(self) -> int { return self.notes.len() }
}

struct Screen { store: any Store }

fun main() {
    let store: any Store = Memory { notes: [] }
    var editor = Screen { store: store }
    let archive = Screen { store: store }
    editor.store.save("buy milk")
    print(editor.store.count())
    print(archive.store.count())
    print(store.count())
}
// output:
// 1
// 0
// 0
```

- A copy is cheap: the content is copied only when one of the copies is changed.
- A `var self` method needs a `var` place, as on any value.
- To share one store, keep it in one place and pass it on from there, or make it an actor ([[#one-object-for-all]]).
- A task that gets an object gets a copy as well.

### Objects that wait

A trait's async methods are awaited on an object as they are on any value. So a list can hold everything that delivers something sooner or later:

```myla
import std.task as task

trait Source {
    async fun read(var self) -> str
}

struct Memory { words: [str] }
struct Slow { ms: int, reads: int }

impl Source for Memory {
    fun read(var self) -> str { return self.words.pop() }          // nothing to wait for
}

impl Source for Slow {
    async fun read(var self) -> str {
        await task.sleep(self.ms)
        self.reads += 1
        return f"slow {self.reads}"
    }
}

async fun main() {
    var sources: [any Source] = [Memory { words: ["tea", "milk"] }, Slow { ms: 5, reads: 0 }]
    let before = sources[1]
    for i in 0..2 {
        for j in 0..sources.len() { print(await sources[j].read()) }
    }
    var again = before
    print(await again.read())
}
// output:
// milk
// slow 1
// tea
// slow 2
// slow 1
```

- The method runs in the task that calls it. A time limit, a cancel or a group reaches it as it reaches any async function.
- The call on the object is always awaited, also when the type's own method is a plain `fun`, like the one of `Memory`. Such a call never waits: no other task gets a turn in between.
- The object is still a value: a copy made before the call, like `before`, or one that a child task got, doesn't see what the method changes.
- In a field of an actor the method works on a copy, which is written back when it ends: [[Language/Concurrency#awaiting-a-method-of-a-field]].

### One object for all

An actor ([[Language/Concurrency#actors]]) with a trait becomes an object, too. A copy of such an object is a copy of the actor's handle, so everybody who has one reaches the same actor. That is how several parts of a program share a service without knowing its type:

```myla
trait Store {
    async fun save(self, note: str)
    async fun count(self) -> int
}

actor Memory { notes: [str] }

impl Store for Memory {
    fun save(var self, note: str) { self.notes.push(note) }
    fun count(self) -> int { return self.notes.len() }
}

struct Screen { store: any Store }

async fun main() {
    let store: any Store = Memory { notes: [] }
    let editor = Screen { store: store }
    let archive = Screen { store: store }
    await editor.store.save("buy milk")
    print(await editor.store.count())
    print(await archive.store.count())
}
// output:
// 1
// 1
```

- The rules for the trait and the actor are those of [[#actors-with-traits]]: all methods async in the trait, and `self` there, although the actor's `save` has `var self`. The call changes the actor, not the object, so `editor` can be a `let`.
- A test can put something simpler in the actor's place: a struct with plain methods. Then each screen has its own copy again.
- What goes into the actor and what comes out are copies, as in every call of an actor.

### Several traits

`+` asks for more than one trait, as in a bound:

```myla
import std.io as io
import std.bytes as bytes
from std.ioerror import IoError

fun text(r: any io.Read) -> Result<str, IoError> {
    var stream = r
    return Ok(bytes.to_str(stream.read(100)?))
}

fun twice(r: any io.Read + io.Seek) -> Result<str, IoError> {
    var stream = r
    let first = bytes.to_str(stream.read(100)?)
    stream.seek(.Start(0))?
    return Ok(first + ", " + text(stream)?)      // fewer traits: by itself
}

fun main() {
    print(twice(io.from_str("again")).unwrap_or("failed"))
}
// output:
// again, again
```

- The order doesn't matter: `any Read + Seek` and `any Seek + Read` are one type.
- An object with more traits becomes one with fewer by itself where the type says so, or with `as`. That costs nothing.
- The other way isn't possible: `the type inside may lack 'Seek': ask for both where the object is made`.
- Two traits that both have a method of the same name can't be combined, as no type can have both.
- For a combination you use often, write an alias: `typealias Source = any io.Read + io.Seek`.

### Which traits can be objects

A trait can stand after `any` when each of its methods can be called without knowing the type inside. The error stands where the type is written and begins with `the trait 'X' can't be used as a type`:

| The trait has | The message goes on | Instead |
| --- | --- | --- |
| a function without `self`, `fun zero() -> Self` | `'zero' has no 'self', so there is no value to find it by` | a bound, `<T: Zero>` |
| another `Self` as a parameter, `fun bigger(self, other: Self)` | `'bigger' takes another 'Self', which could be of a different type` | a bound, or `other: any Size` |
| `Self` as a result, `fun scaled(self, k: float) -> Self` | `'scaled' returns 'Self', and the type isn't known here` | `-> any Shape` in the trait, or a bound |

`Eq`, `Ord`, `Hash` and the operators' traits (`Add`, `Mul`, …) can't be objects either: what they do depends on the exact types of the values. `Format`, `Iterator<T>` and the streams of std.io can: `Read`, `Write` and `Seek`, and for tasks `AsyncRead`, `AsyncWrite` and `Close`. Async methods are no obstacle.

### What an object can't do

| | Message or rule |
| --- | --- |
| Compare | `operator '==' is not defined for 'any Shape'`; the same for `<`. The two may be of different types. Compare what the methods give: `a.name() == b.name()` |
| Be a map's key | `map key type must be Eq and Hash`. Use a name or a number as the key |
| Show its fields | `'any Shape' has no field 'radius': it has the methods of 'Shape'` |
| Become the type inside again | `cannot cast from 'any Shape' to 'Circle'`, and no `match` on the type. Give the trait a method for what you need |
| Print | only with `Format` among its traits: `any Shape + Format` |
| Have methods of its own | `impl any Shape` isn't possible. Write a function that takes one |
| Be a `const`, or the result a `#test` compares | test a function that calls the methods and gives what they give |

### Objects and bounds

`any Shape` has the trait `Shape`, so it can be used where a bound asks for it. Generic functions work with objects unchanged:

```myla
trait Shape {
    fun area(self) -> int
}

struct Square { side: int }
struct Strip { length: int }

impl Shape for Square {
    fun area(self) -> int { return self.side * self.side }
}

impl Shape for Strip {
    fun area(self) -> int { return self.length }
}

fun largest<S: Shape>(shapes: [S]) -> S {
    var best = shapes[0]
    for s in shapes {
        if s.area() > best.area() { best = s }
    }
    return best
}

fun main() {
    print(largest([Square { side: 2 }, Square { side: 3 }]).side)    // S is Square
    let mixed: [any Shape] = [Square { side: 2 }, Strip { length: 7 }]
    print(largest(mixed).area())                                     // S is any Shape
}
// output:
// 3
// 7
```

With `<S: Shape>`, all the shapes of one call have the same type, and the result still has it: `.side` works. With `[any Shape]`, each can be of another type.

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
| `#derive(Eq, Ord)` | also `<`, `<=`, `>`, `>=` and `cmp`, so a list of them can be sorted |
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
- `Hash` and `Ord` need `Eq`. `Format` can't be derived: write it.
- A type can't both derive a trait and implement it.

### The derived order

`#derive(Eq, Ord)` compares a struct's fields in the order they are declared; the first that differs decides. An enum's variants are ordered as they are declared, and two values of the same variant by their payload:

```myla
#derive(Eq, Ord)
struct Version {
    major: int,
    minor: int,
}

#derive(Eq, Ord)
enum Priority {
    Low,
    Normal,
    Urgent(int),
}

fun main() {
    let versions = [Version { major: 1, minor: 10 }, Version { major: 0, minor: 9 }, Version { major: 1, minor: 2 }]
    for v in versions.sorted() { print(f"{v.major}.{v.minor}") }
    print(Priority.Normal < Priority.Urgent(1))
    print(Priority.Urgent(2) < Priority.Urgent(1))
}
// output:
// 0.9
// 1.2
// 1.10
// true
// false
```

- So the most important field goes first, and the least variant.
- Every field needs `<`: numbers, `char`, `str` and types with `Ord` have it. `bool`, `Option`, tuples, lists and maps don't (`cannot derive Ord for struct 'P': field 'on' has type 'bool', which isn't Ord`). Write `impl Ord` for such a type.
- For another order, the greatest first or by one field, write `impl Ord`, or sort with [[Language/Standard-library/List|xs.sort_by]].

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
- **`async fun name` in an `impl` where the trait has a plain `fun name`**: `method 'name' in impl of trait 'Named' for 'File' can't be 'async': the trait's method isn't, and it is called without 'await'`. Make it `async` in the trait, or don't wait in it.
- **An actor and a trait with a plain method**: `an actor can't implement 'Named': its method 'name' isn't async, and a call into an actor is awaited`. Make the method `async` in the trait; the types that implement it can keep their plain `fun`.
- **`var self` in a struct's method where the trait has `self`**: `method 'save' in impl of trait 'Store' for 'Notes' has receiver 'var self' but the trait declares 'self'`. Only an actor's method may do that. Write `var self` in the trait, or make the type an actor.
- **An async method of a trait called without `await`**: `a call to the async method 'read' needs 'await'`, also when the type's own method is a plain `fun`.
- **A trait where a type belongs**, `s: Shape`: `'Shape' is a trait, not a type`. Write `any Shape`, or `<S: Shape>` and `s: S`.
- **A list of different types without its type**, `let xs = [Square { side: 2.0 }, Circle { radius: 1.0 }]`: `type mismatch: 'Square' vs 'Circle'`. Write `let xs: [any Shape] = …`.
- **An object of a trait that isn't implemented**: `expected 'any Shape', found 'Cat'`, with the help `'Cat' isn't Shape (it needs 'impl Shape for Cat')`.
- **A method that an imported module already has on that type**: `duplicate method 'store' for type '[T]'`, with a note that names the other one. Rename yours ([[Language/Modules#two-methods-with-one-name]]).

## See also

[[Language/Generics]], [[Language/Structs-enums-and-match]], [[Language/Concurrency]], [[Language/Attributes-and-testing]], the lessons [[Tutorial/Structs-and-methods]], [[Tutorial/Generics-and-traits]] and [[Tutorial/Values-of-different-types]].
