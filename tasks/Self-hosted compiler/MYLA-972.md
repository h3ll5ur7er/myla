---
id: MYLA-972
title: "Interpreted `myla test`: a call in a `#test` argument that leaves out a defaulted parameter crashes the runner"
type: bug
status: done
priority: medium
labels: [interpreter, testing]
---
Found by [[MYLA-957]]. A `#test` argument that calls a function and leaves out a parameter with a default fails the runner itself, interpreted; `--native` passes.

```myla fragment
struct Box {
    v: int,
}

fun boxed(v: int, extra: int = 0) -> Box {
    return Box { v: v + extra }
}

impl Box {
    #test(boxed(2))[2]
    fun get(self) -> int {
        return self.v
    }
}
```

`myla test` prints `runtime error: list index 1 out of bounds (len 1)` at `selfhost/interp.my:4867` (`enter_func`): the call in the attribute's argument seems to reach the interpreter without the defaults filled in (D136).

- [x] A failing case in the test suite first
- [x] The defaults filled in for calls inside `#test` arguments and expected values, as for calls in bodies

## Evidence

- **Test first:** `DefaultParams.test_calls_in_test_cases_leave_out_defaults` in `tests/burn/test_default_params.py`: four cases whose arguments and expected values call `boxed(v, extra = 0)` with and without the default (a method's receiver, a free function's argument, an expected value), run by `myla test` and `myla test --native`. Before: interpreted, `runtime error: list index 1 out of bounds (len 1)` at `selfhost/interp.my:4834` (`--native` passed). After: both print the four `PASS` lines, `4/4 passed.`
- **Fix** (`selfhost/interp.my`, `Interp.run_case`): the attribute's arguments and expected value go through the checker's `fd_expr` with its tables (`call_defaults`, `for_iters`, `renames`) before they are evaluated, as `fill_in` treats the bodies; `fill_in` itself is untouched (only `fd_expr` made `pub` in `selfhost/checker.my`). The native harness already got the defaults (it checks the cases as source).
- `build/myla test selfhost/interp.my` 460/460; `test_default_params` (4), `test_test_functions`, `test_test_names` pass; `scripts/bootstrap.sh` reaches its fixed point.

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
