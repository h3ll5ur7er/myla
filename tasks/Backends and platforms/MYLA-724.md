---
id: MYLA-724
title: "The interpreter's print clears the cause __io_errno reads"
type: bug
status: done
priority: low
labels: [interpreter, runtime]
---
Found by [[MYLA-704]] (2026-11-15, at `194c9dc` and after). Interpreted, a `print` sets the cause `__io_errno()` reads back to 0; natively it leaves it as the last primitive set it. std's modules read the cause right after the primitive, so a program sees it only through the primitives (`#allow(primitive)`), but the interpreter and native code should agree (D191's parity).

```
#allow(primitive)
fun main() {
    let r = __seek(12345, 0, 0)
    print(r)
    print(__io_errno())
}
```

`myla build` (x86-64 Linux, and Windows under Wine): `-1`, `34` (BAD_HANDLE). `myla run`: `-1`, `0`.

- [x] The interpreter's `print` (and the other writes of the standard streams that don't fail) leave `__io_errno` as it was, as std.rt's do; a parity case in `tests/burn/test_platform_primitives.py`

## Evidence

- **Test first:** `Descriptors.test_print_leaves_the_cause` in `tests/burn/test_platform_primitives.py`: `__seek(12345, 0, 0)`, then `print(r)`, `print(__io_errno())`, a call of the program's own and `len` printed, `__io_errno()` again, then a successful `__open` and `__io_errno()`. Before: native `-1 / 34 / <-1> / 2 / 34 / true / 0`, interpreted `… / 0 / … / 0 / …`. After: the same on both, on x86-64 and with `MYLA_TEST_TARGET=aarch64-linux` (qemu) and `wasm32-wasi` (Node).
- **Fix** (`selfhost/interp.my`): a field `print_errno`: the interpreter's `print` (`Interp.emit`, outside a `#test` case) keeps the cause the last primitive left before its own write, `__io_errno` reads it back, and the next primitive's call (a `__` builtin, in `eval_builtin_call`) drops it. A case's captured output keeps its own rule (M5: `__io_errno` reads 0 after it).
- `test_platform_primitives` (13, one skipped as before), `build/myla test selfhost/interp.my` 460/460; `scripts/bootstrap.sh` reaches its fixed point.

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
