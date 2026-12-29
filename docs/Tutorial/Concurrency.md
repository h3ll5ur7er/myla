# Concurrency

Lesson 22 of the [[Tutorial]].

A program that loads ten web pages one after the other spends most of its time waiting. **Concurrency** means having several things under way at once: while one waits, another goes on, and on a computer with several processors they really run at the same time.

## Waiting without blocking

```myla
import std.task as task

async fun load(name: str) -> str {
    await task.sleep(50)          // as if it came from the network
    return f"content of {name}"
}

async fun main() {
    let page = await load("news")
    print(page)
}
// output:
// content of news
```

- `async fun` is a function that may have to wait.
- `await` calls it and waits for the result. While it waits, other tasks can run.
- Only an `async fun` can use `await`, so `main` is `async` too.

## Two things at once

`async let` starts a function and goes on without waiting. Such a running piece of work is a **task**:

```myla
import std.task as task
import std.time as time

async fun load(name: str) -> str {
    await task.sleep(100)
    return f"content of {name}"
}

async fun main() {
    let start = time.now_ms()
    async let news = load("news")
    async let weather = load("weather")
    print(await news)
    print(await weather)
    print(time.now_ms() - start < 190)
}
// output:
// content of news
// content of weather
// true
```

Both loads run at the same time, so together they take about 100 milliseconds, not 200. `await news` waits for the result of that task.

A function doesn't return before all the tasks it started have ended.

## Many at once

For a list of jobs, use `task.all`. It gives the results in the order of the jobs:

```myla
import std.task as task

async fun load(id: int) -> int {
    await task.sleep(10)
    return id * 100
}

async fun main() {
    var jobs: [async () -> int] = []
    for id in 1..4 {
        jobs.push(async () => await load(id))
    }
    for size in await task.all(jobs) { print(size) }
}
// output:
// 100
// 200
// 300
```

`async () => await load(id)` is a lambda that does the work when it is called.

## Sharing something: actors

A value passed to a task is copied, so two tasks can't disturb each other. When they must work on the same thing, put it in an **actor**. It looks like a struct, but it exists once, and it handles one call at a time:

```myla
actor Till {
    money: int,
}

impl Till {
    fun put(var self, amount: int) {
        self.money += amount
    }

    fun total(self) -> int {
        return self.money
    }
}

async fun sell(till: Till, times: int) {
    for i in 0..times { await till.put(1) }
}

async fun main() {
    let till = Till { money: 0 }
    async let a = sell(till, 500)
    async let b = sell(till, 500)
    await a
    await b
    print(await till.total())
}
// output:
// 1000
```

Calls from outside need `await`, because the actor may be busy. In many other languages, two tasks adding to one number sometimes lose an addition. Here that can't happen.

## One actor for several owners

In [[Tutorial/Values-of-different-types]], each copy of an `any Account` was an account of its own. An actor behind a trait is different: every copy reaches the same actor. So several parts of a program can share something without knowing what it is:

```myla
trait Desk {
    async fun put(self, amount: int)
    async fun total(self) -> int
}

actor RealDesk { money: int }

impl Desk for RealDesk {
    fun put(var self, amount: int) { self.money += amount }
    fun total(self) -> int { return self.money }
}

struct TrainingDesk {}                        // for practice: keeps nothing

impl Desk for TrainingDesk {
    fun put(self, amount: int) {}
    fun total(self) -> int { return 0 }
}

struct Seller { name: str, desk: any Desk }

async fun two_sales(desk: any Desk) -> int {
    let ann = Seller { name: "Ann", desk: desk }
    let bob = Seller { name: "Bob", desk: desk }
    await ann.desk.put(5)
    await bob.desk.put(7)
    return await desk.total()
}

async fun main() {
    print(await two_sales(RealDesk { money: 0 }))
    print(await two_sales(TrainingDesk {}))
}
// output:
// 12
// 0
```

- The trait's methods are `async`: whoever calls them has to await, because the desk may be an actor.
- The types write plain `fun`s, as their methods have nothing to wait for. One that had could write `async fun`.
- The actor's `put` says `var self` where the trait says `self`. Only an actor may do that: the actor changes, the seller's `desk` stays the same.

## Sending values: channels

A **channel** is a queue between tasks. One sends, another receives:

```myla
import std.task as task

async fun produce(out: task.Channel<int>) {
    for i in 1..4 {
        let _ = await out.send(i * i)
    }
    await out.close()
}

async fun main() {
    let numbers = task.channel<int>(2)
    async let producer = produce(numbers)
    while let Some(n) = await numbers.recv() {
        print(n)
    }
    await producer
}
// output:
// 1
// 4
// 9
```

`recv` gives `None` once the channel is closed and empty. The `2` is how many values may wait in the queue.

## Try it

Compute the sum of the numbers below 1,000,000 with four tasks, each taking a quarter, and add up their results. (Use `int64`: the sum is too big for an `int`.)

<details><summary>Solution</summary>

```myla
import std.task as task

async fun sum_range(start: int64, end: int64) -> int64 {
    var sum: int64 = 0
    for n in start..end { sum += n }
    return sum
}

async fun main() {
    let quarter: int64 = 250000
    var jobs: [async () -> int64] = []
    for i in 0..4 {
        let from_n = i as int64 * quarter
        jobs.push(async () => await sum_range(from_n, from_n + quarter))
    }
    var total: int64 = 0
    for part in await task.all(jobs) { total += part }
    print(total)
}
// output:
// 499999500000
```

</details>

## Common mistakes

- **Forgetting `await`**: `a call to the async function 'load' needs 'await'`.
- **`await` right after each `async let`**: then nothing overlaps. Start all, then await.
- **Relying on the order of output**: tasks that run at once can print in any order. Collect the results and print them at the end.
- **Reading an actor's field from outside**: `'money' belongs to the actor 'Till': only its own methods reach it`.
- **An actor for a trait with a plain method**: `an actor can't implement 'Desk': its method 'total' isn't async, and a call into an actor is awaited`. Write `async fun total` in the trait.

## Summary

- `async fun` can wait, `await` waits for a result.
- `async let` starts a task beside the others; `task.all` starts many.
- Values are copied between tasks; an actor is what they can share; a channel passes values along.
- A trait with `async fun`s works for actors and structs alike, and every copy of an `any Desk` with an actor inside reaches that actor.

## Look it up

[[Language/Concurrency]], [[Language/Methods-and-traits#async-methods]], [[Language/Standard-library/Task]], [[Language/Standard-library/Http]].

You know the language now. The next two lessons are optional and put it to work: [[Tutorial/Building-a-user-interface]] and [[Tutorial/Translating-a-program]].
