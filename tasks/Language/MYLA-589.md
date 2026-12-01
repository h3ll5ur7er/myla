---
id: MYLA-589
title: "Long statements over several lines without parentheses: a line that starts with `.method` or a binary operator continues"
type: feature
status: todo
priority: high
labels: [language, parser]
---
Chained calls can't be broken across lines the usual way: a line starting with `.map(f)` is a parse error, because a newline ends the statement unless the line ends with a binary operator or a bracket is open (D104). Wrapping the whole chain in parentheses works today and is the workaround:

```myla fragment
let ys = (xs
    .map((x: int) => x * 10)
    .filter((x: int) => x > 10))
```

Most languages with newline-terminated statements continue a line that starts with `.` (Swift, Kotlin). In Myla it collides with one thing: a match arm's pattern may start with `.` (`.Red => 1` on its own line). The parser can tell them apart: in a match arm list a new line starting with `.Name` is a pattern when the tokens up to `=>` form one; elsewhere (and after an arm's expression when no `=>` follows on that line) it continues the expression.

- [ ] Choose: leading-dot continuation with the match-arm rule above, or drop Swift-style `.V` patterns (a breaking change), or keep parentheses as the only way; record the decision (with D104)
- [ ] Tests first: chains across lines in statements, arguments, `return`, lambdas' bodies; match arms with `.V` patterns after a chain; the error corpus for what stays an error
- [ ] Lexer/parser (`emit_newline`/`continues_line` in [[selfhost/lexer.my]], or the parser's postfix loop), the EBNF and the tree-sitter grammar
- [ ] Docs: [[Language/Lexical-structure]], [[Language/Statements]], the skill (habits table, `reference/syntax.md`)

## Widened (2026-12-01)

The owner asked for long statements to break across lines without parentheses, having met several places where it would have made the code cleaner; the GUI plan's modifier chains are one more ([[Project/GUI-plan/Syntax-with-grammar-change]], tier 1d). Package L of round 8 ([[Project/Follow-up-plan#round-8-2026-12-01]]), first of its tasks, since the others' examples rely on it.

Proposed, to be recorded with D104:

1. **A line that starts with `.name`** continues the expression before it, with the match-arm rule above.
2. **A line that starts with a binary operator that can't begin an expression** continues it too: `+ * / % && || == != < <= > >= | & ^ << >> |>` and `as`. Not `-` (a line `- 2` is a statement today, and `let x = 1⏎ - 2` silently leaves `x == 1`: that stays, with a warning proposed for a line that is only a negated expression after a line that could continue), nor `!`, `~`, `(` or `[`.
3. **A line that ends with `=`, `=>`, `->` or a `,` outside brackets** continues on the next: `let x =⏎ long()`, `(x) =>⏎ body`, `return a,⏎ b`, `from m import a,⏎ b`. None of them can end a statement today (each is a parse error), so nothing changes its meaning.

- [ ] The tests first, for each of the three rules, in statements, arguments, `return`, lambdas' bodies and match arms; the random-program test of `test_grammar` still passes
- [ ] A check over the repository's `.my` files and the docs' blocks that no line that starts with one of rule 2's operators exists today (so no program changes meaning), reported in the evidence
- [ ] The compiler's own sources don't use the new forms until a seed knows them (D207)
- [ ] The formatter-free convention written down in [[Development/Conventions]]: where a long chain or expression breaks

