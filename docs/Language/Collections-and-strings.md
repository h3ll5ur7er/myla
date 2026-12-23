# Collections and strings

Lists hold values in order, maps find a value by its key, strings hold text. This page covers what the language itself gives them, and how values are turned into text. More methods come with the standard library: [[Language/Standard-library/List]], [[Language/Standard-library/Map]], [[Language/Standard-library/Str]].

[TOC]

## Lists

```myla
fun main() {
    var xs = [3, 1, 2]
    xs.push(4)
    xs[0] = 10
    print(xs.len())
    print(xs[0])
    print(xs[^1])          // the last one
    let last = xs.pop()    // takes it off
    print(last)
    for x in xs.sorted() { print(x) }
}
// output:
// 4
// 10
// 4
// 4
// 1
// 2
// 10
```

| Write | Does |
| --- | --- |
| `[a, b, c]` | a list; all elements have one type |
| `[]` | an empty list; its type must be known: `let xs: [int] = []` |
| `xs.len()` | the number of elements |
| `xs[i]` | the element at `i`, counted from 0; outside the list is a runtime error |
| `xs[^1]`, `xs[^2]` | the last element, the one before it |
| `xs[i] = v` | replaces an element |
| `xs.push(v)` | adds at the end |
| `xs.pop()` | takes off the last element and gives it; an empty list is a runtime error |
| `for x in xs` | visits the elements |
| `xs == ys` | the same length and equal elements |

Changing a list needs a `var`. `let ys = xs` makes an independent copy; copying is cheap until one of them changes.

### `if` and `for` as elements

Inside a list literal, an `if` adds an element only when its condition holds, and a `for` adds one for each round:

```myla
fun main() {
    let admin = false
    let menu = ["open", if admin { "delete" }, for n in 1..4 { f"file {n}" }]
    print(menu.join(", "))
    let even = [for x in 0..10 {
        if x % 2 == 0 { x }
    }]
    print(even.len())
}
// output:
// open, file 1, file 2, file 3
// 5
```

## Slices and indexes from the end

A slice is a new list with a part of the elements: from the first bound up to, not including, the second.

```myla
fun main() {
    let xs = [10, 20, 30, 40, 50]
    print(xs[1:3].len())     // 20 and 30
    print(xs[:2][1])         // from the start
    print(xs[3:][0])         // to the end
    print(xs[1:^1].len())    // without the first and the last
    print(xs[::-1][0])       // backwards
    print("hello, world"[7:])
}
// output:
// 2
// 20
// 40
// 3
// 50
// world
```

- `xs[a:b:step]` takes every `step`-th element; a negative step goes backwards.
- Bounds beyond the end are cut to the list: `xs[2:99]` is the rest. A single index beyond it is an error.
- `^n` counts from the end. A negative number doesn't: `xs[-1]` is an error of the checker, and `xs[i]` with a negative `i` and `xs[1:-1]` are runtime errors.
- A string is sliced by bytes. A bound in the middle of a character is the runtime error `a slice bound inside a character`.
- A slice can't be assigned to.

## Maps

```myla
fun main() {
    var ages: [str: int] = [:]
    ages["ann"] = 31
    ages["bob"] = 27
    ages["ann"] += 1
    print(ages["ann"])
    print(ages.contains("cy"))
    print(ages.get_or("cy", 0))
    ages.remove("bob")
    for (name, age) in ages.items() { print(f"{name}: {age}") }
}
// output:
// 32
// false
// 0
// ann: 32
```

| Write | Does |
| --- | --- |
| `["a": 1, "b": 2]` | a map |
| `[:]` | an empty map; its type must be known |
| `m[k] = v` | adds the key or replaces its value |
| `m[k]` | the value; a missing key is a runtime error |
| `m.get(k)` | an `Option`: `Some(value)` or `None` |
| `m.get_or(k, d)` | the value, or `d` |
| `m.contains(k)` | whether the key is there |
| `m.remove(k)` | removes it; a missing key is fine |
| `m.len()`, `m.keys()`, `m.values()`, `m.items()` | the size, the keys, the values, the pairs |
| `for k in m` | visits the keys |

A map keeps its keys in the order they were first added.

### Keys

A key can be a number, a `char`, a `bool`, a `str`, a tuple or a list of these, or your own type with `#derive(Eq, Hash)`:

```myla
#derive(Eq, Hash)
struct Pos {
    x: int,
    y: int,
}

fun main() {
    var walls: [Pos: bool] = [Pos { x: 2, y: 3 }: true]
    print(walls.contains(Pos { x: 2, y: 3 }))
    var board: [(int, int): char] = [:]
    board[(0, 1)] = 'X'
    print(board[(0, 1)])
}
// output:
// true
// X
```

In a generic function, a type parameter used as a key needs the bound `K: Eq + Hash`.

## Copies

Lists, maps, strings and builders are values, like numbers. `let b = a` gives a second, independent one; so does passing it to a function. Myla copies the content only when one of them is changed, so handing a big list around costs nothing.

## Strings

A `str` is text in UTF-8. It can't be changed in place; every operation gives a new string.

```myla
fun main() {
    let s = "héllo"
    print(s.len())             // bytes: é takes two
    print(s.chars().len())     // characters
    print(s.to_upper())
    print(s + " " + "world")
    for c in "hé" { print(c) }
    if s[0] == 'h' { print("starts with h") }
}
// output:
// 6
// 5
// HéLLO
// héllo world
// h
// é
// starts with h
```

| Write | Does |
| --- | --- |
| `s.len()` | the number of **bytes** |
| `s[i]` | the byte at `i`, a `uint8`; compares with an ASCII character: `s[i] == 'a'` |
| `s.chars()` | a list of its characters |
| `for c in s` | visits its characters |
| `s[a:b]` | the part between two byte positions |
| `s + t` | the two joined |
| `==`, `<`, … | compare byte by byte: `"Z" < "a" < "é"` |

Splitting, searching, trimming and replacing are on [[Language/Standard-library/Str]]; upper and lower case for all scripts on [[Language/Standard-library/Unicode]].

## format and f-strings

`f"{x} and {y}"` puts values into text. `format("{} and {}", x, y)` does the same with the values after the text, which must be a literal.

A hole takes numbers, `bool`, `char`, `str`, and types of your own that implement `Format`. Whole floats print without a fraction (`6.0` prints `6`), others with as many digits as they need; very large and small ones as `1e16`, `1.5e-7`.

### Format specs

After a `:` in the hole comes how to show the value: `{price:.2}`, `{name:<10}`.

```myla
fun main() {
    let pi = 3.14159
    print(f"[{pi:.2}] [{pi:8.2}]")
    print(f"[{42:>6}] [{42:<6}] [{"ab":^6}] [{7:*>4}]")
    print(f"{7:03} {7:+} {255:x} {255:#x} {5:08b}")
}
// output:
// [3.14] [    3.14]
// [    42] [42    ] [  ab  ] [***7]
// 007 +7 ff 0xff 00000101
```

The parts, in this order, all optional:

| Part | Means | For |
| --- | --- | --- |
| fill and alignment | `<` left, `>` right, `^` centred; a character before it fills the space | all |
| `+` | shows the sign of positive numbers too | numbers |
| `#` | the prefix `0x`, `0b` or `0o` | integers with a kind |
| `0` | fills with zeros after the sign | numbers |
| width | at least this many characters; longer values aren't cut | all |
| `.n` | `n` digits after the point, rounded | floats |
| kind | `x` `X` hexadecimal, `b` binary, `o` octal | integers |

Numbers stand on the right of their width, text on the left. A spec that doesn't fit the type is an error: `the format spec '.2' needs a float, found 'int32'`.

To print a list, join its elements: `xs.map((x) => f"{x}").join(", ")`. To give your own type a printed form, see [[Language/Methods-and-traits#printing-your-own-type]].

## StringBuilder

Building a long text with `+` in a loop copies it each time. A `StringBuilder` only appends:

```myla
fun main() {
    var sb = StringBuilder()
    for i in 1..4 {
        if sb.len() > 0 { sb.append(", ") }
        sb.append(f"{i}")
    }
    print(sb.build())
}
// output:
// 1, 2, 3
```

| Write | Does |
| --- | --- |
| `StringBuilder()`, `StringBuilder(n)` | an empty one; with room for `n` bytes |
| `sb.append(s)` | adds a string |
| `sb.append(s, start, end)` | adds the bytes of `s` from `start` up to `end` |
| `sb.append_char(c)`, `sb.append_byte(b)` | adds a character, a byte |
| `sb.len()` | the bytes so far |
| `sb.build()` | the string |

## Pitfalls

- **`len(xs)`, `push(xs, v)`**: `'len' is a method: call it as 'x.len()'`.
- **`s.length`, `s.len`** without parentheses: `type 'str' has no fields`. Write `s.len()`.
- **`xs.is_empty()`** doesn't exist: write `xs.len() == 0`.
- **`let xs = []`**: ``cannot infer the element type of an empty list `[]`; annotate it (e.g. `: [int]`)``.
- **`{"a": 1}`** as in Python or JavaScript: maps are written with square brackets, `["a": 1]`.
- **`xs[-1]`**: `a list has no index -1: the first is 0`. Write `xs[^1]`. In a slice, `xs[1:-1]` compiles but fails when it runs; write `xs[1:^1]`.
- **`m["x"]` of a missing key** ends the program with `map key 'x' not found`. Use `get` or `get_or`.
- **`print(xs)`** and `f"{xs}"`: lists, maps, tuples and `Option`s have no printed form.
- **`s[i]` is a byte, not a character.** For characters use `s.chars()` or `for c in s`.
- **`"a" + 'b'`**: `cannot concatenate 'str' with 'char'`. Write `f"a{c}"`.

## See also

[[Language/Standard-library]] for sets, queues, heaps and sorted maps, [[Language/Statements#loops]], the lessons [[Tutorial/Lists]], [[Tutorial/Maps-and-sets]] and [[Tutorial/Text]].
