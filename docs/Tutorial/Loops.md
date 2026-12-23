# Loops

Lesson 7 of the [[Tutorial]].

A loop repeats a block. That is where computers shine: ten times or ten million times, the code stays the same.

## Counting: `for`

```myla
fun main() {
    for i in 1..4 {
        print(f"round {i}")
    }
}
// output:
// round 1
// round 2
// round 3
```

`1..4` is a range: the numbers from 1 up to, **but not including**, 4. For each of them, `i` gets the number and the block runs. The name is up to you; `i` is customary for counting.

`for i in 0..n` runs exactly `n` times. To include `n`, write `1..n + 1`.

## Collecting a result

A `var` before the loop can gather something up:

```myla
fun main() {
    var sum = 0
    for i in 1..101 {
        sum += i
    }
    print(sum)
}
// output:
// 5050
```

`sum` starts at 0. Each round adds one number. After the loop, it holds the sum of 1 to 100.

## Going through a text

`for` can also visit the characters of a string:

```myla
fun main() {
    var count = 0
    for c in "banana" {
        if c == 'a' {
            count += 1
        }
    }
    print(count)
}
// output:
// 3
```

## Until something happens: `while`

When you don't know the number of rounds beforehand, use `while`. It repeats as long as its condition is `true`:

```myla
fun main() {
    var money = 100
    var years = 0
    while money < 200 {
        money += money / 10
        years += 1
    }
    print(f"doubled after {years} years: {money}")
}
// output:
// doubled after 8 years: 212
```

Something in the block must change the condition. Otherwise the loop never ends; stop such a program with Ctrl+C.

## Leaving early: `break` and `continue`

- `break` leaves the loop at once.
- `continue` skips the rest of this round and goes on with the next.

```myla
fun main() {
    for n in 1..100 {
        if n % 2 == 1 {
            continue
        }
        if n > 8 {
            break
        }
        print(n)
    }
}
// output:
// 2
// 4
// 6
// 8
```

## A loop in a loop

```myla
fun main() {
    for row in 1..4 {
        var line = ""
        for column in 1..4 {
            line += f"{row * column:>3}"
        }
        print(line)
    }
}
// output:
//   1  2  3
//   2  4  6
//   3  6  9
```

For every row, the inner loop runs completely. `break` and `continue` always mean the innermost loop.

## Try it

1. Count down from 5 to 1, then print `Lift-off!`.
2. FizzBuzz: for the numbers 1 to 15, print `Fizz` for multiples of 3, `Buzz` for multiples of 5, `FizzBuzz` for multiples of both, and the number otherwise.

<details><summary>Solution</summary>

```myla
fun main() {
    var n = 5
    while n > 0 {
        print(n)
        n -= 1
    }
    print("Lift-off!")

    for i in 1..16 {
        if i % 15 == 0 {
            print("FizzBuzz")
        } else if i % 3 == 0 {
            print("Fizz")
        } else if i % 5 == 0 {
            print("Buzz")
        } else {
            print(i)
        }
    }
}
// output:
// 5
// 4
// 3
// 2
// 1
// Lift-off!
// 1
// 2
// Fizz
// 4
// Buzz
// Fizz
// 7
// 8
// Fizz
// Buzz
// 11
// Fizz
// 13
// 14
// FizzBuzz
```

</details>

## Common mistakes

- **One round too few**: `1..10` stops at 9.
- **`0..=9`** doesn't exist in Myla. Write `0..10`.
- **The `var` inside the loop**: `for … { var sum = 0 … }` starts from 0 in every round. Put it before the loop.
- **Changing `i`**: the loop variable can't be changed. Use a `while` for irregular steps.

## Summary

- `for i in a..b` counts from `a` to `b - 1`; `for c in text` visits characters.
- `while condition` repeats until the condition is `false`.
- `break` leaves, `continue` goes to the next round.

## Look it up

[[Language/Statements#loops]].

Next: [[Tutorial/Functions]].
