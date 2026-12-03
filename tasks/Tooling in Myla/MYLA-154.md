---
id: MYLA-154
title: Generate the VS Code TextMate grammar from grammar/myla.ebnf
type: improvement
status: done
priority: low
labels: [editor, grammar]
---
Split from [[MYLA-77]], whose optional item it was: the tree-sitter grammar is generated from `grammar/myla.ebnf`, but the extension's TextMate grammar (`vscode-extension/myla/syntaxes/myla.tmLanguage.json`) is still written by hand ([[MYLA-54]] keeps it in step with the lexer's keywords).

- [x] The keyword, type and operator lists of the TextMate grammar generated from the grammar description (`tools/grammar`): `grammar textmate <ebnf> <template> <out>` ([[tools/grammar/textmate.my]], nine `#test`s) fills the hand-written template `tools/grammar/myla.tmLanguage.json`'s markers (`{{words …}}`, `{{terms …}}`, `{{other_words}}`, `{{other_terms}}`) from `@keywords`, `@soft` and the syntactic rules' terminals; `scripts/gen_treesitter.sh` writes it. What changed in the output: `defer` is coloured (`keyword.other.myla`, it was missing), compound assignments are one token (`+=`, `<<=`: before, `<<` then `=`), `..` is a range operator, and the alternations are longest first. Uses a leading-`.` line (round 8's syntax, D315)
- [x] A test that the generated file is up to date: `test_grammar.test_the_textmate_grammar_is_current` (failed before the command existed, passes), which also checks every keyword of `grammar keywords` is in a pattern's group

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
