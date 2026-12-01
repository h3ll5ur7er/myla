---
id: MYLA-990
title: "A call's trailing block"
type: feature
status: todo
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

- [ ] The decision row for step 1, and one for step 2 when it starts; the tests first; the error corpus for what stays an error (a block after a call whose last parameter is neither, a block in a head)
- [ ] Step 1: parser (a trailing-block node), checker (the rewrite into a lambda once the callee is known), the interpreter and the backends untouched
- [ ] Step 2: the collecting rewrite; a value-returning function's "every path returns" rule and `defer` inside a collecting block specified
- [ ] The EBNF, `Grammar.md`, tree-sitter, the language server (folding, the block's scope), docs and skill
- [ ] std's own uses (`task.timeout`, `bench.run`, `cache.recursive`) shown in their pages once a seed knows the syntax (D207), not before
