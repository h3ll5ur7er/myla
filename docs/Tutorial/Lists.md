# Lists

Lesson 9 of the [[Tutorial]].

A list keeps many values in order: the scores of a game, the lines of a file, the names of your guests. Without lists you would need a variable for each.

## Making and reading a list

```myla
fun main() {
    let guests = ["Ann", "Bob", "Cem"]
    print(guests.len())
    print(guests[0])
    print(guests[2])
    print(guests[^1])
}
// output:
// 3
// Ann
// Cem
// Cem
```

- `[a, b, c]` makes a list. All its values have the same type; here the list is a `[str]`, a list of strings.
- `guests[0]` is the **first** element: positions count from 0. With 3 elements the last is number 2.
- `guests[^1]` is the last one, `guests[^2]` the one before it.

Reading past the end stops the program: `list index 3 out of bounds (len 3)`.

## Changing a list

A list in a `var` can grow and change:

```myla
fun main() {
    var todo = ["shop", "cook"]
    todo.push("eat")
    todo[0] = "go shopping"
    print(todo.len())
    let last = todo.pop()
    print(last)
    print(todo.len())
}
// output:
// 3
// eat
// 2
```

`push` adds at the end, `pop` takes the last element off and gives it to you.

An empty list has nothing that tells its type, so write it: `var names: [str] = []`.

## Visiting every element

```myla
fun main() {
    let prices = [4, 10, 7]
    var total = 0
    for p in prices {
        total += p
    }
    print(total)

    for i in 0..prices.len() {
        print(f"{i + 1}. {prices[i]}")
    }
}
// output:
// 21
// 1. 4
// 2. 10
// 3. 7
```

`for p in prices` gives you the elements. When you need the position too, count with a range.

## Useful methods

```myla
fun main() {
    let xs = [5, 3, 8, 1]
    let sorted = xs.sorted()
    print(sorted[0])
    print(xs.reversed()[0])
    print(xs.contains(8))
    print(xs[1:3].len())

    let words = "red,green,blue".split(",")
    print(words.len())
    print(words.join(" - "))
}
// output:
// 1
// 1
// true
// 2
// 3
// red - green - blue
```

| Method | Gives |
| --- | --- |
| `xs.sorted()`, `xs.reversed()` | a new list, sorted or backwards |
| `xs.contains(v)` | whether `v` is in it |
| `xs[a:b]` | a new list with a part, as for strings |
| `text.split(sep)` | the pieces of a text as a list |
| `words.join(sep)` | the strings of a list as one text |

`print(xs)` doesn't work: a list has no fixed way to look. Print its elements in a loop, or join them.

## Lists and functions

```myla
fun average(xs: [int]) -> float {
    var sum = 0
    for x in xs { sum += x }
    return sum as float / xs.len() as float
}

fun with_bonus(xs: [int], bonus: int) -> [int] {
    var out: [int] = []
    for x in xs { out.push(x + bonus) }
    return out
}

fun main() {
    let scores = [10, 20, 40]
    print(f"{average(scores):.1}")
    let better = with_bonus(scores, 5)
    print(better[0])
    print(scores[0])
}
// output:
// 23.3
// 15
// 10
```

A list is copied when you pass it or assign it, like a number. `with_bonus` gives a new list, and `scores` stays what it was.

## Try it

1. Write `largest(xs: [int]) -> int`.
2. From `"the quick brown fox"`, print each word with its length.

<details><summary>Solution</summary>

```myla
fun largest(xs: [int]) -> int {
    var best = xs[0]
    for x in xs {
        if x > best { best = x }
    }
    return best
}

fun main() {
    print(largest([4, 17, 9]))
    for w in "the quick brown fox".split(" ") {
        print(f"{w}: {w.len()}")
    }
}
// output:
// 17
// the: 3
// quick: 5
// brown: 5
// fox: 3
```

</details>

## Common mistakes

- **`let xs = [1]`, then `xs.push(2)`**: `push() needs a mutable list (declare it with 'var')`.
- **`xs[xs.len()]`** is one past the end. The last is `xs[^1]`.
- **`let xs = []`**: `cannot infer the element type of an empty list`. Write `let xs: [int] = []`.
- **`print(xs)`**: `print() cannot print a value of type '[int32]'`.
- **`xs.sorted()` alone on a line** changes nothing. Keep the result, or sort in place with `xs.sort()`.

## Summary

- `[1, 2, 3]` is a list; positions start at 0, `[^1]` is the last.
- `push` and `pop` work at the end of a `var` list.
- `for x in xs` visits the elements.
- Passing a list copies it.

## Look it up

[[Language/Collections-and-strings#lists]], [[Language/Standard-library/List]] for all methods.

Next: [[Tutorial/Maps-and-sets]].
