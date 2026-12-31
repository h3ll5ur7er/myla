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

- [x] A decision (D990: a ratchet, per module, in `tests/burn/test_selfhost_coverage.py`, built by [[MYLA-2556]]): a ratchet on the count (CI fails when the number of tested functions drops), or the harvester's recording hook ported to `interp.my` so cases regenerate after a refactor
- [ ] Generated cases marked (`// generated`) so a refactor may drop and regenerate them
- [x] [[Development/Testing]] says what `scripts/test_coverage.py` counts (64 % on 2026-12-31, 72 % without `embedded_std.my`). The generated cases that see one answer only are [[MYLA-2593]] and [[MYLA-2594]]

## Round 8, wave 2: lane H1 (the front end's files)

Lane H1 raises the share in the front end's and the drivers' files (lane H2 has the back end's). Measured with `scripts/test_coverage.py` at `2543b8a9`; overall then 1,568 of 2,610 (60 %), of which `embedded_std.my`'s 183 functions (the generated copy of `lib/std`, none with cases) are 7 points.

Before (H1's files):

| Module | Tested | Of | Share |
| --- | --- | --- | --- |
| lexer.my | 44 | 53 | 83 % |
| tokens.my | 9 | 9 | 100 % |
| parser.my | 137 | 178 | 77 % |
| ast.my | 25 | 44 | 57 % |
| astcache.my | 12 | 55 | 22 % |
| loader.my | 75 | 136 | 55 % |
| checker.my | 441 | 610 | 72 % |
| builtins.my | 15 | 17 | 88 % |
| diag.my | 11 | 19 | 58 % |
| unicode.my | 3 | 4 | 75 % |
| util.my | 10 | 10 | 100 % |
| stdroot.my | 5 | 7 | 71 % |
| project.my | 34 | 50 | 68 % |
| project_cmd.my | 4 | 19 | 21 % |
| fetch.my | 5 | 14 | 36 % |
| repl.my | 18 | 24 | 75 % |
| driver.my | 15 | 38 | 39 % |
| main.my and the `*_main.my` drivers | 8 | 19 | 42 % |
| **H1 together** | **871** | **1,306** | **67 %** |

After (lane H1, 426 cases added, 8 of them on the 8 factories the cases needed, each with a case of its own: `parser.decl_of`, `astcache.written` and `reader_on`, `loader.tokens_of`, `loader_on`, `module_exporting` and `renamer_on`, `project.doc_of`):

| Module | Before | After |
| --- | --- | --- |
| lexer.my | 44 of 53 (83 %) | 53 of 53 (100 %) |
| tokens.my | 9 of 9 (100 %) | 9 of 9 (100 %) |
| parser.my | 137 of 178 (77 %) | 147 of 179 (82 %) |
| ast.my | 25 of 44 (57 %) | 43 of 44 (98 %) |
| astcache.my | 12 of 55 (22 %) | 53 of 57 (93 %) |
| loader.my | 75 of 136 (55 %) | 108 of 140 (77 %) |
| checker.my | 441 of 610 (72 %) | 494 of 610 (81 %) |
| builtins.my | 15 of 17 (88 %) | 16 of 17 (94 %) |
| diag.my | 11 of 19 (58 %) | 19 of 19 (100 %) |
| unicode.my | 3 of 4 (75 %) | 4 of 4 (100 %) |
| util.my | 10 of 10 (100 %) | 10 of 10 (100 %) |
| stdroot.my | 5 of 7 (71 %) | 6 of 7 (86 %) |
| project.my | 34 of 50 (68 %) | 44 of 51 (86 %) |
| project_cmd.my | 4 of 19 (21 %) | 6 of 19 (32 %) |
| fetch.my | 5 of 14 (36 %) | 7 of 14 (50 %) |
| repl.my | 18 of 24 (75 %) | 21 of 24 (88 %) |
| driver.my | 15 of 38 (39 %) | 20 of 38 (53 %) |
| main.my and the `*_main.my` drivers | 8 of 19 (42 %) | 8 of 19 (42 %) |
| **H1 together** | **871 of 1,306 (67 %)** | **1,068 of 1,314 (81 %)** |

Overall (H2's files as at `2543b8a9`): 1,765 of 2,618 (67 %; 72 % without `embedded_std.my`'s 183). What the cases pin: the AST dumps and name walks; the reports and the source line under them; the lexer's escapes, f-string holes and lazy lexing; every reader of the parse cache, each as a round trip of what the parser made; the loader's import resolution, module ids, D186 reading notes and renaming, on a loader whose files are editors' buffers (no disk); the checker's map keys, derives, slices, `#allow`, `#track_caller` and `#test` checks with their error messages; the harness report, build and import commands; dependencies, lock entries and project descriptions. No case showed a bug. Each touched file's `myla test` passes (checker.my, the slowest: 1,194 cases in 11.6 s interpreted, 1,070 in 8.6 s before); the bootstrap reaches its byte-identical fixed point (38,452,002 bytes), `scripts/check-seed.sh` says the committed seed bootstraps the sources, and `tests.burn.test_check_cost` with `tests.burn.test_lazy_std` pass (12 tests).

What remains without cases in H1's files, and why:

- **I/O and processes**: the commands (`cmd_build`, `cmd_test*`, `cmd_interp`, `native_tests`, `project_build`/`run`/`test`/`check`/`clean`/`new`, `fetch`, `check_out`, `remote_commit`, `write_lock`, `repl`), the loaders of a whole program (`load_program*`, `load_and_check`, `load_for_*`, `compile_asm`, `load_project`, `resolve_project`, `load_lock`, `find_manifest`) and the `*_main.my` entry points.
- **The machine the tools run on**: `slashed`, `has_drive`, `scratch_sep`, `plain_platform_target`, `default_stdlib_root`, `absolute_path`: a case would pin one host's answer.
- **A whole program's state**: the checker's inference (`infer_*`, the collecting block's and the list literal's columns, `check_exhaustive`, `check_redundant`, the derives' writers, `resolve_impl`), `check_program` and `build_checker_*` (the prelude each case would check again is too slow interpreted), the loader's `Loader.load`, `build_bindings`, `parse_module` and the lazy bodies' table.
- **Constant lists and one-liners** whose case would only restate them (`builtin_codes`, `backend_std_functions`, `float_method_names`, `copied_modules`, `json_serial`, `hole`, `max_int`), the parser's node constructors (`mk_*`) and the desugarings that take a token (`if_let_stmt`, `let_else`, `compound_assign`, …), whose case would be a whole tree restated.
- **Generic functions**, which can't carry cases (`join_map`, `list_tail`, `list_concat`).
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

## Back end, after MYLA-1165 (round 9, lane F)

[[MYLA-1165]] made a case on a method of `impl CodeGen` outside `codegen.my` run (and named `CodeGen.m #1`), so the first of the items left above is open now. To show it, 19 cases on eight pure methods, which only compute an operand's text (no behaviour changed):

- `ir_a64.my`: `a64_slot` (a cell, a frame function's heap frame), `a64_cell`, `a64_mem` (scaled, unscaled within ±256, through x16), `a64_mem_w` (scaled by the width, unscaled, through x16): 13 cases.
- `ir_x86.my`: `rt_var_at` (without tasks, with an offset), `slot_addr_text`, `swap_operands` (nothing held back in %rax), `fconst_label` (the label named by the bits): 6 cases.

`myla test selfhost/ir_a64.my`: 33 → 46 cases, `selfhost/ir_x86.my`: 129 → 135, all passing, interpreted and `--native`. `scripts/test_coverage.py`: `ir_a64.my` 10 → 14 of 16 (88 %), `ir_x86.my` 49 → 53 of 85 (62 %), overall 1,942 → 1,950 of 2,625. The other methods there emit assembly into the generator's state, need its register tables (`reg_of`, `xmm_home`) or are long text (`fmod_text`, `float_rodata_text`), as above; `ownership.my`'s `expand_ownership` takes an IR function. `tests/burn/test_selfhost_coverage.py` now holds every function the script counts as tested to those `myla test --list` names (`test_what_it_counts_runs`).

**Board audit, 2026-12-03:** moved from `in-progress` to `todo`. Lanes H1/H2 and F added about 830 cases: 60 % → 74 % (1,950 of 2,625 per the task), still below D109's 80 %. Three boxes open since the 2026-11-06 reopening: the ratchet-or-harvester decision (the owner's), marking generated cases, [[Development/Testing]] still says 63 % (l. 107). Nobody is on it. Title stale ("1,164 of 1,259 have none"); retitle "… 74 %, D109 wants 80 %". The ratchet decision could be split as an owner question.
