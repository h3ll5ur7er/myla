---
id: MYLA-989
title: "A variant by its name alone where its enum is expected"
type: feature
status: done
priority: medium
labels: [language, parser, checker, gui]
---
Tier 1c of [[Project/GUI-plan/Syntax-with-grammar-change]]: `text("Title").font(.Title)`, `ui.send(.Increment)`, `let a: Alignment = .Leading`. Patterns have had `.V` from the start; `g(.Title)` is a parse error today.

- **Owns (with package L):** the parser's primary expression, the checker's expected-type inference, the EBNF, [[Language/Structs-enums-and-match]], the skill
- **Package:** L of round 8, fourth

Proposed:

1. `.Name` and `.Name(args)` in prefix position construct a variant of the enum the context expects: a parameter's type, an annotated `let` or `var`, a struct literal's field, a `return`, an assignment's target, a list's element type when known, `==` against an enum value.
2. Without an expected enum it is an error that says so and names the fix (`Font.Title`).
3. A line that starts with `.` continues the line before it ([[MYLA-589]], D315), so a statement can't start with an implicit variant.
4. Not included: a trait's function without `self` reached this way (`.zero()`).

### The proposed decision row (round 8, lane L2)

| # | Date | Decision | Rationale |
|---|------|----------|-----------|
| D318 | 2026-12-02 | **A variant by its name alone where its enum is expected** ([[MYLA-989]]): where an expression starts, `.Name` and `.Name(args)` are a variant of the enum the context expects: a parameter's type (a default's too), an annotated `let` or `var`, a struct literal's field, a `return`, an assignment's target, a list's element type, the other operand of `==` and `!=` (on either side), and a branch's value of an `if` or `match` whose other branch says the type. A generic enum takes its type arguments from the expected type (`.Some(3)` for an `Option<int>`). Without an expected enum it is an error (`'.Title' is a variant of the enum its context expects, but none is expected here`) whose help writes the qualified form when one enum alone has a variant of that name. A `.` that starts a line is never one: there it continues the line before (D315, [[MYLA-589]]), and on a block's first line, which D315 leaves a statement of its own, a statement that starts with it is a parse error; on one line a block's value may be one (`if c { .Body } else { .Sized(2) }`). A trait's function without `self` isn't reached this way. | The GUI plan's tier 1c, accepted by the owner on 2026-12-01; patterns have had `.V` since the start, and this is its other half (Swift's implicit member expression, restricted to enums). The checker only names the enum the context gives (`fill_in` renames the marker), so the interpreter and the backends see `E.V` and nothing else changes. |

Details chosen where the task left them open:

- The branch rule: an arm whose value is an implicit variant is checked after the arms that say their type (the rule MYLA-290 gave `None` and `[]`), so `if c { Font.Title } else { .Body }` needs no annotation.
- The statement rule reads tokens, not the lexer: a statement whose first token `.` is the first of its line is the error (`a statement can't start with '.'`). With [[MYLA-589]] merged (D315) the lexer joins every other such line to the one before, so the error is what a block's first line gets (after `{` or `;` D315 keeps the line break). On the merged tree (round 8's integration, 2026-12-02) `examples/errors/parse_implicit_variant_statement.my` was rewritten to that case: `.Title` as the first line of an `if`'s block (it had been the line after `pick(Font.Body)`, which D315 now makes `pick(Font.Body).Title`, a type error), and the message says why: `a statement can't start with '.': a line that starts with '.' continues the line before it (D315), and a block's first line has none to continue; write 'E.Name' for a variant (D318)`.

- [x] The decision row (D318, above); the tests first, with the error cases pinned
- [x] Parser and checker; generic enums (`Option`'s `Some` stays bare as today)
- [x] The EBNF, `Grammar.md`; **tree-sitter not regenerated** (the coordinator's, as for [[MYLA-987]]); docs and skill

## Evidence (2026-12-02)

- **Encoding.** The parser's `primary` builds `GetField(Name("%implicit"), Name)` for a `.` followed by a name (`IMPLICIT_ENUM`, a name no program can spell); the postfix loop makes `.Name(args)` a call of it. The checker's `implicit_enum` takes the enum from the expected type, records the marker in the existing `renames` table and the declaration in `fill_decls`, so `fill_in` turns it into `E.Name`; `infer_field` (unit variants) and `infer_call` (with a payload) use it, `is_variant_ref` makes `==` type the other side first, `needs_context` makes a `match`/`if` arm wait for the type of the others. `Parser.statement` refuses a `.` that starts a line.
- **Test first:** `tests/burn/test_implicit_variants.py` failed before (5 failures, 1 error: `expected an expression, found '.'`), passes after (`Ran 3 tests … OK`): parameters, defaults, an annotated `let` and `var`, an assignment, a struct literal's fields, `==`/`!=` on both sides, a `[Font]` literal, `return .Some(n)`/`.None` in an `Option<int>` function, a method's argument, an `if` and a `match` as values, patterns beside them. The interpreter, native x86-64, aarch64 (qemu) and wasm32 (Node) print the same (md5 `efff5528…`). Registered for the targets (`test_aarch64.PROGRAMS["implicit_variants"]`, `_targets.SUITES`). Across modules: `ui.name(.Sized(3))`, `T { f: .Body }`, `let x: ui.Font = .Body` checked by hand in both runners.
- **Errors:** `examples/errors/type_implicit_variant_no_context.my`, `type_implicit_variant_not_enum.my`, `parse_implicit_variant_statement.my`, pinned (`test_error_corpus` OK).
- **Grammar:** `primary` has `"." IDENT @implicit_variant`. The grammar sampler then produced a generic call with two type arguments inside a tuple literal, which D186 reads as two comparisons (the parser was right, the sampler didn't know): `@restrict tuple|list|map generic_call` says so, and both seeds' 5,000 samples parse again. `test_grammar` fails only `test_generated_files_are_current` (the tree-sitter files, the coordinator's).
- **Self-hosted tests:** six of the parser's error-recovery cases fed it `.b[0]`, which was an error and now is an implicit variant: their expectations updated (`myla test selfhost/parser.my` 214/214); `myla test selfhost/checker.my` 1078/1078.
- **Docs:** [[Language/Structs-enums-and-match]] "A variant by its name alone" (a checked example, also built natively), `Grammar.md`, the skill (`SKILL.md`'s habits table, `reference/syntax.md`, `reference/builtins.md`, both copies identical), `examples/calls.my` uses `.Regular`/`.Bold`.
- **Bootstrap:** fixed point reached (35536740 bytes); `selfhost/embedded_std.my` unchanged.

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
