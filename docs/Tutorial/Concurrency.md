# Concurrency

Chapter 11 of the [[Tutorial]].

## Tasks

```myla
import std.task as task

async fun slow_square(n: int) -> int {
    await task.sleep(10)
    return n * n
}

async fun main() {
    async let a = slow_square(3)
    async let b = slow_square(4)
    let total = await a + await b
    print(total)
}
// output:
// 25
```

- An `async fun` can wait without blocking the others; calling one needs `await`, and only async code can await. `async fun main()` is an entry point too.
- `async let x = f()` starts a child task; `await x` takes its result. A function waits for the children it started before it returns.
- Native programs run tasks in parallel on all CPUs; the interpreter runs them one at a time. Both print the same for a program whose output doesn't depend on timing.

## Actors

```myla
import std.task as task

actor Account {
    balance: int,
}

impl Account {
    fun deposit(var self, amount: int) -> int {
        self.balance += amount
        return self.balance
    }
}

async fun pay_in(acc: Account, n: int) {
    for i in 0..n {
        let b = await acc.deposit(1)
    }
}

async fun main() {
    let acc = Account { balance: 0 }
    async let x = pay_in(acc, 100)
    async let y = pay_in(acc, 100)
    await x
    await y
    print(await acc.deposit(0))
}
// output:
// 200
```

Values cross between tasks as copies, so two tasks never share a mutable value. What they share is an actor: its state is changed only by its own methods, one call at a time, called from outside with `await`. No locks, no data races.

## Channels

```myla
import std.task as task

async fun produce(ch: task.Channel<int>) {
    for i in 1..4 {
        let sent = await ch.send(i * i)
    }
    await ch.close()
}

async fun main() {
    let ch: task.Channel<int> = task.channel(2)
    async let p = produce(ch)
    var sum = 0
    while let Some(v) = await ch.recv() {
        sum += v
    }
    await p
    print(sum)
}
// output:
// 14
```

A channel carries values from tasks to tasks; `recv` gives `None` once it is closed and drained. `std.task` also has `task.all`, `task.pool`, timeouts and cancellation ([[Language/Concurrency]]).

The last chapter, [[Tutorial/Building-a-user-interface]], puts tasks to work behind a window. From here: the language reference ([[Language]]), the standard library ([[Language/Standard-library]]), and the examples in `examples/`.
