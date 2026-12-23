# std.time

Measure how long something takes, and work with dates. There are two clocks: a stopwatch, `time.now()`, which only runs forward, and the calendar, `time.now_utc()`, which tells date and time.

```myla
import std.time as time

fun main() {
    let start = time.now()
    var sum = 0
    for i in 0..1000 { sum += i }
    print(start.elapsed() < time.seconds(10))

    match time.parse_rfc3339("2026-12-24T18:00:00Z") {
        Ok(t) => {
            print(f"{t.weekday()} {time.format_date(t)}")
            print(t.add(time.hours(30)).map((u) => f"{u}").unwrap_or("too late"))
        }
        Err(e) => print(f"{e}")
    }
    print(time.minutes(90))
}
// output:
// true
// Thursday 2026-12-24
// 2026-12-26T00:00:00Z
// 1h30m0s
```

To pause a program, use `await task.sleep(ms)` ([[Language/Standard-library/Task]]).

[TOC]

## The stopwatch

| Function | Gives |
| --- | --- |
| `now() -> Instant` | this moment |
| `now_ms() -> int64`, `now_ns() -> int64` | the stopwatch in milliseconds, nanoseconds; only differences mean something |

| Method of `Instant` | Gives |
| --- | --- |
| `elapsed() -> Duration` | the time since then |
| `since(earlier: Instant) -> Duration` | the time between two moments |
| `add(d: Duration) -> Instant` | a later moment |

## Durations

A `Duration` is a length of time. Make one with `nanos(n)`, `micros(n)`, `millis(n)`, `seconds(n)`, `minutes(n)` or `hours(n)`. Add, subtract and compare them with the operators.

| Method | Gives |
| --- | --- |
| `as_nanos()`, `as_micros()`, `as_millis()`, `as_secs() -> int64` | whole units, the rest cut off |
| `as_secs_f64() -> float64` | seconds with a fraction |
| `abs()`, `mul_int(k)`, `div_int(k)` | without the sign; times `k`; divided by `k` |

It prints as `1.5s`, `250ms` or `2h3m4s`. The longest is about 292 years.

## Dates

A `DateTime` is a date and time in UTC, with the fields `year`, `month`, `day`, `hour`, `minute`, `second` and `nanosecond`. It prints as `2026-12-24T18:00:00Z` and can be compared.

| Function | Gives |
| --- | --- |
| `now_utc() -> DateTime` | now |
| `date(year, month, day) -> Result<DateTime, TimeError>` | midnight of that day |
| `datetime(year, month, day, hour, minute, second, nanosecond) -> Result<DateTime, TimeError>` | that moment |
| `from_unix(secs: int64, nanos: int64) -> Result<DateTime, TimeError>`, `from_unix_ns(ns: int64) -> DateTime` | from the seconds or nanoseconds since 1970 |
| `is_leap_year(year: int) -> bool`, `days_in_month(year: int, month: int) -> int` | about the calendar |

| Method | Gives |
| --- | --- |
| `add(d: Duration) -> Result<DateTime, TimeError>` | that much later |
| `diff(other: DateTime) -> Duration` | the time from `other` to this |
| `weekday() -> Weekday` | `Monday` to `Saturday` and `Sunday`; `name()` and `number()` (1 to 7) |
| `day_of_year() -> int` | 1 to 366 |
| `to_unix() -> int64`, `to_unix_ns() -> Result<int64, TimeError>` | since 1970 |

## Dates as text

| Function | Text |
| --- | --- |
| `format_date(t)` | `2026-12-24` |
| `format_rfc3339(t)`, `format_rfc3339_millis(t)` | `2026-12-24T18:00:00Z`; with three digits of a second |
| `format_iso8601_basic(t)` | `20261224T180000Z` |
| `parse_rfc3339(s) -> Result<DateTime, TimeError>` | reads `2026-12-24T18:00:00Z`, also with a fraction or an offset such as `+01:00` |
| `parse_iso8601(s) -> Result<DateTime, TimeError>` | reads that and shorter forms: a date alone, no seconds, no separators |

For another layout, build it from the fields: `f"{t.day:02}.{t.month:02}.{t.year}"`. Dates in a language's own style are on [[Language/Standard-library/I18n]].

A `TimeError` (`message()` says it in words) is `Syntax(position)`, `Field(name)` (such as a month 13) or `OutOfRange` (years 1 to 9999 only).

## Pitfalls

- **Everything is UTC.** Time zones aren't supported. An offset in a text is applied while reading.
- **Measuring with `now_utc()`** can go wrong when the system's clock is set. Use `now()`.
- **`time.date(…)` gives a `Result`**, because 30 February doesn't exist.
- **A month later** isn't a duration: compute with the fields and `days_in_month`.

## See also

[[Language/Standard-library/Task]], [[Language/Standard-library/Bench]], [[Language/Standard-library/I18n]].
