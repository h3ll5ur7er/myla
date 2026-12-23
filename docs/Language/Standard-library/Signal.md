# std.signal

React when the user presses Ctrl+C or the system asks the program to end: save, close connections, say goodbye. Without this module, both simply end the program.

This program works until it is told to stop, then cleans up:

```myla fragment
import std.signal as signal
import std.task as task

async fun work() {
    while !task.cancelled() {
        print("working")
        await task.sleep(1000)
    }
}

#main
async fun main() {
    async let worker = work()
    let _ = await signal.interrupted()
    print("stopping")
    task.cancel(worker)
    await worker
    print("all saved")
}
```

A second Ctrl+C then ends the program at once.

[TOC]

## Wait once

`interrupted() -> Result<Signal, SignalError>` (async) waits for the first signal and stops listening. This is enough for most programs. Other tasks go on while it waits.

A `Signal` is `Interrupt` (Ctrl+C) or `Terminate` (the system or another program asks it to end).

## Listen for longer

```myla
import std.signal as signal

fun main() {
    match signal.listen() {
        Ok(signals) => {
            for step in 1..4 {
                if signals.try_next().is_some() { break }
                print(f"step {step}")
            }
            signals.close()
        }
        Err(e) => print(e)
    }
}
// output:
// step 1
// step 2
// step 3
```

| Function or method | Does |
| --- | --- |
| `listen() -> Result<Signals, SignalError>` | from now on, signals come to you and don't end the program |
| `next() -> Result<Signal, SignalError>` (async) | waits for the next one |
| `try_next() -> Option<Signal>` | the next one if it is there, without waiting |
| `close()` | stops listening; signals end the program again |

If several listeners are open, each signal goes to one of them.

## Errors

A `SignalError` is `Unsupported` (WebAssembly), `Cancelled` (the waiting task was cancelled) or `Other(code)`. `message()` says it in words.

## Pitfalls

- **Once you listen, Ctrl+C no longer ends the program.** You must end it yourself.
- **WebAssembly has no signals**: `listen` gives `Err(Unsupported)`.
- **On Windows**, closing the window gives your program about 5 seconds.
- **`kill -9`** can't be caught.

## See also

[[Language/Standard-library/Task]], [[Language/Standard-library/Http]], [[Language/Standard-library/Term]].
