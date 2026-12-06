---
id: MYLA-994
title: "A warning for a line `- x` after a line that could go on"
type: feature
status: done
priority: low
labels: [language, checker, diagnostics]
---
Proposed in [[MYLA-589]] (D315) and left for the checker: a line that starts with `-` stays a statement of its own (`- 2` is an expression), so

```myla fragment
let x = 1
    - 2
```

silently leaves `x == 1`, while `+ 2` on that line now continues. A warning would catch the slip: an expression statement that is a unary `-` (and nothing else: no call, no assignment), on the line after one that ends in an expression, indented deeper than it. Its help says to put the `-` at the end of the line before.

- [x] Tests first: the warning for `let x = 1⏎    - 2` and `return a⏎    - b` (the second line is unreachable, an error first?), none for `- f()` on its own line or a `-` at the end of a line
- [x] The checker (it knows the statement is a value thrown away; the positions tell the indentation), its message pinned in the error corpus
- [x] [[Language/Lexical-structure]] and the skill name the warning

## Evidence

- **Tests first:** `tests/burn/test_lone_minus.py`: `let x = 1⏎        - 2`, `return a⏎        - b` and `y = y⏎        - 3` must warn once at the `-` line, with the help; `QUIET` (a `-` at the end of a line, a `+` that continues, `- f()` at the depth of the line before, alone and as an `if` block's first statement) must give nothing; the `let` program still prints `1` interpreted and natively, with the warning from `run` and `build`. Before: the three cases checked with no output (3 failures). After: 3 tests pass.
- `return a⏎ - b`: no unreachable-code error exists in the checker, so it gets the same warning (the line is a dropped value after the `return`).
- **Checker** (`selfhost/checker.my`): `lone_minus` (new, four cases) finds a statement that is a unary `-` alone, on the line right after a `let`, a destructuring `let`, an assignment, an expression statement or a `return` with a value, and indented deeper than it; `warn_lone_minus` (new) warns of each, from `check_block` and `check_arm_block`, not in the standard library. The warning has no `#allow` name (fix the line instead). Message: `a line that starts with '-' is a statement of its own: the line before doesn't go on, and this value is dropped (D315)`, help `to subtract it, put the '-' at the end of the line before`.
- It is a warning, so it isn't pinned in `examples/errors/` (the corpus holds rejected programs); `test_lone_minus` pins its text and position.
- `selfhost/main.my`, `gen_main.my`, every `examples/*.my` and `tools/*/*.my` check with no such warning. [[Language/Lexical-structure]] and the skill (`SKILL.md`, `reference/syntax.md`, both copies) name it.

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
