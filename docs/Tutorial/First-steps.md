# First steps

Chapter 1 of the [[Tutorial]]. Build the toolchain first ([[Getting started]]): `scripts/bootstrap.sh` makes `build/myla`.

## A program

```myla
fun main() {
    print("Hello from Myla!")
}
// output:
// Hello from Myla!
```

Save it as `hello.my` and run it with `build/myla run hello.my`, or compile it with `build/myla build hello.my -o hello` and run `./hello`: a static binary, no runtime to install. A program starts at `main`. A newline ends a statement; there are no semicolons to write.

## Names and values

```myla
fun main() {
    let name = "Ada"          // immutable
    var count = 1             // mutable
    count += 2
    let ratio: float = 0.75   // a type written out
    let big: int64 = 5_000_000_000
    print(f"{name} {count} {ratio} {big}")
}
// output:
// Ada 3 0.75 5000000000
```

- `let` names a value that never changes; `var` one that may. Most names are `let`.
- Every value has a type, usually inferred. `int` is a 32-bit integer (`int32`), `float` a 64-bit float (`float64`); the others are spelt out: `int8` … `int64`, `uint8` … `uint64`, `float32`, `bool`, `char`, `str`.
- `f"…{expr}…"` puts values into a string.
- Nothing converts by itself. An integer literal never becomes a float (write `2.0`), and an `int64` and an `int` don't add until you say `as`:

```myla
fun main() {
    let small = 2
    let big: int64 = 40
    print(big + small as int64)
}
// output:
// 42
```

Overflow is an error, not a surprise: `build/myla run` stops with `runtime error: integer overflow` ([[Language/Types]]).

## Functions

```myla
fun square(n: int) -> int {
    return n * n
}

fun greet(name: str, punct: str = "!") -> str {
    return "Hello, " + name + punct
}

fun main() {
    print(square(7))
    print(greet("Grace"))
    print(greet("Linus", "?"))
}
// output:
// 49
// Hello, Grace!
// Hello, Linus?
```

Parameters have types, the result type follows `->`, and a function that returns a value says `return`: there is no implicit last value. A parameter can have a default.

Next: [[Tutorial/Control-flow]].
