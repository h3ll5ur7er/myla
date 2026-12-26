# std.data.json

JSON is a text format for data that nearly every language and web service understands. This module turns your structs into JSON and back, and reads JSON whose shape you don't know beforehand.

```myla
import std.data.json as json

#derive(Json)
struct Player {
    name: str,
    scores: [int],
    team: Option<str>,
}

fun main() {
    let text = json.encode(Player { name: "Ann", scores: [3, 9], team: None })
    print(text)
    match json.decode<Player>("{\"name\": \"Bob\", \"scores\": [], \"team\": \"red\"}") {
        Ok(p) => print(p.team.unwrap_or("no team"))
        Err(e) => print(f"{e}")
    }
    match json.decode<Player>("{\"name\": \"Cem\"}") {
        Ok(p) => print(p.name)
        Err(e) => print(f"{e}")
    }
}
// output:
// {"name":"Ann","scores":[3,9]}
// red
// $.scores: missing field
```

[TOC]

## Typed values

Put `#derive(Json)` above a struct or enum, and import the module.

| Function | Does |
| --- | --- |
| `encode(v) -> str` | the value as JSON |
| `decode<T>(text: str) -> Result<T, JsonError>` | a `T` read from JSON |

The type of `decode` can also come from where the result goes: `let p: Result<Player, json.JsonError> = json.decode(text)`.

How values look:

| Myla | JSON |
| --- | --- |
| a struct | an object with the fields' names |
| numbers, `bool`, `str` | the same |
| `char` | a string of one character |
| `[T]` | an array |
| `[str: V]` | an object |
| `Option<T>` | the value or `null`; as a field, left out when `None` |
| an enum's variant | `"Red"`; with one value `{"Dot": 5}`; with more `{"Line": [1, 2]}` |

- Every field's type must have a JSON form. Tuples and maps with other keys don't; use a struct.
- A field that isn't an `Option` must be there. Fields the struct doesn't have are ignored.
- NaN and infinity become `null`.
- Generic types work: `#derive(Json) struct Page<T> { items: [T] }`.

### Your own form

To write a type in another way, implement `ToJson` and `FromJson`:

```myla
import std.data.json as json
import std.num as num
from std.data.json import Json, JsonError, ToJson, FromJson

struct Version {
    major: int64,
    minor: int64,
}

impl ToJson for Version {
    fun to_json(self) -> Json {
        return Json.Str(f"{self.major}.{self.minor}")
    }
}

impl FromJson for Version {
    fun from_json(j: Json) -> Result<Version, JsonError> {
        let parts = str.from_json(j)?.split(".")
        if parts.len() == 2 {
            if let (Some(a), Some(b)) = (num.parse_int(parts[0]), num.parse_int(parts[1])) {
                return Ok(Version { major: a, minor: b })
            }
        }
        return Err(json.wrong_type("a version", j))
    }
}

fun main() {
    print(json.encode([Version { major: 1, minor: 2 }]))
    match json.decode<[Version]>("[\"1.2\", \"x\"]") {
        Ok(vs) => print(vs.len())
        Err(e) => print(f"{e}")
    }
}
// output:
// ["1.2"]
// $[1]: expected a version, found a string
```

Helpers for this:

| Function | Gives |
| --- | --- |
| `wrong_type(expected: str, found: Json) -> JsonError` | an error for a value of the wrong kind |
| `members(j: Json, name: str)` | the members of an object, or an error that names your type |
| `member<T>(fields, name: str)` | one member as a `T`; an error when it is missing |
| `optional_member<T>(fields, name: str)` | the same, `None` when it is missing or `null` |
| `within(r, step: str)` | adds a step such as `"[2]"` to the path in an error |

## Values of unknown shape

`parse` gives a `Json`, an enum: `Null`, `Bool(b)`, `Int(n)`, `Float(x)`, `Str(s)`, `Array(items)`, `Object(members)`.

```myla
import std.data.json as json

fun main() {
    let text = "{\"user\": {\"name\": \"Ada\", \"mails\": [\"ada@example.org\"]}}"
    let doc = json.parse(text).unwrap_or(json.Json.Null)
    print(json.at(doc, "user.mails[0]").and_then((v) => v.as_str()).unwrap_or("none"))
    print(json.at(doc, "user.age").is_none())

    let made = json.obj([("ok", json.Json.Bool(true)), ("items", json.arr([json.num(1.0), json.text("a")]))])
    print(json.to_string(made))
    print(json.pretty(made))
}
// output:
// ada@example.org
// true
// {"ok":true,"items":[1,"a"]}
// {
//   "ok": true,
//   "items": [
//     1,
//     "a"
//   ]
// }
```

| Function | Gives |
| --- | --- |
| `parse(text: str) -> Result<Json, JsonError>` | the value in the text |
| `at(j: Json, path: str) -> Option<Json>` | the value at a path such as `a.b[2].c` |
| `field(j: Json, key: str) -> Option<Json>` | one member of an object |
| `to_string(j: Json) -> str` | compact text |
| `pretty(j: Json, indent: int = 2) -> str` | text with line breaks |
| `obj(members)`, `arr(items)`, `num(x: float64)`, `text(s: str)` | a value to write |

| Method | Gives |
| --- | --- |
| `as_str()`, `as_int()`, `as_float()`, `as_bool()` | the value as an `Option` of that type (`int64`, `float64`) |
| `as_list()`, `as_object()` | the items; the members as `(str, Json)` pairs |

## Errors

A `JsonError` has a `kind`, `msg` (also `message()`), and where it happened: `line` and `col` when the text isn't JSON, `path` when a value doesn't fit your type (`$` is the whole value). `f"{e}"` shows both forms.

The kinds (`JsonErrorKind`) are `Syntax`, `MissingField`, `WrongType`, `OutOfRange` and `UnknownVariant`.

## Pitfalls

- **`std.data.json isn't imported`**: `#derive(Json)` needs `import std.data.json as json` in the same file.
- **Quotes inside a Myla string** need a backslash: `"{\"a\": 1}"`.
- **`as_int()` of `1.5`** is `None`; `as_float()` takes both kinds of number.
- **Big `uint64` numbers** above 9,223,372,036,854,775,807 can lose digits: JSON numbers are floats there. Write them as strings.
- **Objects nested deeper than 200 levels** are refused.
- **`json.Json.Null`** has the module's name in front; with `from std.data.json import Json` it is `Json.Null`.

## See also

[[Language/Standard-library/Toml]], [[Language/Standard-library/Yaml]] (converts to and from `Json`), [[Language/Standard-library/Http]], the lesson [[Tutorial/Standard-library-tour]].
