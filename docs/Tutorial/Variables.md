# Variables

Lesson 3 of the [[Tutorial]].

A variable is a name for a value. With names you write a value once and use it many times, keep a result for later, and make the program say what a number means: `price * amount` tells more than `4 * 3`.

## Naming a value: `let`

```myla
fun main() {
    let price = 4
    let amount = 3
    let total = price * amount
    print(total)
}
// output:
// 12
```

`let price = 4` makes the name `price` for the value `4`. From then on, `price` stands for `4`. The right side can be any expression; it is worked out once, right there.

A name starts with a letter and may contain letters, digits and `_`. Write several words with `_`: `total_price`.

## Values in a text

An `f` before the quotes lets you put values into a text. Whatever stands in `{ }` is worked out and inserted:

```myla
fun main() {
    let name = "Ada"
    let apples = 3
    print(f"{name} has {apples} apples.")
    print(f"Twice as many would be {apples * 2}.")
}
// output:
// Ada has 3 apples.
// Twice as many would be 6.
```

This is called an f-string. You will use it all the time.

## Changing a value: `var`

A `let` never changes. When a value must change, write `var`:

```myla
fun main() {
    var score = 0
    print(score)
    score = 10
    print(score)
    score = score + 5
    print(score)
    score += 1
    print(score)
}
// output:
// 0
// 10
// 15
// 16
```

- `score = 10` gives the variable a new value. There is no `var` this time: the name exists already.
- `score = score + 5` reads the old value, adds 5, and stores the result.
- `score += 1` is short for `score = score + 1`. `-=`, `*=` and `/=` work the same way.

## Which one?

Use `let` until you need to change the value. Then a reader knows that it stays the same, and Myla tells you if you change it by mistake:

```myla error
fun main() {
    let score = 0
    score = 10
}
```

```text
type error: cannot assign to an immutable binding (declare it with 'var')
```

"Immutable" means "can't be changed", and a "binding" is a name for a value. The message even names the fix.

## Where a name can be used

A name is known from its line to the end of the block, the nearest closing `}`. Before that line it doesn't exist:

```myla error
fun main() {
    print(count)
    let count = 1
}
```

This gives `unknown name 'count'`.

## Try it

1. Make variables for the width and height of a room, and print `The room has 20 square metres.` using them.
2. Start with `var money = 100`. Spend 30, then earn 15, then double it. Print the amount after each step.

<details><summary>Solution</summary>

```myla
fun main() {
    let width = 4
    let height = 5
    print(f"The room has {width * height} square metres.")

    var money = 100
    money -= 30
    print(money)
    money += 15
    print(money)
    money *= 2
    print(money)
}
// output:
// The room has 20 square metres.
// 70
// 85
// 170
```

</details>

## Common mistakes

- **Forgetting the `f`**: `print("{name}")` prints `{name}`.
- **`let` twice for one name**: `'score' is already declared in this scope`. To change it, leave out the `let` or `var`.
- **A misspelt name**: `unknown name 'cuont'`, with the help `did you mean 'count'?`.
- **`score++`** as in other languages doesn't exist. Write `score += 1`.

## Summary

- `let name = value` names a value for good, `var` names one that can change.
- `name = value` changes a `var`; `+=` and its siblings calculate and store.
- `f"… {name} …"` puts values into text.

## Look it up

[[Language/Statements#bindings]], [[Language/Statements#assignment]], [[Language/Collections-and-strings#format-and-f-strings]].

Next: [[Tutorial/Data-types]].
