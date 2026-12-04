---
id: MYLA-531
title: "The poller takes at most four events a wait"
type: improvement
status: done
priority: low
labels: [runtime, concurrency, net, round-5]
---
Found by [[MYLA-518]] (lane R of the second follow-up batch). `std.platform`'s `poller_wait` (x86-64 and aarch64) gives `epoll_wait` room for four events (`__poll_buf + 48`, 12 or 16 bytes each, the buffer being 128 bytes), so a reactor with many descriptors ready at once (a server's parked connections, [[MYLA-468]], when many clients send at once) needs a wait, and a look at the poller, for each four. Each look is a system call and, from a busy worker, comes every 64 frames (`exec_run`'s glance), from an idle one every 512 turns of its spin.

```myla fragment
// lib/std/platform.my
let n = __syscall5(SYS_EPOLL_WAIT, p & LOW32, events, 4, timeout_ms, 0)
```

- [x] A buffer for 64 or more events (the poller's own, from `poller_new`, so no runtime variable changes), `poller_event` and `poller_event_ready` reading it
- [x] A measurement: many connections ready at once (lane D's four async clients against a server, or 64 clients each sending in a loop), requests a second before and after

## Evidence (2026-12-02, lane T of round 8)

- `lib/std/platform.my` (Linux, x86-64 and aarch64): `poller_new` allocates a cell for `POLL_EVENTS` (64) events once and keeps its address in the first word of `__poll_buf` (unused until now), so no runtime variable changes and the seed is untouched; `poller_wait` gives `epoll_pwait` room for 64, and `poller_event`/`poller_event_ready` read that cell. Windows already takes the whole backlog (MYLA-753); wasm32's `poll_oneoff` poller has its own buffer.
- Test first: `PollerTakesMany` in `tests/burn/test_reactor_scaling.py` appends a case to a copy of the module (it reads raw memory, which the interpreter doesn't, and the module's own cases must agree on both runners): 40 pipes with a byte each and the wake-up, one `poller_wait(p, 0)`. With room for 4: `FAIL  poller_takes_many: runtime error: one wait: 4 events, 4 distinct`; with 64: `PASS`. Also under qemu for aarch64 (`--target aarch64-linux`): passed.
- Measurement: 64 connections, each echoing 400 round trips of 16 bytes (64 client tasks against 64 server tasks, `read_async`/`write_async`), under `strace -f -c`: on 1 worker 12,785 `epoll_pwait` calls before, 1,627 after (7.9 times fewer; `epoll_ctl` 51,137 either way, one re-arm per wake); on 4 workers 13,180 before, 8,722 after (each worker glances on its own). Round trips a second without strace: 155,000 to 236,000 before and 153,000 to 241,000 after on 1 worker, 119,000 to 213,000 either way on 4: the machine's 4 CPUs were shared with 13 other lanes (load 4), which hides any difference in throughput; the system calls are the measurable part.
- `tests.burn.test_reactor_scaling` (8 tests), `tests.burn.test_net` (21) pass; `myla test lib/std/platform.my --stdlib lib` 55/55 interpreted and `--native`.

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
