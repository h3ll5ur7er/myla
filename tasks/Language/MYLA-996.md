---
id: MYLA-996
title: "The checker types a list literal with `if` and `for` elements itself"
type: feature
status: done
priority: low
labels: [language, checker, parser]
---
Found by [[MYLA-988]] (D316). The parser rewrites `[a, if c { b }, for x in xs { f(x) }]` into pushes onto a list declared from a *witness*: the elements' tokens parsed a second time into `if false { [a, match () { _ => { b } }, (() => { for x in xs { return f(x) }; unreachable() })()] } else { [] }`, never run, which the checker types as a literal (MYLA-401). That leaves three gaps, each closed if the checker typed the accumulator from the values pushed onto it (a column as `infer_list_lit` keeps, filled while the block is checked):

- a type expected of the list doesn't reach its elements: `let b: [uint8] = [1, if c { 2 }]` is `cannot assign value of type '[int32]'`, where `[1, 2]` is a `[uint8]`;
- a `for` element whose values need `?` or `await`, or whose block does more than `let` before its value, has no witness (a lambda would change its meaning); a list of only such `for`s is `cannot infer the element type of an empty list`;
- the witness is checked and compiled though it never runs: 344 bytes more for `["header", for item in items { row(item) }, "footer"]` than the hand-written pushes (2026-12-02, at MYLA-988's commit), and the elements are checked twice.

- [x] A marker the checker can see on the rewritten literal (a `%`-named accumulator, as `%else` marks an `if`), and the accumulator's element type taken from its pushes and the expected type; the parser then emits no witness
- [x] The tests of `tests/burn/test_list_elements.py` that document the gaps turned around (the expected type, `[for w in words { parse(w)? }]`)
- [x] [[Language/Collections-and-strings]]'s two limits removed

## Evidence

- **Tests first:** `tests/burn/test_list_elements.py`'s program gained `bytes` (`let b: [uint8] = [1, if c { 2 }]`), `wide` (`[if c { 4000000000 }, 7]` as an `[int64]` return), `only_q` (`[for w in words { digit(w)? }]`), `only_await` (`[for x in xs { await double(x) }]`), `running` (a `for` whose block does `n += x` before its value) and `maybe` (`[None, if c { Some(5) }]`); its error cases gained the expected type's (`[1, if c { 300 }]` as `[uint8]`: `integer literal 300 does not fit in 'uint8'`; `[for i in 0..2 { n }]` with `n: int64` as `[int32]`: the literal's `cannot assign value of type '[int64]'`) and an element nothing types (`[for x in [1] { [] }]`: `cannot infer the element type of an empty list` at the `[]`), in place of the old `?` case. Before: five type errors (`cannot assign value of type '[int32]' to binding of type '[uint8]'`, three `cannot infer the element type of an empty list`, …) and two error cases failing. After: `test_list_elements` passes, interpreted and natively; the program also prints the same under qemu-aarch64 and on wasm32 under Node (it is `test_aarch64`'s `list_elements`).
- **Checker** (`selfhost/checker.my`): the parser's rewrite is recognised by its accumulator (`list_build_of`: `match () { _ => { var %listN = []; …; %listN } }`); `infer_match_or_build` keeps a `ListBuild` while its arm is checked: the `[]` takes the type expected of the list (`infer_list_lit`), each `%listN.push(x)` is the next element of a literal's column (`builder_push`, `column_step` with the expected element type, so literals adapt and wait as in `[…]`), and the accumulator's value closes the column (`builder_result`, from `infer_name`), giving the type to the `[]`, the accumulator and its pushes' receivers.
- **Parser** (`selfhost/parser.my`): `list_builder` emits `var %listN = []`, no witness; `list_witnesses`, `lambda_may_hold`, `branch_witnesses`, `block_witnesses`, `lets_only`, `block_lets_only` and `pushed_values`'s `ret` are gone.
- **Size:** `["header", for item in items { row(item) }, "footer"]` built 25,040 bytes before and 24,776 after, the same as the hand-written pushes (24,776 before and after); the elements are checked once.
- `test_selfhost_parser`, `test_selfhost_checker`, `test_error_corpus` pass; `test_compiler_parity` passes but for its Windows target, which this container's `wine` can't run at all (`free(): invalid pointer`, also with the tools built before this change). `scripts/bootstrap.sh` reaches its fixed point.
- For the coordinator: D316's text in `docs/Project/Decisions.md` still describes the witness ("a witness that never runs: …"); it should say the checker types the list from its pushes and the expected type (MYLA-996).
- Not covered: a list with `if`/`for` elements as an element of another literal that leaves a type parameter open (`[[if c { None }], [Some(1)]]`) is an error (`cannot infer type argument(s) for 'None'`), where a plain literal would take the outer list's type; rare, and the outer literal's column can't reach the inner pushes.

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
