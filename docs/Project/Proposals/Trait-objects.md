# Trait objects

What it would mean for Myla to let a trait be used as a type: a parameter, a field or a list that takes any value whose type has the trait, without a type parameter. The owner's question of 27 December 2026, read from the code and measured that day at `cc4dd294`. Nothing here is decided. Part of [[Project/Proposals]].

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

**The recommendation is to build it**, small: `any Trait` with one trait, value semantics like everything else, no downcast, no references. It closes a real hole: Myla has no way today to keep *a value with state and several methods whose type is not known* in a field or a list without writing an enum by hand.

**What it costs.** Not a new runtime: an object can be laid out like a closure's environment, which every back end already counts, frees and copies between tasks. About 1,600 to 2,300 lines of compiler and 700 to 1,000 of tests, most of it in the checker and the lowering. A call costs about what a call of a function value costs, measured with a stand-in at 1.6 ns against 2.1. Programs that don't use it don't change.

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

**Children themselves need nothing.** `[View]` already mixes texts, buttons and stacks: `View` is one type over the enum `Kind` ([[lib/ui/view.my]]), and matching, layout and the semantic tree all `match` on it. That should stay. What an object would add is one open door in the closed enum, `Kind.Custom(any Layout)`, for a program's own layout or shape.

### A list of handlers from different packages

A plugin that has a name, state and more than one entry point. Today it is an enum in the host, which must then know every plugin.

```myla fragment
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

### The type

| | Parameter | Field, list, result | Judgement |
| --- | --- | --- | --- |
| **`any Shape`** | `s: any Shape` | `[any Shape]`, `-> any Shape` | Recommended. Swift's word; says "some type, not known here" |
| `Shape` | `s: Shape` | `[Shape]`, `-> Shape` | Shortest. Hides an allocation and an indirect call; a reader can't tell a struct from a trait; Swift and Rust both began with it and added a word later |
| `dyn Shape` | `s: dyn Shape` | `[dyn Shape]` | Rust's word. Names the mechanism, and suggests `Box` and `&`, which Myla hasn't |
| `some Shape` | `s: some Shape` | only as a result | The opposite: *one* type the compiler knows. Sugar for `<T: Shape>` |

- `any` is a **soft keyword**: only in a type, only before a name on the same line. A variable, a function or std.list's `xs.any(f)` keeps the name; `let any = 4` works today and goes on working.
- A generic trait takes its arguments: `any Iterator<int>`. A module's trait: `any json.ToJson`.
- The message for the bare name, today `unknown type 'Shape'`, becomes: `'Shape' is a trait, not a type`, with the help `write 'any Shape' for a value of any type that has it, or '<T: Shape>'`.

`some Shape` in a parameter is not proposed now. It would be a third way to say one thing, and next to `any` the two words are easy to mix up. It can be added at any time without touching `any`.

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

Myla has "no implicit conversion" as a rule, so this needs a reason. The rule guards against a value that changes silently. Here the value stays the same, the type `any Shape` stands in the source at the destination, and there is nothing else a `Circle` could mean there. A variant's name becoming a function where a function is expected (D319) is the same kind of step.

**Never inside a value that exists already.** A `[Circle]` isn't a `[any Shape]`: that would be a new list with an allocation for each element.

```text
type error: argument 1 of 'draw' must be '[any Shape]', found '[Circle]'
help: a list isn't converted as a whole; write 'circles.map((c) => c as any Shape)'
```

A list literal without an expected type stays an error, with a hint: `[square, circle]` gives today's `type mismatch: 'Square' vs 'Circle'` and the help `both implement 'Shape': annotate the list, 'let xs: [any Shape] = …'`.

### Back to the concrete type

| | | Judgement |
| --- | --- | --- |
| **Not at all** | the trait has a method for what the caller needs | Recommended to start with |
| A checked question | `if let Some(c) = s.downcast<Circle>() { … }` | Possible later; the method table keeps a word for the type, so nothing has to change |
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
| Printing | Only as `any Format`. `any Shape` isn't printable, even if each type in it is; the trait can ask for a text |
| In lists, maps' values, options, tuples | Allowed everywhere a type is. `Option<any Shape>` is two words |
| Recursive types | `struct Group { items: [any Shape] }` with `impl Shape for Group` works: an object is a pointer |
| Between tasks | Copied deeply, as a closure's captures are (D92). Myla has no `Send` and needs none |
| Actors | An actor may hold objects. An object may hold a struct that holds an actor's handle; copies then reach the same actor |

**The surprise to document.** Someone from Java or Swift classes expects a shared object. Two screens that get the same `any Store` and save into it have two stores. The same is true of a struct today, but the word "object" suggests otherwise. The reference should call it "a value of any type with the trait", show this program first, and point to actors.

## 4. Which traits qualify

The question for each method is whether it can be called with nothing known but the trait. **The rule is for the whole trait**: `any T` is a type only if each of its methods qualifies, and the error is at the type, once. Rust lets a trait through with some methods left out; then an object might not meet its own trait's bound, and that bound is what makes objects work with today's generic functions.

| In the trait | | Message (all begin `'any X' isn't possible: `) |
| --- | --- | --- |
| `self` and `var self` methods | allowed | |
| Parameters and results of any type without `Self`, objects included | allowed | |
| Type parameters of the trait, `Iterator<T>` | allowed with the arguments written | `the trait 'Iterator' needs its type argument, as in 'any Iterator<int>'` |
| A result `Self`, `fun scaled(self, k: float) -> Self` | error | `'scaled' returns 'Self', and the type isn't known here; let the trait return 'any X'` |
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
any Shape          cell (on the heap, counted)          table (in the data, one for each type and trait)
[ cell ] --------> [ table ][ the Circle … ] ---------> [ drop ][ clone ][ deep ][ copy ][ type ][ area ][ name ]
```

That is the shape of a closure's environment, `[routines][captures …]` with `routines = [drop, clone, deep]` ([[MYLA-263]]). So std.rt's `func_drop`, `deep_env` and `dclone_env` ([[lib/std/rt.my]]) work on it as they are, on every target. Only `copy` is new: closures never write, so they never needed "my own copy before I change it".

| | For | Against |
| --- | --- | --- |
| **One word, table in the cell** (recommended) | lists of 8-byte elements; every ownership path exists already | one more load for a call, from the cell the method reads anyway |
| Two words, table and cell (Rust, Go) | one load less | 16 bytes in lists and fields; a layout of its own through ownership, deep copies and the debugger |
| Small values inline (Swift, three words) | no allocation for a small struct | each copy, drop and move of an object goes through the table; objects of 32 bytes and more |

### The call

`s.area()` is: load the cell, load the table, load the method's address, call it with the address behind the table word as `self`. A struct's method takes its receiver by address already, so **its ordinary code is the table's entry**. A receiver passed by value (`self` of an `int`, a `str`, a list) needs a small adapter, as a named function used as a value does today (`__fnval`).

A `var self` method first compares the cell's count with 1 and, if others hold it, calls `copy`.

In the IR it is one new instruction, a call through a code address with any number of words. Today's `call_code` intrinsic is that call with exactly one word ([[selfhost/ir.my]]).

- **x86-64, aarch64:** a load and `call *reg` or `blr`.
- **wasm32:** `call_indirect`. A code word is an index into the module's function table already, and the signature depends only on the number of words. Table entries keep their functions in the module.
- **Interpreter:** a new value that holds the concrete type and the value. The type is needed because a value alone doesn't tell a `Box<int>` from a `Box<str>`. A call looks the method up by that type, as a call through a bound does.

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

**In the binary:** each pair of type and trait adds a table of 40 bytes and 8 for each method, and the type's routines if it owns memory. In `ui_settings` the median environment has 171 bytes of `drop`, and with tasks about 500 more for its two kinds of deep copy. An instance of the CSV reader is 3.4 KB, so sharing pays from the second type on. The other way round, a table keeps *all* its methods in the program, also those never called through it; leaving those out is a possible later step.

**Debugger:** the table's symbol names trait and type (`myla___table_Shape__Circle`), so gdb can show which type is inside. The pretty-printer needs a case of its own.

## 6. The build, in steps

Sizes are estimates in lines without tests, held against two features of the past: functions without `self` in traits took 484 lines in 6 files ([[MYLA-384]]), `priv` 323 in 7 ([[MYLA-1480]]).

| Step | Task | Touches | Size | Risk |
| --- | --- | --- | --: | --- |
| 1. The type in the front end | [[MYLA-2441]] | parser, grammar, checker: the type, which traits qualify, conversion, method calls, bounds, messages | 600–800 | **Medium.** One expression gets two types, its own and the object's |
| 2. Interpreter | [[MYLA-2442]] | [[selfhost/interp.my]] | 150–250 | Low |
| 3. Native, x86-64 | [[MYLA-2443]] | the call instruction in the IR and its passes, tables, adapters, ownership, instances with an object | 500–700 | **Medium.** Ownership at a `var self` call |
| 4. The other targets | [[MYLA-2444]] | aarch64, wasm32; Windows shares x86-64's | 80–150 | Low |
| 5. Tasks and nesting | [[MYLA-2445]] | deep copies, the release guard | 100–150 | Medium: found only by stress tests |
| 6. Editor and docs | [[MYLA-2446]] | language server, tree-sitter, reference, tutorial, skill | 150–250 | Low |
| 7. `any Format` | [[MYLA-2447]] | tables for built-in types, holes, `print` | about 100 | Low |
| 8. First uses | [[MYLA-2448]] | `TreeRows` in lib/ui; the pages on dependency injection and streams | | Kept only if it is shorter and no slower |
| 9. Async methods, actors | [[MYLA-2449]] | after [[MYLA-434]] | about 150 | Medium |

Steps 1 to 6 are one feature: until step 5 is in, `myla build` refuses a program with an object it can't handle, with a message, and nothing is announced. Steps 7 to 9 are independent of each other.

**Where the checker's work is.** `Type` gets one more variant. The actor's type is named on 49 lines of [[selfhost/checker.my]], 15 of [[selfhost/codegen.my]] and 7 of [[selfhost/lower.my]]: a measure of how many places must say something about a new one. The conversion belongs in one place, where an expression's type is compared with the expected one, recorded by the expression's id as a call's type arguments are. The interpreter and the lowering read it there and wrap the value.

**Tests.** The error corpus, a file for each message. A generated suite beside the deep-copy one ([[tests/burn/test_generated_deep_copies.py]]): random types behind a trait, copied, changed, nested in lists and options, sent to tasks; interpreter and all targets must print the same, and the heap must be empty at the end. The bootstrap's fixed point covers "programs without objects don't change".

**Seeds.** None of the steps needs one. The compiler gains a feature it doesn't use itself. An old seed refuses `any Read` in what it compiles, which is [[selfhost/gen_main.my]], [[tools/embed/main.my]] and the std modules they import. There a `Stage:` commit has to come first, at the beginning of a round (D787), and no step above wants it there. By [[scripts/bootstrap.sh]] lib/ui is only parsed, by the current parser, so step 8 should need none either. That is read from the script, not tried.

## 7. With other features

- **Bounds.** `any Shape` meets `T: Shape`. `describe<any Shape>` is then an ordinary instance whose calls go through the table. This is why the whole trait must qualify, and why `buffered`, `csv.stream_reader` and `io.copy` work with `any Read` and no change to std. It doesn't meet `R: Read + Pollable`: it has the methods of one trait. In a generic function `x as any Shape` with `T = any Shape` gives `x`, not an object in an object.
- **Impls.** `impl Other for any Shape` and `impl any Shape { … }` are refused at first: `an impl's type can't be 'any Shape'; write a function that takes one`. Types that already implement a trait keep their one impl (D55), and any module may add one (D257), so `any Shape` can hold an `int` if someone wrote that impl.
- **Async methods.** [[Project/Proposals/Async-trait-methods]] resolves each call per instance and says that a table would be the hard part. It isn't, here: an async function value's code already makes its own frame and returns it (`frame_of_value` in [[selfhost/lower.my]]), so a caller needn't know the frame's size, and a table's entry would be the same function. The two features can be built in either order.
- **Actors.** An actor can't implement a trait today. With option B of that proposal it could, if all methods are async, and `any Store` then holds the handle: that is the shared service. Its copy is a copy of the handle, and its methods are entered as an actor's.
- **`priv`.** A trait's methods are public, and an object shows only those. A type private to a module may be handed out as `any Shape`; that is a use of its own.
- **lib/ui.** An object has no `Json` form, so it can't be a view's `state` or `local`. It isn't `Eq`, so it belongs in the dependencies `D`, not in the model. `Labelled` stays a bound: a label is a `str` nearly always, and an object would allocate for each one.
- **Bodies first (D780).** That rule spares seeds for functions. A type can't have a body in old Myla, so it doesn't help here; the way out is that std doesn't need objects.

## 8. What not to do

| Not | Because |
| --- | --- |
| References or borrowed objects (`&any Shape`) | Myla has no references. An object that shares its value would be the first shared state beside actors |
| `any A + B` | A table for each combination, and conversions between them. Write a trait with the methods you need |
| `any Shape` to another trait's object (`s as any Named`) | Needs a search for the impl while the program runs |
| An `Any` for every value | With it, code asks what a type is, and `myla check` can't say what is missing. D396 found that lib/ui doesn't need it |
| Turning std's `<R: Read>` into `any Read` | Readers over bytes are where inlining matters, and the caller can choose an object already |
| Converting lists, options and function types as a whole | An allocation for each element behind an innocent argument |

Possible later, each without changing what is built now: `downcast`, `some Shape` in parameters, supertraits, default bodies, leaving unused methods out of tables, an object for an argument on the caller's stack instead of the heap when the function doesn't keep it.

## What was tried, and what wasn't

- **Measured:** the two tables; the sizes in `ui_settings`; the messages Myla gives today for each construct that is refused.
- **Stand-in:** the object's call. It shows the sequence's cost, not the compiler's skill at producing it.
- **Estimated:** all numbers of lines; the count check at a `var self` call; the size of a table and its routines, from closures.
- **Not tried:** a build of any step; the time of a call on aarch64; an object on wasm32, where the closure's time is the best guess.

## Proposed decisions

**Group A: the feature.** One decision in ten parts; it makes sense as a whole.

| | Proposal | Recommendation | Reason | Alternatives |
| --- | --- | --- | --- | --- |
| **D897** | Myla gets trait objects: a type for a value of any type with one trait | **Yes** | a value with state and several methods can't be erased today; streams, plugins and services want it | leave it: enums and structs of functions, and accept generic signatures |
| **D898** | It is written `any Shape`; `any` is a soft keyword in types | **Yes** | visible where it costs; no name is taken away | the bare trait name; `dyn` |
| **D899** | A value becomes one by itself where the destination's type is written so, elsewhere with `as`; never a list or option as a whole | **Yes** | the type is in the source; the value doesn't change | always `as any Shape` |
| **D900** | It is a value: copies share, a `var self` method on a shared one copies first; deep copies between tasks | **Yes** | like everything else in Myla | shared objects, with references |
| **D901** | A trait qualifies as a whole: no `Self` but the receiver, no function without `self` | **Yes** | one clear error, and D902 holds | let the trait through without those methods |
| **D902** | `any Shape` meets the bound `T: Shape` | **Yes** | std's generic functions work with objects unchanged, one instance for all | keep the two worlds apart |
| **D903** | No `==`, order or map key; printing only as `any Format` | **Yes** | `Self` may be two types | compare type, then value |
| **D904** | No way back to the concrete type at first; the table keeps a word for it | **Yes** | a method belongs in the trait; can be added without a change | `s.downcast<Circle>()` now |
| **D905** | One word, laid out like a closure's environment, the table in the cell; one new IR instruction | **Yes** | ownership, release and deep copies exist on all targets | two words; small values inline |
| **D906** | One trait only, no `any A + B`, no conversion from object to object, no impl for an object | **Yes** | each needs tables or searches of its own | `+` as in bounds |

**Group B: around it.** Each can be taken alone.

| | Proposal | Recommendation | Reason | Alternatives |
| --- | --- | --- | --- | --- |
| **D907** | `some Shape` in a parameter as sugar for `<T: Shape>` | **Not now** | a third spelling, easily confused with `any` | take it instead of group A, if only the brackets matter |
| **D908** | std keeps its bounds; one function stays a function value; objects for state with several methods | **Yes** | speed where it counts, and no churn | move the stream adapters to `any Read` |
| **D909** | Async methods and actors behind objects come with [[MYLA-434]], after steps 1 to 6 | **Yes** | shared services need them; it doesn't hold up the rest | [[MYLA-434]] first |

## Open questions

1. **Is a value enough?** If the first thing you want is one service shared by several views, [[MYLA-434]] with actors behind traits brings more than group A, and could go first.
2. **Implicit or `as`** (D899): the one place where the proposal bends "no implicit conversion". With `as` everywhere, a mixed list reads `[a as any Shape, b as any Shape]`.
3. **When?** No code in the repository is blocked by this. The nearest user is a program's own layouts and shapes in lib/ui, for which there is no task yet.
