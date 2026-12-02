---
id: MYLA-184
title: "The #test convention in selfhost/: 1,164 of 1,259 value-returning functions have none"
type: chore
status: todo
priority: medium
labels: [selfhost, tests, docs]
---
Found by the October 2026 review of the whole project ([[Project/Review-2026-10]]). [[Development/Conventions]], the `myla` skill and [[Architecture/Self-hosted-compiler]] say every value-returning function in `selfhost/` carries `#test` cases; `tests/burn/test_examples_tests.py` enforces it only for `examples/`. Counted on 2026-10-31: lexer 21 of 21 untested, parser 103 of 108, checker 296 of 299, lower 85 of 85, interp 180 of 183, codegen 182 of 194. The tests that exist are meaningful.


Also a decision question from the review's §11.10, tracked with the others in `Review decisions/` ([[MYLA-201]] to [[MYLA-217]]).

## Options

- **A. Enforce it for `selfhost/`**: a burn test like the one for `examples/`, and some 1,160 functions to cover, many of which need a whole AST or IR to be called.
- **B. Restate it**: "every function in `examples/` and the standard library; in the self-hosted compiler, functions that can be tested in isolation", with the three places that state it agreeing.
- **C. B plus a ratchet**: a burn test that counts the `selfhost/` functions with `#test` cases and fails when the count drops, so new pure helpers come with cases.

## Recommendation

**C.** The convention becomes true as written, and coverage can only grow; starting with the pure helpers of `ir.my`, `lower.my` and `util.my`.

## Decision

**D109 (2026-11-01).** The owner: "soft enforce >80 % coverage". A burn test reports the share of value-returning functions with `#test` cases per module and overall, and warns without failing while the overall share is below 80 %.

- [x] Decided (D109): at least 80 %, softly enforced; it used to read: enforce the convention for `selfhost/` (and start with the pure helpers of `ir.my`, `lower.my`, `util.my`), or restate it as "the examples, and the self-hosted compiler where a function is testable in isolation"
## Approach

The owner's point: a case is only an input and an output, and the toolchains already compute both, so cases can be generated rather than written. Measured on 2026-11-01 (1,272 value-returning functions in `selfhost/`, 96 with cases):

| Kind | Functions | Generated cases |
| --- | --- | --- |
| Free function, simple inputs (numbers, `str`, `char`, `bool`, lists and options of them) | 267 | Directly: argument and result literals |
| Free function taking compiler data (AST, IR, tokens, types) | 415 | Where the values print as Myla expressions of bounded size (struct literals, enum constructors), or built by a helper call (`#test(parse_expr_text("1 + 2"))[…]`: arguments may be any expression without local variables) |
| Method (`self` / `var self`) | 590 | **Not possible today**: `#test` on a method is a parse error ("expected a method ('fun ...') in impl block, found '#'") |

So 80 % needs `#test` on methods: the receiver as the first argument (`#test(C { n: 2 }, 3)[5]` above `fun add(self, k: int)`), and for `var self` methods the result only. That is a language change for the owner to decide.

The harvester: the Python interpreter runs the self-hosted compiler (`selfhost/gen_main.my`, the interpreter, the loader) over the examples and the error corpus with a hook on function entry and return. It records each call whose arguments and result print as Myla expressions under a size limit, keeps a few distinct cases per function (small ones first, every enum variant of the result where it can), and writes them as `#test` lines above the function. Generated cases record what the compiler does today (regression tests, not a specification), and a person reads them before they are committed. It needs the Python interpreter, so it runs before [[MYLA-219]] removes it; the self-hosted interpreter could carry the same hook later.

- [x] The three places that state it agree with the decision ([[Development/Conventions]] and the `myla` skill state D109's 80 %; [[Architecture/Self-hosted-compiler]] no longer states a rule of its own)
- [x] The burn test: coverage per module and overall, a warning below 80 % (in the test output and as a CI annotation): `tests/burn/test_selfhost_coverage.py`, `scripts/test_coverage.py`
- [x] `#test` on methods (D116, [[MYLA-236]])
- [x] The harvester (`scripts/harvest_tests.py`); a first round of cases generated, validated by both runners and committed
- [x] The share past 80 %
- [x] Receivers for the methods on the compiler's state objects: receiver factories and AST factories (the owner's choice, with more workloads)

## Evidence

- First round (2026-11-01): the harvester ran the self-hosted CLI in the Python interpreter over 342 workloads (`check`, `build`, `test`, `run` of the 32 examples, `check` of the error corpus) in about 40 minutes on 4 cores, recorded calls of 335 functions and wrote 852 cases (at most three per function, spread over the recorded sizes, each at most 220 characters of arguments and result). Both runners pass every case; validation removed none.
- Coverage of value-returning functions in `selfhost/`: 97 of 1,274 (8 %) before, 432 of 1,274 (34 %) after.
- What stops it at a third: 540 of the functions without cases are methods on the compiler's state objects (`Checker` 150, `CodeGen` 106, `Parser` 98, `Interp` 93, `Lower` 74, `Norm` 19), whose receiver is the whole state and can't be written as a literal; and most of the 259 free functions without cases are on paths the examples don't reach (the REPL, the project commands, `fetch`, rare diagnostics) or take compiler state. Raising the size limit adds almost nothing (5 functions under 400 characters on a probe).
- Second and third rounds (2026-11-01, after the owner chose receiver factories and more workloads): factories build the compiler's state from a one-line snippet (`parser_on`, `checker_on` without the prelude, `interp_on`, `codegen_on`, `lower_on` with an entry block) and AST values from snippets (`expr_of`, `stmt_of`, `type_expr_of`, `block_of`, `pattern_of`, `fun_of`); `generate` runs every function without cases in the Python interpreter, factory parameters from snippet sets, other parameters from recorded values or pools by type, and stops a call before any I/O primitive runs. New workloads: five REPL sessions, a project with a path dependency (`build`, `run`, `test`, `check`), `clean`, `new`, `fetch` from a local Git repository, `build -g`. Three small functions got hand-written cases.
- Coverage of value-returning functions in `selfhost/`: 8 % → 34 % → 61 % → 70 % → **80.2 %** (1,030 of 1,285); `#test` lines in `selfhost/` 297 → 1,898, 524 of them with a factory. One case per function that needs factory state, as each costs a factory call in each runner: the burn suite went from 383 s to about 430 s.
- Validation found a bug: the self-hosted interpreter dropped an argument's change to a `var self` receiver ([[MYLA-238]], fixed), and with it a difference in the read-only receiver's order between the interpreters and native code ([[MYLA-237]]).
- A first version of `generate` let a function that makes directories run with pooled names: seven `myla new` skeletons appeared in the checkout (removed; no tracked file was touched). Generated calls now stop before any I/O primitive runs and work in `build/harvest/sandbox`.
- Gates: unit 626, integration 2, burn 835 (5 skipped) and the extension's 54 tests pass on commit b4100ff, the last of the third round; the bootstrap reaches its byte-identical fixed point (6,194,029 bytes).

## Reopened (2026-11-06)

**Reopened by [[Project/Review-2026-11]] (R15).** `test_selfhost_coverage` reports 70 percent (1,148 of 1,629), below D109's 80 percent, and only warns; the denominator grew by 343 functions (the runtime in Myla, the IR backends: `ssa.my` 4 percent, `ir_x86.my` 32 percent, `ownership.my` 0) and the harvester that reached 80 left with the Python toolchain. About 480 of the generated cases are bound to the AST and `SrcSpan` shape (a refactor rewrites hundreds of literals) and nothing marks a case as generated.

- [ ] A decision: a ratchet on the count (CI fails when the number of tested functions drops), or the harvester's recording hook ported to `interp.my` so cases regenerate after a refactor
- [ ] Generated cases marked (`// generated`) so a refactor may drop and regenerate them
- [ ] [[Development/Testing]] and this task say 70 percent until it is 80

## Back end (round 8, wave 2, lane H2)

The share of value-returning functions with `#test` cases in the back end's files, by `scripts/test_coverage.py` on `2543b8a9`.

Before:

| Module | Tested | Of | Share |
| --- | ---: | ---: | ---: |
| `anf.my` | 18 | 35 | 51 % |
| `codegen.my` | 199 | 244 | 82 % |
| `dwarf.my` | 15 | 16 | 94 % |
| `harness.my` | 15 | 32 | 47 % |
| `hoist.my` | 3 | 10 | 30 % |
| `inline.my` | 2 | 14 | 14 % |
| `interp.my` | 224 | 311 | 72 % |
| `ir.my` | 42 | 57 | 74 % |
| `ir_a64.my` | 9 | 16 | 56 % |
| `ir_util.my` | 4 | 5 | 80 % |
| `ir_wasm.my` | 5 | 6 | 83 % |
| `ir_x86.my` | 28 | 85 | 33 % |
| `lower.my` | 105 | 208 | 50 % |
| `ownership.my` | 0 | 5 | 0 % |
| `ranges.my` | 4 | 9 | 44 % |
| `runtime_a64.my` | 0 | 0 | - |
| `runtime_wasm.my` | 9 | 20 | 45 % |
| `runtime_x86.my` | 0 | 2 | 0 % |
| `ssa.my` | 1 | 25 | 4 % |
| `test_programs.my` | 10 | 10 | 100 % |
| **back end** | **693** | **1,110** | **62 %** |

After (387 new cases; the denominator grew by the seven fixtures the cases build their values with, six of which have a case of their own):

| Module | Tested | Of | Share |
| --- | ---: | ---: | ---: |
| `anf.my` | 25 | 35 | 71 % |
| `codegen.my` | 216 | 244 | 89 % |
| `dwarf.my` | 15 | 16 | 94 % |
| `harness.my` | 29 | 33 | 88 % |
| `hoist.my` | 11 | 11 | 100 % |
| `inline.my` | 14 | 14 | 100 % |
| `interp.my` | 243 | 311 | 78 % |
| `ir.my` | 59 | 59 | 100 % |
| `ir_a64.my` | 10 | 16 | 62 % |
| `ir_util.my` | 5 | 5 | 100 % |
| `ir_wasm.my` | 6 | 6 | 100 % |
| `ir_x86.my` | 49 | 85 | 58 % |
| `lower.my` | 123 | 209 | 59 % |
| `ownership.my` | 4 | 5 | 80 % |
| `ranges.my` | 10 | 10 | 100 % |
| `runtime_a64.my` | 0 | 0 | - |
| `runtime_wasm.my` | 17 | 20 | 85 % |
| `runtime_x86.my` | 0 | 2 | 0 % |
| `ssa.my` | 24 | 26 | 92 % |
| `test_programs.my` | 10 | 10 | 100 % |
| **back end** | **870** | **1,117** | **78 %** |

How the IR is written in a case: `ir.my`'s `ir_func_of(slots, temps, blocks)` and `test_slot(ty, size)`, and per file a fixture of the shape the pass looks for (`hoist.my`'s `loop_fixture`, `ranges.my`'s `counting_loop`, `ssa.my`'s `test_builder`, `lower.my`'s `lower_with`, `harness.my`'s `gen_on`). Every case was read against the function's contract; none needed a wrong value pinned. Several pin a boundary or a past bug: the constant folding's int32 overflow (wrapped in a plain build, left to trap in a checked one, D175) and its shifts past the width, the scopes that share frame cells (MYLA-183), a stack parameter's offset above `%rbp` (D119), a become's call that stays a call (MYLA-263), `-0.0` and `0.0` as one map key (D198), a column counted in characters but an offset in bytes.

What is left, and why:

- **Methods of `impl CodeGen` outside `codegen.my`** (`ir_x86.my` 35, `ir_a64.my` 6, `runtime_x86.my` 2, `ownership.my`'s `expand_ownership`): a case on a method of another module's type is silently never run ([[MYLA-1165]]), so a case there would only count as coverage. Most of them emit assembly text into the generator's state as well.
- **`lower.my`'s methods that lower an expression** (`call_target`, `match_expr`, `operand_addr`, `format_call`, …): they read the checker's types by expression id, which a snippet from `expr_of` doesn't share with `codegen_on`'s checker; a case needs the whole program's state. `ir_x86.my`'s `live_ranges` takes ten tables only `alloc_regs` builds. Likewise `lower.my`'s per-type routines (`walk_ir`, `clone_ir`, `map_put_ir`, …): their result is a long IR text.
- **`interp.my`'s evaluation and scheduling** (`eval_match`, `run_case`, `wake_parked`, `next_ready`, …): they need a running program's state; the I/O ones (`fd_wait_over`, `write_report`, `sched_from_env`) read the host.
- **`ssa.my`'s `fill_join` and `trivial`**: they need joins made by the builder first, which a case's arguments can't do.
- **Long text**: `dwarf.my`'s `abbrev_section`, `runtime_x86.my`'s float tables, `runtime_wasm.my`'s `wasm_module`, `wasi_calls` (a table a case would only restate).
