# Attributes and testing

[TOC]

## Attributes

An attribute is written on the lines above a declaration: `#name`, optionally followed by `(arguments)` and `[outputs]`. The set is fixed; any other name is a type error. An `impl` block takes `#allow` only; imports take none.

| Attribute | On | Meaning |
| --- | --- | --- |
| `#main` | a non-generic function without parameters | The entry point, instead of the function named `main`; in a module the program imports, nothing: only the entry file's entry point counts ([[MYLA-1191]], D362) |
| `#test(args)[expected]` | a non-generic function or method | One test case; several may be stacked. On a method the receiver is the first argument (D116). The expected value may be `panic("message")` or `exit(n)`, the failure the call must end in (D162) |
| `#test` | a non-generic function without parameters, with no result or a `Result<(), E>` | A test function (D162): it passes when it returns, fails on a runtime error, `exit` or `Err(e)` |
| `#derive(Eq)`, `#derive(Hash)`, `#derive(Eq, Hash)`, `#derive(Json)`, `#derive(Toml)` | a struct or enum, generic too (its impl bounded by the trait, [[MYLA-379]]) | Structural equality and hashing ([[Language/Methods-and-traits]], D163), a JSON form (std.json's `ToJson` and `FromJson`, [[Language/Standard-library/Json]], D172), a TOML form (std.toml's `ToToml` and `FromToml`, [[Language/Standard-library/Toml]], [[MYLA-407]]); `Eq`, `Hash`, `Json` and `Toml` are the traits that can be derived (`cannot derive 'Ord': only 'Eq', 'Hash', 'Json' and 'Toml' are derivable`) |
| `#allow(name, …)` | a function, a method or an `impl` block | Silences the warnings of that name inside it (D161, below) |
| `#track_caller` | a function or a method of a type's own `impl`, generic too; not async, not an actor's or a trait's method, not the entry point | Its `panic`, `assert` and `unreachable` report the position of its call ([[MYLA-435]], [below](#track_caller)) |
| `#preview`, `#preview("Title", width: 380, height: 520, scale: 2)` | a non-generic, non-async function without parameters that returns lib/ui's `View` or `Preview` | A preview an editor shows (`myla preview`, [[MYLA-1263]], [below](#preview)); in a module the program imports, nothing |

Arguments are values, in order; only `#preview` takes named ones (`width: 380`), and a named argument elsewhere is a type error (`'#test' takes no named argument ('n:')`).

## Warnings and #allow

A warning doesn't stop the program: `myla check` reports it and succeeds, `myla run`, `myla interp` and `myla build` report it and go on. Each has a name, shown in its output (`warning[primitive]: …`) and given as the diagnostic's code in the editor (D161):

| Name | Warns about |
| --- | --- |
| `primitive` | a call of one of the standard library's I/O primitives (`__poll`, `__spawn`, …) outside it (D100); the raw-memory ones are errors instead (D152) |
| `reentrancy` | an actor's async method changing a field after an `await` on the strength of what it read before (D95, [[Language/Concurrency]]) |
| `unused_result` | an expression statement whose value is a `Result`, which drops the error it may hold (D322, [below](#a-dropped-result)) |

`#allow(name)` on a function, a method or an `impl` block silences the warnings of that name in its body (the impl's: in all its methods). `#allow(primitive(__poll, __spawn))` silences only those primitives. Several names go in one `#allow`, `#allow(primitive, reentrancy)`. A struct or an actor has no code of its own: its methods are in its `impl`, which takes the `#allow`.

```myla
// the interpreter of a small language runs its I/O itself
#allow(primitive(__getcwd))
fun where() -> str {
    return __getcwd()
}

fun main() {
    print(where().len() > 0)
}
// output:
// true
```

### A dropped Result

A `Result` is how a function says it failed, so a statement that throws one away loses the error: `write(1, s)` to a full disk, `fs.remove_file(p)` of a file that stays. Such an expression statement is `warning[unused_result]: this 'Result' is dropped: an error would go unnoticed` (D322), at the statement, with the help `match it, pass it on with '?', or write 'let _ = …' to drop it on purpose`. So is an arm of a `match` used as a statement whose value is one, and a statement in a `defer` block. An `Option` or any other value dropped stays silent, and so does the standard library's own code in a program.

Handle the error where it matters (`?` in a function that returns a `Result`, or a `match`); where it really can't matter, say so with `let _ = …`, which binds nothing and may be written again in the same block, or keep it with `let r = …`:

```myla
from std.io import println
from std.fs import write_to_file, read_to_string, remove_file, temp_root, IoError
from std.path import join

// `?` passes a failed write on: the caller sees it
fun save(path: str, text: str) -> Result<(), IoError> {
    write_to_file(path, text)?
    return Ok(())
}

fun main() {
    let path = join(temp_root(), "myla-dropped-result.txt")
    match save(path, "kept") {
        Ok(()) => println("saved")
        Err(e) => println(f"not saved: {e}")
    }
    // a scratch file left behind harms nothing: dropped on purpose
    let _ = remove_file(path)
    let _ = remove_file(path)
    println(f"{read_to_string(path).is_err()}")
}
// output:
// saved
// true
```

`#allow(unused_result)` silences it in a function, a method or an `impl` block, for code that drops results by design (a test's cleanup, a best-effort log).

An error can't be allowed: `#allow(primitive(__load64))` is the error "'__load64' reads or writes raw memory, which is an error outside the standard library: '#allow' silences warnings only". A name no warning has (`#allow(unused)`) is a warning itself, so a misspelt `#allow` doesn't go unnoticed. The interpreter's `impl` block in [[selfhost/interp.my]] carries `#allow(primitive)`: it runs a program's I/O through the primitives (MYLA-285).

## #test

```myla
const LIMIT: int = 100

#test(3, 4)[7]
#test(LIMIT, 1)[101]
#test(-1, 1)[0]
fun add(a: int, b: int) -> int {
    return a + b
}

fun main() {
    print(add(1, 2))
}
// output:
// 3
```

- The arguments must match the parameters and the single expected value the result type; both are checked at compile time. They may use literals, constants, struct literals, enum constructors and other expressions without local variables.
- `myla test file.my` runs the cases declared in `file.my` itself, not those of the modules it imports, the standard library's included ([[MYLA-187]]); test a module by naming it. It calls the function for each case in the interpreter and compares the result with the expected value structurally (maps whatever their order). A runtime error (`panic`, a failed `assert` included) fails the case, and so does `exit(n)`; the other cases still run. Once all have run, it prints `PASS  add #1` or `FAIL  add #2: expected 101, got 100` for each (values as the Python interpreter's repr shows them: `True`, `'text'`, chars as code points, `P { x: 1 }`, `E.B(2)`, by their type: a `uint64` unsigned, [[MYLA-361]]), `FAIL  f #1: runtime error: <message>` or `FAIL  f #1: exited with status 3`, and a summary; the exit status is 1 if anything failed. This is what the Python CLI printed, and `build/myla test` prints the same ([[MYLA-81]]); output from the tests themselves comes before the report.
- `#test` never affects `run`, `interp` or `build`.
- **Selection** (D162): `myla test file.my --only <text>` runs the cases whose function's name contains the text (a method's `Type.method`), `--list` prints the cases' names without running them. There are no skips: a case that must not run is removed.
- **A time limit** (D259, [[MYLA-792]]): a case runs for at most `--timeout <s>` seconds, 60 by default (`--timeout 0`: no limit). Past it the case stops, `FAIL  f: timed out after 60 s` whatever it expected, without its deferred blocks, and the next case runs; interpreted the limit is looked at as the case runs its blocks and as its tasks wait, natively the runner kills the case's process. Interpreted, a wait of the case's own in the system (a child process it runs or reaps, a read of a pipe, a wait for a socket) lasts at most until the limit too, and the children a case started and didn't reap are killed when it ends, with what they started (on Linux, as /proc names them), as natively its process group is ([[MYLA-818]]). On Linux the runner's watcher, a process of the harness beside it (`--watch-groups`), kills the running case's group when the runner dies (killed, or with `myla test`), so what the case started doesn't outlive it ([[MYLA-819]]).
- **Output**: what a case prints is kept and shown only when the case fails, under its line, each line after `      | `; a passing case's output isn't shown.
- **Named cases** ([[MYLA-239]]): a `//` comment after a `#test` attribute on its line names the case, and the report shows the name after the number: `#test(-1, -2)[-3] // sums negatives` reports `PASS  add #2 (sums negatives)`, and a failure `FAIL  add #3 (wrong on purpose): expected 5, got 4`. A case without one is reported as before.
- **Methods** (D116) take cases too, written above the method inside its `impl`; the receiver is the first argument, and the report names the case `Type.method` (`PASS  Counter.get #1`, `int32.double #1` for a method on `int`, `[str].width #1` for one on `[str]`, [[MYLA-357]]):

  ```myla
  struct Counter {
      n: int,
  }

  impl Counter {
      #test(Counter { n: 2 }, 3)[5]
      fun plus(self, k: int) -> int {
          return self.n + k
      }
  }
  ```

  For a `var self` method only the result is compared, not the changed receiver. A method of a generic `impl` or with type parameters of its own, an actor's method (its receiver is a running actor, not a value) and an `async` method can't have cases (an async function can, [below](#async-cases)); a method takes `#test`, `#allow` and `#track_caller`, no other attribute.

Every value-returning function in `examples/` carries tests, and the burn tests enforce that ([[Development/Conventions]]); in `selfhost/` some do ([[MYLA-184]]). A `#test` in an imported module can use that module's own declarations ([[MYLA-11]]).

### Test functions

A test that is a body rather than a line is a function without parameters under a bare `#test` (D162, [[MYLA-303]]): sugar for `#test()[()]`, named by the function's name, reported as `PASS  writes_and_reads`. It passes when it returns and fails on a runtime error (`assert`, `panic`, a failed expectation of `std.test`) or `exit`. Its result is none, or `Result<(), E>`: `Ok(())` passes, `Err(e)` fails the case with `e` shown as `{}` would show it (`FAIL  reads_the_config: not found (NotFound)`, an `IoError`'s message, D173), so `?` is the way to say "and that must work". An `Err` whose text is empty fails too, as `FAIL  reads_the_config` with no detail; a value with no `{}` form is shown in the report's form (`()`, `[1, 2]`), a function as `<function>` ([[MYLA-547]]). A test function is an ordinary function in every other way: it may be called, it takes `defer`, and `myla build` drops it with the cases.

```myla
import std.test as test
import std.fs as fs
from std.fs import IoError

#test
fun writes_and_reads() -> Result<(), IoError> {
    let d = test.temp_dir()
    fs.write_to_file(d + "/a.txt", "hello")?
    test.expect_eq(fs.read_to_string(d + "/a.txt")?, "hello")
    return Ok(())
}

#test // a port above 65535 is refused
fun rejects_a_bad_port() {
    match parse_port("70000") {
        Some(p) => { test.fail(f"accepted {p}") },
        None => {},
    }
}

fun parse_port(text: str) -> Option<int> {
    var n = 0
    for c in text.chars() {
        if c < '0' || c > '9' { return None }
        n = n * 10 + (c as int - '0' as int)
    }
    if n > 65535 { return None }
    return Some(n)
}

fun main() {}
```

`std.test` ([[Language/Standard-library/Test]]) has the checks, `expect(cond, msg)`, `expect_eq(got, want)` ("expected 3, got 4"), `expect_ne` and `fail(msg)`, and `temp_dir()`, a fresh empty directory for the case under `$TMPDIR` (else `/tmp`; on Windows `%TEMP%`) that the runner removes when the case ends, passed or failed. A fixture is a value: a function's result, built in the case's arguments (`#test(db_with(3))[3]`) or in the test function's body; nothing is shared between cases.

### When a case fails

A failure (a runtime error, `exit`, a failed expectation) ends the case as a `return` would have (D162, D141 amended): the deferred blocks of every block between the failure and the case's function run, innermost first, then the case is reported as failed. The first failure is the case's verdict, on every runner (D338, [[MYLA-1103]]): a deferred block that fails while the case unwinds is noted beside a failing verdict (`FAIL  t: runtime error: boom; deferred block: runtime error: bang`), never instead of it, and the unwinding goes on; a case that expected the first failure (`[panic("boom")]`) passes, as natively, where that failure ends the case's child. A deferred block that fails as the case returns is the case's failure, as it is a program's: `[panic("in defer")]` passes for a case whose deferred block panics so, `[exit(5)]` for one whose block calls `exit(5)`, on every runner (the 2026-11-17 review's M12), and the blocks after it unwind from there. Outside `myla test` nothing changes: a failure ends the program at once and runs no deferred block (D97, D141).

### Async cases

`#test` on an `async fun` (D162, D116 amended) runs the case as the entry task of a program of its own: a test function (`#test` above `async fun counts_in_parallel()`) or a case with arguments (`#test(3)[6]` above `async fun doubled(n: int) -> int`). Every task the case starts ends before the case does, as a program's do; a child's failure fails the case (D97); the interpreter runs the tasks one at a time in its one-worker order (D110), so the case is deterministic. An actor is tested through an async test function that makes it; an actor's method and an async method take no cases (their receiver is a running actor, or the method needs a task).

```myla
import std.test as test

actor Counter {
    n: int,
}

impl Counter {
    async fun bump(var self, by: int) {
        self.n = self.n + by
    }

    async fun get(self) -> int {
        return self.n
    }
}

async fun bump_many(c: Counter, times: int) {
    var i = 0
    while i < times {
        await c.bump(1)
        i = i + 1
    }
}

#test
async fun counts_in_parallel() {
    let c = Counter { n: 0 }
    async let a = bump_many(c, 100)
    async let b = bump_many(c, 100)
    await a
    await b
    test.expect_eq(await c.get(), 200)
}

fun main() {}
```

### Integration tests in a project

In a project ([[Architecture/Project-tool]]) `myla test` runs the files of `tests/` after those of `src/` (D162, [[MYLA-306]]). A file whose trailing comment block has `// output:` is a **test program**: a program run with the `// input:` lines on its standard input, whose output must be the `// output:` lines, whose exit status must be `// exit:` (0 without one) and whose standard error must start with the `// stderr:` lines when there are any (a runtime error's first line, say). It is reported as `PASS  tests/greets.my`, or `FAIL  tests/greets.my: output differs` with the expected and the actual lines under it. Any other file under `tests/` is a file of `#test` cases and test functions, run as a file of `src/` is; both import the project's modules as `src/main.my`'s do. `std.test.program()` is the path of the project's program, which `myla test` builds first, so a test function can run it with `std.process.command(test.program()).stdin("…").output()` and expect on what it printed.

```myla fragment
// tests/greets.my
from std.io import stdin
from names import polite

fun main() {
    var r = stdin()
    match r.read_line() {
        Ok(Some(line)) => { print("hi " + polite(line)) },
        _ => { print("nobody") },
    }
}
// input:
// bob
// output:
// hi Bob
```

### Native runs

`myla test file.my --native` runs the file's cases natively (D162, [[MYLA-307]]): the compiler builds a *harness* from the file and its cases ([[selfhost/harness.my]]), a program that calls each case's function with the case's arguments, compares the result with the expected value and prints the interpreter's report, line for line, so `myla test` and `myla test --native` can be held to each other; `myla test --target aarch64-linux`, `wasm32-wasi` or `x86_64-windows` builds the harness for that target and runs it under `qemu-aarch64`, or the command `MYLA_EMULATOR` names (`node tools/wasm/run.mjs` for wasm32, Wine for Windows). The harness runs every case in a child process of itself (on Windows too since [[MYLA-705]]; a wasm32 module starts none, and there `myla test` runs the harness again after a case that ended a run, [[MYLA-370]]), so a runtime error or an `exit` ends that case only, and its output and scratch directory are handled as in the interpreter; `--only` and `--list` work the same. In a project, `--native` also builds and runs the test programs of `tests/`. Everything `myla test` builds is built checked (`myla build --checked`): an integer overflow fails the case natively as it does interpreted, `runtime error: integer overflow`, which `[panic("integer overflow")]` expects (D175).

The report is the interpreter's for failing cases too ([[MYLA-418]]): a value in the interpreter's form (`2.0`, `1e+16`), a test function's `Err` as the interpreter shows it, an `exit(0)` in a case that fails it (`exited with status 0`) where `[exit(0)]` passes, and what a case writes on stderr passed on as the interpreter lets it through. A child tells the harness how its case ended in a record on stderr that the runtime writes and nothing the case writes can pass for or cut short (D191, [[MYLA-547]]): framed with a nonce of the run's and its text's length, the verdict of a case that returned (written by `std.test`), a runtime error with its whole message, or an `exit` with its status (written by the runtime, std.rt's `test_record`). The runtime writes a record at once (one write of at most 4,096 bytes, which a pipe never cuts; a longer message after the case's other tasks stopped), so a case's tasks writing on stderr can't cut it; a child a signal ended has no record (a case that wrote one and had itself killed passed: the 2026-11-17 review's M2); and a case sees only the program in `process.args()`, as interpreted, not the harness's arguments and the nonce. On Linux each child leads a process group of its own, which the harness kills as the case ends or passes its time limit, so nothing the case started outlives it; a child dies with the harness, and the harness with `myla test` (Linux's `PR_SET_PDEATHSIG`): killing `myla test --native` leaves nothing behind (D259; a process a case started is left when the harness itself is killed, and on Windows the harness kills the case's process only). So a message of many lines is matched whole (`[panic("a\nruntime error: b")]`), and a case that writes the old marks or a line `runtime error: …` on stderr and then calls `exit(1)` is reported as the exit it is; what the case writes on stderr is passed on as it is. An expected `[panic("…")]` matches the message exactly, natively as interpreted (D183), the runtime's own errors too (`list index 5 out of bounds (len 2)`, `map key 'b' not found`, `stack overflow`). A case's standard input is empty on every runner: a read gives end of input at once, interpreted as natively, whatever `myla test`'s own input is ([[MYLA-547]]). A case has a time limit, `--timeout` (above): a wasm32 run is killed when one of its cases passes it, and the next run starts after that case. What differs natively, by design: a failed case runs no deferred block (its process ends, D97; a `temp_dir()` is still removed by the harness), and the cases of one run share a scratch directory on wasm32. A wasm32 module can start no process, so there `myla test` runs the harness itself, `<harness> --from <n>`: the harness runs the cases from `n` on in its own process, each between markers on stdout and stderr, and `myla test` cuts what it printed into the cases'; a case that ends the run (a runtime error, an `exit`, an expected `[panic(…)]` too) is reported as a child's would be, and the next run starts after it ([[MYLA-370]]); each case begins with a record of the run's, which a case printing the old mark can't shift (D191). That is a run for each case that ends one, and one more; the report is the native one (every standard library module's agrees, 2026-11-09). A harness run by hand where no process can be started runs the cases in itself, in order, and the first runtime error ends that run. A harness that doesn't build (a case's function calling `main`, which the harness replaces) is kept in the scratch directory for a look. A target's own platform module, `lib/std/platform_wasm.my` under `--target wasm32-wasi --stdlib lib` or `platform_windows.my` on Windows, is that target's `std.platform`, which the harness imports too (through `std.test`): its harness is built as `std/platform.my`, so the module is loaded once ([[MYLA-397]]), however the file and the root are written (`./lib/std/platform_aarch64.my`, `--stdlib lib/`, `MYLA_STDLIB=$PWD/lib`); the host's `lib/std/platform.my` for such a target is an error, as that target's `std.platform` is its own. With the library the tools carry, a module of a copy of the standard library on disk (`myla test lib/std/yaml.my`, `run`, `check`, `build` alike) is loaded with that copy, as `--stdlib lib` would load it, so that it and the modules it imports are one copy each ([[MYLA-418]]).

### Expected failures

A case whose call must fail says so in its expected value: `[panic("division by zero")]` passes when the call ends in a runtime error with exactly that message (`assert`'s message, `panic`'s, an index error's as the interpreter words it), `[exit(3)]` when it ends with that exit status. The message and the status are literals. The status is the one the process ends with, 0 to 255: `exit(n)` ends it with `n` modulo 256 (`exit(256)` passes `[exit(0)]`, `exit(-1)` `[exit(255)]`), and an expected status outside 0 to 255 fails the case without a call, `FAIL  f #1: expected exit status 256: a status is 0 to 255`, on every runner ([[MYLA-547]]). A call that returns instead, or fails differently, fails the case: `FAIL  div #3: expected runtime error 'division by zero', got 2`.

```myla
from std.process import exit

#test(1, 0)[panic("division by zero")]
#test(4, 2)[2]
fun div(a: int, b: int) -> int {
    return a / b
}

#test()[exit(3)]
fun leaves() {
    exit(3)
}

fun main() {}
```

## const

```myla
const WIDTH: int = 80
const MASK: uint32 = 0xFF << 8
const NAME: str = "myla"
const HALF: float64 = 1.0 / 2.0
```

- Module-level, immutable, with a written type (D28).
- The value must be a constant expression: literals, other constants, and arithmetic, bitwise, comparison, logical and cast operations on them. The checker computes it; natively it is inlined.
- A constant defined in terms of itself, a constant division by zero and a non-constant initializer are type errors.

There are no global variables.

## assert, panic, unreachable

| Call | Effect |
| --- | --- |
| `assert(cond)`, `assert(cond, "message")` | Runtime error "assertion failed" (or the message) when `cond` is false |
| `panic("message")` | Runtime error with the message |
| `unreachable()` | Runtime error "reached unreachable code" |

`panic` and `unreachable` never return, so they satisfy the return check and need no value in a `match` arm.

## #track_caller

A function under `#track_caller` reports its caller's position ([[MYLA-435]], as Rust's `#[track_caller]`): its `panic`, `assert` and `unreachable` fail at the call of the function, not at their own line, so a check that is the caller's mistake points at the caller. A call from one such function to another passes its own caller's position on, so the error lands in the first function that isn't one. std.option's `expect`s ([[Language/Standard-library/Option]]) and std.args' spec and name checks ([[Language/Standard-library/Args]]) are such functions, and so is every function of the library whose `panic` names an argument of its call ([[MYLA-628]]): std.test's checks, `pad_start`, `pad_end` and `repeat` of std.str, `to_digit` and `from_digit` of std.char, std.int's `clamp`, `mulmod`, `powmod` and `modinv`, std.num's radix and width checks and `format_fixed`, the radixes and shifts of std.bigint, the sizes, indices and positions of std.bitset, std.deque, std.grid and std.unionfind, std.graph's weights and node numbers, std.random's ranges, std.bytes' `put_bits`, `text.wrap`, std.time's durations, std.uuid's `v7`, std.http's limits and routes, std.csv's delimiter, the `max_output` of std.compress and std.archive, the encoders of std.png, std.gif and std.imageio, the arguments of std.imgproc, and std.list's `insert`, `remove_at`, `chunks` and `windows`:

```myla
#track_caller
fun percent(p: int) -> float {
    assert(p >= 0 && p <= 100, f"a percentage is 0 to 100, not {p}")
    return p as float / 100.0
}

fun main() {
    print(percent(40))
}
// output:
// 0.4
```

With `print(percent(140))` in `main`, the program fails with `runtime error: a percentage is 0 to 100, not 140` at that call (its `(`, as for any call), not at the `assert`: interpreted and natively, on every target and in every build (`-g`, `--checked`; `examples/errors/runtime_track_caller.my`).

- It takes no arguments and stands on a function or on a method of a type's own `impl`, generic or not. Not on an async function or an actor's method (their calls may start a task or go through the actor's queue), a method of a trait's impl (called through a bound, which passes no position) or the entry point (nothing calls it). Each is a type error.
- Only `panic`, `assert` and `unreachable` move: an index out of bounds, a missing key, a division by zero or an overflow in the function keep their own position, a mistake of the function's own. A lambda inside it is a function of its own, whose failures are at their own position.
- It can only be called: as a value (`let f = percent`) or partially applied (`percent(_)`) it is the type error `'percent' reports its caller's position ('#track_caller'): it can only be called`, with the help to call it in a lambda, `(p: int) => percent(p)`, whose call is then the position; `become percent(p)` is an error too, as the frame whose position it would report is gone.
- What it costs: natively the caller's position travels as a hidden last argument, the address of a record of the call's file, line and column (one instruction at the call, [[Architecture/Native-backend#runtime-error-positions]]); the interpreter keeps the call in the function's frame.
- It is open to any program: a helper that checks its arguments for its callers, such as a test's own `expect`, points at the line that called it.

## #preview

A function under `#preview` is a preview of a window of [[Language/UI-library]]: `myla preview file.my` builds the file and shows the preview in an editor's panel, where pointer and keys reach it ([[Architecture/UI#previews-and-the-host]], [[MYLA-1263]], the proposed D364). A preview of a `View` is drawn, its hover and focus work and nothing changes; a preview of a `Preview` (`ui.preview(model, deps)`) runs the whole app loop:

```myla
import ui
from ui import Model, Context, Job, View, Preview, vstack, text, button

enum Msg {
    Add
}

struct Count {
    n: int,
}

impl Model<Msg, ()> for Count {
    fun update(var self, msg: Msg, cx: Context<Msg, ()>) -> [Job] {
        self.n += 1
        return []
    }

    fun body(self, cx: Context<Msg, ()>) -> View {
        return vstack {
            text(f"{self.n}")
            button("Add", cx.send(.Add))
        }
    }
}

#preview
fun label() -> View {
    return text("A label")
}

#preview("Counting, dark", width: 200, height: 120, scale: 2)
fun counting() -> Preview {
    return ui.preview(Count { n: 3 }, ())
        .theme(ui.dark())
}

fun main() {
    // a preview is an ordinary function too
    let p = counting()
    print(p.scale)
}
// output:
// 0
```

- It stands on a function without parameters, neither generic nor async, whose result is lib/ui's `View` or `Preview`, known by the type, not by how it was imported: `ui.View`, `View` from `from ui import View` or `from ui.view import View` are the one type, a program's own `struct View` is another (the error's help says so). Anything else is a type error at the attribute.
- Its arguments, all optional: a title (the function's name without one), a string literal, first; then `width:` and `height:`, whole points, and `scale:`, an integer or float literal, each above 0 and at most once. They are read without running anything (`myla preview --list`). They come before a `Preview`'s own `.size(w, h)` and `.scale(k)`; without either, 320 by 240 points at scale 1, as `ui.test`.
- Only the entry file's previews count, as only its `#test` cases ([[MYLA-360]]) and its `#main` (D362) do: an imported module's are ordinary functions. `myla build`, `run`, `interp`, `test` and `check` check the attribute and do nothing else with it.
- The command, its protocol and its listing: [[Getting-started#myla-preview]].

## Runtime errors

Both report on stderr and exit 1, with the same message, values included (D183, [[MYLA-415]]). The interpreter gives the message, the source position, the source line and a caret; a native binary prints the first two lines, `runtime error: <message>`, then the same position ([[MYLA-17]], [[MYLA-65]]):

```
$ myla interp examples/errors/runtime_list_index_oob.my
runtime error: list index 3 out of bounds (len 3)
  --> examples/errors/runtime_list_index_oob.my:8:13
  |
8 |     print(xs[3])
  |             ^
$ myla build examples/errors/runtime_list_index_oob.my -o oob && ./oob
runtime error: list index 3 out of bounds (len 3)
  --> examples/errors/runtime_list_index_oob.my:8:13
```

`myla run`, which builds the program and runs it, prints what the binary prints.

The position is that of the expression that fails: an index's `[`, a call's `(` (`pop`, `append`, `assert`, `panic`, `unreachable`), a division's operator; in a `#track_caller` function, the `(` of its call for its `panic`, `assert` and `unreachable` ([above](#track_caller)), so a failing `opt.expect("…")` points at the program's line, not into std.option. A binary names the file as `myla build` named it when it was compiled: the entry file as given on the command line, an imported module relative to the working directory (D75).

| Error | Interpreter | Native |
| --- | --- | --- |
| Division or remainder by zero | `division by zero` / `modulo by zero` | the same |
| List or string index out of bounds | `list index 5 out of bounds (len 2)`, `string index 9 out of bounds (len 3)` | the same |
| Missing map key (`m[k]`) | `map key 'b' not found` (the key as Python's `repr` writes it: `'b'`, `"it's"`, `5`, `False`, `(3, 'b')`; a `char` key as its code point; an integer by its type, a `uint64` unsigned, [[MYLA-440]]; a type declared in another module by the name messages give it, `lib.Q { a: 1 }`, a string's `$` kept, [[MYLA-514]]) | the same, for a key of any type (a struct's `P { x: 1 }`, an enum's `Color.Red`, a list's `[1, 2]`, [[MYLA-441]]) |
| `pop` on an empty list | `pop from an empty list` | the same |
| `assert`, `panic`, `unreachable` | the message | the same |
| An integer `as char` that isn't a Unicode scalar value (a surrogate, above U+10FFFF) | `invalid char: 55296 is not a Unicode scalar value` | the same |
| `sb.append(s, start, end)` with a range outside `s` | `string range 2..9 out of bounds (len 5)` | the same |
| A plain negative slice bound (D154) | `index out of bounds` | the same |
| Running out of the stack | `stack overflow` (no position) | the same (no position; on every target, [[Language/Targets]], [[MYLA-261]]) |
| A slice's step of 0 | `slice step is zero` | the same |
| A `str` slice cutting a well-formed character (D174) | `a slice bound inside a character` | the same |
| Heap arena exhausted | — | `out of memory` (no position) |
