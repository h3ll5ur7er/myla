# Functions as values

Lesson 15 of the [[Tutorial]].

A function can be a value: you can store it in a variable and hand it to another function. "Keep the elements that pass this test" or "do this to every element" then becomes one line instead of a loop.

## Handing over a function

```myla
fun double(x: int) -> int { return x * 2 }

fun apply(f: (int) -> int, x: int) -> int {
    return f(x)
}

fun main() {
    print(apply(double, 5))
}
// output:
// 10
```

`double` without parentheses is the function itself. Its type is `(int) -> int`: takes an `int`, gives an `int`. Inside `apply` it is called `f`.

## Lambdas

For a small function used once, a name is too much. A **lambda** is a function written on the spot:

```myla
fun apply(f: (int) -> int, x: int) -> int {
    return f(x)
}

fun main() {
    print(apply((x) => x * 2, 5))
    print(apply((x) => x + 100, 5))
    let square = (x: int) => x * x
    print(square(7))
}
// output:
// 10
// 105
// 49
```

`(x) => x * 2` reads "given `x`, the result is `x * 2`". The parentheses are always there. When nothing tells the type of `x`, as in the variable `square`, write it.

A lambda with several steps has a block and a `return`: `(x: int) => { let y = x + 1; return y * y }`.

## Working on whole lists

Lists have methods that take a function:

```myla
fun main() {
    let prices = [12, 5, 30, 8]
    let cheap = prices.filter((p) => p < 10)
    print(cheap.len())
    let labels = prices.map((p) => f"{p} EUR")
    print(labels.join(", "))
    let total = prices.fold(0, (sum, p) => sum + p)
    print(total)
    print(prices.any((p) => p > 25))
}
// output:
// 2
// 12 EUR, 5 EUR, 30 EUR, 8 EUR
// 55
// true
```

| Method | Does |
| --- | --- |
| `filter(test)` | keeps the elements for which the test is `true` |
| `map(f)` | gives a list with `f` of each element |
| `fold(start, f)` | combines all into one value: `f(so_far, element)` |
| `any(test)`, `all(test)` | is it `true` for one, for all? |
| `sorted_by(less)` | sorts by a rule: `(a, b) => a.age < b.age` |

They chain, one step per line:

```myla
struct Player {
    name: str,
    score: int,
}

fun main() {
    let players = [
        Player { name: "Ann", score: 40 },
        Player { name: "Bob", score: 15 },
        Player { name: "Cem", score: 60 },
    ]
    let best = players
        .filter((p) => p.score > 20)
        .sorted_by((a, b) => a.score > b.score)
        .map((p) => p.name)
    print(best.join(", "))
}
// output:
// Cem, Ann
```

## Remembering values

A lambda can use the variables around it. It keeps a copy of them:

```myla
fun adder(n: int) -> (int) -> int {
    return (x: int) => x + n
}

fun main() {
    let add_tax = adder(19)
    print(add_tax(100))
    print(add_tax(200))
}
// output:
// 119
// 219
```

`adder` returns a function, and that function still knows `n` after `adder` has ended. Such a function is called a **closure**. It can't change the variables it remembers.

## Pipelines

`|>` hands a value to a function. The steps then stand in the order in which they happen:

```myla
fun double(x: int) -> int { return x * 2 }

fun limit(x: int, most: int) -> int {
    return if x > most { most } else { x }
}

fun main() {
    print(limit(double(7), 10))
    print(7 |> double |> limit(10))
}
// output:
// 10
// 10
```

Both lines do the same. `x |> f(a)` means `f(x, a)`.

## Try it

From `["pear", "fig", "banana", "kiwi"]`, make a text with the words longer than three letters, in capitals, separated by spaces. First with a loop, then with `filter`, `map` and `join`.

<details><summary>Solution</summary>

```myla
fun main() {
    let fruit = ["pear", "fig", "banana", "kiwi"]

    var out: [str] = []
    for f in fruit {
        if f.len() > 3 { out.push(f.to_upper()) }
    }
    print(out.join(" "))

    print(fruit.filter((f) => f.len() > 3).map((f) => f.to_upper()).join(" "))
}
// output:
// PEAR BANANA KIWI
// PEAR BANANA KIWI
```

</details>

## Common mistakes

- **`x => x + 1`** without parentheses: `expected ')', found '=>'`.
- **`let f = (x) => x + 1`**: `cannot infer the type of lambda parameter 'x'`. Write `(x: int)`.
- **`apply(double(5), …)`** passes the result, not the function.
- **Counting in a lambda**: `a lambda can't change 'n', a variable it captures`. Use `fold`, or a loop.

## Summary

- A function without parentheses is a value; `(int) -> int` is its type.
- `(x) => …` writes a function on the spot; it keeps copies of what it uses.
- `filter`, `map` and `fold` replace many loops.
- `x |> f` is `f(x)`.

## Look it up

[[Language/Functions-and-closures#function-values]], [[Language/Expressions-and-operators#pipelines-composition-partial-application]], [[Language/Standard-library/List]].

Next: [[Tutorial/Iterators]].
