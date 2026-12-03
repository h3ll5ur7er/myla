---
id: MYLA-196
title: "Snippets for actor, async fun, async let and #main; stdout latency in the debug adapter"
type: chore
status: done
priority: low
labels: [vscode]
---
Found by the October 2026 review of the whole project ([[Project/Review-2026-10]]).

- `vscode-extension/myla/snippets/myla.code-snippets` has 17 snippets and none for `actor`, `async fun`, `async let` or `#main async fun main()`
- the debug adapter reads the program's output from files polled every 100 ms (D78), so output appears late, and the program's stdin is a file (`/dev/null` by default), so an interactive program can't be debugged; a pseudo-terminal would need a native module. Worth a line in [[Development/Debugging]] if it stays

- [x] The four snippets, tied to the lexer's keyword list by `tests/unit/test_vscode_extension.py`: that file went with the Python toolchain, so `test_grammar.test_the_snippets` ties them now: every snippet (21) starts with a keyword of `grammar keywords` or an attribute and parses (the self-hosted `parse_main`) with its placeholders' defaults, and the declaration and statement keywords, `actor`, `async fun`, `async let` and `#main` among them, each start one. It failed before (`'actor' not found`), passes now; the four filled in together (`actor Counter` with its `impl`, `async fun name`, `async let a`, `#main async fun main`) run with `myla run` (prints 2)
- [x] The two limits documented: [[Development/Debugging]] "What doesn't work yet" (output read every 100 ms and at each stop; stdin a file, `/dev/null` by default, so no interactive program; a pseudo-terminal would need a native module); the extension's CHANGELOG lists this round's changes

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
