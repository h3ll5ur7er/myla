# Statements

Statements are the steps of a function: they make variables, change them, decide and repeat. Each stands on its own line, or several on one line with `;` between them ([[Language/Lexical-structure#statements-and-lines]]).

[TOC]

## Bindings

A binding gives a value a name. `let` makes one that never changes, `var` one that can.

```myla
fun main() {
    let name = "Ada"
    var age = 36
    age = 37
    let height: float32 = 1.7   // with its type
    let (x, _) = (3, 4)         // the parts of a tuple; _ skips one
    print(f"{name} {age} {height} {x}")
}
// output:
// Ada 37 1.7 3
```

- Every binding has a value from the start. The type is worked out from it; write one when you want another (`let n: int64 = 0`) or when the value doesn't say it (`let xs: [int] = []`).
- `let` covers the whole value: no field, element or method can change it. For that, use `var`.
- A name lives until the end of its block. An inner block may use the name again for something else; the same block may not declare it twice.
- `let _ = e` evaluates `e` and drops the value.

## Assignment

`place = value` changes a `var`, one of its fields or one of its elements:

```myla
struct Point { x: int, y: int }

fun main() {
    var p = Point { x: 1, y: 2 }
    p.x = 10
    var grid = [[0, 0], [0, 0]]
    grid[1][0] = 5
    var ages = ["ann": 31]
    ages["bob"] = 27
    ages["ann"] += 1
    print(f"{p.x} {grid[1][0]} {ages["ann"]}")
}
// output:
// 10 5 32
```

`+=`, `-=`, `*=`, `/=`, `%=`, `&=`, `|=`, `^=`, `<<=` and `>>=` combine an operator with an assignment: `x += 2` is `x = x + 2`, with the place evaluated once.

An assignment is a statement, not a value: `a = b = 0` isn't allowed. The elements of a tuple can't be assigned.

## if / else

```myla
fun sign(n: int) -> str {
    if n < 0 {
        return "negative"
    } else if n == 0 {
        return "zero"
    } else {
        return "positive"
    }
}

fun main() {
    print(sign(-3))
    let n = 7
    let half = if n % 2 == 0 { n / 2 } else { (n + 1) / 2 }
    print(half)
}
// output:
// negative
// 4
```

- The condition is a `bool` and needs no parentheses; the braces are required.
- Used as a value, an `if` needs an `else`, and all branches give the same type. A branch may have statements before its last expression, which is its value.
- A struct literal in the condition goes in parentheses: `if p == (Point { x: 0, y: 0 }) { … }`. The same holds in the heads of `while`, `for` and `match`.

## if let / while let

`if let` runs its block when a value matches a pattern, and gives the parts names:

```myla
fun find(xs: [int], want: int) -> Option<int> {
    for i in 0..xs.len() {
        if xs[i] == want { return Some(i) }
    }
    return None
}

fun main() {
    if let Some(i) = find([4, 7, 9], 7) {
        print(f"at {i}")
    } else {
        print("not there")
    }
    let at = if let Some(i) = find([4, 7, 9], 5) { i } else { -1 }
    print(at)
}
// output:
// at 1
// -1
```

`while let P = e { … }` repeats as long as `e`, evaluated again before each round, matches `P`.

## let-else

`let P = e else { … }` takes a value apart or leaves. After it, the names are there for the rest of the block, without nesting:

```myla
fun first_word(s: str) -> Option<str> {
    let words = s.words()
    if words.len() == 0 { return None }
    return Some(words[0])
}

fun greet(line: str) -> str {
    let Some(name) = first_word(line) else {
        return "nobody"
    }
    return "Hello, " + name
}

fun main() {
    print(greet("Ada Lovelace"))
    print(greet(""))
}
// output:
// Hello, Ada
// nobody
```

The `else` block must leave: with `return`, `break`, `continue`, `become`, or a call that never comes back such as `panic`. The pattern is one variant (`Some(x)`, `Ok(v)`, `Shape.Rect(w, h)`), perhaps with alternatives.

## Loops

```myla
fun main() {
    var n = 3
    while n > 0 {
        n -= 1
    }
    for i in 0..5 {
        if i == 1 { continue }   // on to the next round
        if i == 4 { break }      // out of the loop
        print(i)
    }
}
// output:
// 0
// 2
// 3
```

What `for` can walk:

| `for … in` | Visits |
| --- | --- |
| `a..b` | the whole numbers from `a` up to, not including, `b` |
| a list | its elements |
| a string | its characters (`char`) |
| a map | its keys, in the order they were added |
| `m.items()` | pairs: `for (key, value) in m.items()` |
| an iterator | what its `next` gives ([[Language/Methods-and-traits#iterators]]) |

- A tuple of names takes each element apart: `for (i, x) in …`, `for ((a, b), _) in …`.
- The loop variable can't be changed.
- The loop walks what it was given at the start. Adding to the list inside the loop adds no rounds.
- To count down or in steps, use a `while`, or compute from the loop variable (`let k = 10 - i`).
- For an endless loop write `while true { … }`.
- `break` and `continue` belong to the innermost loop. To leave two loops, put them in a function and `return`.

## return

`return value` ends the function with a result, `return` one without. `return a, b` returns the tuple `(a, b)`.

A function with a result must return on every way through it. The checker accepts an ending in `return`, `become`, `panic`, `unreachable`, `process.exit`, or an `if … else` or `match` whose every branch does so. A loop never counts, so put something after it:

```myla
fun first_even(xs: [int]) -> int {
    for x in xs {
        if x % 2 == 0 { return x }
    }
    return -1
}

fun main() {
    print(first_even([1, 4]))
}
// output:
// 4
```

Where the end can't be reached, write `unreachable()`.

## defer

`defer { … }` runs its block when the surrounding block is left, however that happens: at its end, by `return`, `?`, `break` or `continue`, or by a `become`, before its call starts. Use it to clean up.

```myla
fun work(ok: bool) -> str {
    print("open")
    defer { print("close") }
    if !ok { return "failed" }
    print("working")
    return "done"
}

fun main() {
    print(work(true))
    print(work(false))
}
// output:
// open
// working
// close
// done
// open
// close
// failed
```

- Several run in reverse order: the last `defer` first. One that wasn't reached doesn't run.
- It sees the variables as they are when it runs.
- It can't `return`, `await`, use `?`, or leave a loop around it.
- When the program ends by a failure (`panic`, a runtime error) or `process.exit`, deferred blocks don't run.

## become

`become f(args)` is a `return f(args)` that doesn't use up the stack: the function is finished before the call starts. A recursion written with it can go on forever.

```myla
fun count_down(n: int, steps: int) -> int {
    if n == 0 { return steps }
    become count_down(n - 1, steps + 1)
}

fun main() {
    print(count_down(100000, 0))
}
// output:
// 100000
```

- It calls a function, a method or a function value whose result type is the function's own. A built-in function or a variant won't do, and no `?` may follow.
- What it calls and what it passes may be made in the function that ends: a lambda, a struct, a list.
- A method with `var self` can only be called on `self`.
- A function or method called by its name takes six arguments (a struct counts one for each field), and more only when the function that ends received as many. In a generic function that depends on the type: `myla check` accepts the `become`, and `myla build` refuses it for a type with too many fields. A function value and an object's method take any number, and so does every call from a lambda.
- In a lambda, the lambda's result type must be known: pass the lambda where a function type is expected, or write the type of its variable.
- It doesn't work in a `defer` block.

### A `defer` before a `become`

The function ends before the call starts, so its `defer` blocks run before the call too. A block that closes something the call still needs closes it too early:

```myla
struct File { name: str }

impl File {
    fun close(self) { print("close " + self.name) }
}

fun show(f: File) -> int {
    print("show " + f.name)
    return 1
}

fun early(f: File) -> int {
    defer { f.close() }
    become show(f)                  // warning: 'f' is handed on …
}

fun late(f: File) -> int {
    defer { f.close() }
    return show(f)
}

fun main() {
    print(early(File { name: "a" }) + late(File { name: "b" }))
}
// output:
// close a
// show a
// show b
// close b
// 2
```

The checker warns: `'f' is handed on by this 'become', but a 'defer' that uses it runs before the call starts`. Write `return`, or let the block with the `defer` end before the `become`. There is no warning when the call gets only numbers and strings of it, or when the block only prints. If the order is what you want, write `#allow(early_defer)` above the function.

In an async function, write `become await f(args)`. It works for every awaited call and has no limit on arguments: [[Language/Concurrency#become-await]].

It works on a trait object too ([[Language/Methods-and-traits#trait-objects]]), also on one the function has just made. So each state of a machine can be a type of its own that picks the next:

```myla
trait State {
    fun step(self, n: int) -> str
}

struct Red { rounds: int }
struct Green { rounds: int }

impl State for Red {
    fun step(self, n: int) -> str {
        if n == 0 { return f"red after {self.rounds} rounds" }
        let next: any State = Green { rounds: self.rounds }
        become next.step(n - 1)
    }
}

impl State for Green {
    fun step(self, n: int) -> str {
        if n == 0 { return "green" }
        let next: any State = Red { rounds: self.rounds + 1 }
        become next.step(n - 1)
    }
}

fun main() {
    print(Red { rounds: 0 }.step(100000))
}
// output:
// red after 50000 rounds
```

A function with more than one recursive call can say what comes next with a function value. Each `become` below leaves one step and takes the rest along, so a tree of any depth is walked:

```myla
enum Tree { Leaf(int), Node(Tree, Tree) }

fun sum(t: Tree, next: (int) -> int) -> int {
    match t {
        Leaf(n) => { become next(n) }
        Node(l, r) => {
            become sum(l, (a) => {
                become sum(r, (b) => { become next(a + b) })
            })
        }
    }
}

fun main() {
    var tree = Tree.Leaf(1)
    for i in 0..20000 { tree = Tree.Node(tree, Tree.Leaf(1)) }
    print(sum(tree, (total) => total))
}
// output:
// 20001
```

Without `become`, a recursion that is too deep ends with `stack overflow`.

## Expression statements

Any expression can be a statement; usually it is a call. Its value is dropped. When that value is a `Result`, the checker warns, because an error would go unnoticed; write `let _ = f()` to drop it on purpose ([[Language/Attributes-and-testing#a-dropped-result]]).

## The entry point

A program starts at `fun main()`. It takes no parameters and returns nothing.

- Another function can be the start when it is marked `#main`. A program has one entry point, and only the main file's counts.
- `async fun main()` starts a program that uses tasks ([[Language/Concurrency]]).
- Read arguments with `process.args()`, end with a status with `process.exit(code)` ([[Language/Standard-library/Process]]).
- Running a file without one gives `no entry point: define '#main' or a function named 'main'`.

## Pitfalls

- **`let x = 1`, then `x = 2`**: `cannot assign to an immutable binding (declare it with 'var')`. The same message comes for a parameter; copy it first: `var n = n0`.
- **`let xs = [1]`, then `xs.push(2)`**: `push() needs a mutable list (declare it with 'var')`.
- **`if n { … }`** with a number: `if condition must be 'bool', found 'int32'`. Write `if n != 0`.
- **`0..=5`** for "up to and including": write `0..6`. A range can't be kept in a variable either.
- **`for (k, v) in m`**: a map gives its keys only. Write `m.items()`.
- **`while let Some(x) = xs.pop()`**: `pop` gives the element itself and fails on an empty list. Write `while xs.len() > 0 { let x = xs.pop() … }`.
- **`fun f() -> int { 1 }`**: `function 'f' may finish without returning a 'int32'`. The `return` is always written.
- **A statement outside a function**: `expected a declaration (…), found 'let'`. Put it in `main`, or make it a `const` ([[Language/Attributes-and-testing#constants]]).

## See also

[[Language/Expressions-and-operators]], [[Language/Structs-enums-and-match]], the lessons [[Tutorial/Variables]], [[Tutorial/Decisions]] and [[Tutorial/Loops]].
