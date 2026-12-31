# std.time

Measure how long something takes, and work with dates. There are two clocks: a stopwatch, `time.now()`, which only runs forward, and the calendar, `time.now_utc()`, which tells date and time. Clocks in Zürich, New York or wherever the program runs are in [[#time-zones]].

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

A `DateTime` is a date and a time of day, in UTC unless it is a `Zoned`'s `local` ([[#time-zones]]), with the fields `year`, `month`, `day`, `hour`, `minute`, `second` and `nanosecond`. It prints as `2026-12-24T18:00:00Z` and can be compared.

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
| `at_offset(seconds: int, abbreviation: str = "") -> Zoned` | this moment on a clock that many seconds ahead of UTC |

## Time zones

`std.time.zone` tells what the clocks of a place show. What time is it in Zürich?

```myla
import std.time as time
import std.time.zone as zone

fun main() {
    let zurich = match zone.named("Europe/Zurich") {
        Ok(z) => z
        Err(e) => {
            print(f"{e}")
            return
        }
    }
    let now = zurich.at(time.now_utc())
    print(now.local.year >= 2026)

    // the same for a moment we know
    let party = zurich.at(time.parse_rfc3339("2026-07-04T18:30:00Z").expect("a date"))
    print(party)
    print(f"{party.local.weekday()}, {party.local.hour}:{party.local.minute:02} {party.abbreviation}")
}
// output:
// true
// 2026-07-04T20:30:00+02:00
// Saturday, 20:30 CEST
```

`zone.local()` is the zone the system is set to: `zone.local().at(time.now_utc())` is the time on the wall where the program runs.

Three things are kept apart:

- **A moment**, the same everywhere: a `DateTime` in UTC.
- **A zone**, the rules of a place's clocks: a `Zone`.
- **A moment in a zone**: a `Zoned`, with `time` (the moment in UTC), `local` (the date and time on the wall, a `DateTime` too), `offset` (seconds ahead of UTC) and `abbreviation` (`CEST`, or `+0545` in a place without a name for it). It prints with its offset.

| Function | Gives |
| --- | --- |
| `local() -> Zone` | the system's zone; UTC if the system doesn't say |
| `named(name: str) -> Result<Zone, ZoneError>` | a zone by its name in the time zone database: `Europe/Zurich`, `America/New_York` |
| `utc() -> Zone`, `fixed(seconds: int) -> Zone` | UTC, or always that many seconds ahead of it; no database needed |
| `from_tzif(name: str, b: [uint8]) -> Result<Zone, ZoneError>` | from the bytes of a file of the database |

| Method of `Zone` | Gives |
| --- | --- |
| `at(t: DateTime) -> Zoned` | what the clocks show at a moment in UTC |
| `from_local(local: DateTime) -> Zoned` | the moment they show a date and time |
| `readings(local: DateTime) -> Readings` | every moment they show it |

`named` and `local` read a file. Call them once and keep the `Zone`; its field `name` says which it is.

### Dates and times in a zone

An appointment is at 9 on the wall, not every 168 hours. So count in local dates, then ask the zone for the moment:

```myla
import std.time as time
import std.time.zone as zone

fun main() {
    let zurich = zone.named("Europe/Zurich").unwrap_or(zone.utc())
    // Mondays at 9, over the last Sunday of October, when summer time ends
    var monday = time.datetime(2026, 10, 19, 9, 0, 0, 0).expect("a date")
    for _ in 0..3 {
        let meeting = zurich.from_local(monday)
        print(f"{meeting}, in UTC {meeting.time.hour}:00")
        monday = monday.add(time.hours(7 * 24)).expect("before the year 10000")
    }
}
// output:
// 2026-10-19T09:00:00+02:00, in UTC 7:00
// 2026-10-26T09:00:00+01:00, in UTC 8:00
// 2026-11-02T09:00:00+01:00, in UTC 8:00
```

When clocks are put forward, some times of day don't exist that night; when they go back, some come twice. `from_local` decides as calendars do: a time that is skipped is as much later as the clocks jumped, and of two it takes the first. `readings` lets you decide:

```myla
import std.time as time
import std.time.zone as zone

fun tell(z: zone.Zone, year: int, month: int, day: int) {
    let half_past_two = time.datetime(year, month, day, 2, 30, 0, 0).expect("a date")
    match z.readings(half_past_two) {
        Once(t) => print(f"{t}")
        Twice(first, second) => print(f"first {first}, then {second}")
        Never(earlier, later) => print(f"skipped: {earlier} or {later}")
    }
}

fun main() {
    let zurich = zone.named("Europe/Zurich").unwrap_or(zone.utc())
    tell(zurich, 2026, 3, 28)
    tell(zurich, 2026, 3, 29)
    tell(zurich, 2026, 10, 25)
}
// output:
// 2026-03-28T02:30:00+01:00
// skipped: 2026-03-29T01:30:00+01:00 or 2026-03-29T03:30:00+02:00
// first 2026-10-25T02:30:00+02:00, then 2026-10-25T02:30:00+01:00
```

### Where the zones come from

The zones are the system's, so they are as current as the system, and a program carries none.

| System | `local()` | `named(…)` |
| --- | --- | --- |
| Linux | the environment variable `TZ`, else `/etc/localtime` | the files in `/usr/share/zoneinfo` |
| Windows | the system's settings | Windows' own names, `W. Europe Standard Time` |
| a web page | the browser's zone | all the browser knows |
| other WebAssembly hosts | as on Linux where the host shows those files, else UTC | the same |

The environment variable `TZDIR` names another folder with the database's files. With it, names such as `Europe/Zurich` work on Windows too. `TZ` may be a name, a file, or a rule such as `CET-1CEST,M3.5.0,M10.5.0/3`.

A `ZoneError` (`message()` says it in words) is `Unknown(name)`, `NoDatabase` (the system has none; only `UTC` is known) or `Invalid(name, reason)` (a damaged file).

## Dates as text

| Function | Text |
| --- | --- |
| `format_date(t)` | `2026-12-24` |
| `format_rfc3339(t)`, `format_rfc3339_millis(t)` | `2026-12-24T18:00:00Z`; with three digits of a second |
| `format_iso8601_basic(t)` | `20261224T180000Z` |
| `parse_rfc3339(s) -> Result<DateTime, TimeError>` | reads `2026-12-24T18:00:00Z`, also with a fraction or an offset such as `+01:00` |
| `parse_zoned(s) -> Result<Zoned, TimeError>` | reads the same as `parse_rfc3339` and keeps the offset the text has; printing a `Zoned` writes it |
| `parse_iso8601(s) -> Result<DateTime, TimeError>` | reads that and shorter forms: a date alone, no seconds, no separators |

For another layout, build it from the fields: `f"{t.day:02}.{t.month:02}.{t.year}"`. Dates in a language's own style are on [[Language/Standard-library/I18n]].

A `TimeError` (`message()` says it in words) is `Syntax(position)`, `Field(name)` (such as a month 13) or `OutOfRange` (years 1 to 9999 only).

## Pitfalls

- **`now_utc()` is UTC**, not the time on your wall. That is `zone.local().at(time.now_utc()).local`.
- **`parse_rfc3339` gives UTC.** An offset in the text is applied while reading; `parse_zoned` keeps it.
- **An offset isn't a zone.** `+01:00` is Zürich in winter only. To compute later dates in a place, keep the zone's name.
- **A `Zoned`'s `local` isn't a moment.** Compare and subtract `time`, not `local`.
- **A day isn't always 24 hours** in a zone. Add days to `local` and use `from_local`, as above.
- **Measuring with `now_utc()`** can go wrong when the system's clock is set. Use `now()`.
- **`time.date(…)` gives a `Result`**, because 30 February doesn't exist.
- **A month later** isn't a duration: compute with the fields and `days_in_month`.

## See also

[[Language/Standard-library/Task]], [[Language/Standard-library/Bench]], [[Language/Standard-library/I18n]].
