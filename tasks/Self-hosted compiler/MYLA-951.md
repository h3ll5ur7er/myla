---
id: MYLA-951
title: "List slices copy element by element: `a[1:]` of 36 MB takes 95 ms natively"
type: improvement
status: done
priority: low
labels: [performance, native, images]
---
Found by [[MYLA-961]]: a slice of a `[uint8]` copies one element at a time, about 95 ms for `a[1:]` of 36 MB natively, about 35 ms of std.png's decode of a 12-megapixel image (slicing IDAT data out of the file). Codecs slice their input everywhere. Related to [[MYLA-949]] (`list.filled`).

- [x] Measured first: a slice of 36 MB of `uint8` and of `int64`
- [x] A slice of plain elements (no heap pointers inside) copied as one block, as `__str_to_bytes` copies; elements that hold heap cells keep the retaining loop
- [x] Measured again

## Evidence

Round 8, lane S (2026-12-02), done together with [[MYLA-949]] (same test, same benchmark).

**What changed.** No new primitive, so no seed is needed (D207). `Lower.slice_expr` calls the new `std.slice.take_bytes<T>(xs, stride, …)` in place of `take<T>` when the element holds no heap cell and has a size. `take_bytes` is Myla over the raw-memory primitives the seed knows. For a step of 1 it takes the bounds from `range_of`, as every runner does, allocates one cell and makes one `__copy_bytes`. Any other step goes through `take`. Elements that hold cells keep `take`'s loop, which retains each element. The interpreter already sliced in one native operation. It is listed in `backend_std_functions`.

**Tests.** `test_plain_fills_and_slices_copy_blocks` (see [[MYLA-949]]): slices of `uint8`, a plain struct and `int64`, with `^n` bounds, an empty range and a step of -300; the `str` slice still goes through `take`. It failed before the change and passes after. `test_slices` passes, and so does `test-target.py aarch64-linux|wasm32-wasi test_slices`.

**Numbers.** `benchmarks/lists_std.my`, native x86-64, best of 5:

| | before | after |
| --- | ---: | ---: |
| `a[1:]` of 36 MB of `uint8` | 95.7–96.7 ms | 18.3–21.8 ms |
| `a[1:]` of 36 MB of `int64` | 47.8–53.3 ms | 18.3–21.5 ms |

Instructions (callgrind, `a[1:]` of 4 MB, the fills subtracted): `uint8` 117.4 M → 4.2 M, `int64` 22.0 M → 4.2 M. That is 28 and 42 instructions an element before; after, callgrind counts one for each byte `rep movsb` moves.

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
