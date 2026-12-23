# Targets

A target is the kind of machine a program is built for. `myla build` builds for the machine you are on; `--target` builds for another one. The language behaves the same everywhere; this page lists what is different around it.

[TOC]

## The targets

| Target | `--target` | Gives |
| --- | --- | --- |
| Linux, PC | `x86_64-linux` | a static program that needs nothing installed |
| Linux, ARM (Raspberry Pi 4 and 5, servers) | `aarch64-linux` | the same |
| Windows, PC | `x86_64-windows` | a console `.exe` that needs only Windows itself |
| WebAssembly | `wasm32-wasi` | a `.wasm` module, for Node 22 or newer or a web page |

```bash
myla build app.my --target x86_64-windows -o app.exe
myla build app.my --target wasm32-wasi -o app.wasm
node tools/wasm/run.mjs app.wasm
```

Which other programs a build needs is on [[Getting started#building-for-other-systems]].

## The same on every target

- Numbers: ranges, overflow, rounding, and how floats print.
- The functions of [[Language/Standard-library/Math]], to the last digit.
- The order in which a map gives its keys.
- Text: UTF-8 everywhere, `"\n"` as the end of a line, also on Windows.
- Runtime errors: their messages and the exit status 1.
- The causes of an `IoError`, such as `NotFound`. Only `Other(code)` holds a number of the system.

## What a target can do

What a target lacks fails with the error `Unsupported`, so a program can react to it.

| | Linux | Windows | WebAssembly |
| --- | --- | --- | --- |
| Files | all | all; `\` and `/` both separate folders | the folder the host shares |
| Running other programs ([[Language/Standard-library/Process]]) | yes | yes | no |
| Network ([[Language/Standard-library/Net]]) | yes | yes | no |
| Unix-domain sockets, D-Bus | yes | no | no |
| Windows ([[Language/Standard-library/Window]]) | X11 | yes | on a page's canvas |
| Terminal: size, single keys ([[Language/Standard-library/Term]]) | yes | yes | no |
| Ctrl+C and termination ([[Language/Standard-library/Signal]]) | yes | yes | no |
| Tasks in parallel | one per processor | one per processor | one at a time |
| Waiting for input without stopping other tasks | yes | yes, but not at the console | no |
| Exit status | 0 to 255 | 32 bits | passed to the host |
| Main stack | 120 MiB | 120 MiB | 8 MiB, and the host's own limit |
| Memory | the machine's | the machine's | 4 GiB |
| Debug information (`-g`) | on PCs | yes | no |

## Finding out the target

```myla
from std.platform import TARGET

fun main() {
    print(TARGET.len() > 0)
}
// output:
// true
```

`TARGET` is the name from the first table.

### Code for one target

An `if` on `TARGET`, on `SOCKETS` (whether the target has a network), or on a `const` made from them is decided when the program is built. The side that doesn't apply isn't put into the program:

```myla
from std.platform import TARGET

const ON_WINDOWS: bool = TARGET == "x86_64-windows"

fun line_end() -> str {
    if ON_WINDOWS { return "\r\n" }
    return "\n"
}

fun main() {
    print(line_end().len() > 0)
}
// output:
// true
```

Both sides must be correct on every target; the checker looks at both. A `let` with the same comparison is an ordinary test while the program runs.

For paths, use [[Language/Standard-library/Path]], which follows each system's rules.

## Pitfalls

- **A test for another target** needs something that runs it: `qemu-aarch64` for ARM, Wine for Windows, Node for WebAssembly. Name it in `MYLA_EMULATOR`: `MYLA_EMULATOR="node tools/wasm/run.mjs" myla test app.my --target wasm32-wasi`.
- **Deep recursion** that works on Linux can end with `stack overflow` on WebAssembly. Use a loop or `become` ([[Language/Statements#become]]).
- **File permissions** on Windows and WebAssembly are made up from what the system knows: read-only or not.

## See also

[[Getting started]], [[Language/Concurrency]], [[Language/Standard-library]].
