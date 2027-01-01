# IR

The mid-level intermediate representation between the checker and the self-hosted backends ([[MYLA-67]], D79): x86-64, aarch64 and wasm32 since November 2026. Every function goes through it ([[MYLA-107]]): [[selfhost/lower.my]] turns the checked, monomorphized AST into IR, where frame layout, reference counting, copy-on-write, staged stores and drops are explicit data that can be printed, verified and optimised, and a backend translates it: [[selfhost/ir_x86.my]], [[selfhost/ir_a64.my]] or [[selfhost/ir_wasm.my]] ([[Architecture/Native-backend]]). Before it, the code generator decided all of that while it emitted assembly.

> [!NOTE]
> **Status: built, and stable since D85.** The decisions below were approved on 2026-10-27 (D79). The steps were tasks [[MYLA-103]] to [[MYLA-109]] and [[MYLA-120]] to [[MYLA-122]]; see "Stability" for what may change from here. What the two new backends taught about the IR's boundary (glue around it written per backend, runtime operations named by strings, semantics not written down) is on [[Project/Reflection-2026-11]]; [[MYLA-263]] and [[MYLA-264]] act on it.

[TOC]

## Decisions

1. **Self-hosted backend only.** The Python backend (`src/myla/compiler/codegen_x86.py`) stays as it is: the bootstrap's stage 1 and the independent reference the gates compare with (D71). Building the IR into both would double the work, and two backends that share an IR stop being independent checks of each other. (The Python backend was retired with the rest of the Python toolchain by D101, [[MYLA-219]]; the bootstrap starts from a seed.)
2. **Three-address code on basic blocks, not SSA.** Instructions read and write virtual temporaries (`%t3`) and frame slots (`$s2`); a temporary may be assigned more than once. It is the simplest form to lower the AST into, registers can still be allocated over temporaries, and SSA can be built on top later if an optimisation wants it.
3. **Close to the machine.** Scalars are 8-byte values with an explicit kind (`i8`…`i64`, `u8`…`u64`, `f32`, `f64`, `bool`, `char`, `ptr`); integer operations carry their type and re-canonicalise as today (sign- or zero-extended in 64 bits, [[Architecture/Native-backend#integer-details]]). Aggregates (structs, tuples, enums, function values) live in slots of a given size and are reached through addresses; loads and stores take explicit offsets. Reference counting is explicit: `retain`, `drop`, `cow`. The IR is monomorphic: generic functions are instantiated before lowering, as now.
4. **The runtime stays.** The allocator, strings, maps, builders, printing, traps and system calls stay handwritten assembly, emitted as today. The IR calls them; only user code (functions, lambdas, adapters) goes through the IR. (Changed by D117 and [[MYLA-162]]: the runtime is `std.rt` in Myla, compiled through the IR, and the per-type routines are IR functions; a small hand-written file per target remains.)
5. **Migration behind a flag, function by function.** `--ir` makes the backend lower each function to IR and emit it from there; a function using a construct the lowering doesn't support yet falls back to the current path. Both paths share the calling convention, the frame base, the runtime and the code generator's pools (string literals, position records, helper flags, debug information), so functions from either path call each other. The gates run the corpus with and without `--ir`; `--ir-stats` counts the functions each path emitted. When every function of the compiler itself goes through the IR, the parity corpus and the stress tests agree and the bootstrap reaches its fixed point, `--ir` becomes the default and the old emission code is deleted.
6. **First reach parity, then optimise.** The first target is identical behaviour (the same output and exit status on every test, not the same assembly), a verifier that checks reference counting on every path, and a text form (`--emit-ir`). Optimisations come afterwards, each a task of its own, measured on the compiler compiling itself.
7. **No IR interpreter yet.** The verifier plus the comparison of native output with the interpreters is the oracle; an IR interpreter can come later if bugs call for it.

## Stability

Since D85 the IR is stable: the instruction set, the terminators, the model of slots and temporaries and what each instruction means, as "The IR" below describes them. Nothing in them changed after function values went through the IR ([[MYLA-106]]); making it the only path, and every optimisation since, needed only the lowering or the backend. The additions since are the `become` terminator (D87, [[MYLA-128]]), made as the first rule below says, and a parameter slot that holds an aggregate by value (`inline`, D88, [[MYLA-131]]): its argument words hold the aggregate, read through `addr $slot`, where an aggregate parameter's slot otherwise holds its address, read with `load`. Then async functions' frame functions (D90, [[MYLA-138]]): a function marked `frame` (`fun myla_f -> int32 frame {`) keeps every slot in its heap frame instead of the stack frame, which is the backend's business (instructions reach slots only through `$s`); the `%t = frame` instruction gives the frame's address, and the `suspend L` terminator leaves the function to resume at `L`. And `deep T [%p]` (D92, [[MYLA-137]]): every heap value the T at `%p` owns replaced by a deep copy of its own and the original released, an actor handle staying shared; the verifier treats it as it treats `retain` (no slot changes hands). And `clone T [%p]` ([[MYLA-148]]): the T at `%p`, a word-for-word copy of a value others hold, made a deep copy of its own, the original only read (its counts untouched; an actor handle retained atomically), for a child reading a sibling's result while the parent may read it too. And a width on `load` and `store` at an address (D120, [[MYLA-247]]): 1, 2, 4 or 8 bytes, temporaries staying 8-byte values; a list's elements are stored at their natural size (`CodeGen.elem_size`: a `bool` one byte, an integer or float its width, a `char` four; a `float32` element converted to and from the double a temporary holds), and the lowering marks the element addresses `elem`, `append` and `pop` give (`narrow`), whose loads and stores take the element's width. And the `ptr` kind for addresses (D121, [[MYLA-254]]), and `mov`, a copy of a temporary (D123's prototype); D122 (sizes from a target description) and D123 (SSA with block parameters) are decided; D123's prototype is `--ssa` ([[selfhost/ssa.my]]), and D126 put D122 off for wasm32, which keeps 8-byte layouts ([[MYLA-260]]). The aarch64 and wasm32 backends needed no change to the IR at all. And `intr` ([[MYLA-264]]): the operations every backend does in place, which `rt` named by string (`__cas64`, `__cow:<clone>`, `__rt_addr:<sym>`), are the typed `Intrinsic` with each one's meaning written; `rt` calls a runtime routine only. The two-result `rt` (`RtPair`) went with it: only a fallback for programs without std.rt's `map_put_slot` emitted it, and since std.rt is always loaded no runtime defined the routine it called. And `unchecked` on `elem` ([[MYLA-251]]): the lowering proved the index below the length, and no backend compares them.

- **Adding an instruction** means, in one change: its entry below and its text form (`render_inst`), the verifier's rule when it touches an owning slot, and its code in every backend.
- **Changing what an instruction means, or removing one**, needs a new decision.
- **Free to change:** which instructions the lowering emits for a construct, and how a backend carries them out (instruction selection, registers, the frame layout), as long as the verifier accepts every function and the gates pass.
- **Outside the IR,** for each backend to provide: its hand-written runtime file (the program's start, traps, system-call stubs, threads and their state, signals, the jumps into frames), the intrinsics (`intr`: atomics, counts, `unique`, a runtime variable's address, the float and bit primitives, `call_code`) and the few runtime routines `rt` calls that are the machine's own (the bulk copy, the system calls, the jumps into frames). The runtime is `std.rt` in Myla, compiled through the IR ([[MYLA-162]]), and the per-type walks, an environment's routines, partial applications' functions, the `__fnval` adapters (an async function's too), async functions' frame constructors (`__new`) and composition (`__compose_call`) are IR functions ([[MYLA-263]]: `partial_ir`, `async_fnval_ir`, `frame_new_ir`, `compose_ir` in [[selfhost/lower.my]]), which every backend gets by translation; a function value's counts and its environment's copies (`__func_drop`, `__deep_env`, …) are std.rt's, through the record of the environment's routines its first word points at, the same on every target. What each instruction and intrinsic means is written below, as the contract a backend implements ([[MYLA-264]]).
- **Known pressure points,** each a decision of its own when it comes:
  - *One class of temporaries:* every temporary is an 8-byte value in a general-purpose register, but for std.simd's vectors, 16 bytes in an `%xmm` register, a `v` register, a `v128` local of wasm32 or the frame ([[#vectors]], [[MYLA-2242]], D775). Floats pay for it where one lives in no `%xmm` register: across a call, as an argument and as a result. A vector as an argument or a result goes through memory as any struct does; a calling convention for them would be a decision of its own.
  - *Untyped addresses:* an address is a `uint64` temporary. x86 doesn't care; a 32-bit target such as wasm, alias analysis in the IR's own optimisations (D117) and references in the language would want a pointer type. Settled by D121: the `ptr` kind ([[MYLA-254]]).
  - *Calls never end a block:* nothing leaves a function between two instructions (a `panic` aborts, `?` is an ordinary branch). Running drops while a `panic` unwinds, or catchable errors, would need calls that end a block with an unwind successor (LLVM's `invoke`) and cleanup blocks the verifier follows on every exit.
  - *Slots live in the frame* (settled by D90 for async functions: a frame function's slots are all in its heap frame; the rest of this point is how it stood): a suspended coroutine must keep its slots between resumes. Stackless coroutines (C#'s and Python's state machines, Swift's async functions; the scheduler, an event loop or a task executor, doesn't matter here) need them in a heap frame: either a lowering that turns them into members of a heap object (today's instructions suffice, but the verifier and the allocator no longer see them as slots) or a new home for slots. Swift's split functions also need guaranteed tail calls, which `become` now provides (D87; the callee pops its arguments, [[MYLA-126]], so a jump to a function with more arguments reuses the frame too). Stackful coroutines (Go, Lua) need nothing from the IR, only stack switching in the runtime.
  - *One thread* (settled by D92): `retain` is a plain increment and `cow` trusts a count of 1; values crossing a task boundary are copied deeply (`deep`), and an actor's handle is counted atomically (`intr rc_inc_atomic`). What the atomics guarantee about memory order is unwritten: x86-64's are full barriers by nature, aarch64's are `ldaxr`/`stlxr` loops ([[MYLA-264]], [[MYLA-267]]).
  - *Lowered per target:* sizes, field offsets, element sizes and the cell layout `elem`, `append` and `pop` assume (length at 0, capacity at 8, elements from 16) are constants in the IR. A target with other sizes (32-bit wasm) means lowering again for it; a calling convention (Windows x64) is the backend's. Decided by D122: the lowering takes a target description ([[MYLA-254]]); put off for wasm32 by D126, which runs 32-bit addresses in today's 8-byte words ([[MYLA-260]]). The layout numbers themselves are still scattered over the lowering and the backends ([[MYLA-185]]).
  - *Monomorphic* (decision 3): `copy` has a constant size and `retain` and `drop` a static type. Code shared between a generic function's instances would need sizes and walks from runtime type descriptors.

  References would otherwise need little new in the instruction set (`&x` is `addr $x`; `var self` already is a mutable reference). What they would break is in the language and the lowering: [[MYLA-122]]'s borrowing relies on `let`s being deeply immutable, [[MYLA-123]] on aliasing only through a `var self` receiver, and a pointer into a list dangles when the list grows or is copied on write.

## Modules

| Module | Role |
| --- | --- |
| [[selfhost/ir.my]] | The data types (`IrFunc`, `Block`, `Inst`, `Operand`, `Kind`), the text printer (`render_func`) and the verifier |
| [[selfhost/lower.my]] | The checked AST of one function or lambda → `IrFunc` (`lower_function`, `lower_lambda`), reading the code generator |
| [[selfhost/ir_x86.my]] | `impl CodeGen`: `IrFunc` → assembly, with the frame layout, through the code generator's `emit`, pools and debug information |
| [[selfhost/inline.my]] | Calls to small functions, of any file, replaced by copies of their bodies (`inline_calls`), and blocks only one jump reaches joined to it (`merge_blocks`) |
| [[selfhost/vector_values.my]] | std.simd's vectors out of the memory a call or a statement put them into ([[MYLA-2281]]): `by_value` for a body to copy, `settled_vectors` for every function |
| [[selfhost/partmoves.my]] | A part of a value (a field, an enum's payload) read for the last time moved instead of copied (`part_moves`, [[MYLA-2070]]) |
| [[selfhost/hoist.my]] | A loop's copy-on-write checks of a list made once, before it (`hoist_cows`, [[MYLA-251]]; of a list behind `var self` too, [[MYLA-1919]], or that is `self`, [[MYLA-2305]]) |
| [[selfhost/loopchecks.my]] | A second version of a loop without its element checks, chosen before it (`loop_checks`, [[MYLA-1919]]) |
| [[selfhost/fieldloads.my]] | A list or string that a struct holds loaded once before a loop that reads it (`hoist_fields`, [[MYLA-1401]]) |
| [[selfhost/rechecks.my]] | An element's check left out where an earlier one makes it certain (`drop_rechecks`, [[MYLA-1401]]) |
| [[selfhost/ranges.my]] | A counter's `+ 1` that can't overflow (`i < x` held for an int32 `x`) retyped int64, so no backend re-extends it (`widen_counters`, [[MYLA-251]]) |
| [[selfhost/lowbits.my]] | A narrow sum re-extended where its value is read, not at each step (`drop_extensions`, [[MYLA-1401]]) |
| [[selfhost/ir_text.my]] | The text form read back (`ir_of`), and what a pass changed as text (`ir_changes`): only the passes' cases use it ([[MYLA-2592]], [[Development/Test-quality#a-pass-of-the-optimizer]]) |
| [[selfhost/vector_ops.my]], [[selfhost/vectors.my]], [[selfhost/vectors_x86.my]], [[selfhost/vectors_a64.my]] | std.simd ([[MYLA-2242]], [[MYLA-2243]]): the methods the compiler knows, their calls in the lowering, and SSE2's and NEON's instructions for them |
| [[selfhost/vectors_wasm.my]], [[selfhost/wasm_flow.my]] | simd128's instructions for them ([[MYLA-2244]]), and a wasm function's blocks as nested loops ([[MYLA-2295]], [[MYLA-2296]]) |
| [[selfhost/int_ops.my]] | std.int's methods that are an instruction ([[MYLA-2240]], [[#stdints-bit-operations]]) |
| [[selfhost/object_code.my]] | Trait objects ([[MYLA-2443]]): how one is made and called in the lowering, the method tables and their adapters ([[Architecture/Native-backend#trait-objects]]) |
| [[selfhost/runtime_x86.my]] | `impl CodeGen`: the runtime's x86-64 Linux assembly, the part not in `std.rt` ([[MYLA-162]], D108) |
| [[selfhost/ir_a64.my]], [[selfhost/runtime_a64.my]] | The aarch64 Linux backend and its runtime ([[MYLA-163]]) |
| [[selfhost/ir_wasm.my]], [[selfhost/runtime_wasm.my]] | The wasm32 backend and its runtime, and the module's text for clang ([[MYLA-158]], D125) |
| [[selfhost/ssa.my]] | Scalar slots promoted to values (D123's prototype, `--ssa`) |
| [[selfhost/ownership.my]] | `impl CodeGen`: the ownership instructions made plain before the translation (`expand_ownership`, [[MYLA-162]]) |

`impl CodeGen` blocks in other modules (allowed since an `impl` follows its type) give the IR code the code generator's state without a second copy of it. In `generate`, each function job goes through `lower_function`, the moves of last uses (`moves`, `part_moves`), inlining (`inline_small`, not for a frame function, nor under `-g` or `--no-inline`), the copy-on-write checks moved out of loops (`hoist_cows`, not for a frame function nor under `-g`), the loops' second versions without element checks (`loop_checks`, not there either nor under `--no-inline`), and in a function with a loop its structs' lists loaded before it (`hoist_fields`), its repeated element checks left out (`drop_rechecks`), the counting loops' steps that can't overflow done on 64 bits (`widen_counters`) and the extensions of narrow sums that nothing reads left out (`drop_extensions`; of the four only `widen_counters` under `-g`), the verifier and `emit_ir` (`gen_any_function`, `take_ir`), and each lambda job through `lower_lambda` (`gen_any_lambda`). Since [[MYLA-107]] there is no other path: a function the lowering can't take, or the verifier rejects, is an internal error, reported as an error of the program is (`give_up`: `internal error: …`, the program's file, line and statement, or the function's place where no statement is known) and nothing is built; a back end's own broken invariant still ends the compiler there, its text naming the function being compiled and its place (`CodeGen.internal`, [[MYLA-1240]]). `build/stage3 file.my lib --block-type T` makes a type one that can't be lowered, for the tests of it. During the migration such a function fell back to the old one-pass emission, which [[MYLA-107]] deleted.

## The IR

### Functions, blocks, values

A function has parameters, a result, slots, temporaries and basic blocks; block 0 is the entry. Every block ends in exactly one terminator.

- **Temporaries** `%tN` hold one scalar (8 bytes). Each has a kind. An address has the kind `ptr` (`Type.TPtr`, D121): the result of `addr`, `offset`, `elem`, `append`, `pop`, `frame`, `label`, an allocation, and a load of a frame's, an environment's or a box's address; arithmetic on one goes only through `offset` (the verifier rejects a `bin` touching one), and a comparison with 0 is a null check. Handles of the language's own types (a string, list, map, builder, actor) keep those types.
- **Slots** `$sN` are frame memory: a size, an alignment, a Myla type for drops and debug information, and whether the slot **owns** its value (a local, a staged value, an owning temporary such as a call's aggregate result). Locals that are scalars are slots too (8 bytes), so their address can be taken and the debugger finds them.
- **Parameters** are argument words: a slot's `word` is its index (after the hidden result pointer, when there is one); an aggregate argument is a pointer to the caller's storage. Where a word travels is the target's own calling convention, which its backend chooses (D130; a platform's C convention only at C boundaries): on x86-64 the first six in `%rdi`, `%rsi`, `%rdx`, `%rcx`, `%r8`, `%r9`, the rest at `16 + 8*(i - 6)(%rbp)`; on aarch64 x0 to x7; on wasm32 typed `i64` parameters. A lambda's environment is a hidden parameter outside the words (`ENV_WORD`): `%r10` on x86-64, x9 on aarch64, the last parameter on wasm32. A parameter that came in a register is stored into a frame cell on entry, or moved into its register (`emit_params`). `param i` reads it.

### Instructions

What [[MYLA-103]], [[MYLA-104]] and the first two parts of [[MYLA-105]] built is marked *now*; the rest is the plan for the next steps.

```text
%t = const i32 42             %t = const f64 0x400921fb54442d18
%t = str "text"               ; the address of a static str cell
%t = fn myla_name             ; the address of a code label
%t = param 0                  ; the argument word
%t = addr $s3 + 8             ; the address of a slot (plus an offset)
%t = load i64 [%p + 16]       store i64 [%p + 16], %v
copy 24 [%dst], [%src]        zero 24 [%dst]
%t = add i32 %a, %b           ; also sub mul and or xor shl shr; wraps to i32
%t = div i32 %a, %b @pos      ; rem too: traps on zero at the position
%t = neg i32 %a               %t = not bool %a
%t = cmp lt i32 %a, %b        ; eq ne lt le gt ge, signedness from the kind
%t = cast f64 -> i32 %a       ; saturating float → int, as today
%t = call myla_f(%a, %p)      ; a user function; aggregates by address
call myla_f sret %r (%a)      ; an aggregate result into the storage at %r
%t = callv %code, %env (%a)   ; a function value
%t = rt __alloc(%n)           ; a runtime routine, by the target's convention
%t = intr cas64(%p, %a, %b)   ; an intrinsic, done in place (MYLA-264)
retain T [%p]                 ; every heap pointer the T at %p owns
drop T [%p]                   ; release them (the per-type drop helpers)
cow T [%p]                    ; make the cell at %p unique before a write
loc 12 5                      ; the source position of what follows
bind x $s3                    ; debug information: x lives in $s3 from here
%t = calltable [%m + off](%a) ; the function a method table's word at %m + off names,
                              ; called with those words (D905); `sret %r` as for `call`
%t = frame                    ; a frame function's heap frame (D90)
deep T [%p]                   ; the heap values of the T at %p copied deeply,
                              ; the originals released (D92)
clone T [%p]                  ; a copy of a value others hold made a deep copy,
                              ; the original only read (MYLA-148)
```

*Now*: `const`, `str`, `load`/`store` of 8-byte slots, `addr` (a slot's address), `%t = %p + off`, `load`/`store` at `[%p + off]` (8 bytes, or as the width says: `load.1`, `store.2`, …, a narrower load zero- or sign-extended as its temporary's type says, D120), `%d = %a` (`mov`, a copy of a temporary: the copies leaving SSA form, D123), `copy size [%dst], [%src]`, `call … sret %r` (an aggregate result into the storage at `%r`), `rt name(%args)` (a call of a runtime routine, such as `__alloc`), `intr op(%args)` (an intrinsic, below), `retain T %v` (a cell) and `retain T [%p]` (every heap value of the T at `%p`), `drop T $slot` (an owner's end) and `drop T [%p]` (a member before it is overwritten), `init $slot` (an aggregate built member by member is complete; no code), `elem %cell[%i] stride` (an element's or byte's address, bounds-checked at a position, or `unchecked` where the lowering proved the index in range), `load8`, `cow T [%holder]` (the cell made unique, a clone stored back when shared), `append [%holder] %cell stride` (room for one more element, the grown cell stored back), `pop %cell stride` (the last element's address, trapping when empty), `check %v kind` (trap when `%v` is 0: a missing map key), `sbappend`/`sbappendbyte`/`sbbuild` (the builder sequences), `global sym width` (a runtime variable such as `__io_errno_val`), `exit %code`, `moved $slot` (an owning slot's value was moved into a container; no code, for the verifier), `label sym` (a code address), `position @line:col` (the address of the record of a position in the function's file: the hidden last argument a call passes to a `#track_caller` function, which it passes on to another one and its `panic`s report, [[MYLA-435]]), `call [%fv](%args)` and `call [%fv](%args) sret %r` (through a function value: its environment the word after the result's address), the integer and float operations (`%t = + int32 %a, %b`, with the result type after `->` when it differs, and `@line:col` on a division), `cmp`, the unary operators, `cast`, `call` with scalar arguments, `print ty %a` (a scalar, as `print` writes it), `loc`, `bind`, and `scope open`/`scope close` (the lexical scopes of debug information, which `emit_ir` turns into the same DWARF blocks as the old path).

Terminators (*now*: `jmp`, `br`, `ret`, `become`, `suspend`, `trap`, `panic`):

```text
jmp L3
br %c, L4, L5
ret                           ret %t
become                        ; the call before it runs in place of the function (D87)
suspend L6                    ; a frame function records L6 as where it resumes and leaves:
                              ; the call before it, if any, runs in place of it, else back
                              ; to the executor (D90)
trap index @pos               ; the runtime error at a position (never returns)
panic %msg @pos               ; `panic`, `unreachable`, a failed `assert` (never returns)
panic %msg at %pos            ; the same at the position record %pos points at: a
                              ; `#track_caller` function's caller's (MYLA-435)
unreachable
```

`T` is a Myla type (`[str]`, `Option<Point>`); the backend turns `retain`/`drop`/`cow` into the code generator's walks and helper calls (`owned_walk`, `__drop_list_T`, `__clone_list_T`, `__clone_box_T` of a recursive enum's box); an enum's walk, or that of a struct or tuple with several owning members, is a helper of its own (`__walkd_T`, `__walkr_T`, [[MYLA-108]]). Positions (`@pos`) are the 16-byte records of runtime errors ([[Architecture/Native-backend#runtime-error-positions]]), shared with the old path.

### What each instruction means

The contract each backend implements, the same on every target ([[MYLA-264]]). The interpreter is the reference. [[tests/burn/test_ir_contract.py]] runs one program over the edge cases below, its output written down, in the interpreter and natively on every target (`scripts/test-target.py`); the programs of [[tests/burn/test_aarch64.py]] and [[tests/burn/test_wasm.py]] compare each target with x86-64 on what the examples reach little.

- **Values.** A temporary is 8 bytes. An integer of width w (8, 16, 32 or 64 bits) is in canonical form: its w-bit value sign-extended (a signed type) or zero-extended (an unsigned one) to 64 bits. Every instruction giving an integer gives it in that form, and may assume its operands are in it. A `bool` is 0 or 1, a `char` a code point (unsigned, 32 bits). A `float64` is its IEEE 754 bits; a `float32` is its own 32 bits in the low half ([[MYLA-1020]]), and nothing reads the high half: a backend may leave anything there, so two words that hold the same `float32` are compared as floats, never as words. A constant's bits are those too. An address is a word.
- **Integer arithmetic** (`bin` on integers). `+`, `-` and `*` wrap at the width (two's complement); D175's overflow traps are not the instruction's but the lowering's, in a checked build: narrower than 64 bits, the operation in 64 bits and its result cast back and compared; at 64 bits the intrinsic `fits` of the operation before it ([[MYLA-430]]); then `check %ok overflow` (`__trap_overflow`), and `check %ok shift` (`__trap_shift`) before a shift whose count isn't below the width (none for a constant count below it, [[MYLA-551]]; a constant one outside is a type error), so every backend gets them as IR it already knows. `/` rounds toward zero and `%` takes the dividend's sign, so `a == (a / b) * b + a % b`. A zero divisor traps (`__trap_div`, `__trap_mod`) at the instruction's position. The minimum divided by -1 is the minimum and its `%` is 0: they wrap ([[MYLA-5]]), where x86-64's `idiv` would fault and wasm's `div_s` trap. `&`, `|` and `^` are bitwise. `<<` and `>>` take the count masked to `width - 1` (an `int8` shifted by 9 is shifted by 1); `>>` is arithmetic on a signed type, logical on an unsigned one; the result wraps.
- **Float arithmetic.** `+`, `-`, `*` and `/` are IEEE 754's, rounded to nearest, ties to even, in the operands' precision. The interpreter computes a `float32`'s in `float64` and rounds the result, which gives the same bits for these four and the square root (a double has more than twice a single's digits, and two to spare), subnormal results included. Nothing is fused and nothing is kept in a wider format between two operations. `%` is `fmod`: `a - n * b` for `n` the quotient truncated, exact, with `a`'s sign; a NaN for a zero `b`, an infinite `a` or a NaN operand; `a` for an infinite `b`. x86-64 does it with x87's `fprem`, the others call std.rt's `fmod`; a `float32`'s operands are widened for it and the result, itself a `float32`, narrowed. A NaN's sign and payload are not part of the contract: every NaN reads as the canonical one (D128).
- **Comparisons** (`cmp`). Integers by the left operand's signedness, a `char` unsigned. Floats as IEEE 754: any comparison with a NaN is false but `!=`; -0 equals +0.
- **Unary** (`un`). `-` on an integer wraps (the minimum's negation is the minimum); on a float it flips the sign bit (-0 from 0, a NaN's sign too). `~` is bitwise; `!` turns a `bool` over.
- **Casts.** Integer to integer: wrapped to the target's width, then extended as its signedness says. Integer to float: the nearest float of the target's width, ties to even, rounded once (D691, [[MYLA-2110]]): a 64-bit integer never goes to a `float32` by way of a `float64`, whose own rounding can land on the middle between two `float32`s (2^60 + 2^36 + 1 is 2^60 + 2^37, not 2^60). Each target has an instruction for it (`cvtsi2ssq`, `scvtf s, x`, `f32.convert_i64_s`), but x86-64 none for a `uint64` past 2^63: halved to odd, converted and doubled. The interpreter rounds to odd on the way to its `float64` (`int_to_float`). Float to integer: truncated toward zero and saturating (D59): a NaN gives 0, a value at or beyond the target's range its minimum or maximum. `float64` to `float32` rounds to nearest; `float32` to `float64` is exact. A `bool` or a `char` casts as the integer it holds.
- **Memory.** `load` and `store` of a width read and write that many bytes at the address, little-endian; a narrower load extends its bytes as the temporary's type says, a store writes the value's low bytes. A `float32` list element is 4 bytes, a field, payload or slot of one a word like any other scalar. The runtime's float routines (`__float_to_str`, std.hash's `hash`) take a `float64`: the lowering widens first (`widened`). No load or store is atomic or ordered but an intrinsic's.
- **Calls.** The arguments are words in order: an aggregate as its address (as its words, for a parameter passed by value), the address of an aggregate result's storage first (`sret`). A function value's environment travels outside the words (`ENV_WORD`). Where the words go is each target's convention ([[Architecture/Native-backend#calling-convention]]); the IR names no register.
- **`calltable [%t + off]`** ([[MYLA-2443]], D905) is a call of the function whose code address the word at `%t + off` holds, of a trait object's method table; everything else is `call`'s: the words, an aggregate result's address first, the result, what the callee may write and keep. No environment goes with it. The table is read before the call. `become` and `suspend` take one as they take any call; a `become`'s goes to a second entry, whose first word is the address of the value all the same ([[Architecture/Native-backend#trait-objects]]).
- **`rt name`** calls a runtime routine, one of the backend's runtime file or a generated per-type walk, by the target's convention.
- **`intr op`** is an intrinsic, done in place. Each is defined by its comment on `Intrinsic` in [[selfhost/ir.my]]; the verifier checks its arguments' count and that a result is written only by one that gives a value.

| Intrinsic | Arguments → result | Ordering |
|---|---|---|
| `sqrt` | a float64 → its square root, correctly rounded | none |
| `f64_round` | a float64 → the nearest int64, ties to even | none |
| `f64_bits`, `f64_from_bits` | the 64 bits, unchanged | none |
| `rotl bits` | (x, n) → the low 32 or 64 bits of x rotated left by n modulo `bits`, as an unsigned number ([[#stdints-bit-operations]]) | none |
| `swap_bytes bits` | x → the bytes of its low 32 or 64 bits in the opposite order, as an unsigned number; not for wasm32 | none |
| `select` | (cond, a, b) → a where the bool cond is 1, else b: a number or a char, its word as it is ([[#stdints-bit-operations]]) | none |
| `leading_zeros bits`, `trailing_zeros bits` | x → the zeros at either end of its low 32 or 64 bits, `bits` for 0 | none |
| `count_ones` | x → how many of its 64 bits are set; not for x86-64 | none |
| `mul_high int64`, `mul_high uint64` | (a, b) of the type → the high 64 bits of their product; not for wasm32 | none |
| `bsr64` | x other than 0 → the place of its highest set bit | none |
| `cas64` | (p, old, new) → whether the word at p held old, now new | full barrier |
| `xchg64` | (p, v) → the word at p before, now v | full barrier |
| `fetch_add64` | (p, n) → the word at p before, now plus n | full barrier |
| `load_acq64` | p → the word at p | acquire |
| `store_rel64` | (p, v), no result | release |
| `pause` | a hint in a spin loop, no result | none |
| `rc_inc`, `rc_dec` | a cell → its count (at -8) up or down by one; `rc_dec`: whether it reached 0 | none (one thread's cells) |
| `rc_inc_atomic`, `rc_dec_atomic` | as `rc_inc` and `rc_dec`, in one atomic step | full barrier |
| `unique clone` | a holder → the cell it points at, replaced by `clone`'s copy when shared | none |
| `rt_addr sym` | → the address of this worker's copy of the runtime variable | none |
| `rt_waddr sym` | a worker → the address of that worker's copy | none |
| `run_frame` | a frame → its resume function called with it, no result | none |
| `call_code` | (code, arg) → the function at the code address called with the word, its result | none |
| `fits op int64`, `fits op uint64` | (a, b) of the type → whether `a op b` (`+`, `-`, `*`) fits it, a bool; the wrapped result is the `bin` beside it ([[MYLA-430]]) | none |
| `vec op lanes`, `vec op lanes n` | vectors, and a number for `splat` or a count → what std.simd's method `op` of the type `lanes` gives ([[#vectors]]) | none |

`fits` is a checked build's 64-bit `+`, `-` and `*` (D175): the lowering emits `%ok = intr fits * int64(%a, %b)`, `check %ok overflow` and then `%d = * int64 %a, %b`, so the operation reads its operands last and its result can take an operand's register. x86-64 does the three as one: the operation, in place where the plain one would be (`emit_checked_op`), and `jo` (`jc` for an unsigned `+` or `-`; `mulq`, whose high half sets the flag, for an unsigned `*`) to the trap call, out of line after the function's `ret` ([[MYLA-551]]); a `fits` on its own is the operation again in %rax and `setno`. aarch64 does the three as one too: the flags of `adds` and `subs` (`b.vs`, or on C for unsigned) or `smulh`'s high half compared with the low half's sign (`umulh`'s with 0, `b.ne`), a branch to the trap out of line ([[MYLA-551]]). wasm32 has no flags: a signed sum is below `a` exactly when `b` is negative, unless it wrapped; an unsigned one wrapped when it is below `a`; a product of operands in the 32-bit range fits (the usual case, no division), any other when dividing it by `b` gives `a` back (0 and -1 apart). A checked 64-bit `*` divided by the operand in std.rt before ([[MYLA-395]]; `mul_overflows_i64`, a call, which kept the caller-saved registers from the loop around it).

A *full barrier* lets no load or store move across it either way; an *acquire* load lets nothing after it move before it, a *release* store nothing before it move after it ([[Architecture/Native-backend#memory-ordering]] says which protocol needs which). wasm32 has one worker (D125 (4)), so its atomics are plain loads and stores.
- **Traps** end the program with the runtime error at the position ([[Architecture/Native-backend#runtime-error-positions]]): `trap`, `check`, an `elem` out of bounds (one not `unchecked`), a `pop` of an empty list, a zero divisor; `panic` with its message.

### Vectors

A vector of std.simd ([[MYLA-2241]], [[MYLA-2242]], D775, D780) is an ordinary struct, and each method has a body in Myla: that body is the contract. The checker, the interpreter, a program built with `gen_main --bodies` and every backend without instructions of its own know nothing more, but for one thing: **a vector is 16 bytes wherever it is stored, on every target**, its lanes side by side as a list's elements are (`struct_size`, `field_offset`). So the two ways meet at memory, and any method may take either.

Where `CodeGen.vectors` is on (x86-64, aarch64, wasm32), the lowering ([[selfhost/vectors.my]]) keeps a vector in one temporary, whose type is the struct's:

- **Values.** `load $s` and `store $s` of a slot of 16 bytes, `load.16` and `store.16` at any address, `mov`. A variable's address is taken by nothing that only reads it (an argument is a copy), so it can live in a register.
- **Operations.** `%d = intr vec add float32x4(%a, %b)`. `vector_op` ([[selfhost/vector_ops.my]]) says what each takes and gives, and the verifier holds it to that. A constant shift, `lane` or `splat_lane` has its number in the instruction (`vec shl uint16x8 8`); a shift by another count is `shl_by`, `shr_by`; `narrow_clear` is a `narrow` of lanes whose top bits are known to be 0, those of a `shr` (`cleared_narrows`). `lane` and `splat_lane` by no constant call their bodies.
- **No operation:** `width()` is a constant, and a `let` of it too, so that `q * lanes` is a multiple of the counter; `signed`, `floats`, `bytes`, `words` and the `bits` of integers are a `mov`; `float32x4_of(…)` is four stores and a load.
- **Loads and stores** check two `elem`s, the vector's last element and then its first, as the bodies do; the loop pass takes both out of a loop as one range. The index error stands at the call (`#track_caller`); in a function that passes its own caller's position on, the body is called instead.

**`float64x2` to 32 bits and back** ([[MYLA-2390]]). Two `float64x2` give an `int32x4` or a `float32x4`, as two vectors give one in `narrow`, and each half of these gives a `float64x2`. On x86-64 `cvttpd2dq` gives the smallest int32 for whatever doesn't fit, so before it a NaN is made 0 by a mask and one too large the largest by `minpd`: five instructions for each two lanes, the others one or two. wasm32 has `i32x4.trunc_sat_f64x2_s_zero` and its siblings, and a shuffle. Left out:

- *`float64x2` to and from 64-bit integers:* aarch64 has an instruction; SSE2 and wasm32 have none, and a sequence with the same bits for every number is longer than two `cvttsd2si`.
- *`uint32x4` to `float64x2`:* `signed()` first does it for numbers below 2^31, which samples are.
- *A product of 64-bit lanes* (the 16-bit Gaussian's columns): no instruction on x86-64 or aarch64; three products of 32 bits, two shifts and two sums.

**Calls** ([[MYLA-2281]]). A function takes a vector and gives one by address, as any struct; there is no calling convention for them. A small one is copied into its caller instead ([[selfhost/inline.my]]), its vectors as values:

- `may_inline` counts a vector as a scalar where the backend has vectors. Such a function, as a small method, has the small functions it calls copied into it first.
- `by_value` turns the body to copy: a parameter is a slot of 16 bytes holding the vector (`load.16` through its address becomes `load $s`), the result a slot without an argument word. The call's block loads each such argument from the address it was going to pass, and each `ret` stores the result at the address the call named. A vector whose address goes on to another call stays an address.
- `settled_vectors` then runs over every function with vectors, helpers or not (not over a frame function, nor under `-g`). A slot whose address is only used to load and store it whole is read and written as a variable. A slot written once is replaced, for the reads after it in that block, by the temporary written. A vector nothing reads goes, and a slot nothing reads has no bytes. So the memory between a caller and the copy disappears, and `test_simd`'s `Helpers` holds a loop with helpers to the instructions of one without.

A vector that is computed in the register of a `-`'s second operand costs x86-64 two moves, so `alloc_xmm` gives a result its first operand's register when that is free (`vec_pairs`).

**A further backend that gets vectors** turns `CodeGen.vectors` on for its target (`generate`) and translates: loads, stores and `mov` of 16 bytes; `Intrinsic.Vec`, `vec_shift`'s and the others' sequences being SSE2's own trouble (NEON and simd128 have most of `vector_op`'s table as one instruction); spills of 16 bytes (`temp_off` gives a vector two cells); and an addressing of a row in `Loop.place` that suits it. The allocator hands float registers to vectors already. `test_simd` is listed for every target and needs no change.

**On aarch64** ([[selfhost/vectors_a64.my]], [[MYLA-2243]]):

- A vector has a whole `v` register, named by its low half as a float's is (`d18`). A call keeps only the low halves of `d8` to `d15` (D677), so `alloc_xmm` gives a vector one of these only where it lives across no call; one that does is in the frame. `v2` and `v3` belong to the sequences in a function with vectors.
- Most operations are one instruction of three operands. Longer: `min` and `max` of floats (`fminnm` puts -0.0 before 0.0, and the bodies don't), `narrow`, `reversed`, a float's `sum` and `bits`, a shift by no constant. `to_int32x4` is `fcvtzs`, which already gives 0 for a NaN and the nearest for one too large; of `float64x2` it is two to 64 bits and `sqxtn`, `sqxtn2`, which hold them to 32.
- `joined_vecs` goes over a function first: the copies that a view of the same bits is go, a `splat_lane` that only a `mul` reads becomes the lane operand of that `mul` (`mul_lane`), and a narrowing of lanes shifted down by 8 or more takes every other byte (`narrow_halves`, `uzp1`). A sum with a shifted vector that nothing else reads is `add_shr` (`usra`, `ssra`), and the two halves of a rotation put together are `rotl`: `rev32` and its siblings for half a lane, else `shl` and `sri` ([[MYLA-2290]]). No lowering makes these four and no method has such a name.
- A row is read at `[base, q, lsl #4]`, the counter itself: no shift of it, but for loops of more than one vector a turn (`vector_step`). The operand has no room for a constant beside the counter, so a row read at `i + 4` starts there: `moved_base` makes its address before the loop, one for all accesses at that distance, a register each ([[MYLA-2290]]).
- Not done: `ldp` and `stp` of two vectors side by side. They take a constant but no counter, so each row needs its address in every turn again: a gain only from three vectors of a row a turn on (18 instructions for 20 in a dot product of four), and no loop of the library has these.

**On wasm32** ([[selfhost/vectors_wasm.my]], [[MYLA-2244]]): a vector is a local of type `v128`, a temporary's (`wasm_locals` shares those among themselves) or a variable's (`wasm_homes`), and the engine puts locals into registers; a sequence reads an operand's local again where x86-64 copies a register. The plain variables whose address nothing takes are locals too, and the blocks nested loops, in every function ([[MYLA-2296]], [[Architecture/Native-backend#wasm32-on-wasi]]). Most of `vector_op`'s table is one instruction. More than one:

- *`min` and `max` of floats:* `pmin(b, a)`, which is a where a < b, else b, then a `bitselect` for a `b` that is a NaN. `f32x4.min` won't do: it gives NaN for a NaN on either side.
- *`narrow` of unsigned lanes:* the instruction reads signed ones, so `min_u` first.
- *`bits` of floats:* a `bitselect` puts the one quiet NaN in. An operation may give a NaN of any payload and sign (wasm leaves both to the engine), and `bits` is the only method that shows them; `to_bits` of a lane does the same for a number (D128). `neg`, `abs`, `select` and the moves only pass bits on.
- *`sum`:* pairwise widening additions, then the four lanes one by one, floats neighbours first.

A name the compiler knows is std.simd's method only where std.simd declares it (`is_simds`): a program may have its own `abs` of `int32x4`.

`std.simd.native()`, false in its body, is a constant `true` where the instructions are, so what a program keeps for the interpreter goes with the branch not taken. std.platform.vectors ([[lib/std/platform/vectors.my]]), internal, has a load and a store at an address for modules that work on raw memory (`LOAD_BYTES`, `STORE_BYTES`): std.pixels' conversion for a window ([[MYLA-2246]]).

What the passes know of it: `is_arithmetic` (a loop with vectors is hoisted from and gets its unchecked version), `plain_scalar` (a vector owns nothing), and in [[selfhost/loopchecks.my]] a counter's step of 16 bytes or more, shifted once a turn for all rows (`vector_step`).

### std.int's bit operations

[[MYLA-2240]], D779, D780: the same idea for integers, in a file of its own ([[selfhost/int_ops.my]]), as an integer needs no type or place of its own. `has_instruction` says which methods of which width the target has an instruction for, `int_op` puts the intrinsic in the place of the call, and everything else calls the body in [[lib/std/int.my]]. `gen_main --bodies` calls the bodies of both, std.int's and std.simd's; `test_int_ops` holds the two ways together on each target.

| Method | x86-64 | aarch64 | wasm32 |
|---|---|---|---|
| `rotate_left`, `rotate_right` (32 and 64 bits) | `rol` | `ror` | `rotl` |
| `swap_bytes` (32 and 64 bits) | `bswap` | `rev` | the body |
| `mul_high` | `mul`, `imul` | `umulh`, `smulh` | the body |
| `leading_zeros`, `trailing_zeros` | `bsr`, `bsf` and a `cmov` for 0 | `clz`, after `rbit` for the trailing ones | `clz`, `ctz` |
| `count_ones` | the body: `popcnt` isn't on every x86-64 (D641) | `cnt` and `addv` | `popcnt` |
| `add_carry`, `sub_borrow` | the body | the body | the body |
| `select`, of floats and chars too | `cmov`; for floats `minsd`, `maxsd` or a mask | `csel`, `fcsel` | `select` |

- **`select`** ([[MYLA-2400]]) is a method of floats and chars too (std.float, std.char; `is_selectable`); the compiler makes none by itself (D874). A comparison that only it reads, with nothing but values read in place between the two (`select_by`), sets the flags for it. On x86-64 that is `cmp` and `cmov`, in the register that holds one of the two values where that is the result's; a chosen float is one `minsd` or `maxsd` where the two compared are the two chosen from (they give the second operand for a NaN and for equal ones, as the `if` does), else a mask (`cmpsd`, `andpd`, `andnpd`, `orpd`) in the %xmm registers, or a `cmov` where neither value is in one. On aarch64 it is `cmp` and `csel`, `fcmp` and `fcsel`; on wasm32 `i64.select`, which V8 makes a `cmov` or a branch as it sees fit.
- **Narrow numbers** (8 and 16 bits) are counted in 32: the sign's copies above them cleared, a bit set above them for `trailing_zeros`, the difference taken off for `leading_zeros`. Their rotations are the bodies.
- **The bodies are copied into their callers** as any small method's ([[MYLA-947]]), in a `--checked` build too. So `add_carry` is a few additions and comparisons in the caller; `adc` would need an instruction with two results, which no intrinsic has.
- **The interpreter** runs the bodies, but for the rotations, which it computes itself (`eval_rotate`), as it does the `wrapping_*` methods: hashes make many.

### Ownership in the IR

The lowering makes every rule of [[Architecture/Native-backend#heap-and-reference-counting]] an instruction: a binding copies and retains; parameters are borrowed; owning slots are dropped at scope exit, before `ret` and on loop exits; staged stores evaluate the value into an owning slot, then `cow` the container and move the value in; match bindings borrow from the match's copy of the scrutinee, retained when an arm may write the variable it came from. The **verifier** follows each owning slot along every path (holding nothing → holding a value → moved or dropped) and rejects a drop of a slot that holds no value, a read of one that holds no value (never stored, or dropped; a moved slot's bits are still read by whoever took them), an owned slot still live at `ret` or at a block's exit when the successor disagrees. It runs on every function the gates compile. `verify_scopes` checks beside it where slots are used (below, "Slots share cells by scope").

### Text form

`gen_main <file> <stdlib> --emit-ir` prints every IR function, for tests and debugging:

```myla
fun scale(x: int32, by: int32) -> int32 {
    if x > 100 {
        return x
    }
    return x * by
}
```

```text
fun myla_scale -> int32 {
  $0 x: int32 (argument 0)
  $1 by: int32 (argument 1)
L0:
  bind x $0
  bind by $1
  scope open
  loc 2 5
  %t0 = load $0
  %t1 = const int32 100
  %t2 = cmp > int32 %t0, %t1
  br %t2, L1, L2
L1:
  scope open
  loc 3 9
  %t3 = load $0
  ret %t3
L3:
  scope close
  jmp L2
L2:
  loc 5 5
  %t4 = load $0
  %t5 = load $1
  %t6 = * int32 %t4, %t5 @5:14
  ret %t6
L4:
  scope close
  ret
}
```

A parameter is a slot at its argument word, so it needs no copy. The code after a `return` lands in a block nothing jumps to (`L3`, `L4`), as the old path emits dead code there too; blocks are printed and emitted in the order lowering started them, the source order, which keeps the debug information's scopes nested.

## The backend

Before a function is translated, its ownership instructions (`retain`, `drop`, `cow`, `deep`, `clone`) become what a backend knows without knowing types (`expand_ownership`, [[MYLA-162]]): loads, a count bumped (`intr rc_inc`, `intr rc_inc_atomic` for an actor handle with tasks: `Intrinsic.RcInc`, `RcIncAtomic`), and calls of the per-type routines (`rt __drop_list_<E>`, `__walkd_<T>`, `__func_drop`, `__deepw_<T>`, …), which it requests. A value held as a member (`drop T [%p]`, a boxed value its pointer) and one held as its owner holds it (`retain T [%p]`, `drop T $s`) follow the rules the code generator's walks follow; a load through an address the `offset` just before made reads at that offset's base instead. `cow T [%h]` becomes `rt __cow:<the clone routine>`, which the backend emits inline (count above 1: the clone, stored back). The owners a block drops after a call that replaces the function (a tail call, [[MYLA-126]]) are first moved before it (`hoist_tail_drops`), where the translation used to emit them. The text form (`--emit-ir`) and the verifier still see the ownership instructions. Compiling the compiler takes 4% more instructions for it (a pass rewriting the blocks, and more temporaries for the register allocator), the code it makes is the same.

`emit_ir` lays out the frame (each slot its offset, each temporary an 8-byte slot of its own, as wasteful as the old path), then emits each block: a label per block, one short instruction sequence per IR instruction, and the old path's prologue and epilogue. The sequences for operations, casts, `print`, the unary operators, element addresses and the builder's range check and `build` (`emit_int_op`, `emit_cast`, `emit_unary`, `emit_print`, `emit_sb_range`, `emit_sb_build`) were split out of the old path's emitters while both existed, so wrapping, traps and float rounding couldn't drift between the paths; together with the retain, drop and copy-on-write walks and the runtime they are what remains of it. `loc` becomes `.loc` (with `-g`), `bind` and `scope` the DWARF variable and scope entries through the existing `dbg_*` methods.

### Coverage

During the migration `gen_main <file> <stdlib> --ir-stats` reported how many functions went through the IR and, for each other one, the first construct the lowering didn't cover yet:

| After | Examples | The compiler |
| --- | --- | --- |
| [[MYLA-103]] (scalars) | 50 of 227 | 13 of 1,004 |
| [[MYLA-104]] (plain aggregates, generic calls) | 94 of 227 | 18 of 1,021 |
| [[MYLA-105]], first part (strings, ownership, the verifier) | 122 of 227 | 64 of 1,072 |
| [[MYLA-105]], second part (lists) | 145 of 227 | 178 of 1,079 |
| [[MYLA-105]], third part (maps, builders, `format`, the other builtins) | 184 of 227 | 273 of 1,099 |
| [[MYLA-105]], fourth part (recursive enums) | 198 of 227 | 1,007 of 1,108 |
| [[MYLA-106]], first part (`?`, destructuring) | 207 of 227 | 1,084 of 1,111 |
| [[MYLA-106]], second part (function values) | 227 of 227 | 1,119 of 1,119 |

With function values every function of the compiler, the examples and the parity and stress programs went through the IR, and the compiler built through it emitted exactly the assembly the normal build did. Lambda bodies followed ([[MYLA-106]], third part: 1,124 functions of the compiler, 1,459 of the CLI, 949 of the language server), and `-g` builds. [[MYLA-107]] then made the IR the only path. Besides the functions, the code generator emits the partial-application and function-value thunks (fixed adapters, requested by the lowering as generic instances are), the environments' release functions, the per-type drop and clone helpers and the runtime.

`lowerable` decides from `CodeGen.ir_blocked`, the structs and enums whose declarations the lowering can't take (with function values lowered, only those using `Self`), worked out once before the first function (`blocked_types`, a fixed point); a type is lowerable when it names none of them, type arguments included. Walking each type's declarations on every call had made the IR thirty times slower on the compiler (61 s against 1.8 s).

### Optimisations

[[MYLA-108]], each measured on the compiler compiling itself (the table is on the task):

- **Walks out of line.** An enum's retain or release walk, or that of a struct or tuple with several owning members, is a helper (`__walkd_T`, `__walkr_T`) instead of a tag dispatch at every site.
- **Temporaries in `%rax`.** A temporary read by the next instruction is taken from `%rax`; its store is written only if something else reads it (`use_counts`).
- **Recomputed, not stored.** A temporary written once by a constant, a string's, symbol's or slot's address, or read from a variable that nothing writes before its reads (in its block), is recomputed where it is read (`remat_texts`; `def_counts` keeps those written in several blocks, like `&&` results).
- **Moves.** A new value (a call's result, a literal, a concatenation) bound for a place is moved out of its temporary instead of retained and then dropped (`take`, `holder`).
- **In place.** `let` and `return` offer their destination to the aggregate they evaluate: literals and direct calls build their value there (`into`, `placed`).
- **Reachable functions only.** The worklist starts at the entry point; each function queues what it calls, makes values of or applies partially.
- **Shared frame cells.** Temporaries living in one block share cells by a linear scan, next to `%rbp`; those living in several blocks keep their own.
- **Slots share cells by scope** ([[MYLA-183]]). `Slot.scope` is the scope a slot lives in, an index into the function's `scope_parent`: the one its variable is declared in (`declare_as`), or the one open when it was made (`scoped_slot`). Slots of scopes never open at once share cells. So a value a construct keeps while it lowers another expression goes into a slot of a scope that is open around that expression: a range loop opens a scope of its own for its variable and its end, around the scopes the end and the body open. (The variable used to live in the body's scope while the start was stored before the end was lowered, so the variables of an `if` or a `match` as the end wrote over the start, [[MYLA-2090]].) `verify_scopes` holds every function to it: a slot, or an address in it, is used only while its scope is open, or just before it opens, no other opening in between (a match arm's bindings, a list loop's element). It reads the function as the lowering made it, before inlining and the moves; the check and the scope cost a compile 0.2 % more instructions (`examples/regressions.my`, 298.6 M → 299.1 M). `verify_cells` ([[MYLA-2192]]) holds the finished function to it, after inlining and every pass, when the `scope` instructions say nothing any more: it follows the stores along every path and rejects a read of a slot that a slot of a scope never open at the same time was written after, whether or not the two share a cell on this target. It costs 0.1 % of that compile and 1.3 % of the self-compile (15.74 G instructions to 15.95 G with the check's own source), whose functions have more scopes.

[[MYLA-120]], instruction selection (the IR is unchanged):

- **Compare and branch.** An integer comparison whose only use is the branch ending its block is a `cmpq` and a conditional jump; a branch falls through to whichever successor comes next.
- **Operands where they are.** The second operand of `+ - * & | ^` and the comparisons is an immediate, the variable's slot a temporary was read from, or the temporary's cell, instead of being loaded into `%rcx`.
- **Addressing modes.** Loads and stores through a slot's address use the frame directly; an element's address is one `leaq` and folds into the load or store after it (its check and its registers: [[MYLA-2033]], below); 32-bit constants load with `movq`; integers wrap to their width in one instruction, and not at all after an operation whose result can't leave its operands' range (a remainder, an unsigned or constant-divisor quotient, `&`, `|`, `^`, `>>`) or a re-extension the next instruction overwrites ([[MYLA-251]]).
- **Unreachable blocks** get no code, only their debug scopes.

The compiler's binary got 11% smaller and runs 12% fewer instructions compiling itself ([[MYLA-120]] has the measurements).

[[MYLA-121]], register allocation:

- **Callee-saved registers.** Temporaries that would need a frame cell and scalar slots that only `load` and `store` touch (parameters included) live in `%rbx` and `%r12`–`%r15`: one live interval each over the reachable blocks in emission order (liveness across blocks by a backward dataflow, `live_spans`), handed out by a linear scan in which the value with fewer loop-weighted reads and writes gives way (`alloc_regs`). A function saves the registers it uses in the prologue, only when their values weigh enough (`REG_MIN_USE`), and not under `-g`.
- **Registers read directly.** Loads and stores through a pointer in a register, offsets, reference counts, tests and compare-and-branch use the register; stores take an immediate or a register as their source; a commutative operation or a comparison takes a second operand still in `%rax` first.

The compiler's binary got 7% smaller and compiles itself about 3–4% faster; the stress programs 2.6% faster overall, lists 25% ([[MYLA-121]] has the measurements).

[[MYLA-122]], borrowing: a `let` of a part of a fixed variable, and a `for` over one, take no reference (see "Lowering ownership" below); 1.4% fewer instructions compiling itself. Such a slot owns nothing, so a scalar one can live in a register too.

[[MYLA-125]]: a division by a constant other than 0 and −1 tests nothing (an unsigned power of two is a shift or a mask), a negative integer literal is a constant, and a value loaded for a register goes straight into it (the held-back move folds into the load); 2% fewer instructions compiling itself.

[[MYLA-126]], tail calls: a direct call whose result is returned at once, with no argument pointing into the frame, jumps (not under `-g`). Every function pops the argument words its caller pushed (`ret $8n`, `ret_popping`), so the callee's arguments go to the top of the caller's words and the return address right below them, whatever the two counts; the owners dropped after the call go before the jump when nothing it passes depends on them (`drops_after_free`). With owned parameters ([[MYLA-127]]) a recursion threading a list or string runs in constant stack. The adapter from the closure convention to a plain function and `__compose_call` jump too, and so do partial applications' thunks ([[MYLA-130]]).

[[MYLA-128]], guaranteed tail calls (D87): `become f(args)` lowers to the arguments, the drops of every owner and temporary, the call (`call`, `call … sret` with the function's own result address, or either through a function value) and the `become` terminator; the backend always emits that call as the jump above (`emit_tail_call`, `emit_frame_handover`), under `-g` too, through a function value with its code in `%rcx`. The checker records the parameters a `become` hands a heap value over to (`handovers`), which `find_kept_params` makes owned. What a parameter only borrows goes to a second entry of the function or function value where it is of the frame that ends ([[MYLA-2495]], [[Architecture/Native-backend#become-and-second-entries]]).

[[MYLA-130]]: a word a tail call passes on in the place it came in (a parameter passed in its own position, the result's address) stays there instead of being pushed and popped; `moves` also hands over a slot read (only read: `only_reads`) between the retain and the drop while the retained value isn't taken yet (its taker would share the value at one reference less and could change it in place), keeping plain scalars read out of it out of the family, so a `become` passing on a list it also indexes no longer retains and releases it; and a partial application's thunk jumps to its function. A recursion over a list through `become` runs 6% fewer instructions; compiling itself costs 0.02% more (the longer scan) and its code is 1.6 kB smaller.

[[MYLA-133]], hot spots of the self-compile: `__str_eq` compares eight bytes at a time; `__map_hash` multiplies a value key by 2^64/φ instead of eight FNV-1a rounds, and mixes a string in eight bytes at a time; the lexer keeps the list `chars` decodes instead of copying it, and appends an ASCII lexeme's bytes without a string per character; `==` on an enum without payloads whose `eq` is derived compares the tags inline (`tag_only_eq`) instead of calling the routine. Together 9.2% fewer instructions, but only 1–2% less wall time: the self-compile is bound by memory traffic (65% of its instructions read or write memory, mostly the generated code's frame cells), not by instructions. Copying list cells eight bytes at a time instead of `rep movsb` saved 3.5% of callgrind's count, which counts that instruction per byte, and no wall time, so it was left out.

[[MYLA-134]]: the allocator also hands out %r8-%r11, which need no save, to a value whose interval contains no position that calls something or uses them (`clobbers`): a compute-bound program runs 11% faster (the same instructions, the frame's loads and stores turned into register moves), and compiling itself executes 19% fewer frame loads and 40% fewer frame stores, with its time unchanged. %rsi and %rdi as well paid nothing.

[[MYLA-250]], arguments in registers (D119): calls load the first six words into their registers and push the rest, which the caller pops after the call (`pass_words`); there is no `ret $8n` any more. A tail call moves its stack words into the function's own, never more of them than it received (the checker's rule for `become`, `check_become_words`; an implicit tail call that would need more stays a call), puts a function value's environment in `%r10` and its code in `%r11`, and jumps; a tail call of the function itself re-homes the parameters and jumps to its entry block, a loop. The adapters for function values, by-value parameters and partial application jump in place when the target's stack words fit (`thunk_call`), else call. A parameter nothing reads isn't stored on entry. Floats still travel in general-purpose registers; `%xmm0`-`%xmm7` come with the FFI. Measured against the stack convention ([[Development/Benchmarks]]): the same time on the geometric mean of the twelve benchmarks (fib 10% faster, the rest within ±4%, the machine's spread); Ackermann 10% fewer instructions, closures 2% more, as a parameter left without a register is now stored on entry where it used to be read in place. Keeping such a parameter in the register it came in needs the allocator to know which instruction sequences use `%rcx`, `%rdx`, `%rsi` and `%rdi` as scratch. (It has known since [[MYLA-257]], and prefers that register since [[MYLA-2604]], but for `%rdx` and `%rcx`, which stay scratch; so does a variable that starts as a copy of a parameter.)

[[MYLA-254]], D123's prototype: `selfhost/ssa.my` promotes the scalar slots that own nothing and have no address taken (Braun et al.'s construction, join values only where paths disagree) and, behind `gen_main --ssa`, goes back to today's form for the backend: a join is a temporary each predecessor fills by one parallel copy (`mov`, a new instruction), a load's readers are renamed to its value, a store goes. With it forced on, every behavioural test passes and the bootstrap reaches its fixed point. Compiling the compiler it promotes 36% of the slots and removes 27,486 loads and 6,646 stores for 3,754 copies (3.7 memory accesses per copy, weighted by loop depth); today's backend turns that into 7.7% fewer instructions for closures but 1.6% more compiling the compiler, as promoted parameters have two homes, join values aren't coalesced and the allocator's weights were tuned for slots. On the way: a value live before its first position (a parameter) could take a register freed there (`written_at`).

[[MYLA-162]], the backend before the runtime moves to Myla: a value read last by a call may live in a caller-saved register the call's argument loads don't fill before reading it (`call_arg_index`); a variable living in a register has no cell, and a function with no cells, saved registers or stack arguments sets up no frame (`frameless`, not under -g); `x = x op y` for an integer `+`, `-`, `&`, `|`, `^` on a variable in a register is one instruction on it (`emit_in_place`). The benchmarks run 3.2% fewer instructions on the geometric mean (the sieve 10.4%).

[[MYLA-162]], for the executor's queues in `std.rt`: a function that is short (a screen on the declaration's lines and signature before lowering it, then at most 24 instructions and 8 blocks), calls nothing, takes and gives scalars and owns nothing is copied into its callers (`selfhost/inline.my`): the parameters it only reads are the arguments' temporaries, the others slots of the caller stored before the copy, each `ret` a move and a jump to the block holding what followed the call; its debug instructions go and its traps keep its own positions ("What is copied" below). The module is the file of each function's declaration (`CodeGen.module_of`, given `take_ir` the declaring node), not a part of its name: a method of a built-in type (`impl [int]`, `impl<T: Ord> [T]`, `impl str`) is named after its type (`__list.sort__4.i32`; [[MYLA-526]]). The blocks that only one `jmp` reaches are then joined to it, so the backend's patterns within a block see across the seams. Also: two constant operands fold in the lowering (wrapped as at run time; no division, no shift out of range); `__trap_oom()` ends its block (a `trap`), so nothing is live across it; a store's call-free value is evaluated before its address, which then folds into the store; `y = z << k`, `t = x + y` and a load or store through `t` are one `off(x,z,2^k)`; a value just loaded and compared once is the `cmp`'s memory operand; a value just computed in %rax and read once is an operand from there; `d = a op b` when `d`'s register holds `a` is done in place; a variable's register read into itself emits nothing; an atomic add whose old value is unused with a constant addend is one `lock add`; the pure inline primitives don't end a variable's rematerialized reads. On a task-heavy program (100k `async let`, actor calls and yields) with the queues in `std.rt`, these took the instructions from 125.4 M to 95.0 M (the assembly queues: 89.4 M); the benchmarks −0.86% on the geometric mean (ackermann −3.6%, closures −2.1%, quicksort −1.9%, binary trees −1.4%, none worse); the compiler compiling an older source of itself 1.67% fewer instructions.

**What is copied** ([[MYLA-162]], [[MYLA-947]], [[MYLA-2392]]), and what its errors say. A small function or method of any file goes into its callers. It isn't generic or async, its declaration has at most 16 lines, and its body at most 16 blocks and 32 instructions (a method's 48):

- A **function** takes and gives scalars and vectors and calls nothing.
- A **method** may also have its receiver and its result by address, and call other functions. The small functions it calls are copied into it first; its calls of methods stay calls.
- A **position is a line and column of the callee's file**, and a function's own file is what a back end names in a position record. So `Pos` has a third field, `file`: 0, as the lowering makes every position, is the function's own file, and a copy's positions get the callee's (`placed`), numbered as the modules are. `position_label` reads it. A position copied twice keeps its first file, and one that comes back to its own file is 0 again. An out-of-line trap, which one function has once per kind and position, is told apart by the file too.
- Under **`-g`** nothing is copied: a function stays one for the debugger, and a line table entry names the function's one file.
- Until [[MYLA-2392]] only a function of the caller's file, or a method that reported no position, was copied.

[[MYLA-2033]], element accesses and floats, on x86-64:

- **An element where its operands are** (`elem_at`). The list and the index are read in the registers they live in; only one that is in none is loaded, into `%rax` or `%rcx` (an index just computed stays in `%rax`, and the list goes to `%rcx`). A constant index is part of the offset. A stride that isn't 1, 2, 4 or 8 multiplies the index into the scratch register. The load or store after the `elem` that alone reads it takes that operand (`emit_elem_access`), a member's offset included.
- **The check** is `cmpq (list), index` and a `jae` (for a constant index `cmpq $k, (list)` and `jbe`) to a trap after the function's `ret`, as a checked build's overflow traps are ([[MYLA-551]]). The trap (`elem_trap`) loads the length, extends the index from its type and gives the position, for the same `__trap_lindex(pos, i, n)`. The registers it reads are those of the check, so each check has a trap of its own. The path that doesn't trap keeps `%rdx` free, which a store uses for a value that is in no register.
- **Floats by way of no general register.** The second operand of `addsd`, `subsd`, `mulsd`, `divsd` and `ucomisd` is the `%xmm` register it lives in or the memory it is in: the element just addressed, a constant of the pool, a frame cell (`float_operand`). A `float32` element is loaded by `movss` or is an operand itself, as a `float64` one is ([[MYLA-1020]]): `movl` into `%eax` where it goes by way of a general register, which `fold_load` turns into the `movss`. A cast to a float converts in the `%xmm` register it goes to (`emit_to_float`), written whole first so that it doesn't wait for its last value. The result is computed in the register it goes to: its temporary's, or the variable's when only a store into that reads it (`s += x` is one `addsd`). The operands of `+` and `*` swap where that saves a copy, so which of two NaNs comes out may change, which the contract leaves open (D128).
- **A load folds into the register it is for** even when its address reads `%rax` (`fold_load`): what is held back in `%rax` is read from its register afterwards.

```text
.L2: movq  16(%r10,%r9,8), %xmm3      s += a[i] * b[i], 19 instructions before
     cmpq  (%r11), %r9
     jae   .L6                        the trap, after the function
     mulsd 16(%r11,%r9,8), %xmm3
     addsd %xmm3, %xmm2
     addq  $1, %r9
     cmpq  %r8, %r9
     jl    .L2
```

The compiler compiling itself runs 4.4 % fewer instructions; the kernels are on [[Development/Benchmarks]].

[[MYLA-1919]], element checks before a loop ([[selfhost/loopchecks.my]]), for every target:

- **Two versions.** `for j in 0..m { out[to + j] += x * b[r + j] }` gets a copy without checks and code before the two that chooses: the copy runs when the first and the last turn's indexes are in bounds. Otherwise the loop runs as it was, so a trap keeps its message, its element and everything the loop did before it, and a loop that leaves before the bad element or guards it with an `if` doesn't trap.

```text
L4:  … br %more, P0, L12                 the loop's own test: at least one turn
P0:  %0 = cmp >= int64 %to, 0            br %0, P1, L10
P1:  %1 = cmp <= uint64 %to + %m, len    br %1, P2, L10       the same for r and b
Pn:  %o = elem %out[%to] 8 unchecked     where out[to + 0] is; %y for b
F:   … load [elem %o[%j]], load [elem %y[%j]], store …        the new loop
     br %more, F, L12
L10: the loop as it was
```

- **What is known** of an integer in the loop is a multiple of the counter plus values the loop doesn't change plus a constant (`Form`), followed through `+`, `-`, `*`, `<<`, casts and the variables a turn sets. `Expr` says how to compute what doesn't change before the loop: a variable, a member behind a parameter, a length, a row of a list of lists. The rest (an index read from a list, `i % 3`) keeps its check, in both versions.
- **Strides that are variables** ([[MYLA-2191]]). In `xs[src + p * across]` the counter's factor is a value the loop doesn't change (`Form.per`). Once `across` is tested to be 0 or more and an int32 (`Room.Pace`), the first and the last turn's index tell for all: they are products on 64 bits that can't have wrapped past each other. The unchecked loop has a 64-bit variable `__paced` beside the counter, `across` times it, set before the loop and stepped behind the counter's step; elements of the same stride share it, each with a base of its own, so `xs[…]` is `[base + paced * 8]`. A negative stride, or a 64-bit counter, keeps the checked loop.
- **Where the counter is** ([[MYLA-2190]]). A comparison of the counter in the loop narrows what it can be in the blocks that only one side of the branch leads to (`Guard`, `extent`): `xs[i]` in `while i < n && xs[i] != 0` is read where `i < n` held for the stepped `i`, `xs[i - 1]` behind `if i > 0` not in the first turn, `xs[i - a]` behind `if i >= a` from 0 on. A sum compared may have wrapped, so that it hasn't is tested before the loop too, where the types don't say it. What is known on the way into the loop is read from up to four blocks that follow each other (`way_in`), as a test of two parts enters by two.
- **Wrapping.** An int32 sum wraps, so a form is its value modulo 2^32, and the test computes on 64 bits: a number in `0..len` is below 2^31, so it is the wrapped one too. That holds for a length that is an int32 itself, which is tested first for each list (`test_length`, a compare with memory and a branch): a longer list's loop stays checked, where the wrapped index is negative and traps. A narrower index that may have wrapped keeps its check. A 64-bit counter must stay below 2^48 (tested before the loop, unless its end is a length).
- **Addresses.** The unchecked loop's elements are at a base computed before it plus the counter times the stride, constants in the offset. The index's arithmetic and the variables only it used go (`sweep`). x86-64 reads each element by one operand, aarch64 too where nothing is added (`[x7, x17, lsl #3]`, `a64_indexed`).
- **Checked builds.** The overflow check of such a sum (D175) goes the same way: its smallest and largest value are tested before the loop, unless an index in bounds implies them. So `myla run` gains as much.
- **Rows.** `g[y][x] = v` makes the row unique before the unchecked loop, after `y` is known to be an index; what was read from memory before that is read again.
- **Which loops.** Innermost ones that are entered at one place, count a variable up or down (by anything they don't change) to an end they don't change, compared with `<`, `<=`, `>` or `>=` where every turn passes, call nothing and have at most 160 instructions, as the code is there twice. Not: a loop that writes through an address it can't follow, async functions and `-g`.
- **A closed scope's variable** may have lost its cell to the loop's own ([[MYLA-183]]), so what the code before the loop knows of one is forgotten where its scope closes. `verify_cells` finds it when that is left out ([[MYLA-2192]]).
- **Tests.** `tests/burn/test_loop_checks.py`: hand-written loops, one for each thing that makes a test before the loop differ from one in it, and programs from seeds (`_loop_programs.py`), each interpreted, built and built with `--checked`.

A list behind `var self` is made unique once before a loop as a local one is: `hoist_cows` knows the place `self + 8` as it knows a slot, when nothing in the loop writes that place, keeps the list or uses the struct as a whole. `lib/nn` writes `self.data[i] += k` again.

[[MYLA-1401]], what else a loop needn't do every turn, for every target (in a function that has a loop, not under `-g`):

- **Narrow sums** ([[selfhost/lowbits.my]]). The low bits of `+`, `-`, `*`, `<<` and the bitwise operations depend on the low bits of the operands alone. Where all that reads a result is such an operation, a store or a cast of no more bits, or a `&` with a constant, the operation is retyped int64 and no back end extends it. A variable may hold such a word too (its slot becomes an int64), and the loads that need its value extend it: only where they weigh less than the extensions saved, by loop depth. So `s += xs[i]` extends `s` once, after the loop. The extension was a second cycle in the chain each step waits for: such a sum takes half the time. A checked build compares each sum with its extension and keeps it.
- **A struct's list** ([[selfhost/fieldloads.my]]). `b.xs[i]` loaded `b.xs` every turn. It is loaded before a loop that calls nothing and doesn't write that member, with the reasoning of `stays_unique` for a member behind a parameter; a local struct's likewise.
- **The list a loop writes** ([[selfhost/hoist.my]]). What loads the variable whose copy-on-write check went before the loop reads that check's result, not the frame.
- **Checks made before** ([[selfhost/rechecks.my]]). `let t = xs[i]; xs[i] = xs[j]; xs[j] = t` checks two indexes, not four; `if xs[i] > m { m = xs[i] }` one, not two. Temporaries that hold the same value have one number along a path of blocks, and a pair of list and index is checked once. The first check traps as before, at its position; the second can't fail. `pop` ends what is known; a call doesn't, as it can't shorten a list that a temporary holds.
- **x86-64's own**: a branch on a float `==` or `!=` is `ucomisd` and two jumps, `append` is 6 instructions instead of 10 where there is room.

Instructions a turn (callgrind; `qemu_count.py` for aarch64):

| Loop | x86-64 | aarch64 |
| --- | --- | --- |
| `for i in 0..xs.len() { s += xs[i] }` | 6 → 5 | 7 → 6 |
| `for x in xs { s += x }` | 6 → 5 | 8 → 7 |
| `while i < n { s += xs[i]; i += 1 }` | 6 → 5 | 6 → 5 |
| `m[i][j]` along a row / a column | 6 → 5 / 9 → 8 | 6 → 5 / 11 → 10 |
| `s += b.xs[i]`, `self.xs[i]` | 7 → 5 | 8 → 6 |
| `s += xs[i] * k`, `xs` captured by the lambda | 8 → 6 | 8 → 6 |
| `s += xs[at[i]]` | 9 → 8 | 12 → 11 |
| swap `xs[i]` and `xs[j]`, `i += 1`, `j -= 1` | 19 → 13 | 27 → 19 |
| `if x != 0.0 { n += 1 }` | 14 → 8 | 10 → 9 |

Fannkuch runs 12.8 % fewer instructions, the sieve 12.8 %, quicksort 11.0 %, n-body 5.8 %; the compiler compiling itself 0.9 % more, as the passes cost 1.7 % and it has few such loops. What is left is on [[MYLA-2510]].

Altogether the self-compile went from 3.80 s (the old path) to about 1.9 s, the binary from 2.39 to 1.39 MB, and the peak from 128 to 89 MB; with the lookup tables of [[MYLA-119]], the work above and fewer copies in the compiler's own code ([[MYLA-124]]) it takes about 0.8 s (median of alternating runs), its binary is 1.24 MB and its peak 92 MB. Callee-saved registers for the four most-used scalar locals were tried and didn't pay off; the register allocator over temporaries and locals of [[MYLA-121]] does. [[MYLA-122]] leaves out the retain/release pair of a copy of a fixed variable. The linear lookups that took most of the remaining time are gone ([[MYLA-119]]), and so are the biggest copies the compiler's own code made ([[MYLA-124]]).

### Lowering ownership

[[MYLA-105]] lowers strings, and aggregates holding them, with every rule of [[Architecture/Native-backend#heap-and-reference-counting]] as an instruction:

- **Owners.** A local owns its value: binding it copies and retains (`retain`). It is registered with its scope, whose end drops it (`drop $slot`), and `return`, `break` and `continue` drop the owners of the scopes they leave.
- **Temporaries.** An owned temporary (a call's result, a concatenation, an aggregate literal holding a string, a `match`'s value) lives in an owning slot registered with the statement, which drops it at its end. Where no statement end follows, it is dropped right after the value is known: a condition, a guard, an operand of `&&`/`||`, a range bound, an arm's expression. `return`, `break` and `continue` also drop the temporaries of the statements they leave.
- **Borrowing.** Parameters borrow unless they are owned (below), and match bindings borrow; nothing drops them. So does a `let` of a part (the whole, a field, a tuple's or a list's or map's element) of a *fixed* variable: a `let`, a parameter other than `var self`, a capture or a `for` loop's element. Nothing writes either while the `let` lives, and the variable, being in scope, outlives it, so its copy takes no reference and its slot owns nothing ([[MYLA-122]]). A `for` loop over a fixed variable likewise needs no reference of its own.
- **Assignments.** An assignment takes the new value (retains it, staged in a slot of its own for an aggregate) before it releases the old one (`drop $slot` for a local, `drop [%p]` for a member), which the new value may share (`p = p`, `o.a = o.a`).
- **Parameters passed by value** (D88, [[MYLA-131]]). A struct, tuple or enum parameter that a `become` hands one over to holds it in its argument words (an `inline` slot, as many words as the value has), owning what it holds and dropped as a local is. A caller copies the value's words into its argument words with references of their own (`value_words`: taken from an owned temporary, else retained); so do the adapter from the closure convention and partial applications' thunks (`push_value_words`), and an operator's `eq` or `cmp` call.
- **Owned parameters** (D86, [[MYLA-127]]). A parameter that is a string, list, map or builder, which the function keeps as a whole value and whose calls mostly pass it a new value, or which a `become` hands a value over to (D87), is owned: an owning slot that holds a value on entry (the verifier knows), registered with the function's scope, so every exit drops it unless it is moved on. A caller hands over an owned temporary (`take`) or retains; calls through function values keep borrowed parameters, and the adapters retain. `find_kept_params` decides, from one scan over every body (`scan_*`) before anything is lowered: what each body keeps, and what each call passes; a body of the standard library that nothing called (`Checker.unmarked_std`) is left out, as it may not have been read and what is built must not depend on which were ([[MYLA-552]]). Where a later argument may leave by `?`, `return`, `break` or `continue` (`left_after`), what is handed over stays the statement's until the last one is evaluated, so the way out releases it; the members of a literal, a partial application's environment and an actor's cell likewise ([[MYLA-2533]]).
- **Receivers a method takes over** ([[MYLA-1390]], D1037 proposed). A method that keeps its `self` (`var v = self`, `return self`, in a literal, in a lambda; or returns another such method's call on it, `return self.with(m)`: `CodeGen.takes_self`, from the same scan) has an entry beside the ordinary one, `<method>$$moved`, whose `self` is its own: a local that every exit drops or moves on. So a builder's first write to a list of `v` finds one holder and copies nothing. An aggregate comes by its address, as ever; the entry copies the value out of the caller's storage and takes its references over. The arguments come as they do to the ordinary entry.
  - **Who calls it** (`Lower.moves_self`): a call by name whose receiver is a new value (`text(s).font(f)`: the statement's temporary, `moved` once the arguments are evaluated, so an argument that leaves still releases it) or a variable's last use (`note_last_use`: `return v.with(1)`, `v = v.with(1)`, no argument naming `v`). The variable is passed where it is, retained right before the call and dropped as it always was; `part_moves` takes both out (`taker`) unless something else still reads the value, `return self.all(b)` with `b` borrowed from `self` say. A receiver that turns out to be held elsewhere (the payload of `make()?`) is passed as a copy with references of its own.
  - **Who doesn't know of it:** an operator's or a format hole's call of a method the lowering makes by itself, function values, partial applications, method tables, `become`, async functions (a frame owns its `self` already) and actors. They call the ordinary entry, whose code and rules are as they were. Only the entries that something calls are compiled.
  - **Who has none:** a method with a `become` in it, and one whose recursion ends in a call on its own `self` (`return self.down(n - 1)`, or by way of other methods: `leads_to`). An ordinary entry passes its caller's address on and jumps ([[MYLA-126]]); the owning one's `self` is in its frame, so each turn would keep a frame.
  - `var v = self` as the first statement, `self` named nowhere after it, makes the two one variable there (`self_renamed`; not under `-g`), so the value is copied once.
- **Moves** ([[MYLA-127]]). After lowering, `moves` hands an owning slot's reference over at its last use: in a block, a `retain` of the whole value the slot holds (loaded, or copied out of its address) followed by the slot's `drop`, with nothing reading the slot or anything taken from it in between (the retained value read once, by whoever takes it), loses the retain, and the drop becomes `moved`. A slot something that owns nothing holds a part of (a borrowing `let`, a loop's list, a match's borrowed copy: `borrowed_slots`) keeps its reference, as the borrower may still read the value. Returning a list or struct built in a local, or passing it on owned, no longer retains and drops it.
- **Moves of parts** ([[MYLA-2070]], [[selfhost/partmoves.my]]). `part_moves`, after `moves`, does the same for a part of a value and across blocks: the `retain` of a copy of a field, a tuple's element, an enum's payload or a whole value goes when every path from it drops the part before anything reads it. Three drops end a part's life:
  - its slot's (`let l = self.layers.pop()`, `self.image = l.parent`): `drop Layer $l` becomes a `drop [%p]` of each member left that owns something, then `moved $l`;
  - an assignment's to a place that holds the part, in a local or behind a `var self` parameter (`let src = self.image`, `self.image = l.parent`): the `drop [%p]` goes. A function must leave the caller's value whole, so a part of it that some path returns without assigning again keeps its `retain`;
  - its copy's own, when nothing changed that: the copy then only borrowed the part, and its drop becomes `moved`. So `match self.backend { X11(xw) => { var st = xw; …; self.backend = Backend.X11(st) }, Other(n) => {} }` takes no reference: the first arm moves the value out and back in, the second gives it back.

  What a temporary leads to is followed through the whole function (`Root`): an address in a slot, a word loaded from there, anything reached through one; a slot that owns nothing and holds a copy (a borrowing `let`, a match's binding) stands for what it copies. A use of any of it after the `retain` keeps the `retain`, and so does a call given the address of the value that holds the part (`self.first()` may read `self.image`), a turn of a loop that takes the part again, and two different values in one slot. Where paths with and without the part meet at a drop (the end of a match), the drop is first copied into the blocks that lead there (`sunk`, at most 12). Which variant an enum's payload belongs to, and so what else it holds, is read from the pattern's tests (`tags_at`). No instruction is new, so the backends and the verifier know nothing of it. In the compiler's own IR 1,109 of 10,072 `retain`s go, and a compile of `examples/regressions.my` runs 0.8 % fewer instructions, the pass's own 0.1 % included (296.2 M → 293.9 M, 2026-12-25). The interpreter has no such pass: its values share their lists as natively and it prints the same, but a write after `self.image = l.parent` still copies there.
- **Arguments.** Arguments are passed as they are, borrowed, or owned as above. A method that writes its receiver (`var self`) gets a staged copy of an argument read from the receiver's variable instead (`b.rename(b.name)`, `w.move(w.p)`: an aggregate or a value owning heap memory), as the interpreter passes copies ([[MYLA-123]], [[MYLA-129]]); its writes would change or release the argument's place otherwise. Any operand read from a variable that a later operand of the same expression may write gets one too (`Lower.operand`, `written_after`): an argument before a later one ([[MYLA-237]]), an operator's left operand, the base of an index or a slice, a format hole, a map literal's key, a function value read from a list ([[MYLA-543]], B2). A later operand may write the variable when it assigns it or calls a method on it that takes `var self`, or a builtin that changes it (`may_write_expr`, `CodeGen.method_may_write`; a method taking `self` doesn't, [[MYLA-542]]).
- **Staged values.** A value bound for a container or a member (`xs[i] = v`, `m[k] = v`, `push(xs, v)`, `o.f = v`) is taken first, as the interpreter does (MYLA-4), into an owning slot registered with the statement; the place, the index or the key evaluated after it may still leave the function (`m[f()?] = v`), and then the statement's drops release it. Once it is stored, `moved $slot` hands its references over and the slot leaves the statement's temporaries.
- **`?`.** On success the payload is borrowed from the operand. On failure, the tag and the failure's payload (not the whole operand, MYLA-80) are copied into the result's storage and retained; the temporaries and owners are then dropped as for `return`.
- **Function values.** A function value is 16 bytes, its code and its environment (a cell whose first word points at the record of its routines, `[drop, clone, deep]`, or null; [[MYLA-263]]), retained and released through the environment as on the old path. A lambda copies its captures into a new environment with references of their own (D48), and its body (`lower_lambda`) copies them out into slots of its own at entry, borrowed as parameters are; a partial application evaluates its receiver, filled arguments and called function value into one; `>>` puts both function values into one for the runtime's `__compose_call`; a named function becomes its thunk with a null environment. The value is the statement's until it is stored. A call through one evaluates the callee first, then the arguments.
- **Destructuring.** Each name of `let (a, (b, _)) = …` is a variable of its own, holding a retained copy of its element.
- **Lists.** A list literal is a new cell, its elements stored with their own references, owned by the statement. Reading an element borrows it from the list (bounds-checked, `elem`; see Bounds checks below). A write to an element (`xs[i] = v`, `xs[i].f = v`, at any depth) takes the value first, then makes every list on the path to the place unique (`cow`), as the old path's `mut_place_addr` does, then releases the old element. `push` takes the value, makes the list unique, grows it when full (`append`) and moves the value in; `pop` moves the last element out to the statement. A `for` loop over a list holds a reference of its own for the loop (dropped at its end, or by a `return` from the body; not for a fixed variable, see Borrowing) and borrows each element.
- **Maps.** A map literal is a new map owned by the statement, each key evaluated before its value. A read (`m[k]`, also inside `get`) borrows the value, trapping when the key is missing (`check … key`). `m[k] = v` takes the value first, makes the map unique, finds or makes the key's slot (std.rt's `map_put_slot`, which retains a string key), releases the value it held when the key was there, and moves the new one in; a write into a value (`m[k].f = v`, `push(m[k], x)`) makes the map unique and traps on a missing key, as the old path's `mut_map_value_addr`. `remove` makes the map unique, finds the key's slot and, when there is one, makes it a tombstone, counts it out and releases its key and value, all as IR since [[MYLA-163]]; its rank stays a gap, and the next insert that finds the table full compacts it ([[MYLA-310]]), as the removal itself does when the map had fewer keys than an eighth of its capacity (a call of std.rt's `map_shrink` or `map_shrink_h` on a cold path, [[MYLA-429]]) (the `mapremove` instruction, x86-64 assembly, is gone); `keys` makes a new list of the keys; a `for` loop over a map holds the map, as one over a list holds the list, and steps through its slots in the order of insertion (std.rt's `map_walk`), the variable borrowing each key from its slot, without that list ([[MYLA-496]]).
- **Bounds checks.** An `elem` is `unchecked` where the lowering knows the index is below the length ([[MYLA-251]]): a `for` loop's element (the loop holds the list and compares the index with its length each turn), and `xs[i]` or `xs[i] = v` where `i` is the variable of `for i in a..b` with `a` not negative (a constant that isn't, the variable of an enclosing range from such a start, or one of them plus 0 or 1) and `b` the length of the list or string `xs` names: `xs.len()` itself or a `let` holding it. The length must stay as it is while the loop runs: `xs` is a fixed variable or a part of one (see Borrowing), or a variable the function never resizes or replaces, by name (`resized_in_block`: assigned whole, the receiver of a method other than `len`, the first argument of `push`, `pop`, `remove` or `append`; writing an element doesn't count). Names resolve to slots, so a shadowing `let xs` inside the loop is another list and keeps its check; `len` must be the builtin.
- **Recursive enums.** A recursive enum's value is inline in a variable, a parameter, a result and a match's copy, but a member (a field, payload, tuple, list element, map key or map value; a key is looked up through a word pointing at the value, and `__mput_<K>` boxes a copy, D194) holds a pointer to a box, as on the old path. Reading such a member as an aggregate borrows the box's value (`unbox`, also in sub-patterns, which match against the box). Storing one makes a new box holding a retained copy (`box`, the old path's `box_value`); assigning it to a member releases the old box (`drop [%p]`), and `pop` copies the value out with references of its own before releasing the box. A `var self` method gets the address of the value itself: called on a member, its box's, made unique first (`cow`, whose copy is `__clone_box_<E>`; `value_place`), so another holder of the box doesn't see the change. Assigning `self` there releases the old value by its walk (`rt __walkd_<E>`) and copies the new one over it (`replace_value`, [[MYLA-2475]]).
- **Builders and `format`.** `StringBuilder()` is a new cell; `append` and `append_byte` make it unique first. `build`, `chars`, `format` (and so f-strings) and every rendered piece make new strings owned by the statement; unlike the old path, which releases each piece as soon as it is concatenated, the IR keeps them until the statement ends.
- **The I/O intrinsics.** Runtime helpers (`rt`) or runtime variables (`global`); a cell they return is a new reference (`__run_stderr` hands over the runtime's).
- **Matches.** A match copies its scrutinee; the copy owns references of its own (retained, dropped after the match or by an arm's early exit) only when an arm may write the variable the scrutinee came from (MYLA-2).
- **`if` values** ([[MYLA-2351]], `if_value`). The parser makes a `match` of them, but nothing is copied or matched:
  - Where the sides are the literals 1 and 0, or -1 and 0 of a signed type, or `true` and `false`, either way round, the value is the condition's own 0 or 1: a `mov` of it, turned over (`un !`) or negated. There is no branch, so a carry or a count costs the same whatever the processor would have foreseen, and the loop around it stays one block. `&&` and `||` in the condition still branch, as their right side may not run.
  - Any other `if` value branches on the condition (`branch`), as the statement does, not on a 0 or 1 made of it.
  - Two other sides are not chosen between without a branch (`cmov`, `csel`, `select`): it is faster where the condition is random and slower where it is foreseen ([[MYLA-2400]]).

The **verifier** (`verify` in [[selfhost/ir.my]]) follows every owning slot along the reachable paths. It rejects a store into a slot that still holds a value, a drop of one that holds none, a read of one that holds none (a `load` of the slot, or a `load`, `copy` or `retain` at its address: a dropped value, or a slot never stored into, is never read; a moved slot is still read by whoever took its value), a slot holding a value at `ret` or `become`, a `become` after anything but a call, and paths that join disagreeing on a slot. It treats `suspend L` as `jmp L`: a frame function's owning slots stay owned while it is suspended, since they live in its heap frame. A `copy`, `call … sret` or `init` into an owning slot stores into it. A function it rejects is a compiler error (`take_ir` panics with the reason `IR verifier: …`): there is no other path since [[MYLA-107]].

### Lowering aggregates

A value that owns no heap memory is *plain*: a scalar, or a struct, tuple or enum of plain values (not a recursive enum, whose members are boxed). [[MYLA-104]] lowers plain aggregates: the lowering keeps a temporary holding the aggregate's address, as the old path keeps it in `%rax`. A local is a slot of the aggregate's size; a parameter's slot is its argument word, which holds the caller's address (for `var self` too, so writes reach the caller); an aggregate result is written through the address the caller passes as the first word, which the function returns. Literals and constructors build their value in a slot of their own; fields and elements are `+ off` from their aggregate's address; a `match` copies its scrutinee into a slot and tests each arm's pattern against it, copying bindings out (one slot per name and arm, shared by the alternatives of `|`), and traps when no arm matches. The checker leaves assignment targets untyped, so the lowering derives a place's type from its slots, as the old path does from its bindings. A generic function's instance is named by the lowering and stamped out by the code generator once the caller is lowered (the lowering only reads the code generator).

## Steps

| Task | Step |
| --- | --- |
| [[MYLA-103]] | This page and D79; `ir.my` (types, printer); the `--ir`, `--ir-stats` and `--emit-ir` flags; lowering and emission of scalar functions (integers, floats, `bool`, `char`, locals, `if`/`while`/`for` over ranges, calls with scalar arguments and results, arithmetic traps) with the per-function fallback; the gates run the corpus with `--ir` |
| [[MYLA-104]] | Aggregates: structs, tuples, enums, `match` without heap values, aggregate parameters and results (sret), field and tuple access |
| [[MYLA-105]] | Heap values and ownership: strings, lists, maps, builders, `retain`/`drop`/`cow`, staged stores, drops at every exit; the verifier |
| [[MYLA-106]] | Closures and function values, partial application, `for` over lists and maps, `?`, the remaining builtins; `-g` through the IR (variables and scopes) |
| [[MYLA-107]] | Every function of the compiler through the IR; `--ir` the default; the old emission code deleted; the bootstrap's fixed point |
| [[MYLA-108]] | Optimisations, each measured on the compiler compiling itself: slot reuse, retain/drop pairs that cancel, scalars in registers, copy elision for results, dead functions |
| [[MYLA-120]] | Instruction selection: compare and branch, operands where they are, addressing modes, no code for unreachable blocks |
| [[MYLA-121]] | Register allocation: liveness across blocks, a linear scan over the callee-saved registers |
| [[MYLA-122]] | Borrowing: a `let` of a part of a fixed variable takes no reference |
| [[MYLA-2070]] | Moves of parts: a field, a payload or a place behind `var self` handed over at its last use |
| [[MYLA-2033]] | x86-64: elements and floats read where they are, bounds checks trap out of line |
| [[MYLA-1020]] | A `float32` temporary holds a single, on every target; computed by `addss`, `fadd s`, `f32.add` |
| [[MYLA-1919]] | Element and overflow checks made before a loop, in a second version of it |
| [[MYLA-109]] | The IR declared stable (D85); an LLVM backend on it is [[MYLA-62]], an IR interpreter waits until bugs call for one |
