---
id: MYLA-996
title: "The checker types a list literal with `if` and `for` elements itself"
type: feature
status: todo
priority: low
labels: [language, checker, parser]
---
Found by [[MYLA-988]] (D316). The parser rewrites `[a, if c { b }, for x in xs { f(x) }]` into pushes onto a list declared from a *witness*: the elements' tokens parsed a second time into `if false { [a, match () { _ => { b } }, (() => { for x in xs { return f(x) }; unreachable() })()] } else { [] }`, never run, which the checker types as a literal (MYLA-401). That leaves three gaps, each closed if the checker typed the accumulator from the values pushed onto it (a column as `infer_list_lit` keeps, filled while the block is checked):

- a type expected of the list doesn't reach its elements: `let b: [uint8] = [1, if c { 2 }]` is `cannot assign value of type '[int32]'`, where `[1, 2]` is a `[uint8]`;
- a `for` element whose values need `?` or `await`, or whose block does more than `let` before its value, has no witness (a lambda would change its meaning); a list of only such `for`s is `cannot infer the element type of an empty list`;
- the witness is checked and compiled though it never runs: 344 bytes more for `["header", for item in items { row(item) }, "footer"]` than the hand-written pushes (2026-12-02, at MYLA-988's commit), and the elements are checked twice.

- [ ] A marker the checker can see on the rewritten literal (a `%`-named accumulator, as `%else` marks an `if`), and the accumulator's element type taken from its pushes and the expected type; the parser then emits no witness
- [ ] The tests of `tests/burn/test_list_elements.py` that document the gaps turned around (the expected type, `[for w in words { parse(w)? }]`)
- [ ] [[Language/Collections-and-strings]]'s two limits removed
