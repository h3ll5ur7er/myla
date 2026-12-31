# Known issues

Open bugs and gaps by component, each with a task that has its steps to reproduce; this page is the overview. A line goes when its task is `done`. The entries come from the reviews of 31 October ([[Project/Review-2026-10]]), 6 November ([[Project/Review-2026-11]]) and 9, 10, 12 and 17 November 2026 ([[Project/Review-2026-11-09]], [[Project/Review-2026-11-10]], [[Project/Review-2026-11-12]], [[Project/Review-2026-11-17]]), and from round 5's lanes. Round 7's packages ([[Project/Follow-up-plan]]) hold the smaller findings of the last review; the lines here are their main ones.

[TOC]

## Self-hosted compiler

- `#test` coverage of `selfhost/` is 61 percent (1,523 of 2,486 value-returning functions, 2026-11-18, `1f0ddd8`, `scripts/test_coverage.py`) against D109's 80, with no generator left ([[MYLA-184]]).
- The interpreter is about 500 times slower than native code (`fib(30)`: 3.7 s against 7 ms on `d5d80bc`, [[MYLA-317]]).
- `--checked` int64 arithmetic is twice as slow by time in hot loops on x86-64 (`s += i * 3 - (i >> 1)`: 0.22 s against 0.11 s plain, 0.25 s with the trap inline on the same machine, where the review measured 0.62 s against 0.12 s): each check is now a `jo` to its trap after the function's return, one not-taken branch per operation ([[MYLA-551]]).
- **Build, polymorphic recursion:** a finite program that wraps a type already 64 deep once more (`wrap([x])` of a 64-deep `x`) checks and runs, but `myla build` refuses it as 65 types deep ([[MYLA-624]]).
- **Loading:** a hello world's check costs 22.9 M instructions and its run 24.2 M (2026-12-31), since std.float is loaded only where a float method may be called (D258, [[MYLA-796]]); `tests/burn/test_check_cost.py` bounds both ([[MYLA-793]]).

## Backends and platforms

The targets are x86-64 and aarch64 Linux, wasm32 on WASI and x86-64 Windows; macOS is planned ([[MYLA-62]]).

- **Windows:** on the real runner `process/many-children` counted 393 of 400 children once (CI run 246 of `e153ee08`); the case now says what each child that failed gave, and CI's `windows` job gives its rate and the system's commit charge ([[MYLA-798]]).
- `gen_main` ignores a failed write of its output ([[MYLA-718]]); a function named with a letter outside ASCII doesn't assemble with clang ([[MYLA-775]]).


## Concurrency

- A non-reentrant actor method kind is still open ([[MYLA-274]]).
- An awaited `var self` method on a map's element in an actor's state (`await self.m[k].read(4)`) runs interpreted, and `myla build` stops with an internal error ([[MYLA-2539]]).

## Editor tooling

- The language server offers one quick fix, an `impl`'s missing methods, and none from a diagnostic's help; it has no inlay hints ([[MYLA-1266]]).

## Language

- Every field and method of a `pub` type is public, so no library type can protect an invariant ([[MYLA-433]]).

## Standard library

- **Numerics:** a few subnormal floats print a farther one of their shortest digits than Python's repr does, though both read back ([[MYLA-910]]).

## Documentation and repository

- Seventeen burn modules still ask the recorded Python answers about the 32 examples of the retirement, so the gates keyed by an example's text freeze it (`examples/floats.my`'s stale comments stay); token and AST expectation files would replace the recordings ([[MYLA-288]]).
- **Website:** the skip link leaves the page and `/quickstart` scrolls sideways on a phone ([[MYLA-630]]); the playground loses output printed before a stop, a wrong-shaped progress value breaks the learn area, 26 reference signatures drop their defaults ([[MYLA-799]]).
