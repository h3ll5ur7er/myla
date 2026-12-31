---
id: MYLA-910
title: "A subnormal float prints a farther candidate of its shortest digits than Python's repr"
type: bug
status: done
priority: low
labels: [runtime, numerics, round-7]
---
Found by [[MYLA-849]]'s differential test against Python's `repr`. A float prints in the fewest digits that read back (D155), and repr writes the nearest of those; `float_to_str` (`lib/std/rt.my`) writes the first of the rounded scaled value and its neighbours that reads back, and for some subnormals that rounded value is a unit off, though not near a tie:

```myla fragment
import std.float as float

fun main() {
    print(float.from_bits(769135236653079u64))  // 3.800032974362634e-309, repr 3.800032974362635e-309
    print(float.from_bits(198124887009477u64))  // 9.78867002575612e-310, repr 9.78867002575613e-310
}
```

Both texts read back as the float, so the output is a shortest round trip, but the first is 0.77 of a unit in the last digit from the float's exact value and repr's 0.23 (the second: 0.52 and 0.48). The same in the interpreter and natively, before and after [[MYLA-849]]. In [[MYLA-849]]'s corpora: 7 of 200,000 floats read from random decimals (about 12,000 of them subnormal), and none of 400,000 normal floats of random bits or of the 8,238 powers of two and their neighbours. Since [[MYLA-849]] `std.num.format_float` writes `print`'s digits, so it differs from repr there too (it rounded the exact decimal before, and gave these right, but 17 digits for 46 of the powers of two).

The scaled value comes from `fscale`'s double-double product, which for these is about 0.3 of a unit off: probably a step that loses the low part for a subnormal (scaled by 10^200 first, then by the rest); not confirmed.

Checked 2026-12-02 (round 8, lane M, on `e70eda2`): it still held, `print` of the two floats above gave `3.800032974362634e-309` and `9.78867002575612e-310`, interpreted and natively.

- [x] A test first: `test_subnormals_as_python_repr_in_both_runners` in [[tests/burn/test_float_print.py]], the two floats and 300 subnormals (150 of random bits, 150 read from random decimals) against repr, `print` and `num.format_float`, in both runners. It fails on this branch (`'3.800032974362634e-309 …' != '3.800032974362635e-309 …'`), and passes with [[MYLA-911]]'s change to `float_to_str` applied.
- [x] Rather than `decimal_digits` exact for subnormals, the digits are now found without scaling and reading back: [[MYLA-911]]'s Schubfach (`std.num.shortest_digits`) gives the nearest of the shortest exactly, for every float64. **Its last step, `float_to_str` in [[lib/std/rt.my]], is another lane's file in round 8: the coordinator applies the patch written on [[MYLA-911]].** With it: the two floats print repr's digits on x86-64 (interpreted and native), aarch64 (qemu) and wasm32 (node); of 500,000 random subnormals 10,312 print differently than before (all now repr's), of 1,000,000 floats of random bits 13 (all subnormal), of 389,440 floats read from random decimals 7 (all subnormal), no normal float.
- [x] A decision row, proposed for the owner (D334, accepted: [[Project/Decisions]]):

| # | Date | Decision | Reason |
| --- | --- | --- | --- |
| D334 | 2026-12-02 | **A float's shortest digits are the nearest of them** ([[MYLA-910]], [[MYLA-911]]; refining D155): of the decimals with the fewest significant digits that read back as a float64, `print` writes the one nearest its exact value, the one with an even last digit when two are as near, as Python's repr, Ryū and Schubfach do; a float32's stay the fewest that read back as it (D155's reading: as a float64, then rounded) | D155 said "the fewest digits", which two decimals can be for some subnormals; the old search wrote the first that read back (`3.800032974362634e-309`, 0.77 of a unit off, where repr writes `…635e-309`, 0.23). Schubfach gives the nearest by construction, without reading any back, so the digits are those of every other language's shortest printing |

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
