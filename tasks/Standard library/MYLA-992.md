---
id: MYLA-992
title: "std.task: a task group that tasks are added to while it runs"
type: feature
status: done
priority: medium
labels: [stdlib, concurrency, runtime, gui]
---
Found by [[Project/GUI-plan/Concurrency]]: children are `async let` (one name, fixed in the source), `task.all` and `task.pool` (a list known up front) or `task.workers` (a fixed number of slots). A UI, and a server, start and cancel tasks one by one for as long as they live.

- **Owns:** `lib/std/task.my`, `docs/Language/Standard-library/Task.md`, [[Language/Concurrency]]; `lib/std/rt.my` and the compiler only if the proposal below needs them
- **Package:** T of round 8

- [x] A proposal in this task first, with what the runtime already allows: `task.group<T>()` giving a handle; `g.spawn(f: async () -> T) -> TaskId`; `g.cancel(id)`, `g.cancel_all()`; `await g.next() -> Option<(TaskId, T)>` (results as they finish); `await g.wait()`; the group's scope waits for its tasks as every scope does (structured, D89), cancelling is cooperative (D96), a failure ends the program (D97)
- [x] Built in Myla over what exists if it can be (a supervisor task with `task.workers`' machinery and notifiers; the limit on running tasks an option, not a need); a runtime primitive for spawning only if measurements or the semantics demand it, then with a `Stage:` commit (D207)
- [x] Keyed jobs on top, as an example: "the latest wins" and a debounce
- [x] The stress programs of [[Development/Concurrency-stress-tests]] get a group case; both runners, 1, 4 and 16 workers
- [x] `Task.md`

## Proposal (2026-12-02, lane T of round 8)

### The surface

```myla fragment
import std.task as task

let n = await task.group(async (g: task.Group<int>) => {
    let a = await g.spawn(async () => await work(1))     // a task.TaskId
    let b = await g.spawn(async () => await work(2))
    let gone = await g.cancel(b)                         // asked to stop (D96): true while it hadn't finished
    var total = 0
    while let Some((id, v)) = await g.next() {           // results as they finish
        total += v
    }
    return total
})
```

| Function or method | What it does |
| --- | --- |
| `group<T, R>(body: async (Group<T>) -> R) -> R` (async) | Runs `body` with a new group, and when `body` returns, waits for every task still in the group (not cancelling them), then gives `body`'s result. Results nobody took are dropped |
| `group_with<T, R>(o: GroupOptions, body) -> R` (async) | The same with options: `group_options().limit(n)` (at most `n` tasks run at once, the others wait their turn in the order spawned), `.discard()` (results aren't kept: for a group that lives long and spawns `()` jobs) |
| `g.spawn(f: async () -> T) -> TaskId` (async) | Starts `f` as a task of the group and gives its id at once (it doesn't wait for `f`). The group's tasks may spawn until none runs or waits, also after `body` returned |
| `g.cancel(id) -> bool` (async) | Asks that task to stop (D96: its `task.cancelled()` turns true, its sleeps and waits end); false when it had already finished (or never was). A task not started yet (under a `limit`) starts cancelled. It still runs to its end and its result still comes out of `next` |
| `g.cancel_all()` (async) | `cancel` of every task in the group now; tasks spawned later aren't |
| `g.next() -> Option<(TaskId, T)>` (async) | The next result as tasks finish, waiting while some still run; `None` when none runs, none waits and every result was taken |
| `g.wait()` (async) | Waits until no task of the group runs or waits, dropping the results not taken |
| `g.len() -> int` (async) | Tasks running or waiting to start now |

`TaskId` is `Eq`, `Hash` and `Format`, so it keys a map: keyed jobs ("the latest wins", a debounce) are a map from key to `TaskId` in the program, written on top of this (an example in `Task.md`).

**Why a body and not a bare handle.** `task.group<T>()` giving a handle that outlives its statement would need either a task that nobody waits for (against D89: no task outlives its scope) or the program to start and stop a supervisor by hand (`async let s = g.run()`, `g.close()`), which a program forgets, and then its scope waits for ever. Swift's `withTaskGroup` has the same shape for the same reason. The handle `g` is still a value: it can be passed to tasks of the body, kept in a struct or an actor, and every copy reaches the same group. Spawning on a group whose body has returned is the runtime error `spawn on a task group that has ended`.

### Built from what exists, no primitive

Nothing in the runtime needs to change: the tasks of a group are `async let` children of a supervisor tree inside `group`, so they are structured (D89), they see a cancel of the task that runs `group` (D96) and a failure ends the program (D97).

- **An actor** (`Crew<T>`) holds the group's state: the tasks waiting to start, the running ones (their slot, whether a cancel was asked), the results, the slots idle. Every step is one call of it.
- **Slots**: a slot is a task that takes a job, runs it as its own `async let`, and parks on its own notifier while it runs. A `cancel(id)` marks the job in the actor and wakes its slot, which calls `task.cancel` on the job's `async let`: only a function can cancel its own children, so the slot is that function. The job's wrapper hands its result to the actor and wakes the slot too. An idle slot parks on the same notifier until a `spawn` wakes it.
- **A grower** starts slots when a spawned job finds none free: in batches of 1, 2, 4, … (each batch a halving tree of `async let`s, as `all` builds), so the tasks nest O(log n) deep for n slots, which keeps `task.cancelled()` (a walk up the parents) cheap. Slots stay until the group ends: a group holds as many slots as tasks ever ran in it at once (at most twice that, from the doubling), not one per task it ran.
- **Results** wait in the actor; `next` takes a `listen()` of the actor's notifier before it looks, so a finish between the look and the wait isn't missed.
- **A cancelled group** (its task asked to stop from above): every wait gives `false` at once (D96), so nothing parks any more. Slots run what is waiting and then leave, the grower leaves, `spawn` runs its function in the spawning task itself (it sees `cancelled()` and should end soon), and `next` and `wait` look again with `task.yield()` between looks.

Cost per task: four or five actor calls (spawn, take, finish, the slot's look after the wake), a notifier wake, and the job's `async let`; measured below.

### Proposed decision

| # | Decision |
| --- | --- |
| D326 (proposed) | `std.task`'s task group: `task.group(body)` runs `body` with a handle `Group<T>` that spawns (`spawn`), cancels (`cancel`, `cancel_all`) and collects (`next`, `wait`) tasks while it runs; the group ends when `body` returns and waits for its tasks then (structured, D89). Written in Myla over an actor, notifiers and `async let`, no new primitive. A cancel is D96's request; a task cancelled still gives its result. Options: a limit on tasks running at once, and dropping the results |

## Evidence (2026-12-02, lane T)

Built as proposed, all in `lib/std/task.my` (section "task groups"): `TaskId`, `GroupOptions` (`group_options()`, `.limit(n)`, `.discard()`), `Group<T>` (`spawn`, `cancel`, `cancel_all`, `next`, `wait`, `len`), `group`, `group_with`, and privately the actor `Crew<T>`, the grower, the slots. No primitive, no compiler or runtime change, so no `Stage:` commit.

- **Tests first.** Nine bare `#test` functions in `task.my` (`group_results_as_they_finish`, `group_spawns_while_it_runs`, `group_spawns_after_its_body`, `group_cancels_one`, `group_cancel_all`, `group_limit`, `group_discard_and_wait`, `group_cancelled_from_above`, `group_spawn_after_its_end` expecting the panic) and `TaskId.format`'s case: before, 11 type errors (`unknown name 'group'`, …); after, `myla test lib/std/task.my --stdlib lib` 48/48 passed; `--native` 48/48 with `MYLA_THREADS` 1, 4 and 16; `--only group` five times on each of 1, 4, 16 workers: 15 of 15 passed; `--target aarch64-linux` (qemu) and `--target wasm32-wasi` (node) 9/9.
- **A race the native runs found**: the first version ended the group when `body` returned, so a task of the group still spawning got `spawn on a task group that has ended` (4 of 15 runs of t35 on several workers). The group now ends when `body` has returned *and* no task runs or waits; `group_spawns_after_its_body` fails with the old rule (`FAIL … spawn on a task group that has ended`, interpreted) and passes with the new.
- **Stress program** `tests/burn/concurrency_stress/t35_task_group.my`, registered in `test_concurrency_stress.py`: 2,000 tasks spawned in bursts while `next` takes results (each once, with its id); every third of 600 cancelled as spawned (each cancel that said true reached a sleeper that saw it, nothing slept its 20 s); 8 tasks spawning 50 each through copies of the handle beside the body's 100 (the end waits for all 500); a limit of 4 kept over 300 tasks; the group's own task cancelled with 500 sleepers and 10 spawned later (all cancelled, at once); "the latest wins" by key. Same output interpreted (default, `fifo`, `seed:1..3`), natively 75 of 75 runs over 1, 2, 4, 8, 16 workers, `MYLA_THREADS=1` in the four orders, and aarch64 under qemu on 1 and 4 workers.
- **Cost** (x86-64, the machine's 4 CPUs shared with 13 other lanes): 100,000 tasks each yielding once, spawned one by one and collected with `next`: 92 to 190 ms on 1 worker, 158 to 490 ms on 4; `task.all` of the same 215 to 302 ms; peak RSS of the group alone 13 MB (slots are reused: as many as ran at once). No measurement asks for a primitive.
- **Docs**: `Task.md` has a "Task groups" section with a tested program (keyed jobs: "the latest wins" with a debounce, and a limit), the table and how it works; [[Language/Concurrency]] points to it. The skill's `reference/stdlib.md` doesn't list the group yet: the skill is lane B's this round, so the coordinator or B adds a line (`task.group(body)`, `Group<T>`: `spawn`, `cancel`, `cancel_all`, `next`, `wait`, `len`; `group_with(group_options().limit(n).discard(), body)`).

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
