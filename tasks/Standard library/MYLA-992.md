---
id: MYLA-992
title: "std.task: a task group that tasks are added to while it runs"
type: feature
status: todo
priority: medium
labels: [stdlib, concurrency, runtime, gui]
---
Found by [[Project/GUI-plan/Concurrency]]: children are `async let` (one name, fixed in the source), `task.all` and `task.pool` (a list known up front) or `task.workers` (a fixed number of slots). A UI, and a server, start and cancel tasks one by one for as long as they live.

- **Owns:** `lib/std/task.my`, `docs/Language/Standard-library/Task.md`, [[Language/Concurrency]]; `lib/std/rt.my` and the compiler only if the proposal below needs them
- **Package:** T of round 8

- [ ] A proposal in this task first, with what the runtime already allows: `task.group<T>()` giving a handle; `g.spawn(f: async () -> T) -> TaskId`; `g.cancel(id)`, `g.cancel_all()`; `await g.next() -> Option<(TaskId, T)>` (results as they finish); `await g.wait()`; the group's scope waits for its tasks as every scope does (structured, D89), cancelling is cooperative (D96), a failure ends the program (D97)
- [ ] Built in Myla over what exists if it can be (a supervisor task with `task.workers`' machinery and notifiers; the limit on running tasks an option, not a need); a runtime primitive for spawning only if measurements or the semantics demand it, then with a `Stage:` commit (D207)
- [ ] Keyed jobs on top, as an example: "the latest wins" and a debounce
- [ ] The stress programs of [[Development/Concurrency-stress-tests]] get a group case; both runners, 1, 4 and 16 workers
- [ ] `Task.md`
