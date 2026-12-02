---
id: MYLA-993
title: "The tree-sitter grammar: a line that starts with `.name` or a binary operator continues"
type: feature
status: todo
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

- [ ] An external scanner (`src/scanner.c`) for the newline token, or a generator option that leaves those `NL*` without precedence and a declared conflict, whichever `tree-sitter generate` accepts
- [ ] The EBNF's rules with `NL*` before `.` and the operators (the self-hosted parser's random-program test then samples them), the wiki's [[Language/Grammar]] alike
- [ ] `test_grammar`: a repository file with a chain parses without ERROR nodes
