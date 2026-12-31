---
id: MYLA-433
title: "Private fields and methods of a pub type"
type: feature
status: done
priority: medium
labels: [language, design, visibility]
---
Decision 2 of [[Project/Review-2026-11-09]] §4, for its own design (the owner's choice, 2026-11-10). Today every helper method of a public type is public API and every field writable from outside (`Lru.slot_keys`, `Notifier.id`), so no library type can protect an invariant; D178's `c.len` and `c.len()` may differ from anywhere.

Proposal: [[Project/Proposals/Private-fields-and-methods]] (2026-12-02). The GUI's view-local state round ([[Project/Proposals/View-local-state#private-fields]], 2026-12-06) found that no design of a view's own state needs them, that lib/ui's internals do, and proposes building option D first and independently with one amendment: each library root (std, ui) is a package (D395 proposed; the compiler's side is [[MYLA-1480]]).

- [x] A proposal with the alternatives (a `pub` per field and method, Rust's rule; module-private by default; a `priv` marker) and the migration of `lib/std/`
- [x] The owner's decision, then the build (decided; built as [[MYLA-1480]], used by lib/ui in [[MYLA-1481]])

## Evidence

`priv` fields and methods are in the compiler ([[MYLA-1480]], with its tests) and in use in lib/ui ([[MYLA-1481]]) and in `selfhost/`.

Reviewed 2026-12-31 (D975): test_priv_members 22/22 OK; own program: a priv method of std is refused with its position; Proposals/Private-fields-and-methods.md; lib/ui uses priv in 1,042 places.
