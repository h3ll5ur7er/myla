---
id: MYLA-991
title: "An enum variant with a payload as a function value"
type: feature
status: done
priority: low
labels: [language, checker]
---
Found by the GUI plan's probes ([[Project/GUI-plan/Data-bindings]]): `ui.send_text(Msg.Rename)` is `variant 'Msg.Rename' takes 1 argument(s); call it like 'Msg.Rename(...)'`, so every use writes `(s) => Msg.Rename(s)`. A checker change, no grammar change.

- **Owns:** the checker's name resolution for a variant, the lowering's function-value adapters, [[Language/Structs-enums-and-match]]
- **Package:** L of round 8 (any place after [[MYLA-989]])

### The proposed decision row (round 8, lane L2)

| # | Date | Decision | Rationale |
|---|------|----------|-----------|
| D319 | 2026-12-02 | **A variant with a payload is a function value where a function type is expected** ([[MYLA-991]]): named without arguments (`Msg.Rename`, the implicit `.Rename` of D318, the prelude's `Some`, `Ok`, `Err`) where the context expects a function type with as many parameters as the payload has values (an argument, an annotated `let` or `var`, a struct literal's field), it is the function that builds the variant, `(s) => Msg.Rename(s)`; a generic enum's type arguments come from the function type (`Some` as `(int) -> Option<int>`), the implicit form's enum from its result. Elsewhere it stays the error `variant 'Msg.Rename' takes 1 argument(s)`, now with a help that says where it is a value. | The GUI plan's probes: message constructors are passed to bindings everywhere (`ui.send_text(Msg.Rename)`), Swift, Rust and Haskell allow it. The checker puts a lambda in the variant's place (`fill_in`), so the backends need no adapter of their own: the lowering's existing lambda path does it. Only where a function type is expected, so `let f = Msg.Rename` doesn't pick a type silently. |

Details chosen where the task left them open: only a non-async function type of the payload's arity counts as expected; `become` and partial application are unchanged (a variant is no callee of either; nothing fell out to allow).

- [x] A variant with a payload, named without arguments where a function type is expected (an argument, an annotated `let`, a field), is the function that builds it: `(str) -> Msg`. Generic enums take their arguments from the expected type (`Some` as `(int) -> Option<int>`)
- [x] Not `become`, not a partial application's callee at first (as other restrictions on variants), unless they fall out
- [x] The decision row (D319, above), tests on both runners, docs and skill

## Evidence (2026-12-02)

- **Encoding.** `Checker.variant_value` builds `(%v0, …) => callee(%v0, …)` with fresh ids, checks it against the expected function type, and records it in `rewrites` under the variant's node id (MYLA-987's table), so `fill_in` puts the lambda in place and the interpreter and the lowering see an ordinary lambda (no adapter in `lower.my`). Called from `infer_field` (`E.V`, `.V`) and `infer_bare_variant` (`Some`, `Ok`, `Err`); `built_by` lets `.Rename` take its enum from an expected function type's result.
- **Test first:** `tests/burn/test_variant_values.py` failed before (`variant 'Msg.Rename' takes 1 argument(s)…`), passes after (`Ran 2 tests … OK`): arguments of one and two values, the implicit form, an annotated `let`, a struct's function field, `Some` and `Ok` as values, the value called in a loop. Interpreter, native x86-64, aarch64 (qemu) and wasm32 (Node) print the same (md5 `bbfd78cb…`). Registered for the targets. Error cases: no function type expected, the wrong arity, the wrong payload type (`variant 'Msg.Rename': expected 'str', found 'int32'`).
- **Errors:** `examples/errors/type_variant_value_no_context.my`, pinned (`test_error_corpus` OK).
- **Docs:** [[Language/Structs-enums-and-match]] "A variant as a function value" (a checked example, run in both runners); the skill (`SKILL.md`, `reference/builtins.md`, both copies identical).
- **Self-hosted tests and bootstrap:** `myla test selfhost/checker.my` 1082/1082; `scripts/bootstrap.sh` fixed point reached (35559131 bytes); `test_named_args` and `test_implicit_variants` still pass.

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
