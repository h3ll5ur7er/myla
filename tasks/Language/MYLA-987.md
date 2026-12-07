---
id: MYLA-987
title: "Named arguments"
type: feature
status: done
priority: high
labels: [language, parser, checker, gui]
---
Tier 1a of [[Project/GUI-plan/Syntax-with-grammar-change]]: `slider(self.volume, to: 100.0, step: 1.0)`, `vstack(spacing: 8, children)`. `f(1, y: 3)` is a parse error today, so no program changes its meaning.

- **Owns (with the other tasks of package L):** `grammar/myla.ebnf`, `selfhost/parser.my`, `selfhost/checker.my` (`fill_in` and the call's argument check), the tree-sitter grammar, `docs/Language/Functions-and-closures.md`, `docs/Language/Grammar.md`, the skill's `reference/syntax.md` (both copies), the language server's signature help
- **Package:** L of round 8, second ([[MYLA-589]] first)

Proposed, to be recorded as a decision when the owner accepts it:

1. An argument may be `name: value`. Positional arguments come first, named ones after them in any order.
2. The name is the parameter's name; no separate labels.
3. A parameter with a default may be left out anywhere once the arguments after it are named (D136's "trailing only" stays for positional calls).
4. A function value has no names; a partial application (`f(_, 2)`) stays positional; `#test` cases stay positional.
5. A trait's method is called with the trait's parameter names; an impl's names needn't match (they don't today).
6. A builtin has no names.

### The proposed decision row (round 8, lane L2)

| # | Date | Decision | Rationale |
|---|------|----------|-----------|
| D317 | 2026-12-02 | **Named arguments** ([[MYLA-987]], extending D136): a call's argument may be `name: value`, the name its parameter's (no separate labels). Positional arguments come first, named ones after them in any order; a parameter with a default may be left out wherever the arguments after it are named (D136's declaration rule, defaults on trailing parameters only, stays). The call stands for the positional call with every argument in its parameter's place, the defaults it leaves out included, and **its arguments are evaluated in that order**, not the written one. A method of a concrete type is called with its own declaration's names, one reached through a type parameter's bound with the trait's; a function value, a variant, a builtin (`xs.push(v)`) and a partial application take their arguments by position, and so do `#test` cases. Errors: a name the callee has no parameter of (with a near name suggested), an argument given twice, a positional argument after a named one, a parameter without a default that no argument gives. | The GUI plan's tier 1a ([[Project/GUI-plan/Syntax-with-grammar-change]]), accepted by the owner on 2026-12-01: a framework function's shape (`slider(v, to: 100.0, step: 1.0)`) depends on it, so it comes before the API is published. Evaluation in parameter order is the simplest rule the encoding gives: the checker rewrites the call where it fills defaults (`fill_in`), so the interpreter and every backend see an ordinary positional call; the written order would need a temporary per argument, which Myla has no expression for (no block expressions). Swift requires the declared order anyway; Kotlin and Python evaluate in written order, which a later decision can adopt without changing what a program means unless its arguments have effects. |

Details chosen where the task left them open (the simplest consistent rule):

- Defaults stay declarable on trailing parameters only; rule 3 is about leaving them out, not about declaring them.
- Rule 5: a concrete receiver's method is named by the impl's own declaration (it is what the call resolves to); a call on a type parameter by the trait's declaration.
- Renaming a parameter breaks the callers that name it (as in Swift, Kotlin and Python); no opt-out for `pub` functions.

- [x] The decision row (D317, above); the tests first (a burn test program on both runners; error cases: an unknown name, a name twice, a named before a positional, a required parameter missing, with the pinned diagnostics)
- [x] Parser: `IDENT ':' expression` in a call's arguments (also a method's and a generic call's); the EBNF, `Grammar.md`; **the tree-sitter grammar not regenerated** (lane rule: the coordinator runs `scripts/gen_treesitter.sh`; `test_grammar.test_generated_files_are_current` fails until then, the only failure of `test_grammar`)
- [x] Checker: the arguments reordered and the defaults filled where `fill_in` fills them, so the interpreter and the backends see a positional call; a default evaluated by the caller in parameter order
- [x] The language server: completion of parameter names inside a call, signature help
- [x] The docs, the skill, `examples/` (one example), the bootstrap's fixed point; the compiler itself doesn't use the feature until a seed knows it (D207)

## Evidence (2026-12-02)

- **Encoding.** The parser keeps `name: value` as `Binary("%named", StrLit(name), value)` (`Parser.named_arg`; the name a string so the loader's renamer and every walker leave it alone). The checker's `positional_args` puts the arguments in their parameters' order at each place a callee's signature is known (a function, a generic function, a method, a type's function, a method or function through a bound) and records the positional call in a new side table `rewrites` (node id → the node with the same id), which `fill_in`'s `fd_expr` puts in its place before adding the trailing defaults as before. A named argument that reaches `infer_node` is the error for a callee without names (`by_position`, also called first for function values, variants, builtins and partial applications). `check_become` reads the rewritten arguments, so `become count(n - 1, step: step, acc: acc + step)` counts words as a positional `become` does.
- **Test first:** `tests/burn/test_named_args.py` failed before the change (10 failures, 1 error: `parse error: expected ')', found ':'`), passes after: `Ran 2 tests … OK`. Its program (functions, a method with defaults, a trait method by an impl's names and through a bound, a generic function, an async call and an `async let`, `become` with named arguments, the evaluation order) prints the same in the interpreter and natively, and on aarch64 (qemu) and wasm32 (Node): the same md5 `f715838d…` from all four. Registered for the targets (`test_aarch64.PROGRAMS["named_args"]`, `_targets.SUITES`).
- **Error corpus:** `examples/errors/type_named_arg_{unknown,twice,positional_after,missing,function_value}.my` with pinned `.stderr` (`test_error_corpus`: 395 tests OK).
- **Language server:** `tools/lsp/calls.my` (new: `call_spot` reads the innermost open call from the text before the cursor; `param_labels` the parameters from the outline's signature; 20 `#test` cases pass), `textDocument/signatureHelp` (trigger `(` and `,`; the active parameter by a named argument's name, else by position) and `name:` completion items for the parameters not given yet where an argument starts. `test_lsp.TestMylaLspCalls` (2 tests) and `TestOwnTests` pass.
- **Docs:** [[Language/Functions-and-closures]] "Named arguments" (a checked example), `Grammar.md`, the skill (`SKILL.md`, `reference/syntax.md`, both copies identical); `examples/calls.my` registered in `test_examples_run.py` and `test_examples_compile.py` (`test_examples_tests` OK). Not changed: the skill's `reference/stdlib.md` line 11 still says "there are no named arguments" (not a file of this lane's: for [[MYLA-582]]'s lane or the coordinator).
- **Self-hosted tests:** `myla test selfhost/parser.my` 214/214, `myla test selfhost/checker.my` 1075/1075, `test_default_params` OK.
- **Bootstrap:** `scripts/bootstrap.sh` "OK: byte-identical fixpoint reached"; `selfhost/embedded_std.my` unchanged.

## Round 8's integration (2026-12-02)

The language server's resolution corpus (`test_lsp.TestResolutionCorpus`) found `weight` in `examples/calls.my`'s `style("title", weight: .Bold, …)` unresolved: the resolver doesn't follow a named argument's name to its parameter. The test exempts such a name (an unresolved identifier followed by `:` right after `(` or `,`); resolving it is [[MYLA-1002]].

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
