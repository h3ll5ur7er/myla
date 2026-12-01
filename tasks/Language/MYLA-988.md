---
id: MYLA-988
title: "`if` and `for` as elements of a list literal"
type: feature
status: todo
priority: medium
labels: [language, parser, gui]
---
Tier 1b of [[Project/GUI-plan/Syntax-with-grammar-change]]: `[header(), if editing { toolbar() }, for item in items { row(item) }, footer()]`. `[1, if c { 2 }]` is the parse error `an 'if' used as a value needs an 'else'` today.

- **Owns (with package L):** the parser's list literal, the EBNF, the docs' [[Language/Collections-and-strings]], the skill
- **Package:** L of round 8, third

Proposed:

1. In a list literal, an element may be an `if` without a final `else` (no element when no branch holds) or a `for` (its block's value once a turn). A branch's or block's value is one element, never spread; an `if` with a final `else` stays the value `if` it is today.
2. `if let` and `while` aren't elements at first; `match` stays an ordinary value.
3. The same in a map literal is left for later.

- [ ] The decision row; the tests first (both runners; the element type inferred from all elements as today, [[MYLA-401]])
- [ ] A parser rewrite into existing nodes (a list built by pushes inside an immediately called lambda, or a dedicated node only if the rewrite can't keep the diagnostics' positions); `await` and `?` inside an element behave as in the surrounding function
- [ ] The EBNF, `Grammar.md`, tree-sitter; the docs and the skill
