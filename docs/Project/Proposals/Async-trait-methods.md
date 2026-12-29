# Async trait methods

What it would mean for Myla to let a trait have `async` methods: called through a bound, behind an object, on an actor, and with `become`. The design round of [[MYLA-434]], [[MYLA-2449]] and [[MYLA-2477]], written on 28 December 2026 at `0eef522a`. Part of [[Project/Proposals]].

> [!NOTE]
> The owner accepted it on 28 December 2026 (D941 to D943, D945 to D950), and it is built ([[MYLA-2485]] to [[MYLA-2497]]), but for lib/ui's use of it ([[MYLA-2498]]). The page stays as it was written: "today" is before the build. What holds now is on [[Language/Methods-and-traits#async-methods]], [[Language/Concurrency]] and [[Architecture/Native-backend#async-methods-of-traits]].

**What changed since 2 December 2026**, when the first version of this page was written:

- Trait objects exist (`any Shape`, D897 to D909), and an async method behind one turned out to be the easy part.
- D934 is open: the owner didn't accept that `become` on an object may use stack. Section 4 answers it.
- The rule for impls changed. The first version wanted an exact match. A synchronous method may now meet an async requirement, as an actor's ordinary methods need it.
- The first version found no new work below the checker. Building a throwaway prototype found four faults that exist today, one of them a crash ([below](#found-on-the-way)).

[TOC]

## The answer

**What it is.** A trait may say `async fun`. A type meets it with an `async fun` or a plain `fun`, an actor with its ordinary methods. Every call through the trait is awaited.

```myla fragment
trait Clock {
    async fun now(self) -> int64
    async fun sleep(self, ms: int)
}

struct SystemClock {}

impl Clock for SystemClock {
    fun now(self) -> int64 { return time.now_ms() }                // nothing to wait for: a plain `fun`
    async fun sleep(self, ms: int) { await task.sleep(ms) }
}

actor FakeTime { ms: int64 }

impl Clock for FakeTime {                                          // an actor behind a trait
    fun now(var self) -> int64 {
        self.ms += 100
        return self.ms
    }

    fun sleep(self, ms: int) { }
}

async fun lap(c: any Clock) -> int64 {
    let start = await c.now()
    await c.sleep(20)
    return await c.now() - start
}
```

**The recommendation is to build it**, all of it: bounds, objects, actors and tail calls. This program ran on a prototype, interpreted and natively, with both kinds of clock.

**What it costs.** About 1,150 to 1,650 lines of compiler, without tests, in eleven steps that each merge alone. The prototype is some 330 changed lines. No target needs a line of its own: the prototype's programs ran on x86-64, aarch64 (under qemu) and wasm32 from the same lowering. One `Stage:` commit, and only for std.

**What a call costs.** Through a bound exactly what a method written for the type costs, 10 ns. Through an object 12 ns. A struct of async functions, today's way, costs 20 (section 1).

**Tail calls.** `become` on an object keeps the stack flat in every case, by a second entry in the method table that takes over what it is given. Async functions, which have no `become` at all today, get `become await f(x)`. What can't be a jump is an error in the checker, with one exception that waits for an instance (section 4).

**What std gains** is less than the first version hoped: `AsyncRead`, `AsyncWrite` and `Close` make one line reader out of three and let a program hold "any connection". They don't remove the pairs `read` and `read_async`: those are 43 functions, 624 lines, and no language with `async` in its signatures has a good answer to them (section 5).

## 1. Async methods and bounds

### Declaring and implementing

```myla fragment
trait Source {
    async fun read(var self, n: int) -> [uint8]
    fun name(self) -> str                                  // both kinds in one trait
    async fun open(path: str) -> Self                      // without `self`: `T.open(path)`, by a bound only
}
```

| The trait says | The impl may say | Because |
| --- | --- | --- |
| `async fun` | `async fun` or `fun` | who calls it awaits; whether anything waits is the type's affair |
| `fun` | `fun` only | who calls it doesn't await. D256's error stays: `method 'read' … can't be 'async': the trait's method isn't` |
| `self`, any of the two | `self`; an actor's also `var self` | an actor's handle is never changed (section 3) |

- **The operators, `Eq`, `Ord`, `Hash`, `Format` and `Iterator` stay synchronous.** An operator, a hole or a `for` has no place for an `await`.
- **Default bodies** don't exist for any method, and this doesn't add them. If they come, an async one is a generic async function like any other. Until then what a trait could give for free is a function: `async fun read_all<R: AsyncRead>(r: R)`.
- **An `async` method with `var self` on a built-in type** stays refused, in a trait too: `async 'var self' methods on built-in types are not supported yet`.

### Calling

```myla fragment
async fun total<S: Source>(s: S) -> int {
    var r = s
    var sum = 0
    while true {
        let chunk = await r.read(4096)          // the bound says async, so `await`, whatever S is
        if chunk.len() == 0 { return sum }
        sum += chunk.len()
    }
    unreachable()
}
```

Without the `await` the message is today's: `a call to the async method 'read' needs 'await'`. In a plain function it is `'await' can only stand in an async function`.

**On the type itself** the impl's own signature counts: `memory.read(4)` with a plain `fun read` needs no `await`. But `await memory.read(4)` should be allowed as well where the method meets an async requirement, or else changing a variable from a socket to memory breaks each line that uses it. Today it is an error (`'await' needs a call that may suspend`).

**Nothing changes for a task.** The method runs in the caller's task, on a frame of its own. So `task.cancelled()`, `task.timeout`, a group's cancel and `async let` around such a call behave as for any async function; tried: a timeout, a cancel and `async let` through both, a group through an object. A trait has nothing to say about deadlines.

### What it is made of

A generic async function is compiled once for each type, so the call in it is a call of that type's method. The frame is that method's, its size known. The checker is all that has to change: with its refusals removed, programs with structs and actors behind one bound built and ran with no change to the lowering or the interpreter. Only `await T.open(path)`, a function without `self`, needs a line in both; it wasn't tried.

### What a call costs, measured

A method that changes one field, awaited 10 million times, nothing ever waiting. One worker; instructions are callgrind's, times the best of 7.

| x86-64 | Instructions for a call | ns |
| --- | --: | --: |
| A synchronous call, by its name | 11 | 1.8 |
| A synchronous call on an object | 25 | 2.7 |
| An async method of the type, as today | 160 | 10 |
| **The same through a bound** | **160** | **10** |
| **The same on an object** | **184** | **12** |
| A struct of async functions, one calling another | 278 | 20 |
| An enum whose method matches and awaits | 349 | 28 |
| A synchronous method through an async bound | 207 | 37 |
| The same on an object, by a wrapper | 348 | 46 |
| An actor through a bound | 315 | 50 |
| An actor behind an object | 461 | 78 |

**The line to improve is the synchronous method.** Its 37 ns are not the call but the turn it gives to other tasks afterwards, a rule for actors (MYLA-228). A synchronous impl should take none, as an async method that never waits takes none. Then it costs about what a synchronous call does.

### The receiver is moved, not copied

An async `var self` method works on a copy of the receiver in its frame, which is written back at the end. The copy shares its lists with the original, so the first write copies the list: **each call copies everything**. Today, with a struct that pushes one byte to a list:

| Calls | Today, ms | Moved, ms | Synchronous, ms |
| --: | --: | --: | --: |
| 10,000 | 1 | 0 | 0 |
| 20,000 | 5 | 1 | 0 |
| 40,000 | 27 | 1 | 0 |
| 80,000 | 113 | 2 | 1 |

A buffered writer behind `AsyncWrite` would be quadratic. The cure is to let go of the original when the frame has its copy: nobody can read the variable while the function that holds it waits. The interpreter does it so already.

## 2. Behind an object

```myla fragment
typealias Conn = any AsyncRead + AsyncWrite + Close

async fun echo(c: Conn) {
    var out = c
    var lines = io.buffered_async(c)                       // Buffered<any AsyncRead + …>, once for all streams
    while let Ok(Some(line)) = await lines.read_line_async() {
        let sent = await out.write_async((line + "\n").bytes())
    }
    let closed = out.close()
}
```

A program like it ran on the prototype over TCP.

### The table's entry makes the frame

A caller of `any Source` can't know how big the method's frame is. It needn't: every async function has a function that makes its frame, and **that function is the table's entry**. The caller then starts the frame through the address in its first word, as it does for an async function value. This is why Rust's difficulty doesn't arise: there the caller has to provide the room for the future.

| The type's method | The table's entry |
| --- | --- |
| `async fun` of a struct or an enum | the method's own frame maker, unchanged |
| `async fun` of a type of one word (an `int`, an actor) | a small function that loads the word first |
| a plain `fun`, or any method of an actor | the frame maker of a wrapper that the compiler writes once for a trait's method: `async fun w<T: Clock>(x: T) -> int64 { return await x.now() }` |

A wrapper costs a second function call and frame. If it matters, a synchronous method could get a frame of its own kind later; nothing else would change.

**In a program without tasks** async functions are ordinary functions, and the entries are ordinary methods.

### The value while a method waits

An object is a value (D900), and stays one:

- **Before a `var self` call** the holder gets a cell of its own if others share it, then the value moves into the frame.
- **When the method ends** it moves back into the cell. The table has two more functions for this, since only the type knows its size.
- **In between nobody can look.** The variable belongs to a function that is waiting; a child task has a deep copy; a lambda has its own copy.

```myla fragment
var x: any Source = Counted { left: 10 }
let y = x
print(await x.read(4))        // x has a copy of its own from here on; 6 left
var z = y
print(await z.read(20))       // 10: y never changed
```

- **To another task** an object goes as a deep copy, made while the sender alone holds it. There is no moment at which a pending call and a copy meet, so Myla needs no `Send`. `async let a = x.read(4)` with a `var self` method is allowed, as for any method: the child task changes its own copy, and `x` keeps its value.
- **In an actor's field**, `await self.input.read(n)` works on a copy and writes it back (D99), as for a struct. Two calls of the actor that both do so read the same bytes, and the later one wins. That is an actor's own rule (its state may change during an `await`), and the reference should show it for streams. A socket or a file isn't touched by it, since its copies are the same connection.

**Which traits qualify** (D901) doesn't change: async methods are allowed, a function without `self` isn't.

## 3. Actors

```myla fragment
trait Store {
    async fun load(self, key: str) -> Option<str>
    async fun save(self, key: str, value: str)
}

actor Memory { rows: [str: str] }

impl Store for Memory {
    fun load(self, key: str) -> Option<str> { return self.rows.get(key) }
    fun save(var self, key: str, value: str) { self.rows[key] = value }
}

struct Deps { store: any Store }          // two screens with these deps have one store
```

This is the shared service that a trait object alone can't give. The copy of the object is a copy of the handle, so all holders reach one actor.

- **An actor may implement a trait whose methods are all async**, as every call from outside is awaited. Otherwise: `an actor can't implement 'Named': its method 'name' isn't async, and a call into an actor is awaited`.
- **Its own methods needn't be async.** They are awaited from outside anyway. Making them async only to satisfy the trait would let other calls in between.
- **`var self` in the actor, `self` in the trait.** A `var self` method needs a variable at the call, and a service sits in a field that nobody may change. An actor's handle isn't changed by its methods, so the trait says `self` and the actor may still write its fields. The rule holds for actors only.
- **Inside the actor** nothing is new: its methods call each other without `await`.
- **Arguments and results** cross as deep copies, as in every call of an actor.
- **D95's warning** (a field checked before an `await` and changed after) applies in an impl as it does elsewhere.

## 4. Tail calls

The owner on D934: "we need the tail calls for actors and continuations to work reliably". So the question is wider than objects. Every place where a tail call might not be one, tried today:

| | Today | Proposed |
| --- | --- | --- |
| `become o.m(x)`, `o` or `x` made here | **stack overflow** at 4,000,000 levels, natively | flat |
| `become` in an actor's method whose result owns memory (`str`, a list) | **stack overflow**, natively | flat |
| `become f.g(x)`, `g` a partial application of a function with more than 6 words of arguments | **stack overflow**, natively | flat |
| `become x.m()` on a type parameter's value that was handed over ([[MYLA-2476]]) | internal error in `myla build` | flat |
| `return await f(x)` in an async function | 128 bytes of heap for each level; in a program without tasks, stack | as it is: a `return` |
| `become` in an async function | an error | `become await f(x)`, flat |
| `become f(n, (r) => k(r * n))`, a function value made here | an error | flat, as the last step |
| `become` inside a lambda | an error | flat, as the last step |
| more than 6 words of arguments, and more than the function received | an error (D119) | an error |
| `become p.step(x)`, `step` with `var self` | an error, but on `self` | an error |

The interpreter is flat in every row that isn't an error. The errors are honest. The first four rows are the ones to fix first.

### `become` on an object: a second entry that takes over

```myla fragment
trait State {
    fun run(self, input: str, at: int) -> str
}

impl State for Word {
    fun run(self, input: str, at: int) -> str {
        if at == input.len() { return self.text }
        let next: any State = if input[at] == ' ' { Space {} } else { Word { text: self.text + input[at:at + 1] } }
        become next.run(input, at + 1)          // `next` was made here
    }
}
```

**The problem.** A table's function borrows what it gets. After a jump there is nobody left to release `next`.

**The proposal.** A method that some `become` calls on an object has two entries. The second one gets the object and every argument *for good*: it releases them when it ends, or passes them on in a `become` of its own. It is the method's body compiled once more with another beginning.

- **Every `become` on an object uses it**, also where a borrow would do. So there is one rule and no case in which it isn't a jump.
- **The words are known.** An object is one word, whatever is inside. So the checker counts from the trait's signature, and D119's error, `'become' passes 9 argument words, 3 of them on the stack, but 'start' received 0 there`, is exact. It stays the one limit.
- **Cost.** Nothing when it runs: 600,000 levels took 192.9 million instructions with `become` and 191.2 with `return`, and 18 ms against 59, as no stack is touched. In the binary the body a second time, but only for the traits' methods that a `become` calls.

Tried with structs, enums and an `int` in turn, lists and strings handed on, 17,000,000 levels: 13 MB of memory, 0.45 s. On wasm32 and aarch64 it is flat too.

| | Flat | Costs | |
| --- | --- | --- | --- |
| **A second entry that takes over** | always | about 150 lines; the body twice for such methods | recommended |
| The one entry takes over, always | always | each ordinary call counts the object up and down; a struct's method no longer stands in the table as it is | slower for everybody |
| The checker refuses what the function owns, as for a function value (D87) | what is left | nothing | a state machine that makes its next state, the main use, can't be written |
| A call and a return, as built (D934) | no | nothing | not accepted |
| The caller runs a loop (a trampoline) | always | each call of a function with a `become` in it pays; the runners' only difference grows | what the interpreter does |

**Through a bound** ([[MYLA-2476]]) there is no table: the checker notes the hand-over for the method of each impl, as it does for a function named in the source, and the method takes its receiver by value. A struct of many words may then need more words than the function received. The checker can't see that in the generic body; `myla build` reports it for the instance, with the types, as it does for a function today (MYLA-272). **This is the one tail call that `myla check` accepts and `myla build` refuses.** It never becomes a call in silence. Making `myla check` look at instances is possible, and not part of this.

### `become await`: async functions

```myla fragment
async fun serve(c: any Channel, seen: int) -> int {
    let Some(msg) = await c.next() else { return seen }
    become await serve(c, seen + 1)
}
```

An async function's frame is on the heap, and calling it is already a continuation: the new frame knows whom to resume. What piles up in `return await serve(…)` is the frames of functions that have nothing left to do.

**The proposal.** `become await f(x)` makes `f`'s frame, gives it *this* frame's caller, releases this frame and jumps. The caller finds the result in the frame that finished, because each frame knows where its caller keeps it.

- **It works for every awaited call**: a function, a method, a bound's method, an object's, an actor's, an async function value.
- **No limit on words and none on what may be passed.** A frame gets copies of its arguments, so a struct or a function value made here is fine. `become` is more capable in async code than outside it.
- **A task's first frame stays**, as other tasks may wait for it. That is one frame more, not one for each level.
- **`async let` children** end first, as at every `return`. `defer` runs before the call, as today.
- **In an actor** the method leaves the actor before the call and the next one enters it, as with every `await`. So a loop written with `become await self.run(…)` lets other calls in at each round.
- **One error.** A struct's async `var self` method must hand its changed `self` back to its caller, so there `become await` may only call another `var self` method on `self`: `in a 'var self' method 'become' can only call a 'var self' method of 'self'`. An actor has no such limit.
- **`become f(x)` without `await`** in an async function is an error with a help, `write 'return f(x)'`: `f` can't call back into async code, so there is no recursion to flatten.

| 2,000,000 levels, one worker | ms | Memory |
| --- | --: | --: |
| `return await loop(n - 1, k)` | 126 | 250 MB |
| `become await loop(n - 1, k)` | 17 | 13 MB |

Two async functions calling each other, a method of an actor and a sleep in between were tried, 16,000,000 levels in 0.4 s, natively. The memory stayed at 13 MB, and didn't grow on wasm32 and aarch64 either. Every awaited call pays one store more: 162 instructions instead of 160.

**A program with a `become await` is built with frames**, as one with an `async let` is.

| Alternative | |
| --- | --- |
| Make every `return await f(x)` do this | no mark, so no promise that the checker can keep, for D87's reasons |
| Write `become f(x)` without the `await` | hides that the function may wait, which `await` marks everywhere else |
| Leave it out | a `while` loop does for one function; two that call each other, or a chain of handlers, grow |

### An actor's method

`fun words(var self, n: int) -> str` with `become self.words(n - 1)` overflows the stack at 5,000,000 levels, because the method copies its result deeply before the actor is left. The copy belongs to the call from outside. Made there, the method is an ordinary one: flat, and an actor's calls of its own methods copy no results any more. Tried: flat, and no fault in 30 runs on 4 workers.

### Continuations as values

```myla fragment
fun visit(t: Tree, k: (int) -> int) -> int {
    match t {
        Leaf(n) => { become k(n) }
        Node(l, r) => { become visit(l, (a: int) => { become visit(r, (b: int) => { become k(a + b) }) }) }
    }
}
```

`become k(n)` works today, as `k` is the caller's. The rest is refused: a function value made here lives in the frame that goes, and a lambda has no `become`. Both can be lifted. A closure is a counted cell, so it can be handed over like a list; its code gets a second entry that takes the cell over, as an object's method does. This is the last step of the plan. Nothing overflows without it, one just can't write it.

## 5. The standard library

### The names

```myla fragment
pub trait AsyncRead {
    async fun read_async(var self, n: int) -> Result<[uint8], IoError>
}

pub trait AsyncWrite {
    async fun write_async(var self, b: [uint8]) -> Result<int, IoError>
}

pub trait Close {
    fun close(var self) -> Result<(), IoError>
}
```

- **`read_async`, not `read`.** A type has one method of a name (D55), and a `TcpStream` has both kinds. The names are the ones its methods have now, so no program changes.
- **No `flush` in `AsyncWrite`.** No stream that waits buffers anything. A buffered async writer would have its own.
- **`Close` is synchronous**, as closing waits nowhere in std. It is new, but nine types have exactly this method.
- **In `std.io`**, beside `Read` and `Write`.

`AsyncRead` for the descriptor, the sockets, a child's output and the memory stream; `AsyncWrite` for the first two, a child's input and the memory stream; `Close` for sockets, listeners, files and a child's pipes.

### What collapses, counted

Written on a copy of `lib/` and compiled with the prototype, unless it says "estimated":

| Place | Today | Afterwards | |
| --- | --: | --: | --- |
| `Socket` and `Conn` in [[lib/ui/automation.my]] ([[MYLA-2483]]) | 1,062 lines (89 for the two enums) | 1,010 | its cases pass; the program wasn't driven |
| `net.LineReader` with its cases ([[lib/std/net.my]]) | 174 | about 45 more in `Buffered` | estimated: a limit, `cut_off` and `rest` move over |
| std.io: the traits, their impls, `Buffered` over `AsyncRead` | 1,376 | 1,432 | |
| std.net: `read_async` and `write_async` in impls, `Close` | 2,074 | 2,090 | without the reader |
| `Clock` in [[examples/ui_timer.my]] | 2 functions in a struct | a trait; the fake clock is the actor itself | about as long |
| `Stream` in [[lib/std/window/x11.my]] | 5 functions that match | 2 could go | the others pass descriptors or set timeouts |
| std.http's `Wire` | 5 async methods | the same | it parses messages, over one type of stream |
| std.process, std.fs, std.compress, std.dbus | | the same | a child's two pipes are read together; files and decoders have no async side |

**In all some 100 lines fewer.** That is not the reason to build this. The reasons: a line reader for *every* stream (a Unix socket has none today, a child's output none with a limit), one place where TLS can go in when std has it, connections and services in a field, and fakes for tests.

New, and possible afterwards: `gzip_reader` over an `AsyncRead`, about 25 lines, as the decoder itself doesn't read.

### Two colours

Functions that may wait and functions that may not are two kinds, and neither can stand for the other. std has 43 async functions with a synchronous twin in the same module: 624 lines, a third of it in std.process. A trait doesn't remove one of them.

| | How it is | Take | Avoid |
| --- | --- | --- | --- |
| **Rust** | `async fn` in traits since 1.75, each impl with its own future type. Not in `dyn`: the caller would have to know the future's size. The [project goal for 2026](https://goals.rust-lang.org/2026/afidt-box.html) is a design for it; until then a crate boxes each future | static calls cost nothing more | two worlds, bounds that work and objects that don't; `Send` bounds on what a method returns |
| **Swift** | A requirement may be `async`; a synchronous function [satisfies it](https://github.com/swiftlang/swift-evolution/blob/main/proposals/0296-async-await.md), not the other way round. An actor meets async requirements [with synchronous methods](https://github.com/swiftlang/swift-evolution/blob/main/proposals/0306-actors.md) | both rules, as they are | `nonisolated` and isolated conformances: exceptions that Myla's actors don't need, as nothing but an awaited call reaches them |
| **Kotlin** | `suspend fun` in an interface; an override must be `suspend` too | an ordinary call through the interface, with a continuation inside | the exact match: each in-memory fake is written `suspend` |
| **C#** | The interface returns `Task<T>`; `async` belongs to the body | the same freedom for the impl | a result that can be forgotten, and `.Result`, which blocks a thread and can lock up |
| **Go** | No colour: any function may wait, the runtime moves the goroutine | | needs a growing stack for each task, and a caller can't see where state may change |

**What Myla should do: nothing in the language now.** A parameter for the colour ("async if `R` is") goes into every signature between the two ends. A function that waits for async code from synchronous code (`task.block`) would block a worker, which D180 and std.net's warning work against.

One thing is worth keeping in mind: in a program without tasks Myla compiles an async function as an ordinary one already. A twin could be *made* from the async function, by a tool or an attribute. That would save up to 624 lines and touches no trait. It is another proposal, if the twins grow.

### The order of moving

Each step can ship:

1. The traits and the impls. Inherent methods become impl methods of the same names; no program changes.
2. `Buffered`'s async methods ask for `AsyncRead` instead of `Read + Pollable`. Every stream that had them still has them, and a socket gains them. The help that sends people from `io.buffered(s)` to `net.line_reader(s)` goes.
3. `Buffered` gets the limit. `net.line_reader` first returns a `Buffered<TcpStream>` under its old name, then goes.
4. lib/ui's automation server and the examples.

## 6. Targets, tools and seeds

| | |
| --- | --- |
| **x86-64, aarch64, Windows** | Nothing of their own. The table call, the frames and the executor exist. Windows shares x86-64's code; it wasn't tried |
| **wasm32** | The same frames, one worker, `return_call_indirect` for a tail call. A function that waits keeps the dispatch loop inside ([[MYLA-2300]]: a loop that computes runs 1.7 to 3.7 times as long there, 0.25 % of a real program at most). An async trait method is one more such function; a synchronous impl isn't |
| **Interpreter** | Bounds and actors work without a change. An async `var self` method on an object that waits hangs today, as its `self` goes back without the object around it. `become await` drops the frame of the call |
| **Language server** | Names, hover and definitions follow the checker's tables. The grammar takes `async fun` in a trait and `become await x` already |
| **Debugger** | A second entry is a symbol of its own; the backtrace after a `become` lacks what jumped, as today |

**Seeds.** The compiler gains features that it doesn't use, so steps 1 to 10 need no `Stage:` commit (D207, D769). Tried with the seed's compiler:

- **std.net, std.http and lib/ui may declare async trait methods without one.** No seed compiles them, and the tool that embeds the library only parses it.
- **std.io may not:** `a trait method can't be async`, `lib/std/io.my:116`. The compiler imports std.io, std.fs and std.process.

So one `Stage:` commit of the three seeds, at the beginning of the round after steps 1 to 5 (D787), then std.io. "A body first" (D780) doesn't help, as a trait has none. It could be avoided altogether with the traits in a module of their own, `std.aio`, that the compiler doesn't import. That is worth it only if no other reason for a `Stage:` commit comes up in that round.

## Found on the way

Four faults of today that the prototype met. The first two are in the plan because async traits would spread them.

1. **An actor's async method that passes a part of its state to an awaited call corrupts the heap on more than one worker.** `await other.put(self.rows)`, or `await f(self.rows)` with a plain async function. The callee and the actor share one reference count, and while the callee runs, the actor serves others. Three programs of 25 lines (a plain async function, another actor's plain and async method) crashed or hung in 59 of 60 runs with 4 workers. With the argument copied deeply while the actor is still held: none of 120. [[MYLA-2485]], **to be fixed whatever is decided here**.
2. **An actor's method with `become` and a result that owns memory** overflows the stack (section 4). [[MYLA-2486]].
3. **An async `var self` call copies the lists of its receiver** (section 1). [[MYLA-2487]].
4. **A partial application with more than 6 words** (section 4). [[MYLA-2494]].

And two that are gone: [[MYLA-1235]] and [[MYLA-1240]], async lambdas whose body is an `await` without a value, build and run at `0eef522a`, since [[MYLA-1600]]. What is left of MYLA-1240 is that an internal error should name the program's position. Neither stands in the way.

[[MYLA-2475]] (an enum's `var self` method that assigns `self`, natively) is independent: an async method can't assign `self` at all.

## 7. The build

Lines are estimates without tests, those with a star held against the prototype.

| Step | Task | Size | After | Proved by |
| --- | --- | --: | --- | --- |
| 1. An actor's arguments leave it as copies | [[MYLA-2485]] | 30* | | a stress program that fails today, 1, 4 and 16 workers |
| 2. `become` in an actor's method | [[MYLA-2486]] | 20* | | 5,000,000 levels natively |
| 3. The receiver moves into the frame | [[MYLA-2487]] | 40* | | instructions for 10,000 and 20,000 calls: twice, not four times |
| 4. Async methods in traits: checker, bounds, synchronous impls | [[MYLA-2488]] | 120–180* | | the error corpus, a file for each message; parity on every target |
| 5. Actors with traits | [[MYLA-2489]] | 60–100* | 1, 4 | an actor and a struct behind one bound, on 1 and 4 workers |
| 6. Async methods behind an object, natively and interpreted | [[MYLA-2490]] | 200–300* | 3, 4 | the generated suite of objects with async methods, copies compared |
| 7. Wrappers: synchronous impls and actors behind an object | [[MYLA-2491]] | 100–150* | 5, 6 | [[MYLA-2449]]'s stress program: a shared service |
| 8. `become` on an object and a bound takes over | [[MYLA-2492]] | 150–220* | | 10,000,000 levels natively, on wasm32 and aarch64; [[MYLA-2476]]'s program |
| 9. `become await` | [[MYLA-2493]] | 150–200* | 4 for traits, 6 for objects | flat memory at 2,000,000 levels, both runners; actors on 4 workers |
| 10. Partial applications with more than 6 words | [[MYLA-2494]] | 80–120 | 8 | 3,000,000 levels natively |
| 11. Function values handed over, `become` in a lambda | [[MYLA-2495]] | 200–300 | 8, 10 | continuation-passing programs, 1,000,000 deep |
| 12. A `Stage:` commit, then std.io's traits and impls | [[MYLA-2496]] | 90* | 3 to 5 | `check-seed.sh`; std.io, std.net and std.process natively |
| 13. One buffered reader; `LineReader` goes | [[MYLA-2497]] | −130 | 12 | `test_net`'s line programs, unchanged, over the new reader |
| 14. lib/ui and the examples | [[MYLA-2498]] | −50* | 7, 13 | the automation suites on Linux and Windows |
| 15. The reference, the tutorial, the skill, the editor | [[MYLA-2499]] | texts | 5, 7, 9 | `test_doc_blocks`, the server's suite |

Each step merges alone. Until step 6 is in, `await o.m()` on an object is refused by `myla build` with a message, as trait objects were while they were being built; until step 9 `become await` stays the error it is.

**In parallel:** steps 1 to 3 at once, in any order, as they are small and fix what is there. Then two lanes: **traits** (4, 5, 6, 7) and **tail calls** (8, 10, 11). Step 9 touches the lowering of an awaited call, as 6 does, so it follows 6 in the first lane. Then std (12 to 14) in one.

**Risks.**

- **Ownership in step 6 and 8** is where a mistake is a crash. The generated suites found such faults in trait objects; they need async methods and `become` in what they draw.
- **A result kept in two places** in step 9: a frame that is freed while its caller still names it. The word that says where the caller keeps it must be written before the frame starts.
- **The order of turns** changes for step 4's synchronous impls only if both runners don't change alike.
- **The prototype is a sketch.** It has no wrappers of its own making, its interpreter part is missing, it always compiles the second entries, and it moves an object's value only on the way back.

## What was tried, and what wasn't

- **Built and thrown away:** a prototype on a copy of the compiler: steps 1 to 9 but for the interpreter's part of 6 and 9, the bound's half of 8, and the wrappers, which the test programs contained.
- **Suites on the prototype:** `test_compiler_parity` (295 cases), `test_concurrency_stress`, `test_generated_objects`, `test_async_place_writes` and `test_task_yield` pass, and all 94 rule cases of `test_trait_objects`. Two of that suite's tests, which spell out the method tables, fail, as the tables have more words. The bootstrap's fixed point was reached before the last corrections to the second entries, and not checked again.
- **Measured:** both tables of calls, the copied receiver, the three overflows, the tail calls on three targets, the seed on std.io and std.net. Counted: the twins, by a script over `lib/std`.
- **Compiled, not driven:** the automation server over objects.
- **Estimated:** lines of steps 10 and 11, `Buffered` with a limit, the gain from a synchronous impl without its turn.
- **Not tried:** Windows; an async function without `self` in a trait; aarch64 hardware; more than 4 workers; a generated test of any kind; a handed-over closure.

## Proposed decisions

**The feature.**

| | Proposal | Recommendation | Reason | Alternatives |
| --- | --- | --- | --- | --- |
| **D941** | A trait may declare `async` methods, called with `await` through a bound and on an object; the prelude's traits stay synchronous | **Yes** | nothing new below the checker for bounds; objects cost 2 ns more | leave D256 and D909 as they are: a struct of async functions |
| **D942** | A plain `fun` meets an async requirement, not the other way round. It takes no turn, and may be awaited on the type itself | **Yes** | memory streams, fakes and actors are synchronous; Swift's rule | the exact match (Kotlin), as this page first proposed |
| **D943** | An actor may implement a trait whose methods are all async, with ordinary methods, and `var self` where the trait has `self` | **Yes** | this is the shared service; its handle isn't changed by a call | without the `var self` part: then a service needs a `var` wherever it is used |

**Tail calls.** D945 replaces the open D934.

| | Proposal | Recommendation | Reason | Alternatives |
| --- | --- | --- | --- | --- |
| **D945** | `become` on an object always hands over the object and the arguments, by a second entry in the method table | **Yes** | flat in every case, no cost for other calls; the checker's word limit is exact | the four in section 4 |
| **D946** | `become await f(x)` in async functions | **Yes** | without it async code has no tail call at all | only loops |
| **D947** | `become` may hand over a function value made here, and may stand in a lambda | **Yes, as the last of the language steps** | continuation-passing code can't be written flat without it; it is refused honestly until then | leave the refusals |

**std.**

| | Proposal | Recommendation | Reason | Alternatives |
| --- | --- | --- | --- | --- |
| **D948** | `AsyncRead`, `AsyncWrite` and `Close` in `std.io`, with the names `read_async`, `write_async`, `close`; one `Stage:` commit for it | **Yes** | the names exist, a type can't have two methods `read` | a module `std.aio`, without a `Stage:` commit |
| **D949** | `net.LineReader` goes, for `io.buffered(s)` with a limit | **Yes** | one reader for every stream | keep it as a thin wrapper: no program breaks |
| **D950** | Nothing in the language for functions of both colours; the twins stay | **Yes** | each known answer costs every signature or blocks a worker | make the synchronous twins from the async ones, a proposal of its own |

Not for the owner, but part of it: what an actor's async method passes on is copied while the actor is held, an actor's result is copied where the call leaves it, and an async method's receiver is moved into its frame. These keep promises that D87, D92 and D99 make already.
