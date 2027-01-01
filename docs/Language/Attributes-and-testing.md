# Attributes and testing

An attribute is a note to the tools, written as `#name` on the line above a declaration. The most used one is `#test`: it checks a function each time you run `myla test`. This page also covers constants, `assert` and `panic`, warnings, and what a runtime error looks like.

[TOC]

## Attributes

| Attribute | Goes on | Means |
| --- | --- | --- |
| `#test(args)[expected]` | a function or method | a test case: called with `args`, it must return `expected` |
| `#test` | a function without parameters | a test function: it passes when it returns |
| `#derive(Eq, Hash, Ord, Json, Toml)` | a struct or enum | writes these traits ([[Language/Methods-and-traits#derived-traits]]) |
| `#main` | a function without parameters | the program starts here instead of at `main` |
| `#allow(name)` | a function, method or `impl` | silences a [warning](#warnings-and-allow) |
| `#track_caller` | a function or method | its errors point at [the line that called it](#track_caller) |
| `#preview` | a function that returns a view | shown by the editor as a [preview](#preview) |

Any other name is an error: `unknown attribute '#inline'`.

## #test

```myla
#test(3, 4)[7]
#test(-1, 1)[0] // opposites cancel out
fun add(a: int, b: int) -> int {
    return a + b
}

fun main() {
    print(add(1, 2))
}
// output:
// 3
```

`myla test file.my` runs the cases and reports each:

```text
PASS  add #1
PASS  add #2 (opposites cancel out)

2/2 passed.
```

A wrong result shows both values: `FAIL  add #1: expected 7, got 8`. Then the exit status is 1.

- The arguments and the expected value are literals, constants, and structs, enums and lists built from them.
- Several cases can stand above one function. A comment on the line names the case.
- Only the cases of the named file run, not those of the modules it imports. In a project, `myla test` runs all files.
- `myla run` and `myla build` ignore tests.
- What a case prints is shown only when it fails.
- `--only text` runs the cases whose function name contains the text; `--list` lists them.
- A case may take 60 seconds; `--timeout 5` changes that.

A method's case gives the value it is called on first:

```myla
struct Counter {
    n: int,
}

impl Counter {
    #test(Counter { n: 2 }, 3)[5]
    fun plus(self, k: int) -> int {
        return self.n + k
    }
}
```

Generic functions, methods of generic types, and methods of actors can't have cases. Test them in a test function.

### Expected failures

A case can expect the program to stop:

```myla
from std.process import exit

#test(4, 2)[2]
#test(1, 0)[panic("division by zero")]
fun div(a: int, b: int) -> int {
    return a / b
}

#test()[exit(3)]
fun leaves() {
    exit(3)
}

fun main() {}
```

The message must match exactly; the status is a number from 0 to 255.

### Test functions

When a check needs more than one line, write a function with a bare `#test`:

```myla
import std.test as test
import std.fs as fs
from std.fs import IoError

#test
fun writes_and_reads() -> Result<(), IoError> {
    let dir = test.temp_dir()
    fs.write_to_file(dir + "/a.txt", "hello")?
    test.expect_eq(fs.read_to_string(dir + "/a.txt")?, "hello")
    return Ok(())
}

#test
fun lists_compare() {
    test.expect([3, 1, 2].sorted() == [1, 2, 3])
}

fun main() {}
```

- It passes when it returns. It fails on a runtime error, a failed `assert` or expectation, and `exit`.
- It may return a `Result`; then an `Err` fails it, so `?` is a way to say "this must work".
- `std.test` has `expect`, `expect_eq`, `expect_ne`, `fail`, and `temp_dir()`, a folder that is removed after the case ([[Language/Standard-library/Test]]).
- Tests share nothing. Build what a test needs inside it, or in a function it calls.

### When a case fails

The case ends at the failure, its `defer` blocks run, and the next case starts. The first failure is the one reported.

### Async cases

`#test` works on an `async fun`, with or without arguments. The tasks the case starts end with it. Test an actor from such a function:

```myla
import std.test as test

actor Counter {
    n: int,
}

impl Counter {
    fun add(var self, k: int) -> int {
        self.n += k
        return self.n
    }
}

#test
async fun counts() {
    let c = Counter { n: 0 }
    let first = await c.add(2)
    test.expect_eq(await c.add(3), 5)
}

fun main() {}
```

### Integration tests in a project

In a project, `myla test` also runs the files in `tests/`:

- A file that ends with `// output:` lines is a **test program**. It runs, and must print exactly these lines. Before them, `// input:` gives what it reads, `// exit: 2` the status it must end with, `// stderr:` how its error output must begin.
- Any other file is a file of `#test` cases.

```myla fragment
// tests/greets.my
from std.io import stdin
from names import polite

fun main() {
    var input = stdin()
    match input.read_line() {
        Ok(Some(name)) => print("hi " + polite(name))
        _ => print("nobody")
    }
}
// input:
// bob
// output:
// hi Bob
```

To test the project's own program from outside, run it: `test.program()` is its path ([[Language/Standard-library/Test]]).

### Native runs

`myla test` interprets the cases. `myla test --native` builds them and runs the machine code, each case in a process of its own; `--target` does it for another system. The reports are the same. A native case that fails doesn't run its `defer` blocks.

`myla test` takes several files, `myla test a.my b.my`, and prints each file's report under a line `== a.my`. With `--native` it builds them together, which is much faster than one after the other when they import the same large library. A file that doesn't compile is reported on its own; the others still run.

## Constants

```myla
const WIDTH: int = 80
const HALF: int = WIDTH / 2
const NAME: str = "myla"

fun main() {
    print(f"{NAME} {HALF}")
}
// output:
// myla 40
```

A `const` is a named value for the whole file, or for others with `pub`. Its type is required. It must be a number, `bool`, `char` or `str` that can be computed before the program runs, from literals, other constants and operators. Lists, structs and function calls don't work; write a function that returns the value. A number that doesn't fit the type, a division by zero and a shift by the type's width or more are errors when the program is checked.

There are no global variables. Pass values as arguments, or keep them in a struct.

## assert, panic, unreachable

| Call | Does |
| --- | --- |
| `assert(cond)`, `assert(cond, "message")` | stops the program when `cond` is false |
| `panic("message")` | stops the program |
| `unreachable()` | stops the program; marks a place that can't be reached |

They are for mistakes in the program, not for things that can happen, such as a missing file: for those, return a `Result`. Nothing can catch a panic.

`panic` and `unreachable` never come back, so a function may end with them.

## Runtime errors

A runtime error stops the program with a message on the error output and the status 1:

```text
runtime error: list index 3 out of bounds (len 3)
  --> shop.my:8:13
```

| Message | Cause |
| --- | --- |
| `integer overflow` | a number too big or small for its type (not checked in a plain `myla build`) |
| `division by zero`, `modulo by zero` | `/` or `%` by 0, integers only |
| `list index 5 out of bounds (len 2)` | `xs[i]` outside the list; for strings `string index …` |
| `map key 'b' not found` | `m[k]` of a missing key |
| `pop from an empty list` | `xs.pop()` |
| `index out of bounds` | a negative bound in a slice |
| `a slice bound inside a character` | a string cut in the middle of a character |
| `slice step is zero` | `xs[::0]` |
| `string range 2..9 out of bounds (len 5)` | `sb.append(s, start, end)` outside the string |
| `invalid char: 55296 is not a Unicode scalar value` | a number `as char` that is no character |
| `shift amount out of range` | shifting by the type's width or more |
| `assertion failed`, or your message | `assert`, `panic`, `expect` |
| `stack overflow` | a recursion that is too deep |
| `every task waits for another one` | tasks that all wait for each other |
| `out of memory` | |

`myla interp` also shows the source line.

## Warnings and #allow

A warning doesn't stop anything; it points at code that is probably wrong.

| Name | Warns about |
| --- | --- |
| `unused_result` | a `Result` that nobody looks at |
| `reentrancy` | an actor's field changed after an `await`, based on what was read before it ([[Language/Concurrency#state-can-change-during-an-await]]), or by an awaited method that works on a copy ([[Language/Concurrency#awaiting-a-method-of-a-field]]) |
| `early_defer` | a `become` that hands on what a `defer` block uses before the call starts ([[Language/Statements#a-defer-before-a-become]]) |
| `primitive` | calls of the library's internal functions, whose names start with `__` |

`#allow(unused_result)` above a function, method or `impl` silences one there. Errors can't be allowed.

A pattern's name that is nearly a variant's (`Gren => …` for `Green`) and a line that starts with `-` are warned of too. These have no name for `#allow`: write what you meant.

### A dropped Result

```myla
import std.fs as fs
from std.fs import IoError

fun save(path: str) -> Result<(), IoError> {
    fs.write_to_file(path, "kept")?      // passes the error on
    return Ok(())
}

fun main() {
    match save("note.txt") {
        Ok(()) => print("saved")
        Err(e) => print(f"not saved: {e}")
    }
    let _ = fs.remove_file("note.txt")   // on purpose: an error doesn't matter here
}
// output:
// saved
```

Without `let _ =`, the last line would give `this 'Result' is dropped: an error would go unnoticed`.

## #track_caller

A function that checks its arguments can blame its caller:

```myla
#track_caller
fun percent(p: int) -> float {
    assert(p >= 0 && p <= 100, f"a percentage is 0 to 100, not {p}")
    return p as float / 100.0
}

fun main() {
    print(percent(40))
}
// output:
// 0.4
```

With `percent(140)`, the error names the line of that call, not the line of the `assert`. Only `assert`, `panic` and `unreachable` are affected. It can't go on async functions, actors' methods or a trait's methods, and such a function can't be used as a value. A trait's function without `self` may have it, as each call names its type.

## #preview

`#preview` shows a view of the [[Language/UI-library]] in the editor, without starting the program:

```myla
import ui
from ui import View, vstack, text

#preview
fun label() -> View {
    return text("A label")
}

#preview("Two lines, small", width: 200, height: 120, scale: 2)
fun lines() -> View {
    return vstack {
        text("first")
        text("second")
    }
}

fun main() {}
```

- The function has no parameters and returns a `View`, or a `Preview` (`ui.preview(model, deps)`) that runs the whole app.
- All arguments are optional: a title, then `width`, `height` and `scale`. Without them the window is 320 by 240.
- The VS Code extension shows the previews of the open file; `myla preview file.my --list` lists them ([[Getting started#myla-preview]]).

## Pitfalls

- **`expect_eq` on lists**: it needs a type that can be printed. Write `test.expect(got == want)`.
- **`#test(2)["4"]`** on a function that returns an `int`: `'#test' expected value type mismatch: expected 'int32', found 'str'`.
- **`const X = 1`**: `expected ':' (a const requires an explicit type), found '='`.
- **`[panic("division")]`** doesn't match `division by zero`: the whole message is compared.
- **A test that passes alone and fails natively**, or the other way round, often depends on the order of tasks or on files left behind. Use `test.temp_dir()`.

## See also

[[Language/Standard-library/Test]], [[Language/Statements]], the lesson [[Tutorial/Testing]].
