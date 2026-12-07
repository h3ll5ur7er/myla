---
id: MYLA-504
title: "A program importing std.process is built with the task runtime, for a test function of std.process"
type: improvement
status: backlog
priority: low
labels: [codegen, concurrency, check-time, round-5]
---
Found by [[MYLA-432]] (P18). A native build gets the executor and its frames (`CodeGen.frames`, D90) when `Checker.task_line` is set: an `async let` in any body checked. Before MYLA-413 every body of every loaded module was checked, so a program that imports `std.process` (or `std.task`, `std.http`) became a program with tasks because of one of their bare `#test` functions (`input_written_while_output_read` in std.process has two `async let`s), which no program ever runs: an imported module's test functions are never the program's.

```myla fragment
from std.process import exit

fun main() {
    print(1)
}
```

Built natively: 37,584 bytes with `__sched_init` and the workers; the same program without the import, 18,768 bytes. `examples/stdio`, `args`, `readfile` and `subprocess` are built so.

Today's sizes (2026-11-13, [[MYLA-554]]: `build/myla build` of the program above and of the same program without its import, x86-64, `nm` for `__sched_init`): 43,008 against 18,992 bytes with the library of `lib/` (`--stdlib lib`), 42,952 against 18,936 with the library the tools carry, still behind `lib/` until round 6's seed; the review of 12 November measured 42,544 against 18,720. The four examples, each with `__sched_init`: `stdio` 43,704, `args` 43,448, `readfile` 48,752, `subprocess` 78,288 bytes.

MYLA-432 kept the code byte-identical when the bodies became lazy: the loader still finds an `async let` in any body it left unread (`LazyTable.task_line`) and the build has tasks as before. The fix is to count only the bodies the checker read: drop `LazyTable.task_line` and `LazyBodies.task_line`, so that `task_line` is the checker's alone (an `async let` reached from `main`, or in a function the program calls). The four examples then shrink by half and start no workers.

- [ ] Decide whether a library's unreached `async let` should make a program one with tasks (recommended: no)
- [ ] If not, drop `LazyTable.task_line` and pin the four examples' binaries without the executor in a burn test

## The owner's decision (2026-11-11)

Kept as it is for now: a program that imports std.process (or std.task, std.http) is still built with the task runtime, so generated code doesn't change. Dropping it is a possible future optimisation (a minimal program importing std.process: 37,584 → 18,768 bytes when the task was filed, 43,008 → 18,992 on 2026-11-13), to be taken up with the other binary-size work.

## Tried in round 8 (2026-12-02, lane T): not done, the owner's decision stands

Dropping the loader's count alone (`LazyTable.task_line` → 0 in `selfhost/loader.my`, tools rebuilt, fixed point reached) shrinks the program above from 49,120 to 24,984 bytes with no `__sched_init`, and an actor program without `std.task` was already built without the executor (24,512 bytes). But it breaks programs whose only way into the task runtime is a std function using a primitive that needs frames without an `async let` of its own:

- `async fun main() { await task.sleep(1) }`: `internal error: std$task$sleep can't be lowered to the IR: a call through a value of that type`;
- a channel's `send`/`recv` and a notifier's `wait_timeout` in an `async fun main` without `async let`: the link fails (`undefined reference to __worker_id`, `__wq`, `__exec_sched`, … from `std$rt$exec_push`).

Today these programs work only because std.task's own unread test functions hold `async let`s, which is this task's very mechanism. So the change needs a second half: the checker setting `task_line` (or a flag of its own) when a body it reads uses a frames-only primitive (`__sleep`, `__yield`, `__park`, `__waiter`, `__cancel_after`, the reactor's waits, …) or awaits an actor's async method, so that a program reaching one gets the executor without any `async let`. That is `selfhost/checker.my`'s (lane C's file this round) and changes generated code, which the owner chose to keep as it is for now (above, 2026-11-11). Left in `backlog` for the binary-size work; the experiment was reverted.
