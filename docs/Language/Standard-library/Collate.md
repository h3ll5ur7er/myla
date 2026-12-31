# std.collate

Sort names, titles and file names the way people expect. `sorted()` compares bytes, so it puts `Zebra` before `apple` and `Äpfel` after both.

```myla
import std.collate as collate

fun main() {
    let names = ["Zebra", "Äpfel", "file 10", "apple", "file 2"]
    print(names.sorted().join(", "))
    print(collate.sorted(names).join(", "))
}
// output:
// Zebra, apple, file 10, file 2, Äpfel
// Äpfel, apple, file 2, file 10, Zebra
```

[TOC]

## Functions

| Function | Gives |
| --- | --- |
| `sorted(xs: [str], lang: str = "") -> [str]` | the texts in order |
| `compare(a: str, b: str, lang: str = "") -> int` | -1 when `a` comes first, 1 when `b` does, 0 when they are the same text |
| `key(s: str, lang: str = "") -> str` | a text whose place among other keys, by `<`, is the place of `s` |

## The order

1. Letters count first, without their accents and capitals. `ß` counts as `ss`, `œ` as `oe`. A number counts by its value, so `file 2` is before `file 10`.
2. If two texts are the same so far, accents decide: `cote`, `coté`, `côte`, `côté`.
3. If they still are, small letters are before capitals: `polish`, `Polish`.

Spaces come before signs, signs before digits, digits before letters. Other alphabets follow the Latin one.

## Sort records by a name

Use `key` with `sort_by_key`:

```myla
import std.collate as collate

struct City {
    name: str,
    people: int,
}

fun main() {
    var cities = [City { name: "Zürich", people: 430000 }, City { name: "Évian", people: 9000 }, City { name: "Bern", people: 134000 }]
    cities.sort_by_key((c) => collate.key(c.name))
    print(cities.map((c) => c.name).join(", "))
}
// output:
// Bern, Évian, Zürich
```

## Name the language

In some languages a letter with a mark is a letter of its own. In Spanish, `ñ` comes after every `n`; in Vietnamese, `ă`, `â`, `đ`, `ê`, `ô`, `ơ` and `ư` have their own places, and the tones their order. Pass the reader's language for these two:

```myla
import std.collate as collate

fun main() {
    let words = ["ñu", "nube", "nzema"]
    print(collate.sorted(words).join(", "))
    print(collate.sorted(words, "es").join(", "))
}
// output:
// ñu, nube, nzema
// nube, nzema, ñu
```

Any tag that starts with the language will do, such as `es-MX`. Other languages have no rules of their own here.

## Pitfalls

- **Danish, Norwegian, Swedish and Finnish** put `å`, `ä`, `ö`, `æ` and `ø` after `z`. This module sorts them as `a`, `o` and `ae`.
- **Chinese and Japanese** are sorted by the characters' numbers in Unicode, not by sound or strokes.
- Keys are for comparing, not for showing or for keeping in a file: their form can change.

## See also

[[Language/Standard-library/List]] (`sort_by_key`), [[Language/Standard-library/Normalize]], [[Language/Standard-library/I18n]].
