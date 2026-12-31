---
id: MYLA-434
title: "Async methods in traits"
type: feature
status: done
priority: low
labels: [language, design, concurrency]
---
Found by [[Project/Review-2026-11-10]] (question 3): a trait method can't be async, so there is no async `Read` or `Write`, and every async stream API is written per type (D180).

Proposal: [[Project/Proposals/Async-trait-methods]] (2026-12-02, written anew on 2026-12-28 with objects, actors, tail calls and a build plan: D941 to D950, [[MYLA-2485]] to [[MYLA-2499]]).

- [x] A proposal: what an async trait method means for monomorphisation and for the executor, and what std.io would gain
- [x] The proposal reworked after trait objects (2026-12-28)
- [x] The owner's decision: D941 to D943 and D945 to D950 accepted, 2026-12-28 (D941 to D950)
- [x] Built by [[MYLA-2487]] to [[MYLA-2489]]; std by [[MYLA-2496]] to [[MYLA-2498]]

## Outcome

Built: D941 to D950 are accepted, and [[MYLA-2485]] to [[MYLA-2499]] carry the work. Closed at the owner's word, 2026-12-31 ([[Project/Decisions#d976]]).
