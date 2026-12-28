# Structs, enums and match

With `struct` and `enum` you make your own types. A struct has several parts at once: a point has an `x` **and** a `y`. An enum is one of several kinds: a shape is a circle **or** a rectangle. `match` finds out which, and takes values apart.

[TOC]

## Structs

```myla
struct Point {
    x: int,
    y: int,
}

fun main() {
    var p = Point { x: 1, y: 2 }
    let q = p          // a copy
    p.x = 10
    print(f"{p.x} {q.x}")
}
// output:
// 10 1
```

- Fields are `name: Type`, separated by commas.
- A literal names the type and every field, in any order.
- Fields are read with a dot, and changed with one when the variable is a `var`.
- Assigning or passing a struct copies it. Changing the copy leaves the original alone.
- A struct can be generic: `struct Pair<A, B> { first: A, second: B }`. The literal is written without the types: `Pair { first: 1, second: "one" }`.
- A struct can't contain itself; put the inner one in a list or behind an enum.

Functions that belong to a struct are methods: [[Language/Methods-and-traits]].

## Enums

```myla
enum Shape {
    Circle(float),
    Rect(float, float),
    Dot,
}

fun area(s: Shape) -> float {
    return match s {
        Circle(r) => 3.14 * r * r
        Rect(w, h) => w * h
        Dot => 0.0
    }
}

fun main() {
    print(area(Shape.Rect(2.0, 3.5)))
    print(area(Shape.Dot))
}
// output:
// 7
// 0
```

- The kinds are called variants. A variant may carry values, its payload, by position. For named parts, let it carry a struct.
- Build one with the enum's name and a dot: `Shape.Circle(1.0)`, `Shape.Dot`. Only `Some`, `None`, `Ok` and `Err` go without.
- Variants are separated by commas or line breaks.
- An enum lists all its kinds in one place. For a list that types written later can join, use a trait object, `any Shape` ([[Language/Methods-and-traits#trait-objects]]).
- An enum can be generic (`enum Tree<T> { … }`) and can contain itself:

```myla
enum Expr {
    Num(int),
    Add(Expr, Expr),
    Neg(Expr),
}

fun eval(e: Expr) -> int {
    return match e {
        Num(n) => n
        Add(a, b) => eval(a) + eval(b)
        Neg(x) => -eval(x)
    }
}

fun main() {
    print(eval(Expr.Add(Expr.Num(2), Expr.Neg(Expr.Num(5)))))
}
// output:
// -3
```

### A variant by its name alone

Where the enum is known from the place, the name can be left out: `.Dot` instead of `Shape.Dot`.

```myla
#derive(Eq)
enum Align {
    Left
    Center
}

struct Label {
    text: str,
    align: Align,
}

fun show(text: str, align: Align) -> str {
    return if align == .Center { f"  {text}" } else { text }
}

fun main() {
    print(show("title", .Center))
    let label = Label { text: "body", align: .Left }
    print(show(label.text, label.align))
}
// output:
//   title
// body
```

- It works for a parameter, a field, a variable with a written type, a `return`, an assignment, the elements of a list, and beside `==`.
- `let a = .Left` doesn't say which enum: `'.Left' is a variant of the enum its context expects, but none is expected here`.
- It can't begin a line, because a line that starts with `.name` continues the one before.

### A variant as a function

A variant with a payload can be passed where a function is expected; it builds the variant:

```myla
enum Msg {
    Rename(str)
    Quit
}

fun send(make: (str) -> Msg, text: str) -> str {
    return match make(text) {
        Rename(name) => "renamed to " + name
        Quit => "bye"
    }
}

fun main() {
    print(send(Msg.Rename, "a"))
    print(send(.Rename, "b"))
    print([1, 2].map(Some).len())
}
// output:
// renamed to a
// renamed to b
// 2
```

## match

`match` compares a value with patterns, from top to bottom, and takes the first that fits.

```myla
fun describe(point: (int, int)) -> str {
    return match point {
        (0, 0) => "the origin"
        (x, 0) => f"on the x axis at {x}"
        (x, y) if x == y => "on the diagonal"
        (1, _) | (2, _) => "near the left"
        _ => {
            let (x, y) = point
            f"at {x}, {y}"
        }
    }
}

fun main() {
    print(describe((3, 0)))
    print(describe((5, 5)))
    print(describe((4, 9)))
}
// output:
// on the x axis at 3
// on the diagonal
// at 4, 9
```

- An arm is `pattern => result`. The result is an expression, or a block whose last expression is its value. Arms are separated by line breaks or commas.
- `if` after the pattern is a guard: the arm counts only when the condition holds too.
- `|` lists alternatives; all of them must bind the same names.
- As a value, all arms give the same type. A `match` can also stand alone as a statement; then its arms needn't give anything (`_ => {}`).

### Patterns

| Pattern | Example | Fits |
| --- | --- | --- |
| anything | `_` | every value |
| a name | `n` | every value, and names it |
| a literal | `42`, `-1`, `'a'`, `"go"`, `true` | that value (no floats) |
| a variant | `Some(x)`, `Rect(w, _)`, `.Dot`, `Shape.Dot` | that variant; the parts are patterns again |
| a tuple | `(a, _, 0)` | a tuple whose parts fit |
| a struct | `Point { x: 0, y }` | a struct whose fields fit; `y` alone names the field; fields left out don't matter |
| alternatives | `1 \| 2 \| 3` | any of them |

There are no patterns for ranges, floats or lists; use a guard: `n if n >= 10 => …`.

### Every case covered

A `match` must have an arm for every possible value. The checker says what is missing:

```text
type error: non-exhaustive match on 'Shape': missing variant(s) Dot (add them or a '_' arm)
```

- Enums, `bool`, tuples and structs can be covered case by case. Numbers, characters and strings always need a `_` or a name at the end.
- An arm with a guard doesn't count as covering its pattern.
- An arm that can never be reached, because the ones before it take everything, is an error as well.

Leave out the `_` arm on your own enums where you can: when you add a variant, the checker then shows every `match` to update.

## Pitfalls

- **A misspelt variant catches everything.** In `match e { Red => …, Gren => … }`, `Gren` isn't a variant, so it is a new name for any value. The checker warns of a name so close to a variant's: `'Gren' is no variant of 'Color' but a new name, which matches every value here`. Write `.Green` with the dot: a misspelt one is then an error, however far off it is.
- **`Shape::Circle(1.0)`**: `expected newline, ';' or '}', found ':'`. Use a dot.
- **`Circle(1.0)` without the enum**: `unknown function 'Circle'`. Write `Shape.Circle(1.0)` or `.Circle(1.0)`.
- **`Point { x, y }`** as a literal: there is no shorthand; write `Point { x: x, y: y }`. In a pattern it does exist.
- **A forgotten comma between fields**: `expected '}', found 'y'`.
- **`if p == Point { x: 1 } { … }`**: the `{` is taken for the body. Put the literal in parentheses.
- **`print(p)`** of a struct: `print() cannot print a value of type 'Point'`. Print its fields, or implement `Format` ([[Language/Methods-and-traits#printing-your-own-type]]).

## See also

[[Language/Methods-and-traits]], [[Language/Statements#if-let-while-let]], [[Language/Generics]], the lessons [[Tutorial/Structs-and-methods]] and [[Tutorial/Enums-and-match]].
