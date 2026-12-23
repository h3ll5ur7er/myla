# Notes on getting started

What [[Architecture/Reference-notes]] describes, for the pages named below.

[TOC]

## Getting started

From [[Getting-started]].

**Requirements**

- **Linux on x86-64 or aarch64** (a PC, an ARM server, a Raspberry Pi 4 or 5 with a 64-bit OS) and its **GNU `as` and `ld`** (binutils: `sudo apt install binutils`): they build the toolchain from the machine's seed, and native programs. `just bootstrap` runs the same script as `scripts/bootstrap.sh` if `just` is installed.
- **Or x86-64 Windows** with **Git Bash** (Git for Windows) and **LLVM** (clang, llvm-dlltool and lld-link on `PATH`; LLVM's installer puts them in `C:\Program Files\LLVM\bin`): `scripts/bootstrap.sh` runs in Git Bash from the Windows seed and builds `build/myla.exe` and `build/myla-lsp.exe`, which build Windows programs with the same tools (D214, [[MYLA-709]], [[Development/Bootstrap#on-windows]]).
- **For the other targets** (optional): LLVM 18 or newer with the `lld` package, and something to run their programs on this machine. The tests of those targets skip without them. Each target's tools, found on `PATH` (its record in [[selfhost/target.my]], [[MYLA-700]]; a missing one is named in the error, with the target that needs it):
- | `--target` | Assembled by | Linked by | Its programs run on another machine under |   | --- | --- | --- | --- |   | `x86_64-linux` | GNU `as --64` on an x86-64 machine, else `clang --target=x86_64-linux-gnu` | `ld`, else `ld.lld -static` | (the machine) |   | `aarch64-linux` | GNU `as` on an aarch64 machine, else `clang --target=aarch64-linux-gnu` | `ld`, else `ld.lld -static` | `qemu-aarch64` (`qemu-user`) |   | `wasm32-wasi` | `clang --target=wasm32-wasi` | `wasm-ld` | Node 22 or newer (`MYLA_EMULATOR="node tools/wasm/run.mjs"` for `myla test`) |   | `x86_64-windows` | `clang --target=x86_64-pc-windows-msvc` | `llvm-dlltool` (an import library of each system DLL the program calls, kernel32's and others', from the `llvm` package) and `lld-link` (D211) | Wine (D213): Ubuntu's `wine64` package, which puts it at `/usr/lib/wine/wine64` (`MYLA_EMULATOR=/usr/lib/wine/wine64` for `myla test`; `scripts/test-target.py` finds it). A static console `.exe` with what [[MYLA-702]] gives ([[Language/Targets]]) |

**Build the toolchain**

- This builds the compiler from the committed seed for the machine (`bootstrap/seed.s` on x86-64, `bootstrap/seed-aarch64.s` on aarch64: its own assembly, so only `as` and `ld` are needed; `bootstrap/seed-windows.s` on Windows), checks that it compiles itself to a byte-identical fixed point, and builds `build/myla`, the command-line tool, and `build/myla-lsp`, the language server. Details, stages and timings: [[Development/Bootstrap]].

**Run a program**

- `run` builds the program, as `myla build --checked` does, and runs it with the arguments and the standard streams, exiting with its exit status (0, or the code passed to `std.process.exit`). The build goes into a cache (`~/.cache/myla/run/`, a project's `build/run/`), so a second run of an unchanged program starts at once; without `as` and `ld` it says so in a line and interprets ([[MYLA-1180]]). `interp` interprets the program instead, building nothing: the same output, but a runtime error shows its source line, recursion stops at 2,500 calls, and tasks run one at a time (`MYLA_SCHED`, `MYLA_TIME`, [[Language/Concurrency]]). A compile error or runtime error prints a diagnostic and exits 1; the carets underline what the error is about: A compile error or runtime error prints a diagnostic and exits 1; the carets underline what the error is about:

**The commands**

- `myla build <file> [-o out] [-g] [--checked] [--target t]`: Compile to a static ELF for this machine (`a.out` by default) through `as` and `ld`; `-g` adds DWARF debug information for gdb: line table, variables and types ([[Development/Debugging]], x86-64 Linux and Windows); `--checked` makes integer overflow the runtime error `integer overflow`, as `myla run`, `myla interp` and `myla test` have it, where a plain build wraps (D175). `--target x86_64-linux` or `aarch64-linux` builds for the other machine (clang, `ld.lld`), `--target wasm32-wasi` a WebAssembly module (clang, `wasm-ld`), run with `node tools/wasm/run.mjs prog.wasm` ([[Architecture/Native-backend]])
- `myla check <file> [--target t]`: Type-check only, printing any warnings (D95), then `ok`; `--target` checks with that target's platform modules (std.platform, std.path)
- `myla repl`: The interactive interpreter ([[MYLA-82]]); on a terminal its lines are edited, with a history ([[Language/Standard-library/Term#let-the-user-edit-a-line]])
- `run`, `interp`, `test`, `build`, `check` and `repl` take `--package name=dir` (repeatable), before or after the file: a dependency whose modules `import name` and `from name.shapes import …` find in `dir`, as if it were a directory `name/` next to the entry file ([[Language/Modules]]). The project commands below pass these flags themselves. The standard library is built into `myla` ([[MYLA-243]]): an installed binary needs nothing else, on any platform, and errors in it name its files as `<myla>/std/io.my`. `--stdlib <dir>` or the environment variable `MYLA_STDLIB` name a folder holding `std/` to use instead, such as the repository's `lib` while changing the standard library (`scripts/bootstrap.sh` builds the current `lib` into the tools).

**myla preview**

- `myla preview file.my --list` prints the file's previews ([[MYLA-1264]]): `[{"name", "title", "line", "column", "width", "height", "scale", "kind"}]`, where `line` and `column` are the `#preview` attribute's (1-based), `width`, `height` and `scale` the attribute's (`null` when it gives none) and `kind` is `view` or `model`; a file that doesn't check prints `myla check`'s errors on stderr and ends with 1. Without `--list` it builds the file with a generated `#main` and serves one preview (protocol 1, JSON lines, [[Project/Editor-plan#myla-preview]]): `hello`, then a `frame` (a PNG of what changed) after each frame that painted, a `tree` on request, an `error` with the file and line of a runtime error (the process then ends with 1); it ends with 0 at `{"quit": true}` or when its input closes. `--font` names the font file to draw with, else it is the system's default family, as `ui.run` takes it. An unknown `--only` lists the file's previews and ends with 1. The VS Code panel ([[MYLA-1265]]) runs it; by hand:
- The commands live in [[selfhost/main.my]] and [[selfhost/driver.my]] (`myla preview` in [[selfhost/preview_cmd.my]]). The REPL:

**Projects**

- `build/myla` also works on projects: a directory with a manifest `myla.toml`, the program in `src/main.my`, and dependencies on other projects ([[Architecture/Project-tool]], D73). Without a file argument, its commands work on the project around the working directory:

**The examples, in reading order**

- Abstraction: `methods.my`, `closures.my`, `pipelines.my`, `generics.my`, `generic-types.my`, `traits.my`, `traits_on_builtins.my`, `generic_traits.my`, `iterators.my` (the prelude's `Iterator<T>` and `for` over one, D171), `operators.my`
- The newer forms (November 2026, [[MYLA-299]]): `branches_and_defaults.my` (`if` as a value, `if let`, `while let`, let-else, `+=`, `defer`, default parameter values), `slices_and_formats.my` (slices and `^`, format specs, a type's own `Format`, how floats print), `time_and_math.my` (`std.time`, `task.sleep`, `task.timeout`, `task.yield`, `std.math`)

**Editor support**

- The VS Code extension in `vscode-extension/myla/` starts the language server written in Myla, `build/myla-lsp` (diagnostics, outline, go to definition, hover, references, completion, semantic highlighting), runs, tests and builds the current file, and debugs it with gdb (`F5`). It finds the tools in the repository's `build/`, so run `scripts/bootstrap.sh` first and open the repository as a workspace folder (or point `myla.compilerPath` at it). Debugging needs gdb: `sudo apt install gdb`.

## Home

From [[Home]].

**Where to start**

- Change the compiler: tests, bootstrap, conventions: [[Development]]

**The toolchain**

- **Self-hosted toolchain**: `selfhost/`, `lib/`, `bootstrap/seed*.s`: The compiler, interpreter, `#test` runner, REPL and project tool, written in Myla; `build/myla` runs and builds programs. It compiles itself, starting from a committed seed, its own assembly. See [[Architecture/Self-hosted-compiler]] and [[Development/Bootstrap]].
- Until November 2026 a Python toolchain (`src/myla/`, `myla.py`) was the bootstrap and the reference the self-hosted one was tested against; it was retired by D101 ([[MYLA-219]]), and the tests now compare with its answers, recorded ([[Development/Testing]]).

**Status in one paragraph**

- Version 1.0 is reached and well past: every feature milestone was implemented with interpreter/native parity, and the self-hosted compiler reaches its three-stage fixed point. Since then the self-hosted backend goes through a verified mid-level IR ([[Architecture/IR]]), with guaranteed tail calls (`become`, D87); the language has Swift-style concurrency (D89 to D97: `async`/`await`, structured child tasks, actors) on a multi-threaded work-stealing native runtime ([[Language/Concurrency]]); and the tools are written in Myla: a project tool with Git dependencies ([[Architecture/Project-tool]]), a language server and a REPL, beside a VS Code extension with a debugger ([[Architecture/Editor-tooling]]). In November 2026 the bootstrap moved to a committed seed and the Python toolchain was retired (D101), the runtime moved into Myla (`std.rt`, D117), and backends of Myla's own were added for Linux on aarch64 and for wasm32 on WASI (D125), with the checker and interpreter running in a page. The review of October 2026 ([[Project/Review-2026-10]]) found the bugs now on the board and on [[Project/Known-issues]]; the reflection on the two new backends ([[Project/Reflection-2026-11]]) sets what comes before the next target: the IR and the targets' capabilities specified, the backend glue and the platform interface consolidated, every suite run on every target ([[MYLA-62]]).

**Working in this repository**

- Work is planned as Genbeya tasks in `tasks/` (IDs `MYLA-n`), grouped in epics per component. Name the task in commit messages: `MYLA-12: Encode interpreter strings with surrogateescape`.

## Why Myla

From [[Why-Myla]].

**Mistakes caught before the program runs**

- An actor's state is reached only through its own methods, and a warning flags state checked before an `await` and changed after it (D95).
- What the checker can't know, the runtime checks and reports with the position: an index out of bounds, a missing map key, an integer overflow (D175), a division by zero. A program stops at its first such error instead of going on with a wrong value.

**One meaning, two ways to run**

- `myla interp` interprets a program at once; `myla build` compiles it to a native binary, and `myla run` builds it (once, into a cache) and runs it. Both are the same front end, and the test suites hold them to printing the same thing for every program (the interpreter is the reference for native code, D101, [[Development/Conventions]]). So a program can be developed in the interpreter and shipped as a binary without a second set of rules.

**Few dependencies**

- The toolchain bootstraps from a committed seed with GNU `as` and `ld` alone (D101, D127), in about twenty seconds. A native program is a static binary without libc on Linux, or a console program that links only the system's DLLs on Windows; another target needs clang and lld. The tests need Python's standard library and nothing else. Nothing is downloaded to build or to run.

**Concurrency without shared mutable state**

- Tasks (`async`, `await`, `async let`) are structured: a scope waits for the tasks it started, and a failure in one ends the program (D89 to D97). Values cross between tasks as copies, so two tasks never write one value; what they share is an actor, whose methods run one at a time. Native code runs tasks in parallel on every CPU, and the interpreter runs the same program one task at a time.
