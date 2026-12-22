# Maps and sets

Lesson 10 of the [[Tutorial]].

A map finds a value by a key, as a phone book finds a number by a name. A set only remembers which values it has seen. Both answer at once, however much they hold, where a list would have to be searched from the start.

## A map

```myla
fun main() {
    var ages = ["Ann": 31, "Bob": 27]
    print(ages["Ann"])
    ages["Cem"] = 45
    ages["Bob"] = 28
    print(ages.len())
    print(ages.contains("Dora"))
    ages.remove("Ann")
    print(ages.contains("Ann"))
}
// output:
// 31
// 3
// false
// false
```

- Each entry is `key: value`. This map is a `[str: int]`: the keys are strings, the values numbers.
- `ages["Cem"] = 45` adds an entry; with a key that is there, it replaces the value.

An empty map is written `[:]`, with its type: `var ages: [str: int] = [:]`.

## Keys that may be missing

`ages["Dora"]` stops the program with `map key 'Dora' not found`. When you aren't sure, give a value to use instead:

```myla
fun main() {
    let stock = ["apples": 3]
    print(stock.get_or("apples", 0))
    print(stock.get_or("pears", 0))
}
// output:
// 3
// 0
```

## Counting with a map

`get_or` makes counting short. The key is what you count, the value how often it came:

```myla
fun main() {
    let text = "the cat and the dog and the bird"
    var counts: [str: int] = [:]
    for word in text.split(" ") {
        counts[word] = counts.get_or(word, 0) + 1
    }
    for (word, n) in counts.items() {
        print(f"{word}: {n}")
    }
}
// output:
// the: 3
// cat: 1
// and: 2
// dog: 1
// bird: 1
```

`for (word, n) in counts.items()` visits the entries, with a name for the key and one for the value. They come in the order in which the keys were first added. `for word in counts` visits the keys alone.

## A set

A set comes from the library module `std.set`:

```myla
import std.set as set

fun main() {
    var seen = set.new<str>()
    for name in ["Ann", "Bob", "Ann", "Cem", "Bob"] {
        if seen.contains(name) {
            print(f"{name} is here already")
        }
        seen.insert(name)
    }
    print(seen.len())
}
// output:
// Ann is here already
// Bob is here already
// 3
```

`set.new<str>()` makes an empty set of strings. `insert` adds a value; adding it twice changes nothing.

## Two values as one key

Put several values in parentheses and they form a **tuple**, a small group that counts as one value. It makes a handy key, for the squares of a board, say:

```myla
fun main() {
    var board: [(int, int): char] = [:]
    board[(1, 1)] = 'X'
    board[(0, 2)] = 'O'
    for y in 0..3 {
        var line = ""
        for x in 0..3 {
            let square = board.get_or((x, y), '.')
            line += f"{square}"
        }
        print(line)
    }
}
// output:
// ...
// .X.
// O..
```

## Try it

1. Make a small dictionary from English to another language, and print the translation of three words, `?` for one that is missing.
2. Find the first letter of `"programming"` that comes a second time.

<details><summary>Solution</summary>

```myla
import std.set as set

fun main() {
    let german = ["house": "Haus", "tree": "Baum"]
    for word in ["tree", "house", "sky"] {
        print(german.get_or(word, "?"))
    }

    var seen = set.new<char>()
    for c in "programming" {
        if seen.contains(c) {
            print(c)
            break
        }
        seen.insert(c)
    }
}
// output:
// Baum
// Haus
// ?
// r
```

</details>

## Common mistakes

- **`{"a": 1}`** with braces: maps use square brackets, `["a": 1]`.
- **`for (k, v) in m`**: a map gives its keys. Write `m.items()`.
- **`m["x"]` for a key that may be missing** stops the program. Use `get_or` or `contains`.
- **`[]` for an empty map**: that is an empty list. Write `[:]`.

## Summary

- `[key: value]` is a map; `m[k] = v` adds or replaces.
- `m.get_or(k, default)` reads safely, `m.items()` visits all.
- `std.set` remembers which values it has.
- A tuple such as `(x, y)` can be a key.

## Look it up

[[Language/Collections-and-strings#maps]], [[Language/Standard-library/Map]], [[Language/Standard-library/Set]], [[Language/Types#tuples]].

Next: [[Tutorial/Structs-and-methods]].
