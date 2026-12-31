---
id: MYLA-288
title: Hard expectations instead of the recorded Python answers
type: improvement
status: todo
priority: medium
labels: [tests, oracle]
---
Found by the review of 6 November 2026 ([[Project/Review-2026-11]]). With the Python toolchain retired ([[MYLA-219]]), the recorded answers decayed within five days: every `selfhost/`, `tools/` and `lib/std/` file has changed, so the lexer and parser corpus gates skip all 57 toolchain files, the `myla test` parity gate compares 33 of 92 files, and 15 of the 17 MB of recordings can never be consulted again; 20 new error-corpus files are held to the self-hosted CLI's own output, and the checker gate skips them. The suite is still a real check because 49 of 69 modules compare the interpreter with native code or use hard expectations, but the README and [[Development/Testing]] describe recordings as the oracle.

- [x] Say what the oracle is in [[Development/Conventions]]: the interpreter for native code and the other targets; hard expectations for diagnostics
- [x] The error corpus pins the full rendered diagnostic (a `//~ expect:` block or a sibling `.stderr` file), so a new file isn't held to the CLI's own output
- [ ] Token and AST expectation files for the examples (`recorded_corpus/`), then `_golden.py` and the stores go
- [ ] Meanwhile: the gates' floors count files compared and print the skip ratio (done with the review for the CLI and checker gates)

## Evidence (first two boxes)

- [[Development/Conventions]] says what holds the toolchain: the interpreter for native code and the other targets, hard expectations for the examples' output and for diagnostics, the recordings only for the files they cover; [[Development/Testing]] and the README say the same.
- `TestPinnedDiagnostics` in `tests/burn/test_error_corpus.py`: every corpus file without a recording (25) has its whole rendered diagnostic in `examples/errors/<name>.stderr`, compared byte for byte with `myla check` (`myla run` for a runtime error) run from the repository; a pin of a file that has a recording, or of none, fails (`test_no_stray_pins`); `MYLA_PIN_DIAGNOSTICS=1` writes a missing one. The 25 were read: each starts with its file's `//~` message.
- `test_examples_compile` compares native output with `test_examples_run.EXPECTED`, the interpreter's hard expectation, instead of the recorded interpreter; the gates that ask the recordings about every example (garbled sources, declaration mutants, `myla test` parity, the server's members) walk `RECORDED_EXAMPLES`, the 32 examples of the retirement ([[MYLA-299]]'s examples are new).
- `test_selfhost_interp`'s corpus parity walks `RECORDED_EXAMPLES` too.
- Until the third box, the 32 recorded examples' text is frozen: a gate keyed by a file's text (the `myla test` parity, the declaration mutants, the interpreter's corpus parity) has no answer for an edited one. `examples/floats.my`'s comments are stale for that reason (they say `float` is float32 and show the old long digits); editing them failed four gates, so they stay until the expectation files replace the recordings.
- Open: token and AST expectation files for the examples, so `_golden.py` and the stores can go; the floors of the remaining gates.

## Back to the backlog (2026-11-13, [[MYLA-554]])

Untouched since 7 November, so back in `backlog` until someone takes up the third box. What is still missing, as the tree stands after round 6:

- The token and AST expectation files for the examples. The gates read frozen copies of the recorded examples (`tests/burn/data/recorded_corpus/examples/`) and ask the Python toolchain's answers, 27 stores in `tests/burn/data/golden/` (3.7 MB), through `tests/burn/_golden.py`, from 17 burn modules (the lexer, parser, checker, interpreter, CLI and language-server gates among them).
- With the expectation files, `_golden.py`, `golden_aliases.py`, the stores and the frozen copies go, and the 32 recorded examples can be edited again (`examples/floats.my`'s stale comments first).
- The floors of the gates other than the CLI's and the checker's: a gate that skips what it has no answer for counts what it compared and fails below a floor.

## Round 8 (2026-12-02, lane B): the lexer and the parser's corpus off the recordings

Checked first at `e70eda2`: the first two boxes hold as written above; the third was untouched. The lexer's and the parser's corpus gates compared 197 of the corpus's 438 example and error files with the recordings (21 of 53 examples, 176 of 385 error files) and skipped the rest, the 86 `lib/std` and 47 `selfhost` files they also walked having no answer at all; 28 of the corpus files were edited since the recordings and were compared as frozen copies. What this round did:

- `tests/burn/_expected.py`: one pinned file per corpus file and kind, `tests/burn/data/expected/tokens/<path>.tokens` (`lex_main`'s dump) and `expected/ast/<path>.ast` (`parse_main`'s tree or errors), and a test's own programs under `expected/<kind>/cases/<module>/`. A missing pin fails, naming the file and the command; `MYLA_PIN_EXPECTATIONS=1` writes missing pins, `=all` rewrites those that differ.
- The pins (876 corpus files, 1.7 MB of text, plus 4 lexer cases) were written from the self-hosted tools and then compared with the recordings: equal on all 197 files the recordings answer, for both kinds, and on the 4 lexer cases (`big_literals`, `unicode`, `bom_first`, `bom_inside`). So they carry the Python toolchain's answers forward, and hold the other 241 files (new or edited examples and error files) to pins of their own.
- `test_selfhost_lexer`: `test_corpus_tokens` (every corpus file against its pin, current text, no frozen copy) and `test_no_stray_token_pins`; its small cases pinned; it no longer imports `_golden`, and its two stores (`selfhost_lexer.tokens.json.gz`, 2.9 MB, and `tokens_strict`) are removed: the stores went from 3.6 MB to 0.68 MB.
- `test_selfhost_parser`: `test_corpus_ast` and `test_no_stray_ast_pins` replace `test_corpus_ast_parity`.
- The floors of these two gates: every corpus file compared (`checked == len(corpus())`, over 400), none skipped.
- Before the pins, the new gates failed on every file ("has no pinned tokens …"); with them, `python3 -m unittest tests.burn.test_selfhost_lexer` (6 tests) and the parser's two new tests pass.
- [[Development/Testing#recorded-answers]], [[Development/Conventions]] and the skill (`SKILL.md`'s rule for new examples and error files, `reference/toolchain.md`'s variables) say how to pin.

For the coordinator: a lane that adds or edits an example or an error file, or changes what the lexer or parser prints for one (L1's [[MYLA-589]] will, for lines that go on), needs its pins rewritten at the merge: `MYLA_PIN_EXPECTATIONS=all python3 -m unittest tests.burn.test_selfhost_lexer tests.burn.test_selfhost_parser`, then read `git diff tests/burn/data/expected`.

What is left for the third box, precisely (the recordings still asked, by store):

- `selfhost_parser.ast`: `test_selfhost_parser`'s syntax-error snippets, big literals, the concurrency program and its prefixes, the garbled (32 examples × 4 seeds) and truncated sources of the frozen copies; these keep special cases (`SUPERSEDED`, `_receiverless`, `continues_a_line`) where the self-hosted parser differs from the recording on purpose, so their pins need a look each, not a copy.
- `selfhost_checker.verdict`, `verdict_of_source` (`test_selfhost_checker`); `selfhost_interp.run`, `cli_run`, `linked_run` and `interpret`, `interpret_full` (`_native.py`; `test_selfhost_interp`'s corpus parity); `selfhost_codegen.*` (5 stores); `selfhost_cli.python_cli`; `error_corpus.diagnostic` (the recorded files of `test_error_corpus`, beside the `.stderr` pins); `mutants.of_example` (`_mutants.py`); `declaration_recovery.messages`; `lsp.members`; `packages.python_cli`, `python_diagnostic`; `grammar.keywords`; `test_debug_info.python_abbrev_table`; `test_native_runtime.interpreter_run`; `test_stdin.python_interpreter`: 24 stores and 19 alias stores, from 15 modules.
- Then `_golden.py`, `golden_aliases.py`, `tests/burn/data/golden/` and `tests/burn/data/recorded_corpus/` go, and the 32 recorded examples can be edited (`examples/floats.my`'s stale comments first).
- The floors of the other gates that skip what they have no answer for.

**Board audit, 2026-12-03:** moved from `in-progress` to `todo`. Boxes 1, 2 done; box 3 half done in round 8 lane B (token and AST pins for 876 corpus files, `tests/burn/_expected.py`, two stores removed). The rest of box 3 is listed precisely on the task (checker, interpreter, codegen, CLI and error-corpus stores still read through `_golden.py`). Nobody is on it. Could split: lane B's part to review, the named remainder as a todo task.

## How, from MYLA-1110

Found by [[MYLA-583]]'s survey of the `@golden` oracles ([[tests/burn/_golden.py]], [[MYLA-219]]). Twenty of the 23 left answer questions a test of the code's own can state, so a changed example or error file no longer loses its check (today a question about a changed file finds no answer and is skipped or fails):

- runs: `interpret`, `interpret_full` ([[tests/burn/_native.py]]), `test_native_runtime.interpreter_run`, `test_stdin.python_interpreter`, `selfhost_interp.run`, `.cli_run`, `.linked_run`, `selfhost_codegen.run`, `.linked_run`, `.cli_run`: the examples' `// output:` blocks and the interpreter's agreement with native code;
- diagnostics: `selfhost_codegen.runtime_error`, `.diagnostic`, `error_corpus.diagnostic`, `selfhost_checker.verdict`, `.verdict_of_source`, `declaration_recovery.messages`, `packages.python_diagnostic`: the error corpus's `//~` header lines;
- the CLI: `selfhost_cli.python_cli`, `packages.python_cli`: expectation files beside the scenarios.

- [ ] Each oracle replaced (or kept, with the reason), one module at a time
- [ ] The recordings no test asks deleted from `tests/burn/data/golden/`
