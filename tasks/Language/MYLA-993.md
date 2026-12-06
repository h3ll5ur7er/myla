---
id: MYLA-993
title: "The tree-sitter grammar: a line that starts with `.name` or a binary operator continues"
type: feature
status: done
priority: medium
labels: [editor, grammar]
---
Found by [[MYLA-589]] (D315). The lexer continues a statement before a line that starts with `.name` (not a match arm's `.Red =>`) or with a binary operator other than `-`, but `grammar/myla.ebnf`, and so the tree-sitter grammar generated from it, allows a line break only *after* an operator: a chain written

```myla fragment
let ys = xs
    .map(f)
    .len()
```

gets ERROR nodes in an editor. Allowing `NL*` before `.` and the operators in the EBNF doesn't work: the generator gives the binary and postfix rules `prec.left(1, …)`, so tree-sitter always shifts the newline into the continuation and `print(x)⏎}` stops parsing (tried on 2026-12-02). Grammars with the same rule (tree-sitter-swift, tree-sitter-kotlin) use an external scanner that looks past the newline and decides as the lexer does (`next_line_continues`, `pattern_at` in [[selfhost/lexer.my]]).

- [x] An external scanner (`src/scanner.c`) for the newline token, or a generator option that leaves those `NL*` without precedence and a declared conflict, whichever `tree-sitter generate` accepts: `editor/tree-sitter-myla/src/scanner.c` (hand-written, 200 lines) makes `NL` and `CONT_NL`, the latter an extra the parser skips, by `next_line_continues`'s, `pattern_at`'s and `arrow_on_line`'s rules; the EBNF's `@scanner NL CONT_NL` tells the generator (`externals`, `CONT_NL` dropped from the rules, `without_ref` with four `#test`s). Where the grammar allows no `NL` and the line doesn't continue, the scanner makes nothing, so the line break is still an error. It can't see a `{` or `;` before the break, so a block's first line starting with `.name` or an operator reads as continuing (the compiler rejects that anyway); written in [[Architecture/Editor-tooling]]
- [x] The EBNF's rules with `NL*` before `.` and the operators (the self-hosted parser's random-program test then samples them), the wiki's [[Language/Grammar]] alike: `CONT_NL = NL+` before `.member` (also an assignment's place), `as` and every binary operator but `-`; seed 7's 2,000 samples have 2,051 lines that start with one, and both parsers accept seeds 1 and 2 (10,000) and seed 7 (2,000)
- [x] `test_grammar`: a repository file with a chain parses without ERROR nodes: `test_continued_lines` (a chain with a blank line and a comment inside, leading `+ * && || == as |>`, two `.Red =>` arms, a `- 2` line, a block's last line before `}`) failed before (`ERROR [24, 8]`) and passes, with the statements at the rows that start one; and [[tools/grammar/textmate.my]] (MYLA-154) continues a line with `.filter(…)`, in the corpus tree-sitter parses (tools may use round 8's syntax, the seeds know it). `test_grammar`: 12 tests OK

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
