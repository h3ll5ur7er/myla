# Modules

A program can be split into several files. Each file is a **module**: it keeps what it declares to itself, except for what it marks `pub`, and takes what it needs from others with `import`.

[TOC]

## A program of two files

```myla fragment
// geometry.my
pub struct Point {
    x: int,
    y: int,
}

pub fun manhattan(p: Point) -> int {
    return size(p.x) + size(p.y)
}

fun size(n: int) -> int {        // only for this file
    return if n < 0 { -n } else { n }
}
```

```myla fragment
// main.my, in the same folder
from .geometry import Point, manhattan

fun main() {
    print(manhattan(Point { x: 3, y: -4 }))
}
```

`myla run main.my` finds and builds `geometry.my` by itself.

## Imports

| Write | Then use |
| --- | --- |
| `import std.math as math` | `math.sqrt(2.0)`, `math.PI` |
| `import std.math` | `std.math.sqrt(2.0)`, with the whole path |
| `from std.math import sqrt, PI` | `sqrt(2.0)`, `PI` |
| `from std.math import sqrt as root` | `root(2.0)` |
| `from .geometry import Point` | a file beside this one |
| `from ..shared.text import shout` | one folder up; each further dot goes up one more |

- Imports stand at the top level, usually at the start of the file, each on its own line.
- A path without leading dots is looked up beside the main file first, then in the packages, then in the libraries that come with Myla (`std`, `ui`).
- A folder is a package. Its main module has the folder's name: `import shapes` reads `shapes/shapes.my`. That is its only path: `import shapes.shapes` is the error `cannot import 'shapes.shapes': the module's path is 'shapes'`.
- Two names that collide are an error; rename one with `as`.
- Modules may import each other in a circle.

### Types of a module

A module's type is written with its name, `args.Spec`, `deque.Deque<int>`. To build a struct with a literal or name it in a pattern, import it with `from … import`:

```myla
import std.num as num

fun why(e: num.ParseIntError) -> str {
    return match e {
        Empty => "empty"
        InvalidDigit(at) => f"no digit at {at}"
        Overflow => "too big"
    }
}

fun main() {
    match num.parse_int32("4x") {
        Ok(n) => print(n)
        Err(e) => print(why(e))
    }
}
// output:
// no digit at 1
```

## Implicit imports

The methods of the built-in types work in every program without an import: those of `std.str`, `std.char`, `std.int`, `std.float`, `std.list`, `std.map`, `std.option` and `std.hash`. So `s.trim()`, `xs.sorted()` and `m.get_or(k, 0)` are always there.

Their plain functions still need an import: `import std.list as list`, then `list.filled(3, 0)`.

## Visibility

A declaration is private to its file unless it starts with `pub`: `pub fun`, `pub struct`, `pub enum`, `pub trait`, `pub actor`, `pub const`, `pub typealias`. The fields and methods of a public type are public with it.

A module can pass on what it imports, so that users need to know one module only:

```myla fragment
pub from .shapes import Circle, Square
pub import .geometry.vector as vector
```

### Private fields and methods

`priv` hides a single field or method from other **packages**. Use it in a library, to keep users away from the inside of a type:

```myla fragment
pub struct Stack<T> {
    priv items: [T],
}

impl<T> Stack<T> {
    fun len(self) -> int { return self.items.len() }

    priv fun grow(var self) { … }
}

pub fun new_stack<T>() -> Stack<T> {
    return Stack { items: [] }
}
```

- Outside the package, a `priv` field can't be read, changed or named in a pattern, a `priv` method can't be called, and the struct can't be built with a literal. Offer a function that builds it.
- Inside one program, all files are one package, so `priv` has no effect there.
- A `priv` method doesn't take its name from other packages. If a library has a private `total` on `[int]`, your program can have its own `total` there: each package calls its own.
- `#derive` still covers private fields.
- `priv` doesn't go on top-level declarations (they are private without `pub`), on a trait's methods, or on an actor's fields.

### Two methods with one name

A method on a built-in type, such as `[int]` or `str`, can have the name of a method in another package. Each package calls its own. What a library imports for itself takes no name from you: `std.image` uses `std.simd`, which has a `store` on lists, and this program has its own:

```myla
import std.image as image

impl [int] {
    fun store(self) -> str { return f"{self.len()} stored" }
}

fun main() {
    print([1, 2].store())
}
// output:
// 2 stored
```

It is an error where one file sees both methods. A file sees the methods of:

- its own package,
- the modules it imports, and those they pass on with `pub from` or `pub import`,
- the implicit modules.

A file that declares a method and imports a module with one of that name:

```myla error
import std.simd as simd

impl [int] {
    fun store(self) -> int { return self.len() }
}
```

```
type error: duplicate method 'store' for type '[T]'
note: 'store' for '[T]' is also defined in std.simd at …
```

Rename your method, or declare it in a file that doesn't import the other module.

A file that only calls the method finds:

| The file sees | The call finds |
| --- | --- |
| its own package's method only | that one |
| one method of a package it imports | that one |
| two of them | `ambiguous method 'total' for type '[T]': package 'scores' and package 'takings' each have one` |
| none, and one package has it | that one: a call needs no import of the method's module |
| none, and several packages have it | the same error; import the module you mean |

Two methods of traits can't share a name on one type, even in packages that don't know each other. Nor can two methods of one package.

### Internal modules

In a package, `pub` makes a declaration visible to every user of the package, even where only its own modules should use it. So a package can keep whole modules to itself. Its `myla.toml` lists either the modules it hides:

```toml
[modules]
internal = ["wire", "parts.*"]
```

or the modules it shows:

```toml
[modules]
public = ["shapes", "parts"]
```

| List | Other packages can import |
| --- | --- |
| `internal` | every module that isn't listed |
| `public` | the listed modules, and the package's root module (`geo` of the package `geo`), which needs no entry |
| none | every module |

A new module is visible with an `internal` list and hidden with a `public` one, until you list it. `public = []` leaves only the root module.

Both lists take the same patterns:

| Pattern | Names |
| --- | --- |
| `"wire"` | the module `wire` (`src/wire.my` or `src/wire/wire.my`) |
| `"parts.gear"` | the module `gear` in the folder `parts` |
| `"parts.*"` | every module below `parts`, at any depth, but not `parts` itself |

`except` takes modules out of the list again. Use it when a pattern with `.*` names a few too many:

```toml
[modules]
internal = ["parts.*"]
except = ["parts.gear"]
```

Everything below `parts` is hidden, and `parts.gear` can be imported. Beside `public` it works the other way: here everything below `parts` can be imported, but not `parts.raw`:

```toml
[modules]
public = ["parts.*"]
except = ["parts.raw"]
```

`except` takes the same patterns. It always wins over the list, wherever it stands in the table.

Another package, or a program, that imports a hidden module gets an error:

```
module error: cannot import 'geo.wire': the module is internal to package 'geo'
```

A manifest with both lists is an error, at the second one:

```
manifest error: [modules] has 'internal' or 'public', not both: list the modules other packages can't import, or those they can
```

- The package's own modules and its tests import them as before.
- A public module can pass on what others may use: `pub from .wire import Load`. Users then write `from geo import Load`.
- Paths start below the package, without its name: `"wire"`, not `"geo.wire"`. In the package itself, `myla check` reports a pattern that names no module.
- The package's `myla check` also reports an `except` pattern that no pattern of the list covers: `except = ["wire"]` beside `internal = ["parts.*"]`. The root module can't be taken out of a `public` list.
- `except` without `internal` or `public` is an error.
- Editors don't offer internal modules outside their package.
- Outside the package, an error message names what a public module passes on by that module: `geo.Point`, not `wire.Point`.

`priv` hides a member of a type, `internal` a whole module. A library usually has one public module, named as the package, and keeps the rest internal: `public = []` says just that.

## Packages (dependencies)

A package is a folder of modules that several programs can use. A project lists its packages in `myla.toml` ([[Getting started#projects]]):

```toml
[dependencies]
geo = { path = "../geo" }
json5 = { git = "https://github.com/example/json5-myla.git", tag = "v1.2.0" }
```

| Import | File, with the package `geo` in `../geo` |
| --- | --- |
| `import geo` | `../geo/src/geo.my` |
| `from geo.shapes import Circle` | `../geo/src/shapes.my` |

Without a project, name the package on the command line: `myla run app.my --package geo=libs/geo`.

- Inside a package, modules import each other with dots: `from .shapes import Circle`.
- A file or folder of the program with the package's name is an error.

### A package's name

A package is called what its `myla.toml` says (`[package] name`), else like its folder. `--package name=dir` gives it a name directly. A name starts with a letter and has only letters, digits and `_`; `std` is taken. A folder such as `my-shapes` is no valid name, so set one in its `myla.toml`.

### Parts a program can be built without

A package can let programs leave parts of it out, to make them smaller. Such a part is called a feature. Your project turns one off in its `myla.toml`:

```toml
[features]
ui.automation = false
ui.locale_de_ch = false
```

- Every feature is on until you turn it off. The UI library's are listed in [[Language/UI-library#leaving-parts-out]].
- For one build, or without a project, use the flag, which wins over `myla.toml`: `myla build --feature ui.automation=false`. This way a release can be smaller while your tests keep everything.
- All commands follow the setting: `run`, `test`, `interp`, `check` and `build`.
- Only the `[features]` of the project you build count, not those of its packages.
- A name that doesn't exist is an error: `the package 'ui' has no feature 'ui.automaton'`, with the names there are.

To offer a feature in your own package, declare a public `bool` constant in its module `features` (`src/features.my`) and ask it where the part starts:

```myla fragment
// src/features.my
pub const GRIDS: bool = true
```

```myla fragment
// src/geo.my
from .features import GRIDS

pub fun kinds() -> [str] {
    if GRIDS { return ["points", "grids"] }
    return ["points"]
}
```

A program that says `geo.grids = false` is built without the first `return` and without everything only that part uses. The value in the file must be `true` or `false`, and the `if` must ask the constant itself: a copy in a `let` is looked at when the program runs, and nothing is left out.

## Names from Myla's own libraries

- `std` is reserved: a program can't have a folder `std` or a file `std.my` beside its main file.
- `ui` is the UI library. A program may have its own `ui` folder or `ui.my`; then `import ui` means that one. If an import from the library fails with `module 'ui' does not export …`, look for such a file.

## Pitfalls

- **`import std.math`, then `math.sqrt`**: `unknown name 'math'`. Add `as math`.
- **`module 'geometry' does not export 'size'`**: `declarations are private unless marked 'pub'`. Mark it.
- **`cannot import 'std.rt': the module is internal to the standard library`**: it isn't for programs. Look for what you need in [[Language/Standard-library]].
- **`cannot import 'std.json': the module is now 'std.data.json'`**: the module has moved. Write the name it gives. When it is a `std.locale_…` in a module that `myla i18n gen` wrote, run `myla i18n gen` again.
- **`from m import *`**: `expected an imported name, found '*'`. List the names.
- **`import geometry` for a file in a subfolder**: the path starts at the main file's folder. For a neighbour of the current file, write `.geometry`.
- **`args.Spec { … }`**: `unknown function 'args.Spec'`. A literal needs `from std.args import Spec`.
- **`use`, `mod`, `#include`**: the only form is `import`.

## See also

[[Getting started#projects]], [[Language/Standard-library]], [[Language/Attributes-and-testing]], the lesson [[Tutorial/Modules-and-packages]].
