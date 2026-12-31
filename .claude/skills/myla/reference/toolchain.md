# Toolchain reference

What `build/myla` and the repository's scripts do, read from the code (`selfhost/main.my`, `driver.my`, `project*.my`, `fetch.my`, `repl.my`, `harness.my`, `test_programs.my`, `interp.my`, `scripts/`, `.github/workflows/ci.yml`). `build/myla --help` prints the usage on stdout (exit 0).

## Commands

The mode is chosen by the arguments, not by the directory: **file mode** when the first argument after the command that isn't an option ends in `.my`, else **project mode** (finds `myla.toml` in the working directory or above; none: `myla: no myla.toml in this directory or above it`, exit 1). `new`, `clean`, `fetch` and `repl` take no file. A file with a `myla.toml` above it is loaded with that project, from any working directory (MYLA-1325): its packages and features, and `src/` as the import root for a file of `src/` or `tests/`; a project that doesn't load is an error. `--root` turns this off.

| Command | Does |
| --- | --- |
| `myla run f.my [opts] [args…]` | build the program as `build --checked` does, into a cache (below), and run it: its argv is `[f.my, args…]`, the standard streams and the exit status are passed through. Arguments after the file that aren't `--stdlib`/`--package`/`--root`/`--feature` go to the program, flags included; `--stdlib x` can't be passed to a program. Without the machine's assembler or linker on `PATH`: `myla: 'as' was not found, so the program is interpreted (`myla interp`); building it needs …` on stderr, then as `interp` (MYLA-1180, the proposed D349) |
| `myla interp f.my [opts] [args…]` | load, check, interpret `main` (or the `#main` function), as `myla run` did before MYLA-1180; argv and arguments as `run`'s |
| `myla test f.my [g.my …] [--only t] [--list] [--native] [--target T] [--timeout s]` | the `#test` cases declared **in `f.my` itself** (not in modules it imports); `--timeout`: a case's time limit in seconds, 60 by default, 0 for none (D259: `FAIL  f: timed out after 60 s`); several files: each one's report under `== f.my`, with `--native` built as one program (`selfhost/harness_set.my`) |
| `myla build f.my [-o out] [-g] [--symbols] [--checked] [--target T]` | native binary (default `a.out`) without its functions' names, unless `-g` or `--symbols` (D518); writes `out.s`, `out.o`, runs the assembler and linker, removes both; prints nothing on success |
| `myla check f.my [--target T]` | type-check; prints `ok` on stdout (warnings on stderr first), exit 0; `--target`: with that target's std.platform, std.path, … (MYLA-798) |
| `myla preview f.my [--list] [--only name] [--font path]` | a file's `#preview` functions (MYLA-1264, `selfhost/preview_cmd.my`): `--list` prints a JSON array (`name`, `title`, `line`, `column` of the attribute, `width`, `height`, `scale` or `null`, `kind` `view`/`model`) from the check, no build; else builds the file with a generated `#main` into the run cache (its own entry) and serves one preview on stdin/stdout as JSON lines (protocol 1, `docs/Project/Editor-plan.md`): `hello`, `frame` (PNG of the damage, base64), `tree`, `error` (then exit 1); exit 0 on `{"quit": true}` or the input's end. Unknown `--only`: the names listed, exit 1 |
| `myla repl` | interactive interpreter (below) |
| `myla new [--lib] <name>` | creates `<name>/myla.toml`, `.gitignore` (`build/`, `.myla/`), `src/main.my` (a `greeting` function with a `#test` and a `main`) or with `--lib` `src/<name>.my` (a `pub fun greeting`). Name: ASCII letter then letters, digits, `_`; not a keyword, not `std`; directory must not exist |
| `myla build [-g] [--symbols] [--checked] [--target T]` | project: `src/main.my` → `build/<name>` (`-o` is accepted and ignored) |
| `myla run [args…]` | project: builds `src/main.my` (checked) into the project's cache, `build/run/`, and runs it |
| `myla interp [args…]` | project: interprets `src/main.my` |
| `myla test [--only t] [--list] [--native] [--target T] [--timeout s]` | project: every `.my` under `src/` (recursively, sorted, dot-names skipped), then `tests/` (below) |
| `myla check` | project: checks every file under `src/`; prints **nothing** on success (no `ok`) |
| `myla clean [--deps]` | removes `build/` (and `.myla/`); needs only the manifest |
| `myla fetch [--update]` | resolves Git dependencies, checks them out, writes `myla.lock` (`--update`: ignores the lock and re-resolves every one) |
| `myla i18n check\|gen\|stats [--locales d] [--reference tag] [--module f.my] [--domain n] [--features]` | the message catalogs (`[i18n]` of `myla.toml`, `selfhost/i18n_cmd.my`, MYLA-1634): `check` compares each `locales/<tag>.ftl` with the reference's and the module with what `gen` writes (`error: locales/de-CH.ftl:1: 'cancel' has no argument $count (it has none)`, warnings for untranslated messages and plural keys, `N errors, M warnings`, exit 1 for an error); `gen` checks, then writes the typed module (`src/msg.my`: a function per message returning `i18n.Message`, `catalog(tag)`, `catalog_for(tags)`, `locales()`); `stats` counts per locale what is translated, missing and the same as the reference's, and the messages no source names. A project's `myla test` runs the check first (`== myla i18n check`) |

Options valid with every command, before or after the file:

- `--stdlib <dir>`: a directory holding `std/` and `ui/` (default `$MYLA_STDLIB`, else the library compiled into `myla`, whose files errors name `<myla>/std/option.my`, `<myla>/ui/app.my`). A module of a copy of the library on disk (`myla test lib/std/data/yaml.my`, `lib/ui/view.my`) is loaded with that copy automatically.
- `--package name=dir` (repeatable): `import name…` resolves in `dir`. The project commands pass these themselves (`name=<dep>/src`). `--package dir` (no `=`, `build/myla` only, D400, MYLA-1503) names the package by its `myla.toml`'s `[package] name`, else its folder's name: a directory with `myla.toml` and `src/` gives its `src/`, a `src/` the name of the folder above it; a folder like `my-app` without a manifest naming it is `module error: the package in '…/my-app' has no name: … set one in its myla.toml ([package] name = "my_app") or write --package name=…`. The program gets a name the same way (its project root's folder or `myla.toml`; a project's root package), which only messages use (`private to package 'app'`); without one it still runs.
- `--feature <package>.<name>=true|false` (repeatable): a feature put in or left out (D520), after the project's `[features]`; lib/ui's are `ui.automation`, `ui.atspi`, `ui.uia` and `ui.locale_<tag>` (`de_ch`, `en_us`, `fr`, `fr_ch`, `it`, `it_ch`, `vi`).
- `--root <dir>`: the root absolute imports (`from util.strs import f`) resolve in, and nothing is taken from a project; default `src/` for a file of a project's `src/` or `tests/`, else the file's directory.

`--target T` is `x86_64-linux`, `aarch64-linux`, `wasm32-wasi` or `x86_64-windows` (anything else: `myla: unknown target 'T' (…)`, exit 1; each target is a record in `selfhost/target.my`, `parse_target`, MYLA-700); the default is the machine's. `x86_64-windows` (MYLA-702) builds a static console PE32+ that imports only system DLLs (kernel32; bcrypt and the synch API set's DLL where it takes random bytes or parks, MYLA-722) (default output `a.exe`, a project's `build/<name>.exe`); it has the standard streams, the heap, the clocks, the arguments and the environment, files, directories and the working directory (MYLA-704: UTF-16 at the API, std.path on Windows' paths, `lib/std/path_windows.my`), tasks on `MYLA_THREADS` workers (threads, MYLA-703) and a stack overflow reported as on Linux, child processes (MYLA-705: `CreateProcessW`, the program found on `PATH` with `PATHEXT`, a batch file run by cmd, the exit code's 32 bits), random bytes (bcrypt, MYLA-722), sockets over Winsock with the poller on an I/O completion port (MYLA-706; a child's pipes named pipes, `write_async` suspending its task, MYLA-726), and the console as the terminal and its control events as signals (MYLA-707: Ctrl-C and Ctrl-Break SIGINT, the console's close SIGTERM). With `test` it implies `--native`. Tools per target, found on `PATH`: own Linux target `as --64`/`as` + `ld`; the other Linux target `clang --target=<triple>-linux-gnu -c` + `ld.lld -static`; wasm32 `clang --target=wasm32-wasi -mtail-call -mbulk-memory -mnontrapping-fptoint -msign-ext -msimd128` + `wasm-ld --stack-first -z stack-size=8388608`; Windows (D211) `clang --target=x86_64-pc-windows-msvc -c`, `llvm-dlltool -m i386:x86-64 -d <out>.<dll>.def -l <out>.<dll>.lib` for each system DLL the program calls (the functions it calls of it; a function is kernel32's unless `windows_dlls` in `selfhost/codegen.my` names its DLL), all of them linked, `lld-link /nologo /subsystem:console /entry:_start /nodefaultlib /stack:125829120` (with `-g` also `/debug:dwarf /opt:ref`, MYLA-757). A missing tool: `myla: 'clang' was not found: building for aarch64-linux here needs clang and ld.lld`. `-g` is x86-64 Linux's and Windows' (DWARF in the `.exe`, for gdb and lldb, MYLA-757; elsewhere `myla: -g is not supported for aarch64-linux yet`). Run a wasm module with `node tools/wasm/run.mjs prog.wasm [args…]` (exit code passed on; a trap is `runtime error: …`, exit 1); an aarch64 binary on x86-64 with `qemu-aarch64 ./prog`; a Windows one under Wine (`WINEDEBUG=-all /usr/lib/wine/wine64 prog.exe`; `MYLA_EMULATOR` names it for `myla test --target x86_64-windows`, whose cases run as children of the harness, MYLA-705, which Wine starts itself).

### `myla run`: built, from a cache (MYLA-1180, the proposed D349)

- **What it means.** The program's output, exit status and runtime-error text and position are the interpreter's: it is built `--checked`, so integer overflow traps (D175). What differs from `myla interp`: a runtime error's source line has one caret, where the interpreter underlines the whole expression (the build puts the program's own lines beside its error positions, `quote_sources` in `selfhost/codegen.my`, MYLA-1201; `myla build`'s programs print message and place alone); recursion goes as deep as native code's 120 MiB stack, not the interpreter's 2,500 calls; tasks run in parallel on `MYLA_THREADS` workers; `MYLA_SCHED` is read by the program, `MYLA_TIME=virtual` isn't (interpret for it); the raw-memory primitives are refused as by `build`. On Linux `myla` becomes the program (execve, `std.platform.become_program`, MYLA-1200), so the process that was started is the program: signals reach it once, from a terminal, `kill` or `timeout`, and its end is its own. On Windows the program is a child, which gets the console's Ctrl-C and close event itself while myla waits.
- **The cache.** A file's programs live under `$XDG_CACHE_HOME/myla/run/` (else `$HOME/.cache/myla/run/`; on Windows `%LOCALAPPDATA%\myla\run\`; without either, `<temp>/myla-cache/run/`), a project's under `build/run/` (`myla clean` removes them). An entry per program, `<name>-<16 hex>`, keyed by a hash of the working directory, the file, `--stdlib`, `--root`, `--package` as written and the target; it holds `program` and the manifest `deps`: the tool (its path, size and time: a rebuilt `myla` builds again), the key, and a hash of each file the program's modules were read from (the embedded library's are the tool's). A run whose manifest holds builds nothing, needs no assembler, and prints the warnings the build printed. A build compiles first (an error leaves the cache untouched), removes the old manifest and program, links in a scratch directory of the entry, renames the program in, writes the manifest last; a failed or killed build leaves nothing a later run takes. A cache root keeps its 32 newest entries (by their manifest's time), the others removed when a program is built.
- `myla test` is unchanged (interpreted; `--native` builds); the REPL and the wasm playground interpret.

### Exit status and diagnostics

| Status | When |
| --- | --- |
| 0 | success; `myla test` all passed, or no cases (`no #test cases found.`) |
| 1 | any lex/parse/module/type error, a runtime error, a failed test case, `no #test cases match 'x'.`, a failed build step, a project error |
| 2 | no command, unknown command (`myla: unknown command 'x'`), unknown option (`myla: unknown option '-x'`): message then usage on stderr |
| n | `myla run`, `myla interp`: the program's `exit(n)`; `myla repl`: an `exit(n)` typed in it |

Diagnostics go to stderr, Rust style (not `file:line:col: …`):

```
type error: cannot assign value of type 'str' to binding of type 'int32'
  --> te.my:2:5
  |
2 |     let x: int = "a"
  |     ^^^^^^^^^^^^^^^^
```

Kinds: `lex error`, `parse error`, `module error` (`cannot read module 'missing.my'`), `type error`, `runtime error`, `manifest error` / `lock file error` (with the `myla.toml` position), `warning[primitive]`, `warning[reentrancy]`, `warning[unused_result]`, `warning[early_defer]` (followed by `note:` and `help:` lines; silenced by `#allow(name)` on a function, method or `impl`). Several errors of one stage print a blank line apart, then `error: aborting due to N previous errors`. CLI-level problems are `myla: <message>`. A program without an entry point: `myla run`/`interp`/`build` fail with `no entry point: define '#main' or a function named 'main'`, `myla check` accepts it. Warnings print on `check`, `run`, `interp` and `build` alike (`run` prints a cached program's again).

## Testing

### `#test` forms

| Form | Meaning |
| --- | --- |
| `#test(a, b)[v]` | a case: call with `a, b`, compare the result with `v` structurally (maps whatever their order). Several may be stacked; reported `f #1`, `f #2` |
| `#test(a)[v] // label` | named case: `PASS  f #1 (label)` |
| `#test(recv, a)[v]` above a method inside its `impl` | receiver first; reported `T.m #1`, `int32.m`, `[str].m` (only the result of a `var self` method is compared) |
| `#test(a)[panic("msg")]` | passes when the call ends in a runtime error with exactly `msg` |
| `#test(a)[exit(n)]` | passes when the call ends with `exit(n)` (`exit(0)` included) |
| bare `#test` on `fun t()` or `fun t() -> Result<(), E>` | test function: passes on return / `Ok(())`; fails on a runtime error, `exit`, or `Err(e)` (shown as `{}` shows it); reported by name, `PASS  t` |
| `#test…` on an `async fun` | the case runs as the entry task of its own program; children must end; a child's failure fails it |

Not allowed: cases on generic functions, on methods of generic impls or with type parameters, on actor methods and async methods. Arguments are constant-like expressions (literals, constants, struct and enum literals; no local variables). `#test` never affects `run` or `build`.

`std.test` (`import std.test as test`): `expect(cond, msg = "expectation failed")`, `expect_eq(got, want)` (`expected 3, got 4`; `T: Eq + Format`), `expect_ne(got, other)`, `fail(msg)`, `temp_dir()` and `temp_file()` (fresh, under `$TMPDIR` or `/tmp`, removed when the case ends; outside `myla test` a runtime error), `file()` (the absolute path of the file whose cases run; the same outside), `program()` (the project's built program; elsewhere the runtime error `test.program() needs a project with a program: run 'myla test' in it`). Every failure is a runtime error.

```myla
import std.test as test
import std.fs as fs
from std.process import exit

#test(1, 2)[3] // small numbers
#test(-1, 1)[0]
fun add(a: int, b: int) -> int {
    return a + b
}

#test(0)[panic("division by zero")]
#test(1)[exit(3)]
#test(2)[5]
fun tenth(n: int) -> int {
    if n == 1 { exit(3) }
    return 10 / n
}

struct Counter { n: int }

impl Counter {
    #test(Counter { n: 2 }, 3)[5]
    fun plus(self, k: int) -> int {
        return self.n + k
    }
}

#test
fun scratch_dir_is_fresh() -> Result<(), fs.IoError> {
    let d = test.temp_dir()
    fs.write_to_file(d + "/a.txt", "hi")?
    test.expect_eq(fs.read_to_string(d + "/a.txt")?, "hi")
    return Ok(())
}

#test(5)[25]
async fun square(n: int) -> int {
    return n * n
}

fun main() {
    print(add(1, 2))
}
// output:
// 3
```

### Running

- Report, after what the cases printed themselves: `PASS  add #1 (small numbers)`, `FAIL  add #2: expected 5, got 4`, `FAIL  f #1: runtime error: <msg>`, `FAIL  f #1: exited with status 3`, `FAIL  f #1: expected runtime error 'm', got 2`; a failed case's own stdout follows under it as `      | line` (a passing case's isn't shown); then a blank line and `6/8 passed.` (project: `5/5 passed in 5 files.`).
- `--only <text>`: the cases whose **function name** contains the text (`T.m` for a method; not the label, not `#2`); in a project also test programs whose path contains it. `--list`: prints the case names (`add #1 (small numbers)`), runs nothing, exit 0.
- Interpreted (`myla test`): a failure ends that case only; its deferred blocks run (a failing one adds `; deferred block: runtime error: …`; one that fails as the case returns is the case's failure, natively too); integer overflow always traps. `MYLA_SCHED`/`MYLA_TIME` are not read: tasks run in the default order. A case past its time limit stops without its deferred blocks; one blocked in a system call (waiting for a child process) can't be stopped interpreted.
- `--native` / `--target T`: builds a harness (`selfhost/harness.my`: the file's text, `main`/`#main` blanked, plus a case dispatcher and a `#main` calling `std.test`'s runner) **checked**, in `$TMPDIR/myla-test-<ns>/` (std.fs's `temp_root`: on Windows `%TEMP%`, joined with `\`), runs every case in a child process of itself; same report. Differences: a failed case runs no deferred block. A case sees only the program in `process.args()`, as interpreted. The runner kills a case past its time limit; on Linux each case leads a process group, killed as it ends, and dies with the runner, which dies with `myla test` (D259); a watcher (`<harness> --watch-groups`, MYLA-819) kills the running case's group when the runner dies. Interpreted, a case's waits in the system (a child it runs or reaps, a read, a socket's wait) end at the limit too, and the children it didn't reap are killed as it ends (MYLA-818). Other targets run under `$MYLA_EMULATOR` (split on spaces) else `qemu-aarch64` for aarch64; **wasm32 has no default**: `MYLA_EMULATOR="node tools/wasm/run.mjs" myla test f.my --target wasm32-wasi` (without it: `myla: cannot run the test harness with '…/harness'`). On wasm32 (no processes) the harness runs `--from <k>` repeatedly. A harness that doesn't build is kept as `…/harness.my`. A file whose function calls `main` doesn't build as a harness.

### Projects

`myla test` in a project: (1) if `tests/` exists and the project has `src/main.my`, it first builds the program **checked** to `build/<name>` (`test.program()`); (2) each file under `src/`, then each non-program file under `tests/`, runs its own cases, a `== src/x.my` block per file that has any; (3) test programs under `tests/` under `== tests/`, `PASS  tests/echo.my`. Dependencies' cases don't run. A file that doesn't compile: its error, then `myla: N files not compiled`, exit 1.

A **test program** is a file whose trailing `//` comment block contains a line `// output:`; sections in any order, each line is the text after `// ` (or `//`):

| Directive | Meaning (default) |
| --- | --- |
| `// output:` | exact stdout (required; makes the file a test program) |
| `// input:` | stdin (empty) |
| `// exit: n` | exit status (0) |
| `// stderr:` | stderr must **start** with these lines (not compared) |

It runs through `myla interp <file> --root src …` (or built, with `--native`). Failures: `FAIL  tests/x.my: output differs` with `expected:`/`got:` blocks, `exited with status 1, expected 0`, `stderr differs`, `killed by signal 9, …`.

```myla fragment
// tests/fails_cleanly.my
from std.io import stdin

fun main() {
    var r = stdin()
    match r.read_line() {
        Ok(Some(l)) => { print("got " + l) },
        _ => {},
    }
    panic("bad")
}
// input:
// zz
// output:
// got zz
// exit: 1
// stderr:
// runtime error: bad
```

## `myla.toml`, `myla.lock`

```toml
[package]
name = "app"            # the package-name rules of `myla new`; left out: the folder's name (D400)
version = "0.1.0"       # required string
description = "…"       # optional string
license = "MIT"         # optional string
authors = ["A <a@b>"]   # optional array of strings

[dependencies]
shapes = { path = "../shapes" }                                  # relative to this manifest
geo = { git = "https://example.org/geo.git", tag = "v1.2" }      # or branch = "main", or rev = "<40 hex>", or none: default branch
```

- `[features]`: `ui.automation = false` leaves a feature of a package (a `pub const AUTOMATION: bool` of its module `features`, `lib/ui/features.my`) out of the build (D520); only the root's table counts.
- `[modules]`: `internal = ["wire", "parts.*"]` (MYLA-2000) lists modules no other package may import (`cannot import 'geo.wire': the module is internal to package 'geo'`): an exact path below the package, or `x.*` for everything below `x` but not `x`; or instead `public = ["shapes"]` (MYLA-2040), the modules others may import, in the same patterns, everything else being internal but the root module `geo` (`public = []`: only that); both lists are a `manifest error`; `except = ["parts.gear"]` beside either takes modules out of it again (MYLA-2041); what a public module `pub from`s stays reachable. `lib/std`, `lib/ui` and `lib/nn` have such a manifest.
- Only `[package]`, `[dependencies]`, `[modules]`, `[features]` and `[i18n]` (`reference = "en-GB"`, `locales = "locales"`, `module = "src/msg.my"`, `domain` = the package's name; all optional, MYLA-1634) at the top; any other key is a `manifest error: unknown key …` with its position. A dependency is a table with exactly one of `path`/`git`, at most one of `tag`/`branch`/`rev` (only with `git`); `shapes = "1.0"` is an error.
- A dependency must have `myla.toml` whose `name` (else its folder's name; a Git checkout's, its key) equals its key, and a library `src/<name>.my`; it is imported as `import shapes` (`shapes.greeting(…)`) or `from shapes import greeting`, and its other modules as `from shapes.util import …`. One version per name across the graph (`two versions of package 'x': …`).
- Layout: `src/main.my` (program), `src/<name>.my` (library), `tests/`, `build/` (output), `.myla/deps/<name>-<commit>/` (Git checkouts, never changed afterwards; cloned into `….partial`, then renamed).
- Git: `git` on `PATH`, `GIT_TERMINAL_PROMPT=0`. A Git dependency with no current lock entry is an error for every command but `fetch` (`dependency 'geo' is not locked: run `myla fetch``); a locked commit not checked out yet is checked out by `build`/`run`/`test`/`check` (`fetching geo tag v1.2 (0c296e7)` on stderr).
- `myla.lock` (written by `fetch`, commit it): `# Written by `myla fetch`. Commit it; don't edit it.`, `version = 1`, then per package `[git.<name>]` with `url`, the `tag`/`branch`/`rev` asked for, and `commit` (40 hex).

## REPL (`myla repl [--stdlib d] [--package n=d]`)

- Prompts `myla> ` and `...   ` on stderr; values and output on stdout. An input continues while a bracket is open.
- An input starting with a declaration (all a file takes: `async fun`, `actor` and `view` too; `parser.begins_declaration`) joins the session; anything else is statements, run once in a scope holding earlier variables (a later `let` may shadow). A final expression's value is shown as source (`"hi"`, `[1, 2]`, `Some(1.5)`, `P { x: 1 }`); `let` shows nothing.
- `await` runs at the prompt. Child tasks (`async let`) end with the input that starts them, their results still awaitable later; actors, channels and notifiers live on. A `defer` runs as its input ends.
- No `:commands`. End: Ctrl-D on an empty line (or end of piped input), status 0; `exit(n)` ends with `n`. On a terminal: line editing and history (std.term); Ctrl-C drops the current input. Errors are reported against `<input>:line:col` and leave the session unchanged.

## Environment variables

| Variable | Read by | Effect |
| --- | --- | --- |
| `MYLA_STDLIB` | all tools, LSP | directory holding `std/` (like `--stdlib`); a missing one is a module error |
| `MYLA_THREADS` | native binaries | worker count; default the CPUs the process may use; clamped to 1..32; ignored on wasm32 and by the interpreter |
| `MYLA_SCHED` | `myla interp`, native binaries (`myla run`'s too) | ready-task order: default newest first; `fifo` oldest first; `seed:N` pseudo-random end per task; exact spelling (`Fifo` is the default). Not read by `myla test` |
| `MYLA_TIME=virtual` | `myla interp` only (not a built program, so not `myla run`) | the interpreter's monotonic clock jumps to the next deadline when no task is ready (sleeps cost nothing); wall clock unaffected |
| `MYLA_LOCALE` | `std.i18n.system_locales()` | the user's languages over `LANGUAGE`, `LC_ALL`, `LC_MESSAGES`, `LANG` and Windows' own: a tag or tags separated by `:` (`qps` the pseudo-locale) |
| `MYLA_LOG` | `std.log` | `error`, `warn` (default, also for unknown values), `info`, `debug`, `off`; any case |
| `MYLA_EMULATOR` | `myla test --target` | the command the harness and test programs run under (`node tools/wasm/run.mjs`) |
| `MYLA_TEST_PROGRAM`, `MYLA_TEST_DIR`, `MYLA_TEST_EMULATOR`, `MYLA_TEST_TOOL`, `MYLA_TEST_FILE`, `MYLA_TEST_TIMEOUT` | set by `myla test` for harnesses | `test.program()`, the scratch root, the emulator for child cases, a case's time limit in seconds (`--timeout`; none when unset), the harness's own path for the test tool (`__test_tool()`: the child std.process's cases start, `<harness> --test-tool <step>…`, interpreted `myla --test-tool …`, MYLA-727), the absolute path of the file whose cases run (`__test_file()`, MYLA-1277) |
| `TMPDIR` | `myla test`, `std.test` | scratch root (default `/tmp`; on Windows `%TEMP%`, std.fs's `temp_root`) |
| `MYLA_OS`, `MYLA_ARCH`, `AS`, `LD`, `DLLTOOL`, `MYLA_RUN` | `scripts/host.sh` | bootstrap another machine's seed here (system `linux`/`windows`, arch, assembler and linker, Windows' llvm-dlltool, emulator to run stages under: `MYLA_OS=windows MYLA_RUN=wine64` for Windows' under Wine) |
| `MYLA` | `scripts/build-page.sh` | the compiler to use (default `build/myla`) |
| `PYTHON` | `scripts/test.sh` | interpreter (default `python3`) |
| `MYLA_REQUIRE_TARGETS=1`, `MYLA_REQUIRE_BROWSER=1` | burn tests | fail instead of skip when clang/lld/llvm-dlltool/qemu/Wine or Playwright are missing (CI sets them) |
| `MYLA_TEST_TARGET` | burn tests | the target `scripts/test-target.py` runs a suite for |
| `MYLA_PIN_DIAGNOSTICS=1` | `test_error_corpus` | writes missing `examples/errors/*.stderr` pins |
| `MYLA_PIN_EXPECTATIONS=1` / `all` | `test_selfhost_lexer`, `test_selfhost_parser` | writes missing token and tree pins of the examples and the error corpus, `tests/burn/data/expected/` (MYLA-288); `all` rewrites changed ones |
| `MYLA_GENERATED=full`, `MYLA_GENERATED_SEED` | generated burn suites | all cases / another sample than seed 555's; a failure names both (D262) |

## Runtime semantics a program author meets

- **Interpreter vs native.** Same stdout and exit status (CI and the doc-block test compare them). Differences: a runtime error in the interpreter shows the source line and carets, natively only `runtime error: <msg>` and `  --> file:line:col`; the interpreter's call depth stops at **2500** calls (`runtime error: stack overflow`, no position) where native code has a 120 MiB main stack (100000-deep recursion is fine natively, `become` avoids the limit in both); overflow traps in `interp`/`run`/`test`/`build --checked` and wraps in a plain `build`, where a too-large shift count is masked; native tasks run in parallel on several workers, the interpreter one at a time; raw-memory primitives are native-only (`'__load64' reads and writes raw memory, which only native code does`).
- **Task order** (interpreter, and native on one worker, identical): `async let` doesn't start the child; children run when the parent suspends (`await`), newest ready first, depth first; `await task.yield()` goes behind the others. A failure in any task reports at once and ends the program (exit 1). All tasks blocked: `runtime error: every task waits for another one`.
- **Runtime error texts** (the same natively, `[panic("…")]` matches them exactly):

| Text | Cause |
| --- | --- |
| `integer overflow` | `+ - *`, unary `-`, `MIN / -1` (checked modes) |
| `shift amount out of range` | shift count ≥ width or negative (checked modes) |
| `division by zero`, `modulo by zero` | integer `/`, `%` by 0 |
| `list index 5 out of bounds (len 3)` | also `-1`; a byte list too |
| `string index 5 out of bounds (len 2)` | `s[i]` |
| `map key 'b' not found` | `m[k]` read; key written as a value (`'b'`, `3`, `P { x: 1 }`) |
| `pop from an empty list` | `xs.pop()` |
| `slice step is zero` | `xs[::0]` |
| `a slice bound inside a character` | `s[a:b]` splitting a UTF-8 character |
| `string range 0..5 out of bounds (len 2)` | `sb.append(s, start, end)` |
| `invalid char: 1114112 is not a Unicode scalar value` | `c + n` past a scalar |
| `assertion failed` / the message | `assert(c)` / `assert(c, msg)` |
| the message | `panic(msg)`, `opt.expect(msg)`, `res.expect(msg)` (position inside `<myla>/std/option.my`) |
| `reached unreachable code` | `unreachable()` |
| `stack overflow` | deep recursion (no position) |
| `use of a closed notifier` | a `task.notifier()` after `close()` |
| `every task waits for another one` | deadlock |
| `no entry point: define '#main' or a function named 'main'` | `run`/`interp` without `main` |

A literal format spec in `format`/an f-string is checked at compile time (`type error: invalid format spec 'zz'`); only `x.format(spec)` with a computed spec fails at run time, at the call: `invalid format spec 'zz'`, or one that doesn't fit the type, `the format spec 'x' needs an integer, found 'float64'` (MYLA-792).

## Scripts

| Script | Purpose |
| --- | --- |
| `scripts/bootstrap.sh [OUT=build]` | stage0 = the machine's seed (`bootstrap/seed.s` x86-64, `seed-aarch64.s` aarch64, `seed-windows.s` x86-64 Windows under Git Bash, MYLA-709) assembled; **embed**: stage0 builds `tools/embed` which rewrites `selfhost/embedded_std.my` from `lib/` if it changed (a tracked file: commit it); stage1 `gen_tool` = stage0 compiling `selfhost/gen_main.my`; stage2, stage3; asserts `stage2.s == stage3.s` byte for byte; stage3 builds `build/myla` (from `selfhost/main.my`) and `build/myla-lsp`; smoke-tests a type error (exit 1) and an LSP initialize/shutdown. Linux needs `as`, `ld`; Windows (Git Bash) clang, llvm-dlltool and lld-link, each program a `.exe` (`build/myla.exe`, `build/myla-lsp.exe`), linked by `myla build --target x86_64-windows`'s steps from the assembly's `# import` lines; about 17 s on 2026-11-13 at `706eaec` |
| `scripts/update-seed.sh` | bootstraps into `build/seed-update`, checks the eight implicit modules whole (`myla check lib/std/<m>.my --stdlib lib`), writes every seed (`seed.s`, `seed-aarch64.s`, `seed-windows.s`: stage3's output per target, built with an empty embedded library, with a header naming the commit and a sha256); `--out DIR` writes them to `DIR`; target names (`x86_64-windows`) write only theirs. Only when the seed can't bootstrap the sources, as a `Stage:` commit (D207) |
| `scripts/check-seed.sh [BUILD]` | exit 0 when the machine's seed bootstraps the sources (it reports whether each seed is also the current compiler); 1 when `selfhost/embedded_std.my` differs from HEAD; 2 when the seed can't bootstrap the sources (D207). CI and the pre-push hook run it |
| `scripts/host.sh` | sourced: host OS and target (`uname -s`/`-m`), seed, `EXE` (`.exe` on Windows), `asm_to_bin`, `run_tool`, `seed_compile` |
| `scripts/test.sh [fast\|all]` | burn tests via `python3 -m unittest`; `fast` runs the suites under 10 s by `tests/burn/_weights.py`, in parallel |
| `scripts/test-target.py T [MODULE…] [-j N] [--limit S]` | burn suites (each stopped after S seconds, 1,500 by default) for `aarch64-linux` (qemu), `wasm32-wasi` (Node) or `x86_64-windows` (Wine: `/usr/lib/wine/wine64` found, `MYLA_EMULATOR` set, a prefix in `build/wineprefix`), exceptions in `tests/burn/_targets.py`; `host`: every suite for the machine itself, in parallel, each within its limit (MYLA-926) |
| `scripts/stress-native.py [--runs N] [--workers 1,4,16] [--only t…]` | concurrency stress programs natively |
| `scripts/windows-runner.py build OUT` / `run OUT [--wine] [--runs N] [--only t…]` | Windows programs built on Linux with what each must print (`OUT/cases.json`), run on Windows (CI's `windows` job) or under Wine (MYLA-708) |
| `scripts/build.sh f.my [out]` | `build/stage3 f.my lib` piped to `as`/`ld` (stage3 directly) |
| `scripts/build-page.sh [OUT=build/page]` | the wasm playground: `play.wasm` + `tools/wasm/{page.html,myla.mjs,wasi.mjs,mem_fs.mjs}` |
| `scripts/gen_treesitter.sh` | `editor/tree-sitter-myla` and the VS Code TextMate grammar from `grammar/myla.ebnf` |
| `scripts/gen_std_int.py [--check]` | generates `lib/std/int.my` (don't edit it by hand) |
| `scripts/gen_std_simd.py [--check]` | generates `lib/std/simd.my` (don't edit it by hand) |
| `scripts/gen_std_cldr.py [--check\|--oracle]` | generates `lib/std/locale/*.my` from CLDR through Node's `Intl` (plural rules typed from memory, checked against `Intl.PluralRules`); `--oracle` writes `tests/burn/data/i18n_oracle.json`, what `tests/burn/test_i18n.py` compares std.i18n's output with |
| `scripts/gen_unicode_tables.py` | `selfhost/unicode.my` identifier tables |
| `scripts/test_coverage.py [DIR]` | share of value-returning functions with `#test` (target 80 %) |
| `scripts/to_methods.py FILE…` | rewrites `push(xs, v)`-style calls to methods |
| `scripts/install-hooks.sh` | `core.hooksPath = .githooks` (pre-push runs check-seed) |

`justfile`: `just bootstrap`, `just build <src> <out>`, `just run <src> [args]`, `just test <src>`, `just run-all <dir>` (build and run every `.my` there).

The compiler itself: `build/stage3 <file.my> <stdlib-dir> [--target T] [-g] [--checked] [--emit-ir] [--package n=d] [--root d]` writes assembly to stdout (`selfhost/gen_main.my`). Other entry points, for the burn tests: `lex_main`, `parse_main` (`--lazy`), `check_main`, `interp_main`, `project_main`, `floatlit_main`, `play_main` (`play check|run|test`, the wasm playground's toolchain; `check` prints diagnostics as JSON).

## CI (`.github/workflows/ci.yml`, on push to master and PRs)

A pull request's newer push cancels its older run; a master commit's run is never cancelled, so its seeds and tools are uploaded (D207).

| Job | Runs |
| --- | --- |
| `burn` | the whole burn suite with gdb, lldb, clang, lld, llvm, qemu-user, wine64, Node, Go and tree-sitter, `MYLA_REQUIRE_TARGETS=1` |
| `burn-arm64` | the whole burn suite natively on `ubuntu-24.04-arm` (`scripts/test-target.py host`; gdb, clang, lld, llvm, Node, Go, tree-sitter; no qemu or Wine, D296, MYLA-926); the tests that read x86-64 code or need `-g` skip there (`_native.READS_X86`) |
| `burn-windows` | the whole burn suite natively on `windows-latest` (`python scripts/test-target.py host`, `PYTHONUTF8=1`, the image's LLVM, Python and Node; the toolchain bootstrapped from `bootstrap/seed-windows.s`; no Wine, D296, MYLA-926); a test Windows can't run says so (`_native.linux_only(reason)`); an expected message's source path is `_native.shown(path)` (`/` on Windows) |
| `generated` | master only (and a manual run): the five `test_generated_*` modules with `MYLA_GENERATED=full` and `MYLA_GENERATED_SEED` the run's number (D262); a pull request's `burn` runs their sample of seed 555 |
| `targets` (aarch64-linux, wasm32-wasi, x86_64-windows) | `scripts/test-target.py <target>` (Wine for Windows) |
| `wasm-page` | the playground page in Chromium (Playwright) |
| `bootstrap` | `scripts/bootstrap.sh build`, `scripts/check-seed.sh build`, stage3 builds `examples/hello.my`; on a push to master uploads the seeds and the x86-64 `myla`/`myla-lsp` as artifacts (90 days) |
| `bootstrap-arm64` | `just bootstrap` on arm64 (the aarch64 seed), check-seed, every example built vs interpreted, stress runs; on a push to master uploads the aarch64 `myla`/`myla-lsp` |
| `bootstrap-windows` | on `windows-latest` under Git Bash with the image's LLVM: `scripts/bootstrap.sh build` from the Windows seed, check-seed, every example built by `build/myla.exe` vs interpreted (MYLA-709) |
| `windows-build`, `windows` | on Linux, `scripts/windows-runner.py build` (examples, stress programs, test_windows' programs, myla.exe, myla-lsp.exe for `x86_64-windows`); on `windows-latest`, `run` of them, and `myla.exe build` with the image's LLVM; on a push to master uploads `myla.exe`/`myla-lsp.exe` (MYLA-708) |
| `vscode-extension` | typecheck, lint, tests (debugger against gdb), `.vsix` |
| `website` | the website (`website/`, D208): `npm test`, `npm run build:pages` (play.wasm, content from the wiki, `lib/std` via `tools/doc` and `learn/`), `npm run check-course` (every exercise in play.wasm), `npm run e2e` (Playwright) |
| `board` | the task board: `scripts/check_tasks.py` (front matter, states, types, priorities, ids against file names, `[[…]]` references; warnings for `done` with unticked items or without `## Evidence`) and its tests, `tests.burn.test_check_tasks` (MYLA-194) |
| `pages` | master only: the site plus the tools and the `.vsix` under `downloads/`, deployed to GitHub Pages |

## `tools/`

| Tool | What | Built / run |
| --- | --- | --- |
| `tools/lsp/` | language server (stdin/stdout LSP): diagnostics, document symbols, definition, hover, references, rename, workspace symbols, completion, signature help, semantic tokens, a quick fix that writes the methods an `impl` lacks (`async` where the trait's are); projects resolved with their packages. `--stdlib d`; `--resolve f…` prints what each identifier refers to | `build/myla-lsp` by `bootstrap.sh`; used by `vscode-extension/myla` |
| `tools/embed/` | `embed <lib dir> <module> [--check]`: writes `selfhost/embedded_std.my` (library text plus pre-parsed declarations) | by `bootstrap.sh` |
| `tools/grammar/` | `grammar canon <file>`, `grammar treesitter <ebnf> <highlights> <dir>`, `grammar sample <ebnf> <seed> <n> [parse]`, `grammar keywords <ebnf>`, `grammar textmate <ebnf> <template> <out>` | `build/myla build tools/grammar/main.my -o build/grammar` |
| `tools/doc/` | `doc [-o out.json] [--internal] <lib/std/m.my>...` (internal modules left out without `--internal`): each module's public API (signatures from the LSP outline, doc comments, `#test` cases) as JSON, for the website's reference | `build/myla build tools/doc/main.my -o build/website/doc` (by `website/scripts/prepare.mjs`) |
| `tools/wasm/` | `run.mjs` (Node WASI runner, `--argv0 NAME`), `wasi.mjs`, `node_fs.mjs`, `mem_fs.mjs`, `myla.mjs` (`loadMyla(...)` → `check`, `run` (interpreted: `play run`, `myla interp`'s entry; a page builds nothing), `test` in a page), `page.html` | JavaScript, no build; `scripts/build-page.sh` |

`website/` is the Angular site (docs and reference generated from `docs/` and `lib/std`, the editor running `play.wasm` in a worker, the course from `learn/`: each exercise `NN-name.my` with a header of `// title:`, `// xp:`, `// hint:`, optional `// expect:` lines and `// boss: true`, and `NN-name.solution.my`; `docs/Architecture/Website.md`). There is **no formatter** and no `myla fmt`; the tree-sitter grammar is `editor/tree-sitter-myla`, the VS Code extension `vscode-extension/myla` (runs, tests, builds, debugs with gdb).

## Repository test conventions (`tests/burn/`)

- Python `unittest`: `python3 -m unittest tests.burn.test_error_corpus -v` for one module; `scripts/test.sh fast|all`. The tests build their own tools from the seed into `build/test-tools/` (cached by a hash of `lib/std/*.my`, `selfhost/*.my`, `tools/**/*.my`, `bootstrap/seed.s`) and pass `--stdlib lib`: they test the working tree without a bootstrap, but `build/myla` needs `scripts/bootstrap.sh` to see changes.
- **Examples** (`examples/*.my`): add the expected stdout to `EXPECTED` in `test_examples_run.py` and the name to `EXAMPLES` in `test_examples_compile.py` (both tests fail when the lists and the directory differ); every value-returning top-level function needs a `#test` (`test_examples_tests.py`), and all cases must pass.
- **Error corpus** (`examples/errors/*.my`): one line `//~ <lex|parse|module|type|runtime> error: <substring>` anywhere in the file; optional `//~ span: <underlined text>`, `//~ errors: N` with `//~ next: <substring>` per later error, `//~ note: …`, `//~ help: …`, `//~ note span: …`, and `//~ package: name=dir` (a `--package` for the check, its directory under `examples/errors/`, D395). A runtime-error file also needs `//~ native: runtime error: <exact native line>` and, for an overflow, `//~ checked`. A file without a recording from the retired Python toolchain needs `<name>.stderr` beside it, the whole rendered diagnostic (`MYLA_PIN_DIAGNOSTICS=1` writes it; review it).
- **Doc blocks** (`test_doc_blocks.py`, `_b` and `_c`, a third of the blocks each; all: `scripts/test-target.py host test_doc_blocks test_doc_blocks_b test_doc_blocks_c`): every ```` ```myla ```` block in `docs/**/*.md`, `README.md` and `.claude/skills/myla/**/*.md` is written to `main.my` in an empty temp dir and must `check`; with `fun main(` it must `interp` with exit 0 (stdin empty) and build natively with the same stdout; an optional trailing `// output:` section gives the exact stdout (`//` alone = an empty line). ```` ```myla fragment ```` is skipped, ```` ```myla error ```` must fail to check. `.claude/skills/myla/` and `.agents/skills/myla/` must hold the same files.
