# Concurrency

Concurrency lets a program do several things at once: load two pages, serve many clients, use all processors. In Myla the pieces of work are **tasks**. They never share changeable data by accident: a value passed to a task is copied, and what tasks do share lives in an **actor**, which serves one call at a time.

[TOC]

## Async functions and `await`

```myla
import std.task as task

async fun fetch(n: int) -> int {
    await task.sleep(10)         // pretend to wait for the network
    return n * 10
}

async fun main() {
    let a = await fetch(1)
    print(a + await fetch(2))
}
// output:
// 30
```

- An `async fun` can pause and let others run meanwhile. `await` marks each place where that can happen.
- Calling one always needs `await`, and only async code can await. So a function that calls async functions is async too, up to `async fun main()`.
- The type of an async function is `async (int) -> int`; an async lambda is `async (n: int) => await fetch(n)`.
- A trait can have async methods. A generic function or an object (`any Source`) then works with everything that may have to wait: [[Language/Methods-and-traits#async-methods]].
- An async function can't be partially applied.
- For a function that ends with a call of itself or of the next one in a chain, there is [[#become-await]].

`await` alone does one thing after the other. To run things at the same time, start tasks.

## Child tasks: `async let`

```myla
import std.task as task

async fun fetch(n: int) -> int {
    await task.sleep(10)
    return n * 10
}

async fun main() {
    async let a = fetch(1)
    async let b = fetch(2)       // both run now
    print(await a + await b)
}
// output:
// 30
```

- `async let x = f()` starts a child task and goes on. `await x` waits for its result.
- A function waits for all its children before it returns, also for those it never awaited. No task is left running behind your back.
- The child gets copies of the values it uses.
- `?` can't stand in the `async let`; put it where you await: `let v = (await x)?`.
- Tasks run on all processors. The environment variable `MYLA_THREADS` limits how many are used.

## Many tasks: `std.task`

```myla
import std.task as task

async fun square(n: int) -> int {
    return n * n
}

async fun main() {
    var jobs: [async () -> int] = []
    for i in 1..5 { jobs.push(async () => await square(i)) }
    let results = await task.all(jobs)
    for r in results { print(r) }
}
// output:
// 1
// 4
// 9
// 16
```

| Function | Does |
| --- | --- |
| `task.all(jobs)` | runs all, gives the results in the order of the jobs |
| `task.pool(n, items, f)` | runs `f` on each item, at most `n` at a time |
| `task.first(jobs)` | gives the first result, asks the others to stop |
| `task.group(…)` | starts and stops tasks one by one while the program runs |
| `task.channel(n)` | a queue that tasks send values through |
| `task.sleep(ms)` | waits |
| `task.timeout(ms, f)` | `Some(result)`, or `None` when the time is up |

All are described on [[Language/Standard-library/Task]].

## Actors

An actor is an object that tasks share. Its fields can only be reached by its own methods, and it runs one call at a time.

```myla
actor Counter {
    count: int,
}

impl Counter {
    fun increment(var self) -> int {
        self.count += 1
        return self.count
    }

    fun get(self) -> int {
        return self.count
    }
}

async fun count_up(c: Counter, n: int) {
    for i in 0..n { let _ = await c.increment() }
}

async fun main() {
    let c = Counter { count: 0 }
    async let a = count_up(c, 1000)
    async let b = count_up(c, 1000)
    await a
    await b
    print(await c.get())
}
// output:
// 2000
```

- `Counter { count: 0 }` starts the actor. `c` is a handle: copies of it reach the same actor. Besides actors, only the library's handles work this way, such as channels, sockets and open files. Every other value is copied.
- From outside, every call is awaited, and `c` needn't be a `var`.
- Inside, methods call each other with `self.get()`, without `await` (an `async` one of its own is awaited).
- Arguments and results are copied. Keep big data in the actor and send it small changes.
- An actor takes no `#derive`, and two actors can't be compared.

### State can change during an `await`

A method of an actor may itself be `async`. While it waits, the actor serves other calls, so its fields may be different afterwards. Check again:

```myla fragment
async fun pay_out(var self, amount: int, audit: Auditor) -> bool {
    if self.balance < amount { return false }
    await audit.record(amount)              // other calls may run here
    if self.balance < amount { return false }
    self.balance -= amount
    return true
}
```

Without the second check, the checker warns: `'self.balance' was checked before an 'await' and is changed after it`. An `await` in a branch that leaves the method (`return`, `become`) doesn't count for what follows the branch. Methods without `async` can't be interrupted.

### Awaiting a method of a field

An async method with `var self` changes the value it is called on. When that value is a field of an actor, other calls may use the field while the method waits. So the method works on a copy, and the copy is written back when it ends. Two calls at the same time start from the same value, and the later one to end wins:

```myla
import std.task as task

struct Tickets { left: [int] }

impl Tickets {
    async fun take(var self) -> int {
        let n = self.left.pop()
        await task.sleep(50)              // the printer is slow
        return n
    }
}

actor Desk { tickets: Tickets }

impl Desk {
    async fun serve(var self) -> int { return await self.tickets.take() }
}

async fun main() {
    let desk = Desk { tickets: Tickets { left: [3, 2, 1] } }
    async let ann = desk.serve()
    async let bob = desk.serve()
    print(f"{await ann} {await bob}")     // one ticket for two
    print(await desk.serve())
}
// output:
// 1 1
// 2
```

An element of a list or a map in the actor works the same way. If another call removes the key from the map while the method waits, writing the copy back puts it in again.

The checker warns at the call: `'take' waits with a copy of 'self.tickets' and writes it back at its end: what another call to this actor changes in it meanwhile is lost`. It matters most for a stream in an actor's field. A reader made by `io.buffered` holds what it has read ahead, and that is copied: when two calls wait in `await self.input.read_line_async()`, lines can get lost or mixed up. There is no warning where nothing can get lost: copies of a socket are the same connection, so `await self.socket.read_async(n)` writes back what was there. That holds as long as no method of the actor sets `self.socket` to another one.

There are three ways out:

- Let one task make these calls, and send it the requests through a channel.
- Change the field in a method without `async`, and wait outside of it.
- Let in one call at a time with a `bool` field. Test it and set it with no `await` in between:

```myla fragment
async fun serve(var self) -> int {
    if self.busy { return -1 }           // or: while self.busy { await task.sleep(10) }
    self.busy = true
    defer { self.busy = false }
    return await self.tickets.take()
}
```

The checker understands such a flag and doesn't warn, as long as no other method of the actor uses the field or changes the flag. It can't see that only one task ever calls the method. If you know that, write `#allow(reentrancy)` above it.

### An actor behind a trait

An actor can implement a trait whose methods are all async. Then a function with a bound, `<S: Store>`, takes it as it takes a struct, and an `any Store` can hold it. Every copy of such an object reaches the same actor, so parts of a program can share a service without knowing what it is, and a test can put another one in its place:

```myla fragment
struct Screen { store: any Store }                    // all screens made with one store share it

let store: any Store = Memory { notes: [] }           // `Memory` is an actor
let editor = Screen { store: store }
let archive = Screen { store: store }
```

The rules are on [[Language/Methods-and-traits#actors-with-traits]], the whole program on [[Language/Methods-and-traits#one-object-for-all]].

### Generic actors

An actor can have type parameters, like a struct:

```myla
actor Cell<T> {
    value: T,
}

impl<T> Cell<T> {
    fun get(self) -> T { return self.value }

    fun put(var self, v: T) { self.value = v }
}

async fun main() {
    let name: Cell<str> = Cell { value: "old" }
    await name.put("new")
    print(await name.get())
}
// output:
// new
```

## `become await`

`become await f(args)` is a `return await f(args)` that keeps nothing of the function that ends. A chain of such calls can go on forever and takes the memory of one, where `return await` keeps every function waiting for the next:

```myla
import std.task as task

async fun serve(requests: task.Channel<str>, served: int) -> int {
    let Some(r) = await requests.recv() else { return served }
    print("serving " + r)
    become await serve(requests, served + 1)
}

async fun main() {
    let requests = task.channel<str>(2)
    async let served = serve(requests, 0)
    for r in ["a", "b", "c"] { await requests.send(r) }
    await requests.close()
    print(await served)
}
// output:
// serving a
// serving b
// serving c
// 3
```

- It works for every call that `await` works for: a function, a function value, a method, also through a bound, of an object or of an actor. It may stand in an async lambda.
- What it passes may be made in the function that ends, and there may be any number of arguments. The limits of a plain [[Language/Statements#become]] don't apply.
- The arguments are computed first. Then the function ends: it waits for its children, its `defer` blocks run, and then the call starts. The checker warns when such a block uses what the call gets ([[Language/Statements#a-defer-before-a-become]]).
- An actor's method leaves the actor before the call. So `become await self.run()` lets other calls in at each round.
- `become f(args)` without `await` is an error in an async function. Write `return f(args)`: a function that isn't async can't call back, so nothing piles up.

One thing is left out. A method with `var self` of a struct or an enum gives the changed value back to its caller when it ends. So `become await` can call such a method only on `self`, from another one:

```myla
struct Countdown { left: int, log: [int] }

impl Countdown {
    async fun run(var self) -> int {
        self.log.push(self.left)
        if self.left == 0 { return self.log.len() }
        self.left -= 1
        become await self.run()        // goes on with the changed `self`
    }
}

async fun main() {
    var c = Countdown { left: 3, log: [] }
    print(await c.run())
    print(f"{c.left} {c.log.len()}")
}
// output:
// 4
// 0 4
```

Elsewhere the checker says `'become await' can call a method that changes its receiver only on 'self'`. Await the call, then `return`.

## Asking a task to stop

`task.cancel(a)` asks the child task `a` to stop. The task decides when: it looks at `task.cancelled()` where it can stop safely.

```myla
import std.task as task

async fun work() -> str {
    var rounds = 0
    while !task.cancelled() {
        await task.sleep(1)
        rounds += 1
    }
    return "stopped"
}

async fun main() {
    async let w = work()
    await task.sleep(20)
    task.cancel(w)
    print(await w)
}
// output:
// stopped
```

- The request reaches the task's own children too.
- A cancelled task's `sleep` and other waits end at once. Everything else runs on until the task itself stops.
- `task.timeout` cancels in the same way when the time is up, then waits for the task to end.

## Waiting until woken

Channels are the simplest way for one task to wait for another. When you build something of your own in an actor, use a **notifier**: a task waits on it until another one wakes it.

```myla
import std.task as task

async fun waiter(bell: task.Notifier) -> str {
    let woken = await bell.wait()
    return if woken { "woken" } else { "closed" }
}

async fun main() {
    let bell = task.notifier()
    async let w = waiter(bell)
    bell.notify_one()
    print(await w)
}
// output:
// woken
```

`notify_one()` wakes the task that has waited longest; when none waits, the next `wait()` ends at once. `notify_all()` wakes all that wait now. After waking up, check your condition again, in a loop: another task may have been faster. The full description is on [[Language/Standard-library/Task#Notifiers]].

## When a task fails

A runtime error or `panic` in any task ends the whole program; nothing catches it. For things that can go wrong, let the task return a `Result` and look at it where you await.

## Order of tasks

Which of several ready tasks runs next is not defined, and lines printed by tasks at the same time can come in any order. Don't rely on what you see in one run. Let the order come from `await`: collect the results, then print.

`myla interp` runs the tasks one at a time in a fixed order, which helps to find mistakes; `MYLA_SCHED=seed:7` tries another order that stays the same for that number.

A long computation without any `await` keeps its processor to itself. `await task.yield()` in its loop gives the others a turn.

## What Myla guarantees, and what it doesn't

| Problem | In Myla |
| --- | --- |
| Two tasks changing the same data at once | can't happen: values are copied, actors serve one call at a time |
| A task that outlives its function | can't happen |
| Two actors waiting for each other's calls | can't happen: an actor goes on serving while it waits |
| Checking, waiting, then acting on old facts | a warning within an actor; between several actors, your responsibility |
| Two calls of an actor changing one field by an awaited method | a warning; the later one wins: [[#awaiting-a-method-of-a-field]] |
| Tasks that all wait for each other on channels or notifiers | possible; the program ends with `every task waits for another one` |
| A fixed order of output | only what `await` fixes |

## Pitfalls

- **`let x = fetch(1)`**: `a call to the async function 'fetch' needs 'await'`.
- **`await f()?`** means `await (f()?)`: what follows a call binds first. The message is `'await' needs a call that may suspend`. Write `(await f())?`.
- **`await` in an ordinary function**: `'await' can only stand in an async function`. Make it `async`.
- **`c.count`** from outside an actor: `'count' belongs to the actor 'Counter': only its own methods reach it`. Write a method.
- **`async let a = f(x.next())`**, where `next` changes `x`: `an 'async let' can't change 'x': its child task works on a copy, so 'x' would stay as it is`. Call it on a line before: `let n = x.next()`. `async let a = x.next()` by itself is allowed: the child changes its own copy, and `x` stays as it is.
- **`await a` right after `async let a`** gives no speed-up. Start all children first, then await them.
- **Counting in a shared variable** from lambdas: `a lambda can't change 'n', a variable it captures`. Use an actor, or return values and add them up.
- **On WebAssembly**, all tasks share one processor.

## See also

[[Language/Standard-library/Task]], [[Language/Standard-library/Net]] and [[Language/Standard-library/Http]] for servers, [[Language/Methods-and-traits#async-methods]], [[Language/Statements#become]], [[Language/Targets]], the lesson [[Tutorial/Concurrency]].
