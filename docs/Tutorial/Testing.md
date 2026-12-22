# Testing

Lesson 18 of the [[Tutorial]].

How do you know that a function works? You try it with a few values and compare. A **test** does that for you, every time, in a moment. When you change the code later, the tests tell you whether everything still works.

## A test is one line

```myla
#test(3, 4)[7]
#test(-1, 1)[0]
#test(0, 0)[0]
fun add(a: int, b: int) -> int {
    return a + b
}

fun main() {
    print(add(20, 22))
}
// output:
// 42
```

`#test(3, 4)[7]` above a function says: called with `3, 4`, it must give `7`. Run the tests with `myla test`:

```text
$ myla test add.my
PASS  add #1
PASS  add #2
PASS  add #3

3/3 passed.
```

If one is wrong, you see what came out: `FAIL  add #1: expected 7, got 8`. `myla run` doesn't run the tests.

## Good cases

Choose the values where things go wrong: zero, one, nothing at all, negative, the longest, the wrong kind.

```myla
#test("hello world")[2]
#test("one")[1]
#test("")[0] // no words at all
#test("  spaces   everywhere ")[2] // extra spaces
fun word_count(text: str) -> int {
    return text.words().len()
}

fun main() {
    print(word_count("just three words"))
}
// output:
// 3
```

A comment after the case gives it a name in the report.

Many people write the tests first. The function is done when they pass.

## Tests with several steps

When one line isn't enough, write a function with `#test` alone. The module `std.test` has the checks:

```myla
import std.test as test

struct Account {
    balance: int,
}

impl Account {
    fun withdraw(var self, amount: int) -> bool {
        if amount > self.balance { return false }
        self.balance -= amount
        return true
    }
}

#test
fun withdrawing_reduces_the_balance() {
    var a = Account { balance: 100 }
    test.expect(a.withdraw(30))
    test.expect_eq(a.balance, 70)
}

#test
fun nobody_can_withdraw_too_much() {
    var a = Account { balance: 10 }
    test.expect(!a.withdraw(30), "it must refuse")
    test.expect_eq(a.balance, 10)
}

fun main() {}
```

- `expect(condition)` fails the test when the condition is `false`.
- `expect_eq(got, wanted)` compares, and shows both values when they differ.
- The function's name says what should be true. It appears in the report.

## Expecting a failure

A case can also say that the program must stop with a certain message:

```myla
#test(10, 2)[5]
#test(1, 0)[panic("division by zero")]
fun share(cake: int, people: int) -> int {
    return cake / people
}

fun main() {
    print(share(12, 4))
}
// output:
// 3
```

## Try it

Write tests for a function `is_leap_year(year: int) -> bool`, then the function. A year is a leap year when it is divisible by 4; but not when it is divisible by 100; but still when it is divisible by 400.

<details><summary>Solution</summary>

```myla
#test(2024)[true]
#test(2023)[false]
#test(1900)[false] // divisible by 100
#test(2000)[true] // divisible by 400
fun is_leap_year(year: int) -> bool {
    return year % 4 == 0 && (year % 100 != 0 || year % 400 == 0)
}

fun main() {
    print(is_leap_year(2028))
}
// output:
// true
```

</details>

## Common mistakes

- **`expect_eq` with lists** doesn't work, because lists can't be printed. Write `test.expect(got == wanted)`.
- **A test that repeats the code**, such as `#test(2, 3)[2 + 3]`, proves little. Write the number you worked out yourself.
- **Testing only what works**: the empty list and the wrong input matter most.

## Summary

- `#test(arguments)[expected]` above a function is a test; `myla test file.my` runs them.
- `#test` above a function without parameters makes a test of several steps, with `std.test`.
- Test the edges: nothing, one, too much.

## Look it up

[[Language/Attributes-and-testing]], [[Language/Standard-library/Test]].

Next: [[Tutorial/Files-and-the-command-line]].
