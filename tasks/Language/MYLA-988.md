---
id: MYLA-988
title: "`if` and `for` as elements of a list literal"
type: feature
status: done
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

- [x] The decision row; the tests first (both runners; the element type inferred from all elements as today, [[MYLA-401]])
- [x] A parser rewrite into existing nodes (a list built by pushes inside an immediately called lambda, or a dedicated node only if the rewrite can't keep the diagnostics' positions); `await` and `?` inside an element behave as in the surrounding function
- [x] The EBNF, `Grammar.md`, tree-sitter; the docs and the skill

## Proposed decision

| D316 | 2026-12-02 | **`if` and `for` as elements of a list literal** ([[MYLA-988]]). In a list literal an element may be an `if` without a final `else` (its branch's value when a branch holds, `else if` arms included; no element when none does) or a `for` (its block's value once a turn). Each block ends with its value after any statements, as a match arm's block does; that value may itself be an `if` without a final `else` (a filter), never a `for` (a value is one element, never spread). An `if` with a final `else` stays the value it is. `if let`, `while` and `match` aren't such elements (`match` stays an ordinary value), nor is anything in a map literal. The parser rewrites the literal into a `match () { _ => { var %list = …; pushes; %list } }`, so `?`, `await` and `return` inside an element act as in the function around it; the element type is inferred as a literal's (MYLA-401) from a witness that never runs: the elements parsed again, an `if`'s values as `match` blocks, a `for`'s as a lambda returning its value. A type expected of the list doesn't reach its elements yet, and a list of only `for`s whose values need `?` or `await` (or whose block does more than `let`) has no type: both wait for the checker ([[MYLA-996]]) | Tier 1b of the GUI plan ([[Project/GUI-plan/Syntax-with-grammar-change]]): a view's children written as one literal. The rewrite into existing nodes leaves the checker, the interpreter, the lowering and the three back ends untouched (and the files of the lanes working on them); the `match` block, unlike an immediately called lambda, keeps `?`, `await` and `return`. The filter tail is the same rule as the `if` element, applied to a block's value, and makes `[for x in xs { if p(x) { x } }]` the comprehension one expects |

## Evidence

- **How.** [[selfhost/parser.my]]: `list_part` reads an element (an `if` without a final `else` is a `ListPart.Cond`, a `for` a `ListPart.Loop`, anything else, an `if` with a final `else` included, parsed as an expression as before); `list_lit_tail` keeps a plain `ListLit` when every part is a value, so no existing literal changes; else `list_builder` writes the pushes (`pushed_values`, `pushed_block`: each block's value, or a filter `if`'s, becomes `%list.push(v)`) and the witness (`list_witnesses`, `branch_witnesses`, `block_witnesses`; `lambda_may_hold` and `lets_only` keep a `for` out of the lambda when `await`, `?`, `return`, `become` or a statement other than `let`/`var` would change its meaning). Positions: an element's errors are reported where its tokens are, as the witness reparses the same tokens (`[1, if c { "a" }]`: `type mismatch: 'int32' vs 'str'` at the first element, as `[1, "a"]` is); a block without a value is `a 'for' element's block ends with the element's value` at its last statement. New `#test` cases on the module functions; `build/myla test selfhost/parser.my`: 226/226.
- **Test first.** `tests/burn/test_list_elements.py` (committed failing at da0da6e3: the program didn't parse, `expected an expression, found 'for'`; 4 of the error cases failed): a GUI-like view, `else if` without a final `else` beside one with it, MYLA-401's join (`[1, if big > 0 { big }, for i in 0..3 { i as int64 }]` prints `1,5000000000,0,1,2,`), ranges, a filter tail, tuple bindings with a statement before the value, `?` in a `for` (`None` on a bad word), `return` from inside an element, `await` in an async function's elements, nested literals, empty results. After: 2/2 pass, the program alike under `myla run` and natively (`run_source_both_now`); built for aarch64 (qemu) and wasm32 (Node) it prints the same (md5 `95e96736…` on all three); registered as `PROGRAMS["list_elements"]` in `test_aarch64.py`. The error cases: the type join's mismatch for `if` and `for`, an `if` value outside a list still needing its `else`, `if let` and `while` refused, a block without a value, a nested `for` as a value, and the documented gap (an all-`for` list with `?`).
- **Cost.** The witness is compiled though never run: `["header", for item in items { row(item) }, "footer"]` builds a binary 344 bytes larger than the hand-written pushes (25,048 vs 24,704 bytes, 2026-12-02). Literals without `if`/`for` are untouched: the canonical trees of all 1,244 repository sources (`.my` files, doc and task blocks) are the same as before, only the two new doc examples differ.
- **Grammar.** `grammar/myla.ebnf` and [[Language/Grammar]]: `list_element`, `list_if`, `list_for`, `element_block`, with `@conflict list_if if_expr`, `@conflict list_if`, `@conflict statement element_block`, `@conflict block element_block`, and `@restrict element_block if_expr match_expr` (a sampled `{ if … else { } + 1 }` reads as a statement, as in any block). The self-hosted parser accepts 4 × 2,500 samples; `tree-sitter generate` takes the grammar and the generated parser reads the test's program (all but its leading-dot line, [[MYLA-993]]). **The tree-sitter files must be regenerated** (`scripts/gen_treesitter.sh`; `grammar.js`, `src/` not committed). `test_grammar` passes with them regenerated.
- **Suites run** (2026-12-02, one at a time): `test_list_elements` 2/2, `test_line_continuation` 4/4, `test_grammar` 10, `test_selfhost_parser` 13, `test_error_corpus` 391, `test_doc_blocks` 5, `test_literal_columns`, `test_if_expression`: OK. `scripts/bootstrap.sh`: byte-identical fixed point; `selfhost/embedded_std.my` unchanged. The compiler and `lib/std/` don't use the form (D207).
- **Docs.** [[Language/Collections-and-strings]] (the rules, a tested example, the two limits), the skill's habits table (`if` without `else`) and `reference/syntax.md`'s literal row, both copies. Follow-up: [[MYLA-996]] (the checker types the accumulator itself, which removes the witness and both limits).

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
