# std.fs

Files and folders: read and write them, list, create, move and delete. Most programs need only the first table. For big files, open a `File` and work through it in pieces.

```myla
import std.fs as fs
from std.fs import IoError

fun work() -> Result<(), IoError> {
    fs.make_dir_all("notes/old")?
    fs.write_to_file("notes/today.txt", "milk\nbread\n")?
    let text = fs.read_to_string("notes/today.txt")?
    print(text.lines().len())
    for name in fs.list_dir("notes")? { print(name) }
    fs.remove_dir_all("notes")?
    return Ok(())
}

fun main() {
    if let Err(e) = work() { print(f"failed: {e}") }
    print(fs.read_to_string("missing.txt") == Err(IoError.NotFound))
}
// output:
// 2
// old
// today.txt
// true
```

Paths are relative to the folder the program was started in. Nearly every function gives a `Result` with an [`IoError`](#errors).

[TOC]

## Whole files

| Function | Does |
| --- | --- |
| `read_to_string(path: str) -> Result<str, IoError>` | gives the content as text |
| `write_to_file(path: str, contents: str) -> Result<(), IoError>` | creates the file or replaces its content |
| `read_bytes(path: str) -> Result<[uint8], IoError>`, `write_bytes(path: str, b: [uint8]) -> Result<(), IoError>` | the same for data that isn't text |

## Folders

| Function | Does |
| --- | --- |
| `list_dir(path: str) -> Result<[str], IoError>` | the names in the folder, sorted; names only, not paths |
| `make_dir(path: str) -> Result<(), IoError>` | creates one folder; its parent must exist |
| `make_dir_all(path: str) -> Result<(), IoError>` | creates it with all parents; fine if it is there |
| `remove_dir(path: str) -> Result<(), IoError>` | deletes an empty folder |
| `remove_dir_all(path: str) -> Result<(), IoError>` | deletes it **with everything in it** |
| `current_dir() -> Result<str, IoError>` | the folder the program runs in |

To find files by a pattern such as `*.txt`, see [[Language/Standard-library/Glob]].

## Asking, moving, deleting

| Function | Does |
| --- | --- |
| `exists(path: str) -> bool`, `is_file(path: str) -> bool`, `is_dir(path: str) -> bool` | what the path names |
| `remove_file(path: str) -> Result<(), IoError>` | deletes a file |
| `rename(from_path: str, to: str) -> Result<(), IoError>` | renames or moves on the same disk; replaces a file at `to` |
| `metadata(path: str) -> Result<Metadata, IoError>` | size, kind, permissions, time of the last change |

A `Metadata` has `size` in bytes, `kind`, `permissions`, `modified_ns` (nanoseconds since 1970; `time.from_unix_ns(m.modified_ns)` makes a date), and the methods `is_file()`, `is_dir()` and `is_symlink()`. The kinds (`FileKind`) are `File`, `Dir`, `Symlink`, `CharDevice`, `BlockDevice`, `Fifo`, `Socket` and `Other`.

### Symbolic links

| Function | Does |
| --- | --- |
| `is_symlink(path: str) -> bool` | whether the path is a link itself |
| `symlink_metadata(path: str) -> Result<Metadata, IoError>` | about the link, not what it leads to |
| `read_link(path: str) -> Result<str, IoError>` | the path written in the link |
| `canonical(path: str) -> Result<str, IoError>` | the absolute path without links, `.` and `..` |

The other functions follow links; the `remove_…` functions delete the link itself.

## Files

An open `File` is read or written piece by piece. Close it when you are done; `defer` is the safe way:

```myla
import std.fs as fs
from std.fs import IoError
from std.io import buffered, buffered_writer

fun work(path: str) -> Result<int, IoError> {
    let out = fs.create(path)?
    var w = buffered_writer(out)
    for i in 1..4 { w.write_str(f"line {i}\n")? }
    var done = w.into_inner()?
    done.close()?

    var f = fs.open(path)?
    defer { let _ = f.close() }
    var lines = buffered(f)
    var n = 0
    while let Some(line) = lines.read_line()? {
        if line.ends_with("2") { print(line) }
        n += 1
    }
    return Ok(n)
}

fun main() {
    print(work("log.txt").unwrap_or(-1))
}
// output:
// line 2
// 3
```

| Function | Opens |
| --- | --- |
| `open(path: str)` | an existing file for reading |
| `create(path: str)` | a new or emptied file for writing |
| `open_append(path: str)` | a file to write at its end, created if needed |
| `options()` | in any other way: `fs.options().read(true).write(true).create(true).open(path)` |

The choices of `options()` (an `OpenOptions`): `read`, `write`, `append`, `truncate` (empty it), `create`, `create_new` (fail if it is there), each with `true` or `false`; `mode(perms)`, the permissions of a new file; `nonblocking` and `no_follow` (refuse a symbolic link).

| Method of `File` | Does |
| --- | --- |
| `read(n: int) -> Result<[uint8], IoError>` | up to `n` bytes; `[]` at the end |
| `write(b: [uint8]) -> Result<int, IoError>` | writes all the bytes |
| `seek(pos: SeekFrom) -> Result<int64, IoError>` | moves to `SeekFrom.Start(k)`, `Current(k)` or `End(k)` (from `std.io`) |
| `len() -> Result<int64, IoError>`, `metadata()` | the size; all about it |
| `flush()` | nothing to do for a file |
| `close() -> Result<(), IoError>` | closes it, for all copies of the value |
| `descriptor() -> int32` | its number, for the low-level functions |

A `File` handles bytes. For text, wrap it: `buffered(f)` reads lines, `buffered_writer(f)` writes strings ([[Language/Standard-library/Io]]).

## The user's folders

| Function | Gives |
| --- | --- |
| `config_dir() -> Option<str>` | the folder for the settings of the user's programs |
| `cache_dir() -> Option<str>` | the folder for what a program can make again, such as downloads |

Make a folder of your program's own in it:

```myla
import std.fs as fs
import std.path as path

fun settings_file() -> str {
    return match fs.config_dir() {
        Some(dir) => path.join(path.join(dir, "my_program"), "settings.json")
        None => "settings.json"
    }
}

fun main() {
    print(path.file_name(settings_file()).unwrap_or(""))
}
// output:
// settings.json
```

| System | `config_dir` | `cache_dir` |
| --- | --- | --- |
| Linux | `$XDG_CONFIG_HOME`, else `~/.config` | `$XDG_CACHE_HOME`, else `~/.cache` |
| Windows | `%APPDATA%` | `%LOCALAPPDATA%` |
| WebAssembly | `None` | `None` |

The folder may not exist yet: `make_dir_all` makes it. The answer is `None` when the environment names no folder.

## Temporary files and folders

| Function | Gives |
| --- | --- |
| `make_temp_dir() -> Result<str, IoError>` | the path of a new, empty folder |
| `make_temp_file() -> Result<(str, File), IoError>` | the path and the open file |
| `make_temp_dir_in(dir: str, prefix: str)`, `make_temp_file_in(dir: str, prefix: str)` | the same in a folder of your choice |
| `temp_root() -> str` | the system's folder for temporary files |

Nobody deletes them for you, so do it with `defer`. In tests, use `test.temp_dir()`, which cleans up.

```myla
import std.fs as fs
import std.path as path
from std.fs import IoError

fun work() -> Result<int, IoError> {
    let dir = fs.make_temp_dir()?
    defer { let _ = fs.remove_dir_all(dir) }
    fs.write_to_file(path.join(dir, "draft.txt"), "just for a moment")?
    return Ok(fs.list_dir(dir)?.len())
}

fun main() {
    print(work().unwrap_or(-1))
}
// output:
// 1
```

## Errors

`IoError` says what went wrong, the same on every system. Compare it (`e == IoError.NotFound`), `match` it, or print it: `f"{e}"` is `not found (NotFound)`.

| Error | Usual cause |
| --- | --- |
| `NotFound` | the file, or a folder on the way, isn't there |
| `PermissionDenied` | you may not |
| `AlreadyExists` | `make_dir` or `create_new` on something that is there |
| `IsADirectory`, `NotADirectory` | a folder where a file is expected, or the other way round |
| `NotEmpty` | `remove_dir` on a folder with content |
| `InvalidInput` | a path that can't exist |
| `Unsupported` | the target can't do it |
| `Other(code)` | anything else; `Other(9)` is a file that was closed already |

The other causes belong to the network and to processes; all are on [[Language/Standard-library/Ioerror]], with `from_errno` and `io_error_name`.

## On Windows

Paths may use `\` or `/`. Permissions know only "read-only", and `mode` has no effect. A file that another program has open can be deleted. Links work where Windows allows creating them.

## Pitfalls

- **`not found` for a file that is there**: the program runs in another folder. Print `fs.current_dir()`.
- **`write_to_file` replaces the content.** To add, use `open_append`.
- **`list_dir` gives names.** Join them with the folder: `path.join(dir, name)`.
- **A buffered writer needs `flush()` or `into_inner()`**, or the last lines are lost.
- **A forgotten `close()`** keeps the file open until the program ends.
- **`exists` and then `create`**: another program may come in between. `create_new(true)` checks and creates in one step.

## See also

[[Language/Standard-library/Path]], [[Language/Standard-library/Io]], [[Language/Standard-library/Glob]], the lesson [[Tutorial/Files-and-the-command-line]].
