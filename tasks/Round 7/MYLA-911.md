---
id: MYLA-911
title: "Print a float's shortest digits without reading candidates back (Schubfach or Ryū)"
type: improvement
status: done
priority: low
labels: [runtime, numerics, performance, round-7]
---
Follow-up of [[MYLA-849]], which took that task's lesser option: `float_to_str` (`lib/std/rt.my`) still binary-searches the digit count and reads each candidate back, now by `std.num.decimal_bits` (Eisel–Lemire, [[MYLA-843]]) rather than in big integers. 200 floats of random bits cost 1.94 M instructions natively (callgrind, 2026-11-18 over 3add216), of which 0.44 M are the program's own: about 7,500 a float, three quarters of it reading back.

Schubfach (Java's `Double.toString` since 17) or Ryū (Rust's, Go's) find the shortest digits from the float's two neighbours' bounds with one 128-bit multiplication each, by a table of powers of ten that [[MYLA-843]]'s `POW10_SIG` nearly is (Schubfach's are rounded up where they're not exact); they give the nearest of the shortest digits, as Python's repr, which would close [[MYLA-910]] too, but change `print`'s output for its cases: an owner's decision (D155).

Checked 2026-12-02 (round 8, lane M, on `e70eda2`): it still held, `float_to_str` binary-searched the count and read candidates back; 200 floats of random bits ran 1,954,061 instructions natively (callgrind; the program without them 490).

- [x] A test first: [[tests/burn/test_float_print.py]]'s `PRINT_BOUND` lowered from 4,000,000 to 1,200,000 (it fails on this branch at 1,954,061), and [[MYLA-910]]'s subnormal corpus against repr. The full differential corpus against repr, natively (`std.num.shortest_digits` against Python's repr, by a scratch driver): 1,000,000 floats of random bits, every subnormal below 200,000 ulps, 500,000 random subnormals, 6,139 powers of two and their neighbours, 389,440 floats read from random decimals, 199,999 integers: **none differs**.
- [x] Schubfach for float64: `pub fun shortest_digits(bits: uint64) -> (uint64, int32)` in [[lib/std/num.my]] (with `scaled_odd`, Schubfach's rounding to odd, and `without_zeros`), following Giulietti's `DoubleToDecimal` with one change: no `C_TINY` trick for the three least subnormals, which makes Java write `4.9E-324` where repr writes `5e-324` (the shorter decimal is tried for every scaled value, not only from 100 on). The powers of ten are POW10_SIG's (MYLA-843), each truncated to 126 bits plus one as Schubfach's `g`, and 10^309 to 10^324 added in `POW10_SIG_HIGH` (checked in big integers by `pow10_sig_is_exact`, now to 324). Only what the seed knows. `myla test lib/std/num.my --stdlib lib`: 272/272 interpreted, natively, on aarch64 (qemu) and wasm32 (node).
- [x] (Applied: `float_to_str` calls `num.shortest_digits`.) **The last step is in [[lib/std/rt.my]], another lane's file in round 8: the coordinator applies the patch below** (`float_to_str` takes a float64's digits from `num.shortest_digits`; a float32's search moves into `float32_digits`, unchanged). Tried on a copy of the tree with this branch's `num.my`: the bootstrap's fixed point (byte-identical, 35,502,612 bytes); test_float_print 5/5 (the subnormals and the bound included), test_float64, test_float_methods, test_float_keys, test_selfhost_floatlit, test_json and test_examples_run 75 tests OK; test_float_print and test_float_methods with `MYLA_TEST_TARGET=aarch64-linux` and `wasm32-wasi` pass but for the instruction count, which those targets excuse; test_check_cost OK. 200 floats of random bits: **1,954,061 → 611,769 instructions** (callgrind), about 3,060 a float instead of 9,770.
- [x] (Done by [[MYLA-1080]], but for five float32s.) A float32 still reads its candidates back (`float32_digits`): its digits read back as a float64 rounded to float32 (D155), whose bounds aren't Schubfach's float32 ones; [[MYLA-1080]].
- [x] The digits the same as before everywhere but [[MYLA-910]]'s cases: before against after the patch, natively, on the corpora above: 13 of 1,000,000 floats of random bits print differently, 10,312 of 500,000 random subnormals, 7 of 389,440 floats from random decimals, 0 of the rest, every one a subnormal and every new text repr's.

After the patch, [[Architecture/Native-backend#float-formatting]]'s first sentences should say that a float64's digits come from `std.num.shortest_digits` (Schubfach, no reading back) and only a float32's from the search, and [[Language/Collections-and-strings]]'s D155 line "the fewest significant digits that read back …, the nearest of them" (if the owner takes [[MYLA-910]]'s D334).

The patch of `lib/std/rt.my` (against `e70eda2`):

```diff
@@ -5874,8 +5874,10 @@
 }
 
 // `__float_to_str`: the float64 of the bits `bits` in the fewest significant
-// digits, up to `digits`, that read back as it (D155; `digits` is 9 for a
-// float32, whose digits read back as that float32), trailing zeros dropped:
+// digits, up to `digits`, that read back as it, the nearest of them (D155;
+// `digits` is 9 for a float32, whose digits read back as that float32, 17
+// for a float64, whose std.num's `shortest_digits` finds), trailing zeros
+// dropped:
 // plain digits up to its units, then a point and the rest, or `0.` and zeros
 // before them for a magnitude below 1; below 1e-4 and from 1e16 on, its
 // digits with a point after the first and the exponent (`1.5e-7`, `1e300`).
@@ -5897,47 +5899,25 @@
         }
         return "0"
     }
-    let x = f64_of(mag as uint64)
-    // its decimal exponent: the greatest power of ten not above it
-    var lo: int64 = 0
-    var hi: int64 = 631
+    var n: int64 = 1
+    var m: uint64 = 0
     var at: int64 = -1
-    while lo <= hi {
-        let mid = (lo + hi) >> 1
-        if x < pow10_hi(mid) {
-            hi = mid - 1
-        } else {
-            at = mid
-            lo = mid + 1
-        }
-    }
-    // the fewest digits that read back as it: more digits, correctly
-    // rounded, are never farther from it, so a binary search finds them
-    // (`digits` always do)
-    var lo_n: int64 = 1
-    var hi_n = digits
-    while lo_n < hi_n {
-        let mid = (lo_n + hi_n) >> 1
-        if digits_reading_back(x, at, mid, mag as uint64, digits == 9).0 != 0u64 {
-            hi_n = mid
-        } else {
-            lo_n = mid + 1
+    if digits == 17 {
+        // a float64's by Schubfach: the fewest digits, the nearest of them
+        // (MYLA-911)
+        let d = num.shortest_digits(mag as uint64)
+        m = d.0
+        var rest = m / 10u64
+        while rest > 0u64 {
+            n += 1
+            rest = rest / 10u64
         }
-    }
-    var n = lo_n
-    var dn = decimal_digits(x, at, n)
-    if n < digits {
-        dn = digits_reading_back(x, at, n, mag as uint64, digits == 9)
-    }
-    var m = dn.0
-    at = dn.1
-    while n > 1 {
-        let q = m / 10u64
-        if m != q * 10u64 {
-            break
-        }
-        m = q
-        n -= 1
+        at = (d.1 as int64) + n - 1 + 323
+    } else {
+        let f = float32_digits(mag, digits)
+        m = f.0
+        n = f.1
+        at = f.2
     }
     let exp = at - 323
     var sign: int64 = 0
@@ -6003,6 +5983,56 @@
     return __str_of(p)
 }
 
+// A float32's fewest digits, up to `digits`, that read back as it (D155:
+// read as a float64 and rounded), found by reading candidates back: the
+// digits without trailing zeros, their count and the index of their
+// exponent (`at`, 323 for 10^0).
+fun float32_digits(mag: int64, digits: int64) -> (uint64, int64, int64) {
+    let x = f64_of(mag as uint64)
+    // its decimal exponent: the greatest power of ten not above it
+    var lo: int64 = 0
+    var hi: int64 = 631
+    var at: int64 = -1
+    while lo <= hi {
+        let mid = (lo + hi) >> 1
+        if x < pow10_hi(mid) {
+            hi = mid - 1
+        } else {
+            at = mid
+            lo = mid + 1
+        }
+    }
+    // the fewest digits that read back as it: more digits, correctly
+    // rounded, are never farther from it, so a binary search finds them
+    // (`digits` always do)
+    var lo_n: int64 = 1
+    var hi_n = digits
+    while lo_n < hi_n {
+        let mid = (lo_n + hi_n) >> 1
+        if digits_reading_back(x, at, mid, mag as uint64, digits == 9).0 != 0u64 {
+            hi_n = mid
+        } else {
+            lo_n = mid + 1
+        }
+    }
+    var n = lo_n
+    var dn = decimal_digits(x, at, n)
+    if n < digits {
+        dn = digits_reading_back(x, at, n, mag as uint64, digits == 9)
+    }
+    var m = dn.0
+    at = dn.1
+    while n > 1 {
+        let q = m / 10u64
+        if m != q * 10u64 {
+            break
+        }
+        m = q
+        n -= 1
+    }
+    return (m, n, at)
+}
+
 // `x`'s `n` significant digits, rounded, as an integer, and the index of its
 // decimal exponent (`at`, one more when rounding carried into a new digit).
 fun decimal_digits(x: float64, at0: int64, n: int64) -> (uint64, int64) {
```

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
