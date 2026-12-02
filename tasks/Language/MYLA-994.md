---
id: MYLA-994
title: "A warning for a line `- x` after a line that could go on"
type: feature
status: todo
priority: low
labels: [language, checker, diagnostics]
---
Proposed in [[MYLA-589]] (D315) and left for the checker: a line that starts with `-` stays a statement of its own (`- 2` is an expression), so

```myla fragment
let x = 1
    - 2
```

silently leaves `x == 1`, while `+ 2` on that line now continues. A warning would catch the slip: an expression statement that is a unary `-` (and nothing else: no call, no assignment), on the line after one that ends in an expression, indented deeper than it. Its help says to put the `-` at the end of the line before.

- [ ] Tests first: the warning for `let x = 1⏎    - 2` and `return a⏎    - b` (the second line is unreachable, an error first?), none for `- f()` on its own line or a `-` at the end of a line
- [ ] The checker (it knows the statement is a value thrown away; the positions tell the indentation), its message pinned in the error corpus
- [ ] [[Language/Lexical-structure]] and the skill name the warning
