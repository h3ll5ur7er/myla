---
id: MYLA-274
title: "A non-reentrant actor method kind"
type: feature
status: done
priority: low
labels: [concurrency, language, design]
---
Split off [[MYLA-171]], whose last item ("Consider a non-reentrant method kind … left for the owner") was never filed. D95 warns when an actor's state is changed across an `await`. A method kind whose calls queue until it returns, as Swift has discussed for actors, would let a method keep its invariants across an `await` without re-checking. A design round first, recorded as a decision (D107 left it for "a program that needs it").

Proposal: [[Project/Proposals/Non-reentrant-actor-methods]] (2026-12-02).

- [x] The proposal: syntax, what it costs the executor, deadlock rules (a non-reentrant method awaiting its own actor)

Not now (the owner, 2026-11-05): no program needs one yet, and D95's warning covers the common mistake. It stays in the backlog until a program does.

## Outcome

The owner decided "not now" on 2026-11-05, and no program has needed it. The proposal stays; a program that needs it reopens this. Closed at the owner's word, 2026-12-31 ([[Project/Decisions#d976]]).
