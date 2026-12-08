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

- Without leading dots, a path is looked up under the project root first, then in the [packages](#packages-dependencies), then in the library root (the directory `--stdlib` or `MYLA_STDLIB` names, or the copy the tools carry, which holds `std/` and `ui/`). Each place is asked for the whole path: a folder of the program that hasn't the module doesn't stop the search, so with the program's own `ui/views.my`, `import ui.views` is the program's and `import ui.app` the library's.
- `std` is reserved: a folder `std/` or a file `std.my` at the program's root is an error at the import that reaches it, however it is written (`from .std.x import f` too), so that a program's own module is never named as the library's and gets none of its privileges (D255, [[MYLA-584]]); `std.*` is looked up in the library root only, and no package may be named `std`. A folder named `std` below the root (`sub/std/`) is a folder like any other.
- `ui` is the UI library beside the standard library ([[MYLA-1181]], D350): `import ui.app as app` and `from ui.view import View` reach the library root's `ui/`, so nothing is fetched. Its modules have none of the standard library's privileges: they are read and checked whole as the program's own modules are, they get the implicit modules below, and a raw-memory primitive is an error in them. `ui` is not reserved (the owner's decision of 2026-12-03): it is looked up as any name, so a program's own `ui/` folder or `ui.my`, and a package named `ui`, are allowed, and a module of theirs with the full name of a library module (a program's `ui.my` against the facade `ui`, its `ui/theme.my` against `ui.theme`) is the one the program's imports reach. The library's modules import each other relatively (`from .view import View`), so inside the library a program's module never replaces one of the library's: both can be in one program, as two modules. A module is the library's by where it was found, not by its name: the program's own `ui/x.my` is a module of the program like any other. When an error follows from such an import, a name the program's module doesn't have, the error says so, and where the library has the name:

```
module error: module 'ui' does not export 'text' (declarations are private unless marked 'pub')
  --> main.my:1:1
  |
1 | from ui import text
  | ^^^^^^^^^^^^^^^^^^^
note: 'ui' here is this program's ui.my; the UI library's 'text' is in 'ui.view'
```

  Where only the module the program's hides has the name, the note says that it can't be reached under this name and to rename the program's file.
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

A build can have packages: libraries, each with a name and a directory, given as `--package name=dir` (or `--package dir`, [named by its folder](#a-packages-name)) to the commands that compile (`run`, `test`, `build`, `check` and `repl` of `build/myla`; D73 (6), D76, [[MYLA-92]]); the project commands of `build/myla` compute them from `myla.toml` ([[Architecture/Project-tool]], [[MYLA-94]]). A package `geo` with directory `G` behaves as if `G` were a directory `geo/` in the project root:

| Import | File |
| --- | --- |
| `import geo` | `G/geo.my`, the package's root module |
| `from geo.shapes import Circle` | `G/shapes.my` |
| `import geo.curves.round as round` | `G/curves/round.my` (or the package root `G/curves/round/round.my`) |

- An import without dots resolves its first segment: `std` in the library root only; a package's name in that package, then the library root (a package named `ui` beside the UI library: the modules it hasn't are the library's); anything else in the project root, then the library root.
- A project file or directory named like a package (`geo.my` or `geo/` in the project root) is an error when the package is imported: `'geo' is a dependency and cannot be shadowed by a project file or directory`.
- Inside a package, modules import each other relatively (`from .shapes import Circle`): an absolute `import shapes` is looked up in the project being built. Every package is visible to every module of the build, so packages can import each other by name.
- A package can't be named `std`; a name is an ASCII letter, then ASCII letters, digits and `_`, and not a keyword; a name may be given once; the directory must exist.
- A package's modules are named as if the directory were `geo/` in the project root (`geo$shapes$Circle`), whatever the directory's path ([[Architecture/Module-loader]]).

### A package's name

A package's name is its folder's name by default, and a `myla.toml` may set it (`[package] name`); where both are there, the file's name is the package's (D400 as the owner revised it, [[MYLA-1503]]). The folder of a package whose modules are in a `src/` is the folder above it, which holds its `myla.toml` as a project's does ([[Architecture/Project-tool]]).

- `--package name=dir` names the package itself. `--package dir`, without `=`, takes the name of the package's folder: a directory with a `myla.toml` and a `src/` is a package's folder, whose modules are in its `src/`; any other directory holds the modules itself, and its folder is its own, or the one above it for a `src/`. A flag with an `=` is always `name=dir`, so a directory whose path has one is given with its name.

| Flag | Modules in | Name |
| --- | --- | --- |
| `--package geo=libs/geometry/src` | `libs/geometry/src` | `geo` |
| `--package libs/geometry` (with `myla.toml` and `src/`) | `libs/geometry/src` | its `myla.toml`'s `[package] name`, else `geometry` |
| `--package libs/geometry/src` | `libs/geometry/src` | the same |
| `--package libs/shapes` (no `myla.toml`) | `libs/shapes` | `shapes` |

- The program is a package with a name too: in a project, its `myla.toml`'s (else its folder's); for a file, that of the folder of its project root (the file's directory, or `--root`'s, the folder above a `src/`), its `myla.toml`'s name where it has one. A message about the program's `priv` members names it as it names a package (`private to package 'genbeya_lite'`), and so does the language server.
- A folder whose name isn't a package name (`my-app`) names nothing. Where a name is needed, which is for a package given as `--package dir`, for a project's package and its dependencies (the project tool names the library `src/<name>.my` and the lock file's entries by it) and for `tools/doc`'s module names, that is an error that says where to set one:

```
module error: the package in '/w/my-shapes' has no name: its folder's name 'my-shapes' is not a valid package name; set one in its myla.toml ([package] name = "my_shapes") or write --package name=/w/my-shapes
```

  A program needs no name to be checked, built or run, so `myla run my-app/main.my` runs as before; a message about its `priv` members then says `the program`.
```bash
build/myla run app/main.my --package geo=geo/src --package fmt=fmt/src
build/myla build app/main.my --package geo=geo/src --package fmt=fmt/src -o app/app
```

## Visibility

Declarations are private to their file unless marked `pub`: `pub fun`, `pub struct`, `pub enum`, `pub trait`, `pub const`, `pub typealias`. Fields and methods follow their type: a public struct's fields are readable and writable wherever the struct is, and an `impl`'s methods callable, unless they are marked `priv`.

### Private fields and methods

A field or method marked `priv` is reached only from the modules of its **package** (D395, [[MYLA-1480]]):

| Package | Its modules |
| --- | --- |
| the standard library | every module of the library root's `std/` (and of the copy the tools carry) |
| the UI library | every module of the library root's `ui/` |
| a package `geo` | every module under its directory (`--package geo=dir`, `--package dir`, or a dependency of `myla.toml`) |
| the program, a package named as one is ([below](#a-packages-name)) | its own modules: the entry and what it imports from its project root |

```myla fragment
pub struct Lru<K, V> {
    capacity: int,                 // public, as before
    priv slots: [K],               // the package's own
    priv index: [K: int],
}

impl<K: Eq + Hash, V> Lru<K, V> {
    fun len(self) -> int {         // public: methods follow their type
        return self.index.len()
    }

    priv fun unlink(var self, i: int) { … }
}
```

Outside the package:

- a `priv` field can't be read, written or named in a struct pattern: `field 'r' of 'shapes.Circle' is private to package 'shapes'`, with a note naming where it is declared and, where the type has a public method of the field's name (a getter, D178), a help naming it. A struct pattern that leaves the field out is allowed (`Circle { name } => …`);
- a type with a `priv` field can't be built by a struct literal: `cannot build 'shapes.Circle' with a struct literal here: its field 'r' is private to package 'shapes'`, with the help `build it with a function of package 'shapes'`;
- a `priv` method can't be called or partly applied: `method 'grow' of 'shapes.Circle' is private to package 'shapes'`.

The standard library is named `the standard library` there, the UI library `the UI library`, and the program by its name, `package 'genbeya_lite'` (D400; `the program` where it has none), as a package that imports a module of the program (an absolute import in a package is the program's) can reach its types but not their `priv` members.

Inside a program `priv` protects nothing, as its modules are one package; it is a library's boundary against its users. What reads every field on the program's behalf keeps doing so: the derives (`#derive(Eq, Hash, Json, Toml)` write their impls in the type's package), the interpreter's report of a value and the native test harness's (`myla test --native`), so a type with `priv` fields still compares, hashes, encodes and prints as before. The harness's helpers are known by their names, `__myla_eq_…`, `__myla_repr_…` and `__myla_shown_…`, which no program can declare: names starting with `__myla_` are the toolchain's (D399, [[MYLA-1485]], [[Language/Lexical-structure]]).

- `priv` is a soft keyword: before a field's name (`priv n: int`; a field named `priv` is `priv: T`) and before a method's `fun` or `async fun`; anywhere else it is a name. On a top-level declaration it is an error (`'priv' marks a field or a method; a top-level declaration is private to its file unless it is 'pub'`), as in a trait's body (`a trait's methods are its API: they can't be 'priv'`).
- A trait impl's methods are the trait's: `method 'format' of 'impl Format for Money' is the trait's: it can't be 'priv'`.
- An actor's fields are reached only through `self` in its own methods already ([[Language/Concurrency]]), so `priv` on one is refused as saying nothing; an actor's methods may be `priv`.
- An enum's variants have no mark: a hidden variant would make a match outside the package non-exhaustive.
- The language server completes a `priv` member only inside its package and shows the mark on hover, with the package it is private to (`Private to package 'geo'.`); the API reference (`tools/doc`) leaves `priv` members out, and names each module by its package (`std.json`, `ui.app`, `geo.shapes`).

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
