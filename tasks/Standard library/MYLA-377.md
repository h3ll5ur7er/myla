---
id: MYLA-377
title: "std.num on std.bigint"
type: improvement
status: backlog
priority: low
labels: [stdlib, numbers]
---
Found by the `std.bigint` lane ([[MYLA-345]]). `std.num`'s exact float conversions have big-integer internals of their own, `[uint64]` lists holding 32-bit values. They map almost one to one onto `std.bigint`'s magnitude functions:

| `std.num` | `std.bigint` |
| --- | --- |
| `big_mul_add` | `mag_mul_small` |
| `big_shl`, `big_shr`, `big_cmp`, `big_sub` | `mag_shl`, `mag_shr`, `mag_cmp`, `mag_sub` |
| `big_divmod` (bit by bit, slow) | `mag_divmod` |

Also `big_divmod_small` and `big_to_decimal` (`mag_divmod_small`, `mag_text`), and `big_mul_pow5`/`big_mul_pow10` (a multiply by `pow`).

What it takes:

- [ ] Break the import cycle: `std.fmt` imports `std.num`, and `std.bigint` imports `std.fmt` for its `Format`
- [ ] A magnitude API of `std.bigint` that `std.num` can use (with a bit test), or `BigInt` values
- [ ] The compiler imports `std.num` (`f64_literal_bits`), so a seed (D156); and about 1,400 more lines checked for every program importing `std.num` or `std.fmt`: measure the check time ([[MYLA-359]])

**Checked 2026-12-02 (round 8, lane M, on `8f650a1`): it still doesn't fit; the verdict is to leave it.**

- The cycle is still there (`std.num` ← `std.fmt` ← `std.bigint`, which imports std.fmt for `parse_spec` and `spec_need`), but it no longer blocks: two modules importing each other check and run (`from .b import g` / `from .a import f`, `myla run` prints the result).
- What std.num would gain is small since [[MYLA-843]] and [[MYLA-849]]: its big integers are 272 lines in 17 functions (`big_*`), used only where Eisel–Lemire can't decide a literal's rounding (`big_literal_bits`), by `format_fixed`'s exact decimal (`exact_decimal`: `big_to_decimal`, `big_mul_pow5`) and by the test of the table of powers of ten; the slow `big_divmod` runs in `big_literal_bits` alone, near a halfway point.
- What it would cost, measured with callgrind on `build/myla` (2026-12-02): `myla check` of a program importing std.num 29.8 M instructions, with std.bigint imported beside it 68.1 M (+38 M, +129 %); `myla build` 354.5 M against 383.0 M (+28 M, +8 %), and a program importing nothing builds at 350.7 M, so std.num is already loaded for every build (std.rt imports it): on std.bigint, **every native build** would pay the 28 M, and every check of a program that imports std.num or std.fmt the 38 M. And the compiler imports std.num (`f64_literal_bits`), so std.bigint would join the modules the seed compiles (D207).

- [x] Break the import cycle: not needed any more (above)
- [ ] A magnitude API of `std.bigint` that `std.num` can use: not done, not worth it at these costs; worth again if std.bigint's declarations become cheap to load (a module's unused parts not checked, [[MYLA-359]]) or std.num's big integers start to matter for speed
- [x] The check time measured (above)

Reviewed 2026-12-31 (D975), back to the backlog: Nothing built: num.my:18-1354 still has its own big_* functions; the task's verdict of 2026-12-02 is to leave it (+129 % on a check, +8 % on every build). Board-audit-2026-12-03.md:238 asks the owner to close it.

- [ ] std.num on std.bigint's magnitudes, only if std.bigint becomes cheap to load; or close as declined
