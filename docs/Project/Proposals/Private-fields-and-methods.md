# Private fields and methods

The proposal for [[MYLA-433]]: how a `pub` type keeps fields and helper methods to itself. Written on 2 December 2026 at `e70eda2`; nothing here is decided. Part of [[Project/Proposals]].

[TOC]

## The problem

Myla's visibility is per declaration: a top-level `fun`, `struct`, `enum`, `trait`, `const` or `typealias` is private to its file unless marked `pub` ([[Language/Modules#visibility]]). Fields and methods have no visibility of their own: "a public struct's fields are readable wherever the struct is, and an `impl` follows its type". Every field of a public type is therefore readable and writable by any program, every helper method callable, and a struct literal can build the type with any field values. No library type can keep an invariant.

`std.cache.Lru` ([[lib/std/collections/cache.my#L28-L45]]) keeps its entries in parallel lists, `slot_keys`, `slot_vals`, `prev`, `next`, with an `index` map into them; `put` and `get` keep them in step. A program could write one of them (since [[MYLA-1484]] it can't: `field 'slot_keys' of 'cache.Lru' is private to the standard library`):

```myla error
import std.cache as cache

fun main() {
    var c: cache.Lru<str, int> = cache.new(4)
    let a = c.put("a", 1)
    c.slot_keys = []            // a field of the cache's own bookkeeping
    let b = c.put("b", 2)
    print(c.get("b").unwrap_or(-1))
    print(c.len())
}
// output:
// 1
// 2
```

`get("b")` gives 1, the value of `"a"`, interpreted and natively, with no error anywhere. The same holds for every handle of the runtime: `std.task.Notifier` ([[lib/std/task.my#L134-L136]]) is a struct around a number, so `Notifier { id: n.id + 1 }` (with `from std.task import Notifier`) builds a handle the runtime never gave:

```
runtime error: use of a closed notifier
  --> <myla>/std/task.my:243:10
```

Helper methods are API too: `Lru.unlink` and `Lru.link_front`, `Heap.sift_down`, `Deque.grow`, `Md5.compress` can be called by any program, and renaming one is a breaking change. D178 lets a field and a method share a name (`c.keys` and `c.keys()`), which is the getter Rust writes; without privacy the field stays writable beside its getter, so the two may disagree from anywhere.

The GUI plan needs this before a framework's API is published ([[Project/GUI-plan/Prerequisites]]): a `View`, a `Window` or a state cell holds identities and handles a program must not write, and deciding visibility after the framework's types exist means migrating them. D314 puts `std.window` in std and the framework outside it, so both sides of that line are concerned.

## What the repository has today

Measured on 2 December 2026 at `e70eda2`. Declarations were counted from the source of `lib/std/` (a script over its formatting); uses across modules with a copy of the checker that logged every field read, field write, struct literal, struct pattern and method call together with the module of the type and the module of the function it stands in, run with `myla check` on every module of `lib/std/` (each checked whole as an entry), every `selfhost/*main.my`, `tools/*/main.my` and every program of `examples/` (157 entries, all `ok`). Tests in `tests/` and the wiki's blocks weren't included, so "reached from outside" is a lower bound for code that isn't in the repository.

| `lib/std/` | Count |
| --- | ---: |
| Public types, in 62 modules | 253: 183 structs, 70 enums, no actors |
| Fields of the public structs | 706 |
| Inherent methods of the public types | 1,017 |
| Methods of their trait impls (they stay public in every alternative) | 379 |
| Fields reached from another module | 127, of 45 types (5 of them written: `ByteReader.pos`, `ByteWriter.out`, `MsbBitReader.acc` and `.n`, `Image.data`) |
| … of them only from another module of std | 48 |
| … from outside std (`selfhost/`, `tools/`, `examples/`) | 79, of 27 types |
| Inherent methods called from another module | 192 |
| … from outside std | 61, of 22 types |
| Types built by a struct literal in another module | 32 (`Vec2`…`Vec4`, `Mat2`…`Mat4`, `Quat`, `Color`, `Rect`, `Image`, `DateTime`, `TcpStream`, …) |
| … outside std | 6: `gif.Animation`, `gif.Frame`, `image.Color`, `image.Image`, `test.Case`, `toml.TomlPos` |
| Public types whose fields nothing reaches from another module, never built there | 128 types, 465 fields (`Lru`, `Deque`, `Heap`, `Set`, `Md5`, `Buffered`, `Regex`, …) |
| Inherent methods whose module's wiki page doesn't name them | 251 (an upper estimate of the helpers: the generated vector and matrix methods are named in tables, not as calls) |

Reached only from another module of std, and not data: `task.Notifier.id` read by std.http (`lot_made` and `worker`, [[lib/std/http.my#L2807-L2811]]), `net.TcpListener.handle` and `net.TcpStream.handle` read by std.http ([[lib/std/http.my#L1911]]), `bytes.ByteReader.data` read by std.bmp ([[lib/std/image/bmp.my#L84]]), `ByteReader.pos` written by std.pnm and std.qoi, `ByteWriter.out` by std.tiff, `MsbBitReader.acc` and `.n` by std.jpeg, `draw.Path.segs` and `draw.Mask`'s `image`, `x` and `y` read by std.font: 12 fields of 8 types. The other 36 are data (`fmt.Spec`'s, `url.Url`'s, the vectors' components).

Across a program's own modules, which today need no `pub` on a member: `selfhost/` and `tools/` reach 620 fields of 140 of their own types, call 79 of their methods and build 91 of their types by literal from another module than the type's (the code generator reads the checker's tables, the language server the AST and the checker's types).

## What other languages do

- **Rust**: every field and method is private to its module unless `pub`; `pub(crate)` widens to the crate. A struct with a private field can't be built by a literal or fully matched outside the module. Library code writes `pub` on almost every method.
- **Swift**: members of a `public` type are `internal` by default, visible in the whole module (the package being built), and `public` only when marked; `private` and `fileprivate` narrow to a declaration or a file. The memberwise initializer is internal.
- **Go**: an identifier is visible outside its package when it starts with a capital letter; a package is a directory, so files of one package see each other's lower-case fields.
- **Kotlin**, **C#**: Kotlin's members are public by default with `private` and `internal` (module-wide) to narrow; C#'s are private by default.

What informs the choice: Myla's module is a file, which is narrower than Rust's crate, Swift's module or Go's package. A rule at file scope reaches the 620 cross-module field reads of the compiler; a rule at the scope of a package (std, a `--package`, the program) reaches none of them. Every language that defaults to private pays for it with a marker on most methods of a library.

## Alternatives

Common to every alternative:

- A trait impl's methods are the trait's and stay public; a mark on one is an error.
- An actor's fields are already reached only through `self` in its own methods ([[Language/Concurrency#actors]]), which is stricter than any of the rules below; a mark on one is refused as saying nothing. An actor's methods may be marked.
- A struct literal of a type with a hidden field, and a struct pattern that names one, are errors where the field is hidden. A pattern that names only visible fields stays allowed, since a struct pattern may leave fields out.
- What reads members on the program's behalf keeps doing so: the derives' generated code (written in the type's module), the interpreter's report of a value and the native test harness's generated `repr` (it prints every field, as the interpreter's report does, from the test file's module: `selfhost/harness.my`, `repr_fn`).
- An enum's variants aren't concerned: an enum has no fields, and a hidden variant would make matches outside the module non-exhaustive.

### A. `pub` on each field and method, private to the file by default (Rust)

```myla fragment
pub struct Lru<K, V> {
    cap: int,                   // private to cache.my
    index: [K: int],
    slot_keys: [K],
    // …
}

impl<K: Eq + Hash, V> Lru<K, V> {
    pub fun len(self) -> int { return self.index.len() }
    pub fun get(var self, k: K) -> Option<V> { … }
    fun unlink(var self, i: int) { … }        // private to cache.my
}
```

- Rules: a field or method without `pub` is reached only from its own file. `pub` already is a keyword, so the grammar gains no word: `pub` before a field's name and before `fun` in an `impl`.
- Checker ([[selfhost/checker.my]]): a check beside `check_isolation` (the actor rule, `checker.my:7882`), called from `infer_field` (reads), `check_lvalue`'s `GetField` branch (writes), `infer_struct_lit`, `check_struct_pattern` and `infer_method_call`'s found-method branch; the module of the type from its qualified name (`std$cache$Lru`), the module of the code from `fun_name` (and `std_impls` for the standard library's impls on built-in types, as `is_task_cancel` does). Messages: `field 'slot_keys' of 'cache.Lru' is private to its module`, with a help naming a method of the same name when D178's getter exists.
- Parser and AST: `Parser.struct_decl` reads `pub` before a field (today `expected field name, found 'pub'`), the impl's method loop before `fun` (today `expected a method ('fun ...') in impl block, found 'pub'`); `ast.Field` gains a flag (four constructions in `selfhost/`, `dump_field`, `astcache.my`'s writer and reader, so `selfhost/embedded_std.my` changes at the next bootstrap); `FunData.is_pub` exists already. The interpreter and the back ends don't change.
- Tools: `tools/lsp` completes only what the place may reach; `tools/doc` leaves private members out of the API reference; `grammar/myla.ebnf`, `docs/Language/Grammar.md`, the tree-sitter grammar.
- Breaks: every program of more than one file. `selfhost/` and `tools/` need `pub` on 620 fields of 140 types and 79 methods, or the compiler doesn't build. In `lib/std/`, every method meant as API (between the 766 the module pages name and all 1,017), the 127 fields reached from another module and every field of the 32 types built by literal elsewhere: roughly 1,000 to 1,300 marks, and the 12 internal fields read across std modules need accessors, which are public API in turn.
- Cost: large and mechanical, in one release. A library's mistakes go the safe way: a forgotten `pub` hides an API member, which the module's own `#test` cases don't notice, as they are in the same file.

### B. Private to the package by default, `pub` for outside it (Swift)

The same syntax as A, at the scope of a **package**: the standard library (every `std.*` module), each `--package`, and the program's own modules (the project root) are one package each, as the loader already tells them apart (`resolve`: `std` in the std root only, a package's name in its directory, the rest in the project root, [[Language/Modules#packages-dependencies]]).

- Rules: a member without `pub` is reached from any module of its package. The program's own code is one package, so the compiler and the tools need no mark.
- Checker: as A, comparing the first segment of the two qualified names (`std$…`, `geo$…`, or neither) instead of the whole module.
- Breaks: only uses across packages. In the repository that is `lib/std/` against its users: the 79 fields and 61 methods reached from outside std, the 6 types built by literal outside it, and every API member a program outside the repository uses, so std still marks every API method and data field with `pub` (about the same 1,000 to 1,300 marks as A) but needs no accessor for its own cross-module reads.
- Cost: std's migration as in A, programs untouched. A forgotten `pub` is caught only by code outside std (examples, the wiki's blocks, the burn suites), not by a module's own `#test` cases.

### C. A `priv` marker, private to the file

Everything stays public as it is; `priv` hides a field or a method to its file.

```myla fragment
pub struct Lru<K, V> {
    priv cap: int,
    priv index: [K: int],
    priv slot_keys: [K],
    // …
}

impl<K: Eq + Hash, V> Lru<K, V> {
    fun get(var self, k: K) -> Option<V> { … }
    priv fun unlink(var self, i: int) { … }
}
```

- Rules: as A, inverted: hidden only when marked. `priv` is a new soft keyword (an identifier the parser takes as the marker before a field's name, `fun` or `async`; `tokens.keywords()` is pinned, so it can't be a hard one), declared `@soft "priv"` in the EBNF, added to the language server's keywords and the TextMate grammar.
- Checker, parser, AST, tools: as A.
- Breaks: nothing until a mark is written. Marking std: up to 465 fields of the 128 types nothing reaches from outside, and the helpers among the 251 unnamed methods. The 12 internal fields read across std modules can't be marked without accessors, so `Notifier.id`, `TcpStream.handle` and `ByteReader.pos` stay writable.
- Cost: small and gradual; a library's mistakes go the open way (a forgotten `priv` leaves a member public, as today).

### D. A `priv` marker, private to the package

C's syntax with B's scope: `priv` hides a member from other packages.

- Rules: a `priv` field or method is reached from any module of its package and nowhere else; outside, a struct literal of a type with a `priv` field and a pattern that names one are errors.
- Checker: as B; parser, AST, tools as C.
- Breaks: nothing until a mark is written. std can mark every field none of its users reaches: 627 of the 706 fields (706 − 79), all of `Lru`'s, `Notifier.id`, the stream handles, the codec readers' state, since std.http and std.bmp are in the same package; and every type no user builds by literal, 177 of 183, can be made opaque.
- Cost: as C, plus the package of a qualified name; inside a program `priv` protects nothing, as Swift's `internal` doesn't within its module.

| | A (Rust) | B (Swift) | C (`priv`, file) | D (`priv`, package) |
| --- | --- | --- | --- | --- |
| New keyword | no | no | `priv`, soft | `priv`, soft |
| Default | private | private outside the package | public | public |
| `selfhost/`, `tools/` must change | 620 fields, 79 methods | nothing | nothing | nothing |
| `lib/std/` must change before the release | ≈1,000–1,300 `pub`, accessors for 12 fields | ≈1,000–1,300 `pub` | nothing | nothing |
| What std can hide | everything | everything | 465 fields, helpers; not the 12 shared ones | 627 fields, helpers, the handles |
| A forgotten mark | hides an API member | hides an API member | leaves a member open | leaves a member open |
| A framework package's `View` and `Window` (D314) | protected | protected | protected | protected |

## Recommendation

**D: a `priv` marker on fields and methods, private to the package.** It protects exactly what MYLA-433 and the GUI plan name (std's handles and caches against programs, a framework package's types against applications), breaks no program, and needs no accessor for std's own modules reaching each other's internals (std.http reading a notifier's number), which a file-scoped rule would leave public. A and B buy a safer default with a migration of every library method and, for A, of the compiler itself; Myla's top-level `pub` is per file, but members follow their type (the Modules page), and a package-wide `priv` keeps that: what it adds is a boundary between a library and its users, which is the boundary the task is about.

If the owner prefers private by default, B over A: the same std migration, without the 620 marks in the compiler.

## The decision, as it would be worded

| # | Date | Decision | Rationale |
|---|------|----------|-----------|
| D3xx | 2026-12-.. | **A field or method may be `priv`: reached only from the modules of its package** ([[MYLA-433]]). A package is the standard library, a `--package`, or the program's own modules. `priv` is a soft keyword before a field's name or a method's `fun` (or `async`); outside the package a `priv` field can't be read, written or named in a struct pattern, a type with one can't be built by a struct literal, and a `priv` method can't be called. A trait impl's methods can't be `priv`; an actor's fields need no mark. The derives, the interpreter's report and the native harness still reach every field. Unmarked members stay public | The owner's choice of option D of [[Project/Proposals/Private-fields-and-methods]]. std's handles and caches (`Notifier.id`, `Lru.slot_keys`) and a GUI framework's types can keep their invariants against programs; nothing breaks; std's modules keep reaching each other's internals. Rust's and Swift's private default would mark some 1,000 to 1,300 of std's members `pub`, and Rust's file scope 620 fields of the compiler's own |

## Staged plan

1. **The compiler's side** (one pull request, no seed): the parser and `ast.Field`'s flag, `astcache.my`, the checker's rule and messages, the harness's exemption, the language server's completion, `tools/doc`, the grammar and the tree-sitter grammar (regenerated). Tests first: `examples/errors/type_priv_field_outside.my`, `type_priv_field_written_outside.my`, `type_priv_method_outside.my`, `type_priv_struct_literal_outside.my`, `type_priv_struct_pattern_outside.my`, `type_priv_on_trait_impl_method.my`, `parse_priv_misplaced.my`, each with its pinned `.stderr`; a burn test `test_priv_members.py` that loads a `--package` and the standard library and checks that the package's own modules and std's reach their `priv` members, a program can't, and `myla run` and the native build of an allowed program agree (`run_source_both_now`); a case of the native harness whose result is a std type with `priv` fields (the report must equal the interpreter's); a language-server scenario (completion outside the package lists no `priv` member). Docs: [[Language/Modules#visibility]], [[Language/Methods-and-traits]], [[Language/Grammar]], the skill's syntax and builtins references.
2. **Marking the modules the seed doesn't compile** (no seed needed): `task`, `cache`, `deque`, `heap`, `set`, `net`, `http`, `digest`, `regex`, … The embed tool that writes `selfhost/embedded_std.my` is built from the sources, so the new parse reaches the embedded library; `myla test lib/std/<m>.my --stdlib lib` and `--native` per module, and the examples and wiki blocks as the users.
3. **A `Stage:` commit** (D207) of `scripts/update-seed.sh`, once the compiler of step 1 is in master.
4. **Marking the modules the seed compiles**: `bytes` (`ByteReader`, `ByteWriter`, the bit readers), `io` (`Buffered`'s buffer), `fs`, `process`, `fmt`, `num` ([[.claude/skills/myla/reference/compiler.md]] lists them).

Each module's marks are a commit of their own with the module's page updated (a `priv` field disappears from the page's type listing).

## Open questions for the owner

1. Private by default or a marker: D (`priv`, recommended), or B (Swift's default, std's API marked `pub`)?
2. The scope: the package (recommended), or the file, as top-level `pub` is (C)?
3. Read-only fields: should a field be readable outside and writable only inside (Swift's `private(set)`), which would let `Image.width` stay a field instead of becoming a method? Not in the recommendation; it is a third state.
4. Within a program: is a narrower `priv` for a program's own modules wanted later (a file scope beside the package one), or does the program's own code stay open?
5. Should the 36 data fields std's modules read across each other (`url.Url`'s, `fmt.Spec`'s) be left public, as recommended, or reached through methods?
