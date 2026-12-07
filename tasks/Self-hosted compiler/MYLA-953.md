---
id: MYLA-953
title: "A type named like a prelude trait can't implement it once its module is imported (`impl Format for Format`)"
type: bug
status: done
priority: medium
labels: [loader, checker, traits]
---
Found by [[MYLA-966]] (std.imageio's `enum Format`). A module with `pub enum Format { … }` and `impl Format for Format { … }` checks on its own; importing it fails:

```myla fragment
// kinds.my
pub enum Format {
    A
    B
}

impl Format for Format {
    fun format(self, spec: str) -> str {
        return "x"
    }
}
```

```myla fragment
// main.my
import .kinds as kinds
from .kinds import Format

fun main() {
    print(Format.A)
}
```

`type error: unknown trait 'kinds.Format' in 'impl kinds.Format for kinds.Format'`: `Renamer.decl` in [[selfhost/loader.my]] resolves the impl's trait name through the module's own names first, so the prelude's trait becomes the module's enum.

- [x] A failing case in the loader tests first
- [x] An impl's trait name resolved among traits (the module's, its imports', the prelude's), not among types
- [x] std.imageio's `Format` gets its `impl Format` (printing `f.name()`)

## Evidence

- **Test first:** `TestImplsAcrossModules.test_a_type_named_like_a_prelude_trait_implements_it` in `tests/burn/test_modules.py`: a module with `pub enum Format`, `impl Format for Format` and `pub fun show<T: Format>(x: T)`, imported by the entry (`print(Format.A)`, `show(kinds.Format.B)`, `show(3)`). Before: `type error: unknown trait 'kinds.Format' in 'impl kinds.Format for kinds.Format'` (and the bound named the enum too). After: interpreter and native code both print `a / <b> / <3>`.
- **Fix** (`selfhost/loader.my`): `Renamer.trait_name`, used for an impl's trait and a bound's trait: a name in scope that declares a type (`is_type_kind`) is left bare, so the checker finds the prelude's trait; a trait of the module or an import is qualified as before. Three `#test` cases on it; `build/myla test selfhost/loader.my` 201/201.
- **std.imageio:** `impl Format for Format` gives `f.name()` (the spec ignored), with a `#test`; `build/myla test lib/std/imageio.my --stdlib lib` 87/87, and with `--native` 87/87. The Imageio page's example prints `{f}`, its note on the bug replaced; the skill's line on it updated (both copies).
- `test_modules` (11) and `test_error_corpus` (390) pass; `scripts/bootstrap.sh` reaches its fixed point. `selfhost/embedded_std.my` is not committed (the coordinator regenerates it).

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
