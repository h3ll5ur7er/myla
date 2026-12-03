---
id: MYLA-582
title: What the code read for the skill found stale or doubtful
type: chore
status: done
priority: low
labels: [docs, review]
---
Reading the whole compiler and standard library for [[MYLA-581]] (at 706eaec) turned up wiki pages and code comments that no longer match the code, and a few behaviours that look like bugs or gaps. None is fixed yet; each wants a check and either a fix or a decision. The skill's reference files describe the code as it is.

Wiki pages:

- [x] [[Architecture/Self-hosted-compiler]]: the file table's line counts are from early November (`lower.my` "4,895", now 8,083; `codegen.my` "4,626", now 5,152; …) and it has no rows for `hoist.my`, `ranges.my`, `ir_util.my`, `floatlit_main.my`, `project_main.my`
- [x] [[Architecture]]: the module table lacks hoist, ranges, ir_util, astcache, stdroot, embedded_std, util, unicode; the diagram has no inline/hoist/ranges/ssa passes and no anf
- [x] [[Architecture/IR]] "The backend": counts are bumped by `rt __rc_inc`; the code uses `intr rc_inc` (`Intrinsic.RcInc`)
- [x] [[Language/Targets]]: says integers wrap and shifts are masked "on every target"; since D175 only a plain `myla build` wraps
- [x] [[Language/Attributes-and-testing]]: says index and missing-key errors "can be expected interpreted only" (they match natively now), and its sample `myla build` output shows `wrote oob`, which the tool doesn't print

Code comments:

- [ ] The headers of `selfhost/codegen.my`, `lexer.my`, `tokens.my` and `ast.my` still say they mirror the retired Python sources
- [ ] `selfhost/interp.my`'s header says "Integer arithmetic wraps" (D175)
- [ ] `lib/std/http.my`'s header says `fetch(url)` is the GET because "the prelude's `get` takes that name"; `pub fun get` exists since MYLA-393
- [ ] `lib/std/task.my`'s channel section says "a notifier lives as long as the program"; D181 lets `close` free it

Tooling lists and tests:

- [ ] `defer` (D135) is missing from `tools/lsp/features.my` `completion_keywords()` and from `vscode-extension/myla/syntaxes/myla.tmLanguage.json`
- [x] `tests/burn/test_examples_compile.py` still lists `concurrency.my` in `NOT_YET`, though it builds natively and prints what the interpreter prints
- [x] The builtin names are listed three times, in `checker.my` `is_builtin_func`, `codegen.my` `is_builtin_call_name` and `interp.my` `names_a_builtin`; no test says they agree

Behaviour to decide on (bug or by design):

- [ ] `myla repl` can't declare an `actor` or an `async fun`: `starts_a_declaration` in `selfhost/repl.my` lacks those tokens, so they parse as statements (`parse error: expected an expression, found 'actor'`)
- [ ] An unknown or unimported generic type name is reported as `type 'ListIter' is not generic`, not as unknown or not imported
- [ ] `impl Format for [int]` is accepted, but a list still can't be printed (`has_format` looks only at structs, enums and type parameters)
- [x] `IoError` is the only error type of the I/O modules without `Eq` (`r == Err(IoError.NotFound)` is a type error), so `HttpError`, `CompressError` and `ArchiveError` compare by message; nothing documents why
- [ ] The prelude's `Hasher { state: 0u64 }` can be built by any program
- [x] `lexer.my` `scan_fstring` keeps an escaped `{`/`}` (code points 123/125) in a branch that can't run, since `scan_escape` rejects `\{`
- [x] New hard keywords have no way in: `tokens.keywords()` is pinned to the retired Python lexer's list (`test_grammar.test_the_keyword_list_is_the_lexer_s`), so every new keyword must be soft as `defer` is; a policy for real keywords needs the owner: [[MYLA-583]]

## Evidence

Each item checked on 2026-12-02 at `e70eda2` against the code and with `build/myla`.

Fixed here (the wiki, one test list, the skill):

- [[Architecture/Self-hosted-compiler]]: the line counts brought to `e70eda2` (dated in the page: `lower.my` 8,362, `codegen.my` 5,460, `ir_x86.my` 4,036, …), rows added for `hoist.my`, `ranges.my`, `ir_util.my`, `floatlit_main.my`, `project_main.my`, each described from its header.
- [[Architecture]]: the module table names hoist, ranges, ir_util, util, unicode, stdroot, embedded_std and astcache; the diagram has `anf.my` (the checker's async bodies, for the interpreter and the code generator) and the passes between the IR and the ownership expansion in the order `take_ir` runs them (`inline.my → hoist.my → ranges.my`, `ssa.my` with `--ssa`; [[selfhost/codegen.my#L2860-L2882]]).
- [[Architecture/IR]]: the count bump is `intr rc_inc` / `intr rc_inc_atomic` (`Intrinsic.RcInc`, `RcIncAtomic`, `selfhost/ownership.my` lines 42–43), in both places the page said `__rc_inc`.
- [[Language/Targets]]: integers wrap and shifts are masked only in a plain `myla build` (D175). Checked: `b += 1` past `int32`'s maximum and `1 << 33` give `runtime error: shift amount out of range` under `myla run` and `myla build --checked`, and `2` and `-2147483648` from a plain build.
- [[Language/Attributes-and-testing]]: the "interpreted only" sentence is already gone (the page says `[panic("…")]` matches natively as interpreted, D183); the sample's `wrote oob` line removed: `build/myla build examples/errors/runtime_list_index_oob.my -o oob` prints nothing and exits 0.
- `tests/burn/test_examples_compile.py`: `concurrency.my` moved from `NOT_YET` to `EXAMPLES`. Its native output equals `test_examples_run.EXPECTED` and the interpreter's (one md5 for `build/myla run` and 25 native runs on 1, 2, 4, 16 and 32 workers); `test_concurrency_my` and the coverage test pass (2 tests, 11 s).
- The skill's `reference/toolchain.md` (both copies, still identical) names CI's new `board` job ([[MYLA-194]]).

Resolved without a change:

- The builtin names listed three times: [[MYLA-181]] (one table for builtins, round 8's wave 2) replaces the three lists, so no agreement test is added now.
- `IoError` is `Eq` since MYLA-716 (`#derive(Eq)` in `lib/std/ioerror.my`), as the skill says.
- `scan_fstring`'s branch for code points 123/125 is reachable: an escape `\u{7B}` gives 123 (`scan_escape` rejects only a backslash before a brace), and `f"a\u{7B}b\u{7D} {n}"` prints `a{b} 5`, so the branch is right and needed.
- New hard keywords: the policy is [[MYLA-583]]'s (round 8's wave 2, lane G); the skill already says new keywords must be soft.

Left, in files other lanes own this round: [[MYLA-1095]] (the five headers that mirror the Python sources, `interp.my`'s "wraps", `std.http`'s `fetch`/`get`, `std.task`'s notifier lifetime, `defer` in the language server's and the VS Code grammar's keyword lists, the REPL's `actor`/`async fun`, the `ListIter` message, `impl Format for [int]`, `Hasher`'s literal), each re-checked and still so.

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
