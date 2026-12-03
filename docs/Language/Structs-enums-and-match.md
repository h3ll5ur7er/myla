# Structs, enums and match

[TOC]

## Structs

```myla
struct Point {
    x: int,
    y: int,
}

struct Pair<A, B> {
    first: A,
    second: B,
}

fun main() {
    var p = Point { x: 1, y: 2 }
    p.x = 10
    let q = p                   // a copy
    p.y = 0
    print(q.y)                  // 2
    let pr = Pair { first: "one", second: 1 }
    print(pr.first)
}
// output:
// 2
// one
```

- Fields are `name: Type`, separated by commas (newlines may follow a comma, but don't replace it); a trailing comma is fine. Types may be declared in any order.
- A literal gives every field exactly once, in any order. A generic struct's type arguments are inferred from the field values (or the expected type); `Pair<int, str> { … }` is not valid syntax.
- Structs are values: binding, passing and returning copies them (cheaply for heap-backed fields, which are copy-on-write).
- A struct can't contain itself, directly or through other structs and tuples ("would have infinite size"); put the cycle through an enum, which is boxed.

## Enums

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
    let e = Expr.Add(Expr.Num(2), Expr.Neg(Expr.Num(5)))
    print(eval(e))
}
// output:
// -3
```

- Variants have no payload or a positional payload (D32); named-field variants don't exist.
- Construct with the enum's name: `Expr.Num(1)`, `Color.Red`. Only the prelude's `Some`, `None`, `Ok` and `Err` work without it (D31), and [an implicit variant](#a-variant-by-its-name-alone) where the enum is expected.
- A generic variant without a payload (`List.Nil`, `None`) needs the expected type from context.
- **Recursive enums** are allowed: an enum that takes part in a cycle is *boxed*, stored as a pointer to a reference-counted heap cell wherever it appears inside another aggregate. This is invisible in the language; see [[Architecture/Native-backend]].

### A variant by its name alone

Where an expression starts and the context expects an enum, `.Name` and `.Name(args)` are that enum's variant (D318, [[MYLA-989]]): `Font.Title` is `.Title` as an argument for a `Font` parameter, in a `let` or `var` annotated `Font`, as a struct literal's `Font` field, after `return` in a function that returns a `Font`, assigned to a `Font` place, as an element of a `[Font]`, beside a `Font` on the other side of `==` or `!=`, and as a branch's value where another branch says the type.

```myla
#derive(Eq)
enum Align {
    Leading
    Center
    Trailing
}

enum Font {
    Body
    Sized(int)
}

struct Label {
    text: str,
    align: Align,
}

fun points(f: Font) -> int {
    return match f {
        .Body => 12
        .Sized(n) => n
    }
}

fun centered(t: str) -> Label {
    return Label { text: t, align: .Center }
}

fun main() {
    print(points(.Sized(18)))
    var a: Align = .Leading
    a = .Trailing
    print(a == .Trailing)
    print(centered("x").align != .Leading)
    let sizes: [Font] = [.Body, .Sized(9)]
    print(points(sizes[1]))
    let o: Option<int> = .Some(3)
    print(o.unwrap_or(0))
}
// output:
// 18
// true
// true
// 9
// 3
```

- **It needs the expected enum:** `let x = .Title` is an error, `'.Title' is a variant of the enum its context expects, but none is expected here`, with the fix (`write 'Font.Title'`) when one enum alone has a variant of that name.
- **Not at the start of a line:** a line that starts with `.` and a name continues the line before it (D315, [[MYLA-589]]), so `let f: Font =⏎ .Title` is one statement and `x⏎ .Title` is the field `x.Title`, never a variant. A block's first line has no line before it to continue (D315 keeps the line break after `{` and `;`), and a statement that starts there with `.` is the parse error `a statement can't start with '.'` (it would be a useless statement anyway). On one line, a block's value may be one: `if c { .Body } else { .Sized(2) }`. A match arm's line `.Red => …` is a pattern, as before.
- A generic enum takes its type arguments from the expected type (`.Some(3)` where an `Option<int>` is expected). A trait's function without `self` isn't reached this way (`.zero()`).
- **Implementation:** the parser builds `GetField(Name("%implicit"), Name)`; the checker renames the marker to the expected enum, which `fill_in` puts in place, so the interpreter and the backends see `E.Name`.

### A variant as a function value

Where a function type is expected, a variant with a payload named without arguments is the function that builds it (D319, [[MYLA-991]]): `Msg.Rename` where a `(str) -> Msg` is expected is `(s) => Msg.Rename(s)`. That holds for an argument, an annotated `let` or `var` and a struct literal's field, for the implicit form (`.Rename`, its enum the function type's result) and for the prelude's `Some`, `Ok` and `Err`, whose type arguments come from the function type.

```myla
enum Msg {
    Rename(str)
    Move(int, int)
}

fun shown(m: Msg) -> str {
    return match m {
        .Rename(s) => f"rename {s}"
        .Move(x, y) => f"move {x},{y}"
    }
}

fun send(make: (str) -> Msg, s: str) -> str {
    return shown(make(s))
}

fun main() {
    print(send(Msg.Rename, "a"))
    print(send(.Rename, "b"))
    let mv: (int, int) -> Msg = Msg.Move
    print(shown(mv(3, 4)))
    let wrap: (int) -> Option<int> = Some
    print(wrap(5).unwrap_or(0))
}
// output:
// rename a
// rename b
// move 3,4
// 5
```

- **In a generic call** the variant has its own function type, `(payload) -> Enum`, as a named function has, so it solves the call's type parameters where its parameter's function type is still open (D363, [[MYLA-1192]]): with `fun sender<T>(f: (T) -> Msg) -> Sender<T>`, `sender(Msg.Progress)` is a `Sender<int>`; so do `xs.map(Msg.Progress)`, a generic method's `cx.sender(.Progress)` (the enum read from the result the receiver fixed), a generic struct's field and a generic variant's payload. A generic enum's variant takes its type arguments from what the parameter's type knows (`apply(1, Some)` with `apply<T, U>(x: T, f: (T) -> U)`: `T` is `int`, so `Some` is `(int) -> Option<int>`); what it leaves open is the error `cannot infer type argument(s) E for 'Result.Ok' as a function: the '(int32) -> U' expected here leaves them open; …`, at the variant.

```myla
enum Msg {
    Progress(int)
    Found(str)
}

fun named<T>(f: (T) -> Msg, x: T) -> Msg {
    return f(x)
}

fun apply<T, U>(x: T, f: (T) -> U) -> U {
    return f(x)
}

fun main() {
    match named(Msg.Found, "a") {
        .Progress(n) => print(n)
        .Found(s) => print(s)
    }
    print([1, 2].map(Msg.Progress).len())
    print(apply(3, Some).unwrap_or(0))
}
// output:
// a
// 2
// 3
```

- Without an expected function type of as many parameters as the payload has values, it stays the error `variant 'Msg.Rename' takes 1 argument(s); call it like 'Msg.Rename(...)'`, with a help that says where it is a value.
- **Implementation:** the checker puts the lambda `(%v0) => Msg.Rename(%v0)` in the variant's place (`variant_value`, through `fill_in`'s `rewrites`), so the runners see an ordinary lambda.

## match

`match` is an expression (D30):

```myla
fun describe(t: (int, bool)) -> str {
    return match t {
        (0, _) => "zero"
        (n, true) if n > 100 => "big and true"
        (1, _) | (2, _) => "small"
        _ => {
            let s = "other"
            s
        }
    }
}

fun main() {
    print(describe((2, false)))
}
// output:
// small
```

- Arms are `pattern [if guard] => body`, separated by newlines or commas. A body is an expression, or a block whose final expression statement is its value. An arm that always returns (or calls `panic`/`unreachable`) doesn't need a value.
- The scrutinee is evaluated once; arms are tried top to bottom; bindings are copies.
- Used as a value, all arm values must have one type (unsuffixed integer literals adopt the type of the others).
- The arms of a `match` used as a statement need no value: an arm block may end in another `match` statement or a call ([[MYLA-59]]). In a `match` used as a value, the last expression statement of a block arm is its value.

### Patterns

| Pattern | Example | Matches |
| --- | --- | --- |
| Wildcard | `_` | Anything |
| Binding | `x` | Anything, and binds it |
| Literal | `42`, `-1`, `'a'`, `"go"`, `true` | Equal integer, `char`, `str` or `bool` (no float literals). An integer literal must be a value of the scrutinee's type: `-1` on a `uint8` or `128` on an `int8` is a type error ([[MYLA-7]]) |
| Variant | `Some(x)`, `Shape.Rect(w, h)`, `.Red`, `Red` | That variant, with payload patterns |
| Tuple | `(a, _, 0)` | A tuple of that arity |
| Struct | `Point { x: 0, y }` | A struct; `y` alone binds field `y`; unlisted fields are ignored |
| Or | `1 | 2 | 3` | Any alternative; every alternative binds the same names with the same types |

A bare name that is a payload-less variant of the scrutinee's enum is a variant test, not a binding (`Red` above).

### Exhaustiveness and redundancy

A match must cover every value, and every arm must be able to match something that the arms before it don't ([[MYLA-14]]). The checker works on the patterns as a whole, so nesting, or-patterns, tuples and structs count:

```myla
fun f(x: Option<Result<int, str>>, b: bool) -> int {
    let a = match x {
        Some(Ok(v)) => v
        Some(Err(e)) => 0
        None => 1
    }
    let c = match (x, b) {
        (None, _) => 0
        (Some(r), true) => 1
        (_, false) => 2
    }
    let d = match b {
        true | false => 3
    }
    return a + c + d
}
```

- Arms with a guard (`if …`) don't count towards covering, since the guard may fail.
- Enums, `bool`, tuples and structs can be covered by their constructors; integers, strings and `char`s only by a catch-all (`_` or a binding).
- A missing case is a type error: `non-exhaustive match on 'Option': missing variant(s) Some (add them or a '_' arm)` names the variants that aren't fully covered; for other types the message asks for a `_` arm.
- An arm that can't match anything new is a type error too: after a catch-all, when its variants are covered already, or when earlier arms cover it in any other way (`1 => …` twice, `_` after `true` and `false`).
