# std.data.toml

TOML is a format for configuration files that people edit by hand:

```toml
name = "demo"
port = 8080

[limits]
users = 100
```

With `#derive(Toml)`, such a file becomes a struct of yours in one step:

```myla
import std.data.toml as toml

#derive(Toml)
struct Limits {
    users: int,
}

#derive(Toml)
struct Config {
    name: str,
    port: uint16,
    limits: Limits,
}

fun main() {
    let text = "name = \"demo\"\nport = 8080\n\n[limits]\nusers = 100\n"
    match toml.decode<Config>(text) {
        Ok(c) => print(f"{c.name} on {c.port}, {c.limits.users} users")
        Err(e) => print(e)
    }
}
// output:
// demo on 8080, 100 users
```

To read it from a file, use `fs.read_to_string` ([[Language/Standard-library/Fs]]). All of TOML 1.0 can be read.

[TOC]

## Your own types

Write `#derive(Toml)` above a struct or an enum, then:

| Function | Does |
| --- | --- |
| `decode<T: FromToml>(text: str) -> Result<T, TomlError>` | text to a value; `T` is your type |
| `encode<T: ToToml>(v: T) -> Result<str, TomlError>` | a value to text |

```myla
import std.data.toml as toml

#derive(Toml)
struct Server {
    host: str,
    port: uint16,
    backup: Option<str>,
}

#derive(Toml)
struct Config {
    title: str,
    servers: [Server],
}

fun main() {
    let config = Config { title: "shop", servers: [Server { host: "a.example", port: 80, backup: None }] }
    print(toml.encode(config).unwrap_or(""))

    let wrong = "title = \"t\"\n\n[[servers]]\nhost = \"x\"\nport = 70000\n"
    if let Err(e) = toml.decode<Config>(wrong) { print(e) }
}
// output:
// title = "shop"
//
// [[servers]]
// host = "a.example"
// port = 80
//
// $.servers[0].port: 70000 is out of range for uint16
```

| Myla | TOML |
| --- | --- |
| a struct | a table; each field under its name |
| `int`, `uint8`, … | an integer; too large for the type is an error |
| `float64`, `float32` | a float; an integer is read too |
| `bool`, `str`, `char` | `true` or `false`, a string, a string of one character |
| `[T]` | an array, or `[[name]]` sections when `T` is a struct |
| `[str: V]` | a table |
| `Option<T>` as a field | the value, or nothing when it is `None` |
| `TomlDateTime`, `TomlDate`, `TomlTime` | a date and time, a date, a time |
| `Toml` | any value |
| an enum variant without a value | its name, `mode = "Off"` |
| an enum variant with a value | a table with its name, `mode = { Every = 15 }`; several values are an array, `{ Window = [9, 17] }` |

- A field that isn't an `Option` must be there. Entries your struct doesn't have are ignored.
- `Option` works only as a field, because TOML has no `null`. A `[Option<int>]` can't be derived.
- Tuples, and maps with keys other than `str`, have no TOML form. Use a struct.
- A type can have both formats: `#derive(Json, Toml)`. Generic types work.

### Your own form

To write a type in another way, implement `ToToml` and `FromToml`:

```myla
import std.data.toml as toml
import std.num as num
from std.data.toml import Toml, TomlError, ToToml, FromToml

struct Percent { value: int64 }

impl ToToml for Percent {
    fun to_toml(self) -> Toml { return Toml.Str(f"{self.value}%") }
}

impl FromToml for Percent {
    fun from_toml(t: Toml) -> Result<Percent, TomlError> {
        let text = str.from_toml(t)?
        match text.strip_suffix("%").and_then((n) => num.parse_int(n)) {
            Some(n) => { return Ok(Percent { value: n }) }
            None => { return Err(toml.wrong_type("a percentage", t)) }
        }
    }
}

#derive(Toml)
struct Settings { zoom: Percent }

fun main() {
    print(toml.encode(Settings { zoom: Percent { value: 150 } }).unwrap_or(""))
    if let Err(e) = toml.decode<Settings>("zoom = \"big\"") { print(e) }
}
// output:
// zoom = "150%"
//
// $.zoom: expected a percentage, found a string
```

| Helper | Gives |
| --- | --- |
| `wrong_type(expected: str, found: Toml) -> TomlError` | an error for a value of the wrong kind |
| `members(t: Toml, name: str) -> Result<[(str, Toml)], TomlError>` | the entries of a table, or an error that names your type |
| `member<T: FromToml>(fields: [(str, Toml)], name: str) -> Result<T, TomlError>` | one entry as a `T`; an error when it is missing |
| `optional_member<T: FromToml>(fields: [(str, Toml)], name: str) -> Result<Option<T>, TomlError>` | the same, `None` when it is missing |

## Values of unknown shape

`parse` gives a `Toml`, an enum: `Str(s)`, `Int(n)`, `Float(x)`, `Bool(b)`, `DateTime(d)`, `Date(d)`, `Time(t)`, `Array(items)` and `Table(entries)`. The document itself is a `Table`; its entries keep their order.

```myla
import std.data.toml as toml
from std.data.toml import Toml

fun main() {
    let text = "[server]\nports = [80, 443]\n\n[[user]]\nname = \"Ada\"\n\n[[user]]\nname = \"Bob\"\n"
    let doc = toml.parse(text).expect("valid TOML")
    if let Some(server) = toml.field(doc, "server") {
        if let Some(Toml.Array(ports)) = toml.field(server, "ports") { print(ports.len()) }
    }
    if let Some(Toml.Array(users)) = toml.field(doc, "user") {
        for u in users {
            if let Some(Toml.Str(name)) = toml.field(u, "name") { print(name) }
        }
    }
    if let Err(e) = toml.parse("a = 1\na = 2\n") { print(e) }
}
// output:
// 2
// Ada
// Bob
// 2:1: 'a' is defined twice
```

| Function | Gives |
| --- | --- |
| `parse(text: str) -> Result<Toml, TomlError>` | the document |
| `field(t: Toml, key: str) -> Option<Toml>` | an entry of a table; `None` if it is missing or `t` is no table |
| `to_string(doc: Toml) -> str` | the text of a document; reading it again gives an equal value |
| `inline_string(v: Toml) -> str` | one value on one line, as it stands behind the `=` |

Comments and spacing are not kept when you read a file and write it again.

### Dates and times

| Type | Fields | In the file |
| --- | --- | --- |
| `TomlDate` | `year`, `month`, `day` | `1979-05-27` |
| `TomlTime` | `hour`, `minute`, `second`, `nanosecond` | `07:32:00.5` |
| `TomlDateTime` | `date`, `time`, `offset` | `1979-05-27T07:32:00-08:00` |

`offset` is the distance from UTC in minutes: `Some(0)` for `Z`, `Some(-480)` for `-08:00`, `None` when the file gives no zone.

## Errors

Printing a `TomlError` shows where the problem is: line and column for text that isn't TOML, or the path of a value that doesn't fit your type. Its parts are `kind`, `msg` (also `message()`), `line`, `col` and `path`.

The kinds (`TomlErrorKind`) are `Syntax`, `MissingField`, `WrongType`, `OutOfRange` and `UnknownVariant`.

A program that checks a file itself can point at the right place too:

```myla
import std.data.toml as toml

fun main() {
    let doc = toml.parse_doc("[server]\nport = 99999\n").expect("valid TOML")
    if let Some(at) = toml.value_pos(doc, ["server", "port"]) {
        print(f"{at.line}:{at.col}: this port doesn't exist")
    }
}
// output:
// 2:8: this port doesn't exist
```

| Function | Gives |
| --- | --- |
| `parse_doc(text: str) -> Result<TomlDoc, TomlError>` | the document as `root`, with its places |
| `key_pos(d: TomlDoc, path: [str]) -> Option<TomlPos>`, `value_pos(d: TomlDoc, path: [str]) -> Option<TomlPos>` | where the key, or the value, at this path is |

A `TomlPos` has `line`, `col`, and `end_line`, `end_col` just behind it.

## TOML in short

```toml
title = "text"            # a comment
path = 'C:\no\escapes'    # single quotes: taken as it is
long = """
several lines"""
count = 1_000
hex = 0xFF
ratio = 0.5
list = [1, 2, 3]
point = { x = 1, y = 2 }
site.name = "demo"        # the entry `name` in the table `site`

[server]                  # a table
port = 80

[server.limits]           # a table inside it
users = 10

[[user]]                  # one more item in the list `user`
name = "Ada"
```

- A key may occur once, and a `[table]` header once.
- Integers have 64 bits; larger ones are an error.
- Tables and arrays can be nested up to 100 levels.

## Pitfalls

- **Text needs quotes**: `name = demo` is an error.
- **Keys after a `[table]` header belong to that table.** Put the top-level ones first.
- **`null` doesn't exist** in TOML. An `Option` field that is `None` is left out.
- **A document is a table.** `toml.encode` of a list or a number gives `$: expected a table for a TOML document, found …`.
- **Dates have a type of their own**; they aren't strings.
- **`std.data.toml isn't imported`**: `#derive(Toml)` needs `import std.data.toml as toml` in the same file.

## See also

[[Language/Standard-library/Json]], [[Language/Standard-library/Ini]], [[Language/Methods-and-traits#derived-traits]].
