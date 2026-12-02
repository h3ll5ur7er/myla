# Async trait methods

The proposal for [[MYLA-434]]: `async fun` in a trait, what it means for monomorphisation, the async frames and the executor, what `std.io` would gain, and whether an actor could then implement a trait. Written on 2 December 2026 at `e70eda2`; nothing here is decided. Part of [[Project/Proposals]].

[TOC]

## The problem

A trait's methods can't be async, and an impl can't make one async (D256):

```myla error
trait Source {
    async fun read(var self) -> int     // a trait method can't be async
}

struct S { n: int }

trait Plain {
    fun read(var self) -> int
}

impl Plain for S {
    async fun read(var self) -> int { return self.n }     // can't be 'async'
}
```

The messages, from `myla check` (`checker.my:3805` and `checker.my:4367`):

```
type error: a trait method can't be async
  --> a1.my:2:5
type error: method 'read' in impl of trait 'Source' for 'S' can't be 'async': the trait's method isn't, and it is called without 'await'
  --> a2.my:8:5
```

And an actor can't implement any trait (`checker.my:3926`), since a trait's methods are called without `await` and every call into an actor from outside is awaited:

```
type error: an actor can't implement a trait
  --> a3.my:7:1
  |
7 | impl Named for Box {
  | ^^^^^^^^^^^^^^^^^^^^
```

What it costs:

- **No async `Read` or `Write`** (D180). `std.io`'s `Read` and `Write` ([[lib/std/io.my#L98-L112]]) are synchronous: a read blocks its worker. Every stream that can wait without blocking has its async operations as inherent methods of its own: `FdStream.write_async` ([[lib/std/io.my#L232]]), `TcpStream.read_async` and `write_async` ([[lib/std/net.my#L1009-L1031]]), `ChildStdin.write_async` ([[lib/std/process.my#L743]]); generic code can't take "any async stream". Three buffered readers are written by hand for it: `io.Buffered`'s async twins, which wait on a descriptor through `Pollable` and then read with the blocking `read` ([[lib/std/io.my#L640-L728]]); `net.LineReader` over a socket's `read_async` ([[lib/std/net.my#L1113-L1160]]), which D180 added because `io.buffered(s)` blocks its worker; and std.http's `Wire` with its own `fill_async` and `read_message_async` ([[lib/std/http.my#L1821-L1979]]).
- **No async services behind a bound.** The dependency-injection page ([[Project/GUI-plan/Dependency-injection]]) finds that only a record of async functions covers async services and actors (form 1); a bound (form 2) can't, because of this task and the actor rule.
- **D256's refusal** exists only because the async form had no meaning yet: `v + v` called an async `add` from plain code (6 interpreted, a segfault natively).

## What works already

Everything an async trait method would compile to exists for inherent methods and generic functions:

- Generic async functions and async methods of generic impls are monomorphised natively, each instance an async function with a frame of its own size, and run interpreted by erasure. `io.Buffered<R>`'s `read_line_async` is one, in `impl<R: Read + Pollable> Buffered<R>`. So is this, with a child task per call:

```myla
import std.task as task

trait Named {
    fun name(self) -> str
}

struct Dog { n: int }

impl Named for Dog {
    fun name(self) -> str { return f"dog {self.n}" }
}

async fun slow<T: Named>(x: T, ms: int) -> str {
    await task.sleep(ms)
    return x.name()
}

async fun both<T: Named>(a: T, b: T) -> str {
    async let p = slow(a, 2)
    async let q = slow(b, 1)
    return await p + ", " + await q
}

#main
async fun main() {
    print(await both(Dog { n: 1 }, Dog { n: 2 }))
}
// output:
// dog 1, dog 2
```

- A call through a bound is resolved statically: the checker types `x.name()` by the trait's signature (`bound_method_call`, `checker.my:12167`), the interpreter calls the method of the value's type, and each native instance calls its own type's method (D55: one impl per trait and type, so no overload and no table). There are no trait objects, so no call ever goes through a pointer to a method whose frame size is unknown, which is what makes async trait methods hard in Rust (`dyn Trait` with an `async fn` needs a boxed future).

## What other languages do

- **Rust**: `async fn` in traits is stable since 1.75 for static dispatch (each impl's future is its own type, monomorphised); `dyn Trait` can't use them without boxing. A sync method may not implement an async one, nor the other way round, except through the future type.
- **Swift**: a protocol requirement may be `async`; a synchronous function satisfies it (calls through the protocol still `await`); an `async` one can't satisfy a synchronous requirement. An actor conforms to a protocol whose requirements are all `async` (or `nonisolated`): its isolated methods are then called with `await` through the protocol.
- **Kotlin**: an interface may declare `suspend fun`; an implementation must be `suspend` too.

What informs the choice: Myla dispatches like Rust's static case, so nothing new is needed below the checker; Swift's actor rule is the one Myla's actors fit, since both make every outside call an `await`.

## Alternatives

### A. Async methods in traits, implemented by structs and enums

```myla fragment
pub trait AsyncRead {
    async fun read_async(var self, n: int) -> Result<[uint8], IoError>
}

impl AsyncRead for TcpStream {
    async fun read_async(var self, n: int) -> Result<[uint8], IoError> { … }
}

async fun read_all<R: AsyncRead>(r: R) -> Result<[uint8], IoError> {
    var src = r
    var out: [uint8] = []
    while true {
        let b = (await src.read_async(4096))?
        if b.len() == 0 { return Ok(out) }
        out = out.concat(b)
    }
    unreachable()
}
```

- Rules: a trait may declare `async fun`, methods and functions without `self` alike (`async fun connect(a: SocketAddr) -> Result<Self, IoError>`, called `await T.connect(a)`). An impl's method is async exactly when the trait's is (D256's message stays for the sync case; the other direction gets `method 'read_async' in impl of trait 'AsyncRead' for 'S' must be 'async', as the trait declares it`). A call of an async trait method, on a value of the type or on a `T` bounded by the trait, needs `await` and an async context, as any async call; it can't be partially applied or made a value. The prelude's traits, the operator traits, `Eq`, `Ord`, `Hash` and `Format` stay synchronous: an operator or a format hole can't await.
- Checker ([[selfhost/checker.my]]): the trait's methods accept `is_async` (`checker.my:3805`); `check_trait_conformance` compares it both ways (`checker.my:4367`); `bound_method_call` marks the call async from the trait's signature (`mark_call(…, m.is_async)` at `checker.my:12204`, `false` today), so `await` is required and allowed there; the static-call path of a function without `self` (`T.connect(a)`) does the same; `Effects`, `Reads` and `Reentrancy` treat the call as a suspension point, which they already do for any `await`.
- Interpreter (`interp.my`): nothing new in kind. A trait method's call is a method call of the value's type (`eval_method_call`); an async body runs on the async evaluator after `anf.my`'s normalisation, which works on the `await` written in the source, so an awaited call through a bound is normalised as any other.
- Native code: nothing new in the executor, the frames or the runtime. The instance of a generic async function is lowered with its substitution (`CodeGen.subst`), `Lower.call` finds the concrete method as it does for a synchronous bound call, and the awaited call goes through `run_frame` (`lower.my`) as a call of an inherent async method does. The callee's frame size is static in the instance (D90 (4)).
- Breaks: nothing; a program that compiles today keeps its meaning.
- Cost: small: a checker change of a few dozen lines, error-corpus files, tests on both runners and three targets. std's use of it needs a seed (below).

### B. A, and an actor may implement a trait whose methods are all async

```myla fragment
pub trait Store {
    async fun save(var self, doc: str) -> int
    async fun count(self) -> int
}

actor Notes { items: [str] }

impl Store for Notes {
    fun save(var self, doc: str) -> int { self.items.push(doc); return self.items.len() }
    fun count(self) -> int { return self.items.len() }
}

async fun keep<S: Store>(s: S, doc: str) -> int {
    var st = s
    return await st.save(doc)
}
```

- Rules: an actor may implement a trait when each of the trait's methods (those with `self`) is async; its own methods may be declared with or without `async`, as any actor method, since every call from outside is awaited anyway (the one exception to A's exact match, as an actor method's call is async whatever its declaration). A function without `self` of such a trait is called on the type and runs where it is called, as today's actor construction does. A trait with a synchronous method stays refused, with the message naming it: `the actor 'Notes' can't implement 'Named': its method 'name' isn't async, and a call into an actor is awaited`.
- Generic code doesn't know whether `T` is an actor. The rules it is checked by already hold for both: a `var self` method of `T` needs a `var` place (an actor's handle needs none, so the rule is only stricter than it must be), and the arguments and result are values whether they are copied (an actor call, D89 (4)) or not.
- Checker: `checker.my:3926` asks for an all-async trait instead of refusing; conformance accepts an actor method without `async` for an async trait method.
- Interpreter: a method call whose receiver is a `VActor` already runs as an actor call; through a bound nothing changes.
- Native code: the lowering of a method call on a receiver of type-parameter type has to take the actor path when the instance's type is an actor: enter the actor's executor before the call and leave it after, the arguments and the result deep-copied (D92 (1), (3); `enter_actor`, `leave_actor` in `lower.my`). The instance knows its type (`CodeGen.type_of` applies the substitution), so the choice is made per instance, but it is a new branch in `Lower.call` and needs its own tests: a generic function instantiated once with a struct and once with an actor, natively on several workers, under `MYLA_THREADS=1` and in the interpreter.
- Breaks: nothing.
- Cost: A's, plus the lowering branch and the concurrency tests (the stress suite's programs with an actor behind a bound).

### C. Keep traits synchronous; records of async functions as the convention

- Rules: none change. Async services are records of async functions (form 1 of [[Project/GUI-plan/Dependency-injection]]), possibly written by a derive (`#derive(Service)` on an actor or a trait writing the record and the function that fills it from a value).
- std.io: an `AsyncSource` struct holding `async (int) -> Result<[uint8], IoError>`, made by `net.async_source(s)`, `process.async_source(out)`; the buffered reader over it is written once.
- Breaks: nothing.
- Cost: no compiler change (a derive would be one); every call is indirect, a record per service is written or generated, and a closure that holds the stream can't change it (D93): the record's function has to reach the stream through an actor or a handle, which `TcpStream` is and an in-memory stream isn't.

### D. One trait for both: a method async where its impl is

The trait declares `fun read(var self, n: int)`, each impl decides whether its method is async, and a call through a bound is awaited when the instance's is. Rejected: a synchronous caller can't call an async method (there is no blocking wait), so whether `read_all<R: Read>` compiles would depend on the type it is instantiated with, the per-instance checking [[MYLA-227]] removed.

## What std.io would gain

With A, std.io gets the traits beside the synchronous ones (a type may implement both, as a socket does), and one buffered reader over them:

| Today | With async trait methods |
| --- | --- |
| `Read`, `Write` blocking; async reads and writes as inherent methods of `FdStream`, `TcpStream`, `ChildStdin` | `AsyncRead { async fun read_async(var self, n: int) }`, `AsyncWrite { async fun write_async(var self, b: [uint8]); async fun flush_async(var self) }`, implemented by `TcpStream`, `FdStream` (stdin, stdout, a child's pipes) and the in-memory `MemoryStream` (at once) |
| `io.Buffered`'s async twins over `Read + Pollable`, which poll and then block in `read` | `io.buffered_async(r)` over any `AsyncRead`: `read_line_async`, `read_exact_async`, `read_to_end_async` |
| `net.LineReader`, a line reader for sockets only (D180) | `io.buffered_async(stream)`; `LineReader` kept as an alias or retired |
| std.http's `Wire` reads its socket by hand | `Wire` over `io.buffered_async`, its limits (`max_line`) as options of the reader |
| `io.copy`, `io.read_all` blocking | `io.copy_async(r, w)`, `io.read_all_async(r)` |
| A test fakes a socket with a real one | A test hands any `AsyncRead` (a list of chunks, a stream that fails on its third read) to code that takes a socket |

The async writes would let a server write responses through a `BufferedWriter`-like adapter instead of `send_async` on the wire, and std.compress's decoders could read from a socket without blocking. Measured: the three hand-written readers are about 95 lines (`io.Buffered`'s async part, `io.my` lines 649 to 742), 135 (`LineReader` and its impl, `net.my` 1113 to 1247) and 170 (`Wire`'s first impl, reading and sending, `http.my` 1856 to 2023).

B adds services that are actors behind a bound (the GUI's document store, a cache shared by windows) and a std `Channel` or `Notifier` behind a trait where a test wants a fake. The GUI plan doesn't need either ([[Project/GUI-plan/Concurrency]], "Gaps this shows": `update` and `body` are synchronous by design).

## Recommendation

**A now, B as its second step.** A is a checker change with no new runtime and no new IR, it ends D256's interim refusal with a meaning, and it gives std.io an async `Read` and `Write` and one buffered reader where three are written by hand. B follows the same rule Swift's actors do and closes the last case of "an actor can't implement a trait"; it is kept apart because its native lowering is the one new piece and wants the concurrency tests on its own.

## The decision, as it would be worded

| # | Date | Decision | Rationale |
|---|------|----------|-----------|
| D3xx | 2026-12-.. | **A trait may declare async methods** ([[MYLA-434]]; ends D256's refusal where the trait's method is async). An impl's method is async exactly when the trait's is; a call through the trait or a bound is awaited, in async code; functions without `self` may be async too. The prelude's traits, the operator traits, `Eq`, `Ord`, `Hash` and `Format` stay synchronous. Calls are resolved per instance as every trait call is (D55), so the executor and the frames are unchanged. (2) An actor may implement a trait whose methods are all async; its methods are called as actor calls through a bound too | The owner's choice of options A and B of [[Project/Proposals/Async-trait-methods]]. std.io gets `AsyncRead` and `AsyncWrite` and one buffered reader over them, in place of the async methods written per type and the line readers of std.net and std.http (D180); actors become services behind a bound. Static dispatch makes it a checker change: Rust's difficulty is `dyn Trait`, which Myla doesn't have |

## Staged plan

1. **The checker's side of A** (no seed): `checker.my` as above; tests first: `examples/errors/type_async_trait_method_without_await.my` (a call through a bound without `await`), `type_async_trait_impl_not_async.my`, `type_async_trait_method_in_sync_code.my`, `type_operator_trait_async.my` (D256's message kept); the existing `examples/errors/type_async_trait_method.my` (its comment: "Trait methods stay synchronous in the first version (D89)") leaves the error corpus and its program becomes a case of the burn test. A burn test `test_async_trait_methods.py` (`run_source_both_now`): a generic async function over two impls (a struct and an enum), one with a child task inside the method, a function without `self` that is async, an async method of a generic impl of an async trait; registered in `test_aarch64.py` and run on wasm32. Docs: [[Language/Methods-and-traits]] (the D256 bullet), [[Language/Concurrency]] ("a trait's methods can't be async"), the skill's line "A trait has no default bodies, defaults or async methods".
2. **B's actors** (no seed): the checker's actor rule and the lowering's actor path for a receiver of type-parameter type; tests: an actor and a struct behind one bound, natively on 1 and 4 workers and interpreted, a stress program in `test_concurrency_stress.py` with an actor service behind a bound, and D95's warning inside an actor's impl of an async trait method.
3. **A `Stage:` commit** (D207): std.io is compiled by the seed, whose checker refuses an async trait method, so std can't declare `AsyncRead` before a seed knows them.
4. **std.io's traits and reader**: `AsyncRead`, `AsyncWrite`, `buffered_async`, `copy_async`, `read_all_async`; impls for `FdStream`, `TcpStream`, `MemoryStream`, the child's pipes; then std.net's `LineReader` and std.http's `Wire` over the reader, each a commit with its module's tests, `--native`, aarch64 and wasm32 (where input never suspends), and the HTTP suites.

## Open questions for the owner

1. A alone, or A and B (recommended, B as the second step)?
2. Exact match (recommended) or Swift's rule, where a synchronous impl may satisfy an async trait method? Swift's is friendlier for in-memory fakes; exact match keeps "the signature is the trait's" (D53).
3. std.io's names: separate `AsyncRead`/`AsyncWrite` traits with `read_async`/`write_async` (recommended, the names the inherent methods have), or async methods added to `Read` and `Write` themselves, which would force every reader to be async?
4. After std.io has the reader: retire `net.LineReader` (a breaking change to std.net), or keep it as a thin wrapper?
