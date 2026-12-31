---
id: MYLA-928
title: "Every worker maps about 24 MiB of address space as it starts, so a many-CPU machine under an address-space limit runs out before the program allocates"
type: bug
status: done
priority: low
labels: [runtime, memory, concurrency]
---
Found by the owner's timed run on a workstation of 24 CPUs (2026-11-19): `test_archive.ArchiveTest.test_decompression_bomb_natively` runs its program under `RLIMIT_AS` of 256 MiB and expects `error: output longer than max_output`; with 24 workers (one per CPU) it got `runtime error: out of memory` before the bomb began. CI's runners have 4 CPUs, so it passed there.

A program starts `workers_count()` workers (`MYLA_THREADS`, else the CPUs it may run on; [[lib/std/rt.my]]), and each maps its stack and a heap chunk as it starts, whether it ever allocates or not. An idle program (`async fun main() { await task.sleep(400) }`, x86-64, 2026-11-19):

| `MYLA_THREADS` | VmSize | VmRSS |
|---|---|---|
| 1 | 25,008 kB | 72 kB |
| 4 | 123,504 kB | 104 kB |
| 16 | 501,104 kB | 244 kB |

At 4 workers `/proc/<pid>/maps` holds one 32 MiB, four 16 MiB (`CHUNK`) and three 8 MiB mappings: about 24 MiB per worker beyond the first. The bomb test passed with `MYLA_THREADS` up to 12 and failed from 16. Resident memory stays small, so only a limit on address space shows it: `ulimit -v`, `RLIMIT_AS`, a container or job object limited by commit (Windows commits what it maps, [[MYLA-717]]).

The test now pins its program to 4 workers (`MYLA_THREADS=4`), as it is about `max_output`, not about workers.

- [x] A worker's heap chunk mapped on its first allocation, not as it starts (and its stack smaller, or grown as it is used, where the platform allows)
- [ ] Or workers started as tasks need them, up to `workers_count()`
- [ ] A test: an idle program with `MYLA_THREADS=64` under `RLIMIT_AS` of 256 MiB runs

## State (2026-12-02, lane T of round 8)

- **The heap chunk** was already mapped on a worker's first allocation (std.rt's allocator, D106 (B)); idle workers mapped one because they allocated on their idle path. gdb (`break map_memory`, 4 workers, an idle program) found two causes: `timers_fire_at` made its list of due frames at every look at the timers (fixed, `812e7d86`: no list when none is due), and std.platform's `clock_ns` takes its timespec from the heap ([[MYLA-887]]: the thread's own words, whose runtime variable needs a `Stage:` commit; its compiler's side is `766c2a77`, the use is written on [[MYLA-887]]). Each fix alone changes nothing (the other still allocates); with both applied locally, an idle program maps one chunk (the main thread's) instead of one a worker: 16 workers 451,952 → 271,728 kB of VmSize, 32 workers 960,880 → 551,280 kB.
- **The rest** is each worker's 8 MiB stack and 8 MiB ring of ready frames, reserved at the start for every worker: 32 × 16 MiB = 512 MiB, so the test below can't pass by these fixes. A ring can't simply be smaller (full is out of memory). Filed as [[MYLA-1030]]: workers started as tasks need them, or rings that grow.
- [x] A worker's heap chunk mapped on its first allocation, not as it starts: so it was; an idle worker no longer allocates (with [[MYLA-887]]'s step 3)
- Open: the second box and the test, in [[MYLA-1030]]

## Evidence

**Board audit, 2026-12-03:** moved from `in-progress` to `review`. Lane T fixed the heap-chunk half (idle workers no longer allocate, with MYLA-887) and filed the rest explicitly as MYLA-1030 ("Open: the second box and the test, in MYLA-1030"). Remainder split: MYLA-1030.

Reviewed 2026-12-31 (D975): Idle program: 16 workers 271,732 kB VmSize (501,104 before), 64 workers under 256 MiB still "out of memory"; boxes 2 and 3 are MYLA-1030's (backlog). That an idle worker maps no chunk is held by `test_an_idle_worker_maps_no_heap_chunk` ([[MYLA-2592]]).
