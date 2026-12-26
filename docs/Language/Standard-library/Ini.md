# std.data.ini

Read and write INI files, the simple configuration format with `[sections]` and `key = value` lines.

```myla
import std.data.ini as ini

fun main() {
    let text = "name = demo\n\n[server]\nhost = example.org\nport = 8080\n"
    match ini.parse(text) {
        Ok(doc) => {
            print(doc.get("", "name").unwrap_or("?"))
            print(doc.get("server", "port").unwrap_or("80"))
            print(doc.get("server", "user").unwrap_or("nobody"))
        }
        Err(e) => print(e)
    }
}
// output:
// demo
// 8080
// nobody
```

[TOC]

## Read

| Function or method | Gives |
| --- | --- |
| `parse(text: str) -> Result<Ini, IniError>` | the document |
| `get(section: str, key: str) -> Option<str>` | a value; the section `""` holds the keys before the first `[section]` |
| `sections() -> [str]` | the names of the sections, in order, without `""` |
| `keys(section: str) -> [str]` | the keys of a section, in order; an empty list if there is no such section |

How a file is read:

- `key = value` and `key: value` mean the same. The line is split at the first `=` or `:`, and spaces around both parts are dropped.
- A line that starts with `;` or `#` is a comment. Empty lines are skipped.
- A value is taken as it stands. Quotes stay, and there are no escapes.
- Capitals count: `Port` and `port` are different keys.
- A section that comes twice is one section. For a key that comes twice, the last value counts.

## Change and write

```myla
import std.data.ini as ini

fun main() {
    var doc = ini.new()
    doc.set("", "name", "demo")
    doc.set("server", "port", "9090")
    print(ini.write(doc).trim_end())
}
// output:
// name = demo
//
// [server]
// port = 9090
```

| Function or method | Does |
| --- | --- |
| `new() -> Ini` | an empty document |
| `set(section: str, key: str, value: str)` | sets a value; adds the section and the key if they are new |
| `write(doc: Ini) -> str` | the text of the document |

`set` doesn't check names and values. A line break inside a value, or a key with a `=`, gives a file that is read differently.

## Errors

An `IniError` has a `kind` and a `line`, counted from 1. Printing it shows both: `3: a line without '=' or ':'`. `message()` gives only the words.

| Kind (`IniErrorKind`) | Cause |
| --- | --- |
| `BadSection` | a `[` without its `]`, or no name between them |
| `NoSeparator` | a line without `=` or `:` |
| `EmptyKey` | nothing before the `=` |

## Pitfalls

- **All values are text.** Turn them into numbers with [[Language/Standard-library/Num]].
- **A comment after a value is part of the value**: `color = red ; nice` gives `red ; nice`.
- **Comments are lost** when you read a file and write it again.

## See also

[[Language/Standard-library/Toml]], which also knows numbers, lists and your own types.
