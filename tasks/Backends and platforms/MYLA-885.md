---
id: MYLA-885
title: "The poller in Myla's terms: what MYLA-716 left"
type: improvement
status: done
priority: low
labels: [platforms, runtime, poller]
---
The box [[MYLA-716]] left open when it was signed off ([[Project/Review-2026-11-17]]); its other open box is [[MYLA-758]]. Under D209, the platform interface in Myla's terms; Windows' poller ([[MYLA-706]], D236) is built on the shape as it is, so nothing waits for this.

`poller_watch`, `poller_watch_socket` (`again`: armed once more, EPOLLONESHOT's shape), `poller_event(i)` and `poller_event_ready(i)` over a buffer of the last wait are epoll's form; wasm32 builds it on `poll_oneoff` (a legitimate implementation, not a translation: it stays), Windows will on IOCP ([[MYLA-706]]). A `POLLER` capability, and a wait that gives `(token, ready)` pairs, would let a target without one (and the interpreter) say so. `park` and `unpark_one` are futex's (`addr`, `seen`): wasm32's do nothing, as one worker needs; Windows' are `WaitOnAddress`/`WakeByAddressSingle`, the same shape, so they can stay.

- [x] A `POLLER` capability, so that a target without a poller, and the interpreter, can say so
- [x] A wait that gives `(token, ready)` pairs, in place of `poller_event(i)` and `poller_event_ready(i)` over a buffer of the last wait
- [x] The four platform modules and the interpreter's primitives changed together (`test_platform_interface`)

## Evidence (2026-12-02, lane T of round 8)

- **The interface**: every platform module (Linux's `platform.my` for x86-64 and aarch64, `platform_wasm.my`, `platform_windows.my`) has `pub const POLLER: bool` (true on all three: epoll, `poll_oneoff`, the completion port) and `pub fun poller_events(p: int64, timeout_ms: int64) -> [(int64, int64)]`: a wait giving the token of each descriptor ready and what for (1, 2, 3), the wake-up left out. `poller_wait`, `poller_event` and `poller_event_ready` are no longer `pub`: each module keeps them as its own helpers behind `poller_events` (so Windows' `POLLER_DRAINS` case in `test_windows.py`, appended to the module, still reads them), and above the platform nothing reads an epoll-shaped buffer by index. Only the shape changed: each module's wait is the same code as before.
- **std.rt**: `poll_events` takes the pairs (`for (tok, ready) in …`); `poller()` gives `-UNSUPPORTED` at once on a target whose `POLLER` is false (the timers are then kept by naps, as when the system gives no poller), and `no_poller` says `runtime error: this target has no poller to wait for input or output in` there rather than "too many open files".
- **The interpreter**: nothing to change. It uses no platform module and no poller (its scheduler waits for descriptors itself, `selfhost/interp.my`), so there is nothing for it to say: the capability is for a native target without one.
- `park`/`unpark_one` stay as they are (futex's shape, Windows' `WaitOnAddress`, wasm32's nothing), as the task says.
- **Test first**: `test_the_poller_in_myla_terms` in `tests/burn/test_platform_interface.py` (every module: `poller_events` with that type, no `pub` `poller_wait`/`poller_event`/`poller_event_ready`, `POLLER` true; std.rt reads the pairs and `os.POLLER`) failed before, passes after; the whole suite passes (9 tests, its programs built for every target), and under `scripts/test-target.py` for wasm32 (with `test_reactor_scaling`) and aarch64.
- `test_reactor_scaling` (8) and `test_net` (21) pass natively; under qemu-aarch64 one run of `BusyWorkers` gave 978 round trips against its threshold of 1,000 (load: 6 to 14 lanes on 4 CPUs); the same program built against the base commit's library and against this one, alternated under qemu, gave 4,014 to 4,863 and 4,244 to 4,871, the same. Stress t27 (child processes' pipes through the poller) natively 9 of 9 on 1, 4, 16 workers.
- **Windows**: checked and built (`--target x86_64-windows`, t27, which waits on pipes through the poller); not run here: CI's Windows runner runs `test_windows.py`.

## The wait makes no list (2026-12-02, lane T's second job, r8b/T2)

`poller_events(p, ms)` returned a fresh `[(int64, int64)]` on every wait, glances included: an allocation and its growth (`list_grow`) on every wait, the one thing this round added to a round trip's memory traffic. Now `poller_events(p, ms) -> int64` gives how many events the wait found, and `poller_ready(i) -> (int64, int64)` the token (0 for the wake-up, which wakes no frame) and readiness of event `i`, read from the poller's own buffer before the next wait. Each module's `poller_ready` is its existing private `poller_event` and `poller_event_ready` together, so Windows and wasm32 change by a function of two lines. std.rt's `poll_events(n)` reads the pairs.

Measured on the reactor test's round trips (1 worker; instructions on aarch64 under qemu counted between two marker calls around 200 round trips; allocations by a counter in a scratch copy of std.rt's `alloc_tasks`):

| per round trip | alone before | alone after | beside 50,000 waiting frames before | after |
|---|---|---|---|---|
| aarch64 instructions | 23,338 | 20,672 | 23,544 | 21,078 |
| allocations, aarch64 (qemu) | 34.5 | 28.6 | 34.9 | 28.8 |
| allocations, x86-64 | 32.0 | 28.0 | 32.0 | 28.0 |

[[MYLA-531]]'s gain is intact. Its benchmark (64 connections echoing, 1 worker), pinned to one CPU beside a busy loop: 12,785 `epoll_pwait` calls with the base commit's library, 1,218 now. Unloaded, each wait finds one or two descriptors ready and the buffer's size doesn't show: about 13,000 calls with any library. Passed: `test_platform_interface` (its parser now reads a tuple result), `test_reactor_scaling`, `test_net`, `test_http`, `test_concurrency_stress` (natively on 1, 4 and 16 workers), `test_aarch64`, `test_wasm`, and `scripts/test-target.py` for aarch64-linux and wasm32-wasi with `test_reactor_scaling` and `test_platform_interface`. Windows: checked and cross-built only (t27 and the benchmark), not run.

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
