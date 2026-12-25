# std.data.yaml

Read and write YAML, the indented format many tools use for their configuration:

```yaml
name: web
port: 8080
hosts:
  - a.example
  - b.example
```

```myla
import std.data.yaml as yaml

fun main() {
    let text = "name: web\nport: 8080\nhosts:\n  - a.example\n  - b.example\n"
    let doc = yaml.parse(text).expect("valid YAML")
    print(yaml.field(doc, "port").and_then((v) => v.as_int()).unwrap_or(0))
    for host in yaml.field(doc, "hosts").and_then((v) => v.as_list()).unwrap_or([]) {
        print(host.as_str().unwrap_or("?"))
    }
}
// output:
// 8080
// a.example
// b.example
```

[TOC]

## Your own types

A struct with `#derive(Json)` can be read from YAML and written to it, by way of [[Language/Standard-library/Json]]:

```myla
import std.data.yaml as yaml
import std.data.json as json

#derive(Json)
struct Config {
    name: str,
    port: int,
    debug: Option<bool>,
}

fun main() {
    let doc = yaml.parse("name: web\nport: 8080\n").expect("valid YAML")
    let config = Config.from_json(yaml.to_json(doc))
    match config {
        Ok(c) => print(f"{c.name} on {c.port}")
        Err(e) => print(e)
    }
    let out = Config { name: "test", port: 81, debug: Some(true) }
    print(yaml.to_string(yaml.from_json(out.to_json())).trim_end())
}
// output:
// web on 8080
// name: test
// port: 81
// debug: true
```

| Function | Does |
| --- | --- |
| `to_json(v: Yaml) -> Json` | the same value as a `Json` |
| `from_json(j: Json) -> Yaml` | the other way round |

## Read values

`parse` gives a `Yaml`, an enum: `Null`, `Bool(b)`, `Int(n)`, `Float(x)`, `Str(s)`, `List(items)` and `Map(entries)`. The entries keep their order.

| Function or method | Gives |
| --- | --- |
| `parse(text: str) -> Result<Yaml, YamlError>` | the document; `Null` for an empty one |
| `field(v: Yaml, key: str) -> Option<Yaml>` | the entry of a map, `None` if it is missing |
| `as_str()`, `as_int()`, `as_float()`, `as_bool()` | the value as an `Option` of `str`, `int64`, `float64`, `bool` |
| `as_list()`, `as_map()` | the items; the entries as `(str, Yaml)` pairs |
| `resolve(text: str) -> Yaml` | what a text without quotes means: `resolve("8080")` is `Int(8080)` |

Text without quotes is a number, `true`, `false` or `null` (also `~`, or nothing at all) if it looks like one. Everything else is a string:

| Written | Is |
| --- | --- |
| `42`, `-7`, `0xFF`, `0o17` | an `Int` |
| `1.5`, `1e3`, `.inf`, `.nan` | a `Float` |
| `true`, `False`, `TRUE` | a `Bool` |
| `yes`, `no`, `on`, `off` | a `Str` |
| `"42"`, `'true'` | a `Str` |

## Write

```myla
import std.data.yaml as yaml
from std.data.yaml import Yaml

fun main() {
    let doc = Yaml.Map([
        ("answer", Yaml.Str("no")),
        ("tags", Yaml.List([Yaml.Str("blue"), Yaml.Str("1.0"), Yaml.Int(1)])),
    ])
    print(yaml.to_string(doc).trim_end())
}
// output:
// answer: "no"
// tags:
//   - blue
//   - "1.0"
//   - 1
```

`to_string(v: Yaml) -> str` gives a text that `parse` reads back as the same value. Strings get quotes where YAML, or an older YAML program, would take them for something else.

## What is read

- Maps and lists by indentation, and in the short form `{a: 1}` and `[1, 2]`.
- Strings without quotes, in `'…'`, and in `"…"` with escapes such as `\n`.
- Text over several lines, `|` (keeps line breaks) and `>` (joins lines), with `-` or `+` for the line breaks at the end.
- Comments with `#`, and `---` at the start.

Left out, each with an error that says so: anchors and aliases (`&a`, `*a`), tags (`!x`), directives (`%YAML`), keys with `?`, a list or map as a key, and several documents in one file.

## Errors

A `YamlError` has a `kind`, a `line` and a `col`, both counted from 1. Printing it shows them: `1:7: anchors ('&') are not supported`. `message()` gives only the words.

| Kind (`YamlErrorKind`) | Cause |
| --- | --- |
| `Indentation`, `Tab` | a line starts too far left or right; a tab where spaces must be |
| `MissingColon` | a line of a map without `key: value` |
| `InlineCollection` | a map or list that must start on its own line, `a: b: c` |
| `DuplicateKey` | a key twice in a map |
| `UnclosedQuote`, `UnclosedFlow`, `MissingComma` | a missing `"`, `]` or `}`, or `,` |
| `InvalidEscape`, `BlockScalarHeader`, `MultilineKey`, `Unexpected` | something wrong in a string, behind `\|` or `>`, in a key, or elsewhere |
| `Anchor`, `Alias`, `Tag`, `Directive`, `ExplicitKey`, `ComplexKey`, `MultipleDocuments` | a part of YAML that is left out |
| `TooDeep`, `OutOfRange` | more than 100 levels; a hexadecimal or octal number that is too large |

## Pitfalls

- **`yes`, `no`, `on` and `off` are text**, not `true` and `false`.
- **Tabs can't indent.** Use spaces.
- **`version: 1.10`** is the number 1.1. Write `"1.10"` in quotes when it is text.
- **A `: ` or ` #` inside a text** needs quotes: `title: "Part 1: Start"`.
- **Comments are lost** when you read a file and write it again.

## See also

[[Language/Standard-library/Json]], [[Language/Standard-library/Toml]].
