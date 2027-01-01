# Getting started

Install Myla, run a first program, and find your way around the `myla` command. After this page, go on with the [[Tutorial]].

[TOC]

## Install

**With the ready-made tools.** The website's Download page has `myla` for Linux (PC and ARM) and Windows. Unpack it, put `myla` in a folder of your `PATH`, and open a new terminal.

To turn programs into machine code, `myla` uses an assembler and a linker:

| System | Install |
| --- | --- |
| Debian, Ubuntu, Raspberry Pi OS | `sudo apt install binutils` |
| Fedora | `sudo dnf install binutils` |
| Windows | [LLVM](https://llvm.org), with its `bin` folder in `PATH` |

Without them, `myla run` still works, more slowly.

**From the source.** On Linux with `git` and `binutils`:

```bash
git clone https://github.com/h3ll5ur7er/myla
cd myla
scripts/bootstrap.sh
```

This takes less than a minute and creates `build/myla`. On Windows, run the same in Git Bash, with LLVM installed. In the pages of this wiki, `myla` stands for this program: write `build/myla`, or add the `build` folder to your `PATH`.

To check: `myla --help` lists the commands.

## A first program

Save this as `hello.my`:

```myla
fun main() {
    let name = "world"
    print(f"Hello, {name}!")
}
// output:
// Hello, world!
```

Then, in the folder where the file is:

```bash
myla run hello.my
```

`// output:` and the lines after it are a comment. In this wiki they show what a program prints.

## When something is wrong

Myla checks the whole program before it starts. A mistake is reported with its place:

```text
type error: unknown name 'nam'
  --> hello.my:3:21
  |
3 |     print(f"Hello, {nam}!")
  |                     ^^^
help: did you mean 'name'?
```

Read the first line, look at the marked place, fix the first error first, and run again. A mistake that only shows while the program runs is a `runtime error`; it stops the program ([[Language/Attributes-and-testing#runtime-errors]]).

## The commands

| Command | Does |
| --- | --- |
| `myla run file.my [arguments]` | builds the program and runs it; the second time it starts at once |
| `myla test file.my` | runs the file's tests ([[Language/Attributes-and-testing]]) |
| `myla check file.my` | looks for errors without running |
| `myla build file.my -o name` | makes a program file you can start and give away |
| `myla interp file.my [arguments]` | runs without building; runtime errors also show the source line |
| `myla repl` | an interactive session: type a line, see its value |
| `myla new name` | starts a [project](#projects) |

Options of `myla build`:

- `--checked`: a number that gets too big for its type stops the program, as under `myla run`. Without it, the number silently wraps around.
- `-g`: adds what a debugger needs.
- `--symbols`: keeps the names of the functions in the program, which makes it larger. Profilers, and the stack traces of a browser, show them. The messages of your program's runtime errors are the same with and without it.
- `--target`: builds [for another system](#building-for-other-systems).
- `--feature name=false`: leaves a part of a package out ([[Language/Modules#parts-a-program-can-be-built-without]]).

`myla run` ends with the status your program sets, 0 if it sets none, and 1 after an error.

### The interactive session

```text
$ myla repl
myla> let xs = [1, 2]
myla> fun twice(n: int) -> int {
...       return n * 2
...   }
myla> twice(xs.len())
4
```

It remembers what you declare: functions, types, actors and imports. You can `await` a call right at the prompt. A child task you start with `async let` runs to its end before the next prompt, and you can still read its result then. End the session with Ctrl+D.

## Projects

For more than one file, make a project:

```text
$ myla new hello
created package 'hello' in hello/
$ cd hello
$ myla run
Hello from hello!
$ myla test
== src/main.my
PASS  greeting #1

1/1 passed in 1 file.
$ myla build
```

| File | Holds |
| --- | --- |
| `myla.toml` | the name, the version and the dependencies |
| `src/main.my` | the program; its other modules lie beside it |
| `tests/` | test programs, if you add them ([[Language/Attributes-and-testing#integration-tests-in-a-project]]) |
| `build/` | what `myla build` makes; `myla clean` removes it |

Inside a project, the commands need no file name.

`myla new --lib shapes` makes a library, which other projects can use. They name it in their `myla.toml`:

```toml
[package]
name = "hello"
version = "0.1.0"

[dependencies]
shapes = { path = "../shapes" }
json5 = { git = "https://github.com/example/json5-myla.git", tag = "v1.2.0" }
```

A dependency is a folder on your machine or a Git repository with a `tag`, a `branch` or a `rev` (a commit). `myla fetch` downloads the Git ones and writes the exact versions into `myla.lock`; commit that file. `myla fetch --update` moves to newer versions. In the code, write `import shapes` ([[Language/Modules#packages-dependencies]]).

## Editor

The extension for VS Code, on the Download page, shows errors as you type, completes names, shows a declaration's signature and the comment above it, jumps to definitions, runs and tests the file, and debugs it with F5 (this needs `gdb`). Install it with *Extensions: Install from VSIX…*. If it doesn't find `myla`, set `myla.compilerPath` in the settings.

Other editors can use the language server, `myla-lsp`.

### myla preview

A program with a window can show parts of itself in the editor: functions marked `#preview` ([[Language/Attributes-and-testing#preview]]). The VS Code extension runs `myla preview` for that. By hand, `myla preview file.my --list` prints the previews of a file as JSON; `--only name` serves one of them, and `--font path` picks the font.

## Building for other systems

`myla build app.my --target aarch64-linux` builds for a machine other than yours. This needs LLVM 18 or newer (`clang`, `lld`, and the `llvm` package for Windows programs).

| `--target` | Runs on | To try it on a Linux PC |
| --- | --- | --- |
| `x86_64-linux` | Linux PCs | |
| `aarch64-linux` | Raspberry Pi 4 and 5 (64-bit), ARM servers | `qemu-aarch64` |
| `x86_64-windows` | Windows PCs | Wine |
| `wasm32-wasi` | web pages and Node | Node 22, `node tools/wasm/run.mjs app.wasm` |

What each can do is on [[Language/Targets]].

## The examples, in reading order

The folder `examples/` of the repository has a small program for each topic. Run one with `myla run examples/hello.my`.

1. **Basics:** `hello.my`, `variables.my`, `types_and_aliases.my`, `functions.my`, `control_flow.my`, `loops.my`, `constants.my`, `branches_and_defaults.my`
2. **Data:** `structs.my`, `tuples.my`, `enums.my`, `option-result.my`, `recursion.my`
3. **Collections and text:** `lists.my`, `maps.my`, `strings.my`, `chars.my`, `unicode.my`, `interpolation.my`, `slices_and_formats.my`, `floats.my`
4. **Abstraction:** `methods.my`, `closures.my`, `pipelines.my`, `generics.my`, `generic-types.my`, `traits.my`, `traits_on_builtins.my`, `iterators.my`, `operators.my`
5. **Programs:** `attributes.my`, `time_and_math.my`, the folders `modules/`, `args/`, `readfile/`, `stdio/` and `subprocess/`
6. **Concurrency:** `concurrency.my`
7. **Learning from examples:** `nn_xor.my`, then the programs in `examples/neural_networks`; start them with `myla run examples/nn_xor.my` ([[Tutorial/Training-a-network]]).
8. **Windows and buttons:** `ui_counter.my`, `ui_todo.my`, `ui_converter.my`, `ui_settings.my`, `ui_timer.my`, `ui_notes.my`, `ui_animation.my`; start them with `myla run examples/ui_counter.my show`

## Pitfalls

- **`myla: command not found`**: the folder of `myla` isn't in your `PATH`. Write the whole path, such as `./build/myla`.
- **`cannot find` your file**: the terminal must be in the file's folder. `ls` (Linux) or `dir` (Windows) shows what is there.
- **Arguments for your program** come after the file: `myla run app.my input.txt`.
- **`no entry point`**: the file has no `fun main()`.

## See also

[[Tutorial]], [[Language]], [[Language/Standard-library]].
