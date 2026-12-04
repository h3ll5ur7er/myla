---
id: MYLA-990
title: "A call's trailing block"
type: feature
status: done
priority: high
labels: [language, parser, checker, gui]
---
Tier 2 of [[Project/GUI-plan/Syntax-with-grammar-change]], which the owner asked for on 2026-12-01: the last argument of a call written as a block after it. `f(1) { … }` is a parse error today.

```myla fragment
task.timeout(500) {
    await fetch(url)
}

vstack(spacing: 8) {
    text("a")
    if c {
        text("b")
    }
}
```

- **Owns (with package L):** the parser's postfix expressions, a new node the checker rewrites, the EBNF, [[Language/Functions-and-closures]], the skill
- **Package:** L of round 8, last (after [[MYLA-987]], whose call-argument code it extends)

Proposed, in two steps so that the first can ship alone:

**Step 1, a trailing lambda.** When the callee's last parameter has a function type, `f(args) { body }` is `f(args, () => { body })` (an `async` function type gives an async lambda). Parameters are written first in the block, `f(xs) { (x) => … }` staying the explicit lambda; a short form for them is left open. With no other arguments the parentheses may be left out: `defer_like { … }`.

**Step 2, a collecting block.** When the last parameter's type is a list `[T]`, the block collects: every expression statement of type `T` (or `[T]`) is added in order; `let`, `if`, `for`, `while` and `match` are ordinary statements whose blocks collect too. This is 1b's rewrite ([[MYLA-988]]) with statements.

Rules for both: the `{` is on the call's line; not in the head of `if`, `while`, `for` and `match` (where `{` starts the body, as for struct literals); `Name { field: … }` and `Name { }` stay struct literals, told apart by the first tokens after `{` and, in the checker, by what `Name` is.

### The proposed decision row for step 1 (round 8, lane L2)

| # | Date | Decision | Rationale |
|---|------|----------|-----------|
| D320 | 2026-12-02 | **A call's trailing block, step 1: a lambda** ([[MYLA-990]]): a block on the line of a call's `)` (or of a name alone, `twice { 3 }`) is the call's last argument, given to its last parameter (defaults before it filled). Where that parameter has a function type the block is a lambda: a block that is one expression is its value (`twice() { k + 1 }` is `twice(() => k + 1)`), any other block its body (`return` for a value); an async function type makes it async (`task.timeout(500) { await f() }`); a function type with parameters takes a block that is one lambda, which names them (`each(xs) { (x) => … }`). Not in the head of an `if`, `while`, `for` or `match`, nor in a guard (parentheses there, as for a struct literal); after a name alone, `{ }` and `{ name: …` stay a struct literal, after a `)` any block is the trailing one. Errors: a block whose parameter isn't a function, a block for a function with parameters that doesn't name them, a block after a builtin. | The GUI plan's tier 2, which the owner asked for on 2026-12-01 (`button("Save") { … }`, `task.timeout(500) { … }`). A one-expression block as the lambda's value keeps the common short callback (`{ await fetch(url) }`) free of a `return`, which matches how a match arm's block gives its last expression. The checker, which knows the parameter's type, makes the lambda (`fill_in` puts it in place), so the interpreter and the backends see an ordinary call; nothing reaches them that they didn't see before. |

### The proposed decision row for step 2

| # | Date | Decision | Rationale |
|---|------|----------|-----------|
| D321 | 2026-12-02 | **A call's trailing block, step 2: a collecting block** ([[MYLA-990]], with D320): where the block's parameter is a list `[T]`, each expression statement of type `T` is added to the list in order, one of type `[T]` adds its elements, one without a value stays a statement, any other value is an error (`a statement of a block collecting '[int32]' gives a 'str'`); `let`, `var`, assignments, `if`, `for`, `while` and `match` (`if let` and `let`-else, which are matches, too) are ordinary statements whose blocks collect. `return` and `become` are errors inside it (it gives the list, it is no function's body), so the rule that every path of a value-returning function returns is untouched; `?`, `await` and a `break` to a loop around it can't leave it either. A `defer` inside runs when its block ends, as anywhere. The block reads the variables around it by value (D93) and can't assign them. | The GUI plan's tier 2 (`vstack(spacing: 8) { … }` with `text("a")` and `if c { text("b") }` inside): a container's children as statements, with no brackets and commas, and `if`/`for` as statements rather than the list literal's forms of [[MYLA-988]]. One rule, "collect into the list", not Swift's result builders. The checker makes the block the call of a lambda that builds the list (`%list.push(x)` or `.extend(x)` once each statement's type is known), so the interpreter and the backends see an ordinary call of a lambda; being a lambda's body is also what gives the block D93's capture rule and keeps `return` from leaving the enclosing function silently, which is why it is refused. |

Details chosen where the task left them open: the one-expression rule above; the parameters' short form stays open (only the explicit lambda); a method's call without arguments needs its parentheses (`b.on_click() { … }`, not `b.on_click { … }`): only a bare name drops them, as `x.m {` could otherwise be a field followed by a block.

- [x] The decision row for step 1 (D320, above); the tests first; the error corpus for what stays an error (a block after a call whose last parameter is neither, a block in a head)
- [x] Step 1: parser (a trailing-block node), checker (the rewrite into a lambda once the callee is known), the interpreter and the backends untouched
- [x] Step 2: the collecting rewrite; a value-returning function's "every path returns" rule and `defer` inside a collecting block specified (D321: `return`/`become` refused, so the rule is untouched; `defer` runs when its block ends)
- [x] The EBNF, `Grammar.md` (**tree-sitter not regenerated**: the coordinator's; the new `IDENT trailing_block` beside `struct_literal` may need an `@conflict` line when `scripts/gen_treesitter.sh` runs, which this machine can't check: no tree-sitter CLI), the language server (the block's scope: it is a lambda for the resolver; the server has no folding provider at all, so none was added), docs and skill
- [ ] std's own uses (`task.timeout`, `bench.run`, `cache.recursive`) shown in their pages once a seed knows the syntax (D207), not before: moved to [[MYLA-1001]] with the tree-sitter regeneration, as it waits for a seed

## Evidence for step 1 (2026-12-02)

- **Encoding.** The parser (`Parser.block_arg_ahead`, `block_arg`) adds the block as a last argument `Binary("%block", Hole, Lambda([], None, block))` after a call's `)` (also a generic call's) and after a bare name where no struct literal starts; the lambda keeps every walker before the checker scoping the block's names. The checker's `infer_block_arg` (reached through `infer_node` with the parameter's type as the expected type, so every call path takes it: functions, generic functions, methods, function values) builds the lambda, checks it and records it in `rewrites` (MYLA-987's table) under the block's id; `positional_args` gives the block to the last parameter when defaults stand between; `is_lambda` lets a generic call's hint reach it (`task.timeout<T>`); builtins refuse it.
- **Test first:** `tests/burn/test_trailing_blocks.py` failed before (3 failures, 1 error: parse errors), passes after (`Ran 2 tests … OK`): `twice() { k + 1 }`, `twice { 3 }`, a block body with statements, `each(xs) { (x) => … }`, a two-parameter lambda, a default before the block, a method call, `await task.timeout(500) { await fetch(21) }`, a struct literal beside it, a call in a head inside parentheses. Interpreter, native x86-64, aarch64 (qemu) and wasm32 (Node) print the same (md5 `ce99029e…`). Registered for the targets.
- **Errors:** `examples/errors/type_trailing_block_{not_a_function,parameters,builtin}.my`, pinned (`test_error_corpus` OK); the head case is a test error case (a parse error).
- **No program changed meaning:** every `lib/std/*.my`, `examples/*.my` and `tools/*/*.my` still checks with the new parser, and the bootstrap's fixed point holds (35607682 bytes), so no `f(…) {` existed in the compiler, the library or the tools. `myla test selfhost/parser.my` 219/219 (new cases for `block_arg_ahead`).
- **Grammar:** `trailing_block = block` after a call's `)`, a generic call's `)` and a bare name; `@restrict cond … trailing_block` and `guard … trailing_block` keep the sampler out of heads; both seeds' samples parse. `test_grammar` fails only on the tree-sitter files.
- **Docs:** [[Language/Functions-and-closures]] "A trailing block" (a checked example, run in both runners), the skill (`SKILL.md`'s lambda row, `reference/syntax.md`'s table, both copies identical), `examples/calls.my` (`framed("note") { (t) => t + "!" }`, and D319's `Event.Typed` as a value).

## Evidence for step 2 (2026-12-02)

- **Encoding.** `Checker.infer_block_arg` sends a block whose parameter is `[T]` to `collecting_block`, which builds `((%list0) => { var %list = %list0; …; return %list })([])`: `collect_block` walks the statements (into `if`/`else`, `for`, `while` and `match` arms), refuses `return`/`become`, and makes each other expression statement `%collect(x)` (`COLLECT`, recorded in the new side table `collects` with the list's variable and element type); `infer_collect` types `x` with `T` expected and records in `rewrites` the push (`%list.push(x)`), the extension (`%list.extend(x)`, std.list's) or `x` alone. The lambda is checked against `([T]) -> [T]`; `fill_in` puts the call in the block's place, so the interpreter and the backends see an ordinary call of a lambda.
- **Test first:** `tests/burn/test_collecting_blocks.py` failed before (2 failures, 1 error), passes after (`Ran 2 tests … OK`): a nested collecting call, `if`/`else`, a `let` used later, a statement without a value kept, a `for`, a `match` statement, a `[T]` statement extended, an empty block, a `while` loop collecting a `var`'s values, a named argument before the block (`vstack(spacing: 8) { … }`). Interpreter, native x86-64, aarch64 (qemu) and wasm32 (Node) print the same (md5 `797bfc53…`). By hand: `defer` inside runs at the block's end, `if let` inside collects, `let`-else's `return` is refused. Registered for the targets.
- **Errors:** `examples/errors/type_collecting_block_type.my` and `type_collecting_block_return.my`, pinned; `type_trailing_block_not_a_function` re-pinned ("a function or a list"). `test_error_corpus` OK. The messages for assigning a captured variable and for `?` inside a collecting block still speak of a lambda: [[MYLA-1000]].
- **Docs:** [[Language/Functions-and-closures]] "A collecting block" (a checked example, both runners), the skill (`SKILL.md`, `reference/syntax.md`, both copies identical), `examples/calls.my` (`joined(sep: " / ") { … }`). All 20 ```` ```myla ```` blocks of the pages and skill files this lane changed check, run and print the same natively (the `test_doc_blocks` rules, run on those files).
- **Whole lane at the end:** `test_named_args`, `test_implicit_variants`, `test_variant_values`, `test_trailing_blocks`, `test_collecting_blocks`, `test_default_params`, `test_error_corpus`, `test_examples_tests`, the `calls.my` run and compile cases, `test_lsp` (calls, own tests, scopes) OK; `test_grammar` fails only `test_generated_files_are_current`; `myla test selfhost/checker.my` 1084/1084, `selfhost/parser.my` 219/219; `scripts/bootstrap.sh` fixed point reached (35702001 bytes, after the push below), `selfhost/embedded_std.my` unchanged.
- **Cost:** a statement pushed records its receiver's type instead of being checked a second time, so nested collecting blocks are checked once each: fourteen nested `h() { … }` check and run in 0.035 s.

## Round 8's integration with MYLA-589 (2026-12-02)

On the merged tree (L1's D315 and D316 beside this task), three things changed:

- **The grammar's samples.** The coordinator made `block_call @call_expression = IDENT trailing_block` a rule of its own; the sampler's `@restrict cond … trailing_block` no longer reached it (a restriction keeps a rule's name out of an alternative, it doesn't look inside a rule it picks), so samples put `name { }` in `if`/`while`/`for`/`match` heads, where `{` starts the body. `block_call` was added to the `cond` and `guard` restrictions; both seeds' 5,000 samples parse.
- **A truncated `Name { x`** (the parser-parity test's cut of `examples/traits.my` at `Vec2 { x`) read as a trailing block, "expected newline, ';' or '}'", where the recording has the struct literal's "expected ':'". `block_arg_ahead` now takes `{ name` followed by the end of the source as a struct literal, which says more; `#test` case added.
- **A garbled line that ends in `) {`** (the garbling that appends ` {`, in `interpolation.my` and `lists.my`) now opens that call's trailing block, which runs to a later `}`: a legitimate new reading, still an error, but other errors after it. `test_selfhost_parser` holds such a source to erring as the recording did (`_opens_a_trailing_block`, beside the existing allowance for continued lines), changing nothing else of that machinery.

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
