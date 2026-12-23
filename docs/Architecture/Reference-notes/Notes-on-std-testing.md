# Notes on std testing

What [[Architecture/Reference-notes]] describes, for the pages named below.

[TOC]

## Test

From [[Language/Standard-library/Test]].

**std.test**

- What a test function needs beyond `#test` (D162, [[MYLA-304]], [[Language/Attributes-and-testing#test-functions]]). Every failure is a runtime error, as `assert`'s is: the case fails the way a program fails, and `myla test` is the one place that goes on after one.
- The four checks report their caller's position (`#track_caller`, [[MYLA-628]]): a program run with `myla run` that uses them, a check in a script, fails at the line that called `expect_eq`, not inside std.test.
- `temp_dir() -> str`: A fresh, empty directory for the running case under `$TMPDIR` (else `/tmp`; on Windows `%TEMP%`, std.fs's `temp_root`, [[MYLA-728]]); each call gives another, and the runner removes them all when the case ends, passed or failed. A runtime error outside a case (`myla run`). It is `std.fs`'s `make_temp_dir_in` in the case's scratch root: `d` and 16 random hexadecimal digits, mode 0700 ([[MYLA-339]])
- `program() -> str`: The path of the project's program, which `myla test` builds before the files of `tests/` run ([[MYLA-306]]); a runtime error elsewhere
- The printable primitives count as implementing `Format` for a bound (`expect_eq(3, 4)`); a value `==` doesn't compare (an `Option`, a `Result`, a list) is checked with `expect` on a `match`, or taken apart with `?` in a test function returning `Result<(), E>`. The module's other public functions (`Case`, `case_index`, `from_index`, `record_head`, `reporting`, `child_done`, `case_begin`, `case_end`, `cut_run`, `run_in_children`, `report_inline`, `summary`, `end`, `case_detail`, `case_outcome`, `case_lines`, `fail_line`, `Record`, `record_in`, `repr_str`, `repr_float`, `without_module_ids`, `tool_mode`, `watch_mode`, `timed_out`, `Timed`, `output_within`) are the runner of the harness `myla test --native` builds ([[Language/Attributes-and-testing#native-runs]]), not for programs: a child reports its case in a record on stderr framed with the run's nonce (D191, [[MYLA-547]]), `\u{1}myla-<nonce>\u{1}` then `P:0;` (passed), `F:<n>;<detail>`, `E:<n>;<message>` (a runtime error, which std.rt writes) or `X:<status>;` (an `exit`), and `B:0;` on both streams before each case of a run `--from <n>`. A case runs for at most MYLA_TEST_TIMEOUT's seconds, which `myla test --timeout` sets (D259): `output_within` runs a child so, its process group killed on Linux as it ends or passes the limit, `myla test` runs a wasm32 harness through it too (the limit counted from each `B:0;`). On Linux the runner starts a watcher beside the cases, `<harness> --watch-groups` (`watch_mode`, [[MYLA-819]]): in a group of its own, not dying with the runner, it is told on its input which case's group runs (`output_within`'s `watch`), and when that input ends, the runner having died, it kills that group, whose processes the case's own death left.
- **The test tool** ([[MYLA-727]]). A case that starts processes needs a child every target with processes has, Windows too, where Linux's `cat`, `sh` and `head` aren't: the program that runs the cases, in a mode of its own, `<program> --test-tool <step>…`. Natively it is the harness, whose runner gives each case's child its own path as `MYLA_TEST_TOOL`; interpreted it is `myla` itself (`myla --test-tool …`); both call `tool_mode` first, and a case finds the program with the primitive `__test_tool()` ([[Language/Standard-library/Rt]]), under `MYLA_TEST_EMULATOR`'s emulator where the harness runs under one (qemu-user starts no child under itself). Its steps run in order, then it ends with 0: `cat` (its input to its output, a piece at a time, to the end), `upper` and `a-for-nul` (the same, ASCII's lowercase letters uppercase, each zero byte an `a`), `head <n>` (the first `n` bytes), `count` (the input's length in bytes and a newline, as `wc -c`), `line` (a line of the input without its newline), `out <text>` and `err <text>`, `zeros <n>` and `err-zeros <n>` (zero bytes), `sleep <ms>` and `exit <n>`; a write to a pipe nobody reads ends it quietly, as by SIGPIPE (D146). std.process's own cases start it (`tool` in [[lib/std/process.my]]).

## Bench

From [[Language/Standard-library/Bench]].

**std.bench**

- Timing a closure over repeated runs ([[MYLA-403]]): a warm-up, then runs timed with [[Language/Standard-library/Time]]'s monotonic clock, and a `Report` with the minimum, the median and the spread, printed on one line. The module imports `std.time` and `std.list`.
- The closure can be a block after the call (D320), one expression or a body whose last expression is the result:
- A closure that returns nothing is timed too: `T` is then `()` ([[MYLA-426]]; `()` is a type argument since [[MYLA-417]]), so `bench.run("step", () => step())` for a `fun step()` and `bench.run_n("sort", 10, () => { let ys = xs.sorted() })` work as a closure with a value does.

### How it works

- **The warm-up and the batch.** Reading the clock takes about 140 ns natively on x86-64 (`__clock_ns` is a system call, measured with `bench.run` itself, 2026-11-09, `29ed3db`), so a run of one call of a cheap closure would mostly time the clock. Before the timed runs, `f` is called in batches of 1, 2, 4, … calls until one batch takes a millisecond; that is the warm-up (caches, the allocator's free lists, the branch predictors), and the batch is how many calls each timed run makes. A run then reads the clock twice for a millisecond of work. The batch is at most 2^24 calls.
- **The runs.** `run` makes runs until a second has passed, at least 5 and at most 1000; so a closure that takes longer than 200 ms takes 5 runs and the warm-up's call. `run_n` makes exactly its runs and `run_for` runs until its budget is spent, both after the same warm-up.
- **Keeping the work.** Every result of `f` goes to `black_box`. Native code inlines only small functions of the caller's own module ([[Architecture/IR]], [[selfhost/inline.my]]) and calls a closure indirectly, so nothing the closure computes is dropped today; `black_box` is where a later optimiser has to stop. A closure that computes a value and drops it should give it to `black_box` itself: `() => { let x = work(); return bench.black_box(x) }`.
- **A clock that doesn't move.** Under `MYLA_TIME=virtual` the interpreter's clock moves only when tasks sleep. A batch of 1024 calls that took no time ends the warm-up with a batch of 1, every time is 0, and `run` stops at 1000 runs.
- **The interpreter** times the same way, but a call there costs about 10 µs (2026-11-09, `29ed3db`), so its times say how long the interpreter takes, not how fast the code is: measure natively (`build/myla build`), with `--checked` off as a release build has it.

Measured natively on x86-64 with `bench.run` (2026-11-09, `29ed3db`):

| Closure | Median | Runs |
| --- | --- | --- |
| `() => 0` | 2.66 ns | 719 runs of 524288 calls |
| `() => time.now_ns()` | 146 ns | 810 runs of 8192 calls |
| `() => fib(10)` | 400 ns | 604 runs of 4096 calls |
| `() => fib(20)` | 50.8 µs | 615 runs of 32 calls |
| `() => xs.sorted()`, 1000 `int`s | 28.7 µs | `run_n`, 20 runs of 64 calls |
