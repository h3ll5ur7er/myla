---
id: MYLA-718
title: "gen_main ignores a failed write of its output: a full disk gives an empty .s and status 0"
type: bug
status: done
priority: medium
labels: [toolchain, bootstrap]
---
Found while building [[MYLA-703]], on a machine whose disk filled up: `build/stage3 file.my lib > out.s` wrote nothing and exited with 0, so a comparison of two such outputs said "same" (two empty files), and a bootstrap's stages would compare two empty assemblies.

`selfhost/gen_main.my` writes the assembly with `write(1, asm)` (std.io's, a `Result<(), IoError>`) and drops the result; a Myla program's own `print` reports the same failure (`runtime error: write failed: no space left on device`, status 1).

Reproduction (2026-11-15, MYLA-703's branch):

```
build/stage3 examples/hello.my lib > /dev/full; echo $?     # 0, nothing said
printf 'fun main() {\n    print("hello")\n}\n' > p.my
build/myla build p.my -o p && ./p > /dev/full; echo $?        # runtime error: write failed: no space left on device, 1
```

- [x] gen_main (and the other tools' `write(1, …)` of their report: `selfhost/driver.my`'s test report, `selfhost/interp.my`'s) says why and exits with 1 when the write fails
- [x] A test: the tool's output to `/dev/full`
- [x] Whether a dropped `Result` should be a warning (D-row to propose): `write(1, asm)` compiles silently

## Evidence

- **Test first:** `BrokenPipe.test_the_tools_report_a_failed_write_of_their_output` in `tests/burn/test_stdio.py`: stdout to `/dev/full` for `gen_main file.my lib`, `gen_main … --emit-ir`, `myla test file.my` and `myla test --native file.my`. Before: all four `('', 0)` (nothing said, status 0). After: `gen_main: write failed: no space left on device` / `myla: write failed: no space left on device` on stderr, status 1; the rest of `BrokenPipe` (a program's own writes, D146, D153) passes.
- **Fix:** `selfhost/gen_main.my` `emit_asm` matches `write(1, …)`'s result; `selfhost/driver.my` (`cmd_test_native`) and `selfhost/interp.my` (`Interp.run_tests`) write their report through a new private `write_report`, which stops at the first failed line. The cause is said in the words a program's `print` uses (`errno_text(__io_errno())`, D153), under `#allow(primitive)` on those functions, so `myla check selfhost/main.my` and `selfhost/gen_main.my` warn of nothing. The writes to stderr stay as they were (a failure there can't be said anywhere).
- `scripts/bootstrap.sh` reaches its fixed point (its stages are compared from gen_main's output, which now can't be an empty file with status 0).

### Proposed decision (D322)

| D322 | 2026-12-02 | *(proposed)* **A dropped `Result` is a warning**: an expression statement whose value is a `Result` (`write(1, s)`, `fs.remove_file(p)`) gives `warning[unused_result]: this 'Result' is dropped: an error would go unnoticed`, with the help `match it, pass it on with '?', or write 'let _ = …' to drop it on purpose`; `#allow(unused_result)` silences it on a function or impl, as `#allow(primitive)` does (D161). An `Option` or another value stays silent | MYLA-718: `write(1, asm)` compiled without a word and a full disk passed for a compile. Rust's `#[must_use]` on `Result` and Swift's unused-result warning do the same; Myla has no attribute on types to choose, and `Result` is the one type whose dropping loses an error. A warning, not an error, so existing programs still build; `let _ = …` is already the idiom (`lib/std/imgproc.my`). Follow-up: [[MYLA-1010]] |

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
