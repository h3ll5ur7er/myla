# std.glob

Find files by a pattern such as `*.txt` or `src/**/*.my`, walk through a folder and all folders below it, or test whether a path fits a pattern.

```myla
import std.glob as glob
import std.fs as fs
from std.fs import IoError

fun work() -> Result<(), IoError> {
    fs.make_dir_all("photos/2026/summer")?
    fs.write_to_file("photos/me.jpg", "")?
    fs.write_to_file("photos/2026/summer/sea.jpg", "")?
    fs.write_to_file("photos/2026/list.txt", "")?
    for path in glob.glob("photos/**/*.jpg")? { print(path) }
    return Ok(())
}

fun main() {
    if let Err(e) = work() { print(e) }
}
// output:
// photos/2026/summer/sea.jpg
// photos/me.jpg
```

[TOC]

## Patterns

| Pattern | Fits |
| --- | --- |
| `*` | any characters within one name, or none |
| `?` | exactly one character |
| `[abc]`, `[a-z]` | one of these characters |
| `[!abc]`, `[^abc]` | one character other than these |
| `**` as a whole part | any number of folders, or none: `a/**/z` fits `a/z` and `a/b/c/z` |
| `\*` | a real `*`; the same for other special characters |

A name that starts with a dot is hidden. Only a pattern with that dot finds it: `.*`, not `*`.

## Find files

| Function | Gives |
| --- | --- |
| `glob(pattern: str) -> Result<[str], IoError>` | all paths that fit, from the current folder, sorted folder by folder |
| `glob_in(dir: str, pattern: str) -> Result<[str], IoError>` | the same from the folder `dir`; the paths are relative to it |
| `walk(dir: str) -> Result<[str], IoError>` | everything below a folder, hidden files too, each folder before its content |
| `walk_with(dir: str, follow_links: bool) -> Result<[str], IoError>` | the same; with `true` it also goes into folders behind symbolic links |

If nothing fits, or the folder doesn't exist, `glob` gives an empty list. `walk` gives an error for a folder that isn't there.

`**` and `walk` list a symbolic link to a folder but don't go into it.

## Test a path

`matches` compares only the text; the file needn't exist:

```myla
import std.glob as glob

fun main() {
    print(glob.matches("*.my", "main.my"))
    print(glob.matches("*.my", "src/main.my"))
    let tests = glob.compile("tests/**/test_*.my")
    for path in ["tests/test_a.my", "tests/unit/test_b.my", "tests/unit/b.my"] {
        print(f"{path}: {tests.matches(path)}")
    }
}
// output:
// true
// false
// tests/test_a.my: true
// tests/unit/test_b.my: true
// tests/unit/b.my: false
```

| Function or method | Gives |
| --- | --- |
| `matches(pattern: str, path: str) -> bool` | whether the path fits |
| `compile(pattern: str) -> Pattern` | a pattern to use many times |
| `matches(path: str) -> bool` on a `Pattern` | the same, faster |

An absolute path fits only an absolute pattern.

## Pitfalls

- **`*` doesn't cross folders.** `*.my` finds files in one folder only; for all below, write `**/*.my`.
- **Hidden files** (`.name`) are skipped unless the pattern has the dot.
- **On Windows** write patterns with `/`: a `\` makes the next character literal.
- **`{a,b}`** has no special meaning: use two patterns.

## See also

[[Language/Standard-library/Fs]], [[Language/Standard-library/Path]], [[Language/Standard-library/Regex]].
