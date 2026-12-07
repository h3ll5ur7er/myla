---
id: MYLA-948
title: "`myla build`: a match arm that ends in `process.exit` inside a match used as a value is an internal error"
type: bug
status: done
priority: medium
labels: [codegen, ir]
---
Found by [[MYLA-958]]. `myla check` and `myla run` accept this; `myla build` stops with `runtime error: internal error: main can't be lowered to the IR: a call without a value used as one --> selfhost/codegen.my:2863:32`.

```myla fragment
import std.process as process

fun get(n: int) -> Result<int, str> {
    if n > 2 { return Ok(n) }
    return Err("small")
}

fun main() {
    let v = match get(3) {
        Ok(b) => b
        Err(_) => {
            print("error")
            process.exit(1)
        }
    }
    print(v)
}
```

`process.exit` doesn't return (it ends a path, as `panic` does), so the arm needs no value; the lowering treats its call as one that must give one.

- [x] A failing case in the native test suite first
- [x] An arm ending in a call that never returns lowered as the checker types it (as `panic(…)` and `unreachable()` are)

## Evidence

- **Test first:** `match_arm_ends_in_exit` in `tests/burn/test_compiler_parity.py`'s `PROGRAMS` (pinned output; run on every target by `scripts/test-target.py`): arms ending in `process.exit(n)` and in `exit(3)` imported by name, as an expression arm and as a block's last statement, with `int`, `str` and `[str]` results, and a last match that takes such an arm (`exit(0)`). Before: `runtime error: internal error: main can't be lowered to the IR: a call without a value used as one`; with only the lowering's `diverges` widened, `IR verifier: L8: read of $7 (__match), which holds no value`. After: passes on x86-64 (interpreter and native agree, `3 / big 4 / 2 / small, done`) and with `MYLA_TEST_TARGET=wasm32-wasi`; the task's program builds for `aarch64-linux` (no qemu on this machine to run it).
- **Fix** (`selfhost/lower.my`): `diverges` uses the checker's `is_diverging_builtin` (now `pub`: `panic`, `unreachable`, `__exit`, `std$process$exit`), so no value is stored from such an arm; `Lower.end_diverged` ends the arm's path after a diverging call that isn't lowered as an end of its own (`std$process$exit`, `__exit`) with `unreachable()`'s panic, so the join never reads the match's result on that path.
- `build/myla test selfhost/lower.my`: 160/160; `test_early_exits_from_match_arms_drop_the_scrutinee`, `test_match_results_are_released`, `test_let_else` pass; `scripts/bootstrap.sh` reaches its fixed point.

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
