# Project tool

The design of `myla` as a project tool like cargo ([[MYLA-64]]): a manifest, dependencies from paths and Git, and the commands `new`, `build`, `run`, `interp`, `test`, `check`, `fetch` and `clean` in the self-hosted CLI. The decisions behind it are D73 on [[Project/Decisions]]; this page fills in the details.

> [!NOTE]
> **Status: built.** The design and the answers to its [questions](#settled-questions) were approved on 2026-10-27 and built the same day: the file-system functions ([[MYLA-88]], [[MYLA-98]]), the TOML parser ([[MYLA-89]]), the loaders' `--package` ([[MYLA-92]]), the project model ([[MYLA-93]]), the commands ([[MYLA-94]]) and Git dependencies with `myla fetch` ([[MYLA-95]]), and the language server reading projects ([[MYLA-97]], D81).

[TOC]

## Overview

```mermaid
flowchart LR
    toml["myla.toml"] --> tool["project tool<br/>(build/myla, in Myla)"]
    lock["myla.lock"] --> tool
    tool -->|"git ls-remote / clone<br/>(std.process)"| deps[".myla/deps/&lt;name&gt;-&lt;commit&gt;/"]
    tool -->|"entry src/main.my<br/>--package name=dir …"| loader["loader<br/>(selfhost/loader.my)"]
    deps --> loader
    loader --> rest["checker → interpreter / codegen"]
    rest --> out["build/&lt;name&gt;"]
```

The project tool is the only part that reads `myla.toml` and `myla.lock`. It works out where every package lives and hands the compiler an entry file and a list of packages; the compilers know nothing about manifests or Git (D73 (6)). Everything is written in Myla, in the self-hosted CLI (`selfhost/main.my` and new modules next to it), on top of `std.fs`, `std.process` and `std.data.toml` ([[MYLA-89]]).

## Directory layout

```
shapes/                       the package directory: holds myla.toml
├── myla.toml                 the manifest
├── myla.lock                 written by `myla fetch` when there are Git dependencies; commit it
├── .gitignore                build/ and .myla/ (written by `myla new`)
├── src/                      the project root (D57: the entry file's directory)
│   ├── main.my               the program, if the package has one
│   ├── shapes.my             the library's root module, if the package has one
│   └── circle.my             other modules
├── tests/                    integration tests, run by `myla test` after src/ (D162)
│   ├── greets.my             a test program: its trailing comment says what it reads and prints
│   └── cli.my                a file of #test functions driving the built program
├── build/
│   └── shapes                `myla build` writes the program here
└── .myla/
    └── deps/
        └── json5-4f3c2a1e…/  a Git dependency, checked out at that commit
```

- A package has a program (`src/main.my`), a library (`src/<name>.my`), or both; `myla build`, `myla run` and `myla interp` need the program, a dependency needs the library.
- `src/` is the project root, so the import rules of [[Language/Modules]] apply unchanged inside it: `import circle` is `src/circle.my`, `from .circle import r` works from `src/main.my`.
- `tests/` holds the integration tests ([[MYLA-306]], [[Language/Attributes-and-testing#integration-tests-in-a-project]]): a file whose trailing comment block has `// output:` is a *test program*, run with its `// input:` on stdin and compared with its output, `// exit:` (0 without) and `// stderr:` (the start of what it printed there; the block's lines may end in CRLF, as in a Windows checkout, [[MYLA-936]]); any other file holds `#test` cases run as `src/`'s are. Both import the project's modules as `src/main.my` does (`from names import polite`), and `std.test.program()` is the path of the program `myla test` built first.
- A single `.my` file without a manifest works as today: `myla run hello.my`.

### How packages map onto imports

A dependency named `geo`, whose package directory is `G`, behaves as if `G/src/` were a directory `geo/` in the project root:

| Import | File |
| --- | --- |
| `import geo` | `G/src/geo.my` (the root module, like `geo/geo.my`) |
| `from geo.shapes import Circle` | `G/src/shapes.my` |
| `import geo.curves.round as round` | `G/src/curves/round.my` (or the package root `G/src/curves/round/round.my`); a file `G/src/curves.my` next to the directory would make `geo.curves` ambiguous, as in a project (D57) |

Inside a library, modules import each other relatively (`from .shapes import Circle`): an absolute `import shapes` would be looked up in the project that is being built, which is the consumer's when the library is a dependency. See [question 2](#settled-questions).

Every package is visible to every module of the build, the consumer's and the other packages' alike ([question 3](#settled-questions)).

## The manifest: `myla.toml`

```toml
# myla.toml
[package]
name = "shapes"
version = "0.1.0"
description = "Shapes and their areas"
authors = ["Ada <ada@example.org>"]
license = "MIT"

[dependencies]
geo = { path = "../geo" }
json5 = { git = "https://github.com/example/json5-myla.git", tag = "v1.2.0" }
color = { git = "https://example.org/color.git", branch = "main" }
fixed = { git = "https://example.org/fixed.git", rev = "4f3c2a1e9b0d5c6a7e8f9a0b1c2d3e4f5a6b7c8d" }

[dependencies.big]            # the same as big = { path = "vendor/big" }
path = "vendor/big"
```

### Fields

| Key | Type | Meaning |
| --- | --- | --- |
| `package.name` | string | The package's name: an ASCII letter, then ASCII letters, digits and `_` (`[A-Za-z][A-Za-z0-9_]*`); not a keyword, not `std`. It is the import name when the package is a dependency, the library's root module `src/<name>.my`, the program's file name `build/<name>`, and the name a message about the program's `priv` members gives it ([[Language/Modules#a-packages-name]]). Left out, the package is named after its folder (D400 as the owner revised it, [[MYLA-1503]]): a path dependency after its directory, a Git one after its key, which names its checkout; a folder whose name isn't a package name (`my-app`) is then an error at `[package]`: `the package in '/w/my-app' has no name: its folder's name 'my-app' is not a valid package name; set one in its myla.toml ([package] name = "my_app")`. `myla new` writes it |
| `package.version` | string, required | A label for people and messages, not interpreted (no semver solving, D73 (4)); `myla new` writes `"0.1.0"` |
| `package.description`, `package.license` | string | Optional, informational |
| `package.authors` | array of strings | Optional, informational |
| `dependencies.<name>` | table | One dependency; the key is the name it is imported by and must follow the rules of `package.name` |
| `….path` | string | A package directory (holding a `myla.toml`), relative to this manifest's directory, or absolute |
| `….git` | string | A Git URL, anything `git clone` accepts. A local repository's path is taken from this manifest's directory and normalised, and a `file://` URL's path normalised, as the project records it (in messages and `myla.lock`); a remote URL is kept as written ([[MYLA-195]]) |
| `….tag`, `….branch`, `….rev` | string | At most one, with `git` only; `rev` is a full 40-digit commit id; none means the remote's default branch (`HEAD`) |
| `i18n` | table | The message catalogs of `myla i18n` ([#message-catalogs-myla-i18n](#message-catalogs-myla-i18n), [[MYLA-1634]]); every key optional |
| `i18n.reference` | string | The reference locale, whose catalog defines the messages (default `"en-GB"`, D485), in its canonical form |
| `i18n.locales` | string | The catalogs' folder, relative to the package directory (default `"locales"`): one `<tag>.ftl` per locale |
| `i18n.module` | string | The generated module, a `.my` file under `src/` (default `"src/msg.my"`) |
| `i18n.domain` | string | The messages' domain (default the package's name) |
| `i18n.features` | boolean | Whether a build may leave each locale but the reference out: the generated module asks the constant `LOCALE_DE_CH`, … of the package's module `features` (default `false`; lib/ui's is made with `--features`) |
| `modules.internal` | array of strings | The package's modules no other package may import ([#internal-modules](#internal-modules), [[MYLA-2000]]) |
| `features.<package>.<name>` | boolean | A feature of a package of the build put in or left out ([#features](#features), D520, [[MYLA-1739]]) |

A dependency has exactly one of `path` and `git`. Its name must equal the `package.name` in its own manifest, so a package is imported by one name everywhere. Unknown tables and keys are errors (a misspelt `[dependecies]` would otherwise be ignored); a later version may add tables, such as build configuration (D73 (1)).

### Features

A package's **features** ([[MYLA-1739]], D520) are the `pub const NAME: bool = true` (or `false`) of its module `features`: `src/features.my` of a package, [[lib/ui/features.my]] of lib/ui; `AUTOMATION` there is `ui.automation`. The root's `[features]`, then `--feature name=true|false` in order, reach the loader as `LoadOptions.features`, and `with_features` ([[selfhost/loader.my]]) puts each value in the constant's place in the module's text before it is parsed, for every command. The rest is D519: an `if` on the constant is decided when the program is built, and the side not taken isn't in it. The packages' own `[features]` are read and checked, not used: they are for their own builds. A name no package has is a `module error` whether the program imports the package or not. `myla run`'s cache keys its entries by them. The language server doesn't look at them: both sides of such an `if` are checked anyway.

### Internal modules

`[modules] internal` ([[MYLA-2000]]) lists modules only the package itself imports; `[modules] public` ([[MYLA-2040]]) instead lists those other packages can import, all others being internal. What a library's author needs to know is on [[Language/Modules#internal-modules]]; here is how it is made.

- **The patterns** ([[selfhost/internal.my]]): a module's dotted path below the package, exact, or a path and `.*`, everything below it at any depth and not the path itself, whose module is the folder's public face. No other wildcard. They mean the same in either list, so `public = ["parts"]` doesn't show `parts.gear`. A folder's root module (`parts/parts.my`) goes by the folder's name.
- **One list or the other** (`ModuleList`, whose `public` says which; `no_list()` hides nothing). `modules_table` refuses the second key of a manifest with both, also where a list is empty. Everything else asks `ModuleList.hides` and doesn't know which list it is, but for the note under a refused import (`reason`): the manifest lists the module under `internal` or `except`, or doesn't under `public`.
- **`except`** ([[MYLA-2041]]) takes modules out of the list: a module is listed if a pattern of the list names it and none of `except` does. Without a list it is an error at its key (`modules_table`). The package's own build also refuses a pattern of it that names no module, and one that isn't covered (`check_modules`, `ModuleList.covers`). Covered means that one pattern of the list names every module the `except` pattern can name, whatever files there are: the answer needs no look at the folders and doesn't change when a module is added. So `except = ["parts.*"]` beside `internal = ["parts.gear"]` is refused.
- **The root module** (`geo/geo.my`, imported as `geo`) is always public with a `public` list: `module_list` adds the package's name to it, so naming it there changes nothing. `except` can't take it out: the package's own build refuses that, and `module_list` ignores it for a program that uses the package. An `internal` list that names it hides it, as written.
- **Who reads it.** The project tool checks the list with the manifest (`modules_table`) and, for the package being built, that each pattern names a module (`names_module`; `parts.parts` isn't one, as `parts/parts.my` is `parts`). The loader reads it itself, unlike the rest of a manifest (D73 (6)), because every way to load a program must obey it, the single-file commands, `--package` and the libraries included: `Loader.guard` looks up the package of an import's target (`package_place`, which `package_of` is made of) when that isn't the importer's, and reads that package's manifest once (`internals_in`): beside its modules, or above where they are in `src/`. So a package nobody enters from outside costs nothing, and a program reads one small file for std.
- **One manifest a package**, at its root (D400). A `myla.toml` in a folder below isn't looked for.
- **What is refused** is the import, wherever it stands: from the program, from another package, by `from`, `import` or `pub`. What a public module passes on is reached through that module, so nothing is checked where a name is used. The entry file is of the package its path is under (D400), so `myla test lib/std/rt.my` reaches std's.
- **A list that isn't right** is a `manifest error` at its place in the manifest, also for a program that only uses the package. The loader looks at `[modules]` alone: other mistakes in a dependency's manifest are the project tool's to report.
- **`myla run`'s cache** counts the manifests read among the program's sources (`Loaded.manifests`).
- **The tools.** The language server leaves internal modules out of an import's completion (`internals_seen_from`, `offered` in [[tools/lsp/imports.my]]) and offers none of their names; an import that is there keeps its hover and its definition. `tools/doc` leaves them out of the reference unless `--internal` asks for them.
- **What a public module passes on** has that module's name for a program ([[MYLA-2140]]):
  - *In messages.* `Loader.public_names` maps the qualified name of each such item to the public one (`std$http$message$Headers` to `std$http$Headers`, by its name there where the import renames it). Of several public modules that pass it on, the nearest above the internal one counts, else the first loaded. The checker calls it through `LazyBodies.public_names` only when it has a message to write (`known_names`), so a program that checks reads no manifest for it. An item that no loaded public module passes on keeps the part's name (`message.Secret`), and so does everything inside the package itself.
  - *In a native test harness.* The harness writes a case's types by the checker's own names (`std$http$message$HttpError`, `named_type` in [[selfhost/harness.my]]) and imports none: the module that declares one may be closed to the file tested ([[MYLA-2355]]), export it to nobody (that of a public struct's field, [[MYLA-2356]]), or have the path of a module of the program's own ([[MYLA-1278]]). Only text the toolchain made (`LoadOptions.generated`) is read with such names (`parse_generated`); a `$` in a program's name stays a lex error.
  - *In the reference.* [[tools/doc/passed_on.my]] lists it after the module's own declarations, with the impls of its type wherever in the package's internal modules they are, and the impls the module's parts have on built-in types. A module passed on whole (`pub import .wire as wire`) isn't listed. An item's `path` is the part's file, which the website links to.
  - *In an editor*, hover and completion show a declaration's own text, which names no module.
- **Tests** outside a package that need its inside go through a module in their own copy of it, as D529 has it for std's handles (`std.forge` passes on `std.window.keys` and `std.window.xkb`).

### TOML

A manifest is a TOML 1.0 document. D73 (1) named the subset it needs, tables, strings, integers, booleans, string arrays and inline tables, and `std.data.toml` read only that until [[MYLA-407]] (the owner's choice of 2026-11-09): now it reads all of TOML 1.0 ([[Language/Standard-library/Toml]]), and the manifest's own rules above refuse what it has no use for, at the value, as for any other wrong value: `version = 1.5` is `'package.version' must be a string`, `authors = ['a', 2]` `'package.authors' must be an array of strings`, `[[dependencies]]` `'dependencies' must be a table`. What TOML adds that a manifest can use is its spelling: dotted keys (`geo.path = "../geo"` under `[dependencies]`), multi-line and literal strings, and keys and values in any of TOML's forms. Errors carry a message, a line and a column (counting characters, from 1), and the positions of keys and values point at the part of a dotted key that names them.

## The lock file: `myla.lock`

`myla fetch` writes `myla.lock` next to the manifest when the build has Git dependencies, its own or its dependencies'. It is TOML, which `std.data.toml` reads and writes, and it is meant to be committed:

```toml
# Written by `myla fetch`. Commit it; don't edit it.
version = 1

[git.color]
url = "https://example.org/color.git"
branch = "main"
commit = "0b1c2d3e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b9c"

[git.json5]
url = "https://github.com/example/json5-myla.git"
tag = "v1.2.0"
commit = "4f3c2a1e9b0d5c6a7e8f9a0b1c2d3e4f5a6b7c8d"
```

- `version` is the format's version (1). A tool that reads a newer one stops with "myla.lock is from a newer myla".
- One table per Git package of the whole build, sorted by name: the URL and the reference the manifest asked for (`tag`, `branch`, `rev`, or none for the default branch), and the commit it resolved to (40 hexadecimal digits).
- Path dependencies are not locked: they are read where they are at every build.
- An entry is **current** when some manifest of the build asks for that name with the same URL and reference. `myla fetch` drops entries that aren't, and resolves the packages that have no current entry. Entries that are current keep their commit until `myla fetch --update` re-resolves them.

## Resolving the packages of a build

The project tool collects the packages before every command that compiles:

1. Read `./myla.toml` (the root package) and, for each dependency, the dependency's own manifest: a path dependency's at its path; a Git dependency's in its checkout `.myla/deps/<name>-<commit>/myla.toml`, the commit coming from the lock file. Path dependencies of a Git dependency are relative to its checkout and must stay inside it.
2. Follow the dependencies of dependencies the same way, breadth first, visiting each name once.
3. **One version per name:** two requests for one name must name the same source, the same canonical directory for paths, the same URL and reference for Git. Otherwise: `two versions of package 'json5': git https://… tag v1.2.0 (required by shapes) and path ../json5 (required by geo)`.
4. Each package's name must equal its key in the requesting manifest, and it must have a library (`src/<name>.my`).
5. The result is one `--package <name>=<dir>/src` per package, where `<dir>` is its package directory.

Cycles between packages are allowed, as import cycles are. A dependency on the root package by its own directory is the root package itself: it gets no `--package` (its `src/` is the project root, [question 2](#settled-questions)), but it must have a library.

### The project model

[[selfhost/project.my]] implements this ([[MYLA-93]], D77). It depends on `std.fs`, `std.data.toml`, `diag` and `tokens`, not on the loader or the CLI:

```myla fragment
pub struct Package { name: str, version: str, dir: str, has_program: bool, has_library: bool, source: Source }
pub enum Source { Root, Path(str), Git(GitSource) }          // Path: the directory as resolved
pub struct GitSource { url: str, reference: GitRef, commit: str }
pub enum GitRef { DefaultBranch, Tag(str), Branch(str), Rev(str) }
pub struct GitPackage { name: str, git: GitSource, dir: str }
pub struct Project { manifest: str, root: Package, deps: [Package], missing: [GitPackage], unlocked: [GitPackage] }
pub struct ProjectError { msg: str, path: str, line: int32, col: int32, end_line: int32, end_col: int32 }
pub struct Lock { entries: [LockEntry] }
pub struct LockEntry { name: str, git: GitSource }

pub fun find_manifest(start: str) -> Option<str>
pub fun load_project(manifest: str) -> Result<Project, ProjectError>
pub fun resolve_project(manifest: str, lock: Lock, allow_unlocked: bool) -> Result<Project, ProjectError>
pub fun loader_packages(p: Project) -> [(str, str)]
pub fun render_project_error(e: ProjectError) -> str
pub fun load_lock(path: str) -> Result<Lock, ProjectError>
pub fun project_lock(manifest: str) -> Result<Lock, ProjectError>
pub fun parse_lock(text: str, path: str) -> Result<Lock, ProjectError>
pub fun render_lock(lock: Lock) -> str
pub fun lock_of(p: Project) -> Lock
```

- **Paths.** Every directory is absolute and lexically normalised (no `.`, `..`, `//` or trailing `/`): a relative path is taken from `std.fs.current_dir()` ([[MYLA-98]]). Two requests name the same package directory when the normalised paths are equal; symbolic links are not resolved, as neither loader resolves them. A Git dependency's local URL is a directory too (`canonical_git_url`, [[MYLA-195]]): `../repos/./util/` and `../repos/x/../util` from the same directory are one package and one lock entry, and a lock entry with another spelling of it is current. `find_manifest(start)` checks `start`, its parent and so on up to the root, and gives the manifest's absolute path; `Project.manifest` and the paths in errors are absolute too. The paths follow the machine's rules through `std.path` ([[MYLA-930]]): on Windows `\` separates too, a drive (`C:`) or a share (`//server/share`) is a root, and a path is written with `/` and its drive as given (`C:/w/app/myla.toml`), as the loader and the file commands write one ([[MYLA-931]]); the paths the commands show from the working directory are relative there as here (`src/main.my`, `../src/main.my`).
- **The result.** `deps` holds every dependency of the build, sorted by name, without the root package; `loader_packages` turns it into `(name, dir + "/src")` pairs for `--package`. `has_program` and `has_library` say whether `src/main.my` and `src/<name>.my` exist, so the commands can say ``'shapes' has no program``.
- **Git dependencies.** A Git dependency is read from `<root>/.myla/deps/<name>-<commit>/` (the root package's directory, also for the Git dependencies of a Git dependency), with the commit of its current entry in the root's `myla.lock`. `load_project` reads that lock file (`project_lock`: none means no entries) and stops at a dependency without a current entry: ``dependency 'json5' is not locked: run `myla fetch` ``. A locked dependency whose checkout doesn't exist yet is no error: it is in `Project.missing`, with the commit and the directory to clone into, and its own dependencies aren't followed. So `myla build` checks out every package in `missing` and resolves again, until `missing` is empty ([question 1](#settled-questions)). `myla fetch` calls `resolve_project(manifest, lock, true)`, which lists the dependencies without a current entry in `Project.unlocked` instead of failing; it resolves their references, checks them out, and repeats, then writes `render_lock(lock_of(p))`, which keeps exactly the current entries ([[MYLA-95]]).
- **Positions.** `std.data.toml`'s `parse_doc` keeps where each key and value is (`key_pos`, `value_pos`). A manifest error points at what is wrong: an unknown key at the key, a bad name or a value of the wrong type at the value, a missing field at the `[package]` header, and an error about a dependency (not locked, two versions, no `myla.toml`, a name mismatch, no library, a path outside its Git checkout) at the dependency's key in the manifest that asks for it. Errors in a dependency's own manifest name that file.

| Error | Message |
| --- | --- |
| No `[package]` | `missing table [package]` |
| A missing field | `missing 'version' in [package]`; without a `name`, a folder's name that isn't one: `the package in '/w/my-app' has no name: …` |
| A field of the wrong type | `'package.version' must be a string`, `'package.authors' must be an array of strings`, `'package' must be a table` |
| A bad name | `'1geo' is not a valid package name: it must be an ASCII letter followed by ASCII letters, digits and '_'`, `'while' is a keyword and can't be a package name`, `'std' is the standard library and can't be a package name` |
| Unknown keys | `unknown key 'nmae' in [package]`, `unknown table 'dependecies'`, `unknown key 'version' in dependency 'geo'` |
| A dependency's keys | `dependency 'geo' has both 'path' and 'git'`, `dependency 'geo' needs 'path' or 'git'`, `dependency 'geo' has both 'tag' and 'branch': give at most one of 'tag', 'branch' and 'rev'`, `'tag' of dependency 'geo' needs 'git', not 'path'`, `'rev' of dependency 'geo' must be a full commit id (40 hexadecimal digits)`, `'path' of dependency 'geo' is empty`, `dependency 'geo' must be a table, such as geo = { path = "../geo" }` |
| Resolving | `dependency 'geo' has no myla.toml in /…/geo`, `dependency 'geo' is named 'geometry' in its myla.toml`, `dependency 'geo' has no library (src/geo.my)`, `two versions of package 'util': path ../util (required by app) and path ../util2 (required by geo)` (the root package is `the root package`), `path dependency 'up' of 'json5' is outside its Git checkout`, ``dependency 'json5' is not locked: run `myla fetch` `` |
| The lock file | `myla.lock is from a newer myla`, `unknown lock file version 0`, `the lock file has no 'version'`, `unknown key 'x' in the lock file`, `unknown key 'x' in [git.json5]`, `missing 'url' in [git.json5]`, `missing 'commit' in [git.json5]`, `'commit' of [git.json5] must be 40 hexadecimal digits` |

## The loaders: `--package name=dir`

The loader ([[selfhost/loader.my]]) takes a list of packages, each a name and a directory, on the command line as `--package name=dir` (repeatable) and in its API as a parameter. `build/myla` accepts the flag for `run`, `interp`, `test`, `build`, `check` and `repl`, and so do the tools `interp_main` and `gen_main`. `build/myla` also takes `--package dir` without a name, named as the manifest names a package, by its `myla.toml` or its folder (D400, [[MYLA-1503]], `dir_package` in [[selfhost/project.my]]): a directory with a `myla.toml` and a `src/` is a package directory and gives its `src/`; a `src/` takes the name of the folder above it ([[Language/Modules#a-packages-name]]). The stage tools keep `name=dir`. The CLI also names the program, `LoadOptions.program` (`program_name`; a project's root package in project mode), which only messages use. The project tool calls the loader in-process. (The Python loader took the same flag, so the toolchains could be compared on projects with dependencies as on single files; the tests still compare with its recorded answers, [[MYLA-219]].)

### Resolution order

An import without leading dots, `import a.b.c` or `from a.b import c`, resolves its first segment `a`:

1. `std` is the standard library and nothing else (unchanged, D57).
2. The **project root** (the entry file's directory): `a.my` or the package `a/` (`a/a.my`), as today.
3. The **packages**: if `a` is a package's name, the rest of the path is looked up in its directory as if that directory were `a/`: `import a` is `dir/a.my`, `a.b.c` is `dir/b/c.my` (or `dir/b/c/c.my`).
4. Otherwise: `cannot resolve import 'a.b.c'`.

Relative imports (`.x`, `..x`) are unchanged: they are relative to the importing file, wherever it lives.

A project file or directory named like a package is a module error, as a project `std` is: `'geo' is a dependency and cannot be shadowed by a project file or directory`. A package named `std` is an error, and so is a malformed flag (an empty name or directory, a name given twice; for the stage tools, `--package geo` without `=`; for `build/myla` a directory that isn't one, `--package 'geo': not a directory (give a directory, or name=dir)`, or one without a name: `the package in '/w/my-shapes' has no name: … or write --package name=/w/my-shapes`).

### Module ids

A package's modules get the ids they would have if the package directory were `<name>/` in the project root: `geo$geo` for `dir/geo.my`, `geo$shapes` for `dir/shapes.my`, and so on ([[Architecture/Module-loader]]). So qualified names, assembly labels and debug information don't depend on where a dependency was fetched (no commit hashes in symbols), and they can't collide with project modules, since a project module with a package's name is an error.

## Commands

`build/myla` runs a command in **project mode** when it is given no file: the first argument after the command doesn't end in `.my`. Project mode looks for `myla.toml` in the current directory and then in its parents, so commands work from any directory of the project ([question 7](#settled-questions)); every path is relative to the directory holding the manifest. With a file, every command loads that file alone, but with the project it belongs to (`file_options` in [[selfhost/project_cmd.my]], [[MYLA-1325]]): the nearest `myla.toml` above the file, wherever the command is run, gives it the project's packages and features, and `src/` is the root of its absolute imports when it lies in `src/` or `tests/` (`file_root` in [[selfhost/project.my]], which the language server uses too); a dependency's file has the dependency's `src/`, any other file its own directory. A project that doesn't load is the command's error. `--root` leaves the project aside: root and packages are then what the flags say. The Python CLI has no project mode (D71).

| Command | Does | Errors |
| --- | --- | --- |
| `myla new [--lib] <name>` | Creates the directory `<name>` with `myla.toml` (`name`, `version = "0.1.0"`, an empty `[dependencies]`), `src/main.my` printing a greeting that a `#test` case checks, and `.gitignore` with `build/` and `.myla/`; with `--lib` a library instead: `src/<name>.my` with a public `greeting` and its `#test` case, no program ([[MYLA-244]]) | `<name>` isn't a valid package name; `<name>` exists already; a file can't be written |
| `myla build [-g] [--symbols] [--checked]` | Resolves the packages (fetching what the lock file names but isn't checked out yet, see `fetch`), type-checks `src/main.my` with them and compiles it to `build/<name>`; `-g` adds line tables, `--symbols` the functions' names and `--checked` overflow checks as in file mode (`myla test` builds the program its tests run checked, D175) | No `myla.toml` here or above; a manifest error, with file, line and column; a dependency error (missing, two versions, no library, name mismatch); a Git dependency without a current lock entry (``run `myla fetch` ``, [question 1](#settled-questions)); no `src/main.my` (``'shapes' has no program (src/main.my); `myla check` checks its library``); any compile error, as in file mode |
| `myla run [args…]` | Like `build --checked`, into the project's cache `build/run/` instead of `build/<name>` (an unchanged program isn't built again), then runs it with `args` as in file mode ([question 6](#settled-questions), [[MYLA-1180]]) | As for `build`; a runtime error; the program's exit status is `myla`'s |
| `myla interp [args…]` | Like `build` up to the type check, then interprets `src/main.my` with `args` as in file mode | As for `build`; a runtime error; the program's exit status is `myla`'s |
| `myla test [--only <text>] [--list] [--native] [--target <t>]` | Runs the `#test` cases of every `.my` file under `src/`, in sorted order, each file's own cases once, with the packages; prints `== <file>` and the file's PASS/FAIL lines for each file that has cases; then `tests/` (D162): its files of cases the same way, and under `== tests/` one line per test program, `PASS  tests/greets.my` or `FAIL  tests/greets.my: output differs` with the expected and the actual lines under it (`exited with status 1, expected 0` with its stderr; `stderr differs`); then `<passed>/<total> passed in <n> files.` (`no #test cases found.` without any). A project with a program and a `tests/` is built first (`build/<name>`, what `std.test.program()` names). `--only` runs the cases whose function's name, or test program whose path, has the text (`no #test cases match '<text>'.` and status 1 when none has), `--list` names them without running them. `--native` (or `--target <t>`) builds the program and the test programs for the target and runs the cases through a harness per file ([[Language/Attributes-and-testing#native-runs]]) | As for `build`, per file: a file that doesn't compile prints its error and the others still run; exits with 1 if a case fails, a file doesn't compile or the program doesn't build |
| `myla check` | Type-checks every `.my` file under `src/` with the packages; prints nothing when all is well | Every file's errors (up to 20 each, D80) |
| `myla fetch [--update]` | Resolves the Git dependencies of the whole build: for each one without a current lock entry (or each one, with `--update`), asks the remote for the commit, checks it out into `.myla/deps/<name>-<commit>/` if that directory doesn't exist, and writes `myla.lock` | Git isn't installed; Git fails (its stderr is shown with the dependency's name and URL); a reference doesn't exist; a dependency error as for `build` |
| `myla clean` | Removes `build/` (with `--deps` also `.myla/`) | A file can't be removed |
| `myla i18n check` | Checks the catalogs of `[i18n]` against the reference's and that the generated module is what `gen` writes (below) | Each finding as `error:` or `warning:`, `file:line[:col]: what; how to fix it`, then `2 errors, 1 warning`; exit 1 for an error |
| `myla i18n gen` | The same check, then writes the module | As for `check`; nothing is written after an error |
| `myla i18n stats` | Counts: per locale the messages translated and missing, those whose text is the reference's (a name, or not translated yet), for a region its own and what it takes from its language; then the messages no source beside the module names (`msg.f`, by the name the file imports the module as, comments left out) and no message in use refers to ([[MYLA-1656]]) | A catalog's errors, exit 1; warnings aren't printed |

A project with an `[i18n]` table has `myla test` run `myla i18n check` first, as one more test (`== myla i18n check`, `PASS  the catalogs`), so CI catches a stale module or a broken translation ([[MYLA-1634]], D482).

`myla test` and `myla check` load each file as an entry with `src/` as the project root, so a nested file such as `src/geo/round.my` resolves absolute imports from `src/` as `src/main.my` does; the files of `tests/` too. A test program is run through the tool itself, `myla interp tests/greets.my --root src --package …` with its input on stdin (the `--root` option is what carries the project root into file mode), so a runtime error prints as `myla interp` prints it. The loader therefore gets a project root parameter that defaults to the entry's directory ([[MYLA-92]]). `myla test` runs only the cases declared in the file itself (its functions' names are the ones the loader doesn't qualify with a module id), and so does `myla test file.my` in both CLIs ([[MYLA-187]]: it used to run every linked module's cases, the standard library's too). Paths in messages and the program's `argv[0]` are relative to the working directory (`src/main.my`, or `../main.my` from `src/util/`). A Git dependency whose locked commit isn't checked out yet is checked out first (printing `fetching …` on stderr); one without a current lock entry stops the command with ``run `myla fetch` ``. The commands are [[selfhost/project_cmd.my]], Git is [[selfhost/fetch.my]]; what they share with the file commands is [[selfhost/driver.my]].

### Messages

Errors are printed like compile errors, and the exit status is 1. A manifest or lock file error has a position, so it is printed with the line and carets under the key or value it is about, its kind being `manifest error` or `lock file error` (`render_project_error`):

```
manifest error: two versions of package 'util': path ../util (required by app) and path ../util2 (required by geo)
  --> /home/ada/geo/myla.toml:5:1
  |
5 | util = { path = "../util2" }
  | ^^^^
```

An error without a position is `myla: <file>: <message>` (`myla: /home/ada/app/myla.toml: missing table [package]`), or `myla: <message>` without a file. Fetching prints one line per dependency (`fetching json5 v1.2.0 (4f3c2a1)`); a build prints nothing but errors.

## Message catalogs: myla i18n

A program's translatable texts are messages (D480): the reference locale's catalog, `locales/en-GB.ftl` in a strict subset of Fluent (D481, [[Language/Standard-library/I18n#the-files]]), defines them with their arguments' types; the other locales' catalogs translate them. `myla i18n gen` ([[selfhost/i18n_cmd.my]], D482) writes a typed module, `src/msg.my`, which the program imports and which is committed: a function per message (`pub fun files_deleted(n: int) -> Message`, its catalogs' texts in its comment), `locales()`, `catalog(tag)` and `catalog_for(tags)`, every catalog's text as a constant, without its comments (the first version compiles the catalogs in; loading them at run time is [[MYLA-1646]]) and the `std.locale.*` module of each locale's data (its own, one along its tag or of its language, else the reference's, with a warning). The compiler then checks every use: `msg.files_deleted("x")`, `msg.files_deleted()` and `msg.file_deleted(n)` are type errors. The output is deterministic (the reference first, then the locales by tag; the messages in the reference's order), so a stale module shows in a diff and in the check.

`myla i18n check` reads the same catalogs and reports, for each locale against the reference:

| Error | Warning |
| --- | --- |
| A syntax error, with its column (`a select needs exactly one default variant, *[other] …; it has none`) | A message the locale doesn't translate (`'title' isn't translated; 'de-CH' shows the reference's text`), except in a region of a language that has a catalog (en-US beside en-GB, fr-CH beside fr: it takes the rest from it) |
| A message the reference lacks (`'titel' is no message of the reference locale (en-GB.ftl); remove it or add it there (did you mean 'title'?)`) | A plural key the locale never chooses (`[few] is no plural category of 'de-CH' and is never chosen`) |
| A variable the message isn't given (`'cancel' has no argument $count (it has none)`), or used as its type can't be (`'due' uses $when (DateTime) in NUMBER(…)`) | A category the locale chooses that a select on a number lacks (`'fr' chooses [many], which the select lacks; those numbers show *[other]`) |
| In the reference: a name no Myla function can have, a keyword, a message twice, an unknown or conflicting type, a reference to nothing, a cycle, a term that uses a variable | A locale std has no data for (`std has no locale data for 'pl' (it has en-GB, …); its plurals, numbers and dates follow 'en-GB'`) |
| A catalog's file name that isn't its canonical tag (`rename it de-CH.ftl`), a `qps.ftl` (the pseudo-locale is computed) | |
| The module isn't what `gen` writes: ``src/msg.my isn't what the catalogs make; run `myla i18n gen` `` | |

Without a manifest, or to override it, the options `--locales <dir>`, `--reference <tag>`, `--module <file.my>` and `--domain <name>` say where; the error corpus of the check is `tests/i18n/errors/` ([[MYLA-1634]]). The example is `examples/i18n_cli/`, the walk-through [[Tutorial/Translating-a-program]].

## Git

Git is run through `std.process`, as the CLI runs `as` and `ld`: `command("git")`, found on `PATH` (D147), with `GIT_TERMINAL_PROMPT=0` added to the environment it inherits, so the user's credentials, proxy and SSH configuration apply; without `git` on `PATH` a fetch says "git is not installed (it isn't on PATH)". Myla itself reads no environment variable (D73 (5)). Path-only builds never run Git.

| Step | Command |
| --- | --- |
| A tag or branch to a commit | `git ls-remote <url> refs/tags/<tag> refs/tags/<tag>^{}` (an annotated tag's commit is the `^{}` line), `git ls-remote <url> refs/heads/<branch>`, `git ls-remote <url> HEAD` |
| A `rev` | Taken as it is (a full commit id), checked when it is checked out |
| Check out | `git clone --quiet <url> .myla/deps/<name>-<commit>.partial`, then `git -C <that> checkout --quiet --detach <commit>`, then rename it to `.myla/deps/<name>-<commit>` |

The `.partial` directory makes an interrupted fetch harmless: it is removed and cloned again next time; only complete checkouts have the final name. Checkouts are never changed after that, so the tool doesn't look into them again; a different commit gets a different directory. Old checkouts stay until `myla clean --deps`.

## Settled questions

These were open while the design was proposed; each was settled as proposed (2026-10-27).

1. **Implicit fetching.** Should `build`, `run`, `test` and `check` fetch on their own when the lock file is missing or not current (as cargo does), or stop with "run `myla fetch`"? *Settled:* they check out commits the lock file already names (so a fresh clone builds with one command), but only `myla fetch` resolves references and writes `myla.lock`; a missing or stale entry is an error that says to run it. Builds then never change files under version control.
2. **A library importing itself by name.** Inside its own project a library's `src/shapes.my` is the project module `shapes`; as a dependency it is `geo.shapes`. *Settled:* modules of a library import each other relatively, and the tool doesn't pass the root package as a `--package`. Alternative: pass it too, and let a package whose directory is the project root shadow nothing (then `geo.shapes` would also work inside `geo`, but one file could get two module ids).
3. **Visibility of packages.** Every module may import every package of the build, also packages it didn't declare (a dependency's dependencies). *Settled:* accept that for now; restricting it needs the loader to know which package a module belongs to.
4. **Removing files.** `myla clean` and the `.partial` checkouts need to remove directories, and the checkout needs a rename; `std.fs` couldn't do either. *Settled* at first to run `rm -rf` and `mv` through `std.process`; since [[MYLA-96]] `std.fs` has `remove_dir_all`, `remove_file` and `rename`, which `myla clean`, the checkouts and `myla build`'s intermediate files use.
5. **`myla new` options.** Should it run `git init`, and offer `--lib` (a `src/<name>.my` instead of `src/main.my`)? *Settled:* neither at first; `--lib` came later, at the owner's request ([[MYLA-244]]); `git init` is still left out.
6. **`myla run`: interpret or build?** cargo builds and runs the binary. *Settled* first as interpret, as `myla run file.my` did; since the owner's decision of 2026-12-02 ([[MYLA-1180]], the proposed D349) `myla run` builds, checked, into `build/run/` and runs the program, as cargo does, and `myla interp` interprets.
7. **Finding the project.** *Settled:* the current directory and its parents, the nearest `myla.toml` wins. Alternative: the current directory only.
8. **File mode inside a project.** Should `myla run src/main.my` read the manifest to find the packages? *Settled first:* no (D73 (7)). *Since [[MYLA-1325]]:* yes, for every command that takes a file: an editor's preview panel opens a file, not a project, and the language server read the manifest already. `--root` turns it off.
9. **Unknown keys.** *Settled:* errors, so typos show. Alternative: warnings, so a manifest written for a newer tool still builds.
10. **The `version` field.** *Settled:* required, any string. Alternative: optional, or checked for the `MAJOR.MINOR.PATCH` form.
11. **Tests of nested files.** `myla test` loads every file under `src/` as an entry, so it compiles shared modules once per file. *Settled:* accept it (the checker is fast, [[Architecture/Self-hosted-compiler]]); a later version can link all files into one program.
12. **Shorthand dependencies.** cargo's `geo = "1.0"` names a registry version, which Myla doesn't have. *Settled:* only tables, no shorthand.

## Implementation steps

The follow-up tasks in the epic `Project tool`:

| Task | Step |
| --- | --- |
| [[MYLA-88]] | File-system functions: `list_dir`, `make_dir`, `make_dir_all`, `exists`, `is_dir`, `is_file` (done, in review) |
| [[MYLA-89]] | `std.data.toml`: D73's subset, tested against Python's `tomllib` (done, in review); all of TOML 1.0 since [[MYLA-407]] |
| [[MYLA-92]] | Both loaders: `--package name=dir`, the resolution order, the shadowing error, package module ids, a project root parameter; parity tests between the toolchains (done, in review) |
| [[MYLA-93]] | The project model in Myla: read and check `myla.toml` and `myla.lock`, resolve path dependencies transitively, the one-version rule, the `--package` list (done, in review: [the project model](#the-project-model)) |
| [[MYLA-98]] | `std.fs.current_dir` and its primitive `__getcwd`, for finding the manifest and absolute paths (done, in review) |
| [[MYLA-94]] | The commands `new`, `build`, `run`, `test`, `check` and `clean` in `build/myla`, with path dependencies; [[Getting started]] and [[Language/Modules]] describe projects (done, in review) |
| [[MYLA-95]] | Git dependencies: `myla fetch`, `.myla/deps/`, the lock file (done, in review) |
| [[MYLA-96]] | `std.fs` primitives to remove and rename files and directories, used by `myla clean`, the checkouts and `myla build` instead of `rm` and `mv` |
| [[MYLA-97]] | The language server: index files with `list_dir`, and find packages so definitions in dependencies resolve (done, in review: a document in a project is checked and resolved with its packages and `src/` as the root, Git dependencies as far as they are checked out, manifest errors on `myla.toml`; [[Architecture/Editor-tooling]], D81) |

[[MYLA-64]] is done when a fresh `myla new` project with one path dependency builds, runs and tests ([[MYLA-94]]).
