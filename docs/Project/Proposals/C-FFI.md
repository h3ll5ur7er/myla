# Calling C, and being called from C

How a Myla program calls a C library, and how a program in another language calls Myla. Written on 31 December 2026 at `1d0f63a2` for the design round the owner accepted as [[Project/Decisions#d978]]. It takes [[MYLA-166]] (with [[MYLA-2251]]'s raw memory), [[MYLA-241]], [[MYLA-505]] and [[MYLA-2037]] together. Part of [[Project/Proposals]]. Nothing here is decided or built; the code blocks show proposed Myla.

[TOC]

## The answer

**What you write.** A block that names a library and lists its functions with Myla's types. The call looks like any other.

```myla fragment
extern "z" {
    fun crc32(crc: raw.CULong, data: [uint8], len: uint32) -> raw.CULong
}

let sum = crc32(0, bytes, bytes.len() as uint32)
```

**The recommendation is to build it**, in steps of one lane each. The first step alone lets a program without tasks use SQLite or zlib on x86-64 Linux: about 1,300 lines of compiler and 500 of tests.

**The riskiest claim holds.** Myla's own runtime and glibc live in one process, and C may be called from every worker. A prototype ran SQLite in memory from four tasks on four workers, with callbacks from C into Myla. Three changes make it work, all three only in programs that use C:

1. The program starts and ends through libc (`__libc_start_main`, `exit`).
2. Workers are made by `pthread_create`, not by `clone`.
3. A worker's state is an ordinary thread-local variable of the executable, not what `%fs` points at.

**Two worries turned out smaller than they looked.** Workers' stacks are 8 MiB, the same as a thread's of glibc, so no call needs another stack. And the thread-local variable costs the same single instruction as today, so `%gs` ([[MYLA-2037]]'s idea) isn't needed.

**What it gives up.** A program that uses C is linked dynamically. It needs the library, and a glibc at least as new as the build machine's, where it runs. Programs without C stay static and byte for byte as they are (D2).

**What it can't promise.** After a call of a wrong declaration nothing is safe. So a package must ask for C in its manifest and the program must allow it (D782).

## 1. The prototype

By hand: Myla's assembly as the compiler writes it, a script that puts a call of C in the place of a few functions, GNU `ld`. The C side used `malloc`, a `__thread` counter, `errno`, `snprintf`, `printf` and a constructor. Ubuntu 24.04, glibc 2.39, four cores shared with other work (load 12 to 24), so times are the best of twelve runs.

### What breaks beside today's runtime

| Program with four workers | Result |
| --- | --- |
| Today's runtime, linked with `libc.so.6` | segmentation fault in one program, a hang in the other |
| The same, one worker | ran, by luck: our state lies where glibc keeps its thread's data |
| Today's `_start`, linked with `libc.a` | doesn't link (`_DYNAMIC`, `_init`) |
| State as a thread-local, workers by `pthread_create`, own `_start` | runs; C constructors in the program don't run, what `printf` buffered is lost at the end |
| **The same, started and ended by libc** | **everything works** |
| The same, static with `crt1.o` and `libc.a` | works too; `ld` warns that `dlopen` needs the build machine's glibc at run time |

The constructor matters: an archive of C++ or of a library that registers itself wouldn't be set up. That is why the start goes through libc although the loader has already initialized `libc.so.6`.

### Measured

| | |
| --- | --- |
| Four in-memory SQLite databases, 20,000 rows each: insert, select, a callback for 1,000 rows | C 53 ms (without the callback), Myla 58 ms |
| One call of an empty C function in a loop | C 0.9 ns, Myla 2.6 ns: a stub that aligns the stack stands between |
| Stack left when a worker calls C | 8,182 of 8,192 KiB |
| Stack used by an SQLite query with a recursive part, and by zlib's `compress` and `uncompress` of 1 MiB | 8 KiB and 7 KiB |
| `print("hi")`: start to end, best of 300 | static 0.18 ms, dynamic 0.79 ms |
| The same: size | static 18 KB, dynamic 23 KB with the test's C object |
| The SQLite program: size | dynamic 49 KB; static with SQLite and libc 2.6 MB |
| A 10 ms timer while four tasks sit in a C call of 300 ms | waits 300 ms on 4 workers, 14 ms on 8 |
| The thread-local on a thread C made itself | zero, so a callback can tell that it isn't on a worker |

Not tried: aarch64 (no C library for it on this machine), a DLL that isn't Windows' own, C compiled for wasm. Four workers weren't faster than one with SQLite; the machine was too busy to say why.

## 2. Declarations

An `extern` block stands at the top level of a module, like a `struct`. Its string is a library's name in the manifest (section 6). `"c"` is libc and is always there.

```myla fragment
extern "sqlite3" {
    type Db                                         // opaque: only pointers to it exist
    type Stmt

    fun sqlite3_open(path: str, out db: Ptr<Db>) -> int32
    fun sqlite3_step(stmt: Ptr<Stmt>) -> int32
    fun sqlite3_config(option: int32, ...) -> int32  // varargs
}

extern "c" {
    struct DivResult { quot: int32, rem: int32 }    // laid out as C lays it out
    fun div(a: int32, b: int32) -> DivResult
    fun open(path: str, flags: int32, ...) -> (int32, Errno)
    fun close_fd(fd: int32) -> int32 = "close"      // another name in Myla
}

const SQLITE_ROW: int32 = 100                       // a constant is an ordinary one
```

- **Functions** have no body. They are the module's own names: `pub fun` passes one on, without it the function is the module's. Most packages will keep them private and publish a wrapper.
- **Opaque types** (`type Db`) have no values, only `Ptr<Db>`. `Ptr<Db>` and `Ptr<Stmt>` are different types, so handles can't be mixed up.
- **Structs** in the block are ordinary Myla structs whose bytes are arranged by C's rules when they cross. The compiler's own layout doesn't change.
- **Constants** aren't part of the block: a `#define` has no address to link to. Write them as `const`, or let the tool of section 10 do it.
- `extern`, `out`, `inout` and `type` are words only here, so no program breaks.

**Alternatives.** An attribute for each function (`#extern("sqlite3")`) repeats the library's name 30 times, and opaque types need a form of their own anyway. A C header read by the compiler: section 10.

### Consent

As D782 has it, extended to `extern`: a package gives its reason, the program that depends on it allows it.

```toml
# the package
[package]
name = "sqlite"
raw = "calls the SQLite library"

# the program
[dependencies]
sqlite = { path = "../sqlite", raw = true }
```

```text
module error: package 'sqlite' declares C functions but doesn't ask for raw memory
help: raw = "<why>" under [package] in its myla.toml

manifest error: package 'sqlite' uses raw memory ("calls the SQLite library")
help: raw = true in this dependency allows it
```

A program needs the reason in its own manifest too. A single file has none: `myla build file.my --link sqlite3` is both the library and the consent. A dependency's dependency counts: the error names the chain, and the root allows it under `[dependencies]` by listing it. `myla check` says `ok (raw memory: sqlite)`.

## 3. What crosses

| In Myla | In C | |
| --- | --- | --- |
| `int8` … `uint64`, `float32`, `float64`, `bool` | `int8_t` … `uint64_t`, `float`, `double`, `_Bool` | as they are |
| `raw.CLong`, `raw.CULong`, `raw.CSize` | `long`, `unsigned long`, `size_t` | aliases that differ by target: `long` has 32 bits on Windows and wasm32 |
| `Ptr<T>` | `T *` | may be null: `p.is_null()`. No arithmetic and no reading through it (section 4) |
| `str` as a parameter | `const char *` | a copy with a NUL behind it, freed after the call; a literal needs no copy. A NUL inside is a runtime error, so a wrapper that takes a stranger's text checks first |
| `[T]` of numbers as a parameter | `const T *` | the list's own elements, no copy. C must not write to them |
| an extern struct | the struct by value | by each platform's rules |
| `out x: T` | `T *` | a place for C to write to, zeroed before; the value becomes a result |
| `inout x: T` | `T *` | the same, but it starts with the argument |
| `extern (A, B) -> R` | a function pointer | section 5 |
| `...` | varargs | numbers of 32 bits and more, `float64`, `Ptr`, `str` |

Not: lists of strings, maps, enums with values, closures, `any` objects, actors, generic functions. A C `enum` is an `int32`.

**Out parameters become results**, because Myla has no references. The results come in this order: C's own, then each `out` and `inout`, then `Errno`.

```myla fragment
let (rc, db) = sqlite3_open("todo.db")
```

**`errno` is part of the result.** A task can go on on another worker after an `await`, where `errno` is another one. So the call reads it at once, if the declaration asks for it: `-> (int32, Errno)`. `Errno` converts to std's `IoError`. On Windows `LastError` does the same with `GetLastError()`.

**C must not keep what it gets.** A `str` or a list lives as long as the call. For a function that keeps a pointer, use memory of your own (`raw.alloc`) and free it when C is done.

**Alternatives.** *Pointers to local variables* (`&db`): the first reference in the language, for this alone. *A `CStr` type* that the caller makes: honest about the copy, but every call of every wrapper gets longer. *`raw.errno()` after the call*: works today, breaks as soon as somebody puts an `await` between.

## 4. C's memory: std.raw

`std.raw` is D782's module. It holds the pieces that wrappers are made of.

| | |
| --- | --- |
| `raw.text(p) -> Option<str>`, `raw.bytes(p, n) -> [uint8]` | copies out of C's memory; None for null |
| `raw.alloc(n) -> Block`, `raw.at(p, n) -> Block` | memory with a length. `load32(i)`, `store32(i, v)`, copies, each checked against the length; `free()` |
| `raw.load(p) -> T`, `raw.store(p, v)` | an extern struct or a number, whole |
| `raw.fill(n, (p) => …)` | a new list of up to `n` elements that C writes into, without a copy; the lambda returns how many there are |
| `raw.own(p) -> Owned<T>` | a handle, see below |
| `raw.keep(v) -> Keep<T>`, `raw.take(p)`, `raw.put(p, v)` | a Myla value C may hold a pointer to: a callback's context |
| `raw.open(name) -> Result<Library, …>` | `dlopen` and `dlsym` |
| `raw.syscall(n, args)`, `raw.map_file(fd, n)` | D782's |

**Handles.** A Myla struct is copied freely, so two copies can hold one pointer. If one is closed, the other points into freed memory. std solved this for files with a table and a generation ([[Project/Decisions#d181]]). `raw.own` opens that table to packages:

```myla fragment
let db = raw.own(p)      // Owned<Db>, a number and a generation
db.ptr()                 // the pointer; after take(): runtime error: use of a closed handle
db.take()                // Some(pointer) the first time, None ever after: whoever gets it closes
```

**Handles and tasks.** A value passed to a task is copied, but a pointer's copy points to the same thing, and most C libraries don't lock. So the checker refuses a `Ptr`, `Block` or `Owned`, alone or inside a struct, where a value crosses into a task or a channel:

```text
type error: 'Database' holds C memory ('db: Owned<Db>') and can't be passed to a task
help: put it in an actor, or mark the struct with #shared("<why>") if the library allows calls from several threads
```

An actor may be made with a handle: one owner, one call at a time, which is the pattern to recommend. `#shared` is the package author's promise about the library.

**Alternatives.** *A warning instead of the error:* cheaper for existing patterns, but there are none yet, and this mistake shows only under load. *Freeing when the last copy goes:* Myla has no destructors, and one for C alone would run at a moment nobody sees.

## 5. Callbacks

C gets the address of a named function. It must be a plain top-level `fun` with types that cross. A lambda is refused if it captures something.

```myla fragment
extern "c" {
    fun qsort(base: Ptr<int32>, n: raw.CSize, size: raw.CSize, order: extern (Ptr<int32>, Ptr<int32>) -> int32)
}
```

- **Context.** C libraries hand a `void *` through. `raw.keep(v)` makes one from a Myla value; the callback takes it out with `raw.take(p)` and puts it back with `raw.put(p, v)`.
- **Stack and thread.** It runs on the stack of the call it came from. A thunk turns C's convention into Myla's; for whole numbers on x86-64 Linux the two agree, and the prototype's callback needed none. It allocates in the worker's heap as usual.
- **No `await`** in it: it isn't `async`, and C's frames can't be suspended.
- **A runtime error** in it ends the program, as everywhere (D97). C's frames are left as they are.
- **On a thread C made** (audio, some drivers) there is no worker state. The thunk sees the zero (section 1) and stops: `runtime error: C called 'on_audio' on a thread that isn't Myla's`. Step 10 gives such a thread a state of its own, which exported functions need anyway.
- **`longjmp`** and C++ exceptions across Myla's frames aren't supported.

A value of type `extern (…) -> R` that comes from C (`eglGetProcAddress`, `dlsym`) is called like a function value.

**Alternatives.** *Closures as callbacks:* code would have to be made at run time for libraries without a `void *`, in memory that is writable and executable. *A queue instead of a call on foreign threads:* safe, but useless for a callback that must fill a buffer before it returns; it can be written in a package later.

## 6. Linking

```toml
[native.sqlite3]
linux = "libsqlite3.so.0"             # a file name: no development package needed
windows = "sqlite3.dll"

[native.fast]
linux-x86_64 = "vendor/libfast.a"     # a path: a static archive in the package
```

Without an entry the name is the library's: `extern "z"` links `-lz`.

| Target | What changes |
| --- | --- |
| **x86-64 Linux** | The program gets a loader (`/lib64/ld-linux-x86-64.so.2`), its libraries and `libc.so.6`. GNU `ld` as today, no C compiler. A static archive is linked in, libc stays dynamic. Tried with `-l:libsqlite3.so.0 -l:libc.so.6`, which needs no `-dev` package |
| **aarch64 Linux** | The same with its loader. The thread-local's address takes two more instructions than today's register. Building on another machine needs that machine's libraries: `--sysroot <dir>` |
| **Windows** | Nothing about threads or the start: the runtime's state is in a slot Windows gave it. An import library is made from the names used, as for `kernel32.dll` today, so a `.dll` alone is enough. Static `.lib` files need the C runtime's start and wait |
| **wasm32** | The library's name is the import module: `extern "env"` functions come from the page or the host. This replaces the numbered table behind `__syscall`. A static archive compiled for WASI may follow |

**Starting and ending.** `_start` hands over to `__libc_start_main`. The normal end and `std.process.exit` call libc's `exit`, so buffered output is written. A runtime error ends the process at once, as today.

**dlopen** (`raw.open`) is for optional libraries and drivers. It makes the program dynamic too.

**A missing library** is said at build time with its name and the manifest's line; at run time the system's loader says it.

**Alternatives.**

- *Static with `libc.a` by default:* it works for SQLite, but a static glibc can't load drivers, warns about name lookup, and each program grows by the library. It is a later option for closed servers (`--static`), best with musl.
- *Our own loader for a static program:* turned down in [[Project/Proposals/Hardware-acceleration]].
- *`cc` as the linker driver:* finds every directory by itself, and makes a C compiler a requirement.
- *`%gs` for the workers' state:* works on x86-64 only. *Switching `%fs` around each call:* a mistake in a callback is fatal, and aarch64 has the same trouble.
- *Compiling C sources from the manifest:* a package that wants it can ship an archive. A build step that runs foreign code should be a decision of its own.

## 7. Calls that block

A plain call holds its worker until C returns, as `std.fs` does today. Other tasks go on if a worker is free; if all workers wait in C, timers and sockets wait too (300 ms in the measurement).

`async fun` in an `extern` block says that a function may take long. It is called with `await`, runs on a helper thread, and its task is parked meanwhile:

```myla fragment
extern "curl" {
    async fun curl_easy_perform(h: Ptr<Curl>) -> int32
}

let rc = await curl_easy_perform(h)
```

- Helper threads are made when needed, at most 64, and end after ten idle seconds. They run C, never Myla, but for callbacks, which need step 10's state for foreign threads.
- A list passed along is held by the task, so C reads it safely. A copy-on-write write elsewhere copies.
- `task.cancel` doesn't stop C. The task ends when C returns.
- A failure elsewhere waits at most a second for workers in C, as for blocked reads today.
- In a program without tasks the call is a plain one.

**Libraries that belong to one thread** (OpenGL, most toolkits, a few with thread-local contexts) need more: a task may change its worker at every `await`. Until step 12 they work in programs without tasks. Then `#pinned` on an actor keeps its methods on one thread, or on the main one.

**Alternatives.** *Every call on a helper thread:* some microseconds instead of nanoseconds. *A monitor that adds workers when one hangs* (Go's way): no declaration needed, but the pool's size, the order of tasks and the heaps' owners all become moving parts. *Only plain calls:* one slow library stops a server.

## 8. Being called from C

```myla fragment
#export
pub fun word_count(text: str) -> int64 { … }

#export("render_page")
pub fun render(source: str, width: int32) -> [uint8] { … }
```

`myla build --lib` writes `libpage.so`, `page.h` and nothing else needed. On Windows it is a `.dll`, on wasm a module whose exports are these functions.

```c
/* page.h, made by myla build --lib */
int64_t word_count(const char *text, size_t text_len);
page_bytes render_page(const char *source, size_t source_len, int32_t width);
void page_free(page_bytes b);
```

- **What can be exported** is what section 3 lets cross, and also `str` and `[T]` of numbers as results: a pointer and a length, which the caller gives back with `page_free`. A `Result`, an enum with values or a generic function is an error at `#export`: wrap it.
- **`#export`, not every `pub` function.** [[MYLA-505]] says `pub`. But `pub` functions use every type, and a library's C interface should be chosen, not found.
- **The start.** The first call sets the runtime up. It takes no signal handlers and doesn't touch the stack limit. Workers start if the library uses tasks. An exported `async fun` blocks its caller until it is done.
- **The end.** There is none: the memory stays until the process ends, and the library asks not to be unloaded. `dlclose` with running workers has no good answer.
- **Any thread of the host may call.** It gets a state on its first call and returns it when it ends.
- **A runtime error** prints its message and calls `abort()`. After it the library's data can't be trusted. `page_on_error(f)` lets the host write a log first.
- **Several Myla libraries** in one process each have their own runtime. All symbols but the exports are hidden. They share nothing.
- **The code** is nearly position independent already. `ld -shared` complained about the thread-local (it becomes a pointer, one load more) and about tables of addresses in `.rodata`, which move to a section the loader may write.

`myla build` of a file without an entry point builds a library if it has an `#export` ([[MYLA-505]]). Without one the error stays and gets a hint.

**Alternatives.** *A static archive:* needs the host's linker to take our sections and thread-local; possible later, for C and Rust hosts. *Explicit `page_start()` and `page_stop()`:* honest, but every host forgets one of them. *Errors as return codes:* the language has no way to go back from a runtime error.

## 9. The interpreter, and what stays safe

`myla run` builds, so it works. `myla interp`, the REPL and the playground can't call C:

```text
runtime error: 'sqlite3_open' is a C function and needs a built program (myla run, myla build)
```

The rest of such a program runs in the interpreter until it gets there. `myla test` builds the cases natively by itself when the package declares C functions, as if with `--native`.

| The checker still promises | It can't |
| --- | --- |
| Arguments have the declared types; handles of different kinds don't mix | that the declaration matches the library |
| A package without consent has no C and no raw memory | what C does with memory once it is called |
| `Block`s check their bounds; a closed `Owned` is an error, not a crash | that the length given to `raw.at` is true |
| No C memory crosses into a task unless `#shared` | that `#shared` is true |
| A list passed to C lives through the call | that C doesn't write to it or keep it |
| `out` values are initialized | that C wrote something: check the return code first |

One new warning, `unused_status`: the number a C function returns is ignored. `let _ = f()` or `#allow(unused_status)` silences it.

## 10. Declarations from a header

Not in the compiler. A tool, later: `myla bind sqlite3.h --only 'sqlite3_*'` prints an `extern` block and its constants, which you commit and edit. It asks `clang` for the header's syntax tree as JSON (0.15 s for `sqlite3.h`), and clang is needed for other targets anyway. What it can't know stays for you: which pointer is an `out`, which a string, how long a buffer is.

The forms of section 2 are enough for real headers. A count by the same way:

| Header | Functions | With pointers | With callbacks | Varargs | Structs by value |
| --- | --- | --- | --- | --- | --- |
| `sqlite3.h` | 291 | 262 | 44 | 8 | 0 |
| `zlib.h` | 81 | 72 | 1 | 1 | 0 |

The same tool with `--check` compares written declarations with the header: number and size of parameters. That finds the mistake that hurts most, and suits CI.

**Alternatives.** *Reading headers at each build* (Zig, Swift): no declarations to keep, but a C front end and the header's package on every machine that builds. *Never:* fine for zlib, tiring for OpenGL.

## 11. Three programs

### SQLite

The package's wrapper, then what its user writes. `Owned` comes with step 3; with step 1 alone the struct holds the `Ptr` itself.

```myla fragment
import std.raw as raw
from std.raw import Ptr, Owned

extern "sqlite3" {
    type Db
    type Stmt
    fun sqlite3_open(path: str, out db: Ptr<Db>) -> int32
    fun sqlite3_close(db: Ptr<Db>) -> int32
    fun sqlite3_errmsg(db: Ptr<Db>) -> Ptr<uint8>
    fun sqlite3_prepare_v2(db: Ptr<Db>, sql: str, len: int32, out stmt: Ptr<Stmt>, tail: Ptr<uint8>) -> int32
    fun sqlite3_bind_text(stmt: Ptr<Stmt>, i: int32, text: str, len: int32, keep: int64) -> int32
    fun sqlite3_step(stmt: Ptr<Stmt>) -> int32
    fun sqlite3_column_text(stmt: Ptr<Stmt>, i: int32) -> Ptr<uint8>
    fun sqlite3_finalize(stmt: Ptr<Stmt>) -> int32
}

const ROW: int32 = 100
const COPY_IT: int64 = -1        // SQLITE_TRANSIENT: our string is gone after the call

pub struct Database { priv db: Owned<Db> }

pub fun open(path: str) -> Result<Database, str> {
    let (rc, p) = sqlite3_open(path)
    let message = raw.text(sqlite3_errmsg(p)).unwrap_or("out of memory")
    if rc != 0 {
        let _ = sqlite3_close(p)
        return Err(message)
    }
    return Ok(Database { db: raw.own(p) })
}

impl Database {
    // The first column of each row.
    pub fun texts(self, sql: str, arg: str) -> Result<[str], str> {
        let db = self.db.ptr()
        let (rc, stmt) = sqlite3_prepare_v2(db, sql, -1, raw.null())
        if rc != 0 { return Err(raw.text(sqlite3_errmsg(db)).unwrap_or("?")) }
        defer { let _ = sqlite3_finalize(stmt) }
        if sqlite3_bind_text(stmt, 1, arg, -1, COPY_IT) != 0 { return Err("one argument expected") }
        var out: [str] = []
        while sqlite3_step(stmt) == ROW { out.push(raw.text(sqlite3_column_text(stmt, 0)).unwrap_or("")) }
        return Ok(out)
    }

    pub fun close(self) {
        match self.db.take() {
            Some(p) => { let _ = sqlite3_close(p) },
            None => {},
        }
    }
}
```

```myla fragment
let db = sqlite.open("todo.db")?
defer { db.close() }
for title in db.texts("select title from todo where owner = ?1", "Ada")? { print(title) }
```

### zlib

A size that goes in and out, and a list C writes into.

```myla fragment
extern "z" {
    fun compressBound(n: raw.CULong) -> raw.CULong
    fun compress(dest: Ptr<uint8>, inout dest_len: raw.CULong, source: [uint8], n: raw.CULong) -> int32
}

pub fun deflate(data: [uint8]) -> [uint8] {
    let n = data.len() as raw.CULong
    let room = compressBound(n)
    return raw.fill(room as int, (p) => {
        let (rc, used) = compress(p, room, data, n)
        assert(rc == 0, "compressBound's room is enough")
        return used as int
    })
}
```

### libcurl

Varargs, a callback with a context, and a call that waits.

```myla fragment
extern "curl" {
    type Curl
    fun curl_easy_init() -> Ptr<Curl>
    fun curl_easy_setopt(h: Ptr<Curl>, option: int32, ...) -> int32
    async fun curl_easy_perform(h: Ptr<Curl>) -> int32
    fun curl_easy_cleanup(h: Ptr<Curl>)
}

const URL: int32 = 10002
const WRITEDATA: int32 = 10001
const WRITEFUNCTION: int32 = 20011

fun on_data(data: Ptr<uint8>, size: raw.CSize, n: raw.CSize, body: Ptr<[uint8]>) -> raw.CSize {
    var all = raw.take(body)              // taken out, so that extending it copies nothing
    all.extend(raw.bytes(data, n as int))
    raw.put(body, all)
    return n
}

pub async fun fetch(url: str) -> Result<[uint8], int32> {
    let h = curl_easy_init()
    defer { curl_easy_cleanup(h) }
    let empty: [uint8] = []
    let body = raw.keep(empty)
    defer { body.free() }
    let _ = curl_easy_setopt(h, URL, url)                 // libcurl copies the string
    let _ = curl_easy_setopt(h, WRITEFUNCTION, on_data)
    let _ = curl_easy_setopt(h, WRITEDATA, body.ptr())
    let rc = await curl_easy_perform(h)
    return if rc == 0 { Ok(body.get()) } else { Err(rc) }
}
```

This one needs steps 4, 8 and 10: the callback runs on a helper thread. Until then, leave out `async` and `await`, and it works with steps 1 to 4.

## 12. The build plan

One lane each. Lines are compiler and library, then tests, estimated from similar work here (Windows' calls, the thread state, trait objects). No step needs a new seed as long as the compiler itself uses no `extern`.

| Step | Task | What | Lines | Alone useful |
| --- | --- | --- | --- | --- |
| 1 | [[MYLA-2610]] | `extern` blocks with numbers, `Ptr`, `str`, lists, `out`, `inout`, `Errno`, varargs; the consent and `[native]`; the dynamic link and libc's start and end; x86-64 Linux, programs without tasks (one with tasks is refused with a clear error); the least of `std.raw` (`Ptr`, `text`, `bytes`, `fill`) | 1,300 + 500 | **Yes:** SQLite and zlib |
| 2 | [[MYLA-2611]] | Tasks: the state as a thread-local, workers by `pthread_create`; [[MYLA-2037]] | 300 + 200 | Yes: servers with SQLite |
| 3 | [[MYLA-2612]] | The rest of `std.raw`: `Block`, `Owned`, `load` and `store`, `map_file`, `syscall`; handles and tasks (`#shared`) | 550 + 300 | Yes, also without C: devices, mapped files |
| 4 | [[MYLA-2613]] | Callbacks, function pointers, `Keep`, `dlopen` | 400 + 200 | Yes: OpenGL ES through EGL, without tasks |
| 5 | [[MYLA-2614]] | Structs: C's layout, by pointer and by value | 450 + 250 | Yes |
| 6 | [[MYLA-2615]] | aarch64 Linux: the calls, the thread-local, `--sysroot` | 400 + 150 | Yes |
| 7 | [[MYLA-2616]] | Windows: the calls, DLLs from the manifest, `LastError` | 350 + 200 | Yes |
| 8 | [[MYLA-2617]] | `async fun` in `extern` blocks, on helper threads | 400 + 250 | Yes |
| 9 | [[MYLA-2618]] | wasm32: imports of the page's functions | 250 + 150 | Yes |
| 10 | [[MYLA-2619]] | `#export` and `myla build --lib`: a shared library and its header on x86-64 Linux; states for foreign threads; [[MYLA-241]], [[MYLA-505]] | 800 + 400 | Yes: Myla from Python |
| 11 | [[MYLA-2620]] | `myla bind`: declarations from a header, `--check` | 500 + 200 | Yes |
| 12 | [[MYLA-2621]] | `#pinned` actors, for libraries that belong to one thread | 300 + 200 | Yes: GPU and toolkits with tasks |

2 and 3 can run side by side after 1; then 4 to 9 in any order, 10 after 2 and 4, 11 any time after 1. Exports on the other targets are tasks to file when 10 is done.

**The risks.**

- *Step 1's checker work* is the largest guess. `out` parameters change what a call returns, which touches inference and the language server.
- *Containers and older systems.* The prototype's program asked for `GLIBC_2.34`, because it was linked against 2.39. It won't start on a system from before 2021. Building on the oldest system you support is the usual answer.
- *musl* (Alpine) has another loader and wasn't tried.
- *Step 8's helper threads* must count for the check that finds a program in which every task waits, or a waiting call looks like a deadlock.

## 13. Proposed decisions

| | Proposal | Recommendation | Reason | Alternatives |
| --- | --- | --- | --- | --- |
| **D1013** | C functions are declared in `extern "library"` blocks, with opaque types and C structs beside them | **Yes** | one place for a library; no header, no C compiler | an attribute for each function; headers read by the compiler |
| **D1014** | `extern` and `std.raw` need D782's consent: a reason in the package, `raw = true` in the program; `--link` for a single file | **Yes** | one gate for everything that can break memory; seen by whoever adds the dependency | an `unsafe` block in the code; a flag of the build |
| **D1015** | `str` and lists cross for the time of the call; `out` and `inout` parameters and `errno` become results | **Yes** | no references in the language; right after an `await` too | pointers to variables; a `CStr` type; `raw.errno()` |
| **D1016** | C handles go through std's table of generations (`raw.own`) and don't cross into tasks, except into an actor or with `#shared("why")` | **Yes** | a copy of a closed handle is an error, not a crash; most libraries don't lock | a warning; nothing |
| **D1017** | A program with C starts and ends through libc, its workers are `pthread_create`'s, their state is a thread-local variable; other programs don't change | **Yes** | measured: the only variant in which everything worked, at no cost for a load | `%gs`; switching `%fs` at each call; C on the main thread only |
| **D1018** | Such programs are linked dynamically, with static archives inside if the manifest names them; no C is compiled | **Yes** | drivers and system libraries need it; `ld` is enough | static with `libc.a` or musl; `cc` as linker |
| **D1019** | A plain call holds its worker; `async fun` in an `extern` block runs on a helper thread; `#pinned` actors later | **Yes** | fast calls stay fast, and the declaration says which are slow | all calls on helpers; workers added when one hangs |
| **D1020** | Callbacks are named functions, on the thread that called C; on a foreign thread a runtime error until step 10 | **Yes** | no code made at run time; the check costs one comparison | closures; a queue |
| **D1021** | `#export` functions and `myla build --lib` make a shared library with a header; it starts by itself; a runtime error aborts | **Yes** | the C interface is chosen; no state after an error can be trusted | every `pub` function; explicit start and stop; a static archive first |
| **D1022** | The interpreter refuses C calls and `myla test` builds such packages natively; `myla bind` makes declarations later, never during a build | **Yes** | an interpreter with C needs a dynamic toolchain; a build shouldn't need headers | a C interface in the interpreter; headers at each build; no tool |

## Open questions

1. The name `Ptr`: short, but in every package's import. `raw.Ptr` alone would mark each use.
2. Should `raw = true` also be asked of a program for its own files, or is having a manifest enough?
3. A lock for the C libraries themselves: `myla.lock` can't pin what the system has installed.
