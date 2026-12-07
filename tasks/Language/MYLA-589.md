---
id: MYLA-589
title: "Long statements over several lines without parentheses: a line that starts with `.method` or a binary operator continues"
type: feature
status: done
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

- [x] Choose: leading-dot continuation with the match-arm rule above, or drop Swift-style `.V` patterns (a breaking change), or keep parentheses as the only way; record the decision (with D104)
- [x] Tests first: chains across lines in statements, arguments, `return`, lambdas' bodies; match arms with `.V` patterns after a chain; the error corpus for what stays an error
- [x] Lexer/parser (`emit_newline`/`continues_line` in [[selfhost/lexer.my]], or the parser's postfix loop), the EBNF and the tree-sitter grammar
- [x] Docs: [[Language/Lexical-structure]], [[Language/Statements]], the skill (habits table, `reference/syntax.md`)

## Widened (2026-12-01)

The owner asked for long statements to break across lines without parentheses, having met several places where it would have made the code cleaner; the GUI plan's modifier chains are one more ([[Project/GUI-plan/Syntax-with-grammar-change]], tier 1d). Package L of round 8 ([[Project/Follow-up-plan#round-8-2026-12-01]]), first of its tasks, since the others' examples rely on it.

Proposed, to be recorded with D104:

1. **A line that starts with `.name`** continues the expression before it, with the match-arm rule above.
2. **A line that starts with a binary operator that can't begin an expression** continues it too: `+ * / % && || == != < <= > >= | & ^ << >> |>` and `as`. Not `-` (a line `- 2` is a statement today, and `let x = 1⏎ - 2` silently leaves `x == 1`: that stays, with a warning proposed for a line that is only a negated expression after a line that could continue), nor `!`, `~`, `(` or `[`.
3. **A line that ends with `=`, `=>`, `->` or a `,` outside brackets** continues on the next: `let x =⏎ long()`, `(x) =>⏎ body`, `return a,⏎ b`, `from m import a,⏎ b`. None of them can end a statement today (each is a parse error), so nothing changes its meaning.

- [x] The tests first, for each of the three rules, in statements, arguments, `return`, lambdas' bodies and match arms; the random-program test of `test_grammar` still passes
- [x] A check over the repository's `.my` files and the docs' blocks that no line that starts with one of rule 2's operators exists today (so no program changes meaning), reported in the evidence
- [x] The compiler's own sources don't use the new forms until a seed knows them (D207)
- [x] The formatter-free convention written down in [[Development/Conventions]]: where a long chain or expression breaks


## Proposed decision

| D315 | 2026-12-02 | **Long statements over several lines without parentheses** (extends D104 (3), [[MYLA-589]]). A line break doesn't end a statement (1) before a line that starts with `.` and a name or a tuple's index (`xs⏎ .map(f)⏎ .len()`, `pair⏎ .1`), unless that line starts a match arm: the name, maybe a payload in parentheses, then `=>`, or a `\|` or `if` with a `=>` later on the line (`.Red => 1`, `.Rect(w, h) => …`, `.A \| .B => …`, `.Some(x) if c => …`); (2) before a line that starts with a binary operator that can't begin an expression: `+ * / % && \|\| == != < <= << > >= >> & \| ^ \|>` and `as`, not `-`, `!`, `(`, `[`, `..` nor a compound assignment (`+=`); (3) after a line that ends with `=`, `=>`, `->` or a `,` outside brackets (`let x =⏎ long()`, `(x) =>⏎ body`, `fun f() ->⏎ int`, `return a,⏎ b`, `from m import a,⏎ b`). Blank lines and comments may stand between the two lines. A line after `{` or `;` starts a statement; a held line that starts with a statement's or declaration's keyword (after a trailing `,` also `async` or an attribute) gets its line break back. A line `- 2` stays a statement of its own (a warning for it after a line that could go on: [[MYLA-994]]) | The owner asked for long statements without the parentheses the method chains needed, the GUI plan's modifier chains most of all (tier 1d). The rules are Swift's and Kotlin's; each of them gives a line break that was a parse error before a meaning, so no program changes: the trees of every `.my` file of the repository and every `myla` block of its pages are the same as before (1,244 sources). Leading `-` stays as it was because `- 2` is a statement today; a tuple's index is allowed as a field is, so that the rule reads "a line that starts with `.`"; the match-arm rule looks only at the line's own tokens, so the lexer decides alone |

## Evidence

- **How.** All in the lexer ([[selfhost/lexer.my]]): `emit_newline` holds a line break also after `ends_unfinished` (`=`, `=>`, `->`, `,`) and when `next_line_continues` (a look past blanks and comments at the next line's first characters; `pattern_at` and `arrow_on_line` tell a match arm's `.Name` pattern from a continuing `.name`); `emit` gives the line break back to a held line that starts with `async` or `#` after a trailing `,` (an import list's: `from m import a,⏎ async fun main()`). The parser is unchanged: it never sees the NEWLINE tokens that aren't made. 43 new `#test` cases on the three functions; `build/myla test selfhost/lexer.my`: 225/225 passed.
- **Test first.** `tests/burn/test_line_continuation.py`, class `LongStatements`: `PROGRAM` uses every rule (chains in a `let`, in `return`, in a match arm's value and after `.V` patterns, in a lambda's argument, a chain with a comment and a blank line between its lines, leading `* + && \|\| == as << & \| ^ \|>`, trailing `=`, `=>`, `->`, `,` in an import list, a function type and a `return`, `.1` on its own line) and keeps `var n = 10⏎ - 3` printing 10; `test_what_stays_an_error` holds `x⏎ += 1`, `0⏎ ..3` and `let x =⏎ }` to their errors. Before the lexer change: 1 error (the program didn't parse) and 3 failures; after: 4/4 pass, the program alike under `myla run` and natively (`run_source_both_now`), and the same output built for aarch64 (qemu) and wasm32 (Node); it is registered as `PROGRAMS["long_statements"]` in `test_aarch64.py` (which `test_wasm` reuses). The error corpus has `examples/errors/parse_line_starts_with_compound_assign.my` (+ `.stderr`).
- **No program changes meaning.** The canonical tree dump (`selfhost/parse_main.my`) of the old and the new lexer over every `.my` file of the repository and every `myla` block of `docs/` and `tasks/`: `1244 sources, 0 differ` (errors included). Token dumps differ where a struct field, an enum variant or a match arm ends its line with `,` (that NEWLINE is no longer made; the parser skipped it there).
- **Gates that replay the retired Python toolchain.** `tests/burn/_continuation.py` mirrors the new rules for the recorded token dumps (`test_selfhost_lexer` passes); `test_selfhost_parser` pins `expected_expression` (`let x =⏎ }` now names the `}`) in `SUPERSEDED`, and its garbled-source test counts a continued source that parses as recorded (it fell to 34 compared multi-error sources under the 50 it asks, as nearly every file now has a continued `,`). Both pass.
- **Suites run** (2026-12-02): `test_line_continuation` 4/4, `test_grammar` (with the tree-sitter grammar regenerated locally) and `test_error_corpus` 401 OK, `test_selfhost_lexer`, `test_selfhost_parser`, `test_doc_blocks`, `test_trailing_commas` OK. `scripts/bootstrap.sh`: byte-identical fixed point. The compiler and `lib/std/` don't use the new forms (D207).
- **Missed at this task's commit (89b49839), fixed with MYLA-988's.** A `#test` of `Parser.type_args_ahead` in [[selfhost/parser.my]] wrote a generic's `>` on the next line (`< b⏎> (c)`) to show type arguments stay on one line; since a line that starts with `>` continues, it reads as one line, so the case now breaks the line before a name (`< b⏎c> (c)`). `build/myla test selfhost/parser.my`: 226/226.
- **Grammar.** `grammar/myla.ebnf` and [[Language/Grammar]]: `NL*` after `=`, `=>`, `->` and an import list's or `return`'s `,`, and `@conflict from_import` (a trailing comma before the next declaration). **The tree-sitter grammar must be regenerated** (`scripts/gen_treesitter.sh`, not committed: `grammar.js`, `src/`); until then `test_grammar`'s `test_generated_files_are_current` and `test_src_is_current` fail. A line break *before* `.` or an operator isn't in the EBNF: with the generator's `prec.left` on those rules tree-sitter always took the newline as a continuation (`print(x)⏎}` failed), so the editor grammar needs an external scanner: [[MYLA-993]].
- **Docs.** [[Language/Lexical-structure]] (the rules, a tested example), [[Language/Statements]], [[Development/Conventions]] (where a long statement breaks), the skill's habits table and `reference/syntax.md` (both copies). Pages outside this lane that still show the parentheses: [[MYLA-995]].

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
