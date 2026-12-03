---
id: MYLA-189
title: std.str, std.sort, std.char and format width/precision; the duplicated helpers
type: improvement
status: done
priority: medium
labels: [stdlib]
---
Found by the October 2026 review of the whole project ([[Project/Review-2026-10]]). The standard library has no string functions beyond the builtins (no `split`, `join`, `trim`, `starts_with`, `ends_with`, `index_of`, substring, `<` on strings), no sorting, no `min`/`max`/`abs`, no char classification, and `format` has no width or precision (`1.0/3.0` prints `0.33333333333333331`). The consequence is measurable: `is_digit` is defined twice, `trim`/`trim_end` five times, `starts_with`/`ends_with` four times, a merge sort six times, `slice` four times and `join_*` seven times across `selfhost/`, `tools/` and `std/`.

- [x] `std.str` (split, join, trim, starts_with, ends_with, index_of, substring, compare), `std.sort` (generic over `Ord`), `std.char` (is_digit, is_alpha, is_space, to_upper, to_lower), `min`/`max`/`abs` in `std.num`. Done since, as methods (D164): [[lib/std/str.my]] has `split`, `splitn`, `trim`, `trim_start`, `trim_end`, `starts_with`, `ends_with`, `find`/`rfind`/`find_from`, `contains`, `strip_prefix`/`strip_suffix`, `to_upper`/`to_lower`, `replace`, `pad_start`/`pad_end`; a substring is a slice `s[a:b]` and `<` orders strings (D142, `str` is `Ord`); `join` is std.list's (`xs.join(sep)`), sorting too: `sort`, `sorted`, `sort_unstable` over `Ord`, `sort_by`, `sorted_by`, `sort_by_key` ([[lib/std/list.my]]), rather than a `std.sort`; [[lib/std/char.my]] has `is_digit`, `is_alpha`, `is_space`, `to_upper`, `to_lower`; `abs`, `min`, `max` (and `clamp`) are methods of every integer width in [[lib/std/int.my]], of floats in std.float
- [x] Width and precision in `format` and f-strings: decided by D113 (D58 had left them out of v0.5 only), now a task of its own, [[MYLA-277]]: done there (D139, `{x:>8.3}`)
- [x] The duplicated helpers in `tools/` replaced by the library's (round 8, lane M): in [[tools/grammar/ebnf.my]] `substr`, `starts_with`, `ends_with`, `contains_str`, `trim`; in [[tools/grammar/treesitter.my]] `join_strs`, `lower`, `trim_end`; in [[tools/lsp/protocol.my]] `lower`, `trim`; in [[tools/lsp/types.my]] `starts_with`; in [[tools/lsp/workspace.my]] its merge sort `sorted` and `before`. Evidence: the grammar tool's outputs (`canon` of the EBNF and of the Grammar page, the tree-sitter `grammar.js` and `highlights.scm`, 40 samples of seed 7) byte-identical before and after; the tools' cases (ebnf 17, treesitter 10, sample 1, main 2, protocol 4, types 46, workspace 5) pass; test_grammar (10, 5 skipped) and test_lsp (173) OK. Left on purpose: the language server's `trim`/`trim_start`/`trim_end` of [[tools/lsp/types.my]] and [[tools/lsp/imports.my]] trim only spaces (and tabs), where std.str's trim every ASCII space, `\r` and `\n` too (a line's `\r` matters there); `tools/lsp/projects.my`'s `ends_with` was left to lane B, which changes that file in round 8 ([[MYLA-155]]): a one-line change to `s.ends_with(x)`; `text.my`'s `upper` and `types.my`'s `index_of` are something else (a byte's case, a type's element).
- [ ] The duplicated helpers in `selfhost/` (other lanes' files in round 8): [[MYLA-1081]]

Decided by D113 ([[MYLA-211]]), after [[MYLA-221]] (methods on builtin types, D103): the pure modules as methods where they act on a builtin type; `sort` through an `Ord` trait that can be derived, plus `sort_by` with a comparator; format specs in f-strings (`{x:>8.3}`).

- [ ] `#derive(Ord)` and the `Ord` trait: the trait is the prelude's (`impl Ord for P { fun cmp(self, other: P) -> int }`, and `<` on it), deriving it isn't (`cannot derive 'Ord': only 'Eq', 'Hash', 'Json' and 'Toml' are derivable`): [[MYLA-1082]]
- [x] The standard-library reference generated from signatures and `#test` cases (D114): [[MYLA-632]] (D208), `tools/doc`, for the website's reference

Checked 2026-12-02 (round 8, lane M, on `e70eda2`): most of this was done by later tasks, as ticked above with where it lives; what this round did is the `tools/` part. What is left is a compiler feature ([[MYLA-1082]]) and the compiler's own copies ([[MYLA-1081]]).

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
