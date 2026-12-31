---
id: MYLA-227
title: "Generic bodies checked against their trait bounds"
type: feature
status: review
priority: low
labels: [language, generics, traits]
---
D104 (6) ([[MYLA-215]]): today a generic function's body is checked per instantiation after monomorphization, so a call of a method its bounds don't provide fails only when someone instantiates it, and the error points at the instantiation. Checking the body once against its bounds gives errors at the definition. Waits until the standard library needs it.

Proposal: [[Project/Proposals/Generic-bodies-and-bounds]] (2026-12-02). It finds the premise met: the checker already checks a generic body once against its bounds, uncalled ones included.

- [x] A design: what a bound provides (trait methods, operators), how the checker types a body with type parameters
- [x] Both diagnostics positions documented; [[Language]] pages

**Board audit, 2026-12-03:** moved from `backlog` to `todo`. The proposal ([[Project/Proposals/Generic-bodies-and-bounds]]) found the premise already met (the checker checks generic bodies once); its bug part is built and accepted (D323, MYLA-1100). Left: one documentation box ("both diagnostic positions documented; Language pages"). Retitle to the documentation that is left, or close as done with a note once the owner accepts the proposal.

## Evidence

- [[Language/Generics#generic-functions]]: a generic function is checked once, where it is written, with its bounds alone; a call that breaks a bound is reported at the call. The example is a `myla error` block, and both messages were run.
