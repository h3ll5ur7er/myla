# Values and expressions

Lesson 2 of the [[Tutorial]].

Programs work with values: numbers, pieces of text, yes or no. An **expression** is anything that gives a value: `5` does, and so does `2 + 3`. In this lesson you use Myla as a calculator.

## Numbers

```myla
fun main() {
    print(5)
    print(2 + 3)
    print(10 - 4)
    print(6 * 7)
    print((2 + 3) * 4)
}
// output:
// 5
// 5
// 6
// 42
// 20
```

`*` means "times". As in school, `*` and `/` come before `+` and `-`, and parentheses come first. `2 + 3` is worked out before it is printed: you see `5`, not `2 + 3`.

## Dividing

Whole numbers and numbers with a fraction behave differently:

```myla
fun main() {
    print(7 / 2)
    print(7 % 2)
    print(7.0 / 2.0)
}
// output:
// 3
// 1
// 3.5
```

- Dividing **whole numbers** gives a whole number; the rest is dropped. `7 / 2` is `3`.
- `%` gives that rest: 7 divided by 2 leaves `1`.
- A number with a point, such as `7.0`, can have a fraction. Then `/` divides exactly.

`%` is more useful than it looks: `n % 2` is `0` for every even number.

## Text

Text between quotes is called a **string**. `+` puts two together:

```myla
fun main() {
    print("Good " + "morning")
    print("2" + "3")
}
// output:
// Good morning
// 23
```

`"2" + "3"` isn't 5: in quotes, a digit is just a character.

## True or false

Comparing gives one of two values, `true` or `false`:

```myla
fun main() {
    print(5 > 3)
    print(2 + 2 == 5)
    print(4 != 4)
}
// output:
// true
// false
// false
```

| Write | Asks |
| --- | --- |
| `a == b` | equal? (two equal signs) |
| `a != b` | different? |
| `a < b`, `a > b` | less? greater? |
| `a <= b`, `a >= b` | less or equal? greater or equal? |

You can combine such answers: `&&` means "and", `||` means "or", `!` means "not".

```myla
fun main() {
    print(5 > 3 && 5 < 10)
    print(5 < 3 || 5 == 5)
    print(!(5 > 3))
}
// output:
// true
// true
// false
```

## Try it

1. How many minutes does a week have? Let Myla work it out.
2. A pack holds 12 eggs. How many full packs do 100 eggs make, and how many are left over?

<details><summary>Solution</summary>

```myla
fun main() {
    print(7 * 24 * 60)
    print(100 / 12)
    print(100 % 12)
}
// output:
// 10080
// 8
// 4
```

</details>

## Common mistakes

- **`1.5 * 2`**: `type mismatch: 'float64' vs 'int32'`. Whole numbers and fractions don't mix. Write `1.5 * 2.0`. Lesson 4 explains why.
- **`"Age: " + 5`**: `cannot concatenate 'str' with 'int32'`. The next lesson shows how to put a number into a text.
- **`5 = 5`** with one equal sign isn't a question. Write `==`.
- **`3,5`** with a comma: write `3.5`.

## Summary

- An expression gives a value.
- `+ - * /` calculate, `%` gives the rest of a division.
- Whole numbers divide without a fraction; `7.0 / 2.0` keeps it.
- Comparisons give `true` or `false`; `&&`, `||` and `!` combine them.

## Look it up

[[Language/Expressions-and-operators]], [[Language/Types]].

Next: [[Tutorial/Variables]].
