# Modules

Modules are resolved by the loader before type checking ([[Architecture/Module-loader]]). These are its rules (D17, D22, D54, D57, D73, D76); it differs from the retired Python loader only in edge cases ([[Architecture/Module-loader]]).

[TOC]

## Files and packages

- A `.my` file is a **module**; a directory is a **package**.
- A package can have a root module named after it: `geometry/geometry.my` is what `import geometry` means. It defines the package's public surface with `pub` imports (there is no implicit re-export).
- A file and a directory with the same name in one folder (`util.my` and `util/`) make an import of that name ambiguous: a module error.
- The **project root** is the directory of the entry file. In a project with a `myla.toml` ([[Architecture/Project-tool]], D73), the project commands load files under `src/` with `src/` as their project root, nested ones included; the loaders take the root as a parameter for that ([[Architecture/Module-loader]]).

## Import forms

```
import a.b.c                 // binds the full path: use a.b.c.member
import a.b.c as c            // binds c
from a.b import x, y as z    // binds x and z
from .sibling import f       // relative to this file's directory
from ..parent.m import g     // one directory up; ... goes two up, and so on
pub from .shapes import Circle         // re-export an item
pub import .geometry.vector as vector  // re-export a module (needs `as`)
```

- Without leading dots, a path is looked up under the project root first, then in the [packages](#packages-dependencies), then in the standard library. `std` is reserved: a folder `std/` or a file `std.my` at the program's root is an error at the import that reaches it, however it is written (`from .std.x import f` too), so that a program's own module is never named as the library's and gets none of its privileges (D255, [[MYLA-584]]). A folder named `std` below the root (`sub/std/`) is a folder like any other.
- `ui` is the UI library beside the standard library ([[MYLA-1181]], D350 as proposed): `import ui.app as app` and `from ui.view import View` are looked up in the library root's `ui/` only, the directory `--stdlib` or `MYLA_STDLIB` names or the copy the tools carry, as `std.*` is, so nothing is fetched. A folder `ui/` or a file `ui.my` at the program's root is refused at the import that reaches it, as `std` is, and so is a package named `ui`. Its modules have none of the standard library's privileges: they are read and checked whole as the program's own modules are, they get the implicit modules below, and a raw-memory primitive is an error in them.
- `from a.b import c` resolves `c` as a module (`a/b/c.my`) before looking for an item `c` exported by `a.b`.
- Imports must be explicit; there are no wildcards. A name that collides with another name in the module is an error: rename it with `as`.
- Import cycles are allowed.
- A module bound with `import` is used only as `m.member`; it isn't a value. Patterns and struct literals name another module's types brought in with `from … import`.
- In a type, `m.T` names the type `T` that the module bound as `m` exports, the same type `from … import T` binds (D170, [[MYLA-371]]): `fun cli() -> args.Spec`, `let e: num.ParseIntError = …`, `[args.Spec]`, `deque.Deque<int>`. A module bound by its whole path (`import std.deque`) is written so too, `std.deque.Deque<int>`, and so is a module a module re-exports (`shapes.dq.Deque<int>` after `pub import .deque as dq` in `shapes`). A name that isn't a module bound in the file is an error (`unknown module 'geo' in the type 'geo.Point'`), and so is a type the module doesn't export (`module 'std.args' does not export a type 'Option'`) or a member that isn't a type (`'args.parse' is a function of module 'std.args', not a type`). A bound and an impl's trait name a module's trait the same way, `T: json.ToJson`, `impl json.ToJson for P` ([[MYLA-398]], [[Language/Methods-and-traits#bounds]]).

```myla
import std.num as num

fun why(e: num.ParseIntError) -> str {
    return match e {
        Empty => "empty"
        InvalidDigit(i) => f"no digit at {i}"
        Overflow => "too big"
    }
}

fun main() {
    let r: Result<int32, num.ParseIntError> = num.parse_int32("4x")
    match r {
        Ok(v) => print(v)
        Err(e) => print(why(e))
    }
}
// output:
// no digit at 1
```
- A segment of a module path is a name or a primitive type's keyword (`bool`, `str`, `int8` … `uint64`), so `import std.str as s` and `from std.str import f` work ([[MYLA-320]]); an alias is a name, so `import std.str as str` is a parse error. (`int`, `char` and `float` are names anyway.)

## Implicit imports

The modules of the standard library that give the built-in types their methods, `std.str`, `std.char`, `std.int`, `std.float` (D199), `std.list`, `std.option` and `std.map`, are part of every program without an `import` (D164, [[MYLA-320]]), and so is `std.hash`, for the `Hasher`'s methods and the `Hash` impls of the built-in types (D163, [[MYLA-313]]): `s.trim()`, `xs.sorted()` and `m.get_or(k, 0)` work in a file that imports nothing. std.float, with the std.math it imports, is loaded only where a module of the program calls a method of one of its names or has an impl on a float type, so it costs a program that doesn't nothing (D258, [[Architecture/Module-loader]]).

- They are loaded as if the program imported them, so their `impl` blocks' methods are there. They bind no name: a public function of one is reached only through an explicit import (`from std.str import f`), and a program may declare a name of theirs for itself.
- An explicit import of one (`import std.str as s`) still works: it names the same module, loaded once.
- A program's own method of the same name on the same type is a duplicate, `duplicate method 'trim' for type 'str'`, at the program's method, with a note naming the standard library's module and the place of its method.
- The modules of `std` don't get them: each imports what it uses, which `myla check lib/std/<module>.my` and the module's own `#test` cases check, as they load the module without the implicit ones. A program whose entry file is a module of the standard library (as `myla check` and `myla test` of such a file have) is one of them.
- A standard library without one of them (an older `--stdlib` directory) goes without it, silently.
- What a program doesn't call costs nothing in its binary: code generation starts at `main` and compiles only the functions and methods it reaches. Their `#test` cases are left out unparsed (`myla test` of the module's own file runs them). Checking their methods costs every program about 25 ms (2026-11-07, `8705818`), most of it std.int's ([[MYLA-320]] has the measurements).

## Packages (dependencies)

A build can have packages: libraries, each with a name and a directory, given as `--package name=dir` to the commands that compile (`run`, `test`, `build`, `check` and `repl` of `build/myla`; D73 (6), D76, [[MYLA-92]]); the project commands of `build/myla` compute them from `myla.toml` ([[Architecture/Project-tool]], [[MYLA-94]]). A package `geo` with directory `G` behaves as if `G` were a directory `geo/` in the project root:

| Import | File |
| --- | --- |
| `import geo` | `G/geo.my`, the package's root module |
| `from geo.shapes import Circle` | `G/shapes.my` |
| `import geo.curves.round as round` | `G/curves/round.my` (or the package root `G/curves/round/round.my`) |

- An import without dots resolves its first segment: `std` and `ui` in the library root only; a package's name in that package only; anything else in the project root, then the standard library.
- A project file or directory named like a package (`geo.my` or `geo/` in the project root) is an error when the package is imported: `'geo' is a dependency and cannot be shadowed by a project file or directory`.
- Inside a package, modules import each other relatively (`from .shapes import Circle`): an absolute `import shapes` is looked up in the project being built. Every package is visible to every module of the build, so packages can import each other by name.
- A package can't be named `std` or `ui`; a name is an ASCII letter, then ASCII letters, digits and `_`, and not a keyword; a name may be given once; the directory must exist. `--package geo` without `=` is an error.
- A package's modules are named as if the directory were `geo/` in the project root (`geo$shapes$Circle`), whatever the directory's path ([[Architecture/Module-loader]]).

```bash
build/myla run app/main.my --package geo=geo/src --package fmt=fmt/src
build/myla build app/main.my --package geo=geo/src --package fmt=fmt/src -o app/app
```

## Visibility

Declarations are private to their file unless marked `pub`: `pub fun`, `pub struct`, `pub enum`, `pub trait`, `pub const`, `pub typealias`. Fields and methods have no visibility of their own: a public struct's fields are readable wherever the struct is, and an `impl` follows its type.

## Example

`examples/modules/` uses each form:

```
examples/modules/
├── main.my             from .geometry import Point, manhattan
│                       from .text import shout
│                       import .geometry as geo      (then geo.manhattan(p))
├── text.my             pub from .text_impl import shout   (a façade re-export)
├── text_impl.my        pub fun shout(…)
└── geometry/
    └── geometry.my     the package root: pub struct Point, pub fun manhattan, private fun abs
```

```bash
build/myla run examples/modules/main.my    # 7, done!, 7
```
