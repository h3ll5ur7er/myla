---
id: MYLA-952
title: "`myla test --native` of a std module: a map keyed by a tuple holding a float32 fails to link (`myla_float64.hash`)"
type: bug
status: done
priority: low
labels: [native, testing, maps]
---
Found by [[MYLA-969]]: in `lib/std/font.my`, a glyph cache keyed by `(int, float32, int)` made `myla test --native lib/std/font.my` fail at link time with `undefined reference to myla_float64.hash`; the same code built and ran as a program. The module now keys on `px.to_bits()`.

Not reproduced in a program of its own (2026-11-25: a `#test` case with such a map passes `myla test --native` outside `lib/std`), so the trigger is likely how the native test harness loads a std module's implicit `std.float`/`std.hash` impls (a float32 key hashed through float64's impl, D198).

- [x] A reproduction: a small module under a `--stdlib` directory with such a map and a `#test` case
- [x] The fix, and the case kept in the suite

## Evidence

- **Cause:** a module of the standard library gets no implicit module (MYLA-320), so `myla test` of one alone has no std.hash unless it imports it, while the lowering hashes every float key through std.hash's `float64.hash` (D198; a float32 converted first). Not the tuple nor float32: a plain `[float64: int]` in such a module fails the same way. In a program std.hash is always there (implicit), hence "the same code built and ran as a program".
- **Reproduction:** a copy of `lib/` with `lib/std/fkey.my` holding `[(int, float32, int): int]`: `myla test` passes, `myla test --native` fails with `undefined reference to 'myla_float64.hash'` (and `myla___khash_.f64`'s for `[float64: int]`); adding `import std.hash as hash_m` makes `--native` pass.
- **Fix** (`selfhost/checker.my`): `Checker.float_key_unhashed` in `key_ok` and `check_pending_keys`: a map key holding a float (itself, in a tuple, a list or a type argument, `holds_float`) where no `impl Hash for float64` is loaded is the type error `a float key is hashed by std.hash's impl, which a module of the standard library imports itself: 'import std.hash as hash_m'`, at the map type, on both runners, instead of a link failure natively (and a crash on a NaN interpreted, whose hash is std.hash's too). It can only show in a std module checked alone: std's convention already (`import std.str as str_m // to_lower`). Every `lib/std/*.my` still checks without it.
- **Test first:** `FloatKeys.test_a_std_module_s_float_keys` in `tests/burn/test_float_keys.py`, on a copy of `lib/`: the module without the import is refused with that message at `fkey.my:4:12` (before: `myla check` said `ok`, and `--native` didn't link), and with it `myla test` and `myla test --native` both pass `2/2`. `test_float_keys` (3) and `build/myla test selfhost/checker.my` (1078, a case's expectation changed: a bare `checker_on` program has no std.hash; a new case with its own impl has no error) pass; `scripts/bootstrap.sh` reaches its fixed point.

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
