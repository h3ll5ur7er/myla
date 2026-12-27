# Myla

[![CI](https://github.com/h3ll5ur7er/myla/actions/workflows/ci.yml/badge.svg?branch=master)](https://github.com/h3ll5ur7er/myla/actions/workflows/ci.yml)

Myla is a small, statically typed programming language with value semantics. It compiles to static x86-64 and aarch64 Linux binaries without libc, to x86-64 Windows programs that link only the system's DLLs, and to WebAssembly modules for WASI (its checker and interpreter run in a web page too), and its compiler is written in Myla and compiles itself. It borrows from Swift, Rust and Python, but is none of them: newlines end statements, functions start with `fun`, collections are values, and everything is checked before anything runs.

```myla
enum Shape {
    Square(int),
    Rect(int, int),
}

#test(Shape.Rect(2, 3))[6]
fun area(s: Shape) -> int {
    return match s {
        Square(side) => side * side,
        Rect(w, h) => w * h,
    }
}

fun parse_digit(c: char) -> Result<int, str> {
    let d = (c as int) - ('0' as int)
    if d < 0 || d > 9 {
        return Err(f"not a digit: {c}")
    }
    return Ok(d)
}

fun sum_digits(text: str) -> Result<int, str> {
    var total = 0
    for c in text.chars() {
        total = total + parse_digit(c)?
    }
    return Ok(total)
}

fun main() {
    let shapes = [Shape.Square(3), Shape.Rect(2, 5)]
    var total = 0
    for s in shapes {
        total = total + area(s)
    }
    print(f"total area {total}")      // total area 19
    match sum_digits("20x6") {
        Ok(n) => print(n),
        Err(e) => print(e),           // not a digit: x
    }
}
// output:
// total area 19
// not a digit: x
```

And concurrency in the style of Swift: an actor's methods run one at a time, child tasks run in parallel, and values cross between them as copies.

```myla
actor Counter {
    n: int,
}

impl Counter {
    fun add(var self, k: int) -> int {
        self.n = self.n + k
        return self.n
    }
}

async fun work(c: Counter, times: int) -> int {
    for i in 0..times {
        await c.add(1)
    }
    return times
}

#main
async fun main() {
    let c = Counter { n: 0 }
    async let a = work(c, 1000)
    async let b = work(c, 2000)
    let done = await a + await b
    print(f"{done} calls, counter at {await c.add(0)}")   // 3000 calls, counter at 3000
}
// output:
// 3000 calls, counter at 3000
```

## What it values

- **Few dependencies.** The toolchain needs GNU binutils (`as`, `ld`), nothing else (clang and lld to build for another machine or for wasm), and the tests only Python's standard library; native programs are static binaries without libc.
- **Predictable code.** Explicitly sized integers (`int8` … `uint64`, `int` is `int32`), no implicit conversions, value semantics with copy-on-write, deep immutability for `let`, no null (`Option`), errors as values (`Result` and `?`).
- **Safety the checker can give cheaply.** Exhaustive `match`, ranges and spans in every diagnostic, actors whose state only their own methods reach, captures that can't be changed from a lambda, a warning for actor state checked before an `await` and changed after it.
- **One meaning, two ways to run it.** There is one implementation, and its interpreter and its native code are tested against each other on every program of the test suites and against hard expectations (each example's output, tokens and syntax tree, each rejected program's whole diagnostic); the answers the retired Python toolchain gave, recorded, still check the files they cover.
- **Self-hosting.** The compiler in `selfhost/` compiles itself to a byte-identical fixed point, and the tools around it (the language server, the REPL, the project tool, the grammar generator) are written in Myla too.

## The language

Structs, enums with payloads and `match`, tuples, lists and maps, strings and `char` (UTF-8), `float32`/`float64`; generics (monomorphized), traits with operator overloading and `#derive(Eq)`; methods, closures, pipelines (`x |> f(y)`), composition (`f >> g`) and partial application (`f(_, 2)`); guaranteed tail calls (`become`); modules with `pub` and packages; `#test(args)[expected]` cases next to the code they test; `async`/`await`, structured child tasks (`async let`, `std.task`) and actors on a multi-threaded native runtime.

The standard library has I/O and files (`std.io`, `std.fs`), processes (`std.process`), JSON and TOML (`std.data.json`, `std.data.toml`), formatting (`std.fmt`, `std.num`), slices (`std.slice`), mathematics (`std.math`), a clock (`std.time`), tasks (`std.task`: groups, cancellation, sleep and timeouts) and translations (`std.i18n`: messages from Fluent catalogs that `myla i18n gen` turns into typed functions, numbers, dates and lists in CLDR's formats; [Translating a program](docs/Tutorial/Translating-a-program.md)).

The reference is the wiki, starting at [Language](docs/Language.md); the reasons behind each rule are the numbered decisions on [Decisions](docs/Project/Decisions.md).

## Getting started

You need Linux on x86-64 or aarch64 (a Raspberry Pi 4 or 5 with a 64-bit OS works) and GNU binutils (`as`, `ld`), or x86-64 Windows with Git Bash and LLVM (clang, llvm-dlltool, lld-link); for another target (`--target aarch64-linux`, `x86_64-linux`, `wasm32-wasi` or `x86_64-windows`) also clang and lld, and llvm-dlltool for Windows (and qemu-user, Node or Wine to run what they build there). gdb is optional, for debugging; Python 3.12 or later only runs the tests.

The whole history is 332 MB. Two cheaper ways to clone:

```bash
git clone --filter=blob:none https://github.com/h3ll5ur7er/myla   # 33 MB: every commit, old files fetched when asked for
git clone --depth 1 https://github.com/h3ll5ur7er/myla            # 29 MB: the last commit alone, enough to build Myla
```

`scripts/bootstrap.sh` (or `just bootstrap`) builds the compiler from the committed seed for the machine (`bootstrap/seed.s` on x86-64, `bootstrap/seed-aarch64.s` on aarch64: its own assembly; only `as` and `ld` needed; on Windows, under Git Bash, `bootstrap/seed-windows.s` with LLVM's tools, and the programs are `.exe`), checks the fixed point, and builds `build/myla`, the command-line tool, and `build/myla-lsp`, the language server:

```bash
scripts/bootstrap.sh
build/myla run examples/hello.my               # build a program (cached) and run it
build/myla interp examples/hello.my            # interpret it
build/myla test examples/structs.my            # run its #test cases
build/myla check examples/structs.my           # type-check only
build/myla build examples/hello.my -o hello && ./hello   # a native binary (-g: for gdb)
build/myla repl                                # the interactive interpreter
build/myla new hello && cd hello && ../build/myla run   # a project with a myla.toml
```

In a project, `build/myla` also has `build`, `interp`, `test`, `check`, `fetch` (Git dependencies, with a lock file) and `clean`. Native programs with tasks run on one worker per CPU; `MYLA_THREADS` sets the number.

More in [Getting started](docs/Getting-started.md), including an examples reading order: every file in `examples/` is a runnable program.

## The website

[`website/`](website/) is Myla's home on the web: a landing page, the language docs and the standard library's reference generated from this repository, a playground, and a gamified course of 48 exercises in [`learn/`](learn/README.md), all running the real checker and interpreter in the browser (WebAssembly). CI deploys it to GitHub Pages from master. See [Website](docs/Architecture/Website.md).

## Editor support

The VS Code extension in [`vscode-extension/myla`](vscode-extension/myla/README.md) starts the language server (diagnostics as you type, hover, go to definition, references, completion, semantic highlighting), runs and tests files, and debugs them with gdb through its own debug adapter; it uses the `build/myla` and `build/myla-lsp` of the repository that `scripts/bootstrap.sh` builds. A tree-sitter grammar, generated from [`grammar/myla.ebnf`](grammar/myla.ebnf), is in `editor/`. See [Editor tooling](docs/Architecture/Editor-tooling.md).

## How it is built

| Part | Where | Role |
| --- | --- | --- |
| Self-hosted compiler | `selfhost/` | Written in Myla: lexer, parser, module loader, checker, a mid-level IR and its verifier, a native backend with the concurrency runtime, a tree-walking interpreter and the `#test` runner, the REPL and the project tool; `build/myla` |
| Seeds | `bootstrap/` | The compiler's own assembly for each machine (`seed.s`, `seed-aarch64.s`, `seed-windows.s`), from which `scripts/bootstrap.sh` builds it with `as` and `ld` (LLVM's tools on Windows) |
| Tools in Myla | `tools/` | The language server (`tools/lsp/`) and the grammar generator (`tools/grammar/`) |
| Standard library | `lib/` | Written in Myla (`lib/std/`), with the gdb pretty-printers (`lib/debug/`) |
| Editor support | `vscode-extension/`, `editor/`, `grammar/` | The VS Code extension, the tree-sitter grammar, the grammar description |

The architecture, from the module loader to the native runtime, is described in [Architecture](docs/Architecture.md); the bootstrap in [Bootstrap](docs/Development/Bootstrap.md).

## Status

Version 1.0, self-hosting, was reached in June 2026. Since then: the mid-level IR, guaranteed tail calls, concurrency with actors and a work-stealing runtime, the project tool, the tools rewritten in Myla, and in November 2026 the bootstrap from a committed seed, which retired the Python toolchain (D101), the runtime rewritten in Myla, backends of Myla's own for Linux on aarch64 and for WebAssembly (WASI, and a page API for the checker and interpreter), x86-64 Windows as a target that also bootstraps on Windows itself (D209 to D216), and the website (D208). The review of October 2026 and what came of it are on [Review 2026-10](docs/Project/Review-2026-10.md); open bugs are on [Known issues](docs/Project/Known-issues.md).

Next on the [Roadmap](docs/Project/Roadmap.md): a target description and one backend interface, an object model instead of assembly text and a register allocator for every target; then macOS and a C FFI.

## Working on Myla

```bash
scripts/test.sh fast        # the quick burn tests, each under 10 s
scripts/test.sh             # every burn test, the self-hosting gates included (about 34 minutes, 2026-11-18, 2a1a69c)
scripts/bootstrap.sh        # after changing selfhost/: the fixed point
scripts/check-seed.sh       # the seed still bootstraps the sources; a new one only when it can't (D207)
```

- **Tests.** Burn tests (Python `unittest` modules in `tests/burn/`) run every example in the interpreter and natively, pin the error corpus (`examples/errors/`, one rejected program per diagnostic, its message and, where no recording covers it, its whole rendered diagnostic) and every example's and error file's tokens and syntax tree (`tests/burn/data/expected/`), and compare the parser, checker, interpreter and native code with the answers the retired Python toolchain gave, recorded before it was removed, on the files those cover. See [Testing](docs/Development/Testing.md).
- **Tasks and wiki.** Work is planned as tasks in [`tasks/`](tasks/) and documented in the wiki in [`docs/`](docs/Home.md), both plain Markdown managed with [Genbeya](https://github.com/genbeya/genbeya). Conventions are in [Conventions](docs/Development/Conventions.md); coding agents start at [`AGENTS.md`](AGENTS.md).
- **History.** The design documents written while the language was designed, and a Rust edition removed in October 2026, are kept in the [Archive](docs/Archive.md). Until November 2026 a Python toolchain was the bootstrap and the reference; the branch `backup/python-toolchain-final` keeps its last state ([Bootstrap](docs/Development/Bootstrap.md)).

## Third-party material

- `lib/ui/mylamono.my`: Myla Mono, a renamed subset of Monaspace Neon 1.400 by GitHub and Lettermatic, the font lib/ui draws with when a program names none, under the SIL Open Font License 1.1 (`lib/ui/fonts/OFL-monaspace.txt`; sources and hashes in `lib/ui/fonts/README.md`).
- `tests/burn/data/images/`: the image and font corpus of the tests, each file's source and licence in its `LICENSES.md` (Myla Test Sans, a renamed subset of Liberation Sans, under the OFL).
