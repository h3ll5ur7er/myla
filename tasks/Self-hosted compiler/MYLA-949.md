---
id: MYLA-949
title: "`list.filled` pushes one element at a time: allocating an image costs as much as a pass over it"
type: improvement
status: done
priority: medium
labels: [performance, native, stdlib, images]
---
Found by [[MYLA-968]] and [[MYLA-959]]. std.list's `filled(n, v)` pushes `n` times, about 60 instructions an element natively; `filled` of 67 million `float32`s takes 0.48 s. Every `image.new`, every output buffer of std.imgproc and std.draw, and every decoder's pixel buffer starts there.

- [x] Measured first: `filled` of 64 MB of `uint8`, `float32` and `int64`, natively and interpreted
- [x] One allocation of the final size and a fill (a byte fill for zero and for one-byte elements, a word loop otherwise), through a builtin or a primitive as D64 allows, in the interpreter too
- [x] Measured again, and `image.new` with it

## Evidence

Round 8, lane S (2026-12-02), on the round's base `e70eda2`.

**What changed.** No new primitive, so no seed is needed (D207): std.list's `filled` stays the definition, and each runner builds its list at once.

- Native: the lowering (`Lower.direct_call`, with `Lower.plain_fill`) turns a call of `std$list$filled` whose element holds no heap cell (`!owns_heap`) and has a size into a call of a new `std.list.filled_bytes<T>(n, v, stride)`. That function, written in Myla with the raw-memory primitives the seed already knows (`__alloc`, `__store64`, `__list_addr`, `__copy_bytes`, `__list_of`), allocates the final cell once, stores the first element through a one-element list, and copies it over the rest in runs that double up to about 4 KB, so the source stays in the cache (`rep movsb` from 512 bytes on x86-64, `ldp`/`stp` pairs on aarch64). That covers any element size, not only bytes and words. Elements that hold cells (strings, lists, …) keep `filled`'s loop, which retains each copy. It is listed in `backend_std_functions`.
- Interpreter: `Interp.call_named` builds `filled`'s `VList` in one native loop (`filled_value`), where it used to interpret `n` pushes.

**Tests.** `tests/burn/test_selfhost_codegen.py` `test_plain_fills_and_slices_copy_blocks`: fills of `uint8`, a plain struct, `int64` (0, negative and 1,000 elements) and `str`, their slices, then a push onto the result. It checks the output and that `main` calls `filled_bytes`/`take_bytes` for the plain types and `filled`/`take` for `str`. Before the change it failed (`'myla_std$list$filled_bytes__3.u8' not found`); after it, OK. The same program prints the same under `myla run`, x86-64, aarch64 (qemu) and wasm32 (node). Also passed: `test_slices`, `test_packed_lists`, `test_compiler_parity` (294 tests), `test_images` + `test_simple_images` (77 of 78: `bmp/rle4.bmp` fails because the machine's Pillow reads it differently, which has nothing to do with Myla's output), `myla test lib/std/list.my --stdlib lib` with and without `--native`, `myla check lib/std/list.my --stdlib lib`, `test-target.py aarch64-linux|wasm32-wasi test_slices test_packed_lists`, and `interp.my`'s new cases.

**Numbers.** `benchmarks/lists_std.my` (new), native x86-64, best of 5 on the shared 4-CPU machine:

| | before | after |
| --- | ---: | ---: |
| `filled` 64 MB of `uint8` | 117–121 ms | 28.6–31.7 ms |
| `filled` 64 MB of `float32` | 67–76 ms | 28.8–29.0 ms |
| `filled` 64 MB of `int64` | 55–62 ms | 28.7–29.1 ms |
| `image.new(4096, 4096, Rgba, 0u8)` | 124 ms | 26.8 ms |

At a canvas's size (`lists_std 8`: 8 MB, a 1920×1080 RGBA buffer, which lane D measured as most of an empty whole-canvas layer's 11.6 ms in std.draw): `uint8` 22.5 → 2.7 ms, `float32` 7.4 → 2.7 ms, `int64` 5.5 → 2.6 ms. Most of what remains is the kernel's page faults on a fresh 64 MB mapping. Instructions (callgrind, one `filled` of 4 MB, a program's own baseline subtracted): `uint8` 88.1 M → 4.4 M, `float32` 30.4 M → 4.4 M, `int64` 18.3 M → 4.4 M. Callgrind counts each byte `rep movsb` moves as one instruction, so 4.4 M is an upper bound. That is 21 instructions an element before and about one a byte after.

Interpreted (`myla run benchmarks/lists_std.my 1`, 1 MB): `uint8` 1.18 s → 59.7 ms, `float32` 299 → 11.8 ms, `int64` 153 → 5.8 ms.

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
