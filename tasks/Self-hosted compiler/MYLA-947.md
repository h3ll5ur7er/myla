---
id: MYLA-947
title: "Small `var self` methods of a struct in another module cost 1.7 to 2.6 times the same loop by hand"
type: improvement
status: done
priority: medium
labels: [performance, native, stdlib, images]
---
Found by [[MYLA-957]] (`benchmarks/bytes_std.my`, native x86-64, 100 MiB, best of 5): `ByteReader.u32_be` 136 ms against 78 ms by hand, 13-bit codes from `MsbBitReader.bits` 405 ms against 153 ms, `LsbBitReader` 483 against 216 ms, `MsbBitWriter.put_bits` 508 against 298 ms. A reader declared in the caller's module, one without the `Option`, and the fields used directly all took 170 to 270 ms against 90 ms by hand, so the cost is the struct's state loaded and stored through `self` on every call and the call itself, not inlined across modules.

Every codec of [[Project/Standard-library-roadmap/Images-vision-and-fonts]] reads its input through these readers, so this bounds their speed.

- [x] A profile of the generated code for `bits(13)` in a loop: what each call loads, stores and calls
- [x] Inlining small leaf methods (across modules) and keeping a `var self` struct's fields in registers through the inlined body, or the measured reason it can't be done (inlining done; the fields stay in memory, for the reason below)
- [ ] `benchmarks/bytes_std.my` measured again: within 20 % of the loops by hand (measured: 13 to 46 % faster than before, still 1.7 to 3 times the loops by hand)

## Evidence

Round 8, lane S (2026-12-02).

**Profile of `MsbBitReader.bits(13)` in `msb13_reader`'s loop** (x86-64, `build/stage3 benchmarks/bytes_std.my lib`). Each iteration:

- calls `bits`, which pushes a frame and saves and restores three callee-saved registers (%r13–%r15);
- loads `self.n` (`24(%r14)`) and compares it;
- on the slow path, calls `refill` and loads `n` again;
- stores `n - k` back, loads `acc` and `n` again for the shift;
- writes the `Option`'s tag and payload through the result's address.

The caller then copies the 16-byte `Option` into another slot (`copy 16`), loads its tag, branches, and loads the payload. Neither `bits` nor any other method was ever inlined: `inline_candidate` took no methods, `inlinable` took only scalar parameters and results and no calls, and `inline_small` only functions of the caller's own module.

**What changed** (`selfhost/inline.my`, `codegen.my`'s `inline_small`, `inline_pick`, `inline_body`, `inline_candidate`):

- A method that isn't generic, async, an actor's or `#track_caller`, and is at most 16 lines, is lowered as a candidate. It may take its receiver, and give an aggregate result, by address (an 8-byte parameter word, not a value inline). It may call other functions, and the call stays a call: `refill`, the slow path, isn't copied, so the copy stays small. It may have up to 48 instructions, where a function may have 32.
- `inline_calls` also replaces a `CallSret`: the result's address becomes the callee's argument word 0, and the slot it names is marked initialized after the copy (`Init`) for the ownership verifier.
- A method's copy first takes in its own module's leaf functions, as the method itself does.
- Across modules, a copy is made only when it reports no position: no `Check`, no `Trap`, no division, and no overflow-checked arithmetic under `--checked`. A trap in the copy would otherwise show the caller's file with the callee's line. Same-module inlining is as before.

**Tests.** `test_selfhost_codegen.test_small_methods_of_another_module_are_inlined`: a reader's `take` from another module is inlined into `main`, its `refill` stays a call, and a method with a division stays a call whose trap still names its own `m.my:26`. It failed before the change ('call myla_pkg$m$Bits.take' found) and passes after. `test_a_builtin_types_method_inlines_its_modules_functions` now also allows the method itself to be copied into `main`. Passed: `test_selfhost_codegen` (50), `test_compiler_parity` (287), `test_std_modules`, `test_native_runtime`. `scripts/bootstrap.sh` reaches the fixed point: the compiler now inlines its own small methods too.

**Numbers.** `benchmarks/bytes_std.my`, 100 MB, native x86-64, best of 5:

| | before | after | by hand |
| --- | ---: | ---: | ---: |
| `u32_be`, `ByteReader` | 178 ms | 159 ms | 67–86 ms |
| 13-bit MSB, `MsbBitReader` | 497 ms | 390 ms | 163–183 ms |
| 13-bit LSB, `LsbBitReader` | 500 ms | 452 ms | 144–224 ms |
| `peek(16)` + `skip_bits` | 1.25 s | 1.03 s | – |
| 13-bit MSB write, `MsbBitWriter` | 621 ms | 527 ms | 311–350 ms |

`u32_be` itself is not inlined: it indexes the list, and a bounds check reports a position.

**Why the fields stay in memory.** After inlining, `bits`'s loads and stores go through the address of the caller's slot `r`. That address also goes to `refill` on every call of the slow path, so the struct is address-taken and its fields can't be promoted to registers. Promoting them would mean scalar replacement that writes the fields back around each call that takes the address and reloads them after, plus keeping the `Option` result in registers instead of a 16-byte slot copied twice. Neither the IR passes nor the x86-64 allocator do either; that work belongs with D123's allocator ([[MYLA-257]]). A reader that kept `acc` and `n` in locals of the decoder's loop and handed them to `refill` would get there today, but that is std.bytes's own design, outside this lane's files.

**Board audit, 2026-12-03:** moved from `in-progress` to `review`. Lane S built cross-module inlining of small methods (`selfhost/inline.my`, test `test_small_methods_of_another_module_are_inlined`): 13–46 % faster. The 20 % target is unmet, with the measured reason (address-taken struct; would need scalar replacement). Split the scalar-replacement remainder into a backlog task, or fold into MYLA-368.

Reviewed 2026-12-31 (D975): Inlining is there (inline.my, test_selfhost_codegen:1326). benchmarks/bytes_std.my under load: u32_be 368 ms, by hand 147; MSB 13 bits 1.14 s, by hand 0.36; LSB 1.18 s, by hand 0.51: 2.3 to 3.1 times, target 20 %. What is left is [[MYLA-2601]].
