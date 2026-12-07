---
id: MYLA-775
title: "A function named with a letter outside ASCII doesn't assemble with clang (Windows, aarch64 from x86-64, wasm32)"
type: bug
status: done
priority: medium
labels: [backend, platforms, windows]
---
Found by [[MYLA-757]] (2026-11-16, at 478d656): identifiers may use letters of any script (D72), and the code generator writes a function's symbol as `myla_<name>` byte for byte. GNU `as` takes UTF-8 in a symbol, clang's assembler doesn't, so every target that clang assembles fails on such a function once it isn't inlined: x86_64-windows, aarch64-linux built on x86-64 (and x86_64-linux built on aarch64), wasm32-wasi. With `-g`, which inlines nothing, `examples/unicode.my` fails on Windows (its `fläche`); without it, a recursive one does:

```myla
fun größe(n: int) -> int {
    if n <= 0 { return 0 }
    return n + größe(n - 1)
}

fun main() {
    print(größe(10))
}
```

```
$ build/myla build uni.my --target x86_64-windows -o uni.exe
myla: assembler failed
uni.exe.s:3521:14: error: unexpected token in argument list
        call myla_größe
$ build/myla build uni.my --target wasm32-wasi -o uni.wasm
uni.wasm.s:131:19: error: Expected (, instead got: �
        .functype myla_größe (i64) -> (i64)
$ build/myla build uni.my --target aarch64-linux -o uni.a64
uni.a64.s:7164:12: error: unexpected token in argument list
        bl myla_größe
```

- [x] A symbol clang's assembler takes for every name: quoted (`"myla_größe"`, which clang and GNU `as` both read, if wasm's directives take it too) or the bytes outside ASCII escaped in the name (`myla_gr$c3$b6$c3$9fe`, the name gdb and the backtraces show then); x86-64 Linux's own output stays as it is if the quoting is only where it is needed, or the choice says why not
- [x] A test that builds such a function (called recursively, so it isn't inlined) for every target and runs it, and `-g` on Windows on `examples/unicode.my`

## Evidence

- **Test first:** `TestCompilerParity.test_names_outside_ascii_assemble_for_every_target` in `tests/burn/test_compiler_parity.py`: a recursive `größe`, a generic `zähle<T>` called with a lambda, a method `maß` of a struct `Größe`, built for x86_64-linux, aarch64-linux, wasm32-wasi and x86_64-windows (and `examples/unicode.my` with `-g` for Windows), each run where its runner is there. Before: 4 failures and an error, `myla: assembler failed … error: unexpected token in argument list` (`call myla_fläche`, `.Lfläche_1:` "unknown directive" with `-g` on Windows), wasm32's `Expected (, instead got:` (a lone byte 0xc3) at `.functype myla_größe`. After: passes; on this machine x86-64 Linux runs natively, aarch64 under qemu-aarch64 and wasm32 under Node print `55 / 9 / 10 / größe`; Windows builds (assembled by clang, linked by lld-link) but isn't run: no Wine here.
- **Choice:** the bytes outside ASCII written `$xx` (`myla_gr$c3$b6$c3$9fe`), not a quoted symbol: one pass over the finished assembly (`ascii_symbols` in `selfhost/codegen.my`, called on `assemble_source()`'s text and on `wasm_module`'s), which covers every place a name ends up in a symbol (functions, instances, lambdas, environments, local labels `.L<name>_n`, fn-value thunks) without touching each emitter; text inside quotes (DWARF names, `.file` paths, `.ascii` strings) is kept, so gdb's names of variables and the files stay as written. On **every** target, x86-64 Linux's too: the assembly a build gives doesn't then depend on the assembler of the host (an x86-64 build on an aarch64 host is assembled by clang), and gdb and backtraces show the escaped name of such a function (`myla_gr$c3$b6$c3$9fe`). A program of ASCII names comes back as it was (a first scan returns the text itself), so the bootstrap's output is unchanged. In theory an escaped name could meet a qualified one (`fl$c3$a4che` against a function `a4che` of a module `fl/c3.my`); not handled.
- `build/myla test selfhost/codegen.my` 384/384 (interpreted and `--native`, new cases on `ascii_symbols` and `hex_nibble`); `examples/unicode.my` with `-g` gives the interpreter's output natively, and runs under qemu for aarch64; `scripts/bootstrap.sh` reaches its fixed point.

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
