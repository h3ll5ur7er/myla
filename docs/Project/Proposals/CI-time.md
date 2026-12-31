# CI time

Where the time of a CI run goes and what to do about it. The owner's question of 23 December 2026; measured on 23 and 24 December, on the runs of `f04fdfd4` (pull request 99), `469c11bc` (master) and others ([[MYLA-2050]]). The workflow is unchanged; what is changed already is said under each step. Part of [[Project/Proposals]].

[TOC]

## The answer

**One job decides the wall clock:** `burn-arm64`, the whole burn suite on one aarch64 runner. It took 71 to 72 minutes in each of the last five finished runs, and it is stopped at 75. Everything else is done after 56 minutes, everything but the three native burn jobs after 22. Waiting for a runner takes seconds, installing packages about a minute, the bootstrap half a minute to a minute. The hour is tests.

**Three causes make it that long:**

- **Everything on one machine.** The suites are 13,000 seconds of work for four cores.
- **aarch64 code is slow.** The same suites are 5,500 seconds on the x86-64 runner. Our aarch64 back end keeps every value in memory ([[MYLA-1021]]).
- **Waste.** The last 21 minutes ran one suite at a time: `test_wasm` alone for 14, because suites started in the order of their names, then `test_http` alone for 6.5, of which 5 were spent waiting for test servers to run out of time.

**What to expect** for a pull request that changes the toolchain, in minutes:

| | Wall clock | Runner minutes | |
| --- | --: | --: | --- |
| Today | 72 | 229 | measured |
| After step 1 (done on this branch) | about 53 | about 172 | computed |
| After step 2, the burn jobs in shards | about 18 | about 189 | computed |
| After step 3, no qemu and Wine | about 18 | about 167 | computed |

A pull request that changes only texts, the website or the editor extension would take about 7 minutes with step 4 (an estimate); today it takes 72 as well.

"Computed" is the schedule of `scripts/test-target.py` replayed with the times each suite took in CI. The same replay of today's order gives 4,229 s for the aarch64 job, which took 4,230. The new times of the suites that step 1 changed are scaled from local runs, so a real run may be off by a few minutes.

## Where the time goes

Run 51433458152, the green one of pull request 99, seconds for each job:

| Job | Queue | Set-up | Bootstrap | Tests | Ends after, min |
| --- | --: | --: | --: | --: | --: |
| `burn-arm64` | 6 | 80 | | 4,230 | **72.0** |
| `burn-windows` | 3 | 24 | | 3,335 | 56.1 |
| `burn` (Linux x86-64) | 3 | 68 | | 1,866 | 32.4 |
| `targets`, Windows under Wine | 3 | 53 | | 1,024 | 18.1 |
| `targets`, aarch64 under qemu | 3 | 25 | | 1,026 | 17.6 |
| `bootstrap-arm64` | 6 | 19 | 74 | 652 | 12.5 |
| `targets`, wasm32 | 3 | 60 | | 391 | 7.6 |
| `windows` (after `windows-build`) | 3 | 11 | | 143 | 4.2 |
| `bootstrap-windows` | 3 | 19 | 40 | 163 | 3.8 |
| `website` | 3 | 37 | 14 | 101 | 2.6 |
| `windows-build` | 3 | 16 | | 73 | 1.6 |
| `vscode-extension` | 4 | 49 | 17 | 16 | 1.5 |
| `wasm-page` | 3 | 26 | | 18 | 0.8 |
| `bootstrap` | 3 | 4 | 16 | 6 | 0.5 |
| `board` | 3 | 4 | | 1 | 0.2 |

Other runs, minutes. The Linux job took 54 and 67 minutes before it ran its suites in parallel (`f04fdfd4`).

| Run | Wall clock | Runner minutes | aarch64 | Windows | Linux |
| --- | --: | --: | --: | --: | --: |
| 51447907580, master, `469c11bc` | 71.9 | 245 | 71.8 | 48.6 | 37.3 |
| 51448060372, a dependency of the extension | 72.1 | 234 | 72.0 | 56.4 | 36.1 |
| 51448098828, a dependency of the website | 72.1 | 227 | 72.0 | 46.9 | 42.5 |
| 51412147589, `b4ba0c1c` | 75.7 | 268 | 71.1 | 55.8 | 75.3, stopped |
| 49467139769, 15 December | 54.0 | 190 | 46.0 | 27.5 | 53.9 |
| 47711218580, 6 December | 67.2 | 215 | 46.4 | 34.7 | 66.8 |

- **The suite grows quickly.** The aarch64 job went from 46 to 72 minutes in two weeks, with 19 new suites, most of them the UI's. In November the whole suite took 5 minutes in one process.
- **The cache of `build/test-tools` hardly matters.** A run without it builds the tools in the first 45 s on aarch64, 20 s on Windows and 10 s on Linux.
- **Runners are at hand.** Three runs overlapped on 23 December with 36 jobs at once; the longest wait was 23 s.

### Inside the burn jobs

The longest suites, seconds as each ran beside three others:

| Suite | aarch64 | Windows | Linux | What it is |
| --- | --: | --: | --: | --- |
| `test_test_native` | 1,236 | 1,075 | 472 | mostly every module of the standard library tested, interpreted and natively |
| `test_ui`, `test_ui_b` | 1,862 | 1,037 | 576 | the UI's tests, interpreted |
| `test_ui_native`, `_b` | 1,152 | 627 | 400 | the same, natively |
| `test_wasm` | 1,083 | 860 | 431 | three quarters: every example in the interpreter, which runs in a wasm module |
| `test_std_modules` | 939 | 863 | 324 | every module of the standard library tested, interpreted and natively |
| `test_genbeya_lite` | 889 | 557 | 308 | the sample program's tests and pictures |
| `test_lsp` | 595 | 432 | 211 | |
| `test_doc_blocks` | 592 | 593 | 200 | every example of the documentation |
| `test_std_cache` | 414 | 308 | 114 | |
| `test_http` | 398 | 377 | 352 | about 300 s of it waiting |
| All 167 | 13,062 | 10,207 | 5,462 | 73 to 77 % of what four processes could do |

What the processors do, from samples of a whole local run (x86-64, every 0.25 s; the machine was shared): `myla test` 41 %, the programs built by the tests 13 %, Node 9 %, `myla interp` 8 %, `myla build` 7 %, Python 5 %, qemu 4 %, clang and `as` 6 %.

- **Most of it is the interpreter.** Interpreting the UI's 124 test files takes 694 s of processor time; checking them is only 84 of that, and building and running them natively takes 381. Two files, `memo_test.my` and `contrast_test.my`, are a sixth of the interpreted time.
- **Five examples with a window are slow to interpret,** because painting is: `ui_settings.my` alone takes 26 s natively interpreted and 75 s inside wasm. `test_wasm`'s page test ran every example that way.
- **A cache for built test programs is not worth building.** All of `myla build` is 7 %, and only a part of those builds repeat.

## The plan

Ranked by minutes of wall clock for the effort, and in the order to do them.

### 1. No waiting and no repeating (done on this branch)

About 19 minutes off the aarch64 job, 15 off Windows and 9 off Linux, computed. Nothing that is checked changes.

- **`test_http` ends its servers when a test is done** ([[MYLA-2051]]). Each test server ran for a fixed time, 4 to 30 seconds, twice for each test. It now also stops when it is asked to, the same way as when its time runs out. The suite took 376 s before and 109 to 120 after, on the same machine: about 4 minutes less for the Linux, aarch64 and Windows jobs each, and for the qemu and Wine ones.
- **The standard library's modules are tested once** ([[MYLA-2052]]). `test_test_native` ran each of them interpreted and natively to compare the two reports, and `test_std_modules` ran each of them interpreted and natively to see that they pass. One suite now does both with the same runs: 820 s of processor time before, 486 after.
- **The longest suites start first** ([[MYLA-2053]]), by a table of their times ([[tests/burn/_weights.py]]). The UI's interpreted suites are three instead of two uneven ones, and `test_wasm`'s page test is a suite of its own.
- **Each run says where its time went:** a suite's processor time beside its seconds, and the 40 slowest tests at the end.

### 2. The burn jobs in shards ([[MYLA-2054]])

`burn-arm64` as four jobs, `burn-windows` as three, `burn` as two. `scripts/test-target.py host --shard 2/4` is there and tested; the workflow's change is [[docs/Project/Proposals/CI-time-1-shards.patch]].

| | 1 job | 2 | 3 | 4 | 5 |
| --- | --: | --: | --: | --: | --: |
| aarch64, the longest shard's tests, s | 3,116 | 1,573 | 1,109 | **967** | 939 |
| Windows | 2,427 | 1,253 | **1,027** | 892 | 863 |
| Linux | 1,314 | **705** | 506 | 418 | 334 |

- **Saves** about 35 minutes on top of step 1: 72 to 18 with both.
- **Costs** about 1.5 minutes of set-up for each further job, and 21 jobs in a run instead of 15.
- **Risk:** low. Each suite is in exactly one shard, which `tests/burn/test_test_target.py` checks for 1 to 8 shards. Fewer jobs would hit the 75 minutes again soon.
- **Beyond four** the longest suite is the limit (`test_std_modules`, 939 s on aarch64); splitting it comes first then.

### 3. qemu and Wine leave CI ([[MYLA-2055]])

D296 decided this on 19 November, for when the native jobs had been green for a while. They have run for a month. Saves no wall clock but runner minutes, 36 for each run today and about 22 after step 1, and Wine's own failures. The change is [[docs/Project/Proposals/CI-time-2-no-emulators.patch]].

- **Gives up:** the 50 suites in those two environments. Every one of them also runs natively in `burn-arm64` and `burn-windows`.
- **Evidence:** since the native Windows job began, the Wine job failed twice: on 28 November by a message of Wine's own about its prefix, and on 2 December together with the native job. The qemu job didn't fail.
- **Stays:** wasm32 under Node, and Wine in the Linux burn job for `test_windows` and `test_debug_info`.

### 4. Only what a change can break ([[MYLA-2056]])

A first job looks at the changed files. If all of them are in `docs/`, `tasks/`, `learn/`, `website/` or `vscode-extension/`, only the jobs of those run: the board, the website, the extension, and one Linux job with the eleven suites that read them. Any other file runs everything, and so does every push to master. The change is [[docs/Project/Proposals/CI-time-3-changes.patch]].

- **Saves** about 65 minutes for such a pull request even before step 2. Three of the last ten finished runs were dependency updates of this kind, 217 runner minutes each on average.
- **Gives up:** the documentation's examples are then built on Windows and aarch64 only after the merge, by master's run.
- **Not needed with it:** a rule in the repository's settings. No check is required for a merge today, so a job that doesn't run can't block one.

### 5. Less work in the slow suites (built)

Built on 24 and 25 December, after steps 1 to 4 and [[MYLA-1021]] had landed. By then a pull request's run took 17.7 minutes (51687756402). [[MYLA-1021]], registers for aarch64, had halved that machine's jobs and more: 5 to 8 minutes where they took 11 to 17. **Linux and Windows are what a run waits for now.**

- **One harness for many files** ([[MYLA-2057]]). `myla test a.my b.my … --native` builds the harnesses of all the files as the modules of one program, and runs it once for each file. The report of each is what its own run prints: compared on the UI's 124 files (1,175 cases) and on the 43 files of `examples/genbeya_lite` (standard error too), byte for byte. A file that doesn't compile fails alone.
- **The interpreter's wasm module on one machine** ([[MYLA-2058]], D652). Every example on x86-64 Linux, eight on aarch64 and Windows, and a job `play-module` that holds their module to Linux's. The compiler writes the same 58 MB of assembly on the three; with the same clang the module is the same bytes too.
- **The bootstrap jobs' examples four at once** ([[MYLA-2059]]).
- **The documentation's examples in three suites** ([[MYLA-2385]], 27 December), and each checked once less, since the interpreter checks a program itself. The longest single test, 243 s on Linux and 519 on Windows, is now three of about a third of that.
- **The shards by each machine's own times** ([[MYLA-2054]]). One table scaled for the three machines no longer fitted. A shard's length also counts its longest suite and what must run alone.

Processor time here on x86-64, before and after, the same tests:

| | Before, s | After, s |
| --- | --: | --: |
| The UI's files natively (`test_ui_native`) | 433 | 152 |
| `examples/genbeya_lite`, its project natively | 213 | 95 |
| The library's 92 modules natively (part of `test_std_modules`) | 44 | 24 |

What is left of the UI's 152 s is mostly checking each file alone, about 0.65 s each, which is what keeps its errors its own.

The burn jobs' longest shard, in seconds of tests. The second column is the replayed schedule with the suites' times of the runs 51687756402 and 51690215611, those of the changed suites worked out from the table above; only a run in CI can confirm it:

| | Measured, the two runs | Predicted, each shard |
| --- | --: | --- |
| Linux, 2 shards | 936 and 776 | 728, 730 |
| Windows, 3 shards | 1,005 and 921 | 664, 632, 607 |
| aarch64, 4 shards | 363 and 475 | 226, 238, 214, 249 |

With their set-up of up to 90 s a pull request would take about 14 minutes, set by Linux, and half a minute more for the `play-module` job, which waits for the others.

**Next, a decision:** Linux in three shards (578, 534, 488 s predicted) and aarch64 in two (434, 436) are one job fewer and about 12 minutes, set by Windows. D649 has the numbers of shards as they are.

**On 27 December** (run 52128990657, 14.4 minutes) Windows set the length: `test_std_modules` alone took 810 s there, a shard's whole time ([[MYLA-2386]]). The schedule replayed with that run's times and [[MYLA-2385]], the longest shard's tests in seconds:

| | 2 shards | 3 | 4 | 3, `test_std_modules` halved | 4, halved |
| --- | --: | --: | --: | --: | --: |
| Linux | 720 | 480 | 468 | 480 | 360 |
| aarch64 | 415 | 282 | 261 | 277 | 208 |
| Windows | 998 | 822 | 810 | 665 | 499 |

Linux is the longest in other runs: 986 s of tests in 52138865097, on slower runners, where three shards would have taken 540. So Linux in three and aarch64 in two, as proposed (D707), are worth it now. The last two columns are how it is since [[MYLA-2386]], built the same day; Windows in four as well then gives about 10 minutes, with the nine burn jobs there are today (D864).

### The longest suites, replayed

On 27 December, with Linux in three shards, aarch64 in two and Windows in four, two runs took 12 and 13 minutes ([[MYLA-2410]]). The longest suites were `test_wasm_page` (424 and 310 s on Linux) and `test_ui` (301 and 458 on Linux, 407 and 458 on Windows). The longest shard's tests in seconds, computed from both runs after taking out how fast each runner was:

| | Linux | aarch64 | Windows |
| --- | --: | --: | --: |
| Shards today | 3 | 2 | 4 |
| Before | 512 | 372 | 492 |
| `test_wasm_page` in two, the UI's in four even suites ([[MYLA-2412]], [[MYLA-2413]]) | 514 | 372 | 494 |
| and `test_lsp` without its second run ([[MYLA-2411]]) | **503** | **363** | **485** |
| One shard more, before | 444 | 249 | 463 |
| One shard more, after | **383** | **243** | **407** |

- **No suite bounded a shard:** the work of each shard was more than its longest suite. The splits alone gain nothing with today's shards. They are what makes one more worth it: a fourth shard for Linux gains 68 s without the changes and 120 with them, a fifth for Windows 29 and 78.
- **Less work is what counts now.** `test_lsp` ran every scenario against two builds of the server that are the same code. That was 107 of its 233 s of processor time here.
- **The rest is the runner.** In both runs one Linux shard ran on a machine about 1.27 times as slow as the run's middle: 633 and 711 s, the others 415 to 468.
- **`test_http` runs alone** for 80 to 130 s while three processors wait: about 20 s of each Linux shard, if it could be shared.

**A decision for later:** Linux in four shards, and Windows in five, about 2 minutes and 80 s less of their tests, for one job more each. A run gets shorter only with both: they take about as long as each other.

### Considered and not recommended

- **A fast tier on each push, Windows and aarch64 only before the merge.** In 6 of the last 11 runs with failing tests the Linux burn job was green, and Windows or aarch64 found the problem. A slow tier would tell us that later, and with shards it isn't needed for the time.
- **Building the tools once and passing them on.** Saves 10 to 45 s of a job and makes the jobs wait for one another.
- **Caching the packages.** The installs take 8 to 66 s. In November GitHub's mirror was slow for a day (37 minutes); a cache would help on such a day only. (Built since, [[MYLA-2515]]: such days came again, 821 s on 2026-12-28, and the `.deb` files of each group are cached.)
- **Larger runners.** They cost money, also for public repositories; the standard ones are free. Shards give the same for nothing.
- **Cancelling runs that a newer push replaces** is in place already.

## Measuring again

```bash
python3 scripts/ci_times.py --last 5                          # each job's queue, set-up, bootstrap and tests
python3 scripts/ci_times.py --suites 51433458152              # the burn jobs' suites
python3 scripts/ci_times.py --shards 4 --job "aarch64 (native" 51433458152    # a job's shards together, cut into 4
python3 scripts/ci_times.py --last 5 --weights                 # tests/burn/_weights.py, a table a machine
```

They read GitHub through `gh api` and change nothing. The computed columns above replace the times of the suites that step 1 changed. On aarch64: `test_http` 155 s, `test_test_native` 360, `test_ui`, `_b` and `_c` 639, 499 and 723, `test_wasm` 271, `test_wasm_page` 812 (`--as test_http=155` and so on).

Two things found on the way:

- **The page test was near its limit.** Node had 600 s for all examples and needed an estimated 560 to 600 on aarch64. It has two runs of 600 s now ([[MYLA-2053]]).
- **Two weak spots of `test_http`** ([[MYLA-2061]]), mended: a server's fixed time could end in the middle of its test on a busy machine, and a count of its sockets included its standard input where that was a socket.
