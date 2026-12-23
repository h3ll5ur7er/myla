# Generic bodies and bounds

The proposal for [[MYLA-227]]: generic bodies checked against their trait bounds. Written on 2 December 2026 at `e70eda2`; nothing here is decided. Part of [[Project/Proposals]].

[TOC]

## The task's premise no longer holds

The task, after D104 (6) (2026-11-01), says that "a generic function's body is checked per instantiation after monomorphization, so a call of a method its bounds don't provide fails only when someone instantiates it". That is D53's rule of June 2026 ("checked at the call site during monomorphization"). The self-hosted checker doesn't work that way: it checks each generic body once, with every type parameter an opaque `TParam` whose bounds give it its operators and methods ([[Architecture/Type-checker]], `bound_method_call` in [[selfhost/checker.my]]), whether or not anything calls the function. [[Language/Generics]] says so since its first version (2026-11-07): "Generic code is checked once against opaque type parameters".

Tried on 2 December 2026 at `e70eda2`, with none of the four functions called:

```myla error
trait Shape { fun area(self) -> int }

fun f<T: Shape>(x: T) -> int { return x.perimeter() }

fun g<T>(x: T, y: T) -> bool { return x < y }

fun h<T>(x: T) -> str { return f"{x}" }

fun k<T: Shape>(x: T) -> int { return x.area() + "a" }

fun main() {}
```

```
type error: type parameter 'T' has no method 'perimeter': none of its bounds ('Shape') declares one (an operator trait gives its operators)
  --> g1.my:3:50
type error: operator '<' on a value of type parameter 'T' requires the bound 'T: Ord'
  --> g1.my:5:41
type error: format() cannot render a value of type 'T'
  --> g1.my:7:35
type error: type mismatch: 'int32' vs 'str' (no implicit conversion between numeric types)
  --> g1.my:9:45
error: aborting due to 4 previous errors
```

Every error is at the definition. At a call the checker checks only that the type arguments meet the bounds (`type 'X' does not satisfy the bound 'T: Ord' required by 'f'`, `check_call_bounds`). What the task asks for, "both diagnostics positions", exists: the body's errors at the body, the bounds' at the call.

## What is still found only at an instance

What remains are the places where a type argument decides something the checker doesn't look at. Found by trying each feature that depends on a type's shape or on the instance being built:

**1. A `become` that passes a value of a type parameter** (D119: past six argument words a `become` can't pass more than its function received, and a struct counts a word per field). The count depends on `T`, so it is made by the lowering of each instance (`Lower.refuse_become`, `lower.my`), and only `myla build` reports it:

```
$ myla check g2.my          ok
$ myla run g2.my            1
                            1
$ myla build g2.my -o g2
type error: 'become' passes 15 argument words, 9 of them on the stack, but 'hop' received 0 there
  --> g2.my:17:17
   |
17 |     become count(5, x, x)
   |            ^^^^^^^^^^^^^^
note: in 'hop' with T = Big: a value of a type parameter takes the words of its type
```

with `fun hop<T>(x: T) -> int { become count(5, x, x) }` called once with an `int` and once with a struct of seven `int64` fields. No function with type parameters of its own in `lib/std/`, `selfhost/`, `tools/` or `examples/` contains a `become` (a scan of the sources), so this is a corner.

**2. A polymorphic recursion through a trait's method** ([[Architecture/Reference-notes/Notes-on-the-language#how-generics-run]], [[MYLA-415]]): which impl a call reaches depends on the type, so the checker can't see the growth; `myla build` refuses the call once the type arguments are 65 types deep or past 4,096 parts, and the interpreter runs it. Undecidable in general; documented.

**3. A `Format` bound met by an impl on a list.** `impl Format for [int]` is accepted, but a list still can't be printed ([[Language/Methods-and-traits]], the builtins' table): a `T: Format` instantiated with `[int]` passes the call's bound check and then fails in the runners, differently in each:

```myla fragment
fun show<T: Format>(x: T) -> str {
    return f"[{x:.2}]"
}

impl Format for [int] {
    fun format(self, spec: str) -> str { return "list" }
}

// show([1, 2])
//   myla run:    [ERR: VList()]
//   myla build:  runtime error: internal error: show__7.L4.i32 can't be lowered to the IR:
//                format of a value that isn't a scalar or a string
```

This is a bug, not a design gap: the interpreter prints a broken value with exit status 0, the native build stops with an internal error. No `impl Format for` a list or map exists in the repository (a scan of `lib/`, `selfhost/`, `tools/`, `examples/`, `tests/` and the wiki).

**4. A format spec in a hole of a `T: Format`.** For a concrete type the spec is checked (`f"{n:.2}"` with `n: int32` is `the format spec '.2' needs a float, found 'int32'`); through `T: Format` any spec is accepted, and `show(7)` above prints `[7]`, the precision ignored, in both runners. That is consistent with a program's own `Format` impl, which receives the spec as text and decides, but a primitive instance drops what the concrete check would refuse.

**5. D178's call through a field that holds a function at one instantiation** (`struct Cell<T> { get: T }` with `T` a function type beside a method `get`): an error at the call by design, where the concrete type is known.

The rest of the bounds' rules (operator impls' bounds, generic traits' arguments, map keys' `Eq + Hash`, derives' fields) are checked once, at the definition or at the impl ([[Architecture/Type-checker]]).

## What other languages do

- **Rust** checks generic bodies once against their bounds; what depends on a type's size (const evaluation, some layout errors) comes at monomorphisation, as "post-monomorphisation errors", which the language tries to keep rare.
- **C++** templates are checked per instantiation (concepts constrain the call, not the body); **Swift** checks bodies once and compiles them as polymorphic code, specialising as an optimisation.

Myla already sits where Rust does; items 1 and 2 are its post-monomorphisation errors.

## Alternatives

### A. Record that D104 (6) is met, and fix the bug

- Rules: none change. The decision log records that generic bodies are checked once against their bounds; [[MYLA-227]] is closed with this page as its evidence; item 3 becomes a bug task of its own.
- Item 3, either way:
  - **A1**: refuse `impl Format for` a list or a map (`checker.my`, where impls are resolved; a message such as `a list can't implement 'Format': lists are printed by the language, not by an impl`). Nothing in the repository breaks.
  - **A2**: make `print`, a format hole and `format` call the impl when a list or map has one, in the interpreter (`format_value`), the lowering (`lower.my:5511`, the case that today stops with "format of a value that isn't a scalar or a string") and the native harness's repr. A list's own text form would then exist only through a program's impl, which is what the builtins' table says is missing.
- Items 1, 2, 4, 5 are documented as found at an instance ([[Language/Generics]] gets a short section listing them, with the build-only message of item 1).
- Breaks: nothing (A1 refuses a form nothing uses).
- Cost: a decision row, the task closed, one bug task, a section on the Generics page; A1 a few lines of checker and an error-corpus file, A2 a branch in each runner.

### B. A, and item 1 at the definition

- Rules: a `become` in a body with type parameters that passes a value of a type parameter (or of a type that holds one) is refused at the definition when the count could pass the limit, counting each such value at the most words a value can take in an argument (a struct handed over is a word per field, with no bound on the fields), so in practice: a `become` can't pass a value of a type parameter past the six register words. The message: `'become' can't pass a value of type parameter 'T' on the stack: its size is the instance's`.
- Checker: the D119 count (`check_become_words`, `checker.my`) treats a `TParam` as unbounded; `Lower.refuse_become` stays as the guard.
- Breaks: nothing in the repository (no generic body contains a `become`); a program that passes small values of a type parameter through a `become` today and builds would be refused.
- Cost: small; it makes `myla check` agree with `myla build` for item 1 at the price of refusing some programs that build.

### C. Check each instance in `myla check` too

- Rules: `myla check` would walk the instances reachable from the entry point, as the code generator does (`generate`, `request_fn`), and run the instance-time checks (items 1 and 2) there, without emitting code.
- Breaks: nothing.
- Cost: the monomorphiser's worklist in the checker's command, a second walk of every program on every check and in the language server; it finds items 1 and 2 earlier only in programs that reach them. Not proposed.

## Recommendation

**A, with A1.** The task's goal is met by the checker as it is; what is left is one bug (item 3), whose smallest fix is refusing an impl that the language ignores anyway, and four instance-time behaviours that are better documented than moved: item 1 is a corner no code in the repository reaches, item 2 can't be decided, items 4 and 5 are by design. B can follow if a program meets item 1.

## The decision, as it would be worded

| # | Date | Decision | Rationale |
|---|------|----------|-----------|
| D3xx | 2026-12-.. | **Generic bodies are checked once against their bounds; D104 (6) is met** ([[MYLA-227]]; D53's "checked at the call site during monomorphization" no longer describes the checker). A body's errors are reported at the body whether or not it is called, the bounds' at each call. Found only at an instance, and documented as such: a `become` passing a value of a type parameter past D119's limit (`myla build`), a polymorphic recursion through a trait's method (MYLA-415), and a format spec in a `T: Format` hole, which an instance's own formatting decides. `impl Format for` a list or a map is refused | The owner's choice of option A of [[Project/Proposals/Generic-bodies-and-bounds]]. The self-hosted checker types generic bodies with opaque type parameters (`TParam`); the task described an earlier design. The refused impl was accepted and ignored, and through a `T: Format` bound it reached the runners: a broken value printed interpreted, an internal error natively |

## Staged plan

1. The decision row and the task closed; a section on [[Language/Generics]] listing what an instance decides. No code.
2. The bug task for item 3 (A1): the test first (`examples/errors/type_format_impl_on_a_list.my` with its pinned `.stderr`; a burn test case calling `show` with a list must no longer reach the runners), then the check in `checker.my`, and the builtins' table of the skill (`impl Format for [int] is accepted, but …`). No seed: nothing in `lib/std/` or `selfhost/` changes.
3. Only if wanted later: B, with `examples/errors/type_become_type_parameter_on_the_stack.my`.

## Open questions for the owner

1. Close [[MYLA-227]] as met (recommended), or keep it open for B or C?
2. Item 3: refuse `impl Format for` lists and maps (A1, recommended), or honour such an impl when printing (A2)?
3. Item 4: keep the spec unchecked through `T: Format` (recommended; a type's own `format` reads it), or refuse in a `T: Format` hole the specs that some primitive type would refuse (`.2`, `x`, `+`)?
