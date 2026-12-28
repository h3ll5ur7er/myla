# Trait objects

What it would mean for Myla to let a trait be used as a type: a parameter, a field or a list that takes any value whose type has the trait, without a type parameter. The owner's question of 27 December 2026, read from the code and measured that day at `cc4dd294`. Part of [[Project/Proposals]].

**Revised on 28 December 2026** after the owner's first answers. D906: several traits are allowed, `Read + Seek`, as in a bound; the first version of this page had refused it. D898, the spelling, is open: section 2 compares `any Shape` with the bare name `Shape`. The other sections write `any`; with the bare name, leave the word out. The rest isn't decided.

**Being built** since 28 December 2026: D897 to D909 decide it, with `any` as the spelling. Steps 1 to 5 of section 6 are in ([[MYLA-2441]] to [[MYLA-2445]]): the checker, the interpreter and native code on every target, but for an object with `Format` among its traits, which only the interpreter runs until step 7 (D930). How it is made: [[Architecture/Type-checker]], [[Architecture/Interpreter]] and [[Architecture/Native-backend#trait-objects]], with the calls measured again.

[TOC]

## The answer

**What it is.** A new kind of type, written `any Shape`. A value of it holds one value of some type that implements `Shape`, and the program finds the method to call while it runs.

```myla fragment
fun describe(s: any Shape) -> str {          // no <T: Shape>
    return f"a {s.name()} of {s.area()}"
}

let shapes: [any Shape] = [Square { side: 2.0 }, Circle { radius: 1.0 }]
for s in shapes { print(describe(s)) }
```

**The recommendation is to build it**, small: one or several traits, value semantics like everything else, no downcast, no references. It closes a real hole: Myla has no way today to keep *a value with state and several methods whose type is not known* in a field or a list without writing an enum by hand.

**What it costs.** Not a new runtime: an object can be laid out like a closure's environment, which every back end already counts, frees and copies between tasks. About 1,750 to 2,550 lines of compiler and 800 to 1,150 of tests, most of it in the checker and the lowering. A call costs about what a call of a function value costs, measured with a stand-in at 1.6 ns against 2.1. Programs that don't use it don't change.

**What `+` adds.** Nothing when the program runs, if the method table belongs to the concrete type and not to a pair of type and trait. An object of `Read + Seek` is then an object of `Read` as it stands. It costs 150 to 250 lines, nearly all in the checker, and some empty places in the tables (section 5).

**What it doesn't give.** A shared service. An object is a value, so two holders of one `any Store` have two stores (section 3). Services with shared state stay actors, and an actor behind a trait needs [[MYLA-434]] first.

**If only the angle brackets bother you:** a bare `<T: Shape>` can be hidden by sugar, `fun describe(s: some Shape)`, which stays monomorphized and costs nothing when it runs. It is cheap, but it gives neither the list nor the field (section 2).

## 1. What it is for

### What generics and enums give, and where they stop

| Tool | Good at | Stops at |
| --- | --- | --- |
| A bound, `<T: Shape>` | one type at a time; inlined; no allocation | a list of different types; a type chosen while the program runs; a field makes its struct generic, and then every signature that names it |
| An enum | a closed set the author knows; `match` | a type from another package; each method is a `match` that names every variant |
| A struct of functions | any number of types; `async`; one or a few functions | a method that changes the value: a closure can't change what it captured (D93); each function has its own environment |

The third row is how the repository gets by. `lib/` has 83 struct fields that hold a function. Most are one function each and are right as they are. The cases below aren't.

### A stream whose type isn't known

`std.io`'s adapters take the stream as a type parameter ([[lib/std/io.my]]): `Buffered<R>`, `CsvStreamReader<R>`, `Decoder<R>`. A program that opens a plain or a compressed file has two types where it wants one variable. Before:

```myla fragment
fun load(path: str) -> Result<int, IoError> {
    let f = fs.open(path)?
    if path.ends_with(".gz") {
        return Ok(rows(gzip_reader(f)))      // rows<Decoder<File>>
    }
    return Ok(rows(f))                       // rows<File>: the whole reader compiled again
}
```

After:

```myla fragment
fun load(path: str) -> Result<int, IoError> {
    let f = fs.open(path)?
    let input: any Read = if path.ends_with(".gz") { gzip_reader(f) } else { f }
    return Ok(rows(input))                   // rows<any Read>, once
}
```

`rows` calls `csv.stream_reader`, which is generic today and needs no change: `any Read` meets `R: Read` (section 7).

A struct of functions can't do this one. A read moves the cursor, and the closure may not:

```myla error
import std.io as io
from std.io import Read
from std.ioerror import IoError

struct Source {
    read: (int) -> Result<[uint8], IoError>,
}

fun source<R: Read>(r: R) -> Source {
    return Source { read: (n: int) => r.read(n) }
}
```

```text
type error: a lambda can't change 'r', a variable it captures: it holds a copy of its own
```

### Rows of a list or a tree in lib/ui

A tree hands its rows to the list as six functions ([[lib/ui/containers.my]], `TreeRows`). It is a method table written by hand: about 100 bytes and six environments, several of which capture the same lists. Before:

```myla fragment
pub struct TreeRows {
    priv count: int,
    priv key_at: (int) -> str,
    priv depth_at: (int) -> int,
    priv parent_at: (int) -> int,
    priv has_kids: (int) -> bool,
    priv build: (int) -> View,
    priv find: (str) -> int,
}
```

After, 8 bytes and one cell:

```myla fragment
trait Rows {
    fun count(self) -> int
    fun key_at(self, i: int) -> str
    fun build(self, i: int) -> View
    // …
}

struct TreeSpec { rows: any Rows, open: [str] }
```

**Tried on 28 December 2026 and not kept:** no slower, but 16 lines longer ([below](#first-uses-measured)).

**Children themselves need nothing.** `[View]` already mixes texts, buttons and stacks: `View` is one type over the enum `Kind` ([[lib/ui/view.my]]), and matching, layout and the semantic tree all `match` on it. That should stay. What an object would add is one open door in the closed enum, `Kind.Custom(any Layout)`, for a program's own layout or shape.

### A list of handlers from different packages

A plugin that has a name, state and more than one entry point. Today it is an enum in the host, which must then know every plugin.

```myla
trait Plugin {
    fun name(self) -> str
    fun on_line(var self, line: str)
    fun summary(self) -> str
}

fun run(plugins: [any Plugin], text: str) -> [str] {
    var ps = plugins
    for line in text.lines() {
        for i in 0..ps.len() { ps[i].on_line(line) }   // each keeps its own state
    }
    return ps.map((p) => p.summary())
}
```

A handler that is one function stays a function value: `std.http`'s routes and lib/ui's `Action` are right.

### Services for a program with a window

[[Project/GUI-plan/Dependency-injection]] has two forms for this: a struct of functions, or a type parameter for each service. The second one before:

```myla fragment
struct Converter<C, R> { clock: C, rates: R }

impl<C: Clock, R: Rates> Converter<C, R> {
    fun line(self, amount: float, to: str) -> str { … }
}

fun screen<C: Clock, R: Rates>(c: Converter<C, R>) -> View { … }   // and every caller
```

After, the program and its test name the same type:

```myla fragment
struct Converter { clock: any Clock, rates: any Rates }

fun screen(c: Converter) -> View { … }

let real = Converter { clock: SystemClock {}, rates: file_rates() }
let fake = Converter { clock: Fixed { at: 7 }, rates: Table { rows: ["CHF": 0.9] } }
```

This serves services that answer: a clock, a table of rates, a formatter. One that fetches needs async methods ([[MYLA-434]]). One that remembers for several holders must be an actor.

The infection is real in lib/ui too: `Runtime<S, M, D>` carries the program's dependencies `D` in every signature. In `examples/ui_settings.my`, 168 functions (92.9 KB of 2,384 KB) exist per model. A second model of another type in one program would add as much. Trait objects don't remove that, because the message type `M` still differs.

### What copies cost, measured

One program reads CSV through `csv.stream_reader`, from one, two, three and four types of stream (`myla build --symbols`, x86-64; code from the symbols, build time the median of 9):

| Streams | Code | Of it instances of generics | Build |
| --- | --: | --: | --: |
| memory | 21.5 KB | 4.2 KB | 130 ms |
| and a file | 28.0 KB | 7.6 KB | 139 ms |
| and gzip of a file (brings in the decoder) | 60.5 KB | 13.4 KB | 179 ms |
| and gzip of memory | 66.4 KB | 19.2 KB | 187 ms |
| the same four in an enum with `impl Read`, one instance | 57.2 KB | 8.2 KB | 176 ms |

So a type more costs about 6 KB and 8 ms here, and one shared instance saves 14 % of this program. In `ui_settings`, second and later copies of generic functions are 215 KB, 9 % of the code; the largest are queues and maps in std, which objects wouldn't touch.

**Code size is not the reason to build this.** The enum already gives most of that saving. The reason is what can be written at all, and the signatures.

## 2. Syntax

### The two spellings side by side

```myla fragment
// with a word                                      // the bare name
fun describe(s: any Shape) -> str                   fun describe(s: Shape) -> str
let shapes: [any Shape] = [square, circle]          let shapes: [Shape] = [square, circle]
let input: any Read = gzip_reader(f)                let input: Read = gzip_reader(f)
fun index(r: any Read + Seek) -> Index              fun index(r: Read + Seek) -> Index
struct Converter { clock: any Clock }               struct Converter { clock: Clock }
let next: Option<any Read + Seek> = None            let next: Option<Read + Seek> = None
let f: (any Read + Seek) -> int = size              let f: (Read + Seek) -> int = size
circles.map((c) => c as any Shape)                  circles.map((c) => c as Shape)
```

`dyn Shape` is out: the owner dislikes it, and it names the mechanism. `some Shape` means the opposite, *one* type that the compiler knows, and is D907.

What both share: a generic trait takes its arguments (`Iterator<int>`), a module's trait its module (`json.ToJson`), `+` joins several, and a name for a combination is a `typealias`.

### How others do it

| | Today | How they got there |
| --- | --- | --- |
| Go | bare: `func Load(r io.Reader)` | From the start. Since generics (1.18) the same interfaces are also constraints, `[T Shape]`. An interface that only makes sense as a constraint is an error as a variable's type |
| Java, C#, Kotlin, TypeScript | bare | Every object is a reference and most calls are indirect anyway, so there is nothing to mark |
| Rust | `dyn Shape` | Bare at first. `dyn` came in 2018, and the bare name is an error since the 2021 edition |
| Swift | both | Bare at first. `any` came in 5.6, and is required for protocols with `Self` or associated types. Requiring it everywhere was planned for Swift 6 and put off to a later language mode, because it breaks existing programs |

Rust's reasons ([RFC 2113](https://github.com/rust-lang/rfcs/blob/master/text/2113-dyn-trait-syntax.md)): the bare name made traits and types look alike, `impl Named for Shape` in particular; the shortest spelling was the slower choice; many traits can't be objects at all. Swift's ([SE-0335](https://github.com/swiftlang/swift-evolution/blob/main/proposals/0335-existential-any.md)): the cost is hidden, and the type is too easy to reach for by mistake. What became of its rule: [the forum's summary](https://forums.swift.org/t/downgrade-existential-any-errors-to-warnings-until-a-future-language-mode/77477).

### Which of those reasons hold in Myla

| Reason for a word | In Myla |
| --- | --- |
| The cost doesn't show | **Partly.** A call is 1.6 ns against 0.8, and each conversion allocates, some 90 instructions (section 5). But Myla shows no such cost elsewhere: a list copies itself on a write, a closure allocates, an enum's `match` was slower than an object here |
| `impl Named for Shape` is misread | **No.** An impl for an object is refused (D906) |
| Many traits can't be objects | **Mostly no.** The error stands at the type and says why |
| A reader can't tell a trait from a struct | **Yes.** `s: Shape` doesn't say that `s.radius` and `s == t` won't work. The checker does, and the editor shows it |
| The language can change its mind | **Yes**, see below |

### What the bare name would need

**Names.** Traits and types are apart today: one file may declare `trait Shape` and `struct Shape`, and it checks. With the bare name `Shape` must be one thing, so a trait and a type of one name in one scope become an error, `'Shape' is already a trait here`. In the repository 12 names are both somewhere (`Model`, `Seek`, `Vector`, …), never in one file. A type parameter hides a trait of its name, as it hides a type now.

**`+` in a type.** The parser can't know that a name is a trait, so `+` needs a rule in two places:

| Where | Bare name | With `any` |
| --- | --- | --- |
| Parameters, fields, results, `let`, `[Read + Seek]`, `Option<Read + Seek>`, `(Read + Seek) -> int` | clear: no expression can stand there | clear |
| `() -> Read + Seek` | the result is `Read + Seek` | the same |
| After `as` | `x as int64 + 2` is a sum today and stays one, so `r as (Read + Seek)` needs its parentheses | `r as any Read + Seek` is clear, as an object has no `+` |
| Type arguments of a call | not possible: `two(a < b + c, d > (2))` is two comparisons today and would turn into one generic call; parentheses don't help. Write a `typealias`, or let the argument decide the type | `rows<any Read + Seek>(r)` is clear: two names in a row are no expression |

**Messages.**

| Written | Today | Bare name | With `any` |
| --- | --- | --- | --- |
| `s: Shape` | `unknown type 'Shape'` | works | `'Shape' is a trait, not a type`, help `write 'any Shape', or '<T: Shape>'` |
| `x: json.ToJson` | `'json.ToJson' is a trait of module 'std.data.json', not a type` | works | that message, with the help |
| `x: Zero` | `unknown type 'algebra.Zero'` | `the trait 'Zero' can't be used as a type: 'zero' has no 'self', so there is no value to find it by`, help `write '<T: Zero>'` | the same, for `any Zero` |
| `x: Eq` | `unknown type 'Eq'` | `the trait 'Eq' can't be used as a type: 'eq' takes another 'Self', which could be of a different type`, help `write '<T: Eq>'` | the same, for `any Eq` |
| `impl Named for Shape` | `unknown type 'Shape'` | `'Shape' is a trait: an impl is for one type` | the same |

**`<T: Shape>` or `Shape`?** The rule for a reader is the same with both spellings; without the word it has to be learned:

```myla fragment
fun larger<T: Shape>(a: T, b: T) -> T        // one type, the caller's: two circles in, a circle out
fun larger(a: Shape, b: Shape) -> Shape      // anything each time: a circle and a square in, some shape out
```

*After a colon in `<…>` a trait is a condition on one type. Standing alone it is the type.*

**The size** is about the same: no soft keyword and no editor highlighting for it, but the check for equal names and the rule for `+`.

### Changing it later

| From | To | Breaks programs? |
| --- | --- | --- |
| `any` required | the bare name allowed too | no |
| `any` required | the bare name only, `any` gone | yes, but a tool can delete the word |
| the bare name | `any` allowed too | no, but then it says nothing |
| the bare name | `any` required | **yes**, every use. Swift has put this step off, Rust took an edition for it |
| either | `some Shape` added | no |

### Recommendation

**The bare name, by a small margin.** The first version of this page said `any`. Looking at the reasons one by one changed that: of the five that moved Rust and Swift, two don't apply here, and the cost is one that Myla hides in other places. What stays is real but small, and the bare name has something for it: one word less to learn, the way most languages write it, and no question of `any` against `some`.

What would change it back to `any`:

- **you aren't sure.** Starting with `any` is the choice that can be undone without breaking anything;
- a wish for `some Shape` later, which reads badly without its counterpart;
- objects that behave less like the value inside, for example shared ones;
- `+` in a call's type arguments turning out to matter.

### Into an object

By itself, wherever the destination's type is written as an object:

```myla fragment
describe(Circle { radius: 1.0 })                       // an argument
let s: any Shape = Circle { radius: 1.0 }              // a let with its type
shapes.push(Square { side: 1.0 })                      // an element
return if round { circle } else { square }             // -> any Shape: each branch by itself
let first: Option<any Shape> = Some(circle)            // inside a variant that is built here
```

Elsewhere with `as`: `circles.map((c) => c as any Shape)`.

Myla has "no implicit conversion" as a rule, so this needs a reason. The rule guards against a value that changes silently. Here the value stays the same, the destination's type stands in the source, and there is nothing else a `Circle` could mean there. (With the bare name the reader must know that `Shape` is a trait; this argument is weaker then, and still holds.) A variant's name becoming a function where a function is expected (D319) is the same kind of step.

**Never inside a value that exists already.** A `[Circle]` isn't a `[any Shape]`: that would be a new list with an allocation for each element.

```text
type error: argument 1 of 'draw' must be '[any Shape]', found '[Circle]'
help: a list isn't converted as a whole; write 'circles.map((c) => c as any Shape)'
```

A list literal without an expected type stays an error, with a hint: `[square, circle]` gives today's `type mismatch: 'Square' vs 'Circle'` and the help `both implement 'Shape': annotate the list, 'let xs: [any Shape] = …'`.

### Several traits

```myla fragment
fun index(r: any Read + Seek) -> Index { … }     // reads, and jumps back

let f: any Read + Seek = fs.open(path)?
let n = rows(f as any Read)                      // fewer traits
let g: any Read = f                              // by itself, where the destination says so
```

- **The order doesn't matter.** `Read + Seek` and `Seek + Read` are one type; messages and symbols use the alphabetical order. A trait named twice is an error, as is a combination no type can have: `no type can have both 'A' and 'B': each has a method 'a'` (a type has one method of a name).
- **Fewer traits: by itself** where the destination's type has them, like a concrete value's conversion, and at no cost: the same word, the count one up.
- **More or other traits: an error.** `argument 1 of 'index' must be 'any Read + Seek', found 'any Read'`, with the help `the type inside may lack 'Seek': ask for both where the object is made`.
- **Bounds.** It meets `T: Read`, `T: Seek` and `T: Read + Seek`. So `Buffered<any Read + Pollable>` has the async reads that std gives to `R: Read + Pollable`.
- **Printing** is the everyday use: `any Shape + Format` can stand in an f-string.
- Each trait must qualify by itself (section 4); `any Shape + Eq` is `Eq`'s error.
- A list of `any Read + Seek` isn't a list of `any Read`, by the rule above. Here the elements would need no work, so this could be allowed later.

### Back to the concrete type

| | | Judgement |
| --- | --- | --- |
| **Not at all** | the trait has a method for what the caller needs | Recommended to start with |
| A checked question | `if let Some(c) = s.downcast<Circle>() { … }` | Possible later; each type has one method table, so its address says which type it is and nothing has to change |
| Patterns | `match s { c: Circle => … }` | No: never exhaustive, and it invites a `match` over types where a method belongs |

A test's fake can be looked at before it is handed over, or be an actor.

## 3. How it behaves

An object is a value, like a list. What follows is chosen so that replacing `Circle` by `any Shape` never changes what a program computes.

```myla fragment
var a: any Counter = Steps { n: 0 }
var b = a            // shares the cell: one count more, nothing copied
b.add(5)             // a `var self` method: the cell is shared, so b gets its own copy first
print(a.value())     // 0
print(b.value())     // 5
```

| | Rule |
| --- | --- |
| Copy, assign, pass, capture | One count up. The value inside is copied when a holder calls a `var self` method while others hold it, as a list's elements are |
| `var self` methods | Need a `var` place, as on any value: `cannot call the mutating method 'add' on an immutable receiver` stays the message. The check for "am I the only holder" is made at the call |
| End of life | The last holder releases what the value owns. Deep nesting (an object in an object in …) goes through the guarded release that closures have ([[Architecture/Native-backend]]) |
| Fields | Not reachable: `s.radius` is `'any Shape' has no field 'radius': it has the methods of 'Shape'` |
| `==`, `<`, map keys | No. `operator '==' is not defined for 'any Shape'`. `Eq` and `Ord` take another `Self`, and two objects may hold different types. A struct with such a field can't derive `Eq`, as with a function field today |
| Printing | Only with `Format` among its traits, `any Shape + Format`. `any Shape` isn't printable, even if each type in it is |
| In lists, maps' values, options, tuples | Allowed everywhere a type is. `Option<any Shape>` is two words |
| Recursive types | `struct Group { items: [any Shape] }` with `impl Shape for Group` works: an object is a pointer |
| Between tasks | Copied deeply, as a closure's captures are (D92). Myla has no `Send` and needs none |
| Actors | An actor may hold objects. An object may hold a struct that holds an actor's handle; copies then reach the same actor |

**The surprise to document.** Someone from Java or Swift classes expects a shared object. Two screens that get the same `any Store` and save into it have two stores. The same is true of a struct today, but the word "object" suggests otherwise. The reference should call it "a value of any type with the trait", show this program first, and point to actors.

## 4. Which traits qualify

The question for each method is whether it can be called with nothing known but the trait. **The rule is for the whole trait, and for each trait of a `+`**: `any T` is a type only if each of its methods qualifies, and the error is at the type, once. Rust lets a trait through with some methods left out; then an object might not meet its own trait's bound, and that bound is what makes objects work with today's generic functions.

| In the trait | | Message (all begin `the trait 'X' can't be used as a type: `) |
| --- | --- | --- |
| `self` and `var self` methods | allowed | |
| Parameters and results of any type without `Self`, objects included | allowed | |
| Type parameters of the trait, `Iterator<T>` | allowed with the arguments written | `the trait 'Iterator' needs its type argument, as in 'any Iterator<int>'` |
| A result `Self`, `fun scaled(self, k: float) -> Self` | error | `'scaled' returns 'Self', and the type isn't known here; let it return an object of 'X'` |
| A parameter `Self`, `fun bigger(self, other: Self)` | error | `'bigger' takes another 'Self', which could be of a different type` |
| `Self` inside a type, `Option<Self>`, `[Self]` | error | as the two above |
| A function without `self`, `fun zero() -> Self` | error | `'zero' has no 'self', so there is no value to find it by; use '<T: X>'` |
| Async methods | with [[MYLA-434]]: allowed | (a trait can't declare one today) |
| The operators, `Eq`, `Ord` | error | the rule for `Self`, by the trait's name |
| `Iterator<T>`, a trait of yours | allowed | |
| `Format` | allowed, in a step of its own | an `int` has no written `format`, so the table needs a small function for each built-in type |
| `Hash` | error at first | `'Hash' needs 'Eq' to be of use, which takes another 'Self'` |

These don't exist in Myla, so there is no rule to make now: methods with type parameters in a trait (`unknown type 'T'`), default bodies, supertraits, `#track_caller` on a method in a trait. If they come:

- a **default body** fits: the table holds its instance for the type;
- a **supertrait**'s methods join the table;
- a **method with type parameters** doesn't qualify, as no table can hold every instance;
- **`#track_caller`** would add the caller's position as an argument to the table's functions.

Of the public traits in `lib/`, these qualify: `Read`, `Write`, `Seek`, `Pollable`, `Digest`, `ToJson`, `ToToml`, `Labelled`, `Model<M, D>`. These don't: `Zero`, `One`, `Identity`, `Sample`, `FromJson`, `FromToml` and `Vector<T>`: each has a function without `self` or one that makes a `Self`.

## 5. What it is made of

### Layout

An object is **one word**: a pointer to a counted cell, whose first word points at the method table.

```text
any Shape          cell (on the heap, counted)          table of Circle (in the data, one for each type)
[ cell ] --------> [ table ][ the Circle … ] ---------> [ drop ][ clone ][ deep ][ copy ][ Shape: area, name ][ Format: format ]
```

That is the shape of a closure's environment, `[routines][captures …]` with `routines = [drop, clone, deep]` ([[MYLA-263]]). So std.rt's `func_drop`, `deep_env` and `dclone_env` ([[lib/std/rt.my]]) work on it as they are, on every target. Only `copy` is new: closures never write, so they never needed "my own copy before I change it".

| | For | Against |
| --- | --- | --- |
| **One word, table in the cell** (recommended) | lists of 8-byte elements; every ownership path exists already | one more load for a call, from the cell the method reads anyway |
| Two words, table and cell (Rust, Go) | one load less | 16 bytes in lists and fields; a layout of its own through ownership, deep copies and the debugger |
| Small values inline (Swift, three words) | no allocation for a small struct | each copy, drop and move of an object goes through the table; objects of 32 bytes and more |

### One table for each type, and why `+` is cheap

The first version of this page had a table for each pair of type and trait, and refused `+` because each combination would need one more. With the table in the cell it is worse than that: an object of `Read + Seek` that becomes one of `Read` would need another table, so another cell, so an allocation. That was an argument against that table, not against `+`.

**Instead each concrete type has one table for all traits, and each trait has the same place in every table.** The compiler sees the whole program, so it can give a trait its place the first time it meets it as an object's type: after the four routines and the methods of the traits before it. A call then loads from a fixed offset, as before. The tables are written at the end, when it is known which types became objects of which traits.

| | `Read + Seek` to `Read` | A call | Costs |
| --- | --- | --- | --- |
| **One table for each type** (recommended) | nothing | as measured | a place of 8 bytes in a type's table for each method of a trait it isn't used with, up to its last trait |
| A table for each type and combination | a new cell | as measured | as many tables as combinations reached |
| A pointer to a table for each trait, in the object (Swift) | drop a word | as measured | objects of 2, 3, 4 words, and a layout for each number |
| Search the trait in the table at the call | nothing | a search | time on every call |

Rust allows one trait and its marker traits only ([E0225](https://doc.rust-lang.org/error_codes/E0225.html)); its tables are per type and trait.

**The empty places are few.** The traits of `lib/` and the prelude that qualify have 15 methods together: if a program used every one of them as an object, a type's table would be 152 bytes at most. A program of 40 such types and 60 methods would have 20 KB of tables at most. A generic trait needs one place whatever its arguments, as a type implements it once (D55).

**What each part needs for `+` beyond one trait:** the checker a set of traits in the type, its equality, the fewer-traits conversion and the messages; the monomorphizer a name for the set in an instance's name, and the places; the interpreter nothing, as its value holds the concrete type and the method is found by that; the three back ends nothing. A generic function called with `any Read` and with `any Read + Seek` is two instances of the same code; passing `r as any Read` avoids the second.

### The call

`s.area()` is: load the cell, load the table, load the method's address, call it with the address behind the table word as `self`. A struct's method takes its receiver by address already, so **its ordinary code is the table's entry**. A receiver passed by value (`self` of an `int`, a `str`, a list) needs a small adapter, as a named function used as a value does today (`__fnval`).

A `var self` method first compares the cell's count with 1 and, if others hold it, calls `copy`.

In the IR it is one new instruction, a call through a code address with any number of words. Today's `call_code` intrinsic is that call with exactly one word ([[selfhost/ir.my]]).

- **x86-64, aarch64:** a load and `call *reg` or `blr`.
- **wasm32:** `call_indirect`. A code word is an index into the module's function table already, and the signature depends only on the number of words. Table entries keep their functions in the module.
- **Interpreter:** a new value that holds the concrete type and the value. (With several traits nothing changes here.) The type is needed because a value alone doesn't tell a `Box<int>` from a `Box<str>`. A call looks the method up by that type, as a call through a bound does.

### What a call costs, measured

A list of four kinds of shape, `area()` of each summed, 50 million calls. Since `any` doesn't exist, "object" is a stand-in: the exact sequence above, written with std.rt's raw memory primitives and the methods' addresses put into the assembly by hand.

| x86-64, 2.1 GHz Xeon, best of 25 | Instructions for a call | ns, kinds in turn | ns, kinds shuffled | wasm32, whole program with node's start |
| --- | --: | --: | --: | --: |
| Generic, a list for each kind | 14.6 | 0.8 | | 0.33 s |
| **Object (stand-in)** | **20.8** | **1.6** | **2.6** | not built |
| A struct with one closure | 34.5 | 2.1 | 2.8 | 0.78 s |
| Enum and `match` | 56.0 | 3.2 | 4.2 | 0.96 s |

- An object is **not slower than the enum** it replaces, here. The enum copies its payload out before the method runs.
- Against a generic function it is about twice the time for a method of one multiplication. For a `read` of 4 KB it doesn't show.
- The stand-in leaves out the count check of a `var self` call, about three instructions.
- **Making one** allocates: a closure made, called and released is 122 instructions, some 90 more than the call alone. So `describe(circle)` in a hot loop pays that each time, where a bound pays nothing.

**What the optimizer loses:** no inlining through the call, so no constant folding or loop work across it, and a loop that contains one keeps its bounds checks where they depend on what a call may write. That is so for function values today.

**In the binary:** each type that becomes an object adds a table of 32 bytes and 8 for each method place, and the type's routines if it owns memory. In `ui_settings` the median environment has 171 bytes of `drop`, and with tasks about 500 more for its two kinds of deep copy. An instance of the CSV reader is 3.4 KB, so sharing pays from the second type on. The other way round, a table keeps *all* methods of the traits its type is used with in the program, also those never called through it; leaving those out is a possible later step.

**Debugger:** the table's symbol names the type (`myla___table_Circle`), so gdb can show which type is inside. The pretty-printer needs a case of its own.

## 6. The build, in steps

Sizes are estimates in lines without tests, those of `+` included (100 to 200 in step 1, 50 in step 3), held against two features of the past: functions without `self` in traits took 484 lines in 6 files ([[MYLA-384]]), `priv` 323 in 7 ([[MYLA-1480]]).

| Step | Task | Touches | Size | Risk |
| --- | --- | --- | --: | --- |
| 1. The type in the front end | [[MYLA-2441]] | parser, grammar, checker: the type, which traits qualify, conversion, method calls, several traits, bounds, messages | 700–1,000 | **Medium.** One expression gets two types, its own and the object's |
| 2. Interpreter | [[MYLA-2442]] | [[selfhost/interp.my]] | 150–250 | Low |
| 3. Native, x86-64 | [[MYLA-2443]] | the call instruction in the IR and its passes, tables and the traits' places in them, adapters, ownership, instances with an object | 550–750 | **Medium.** Ownership at a `var self` call |
| 4. The other targets | [[MYLA-2444]] | aarch64, wasm32; Windows shares x86-64's | 80–150 | Low |
| 5. Tasks and nesting | [[MYLA-2445]] | deep copies, the release guard | 100–150 | Medium: found only by stress tests |
| 6. Editor and docs | [[MYLA-2446]] | language server, tree-sitter, reference, tutorial, skill | 150–250 | Low |
| 7. `any Format` | [[MYLA-2447]] | tables for built-in types, holes, `print` | about 100 | Low |
| 8. First uses | [[MYLA-2448]] | `TreeRows` in lib/ui; the pages on dependency injection and streams | | Kept only if it is shorter and no slower |
| 9. Async methods, actors | [[MYLA-2449]] | after [[MYLA-434]] | about 150 | Medium |

Steps 1 to 6 are one feature: until step 5 is in, `myla build` refuses a program with an object it can't handle, with a message, and nothing is announced. Steps 7 to 9 are independent of each other.

**Where the checker's work is.** `Type` gets one more variant. The actor's type is named on 49 lines of [[selfhost/checker.my]], 15 of [[selfhost/codegen.my]] and 7 of [[selfhost/lower.my]]: a measure of how many places must say something about a new one. The conversion belongs in one place, where an expression's type is compared with the expected one, recorded by the expression's id as a call's type arguments are. The interpreter and the lowering read it there and wrap the value.

**Tests.** The error corpus, a file for each message. A generated suite beside the deep-copy one ([[tests/burn/test_generated_deep_copies.py]]): random types behind a trait, copied, changed, nested in lists and options, made of several traits and narrowed to fewer, sent to tasks; interpreter and all targets must print the same, and the heap must be empty at the end. The bootstrap's fixed point covers "programs without objects don't change".

**Seeds.** None of the steps needs one. The compiler gains a feature it doesn't use itself. An old seed refuses `any Read` in what it compiles, which is [[selfhost/gen_main.my]], [[tools/embed/main.my]] and the std modules they import. There a `Stage:` commit has to come first, at the beginning of a round (D787), and no step above wants it there. By [[scripts/bootstrap.sh]] lib/ui is only parsed, by the current parser, so step 8 needs none either. Tried ([below](#first-uses-measured)): it holds.

### First uses, measured

Step 8 ([[MYLA-2448]]), 28 December 2026 at `6668566b`. **No code of lib/ui changed.**

**lib/ui may use `any` without a `Stage:` commit.** With `TreeRows` as an object in [[lib/ui/containers.my]], `scripts/bootstrap.sh` reached its fixed point and `scripts/check-seed.sh` exited with 0. The seed's compiler refuses such a program (`expected '=' in variable declaration, found 'Named'`), but it never gets lib/ui: it compiles [[selfhost/gen_main.my]] and [[tools/embed/main.my]], and the tools carry lib/ui as text. A program built with the carried library ran, and `tests/ui/containers_test.my` passed interpreted and on all four targets. The compiler and lib/std still can't use `any`.

**`TreeRows` three ways.** The program draws a tree of 10,000 or 100,000 roots, three of them expanded, in a window of 800 by 600 pixels. Instructions are callgrind's, times the median of 15 runs on a loaded machine (a single notch over 100,000 roots took up to 1.7 times the median).

| | Function fields (kept) | A trait and an object | Lists, and two functions |
| --- | --: | --: | --: |
| Lines, against today | | +16 | -13 |
| 10,000: start and two frames, million instructions | 37.11 | 37.06 | 37.09 |
| 10,000: a wheel's notch | 9.96 | 9.94 | 9.95 |
| 100,000: start and two frames | 190.99 | 190.94 | 190.96 |
| 100,000: a wheel's notch | 59.75 | 59.73 | 59.74 |
| 100,000: a notch, ms | 8.3 | 8.9 | 8.4 |
| Code of the program, bytes | 1,253,132 | 1,251,092 | 1,252,490 |
| Code of `examples/ui_todo.my`, which has no tree | 2,395,748 | 2,396,783 | 2,397,846 |

- **The object isn't faster in a way that shows.** A frame builds some fifteen rows. Of all instructions at 100,000 roots, 86 % go into listing the nodes shown (`tree`'s `flatten`), which is the same in all three.
- **It is longer** because each method is written twice, in the trait and in the impl, and the values the closures captured become a struct's fields. A closure needs neither. An object is shorter only when a trait has several implementations, or when the struct and its impl exist anyway. Here there is one.
- **The third column needs no object.** Keys, depths and parents are lists whose type doesn't depend on the tree's `T`; only two of the six functions do. That is the shorter form, proposed as [[MYLA-2482]].

**Where else functions in a struct, or an enum, stand in for an object:**

| Place | Now | As an object | |
| --- | --- | --- | --- |
| `ListSpec` and `ListInfo` in [[lib/ui/list.my]]: `build`, `key_at`, `find` | 5 fields and 11 lines of closures | some 25 lines longer (an estimate, not written): a trait, a struct for a list's items, impls for a list, a tree's rows and an empty tree | no |
| `Styles` in [[lib/ui/controls.my]] | 9 functions | each is set by itself (`.toggle_style(f)`) and has one job | no |
| `DropSpec`, `TargetInfo` in [[lib/ui/dnd.my]] | 3 and 2 functions | the program hands them over as closures | no |
| `Asks`, `BoardAsks` in `examples/genbeya_lite` | 4 functions each, a literal of one or two lines at each use | each literal would become a struct and an impl | no |
| `Clock` in [[examples/ui_timer.my]] | 2 functions | both are async | after [[MYLA-2449]] |
| `Socket` and `Conn` in [[lib/ui/automation.my]] | 89 lines: two enums whose methods `match` on TCP or Unix, with the same body in both arms | the natural use, but `accept`, `read` and `say` are async | after [[MYLA-2449]]: [[MYLA-2483]] |

## 7. With other features

- **Bounds.** `any Shape` meets `T: Shape`. `describe<any Shape>` is then an ordinary instance whose calls go through the table. This is why the whole trait must qualify, and why `buffered`, `csv.stream_reader` and `io.copy` work with `any Read` and no change to std. `R: Read + Pollable` is met by `any Read + Pollable`, not by `any Read`. In a generic function `x as any Shape` with `T = any Shape` gives `x`, not an object in an object.
- **Impls.** `impl Other for any Shape` and `impl any Shape { … }` are refused (D906): the types inside have impls of their own, and a call could mean either. `an impl's type can't be 'any Shape': write a function that takes one`. Types that already implement a trait keep their one impl (D55), and any module may add one (D257), so `any Shape` can hold an `int` if someone wrote that impl.
- **Async methods.** [[Project/Proposals/Async-trait-methods]] resolves each call per instance and says that a table would be the hard part. It isn't, here: an async function value's code already makes its own frame and returns it (`frame_of_value` in [[selfhost/lower.my]]), so a caller needn't know the frame's size, and a table's entry would be the same function. The two features can be built in either order.
- **Actors.** An actor can't implement a trait today. With option B of that proposal it could, if all methods are async, and `any Store` then holds the handle: that is the shared service. Its copy is a copy of the handle, and its methods are entered as an actor's.
- **`priv`.** A trait's methods are public, and an object shows only those. A type private to a module may be handed out as `any Shape`; that is a use of its own.
- **lib/ui.** An object has no `Json` form, so it can't be a view's `state` or `local`. It isn't `Eq`, so it belongs in the dependencies `D`, not in the model. `Labelled` stays a bound: a label is a `str` nearly always, and an object would allocate for each one.
- **Bodies first (D780).** That rule spares seeds for functions. A type can't have a body in old Myla, so it doesn't help here; the way out is that std doesn't need objects.

## 8. What not to do

| Not | Because |
| --- | --- |
| References or borrowed objects (`&any Shape`) | Myla has no references. An object that shares its value would be the first shared state beside actors |
| An object to a trait it wasn't made with (`any Shape` as `any Named`) | Whether the type inside has that trait is only known while the program runs, and its table has the methods only if some other line made such an object. It would be a question with an `Option` as the answer, like `downcast` |
| An impl for an object | A `Circle` with its own `Format` inside an `any Shape` with another: two answers to one call |
| An `Any` for every value | With it, code asks what a type is, and `myla check` can't say what is missing. D396 found that lib/ui doesn't need it |
| Turning std's `<R: Read>` into `any Read` | Readers over bytes are where inlining matters, and the caller can choose an object already |
| Converting lists, options and function types as a whole | An allocation for each element behind an innocent argument |

Possible later, each without changing what is built now: `downcast`, `some Shape` in parameters, supertraits, default bodies, leaving unused methods out of tables, an object for an argument on the caller's stack instead of the heap when the function doesn't keep it.

## What was tried, and what wasn't

- **Measured:** the two tables; the sizes in `ui_settings`; the messages Myla gives today for each construct that is refused.
- **Stand-in:** the object's call. It shows the sequence's cost, not the compiler's skill at producing it.
- **Counted:** the methods of the traits that qualify, 15; the names that are both a trait and a type, 12.
- **Estimated:** all numbers of lines; the sizes of tables; the count check at a `var self` call; the size of a table and its routines, from closures.
- **Not tried:** a build of any step; the time of a call on aarch64; an object on wasm32, where the closure's time is the best guess.

## Proposed decisions

**Group A: the feature.** It makes sense as a whole. D906 is decided; D898 is a choice between two.

| | Proposal | Recommendation | Reason | Alternatives |
| --- | --- | --- | --- | --- |
| **D897** | Myla gets trait objects: a type for a value of any type with a trait, or with several | **Yes** | a value with state and several methods can't be erased today; streams, plugins and services want it | leave it: enums and structs of functions, and accept generic signatures |
| **D898a** | The bare name: `s: Shape`, `[Shape]`, `Read + Seek` | *open*; slightly preferred | one word less; the cost is hidden in Myla elsewhere too; needs parentheses after `as` and has no `+` in a call's type arguments | |
| **D898b** | A word: `s: any Shape`, `any Read + Seek`; `any` a soft keyword in types | *open*; the choice if in doubt | visible; no exceptions for `+`; can be dropped later without breaking a program | |
| **D899** | A value becomes one by itself where the destination's type is written so, elsewhere with `as`; never a list or option as a whole | **Yes** | the destination's type is in the source; the value doesn't change; fewer traits likewise | always `as any Shape` |
| **D900** | It is a value: copies share, a `var self` method on a shared one copies first; deep copies between tasks | **Yes** | like everything else in Myla | shared objects, with references |
| **D901** | A trait qualifies as a whole: no `Self` but the receiver, no function without `self` | **Yes** | one clear error, and D902 holds | let the trait through without those methods |
| **D902** | `any Shape` meets the bound `T: Shape` | **Yes** | std's generic functions work with objects unchanged, one instance for all | keep the two worlds apart |
| **D903** | No `==`, order or map key; printing only with `Format` among the traits | **Yes** | `Self` may be two types | compare type, then value |
| **D904** | No way back to the concrete type at first; the table's address tells the type | **Yes** | a method belongs in the trait; can be added without a change | `s.downcast<Circle>()` now |
| **D905** | One word, laid out like a closure's environment, one table for each type in the cell, each trait at a fixed place; one new IR instruction | **Yes** | ownership, release and deep copies exist on all targets | two words; small values inline |
| **D906** | Several traits with `+`, in any order; fewer by itself; no other trait, no impl for an object | **Decided** (the owner, 28 December 2026) | a parameter can ask for what a bound can; free at run time with D905's table | one trait only, as first proposed |

**Group B: around it.** Each can be taken alone.

| | Proposal | Recommendation | Reason | Alternatives |
| --- | --- | --- | --- | --- |
| **D907** | `some Shape` in a parameter as sugar for `<T: Shape>` | **Not now** | a third spelling for one thing | take it instead of group A, if only the brackets matter |
| **D908** | std keeps its bounds; one function stays a function value; objects for state with several methods | **Yes** | speed where it counts, and no churn | move the stream adapters to `any Read` |
| **D909** | Async methods and actors behind objects come with [[MYLA-434]], after steps 1 to 6 | **Yes** | shared services need them; it doesn't hold up the rest | [[MYLA-434]] first |

## Open questions

1. **The spelling** (D898): the bare name or `any`? If undecided, `any`, as it can be taken back.
2. **Is a value enough?** If the first thing you want is one service shared by several views, [[MYLA-434]] with actors behind traits brings more than group A, and could go first.
3. **Implicit or `as`** (D899): the one place where the proposal bends "no implicit conversion". With `as` everywhere, a mixed list reads `[a as Shape, b as Shape]`. With the bare name this weighs a little more, as nothing else marks the place.
4. **When?** No code in the repository is blocked by this. The nearest user is a program's own layouts and shapes in lib/ui, for which there is no task yet.
