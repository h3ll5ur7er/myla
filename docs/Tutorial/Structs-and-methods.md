# Structs and methods

Lesson 11 of the [[Tutorial]].

A person has a name and an age, a book a title and a number of pages. Values that belong together can be one value: a struct. You design your own type, give its parts names, and add functions that work on it.

## Making a type

```myla
struct Book {
    title: str,
    pages: int,
}

fun main() {
    let book = Book { title: "Momo", pages: 304 }
    print(book.title)
    print(f"{book.title} has {book.pages} pages")
}
// output:
// Momo
// Momo has 304 pages
```

- `struct Book { … }` describes the type: its fields, each with a type, separated by commas. It stands outside `main`. By convention a type's name starts with a capital.
- `Book { title: "Momo", pages: 304 }` makes a value. Every field must be given.
- `book.title` reads a field.

In a `var`, fields can change: `book.pages = 310`.

## Structs in lists and functions

A struct is a type like any other:

```myla
struct Book {
    title: str,
    pages: int,
}

fun is_long(b: Book) -> bool {
    return b.pages > 300
}

fun main() {
    let shelf = [
        Book { title: "Momo", pages: 304 },
        Book { title: "The Little Prince", pages: 96 },
    ]
    for b in shelf {
        if is_long(b) { print(b.title) }
    }
}
// output:
// Momo
```

## Methods

`is_long` belongs to books. As a **method** it can be called on one, `b.is_long()`, the way you call `text.len()`. Methods stand in an `impl` block ("implementation"):

```myla
struct Account {
    owner: str,
    balance: int,
}

impl Account {
    fun is_empty(self) -> bool {
        return self.balance == 0
    }

    fun describe(self) -> str {
        return f"{self.owner} has {self.balance} euros"
    }

    fun deposit(var self, amount: int) {
        self.balance += amount
    }
}

fun main() {
    var account = Account { owner: "Ann", balance: 0 }
    print(account.is_empty())
    account.deposit(50)
    account.deposit(20)
    print(account.describe())
}
// output:
// true
// Ann has 70 euros
```

- The first parameter is `self`: the value the method is called on. In `account.describe()`, `self` is `account`.
- A method that changes the value says `var self`. It can only be called on a `var`.

## Making values

There is no special "constructor". When building a value takes some work, write a function for it:

```myla
struct Account {
    owner: str,
    balance: int,
}

fun open_account(owner: str) -> Account {
    return Account { owner: owner, balance: 0 }
}

fun main() {
    let a = open_account("Bob")
    print(f"{a.owner}: {a.balance}")
}
// output:
// Bob: 0
```

## Copies again

Assigning a struct copies it, as with numbers and lists. The two are independent:

```myla
struct Point {
    x: int,
    y: int,
}

fun main() {
    let a = Point { x: 1, y: 1 }
    var b = a
    b.x = 9
    print(f"{a.x} {b.x}")
}
// output:
// 1 9
```

## Comparing

`==` works on a struct once you ask for it, with `#derive(Eq)` above it:

```myla
#derive(Eq)
struct Point {
    x: int,
    y: int,
}

fun main() {
    print(Point { x: 1, y: 2 } == Point { x: 1, y: 2 })
}
// output:
// true
```

`#derive(Eq, Hash)` also allows it as the key of a map or an element of a set.

## Try it

1. Make a struct `Rect` with a width and a height, and methods `area` and `is_square`.
2. Add a method `grow(var self, by: int)` that makes both sides longer.

<details><summary>Solution</summary>

```myla
struct Rect {
    width: int,
    height: int,
}

impl Rect {
    fun area(self) -> int { return self.width * self.height }

    fun is_square(self) -> bool { return self.width == self.height }

    fun grow(var self, by: int) {
        self.width += by
        self.height += by
    }
}

fun main() {
    var r = Rect { width: 3, height: 3 }
    print(r.is_square())
    r.grow(1)
    print(r.area())
}
// output:
// true
// 16
```

</details>

## Common mistakes

- **A missing comma** between fields: `expected '}', found 'pages'`.
- **A missing field**: `missing field(s) in 'Book' literal: pages`.
- **`self.balance += 1` with plain `self`**: `cannot assign to an immutable binding`. Write `var self`.
- **Forgetting `self.`** inside a method: `unknown name 'balance'`.
- **`print(book)`**: `print() cannot print a value of type 'Book'`. Print the fields; lesson 14 shows how to teach a type to print itself.

## Summary

- `struct Name { field: type, … }` makes a type, `Name { field: value, … }` a value.
- Methods stand in `impl Name { … }` and take `self`, or `var self` to change it.
- `#derive(Eq)` gives `==`.

## Look it up

[[Language/Structs-enums-and-match#structs]], [[Language/Methods-and-traits#methods]].

Next: [[Tutorial/Enums-and-match]].
