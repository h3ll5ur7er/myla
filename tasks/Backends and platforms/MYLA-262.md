---
id: MYLA-262
title: "A target description and one backend interface"
type: improvement
status: backlog
priority: low
labels: [backend, platforms, architecture]
---
Found by [[Project/Reflection-2026-11]]. The target is chosen today by:
- two booleans on `CodeGen` (`a64`, `wasm`), with three-way if-chains in `generate`;
- target strings compared in `driver.my`, `gen_main.my`, `main.my` and `loader.my`;
- a default `"x86_64-linux"` hard-coded in `main.my`.

`codegen.my` (4,626 lines) is also still partly the x86-64 backend. It holds the x86 instruction sequences `ir_x86.my` uses (`emit_int_op`, `emit_cast`, `emit_copy`, `emit_sb_build`, …), the x86 walks (`owned_walk`), `trap`, `tv` (`%fs:`), `REG_WORDS`, `arg_reg` and `spilled_word`, and debug information written against `%rbp`.

- [ ] A `Target` record:
  - architecture, operating system, object format;
  - word and pointer size (D122's description);
  - argument registers, the environment's register;
  - the symbol prefix (`_` on Mach-O);
  - how thread state is reached;
  - its assembler and linker commands;
  - its platform module.

  One list of targets; one `match` choosing the emitter. The default target is the host's.

  The part the Windows port needs is [[MYLA-700]]'s (2026-11-14): `selfhost/target.my`'s record with the operating system, architecture, object format, file suffix, platform module and tools, one list (`targets()`), one parse (`parse_target`), the default the host's; the rest of this box (word size, registers, symbol prefix, thread state, one `match` choosing the emitter in place of `a64`/`wasm`) is still open.
- [ ] The x86-64 code out of `codegen.my` into `ir_x86.my` (or an `x86` module), so `codegen.my` is the target-neutral monomorphizer and pools; behaviour unchanged, the bootstrap's fixed point the proof
- [x] A missing tool (clang, ld.lld, wasm-ld) named in the error, not left to `/usr/bin/env`; [[Getting started]] listing each target's tools ([[MYLA-700]])
- [x] How a non-x86-64 host bootstraps (D101: cross-compiling, or a seed of its own): a seed of its own, D127, [[MYLA-276]]; the default target is the host's (`std.platform.TARGET`)

## What is left (2026-12-27)

The Windows port built the target record and named each target's tools ([[MYLA-700]]). Open are the two unticked steps above, neither of which blocks a target: hence low priority.
