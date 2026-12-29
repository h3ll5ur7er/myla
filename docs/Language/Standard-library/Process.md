# std.process

The running program itself (its arguments, environment and exit status), and other programs that it starts.

```myla
import std.process as process
import std.bytes as bytes

fun main() {
    print(process.args().len())
    print(process.env("NO_SUCH_VARIABLE").is_none())
    match process.command("echo").arg("hello").output() {
        Ok(out) => print(bytes.to_str(out.stdout).trim())
        Err(e) => print(f"could not start: {e}")
    }
}
// output:
// 1
// true
// hello
```

[TOC]

## This program

| Function | Gives |
| --- | --- |
| `args() -> [str]` | the program, then its arguments |
| `exit(code: int32)` | ends the program with this status: 0 for success, up to 255 |
| `env(name: str) -> Option<str>` | an environment variable |
| `uid() -> Option<int64>` | the user's number, on Linux |

For options such as `--verbose`, see [[Language/Standard-library/Args]].

## Running a program

| Function | Does |
| --- | --- |
| `run(program: str, args: [str]) -> Result<Output, SpawnError>` | runs it, waits, and gives what it printed |
| `command(program: str) -> Command` | the same with more choices, below |
| `run_async(program, args)` | `run` for a task; other tasks go on |

An `Output` has `stdout` and `stderr` as bytes and a `status`, `Exited(code)` or `Signaled(number)`:

```myla
import std.process as process
from std.process import ExitStatus

fun main() {
    match process.run("sh", ["-c", "exit 3"]) {
        Ok(out) => {
            match out.status {
                Exited(0) => print("worked")
                Exited(code) => print(f"failed with {code}")
                Signaled(n) => print(f"stopped by signal {n}")
            }
        }
        Err(e) => print(f"could not start: {e}")
    }
}
// output:
// failed with 3
```

A program that starts and fails is still an `Ok`: look at the status. `Err` means that it couldn't start (`e.message()` says why): `NotFound`, `PermissionDenied`, `InvalidInput`, `WorkingDir(error)`, `Unsupported` (WebAssembly), `Cancelled`, `Other(code)`.

A name without `/` is looked up in the folders of `PATH`. The arguments go to the program as they are; there is no shell, so `*` and `|` mean nothing.

### Choices

Each method gives a new `Command`; end with `output()`, `output_async()`, `spawn()` or `pipe(next)`.

| Method | Sets |
| --- | --- |
| `arg(a)`, `args([…])` | one more argument, several |
| `cwd(dir)` | the folder it runs in |
| `env(name, value)`, `env_remove(name)`, `env_clear()` | its environment |
| `stdin(text)` | what it reads |
| `stdin_from(how)`, `stdout_from(how)`, `stderr_from(how)` | where a stream goes: `Stdio.Piped` (to you), `Stdio.Inherit` (the same as yours), `Stdio.Null` (nowhere) |
| `stdin_from_stdout(out)` | its input is another child's output |

### One program into another

`a.pipe(b)` connects them as `a | b` does in a shell and gives a `Pipeline`. Its `output()` gives a `PipelineOutput` with `first` and `second`; the result is `second.stdout`.

```myla
import std.process as process
import std.bytes as bytes

fun main() {
    let sorted = process.command("printf").arg("pear\\nfig\\n").pipe(process.command("sort"))
    match sorted.output() {
        Ok(out) => print(bytes.to_str(out.second.stdout).trim())
        Err(e) => print(f"{e}")
    }
}
// output:
// fig
// pear
```

## Children as streams

`spawn()` starts a program and goes on at once. Talk to it while it runs:

```myla
import std.process as process
from std.process import SpawnError
from std.io import buffered

fun main() {
    match process.command("cat").spawn() {
        Ok(started) => {
            var child = started
            var input = child.take_stdin().expect("a pipe")
            var lines = buffered(child.take_stdout().expect("a pipe"))
            let _ = input.write("hello\n".bytes())
            if let Ok(Some(line)) = lines.read_line() { print(f"it said {line}") }
            let _ = input.close()
            print(child.wait().is_ok())
        }
        Err(e) => print(f"could not start: {e}")
    }
}
// output:
// it said hello
// true
```

| Method of `Child` | Does |
| --- | --- |
| `take_stdin()`, `take_stdout()`, `take_stderr()` | gives a stream, once: `Option<ChildStdin>`, `Option<ChildStdout>`, `Option<ChildStderr>` |
| `wait() -> Result<ExitStatus, IoError>` | waits for its end |
| `wait_with_output() -> Result<Output, IoError>` | waits and collects what it printed |
| `try_wait() -> Result<Option<ExitStatus>, IoError>` | the status if it has ended, without waiting |
| `kill() -> Result<(), IoError>` | stops it |
| `id() -> int32` | its process number |
| `wait_async()`, `wait_with_output_async()` | the waits for a task |

The streams are those of [[Language/Standard-library/Io#streams]]: `write`, `flush`, `write_async` and `close` on the input, `read`, `read_async` and `close` on the others.

In a task, use the `_async` methods. Other tasks go on while the child thinks, and `task.timeout` can give up on it:

```myla fragment
var lines = buffered(child.take_stdout().expect("a pipe"))
while let Ok(Some(line)) = await lines.read_line_async() {
    print(line)
}
let status = await child.wait_async()
```

## On Windows

- A program is found with the extensions `.exe`, `.bat`, `.cmd` and those in `PATHEXT`.
- There are no signals: `Signaled` never comes, and a killed child has `Exited(1)`.
- The status has 32 bits.
- Names of environment variables ignore capitals.

## Pitfalls

- **`command("ls -l")`** looks for a program with a space in its name. Write `command("ls").arg("-l")`.
- **`out.stdout` is bytes.** Turn it into text with `bytes.to_str(out.stdout)`; it usually ends with a new line, so `trim()`.
- **A child that waits for ever**: it reads its input until you `close()` it.
- **A child that stops halfway**: nobody reads its output. Read it, `wait()`, or use `Stdio.Null`.
- **`args()[0]` is the program.** The arguments are `args()[1:]`.
- **Text from users in a shell command** (`sh -c`) can run anything. Pass it as an argument of its own.

## See also

[[Language/Standard-library/Args]], [[Language/Standard-library/Signal]], [[Language/Targets]].
