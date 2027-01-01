# Notes on std system

What [[Architecture/Reference-notes]] describes, for the pages named below.

[TOC]

## Io

From [[Language/Standard-library/Io]].

**std.io**

- Writing, buffered reading ([[MYLA-78]]) and streams ([[MYLA-338]]).
- `write(fd: int32, s: str) -> Result<(), IoError>`: Writes the bytes of `s` to file descriptor `fd`, all of them, or the error that stopped it (D146); a pipe nobody reads any more is `BrokenPipe`
- `errno_text(code: int32) -> str`: The `<cause>` of `write failed: <cause>` below, for the cause code (`__io_errno()`'s, D209) of a failed write: a handle that isn't open is `"bad file descriptor"`; a system's own code (from `256` on) the target's words for it, [[Language/Standard-library/Ioerror#system-codes: std.system_error]]'s ([[MYLA-716]]): on Linux and wasm32 ENOSPC's (`256 + 28`) is `"no space left on device"` and one it doesn't name `"errno 77"`, on Windows `ERROR_DISK_FULL`'s (`256 + 112`) `"there is not enough space on the disk"` and one it doesn't name `"Windows error 1392"`; a cause std numbers itself `"errno 22"` (the number std.ioerror's `code_number` gives)
- A write to the standard output or error whose pipe nobody reads any more (`myla run prog.my | head -1`) ends the program quietly, as Unix tools stop: natively by SIGPIPE, on wasm32 with the exit code 141 a shell shows for it (D146). Any other error of `print`, `println`, `eprint` and `eprintln`, which have no result (a full disk: `prog > /dev/full`), ends the program with `runtime error: write failed: <cause>` and status 1 (D153); `write` gives it to the program. A write to any other descriptor gives the error to the program instead: the runtime ignores SIGPIPE, and gives a child it starts the default back. A write to a descriptor that is non-blocking and full (a pipe a parent such as Node hands over, its reader slow) waits for room as a blocking write would, the thread in a poll; it tried again at once and spun on the CPU before [[MYLA-457]]. In a task, `FdStream.write_async(b)` waits with the task suspended instead, so the other tasks run on its worker.

**Reading**

- Reading goes through a buffered `Reader` ([[MYLA-78]]), a `Buffered` over the descriptor (below). Keep it in a `var`, or in a field of a struct whose `var self` methods read from it (Myla has no references, so a function can't take a reader to read from). A read blocks until there is input or the input ends; the bytes come back verbatim, and an error is the errno as an `IoError` from `std.ioerror`, which `std.fs` re-exports.
- `r.read_line() -> Result<Option<str>, IoError>`: The next line without its `"\n"` (a `"\r"` before it stays: a file's CR LF; a line typed at Windows' console has none, as at a terminal, [[MYLA-734]]); a last line without `"\n"` counts; `None` at the end
- `r.read_exact(n: int32) -> Result<Option<str>, IoError>`: Exactly the next `n` bytes (`""` for `n <= 0`); `None` if the input ends first (those bytes stay unread, as after a failed read). Its reads ask for what is still needed, but at most 4 KiB more than it holds, so they double and a count far past the input's end isn't allocated up front ([[MYLA-550]]: `read_exact(2000000000)` of `abc` under a memory limit was `out of memory`)
- In a task, each read has an async version that waits for the input with the task suspended, so the other tasks run meanwhile (D124, [[MYLA-230]]): `await r.read_line_async()`, `await r.read_exact_async(n)`, `await r.read_to_end_async()`, `await r.fill_async(want)`. They give what the blocking reads give; outside a task they block as those do. A task asked to stop (`task.cancel`, a `task.timeout` that ran out) stops waiting at once and gets `Err(IoError.Cancelled)` (ECANCELED). Natively the executor's poller watches the descriptor (a regular file, which it can't watch, is always ready); the interpreter looks at the waiting tasks' descriptors before each turn. A TCP stream isn't `Pollable` (its handle isn't a descriptor, D181): `io.buffered(s).read_line()` in a task blocks its worker until the line comes, and with more such connections than workers the program waits for good; once such a wait has held its worker for a second while other tasks wait for one, it says so on stderr (`warning: a blocking wait for a socket has held its worker for a second while other tasks wait for one; …`, once per wait, [[MYLA-548]]: the hang was silent); read its lines with `net.line_reader(s)` ([[Language/Standard-library/Net]], D180), which the type error of `io.buffered(s).read_line_async()` names ([[MYLA-548]]).

**Streams**

- A stream is a value, as everything in Myla is ([[MYLA-338]]). Keep it in a `var` and use it through its methods, which take `var self`. An adapter owns the stream it wraps: `buffered(r)` takes `r` and holds it. There are no trait objects, so a function over any stream is generic, and it takes the stream by value.

**The traits**

- `Read` and `Write` deal in bytes only (D177): a stream implements `read`, or `write` and `flush`, and nothing for text. Strings are bytes (D164), and since [[MYLA-369]] `std.bytes`'s `from_str` and `to_str` convert in one allocation and one copy (the primitives `__str_to_bytes` and `__bytes_to_str`), so a `[uint8]` costs about what a `str` does (the measurements below); the streams of a descriptor (`FdStream`, `fs.File`, a child's pipes) read into a `[uint8]` and write from one themselves (the primitives `__read_bytes` and `__write_bytes`), so their bytes aren't converted at all. Text goes through the adapters: a `Buffered` pulls bytes, keeps them as text and gives `read_line`, `read_exact` and `read_to_end`; a `BufferedWriter` takes text with `write_str`. To write a few bytes of text to an unbuffered stream, `w.write(bytes.from_str(s))` (`import std.bytes as bytes`). Until [[MYLA-399]] each trait had a `str` twin, `read_str` and `write_str`, from when the two kinds converted only byte by byte ([[MYLA-338]]).

**Streams of this module**

- `fd_stream(fd: int32) -> FdStream`: A descriptor, unbuffered: each read and write is a system call. `Read`, `Write`, `Seek` (a pipe can't: `Other(29)`, ESPIPE), `Pollable`. A write to a closed pipe is `BrokenPipe`, but on the standard output or error, where it ends the program quietly (D146). `write_async(b)` (async): `write`, the task waiting while the descriptor is full, a piece of 4,096 bytes (PIPE_BUF) at a time; `Cancelled` when its task is asked to stop ([[MYLA-457]])
- `memory_stream() -> MemoryStream`, `from_bytes(b: [uint8])`, `from_str(s: str)`: Bytes in memory and a cursor at the start. `Read`, `Write` (over the bytes at the cursor, and on past the end; a gap a seek past the end left is zeros once a byte is written past it, and writing none leaves no gap, as in a file), `Seek`. It holds up to 2,147,483,647 bytes: a seek past that, by an offset of any size, is `InvalidInput`, and a write past it `Other(27)` (EFBIG), not an overflow (D184)
- `buffered(r: R) -> Buffered<R>`: A buffer in front of `r`: `read_line`, `read_exact`, `read_to_end` and `fill` as `Reader` has them (`Reader` is `Buffered<FdStream>`), `into_inner()` (the stream, without the bytes still buffered). `Read`; `Seek` if `r` can (the buffer dropped; `Current` counts from the next byte a read gives, and an offset back past int64's smallest is `InvalidInput`, as `MemoryStream` gives, D184); `Pollable` and `ready` if `r` is `Pollable`; the async reads, and `AsyncRead` itself, if `r` is `AsyncRead` (D948, [[MYLA-2496]]), by its `read_async`. `buffered_async(r)` for an `r` without `Read`
- `MemoryStream`'s `read_end` and `fill_gap`, `Buffered`'s `pull`, `pull_bytes`, `newline_from` and `take_line`, and `BufferedWriter`'s `push_out`, `drain` and `make_room` are the streams' own steps, public only because a method can't be private yet ([[MYLA-433]]); a program has no need of them.

### How it works

A line or a count longer than what is buffered is gathered in a builder, read by read, so each byte is copied once: `read_line` and `read_exact` take time linear in the length, however few bytes a read gives ([[MYLA-420]], the review's M17 and S5). Before, each read copied the bytes gathered so far again: natively an 8 MiB line took 1,291 ms, a 16 MiB line from a pipe 21,346 ms and `read_exact(16 MiB)` from a pipe 1,489 ms; interpreted, that `read_exact` took 34,179 ms and an 8 MiB line didn't end in 100 s (2026-11-10). Today's times are under [[#speed]].

A read that gives fewer bytes than it asks for gives a list, or a string, of their size: `__read_bytes`, `__read` and `__sock_recv` keep the cell they allocated for the request only when they filled at least half of it, else they copy what they got into a cell of its size ([[MYLA-420]], the 2026-11-10 review's S1). Before, 33 MB read from a pipe 64 KiB at a time with reads of 16 MiB kept 504 cells of 16 MiB and ran out of memory on wasm32; now it reads them in 105 MB there. And none of them takes room for more than 4 MiB (`READ_ROOM`, [[MYLA-572]]): a larger count reads at most that much, so `read(n)` of a short input costs a few MiB whatever `n` is, and a long one takes a read per 4 MiB. Before, `fd_stream(0).read(2000000000)` of `abc` asked for 2 GB of room first and was `out of memory` under a 400 MB limit, natively and interpreted, and on wasm32 it grew the linear memory to 2 GB.

The streams of a descriptor read into a `[uint8]` and write from one themselves, through `__read_bytes` and `__write_bytes` (D177, [[MYLA-399]]). A step between, which converted the descriptor's `str` from and to a `[uint8]`, made the 4 GiB copy of the table below take 481 ms, four times the 111 ms of these primitives and the 109 ms of the old `read_str` and `write_str`, and cost nothing measurable for lines (2026-11-09).

`copy` reads 64 KiB at a time ([[MYLA-379]]; it was 4 KiB). The 256 MiB file of the table, copied with other sizes (a copy of the library with `COPY_CHUNK` changed, the same runs):

| Piece | To a new file | To `/dev/null` |
| --- | ---: | ---: |
| 4 KiB | 380 ms | 51 ms |
| 16 KiB | 239 ms | 38 ms |
| 64 KiB | 159 ms | 34 ms |
| 128 KiB | 197 ms | 35 ms |

The medians put 64 and 128 KiB together (215 to 231 ms and 213 to 224 ms to a new file, in the two sets), and 4 KiB at twice their time.

### Speed

Natively on x86-64, measured on the development container (4 cores of a Xeon at 2.1 GHz, shared with other work: a load of 3.5 to 5 while measuring), 2026-11-11 at `bccc624`, the best of 16 runs in two sets, by a program outside the suite. The medians were up to 30 % above the best, those of the pipes and of the files written up to 45 %. The lines are 50 MB of lines of up to 120 bytes (819,831 of them).

| What | Time |
| --- | ---: |
| `stdin().read_line()` over the 50 MB, from a file | 78 ms |
| `read_line` through a `Buffered<MemoryStream>` over the 50 MB, `fs.read_bytes` of the file included | 177 ms |
| 1,000,000 `write_str` of 48 bytes into a `BufferedWriter<MemoryStream>`, then `into_inner` | 178 ms |
| 1,000,000 `write_str` of 48 bytes into a `BufferedWriter` over `fd_stream(1)`, to `/dev/null` | 16 ms |
| 1,000,000 `write` of a 48-byte `[uint8]` into the same | 29 ms |
| `copy(fd_stream(0), fd_stream(1))` of the 50 MB, to `/dev/null` | 9 ms |
| `copy` of the 50 MB from one memory stream to another, the file read included | 233 ms |
| 4 GiB from `/dev/zero` to `/dev/null` through two `File`s, reads of 1 MiB ([[Language/Standard-library/Fs#measurements]]) | 82 ms |
| `copy(fs.open(a)?, fs.create(b)?)` of a 256 MiB file to a new file (in the page cache); to `/dev/null` | 159 ms; 34 ms |
| An 8 MiB line, `read_line`, from a file | 25 ms |
| A 16 MiB line, `read_line`, from a pipe | 46 ms |
| `read_exact(16 MiB)` from a pipe; from a file | 41 ms; 38 ms |

Interpreted (`myla run` then, `myla interp` now; best of three; the interpreter starts in 21 ms): `stdin().read_line()` over 2 MB of such lines takes 4.4 s, `read_exact(16 MiB)` from a pipe 0.25 s, and an 8 MiB line 16.0 s, the interpreter's time to look at each byte for the `"\n"`.

## Ioerror

From [[Language/Standard-library/Ioerror]].

**std.ioerror**

- `IoError`, why an I/O operation failed, with the cause codes the standard library's primitives give and `from_cause`, `from_errno`, `code_number` and `io_error_name` ([[MYLA-432]], D209). The module imports nothing. `std.fs` re-exports `IoError`, `from_errno` and `io_error_name`, so `from std.fs import IoError` and `fs.IoError` name this same type, and the whole description of the causes is on [[Language/Standard-library/Fs]].
- `enum IoError { NotFound, PermissionDenied, …, Other(int32) }`: The cause, the same on every target (D129); `e.message()` is it in words with its name after it, and `f"{e}"` shows that (D173, D168). It derives `Eq` ([[MYLA-716]]): two are equal when they are the same cause, an `Other` of the same number, so an error type can hold one (`SpawnError.WorkingDir`)

### Cause codes

The primitives under `std.io`, `std.fs`, `std.process`, `std.net`, `std.term` and `std.signal` leave a cause code for `__io_errno()` (and `__run_errno()`, and a spawn's first word), never a system's own number (D209, [[MYLA-701]]). Each platform module (`std.platform`, one per target) maps its system's codes onto them, so nothing above it knows Linux's errnos, WASI's or Windows': 1 to 21 are `IoError`'s causes in its order (`NOT_FOUND` 1 … `INVALID_DATA` 21); 32 to 37 those `std.rt`, `std.net` and `std.http` act on themselves (`WOULD_BLOCK`: the operation would wait; `IN_PROGRESS`: a non-blocking connect goes on; `BAD_HANDLE`: no such open descriptor or handle; `NOT_A_TERMINAL`; `TOO_MANY_OPEN` and `TOO_MANY_OPEN_SYSTEM`: no descriptor or handle left, the process's or the system's, after which std.http's server accepts again a little later, [[MYLA-716]]), which an `IoError` shows as `Other` of the number std gives them on every target (`Other(11)`, `Other(115)`, `Other(9)`, `Other(25)`, `Other(24)`, `Other(23)`: Linux's, as before D209); a code from `OTHER` (256) on is `OTHER` plus the system's own code, `Other(code)`.

### System codes

What an `Other` holds past the causes is the system's own number, not portable to read (D129, D219): Linux's errno on Linux; on wasm32 WASI's errno as Linux's of the same name ([[MYLA-426]]), so a program's `Other`s read as on Linux; on Windows Windows' own code ([[MYLA-716]]): a full disk is `Other(112)` (`ERROR_DISK_FULL`) where Linux's is `Other(28)` (ENOSPC), and a Winsock error its `WSAE…` number. Where a platform module finds an error itself that its system names, it gives the system's code for it (a name longer than 255 units is `Other(206)`, `ERROR_FILENAME_EXCED_RANGE`, on Windows and `Other(36)` on Linux); an error std makes up above the platform keeps std's number on every target (`Other(9)` a closed handle, `Other(27)` a memory stream past its limit, `Other(10)` a child already reaped).

The words for a system's code are `std.system_error`'s `error_text(n)`, a module per target as `std.platform.path_style` is (`std/system_error_windows.my` on Windows, which the loader takes for `std/system_error.my`): what `strerror` says on Linux and wasm32 (`no space left on device`, `input/output error`, `file too large`, `disk quota exceeded`, else `errno 71`), what Windows' own message says on Windows (`there is not enough space on the disk`, `the disk is full`, …, else `Windows error 1392`). A failed write that ends the program says them ([[Language/Standard-library/Io]]'s `errno_text`, the runtime's `write failed:`). `std.platform` has the same codes as `int64` constants of the same names, and `tests/burn/test_platform_interface.py` holds the two, and every platform module, to one numbering.

It is a module of its own so that `std.io`, whose operations give an `IoError`, doesn't import `std.fs`, which imports `std.io`'s stream traits: a program importing `std.io` reads `std.io` and this module, not all of `std.fs` too. Modules of `std` that need only the error (`std.io`, `std.process`, `std.net`, `std.data.csv`, `std.data.xml`, `std.http`, `std.compress`, `std.archive`) import it from here. A type error names the type by this module, `ioerror.IoError`, whichever module the program imported it from.

```myla fragment
from std.ioerror import IoError, from_cause, from_errno, NOT_FOUND

fun main() {
    let e = from_cause(NOT_FOUND)
    print(f"{e}")
    match from_errno(2) {
        IoError.NotFound => print("missing"),
        _ => print("something else"),
    }
}
// output:
// not found (NotFound)
// missing
```

## Fs

From [[Language/Standard-library/Fs]].

**std.fs**

- `write_to_file(path: str, contents: str) -> Result<(), IoError>`: Creates or truncates (mode 0644); `Ok(())` once every byte is written (D138)
- `read_bytes(path: str) -> Result<[uint8], IoError>`, `write_bytes(path: str, b: [uint8]) -> Result<(), IoError>`: The same in bytes ([[MYLA-420]], [[MYLA-339]]'s follow-up)
- `is_symlink(path: str) -> bool`: Whether it names a symbolic link itself, a dangling one too ([[MYLA-363]])
- `read_link(path: str) -> Result<str, IoError>`: What the symbolic link holds: the path it leads to as written in it (relative to the link's directory, or absolute), not followed; a path that is no link is `InvalidInput`, a missing one `NotFound` ([[MYLA-841]])
- `canonical(path: str) -> Result<str, IoError>`: The absolute path of what it names without a symbolic link, `.` or `..` (realpath(3)): each link on the way followed, a relative one from its own directory; a missing part is `NotFound`, a part that isn't a directory before the end `NotADirectory`, more than 40 links (a loop) `Other(40)` (ELOOP) on every target ([[MYLA-841]])
- `current_dir() -> Result<str, IoError>`: The working directory: an absolute path without symbolic links, as the kernel gives it; a directory that was removed is `NotFound` ([[MYLA-98]])
- `remove_file(path: str) -> Result<(), IoError>`: Removes a file, or a symbolic link itself; a directory is `IsADirectory` ([[MYLA-96]])
- `enum IoError { NotFound, PermissionDenied, AlreadyExists, NotADirectory, IsADirectory, NotEmpty, Interrupted, Cancelled, Unsupported, BrokenPipe, InvalidInput, ConnectionRefused, ConnectionReset, ConnectionAborted, NotConnected, AddrInUse, AddrNotAvailable, TimedOut, HostUnreachable, NetworkUnreachable, InvalidData, Other(int32) }`: Why an operation failed, the same causes on every target (D129); the network's causes are `std.net`'s ([[MYLA-346]], [[Language/Standard-library/Net]]); `Cancelled`: a task's read stopped by `task.cancel` or a timeout (D96); `Unsupported`: the target can't do it; `BrokenPipe`: a write to a pipe nobody reads any more (D146); `InvalidInput`: a path with a NUL byte in it, which names nothing; `PermissionDenied` is EACCES and EPERM both; `Other` holds the platform's own code for anything else, whose numbers aren't portable (a few are std's own, the same everywhere: `Other(9)` a handle that isn't open, `Other(11)` an operation that would wait, D209)
- The file's bytes become the string unchanged, even when they aren't valid UTF-8: strings work on bytes, and `chars` gives U+FFFD for the invalid ones ([[Language/Collections-and-strings]], [[MYLA-12]]).
- The primitives under this module leave a cause code for `__io_errno()`, never a system's number (D209): each platform module maps its own system's codes onto std.ioerror's causes, which `from_cause` turns into an `IoError` ([[Language/Standard-library/Ioerror]]). `from_errno(code: int32) -> IoError` gives the cause of a Linux errno, on every target, for a program that holds one (nothing in std calls it; on Windows a system's code is Windows' own, [[MYLA-716]]). `IoError`, `from_errno` and `io_error_name` are [[Language/Standard-library/Ioerror|std.ioerror]]'s, which this module re-exports, so that `std.io` needn't import `std.fs` ([[MYLA-432]]); `std.io`, `std.process` and `std.net` use them too. `e.message()` is the cause in words with its name after it (D173, [[MYLA-379]]): `not found (NotFound)`, `permission denied (PermissionDenied)`, `connection refused (ConnectionRefused)`, `error 5 (Other(5))` with the platform's code. `IoError` implements `Format` by it, so `f"{e}"`, `print(e)` and a test function's report (`FAIL  reads_the_config: not found (NotFound)`) show that text (D168). `io_error_name(e: IoError) -> str` is the cause's name alone, its variant's (`"NotFound"`, `"Other(9)"`), by which the error messages of std.compress, std.archive and std.http name an `IoError` ([[MYLA-376]]).

**Files**

- A `File` is an open file, read and written at its cursor a piece at a time, so a file bigger than memory goes through in pieces ([[MYLA-339]]). It is a stream of `std.io` ([[Language/Standard-library/Io#streams]]): it implements `Read`, `Write` and `Seek` (and `Pollable`), so `buffered`, `buffered_writer`, `copy` and `read_all` take it. It buffers nothing: each `read` and `write` is a system call, and a `Buffered` or `BufferedWriter` in front of it gathers small pieces.
- `o.nonblocking(on)`, `o.no_follow(on)`: Not waiting for what it opens: a FIFO opens at once, without a writer (O_NONBLOCK; nothing on Windows, whose file system has no FIFOs); not following a symbolic link at the path's end, which fails the open with `Other(40)` (ELOOP) on every target, the links before it followed (O_NOFOLLOW; on Windows the reparse point opened itself and refused when it is a link). std.http opens a response's file with both and checks what it opened ([[MYLA-842]])
- `f.close() -> Result<(), IoError>`: Closes it; every later operation on it, a second `close` too, is `Other(9)` (EBADF). What the system couldn't keep of the data written is `Other(5)` (EIO), the descriptor closed all the same: `__close`'s errno ([[MYLA-378]])
- `Read` and `Write` deal in bytes (D177): text goes through `std.io`'s adapters, `buffered(f)` for lines and `buffered_writer(f)` with its `write_str`, or `std.bytes`'s `from_str` and `to_str` for a few bytes.
- A `File` is a value holding a handle into the runtime's table (D181), and a copy of it holds the same handle: the same descriptor, with the same cursor, as the platform keeps it. So a reader can take a copy while the function keeps the file to close: `var r = buffered(f)` reads through `f`'s descriptor. `close` closes the descriptor and the handle for every copy: each later operation through any of them is `Other(9)` (EBADF), also after a file opened later got the descriptor's number from the platform (before D181 the copy then read and wrote that file), and so is one through a `File` built by hand. A failure is always an `IoError`, never a crash. A write to a file opened only to read is `Other(9)` too.

**Metadata**

- `symlink_metadata(path: str) -> Result<Metadata, IoError>`: The path itself: a symbolic link isn't followed, its kind is `Symlink` and its size the length of the path it holds ([[MYLA-363]])
- `struct Metadata { size: int64, kind: FileKind, permissions: int32, modified_ns: int64 }`: The size in bytes, the kind, the permission bits (POSIX's `0o7777` on every target: a platform without them gives what its system has as such bits, D218), the last modification in nanoseconds since 1970 (`std.time.from_unix_ns(m.modified_ns)` is its `DateTime`)
- `enum FileKind { File, Dir, CharDevice, BlockDevice, Fifo, Socket, Symlink, Other }`: The kind, which the platform gives (its `KIND_FILE`, …; no type bits cross, D209); `Symlink` only from `symlink_metadata`
- Neither opens anything: they stat the path (`__path_stat`, [[MYLA-378]]), so a file the program may not read has its metadata too, and a device, a FIFO or a socket its own size and time (until November 2026 `metadata` opened files and directories to read them, and gave anything else size and time 0). On wasm32 there are no permissions: they are made up from the kind (0o644 for a file, 0o755 for a directory, 0o777 for a link, [[Language/Targets]]), and a device's or a FIFO's kind is `Other`. On Windows the permissions come from the read-only attribute (0o444 or 0o666, a directory 0o555 or 0o777, a link 0o777, D218), a directory's size is 0, and a pipe's or the console's kind is `Fifo` or `CharDevice` (below).

### On Linux: Wayland

Where `WAYLAND_DISPLAY` is set, `open` speaks to that compositor instead: [[Architecture/UI/Wayland]].

### On Windows

On x86-64 Windows ([[MYLA-704]]) std.fs works over kernel32 through std.platform, as on the other targets: a path crosses as UTF-16 (`CreateFile2`, `GetFileInformationByHandle`, `GetFileInformationByHandleEx`'s directory records, `CreateDirectoryW`, `DeleteFileW`, `RemoveDirectoryW`, `MoveFileExW`, `GetCurrentDirectoryW`), its names UTF-8 in the program (D215), and a path's `\` separates as its `/` does, here as in std.path ([[Language/Standard-library/Path#on-windows]]). What a program sees is Linux's where Windows reports it otherwise:

- A file is opened sharing reading, writing and removing with every other handle, so another program's open file doesn't stop a write, a rename or a removal (one removed while open goes once the last handle closes).
- `read_to_string` of a directory, and `remove_file` of one, are `IsADirectory` (Windows: access denied); a path through a file (`make_dir("f.txt/x")`) is `NotADirectory` (Windows: a path not found); a name longer than 255 units is `Other` of the system's code for it (`Other(36)`, ENAMETOOLONG, on Linux; `Other(206)`, `ERROR_FILENAME_EXCED_RANGE`, on Windows); reading a `File` open only for writing, or the other way round, `Other(9)` (std's number of a handle that isn't open, Linux's EBADF, on every target). Windows' other codes are their causes, or `Other` of Windows' own code (D219, [[MYLA-716]]: a full disk `Other(112)`).
- `remove_file` of a symbolic link to a directory removes the link (`RemoveDirectoryW`); a read-only file is removed, as on Linux, where the directory decides (Windows refuses one: its read-only attribute is cleared first, `SetFileAttributesW`, and put back if it still can't go, [[MYLA-937]]; Git makes its objects so, which `myla clean --deps` removes); `rename` replaces a file there (`MOVEFILE_REPLACE_EXISTING`), not a directory.
- `current_dir()` is Windows' own path (`C:\Users\me`; under Wine the Unix root is `Z:\`); `make_dir_all` starts after a UNC path's server and share.
- `mode` (of `make_dir` and `OpenOptions.mode`) isn't used: Windows has no permission bits but the read-only attribute, and a new file isn't read-only (D218).
- A `File` opened to append writes at the end whatever its cursor (`FILE_APPEND_DATA` without `FILE_WRITE_DATA`). Seeking a pipe or the console is ESPIPE's `Other(29)`.
- The temporary files and directories go under `%TMPDIR%`, `%TEMP%` or `%TMP%`, else the working directory (D227), their names joined with `\` and made of random bytes from `BCryptGenRandom` ([[MYLA-722]]).

A symbolic link is a reparse point (a symbolic link's or a junction's tag) and `Symlink` as on Linux; Wine shows a Unix link as what it names, so the suites check links on Windows itself ([[MYLA-708]]). `read_link` reads the reparse point's data (`FSCTL_GET_REPARSE_POINT`): a symbolic link's or a junction's print name (`C:\www\app.css`, `..\app.css`), else its substitute name without `\??\`. `canonical` gives Windows' own path, as `current_dir` does (`C:\www\app.css`, `\\server\share\x`; `\x` is on the working directory's drive), each name spelled as written: it follows links itself, so a link that names a directory in another case leads to another spelling of the same directory.

### Measurements

Natively on x86-64, measured on the development container (4 cores of a Xeon at 2.1 GHz, shared with other work: a load of 3.5 to 5), 2026-11-11 at `bccc624`, the best of 16 runs in two sets (of 14 for the 1 MiB, of 5 for the 1 GiB), with a loop of `read(1 << 20)` and `write` through two `File`s:

| What | Time | Largest resident set |
| --- | ---: | ---: |
| 4 GiB (4,096 reads of 1 MiB) from `/dev/zero` to `/dev/null` | 82 ms | 11.4 MB |
| 1 GiB from a pipe to `/dev/null` | 29 ms | 11.4 MB |
| 1 MiB from a file to `/dev/null` | 2.4 ms | 11.4 MB |
| A 256 MiB file of random bytes to a new file (in the page cache) | 191 ms, 1.4 GB/s | 11.4 MB |

The memory doesn't grow with the size. A `File` reads into a `[uint8]` and writes from one itself (`__read_bytes`, `__write_bytes`, D177): converting the bytes from and to a `str` instead made the 4 GiB take 467 to 510 ms ([[MYLA-399]], 2026-11-09). `std.io`'s `copy` and the size of its pieces are measured on its page ([[Language/Standard-library/Io#speed]]).

### Directory primitives

The directory functions rest on seven primitives (D64's pattern: a small system call per implementation, the rest shared Myla code; [[MYLA-88]], [[MYLA-98]], [[MYLA-96]]):

| Primitive | Does | Result |
| --- | --- | --- |
| `__list_dir(path: str) -> str` | open(2) with `O_DIRECTORY`, the platform's `dir_read` until the end (getdents64(2)), close(2) | Every name the directory lists, each followed by a NUL byte, in the file system's order (`.` and `..` may be among them); `""` on an error |
| `__mkdir(path: str, mode: int32)` | mkdir(2) | Nothing |
| `__stat(path: str) -> int32` | stat(2) | The kind of what the path names: `std.platform`'s 1 a file, 2 a directory, 3 a link (never, as links are followed), 4 a character device, 5 a block device, 6 a FIFO, 7 a socket, 8 anything else; -1 on an error |
| `__getcwd() -> str` | getcwd(2) into a 4 KB buffer | The working directory, or `""` on an error (`NotFound` for a removed directory, ERANGE's `Other(34)` for a path longer than the buffer) |
| `__unlink(path: str)` | unlink(2) | Nothing (a directory is `IsADirectory`, which `remove_dir_all` uses to tell one without following links) |
| `__rmdir(path: str)` | rmdir(2) | Nothing |
| `__rename(from: str, to: str)` | rename(2) | Nothing |

The system calls named are x86-64 Linux's; aarch64 uses the generic `*at` forms (`openat`, `mkdirat`, `unlinkat`, `renameat2`), wasm32 WASI's (`path_open`, `fd_readdir`, …), translated into the same results. Each sets the cause code that `__io_errno()` reads (0 on success; std.ioerror's, D209), which `from_cause` reads: the platform module maps its system's codes onto them, and one with no cause is `Other` of the system's own code. wasm32 gives an `Other` the number Linux has for it (all 76 errnos of WASI preview 1: an ELOOP is `Other(40)` and an ENAMETOOLONG `Other(36)` there as here; one WASI doesn't define is 4096 plus its number, so it stays apart; until [[MYLA-426]] every one the table didn't know was EIO). The directory's entries come from the platform as names and kinds (`dir_entry_name`, `dir_entry_name_len`, `dir_entry_kind` over records of its own: getdents64's on Linux, WASI's own on wasm32), not as records std.rt parses. A name can't hold a NUL byte, so NUL separates them. `list_dir` drops `.` and `..` and sorts the names by their bytes, so every file system gives the same list (and the Python interpreter, with `os.listdir`, gave it too).

### Descriptor and entropy primitives

Files opened and read or written a piece at a time, at a cursor, and the system's entropy rest on these ([[MYLA-336]], D64's pattern again; the API over them is [[MYLA-339]]'s `File` and [[MYLA-337]]'s `std.random`). A descriptor is an `int`: a descriptor's own number below 2^23 (the standard streams', `io.fd_stream`'s), or a handle that holds one (D181: what `__open` and `__spawn_piped` give, a table index with a generation, which fails with `Other(9)` (BAD_HANDLE) once closed, through every copy); `__read(fd, n)` (one read of up to `n` bytes at the cursor, `""` at the end), `__write(fd, s)` (every byte of `s` at the cursor, again after a short write) and `__close(fd)` are the ones `std.io` and `std.process` already use.

| Primitive | Does | Result |
| --- | --- | --- |
| `__open(path: str, flags: int, mode: int) -> int` | open(2) with `O_CLOEXEC`; `flags` are Myla's own bits, the same on every target: 1 read, 2 write (both: read and write), 4 create, 8 truncate, 16 append (each write at the end, wherever the cursor is), 32 exclusive (with create: `AlreadyExists` when the file is there) | A handle for the descriptor, or -1. Without 1 or 2, with another bit, or a NUL in the path: `InvalidInput`. `mode` is the permissions of a file it creates, less the umask |
| `__seek(fd: int, offset: int64, whence: int) -> int64` | lseek(2): `offset` from the start (`whence` 0), the cursor (1) or the end (2) | The new offset from the start, or -1 (`InvalidInput` for another whence, a place before the start or one past the largest the file system allows, an `int64` overflowed included; ESPIPE's `Other(29)` for a pipe) |
| `__fstat(fd: int) -> [int64]` | fstat(2) | `[size, kind, permissions, mtime]`: the size in bytes, the kind as `__stat` gives it, the permission bits (`0o7777`), the modification time in nanoseconds since 1970; `[]` on an error |
| `__path_stat(path: str, follow: bool) -> [int64]` | `newfstatat`, with `AT_SYMLINK_NOFOLLOW` unless `follow` ([[MYLA-378]], [[MYLA-363]], [[MYLA-758]]: x86-64 called stat(2) and lstat(2)) | `[size, kind, permissions, mtime, dev, ino]`: `__fstat`'s four, then the device and the file's number on it (together they tell one file from another: `glob.walk_with` uses them to find a loop); a link itself is the kind 3. `[]` on an error (`NotFound` for a dangling link followed, `InvalidInput` for a NUL in the path) |
| `__random_bytes(n: int) -> [uint8]` | getrandom(2) until `n` bytes are there (a call gives at most 32 MB, and a signal may cut one of 256 bytes or more short) | `n` bytes; `[]` on an error (`InvalidInput` for a negative `n`) |

aarch64 opens with `openat` and stats with `newfstatat` (`AT_SYMLINK_NOFOLLOW` for a link itself); wasm32 uses `path_open` (the flags as its open flags, rights and `FDFLAGS_APPEND`), `fd_seek` (an offset the host gives past `int64`'s range is `InvalidInput`, as Linux's lseek gives past its largest; Node's shim, `tools/wasm/`, reckons the cursor exactly and refuses one past 2^53 - 1 or below 0 with EINVAL, the cursor unmoved, [[MYLA-426]]), `fd_filestat_get`, `path_filestat_get` (with `LOOKUPFLAGS_SYMLINK_FOLLOW` or without), `fd_close` and `random_get`. WASI has no permissions: `mode` is not used there, and the permissions `__fstat` and `__path_stat` give are made up from the file's kind (0o644 for a file, 0o755 for a directory, 0o777 for a link, 0o644 for anything else). Each sets `__io_errno()` as the directory primitives do, `__close` too since [[MYLA-378]] (`Other(9)` for a descriptor that isn't open, a negative one included; EIO's `Other(5)`; an interrupted close counts as closed, as Linux has closed it then); the interpreter calls the same primitives of its own.

## Path

From [[Language/Standard-library/Path]].

**std.path**

- Paths as strings ([[MYLA-326]]). Every function works on the text alone and never looks at the file system. The separator is `/` on every target; on Windows `\` is one too, and a path may start with a drive or a UNC share ([see below](#on-windows), D215).

**Joining and splitting**

- `anchor(p: str) -> str`: Where `p` starts: `/` for an absolute path (a run of slashes is one), `""` for a relative one; on Windows its drive or UNC share and root, `C:\`, `C:`, `\`, `\\srv\share\`. `p` is its anchor, maybe more separators, and its components ([[MYLA-704]])

### On Windows

On x86-64 Windows std.path reads Windows' paths (D215, [[MYLA-704]]): the loader takes `std/path_windows.my` for `std/path.my` there, as Python's `os.path` is `ntpath` on Windows. A program on any target can import it as `std.path_windows` to work on Windows' paths; it has the same functions with the same types (`tests/burn/test_platform_interface.py` holds it to them). What differs:

- **Separators.** `\` separates components as `/` does: `parent("a\\b")` is `a` (on Linux `""`: `a\b` is one name there).
- **A prefix before the root**, read as Python's `ntpath.splitroot` reads it: a drive (`C:`), or a UNC path's server and share (`\\srv\share`; `\\?\UNC\srv\share`, and `\\?\` or `\\.\` with the name after it, `\\?\C:`, `\\.\pipe`). `//a` is a UNC server there, not the root.
- **Absolute** is a drive with a root (`C:\a`) or a UNC prefix, as `ntpath.isabs`: `\a` is on the working directory's drive and `C:a` in that drive's working directory, neither absolute. `anchor` gives the prefix and root as written (`C:\`, `C:`, `\`, `\\srv\share\`); `components` gives it first.
- **`join`** is `ntpath.join`'s: a `b` with a root replaces `a` but keeps `a`'s drive when it has none of its own (`join("C:\\x", "\\y")` is `C:\y`), one with another drive replaces it all (`join("C:\\x", "D:y")` is `D:y`), one on the same drive, of either case, goes on from `a`; a UNC share and a relative part get a separator between them.
- **What std.path writes is `/`** on every target, which Windows reads: `join`'s separator, and those of what `normalize` and `relative` build (`normalize("C:\\a\\..\\b")` is `C:/b`), so a program builds the same paths everywhere; a prefix stays as written, and what is taken out of a path (`parent`, `file_name`) keeps its own separators. Python's `ntpath` writes `\`.
- **`relative`** compares anchors, a drive's letter of either case alike: from one anchor to another (`C:\` and `D:\`, or `C:\` and `\`) is None; names are compared as written, as the file system isn't asked whether it ignores their case.

A verbatim path (`\\?\C:\…`) is taken as written, as Windows takes it ([[MYLA-798]]): `join` adds to one as Rust's `PathBuf::push` does, the parts split at either separator and joined with `\`, `.` left out and `..` taking away the name before it (`join("\\\\?\\C:\\x", "a/../b")` is `\\?\C:\x\b`), and `normalize` gives one as it is, as Python's `ntpath.normpath` does. std.platform makes a path past `MAX_PATH` verbatim itself before Windows sees it (D261).

## Glob

From [[Language/Standard-library/Glob]].

**std.glob**

- Glob patterns, directory walks and the paths that match a pattern ([[MYLA-326]]). Paths are strings with `/` between their components, as in [[Language/Standard-library/Path]].

**Patterns**

- On Windows ([[MYLA-704]], D215) a path's `\` separates components as its `/` does (`*/*.my` matches `src\main.my`), and the pattern and the path must start from the same anchor (std.path's `anchor`): the same drive, of either case, or UNC share, with a root or without (`C:/src/*` matches `c:\src\x` and not `D:/src/x` or `/src/x`); `glob` searches from it. A pattern's own separators are `/`, as its `\` makes the next character literal there too: write `C:/src/*.my`, not `C:\src\*.my`.
- The matching takes time proportional to the pattern's length times the path's at worst, never exponential: a component is matched with two pointers, where the last `*` takes one more character on a mismatch, and `**` with a table over the pattern's and the path's components. `a*a*a*a*a*b` against 10,000 `a`s takes 36 µs natively (2026-11-07, `f70137a`).

**Walking directories**

- `glob_in(dir, pattern)` gives what `walk(dir)` filtered by `matches(pattern, p)` gives, but reads only the directories the pattern can reach. A component without wildcards is looked up rather than listed, so it may be `.` or `..` (`../lib/*.my`); it is found as `walk` lists it, so a symbolic link that names nothing matches its name. A `**` may match no component, so a file before `/**` matches (`notes.txt/**` gives `notes.txt`, [[MYLA-426]]). A directory that isn't there has no matches; one that can't be read is an error. The errors are `std.fs`'s `IoError` ([[Language/Standard-library/Fs]]).
- Symbolic links ([[MYLA-363]]): neither `walk` nor a `**` goes into a link to a directory, as bash's globstar doesn't; the link is a path like any other (`**` matches it as the last component). A component that isn't `**` follows a link, as shells do: `la/*` lists what the directory `la` names. `walk_with(dir, true)` follows links, and tells a directory it is already in by its device and file number (`__path_stat`), so a link back up (`d/up -> ..`) is listed and not gone round. Until November 2026 `std.fs` had no way to tell a link, and `walk` went round such a loop until the path held 40 links, Linux's limit: one loop link gave 123 paths, two about 2⁴⁰; now one gives 3. The walk over a tree of 100 directories of 100 files each (10,100 paths) takes 10 to 13 ms natively, and `glob_in` with `**/*7.txt` over it 14 to 16 ms, as before links were told apart (one stat per path, `lstat` now where it was `stat`; 2026-11-09, on a machine that measured 7 and 11 ms earlier).

## Process

From [[Language/Standard-library/Process]].

**std.process**

- `exit(code: int32)`: Ends the process; the low 8 bits become the exit status (on Windows all 32, D216)
- `uid() -> Option<int64>`: The process's real user id ([[MYLA-1584]]): `getuid` on Linux (x86-64 and aarch64), which can't fail; `None` on Windows (a user is a security identifier there, not a number) and on wasm32 (WASI has no users). Under `myla interp` the interpreter's own uid (it takes std.platform's `uid` over, as it takes no system call)
- `env(name: str) -> Option<str>`: The value of the environment variable `name` the process started with (`""` included), or `None` when there is none ([[MYLA-243]]; the primitive `__getenv`, which reads the environment the process started with, or `""` with `__io_errno` 2)
- `run(program: str, args: [str]) -> Result<Output, SpawnError>`: Runs a program, waits, captures its output. A name without a `/` is looked for in each directory of `PATH` (`/bin:/usr/bin` without one), as a shell looks; one with a `/` is that path (D147); on Windows `PATH` with `PATHEXT` ([[#on-windows]]). The child inherits the environment, the directory and stdin. A read of its output or error that fails is `Other` of its cause once it ended (EIO `Other(5)`), on every target, as in `output` and `run_async` ([[MYLA-862]], [[MYLA-798]]: it was taken for the stream's end, and the output cut short with `Ok`)
- `run_async(program: str, args: [str]) -> Result<Output, SpawnError>` (async): `run` in a task: the task waits for the child (its output read as it comes, then its end) suspended, the other tasks running (D124, [[MYLA-230]]); outside a task it blocks as `run` does. A task asked to stop stops waiting: the child is killed and reaped, `Err(SpawnError.Cancelled)`
- `command(program)` → `Command`: Builder: `.arg(a)`, `.args([…])`, `.cwd(dir)`, `.env(name, value)`, `.env_remove(name)`, `.env_clear()`, `.stdin(text)`, `.stdin_from(how)`, `.stdout_from(how)`, `.stderr_from(how)`, `.stdin_from_stdout(out)` (below), then `.output()` or `.output_async()` (async, as `run_async`) (D147), `.spawn()` or `.pipe(next)` (below). A `Command` is a value: each builder method gives a new one and leaves the one it was called on as it was. Without `stdin` the child reads this process's stdin; with it, the whole text; `stdin_from(Stdio.Null)` (or `Piped`, which `output` has nobody to write) an empty one; `env_clear()` starts from an empty environment, which later `env` calls add to. On wasm32 all of it is `Unsupported`
- `enum SpawnError { NotFound, PermissionDenied, Unsupported, Cancelled, InvalidInput, WorkingDir(IoError), Other(int32) }`: Why a program couldn't be run (D129): not there, not allowed (EACCES or EPERM), no processes on this target, or the waiting task was stopped; `InvalidInput`: what no process can take, such as a `Command` given an environment variable name no variable can have (empty, with `=` or a NUL byte), or a NUL byte in the program's name, an argument or the directory, which then runs nothing (D160, [[MYLA-419]]); `WorkingDir`: the directory `cwd` gave can't be entered, with why, the same on every target ([[MYLA-716]]: `WorkingDir(IoError.NotFound)`, `NotADirectory`, `PermissionDenied`, …; it held Linux's errno, D189; [[MYLA-419]]: it was `NotFound`); `Other` holds the platform's own code for anything else. `Eq`, `message()` and `Format` (D168)

**Children as streams**

- `Command.spawn()` starts a program and doesn't wait for it ([[MYLA-340]]). The `Child` it gives runs beside this process: write its input, read its output as it comes, wait for it or kill it. Its streams are `std.io` streams ([[Language/Standard-library/Io#streams]]): the input a `Write`, the output and error `Read`s, so `buffered(…)` reads their lines and `copy` and `read_all` take them.
- `c.stdout_from(how: Stdio)`, `c.stderr_from(how: Stdio)`: The child's output, its error: `Piped` (a pipe this process reads; the default), `Inherit` (this process's) or `Null` (dropped, /dev/null) ([[MYLA-378]]). A stream that isn't a pipe can't fill up, so a child writing much to it never waits for this process. `output` takes them too: such a stream is empty in its `Output`
- `c.stdin_from_stdout(out: ChildStdout)`: The child's input another child's output, straight, as a shell's `a | b` joins them ([[MYLA-378]]). `spawn` hands the stream over: this process's end is closed, so it can't be read here after (`Other(9)`), nor handed over again (`SpawnError.Other(9)`)
- `child.take_stdin() -> Option<ChildStdin>`, `take_stdout() -> Option<ChildStdout>`, `take_stderr() -> Option<ChildStderr>`: The stream, given out once; `None` after that, and for an input that isn't a pipe. A stream holds a handle (D181): once closed, every copy of it is `Other(9)`, never the pipe that got its descriptor next, and so is a stream built by hand; a `kill` through a copy of a `Child` another copy reaped signals nothing
- `await child.wait_async()`, `await child.wait_with_output_async()`: The waits in a task: the task suspended until the streams have bytes and the child ends (its pidfd), the other tasks running (D124); outside a task they block. A task asked to stop stops waiting, `Err(IoError.Cancelled)`, and leaves the child running
- `ChildStdin`: `Write` (`write`, `flush`; text through `bytes.from_str` or a `buffered_writer`), `write_async(b)` (async), `Pollable`, `close()`. A write blocks while the pipe is full; one to a child that closed its input is `BrokenPipe`. `write_async` waits for room with the task suspended, PIPE_BUF bytes (4096) at a time, so a task feeding a child's input and another reading its output go on together on one worker and interpreted too, where a blocking write never let the reader run ([[MYLA-340]], [[MYLA-419]]); a cancelled task gets `Cancelled`
- `Command`'s `spawn_opts`, `opts_with`, `stdio_letters` and `spawn_for_output`, and `Child`'s `close_input`, `drain`, `drain_async`, `reap_async` and `forget_exited`, are the steps of `spawn`, `output` and `wait`, public only because a method can't be private yet ([[MYLA-433]]); a program has no need of them.

**Pipelines**

- The first child's output is the second's input straight (`stdin_from_stdout`, [[MYLA-378]]): nothing goes through this process, which only reads what it collects (the second's output and both errors) as it comes. Until November 2026 the primitives couldn't give a child a descriptor as its input, and this process copied the first's output in pieces: a second child that wrote 1 MB before reading its input stalled the copy for good, which now runs through. The copy made 256 MiB of `head -c` through `pipe(command("wc").arg("-c"))` take 918 to 2,187 ms, where a shell's own pipe took 117 to 148 ms on the same machine (2026-11-09); straight, it takes 127 ms against the shell's 93 ms ([[#speed]]). There is no async form yet.

### Speed

Natively on x86-64, measured on the development container (4 cores of a Xeon at 2.1 GHz, shared with other work: a load of 3.5 to 5), 2026-11-11, the best of 16 runs in two sets; through pipes the times varied by up to half from run to run:

| What | Time | A shell's |
| --- | ---: | ---: |
| `head -c 268435456 /dev/zero` read through a `ChildStdout`, 64 KiB a `read` ([[MYLA-340]]) | 107 ms, 2.5 GB/s | 68 ms, `head … \| cat > /dev/null` |
| The same 256 MiB through `pipe(command("wc").arg("-c"))`, `output()` | 127 ms | 93 ms, `head … \| wc -c` |

A `ChildStdout` reads into a `[uint8]` itself (`__read_bytes`, D177, [[MYLA-399]]), so its bytes aren't converted: converted a byte at a time, as at first, they came at 469 MB/s ([[MYLA-340]]), and [[MYLA-369]] made the conversion one copy before D177 removed it (2026-11-09).

### Process primitives

A child whose input and output are streams rests on these ([[MYLA-336]]; `Command.spawn` over them is [[MYLA-340]]'s: `__spawn_piped` for every child since [[MYLA-378]], `__try_reap` and `__poll` on the pidfd for the waits, `__wait_readable` and `__wait_either` for their async forms). `run` and `Command.output` use `__run_with` (`output` with a stream `stdout_from`, `stderr_from` or `stdin_from_stdout` chose, `spawn` and `wait_with_output`), `run_async` uses `__spawn_with`, `__wait_either`, `__reap` and `__close`.

| Primitive | Does | Result |
| --- | --- | --- |
| `__spawn_piped(program: str, argv: [str], opts: [str]) -> [int]` | `program` looked for as `run` looks for it (D147), started with fork and exec (`clone` for the fork, [[MYLA-758]]) and not waited for; `opts` as `__spawn_with` takes them (a directory, an environment). Its stdin, stdout and stderr each a pipe, or as three letters in `opts[1]` say ([[MYLA-378]]): `p` a pipe, `i` this process's, `n` nothing (/dev/null), and for stdin `t` the text `opts[2]` or `d` the descriptor whose number `opts[2]` is (handed over: closed in this process once the child has it; one that isn't open is `Other(9)`). The child's three are `dup2`ed onto 0 to 2, every other descriptor the parent made is closed on exec | `[cause, pid, in, out, err, exited]`: `in` the write end of the child's stdin, `out` and `err` the read ends of its stdout and stderr (-1 for a stream that isn't a pipe), all closed on exec, `exited` a descriptor that becomes readable when it ends (a pidfd). `[cause, 0, -1, -1, -1, -1]` when it couldn't be started (a cause code of std.ioerror's, D209: 1 not there; 65536 more for a directory that can't be entered) |
| `__read(fd, n)`, `__write(fd, s)`, `__close(fd)` | read(2), write(2), close(2) on those descriptors | As for a file ([[Language/Standard-library/Fs#descriptor-and-entropy-primitives]]); a write to a child that closed its stdin is `BrokenPipe`, and doesn't end the program |
| `__reap(pid: int) -> int` | wait4(2), blocking | Its exit code (0 to 255: on Windows the low 8 bits of its 32), or minus the signal that ended it; the whole status is a run's too, `__run_exit_code()` and `__run_signal()`, where `Child` reads it ([[MYLA-705]]) |
| `__try_reap(pid: int) -> int` | wait4(2) with `WNOHANG` | What `__reap` gives when the child has ended (it is reaped then); 256 while it runs, with the cause 0; 256 with the cause on an error (ECHILD's `Other(10)`: not a child of this process, or reaped already) |
| `__kill(pid: int, sig: int)` | kill(2) | Nothing; the cause (ESRCH's `Other(3)`: no such process) |

On wasm32 each of them is `Unsupported`, as `run` is (D129, D132): its platform module says so (`PROCESSES` is false, D209) and gives the cause UNSUPPORTED (9) instead of emulating, `__spawn_piped` `[9, 0, -1, -1, -1, -1]`, `__try_reap` 256 and `__kill` nothing, both with the cause 9. `__spawn_piped` gives its cause first, `__try_reap` and `__kill` set `__io_errno()` (0 on success); the interpreter calls the same primitives of its own.

### On Windows

A child is `CreateProcessW`'s ([[MYLA-705]]), and what differs from Linux follows from Windows ([[Language/Targets]]):

- **The program.** A name with a directory (a `/`, a `\` or a drive) is that file, then that file with each of `PATHEXT`'s extensions; a name alone is looked for in each of `PATH`'s `;`-separated entries with `PATHEXT`'s extensions (`.COM;.EXE;.BAT;.CMD` without one), as itself first only when it has an extension. This process's directory isn't searched first, as Windows' shell searches it, and nor are the system's directories unless `PATH` names them (D147's search, as on Linux). A relative path is this process's directory's, not the `cwd` given's.
- **The arguments** become one command line the child's C runtime splits back into them (the inverse of the splitting `args()` does, [[MYLA-702]]): the program's name between quotes (a quote in it is `InvalidInput`), an argument between quotes when it is empty or holds a blank, a quote inside written `\"` with the backslashes before it doubled, and those before a closing quote doubled. A batch file (`.bat`, `.cmd`) is run by `cmd.exe /e:ON /v:OFF /d /c`, its arguments quoted for cmd as Rust quotes them since CVE-2024-24576 (a `%` written so that it names no variable, `&`, `|` and the rest inside quotes); a carriage return or a newline in one is `InvalidInput`. A name with dots or spaces after `.bat` or `.cmd` (`x.bat.`, `x.bat `), which Windows drops, is a batch file too, as Rust has it since CVE-2024-43402 ([[MYLA-798]]): CreateProcess would run it by cmd with the C runtime's quoting. cmd is given the name without them, the same file's (given `x.bat.` itself, Windows' cmd ran nothing).
- **The status** is the exit code's 32 bits (D216): `exit(70000)` is `Exited(70000)`, a code with its top bit set negative (`Exited(-2)`). Windows has no signals: `Signaled` never comes, `kill` ends a child with the exit code 1, and a write to a pipe nobody reads fails (`BrokenPipe`) instead of a SIGPIPE.
- **The environment**'s names are a variable's whatever their case, as Windows compares them: `env("PATH")` finds the system's `Path` ([[MYLA-798]]), and `env("Path", …)` replaces `PATH`. An environment given (`env`, `env_remove`, `env_clear`) is sorted by name, as `CreateProcessW` wants it.
- **The streams** are pipes, `NUL`, or this process's own handles; a text input is a temporary file deleted when the child closes it. A pipe is a named pipe of this process's (`\\.\pipe\myla-<pid>-<n>`), whose end here is overlapped and the child's plain, as a program expects its standard streams ([[MYLA-706]]). The child inherits these handles only (`PROC_THREAD_ATTRIBUTE_HANDLE_LIST`). `run` and `output` read the output and the error as either has bytes (`PeekNamedPipe`), a millisecond's nap while neither has; in a task the poller waits for the child's pipes and its end on the I/O completion port, the other tasks running. A read of a child's pipe that fails is `Other` of its cause once the child ended, in `run`, `output` and `output_async` ([[MYLA-798]]; it was taken for the stream's end). `write_async` waits for room with its task suspended ([[MYLA-726]]): a write of the child's input is a copy written overlapped, and until it ends the next one waits for it; a close while one goes on closes the pipe once it has ended, so the child reads every byte. One still going when the program ends is lost.

## Args

From [[Language/Standard-library/Args]].

**std.args**

- Command-line arguments, declared ([[MYLA-333]]). A `Spec` says what a program's arguments are; `parse` reads them into an `Args`, which the program asks by name. Myla has no references or reflection, so the names are the link between the two. The module imports `std.option`, `std.io` and `std.process`.
- The spec's methods have defaults for all but the name, so named arguments (D317) give only the ones that differ, and a chain may go on at the start of the next line (D315):

**The spec**

- `check_name` and `check_option`, methods of `Spec`, are the declaring methods' own checks (the panics below), public only because a method can't be private yet ([[MYLA-433]]); a program has no need of them.
- A spec that can't be parsed is a mistake in the program, so the method that would make it panics, naming the argument ([[MYLA-426]]): a name declared twice (options, positionals and `many` share the names `Args` is asked by: `args: 'out' is declared twice`), a short name given twice (`args: '-v' is declared twice (--verbose and --very)`), an empty name or one that starts with `-` or holds `=`, an option's name with a space or a control character (it is typed as one argument; a positional's name is only shown, `<lib dir>`), a short name that isn't a printed ASCII character or is `-` or `=`, a required positional after an optional one, a positional after `many` or a command (it is read before them, so declared after them it would look like a last argument, `cp <from>... <to>`: `args: the positional 'to' comes after 'many' ('from'), which takes the rest`), `many` twice or together with commands, and a command declared twice or that can't be given, its name empty, starting with `-` or holding a space ([[MYLA-553]]). The panic points at the program's call that made the bad spec, not into std.args: the declaring methods and their checks report their caller's position (`#track_caller`, [[Language/Attributes-and-testing#track_caller]], [[MYLA-435]]), so `.positional("to")` after `.many("from")` fails at that `.positional(`.

### Used by

`tools/embed/main.my`, the tool that writes `selfhost/embedded_std.my`, reads its arguments with it (`embed <lib dir> <module file> [--check]`). It prints its own usage line for every error, as it did before.

## Signal

From [[Language/Standard-library/Signal]].

**std.signal**

- The interrupt and terminate signals as events a program awaits ([[MYLA-350]]). Until a program asks, a signal does what it always did: Ctrl-C or a request to terminate ends the program. Only what every system has is here: an interrupt (SIGINT; Ctrl-C and Ctrl-Break on Windows) and a request to terminate (SIGTERM; a closed console, a log-off or a shutdown on Windows), not SIGUSR1, SIGHUP or SIGCHLD. On Windows they are the console's control events ([[MYLA-707]], D216; [[#porting-to-another-system]]): a Ctrl-C nobody takes ends the program with the exit code `STATUS_CONTROL_C_EXIT` (0xC000013A), and after a close, a logoff or a shutdown a listener's program has the time Windows gives (5 seconds for a close) to end itself. On wasm32 (WASI has no signals) `listen` is `Unsupported`. While std.term holds the terminal raw, the runtime catches these two and SIGHUP and SIGQUIT to put the terminal's mode back before they end the program (D192, [[Language/Standard-library/Term#single-keys]]); a listener still gets the two it listens for.

**Listening**

- `listen() -> Result<Signals, SignalError>`: Both caught from now on: they no longer end the program but wait in the `Signals`, in the order they came, until taken
- `Signals`: `close()`: No longer listening: once nobody listens, the signals end the program again, and those not taken are dropped. Several may be open, and they share what comes. A `Signals` is a handle of the runtime's table (D181, [[MYLA-548]]): a copy is the same listener, a second close (through any copy) lets go of nothing more, and one built by hand (`Signals { handle: 0 }`) takes no signal and no byte of the descriptor it names; before, it read a byte of stdin, and a second close stopped another listener's signals. Closing one built by hand does nothing, `Signals { handle: 1 }` too, whose close began to listen for good ([[MYLA-794]])
- `enum SignalError { Unsupported, Cancelled, Other(int) }`: `Eq`, `message()`, `Format` (D168)

### Primitives

| Primitive | x86-64 and aarch64 Linux | Windows ([[MYLA-707]]) | wasm32 |
| --- | --- | --- | --- |
| `__signal_listen(on) -> int` | `on` 1: SIGINT and SIGTERM handled by the runtime's `__on_signal` (rt_sigaction, `SA_RESTART`), a new handle of the listener's for the descriptor they arrive on (a pipe's read end, made once), which the reactor waits on as on a descriptor's; `on` a listener's handle: it is closed, and the defaults are back once the last listener lets go, the pipe drained; any other `on` is `Other(9)` (BAD_HANDLE) | The console's control events through the runtime's `__win_on_ctrl` (`SetConsoleCtrlHandler`) to a pipe (`CreatePipe`, made once); the rest as on Linux | -1, UNSUPPORTED, BAD_HANDLE |
| `__signal_take(h) -> int` | The next signal on the listener's handle, the thread waiting: 2 (interrupt) or 15 (terminate); 0 when it ended; -1 with the cause (BAD_HANDLE for a handle that isn't a listener's) | The same (`ReadFile` of a byte) | -1, UNSUPPORTED, BAD_HANDLE |
| `await __wait_readable(h)` | The reactor's wait for input: epoll on the pipe | The poller's: the pipe, anonymous, looked at when the handler posts a packet to the poller's port (D236, [[MYLA-744]]) | — |

A self-pipe, not a signalfd: a signalfd needs the signals blocked in every thread, and the workers that run tasks are started before a program asks, so one of them would take the signal with its default action. The handler (assembly in each backend's runtime, `selfhost/runtime_x86.my` and `runtime_a64.my`) does one thing, async-signal-safely: it writes the signal's number as a byte to the pipe's write end, non-blocking, whichever thread it interrupts. The read end is what the reactor already waits on for input, so nothing in `std.rt`'s scheduler changed. A system call the signal interrupts is restarted (`SA_RESTART`), and those that never are (epoll, poll, nanosleep) were already retried on EINTR. A child started after `listen` gets the default dispositions back at `exec`.

### Porting to another system

A port gives `std.platform`'s `signal_listen(on)` and `signal_take(h)` again ([[Language/Targets#the-terminal-and-signals-on-another-system]]); `std.signal` and `std.rt` stay as they are. The contract: `signal_listen(1)` gives a handle the reactor can wait on as it waits for input (`poller_watch`), readable while a signal waits; `signal_take(h)` gives the next, 2 for an interrupt and 15 for a request to terminate, waiting for one; `signal_listen(0)` gives the defaults back when the last listener lets go; `signal_fd()` names the descriptor `signal_listen(1)` gives (-1 before), which std.rt checks a listener's handle holds. Windows' (`platform_windows.my`, [[MYLA-707]]):

- **The handler.** `SetConsoleCtrlHandler(__win_on_ctrl, TRUE)` the first time a program listens or makes the console raw (D192); it stays, and passes on (`FALSE`) what nobody listens for, as if it weren't there. Windows runs it on a thread of its own, which has no state block of the runtime's (the workers' TLS slot is empty there, D222), so it is assembly (`selfhost/runtime_x86.my`) that allocates nothing and reaches only the process's words, as Linux's `__on_signal` is. It maps `CTRL_C_EVENT` and `CTRL_BREAK_EVENT` to 2, and `CTRL_CLOSE_EVENT`, `CTRL_LOGOFF_EVENT` and `CTRL_SHUTDOWN_EVENT` to 15; while someone listens it writes the byte to the pipe (`WriteFile`), posts a packet to the poller's port (`PostQueuedCompletionStatus`, the key `SIGNAL_KEY`, once the port is there: its handle is a word of the process's, `__win_net`'s second) and returns `TRUE` (handled), so the program goes on; else, while std.term holds the console raw, it puts the mode back (`raw_signal`) and passes the event on; anything else it passes on.
- **Closing the console.** For `CTRL_CLOSE_EVENT` and the two others Windows ends the process once the handlers return (after about 5 seconds for a close). The handler therefore waits after it wrote the 15, until the program ends itself or Windows ends it: a program has the time Windows gives to shut down, as Go's runtime does.
- **Waiting.** The reactor waits on the pipe's read end as it waits on a child's pipe (`poller_watch`). It is an anonymous pipe, which [[MYLA-706]]'s completion port can't wait on: its watched handle is of its own kind (`K_SIGNAL`), looked at when the arm posts its packet and when the handler's packet (`SIGNAL_KEY`, no operation) comes, so a program that only waits for a signal waits without a time limit ([[MYLA-744]]: it was looked at every millisecond). The byte is in the pipe before the packet is posted, so a look the packet makes finds it, and a packet that comes before the arm is dropped and the arm's own look finds the byte. `signal_take` reads one byte.
- **A read of the console.** A Ctrl-C or a Ctrl-Break typed while a read of the console's lines waits ends that read with nothing read and no error; the console's control handler counts each such event, so `read` tells it from the input's end (Ctrl-Z) by the count, waiting up to 100 ms for the handler, as Python's console reader waits for its SIGINT (an `ERROR_OPERATION_ABORTED` counts as one too, MYLA-708). `read` then reads again, as Linux restarts a read a caught signal interrupts (`SA_RESTART`), so a listener's program goes on reading, and one without a listener is ended by the default meanwhile.
- **Default behaviour.** Without a listener (and outside raw mode) the handler passes every event on, so Ctrl-C ends the program as Windows' default handler does (`STATUS_CONTROL_C_EXIT`). A program started with Ctrl-C ignored (`CREATE_NEW_PROCESS_GROUP`) gets no Ctrl-C at all, a listener's neither; Ctrl-Break still comes.

## Term

From [[Language/Standard-library/Term]].

**std.term**

- The terminal: whether a standard stream is one, its size, raw mode, styles and colours, the escape sequences that move the cursor, keys, and a line editor ([[MYLA-350]]). Nothing here is an `ioctl` or a termios byte: those are the platform's, so a port to another system changes the platform layer only ([[#porting-to-another-system]]): on Windows the terminal is the console ([[MYLA-707]]). On wasm32 nothing is a terminal, the size is `None` and raw mode is `Unsupported`.

**Streams and size**

- `enum TermError { NotATerminal, Unsupported, Interrupted, Other(int) }`: Why the terminal can't: not a terminal, a target without them, Ctrl-C while a line was edited, another cause. `Eq`, `message()`, `Format` (D168)

**Raw mode and keys**

- The terminal is put back however the program ends, too (D187, [[MYLA-426]]): entering raw mode registers an exit hook with the runtime (`__term_raw` keeps the mode it found), which puts that mode back on every end of the program, a return from `main`, `exit`, a panic, any other runtime error, a stack overflow or a failed task, interpreted and natively, where a `defer` doesn't run (D135). `restore()` (any `__term_set` back to that mode) removes the hook. Raw mode entered again while it is on keeps the first mode, so a nested `raw_mode` and its `restore` leave the outer one's hook in place. A signal doesn't leave the terminal raw either (D192, [[MYLA-548]]): while it is raw, the runtime catches a hang-up, an interrupt, a quit and a request to terminate (SIGHUP, SIGINT, SIGQUIT, SIGTERM) whose default would end the program, puts the mode back as the hook does and ends the program as the signal would have (the parent sees it killed by that signal; a quit's core dump as the system's limit allows), interpreted and natively. A signal the program ignores (a `nohup`'s hang-up) stays ignored, and one std.signal listens for goes to the listener (when the listener lets go, raw mode's handler is back); raw mode left, all four are as they were. Before, such a death left the terminal raw. In raw mode Ctrl-C is a key, not SIGINT, so these come from outside: `kill`, a closed terminal. SIGKILL can't be caught and still leaves the terminal raw, as do the signals that aren't the four (SIGUSR1, SIGALRM: rare for a terminal program). On Windows the console's control events take their place ([[#porting-to-another-system]]): while the console is raw and nobody listens, a Ctrl-Break, a closed console, a logoff or a shutdown puts the mode back before Windows' default ends the program (`STATUS_CONTROL_C_EXIT`); `TerminateProcess` leaves it raw, as SIGKILL does.
- `cbreak_mode() -> Result<RawMode, TermError>`: A key at a time, as raw mode has it, but echoed, with Ctrl-C and Ctrl-Z still signals and the line ends as they were ([[MYLA-548]]): what a program keeps while it is busy, so what is typed meanwhile waits whole for it, where the terminal's own line editing keeps 4,095 bytes of a line and drops the rest (`myla repl` between lines). A read of the input gets the keys as typed, without that editing. It ends with the program, signals included, as raw mode does; a `raw_mode` inside it restores to it

**Styles and colours**

- `width(s) -> int`, `char_width(c) -> int`: The columns a text takes, escapes left out: two for a wide (East Asian) character or an emoji, none for a combining mark or a control character. A hand list of ranges, which differs from the Unicode data on some characters (Hangul vowels and final consonants, combining marks outside U+0300 to U+036F, emoji outside U+1F300 to U+1F64F): `std.unicode`'s `width` and `char_width` follow the data ([[Language/Standard-library/Unicode]], D348)

**Editing a line**

- `LineEdit`'s `insert`, `delete_back`, `delete_here` and `go_history` are the steps of `apply`, public only because a method can't be private yet ([[MYLA-433]]); a program has no need of them.

### Primitives

The module rests on these ([[MYLA-350]]), each a function of `std.rt` over `std.platform`'s of the same name, and in the interpreter the host's own. Each sets `__io_errno()`, 0 on success, to a cause code of std.ioerror's (D209): NOT_A_TERMINAL (35) for a descriptor that isn't a terminal, BAD_HANDLE (34) for a negative one, UNSUPPORTED (9) on wasm32. The tables below name the system's errors, which the platform module maps.

| Primitive | x86-64 and aarch64 Linux | Windows ([[MYLA-707]]) | wasm32 |
| --- | --- | --- | --- |
| `__term_is_tty(fd) -> int` | 1 when `ioctl(TCGETS)` works, else 0 | 1 when `GetConsoleMode` works on the handle | 0 |
| `__term_size(fd) -> int` | `ioctl(TIOCGWINSZ)`: the columns times 65536 plus the rows, or -1 | `GetConsoleScreenBufferInfo`'s window; the input's of `CONOUT$` | -1, ENOSYS |
| `__term_get(fd) -> str` | `ioctl(TCGETS)`: the kernel's `struct termios`, 36 bytes, `""` on an error | The handle's console mode, 4 bytes | `""`, ENOSYS |
| `__term_set(fd, mode: str) -> int` | `ioctl(TCSETS)` with what `__term_get` gave; EINVAL for another size. The mode the exit hook keeps for `fd` set again removes the hook | `SetConsoleMode`; the rest as on Linux | -1, ENOSYS |
| `__term_raw(fd) -> int` | The mode now without ECHO, ICANON, ISIG, IEXTEN, ICRNL, IXON, BRKINT, INPCK, ISTRIP, with CS8, VMIN 1 and VTIME 0; OPOST kept. The mode before it is kept for the exit hook, unless the hook keeps one already (D187), and the signals' handlers set (D192) | Without `ENABLE_LINE_INPUT`, `ENABLE_ECHO_INPUT`, `ENABLE_PROCESSED_INPUT`, with `ENABLE_VIRTUAL_TERMINAL_INPUT` (without it on a console that has none); the hook and the control handler as on Linux | -1, ENOSYS |
| `__term_cbreak(fd) -> int` | The mode now without ICANON, with VMIN 1 and VTIME 0, the rest kept ([[MYLA-548]]); the exit hook and the handlers as for `__term_raw` | Without `ENABLE_LINE_INPUT` and `ENABLE_ECHO_INPUT` (no echo: Windows echoes only a line it edits), with `ENABLE_VIRTUAL_TERMINAL_INPUT` | -1, ENOSYS |
| `__term_vt(fd) -> int` | 0 for a terminal (Linux's always interprets escapes), else -1 | `ENABLE_VIRTUAL_TERMINAL_PROCESSING` set on a screen buffer (the first one's mode before kept, put back at the exit); 0 for the console's input, which nothing is written to | -1, ENOSYS |

### Porting to another system

A port gives `std.platform`'s terminal functions again: `term_is_tty(fd)`, `term_size(fd)`, `term_get_mode(fd, buf)`, `term_set_mode(fd, mode)`, `term_make_raw(fd)`, `term_make_cbreak(fd)` and `term_enable_vt(fd)`, each 0 or more or minus a cause code ([[Language/Targets#the-terminal-and-signals-on-another-system]]), and `raw_signals(on)` with its handler `raw_signal(sig)` (D192), which the code generator names `__on_raw_signal` in every program: the handler puts the exit hook's mode back without allocating and ends the program as the signal would. `std.term` and `std.rt` stay as they are. Windows' (`platform_windows.my`, over the console API, [[MYLA-707]]):

- **Streams.** `fd` 0 to 2 are `GetStdHandle(STD_INPUT_HANDLE)`, `STD_OUTPUT_HANDLE` and `STD_ERROR_HANDLE`. `term_is_tty` is whether `GetConsoleMode` succeeds on the handle; a redirected stream is a file or a pipe and gives NOT_A_TERMINAL elsewhere.
- **Size.** `term_size` is `GetConsoleScreenBufferInfo`'s window, `srWindow.Right - srWindow.Left + 1` columns by `srWindow.Bottom - srWindow.Top + 1` rows (not the buffer's size), packed as `cols << 16 | rows`. The console's input has no screen buffer of its own: its size is that of the active one, `CONOUT$` opened for it, as Linux gives a terminal's size on each of its descriptors.
- **Mode.** `term_get_mode` writes the handle's console mode (`GetConsoleMode`, a 32-bit word) into the block, and `term_set_mode` gives it back (`SetConsoleMode`). The block is the port's own: `std.term` keeps it and hands it back unread. Raw mode is the input's, so restoring it leaves the output's escape sequences on.
- **Raw mode.** `term_make_raw` clears `ENABLE_LINE_INPUT`, `ENABLE_ECHO_INPUT` and `ENABLE_PROCESSED_INPUT` (so Ctrl-C is a key, as without ISIG, and Enter a CR) and sets `ENABLE_VIRTUAL_TERMINAL_INPUT`, so the arrows and the other special keys arrive as the same escape sequences `parse_key` decodes (a console that refuses it is set without). `term_make_cbreak` clears line input and echo: Windows echoes only a line it edits, so a key at a time comes unechoed there. The input is read as UTF-8 bytes (the console's input code page 65001), through `__read` as on Linux.
- **Escape sequences.** `term_enable_vt` sets `ENABLE_VIRTUAL_TERMINAL_PROCESSING` on the screen buffer's mode: 0 when the console accepts it, NOT_A_TERMINAL for a handle that isn't a console, 0 for the console's input (its mode's bits mean other things). Without it a Windows console prints the escapes, which is why `colors` asks first. The first screen buffer it changes and the mode it had are put back at the program's exit, with the code pages (D215).
- **Signals in raw mode (D192).** The console's control handler (the runtime's `__win_on_ctrl`, [[Language/Standard-library/Signal]]) is added once raw mode begins; while the exit hook holds a mode and nobody listens, it calls `raw_signal` on the event's own thread (no state block there: it allocates nothing), which puts the mode back with the code pages and the output mode, and passes the event on, so that Windows' default ends the program. Raw mode left, the hook is empty and the handler passes the event on at once.
- **Errors.** `ERROR_INVALID_HANDLE` maps to the cause BAD_HANDLE, a handle that isn't a console to NOT_A_TERMINAL; another code to OTHER plus it (D209).

## Log

From [[Language/Standard-library/Log]].

**std.log**

- Messages to the standard error with a time and a level ([[MYLA-334]]). Each is one line:

**Which levels get through**

- Myla has no global variables (D28), so each call reads `MYLA_LOG` again. A `Logger` reads it once and keeps what it read:
- Measured natively on x86-64, best of three runs, with 168 environment variables (2026-11-07, `cf0595d`):
- A line is one write to the descriptor, so the lines of tasks that run at once don't mix. The functions don't fail: a closed standard error ends the program quietly, as `eprint` does (D146).

## Time

From [[Language/Standard-library/Time]].

**std.time**

- The clocks, durations and civil time in UTC (D124, [[MYLA-230]], [[MYLA-334]]). There are two clocks:

**Duration**

- A `Duration` is a span of time in nanoseconds, an `int64` in its field `ns`: about 292 years either way, positive or negative. A result past that range is a runtime error that names the operation, in every build (D184, [[MYLA-425]]): `time.hours(3000000)` stops with `time.hours: 3000000 is past a Duration's range (about 292 years)`, and so do `+`, `-`, `mul_int` and `div_int` past it, and `Instant`'s `add`, `since` and `elapsed`. The exception is `abs()` of the most negative duration, which gives the longest positive one, 1 ns shorter, as Go's `Duration.Abs` does.

**Time zones** ([[MYLA-1639]], [[lib/std/time/zone.my]])

- Three things are three values: a moment is a `DateTime` in UTC, a place's rules are a `Zone`, and a moment there is a `Zoned` with both dates and times and the offset. The civil date and time in a zone is a `DateTime` too, not a type of its own: everything that reads or writes one (`weekday`, `add`, `format_date`, std.i18n) serves both, at the price that a `local` can be mistaken for a moment (D1025, proposed). `Zoned` is std.time's, so that a text with an offset needs no zone.
- std.time.zone is a module of its own because std.time is imported by std.test, std.log and others, which would check it and std.fs for nothing.
- No table is in a binary. Data comes from TZif files; Windows gives rules by year (`std.platform`'s `zone_data`, by functions looked up with `GetProcAddress`, so no import and no seed changes); the page's host makes TZif files of what `Intl` answers ([[tools/wasm/visitor.mjs]], opened under `/usr/share/zoneinfo` by a MemFs's `lazy`). The interpreter answers `zone_data` itself, as `locale_names`.
- `at` and `from_local` can't fail. A time within a day of the years 1 and 9999 may have a `local` just outside them: a `Result` in every call for that alone would have been in everybody's way.
- A rule's year is looked at with its neighbours, so a summer that spans New Year, or lasts all year (RFC 9636's `XXX3EDT4,0/0,J365/23`), has no gap there. glibc's `date` has an hour of winter in it, and Python's zoneinfo takes `J59` a day late in leap years and `n` a day early: the tests ask each only what it gets right.
- Windows has no IANA names. A table of them (CLDR's windowsZones: 142 Windows zones, 589 names) would be one string constant of 12 KB, 4.4 KB deflated, in programs that call `named` on Windows only (D1026, proposed); until then `named` knows Windows' own names there, or any with `TZDIR`.

**Text**

- `format_date(t) -> str`: `2026-11-07`

### How it works

The days are counted with Howard Hinnant's [`days_from_civil` and `civil_from_days`](http://howardhinnant.github.io/date_algorithms.html). They shift the year to start on March 1st, so February's leap day is the last day of the year, and split time into eras of 400 years, 146097 days each. Within an era the year and the day of the year come out of integer divisions, without a loop and without tables. The cases check every day from 1970 to 2100 through `from_unix` and `to_unix`, every 97th day of the whole range both ways, and 5000 random instants from year 1 to 9999 agree with Python's `datetime`, in the interpreter, natively, on aarch64 and on wasm32. 2000 random durations and the edge cases print as Go's `time.Duration.String` prints them.

The wall clock is the primitive `__wall_ns`: `clock_gettime(CLOCK_REALTIME)` on Linux and WASI's `clock_time_get` with the realtime clock ([[Language/Targets]]). Natively a reading costs about 0.2 µs (2026-11-07, `cf0595d`), as it is a system call.

## Rt

From [[Language/Standard-library/Rt]].

**std.rt**

- Not for programs: the runtime written in Myla ([[MYLA-162]], D117), which a native build loads with every program and compiles where the code generator calls it in place of the assembly routine it replaced. A standard library root without `std/rt.my` gets the copy the tools carry. Its parts, by what they are behind ([[Architecture/Native-backend#runtime-helpers]] lists the entries the generated code calls):
- `+`, `==` and `<` on strings, `chars()` and `for c in s`, integers as text in `format`: `str_concat`, `str_eq`, `str_cmp` (MYLA-318), `str_chars`, `str_char_at` (MYLA-318), `int_to_str`, `uint_to_str`, `float_to_str` (D155)
- `print` and `std.io.write`: `print_str`, `print_int`, …, `write`: a line and its newline in one `writev`, so the lines of tasks on other workers don't interleave; a write error is D153's
- `std.fs`: `read_file`, `write_file`, `list_dir`, `stat`, `mkdir`, `unlink`, `rmdir`, `rename`, `getcwd` (a path with a NUL byte is EINVAL, D153)
- `std.test`: `test_dir`, `test_program`, `test_tool` and `test_file`: the running case's scratch root, the program under test, the program running the cases, which is the test tool too ([[MYLA-727]], [[Language/Standard-library/Test]]), and the absolute path of the file whose cases run ([[MYLA-1277]]), "" outside `myla test` (natively, the environment variables `MYLA_TEST_DIR`, `MYLA_TEST_PROGRAM`, `MYLA_TEST_TOOL` and `MYLA_TEST_FILE`, which `myla test --native` and its harness set; interpreted, `test_tool` is the running `myla`)
- the heap: `alloc`, `free` and their tasks' forms (D157), and the big cell each worker keeps ([[Architecture/Native-backend]], [[MYLA-2161]]); std.platform's `heap_huge_pages`, the toolchain's opt-in to huge pages for the heap's chunks, which `myla check`, `myla build`, `gen_main` and the language server call at their start (not `myla interp`, `test` or `repl`, and `myla run` only once it builds: an interpreted program's heap is the program's, and a 2 MiB page is zeroed whole) ([[MYLA-608]]; a program may too, but pays a 2 MiB page per worker that allocates)
- tasks, timers, the reactor: the executor, `cancel_after`, the timers, the descriptor watches and the notifiers ([[Language/Concurrency]], [[MYLA-387]])
- the end of the program: `exit_program(code)` (`__exit_program`), where a native program ends however it ends: the entry point's return, `exit`, `panic_report` (every runtime error), the stack overflow's report, a failed task. It runs `exit_hook`, then `std.platform`'s `exit`; `exit_hook` puts back the terminal mode `term_raw` kept in the runtime variable `__exit_hook` (its descriptor plus one, then the mode as a static string's cell), once (D187, [[MYLA-426]]). A closed pipe's quiet end runs the hook too; wasm32, which has no terminal modes, ends through it as well ([[MYLA-547]]). In a test child of `myla test --native` (D191), where `std.test` put the records' head in the runtime variable `__test_report`, `test_record` writes how the case ended as a record on stderr: `panic_report` a runtime error's (`E`, instead of the report), `exit_program` an exit's (`X`, with the status the process ends with) or a stack overflow's, once, in one write where the record fits in the head's cell (`RECORD_ROOM`, 4,096 bytes, which `reporting` allocates: a pipe never cuts such a write, so the case's other tasks writing on stderr can't, the 2026-11-17 review's M2); a longer one in pieces, after the other workers stopped (`panic_report_tasks`)
- It works on raw memory through primitives only the standard library may call (D152): `__load8`, `__load32`, `__load64`, `__store8`, `__store32`, `__store64`; a list's cell and back (`__list_addr`, `__list_of`, the list type from the context); `__alloc`, `__free`, `__addr_of`, `__str_of`; the bulk `__copy_bytes` and `__equal_bytes`, which each backend does natively; the atomics `__cas64`, `__xchg64` and `__fetch_add64`, full barriers, and `__load_acq64` and `__store_rel64`, a load with acquire and a store with release ordering (`ldar` and `stlr` on aarch64, plain moves on x86-64, whose ordering gives both, MYLA-267). It makes system calls through `__syscall(n, a, b, c)`, records the cause code `std.io` reports with `__set_io_errno` (std.ioerror's, D209), reads the arguments and the environment through `__argv()` and `__environ()`, and leaves a run's stderr and status with `__set_run_stderr` and `__set_run_status`; addresses are `int64`.
- Under it, `std.platform` is the platform layer, one module per system ([[lib/std/platform/platform.my]] for Linux, on x86-64 and aarch64 over the same generic calls with each architecture's numbers from std.platform.linux_calls ([[MYLA-758]]: [[lib/std/platform/linux_calls.my]], [[lib/std/platform/linux_calls_aarch64.my]]), [[lib/std/platform/platform_wasm.my]], [[lib/std/platform/platform_windows.my]] over kernel32 ([[MYLA-702]]); the loader takes the target's for `std/platform/platform.my`): every system call std.rt makes, the numbers, flags and record layouts with them, and the process runner (fork, exec, poll, wait), behind functions that give a result or minus a cause code (`open_read`, `read`, `write_line`, `path_kind`, `dir_read`, `run`, `cpus_allowed`, `park`, `unpark_one`, `exit`, …). A port to another system gives that module again; std.rt stays as it is. Its interface is in Myla's terms (D209, [[MYLA-701]]): an error is a cause code of std.ioerror's (the platform maps its system's codes, an unmapped one `Other` of its own code), a directory's entries are names and kinds through `dir_entry_*` over records of the platform's own, a file is its kind, size, permissions and time, not a `struct stat`, and what a target lacks it declares (`PROCESSES`, `SOCKETS`) and fails as `Unsupported`. `tests/burn/test_platform_interface.py` holds every module to the same functions, types and constants.

## Window

From [[Language/Standard-library/Window]].

**std.window**

- Windows, their events and a surface to show pixels on (D314, [[MYLA-985]]). It is to drawing what [[Language/Standard-library/Term]] is to text: the place the pictures of [[Language/Standard-library/Draw]] and [[Language/Standard-library/Font]] go. A window's backend is chosen when it is made: the system's (X11 on Linux, [[#on-linux-x11]]; `user32` on Windows, [[#on-windows]]) or a headless one in memory, which runs on every target and under the interpreter, for tests. There is no primitive: the headless backend is plain Myla, X11 is spoken over std.net's Unix-domain socket ([[MYLA-984]]), and Windows' windows are std.platform's. The framework above it, widgets and layout, isn't in std ([[Project/GUI-plan]]).

**A window and its events**

- `Window`: `origin(var self) -> Option<(int, int)>`, `to_screen(var self, x: int, y: int) -> Option<(int, int)>`: The client area's top-left corner on the screen in device pixels, and a point of the client area there ([[MYLA-1590]]: what an accessibility bridge needs for boxes in screen coordinates): X11's from the window manager's ConfigureNotify or a TranslateCoordinates round trip ([[#on-linux-x11]]); a headless window's where `set_origin` put it, (0, 0) at first. `None` in a page (a browser tells no page where its canvas is on the screen), on Windows until std.platform calls `ClientToScreen` ([[MYLA-1615]]), on Wayland's own windows when they come (it has no screen coordinates), and once closed

**Waking a window**

- A task that reads a window often has other things to wait for: the results of work running in other tasks, messages from an actor, a timer. There is no `select` over channels; instead the window's wait can be ended from outside ([[MYLA-1190]], D361, proposed). `w.waker()` gives a `Waker`, a handle (copies reach the same window, as a `task.Notifier`'s do) that the other tasks keep, and `wk.wake()`, which never waits, makes the window's waiting `next_event` return `Event.Wake`, or its next one return it without waiting. The pattern: the other task posts its message (a `task.Channel`, the program's inbox) and then wakes; the window's task, after every event, takes what its inbox holds without waiting (`try_recv`).

**The clipboard, the pointer's shape and the frame**

- What a framework asks of the system around its window beside pictures and events ([[MYLA-1042]], [[MYLA-1140]], [[MYLA-1043]], [[MYLA-1141]], [[MYLA-1432]]; D383, D384, proposed): text to copy and paste, the pointer's shape over a control, the title bar in the theme's colours.
- **Why the clipboard is awaited** (D383). Reading another program's clipboard is a conversation on X11 (ConvertSelection, then the owner's answer as a `SelectionNotify`, a large text in pieces), and a wait for a program that holds it open on Windows, so `clipboard()` is `async`, and `set_clipboard` too, as it may wait for the same. A framework's window belongs to one task that awaits `next_event`; it reads the clipboard in that task, where a paste is handled (ctrl+v on the focused field): while it waits, the window goes on reading its connection, the events that come are kept in its queue, in order, for the next `next_event`, a wake stays pending, and the requests of other programs for this window's own clipboard are answered. Nothing is swallowed, and the paste goes to the field that asked, with no state to keep across events. The cost: no frame is painted during the wait, which is a few milliseconds from a live program, instant from the window's own clipboard (no round trip), and at most `CLIPBOARD_WAIT_MS` from one that doesn't answer. An event answering a request (`Event.Clipboard(text)`) would have made every program keep where the paste goes while focus can move, and added a variant to `Event`, which every exhaustive `match` of it would have to name.
- **The pointer's shape and the frame are hints** (D384): they return nothing. A shape the system lacks is shown as the nearest it has, and a frame colour the platform or the window manager ignores leaves the frame as it was; a program has nothing to do differently either way, and `cursor()` and `frame_colors()` say what was asked, which a test reads.
- **Headless.** The clipboard is a window's own and its copies' (an actor's), shared with another headless window by `share_clipboard`: Myla has no global variables (D28), so two windows made apart can't meet otherwise. Its cursor and frame colours are only recorded. A test driver copies and pastes without a display.

**Events**

- `enum WindowError { Unsupported(str), NoDisplay(str), Refused(str), Protocol(str), Mismatch(str), Closed, Io(IoError) }`: Why a window failed: no windows on the target (D132), no display to open one on, the display server refused the connection (its reason), it said something this module doesn't understand, a picture of the wrong size, the window closed, the connection's error. `Eq`, `message()`, `Format` (D168)

### On Linux: X11

On x86-64 and aarch64 Linux `open` speaks the X11 core protocol itself, in Myla (`std.window.x11`, [[MYLA-986]]), so it reaches every X server. The window manager draws the frame and the title bar.

![examples/window_counter.my run with `show` on Xvfb, after three key presses](window-counter-x11.png)

- **The connection.** `DISPLAY` says where: `:0` (or `:0.0`, `unix:0`) is this machine's socket `/tmp/.X11-unix/X0`, then its abstract name; `host:0` is TCP port 6000 on `host`. The authorization is the MIT-MAGIC-COOKIE-1 of the file `XAUTHORITY` names, else `~/.Xauthority`, for this machine's host name (or any, for a wild entry); without one, nothing is sent, which a server that allows local clients accepts. A server that refuses says why (`Refused`); no display is `NoDisplay` naming what failed.
- **The setup.** The client says it is little-endian and reads the first screen's root window and visual, the image byte order and the largest request; BIG-REQUESTS is turned on when the server has it. A root visual that isn't 24-bit TrueColor in 32-bit pixels (`0xRRGGBB`) is `Unsupported`, the rare case today.
- **The window.** CreateWindow with a white background, then its title as `WM_NAME` (its ASCII) and `_NET_WM_NAME` (UTF-8), `WM_PROTOCOLS` with `WM_DELETE_WINDOW` (the close button is a `Close` event, not the connection's end), MapWindow. `set_title` changes both names; `close` destroys the window and closes the connection.
- **One conversion.** std.pixels (internal) has it for all of them: `convert` between two addresses, two pixels a machine word, in the byte order asked (X11's two, and the opaque BGRA of Windows and Wayland), and `converted`, which makes a list. The page takes RGBA as it is. In the interpreter, which has no raw memory (std.platform.memory's `raw` is false there), a plain loop does it, and the module's cases hold the two together. `test_window_pixels.py` checks the bytes against a conversion of its own, through a tap between a program and its X server too.
- **The window's copy.** `Window.shown` is what `picture()` gives and what X11's Expose is answered from: on every system but Wayland, whose shared memory is it. It is a field of the window and not of the backend's struct: the backend is taken out of its enum to be changed, so the picture would have two holders and be copied whole at each `present` ([[MYLA-2032]]; a change of 1 row in a 3840 × 2160 window took 11 ms, and takes 0.3).
- **Pictures.** `present` converts each damaged rectangle from RGBA to the server's 32-bit words (B, G, R, 0 for LSBFirst; alpha dropped, as the window is opaque) and sends it with PutImage as a ZPixmap, cut by rows to fit the largest request. A request is converted and written in pieces of about 256 KiB (`PIECE`), so a large picture needs no memory of its own ([[MYLA-2032]]). A rectangle of 64 KiB or more goes through shared memory instead, where there is some (below). The window keeps a copy of the picture shown, so the server's Expose is answered without the program: `absorb` notes it, `repaint` sends the parts at the next `next_event`. `screenshot()` reads the window back with GetImage; `id()` is the window's XID.
- **Shared memory** ([[MYLA-1041]]). `Conn.put_shared` converts a rectangle straight into memory the server reads too and sends ShmPutImage, 40 bytes. The memory is a memfd (std.platform's `shared_memory`) whose descriptor goes beside MIT-SHM 1.2's `AttachFd`, as Wayland's buffers go, so there is no System V segment to leak and no new system call; the server maps it for reading only. It is asked for at the first rectangle of 64 KiB (`SHARED_FROM`), so a small window has none. `share` says no, and PutImage goes on, for a display over TCP, a server without the extension or older than 1.2 (X.Org's 1.15, 2013), memory the server refuses (a proxy on a Unix socket that passes no descriptors on gets a `BadMatch`; that error isn't counted in `protocol_errors`), and in the interpreter; it isn't tried again on that connection.
    - The rectangles lie one after another in the segment (`Shared.used`), so several of a frame need no wait. Without room for the next, the window waits for the ShmCompletion event of the last one sent (`pictures_read`), or its error, and starts at the front again: a whole picture waits until the server has read the one before. `Conn.packet` keeps those events from everyone else.
    - The segment is the window's picture and a quarter more, whose pages cost nothing until written; a larger window gets a new one, and so does one a quarter the segment's size (`segment_size`). A Detach needs no wait, as the server does its requests in order. `close` unmaps it, also after the server went away.
    - A window drawn whole holds one more picture of memory, shared with the server (33 MB at 3840 × 2160).
    - std.net's handles aren't descriptors, so `__sock_option(h, 4, 0)` gives the one behind a handle, for std's own modules.
- **Events.** Key press and release, with the key symbols of GetKeyboardMapping (read again when the mapping changes): the key is the unshifted symbol's meaning, the modifiers Shift, Control, Mod1 (alt) and Mod4 (the logo key), and a press types the character of its symbol at the level held as `Text`, unless control, alt or the logo key is held. Buttons 1 to 3 are `Left`, `Middle` and `Right`, 8 and 9 `Back` and `Forward`, 4 to 7 the wheel's `Scroll` (a press only); motion is coalesced to the last one read; focus in and out; a size change (ConfigureNotify) is a `Resize`.
- **The place on the screen** ([[MYLA-1590]]). `origin()` is the root window's coordinates of the window's corner: a window manager's synthetic ConfigureNotify (ICCCM 4.1.5: sent when it moves the frame, in the root's coordinates) is taken as it is; the server's own ConfigureNotify (in the parent's coordinates, a frame's under a reparenting window manager) and a ReparentNotify make it unknown, and the next `origin()` asks with TranslateCoordinates, a round trip, keeping the answer. A window manager that moves the frame without telling the client leaves the last answer standing.
- **Waiting.** `next_event` waits on the socket with the task suspended (std.net's reactor), so timers and other tasks run beside it; with a frame asked for, it waits at most until the frame is due, in steps no longer than a frame. With a waker, the read runs as a task of its own and the window's task waits on the waker's notifier ([[#waking-a-window]]); an idle window costs no CPU and no system call.
- **Scale.** The resource manager's `Xft.dpi` on the root window (`RESOURCE_MANAGER`), divided by 96; 1 without it. The window isn't told again when it changes.

- **The clipboard** ([[MYLA-1042]]). `set_clipboard` and `set_selection` take the `CLIPBOARD` or `PRIMARY` selection (SetSelectionOwner, then GetSelectionOwner to see it took); from then on the window answers other clients' `SelectionRequest`s while its task reads its events (in `next_event`, and during a `clipboard()` of its own): `TARGETS`, `UTF8_STRING`, `TEXT`, `text/plain;charset=utf-8` and `text/plain` as UTF-8, `STRING` as Latin-1 (`?` for what it lacks); a text past the core protocol's largest request (about 256 KiB) goes by INCR, a piece each time the requestor deletes the property. (Since [[MYLA-2608]] everything past 64 KiB does: a piece is the sign that the owner goes on, and 256 KiB took an interpreted program two seconds under load.) A `SelectionClear` (another client took it) forgets the text. `clipboard()` of a selection the window owns is its own text, without a round trip; else ConvertSelection as `UTF8_STRING` (then `STRING`, for an owner that refuses it) into a property of the window, the `SelectionNotify`, the property read and deleted, INCR's pieces as they come (PropertyNotify); the wait ends when nothing came for `CLIPBOARD_WAIT_MS`, however long the whole takes. Only time in which the program listened counts (`Silence`): a task that keeps the thread, which may be the owner's own in the same program, is no silence of the owner's.
- **The selections' times** ([[MYLA-1437]]). A selection is taken and asked for at the server's time, which the window learns by adding nothing to a property of its own: the PropertyNotify has it. The time of the last key or button, which ICCCM suggests, would let a copy the program makes later lose to an older owner, and an owner refuse a question from before it was one. A question with a time before the ownership is refused; `TIMESTAMP` gives that time, `MULTIPLE` answers several targets at once. A `SelectionClear` that was already on its way when the window took the selection again is dropped: it used to forget the new text.
- **The clipboard after the program** ([[MYLA-1433]]). `close()` of a window that owns `CLIPBOARD` asks the owner of `CLIPBOARD_MANAGER`, if there is one, for `SAVE_TARGETS`, with the formats to keep in a property, answers its questions, and goes when it says it is done, or after a second in which it says nothing (ten in all). The window is unmapped first. A program that ends without `close()` takes its text with it.
- **Formats other than text** ([[MYLA-1435]]). An owner keeps a list of formats by MIME name with their bytes (`Offer`); each is a target of that name, a `text/plain` the five of a text. `clipboard_formats()` leaves out of `TARGETS` what is no MIME name. Files are `text/uri-list`; `x-special/gnome-copied-files`, which tells a file manager's cut from its copy, is a format like any other.
- **The pointer's shape** ([[MYLA-1043]], [[MYLA-1434]]). The desktop's theme (`XCURSOR_THEME`, `XCURSOR_SIZE`, else the resources `Xcursor.theme` and `Xcursor.size`; std.window.cursor reads the files, as for Wayland), made into a cursor by the RENDER extension: the picture in a pixmap of depth 32, `CreatePicture`, `CreateCursor`. A theme's animated cursor shows its first picture, and a desktop that says its theme only through XSETTINGS isn't heard. The program's own picture and `Hidden` (one clear pixel) go the same way ([[MYLA-1436]]). Without a theme or RENDER, the core `cursor` font, which every X server has: `left_ptr`, `xterm`, `hand2`, `sb_h_double_arrow`, `sb_v_double_arrow`, `top_left_corner`, `top_right_corner`, `fleur`, `X_cursor` (not allowed), `watch` (both busy shapes) and `crosshair`, black on white, set with ChangeWindowAttributes; each made once.
- **The frame** ([[MYLA-1432]]). `set_frame_colors` sets `_GTK_THEME_VARIANT` to `dark` or `light` on the window, which GNOME's Mutter reads to draw a dark title bar; most other window managers (KWin, Xfwm4, Openbox, tiling ones) draw their own theme whatever it says. The colours themselves have no X11 property and are only recorded.

- **Dead keys, the compose key, AltGr** ([[MYLA-1872]], `std.window.keys`): a key's symbol is taken at its level (shift, AltGr's third and fourth, caps and number lock) and group; a sequence shows as `Compose` and types one `Text`; the older sets of key symbols type too. An input method is a client the program puts between the keyboard and the window (`set_input_method`; lib/ui's is IBus'): [[Architecture/UI/Input-methods#linux-ibus]].

### On Windows

On x86-64 Windows `open` makes a window of `user32`'s and shows its pictures with `gdi32` ([[MYLA-1106]], `std.window.windows` over std.platform's `window_*` functions; D343, proposed). A program that opens no window imports neither DLL.

![examples/window_counter.my run with `show` under Wine on Xvfb, after three keys posted to it: Wine's rendering, not Windows'](window-counter-wine.png)

- **COM objects** ([[MYLA-1815]]; `std.window.com`): a window can have objects whose methods the system calls and a task of the program answers; lib/ui's accessibility bridge is made of them ([[Architecture/UI/Windows-accessibility#how-a-call-is-answered]]).
- **A thread of its own.** Windows gives a window's messages to the thread that made it, and a task may resume on any worker, so each window has a thread of the runtime's that creates it and runs its message loop; its window procedure is the runtime's too (assembly: the thread has no state of the runtime's and never allocates). The scheduler doesn't change.
- **Events.** The window procedure puts each message std.window reads in a ring of the window's, with the modifiers held then and the character the key makes, and sets an event that `next_event` waits for through the poller, the task suspended (with a waker, in a task of its own: [[#waking-a-window]]). Size (`WM_SIZE`, not while minimized), focus, the close button and alt+F4 (`WM_CLOSE`: only an event, the program decides), keys by their virtual-key codes (the number pad's digits and operators as characters, other keys by the character their key makes in the layout), typed text (`WM_CHAR`, a character past the BMP from its two halves; control characters type nothing), the pointer, its buttons (a button pressed captures the pointer until it is released; X buttons are `Back` and `Forward`) and both wheels (a notch, 120, is 1). Alt alone doesn't open the system menu, and alt with a letter doesn't beep.
- **Pictures.** `present` writes each damaged rectangle as BGRX words straight into the window's picture under a lock and invalidates it (std.window.windows calls std.pixels' `convert` between std.platform's `window_lock` and `window_unlock`: the platform module itself imports nothing that reaches std.simd, which every program for Windows would load, [[MYLA-2380]]); the window's thread paints it with `SetDIBitsToDevice` (the class's white brush under a new size). `screenshot()` reads the window back with `BitBlt` of its DC after `UpdateWindow` (under Wine a frameless window's first rows are black in it, and on the screen: [[Architecture/UI/Title-bar#what-is-verified-and-where]]); `id()` is the HWND.
- **Scale.** The process is DPI aware (`SetProcessDPIAware`): sizes are pixels and the scale is the screen's dots per inch over 96, read when the window opens.
- **Native code only.** Under the interpreter (`myla interp` on Windows; `myla run` builds) a window can't be opened ([[MYLA-1144]]).

- **The clipboard** ([[MYLA-1140]]). `CF_UNICODETEXT`, which Windows also makes of the other text formats: `set_clipboard` converts to UTF-16 in memory of `GlobalAlloc`'s and hands it over (`OpenClipboard` with the window's HWND, `EmptyClipboard`, `SetClipboardData`), `clipboard()` reads it back to its NUL (a lone surrogate becomes U+FFFD). While another program holds the clipboard open, `OpenClipboard` fails: the task tries again every 10 ms for about half a second (sleeping, the other tasks running), then `Protocol`. Unlike X11's, the text stays on the clipboard after the program exits. Windows has no selection: `set_selection` and `selection` keep the window's own text.
- **The pointer's shape** ([[MYLA-1141]]). The system's cursors (`LoadCursorW`: `IDC_ARROW`, `IDC_IBEAM`, `IDC_HAND`, `IDC_SIZEWE`, `IDC_SIZENS`, `IDC_SIZENWSE`, `IDC_SIZENESW`, `IDC_SIZEALL`, `IDC_NO`, `IDC_WAIT`, `IDC_APPSTARTING`, `IDC_CROSS`), in the user's cursor scheme and size. `set_cursor` stores the cursor in the window's record, which the window procedure gives `WM_SETCURSOR` in the client area (the frame keeps its own resize arrows); when the pointer is over the window it is put where it is (`SetCursorPos`), which makes Windows ask again, so the shape changes at once (a `PointerMove` to where the pointer already was may follow). A program's picture and `Hidden` ([[MYLA-1436]]) are a cursor made with `CreateIconFromResourceEx` from the bytes a `.cur` file would have (BGRA and the mask of the clear pixels), which goes when the next is shown.
- **The frame** ([[MYLA-1432]]). `DwmSetWindowAttribute` of `dwmapi.dll`: `DWMWA_USE_IMMERSIVE_DARK_MODE` (20, or 19 on Windows 10 before 20H1) for `dark`, and on Windows 11 `DWMWA_CAPTION_COLOR` (35), `DWMWA_TEXT_COLOR` (36) and `DWMWA_BORDER_COLOR` (34) as COLORREFs, `DWMWA_COLOR_DEFAULT` for `None`. A Windows that doesn't know an attribute refuses it, which is no error: Windows 10 takes the dark title bar and ignores the colours. A program that never sets them doesn't import `dwmapi.dll`.

- **Input methods** ([[MYLA-1874]]): once the program says where text is typed (`set_text_input`), IMM32's composition comes as records and its candidates stand at the caret ([[Architecture/UI/Input-methods#windows-imm32]]).

Not yet ([[MYLA-1143]], [[MYLA-1144]]): per-monitor DPI and `WM_DPICHANGED`, drag and drop.

### In a web page: wasm32

On wasm32 `open` asks the program's host for a canvas ([[MYLA-1145]], [[MYLA-1146]]; D344, D345): `std.window.page` over std.platform's `window_*` functions, which are the imports of a module of their own, `myla_window` (`open`, `size`, `present`, `take`, `title`, `frame`, `cursor`, `clipboard_set`, `clipboard_get`, `grab`, `close`, `access` for the accessibility mirror and `text_input` for the input method; each gives an errno as WASI's calls do). Only a program that calls `open` imports them: a hello world's module imports WASI alone, as does a program that uses headless windows only. A page's host is `tools/wasm/window_host.mjs` (`runWindowProgram(canvas, fetch("app.wasm"), {args})`, the page `tools/wasm/window.html`); under Node `tools/wasm/run.mjs` serves a fake canvas that keeps the picture (`MYLA_CANVAS_SCALE`, `MYLA_CANVAS_EVENTS`, `MYLA_CANVAS_FRAMES`; `MYLA_CANVAS_MIRROR` names a file for its accessibility mirror's tree), which `tests/burn/test_window_page.py` compares with the headless window's. A host without a canvas (plain WASI) gives `Unsupported`.

- **Size and scale.** `open(title, width, height)` asks for `width` by `height` CSS pixels; the window's size in pixels is that times the device pixel ratio, its scale the ratio (a headless window's size is in pixels). The canvas's own pixels are the program's picture's: `present` makes them its size first. A resize of the canvas's box (its container's, on a page that lets it fill one) or a zoom is a `Resize`.
- **Events.** Records of four i32 words `[kind][a][b][c]` (resize, key, text, pointer, button, wheel, focus, close, frame), positions in eighths of a pixel. Pointer events, captured while a button is down; the wheel in notches (100 CSS pixels, a third of a line, or a page is one); keys by the DOM's `key`: a character's key is that character in lower case (so shift+1 is `!`, not `1`), named keys and F1 to F24 by name, others `Unknown(keyCode)`; text typed through a hidden text area, so dead keys and an input method's composition type what they compose; focus is the text area's. With the accessibility mirror (below) the keys, the text and the focus are its elements' instead, to the same events. Text typed in a row is one `Text` event, and motions in a row one `PointerMove`.
- **Frames and waiting.** `request_frame` asks the host for one `requestAnimationFrame`, whose `Frame` carries the system clock. The window waits on a descriptor the host gave it, through the poller: on a page `poll_oneoff` suspends the whole program (JSPI) until the canvas has an event or a timer is due, so an idle program costs nothing. The waker is std.task's notifier, as everywhere (on one worker a wake just makes the waiting task ready).
- **The clipboard** goes through `navigator.clipboard`, which the browser may refuse (no permission, not a secure context): `Unsupported`. The selection is the window's own.
- **The pointer's shape** is a CSS cursor (`default`, `text`, `pointer`, `ew-resize`, `ns-resize`, `nwse-resize`, `nesw-resize`, `move`, `not-allowed`, `wait`, `progress`, `crosshair`, `none`); a program's picture ([[MYLA-1436]], the import `cursor_picture`) is one of a `url(data:…)`, made smaller by the display's scale. The title is the document's. A page has no frame: `set_frame_colors` only records what was asked. `screenshot()` reads the canvas back; `id()` is the canvas's descriptor.
- **One window a program**, on the page's own thread; a second `open` fails. Blocking code (a busy loop, a synchronous read) holds the page.
- **The accessibility mirror** ([[MYLA-1588]], D455; [[Architecture/UI#the-browsers-mirror]]): a page's host keeps invisible elements over the canvas for screen readers (`tools/wasm/mirror.mjs`; `runWindowProgram`'s `mirror: false` keeps none). `std.window.mirror`'s `mirror()` is the page's (`Err(cause)` where the host has none: `UNSUPPORTED` off wasm32), `Mirror.send(text)` gives it a message (lib/ui's `ui/mirror.my` sends its accessibility tree, as JSON by element number), `Mirror.take()` takes the actions its elements were given (a screen reader's press, focus, a field's text: `<eid> <action> <bytes>:<text>\n` each), `Mirror.wait()` waits for some (its queue is a descriptor of its own, for the poller). One import does it all: `access(ptr, len, buf, cap, out)`, std.platform's `window_access(text, take)`.

Browsers: the page needs WebAssembly's JavaScript Promise Integration (`WebAssembly.Suspending`, `WebAssembly.promising`), which the Chromium here has (157, on by default, 2026-12-06); a browser without it gets a message instead of the demo (`canRunWindows()`). Node 22's V8 lacks this API.

## Dbus

From [[Language/Standard-library/Dbus]].

**std.dbus**

The module is a folder ([[MYLA-2004]]): [[lib/std/dbus/dbus.my]] only passes on what is public; the parts are internal: `values` (the limits, errors, values and signatures), `wire` (their bytes), `message`, `address`, `objects` (what is served: interfaces, signals, introspection), `bus` (the connection) and `cases` (the wire format's tests, which no program loads).

- D-Bus in plain Myla ([[MYLA-1584]], D453): a client and a peer that serves objects, over `std.net`'s Unix sockets, without libdbus or libc. It is what the AT-SPI2 bridge of [[Project/Proposals/Accessibility]] speaks, and serves desktop notifications and the XDG portals as well. The wire format works on every target; a connection needs Unix sockets, so on Windows and wasm32 `connect`, `session` and `system` are `Unsupported`.

**Serving objects**

- An object is exported at a path with the interfaces it has and one async handler. The connection answers `org.freedesktop.DBus.Peer` (`Ping`, `GetMachineId`), `Introspectable` (from the interfaces' descriptions, with the child nodes that lead to other exported objects) and `Properties` (`Get`, `GetAll`, `Set` through the handler) itself, checks a call against the interface's description before the handler sees it, and answers what nobody serves with the standard errors: `UnknownObject`, `UnknownInterface`, `UnknownMethod`, `InvalidArgs` (a call's signature isn't the method's), `UnknownProperty`, `PropertyReadOnly`. A reply whose values aren't the method's result signature is `Failed`, as is one the protocol can't carry. Each call runs in a task of its own, so a handler may call out over the same connection; a handler that panics ends the program, as any task's failure does (D97).

### How it works

- **The connection** is a `Bus` value whose copies share an actor (the serials, the calls waiting by serial, the exported objects, the subscriptions), a channel of encoded messages that one writer task sends in order, and the socket. `run` is a task group: its body reads, decodes and dispatches; method calls are spawned into the group; the writer runs beside it. When reading ends (the peer hung up, a malformed message, `close`), every call waiting gets the reason at once and every subscription ends, then the group waits for the calls being answered, the writer sends what is queued and the socket is shut.
- **A call** takes a serial, registers a channel of one under it, queues its bytes and waits on the channel with `recv_timeout`; the reader hands the reply over by `try_send`, so it never waits for the caller. A timeout forgets the serial (a late reply is dropped).
- **Authentication** writes `\0AUTH EXTERNAL <the uid's digits in hex>`, reads `OK <guid>` (lines of at most 16 KiB), then sends `BEGIN` and `Hello` in one write and reads until `Hello`'s reply; what came after it is the reader's first bytes. No Unix descriptors are negotiated.
- **Tested** by `tests/burn/test_dbus.py` against a private `dbus-daemon` on a temporary socket (never the user's bus), interpreted and natively, on aarch64 under qemu (`scripts/test-target.py`): a client of the bus and of its own object, two programs calling each other, `dbus-send` and `gdbus` calling a Myla service, a large message, and a Python program in a bus's place that refuses, stalls, floods or sends what is no message. CI's Linux jobs install `dbus-daemon`, `dbus-bin` and `libglib2.0-bin` for it.

Not yet: passing Unix descriptors (`h` values are indices only), the `DBUS_COOKIE_SHA1` and `ANONYMOUS` mechanisms, TCP addresses, connections without a bus (peer to peer: `connect` always says `Hello`, and there is no listener), method calls answered in order (they run concurrently).

**A window's origin; a listener's close (December 2026)**

- `Window`: `origin(var self) -> Option<(int, int)>`, `to_screen(var self, x: int, y: int) -> Option<(int, int)>`: The client area's top-left corner on the screen in device pixels, and a point of the client area there ([[MYLA-1590]]: what an accessibility bridge needs for boxes in screen coordinates): X11's from the window manager's ConfigureNotify or a TranslateCoordinates round trip ([[#on-linux-x11]]); Windows' from `ClientToScreen` at each call ([[MYLA-1615]]), negative on a screen left of or above the first; a headless window's where `set_origin` put it, (0, 0) at first. `None` in a page (a browser tells no page where its canvas is on the screen), on Wayland's own windows when they come (it has no screen coordinates), and once closed
- `Signals`: `close()`: No longer listening: once nobody listens, the signals end the program again, and those not taken are dropped. Several may be open, and they share what comes. A `Signals` is a handle of the runtime's table (D181, [[MYLA-548]]): a copy is the same listener, a second close (through any copy) lets go of nothing more, and a program can't build one by hand, as its field is private to the standard library ([[MYLA-1484]]; before, one took no signal, and before that it read a byte of stdin, and its close stopped another listener's signals or began to listen for good, [[MYLA-794]])
