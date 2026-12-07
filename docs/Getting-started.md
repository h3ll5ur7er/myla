# Getting started

Build the toolchain and run a first program here; then learn the language in the [[Tutorial]] (eleven short chapters, from a first program to concurrency), and read [[Why Myla]] for what it is for.

[TOC]

## Requirements

- **Linux on x86-64 or aarch64** (a PC, an ARM server, a Raspberry Pi 4 or 5 with a 64-bit OS) and its **GNU `as` and `ld`** (binutils: `sudo apt install binutils`): they build the toolchain from the machine's seed, and native programs. `just bootstrap` runs the same script as `scripts/bootstrap.sh` if `just` is installed.
- **Or x86-64 Windows** with **Git Bash** (Git for Windows) and **LLVM** (clang, llvm-dlltool and lld-link on `PATH`; LLVM's installer puts them in `C:\Program Files\LLVM\bin`): `scripts/bootstrap.sh` runs in Git Bash from the Windows seed and builds `build/myla.exe` and `build/myla-lsp.exe`, which build Windows programs with the same tools (D214, [[MYLA-709]], [[Development/Bootstrap#on-windows]]).
- **For the other targets** (optional): LLVM 18 or newer with the `lld` package, and something to run their programs on this machine. The tests of those targets skip without them. Each target's tools, found on `PATH` (its record in [[selfhost/target.my]], [[MYLA-700]]; a missing one is named in the error, with the target that needs it):

  | `--target` | Assembled by | Linked by | Its programs run on another machine under |
  | --- | --- | --- | --- |
  | `x86_64-linux` | GNU `as --64` on an x86-64 machine, else `clang --target=x86_64-linux-gnu` | `ld`, else `ld.lld -static` | (the machine) |
  | `aarch64-linux` | GNU `as` on an aarch64 machine, else `clang --target=aarch64-linux-gnu` | `ld`, else `ld.lld -static` | `qemu-aarch64` (`qemu-user`) |
  | `wasm32-wasi` | `clang --target=wasm32-wasi` | `wasm-ld` | Node 22 or newer (`MYLA_EMULATOR="node tools/wasm/run.mjs"` for `myla test`) |
  | `x86_64-windows` | `clang --target=x86_64-pc-windows-msvc` | `llvm-dlltool` (an import library of each system DLL the program calls, kernel32's and others', from the `llvm` package) and `lld-link` (D211) | Wine (D213): Ubuntu's `wine64` package, which puts it at `/usr/lib/wine/wine64` (`MYLA_EMULATOR=/usr/lib/wine/wine64` for `myla test`; `scripts/test-target.py` finds it). A static console `.exe` with what [[MYLA-702]] gives ([[Language/Targets]]) |
- **Python 3.12 or newer**, only to run the tests (standard library only; `uv` is optional).

## Build the toolchain

```bash
scripts/bootstrap.sh            # output in ./build (gitignored); about 8 seconds (2026-10-25, 95c12aa)
```

This builds the compiler from the committed seed for the machine (`bootstrap/seed.s` on x86-64, `bootstrap/seed-aarch64.s` on aarch64: its own assembly, so only `as` and `ld` are needed; `bootstrap/seed-windows.s` on Windows), checks that it compiles itself to a byte-identical fixed point, and builds `build/myla`, the command-line tool, and `build/myla-lsp`, the language server. Details, stages and timings: [[Development/Bootstrap]].

## Run a program

```bash
build/myla run examples/hello.my
build/myla run examples/args/main.my a b       # arguments after the file go to the program
build/myla interp examples/hello.my            # the same program interpreted
```

`run` builds the program, as `myla build --checked` does, and runs it with the arguments and the standard streams, exiting with its exit status (0, or the code passed to `std.process.exit`). The build goes into a cache (`~/.cache/myla/run/`, a project's `build/run/`), so a second run of an unchanged program starts at once; without `as` and `ld` it says so in a line and interprets ([[MYLA-1180]]). `interp` interprets the program instead, building nothing: the same output, but a runtime error shows its source line, recursion stops at 2,500 calls, and tasks run one at a time (`MYLA_SCHED`, `MYLA_TIME`, [[Language/Concurrency]]). A compile error or runtime error prints a diagnostic and exits 1; the carets underline what the error is about: A compile error or runtime error prints a diagnostic and exits 1; the carets underline what the error is about:

```
type error: cannot assign to an immutable binding (declare it with 'var')
  --> x.my:3:7
  |
3 |     x = 2
  |     ^^^^^
```

A run reports up to 20 errors: after a syntax error the parser goes on at the next statement or declaration, and once the declarations are consistent every function is checked on its own, reporting its first error. The errors are printed in the order they were found, a blank line apart, followed by `error: aborting due to 3 previous errors`.

## The commands

| Command | What it does |
| --- | --- |
| `myla run <file> [args…]` | Load modules, type-check, build (checked: integer overflow traps) into a cache, run; interpreted where `as`/`ld` are missing |
| `myla interp <file> [args…]` | Load modules, type-check, interpret |
| `myla test <file>` | Run every `#test(args)[expected]` case; prints `PASS`/`FAIL` per case and exits 1 on a failure |
| `myla build <file> [-o out] [-g] [--checked] [--target t]` | Compile to a static ELF for this machine (`a.out` by default) through `as` and `ld`; `-g` adds DWARF debug information for gdb: line table, variables and types ([[Development/Debugging]], x86-64 Linux and Windows); `--checked` makes integer overflow the runtime error `integer overflow`, as `myla run`, `myla interp` and `myla test` have it, where a plain build wraps (D175). `--target x86_64-linux` or `aarch64-linux` builds for the other machine (clang, `ld.lld`), `--target wasm32-wasi` a WebAssembly module (clang, `wasm-ld`), run with `node tools/wasm/run.mjs prog.wasm` ([[Architecture/Native-backend]]) |
| `myla check <file> [--target t]` | Type-check only, printing any warnings (D95), then `ok`; `--target` checks with that target's platform modules (std.platform, std.path) |
| `myla preview <file> [--list] [--only name] [--font path]` | A file's `#preview` functions ([[Language/Attributes-and-testing#preview]]): `--list` prints them as a JSON array from the check, building nothing; otherwise one (the first, or `--only`'s) is built as `myla run` builds (into the run cache, an entry of its own) and served to an editor's panel on the standard streams, below |
| `myla repl` | The interactive interpreter ([[MYLA-82]]); on a terminal its lines are edited, with a history ([[Language/Standard-library/Term#editing-a-line]]) |

`run`, `interp`, `test`, `build`, `check` and `repl` take `--package name=dir` (repeatable), before or after the file: a dependency whose modules `import name` and `from name.shapes import …` find in `dir`, as if it were a directory `name/` next to the entry file ([[Language/Modules]]). The project commands below pass these flags themselves. The standard library is built into `myla` ([[MYLA-243]]): an installed binary needs nothing else, on any platform, and errors in it name its files as `<myla>/std/io.my`. `--stdlib <dir>` or the environment variable `MYLA_STDLIB` name a folder holding `std/` to use instead, such as the repository's `lib` while changing the standard library (`scripts/bootstrap.sh` builds the current `lib` into the tools).

### myla preview

`myla preview file.my --list` prints the file's previews ([[MYLA-1264]]): `[{"name", "title", "line", "column", "width", "height", "scale", "kind"}]`, where `line` and `column` are the `#preview` attribute's (1-based), `width`, `height` and `scale` the attribute's (`null` when it gives none) and `kind` is `view` or `model`; a file that doesn't check prints `myla check`'s errors on stderr and ends with 1. Without `--list` it builds the file with a generated `#main` and serves one preview (protocol 1, JSON lines, [[Project/Editor-plan#myla-preview]]): `hello`, then a `frame` (a PNG of what changed) after each frame that painted, a `tree` on request, an `error` with the file and line of a runtime error (the process then ends with 1); it ends with 0 at `{"quit": true}` or when its input closes. `--font` names the font file to draw with, else it is the system's default family, as `ui.run` takes it. An unknown `--only` lists the file's previews and ends with 1. The VS Code panel ([[MYLA-1265]]) runs it; by hand:

```text
$ build/myla preview examples/ui_counter.my --list
[{"name":"counter_preview","title":"Counter","line":54,"column":1,"width":240,"height":180,"scale":null,"kind":"model"}, …]
$ (echo '{"tree": true}'; sleep 1) | build/myla preview examples/ui_counter.my | cut -c1-60
{"hello":{"protocol":1,"previews":[{"name":"counter_preview",
{"tree":{"nodes":[{"role":"vstack","label":"","value":"","id
{"frame":{"width":240,"height":180,"scale":1.0,"x":0,"y":0,"
```

The commands live in [[selfhost/main.my]] and [[selfhost/driver.my]] (`myla preview` in [[selfhost/preview_cmd.my]]). The REPL:

```text
$ build/myla repl
myla> let xs = [1, 2]
myla> fun twice(n: int) -> int {
...       return n * 2
...   }
myla> twice(len(xs))
4
```

Declarations accumulate, a final expression's value is shown as Myla source writes it, an open bracket continues the input, and an error is reported against the input's lines without ending the session ([[Architecture/Self-hosted-compiler]]).

## Projects

`build/myla` also works on projects: a directory with a manifest `myla.toml`, the program in `src/main.my`, and dependencies on other projects ([[Architecture/Project-tool]], D73). Without a file argument, its commands work on the project around the working directory:

```text
$ build/myla new hello
created package 'hello' in hello/
$ cd hello
$ myla run                 # build src/main.my into build/run/ and run it (arguments go to the program)
Hello from hello!
$ myla interp              # interpret src/main.my instead
Hello from hello!
$ myla test                # the #test cases of every file under src/, each file's own
== src/main.my
PASS  greeting #1

1/1 passed in 1 file.
$ myla build               # build/hello (-g: with debug information)
$ myla check               # type-check every file under src/
$ myla clean               # remove build/ (--deps: also .myla/)
```

`build/myla new --lib shapes` makes a library instead: `src/shapes.my`, with a public function and its `#test` case, and no program (`myla run` there says `'shapes' has no program`). A dependency on another project by its directory goes into the manifest; its library `src/<name>.my` is then `import <name>`:

```toml
[package]
name = "hello"
version = "0.1.0"

[dependencies]
geo = { path = "../geo" }
```

A dependency from Git names a tag, a branch or a commit (`rev`), or none for the default branch. `myla fetch` resolves it to a commit, checks it out into `.myla/deps/`, and pins it in `myla.lock`, which you commit; the other commands use the pinned commits (checking them out if needed), and `myla fetch --update` moves them:

```toml
[dependencies]
json5 = { git = "https://github.com/example/json5-myla.git", tag = "v1.2.0" }
```

A command given a `.my` file works on that file alone and reads no manifest.

## A first program

```myla
struct Point {
    x: int,
    y: int,
}

#test(Point { x: 3, y: 4 })[7]
fun manhattan(p: Point) -> int {
    var x = p.x
    var y = p.y
    if x < 0 { x = -x }
    if y < 0 { y = -y }
    return x + y
}

fun main() {
    let p = Point { x: 3, y: -4 }
    print(manhattan(p))
    print(f"({p.x}, {p.y})")
}
// output:
// 7
// (3, -4)
```

```bash
build/myla run point.my      # 7, then (3, -4)
build/myla test point.my     # PASS  manhattan #1
build/myla build point.my -o point && ./point
```

Every value-returning function in the examples carries `#test` cases; see [[Development/Conventions]]. The language itself is described in [[Language]].

## The examples, in reading order

The [[Tutorial]]'s chapters follow this order and name the examples to read beside each.

Each file in `examples/` is a runnable program with `#test` cases on its functions (`build/myla run examples/<file>`, `build/myla test examples/<file>`):

1. Basics: `hello.my`, `variables.my`, `types_and_aliases.my`, `functions.my`, `control_flow.my`, `loops.my`, `constants.my`
2. Data: `structs.my`, `tuples.my`, `enums.my`, `option-result.my`, `recursion.my`
3. Collections and text: `lists.my`, `maps.my`, `strings.my`, `chars.my`, `unicode.my`, `interpolation.my`, `floats.my`
4. Abstraction: `methods.my`, `closures.my`, `pipelines.my`, `generics.my`, `generic-types.my`, `traits.my`, `traits_on_builtins.my`, `generic_traits.my`, `iterators.my` (the prelude's `Iterator<T>` and `for` over one, D171), `operators.my`
5. Programs: `attributes.my`, `semicolons.my`, the folders `modules/`, `args/`, `readfile/`, `stdio/` and `subprocess/`, and `agent.my` (an agentic AI harness: a model served with the OpenAI-style chat completions API, such as vLLM, works on a directory with three file tools and hands independent parts to helper agents that run in parallel; offline, a scripted stand-in for the server plays one conversation)
6. Concurrency: `concurrency.my`
7. The newer forms (November 2026, [[MYLA-299]]): `branches_and_defaults.my` (`if` as a value, `if let`, `while let`, let-else, `+=`, `defer`, default parameter values), `slices_and_formats.my` (slices and `^`, format specs, a type's own `Format`, how floats print), `time_and_math.my` (`std.time`, `task.sleep`, `task.timeout`, `task.yield`, `std.math`)
8. User interfaces with `lib/ui` ([[Tutorial/Building-a-user-interface]]): `ui_counter.my`, `ui_todo.my`, `ui_converter.my`, `ui_settings.my`, `ui_timer.my`, `ui_notes.my`; each runs headless without an argument and opens a window with `show`. A bigger one, a project of its own with components, previews and integration tests: `examples/genbeya_lite/` (its README)
9. What the checker rejects: `examples/errors/`, one program per error, its expected message in its first line; and `regressions.my`, the accepted programs that once broke

## Use the compiler directly

```bash
build/stage3 examples/hello.my lib > hello.s
as --64 -o hello.o hello.s && ld -o hello hello.o && ./hello
```

The second argument of the compiler is the folder that contains `std/` (by default `lib` next to its `build/` directory); `build/myla build` does the same in one step. Details: [[Development/Bootstrap]].

## Run the tests

```bash
scripts/test.sh fast        # the quick burn tests, about a minute once the tools are cached (2026-11-06, bae1a7f)
scripts/test.sh             # all of them (python3 -m unittest discover -s tests/burn -t .), about 5 minutes (2026-11-06, bae1a7f)
```

What each suite guarantees and the current results: [[Development/Testing]].

## Editor support

The VS Code extension in `vscode-extension/myla/` starts the language server written in Myla, `build/myla-lsp` (diagnostics, outline, go to definition, hover, references, completion, semantic highlighting), runs, tests and builds the current file, and debugs it with gdb (`F5`). It finds the tools in the repository's `build/`, so run `scripts/bootstrap.sh` first and open the repository as a workspace folder (or point `myla.compilerPath` at it). Debugging needs gdb: `sudo apt install gdb`.

Install it from a `.vsix`:

- **From CI:** every CI run uploads the extension as the artifact `myla-vscode-extension` (on GitHub: the run's page under *Actions*, *Artifacts*). Unzip the download to get `myla-language-support-<version>.vsix`.
- **Or build it:**

  ```bash
  cd vscode-extension/myla
  npm ci
  npx vsce package          # myla-language-support-<version>.vsix
  ```

Then `code --install-extension myla-language-support-<version>.vsix`, or *Extensions: Install from VSIX…* in VS Code. See [[Architecture/Editor-tooling]] for how it works and [[Development/Debugging]] for debugging.
