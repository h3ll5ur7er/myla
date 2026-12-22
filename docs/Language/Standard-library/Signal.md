# std.signal

React when the user presses Ctrl+C or the system asks the program to end: save, close connections, say goodbye. Without this module, both simply end the program.

[TOC]

## Listening

| Item | Meaning |
| --- | --- |
| `enum Signal { Interrupt, Terminate }` | A signal. `Eq`, `Hash`, `Format`: `interrupt`, `terminate` |
| `listen() -> Result<Signals, SignalError>` | Starts listening: from now on the signals come to you and don't end the program |
| `Signals`: `next() -> Result<Signal, SignalError>` (async) | The next signal, the task waiting for it while the other tasks run (outside a task the program waits); `Cancelled` when the task is asked to stop (`task.cancel`, `task.timeout`) |
| `Signals`: `try_next() -> Option<Signal>` | The next one if it came, without waiting |
| `Signals`: `close()` | No longer listening: once nobody listens, the signals end the program again, and those not taken are dropped. Several may be open, and they share what comes. Copies are the same listener |
| `interrupted() -> Result<Signal, SignalError>` (async) | `listen`, `next` and `close` in one: the first interrupt or termination, after which a second Ctrl-C ends the program |
| `enum SignalError { Unsupported, Cancelled, Other(int) }` | `Eq`, `message()`, `Format` |

A server stops on Ctrl-C and finishes what it was doing:

```myla fragment
#main
async fun main() {
    async let server = serve(listener)
    match await signal.interrupted() {
        Ok(sig) => println(f"stopping on {sig}")
        Err(e) => println(f"no signals: {e}")
    }
    task.cancel(server)
    println(f"{await server} requests served")
}
```

```myla
import std.signal as signal

fun main() {
    match signal.listen() {
        Ok(s) => {
            let waiting = match s.try_next() {
                Some(sig) => f"{sig}"
                None => "nothing"
            }
            print(f"listening, {waiting} yet")
            s.close()
        }
        Err(e) => print(f"{e}")
    }
}
// output:
// listening, nothing yet
```

## Pitfalls

- **Once you listen, Ctrl+C no longer ends the program.** You must end it yourself.
- **WebAssembly has no signals**: `listen` gives `Err(Unsupported)`.
- **On Windows**, closing the window gives your program about 5 seconds.
- **`kill -9`** can't be caught.

## See also

[[Language/Standard-library/Task]], [[Language/Standard-library/Http]], [[Language/Standard-library/Term]].
