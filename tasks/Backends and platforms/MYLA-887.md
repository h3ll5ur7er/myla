---
id: MYLA-887
title: "Linux: every worker maps a 16 MiB chunk of address space to read the clock"
type: bug
status: done
priority: low
labels: [platforms, linux, memory]
---
Found by [[MYLA-861]] (gdb on `test_windows.HELPER sleep 500`, `MYLA_THREADS=16`, natively, 2026-11-18 at `3add216`): std.platform's `clock_ns` (and `wall_ns`, `sleep_ns`) on x86-64 and aarch64 Linux takes its `timespec` from the heap (`__alloc(16)`), and every worker reads the clock while a timer waits (`exec_run`'s turn → `timers_fire`), so each maps a chunk of its own: 4 to 14 mappings of 16 MiB, 4 KB of each resident. Linux overcommits, so it costs address space and a page each, not commit; Windows' did the same until MYLA-861.

- [ ] The clock read into the thread's own words (as Windows' `__win_memory_info`), not a cell: an idle worker maps no chunk (in the one Linux module the Linux platform lane makes)

## State (2026-12-02, lane T of round 8): waiting for a `Stage:` commit

The thread's own words need a runtime variable, so D207's three steps:

1. **Done, `766c2a77`**: the compiler's side. `__clock_ts`, 16 bytes: in a program with tasks at offset 4800 of each thread's block (`tls_offset`, `TLS_SIZE` 4800 → 4816), else a symbol of its own, on every target (`selfhost/codegen.my`). Nothing uses it yet; `scripts/bootstrap.sh` reached the byte-identical fixed point.
2. **The coordinator's `Stage:` commit** (`scripts/update-seed.sh`), so that the seeds know `__clock_ts`.
3. **Then this patch** to `lib/std/platform.my` (Linux, x86-64 and aarch64): `clock_ns`, `wall_ns` and `sleep_ns` use `__rt_addr("__clock_ts")` in place of `__alloc(16)`/`__free`. Windows already uses its own words (`__win_memory_info`, MYLA-861); wasm32's clock uses `__wasi_*` blocks.

```diff
diff --git a/lib/std/platform.my b/lib/std/platform.my
index c1f638a8..9498597f 100644
--- a/lib/std/platform.my
+++ b/lib/std/platform.my
@@ -1901,35 +1901,33 @@ pub fun advise_huge_pages(p: int64, n: int64) {
 }
 
 // --- time ----------------------------------------------------------------------
+// The clocks are read into, and a sleep's time kept in, `__clock_ts`: with
+// tasks each thread's own (its block), not a cell of the heap, so a worker
+// that only reads the clock while timers wait maps no heap chunk (MYLA-887).
 
 // The monotonic clock, in nanoseconds since some fixed point in the past.
 pub fun clock_ns() -> int64 {
-    let ts = __alloc(16)
+    let ts = __rt_addr("__clock_ts")
     sys(SYS_CLOCK_GETTIME, 1, ts, 0)  // CLOCK_MONOTONIC
-    let t = __load64(ts) * 1000000000 + __load64(ts + 8)
-    __free(ts)
-    return t
+    return __load64(ts) * 1000000000 + __load64(ts + 8)
 }
 
 // The wall clock, in nanoseconds since 1970-01-01T00:00:00Z (it follows
 // changes to the date, so it can go back).
 pub fun wall_ns() -> int64 {
-    let ts = __alloc(16)
+    let ts = __rt_addr("__clock_ts")
     sys(SYS_CLOCK_GETTIME, 0, ts, 0)  // CLOCK_REALTIME
-    let t = __load64(ts) * 1000000000 + __load64(ts + 8)
-    __free(ts)
-    return t
+    return __load64(ts) * 1000000000 + __load64(ts + 8)
 }
 
 // The calling thread asleep for `n` nanoseconds (again after an
 // interruption, for what is left).
 pub fun sleep_ns(n: int64) {
-    let ts = __alloc(16)
+    let ts = __rt_addr("__clock_ts")
     __store64(ts, n / 1000000000)
     __store64(ts + 8, n % 1000000000)
     while sys(SYS_NANOSLEEP, ts, ts, 0) == -INTERRUPTED {
     }
-    __free(ts)
 }
 
 // --- the poller (D124) -----------------------------------------------------------
```

Measured with the patch applied locally (tools from step 1, `--stdlib lib`), an idle program (`async fun main() { await task.sleep(400) }`), with [[MYLA-928]]'s `timers_fire_at` fix (`812e7d86`, committed: it made a list at every look at the timers):

| `MYLA_THREADS` | VmSize before | after both | 16 MiB chunks before | after |
|---|---|---|---|---|
| 4 | 123,504 kB | 90,736 kB | 4 | 2 (the main thread's, and the sleeper's worker) |
| 16 | 451,952 kB | 271,728 kB | 12 to 16 | 1 |
| 32 | 960,880 kB | 551,280 kB | 27 | 2 |

Each needs the other: with the `timers_fire_at` fix alone, 16 workers still mapped 16 chunks (the clock's cell), and with the clock alone 16 (the list). gdb (`break map_memory` on 4 workers) shows no worker mapping a chunk with both; the remaining maps are the poller's buffer ([[MYLA-531]], on the main thread at `sched_init`) and the task's frame.

To add with step 3: a burn test that runs the idle program on 16 workers and counts its 16 MiB mappings (at most 2), next to [[MYLA-928]]'s.

- [ ] Step 3 after the stage, with the test

## Staged and applied (2026-12-02, the coordinator)

- The `Stage:` commit (`scripts/update-seed.sh` on the round's merged tree; all three seeds are the current compiler by `scripts/check-seed.sh`), then the patch above applied to `lib/std/platform.my` (its hunk at an offset of 30 lines after lane W's socket changes).
- The fixed point holds; `task.sleep(120)` takes its time under `myla run`, natively and on 16 workers; `test_platform_interface`, `test_time` and `test_reactor_scaling` pass.
- Not done here: the test the task describes for a worker's mapped address space (it belongs with [[MYLA-928]] and [[MYLA-1030]], whose 256 MiB bound can't pass yet).

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
