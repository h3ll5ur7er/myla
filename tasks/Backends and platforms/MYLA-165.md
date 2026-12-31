---
id: MYLA-165
title: "Target: Windows"
type: feature
status: done
priority: high
labels: [backend, platforms]
---
A target of [[MYLA-62]] after [[MYLA-162]]: Windows x64 through the x86-64 backend, with Windows' own C calling convention (the backend's business, [[Architecture/IR]]) and its system DLLs as the platform layer (D117 (2)); PE/COFF files and linking as [[MYLA-160]] settles.

- [x] The platform layer over the Windows API (memory, files and paths, processes, threads and waiting, thread-local state, console output in UTF-8)
- [x] `myla build --target x86_64-windows`; the parity, stress and concurrency programs pass on a Windows runner

## What the first two targets say about this one (2026-11-04, [[Project/Reflection-2026-11]])

- **The calling convention:** Win64 passes four arguments in registers, with 32 bytes of shadow space the caller reserves, and keeps `rsi`/`rdi` callee-saved. Myla's internal convention on x86-64 is System V's; whether Windows keeps it inside Myla code and uses Win64 only at the API boundary is [[MYLA-272]]'s decision. The checker's `become` limit (six words) is System V's count, not Win64's four ([[MYLA-266]]).
- **Objects:** PE/COFF, which the GAS/ELF text doesn't model ([[MYLA-269]]).
- **The poller:** IOCP in place of epoll (D124), through the platform interface in Myla's terms ([[MYLA-265]]).
- **Stack overflow:** guard pages and structured exception handling instead of SIGSEGV on an alternate stack.
- **Thread-local state:** the TEB (`gs:`) instead of `fs:`.
- **Processes:** `CreateProcess` with a command line, not fork/exec; executables found through `PATHEXT` ([[MYLA-190]]).
- **The driver:** it runs the assembler and linker through `/usr/bin/env`, which doesn't exist on Windows ([[MYLA-262]]).

- [x] [[MYLA-262]], [[MYLA-265]] and [[MYLA-269]] (or their parts this target needs) before the port

## The plan (accepted 2026-11-14, D209 to D216)

The owner took the eight recommendations of the Windows plan ([[Project/Follow-up-plan#windows-2026-11-14]]): the platform interface in Myla's terms first (D209), the port in steps with what isn't there yet `Unsupported` (D210), LLVM's assembler and linker (D211), system libraries only (D212), Wine and a Windows runner (D213), cross-built first and bootstrapped on Windows later (D214), UTF-8 in Myla with UTF-16 at the API (D215), and what Windows defines differently (D216). [[MYLA-269]]'s object model isn't needed first: clang reads GAS text for COFF too.

- [x] [[MYLA-700]] a target record, each target's tools named by it
- [x] [[MYLA-701]] the platform interface in Myla's terms
- [x] [[MYLA-702]] hello world as a static `.exe`, Wine in CI
- [x] [[MYLA-703]] memory, threads, thread-local state, stack overflow
- [x] [[MYLA-704]] files, directories and paths
- [x] [[MYLA-705]] child processes
- [x] [[MYLA-706]] the poller on IOCP, sockets over Winsock
- [x] [[MYLA-707]] the terminal and signals
- [x] [[MYLA-708]] a job on a Windows runner
- [x] [[MYLA-709]] bootstrapping on Windows (later)

## Evidence

**Board audit, 2026-12-03:** moved from `in-progress` to `review`. The ten steps MYLA-700..709 are done (MYLA-705 in review); `--target x86_64-windows`, the Windows runner and the bootstrap on Windows exist (D209..D216), std.window on Windows too (MYLA-1106). Its own checkboxes were never ticked. Windows leftovers are tasks of their own (MYLA-863, 886, 945, 946, 776, 777, 1040, 1140..1144). Tick the boxes; umbrella of the Windows leftovers.

Reviewed 2026-12-31 (D975): CI run 52621211890: Windows shards 5/5 green, bootstrap-windows and windows jobs green, test_windows 189 s natively; target in selfhost/target.my.
