# std.log

Write messages about what your program does, with a time and a level, to the error output. Whoever runs the program chooses how much they want to see.

```myla
import std.log as log

fun main() {
    log.info("starting")
    log.warn("the disk is almost full")
    print("done")
}
// output:
// done
```

The output shows only `done`. The error output gets one line for each message that gets through:

```text
2026-11-07T17:00:00.123Z WARN the disk is almost full
```

The time is UTC. `starting` is missing, because by default only warnings and errors are shown.

[TOC]

## Write a message

| Function | For |
| --- | --- |
| `error(message: str)` | something failed |
| `warn(message: str)` | something may be wrong |
| `info(message: str)` | what the program is doing |
| `debug(message: str)` | details for finding a mistake |
| `log(level: Level, message: str)` | a level chosen by the program |

A `Level` is `Error`, `Warn`, `Info` or `Debug`. Its methods are `name() -> str` (`WARN`) and `rank() -> int` (1 for `Error` to 4 for `Debug`).

## Choose what is shown

Set the environment variable `MYLA_LOG` when you start the program:

```bash
MYLA_LOG=info myla run app.my
```

| `MYLA_LOG` | Shows |
| --- | --- |
| `error` | errors |
| `warn`, or not set | warnings and errors |
| `info` | information too |
| `debug` | everything |
| `off` | nothing |

`enabled(level: Level) -> bool` tells whether a level is shown. Ask it before you build a message that takes long:

```myla
import std.log as log
from std.log import Level

fun main() {
    if log.enabled(Level.Debug) {
        log.debug(f"totals: {[3, 4, 5].map((n) => n * n).sum(0)}")
    }
    print(log.enabled(Level.Error))
}
// output:
// true
```

## A level of your own

A `Logger` keeps its level instead of looking at `MYLA_LOG` for each message. Use one in a loop that logs a lot, or when an option of your program decides:

```myla
import std.log as log
from std.log import Level

fun main() {
    let quiet = log.logger_at(Some(Level.Error))
    quiet.warn("nobody sees this")
    print(quiet.enabled(Level.Warn))
}
// output:
// false
```

| Function | Gives |
| --- | --- |
| `logger() -> Logger` | a logger with the level of `MYLA_LOG` |
| `logger_at(max: Option<Level>) -> Logger` | a logger with your level; `None` shows nothing |
| `current() -> Option<Level>` | the level of `MYLA_LOG`, `None` for `off` |
| `threshold(setting: Option<str>) -> Option<Level>` | the level a text such as `Some("info")` stands for |
| `line(at: DateTime, level: Level, message: str) -> str` | the line as it would be written, for a log file of your own |

A `Logger` has the methods `error`, `warn`, `info`, `debug`, `log` and `enabled`.

## Pitfalls

- **`log.info` prints nothing**: the default shows warnings and errors only. Run with `MYLA_LOG=info`.
- **The messages aren't in the output file**: they go to the error output. In a shell, `2> app.log` catches them.
- **Results belong on the normal output.** Use `print` for what the user asked for, and the log for how it went.

## See also

[[Language/Standard-library/Io]], [[Language/Standard-library/Time]].
