---
id: MYLA-185
title: Frame layout constants in one place, a typed table of runtime helpers, no __new suffix sniffing
type: improvement
status: todo
priority: medium
labels: [selfhost, cleanup, backend]
---
Found by the October 2026 review of the whole project ([[Project/Review-2026-10]]). Three things the review found in the self-hosted backend that will bite the next change to frames or the runtime:

- the frame layout lives in three places that must agree: `FRAME_*` in [[selfhost/lower.my]], `FRAME_HEADER` in [[selfhost/ir_x86.my]] and literal offsets (`24(%rax)`, `32(%rdx)`, `48(%rdi)`, `64(%rdi)`) throughout `emit_executor` in [[selfhost/codegen.my]];
- runtime calls are strings (`Rt(d, "__str_concat", …)`, runtime entry points called as user functions with `Call(-1, "__wait", …)`), and the async `__new` convention is detected by comparing the last five characters of a name (`codegen.my`, `take_ir`);
- the syscall numbers and flag constants in `emit_executor` and `__start_workers` (202, 128, 129, 855808, 147490) have no names.

- [ ] One shared frame-layout record; named constants; a flag on the call site instead of the suffix
- [ ] `codegen.my` split by role (runtime text, layout, DWARF, census), or at least its sections named for what they hold

Decided by D108 ([[MYLA-217]]): one frame-layout record shared by the code generator's parts and later the other backends (D117), and one visitor for the four AST walks that collect names, now; the runtime leaves `codegen.my` with [[MYLA-162]]; the Python backend is frozen (D101), so only the self-hosted side.

- [ ] One visitor for the name-collecting AST walks (D108)

## Where things stand (2026-11-04, [[Project/Reflection-2026-11]])

The locations above moved, and the problem grew with two more backends:
- `FRAME_HEADER`, `slots_at` and `frame_size` are in [[selfhost/ir_x86.my]], and [[selfhost/ir_a64.my]] and [[selfhost/ir_wasm.my]] import them from there; `FRAME_*` is still in [[selfhost/lower.my]].
- The executor is written three times: `emit_executor` in [[selfhost/runtime_x86.my]], `emit_executor_a64` in [[selfhost/runtime_a64.my]], `emit_executor_wasm` in [[selfhost/runtime_wasm.my]], each with its own literal offsets; the unnamed `147490` (the `mmap` flags of a worker's stack) is in both native runtimes.
- The list and map headers (`16 + i * stride`), 8-byte words and 16-byte function values (D49) are numbers in the code of all three backends.
- The `__new` suffix check is gone; `__new` is reached by name (`myla_<f>__new`) from the function-value code, which [[MYLA-263]] replaces with IR.

So the first item becomes a layout module beside [[selfhost/ir.my]], target-neutral and used by the lowering and every backend, taking the word and pointer size from the target description ([[MYLA-262]], D122). That is a step before the next target, so its priority goes up.

- [ ] A layout module: the frame header and slots, list, map and builder headers, function values, environments; named constants for the platform flags; every backend using it

## Round 8, wave 2, lane K (2026-12-02): not started, and why

Lane K took [[MYLA-181]] first (the one builtin table, D346 proposed) and stopped there. What this task asks lives mostly in files outside the lane: the frame header is `FRAME_HEADER` in [[selfhost/ir_x86.my]] (imported by `ir_a64.my` and `ir_wasm.my`) beside `FRAME_*` in [[selfhost/lower.my]], and the executors with their literal offsets and the unnamed `147490` are in [[selfhost/runtime_x86.my]] and [[selfhost/runtime_a64.my]] (checked at `7eb6e3fc`). A layout module used by the lowering and every backend needs a lane that owns those files.

Related, done by MYLA-181: the lowering's runtime functions are no longer one list mixing builtins and helpers. A builtin's std.rt function comes from the table (`is_rt_function_code` in [[selfhost/builtins.my]]), and the lowering's own helpers are named in one function, `is_rt_helper` in [[selfhost/lower.my]]. That function is where a typed table of runtime helpers would start ([[MYLA-264]], [[MYLA-1150]]).

**Board audit, 2026-12-03:** moved from `backlog` to `todo`. Nothing built: `FRAME_HEADER` still in `selfhost/ir_x86.my` l. 3610 beside `FRAME_*` in `lower.my`; `147490` literal in `runtime_x86.my` l. 1264 and `runtime_a64.my` l. 440. Scheduled in round 8 wave 2 (lane K) and not started only for file ownership; nothing blocks it now (the word size from MYLA-262 can come later). Overlaps MYLA-1150 on the "typed table of runtime helpers" (`is_rt_helper`); say which owns it.
