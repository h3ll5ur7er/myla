---
id: MYLA-990
title: "A call's trailing block"
type: feature
status: in-progress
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

Details chosen where the task left them open: the one-expression rule above; the parameters' short form stays open (only the explicit lambda); a method's call without arguments needs its parentheses (`b.on_click() { … }`, not `b.on_click { … }`): only a bare name drops them, as `x.m {` could otherwise be a field followed by a block.

- [x] The decision row for step 1 (D320, above); the tests first; the error corpus for what stays an error (a block after a call whose last parameter is neither, a block in a head)
- [x] Step 1: parser (a trailing-block node), checker (the rewrite into a lambda once the callee is known), the interpreter and the backends untouched
- [ ] Step 2: the collecting rewrite; a value-returning function's "every path returns" rule and `defer` inside a collecting block specified
- [x] The EBNF, `Grammar.md` (**tree-sitter not regenerated**: the coordinator's; the new `IDENT trailing_block` beside `struct_literal` may need an `@conflict` line when `scripts/gen_treesitter.sh` runs, which this machine can't check: no tree-sitter CLI), the language server (the block's scope: it is a lambda for the resolver; the server has no folding provider at all, so none was added), docs and skill
- [ ] std's own uses (`task.timeout`, `bench.run`, `cache.recursive`) shown in their pages once a seed knows the syntax (D207), not before

## Evidence for step 1 (2026-12-02)

- **Encoding.** The parser (`Parser.block_arg_ahead`, `block_arg`) adds the block as a last argument `Binary("%block", Hole, Lambda([], None, block))` after a call's `)` (also a generic call's) and after a bare name where no struct literal starts; the lambda keeps every walker before the checker scoping the block's names. The checker's `infer_block_arg` (reached through `infer_node` with the parameter's type as the expected type, so every call path takes it: functions, generic functions, methods, function values) builds the lambda, checks it and records it in `rewrites` (MYLA-987's table) under the block's id; `positional_args` gives the block to the last parameter when defaults stand between; `is_lambda` lets a generic call's hint reach it (`task.timeout<T>`); builtins refuse it.
- **Test first:** `tests/burn/test_trailing_blocks.py` failed before (3 failures, 1 error: parse errors), passes after (`Ran 2 tests … OK`): `twice() { k + 1 }`, `twice { 3 }`, a block body with statements, `each(xs) { (x) => … }`, a two-parameter lambda, a default before the block, a method call, `await task.timeout(500) { await fetch(21) }`, a struct literal beside it, a call in a head inside parentheses. Interpreter, native x86-64, aarch64 (qemu) and wasm32 (Node) print the same (md5 `ce99029e…`). Registered for the targets.
- **Errors:** `examples/errors/type_trailing_block_{not_a_function,parameters,builtin}.my`, pinned (`test_error_corpus` OK); the head case is a test error case (a parse error).
- **No program changed meaning:** every `lib/std/*.my`, `examples/*.my` and `tools/*/*.my` still checks with the new parser, and the bootstrap's fixed point holds (35607682 bytes), so no `f(…) {` existed in the compiler, the library or the tools. `myla test selfhost/parser.my` 219/219 (new cases for `block_arg_ahead`).
- **Grammar:** `trailing_block = block` after a call's `)`, a generic call's `)` and a bare name; `@restrict cond … trailing_block` and `guard … trailing_block` keep the sampler out of heads; both seeds' samples parse. `test_grammar` fails only on the tree-sitter files.
- **Docs:** [[Language/Functions-and-closures]] "A trailing block" (a checked example, run in both runners), the skill (`SKILL.md`'s lambda row, `reference/syntax.md`'s table, both copies identical), `examples/calls.my` (`framed("note") { (t) => t + "!" }`, and D319's `Event.Typed` as a value).
