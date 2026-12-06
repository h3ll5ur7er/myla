---
id: MYLA-234
title: "A tutorial and a Why Myla page"
type: feature
status: done
priority: medium
labels: [docs, tutorial]
---
D114 ([[MYLA-213]]): 10–15 chapters in the wiki following the examples' reading order, each with runnable code checked by [[MYLA-233]], and a "Why Myla" page that owns the project's motivation. Written after the ergonomics round ([[MYLA-220]] to [[MYLA-226]]), since those change the code every chapter shows; the website reuses the chapters ([[MYLA-159]]).

- [x] The chapter plan, put to the owner (below; the owner's review of this task is that step)
- [x] The chapters and the Why Myla page; [[Getting-started]] links into them

## Evidence

Checked at `e70eda2` first: no tutorial in the wiki and no "Why Myla" page; the ergonomics round it waited for is long done (D102 to D104, and the later forms of [[MYLA-299]]). The website has a course of its own, `learn/` (nine chapters of exercises), which this doesn't replace.

The chapter plan, following the examples' reading order of [[Getting started]] (each chapter names the examples to read beside it):

1. [[Tutorial/First-steps]]: a program, `let`/`var`, types and `as`, functions and default parameters
2. [[Tutorial/Control-flow]]: `if` as a statement and a value, `for` over ranges and lists, `while`, `match` on values
3. [[Tutorial/Structs-and-methods]]: structs, `impl`, `var self`, value semantics, `#derive(Eq)`
4. [[Tutorial/Enums-and-match]]: enums with data, exhaustive `match`, `Option`, `Result` and `?`
5. [[Tutorial/Collections-and-text]]: lists, slices and `^`, maps, strings and chars, format specs, `StringBuilder`
6. [[Tutorial/Functions-as-values]]: lambdas, closures, function types, `|>`, partial application, `>>`
7. [[Tutorial/Generics-and-traits]]: generic functions and types, bounds, traits on own and built-in types, operator traits, `Format`
8. [[Tutorial/Iterators]]: `Iterator<T>`, `for` over one, `std.iter`
9. [[Tutorial/Modules-tests-and-projects]]: `#test` cases and test functions, modules, `myla new` and `myla.toml`
10. [[Tutorial/Files-and-errors]]: `std.fs`, `IoError`, `?` across functions, arguments and exit status
11. [[Tutorial/Concurrency]]: `async`/`await`, `async let`, actors, channels

- The pages: [[Tutorial]] (the index) and its 11 chapters, [[Why Myla]] (the motivation: values, the checker, two runners, few dependencies, self-hosting, concurrency, what Myla is not); [[Getting started]] and [[Home]] link to both.
- Every program is tested: 32 `myla` blocks (2 `myla fragment` for the two-file module example, run by hand: `build/myla run main.my` beside `geometry.my` prints `4`). Each was checked, run in the interpreter against its `// output:` and built and run natively with the same output (the checks `tests.burn.test_doc_blocks` makes, run on these pages alone while writing them: `32 blocks, 0 bad`), and `build/myla test` of chapter 9's program passes its 5 cases. Mistakes the check caught while writing: `int` has no `abs` method, `char` no `to_string`, a struct literal in a `for` head needs parentheses (now said in chapter 8), byte and vowel counts.
- For [[MYLA-159]] (lane X): the website builds its docs from the Language pages; showing the tutorial there is a change in `website/scripts/content.mjs`, not made here.

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
