# std.bench

Measure how fast a piece of code is. The module runs it many times and reports the shortest and the middle time, so that one slow run doesn't mislead you.

```myla fragment
import std.bench as bench

fun main() {
    let words = ["pear", "fig", "apple"]
    print(bench.run("sort three words", () => words.sorted()))
}
```

```text
sort three words  min 45.9 ns  median 50.8 ns  ±4.4%  (615 runs of 16384 calls)
```

- **min** is the shortest time for one call, **median** the middle one. Compare medians.
- **±** says how much the times differ. A large number means that something else disturbed the measurement.
- A quick function is called many times in each run, because a single call is too short to measure.

[TOC]

## Measure

| Function | Runs |
| --- | --- |
| `run<T>(name: str, f: () -> T) -> Report` | for about a second: 5 to 1000 runs |
| `run_n<T>(name: str, n: int, f: () -> T) -> Report` | `n` times |
| `run_for<T>(name: str, budget: Duration, f: () -> T) -> Report` | until the time is up: `bench.run_for("parse", time.millis(200), f)` |

The code to measure can also stand in a block. Its last line is the result:

```myla
import std.bench as bench

fun main() {
    let r = bench.run_n("sum", 3) {
        var sum = 0
        for i in 0..1000 { sum += i }
        bench.black_box(sum)
    }
    print(r.runs)
    print(r.min <= r.median && r.median <= r.max)
}
// output:
// 3
// true
```

`black_box<T>(v: T) -> T` gives its value back unchanged, but the compiler can't look inside. Without it, the compiler may leave out work whose result nobody uses.

## The report

Print a `Report`, or call `line()`, to get the line shown above. For your own evaluation it has these fields, all times in nanoseconds for one call:

| Field | Is |
| --- | --- |
| `name: str` | the name you gave |
| `min`, `median`, `max` | the shortest, middle and longest time |
| `spread: float64` | how far the runs typically are from the median |
| `runs: int`, `batch: int` | how many runs; how many calls in each |
| `times: [float64]` | the time of every run |

| Function | Does |
| --- | --- |
| `duration_text(ns: float64) -> str` | a time to read: `1.23 ms` |
| `summary(name: str, batch: int, totals: [int64]) -> Report` | a report from times you have measured yourself, each for `batch` calls |

## Pitfalls

- **Build the program for real numbers**: `myla build`, then run it. `myla interp` measures the interpreter.
- **A time of almost nothing** means that the compiler has left the work out. Return the result, or use `black_box`.
- **Compare only measurements from the same machine**, close in time.

## See also

[[Language/Standard-library/Time]], [[Language/Standard-library/Test]].
