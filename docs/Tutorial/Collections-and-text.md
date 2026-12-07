# Collections and text

Chapter 5 of the [[Tutorial]].

## Lists

```myla
fun main() {
    var xs = [5, 3, 8]
    xs.push(1)
    print(xs.len())
    print(xs[0] + xs[^1])
    let sorted = xs.sorted()
    print(f"{sorted[0]} {sorted[3]}")
    let evens = xs.filter((x: int) => x % 2 == 0)
    print(evens.len())
    let firsts = xs[:2]
    print(firsts[1])
}
// output:
// 4
// 6
// 1 8
// 1
// 3
```

`[T]` is a growable list. `xs[i]` reads an element (out of range is a runtime error), `xs[^1]` counts from the end, `xs[a:b]` is a new list of a part. `push` and `pop` are methods; `sorted`, `filter`, `map`, `contains` and many more come from the standard library ([[Language/Standard-library]]).

## Maps

```myla
fun main() {
    var stock: [str: int] = [:]
    stock["apples"] = 3
    stock["pears"] = 0
    stock["apples"] += 2
    print(stock["apples"])
    print(stock.get("plums").unwrap_or(0))
    print(stock.contains("pears"))
    for (fruit, n) in stock.items() {
        print(f"{fruit}: {n}")
    }
}
// output:
// 5
// 0
// true
// apples: 5
// pears: 0
```

`[K: V]` maps keys to values and keeps them in the order they were added. `m[k]` of a missing key is a runtime error; `m.get(k)` gives an `Option`.

## Strings and characters

```myla
fun main() {
    let s = "naïve café"
    print(s.len())
    print(s.chars().len())
    let words = s.split(" ")
    print(words[1].to_upper())
    var vowels = 0
    for c in s {
        if "aeiouï".chars().contains(c) { vowels += 1 }
    }
    print(vowels)
    print(f"{3.14159:.2} {42:>5} {255:#x}")
}
// output:
// 12
// 10
// CAFé
// 4
// 3.14    42 0xff
```

A `str` is immutable UTF-8: `len()` counts bytes, `chars()` the characters (`char`, a Unicode scalar), and `for c in s` visits them. The case methods are ASCII only. An f-string's hole takes a format after a colon: width, alignment, precision, a radix.

A string is built from parts with `+` or, for many parts, a `StringBuilder`:

```myla
fun main() {
    var sb = StringBuilder()
    for i in 0..3 {
        sb.append(f"<{i}>")
    }
    print(sb.build())
}
// output:
// <0><1><2>
```

Next: [[Tutorial/Functions-as-values]].
