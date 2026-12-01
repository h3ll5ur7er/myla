---
id: MYLA-991
title: "An enum variant with a payload as a function value"
type: feature
status: todo
priority: low
labels: [language, checker]
---
Found by the GUI plan's probes ([[Project/GUI-plan/Data-bindings]]): `ui.send_text(Msg.Rename)` is `variant 'Msg.Rename' takes 1 argument(s); call it like 'Msg.Rename(...)'`, so every use writes `(s) => Msg.Rename(s)`. A checker change, no grammar change.

- **Owns:** the checker's name resolution for a variant, the lowering's function-value adapters, [[Language/Structs-enums-and-match]]
- **Package:** L of round 8 (any place after [[MYLA-989]])

- [ ] A variant with a payload, named without arguments where a function type is expected (an argument, an annotated `let`, a field), is the function that builds it: `(str) -> Msg`. Generic enums take their arguments from the expected type (`Some` as `(int) -> Option<int>`)
- [ ] Not `become`, not a partial application's callee at first (as other restrictions on variants), unless they fall out
- [ ] The decision row, tests on both runners, docs and skill
