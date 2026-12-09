# Functions and closures

[TOC]

## Functions

```myla
fun clamp(x: int, lo: int, hi: int) -> int {
    if x < lo { return lo }
    if x > hi { return hi }
    return x
}

fun main() {
    print(clamp(15, 0, 10))
}
// output:
// 10
```

- Parameter and result types are always written; a function without `-> T` returns the unit value `()`, the same as one declared `-> ()` (D140): its type is `(…) -> ()`, and `return ()` may end it.
- Parameters are immutable inside the body, and arguments are passed by value.
- Functions may be declared in any order and may recurse.
- Calls give the declared arguments, each of the parameter's type; trailing parameters with a default value may be left out ("Default values" below).
- A top-level name can't reuse a built-in function's name (`print`, `len`, `push`, …).
- Every path must return a value ([[Language/Statements]]).


### Default values

A function's or method's trailing parameters may have default values (`port: int = 80`), and a call may leave out a suffix of them (D136, [[MYLA-255]]). The caller evaluates each default it leaves out, at each call, so a default may be any expression of the parameter's type that doesn't name another parameter: a constant, a call, a literal. A positional call leaves out only the last parameters; with [named arguments](#named-arguments) any parameter with a default can be left out.

```myla
fun connect(host: str, port: int = 80, retries: int = 3) -> str {
    return f"{host}:{port}, {retries} tries"
}

fun main() {
    print(connect("example.org"))
    print(connect("example.org", 8080))
    print(connect("example.org", 8080, 5))
    let f = connect
    print(f("x", 1, 1))
}
// output:
// example.org:80, 3 tries
// example.org:8080, 3 tries
// example.org:8080, 5 tries
// x:1, 1 tries
```

- **Defaults belong to the declaration,** not to the function's type: a function value of `connect` is a `(str, int, int) -> str` and takes every argument, and a partial application lists every position (`connect(_, 8080, 3)`).
- **Errors:** a parameter without a default after one with a default; a default of another type; one that names another parameter, `self` included (a method's default can't read its receiver: it is evaluated by the caller, before the call); a default on a parameter whose type mentions a type parameter, which the caller couldn't evaluate; defaults on a trait's methods, as a call through a bound can't know an implementation's. Too few or too many arguments say how many the function takes (`expects 1 to 3 argument(s)`).
- **`#test`** cases give every argument.
- **Implementation:** once the program is checked, every call that leaves arguments out gets its defaults (the checker's `fill_in`), so the interpreter and every backend see each call whole; `become`'s word rule counts them (D131).

### Named arguments

An argument may be written `name: value`, with its parameter's name (D317, [[MYLA-987]]). Positional arguments come first, named ones after them in any order, and a parameter with a default may be left out wherever the arguments after it are named.

```myla
fun slider(value: float, lo: float = 0.0, hi: float = 1.0, step: float = 0.0) -> str {
    return f"{value} in {lo}..{hi} by {step}"
}

struct Pen {
    width: int,
}

impl Pen {
    fun line(self, x: int, y: int, dashed: bool = false) -> str {
        return f"{self.width}px to {x},{y}, dashed {dashed}"
    }
}

fun main() {
    print(slider(0.5, hi: 100.0, step: 1.0))
    print(slider(value: 0.25, step: 0.05))
    print(Pen { width: 2 }.line(y: 4, x: 3))
}
// output:
// 0.5 in 0..100 by 1
// 0.25 in 0..1 by 0.05
// 2px to 3,4, dashed false
```

- **The name is the parameter's**: there are no separate labels, so renaming a parameter changes the calls that name it. A method of a concrete type is called with its own declaration's names; a method or function reached through a type parameter's bound (`s.area(scale: 2)` with `S: Shape`) with the trait's.
- **Order of evaluation:** the call stands for the positional call with every argument in its parameter's place, the defaults it leaves out included, and the arguments are evaluated in that order: `f(b: g(), a: h())` runs `h()` first.
- **Only declarations have names:** a function value, a variant, a builtin (`xs.push(v)`) and a partial application (`f(_, 2)`) take their arguments by position, and `#test` cases give every argument in order.
- **Errors:** a name the callee has no parameter of (`function 'f' has no parameter 'd'`, with a near name suggested), an argument given twice (by position and by name, or named twice), a positional argument after a named one, and a parameter without a default that no argument gives (`function 'f' needs an argument for parameter 'a'`).
- **Implementation:** the parser keeps a named argument as `Binary("%named", name, value)`; the checker, which knows the callee, records the call in its parameters' order (`positional_args`) and `fill_in` puts that call in its place, so the interpreter and the backends never see a name.

### A trailing block

A block on the call's line after its argument list is the call's last argument (D320, [[MYLA-990]]). Where the last parameter has a function type, `f(args) { body }` is `f(args, () => body)`: a block that is one expression is the lambda's value, any other block its body (with `return` for a value), and an async function type makes it an async lambda. A function type with parameters takes a block that is one lambda, which names them: `each(xs) { (x) => print(x) }`. Without other arguments the parentheses may be left out, `twice { 3 }`.

```myla
fun twice(f: () -> int) -> int {
    return f() + f()
}

fun section(title: str, body: () -> ()) {
    print(f"[{title}]")
    body()
}

fun fold(xs: [int], start: int, step: (int, int) -> int) -> int {
    var acc = start
    for x in xs {
        acc = step(acc, x)
    }
    return acc
}

fun main() {
    let k = 20
    print(twice() { k + 1 })
    print(twice { 3 })
    section("totals") {
        let n = fold([1, 2, 3], 0) { (acc, x) => acc + x }
        print(n)
    }
}
// output:
// 42
// 6
// [totals]
// 6
```

- **Where it isn't one:** in the head of an `if`, `while`, `for` or `match` and in a guard, where `{` starts the body, as for a struct literal: wrap the call in parentheses, `if (twice { 1 }) == 2 { … }`. After a name alone, `{ }` and `{ name: …` start a struct literal (`Point { x: 1, y: 2 }`); after an argument list any block is the trailing one.
- **The last parameter's:** with defaults before it, the block still goes to the last parameter and the defaults are filled (`later("t") { "made" }` with `fun later(tag: str, sep: str = ": ", make: () -> str = nothing)`). Where a named argument gives the last parameter, the block is the last parameter no argument gives: `alert_button("Yes", role: .Default) { … }` gives `alert_button(title, action, role)` its action (D421).
- **A method's:** `x.on_tap { … }` calls a method with only a trailing block, its parentheses left out as a name's are (D430). `{ name: …` after `x.name` is no block but a struct literal after a qualified name, which Myla hasn't: the error says to import the type's name.
- **An action block:** where the parameter is lib/ui's `Action`, the block is an action block, `action { … }` ([[Language/UI-library#a-views-own-state-view-declarations-and-uilocal]], D421): `button("+") { cx.send(.Add) }`; in a `view`, it assigns the view's state.
- **Errors:** a block whose parameter isn't a function (`a block after a call is its last argument, a function or a list, but 'int32' is expected there`), a block for a function type with parameters that doesn't name them (`the block is a function of 1 parameter(s): write them first, '{ (a) => … }'`), a block after a builtin.
- A block's lambda captures as any lambda does (by value, D93): it can't assign the caller's variables.
- **Implementation:** the parser keeps the block as the argument `Binary("%block", _, lambda)`; the checker, which knows the parameter's type, makes it the lambda (`infer_block_arg`) and `fill_in` puts it in place, so the interpreter and the backends see an ordinary call with a lambda.

### A collecting block

Where the last parameter is a list `[T]`, a trailing block collects (D321, [[MYLA-990]]): each expression statement of type `T` is added to the list, one of type `[T]` adds its elements, one without a value (`print(…)`) stays a statement, and `let`, `var`, assignments, `if`, `for`, `while` and `match` are ordinary statements whose blocks collect too. The list is the argument.

```myla
enum View {
    Text(str)
    Stack([View])
}

fun text(s: str) -> View {
    return View.Text(s)
}

fun vstack(spacing: int = 0, children: [View] = []) -> View {
    return View.Stack(children)
}

fun count(v: View) -> int {
    return match v {
        Text(s) => 1
        Stack(cs) => {
            var n = 0
            for c in cs {
                n += count(c)
            }
            n
        }
    }
}

fun main() {
    let tags = ["a", "b", "c"]
    let big = true
    let page = vstack(spacing: 8) {
        text("title")
        if big {
            text("big")
        }
        for t in tags {
            text(t)
        }
        [text("x"), text("y")]
    }
    print(count(page))
}
// output:
// 7
```

- **Not a function's body:** `return` and `become` in a collecting block are errors (`a collecting block can't 'return'`), so the rule that every path of a value-returning function returns is untouched by it; `?`, `await`, and a `break` or `continue` aimed at a loop around the call can't leave it either (`a collecting block can't use '?': it gives the list, not a function's result`, `a collecting block can't 'await': …`, `a collecting block can't 'break' out of a loop around it`, [[MYLA-1000]]). A `defer` inside runs when its block ends, as anywhere.
- **It reads, it doesn't assign:** the block is evaluated as a lambda's body, so it captures the variables around it by value (D93) and can't assign them (`a collecting block can't change 'count': it reads the variables around it`); its own `let`s and `var`s are its own.
- A container whose children come last and has options with defaults before them gives the children a default too (`children: [View] = []`), as D136 asks of a parameter after one with a default; `vstack(spacing: 8) { … }` then fills `spacing` by name and the children by the block.
- After a name alone, `{ }` is a struct literal: an empty collection is written `vstack() { }`.
- **Implementation:** the checker makes the block the call `((%list0) => { var %list = %list0; …; return %list })([])`, each expression statement `%collect(x)`, which it turns into `%list.push(x)`, `%list.extend(x)` or `x` once `x`'s type is known (`collecting_block`, `infer_collect`); `fill_in` puts that in place, so the runners see an ordinary call of a lambda.

## Function values

```myla
fun twice(f: (int) -> int, x: int) -> int {
    return f(f(x))
}

fun inc(x: int) -> int { return x + 1 }

fun main() {
    let add = (a: int, b: int) => a + b
    let k = 10
    let add_k = (x: int) => x + k          // captures k by value
    let square = (x: int) => {
        let y = x * x
        return y
    }
    print(twice(inc, 1))                   // a fun as a value
    print(twice(add_k, 1))
    print(twice((x) => x * 3, 1))          // parameter type from the expected type
    print(add(2, 3) + square(4))
}
// output:
// 3
// 21
// 9
// 21
```

- A **lambda** is `(params) => expression` or `(params) => { block }`. Parameter types may be left out when the lambda is passed where a function type is expected; otherwise they're required. The result type is inferred from the body (for a block, from its `return`s).
- A non-generic top-level `fun` can be used as a value. Generic functions can't.
- **Captures are by value** (D48): a lambda copies every outer variable it uses when it is created. Captured values are immutable inside the lambda: assigning to one, to a field or element of one, or changing it with `push`, `pop`, `remove`, `append` or a `var self` method is an error (`a lambda can't change 'x', a variable it captures: it holds a copy of its own`, D93). Changing the original afterwards doesn't affect the copy. To share state between functions or tasks, use an actor. By-reference capture (`ref`) is a planned extension (D15).
- A function value is called like a function. Calling through a struct field works too: `handler.on_event(x)` (or `(handler.on_event)(x)`), when `on_event` is a field of function type; no method may then have its name (D178, [[MYLA-406]]), while a field that holds no function may share a method's ([[Language/Methods-and-traits#methods]]). A field of a type parameter's type that holds a function where a method has its name is reached by binding it first, `let g = c.get`, then `g(5)`: the call `c.get(5)` is then an error (D178).
- Closures and plain functions have the same type; the representation is a pair of a code pointer and a reference-counted environment (D49, [[Architecture/Native-backend]]).

## Pipelines, composition and partial application

`x |> f(y)`, `f >> g` and `f(_, y)` are described with the operators: [[Language/Expressions-and-operators]]. All three are rewritten into calls and lambdas before running.
