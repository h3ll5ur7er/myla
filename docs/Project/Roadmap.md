# Roadmap

[TOC]

## How Myla got here

1. **A scripting language interpreted in Python.** The tree-walking interpreter came first and defined the semantics until the Python toolchain was retired (D101, [[MYLA-219]]).
2. **Native compilation.** An x86-64 backend without libc was added because native code would be neat and faster. It was: compiled programs run far faster than interpreted ones.
3. **Self-hosting.** Once the language could carry it, the compiler was rewritten in Myla, roadblock by roadblock, until it compiled itself to a fixed point (v1.0).
4. **After self-hosting**, the bootstrap was too slow to iterate on: building the Myla compiler took over a minute with the Python toolchain, and the first self-built round about four more. That led to three ideas:
   - rewrite the first stage in Rust to speed up and streamline the bootstrap: the origin of the [[Architecture/Rust-edition]] (removed in October 2026, [[MYLA-70]]);
   - write more sample programs, which motivated the language server ([[Architecture/Editor-tooling]]);
   - a concurrency system close to Swift's actors, which the Rust edition prototyped partially ([[MYLA-61]] records what it taught).

Measurements in October 2026 showed that the bootstrap's slowness comes from two hot spots in the Python toolchain's code generator and allocator, not from Python itself; fixing them brought the whole bootstrap down to about 8 seconds ([[MYLA-60]], [[MYLA-16]], [[Development/Bootstrap]]).

## Milestones

| Milestone | Theme | Status |
| --- | --- | --- |
| v0.0 | Python toolchain: front end, tree-walking interpreter, x86-64 compiler, `#main`/`#test` | Done |
| v0.2 | Data modelling: `enum` + `match`, tuples, generics (monomorphized), `Option`/`Result` + `?`, recursive enums, reference counting | Done |
| v0.3 | Collections and operators: lists, maps (copy-on-write), the string toolkit, `StringBuilder`, bitwise operators, casts, hex/binary/octal literals, `break`/`continue`, `const`, `assert`/`panic`/`unreachable` | Done |
| v0.4 | Abstraction: methods and `impl`, function types, lambdas and closures, `|>`/`>>`/`_`, traits, operator overloading, `#derive(Eq)`, bounds | Done |
| v0.5 | Modules and runtime: imports, `pub` and re-exports, the standard library, floats, `char` and UTF-8, freestanding I/O, generic traits, f-strings | Done |
| v0.6–v0.9 | Self-hosting bring-up: lexer, parser, checker, code generator and loader ported to Myla, each tested against the Python oracle | Done |
| **v1.0** | **Self-hosted: three-stage byte-identical fixed point** (30 June 2026) | **Done** |
| post-1.0 | Subprocesses (`std.process.run`), the self-hosted CLI with `run`/`test`/`build`, the language server, the VS Code extension, the Rust edition (removed in October 2026) | Done (July 2026), with open issues |
| October 2026 | The mid-level IR with its verifier, every function through it (D79, D85); guaranteed tail calls (`become`, D87); the project tool with Git dependencies (D73); tools in Myla (language server, REPL, grammar generator, D71) | Done |
| October 2026 | Concurrency: `async`/`await`, structured child tasks, actors, on a multi-threaded work-stealing native runtime (D89 to D97, [[MYLA-61]]) | Done |
| November 2026 | The bootstrap from a committed seed, `bootstrap/seed.s`, with `as` and `ld` alone ([[MYLA-218]]); the Python toolchain retired, the tests answered from its recorded answers ([[MYLA-219]], D101) | In review |
| November 2026 | The runtime in Myla (`std.rt` over `std.platform`, D117, [[MYLA-162]]); backends of Myla's own for Linux on aarch64 ([[MYLA-163]]) and wasm32 on WASI (D125, [[MYLA-158]]), with the checker and interpreter in a web page | In review |
| November 2026 | x86-64 Windows: programs that link only system DLLs, cross-built on Linux and tested under Wine and on a Windows runner, and the bootstrap on Windows from a third seed (D209 to D216, [[MYLA-165]]); the website with the docs, the reference, a playground and a course, deployed from master (D208, [[MYLA-159]]) | In review |

The milestone numbering was locked by D23: self-hosting is the destination (v1.0), reached through the feature milestones. The detailed per-version designs are in [[Archive]].

## Next

After the first two new targets, the [[Project/Reflection-2026-11]] set the order: not a fifth target yet, but the boundary around the IR made solid, so that the next target costs translation only ([[MYLA-62]]):

1. **Fix** wasm's shadow stack and trap reports ([[MYLA-261]]).
2. **Specify** the IR as a contract with conformance programs ([[MYLA-264]]), the targets' capabilities and the edge cases on the language pages ([[MYLA-266]]), and the calling-convention question ([[MYLA-272]]).
3. **Consolidate**: a target description ([[MYLA-262]]), the backend glue as IR ([[MYLA-263]]), one layout module ([[MYLA-185]]), the platform interface in Myla's terms ([[MYLA-265]]), an object model instead of GAS text ([[MYLA-269]]).
4. **Verify**: every suite on every target ([[MYLA-268]]), memory ordering on arm64 hardware ([[MYLA-267]]), benchmarks on the new targets ([[MYLA-270]]).
5. **Then** a register allocator for every target ([[MYLA-257]]), the wasm stackifier and binary writer ([[MYLA-158]]), macOS ([[MYLA-164]]) and the C FFI ([[MYLA-166]]).

Since then the IR's contract, the targets' capabilities, the backend glue as IR and every suite on every target are done ([[MYLA-264]], [[MYLA-266]], [[MYLA-263]], [[MYLA-268]]), and two items of step 5 came first: Windows ([[MYLA-165]], with the part of the platform interface it needed, D209) and the website ([[MYLA-159]]). Open from steps 2 to 4: the calling convention ([[MYLA-272]]), the target description ([[MYLA-262]]), one layout module ([[MYLA-185]]), the rest of the platform interface ([[MYLA-265]]), the object model ([[MYLA-269]]) and the benchmarks on the new targets ([[MYLA-270]]).

## Earlier plans (October 2026)

1. **Quick wins**:
   - ~~make the bootstrap fast~~: done, 5 minutes → 8 seconds ([[MYLA-60]], [[MYLA-16]]);
   - ~~DWARF line tables so gdb steps through Myla source~~: done for the Python backend, `myla build -g` ([[MYLA-71]]);
   - ~~the `myla` agent skill ([[MYLA-68]]) and GitHub Actions CI ([[MYLA-69]])~~: done.
2. **Make the existing toolchains correct.** The October 2026 review found parity and memory bugs. All the urgent ones are fixed: the Python backend's ([[MYLA-2]], [[MYLA-3]], [[MYLA-4]], and [[MYLA-10]] for diagnostics) and the self-hosted compiler's ([[MYLA-21]], [[MYLA-22]]); the Rust edition, with its own miscompiles, was removed ([[MYLA-70]]). The medium and low ones are on [[Project/Known-issues]].
3. **Close the self-hosted gaps**: ~~floats~~ (done, [[MYLA-29]]), ~~the module loader~~ (done, [[MYLA-30]]), ~~diagnostics~~ (done, [[MYLA-28]]), so that the self-hosted toolchain can replace the Python one for everyday use; since November 2026 it is the only one (D101).
4. **Performance**: ~~string reclamation~~: done, strings are reference-counted (D62, [[MYLA-18]]).
5. **Tooling in Myla**: in the end, all tooling should be written in Myla, not only the compiler. The steps are tasks in the `Tooling in Myla` epic:
   - ~~a machine-readable grammar description, from which a generator written in Myla emits the tree-sitter grammar, tied to the compiler by tests~~: done, [[grammar/myla.ebnf]] and `tools/grammar` ([[MYLA-77]]). The parsers stay hand-written for their error messages; the grammar can't be derived from their code, so the description is the source and the tests keep both in step;
   - ~~standard-library groundwork: reading stdin and JSON~~: done ([[MYLA-78]], [[MYLA-79]], with byte ranges of strings, [[MYLA-85]]);
   - ~~a language server written in Myla on the self-hosted front end, with the Python server's tests as parity tests~~: done, with resolution by scope, imports and type and semantic tokens from the compiler's own lexer; the VS Code extension starts it ([[MYLA-80]]);
   - ~~`myla test` parity in the self-hosted CLI and a REPL~~: done ([[MYLA-81]], [[MYLA-82]]);
   - ~~finally retiring each Python tool once its Myla replacement passes the parity tests~~: done, the Python language server is removed ([[MYLA-83]]); the Python toolchain stayed as the bootstrap and the semantics reference (D71) until the seed bootstrap replaced it (D101, [[MYLA-219]]).

## Ideas

Bigger directions, collected as tasks in the `Roadmap ideas` epic: three are done ([[MYLA-61]], [[MYLA-67]], [[MYLA-64]]), other platforms are planned in steps, the rest are ideas.

| Idea | Task | Notes |
| --- | --- | --- |
| Swift-style actors and structured concurrency | [[MYLA-61]] | Safety from the checker (isolation, sendability, no locks), not runtime deadlocks |
| A mid-level IR between checker and code generators | [[MYLA-67]] | Checkable reference counting, optimisations (slot reuse, register allocation, retain/drop elision, inlining), small backends |
| Other platforms through Myla's own backends (no LLVM, D117) | [[MYLA-62]] | De-risked ([[MYLA-160]], [[MYLA-242]]), the runtime in Myla ([[MYLA-162]]), the aarch64 and wasm32 backends ([[MYLA-163]], [[MYLA-158]]) and x86-64 Windows built ([[MYLA-165]], LLVM's assembler and linker there, D211); next the work above, then macOS ([[MYLA-164]]) and a C FFI both ways ([[MYLA-166]], [[MYLA-241]]) |
| A WebAssembly target | [[MYLA-158]] | Built: programs as WASI modules, the checker and interpreter in a page (`tools/wasm/myla.mjs`); next a stackifier and a binary writer |
| A website: Angular webapp with docs, an online editor and a gamified tutorial | [[MYLA-159]] | Built (D208): static, on GitHub Pages from master, the checker and interpreter in play.wasm, a learner's progress in the browser; [[Architecture/Website]] |
| Debugger | [[MYLA-66]] | First step: line tables ([[MYLA-71]]) |
| Better error messages | [[MYLA-65]] | Files, spans, notes, several errors per run |
| A project tool like cargo | [[MYLA-64]] | Manifest, dependencies, `myla new/build/run/test`; grows out of `selfhost/main.my` |
| A declarative GUI system inspired by SwiftUI | [[MYLA-63]] | Planned ([[Project/GUI-plan]]): drawing and fonts are std modules (D313), the window layer too (D314), and their next steps and the language changes it wants are tasks of round 8 ([[Project/Follow-up-plan#round-8-2026-12-01]]); GPU drawing would need a C FFI |

## Proposed after 1.0

Ideas not yet decided or scheduled (from the decision log and the feature catalogue in [[Archive/future-features]]):

- `**` and `**=` (compound assignment itself is built, D104);
- custom operators (D18) and user-defined macros / attributes;
- sets (D39: as a thin layer over maps);
- by-reference closure capture with `ref` (D15, D48);
- trait objects (`#derive(Ord)` is decided, D113, not yet built), user-defined bounds beyond operators;
- associated functions (`Type.new()`), named-field enum variants (D32), `@` bindings and range patterns (D33);
- `exec` from the language runtime beyond `std.process` (D29); the package manifest is built ([[Architecture/Project-tool]]).
