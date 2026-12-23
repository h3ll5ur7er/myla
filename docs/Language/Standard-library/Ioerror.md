# std.ioerror

`IoError`, the reason why reading, writing or connecting failed. `std.fs`, `std.io`, `std.net` and others use it; import it from there or from here, it is the same type.

```myla
from std.ioerror import IoError
import std.fs as fs

fun main() {
    match fs.read_to_string("missing.txt") {
        Ok(text) => print(text)
        Err(NotFound) => print("no such file")
        Err(e) => print(f"failed: {e}")
    }
    print(IoError.PermissionDenied)
}
// output:
// no such file
// permission denied (PermissionDenied)
```

The causes are the same on every system. `f"{e}"` and `e.message()` give them in words.

| Cause | |
| --- | --- |
| `NotFound`, `PermissionDenied`, `AlreadyExists` | the file or name |
| `NotADirectory`, `IsADirectory`, `NotEmpty` | folders |
| `InvalidInput`, `InvalidData` | a value that can't be right |
| `BrokenPipe` | nobody reads any more |
| `Interrupted`, `Cancelled`, `TimedOut` | stopped while waiting |
| `ConnectionRefused`, `ConnectionReset`, `ConnectionAborted`, `NotConnected`, `AddrInUse`, `AddrNotAvailable`, `HostUnreachable`, `NetworkUnreachable` | the network |
| `Unsupported` | the target can't do it ([[Language/Targets]]) |
| `Other(code)` | anything else, with a number |

Two errors can be compared with `==`.

## System codes

The number in `Other` is the system's own (a full disk is `Other(28)` on Linux, `Other(112)` on Windows), so don't compare it in a program for several systems. A few are the library's: `Other(9)` is a file or socket that was closed already, `Other(11)` an operation that would have to wait.

| Function | Gives |
| --- | --- |
| `io_error_name(e: IoError) -> str` | the name alone: `NotFound` |
| `from_errno(code: int32) -> IoError` | the cause of a Linux error number, on every system |
| `error_text(n)` of `std.system_error` | the system's words for its number |
| `from_cause(code: int32) -> IoError`, `code_number(code: int32) -> int32` | for code that works with the library's own cause codes |

The cause codes are constants, one for each cause: `NOT_FOUND`, `PERMISSION_DENIED` and so on, and `WOULD_BLOCK`, `IN_PROGRESS`, `BAD_HANDLE`, `NOT_A_TERMINAL`, `TOO_MANY_OPEN`, `TOO_MANY_OPEN_SYSTEM`, `OTHER`.

## Pitfalls

- **An `IoError` can't be a map key.** Use `io_error_name(e)`.
- **Name the case you handle, print the rest.** `Err(NotFound) => …`, then `Err(e) => print(f"{e}")`.

## See also

[[Language/Standard-library/Fs]], [[Language/Standard-library/Net]], [[Language/Expressions-and-operators#the-question-mark-operator]].
