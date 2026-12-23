# Modules and packages

Lesson 17 of the [[Tutorial]].

When a program grows, one file becomes hard to read. You split it into **modules**, one file for each topic. A **project** keeps them together, and **packages** let you use code that others wrote.

## Two files

Put these two files in one folder. The first is a module about circles:

```myla fragment
// circle.my
const PI: float = 3.14159

pub fun area(radius: float) -> float {
    return PI * square(radius)
}

fun square(x: float) -> float {
    return x * x
}
```

The second uses it:

```myla fragment
// main.my
from .circle import area

fun main() {
    print(f"{area(2.0):.2}")
}
```

`myla run main.my` prints `12.57`.

- `pub` ("public") lets other files use a function. `square` and `PI` have no `pub`: they stay inside `circle.my`.
- `from .circle import area` takes `area` from the file `circle.my`. The dot means "beside this file".

## Two ways to import

```myla
import std.math as math
from std.math import sqrt

fun main() {
    print(math.sqrt(16.0))
    print(sqrt(25.0))
    print(f"{math.PI:.4}")
}
// output:
// 4
// 5
// 3.1416
```

- `import std.math as math` makes the whole module available as `math`.
- `from std.math import sqrt` takes single names, separated by commas.

The first shows where a name comes from, the second is shorter. `std.…` are the modules of the standard library.

## Types from another module

`pub` works on structs, enums, traits and constants too:

```myla fragment
// shapes.my
pub struct Rect {
    width: float,
    height: float,
}

impl Rect {
    fun area(self) -> float { return self.width * self.height }
}
```

```myla fragment
// main.my
from .shapes import Rect

fun main() {
    print(Rect { width: 2.0, height: 3.0 }.area())
}
```

The fields and methods come along with the type.

## A project

For anything bigger than a few files, let Myla make a project:

```text
$ myla new greeter
created package 'greeter' in greeter/
$ cd greeter
$ myla run
Hello from greeter!
```

| | |
| --- | --- |
| `myla.toml` | the project's name, version and dependencies |
| `src/main.my` | the program; put its other modules beside it |
| `build/` | what Myla builds; you can always delete it |

Inside the project, `myla run`, `myla test`, `myla check` and `myla build` need no file name. `myla build` puts the finished program into `build/greeter`.

## Using a package

A package is a project that offers modules instead of a program. `myla new --lib shapes` makes one. To use it, name it in your `myla.toml`:

```toml
[dependencies]
shapes = { path = "../shapes" }
json5 = { git = "https://github.com/example/json5-myla.git", tag = "v1.2.0" }
```

`path` is a folder on your machine, `git` an address; `myla fetch` downloads the latter. In the code:

```myla fragment
import shapes

fun main() {
    print(shapes.greeting("you"))
}
```

## Try it

Make a project `converter`. In `src/temperature.my`, write a public function `to_fahrenheit(celsius: float) -> float` (multiply by 9, divide by 5, add 32). Use it in `src/main.my` to print a table from 0 to 30 in steps of 10.

<details><summary>Solution</summary>

```myla fragment
// src/temperature.my
pub fun to_fahrenheit(celsius: float) -> float {
    return celsius * 9.0 / 5.0 + 32.0
}
```

```myla fragment
// src/main.my
from .temperature import to_fahrenheit

fun main() {
    for i in 0..4 {
        let c = i as float * 10.0
        print(f"{c:>4} C = {to_fahrenheit(c):>4} F")
    }
}
```

</details>

## Common mistakes

- **`module 'circle' does not export 'square'`**: `(declarations are private unless marked 'pub')`. Add `pub`, or don't use it from outside.
- **`import std.math`, then `math.sqrt`**: `unknown name 'math'`. Write `import std.math as math`.
- **`from circle import area`** without the dot looks beside the main file. That works from `main.my`, but not from a file in a subfolder.

## Summary

- Every file is a module; `pub` opens a name to others.
- `import m as x` takes a module, `from m import a, b` takes names; a leading dot means "beside this file".
- `myla new` makes a project; `myla.toml` lists the packages it uses.

## Look it up

[[Language/Modules]], [[Getting started#projects]].

Next: [[Tutorial/Testing]].
