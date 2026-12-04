---
id: MYLA-954
title: "A variable named `format` breaks every f-string in its scope: `cannot call a value of type 'str'`"
type: bug
status: done
priority: medium
labels: [checker, f-strings, diagnostics]
---
Found by [[MYLA-966]] and [[MYLA-965]]:

```myla fragment
fun f(format: str) -> str {
    return f"x {format}"
}
```

gives `type error: cannot call a value of type 'str'` at the f-string: its holes are lowered to calls of `format` by name, which the parameter (or a local) shadows. With an `int64` local named `format` the message is `cannot call a value of type int64`. Neither names the cause.

- [x] A failing case first
- [x] f-strings call the formatter by a name a program can't shadow (as `__fmt` or a resolved builtin), or the checker reports the shadowing at the variable with a hint

## Evidence

- **Test first:** `FormatSpecs.test_a_variable_named_format_leaves_f_strings_alone` in `tests/burn/test_format_specs.py` (`SHADOWED`, registered for aarch64 and wasm32 as `PROGRAMS["format_shadowed"]` in `test_aarch64.py`): a `str` parameter, an `int64` local captured by a lambda with a spec (`{format:>4}`), a struct field and a `str` local, each named `format`, beside f-strings. Before: three errors, `cannot call a value of type 'str'` / `int64`. After: interpreter and native code both print `x png / 008|1/   8 / gif x gif / [{}-{}]`; the program built for wasm32 prints the same under Node, and builds for aarch64-linux (no qemu here to run it).
- **Fix** (`selfhost/checker.my`): `is_fstring_call` tells an f-string's `format(…)` from a written one by the lexer's positions (its callee and its format string both at the f-string's own position, which no written call can have); `infer_call` doesn't let a variable shadow such a call, so it is the builtin, and the interpreter (`resolved` of the callee) and the lowering (`called_as_value`) follow the checker as before. A written `format("{}", 1)` beside a `str` named `format` still calls the variable (error case `format_shadowed_by_a_written_call`). No lexer change.
- `build/myla test selfhost/checker.my` 1074/1074 (four new cases); `scripts/bootstrap.sh` reaches its fixed point.

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
