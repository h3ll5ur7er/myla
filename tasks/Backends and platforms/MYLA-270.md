---
id: MYLA-270
title: "Benchmarks on wasm and on aarch64 hardware"
type: chore
status: in-progress
priority: medium
labels: [performance, platforms, benchmarks]
---
Found by [[Project/Reflection-2026-11]]. [[Development/Benchmarks]] measures x86-64 only ([[MYLA-242]]). A first look for the reflection, under Node against the x86-64 build: fib 1.9×, binary trees 2.7×, string building 2.4×, with wasm's simple dispatch loop. aarch64 has no meaningful number, as qemu's timing isn't hardware's, and its backend has no register allocation yet ([[MYLA-257]]).

- [x] `benchmarks/run.py` with a target: wasm under Node, aarch64 on hardware (a GitHub arm64 runner), against C built for the same target
- [x] A CI job for the times, started by hand: `.github/workflows/benchmarks.yml`
- [x] wasm32's first results on [[Development/Benchmarks#wasm32-under-node-beside-c-2026-12-31]]
- [ ] The times on hardware on [[Development/Benchmarks]], from the workflow's first run, its JSON files in `benchmarks/results/`

**Board audit, 2026-12-03:** moved from `backlog` to `todo`. Its blocker, aarch64 hardware, exists now: CI's native `ubuntu-24.04-arm` runner (MYLA-926), and MYLA-929 already measured aarch64's 5× there. `benchmarks/run.py` has no target option yet.

**2026-12-31.** The stackifier and the register allocator this was to be the baseline for are built ([[MYLA-2296]], [[MYLA-1021]]), so the results say where the two targets stand now. Built: `run.py --target wasm32-wasi`, with C by clang and Ubuntu's libc for WASI through the same runner; aarch64's processor named in the results; the workflow. No wasmtime: it isn't among Ubuntu's packages, and the browser's engine is Node's. `test_benchmarks.Run` holds every benchmark's wasm build to what the machine's own prints. What is left needs the workflow on master, where GitHub offers it to be started.
