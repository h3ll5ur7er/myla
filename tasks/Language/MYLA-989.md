---
id: MYLA-989
title: "A variant by its name alone where its enum is expected"
type: feature
status: todo
priority: medium
labels: [language, parser, checker, gui]
---
Tier 1c of [[Project/GUI-plan/Syntax-with-grammar-change]]: `text("Title").font(.Title)`, `ui.send(.Increment)`, `let a: Alignment = .Leading`. Patterns have had `.V` from the start; `g(.Title)` is a parse error today.

- **Owns (with package L):** the parser's primary expression, the checker's expected-type inference, the EBNF, [[Language/Structs-enums-and-match]], the skill
- **Package:** L of round 8, fourth

Proposed:

1. `.Name` and `.Name(args)` in prefix position construct a variant of the enum the context expects: a parameter's type, an annotated `let` or `var`, a struct literal's field, a `return`, an assignment's target, a list's element type when known, `==` against an enum value.
2. Without an expected enum it is an error that says so and names the fix (`Font.Title`).
3. A line that starts with `.` continues the line before it ([[MYLA-589]]), so a statement can't start with an implicit variant.
4. Not included: a trait's function without `self` reached this way (`.zero()`).

- [ ] The decision row; the tests first, with the error cases pinned
- [ ] Parser and checker; generic enums (`Option`'s `Some` stays bare as today)
- [ ] The EBNF, `Grammar.md`, tree-sitter; docs and skill
