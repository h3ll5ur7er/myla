---
id: MYLA-987
title: "Named arguments"
type: feature
status: todo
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

- [ ] The decision row; the tests first (a burn test program on both runners; error cases: an unknown name, a name twice, a named before a positional, a required parameter missing, with the pinned diagnostics)
- [ ] Parser: `IDENT ':' expression` in a call's arguments (also a method's and a generic call's); the EBNF, `Grammar.md`, the tree-sitter grammar regenerated
- [ ] Checker: the arguments reordered and the defaults filled where `fill_in` fills them, so the interpreter and the backends see a positional call; a default evaluated by the caller in parameter order
- [ ] The language server: completion of parameter names inside a call, signature help
- [ ] The docs, the skill, `examples/` (one example), the bootstrap's fixed point; the compiler itself doesn't use the feature until a seed knows it (D207)
