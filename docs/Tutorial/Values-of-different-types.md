# Values of different types

Lesson 15 of the [[Tutorial]].

A list holds values of one type. But a wallet holds coins and cards, and a drawing holds circles and squares. In the last lesson a trait said what several types have in common. Now you use it as a type: `any Account` is a value of any type that has the trait `Account`.

## One list, several types

Two ways to keep money. Cash is what it is. A savings account adds one cent for every hundred you pay in:

```myla
trait Account {
    fun name(self) -> str
    fun balance(self) -> int
    fun pay_in(var self, cents: int)
}

struct Cash {
    cents: int,
}

struct Savings {
    bank: str,
    cents: int,
}

impl Account for Cash {
    fun name(self) -> str { return "cash" }
    fun balance(self) -> int { return self.cents }
    fun pay_in(var self, cents: int) { self.cents += cents }
}

impl Account for Savings {
    fun name(self) -> str { return f"savings at {self.bank}" }
    fun balance(self) -> int { return self.cents }
    fun pay_in(var self, cents: int) { self.cents += cents + cents / 100 }
}

fun main() {
    var accounts: [any Account] = [Cash { cents: 500 }, Savings { bank: "Blue Bank", cents: 2000 }]
    for i in 0..accounts.len() { accounts[i].pay_in(1000) }

    var total = 0
    for a in accounts {
        print(f"{a.name()}: {a.balance()}")
        total += a.balance()
    }
    print(total)
}
// output:
// cash: 1500
// savings at Blue Bank: 3010
// 4510
```

- `[any Account]` is a list whose elements have the trait `Account`. Each may be of another type.
- `a.balance()` runs the method of the type inside: the one of `Cash`, then the one of `Savings`.
- Such a value is called a **trait object**.

Write a third type with an `impl Account` tomorrow, and the loop works with it unchanged. With an enum you would have to extend the enum and every `match`.

## Where a value becomes an object

You never wrote "make an object of this". Where the type says `any Account`, a `Cash` becomes one by itself. That is so in a list with its type, in a parameter, and in a result:

```myla
trait Account {
    fun balance(self) -> int
}

struct Cash { cents: int }
struct Points { count: int }

impl Account for Cash {
    fun balance(self) -> int { return self.cents }
}

impl Account for Points {
    fun balance(self) -> int { return self.count / 10 }
}

fun open(kind: str) -> any Account {
    if kind == "points" { return Points { count: 300 } }
    return Cash { cents: 100 }
}

fun report(a: any Account) {
    print(f"worth {a.balance()}")
}

fun main() {
    report(open("points"))
    report(open("cash"))
    report(Cash { cents: 7 })
}
// output:
// worth 30
// worth 100
// worth 7
```

`open` decides while the program runs which type comes back. A type parameter `<A: Account>` can't do that: there, one type is fixed for each call.

## Two copies are two accounts

An object is a value, like a number or a list. A second variable gets a copy, and each goes its own way:

```myla
trait Account {
    fun balance(self) -> int
    fun pay_in(var self, cents: int)
}

struct Cash { cents: int }

impl Account for Cash {
    fun balance(self) -> int { return self.cents }
    fun pay_in(var self, cents: int) { self.cents += cents }
}

fun main() {
    let mine: any Account = Cash { cents: 100 }
    var yours = mine
    yours.pay_in(50)
    print(mine.balance())
    print(yours.balance())
}
// output:
// 100
// 150
```

If you know Java or Python, you may have expected 150 twice. In Myla, `yours` is an account of its own. For something that several parts of a program share, the lesson [[Tutorial/Concurrency]] shows actors.

## `any`, a type parameter or an enum?

- **`<A: Account>`** when each call works with one type. It is the fastest, and the result can keep the type.
- **`any Account`** when the types are mixed, or only the running program knows them. A call takes about twice as long, and making an object costs a little memory. You will notice neither, except in a loop that runs millions of times.
- **An enum** when you know all the kinds and treat each differently.

## Try it

1. Add a type `Piggy { coins: [int] }` whose balance is the sum of its coins, and pay in a coin.
2. Write `richest(accounts: [any Account]) -> str`, which gives the name of the account with the most money.

<details><summary>Solution</summary>

```myla
trait Account {
    fun name(self) -> str
    fun balance(self) -> int
    fun pay_in(var self, cents: int)
}

struct Cash { cents: int }
struct Piggy { coins: [int] }

impl Account for Cash {
    fun name(self) -> str { return "cash" }
    fun balance(self) -> int { return self.cents }
    fun pay_in(var self, cents: int) { self.cents += cents }
}

impl Account for Piggy {
    fun name(self) -> str { return "piggy bank" }
    fun balance(self) -> int {
        var sum = 0
        for c in self.coins { sum += c }
        return sum
    }
    fun pay_in(var self, cents: int) { self.coins.push(cents) }
}

fun richest(accounts: [any Account]) -> str {
    var best = accounts[0]
    for a in accounts {
        if a.balance() > best.balance() { best = a }
    }
    return best.name()
}

fun main() {
    var accounts: [any Account] = [Cash { cents: 120 }, Piggy { coins: [50, 20] }]
    print(richest(accounts))
    accounts[1].pay_in(100)
    print(richest(accounts))
}
// output:
// cash
// piggy bank
```

</details>

## Common mistakes

- **Forgetting `any`**, `fun report(a: Account)`: `'Account' is a trait, not a type`. Write `any Account`.
- **A mixed list without its type**, `let xs = [Cash { cents: 1 }, Points { count: 2 }]`: `type mismatch: 'Cash' vs 'Points'`, with the help to write `let xs: [any Account] = …`.
- **Reading a field**, `a.cents`: `'any Account' has no field 'cents': it has the methods of 'Account'`. Give the trait a method for it.
- **Comparing two objects**: `operator '==' is not defined for 'any Account'`. Compare what their methods give.
- **Changing an element in a `for` loop**: `a` is a copy that can't be changed. Go by index, `accounts[i].pay_in(…)`.

## Summary

- `any Trait` is a value of any type with that trait; a list of them may mix types.
- A value becomes an object by itself where the type is written.
- An object has its trait's methods only, and is copied like every value.

## Look it up

[[Language/Methods-and-traits#trait-objects]], [[Language/Structs-enums-and-match#enums]].

Next: [[Tutorial/Functions-as-values]].
