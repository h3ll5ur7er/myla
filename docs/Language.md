# Language

The reference for Myla (version 1.0). These pages and the decisions on [[Project/Decisions]] define the language; the self-hosted toolchain implements it, and where it behaves differently, the difference is a bug ([[Project/Known-issues]]). Until November 2026 the Python toolchain was the language's definition (D71, replaced by D101), and the tests still compare with its recorded answers ([[Development/Testing]]).

[SUBPAGES]

## Design in brief

- **Statically typed, explicitly sized.** Integers are `int8` … `int64` and `uint8` … `uint64`, with `int` an alias for `int32`. There is no implicit conversion between numeric types; arithmetic that overflows the type's width is a runtime error where programs are run and tested, and wraps in a plain build (D175; `x.wrapping_add(y)` wraps everywhere). Use `as` to convert.
- **Value semantics.** Assignment, arguments and returns copy values: structs, tuples, enums, lists, maps and builders alike. Lists, maps and builders are reference-counted and copy-on-write, so copies are cheap.
- **Immutable by default.** `let` bindings can't be changed, and neither can anything inside them; `var` allows both.
- **Mostly statements.** `if` and loops are statements; `match` is an expression, and so are lambdas.
- **Newlines end statements.** A `;` may replace that line break to put several statements on one line (D61). Blocks use braces; indentation doesn't matter.
- **Errors as values.** `Option<T>` and `Result<T, E>` with the `?` operator; no exceptions. `panic`, `assert` and `unreachable` stop the program.
- **Everything checked before running.** The interpreter and the native backends (x86-64 and aarch64 Linux, wasm32 on WASI) all run only programs the checker accepted, and must agree on everything they print. Where a target lacks something (processes and threads on wasm32), the difference is the platform's, not the language's; [[Language/Targets]] lists what each target can do.

## Pages

| Page | Covers |
| --- | --- |
| [[Language/Lexical-structure]] | Comments, identifiers, keywords, literals, f-strings, newlines |
| [[Language/Types]] | Every built-in type, aliases, function types, `Option`/`Result` |
| [[Language/Expressions-and-operators]] | Precedence, operator typing, casts, `|>`, `>>`, `_`, `?`, evaluation order |
| [[Language/Statements]] | Bindings, assignment, control flow, scopes, return analysis, the entry point |
| [[Language/Structs-enums-and-match]] | Data types, patterns, exhaustiveness, recursive enums |
| [[Language/Functions-and-closures]] | Functions, function values, lambdas, captures, partial application |
| [[Language/Methods-and-traits]] | `impl`, receivers, traits, operator overloading, `#derive(Eq)`, bounds |
| [[Language/Generics]] | Generic functions and types, inference, monomorphization |
| [[Language/Collections-and-strings]] | Lists, maps, strings, `format`, `StringBuilder`, chars |
| [[Language/Modules]] | Imports, `pub`, `priv` fields and methods, packages, resolution rules |
| [[Language/UI-library]] | `lib/ui`, the declarative UI framework beside the standard library: views, modifiers, controls, bindings, themes, the app loop, the test driver; the `view` declaration with its `state`, action blocks and `$` bindings (D419 to D426) |
| [[Language/Standard-library]] | `print` and the other built-in functions; `std.io`, `std.fs`, `std.process`, `std.fmt`, `std.slice`, `std.math`, `std.num`, `std.time`, `std.task`, `std.json`, `std.toml` |
| [[Language/Concurrency]] | D89 to D97, D107, D110, D124: `async`/`await`, `async let`, actors, `std.task` (`all`, `cancel`, `yield`, `sleep`, `timeout`), the scheduling order |
| [[Language/Attributes-and-testing]] | `#main`, `#test`, `#derive`, `#allow`, `#track_caller`, `const`, `assert`/`panic`/`unreachable`, runtime errors |
| [[Language/Targets]] | What every target guarantees, and what differs: processes, workers, files, stacks, memory |
| [[Language/Grammar]] | The grammar in EBNF |

The reasons behind each rule are recorded as numbered decisions (D1 onwards) on [[Project/Decisions]]. When a rule is broken, the message underlines the place, often with a note (`'x' is declared here`) or a `help: did you mean 'count'?` line for a misspelt name.
