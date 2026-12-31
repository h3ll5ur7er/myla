# Benchmarks

How far Myla's native code is from C, and where the time goes ([[MYLA-242]]). This is the first input for de-risking D117: Myla gets backends of its own, not LLVM ([[MYLA-160]]).

No factor is fixed in advance: the numbers inform the owner's decision. The bar is that Myla programs clearly *feel* faster than Python, though Python isn't measured.

[TOC]

## Running them

    python3 benchmarks/run.py [name ...] [--runs N] [--no-callgrind] [--json FILE] [--compare FILE]

It needs gcc, and ideally clang and valgrind. Each benchmark is a directory under `benchmarks/`:
- `<name>.my`: the program, written as a user would write it;
- `<name>.c`: idiomatic C;
- `<name>_myla.c`: C with Myla's semantics;
- `bench.json`: `size` for the timing, `profile_size` for callgrind, `test_size` for the test.

`tests/burn/test_benchmarks.py` runs every version at `test_size` and requires the same output, so the set can't drift into measuring wrong programs.

### Other targets

`run.py` measures the machine it runs on, x86-64 or aarch64. `--target wasm32-wasi` builds each version for wasm and runs it under Node through `tools/wasm/run.mjs` ([[MYLA-270]]): Myla's, and C by clang with the wasm features Myla uses, idiomatic, with Myla's semantics, and that at `-O0`. For the C versions clang needs a libc for WASI, on Ubuntu `wasi-libc` and `libclang-rt-18-dev-wasm32` (`WASI_SYSROOT` names another place than `/usr`); without one they are left out. What reads otherwise there:

- the time includes Node's start and the module's compilation; the head of the output says how long a program that does nothing takes;
- the peak memory is the program's linear memory, not Node's;
- there are no instruction counts. For aarch64 without the hardware, `benchmarks/qemu_count.py` counts them.

**Times on hardware** come from CI's `Benchmarks` workflow, started by hand (Actions, Benchmarks, "Run workflow"; it takes names and a number of runs). It measures x86-64 (`ubuntu-24.04`) and aarch64 (`ubuntu-24.04-arm`), both natively and on wasm32 under Node. The tables are on the run's page and the JSON files in its artifacts. A runner's processor varies from run to run, so compare versions within one table, not between runs; the head names the processor.

## Method

- **Same algorithm on both sides, written plainly.** No hand-tuned C, single-threaded. The compiler isn't tuned for the benchmarks before they are measured.
- **Five versions of each program:**

  | Version | What the comparison with Myla shows |
  |---|---|
  | Myla, `build/myla build` | |
  | Idiomatic C, gcc `-O2` | The total gap |
  | C with Myla's semantics, gcc `-O2` | What code generation and the runtime cost |
  | The same, clang `-O2` | What LLVM's optimizer would win back on the same semantics |
  | The same, gcc `-O0` | A baseline: an unoptimizing compiler |

- **"C with Myla's semantics"** (`benchmarks/myla_rt.h`) does the work Myla's semantics require, as a good implementation would:
  - a reference count where a value is shared or dropped;
  - a bounds check on every index;
  - a copy before writing to a list someone else also holds (copy-on-write);
  - wrapping `int32` arithmetic (all C is compiled with `-fwrapv`);
  - a trap on division by zero.

  It uses `malloc`, not Myla's allocator.
- **Measured:**
  - wall, user and system time (the median of several runs);
  - page faults, peak memory and binary size;
  - the instructions valgrind's callgrind counts, at a smaller size: exact, so the noisy machine doesn't matter;
  - for the Myla version, the functions those instructions go to. Myla's labels have no symbol type, so `run.py` names valgrind's addresses with `nm`; it builds with `--symbols`, as a plain build has no names ([[MYLA-1738]]), and so the binary size it gives counts them, as the C programs' do.
- **Time and instructions disagree on purpose.** A microcoded instruction (`rep movsq`), a cache miss or a page fault takes much longer than its count says, so both are needed.

## Results (2026-11-03)

All twelve programs, after [[MYLA-246]], at `9a17dc1`, on the development container (4 cores of an Intel Xeon at 2.3 GHz). Times are the median of 5 runs; instructions are at each program's smaller `profile_size`.

**This is the baseline** for the optimisations that follow, saved as `benchmarks/results/2026-11-03-baseline.json`. `run.py --compare benchmarks/results/2026-11-03-baseline.json` shows each Myla program's change against it. Timings only compare on the same kind of machine; the file records which.

| Benchmark (size) | Myla | C, gcc `-O2` | C + semantics, gcc `-O2` | Same, clang `-O2` | Same, gcc `-O0` | Myla's instructions ÷ C + semantics (gcc) | Myla's peak memory |
|---|---:|---:|---:|---:|---:|---:|---:|
| fib (36) | 98 ms | 20 ms | 20 ms | 40 ms | 98 ms | 1.86× | 14 MB (1.0×) |
| ackermann (11) | 498 ms | 54 ms | 55 ms | 111 ms | 496 ms | 3.34× | 14 MB (1.0×) |
| mandelbrot (3,000) | 903 ms | 231 ms | 225 ms | 235 ms | 517 ms | 4.27× | 14 MB (1.0×) |
| n body (1,000,000) | 1,326 ms | 311 ms | 318 ms | 328 ms | 957 ms | 5.93× | 14 MB (1.0×) |
| sieve (40,000,000) | 1,378 ms | 258 ms | 279 ms | 284 ms | 609 ms | 2.09× | 817 MB (20.6×) |
| fannkuch (10) | 386 ms | 191 ms | 267 ms | 259 ms | 744 ms | 1.38× | 14 MB (1.0×) |
| game of life (1,000) | 861 ms | 230 ms | 297 ms | 314 ms | 1,218 ms | 1.90× | 23 MB (1.6×) |
| quicksort (1,000,000) | 324 ms | 170 ms | 230 ms | 182 ms | 428 ms | 1.69× | 87 MB (5.2×) |
| binary trees (18) | 2,041 ms | 1,029 ms | 1,006 ms | 1,092 ms | 1,573 ms | 1.00× | 80 MB (2.4×) |
| closures (4,000,000) | 806 ms | 281 ms | 248 ms | 325 ms | 528 ms | 2.96× | 124 MB (2.6×) |
| word freq (5,000,000) | 952 ms | 137 ms | 320 ms | 268 ms | 434 ms | 1.37× | 50 MB (1.4×) |
| string build (2,000,000) | 528 ms | 190 ms | 340 ms | 321 ms | 389 ms | 0.39× | 57 MB (1.5×) |

### Summary

- **Myla against C with Myla's semantics at gcc `-O2`:** 1.4× to 9× the time, about **3×** on the geometric mean. The closest are quicksort (1.4×), fannkuch (1.4×) and string building (1.6×); the furthest are Ackermann (9×), fib and the sieve (5×).
- **Against an unoptimizing compiler (gcc `-O0`):** about 1.2× on the geometric mean. Myla is ahead on fannkuch, Game of Life and quicksort, level on fib and Ackermann, behind on floats, the sieve's memory and the string programs.
- **LLVM isn't ahead of gcc on Myla's semantics.** clang `-O2` takes 1.13× gcc `-O2`'s time on the geometric mean: faster on quicksort and word frequency, half as fast on fib and Ackermann. Whatever the gap is, an optimizer of gcc's class closes it, and a better one isn't needed.
- **Against Python** (not measured, as agreed): CPython usually takes tens of times C's time on loops like these. Myla, at 1.4–9×, clearly feels faster.

### Where the gap is, and what closes it

Every large gap has a cause the profiles and the assembly show, and each has a task of its own. None of them needs LLVM.

| Cause | Where it shows | Task |
|---|---|---|
| Small values copied with `rep movsq` | Binary trees 5.9 → 2.0 s, the self-compile about 20 % faster | [[MYLA-246]] (fixed) |
| Float values in general-purpose registers: five instructions and two register-file crossings per operation | mandelbrot 4.3×, n-body 5.9× C's instructions | [[MYLA-249]] |
| 8 bytes per list element | Peak memory: sieve 21×, quicksort 5×, closures 2.6×; page faults (0.4–2.8 s of system time in the sieve) | [[MYLA-247]] |
| Arguments on the stack, moved through memory by tail calls | fib 5×, Ackermann 9× the time | [[MYLA-250]] |
| Checks and widening repeated in loops: list reloaded, copy-on-write and bounds checks per write, `movslq` after each operation | sieve 2.1×, Game of Life 1.9×, fannkuch 1.4× the instructions | [[MYLA-251]] |
| The runtime's string routines (`__str_concat`, `__sb_append_bytes`, `__uint_to_str`) | String building and word frequency: fewer instructions than C, more time | [[MYLA-252]] |
| No square root (n-body takes 16 Newton steps in every version) | n-body: `root` is 45 % of Myla's instructions | [[MYLA-248]] |

The remaining binary-trees gap (2× C's time at C's instruction count) is memory: 2.6× the first-level cache misses, and 80 MB against 34 MB, from a larger enum cell and the allocator's holding.

## Progress: the first optimisation pass (2026-11-03)

One pass through the findings, against the baseline. `benchmarks/results/2026-11-03-after-pass1.json` holds the full results.

| Benchmark | Baseline | After the pass | Speed-up | Against C with Myla's semantics, before | After |
|---|---:|---:|---:|---:|---:|
| fib | 98 ms | 97 ms | 1.02× | 5.02× | 4.68× |
| ackermann | 498 ms | 473 ms | 1.05× | 9.03× | 8.74× |
| mandelbrot | 903 ms | 305 ms | **2.96×** | 4.02× | **1.35×** |
| n-body | 1,326 ms | 212 ms | **6.26×** | 4.17× | 5.35× |
| sieve | 1,378 ms | 1,468 ms | 0.94× (noise) | 4.93× | 5.28× |
| fannkuch | 386 ms | 388 ms | 0.99× | 1.44× | 1.45× |
| game of life | 861 ms | 943 ms | 0.91× (drift) | 2.90× | 3.17× |
| quicksort | 324 ms | 334 ms | 0.97× | 1.41× | 1.32× |
| binary trees | 2,041 ms | 2,115 ms | 0.97× | 2.03× | 2.04× |
| closures | 806 ms | 708 ms | 1.14× | 3.25× | 2.58× |
| word frequency | 952 ms | 617 ms | **1.54×** | 2.97× | 1.83× |
| string building | 528 ms | 327 ms | **1.62×** | 1.55× | **0.92×** |

- **Overall:** 1.37× as fast on the geometric mean; against C with Myla's semantics, 3.06× → 2.57×. String building is now faster than the C version.
- **What did it:**
  - [[MYLA-248]] `std.math`'s `sqrt` (n-body);
  - [[MYLA-249]] floats in `%xmm` registers (mandelbrot, and n-body's arithmetic);
  - [[MYLA-252]] short byte copies without `rep movsb` (the string programs, closures' list copies);
  - [[MYLA-251]] three peepholes (a few percent in loops).

  n-body's C versions switched to `sqrt` as well, so its column against C moved the other way: the C version gained more from the real square root.
- **Timings drift between sessions.** Every program runs fewer instructions than in the baseline (0.7 % to 2.3× fewer). Game of Life's apparent slowdown came from the machine: built by each commit's compiler of the pass, the baseline's included, and timed interleaved, all five versions take 890–910 ms. Compare instruction counts across sessions, or time interleaved; a stored timing alone can be off by ±5 %.
- **Still open:**
  - [[MYLA-247]] packed list elements, the sieve's memory, left for its own round with a plan;
  - [[MYLA-250]] arguments in registers, fib and Ackermann, a design for the owner to decide;
  - the analyses of [[MYLA-251]] (hoisting copy-on-write checks, proving bounds), the sieve, Game of Life, fannkuch.

## Progress: arguments in registers (2026-11-03)

[[MYLA-250]] made Myla's calls System V's (D119): the first six argument words in registers, the rest on the stack, popped by the caller; a function value's environment in `%r10`. A tail call of the function itself became a jump to its entry block. `benchmarks/results/2026-11-03-after-250.json` holds the full results.

Timed interleaved against the same sources built with the stack convention (7 runs each, alternating), and instructions at `profile_size`:

| Benchmark | Stack convention | Registers | Speed-up | Instructions |
|---|---:|---:|---:|---:|
| fib | 97 ms | 88 ms | 1.10× | same |
| ackermann | 476 ms | 495 ms | 0.96× | 10% fewer |
| mandelbrot | 308 ms | 306 ms | 1.01× | same |
| n-body | 221 ms | 217 ms | 1.02× | same |
| sieve | 1,451 ms | 1,507 ms | 0.96× | same |
| fannkuch | 375 ms | 415 ms | 0.90× | same |
| game of life | 900 ms | 900 ms | 1.00× | same |
| quicksort | 344 ms | 345 ms | 1.00× | 2% fewer |
| binary trees | 2,128 ms | 2,113 ms | 1.01× | same |
| closures | 730 ms | 705 ms | 1.04× | 2% more |
| word frequency | 627 ms | 611 ms | 1.03× | same |
| string building | 312 ms | 318 ms | 0.98× | same |

- **Overall: the same time** (1.00× on the geometric mean). The convention is the platform's now, which the FFI and every new backend need (D117, D119), but at this register allocator's level it doesn't make calls cheaper by itself.
- **Why:** a push became a register move, and a load from above the frame a register read: one instruction for one. A parameter that gets no register of its own is now stored into the frame on entry, where it used to be read in place, which is closures' 2% more instructions. Keeping it in the register it came in needs the allocator to know which instruction sequences use `%rcx`, `%rdx`, `%rsi` and `%rdi` as scratch.
- **fannkuch and the sieve** run the same loops instruction for instruction: only their one-time prologue differs (two stores) and their frame cells moved by 16 bytes. Rerun, fannkuch's gap was 3%; shifting the old code by the same 8 bytes didn't slow it. It is placement, within the machine's spread, not code.
- **Ackermann** runs 10% fewer instructions (its tail calls of itself are a loop now) but not faster: `m` has no register (the allocator's threshold for a callee-saved one), so the loop stores and reloads it every iteration. Given `%rbx` by hand, it ran about 6% faster.
- **The self-compile:** within the spread of the stack convention (medians of 0.72–0.75 s either way, over three series of 7 to 11 runs); 0.6% more instructions from the convention, 0.4% more from the compiler's own new work (the checker's rule, the scan for unread parameters).
- **What closes fib's and Ackermann's gap to C** is the optimizer's work, not the convention: gcc `-O2` keeps everything in registers, leaves frames out and turns the recursion partly into loops ([[MYLA-251]]).

## Progress: packed list elements (2026-11-03)

[[MYLA-247]] (D120): a list stores its elements at their natural size, a `bool` in one byte, an `int` in four, where every element took eight bytes. `benchmarks/results/2026-11-03-after-247.json` holds the full results; against the run after [[MYLA-250]]:

| Benchmark | Before | After | Speed-up | Peak memory | Against C with Myla's semantics |
|---|---:|---:|---:|---:|---:|
| sieve | 1,531 ms | 363 ms | **4.21×** | 817 → 102 MB | 1.21× |
| closures | 674 ms | 486 ms | **1.39×** | 124 → 62 MB | 1.65× |
| fannkuch | 407 ms | 347 ms | 1.17× | 14 MB | 1.28× |
| game of life | 924 ms | 874 ms | 1.06× | 23 → 14 MB | 2.97× |
| quicksort | 332 ms | 317 ms | 1.05× | 87 → 75 MB | 1.31× |
| the other seven | | | 0.97–1.09× (spread) | unchanged | |

- **Overall:** against C with Myla's semantics at gcc `-O2`, 3.06× at the baseline, 2.57× after the first pass, 2.51× after MYLA-250, **2.12×** now (geometric means); the same programs run 1.64× as fast as at the baseline.
- **The sieve** was the largest memory gap (21× C's peak); it is 2.6× now, from the capacity's doubling (2²⁶ bytes) and the previous buffer held during the last copy, and 1.21× C's time.
- **The self-compile** (the same compiler source built both ways): 0.95% fewer instructions, the same time, peak memory 135 → 131 MB.
- **Still open:** fib, Ackermann and n-body (4–8× C) are calls and loops the optimizer of D117 (3) would improve ([[MYLA-251]], D123); binary trees' and quicksort's memory (2.4×, 4.4× C's) come from the allocator's holding and copies.

## Progress: map removal (2026-11-07)

[[MYLA-310]] added a thirteenth program, `map_remove`: n keys inserted and all removed, then a working set of 1,000 live keys sliding over 4n keys, with replaced values and keys removed and inserted again, the keys' final order in the result. The C versions keep the insertion order as Python's dict does (entries in order, an index of their positions, compaction). Its baseline, taken before the fix, is `benchmarks/results/2026-11-07-map-remove-before.json`, the run after it `2026-11-07-map-remove-after.json`.

| `map_remove` (32,000) | Before | After | C, gcc `-O2` | C with Myla's semantics |
|---|---:|---:|---:|---:|
| Time | 16,248 ms | 15 ms | 5 ms | 7 ms |
| Instructions (at 4,000) | 4,361 M | 14.9 M | 5.3 M | 5.8 M |

- **Before**, each `remove` rebuilt the whole table to keep the insertion ranks dense, so emptying a map was quadratic: 41 % of the instructions were the rebuild's `map_set_slot` and 29 % its `zero_bytes`.
- **After**, a removal leaves a tombstone and a gap in the ranks; `keys` and `for` skip the gaps, and an insert compacts the table when the slots used since the last compaction reach 3/4 of it. The program is 1,100× as fast, 2.2× C with Myla's semantics.
- **Elsewhere:** word frequency, whose map only grows, runs in the same time natively (603 and 605 ms, the median of 9 interleaved runs; 0.6 % more instructions for the next-rank word) and 3× as fast interpreted (8.3 → 2.8 s at 100,000 words), whose map lookups were linear before.

## Progress (2026-11-09)

All thirteen programs after the standard library waves, D175 (#54) and batches 4 and 5 (#55), at d8a6e9a: `benchmarks/results/2026-11-09.json` holds the full results. This container is a 2.1 GHz Xeon where the baseline's was 2.3 GHz, and its C runs up to 3× slower on some programs (Ackermann's 54 → 160 ms), so the table compares each program's ratio to C measured on the same machine, and the instructions callgrind counts, which don't depend on it. Times are the median of 5 runs.

| Benchmark | Baseline, × C with Myla's semantics | Now, × C with Myla's semantics | Now, × idiomatic C | Myla's instructions, baseline → now |
|---|---:|---:|---:|---:|
| string build | 1.55 | **0.71** | 1.18 | 1.19× fewer |
| fannkuch | 1.44 | 1.15 | 1.48 | 1.43× fewer |
| quicksort | 1.41 | 1.21 | 1.76 | 1.24× fewer |
| mandelbrot | 4.02 | **1.24** | 1.32 | 2.92× fewer |
| sieve | 4.93 | **1.35** | 1.55 | 1.73× fewer |
| binary trees | 2.03 | 1.69 | 1.79 | the same |
| word frequency | 2.97 | 1.78 | 4.32 | 1.05× fewer |
| closures | 3.25 | 2.39 | 1.76 | 1.69× fewer |
| map removal | (added since) | 2.33 | 2.87 | |
| game of life | 2.90 | 2.98 | 3.63 | 1.18× fewer |
| fib | 5.02 | 4.16 | 4.27 | 1.16× fewer |
| n-body | 4.17 | 4.42 | 4.41 | 2.63× fewer |
| Ackermann | 9.03 | 7.08 | 7.16 | 1.56× fewer |

- **Overall:** against C with Myla's semantics at gcc `-O2`, **2.02×** on the geometric mean of the twelve shared programs (3.06× at the baseline), with 1.47× fewer instructions. Against idiomatic C, 2.46× over all thirteen; against gcc `-O0`, 0.74×: faster than an unoptimizing compiler.
- **What closed the gap** was the work of 2026-11-03 to 07 more than anything since: floats in xmm registers and a square root ([[MYLA-248]], [[MYLA-249]]: mandelbrot, n-body), packed list elements ([[MYLA-247]]: the sieve's memory 817 → 80 MB), the loops' checks ([[MYLA-251]]) and the string routines ([[MYLA-252]]: building strings is now faster than the C with Myla's semantics). D175 left plain builds as they were (the same binaries' sizes, instructions within a dozen).
- **Where the gap is:** calls and registers (fib and Ackermann at 4–7× the time, Ackermann at only 2.2× the instructions: the stores and reloads around each call), float code (n-body runs 5.9× gcc's instructions, 88 % of them in `advance`), a small per-cell function that isn't inlined (Game of Life), and memory (binary trees and quicksort at 2–3× C's peak). The owner put the first two aside for now (2026-11-09).

## Progress: maps shrink on remove (2026-11-11)

[[MYLA-429]] makes a removal from a map with fewer keys than an eighth of its capacity compact it (std.rt's `map_shrink`): a map emptied by removals shrinks, and a walk over it costs the keys it has left. 20,000 keys taken oldest-first from a map that once held a million took 94 s and take 3.6 s, as from a map that never held more (2.8 s). The runs before and after are `benchmarks/results/2026-11-11-map-shrink-before.json` and `…-after.json`; instructions by callgrind, which a noisy machine doesn't change.

| Myla's instructions | Before | After | Change |
|---|---:|---:|---:|
| `word_freq` (100,000), its map only grows | 140.64 M | 140.47 M | −0.1 % |
| `map_remove` (4,000) | 15.12 M | 15.78 M | +4.4 % (three runs each: +3 %) |
| the compiler compiling itself | 9,340.08 M | 9,340.37 M | +0.003 % |

- A removal that doesn't shrink runs four instructions more (the capacity loaded, the count shifted, a compare and a branch): `map_remove`'s working set, which never shrinks, 1.68 → 1.76 M instructions in `slide`.
- `map_remove`'s first part empties a map of 4,000 keys, which now compacts it five times on the way (to 2,048 slots, then 512, 128, 32 and 8): about 0.38 M instructions in `map_rehash`, `map_by_rank`, `map_set_slot` and `zero_bytes`, the price of the shrinking, amortised O(1) per removal. Some 0.2 M of the rest is the executor's idle loop, which varies by that much from run to run.
- Times are the same within noise (`word_freq` 901 → 841 ms, `map_remove` 30 → 23 ms, the median of 5).

## Progress: a `for` over a map walks its slots (2026-11-11)

[[MYLA-496]] makes `for k in m` step through the map's slots in the order of insertion (std.rt's `map_walk`, through an order of the slots by rank kept in the cell) instead of making the list of its keys first, and start at the first rank that may still be a key's: a loop that leaves at its first key costs the gaps since the last one. 20,000 keys taken oldest-first by `for k in m { first = k; break }` took 2.6 s natively and 9.7 s interpreted, and take 3 ms and 0.19 s.

| Myla's instructions | Before | After | Change |
|---|---:|---:|---:|
| `word_freq` (100,000) | 140.47 M | 140.58 M | +0.08 % |
| `map_remove` (4,000) | 15.78 M | 15.90 M | +0.7 % |
| the compiler compiling itself | 12,189.6 M | 12,194.9 M | +0.04 % |

- An insert stores its slot's index in the order (4 bytes a slot more, 12.5 % of an `[int: int]` map's 32-byte slot), and a compaction walks the order: `map_remove`'s `map_by_rank` and the `zero_bytes` of its block are gone, `map_set_slot` and `map_rehash` run a little more.

## Against other languages: benchLANG (2026-11-12)

[benchLANG](https://github.com/GlebOlsen/benchLANG) runs six workloads in 22 runtimes (C, C++, Rust, Swift, Go, Java, Python and others) and measures the time of each, peak memory, binary size and compile time ([[MYLA-973]]). `benchmarks/benchlang/` holds Myla's part:

- [[benchmarks/benchlang/bench.my]]: the six workloads in one file, written as the language's documentation writes code and not tuned afterwards, with `#test` cases checked against benchLANG's Python version at small sizes;
- `benchlang-runner.patch`: the entry for Myla in benchLANG's runner (`myla build bench.my -o bench && strip bench`), against its commit `fedbb12`;
- `results-2026-11-12-before-974.txt` and `results-2026-11-12-after-974.txt`: the runner's results files of the two runs below, and `compile-2026-11-12-after-974.txt`, a `--compile-only` pass; `report_data.py` turns a results file into JSON, and with `--into report.html` writes it into the report page (`--compile FILE` takes the compile times from such a pass).

To repeat it: clone benchLANG, apply the patch, copy `bench.my` to `languages/Myla/`, put `build/myla` on the `PATH`, and run `./run_benchmarks.sh --runs 2` inside `nix develop`, which brings every toolchain. The whole suite takes 12 to 20 minutes.

Both runs were on shared 4-CPU cloud VMs, two runs of each language, all checksums equal; the second host was about 1.5 times slower than the first (by C's total), so the runs compare by their ratios to C, not by seconds.

**The first run** (commit `547339a`, Xeon at 2.3 GHz): Myla 16th of 23 by total time, 11.03 s against C's 3.42 s (3.23 times). Primes took 1.16 s where most runtimes tie at 0.69 s, the divider setting the pace: Myla's `int32` `%` was a 64-bit `idiv` (`cqo; idivq %rcx`), slower than the 32-bit one on these processors. [[MYLA-974]] made it `cltd; idivl %ecx`: on one machine the same program's primes went from 1.59 s to 1.00 s.

**The second run** (commit `1e4daa0`, with that fix, Xeon at 2.1 GHz): Myla 17th of 23, 15.44 s against C's 5.53 s (2.79 times), 0.01 s behind Node (a tie) and behind Swift (13.01 s).

| Workload | Myla | C | Rust | Swift | Myla's place | Myla by C, first run | second run |
| --- | --: | --: | --: | --: | --: | --: | --: |
| Primes | 1.06 s | 0.99 s | 1.00 s | 0.99 s | 13 | 1.67 | 1.07 |
| Fibonacci | 4.04 s | 0.98 s | 1.72 s | 2.53 s | 18 | 4.87 | 4.13 |
| Strings | 1.78 s | 0.72 s | 0.63 s | 2.14 s | 13 | 2.90 | 2.47 |
| Mandelbrot | 0.90 s | 0.73 s | 0.69 s | 0.73 s | 18 | 1.25 | 1.24 |
| Binary trees | 0.61 s | 1.21 s | 0.98 s | 2.31 s | 7 | 0.67 | 0.50 |
| k-nucleotide | 7.05 s | 0.90 s | 1.07 s | 4.30 s | 19 | 8.32 | 7.85 |

Only the primes column is the fix's doing (and a little of strings, whose loop takes `it % cur.len()`); the other ratios moved with the host.

Beside the times: the fastest compile of the 15 native builds (0.28 s; OCaml 0.38 s, C 0.88 s, Rust 6.20 s), the fifth smallest binary (71 KiB stripped; C 34, Swift 39), and 54 MiB at the peak (C 24).

What is left:

- **Primes**: the divisor is still tested for 0 and for -1 before each division, also in a loop where it is plainly positive, and `n % 2` and `n % 3` are divisions.
- **Fibonacci** is one call per recursion; the GCC-based compilers unroll part of it.
- **k-nucleotide** makes a new string for each `seq[i:i + k]`, where Rust and Swift hash a view of the sequence's bytes; with fib it is 72 % of Myla's total.
- **Binary trees** is ahead of every language that frees by hand or counts references, but Nim.

## An FFT (2026-11-23)

`benchmarks/fft/` holds an iterative radix-2 FFT ([[MYLA-975]]) in the two layouts a user would write, [[benchmarks/fft/fft_split.my]] (two lists of floats) and [[benchmarks/fft/fft_complex.my]] (a list of a `Complex` struct with `Add`, `Sub` and `Mul`), and the same, operation for operation, in C ([[benchmarks/fft/fft.c]], `-DCOMPLEX` for the structs), C# (`csharp/Program.cs`, the base library only) and plain Python (`fft.py`, no NumPy). The twiddle factors come from half-angle steps and multiplications, not from `sin` and `cos`, so every version's results are equal bit for bit.

    python3 benchmarks/fft/run.py [--runs N] [--json FILE]     # builds, checks the answers, times
    python3 benchmarks/fft/report.py benchmarks/fft/results-<date>.json   # fills report.html

`run.py` needs gcc, dotnet and python3 on the `PATH` (benchLANG's `nix develop` brings them). It first requires the same checksum and round-trip error from all ten variants at two small configurations, then times the round trips alone at 4096 points (in the cache) and 1,048,576 points (bound by memory). Python does fewer round trips, so the measure is the time for one butterfly. `report.html` shows a results file with every source in it.

The run of 2026-11-23 (`results-2026-11-23.json`: a shared 4-CPU cloud VM, gcc 16.2, .NET 11, CPython 3.15, five runs each), in nanoseconds for one butterfly, and by C's at `-O2` in the same layout:

| | 4096 points | by C | 1,048,576 points | by C |
| --- | --: | --: | --: | --: |
| C `-O2`, two arrays | 2.10 | 1.00 | 11.6 | 1.00 |
| C `-O2`, structs | 2.08 | 1.00 | 7.71 | 1.00 |
| C `-O3 -march=native`, two arrays | 2.12 | 1.01 | 13.0 | 1.12 |
| C `-O3 -march=native`, structs | 1.78 | 0.86 | 10.4 | 1.36 |
| C#, two arrays | 3.18 | 1.52 | 6.04 | 0.52 |
| C#, structs | 2.30 | 1.11 | 7.34 | 0.95 |
| **Myla, two lists** | **7.95** | **3.8** | **11.0** | **0.95** |
| **Myla, list of `Complex`** | **8.81** | **4.2** | **17.2** | **2.2** |
| Python, two lists | 293 | 140 | 522 | 45 |
| Python, list of `complex` | 320 | 154 | 558 | 72 |

The small size is steady. The large one waits for memory in every compiled version and varied by up to 2.1 times between runs of one program, so its order is not settled.

Myla's 0.95 at the large size was noise. `benchmarks/fft/sweep.py` times C and Myla at every power of two from 1,024 to 1,048,576 points; on 2026-11-24 (fastest of five runs, another and slower host) Myla was slower at every size, the two-list version by 4.8 times at 4096 points, 2.7 at 65,536 and 1.8 at 1,048,576. The difference stays at about 5 to 10 ns for one butterfly while both times grow past the 2 MB cache: cachegrind counts the same misses past it for both (about 2 for one butterfly), and 194 instructions and 76 data accesses in Myla against C's 45 and 12. `cache-boundary.html` shows it.

At 4096 points Myla runs 5.1 times C's instructions (callgrind, the two-list version). In the butterfly, element accesses load the list's pointer from `self` again, compare the index with the length and compute `k * step` anew, and values live in the frame between them; in the struct version `mul`, `add`, `sub` and the conjugate are calls (a third of the instructions).

## Kernels beside C, and what vectors would add (2026-12-24)

`benchmarks/kernels/` holds nine inner loops (a dot product, a matrix product and a 3x3 convolution in both widths of float, a blur and a blend of bytes, a hash) in Myla and in C, and `run.py`, which builds the C with and without vectors and prints nanoseconds and instructions a step. `probes.py` repeats the other measurements of [[Project/Proposals/Hardware-acceleration]], where the results are read: rewritten assembly, C's loops inside a training, a 4K frame and its conversion for the screen, tasks, an OpenGL ES call.

    python3 benchmarks/kernels/run.py [--rounds N] [--json FILE]
    python3 benchmarks/kernels/probes.py [--rounds N] [--json FILE] peephole|nn|frames|present|show|tasks|std|images|simd|simd_wasm|gl

Myla's scalar code took 1.6 to 4 times C's time without vectors, 7 to 11 times in float32 ([[MYLA-1020]]); the run is `benchmarks/results/2026-12-24-kernels.json`, from before [[MYLA-2033]].

### Better instruction forms on x86-64 (2026-12-24)

[[MYLA-2033]] reads an element with one compare and one addressing mode and keeps floats out of the general registers ([[Architecture/IR#optimisations]]). Both compilers' programs run in turn, the fastest of 12 rounds, on another machine than the run above (before: `3f03f512`); the checksums and the trainings' predictions agree.

| Nanoseconds a step | Before | After | |
| --- | --: | --: | --: |
| dot product, `float64` / `float32` | 0.65 / 3.38 | 0.48 / 3.38 | −26 % / 0 |
| matrix product, `float64` / `float32` | 1.02 / 2.08 | 0.71 / 1.74 | −31 % / −16 % |
| convolution, `float64` / `float32` | 4.52 / 11.09 | 3.01 / 9.15 | −33 % / −17 % |
| blur / blend of bytes | 1.58 / 1.39 | 0.98 / 1.03 | −38 % / −26 % |
| FNV-1a hash | 0.96 | 0.97 | 0 |

| Milliseconds | Before | After | |
| --- | --: | --: | --: |
| an epoch of nn, dense / convolutional | 227 / 266 | 151 / 172 | −33 % / −35 % |
| `gaussian_blur`, RGB / gray, a megapixel | 101 / 30.4 | 91.5 / 25.4 | −9 % / −16 % |
| box blur / `resize` | 14.3 / 17.6 | 11.5 / 14.1 | −20 % / −20 % |
| PNG written, a megapixel | 181 | 168 | −7 % |
| `deflate` / `inflate`, a mebibyte | 43.9 / 3.89 | 40.7 / 3.57 | −7 % / −8 % |
| SHA-256 / CRC-32 / regex, a mebibyte | 5.50 / 0.89 / 6.39 | 5.16 / 0.78 / 6.06 | −6 % / −12 % / −5 % |

The self-compile runs 4.4 % fewer instructions (callgrind, 13.58 to 12.98 billion, both compiling `3f03f512`), and `build/myla` is 36 kB smaller (12,472,600 to 12,436,088 bytes). The conversions in `float32` loops went after it (next).

### `float32` in single precision (2026-12-25)

[[MYLA-1020]] holds a `float32` as a single and computes with `addss` and its like, on every target. Before is `0b394bf6`; both compilers' programs and gcc's in turn on a machine with other work, the fastest of 8 rounds (nn: 6; `linalg`: 3). Every checksum and prediction is the same before and after.

| x86-64, nanoseconds a step | `float32` before | after | `float64` | gcc `-O2`, no vectors | with Myla's checks |
| --- | --: | --: | --: | --: | --: |
| dot product | 3.50 | 0.48 | 0.48 | 0.48 | 0.50 |
| matrix product 128² | 1.84 | 0.69 | 0.79 | 0.42 | 0.75 |
| 3x3 convolution | 9.32 | 2.96 | 3.08 | 1.20 | 2.05 |

| x86-64 | `float32` before | after | |
| --- | --: | --: | --: |
| `benchmarks/float32_std.my`: dot product / convolution, 4 M, ms | 17.3 / 52.3 | 2.56 / 15.5 | −85 % / −70 % |
| std.linalg.matrix32: `Mat4 * Mat4` / `Mat4 * Vec4`, ns | 94 / 28 | 56 / 15 | −41 % / −44 % |
| std.linalg.vector32: `Vector.dot` / `+` of 1,000, µs | 3.34 / 1.68 | 0.65 / 1.29 | −81 % / −23 % |
| nn with `Real` as `float32`, an epoch, dense / convolutional, ms | 631 / 600 | 175 / 177 | −72 % / −70 % |

(nn as it is, in `float64`, took 182 and 222 ms in the same rounds.) std.image.imgproc works in `int32` and `float64` inside, and executes the same number of instructions as before. std.draw's times changed by less than the machine's noise.

| Instructions a step | dot32 | matmul32 | conv32 | dot64 | matmul64 | conv64 |
| --- | --: | --: | --: | --: | --: | --: |
| x86-64 before | 15.0 | 25.4 | 109 | 8.0 | 17.3 | 75.0 |
| x86-64 after | 8.0 | 17.3 | 71.0 | 8.0 | 17.3 | 75.0 |
| aarch64 before | 19.0 | 28.3 | 127 | 13.0 | 21.3 | 97.6 |
| aarch64 after | 13.1 | 21.3 | 96.1 | 13.0 | 21.3 | 97.6 |

Under Node, wasm32's dot product went from 5.3 to 2.8 ns a step, the matrix product from 4.2 to 3.2, the convolution from 17 to 12 (`float64`: 2.1, 3.2 to 3.7, 11 to 12).


## A window's frame (2026-12-24)

What a frame costs between the program's picture and the window system, before and after [[MYLA-2031]] and [[MYLA-2032]], in milliseconds, the fastest of 5 rounds of `probes.py`'s `frames`, `present` and `show` (`benchmarks/results/2026-12-24-window-frames.json`; before: `1040a94f`):

| | 1280 x 800 | 3840 x 2160 |
| --- | --: | --: |
| The to-do example painted whole | 1.3 → 0.9 | 16.3 → 2.1 |
| The conversion for X11 | 5.9 → 0.6 | 64 → 17; in the window's pieces 10 |
| The conversion for Windows (`to_bgra`, a new list) | 4.0 → 0.5 | 41 → 18; into the window's picture, as Wayland's |
| The conversion for Wayland, into shared memory | 0.8 → 0.6 | 7.9 → 7.4 |
| `Window.present` of it, X11 (Xvfb) | 21 → 2.1 | 177 → 20 |
| `Window.present`, Windows (Wine on Xvfb) | 11.6 → 1.4 | 116 → 12 |
| `Window.present`, Wayland (weston, headless) | 1.0 → 0.9 | 9.3 → 8.9 |

The conversion was the smaller part of `present`: on X11 the request was then built a byte at a time as well, and on X11 and Windows the window's own copy of the picture was cut out and pasted a byte at a time, into a list with two holders, which copied it first. A change of one row in a 4K window paid that copy too (11 ms, now 0.3). Half of what a 4K picture still took on X11 was the socket.

**X11 through shared memory** ([[MYLA-1041]], `probes.py show`, `benchmarks/results/2026-12-25-x11-shared.json`). The fastest of 25 runs each, old and new library in turn, with a load of about 5 on the 4 processors:

| | 1280 x 800 | 3840 x 2160 |
| --- | --: | --: |
| `Window.present`, X11 (Xvfb) | 2.3 → 1.0 | 23 → 9.3 |
| … until the server has drawn it | 2.8 → 1.4 | 24 → 13 |

With a load of 10 to 14, 4K took 36 → 19. A rectangle of 64 KiB takes 12 µs, through the socket 20; one of 256 KiB 45 against 160.

**std.image's moves** ([[MYLA-2071]]), 1920 x 1080 pixels, milliseconds, the fastest of 60 with a load of about 12:

| | `crop` | `paste` | `flip_v` | `flip_h` | `rotate180` |
| --- | --: | --: | --: | --: | --: |
| `uint8` RGBA | 6.6 → 1.6 | 3.8 → 1.1 | 8.2 → 1.9 | 4.9 → 2.7 | 5.3 → 2.5 |
| `uint8` RGB | 3.6 → 1.1 | 2.8 → 0.8 | 4.1 → 1.4 | 3.8 → 2.4 | 3.7 → 2.3 |
| `uint8` gray | 1.0 → 0.3 | 0.9 → 0.3 | 1.2 → 0.4 | 1.2 → 1.2 | 1.3 → 1.3 |
| `uint16` RGBA | 13 → 10 | 5.4 → 2.1 | 11 → 7.9 | 10 → 10 | 10 → 9.2 |
| `float32` RGBA | 23 → 12 | 11 → 4.6 | 24 → 16 | 23 → 23 | 21 → 22 |

A new picture over 16 MiB, the last row's, was fresh pages from the system each time ([[MYLA-2072]]; since [[MYLA-2161]] a freed one is kept for the next). `rotate90` waits for the cache: 12 → 6.0 for `uint8` RGBA, the others within their spread.

**A served program's frame** ([[MYLA-2073]]): a letter typed into the to-do example through `ui.automation`, request to answer, headless, the fastest of 40: at 3840 x 2160 24 → 1.2 ms (4152 page faults → 0), at 800 x 600 2.2 → 0.7 ms.

## aarch64: temporaries in registers (2026-12-24)

[[MYLA-1021]] gave the aarch64 back end x86-64's register allocator. Instructions executed, by `benchmarks/qemu_count.py` under qemu-aarch64 (x86-64's by callgrind); before is `3f03f512`. No aarch64 machine was at hand, so there are no times.

| Program | x86-64 | aarch64 before | aarch64 after | of the frame, before → after |
| --- | ---: | ---: | ---: | --- |
| `sieve` 200000 | 10.8 M | 30.4 M | 9.7 M | 48.5 % → 4.1 % |
| `fannkuch` 8 | 29.1 M | 78.1 M | 24.3 M | 47.9 % → 7.7 % |
| `n_body` 20000 | 61.7 M | 130.0 M | 39.0 M | 46.6 % → 8.8 % |
| The compiler on `examples/maps.my` | 407 M | 1,077 M | 322 M | 46.8 % → 7.8 % |

"Of the frame" is the share of loads and stores relative to sp. The compiler compiling itself as an aarch64 program under qemu takes 24 to 31 s, before 59 s, and writes the bytes the x86-64 one writes.

The kernels, instructions a step:

| | dot64 | dot32 | matmul64 | matmul32 | conv64 | conv32 | blur8 | blend8 | fnv |
| --- | --: | --: | --: | --: | --: | --: | --: | --: | --: |
| x86-64 | 19.0 | 26.0 | 26.4 | 36.5 | 129 | 165 | 45.1 | 37.0 | 10.0 |
| aarch64 before | 62.1 | 70.1 | 84.3 | 94.3 | 339 | 379 | 119 | 112 | 46.0 |
| aarch64 after | 13.0 | 19.0 | 21.3 | 28.3 | 97.6 | 128 | 36.4 | 29.4 | 10.0 |

## Element checks before the loop (2026-12-25)

[[MYLA-1919]] tests a loop's first and last index before it and runs a version without checks when both are good ([[Architecture/IR#optimisations]]). Before is `b6f9b6db`. A machine with other work, so the times are the fastest of 10 to 15 rounds, both compilers' programs in turn; instructions are callgrind's and, for aarch64, `benchmarks/qemu_count.py`'s. Every checksum and prediction is the same before and after.

| x86-64, nanoseconds a step | Before | After | gcc `-O2`, no vectors | `--checked` before | after |
| --- | --: | --: | --: | --: | --: |
| dot product, `float64` | 0.55 | 0.55 | 0.51 | 0.48 | 0.50 |
| matrix product 128², `float64` / `float32` | 0.69 / 0.70 | 0.37 / 0.45 | 0.44 / 0.42 | 0.93 / 0.88 | 0.49 / 0.43 |
| 3x3 convolution, `float64` / `float32` | 3.31 / 3.54 | 1.41 / 1.40 | 1.31 / 1.19 | 3.84 / 3.81 | 1.42 / 1.17 |
| blur / blend of bytes | 1.21 / 1.25 | 0.80 / 1.17 | 0.45 / 0.85 | 1.70 / 1.70 | 1.00 / 1.54 |

A dot product waits for its additions, so fewer instructions change nothing there.

| Instructions a step | dot64 | matmul64 | conv64 | blur8 | blend8 |
| --- | --: | --: | --: | --: | --: |
| x86-64 before | 8.0 | 17.3 | 75.0 | 29.0 | 27.0 |
| x86-64 after | 6.0 | 8.5 | 26.0 | 18.0 | 25.0 |
| gcc `-O2`, no vectors | 6.0 | 8.2 | 26.8 | 11.0 | 14.0 |
| aarch64 before | 13.0 | 21.3 | 97.6 | 36.4 | 29.4 |
| aarch64 after | 8.0 | 8.4 | 36.7 | 19.4 | 22.4 |

| | Before | After | |
| --- | --: | --: | --: |
| an epoch of nn, dense / convolutional, ms | 175 / 213 | 148 / 161 | −15 % / −25 % |
| the same with `--checked` | 216 / 293 | 157 / 164 | −27 % / −44 % |
| the sieve, 2 M, instructions | 88.8 M | 80.1 M | −9.8 % |
| Game of Life, 150², instructions | 121.6 M | 118.5 M | −2.6 % |

With C's scalar loops in its two products nn takes 137 and 151 ms (`probes.py nn`). The other benchmarks run the same instructions to 0.3 %.

**What it costs.** The compiler compiling its sources of `b6f9b6db` runs 1.3 % more instructions (14,331 to 14,517 M), `examples/regressions.my` 0.1 %. `build/myla` grows by 128 kB (1.0 %), 8 kB of it the second versions of its own 77 loops, the rest the pass.

### Tests of two parts, counters that go down (2026-12-27)

[[MYLA-2190]] does the same for loops whose elements are read behind a test of the counter, and for counters that go down. Before is `4144f968`; instructions, callgrind's.

| Instructions a turn, x86-64 | Before | After |
| --- | --: | --: |
| `while i < n && xs[i] != 0 { i += 1 }` | 8 | 6 |
| `while i < s.len() && (s[i] == '\t' \|\| s[i] == ' ') { i += 1 }` on spaces | 13 | 9 |
| `while i > 0 { i -= 1; s = s ^ xs[i] }` | 8 | 6 |
| `for i in 0..xs.len() { if i >= a { s = s ^ xs[i] ^ xs[i - a] } }` | 15 | 10 |

Real programs gain little, as their scanning loops are short and most call something. The compiler compiling its sources of `4144f968`, built by each: 15,980 to 15,877 M (−0.6 %), nearly all of it `ascii_symbols`, which looks through each function's assembly for a byte above 127; its binary grows by 4 kB. The codecs of std on small documents and a 300x200 picture:

| | Change | | Change |
| --- | --: | --- | --: |
| ini | −0.6 % | json | −0.2 % |
| inflate | −0.4 % | xml | +0.1 % |
| gif | −0.3 % | std.text and std.unicode | +0.3 % |
| png | +0.5 % | toml, yaml, csv, deflate, jpeg, qoi, std.regex, digests, base64 | 0.1 % at most |

PNG's half percent is `longest_match`, whose loop over equal bytes ends after a few on a noisy picture; the tests before it take 24 instructions, and a turn saves 8.

### Strides that are variables (2026-12-27)

[[MYLA-2191]]: `for p in 0..n { s += xs[src + p * across] }` over `float64` takes 5 instructions a turn, not 11, in x86-64 code. nn's convolutional epoch (`networks cnn`, 60 images) runs 302.3 to 292.7 M instructions, −3.2 %, from `gather_patches` and `scatter_patches`; its time doesn't change measurably (110.6 and 110.3 ms for 300 images, the fastest of 25 runs in turn on a machine with other work). The dense epoch, the compiler and std's codecs run the same instructions: the four-row products of [[lib/nn/kernels.my]] read their column in a loop around another, which isn't one of those that get a second version.

## Loops over std.simd's vectors (2026-12-26)

[[MYLA-2242]] and [[MYLA-2245]]: the kernels of [[Project/Proposals/Low-level-Myla]] as they stand there (the blend chooses by a mask instead of a branch), `benchmarks/kernels/probes/simd_kernels.my`, beside plain loops (`probes.py simd`, `benchmarks/results/2026-12-26-simd.json`). In turn on the same machine and day: lane K1's hand-written SSE2 loops (branch `claude/k1-nn-float32`, not merged, D781) and C, the fastest of 5 rounds of 15 runs. "The form" is that page's forecast: C with one intrinsic an operation.

| x86-64, nanoseconds a step | Plain Myla | `std.simd` | The form | K1's loops | gcc `-O2`, no vectors | gcc `-O3` |
| --- | --: | --: | --: | --: | --: | --: |
| a row added, `float32` | 0.466 | 0.182 | | | | |
| four rows added | 0.357 | 0.089 | 0.071 | 0.064 | 0.230 | 0.060 |
| dot products, eight rows | 0.247 | 0.178 | 0.173 | 0.173 | 0.244 | 0.345 |
| blend of a pixel | 3.58 | 0.620 | 0.598 | 0.541 | 1.476 | 1.453 |
| RGBA to BGRX | 0.619 | 0.307 | 0.303 | 0.246 | 0.847 | 0.257 |
| `fade_and_add` | 0.698 | 0.181 | 0.176 | | | |
| `fade_and_add_squares` | 0.812 | 0.185 | 0.175 | | | |
| `step_down` | 3.43 | 0.526 | 0.517 | | | |

| An epoch of nn in `float32`, ms, the fastest of 15 | Plain loops | K1's loops | `std.simd` |
| --- | --: | --: | --: |
| dense | 146.9 | 103.1 | **66.9** |
| convolutional | 161.3 | 110.9 | 117.8 |

The epochs run nn of `cc1e05fb` with these kernels in a scratch copy (lib/nn itself has them since [[MYLA-2246]], below); all variants predict the same number to the last digit. Four rows take 19 instructions a turn of 16 steps.

**aarch64** ([[MYLA-2243]]), instructions counted under qemu (`benchmarks/qemu_count.py`), the kernels called as above: no aarch64 machine was at hand, so there are no times. "The loop" is a turn of the unchecked loop alone, its instructions by its steps, beside K1's hand-written loop, counted in their text; the counted ones have the calls' own checks and beginnings with them, which weigh most in short rows. A step is a multiply-add, a number or a pixel.

| aarch64, instructions a step | Plain Myla | `std.simd` | The loop | K1's loop | The bodies called |
| --- | --: | --: | --: | --: | --: |
| a row added, `float32` | 8.14 | 2.22 | 8 / 4 = 2.00 | 7 / 4 = 1.75 | 107 |
| four rows added | 4.50 | 1.41 | 17 / 16 = 1.06 | 16 / 16 = 1.00 | 48 |
| dot products, eight rows | 5.06 | 1.58 | 24 / 16 = 1.50 | 43 / 32 = 1.34 | 54 |
| blend of a pixel | 64.1 | 5.65 | 22 / 4 = 5.50 | 19 / 4 = 4.75 | 548 |
| RGBA to BGRX | | 3.34 | 13 / 4 = 3.25 | 9 / 4 = 2.25 | 356 |
| `fade_and_add` | 9.02 | 2.28 | 9 / 4 = 2.25 | | 110 |
| `fade_and_add_squares` | 11.0 | 2.53 | 10 / 4 = 2.50 | | 114 |
| `step_down` | 46.0 | 3.28 | 13 / 4 = 3.25 | | 163 |

| aarch64, an epoch of nn in `float32`, M instructions | Plain loops | K1's loops | `std.simd` |
| --- | --: | --: | --: |
| dense, 300 images | 268.6 | 207.4 | **153.9** |
| convolutional, 30 images | 222.3 | 136.1 | 143.1 |

The predictions are those of x86-64, to the last digit.

[[MYLA-2290]] took instructions out of these loops (before at `743be966`, counted the same way; still no times). The other loops of the table are as they were; the lower ones are those of `tests/burn/data/simd_rows.my`.

| aarch64, instructions a turn | Before | After | By |
| --- | --: | --: | --- |
| blend of 4 pixels (5.64 → 4.89 a pixel in all) | 22 | 19 | `usra`; one fewer from [[MYLA-2281]] |
| RGBA to BGRX, 4 pixels (3.34 → 2.84) | 13 | 11 | `rev32` |
| two rotations of `uint32x4` | 11 | 8 | `rev32`, `shl` and `sri` |
| a row added to itself 4 and 8 places on | 11 | 9 | addresses before the loop |
| a row written where it is read, at `i + 4` | 8 | 6 | the same |
| two rows, two vectors a turn | 17 | 14 | the same |
| a dot product, four vectors a turn | 26 | 20 | the same |

**Kernels with helpers** ([[MYLA-2281]], x86-64, the fastest of 25 runs, a machine with other work, before at `743be966`): `tests/burn/data/simd_helpers.my`'s loops over 16 KiB, 200 times, in µs.

| | In one piece | With helpers, before | With helpers, after |
| --- | --: | --: | --: |
| a lerp of two rows | 275 | 769 | 282 |
| a fade of bytes, a helper that calls another | 415 | 1427 | 417 |
| squared differences added up, methods | 125 | 1254 | 125 |

**In the library** ([[MYLA-2246]], measured 2026-12-26, before at `fdfab051`): lib/nn's products, `add_scaled` and optimizer loops, std.pixels' conversion for a window, std.draw's translucent spans.

| | Before | After | |
| --- | --: | --: | --: |
| nn, an epoch of 3,000 images, dense, x86-64, ms | 148.9 | 68.3 | −54 % |
| nn, 300 images, convolutional, x86-64, ms | 163.3 | 120.6 | −26 % |
| nn, dense, 300 images, aarch64, M instructions | 268.6 | 151.5 | −44 % |
| nn, convolutional, 30 images, aarch64, M instructions | 222.3 | 142.4 | −36 % |
| nn, dense, under Node, ms (before with [[MYLA-2296]]'s nested loops; 854 without) | 405 | 100 | −75 % |
| nn, convolutional, under Node, ms (903 without) | 450 | 199 | −56 % |
| `fill` of 400 x 300 with alpha 77 over opaque pixels, ns a pixel | 5.50 | 1.10 | −80 % |
| the same over translucent ones, which stay plain | 10.5 | 10.8 | +3 % |
| a picture of 1280 x 800 for X11, Windows, Wayland (`probes.py present`), ms | 0.62 | 0.31 | −50 % |
| one of 3840 x 2160 in X11's pieces, ms | 5.06 | 2.13 | −58 % |
| one of 3840 x 2160 for Wayland, ms (the memory's speed) | 6.05 | 4.59 | −24 % |

The predictions are the same to the last digit everywhere. The fill's kernel sits in a method of lists; its checks leave its loops since [[MYLA-2305]] (1.31 ns a pixel before that). A program with nn is 3 to 7 KB larger, one with lib/ui between 3 KB smaller and 1 KB larger.

**What it costs.** The compiler compiling its sources of `d673ec9a` runs 0.25 % more instructions (15,064 to 15,101 M), `examples/regressions.my` 0.08 %. `build/myla` grows by 196 kB (1.5 %), 89 kB of it std.simd's text.

### Pictures

[[MYLA-2249]] and [[MYLA-1402]], measured 2026-12-27, before at `743be966`: the fastest of 14 runs (15 of the drawing), before and after in turn. A picture is a megapixel of `probes.py images`, in ms. The pixels are the same.

| [[lib/std/image/imgproc/imgproc.my]] | Before | After | Under Node, before | after |
| --- | --: | --: | --: | --: |
| `gaussian_blur`, sigma 2, RGB | 92.2 | 17.3 | 94.6 | 21.0 |
| the same, grey | 17.6 | 5.2 | 28.8 | 6.2 |
| the same, grey of 16 bits (the row pass only) | 23.0 | 16.5 | 36.3 | 26.2 |
| the same, RGB of `float32` | 104 | 70.8 | 139 | 82.9 |
| `resize` to 400 x 400, RGB | 13.3 | 6.5 | 21.2 | 7.4 |
| `resize` to 1500 x 1500, Lanczos, RGB | 88.6 | 40.2 | 118 | 44.5 |
| `resize` to 400 x 400, RGB of `float32` | 19.1 | 21.2 | 32.4 | 28.9 |
| `sobel`, grey | 5.6 | 2.5 | | |
| `harris`, grey | 94.5 | 63.3 | | |
| `ssim`, grey | 164 | 123 | | |
| `unsharp_mask`, RGB | 140 | 102 | | |
| `pyr_down`, RGB | 78.6 | 54.4 | | |

Much of the blur's gain is memory: it keeps one list of whole numbers as large as the picture where it had six. The row pass of a float `resize` stays plain: two rows at once, a lane each, took as long.

| [[lib/std/draw/draw.my]], 512 x 512 pixels, ns a pixel | Before | After |
| --- | --: | --: |
| a translucent fill over translucent pixels | 9.7 | 4.1 |
| `draw_image`, opaque RGBA | 15.3 | 0.55 |
| the same with opacity 0.5 | 17.6 | 2.3 |
| RGB; grey | 13.8; 12.9 | 2.0 |
| RGBA under a clip path | 17.0 | 6.9 |
| RGBA with alphas over translucent pixels | 21.3 | 5.8 |
| `end_layer`, an empty layer over an opaque picture | 0.78 | 0.30 |
| `end_layer`, a translucent one | 5.8 | 2.6 |

**The filters that led after that** ([[MYLA-2330]], measured 2026-12-27, before at `be42abe9`): the fastest of 49 runs (14 of the median), before and after in turn, under Node of 7. The pixels are the same.

| A megapixel, ms | Before | After | Under Node, before | after |
| --- | --: | --: | --: | --: |
| `median`, radius 2, grey | 81.8 | 2.6 | 90.3 | 5.1 |
| the same, RGB | 252 | 8.1 | | |
| `box_blur`, radius 2, RGB | 67.5 | 9.5 | 52.6 | 10.5 |
| `blend`, RGB | 55.0 | 7.9 | 43.6 | 8.3 |
| `convolve` 3 x 3, RGB | 57.7 | 8.5 | 51.4 | 12.2 |
| `pyr_down`, RGB | 55.4 | 8.5 | 49.9 | 12.7 |
| `unsharp_mask`, RGB | 101 | 22.5 | 104 | 34.9 |
| `harris`, grey | 66.6 | 16.6 | 55.7 | 29.2 |
| `ssim`, grey | 125 | 32.2 | 127 | 52.8 |
| `gaussian_blur`, RGB of `float32` | 74.1 | 25.0 | 88.0 | 41.3 |
| `sobel`, RGB of `float32` | 45.1 | 15.8 | | |
| `rotate` by 30°, RGB | 68.4 | 37.6 | 98.3 | 80.8 |
| `box_blur`, grey of 16 bits | 16.2 | 13.0 | | |

Most of it is memory: a filter keeps the rows it reads, not two to ten pictures of `float64`. The rest is four weights a pass over a row, `float64` to bytes with vectors, a division as a multiplication, and a sorting network for the median.

What leads in imgproc now, a megapixel in ms: `clahe` 38, `distance_transform` 44, `rotate` 33, `bilateral` 34, `ssim` 32, `to_hsv` RGB 26, `adaptive_threshold` 19, `unsharp_mask` 21.

**The conversions between samples and `float64`** ([[MYLA-2390]], measured 2026-12-27, before at `cc4dd294`), a megapixel in ms, the fastest of 21 runs in turn, other work on the machine: `blend` RGB 7.9 to 6.0, `convolve` 3 x 3 8.3 to 6.4, `gaussian_blur` of `float32` 23.6 to 21.8, `rotate` 35.3 to 32.5. A picture of 256 x 256 RGB in µs, x86-64 and Node:

| | Before | After | Node, before | after |
| --- | --: | --: | --: | --: |
| `pad`, bytes | 585 | 470 | 778 | 625 |
| `pad`, 16 bits | 1689 | 669 | 2291 | 754 |
| `pad`, `float32` | 665 | 545 | 1166 | 593 |
| `sharpen`, `float32` | 600 | 464 | 1181 | 700 |
| `gaussian_blur`, `float32` | 1280 | 1147 | 2273 | 1780 |

### Under Node

[[MYLA-2244]] and [[MYLA-2295]]: the same loops built for wasm32, run by Node 22 on the same machine (`probes.py simd_wasm`, `benchmarks/results/2026-12-26-simd-wasm.json`; the other columns in turn the same day). The *bodies* are what `std.simd` was on wasm32 before. *Vectors in locals* keeps the dispatch loop of D125; `std.simd` has the loops of [[selfhost/wasm_flow.my]] too. The last column is the plain loops since every function has those loops and locals ([[MYLA-2296]], below).

| wasm32, nanoseconds a step | Plain Myla | The bodies | Vectors in locals | `std.simd` | x86-64's `std.simd` | Plain, since [[MYLA-2296]] |
| --- | --: | --: | --: | --: | --: | --: |
| a row added, `float32` | 3.70 | 23.3 | 0.964 | 0.281 | 0.182 | 1.42 |
| four rows added | 1.77 | 10.3 | 0.346 | 0.141 | 0.089 | 1.15 |
| dot products, eight rows | 1.93 | 15.4 | 0.310 | 0.183 | 0.178 | 1.14 |
| blend of a pixel | 8.60 | 153 | 1.052 | 0.631 | 0.615 | 3.88 |
| RGBA to BGRX | | 93.9 | 0.947 | 0.421 | 0.305 | |
| `fade_and_add` | 3.94 | 23.6 | 0.928 | 0.306 | 0.181 | 1.76 |
| `fade_and_add_squares` | 4.32 | 25.1 | 0.920 | 0.320 | 0.185 | 2.46 |
| `step_down` | 11.8 | 36.1 | 0.751 | 0.555 | 0.526 | 7.02 |

The module is 176,080 bytes, 197,798 with the bodies.

#### Nested loops and locals for every function

[[MYLA-2296]], against `fdfab051` (2026-12-26, Node 22, both in turn on a machine that other work loaded, the fastest of 4; `benchmarks/results/2026-12-26-wasm-flow.json`). The programs of this page at `bench.json`'s `size`, seconds with Node's own start:

| wasm32 | Dispatch loop, cells | Nested loops, locals | |
| --- | --: | --: | --: |
| ackermann | 3.17 | 1.81 | 0.57 |
| binary_trees | 11.12 | 6.41 | 0.58 |
| closures | 2.44 | 1.30 | 0.53 |
| fannkuch | 2.93 | 1.39 | 0.47 |
| fib | 0.54 | 0.28 | 0.52 |
| game_of_life | 3.99 | 2.11 | 0.53 |
| mandelbrot | 2.02 | 1.17 | 0.58 |
| map_remove | 0.27 | 0.20 | 0.74 |
| n_body | 0.65 | 0.43 | 0.65 |
| quicksort | 1.70 | 0.91 | 0.54 |
| sieve | 2.19 | 1.28 | 0.58 |
| string_build | 1.59 | 1.04 | 0.66 |
| word_freq | 4.57 | 2.31 | 0.50 |

| | Before | After | |
| --- | --: | --: | --: |
| The compiler in wasm, `examples/regressions.my`, s with Node's start | 1.44 | 0.69 | 0.48 |
| The same, its own sources, s | 13.4 | 7.6 | 0.57 |
| The compiler's module, bytes | 13,595,483 | 12,555,742 | 0.92 |
| The playground's, bytes | 11,698,015 | 10,993,427 | 0.94 |
| `ui_todo.my` / hello, `myla build`, bytes | 3,519,998 / 22,528 | 2,831,144 / 15,365 | 0.80 / 0.68 |
| The playground checks `jpeg_decode.my`, ms | 164 | 78 | 0.48 |
| … runs it | 738 | 258 | 0.35 |
| … runs `nn_xor.my` | 2,225 | 744 | 0.33 |
| Depth of a recursion before `stack overflow`, Node's default stack | 7,324 | 8,300 | 1.13 |

`WebAssembly.validate` of the playground's module takes the same 13 to 20 ms; compiling all of it with V8's optimizing compiler took 5.1 to 5.4 s and takes 3.2 to 4.1. Our compiler runs 0.5 % fewer instructions for `regressions.my` to wasm32. What came in steps: the loops and locals alone take the compiler to 0.77 s for `regressions.my`; no frame for a function with nothing in memory, and only the locals a function names, to 0.69. Without the last a recursion went less deep than before (6,543).

## std.int's bit operations (2026-12-26)

[[MYLA-2240]], [[MYLA-2248]]: std.int's rotations, wide products and bit counts as instructions, and the library's hand-written ones replaced by them. x86-64, the fastest of 5 rounds of 9, before at `fdfab051`.

| | Before | After | |
| --- | --: | --: | --: |
| SHA-256, ms a MiB | 7.24 | 5.77 | −20 % |
| SHA-512, ms a MiB | 5.97 | 3.42 | −43 % |
| SHA-1, ms a MiB | 4.19 | 2.83 | −33 % |
| MD5, ms a MiB | 4.66 | 4.19 | −10 % |
| `Rng.next_u64`, ns | 3.95 | 3.52 | −11 % |
| `Rng.below`, ns | 8.48 | 5.97 | −30 % |
| `leading_zeros` and `trailing_zeros` of a word, ns | 6.42 | 1.11 | −83 % |
| `count_ones` of a word, ns (the body, copied into the loop) | 1.94 | 1.92 | |
| CRC-32, ms a MiB; 200 increments of a map's entries, ns each | 0.92; 57 | 0.92; 58 | |

CRC-32 goes by tables, and a map's hash rotated with a primitive already (`__rotl`). Interpreted, the four digests of 6,000 bytes take 0.47 s, 0.64 before: the interpreter rotates by itself. With the bodies it was 0.94.

## wasm32 under Node beside C (2026-12-31)

A first look, [[MYLA-270]], at `424726bf`: every benchmark built for wasm32 and run under Node 22 on the development container (4 cores of an Intel Xeon at 2.1 GHz, busy with other work). So these are milliseconds of **processor time**, not of the wall clock, the median of 3 runs, Node's start among them; good for the ratios, not for a comparison with the tables above. The times on hardware, aarch64's too, are for the first run of the `Benchmarks` workflow.

| Benchmark (size) | Myla | C, clang `-O2` | C + semantics, clang `-O2` | Same, clang `-O0` | Myla ÷ C + semantics | Myla's linear memory (÷ C + semantics) |
|---|---:|---:|---:|---:|---:|---:|
| ackermann (11) | 349 | 616 | 503 | 1,373 | 0.7× | 48 MB (6.0×) |
| binary trees (18) | 6,099 | 1,912 | 2,728 | 3,629 | 2.2× | 208 MB (5.2×) |
| closures (4,000,000) | 840 | 626 | 861 | 1,648 | 1.0× | 144 MB (2.0×) |
| fannkuch (10) | 1,160 | 616 | 695 | 2,009 | 1.7× | 48 MB (6.0×) |
| fib (36) | 162 | 105 | 102 | 226 | 1.6× | 48 MB (6.0×) |
| game of life (1,000) | 1,157 | 743 | 811 | 3,018 | 1.4× | 48 MB (4.8×) |
| mandelbrot (3,000) | 1,146 | 438 | 456 | 779 | 2.5× | 48 MB (6.0×) |
| map remove (32,000) | 89 | 54 | 79 | 109 | 1.1× | 48 MB (4.7×) |
| n body (1,000,000) | 293 | 146 | 143 | 654 | 2.0× | 48 MB (6.0×) |
| quicksort (1,000,000) | 1,023 | 325 | 422 | 1,297 | 2.4× | 112 MB (3.5×) |
| sieve (40,000,000) | 1,536 | 1,101 | 1,439 | 2,999 | 1.1× | 209 MB (1.5×) |
| string build (2,000,000) | 444 | 583 | 995 | 1,104 | 0.4× | 163 MB (2.3×) |
| word freq (5,000,000) | 1,203 | 398 | 606 | 1,655 | 2.0× | 194 MB (2.7×) |

- **Myla takes 1.4× the time of C with its semantics** on the geometric mean, and is ahead of clang's unoptimized code everywhere but on Mandelbrot and binary trees.
- **Furthest:** Mandelbrot, quicksort, binary trees, n body and word frequency, at 2.0× to 2.5×. Binary trees takes what C takes natively (in the first table above), and here 1.7× clang's `-O0`: why is [[MYLA-2577]].
- **Memory:** 48 MB is the least a Myla program has here, 8 MB a C one: the heap grows by 16 MiB chunks.

## How the first round went

The first round (fib, the sieve, binary trees) checked the method and needed two additions to `run.py`: user and system time and page faults, and names for valgrind's addresses. Instruction counts alone hid both large gaps of the round: the sieve's page faults, and binary trees running C's instruction count in 5.7× C's time. The second turned out to be `rep movsq` copying the three-word `Tree` at every match: a microcoded instruction that starts slowly, and which callgrind counts as one. Copying up to 8 words with moves fixed it ([[MYLA-246]]).

## Next

The owner weighs the results for D117 (4); [[MYLA-160]] goes on with the runtime's port, the IR's open points and a first backend. The benchmarks stay as a measure for each of the tasks above: rerun `run.py` before and after.
