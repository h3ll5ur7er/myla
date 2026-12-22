# std.bench

Measure how fast a piece of code is. The module runs it many times and reports the shortest and the middle time, so that one slow run doesn't mislead you.

```myla
import std.bench as bench
from std.bench import Report

fun fib(n: int) -> int {
    if n < 2 {
        return n
    }
    return fib(n - 1) + fib(n - 2)
}

fun main() {
    let r: Report = bench.run_n("fib 15", 10, () => fib(15))
    // fib 15  min 4.10 µs  median 4.32 µs  ±1.9%  (10 runs of 256 calls)
    let line = r.line()
    print(line[:11])
    print(r.runs)
    print(r.min <= r.median && r.median <= r.max)
    print(bench.duration_text(1234567.0))
    let words = ["b", "a", "c"]
    let s = bench.run_n("sort", 3, () => words.sorted())
    print(s.times.len())
}
// output:
// fib 15  min
// 10
// true
// 1.23 ms
// 3
```

| Function | Result |
| --- | --- |
| `run<T>(name: str, f: () -> T) -> Report` | `f` timed over runs for about a second: at least 5, at most 1000 |
| `run_n<T>(name: str, n: int, f: () -> T) -> Report` | `f` timed over `n` runs (at least one) |
| `run_for<T>(name: str, budget: time.Duration, f: () -> T) -> Report` | `f` timed over runs until `budget` has passed, at least one (`bench.run_for("parse", time.millis(200), f)`) |
| `black_box<T>(v: T) -> T` | `v`, through a call the compiler doesn't see through, so the work that made it isn't dead code |
| `summary(name: str, batch: int, totals: [int64]) -> Report` | A report from times you measured yourself: each run made `batch` calls and took that many nanoseconds in all |
| `duration_text(ns: float64) -> str` | Nanoseconds with three significant digits and a unit: `12.3 ns`, `1.23 µs`, `123 ms`, `4.50 s` |

The closure can be a block after the call, one expression or a body whose last expression is the result:

```myla
import std.bench as bench

fun main() {
    let xs = [5, 3, 8, 1]
    let r = bench.run_n("sort", 3) { xs.sorted() }
    let t = bench.run_n("sum", 2) {
        var s = 0
        for x in xs { s += x }
        bench.black_box(s)
    }
    print(r.runs + t.runs)
}
// output:
// 5
```

A closure that returns nothing is timed too: `T` is then `()`, so `bench.run("step", () => step())` for a `fun step()` and `bench.run_n("sort", 10, () => { let ys = xs.sorted() })` work as a closure with a value does.

`struct Report { name: str, runs: int, batch: int, times: [float64], min: float64, median: float64, max: float64, spread: float64 }`: the times are nanoseconds a call of the closure, `times` each run's in the order of the runs (its time divided by the `batch` calls it made). `spread` is the median absolute deviation, the median of the runs' distances from the median: one slow run (a page fault, another process taking the CPU) moves neither it nor the median much, where it moves a mean and a standard deviation. `r.line()` is the report on one line, the spread as a percentage of the median, and `f"{r}"` the same (`Format`):

```text
fib 20  min 45.9 µs  median 50.8 µs  ±4.4%  (615 runs of 32 calls)
```

## Pitfalls

- **Build the program for real numbers**: `myla build`, then run it. `myla interp` measures the interpreter.
- **Work whose result nobody uses** may be left out by the compiler. Let the function return its result, or wrap it in `black_box`.
- **Compare only measurements from the same machine**, close in time.

## See also

[[Language/Standard-library/Time]], [[Language/Standard-library/Test]].
