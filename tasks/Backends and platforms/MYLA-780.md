---
id: MYLA-780
title: "Windows' runner: std.process's own cases on Windows itself"
type: improvement
status: done
priority: low
labels: [platforms, windows, testing, ci]
---
Found by [[MYLA-727]]. std.process's 51 `#test` cases start the test tool (`<harness> --test-tool <step>…`, std.test's `tool_mode`) since MYLA-727, so they run for x86_64-windows: `myla test lib/std/process.my --target x86_64-windows` passes 51 of 51 under Wine, and `scripts/test-target.py x86_64-windows` runs them in `test_std_modules`. Wine isn't Windows (D213): its pipes, `TerminateProcess` and the console differ in places, and [[MYLA-708]]'s runner (`scripts/windows-runner.py`, CI's `windows` job) runs only its own cases on Windows itself, `process/std-process` among them, not std's.

- [x] `windows-runner.py build` builds std.process's harness (`myla build` of the harness `myla test --native` makes, or a `myla.exe test lib/std/process.my --native` case once the job has LLVM's tools), and `run` runs it on Windows, each case reported
- [x] Once [[MYLA-723]] gives an interpreted program the host's own modules, `myla.exe test lib/std/process.my` interpreted there too (under Wine it passes 49 of 51 before MYLA-723: the interpreter's `std.platform.TARGET` is Linux's, so `child_killed` and `pipeline_cut_short` expect Linux's statuses)

## Evidence

(lane N, round 8 wave 2, 2026-12-02)

- **Natively, on Windows itself**: since D296 CI's `burn-windows` job runs `test_std_modules.StdModuleCases.test_native` on `windows-latest`, every module's cases built for Windows and run there, std.process's among them: on `8b195805` (job 143305374251) only `font` failed (fixed since, `system_fonts`' separator), std.process passed. That is the first box's aim, reached through the burn suites rather than windows-runner's bundle.
- **Interpreted**: [[MYLA-723]] gives an interpreted program the host's modules. A `myla.exe` built for Windows (`build/myla build selfhost/main.my --target x86_64-windows`) under Wine 9.0: `myla.exe test lib/std/process.my --stdlib lib` 53/53; every module of `lib/std` with cases, each `myla.exe test lib/std/<m>.my`, none failing (240 s).
- So `test_std_modules.StdModuleCases.test_interpreted`, excused for x86_64-windows ("the interpreter's runs are the host's"), now runs on Windows itself: the excuse is in `_targets.WINE_ONLY` (under Wine the interpreter is Linux's, so it stays excused there). **Waits for the native runner**: the next `burn-windows` run shows it passing there.

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
