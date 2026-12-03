---
id: MYLA-902
title: "The checker's walk of a chain takes 10 to 30 KB of stack a level (`infer_call`'s frame is 21 KB)"
type: improvement
status: backlog
priority: low
labels: [checker, wasm, round-7]
---
Found by [[MYLA-826]]. The checker walks an expression recursively, and each level of a chain is a cycle of five frames: `infer_node` → `infer` → `expect_value` → `expect_type` → `infer_binary` → `infer_node` for `a && b && …` (gdb's backtrace of `build/myla check` on 3,000 `&&`), with `infer_call` in it for a method call. Their frames on x86-64 (`build/stage3 selfhost/main.my lib`, 2026-11-18 at `3add216` with [[MYLA-826]]): `infer_node` 4,080 bytes, `infer_call` 21,440, `expect_value` 544, `infer` 192. So a level costs about 10 KB (120 MiB held 12,507 `&&`) and a method call about 30 KB (4,122 `.abs()`), and on wasm32 the 8 MiB shadow stack holds 273 method calls and V8's own stack (about 1 MB) 532 `&&`: the reason the tools built for wasm32 allow `MAX_CHAIN_WASM` (256) where the others allow D279's 2,048.

Not measured yet: whether most of `infer_node`'s and `infer_call`'s frames are the slots of arms the recursion never passes through (a frame holds the largest of the scopes never open at once, [[Architecture/Native-backend]]). If so, moving the big arms into functions of their own, or making the walk of a left-nested chain a loop, would make a level far cheaper on every target.

Reproduction: `python3 -c 'print("fun main() {\n    let x = -1\n    let t = x" + ".abs()" * 300 + "\n    print(t)\n}")' > t.my`, then with the tools built with `MAX_CHAIN` raised (`selfhost/parser.my`) for wasm32, `node tools/wasm/run.mjs myla.wasm check t.my`: `runtime error: stack overflow` from 273 calls on.

- [x] Measure which arms make `infer_node`'s and `infer_call`'s frames (`build/stage3 … --emit-ir`, the slots of each scope)
- [ ] A level of `&&`, of a method call and of `|>` costs a fraction of its stack now, on x86-64, aarch64 and wasm32 (the bisection of [[MYLA-826]]'s evidence)
- [ ] With room for 2,048 levels on wasm32 under V8's own stack, `MAX_CHAIN_WASM` goes (D279 holds on every host)

## Evidence (round 8, lane C)

- **Measured** (`build/stage3 selfhost/check_main.my lib --emit-ir`, the slots of `Checker.infer_call`): 659 slots, 24,416 bytes, of which 13,672 are `__result` slots (the result of each call of a function returning an aggregate: every `terr_at(…)`, `self.expect_value(…)?`), 3,840 `__enum` (each `Err(…)`, `Some(…)` built), 1,776 `__scrutinee`, 1,120 `__temp`; the program's named locals are 3,680. So not the big arms as such: the statements' temporaries were made with scope -1, the function's, and never shared a cell, while the locals of two scopes never open at once already did ([[Architecture/Native-backend]], `cell_positions`). `infer_node` and `infer_binary` the same (24 and 24 `Result` temporaries of 80 bytes).
- **Change** (`selfhost/lower.my`): `Lower.scoped_slot`, used for those temporaries (`__result` at its three sites, `build_slot`'s `__enum`/`__struct`/…, `__temp`, a match's `__scrutinee`): the slot lives in the scope open when it is made, which encloses its every use (a statement's temporaries are dropped at its end; a match's copy at the match's end), so the layout overlaps them across sibling scopes. No other file changes; every backend lays out frames through `cell_positions`.
- **Frames, x86-64 (stage 3), before → after:** `infer_call` 21,440 → 2,400 bytes, `infer_node` 4,080 → 752, `infer_binary` 4,832 → 1,440, `infer_method_call` 4,160 → 1,888, `expect_value` 544 → 432. A level of `&&` (the five-frame cycle) about 10 KB → 3.2 KB. aarch64: `infer_call` 3,344 bytes after. stage3.s 36,136,129 → 36,114,474 bytes.
- **Depth reached, `check_main` built with `MAX_CHAIN` raised to 20,000 (not committed), before → after:** natively `&&` 12,509 → at least 19,990 and `.abs()` 4,122 → at least 4,900 (both then stop at the raised parse limit, not the stack); wasm32 under Node `.abs()` 273 → 409, `|>` 316 → 507, `&&` 533 → 533.
- Tests: `test_compiler_parity` (290) on x86-64, and through `scripts/test-target.py` on wasm32-wasi and aarch64-linux (qemu), `test_defer`, `test_selfhost_codegen` pass; `scripts/bootstrap.sh` reaches its fixed point (the compiler built with the change builds itself).

## What is left

- wasm32 is now held by V8's own stack, not the 8 MiB shadow stack: `&&` didn't move (533), method calls and `|>` reach 409 and 507. V8's frames hold a function's wasm locals (`ir_wasm.my`: every temp a local, not shared), which this change doesn't touch; so box 2 holds for x86-64 and aarch64 and for wasm32's shadow stack, and `MAX_CHAIN_WASM` (256) stays: box 3 needs the wasm backend's locals shared or fewer (lane S's files this round), or the walk of a left-nested chain made a loop.

**Board audit, 2026-12-03:** moved from `in-progress` to `backlog`. Lane C built `Lower.scoped_slot`: `infer_call` 21,440 → 2,400 bytes, x86-64 and aarch64 done. What is left is wasm32 only (V8 locals, `MAX_CHAIN_WASM` stays), needing the wasm backend's locals shared. Nobody is on it. Could split: built part to review, the wasm remainder as its own task.
