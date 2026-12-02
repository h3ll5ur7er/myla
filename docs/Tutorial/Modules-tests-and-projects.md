# Modules, tests and projects

Chapter 9 of the [[Tutorial]].

## Tests next to the code

```myla
#test(3, 4)[7]
#test(-2, 2)[0] // opposites
fun add(a: int, b: int) -> int {
    return a + b
}

#test("")[0]
#test("a b  c")[3]
fun word_count(s: str) -> int {
    return s.words().len()
}

#test
fun counting_takes_any_spacing() {
    assert(word_count(" x ") == 1)
}

fun main() {
    print(add(1, 2))
}
// output:
// 3
```

`#test(arguments)[expected]` above a function is a test case: `build/myla test file.my` calls the function with the arguments and compares the result, printing `PASS  add #1`, `PASS  add #2 (opposites)` and so on. A bare `#test` on a function without parameters is a test function: it passes when it returns. `[panic("message")]` expects a failure. The same cases run natively with `myla test --native` ([[Language/Attributes-and-testing]]).

## Modules

A program can be split into files. Each file is a module; what it marks `pub` the others may import:

```myla fragment
// geometry.my
pub struct Point {
    x: int,
    y: int,
}

pub fun origin() -> Point {
    return Point { x: 0, y: 0 }
}
```

```myla fragment
// main.my, beside it
from .geometry import Point, origin
import std.math as math

fun main() {
    let p = origin()
    print(math.sqrt(16.0) + p.x as float)
}
```

`from .geometry import …` imports names from the file next to this one; `import std.math as math` a module of the standard library, used as `math.…`. The examples' folder `modules/` has a program of several modules ([[Language/Modules]]).

## Projects

For more than a few files, `myla new` makes a project:

```bash
build/myla new greeter        # greeter/myla.toml, greeter/src/main.my, a .gitignore
cd greeter
../build/myla run             # without a file: the project around the working directory
../build/myla test            # its #test cases and the test programs in tests/
../build/myla build           # build/greeter
```

`myla.toml` names the package and its dependencies, a directory (`geo = { path = "../geo" }`) or a Git repository (`json5 = { git = "https://…", tag = "v1.2.0" }`, fetched with `myla fetch` and pinned in `myla.lock`). `myla new --lib shapes` makes a library that other packages depend on ([[Getting started#projects]], [[Architecture/Project-tool]]).

Next: [[Tutorial/Files-and-errors]].
