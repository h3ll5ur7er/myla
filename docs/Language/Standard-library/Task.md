# std.task

Run several async functions at once, wait, set time limits, and pass values between tasks. The basics, `async`, `await` and `async let`, are on [[Language/Concurrency]]; this module has the rest.

```myla
import std.task as task

async fun load(id: int) -> str {
    await task.sleep(10)
    return f"page {id}"
}

async fun main() {
    let pages = await task.pool(2, [1, 2, 3], async (id: int) => await load(id))
    print(pages.join(", "))

    let quick = await task.timeout(5000) { await load(9) }
    print(quick.unwrap_or("too slow"))
}
// output:
// page 1, page 2, page 3
// page 9
```

[TOC]

## Several at once

| Function | Does |
| --- | --- |
| `all(fs: [async () -> T]) -> [T]` | runs all functions at once; results in the order of the list |
| `pool(n: int, jobs: [J], f: async (J) -> R) -> [R]` | runs `f` for every job, at most `n` at a time; results in the order of the jobs |
| `first(fs: [async () -> T]) -> Option<(int, T)>` | runs all, gives the position and result of the first to finish, and asks the others to stop |
| `workers(n: int, jobs: Channel<J>, results: Channel<R>, f) -> int` | `n` workers that take jobs from one channel and send results to another as they finish, until `jobs` is closed; closes `results` and gives their number |

All are called with `await`.

## Time

| Function | Does |
| --- | --- |
| `sleep(ms: int)` | waits; other tasks go on |
| `timeout(ms: int, f: async () -> T) -> Option<T>` | `Some(result)`, or `None` when the time is up; the task is then cancelled and waited for |
| `yield()` | lets other tasks have a turn; use it in long computations |

The function for `timeout` can be a block after the call, as above.

## Cancelling

| Function | Does |
| --- | --- |
| `cancel(child)` | asks a child task, named by its `async let`, to stop |
| `cancelled() -> bool` | whether this task was asked to stop |

A cancelled task's sleeps and waits end at once; everything else goes on until the task looks at `cancelled()` and returns ([[Language/Concurrency#asking-a-task-to-stop]]).

## Channels

A channel is a queue between tasks. Senders put values in, receivers take them out, the oldest first; each value goes to one receiver.

```myla
import std.task as task

async fun produce(ch: task.Channel<int>) {
    for i in 1..4 { let _ = await ch.send(i * 10) }
    await ch.close()
}

async fun main() {
    let ch = task.channel<int>(2)
    async let p = produce(ch)
    var sum = 0
    while let Some(x) = await ch.recv() { sum += x }
    await p
    print(sum)
}
// output:
// 60
```

`channel<T>(cap)` holds at most `cap` values; a sender waits while it is full. With 0, each value is handed over directly. `unbounded<T>()` has no limit.

| Method, with `await` | Does |
| --- | --- |
| `send(x) -> Result<(), ChannelError>` | puts `x` in, waiting for room |
| `recv() -> Option<T>` | takes the next value, waiting for one; `None` when the channel is closed and empty, or the task was cancelled |
| `close()` | no more values; receivers still get what is left |
| `try_send(x)`, `try_recv()` | without waiting: `Err(Full)`, `Err(Empty)` |
| `send_timeout(x, ms)`, `recv_timeout(ms)` | give up with `Err(TimedOut)` |
| `len() -> int` | how many values it holds |

`ChannelError` is `Closed`, `Full`, `Empty`, `TimedOut` or `Cancelled`. A value whose `send` failed was not sent.

## Task groups

For tasks that start and stop while the program runs, such as one for each connection. `group` runs a function with a handle `g`; when that function returns, the group waits for its remaining tasks.

```myla
import std.task as task
from std.task import Group

async fun main() {
    let total = await task.group(async (g: Group<int>) => {
        for name in ["a", "bb", "ccc"] {
            let _ = await g.spawn(async () => name.len())
        }
        var sum = 0
        while let Some((id, n)) = await g.next() { sum += n }
        return sum
    })
    print(total)
}
// output:
// 6
```

| Method, with `await` | Does |
| --- | --- |
| `spawn(f: async () -> T) -> TaskId` | starts `f` |
| `next() -> Option<(TaskId, T)>` | the next result, as they finish; `None` when all are done |
| `cancel(id) -> bool` | asks one to stop; `false` if it had finished |
| `cancel_all()` | asks all to stop |
| `wait()` | waits for all, dropping the results |
| `len() -> int` | how many run or wait |

`group_with(options, f)` takes options: `task.group_options().limit(n)` lets at most `n` run at once, `.discard()` drops the results. (`GroupOptions` is their type.) A `TaskId` can be a map key, to find a task again by what it does.

## Notifiers

A notifier lets one task sleep until another wakes it. Channels are simpler; use a notifier to build something of your own, usually inside an actor.

| Function or method | Does |
| --- | --- |
| `notifier() -> Notifier` | a new one; copies are the same notifier |
| `n.wait() -> bool` (with `await`) | sleeps until woken; `false` when cancelled or closed |
| `n.wait_timeout(ms) -> bool` (with `await`) | the same, `false` when the time is up |
| `n.notify_one()` | wakes the longest waiting task; if none waits, the next `wait` ends at once |
| `n.notify_all()` | wakes all that wait now |
| `n.listen() -> Listener` | remembers this moment: `l.wait()` also ends when `notify_all` came since then; `l.notified()` asks without waiting |
| `n.close()` | ends all waits; close a notifier when you no longer need it |

After waking, look at your condition again, in a loop: another task may have been faster. Using `notify_one` after `close` is the runtime error `use of a closed notifier`.

## Pitfalls

- **`let ch = task.channel(4)`** doesn't say of what: `task.channel<int>(4)`.
- **`let _ =` before `await ch.send(x)`**: the result says whether the channel was closed. Without it, the checker warns.
- **A receiver that waits for ever**: somebody must `close()` the channel.
- **`await a` before `async let b`** runs one after the other. Start all, then await.
- **`timeout` waits for the task to end.** A computation that never looks at `cancelled()` runs on.
- **`every task waits for another one`**: all tasks wait for channels or notifiers that nobody serves.

## See also

[[Language/Concurrency]], [[Language/Standard-library/Net]], [[Language/Standard-library/Time]], the lesson [[Tutorial/Concurrency]].
