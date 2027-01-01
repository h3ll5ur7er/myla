# Functions and closures

A function is a named piece of code that takes values and gives one back. Functions are values too: you can keep one in a variable, pass it to another function, or write one on the spot as a lambda.

[TOC]

## Functions

```myla
fun clamp(x: int, lo: int, hi: int) -> int {
    if x < lo { return lo }
    if x > hi { return hi }
    return x
}

fun shout(text: str) {
    print(text.to_upper() + "!")
}

fun main() {
    print(clamp(15, 0, 10))
    shout("done")
}
// output:
// 10
// DONE!
```

- Parameters have types, and names that differ; the result type follows `->`. Without it, the function gives nothing back.
- A result is always handed back with `return`.
- Functions stand at the top level of a file, in any order, and can call themselves and each other.
- Arguments are passed by value: a function can't change its caller's variables. Parameters can't be changed; copy one into a `var` to work on it. To change a value in place, use a method with `var self` ([[Language/Methods-and-traits]]).
- To give back several values, return a tuple or a struct.

### Default values

Trailing parameters can have a default, which a call may leave out:

```myla
fun connect(host: str, port: int = 80, retries: int = 3) -> str {
    return f"{host}:{port}, {retries} tries"
}

fun main() {
    print(connect("example.org"))
    print(connect("example.org", 8080))
    print(connect("example.org", retries: 1))
}
// output:
// example.org:80, 3 tries
// example.org:8080, 3 tries
// example.org:80, 1 tries
```

- The default is evaluated at each call. It can't use the other parameters or `self`.
- In a generic function a parameter whose type is a type parameter can have a default too: [[Language/Generics#defaults]].
- A trait's methods can't have defaults, and neither can a parameter with a type parameter inside its type, such as `[T]`.
- A function kept in a variable has lost its defaults and takes every argument.

### Named arguments

An argument can be written `name: value`, with the parameter's name. Positional ones come first, named ones after them in any order. Naming lets you skip any parameter with a default.

```myla
fun slider(value: float, lo: float = 0.0, hi: float = 1.0, step: float = 0.1) -> str {
    return f"{value} in {lo}..{hi} by {step}"
}

fun main() {
    print(slider(50.0, hi: 100.0))
    print(slider(value: 0.25, step: 0.05))
}
// output:
// 50 in 0..100 by 0.1
// 0.25 in 0..1 by 0.05
```

Built-in methods such as `xs.push(v)`, variants, and functions kept in a variable take arguments by position only. Renaming a parameter changes every call that names it.

### A trailing block

When the last parameter is a function, a block after the call is that argument:

```myla
fun repeat(times: int, body: () -> ()) {
    for i in 0..times { body() }
}

fun fold(xs: [int], start: int, step: (int, int) -> int) -> int {
    var acc = start
    for x in xs { acc = step(acc, x) }
    return acc
}

fun main() {
    repeat(2) {
        print("hi")
    }
    print(fold([1, 2, 3], 0) { (acc, x) => acc + x })
}
// output:
// hi
// hi
// 6
```

- The block starts on the line of the call. One expression alone is the function's value; otherwise write `return`.
- If the function takes parameters, the block is one lambda that names them.
- For a generic function, write the types of the block's parameters, `{ (n: int) => … }`, or the call's type arguments, `f<int>() { (n) => … }`, when no other argument says them.
- With no other arguments the parentheses can go: `twice { 3 }`.
- In the head of an `if`, `while`, `for` or `match`, put the whole call in parentheses.

### A collecting block

When the last parameter is a list, the block collects its elements. This is how the UI library builds a window's content:

```myla
fun menu(title: str, items: [str]) -> str {
    return title + ": " + items.join(", ")
}

fun main() {
    let admin = true
    print(menu("File") {
        "New"
        "Open"
        if admin { "Delete all" }
        for n in 1..3 { f"Recent {n}" }
    })
}
// output:
// File: New, Open, Delete all, Recent 1, Recent 2
```

- Each expression of the element type is added; a list of them adds its elements.
- `if`, `for`, `while` and `match` inside collect too; `let` and `var` work as usual.
- `return`, `?`, `await` and assignments to outside variables aren't allowed inside.
- An empty one after a bare name would be a struct literal: write `vstack() { }`.

## Function values

```myla
fun apply_twice(f: (int) -> int, x: int) -> int {
    return f(f(x))
}

fun inc(x: int) -> int { return x + 1 }

fun main() {
    print(apply_twice(inc, 1))                // a function by its name
    print(apply_twice((x) => x * 3, 1))       // a lambda
    let area = (w: int, h: int) => w * h
    print(area(3, 4))
    let sign = (x: int) => {
        if x < 0 { return "minus" }
        return "plus"
    }
    print(sign(-2))
}
// output:
// 3
// 9
// 12
// minus
```

- `(int) -> int` is the type of a function; `() -> ()` that of one that takes and gives nothing.
- A lambda is `(parameters) => expression`, or `(parameters) => { statements }` with `return`. The parentheses are always there.
- The types of a lambda's parameters can be left out when it is passed where a function type is expected. The result type is never written.
- Generic functions and methods can't be used as values. Wrap the call: `(p: Point) => p.length()`.
- A function in a field is called like a method: `button.on_click(3)`.

### Captures

A lambda can use the variables around it. It keeps **copies** of their values from the moment it is made:

```myla
fun adder(k: int) -> (int) -> int {
    return (x: int) => x + k
}

fun main() {
    let add5 = adder(5)
    print(add5(10))
    var n = 1
    let show = () => print(n)
    n = 2
    show()
}
// output:
// 15
// 1
```

A captured variable can't be changed inside the lambda, and changing the original later doesn't reach the copy. To add something up over a list, use `fold` or a loop; to share state between tasks, an actor ([[Language/Concurrency#actors]]).

## Pipelines, composition and partial application

`x |> f(y)`, `f >> g` and `f(_, y)` are on [[Language/Expressions-and-operators#pipelines-composition-partial-application]].

## Pitfalls

- **`fun f(x) { … }`**: `expected ':', found ')'`. Every parameter needs a type.
- **No `return`**: `function 'f' may finish without returning a 'int32'`. The last expression isn't returned by itself.
- **`x => x + 1`**: `expected ')', found '=>'`. Write `(x) => x + 1`.
- **`let f = (x) => x + 1`**: `cannot infer the type of lambda parameter 'x'; annotate it (e.g. 'x: int')`.
- **Counting in a lambda**, `() => { n += 1 }`: `a lambda can't change 'n', a variable it captures: it holds a copy of its own`. Return the new value instead.
- **A function inside a function**: `expected an expression, found 'fun'`. Move it to the top level, or use a lambda.
- **A name taken by the built-ins**: `print`, `len`, `push`, `format`, `assert` and the other built-in names can't be used for your functions.

## See also

[[Language/Methods-and-traits]], [[Language/Generics]], [[Language/Standard-library/List]] for `map`, `filter` and `fold`, the lessons [[Tutorial/Functions]] and [[Tutorial/Functions-as-values]].
