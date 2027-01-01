---
id: MYLA-368
title: "x86-64 code quality in hot loops: spills, inlined frames, value ifs"
type: improvement
status: done
priority: low
labels: [codegen, performance, x86-64]
---
Found while tuning `std.digest` ([[MYLA-328]]), whose MD5 runs at 287 MB/s against `md5sum`'s 690. None of these affects correctness:

1. With about 16 values live, x86-64 spills an expression's temporary instead of a long-lived local: the left operand of `(a << 7u32) | (a >> 25u32)` goes to a stack cell, then `or -0x10(%rbp)`. With few live values it stays in a register.
2. An inlined small function keeps its parameters and locals in stack slots: SHA-256's `compress` got a 5.7 KB frame that way, and ran about 25 % slower than the same statements written out. Functions of more than about 8 statements aren't inlined at all.
3. A value `if` (`if n < 10u32 { a } else { b }`) compiles to `setb`, a spill, a compare and a branch, rather than a `cmov` or a direct branch.

The lane's reproductions and generator are in its scratch folder; the first is 16 locals loaded from a list, then a loop over `a = a + m0 + … + m7; a = ((a << 7u32) | (a >> 25u32)) + m8 + … + m15`.

- [ ] Each measured on `std.digest`'s benchmarks and the `benchmarks/` suite before and after

## Comments

- 2026-11-08, wave 3 ([[MYLA-343]]): a signed division by the constant 2 is `cqto; idiv`, not a shift. `(lo + hi) / 2` in a binary search cost about a fifth of a B-tree lookup against `>> 1` (430 against 341 ms for 1M gets). Reproduction: `fun mid(a: int, b: int) -> int { return (a + b) / 2 }`, then `objdump -d`.

- 2026-11-09, [[MYLA-376]]: the native backend inlines neither methods nor functions of another module, so a std method in a hot path costs a call where the lane's private helper was inlined (`std.bitset`'s `ones`, `std.btree`'s leaf shift: 1M inserts 320 → 360 ms with `std.list`'s `insert`).

- 2026-12-02, round 8 lane S: the comment's division done. A signed division by a constant 2^k (1 to 62, an immediate) is `movq %rax, %rdx; sarq $63, %rdx; shrq $(64-k), %rdx; addq %rdx, %rax; sarq $k, %rax` (rounded toward zero), not `cqto; idiv` (`ir_x86.my`, the constant-divisor branch of `Bin`). Test: `test_selfhost_codegen.test_a_signed_division_by_a_power_of_two_shifts` (no `idiv` in `mid`, `q`, `n8`; negative, smallest and narrow values print as under `myla run`). It failed before the change and passes after. A binary search over 1M ints, 1M lookups with `(lo + hi) / 2`: 162–167 ms before, 114–116 ms after (native x86-64, best of 5). Items 1 to 3 (spills, inlined frames, value `if`s) are not touched; MYLA-947 now inlines small methods, which item 2's frames concern.

**Board audit, 2026-12-03:** moved from `in-progress` to `backlog`. Round 8 lane S built only the comment's division by 2^k (`test_a_signed_division_by_a_power_of_two_shifts`); the three numbered problems (spills, inlined frames in slots, value `if`) are untouched. Low priority performance work nobody is on. Cross-module inlining comment overlaps MYLA-947.

## Outcome

A value `if` is a compare and a branch now, D874 declines automatic conditional moves, inlined locals get registers and rotations are an instruction ([[MYLA-2240]]). Spills with 16 or more live values belong to [[MYLA-257]]. Closed at the owner's word, 2026-12-31 ([[Project/Decisions#d976]]).
