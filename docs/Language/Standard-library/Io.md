# std.io

Input and output: read what the user types, print errors, and handle streams of data from files, sockets or memory in the same way.

```myla
from std.io import stdin, println, eprintln

fun main() {
    var input = stdin()
    var n = 0
    while let Ok(Some(line)) = input.read_line() {
        n += 1
        println(f"{n}: {line}")
    }
    eprintln(f"{n} lines read")
}
```

[TOC]

## Writing

| Function | Does |
| --- | --- |
| `println(s: str)` | writes a line to the output; `print(x)` does the same for any value |
| `eprintln(s: str)`, `eprint(s: str)` | writes to the error output, with and without a new line |
| `write(fd: int32, s: str) -> Result<(), IoError>` | writes to a descriptor (1: output, 2: errors), without adding a new line, and reports errors |

Use the error output for messages that aren't the program's result, so that `myla run app.my > result.txt` keeps them apart. When the reader of the output goes away (`… | head -1`), the program ends quietly.

(`errno_text(code)` gives the words for a system error code.)

## Reading

`stdin()` reads the keyboard or what is piped in. Keep the reader in a `var`: reading moves it on.

| Method | Gives |
| --- | --- |
| `read_line() -> Result<Option<str>, IoError>` | the next line without its `\n`; `Ok(None)` at the end |
| `read_to_end() -> Result<str, IoError>` | everything that is left |
| `read_exact(n: int32) -> Result<Option<str>, IoError>` | exactly `n` bytes; `Ok(None)` if there are fewer |
| `ready(timeout_ms: int32) -> bool` | whether there is something to read within this time |
| `set_max_line(max_line: int)` | from now on, a line of more than `max_line` bytes is `Err(IoError.InvalidData)` and stays unread |
| `cut_off() -> bool` | whether the last line had no `\n`, because the input stopped in the middle |
| `rest() -> [uint8]` | the bytes it holds already but hasn't given yet |

`reader(fd)` makes such a reader for another descriptor. The type is `Reader`.

In a task, `await r.read_line_async()`, `read_exact_async(n)` and `read_to_end_async()` wait without holding up other tasks (`fill_async(want)` only fills the buffer). A cancelled task gets `Err(IoError.Cancelled)`.

Set a limit when the input comes from somebody you don't know. Without one, a single endless line fills the memory:

```myla
from std.io import buffered, from_str

fun main() {
    var lines = buffered(from_str("short\nmuch too long\n"))
    lines.set_max_line(10)
    if let Ok(Some(line)) = lines.read_line() { print(line) }
    if let Err(e) = lines.read_line() { print(e) }
}
// output:
// short
// invalid data (InvalidData)
```

## Streams

A stream is anything you can read bytes from or write bytes to. Files, sockets, a child's output and memory all implement the same traits:

| Trait | Methods |
| --- | --- |
| `Read` | `read(n: int) -> Result<[uint8], IoError>`: up to `n` bytes, `[]` at the end |
| `Write` | `write(b: [uint8]) -> Result<int, IoError>`: all of them; `flush()` |
| `Seek` | `seek(pos: SeekFrom) -> Result<int64, IoError>`: moves to `Start(k)`, `Current(k)`, `End(k)` |
| `AsyncRead` | `read_async(n: int) -> Result<[uint8], IoError>`: `read` for a task, awaited |
| `AsyncWrite` | `write_async(b: [uint8]) -> Result<int, IoError>`: `write` for a task, awaited |
| `Close` | `close() -> Result<(), IoError>`: gives a file, a connection or a pipe back to the system |
| `Pollable` | `descriptor() -> int32`: the number the system knows it by |

| Type | Has |
| --- | --- |
| `File` of [[Language/Standard-library/Fs]] | `Read`, `Write`, `Seek`, `AsyncRead`, `Close`, `Pollable` |
| `TcpStream`, `UnixStream` of [[Language/Standard-library/Net]] | `Read`, `Write`, `AsyncRead`, `AsyncWrite`, `Close` |
| `ChildStdout`, `ChildStderr` of [[Language/Standard-library/Process]] | `Read`, `AsyncRead`, `Close`, `Pollable` |
| `ChildStdin` | `Write`, `AsyncWrite`, `Close`, `Pollable` |
| `FdStream` | `Read`, `Write`, `Seek`, `AsyncRead`, `AsyncWrite`, `Pollable` |
| `MemoryStream` | `Read`, `Write`, `Seek`, `AsyncRead`, `AsyncWrite` |
| `Buffered<R>` | `Read`, `Seek`, `AsyncRead`, `Pollable`, each if `R` has it |

Streams speak bytes. For text and speed, put a buffer around one:

```myla
from std.io import buffered, buffered_writer, memory_stream, from_str
from std.fs import IoError

fun shout(text: str) -> Result<str, IoError> {
    var lines = buffered(from_str(text))
    var out = buffered_writer(memory_stream())
    while let Some(line) = lines.read_line()? {
        out.write_str(line.to_upper() + "!\n")?
    }
    return Ok(out.into_inner()?.text())
}

fun main() {
    print(shout("one\ntwo").unwrap_or("failed").trim())
}
// output:
// ONE!
// TWO!
```

| Function | Gives |
| --- | --- |
| `buffered(r) -> Buffered<R>` | a reader with all the methods of [Reading](#reading); those for a task if `R` is `AsyncRead`, `ready` if it is `Pollable`. `fill(want)` only fills the buffer, `into_inner()` gives the stream back |
| `buffered_async(r) -> Buffered<R>` | the same for a stream that is `AsyncRead` but not `Read` |
| `buffered_writer(w) -> BufferedWriter<W>` | a writer with `write_str(s)`; `flush()` or `into_inner()` writes out what is still held |
| `buffered_writer_with(w, capacity)` | the same with a buffer of another size |
| `memory_stream()`, `from_str(s)`, `from_bytes(b)` | a `MemoryStream`; its content by `text()`, `bytes()`, its place by `position()` |
| `fd_stream(fd) -> FdStream` | a descriptor as a stream |
| `read_all(r) -> Result<[uint8], IoError>` | everything a stream gives |
| `copy(r, w) -> Result<W, IoError>` | everything from one stream to another, in pieces; gives the writer back |
| `short_reads(r, most) -> ShortReads<R>` | for tests: gives at most `most` bytes at a time |

A stream is a value: `buffered(f)` takes it over.

### A stream whose type only the running program knows

A plain file and a compressed one are two types. For one variable that holds either, write its type as `any Read`: any value that has the trait ([[Language/Methods-and-traits#trait-objects]]).

```myla
import std.compress as compress
import std.fs as fs
from std.fs import IoError
from std.io import Read, buffered

fun first_line(path: str) -> Result<str, IoError> {
    var file = fs.open(path)?
    defer { let _ = file.close() }
    let input: any Read = if path.ends_with(".gz") { compress.gzip_reader(file) } else { file }
    var lines = buffered(input)
    return Ok(lines.read_line()?.unwrap_or(""))
}

fun main() {
    let _ = fs.write_to_file("plain.txt", "from a plain file\n")
    let _ = fs.write_bytes("packed.gz", compress.gzip("from a packed file\n".bytes()))
    print(first_line("plain.txt").unwrap_or("failed"))
    print(first_line("packed.gz").unwrap_or("failed"))
}
// output:
// from a plain file
// from a packed file
```

- An `any Read` can stand wherever a function asks for `<R: Read>`: `buffered`, `read_all`, `copy`, `csv.stream_reader`.
- A function can give one back: `-> Result<any Read, IoError>`.
- `any Read` has the method `read` and no other. Keep the file itself to close it, as above. `any Read + Seek` can also jump.
- When the type is fixed where you write the call, leave `any` out: `buffered(file)`.

### Any stream in a task

A function with the bound `AsyncRead` or `AsyncWrite` works with a connection, a child's output and memory alike:

```myla
from std.io import AsyncRead, buffered_async, from_str

async fun longest_line<R: AsyncRead>(r: R) -> int {
    var lines = buffered_async(r)
    var longest = 0
    while let Ok(Some(line)) = await lines.read_line_async() {
        if line.len() > longest { longest = line.len() }
    }
    return longest
}

#main
async fun main() {
    // memory here; a TcpStream works as well
    print(await longest_line(from_str("one\nthree\ntwo")))
}
// output:
// 5
```

- To keep connections of several types in one variable or field, use an object: `any AsyncRead + AsyncWrite + Close`. An example is in [[Language/Standard-library/Net#any-connection]].
- A type of your own implements `read_async` with an `async fun`, or with a plain `fun` if it never waits.

### Writing your own

Implement `Read` and every function above works with your type:

```myla
from std.io import Read, read_all
from std.fs import IoError

struct Zeros {
    left: int,
}

impl Read for Zeros {
    fun read(var self, n: int) -> Result<[uint8], IoError> {
        var out: [uint8] = []
        while out.len() < n && self.left > 0 {
            out.push(0)
            self.left -= 1
        }
        return Ok(out)
    }
}

fun main() {
    match read_all(Zeros { left: 1000 }) {
        Ok(b) => print(b.len())
        Err(_) => print("failed")
    }
}
// output:
// 1000
```

## Pitfalls

- **`let input = stdin()`**: `read_line` changes the reader, so it needs a `var`.
- **A function can't read from a reader it gets as a parameter** and have the caller's move on: it works on a copy. Keep the reader in a struct and read in a `var self` method.
- **A `\r` stays** at the end of lines from Windows files. `line.trim_end()` removes it.
- **`BufferedWriter` without `flush()`** loses what it still holds when the program ends.
- **`read(n)` may give fewer than `n` bytes** although more follow. Only `[]` means the end.
- **`read_line()` in a task** blocks other tasks while it waits. Use `await lines.read_line_async()`.

## See also

[[Language/Standard-library/Fs]], [[Language/Standard-library/Bytes]], [[Language/Standard-library/Term]], the lesson [[Tutorial/Files-and-the-command-line]].
