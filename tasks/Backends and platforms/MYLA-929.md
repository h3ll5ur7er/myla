---
id: MYLA-929
title: "Programs built for aarch64 run about 5× slower than x86-64's on a comparable machine"
type: bug
status: done
priority: medium
labels: [aarch64, performance, codegen]
---
Found by [[MYLA-926]]'s first native runs on `ubuntu-24.04-arm` (2026-11-22, `7725ae0`, CI run 45011729950). The same work on GitHub's 4-vCPU runners of each architecture:

| Work | x86-64 (`ubuntu-24.04`) | aarch64 (`ubuntu-24.04-arm`) | Ratio |
|---|---|---|---|
| The bootstrap, stages 0–3 to the fixed point (the compiler compiling itself, one process) | 12 s (`scripts/bootstrap.sh build`) | 69 s (`just bootstrap`) | 5.7× |
| `test_std_modules` | about 109 s, the suites one at a time | 980 s, four suites at once | about 9× |
| `test_test_native` | about 163 s | 1,171 s | about 7× |
| `test_lsp` | about 46 s | 464 s | about 10× |

The suites' ratios include four suites sharing four cores on aarch64 (`scripts/test-target.py host`); the bootstrap's doesn't, and is the cleaner measure. The two runners' processors are of one class (cloud vCPUs), so a factor of five is the code, not the machine: the aarch64 back end ([[MYLA-163]]) allocates registers more simply than x86-64's, and [[MYLA-826]] measured its frames. Interpreted, `num`'s case `pow10_sig_is_exact` (15.8 s on x86-64) ran past its 60 s limit there; MYLA-926 made the case linear (10.3 s on x86-64).

- [x] Measure where the time goes: a profile (`perf record`) of the bootstrap's stage 2 on an aarch64 machine, against x86-64's (no aarch64 machine: instruction counts under qemu instead, below)
- [x] The largest causes fixed, or tasks for them ([[MYLA-1021]]; a first step done here)
- [ ] The bootstrap's ratio again, after (needs an aarch64 machine: CI's `ubuntu-24.04-arm`)

## Evidence

Round 8, lane S (2026-12-02). No aarch64 machine and no `perf` were at hand, so the counts are from qemu-aarch64 (exact, not times). The counting script runs `qemu-aarch64 -d in_asm,exec,nochain`: it adds up each translation block's size over its executions and attributes instructions by `llvm-objdump -d`. x86-64's counts are from callgrind. Same sources (`e70eda2` plus this lane), same arguments:

| Program | x86-64 | aarch64 before | aarch64 after | frame-cell loads/stores, before → after |
| --- | ---: | ---: | ---: | --- |
| `benchmarks/sieve` 200000 | 11.1 M | 37.8 M (3.4×) | 33.9 M (3.1×) | 62.5 % → 49.2 % of the instructions |
| `benchmarks/fannkuch` 8 | 29.4 M | 91.9 M (3.1×) | 81.6 M (2.8×) | 61.4 % → 48.2 % |
| `benchmarks/n_body` 20000 | 62.0 M | 148.3 M (2.4×) | 133.5 M (2.2×) | 60.2 % → 46.8 % |

**The cause.** It is one cause, and it is by design: the aarch64 backend gives every IR temporary a frame cell (`ir_a64.my`'s header: "on purpose simple in one respect: register allocation"). Each instruction loads its operands from the stack into x10–x15 and stores its result back. About 60 % of everything an aarch64 program executes is a load or store of a frame cell. Most of those loads read a value the previous instruction has just stored, so on real hardware every dependent operation also waits for store-to-load forwarding, about 4–5 cycles on Neoverse cores. That is how 2.4–3.4 times the instructions becomes the 5–10 times the time CI measured. On x86-64 the IR backend allocates registers on live intervals, which is why its code is not like this. Nothing else showed up: the runtime (`__copy_bytes`, the allocator) is a small share. Idle workers spin 4,096 `pause`s before they park (`exec_idle`, 4 M instructions in `sieve`'s run), which is the same on both machines.

**First step (done here).** `a64_forward`, a pass over each function's aarch64 text, turns a load of a frame cell that follows a store into it (only loads of other cells between) into a `mov`, or drops it when it loads the same register. When the stored temporary's only use is that load (`a64_once`: its one use is the next IR instruction after its definition), and no later line loads the cell before a store, the store goes too. Result: 10–11 % fewer instructions in all, a quarter to a third fewer frame-cell accesses, and the loads removed are exactly the ones that waited for forwarding. Tests: `a64_cell_access` and `a64_forward` have `#test` cases (forwarding, the same register, a label in between, a store kept because the cell is loaded again). Passed: `python3 -m unittest tests.burn.test_aarch64` (21 tests, among them `test_compiler`: the compiler built for aarch64 under qemu emits the same assembly as on x86-64, and the concurrency stress programs), `test-target.py aarch64-linux test_compiler_parity`, `test_slices` and `test_packed_lists`. The fix that reaches x86-64's counts is a register allocator for aarch64. x86-64's live-interval allocator (`ir_x86.my`) is the model, with x19–x28 callee-saved and x9–x15 caller-saved: [[MYLA-1021]].

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
