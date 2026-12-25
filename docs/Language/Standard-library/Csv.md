# std.data.csv

Read and write tables as text with one line for each row, as spreadsheets export them. The module handles quotes, commas inside a field, and other separators such as `;`.

```myla
import std.data.csv as csv

fun main() {
    let text = "name,city\nAda,London\nAlan,\"Wilmslow, UK\"\n"
    match csv.parse_records(text) {
        Ok(people) => {
            for p in people { print(f"{p["name"]} lives in {p["city"]}") }
        }
        Err(e) => print(e)
    }
}
// output:
// Ada lives in London
// Alan lives in Wilmslow, UK
```

[TOC]

## Read

| Function | Gives |
| --- | --- |
| `parse_records(text: str) -> Result<[[str: str]], CsvError>` | the first row as names, each other row as a map from name to field |
| `parse(text: str) -> Result<[[str]], CsvError>` | every row as a list of fields, the first row included |
| `parse_records_with(text: str, delim: char)`, `parse_with(text: str, delim: char)` | the same with another separator, such as `';'` or `'\t'` |

```myla
import std.data.csv as csv

fun main() {
    let rows = csv.parse_with("id;price\n1;3,50\n2;4,00\n", ';').expect("valid CSV")
    print(rows.len())
    print(rows[1].join(" | "))
}
// output:
// 3
// 1 | 3,50
```

The rules of the format:

- A field in double quotes may contain separators and line breaks. Two quotes inside it, `""`, stand for one.
- Spaces belong to the field.
- An empty line is no row. The last line needs no line break.
- `parse` takes rows of different lengths; `parse_records` refuses them.
- The separator must be an ASCII character, and not `"` or a line break. Anything else stops the program.

## Write

`write` puts quotes around a field where it needs them:

```myla
import std.data.csv as csv

fun main() {
    let rows = [["id", "label"], ["1", "plain"], ["2", "with, comma"]]
    print(csv.write_with(rows, ',', "\n").trim_end())
}
// output:
// id,label
// 1,plain
// 2,"with, comma"
```

| Function | Gives |
| --- | --- |
| `write(rows: [[str]]) -> str` | the text, with `,` and lines ending in `\r\n`, as spreadsheets like it |
| `write_with(rows: [[str]], delim: char, line_end: str = "\r\n") -> str` | the text with your separator and line ending |

## Big files, row by row

`stream_reader` reads from an open file or any other stream and keeps only one row in memory. Use it in a `for` loop:

```myla
import std.data.csv as csv
import std.fs as fs
from std.fs import IoError

fun total(path: str) -> Result<int, IoError> {
    var file = fs.open(path)?
    defer { let _ = file.close() }
    var rows = 0
    for row in csv.stream_reader(file) {
        match row {
            Ok(fields) => { rows += 1 }
            Err(e) => print(e)
        }
    }
    return Ok(rows)
}

fun main() {
    let _ = fs.write_to_file("data.csv", "1,plain\n2,\"two\nlines\"\n")
    print(total("data.csv").unwrap_or(-1))
}
// output:
// 2
```

| Function or method | Does |
| --- | --- |
| `stream_reader<R: Read>(r: R) -> CsvStreamReader<R>`, `stream_reader_with<R: Read>(r: R, delim: char)` | reads rows from a stream |
| `next()` | what the `for` loop calls: the next row as a `Result`, `None` at the end or after an error |
| `read_record() -> Result<Option<[str]>, CsvError>` | the next row without a loop; `None` at the end |
| `io_error() -> Option<IoError>` | after the error `Io`: what went wrong with the stream |

## Errors

A `CsvError` has a `kind`, a `line` and a `col`, both counted from 1. Printing it shows them: `2:1: a quoted field without its closing '"'`. `message()` gives only the words.

| Kind (`CsvErrorKind`) | Cause |
| --- | --- |
| `BareQuote` | a `"` inside a field that doesn't start with one |
| `UnclosedQuote` | a field that starts with `"` and never ends |
| `AfterQuote` | something other than a separator behind the closing `"` |
| `FieldCount` | `parse_records`: a row with more or fewer fields than the first |
| `DuplicateName` | `parse_records`: the same name twice in the first row |
| `Io` | the stream failed |

## Pitfalls

- **`line.split(",")`** breaks as soon as a field contains a comma. Use this module.
- **All fields are text.** Turn them into numbers with [[Language/Standard-library/Num]].
- **Spreadsheets in some countries use `;`**: `parse_with(text, ';')`.
- **Spaces belong to the field**: `a, b` has a second field `" b"`. Trim it.

## See also

[[Language/Standard-library/Text]] for aligned columns, [[Language/Standard-library/Json]].
