---
id: MYLA-950
title: "Native float32 arithmetic goes through float64 and back on every operation"
type: improvement
status: done
priority: medium
labels: [performance, native, numerics, images]
---
Found by [[MYLA-968]] and [[MYLA-959]]: each float32 operation is done in float64 and converted back (`cvtss2sd` / `cvtsd2ss` round trips), so float32 code is slower than the same in float64; std.draw's rasteriser went faster and more exact by accumulating in float64, and std.image's `to_f32` of 4096×4096 RGBA takes 1.4 s, a loop by hand as long. std.imgproc, std.vector32 and std.matrix32 compute in float32 (D201, D313).

- [x] A small benchmark first: a float32 and a float64 dot product and a 3×3 convolution, natively on x86-64 and aarch64 (aarch64: only correctness under qemu, no machine to time on)
- [x] `addss`/`mulss`/`subss`/`divss`/`sqrtss` (and aarch64's single-precision forms) for float32 operands, the result rounded once as IEEE single requires, bit-identical to the interpreter: moved to [[MYLA-1020]], which did it (all but `sqrtss`)
- [x] Measured again (after the first step)

## Evidence

Round 8, lane S (2026-12-02).

**Benchmark.** `benchmarks/float32_std.my` (new): a dot product and a 3×3 convolution over 4 M values, the same code in `float32` and in `float64`. Native x86-64, best of 5:

| | before | after | the same in `float64` |
| --- | ---: | ---: | ---: |
| dot product | 50.1–51.7 ms | 17.8 ms | 4.3 ms |
| 3×3 convolution | 226–384 ms | 60.1 ms | 22.2 ms |

**What the generated code showed.** The round trip through `float64` was not the main cost. A `float32` element was loaded by `cvtss2sd mem, %xmm0`. That instruction writes only the low half of %xmm0, so it waits for %xmm0's last value, and every float operation goes through %xmm0. In a loop the load therefore waited for the previous iteration's sum: about 40 cycles an element in the dot product. Narrowing for a store (`cvtsd2ss %xmmN, %xmm0`) and `cvtsi2sd` in an integer-to-float cast have the same false dependency.

**Done.** `emit_load` (`ir_x86.my`) loads with `movss`, a whole-register write, and widens in place. `emit_store` moves the value into %xmm0 and narrows it there. `emit_cast` (`codegen.my`) clears %xmm0 with `xorps` before `cvtsi2sd`. aarch64's `fcvt` and wasm32's conversions write whole registers, so neither has this problem. The output is unchanged. Test: `test_float_registers.test_a_float32_element_loads_into_a_whole_register` (no `cvtss2sd` from memory in a dot product's function; the interpreter and native code print the same). It failed before the change and passes after. `test_float_registers`, `test_float64`, `test_float_methods`, `test_float_print`, `test_float_keys` and `test_compiler_parity` pass.

**Left: box 2, now [[MYLA-1020]].** What remains of the gap to `float64` (4× in the dot product, 2.7× in the convolution) is the rounding pair `cvtsd2ss`/`cvtss2sd` after each operation, about 8 cycles on a sum's dependency chain. Removing it means a `float32` temporary holds a single's bits instead of the double it converts to. The IR's contract fixes that representation for all three backends, the lowering's constants, float keys' hashes, printing, derived `==`, struct fields and DWARF, so the change goes in one piece, not in the float paths of one backend. This lane did not do it in this round.

**Board audit, 2026-12-03:** moved from `in-progress` to `review`. Lane S's first step built (`movss` loads, `benchmarks/float32_std.my`: dot product 51 → 17.8 ms); its open box was moved explicitly to MYLA-1020. Remainder split: MYLA-1020.

Reviewed 2026-12-31 (D975): benchmarks/float32_std.my; float32 program gives the same digits both ways; test_float_registers 4/4; box 2 done by MYLA-1020 (movss, mulss, addss pinned).
