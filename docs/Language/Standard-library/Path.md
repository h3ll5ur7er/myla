# std.path

Build and take apart file paths, such as `src/lib/main.my`. The functions work on the text of the path only; they never look whether the file exists. For that see [[Language/Standard-library/Fs]].

```myla
import std.path as path

fun main() {
    let p = path.join("photos", "summer/sea.jpg")
    print(p)
    print(path.file_name(p).unwrap_or(""))
    print(path.stem(p).unwrap_or(""))
    print(path.extension(p).unwrap_or(""))
    print(path.parent(p).unwrap_or(""))
    print(path.with_extension(p, "png"))
}
// output:
// photos/summer/sea.jpg
// sea.jpg
// sea
// jpg
// photos/summer
// photos/summer/sea.png
```

[TOC]

## Joining and splitting

| Function | Gives |
| --- | --- |
| `join(a: str, b: str) -> str` | `b` below `a`; an absolute `b` replaces `a` |
| `join_all(parts: [str]) -> str` | all parts joined |
| `parent(p: str) -> Option<str>` | the folder: `a/b` gives `a`, `a` gives `""`; `None` for the root |
| `file_name(p: str) -> Option<str>` | the last part |
| `components(p: str) -> [str]` | all parts; an absolute path begins with `/` |
| `is_absolute(p: str) -> bool` | whether it starts at the root |
| `anchor(p: str) -> str` | the root part: `/`, on Windows `C:\`; `""` for a relative path |

## Extensions

| Function | Gives |
| --- | --- |
| `extension(p: str) -> Option<str>` | what follows the last dot: `b.tar.gz` gives `gz`; `.bashrc` has none |
| `stem(p: str) -> Option<str>` | the file name without it |
| `with_extension(p: str, ext: str) -> str` | the path with another extension; `""` removes it |

## Resolving `.` and `..`

| Function | Gives |
| --- | --- |
| `normalize(p: str) -> str` | `a/./b/../c` becomes `a/c` |
| `relative(from_dir: str, to: str) -> Option<str>` | the way from one folder to a path: `relative("a/b", "a/c")` is `../c` |

`normalize` doesn't know links: if `a` is a symbolic link, `a/..` may lead elsewhere. `fs.canonical(p)` asks the system. `relative` gives `None` when the answer depends on the current folder.

## On Windows

There, `\` separates parts as `/` does, and a path can begin with a drive (`C:`) or a network share (`\\server\share`).

- What this module writes has `/`, which Windows accepts.
- `C:\a` is absolute; `\a` and `C:a` are not.
- `join("C:\\x", "\\y")` stays on the drive: `C:\y`. Another drive replaces everything.
- `relative` gives `None` between two drives.

To work with Windows paths on another system, `import std.path_windows`, which has the same functions.

## Pitfalls

- **`"a" + "/" + "b"`** gives double slashes when a part ends in one. Use `join`.
- **`join("data", "/etc")` is `/etc`.** Check names that come from users.
- **`extension` has no dot**: compare with `"jpg"`, not `".jpg"`.

## See also

[[Language/Standard-library/Fs]], [[Language/Standard-library/Glob]], the lesson [[Tutorial/Files-and-the-command-line]].
