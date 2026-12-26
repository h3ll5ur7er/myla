# Hardware acceleration

What SIMD, threads and a GPU would give Myla, what they would cost, and what to do first. The owner's question of 23 December 2026; measured and written on 24 December at `469c11bc` ([[MYLA-2030]]). Nothing here is decided and no compiler, runtime or library code was changed. Part of [[Project/Proposals]].

[TOC]

## The four answers

**1. What would it cost?** It depends on which part. A fixed set of vector loops in the runtime is two to three person-weeks. Vector types in the language are two to three months, and a compiler that vectorizes loops by itself as much again after that. Threads over shared data are two to four weeks. A GPU is the expensive one: one to two months for drawing in the browser, about a month more for each further system, and three to six months before a GPU trains a network.

**2. What would it touch?** SIMD touches the three native back ends, the runtime files and a few loops in `lib/nn`, `std.image` and `std.draw`; as types also the checker, the IR and the interpreter. Threads touch the task runtime and D92's rule that tasks get copies. A GPU on Linux needs programs that are linked dynamically and a way to call C, which Myla doesn't have; it would also end "the same pixels on every target" and "the same weights on every target" for whatever runs on it.

**3. Is now the right time?** Not for the GPU, and not yet for SIMD. Myla's scalar code is 1.5 to 4 times slower than C's scalar code, and 7 to 11 times in `float32`. Repairing that is worth more than vectors on top, helps every program and not only nine loops, and is needed first in any case: vectors gain most in `float32`, which is our slowest type today. A small set of vector loops is right directly after it.

**4. What else, or first?** Two things that surprised this round. Painting a 4K frame takes 23 ms, of which 21 are two needless copies of the picture; without them it is 2.4 ms. Then handing that picture to X11 takes 98 ms and to Windows 52 ms, where our own Wayland loop does it in 8.5. Both are a few days' work and do more for a window than a GPU would. After them: real `float32` arithmetic, and registers for aarch64.

## The options

Person-weeks are for one developer who knows the compiler, as a range; what each rests on is with the option below. "Lines" are changed or new ones. L is x86-64 Linux, A aarch64 Linux, W Windows, P wasm32 (a page).

| Option | Cost | Gain, and on what | Depends on | Targets |
| --- | --- | --- | --- | --- |
| **E1** Two canvas copies fewer ([[MYLA-2031]], [[MYLA-1391]]) | days, 50 lines | A 4K frame painted in 2.4 ms, not 23 (measured) | nothing | all |
| **E2** Pictures converted a word at a time ([[MYLA-2032]]) | days, 100 lines | 4K to X11 98 → about 10 ms, to Windows 52 → about 10 (Wayland's loop measured) | nothing | L A W |
| **A1** Better instruction forms ([[MYLA-2033]], built: [[Development/Benchmarks]]) | 1 week, 200–400 lines | small loops 1.4 to 1.7 times (measured); nn 0 to 17 %, codecs up to 8 % | nothing | L W |
| **A2** `float32` in single precision ([[MYLA-1020]], built: [[Development/Benchmarks]]) | 2–3 weeks, 600–1,200 lines (it took about 400) | `float32` loops 2 to 7 times (measured with A1; built, 2.7 to 7.3 times) | nothing | all |
| **A3** Checks and addresses out of loops ([[MYLA-1919]], built: [[Development/Benchmarks]]) | 2–4 weeks, 800–1,500 lines | nn up to 1.7 to 1.9 times (measured with C's loops in place) | A1 helps | all |
| **A4** Registers on aarch64 ([[MYLA-1021]]) | 2–4 weeks, 800–1,500 lines | every aarch64 program, perhaps 2 to 4 times | nothing | A |
| **B1** A fixed set of vector loops ([[MYLA-2034]]) | 2–3 weeks, 1,000–1,600 lines | nn 2.0 to 2.3 times (measured); blends and blurs up to 11 times (C's loops) | A2 for `float32` | all |
| **B2** Vector values in the language ([[MYLA-2035]]) | 8–12 weeks, 3,000–5,000 lines | as B1, for loops of the user's | B1's experience | all |
| **B3** Loops vectorized by the compiler | 8–16 weeks after B2, 2,000–4,000 lines | as B1 for plain element-wise loops; nothing for sums | A3, B2's back ends | all |
| **C** Data-parallel loops ([[MYLA-2036]]) | 2–4 weeks, 600–1,200 lines | 2 to 3 times on 4 cores for large products (measured by hand) | nothing | L A W |
| **D1** GPU drawing | page 4–8 weeks, then 3–6 for each system | Frames that E1, E2 and [[MYLA-1402]] leave too slow; none known | Linux: dynamic linking, [[MYLA-166]]; macOS: [[MYLA-164]] | P first, then W |
| **D2** GPU training | 3–6 months | Large networks only; nothing that Myla trains today | D1's groundwork, A2, a shader generator | W or P first |

The runtime's memory copies are vectors already in effect: `rep movsb` on x86-64, pairs of registers on aarch64.

## The order I recommend

1. **E1 and E2**, now. Days of work, every window gains, and they remove the only case found that looked like a job for a GPU.
2. **A1 and A2**, together on x86-64 as they change the same instructions, then `float32` on the other two back ends. The dot product and the matrix product in `float32` go from 7 times C's scalar time to 1 and 2.5 times.
3. **A4.** By itself the largest gain for one target, and vectors on a back end that keeps every value in memory would mostly wait for that memory.
4. **A3.** It brings the kernels nearest to C's scalar speed, for every program that indexes a list in a loop.
5. **B1**, with nn's numbers then switched to `float32`.
6. **C**, once a program exists that waits for a large training or a large picture.
7. **B2, B3 and D** stay on the backlog, each with the observation that should bring it back (P6, P7).

B1 could come before A3: it gives nn more (2.0 to 2.3 times against at most 1.7 to 1.9) for less work. But it gives it to nn and three loops of the picture modules alone, and A3 to everyone. If nn's speed is what matters most to you, swap them.

## What was measured

On an Intel Xeon at 2.1 GHz (4 virtual cores, no GPU), gcc 13.3 and clang 18.1. Other work ran on the machine, so times are the fastest of several runs; instructions are callgrind's. There was no `perf` and no aarch64 machine.

```bash
scripts/bootstrap.sh                              # build/myla and build/stage3
python3 benchmarks/kernels/run.py                 # the gap to C
python3 benchmarks/kernels/probes.py --help       # peephole, nn, frames, present, tasks, std, gl
```

The profiles were made with `build/myla build --symbols` and `valgrind --tool=callgrind` at two lengths of run, one subtracted from the other, and the addresses named with `nm`. Measured once by hand, without a script in the repository: Python's and Pillow's times, C's loop from RGBA to BGRX, the gallery's frame (`tests/ui/gallery_bench.my` with 3840 by 2160 in place of 800 by 600), and the libraries and symbols of Mesa's driver (`ldd`, `objdump -T`, `readelf`).

### Where the time goes

| Work | Time | Where, by instructions | Would vectors help? |
| --- | --- | --- | --- |
| nn, dense network of MNIST's shape | 0.11 ms an image | the matrix product 66 %, the optimizer 21 % | yes |
| nn, its convolutional network | 1.3 ms an image | the two products 78 %, gathering patches 11 % | yes |
| `gaussian_blur`, sigma 2, 1 megapixel RGB | 138 ms | the two passes' loops 77 % | yes |
| `resize` to 400 x 400, bilinear | 30 ms | the horizontal pass 60 %, the vertical 20 % | yes |
| A frame of lib/ui, 800 x 600 pixels | 1.3 ms | painting; the view's rebuild is 0.15 ms | hardly |
| The same frame, 3840 x 2160 | 23 ms | copying memory 84 %; two thirds of the time are the kernel's page faults | no: E1 |
| Converting that picture for X11 | 98 ms | one loop, a byte at a time | after E2, a little |
| `deflate`, 1 MiB of text | 66 ms | searching matches 76 % | comparing 8 bytes at a time would |
| `inflate` | 5.8 ms | Huffman codes 62 %, the CRC 33 % | only the CRC |
| `sha256`, 1 MiB | 8.1 ms | one function, values stored and reloaded | no: registers |
| `std.regex` over 1 MiB | 9 ms | the automaton's table | no |
| The compiler compiling itself | about 3 s | copying 11 %, the allocator 7 %, then nothing above 4 % | no |

For comparison, on the same machine Python's `hashlib` (OpenSSL, the processor's SHA instructions) takes 0.76 ms for the SHA-256, zlib 36 ms for the deflate and 3.0 ms for the inflate, Pillow 1.5 ms for the resize, and Python's `re` 49 ms for the search that `std.regex` does in 9. The inputs are alike, not identical.

### The gap to C

The same loop in Myla and in C, nanoseconds for a step (a multiply-add, a pixel, a byte); the same answer from all but `-ffast-math` and the fused `-march=native`. The full table, clang's included, is in `benchmarks/results/2026-12-24-kernels.json`.

| | Myla | gcc `-O0` | `-O2`, no vectors | with Myla's bounds checks | `-O2` | `-O3` (SSE2) | `-O3 -march=native` |
| --- | --: | --: | --: | --: | --: | --: | --: |
| dot product, `float64` | 1.07 | 2.82 | 0.69 | 0.70 | 0.69 | 0.69 | 0.69 |
| dot product, `float32` | 4.91 | 2.80 | 0.69 | 0.70 | 0.69 | 0.69 | 0.69 |
| matrix product 128², `float64` | 1.50 | 2.70 | 0.49 | 1.04 | 0.49 | 0.26 | 0.22 |
| matrix product 128², `float32` | 3.01 | 2.71 | 0.42 | 1.01 | 0.42 | 0.17 | 0.11 |
| 3x3 convolution, `float64` | 6.74 | 6.09 | 1.65 | 3.15 | 1.65 | 0.96 | 0.74 |
| 3x3 convolution, `float32` | 16.22 | 5.93 | 1.49 | 2.99 | 1.49 | 0.52 | 0.43 |
| blur of bytes, 1 2 1 | 2.33 | 2.20 | 0.72 | 0.90 | 0.72 | 0.17 | 0.15 |
| blend of bytes | 2.05 | 2.24 | 1.07 | 0.72 | 1.07 | 0.18 | 0.13 |
| FNV-1a hash | 1.40 | 1.41 | 1.40 | 1.40 | 1.40 | 1.40 | 1.40 |

That separates the three gaps. The threads' column is the product of 1024 x 1024 numbers split over four tasks.

| | Scalar code: Myla by C `-O2` without vectors | Vectors: that by `-O3 -march=native` | Threads: one task by four |
| --- | --: | --: | --: |
| dot product, `float64` / `float32` | 1.6 / 7.1 | 1.0 / 1.0 (3.5 / 8.6 with `-ffast-math`) | |
| matrix product, `float64` / `float32` | 3.1 / 7.2 | 2.2 / 3.8 | 2.3 / – |
| convolution, `float64` / `float32` | 4.1 / 10.9 | 2.2 / 3.5 | |
| blur / blend of bytes | 3.2 / 1.9 | 4.8 / 8.2 | |
| hash | 1.0 | 1.0 | |

- **gcc's `-O2` used no vectors** in these loops; clang's does, and matches gcc's `-O3`.
- **A sum isn't vectorized by any compiler** unless it may reorder additions, which changes the answer.
- **Bounds checks are not free, even for gcc**: 1.8 to 2.1 times where the index is computed. Written well they cost nothing in a dot product.

### What a loop costs today

`for i in 0..a.len() { s += a[i] * b[i] }` over `[float64]` is 19 instructions a turn; gcc needs 6:

```text
.L2: movq  %r10, %rax                 a's list, moved to be used once
     movq  %r9, %rcx                  i, the same
     movq  16(%rax,%rcx,8), %rax      a[i], unchecked: i is below a's length
     movq  %rax, %xmm3                …through a general register
     movq  %r11, %rax                 b's list
     movq  %r9, %rcx                  i again
     movq  (%rax), %rdx               b's length, loaded each turn
     cmpq  %rdx, %rcx
     jb    .L6                        over the trap's three instructions
.L6: movq  16(%rax,%rcx,8), %rcx      b[i], again through a general register
     movq  %rcx, %xmm1
     mulsd %xmm1, %xmm3
     movapd %xmm2, %xmm0              s
     addsd %xmm3, %xmm0
     movapd %xmm0, %xmm3
     movapd %xmm3, %xmm2              s again, by way of two copies
     addq  $1, %r9
     cmpq  %r8, %r9
     jl    .L2
```

- **No copy-on-write check** is in it (nothing is written) and no reload from the frame: the values are in registers, floats in `%xmm` ones since [[MYLA-249]].
- **In `float32`** each element is widened to a double, the product and the sum are each narrowed and widened again: six conversions, and the sum waits for two of them each turn. That is the whole of the 4.9 ns. ([[MYLA-1020]] ended it: [[Development/Benchmarks]].)
- **An index such as `row + j`** adds an addition and a sign extension for each access, and its own check. The 3x3 convolution does this ten times a pixel: 129 instructions, where gcc has 27, and 61 with checks.
- **With many live values** (nn's `add_product`, the blur's `sep_i`) lists and offsets are in frame cells and are loaded for each access.

What better forms alone would give was tried by rewriting the assembly (`probes.py peephole`, whose rules for it and for single precision went when [[MYLA-2033]] and [[MYLA-1020]] built them into the backend), and what better loops would give by putting C's into nn's two products (`probes.py nn`). Both answer as before.

| Nanoseconds a step | Today | Better forms | and single precision | and no checks |
| --- | --: | --: | --: | --: |
| dot product, `float64` / `float32` | 1.07 / 4.91 | 0.70 / 4.90 | – / 0.70 | 0.70 / 0.70 |
| matrix product, `float64` / `float32` | 1.51 / 3.01 | 0.91 / 2.52 | – / 1.03 | 0.99 / 0.94 |
| convolution, `float64` / `float32` | 6.71 / 16.2 | 4.50 / 13.4 | – / 7.3 | 3.85 / 7.2 |
| blur of bytes | 2.32 | 1.61 | – | 1.37 |

| An epoch of nn (`float64`), ms | As built | Better forms | C's loops, scalar | SSE2 | AVX2 | AVX2, fused |
| --- | --: | --: | --: | --: | --: | --: |
| dense, 3,000 images | 317 | 325 | 183 | 158 | 147 | 149 |
| convolutional, 300 images | 394 | 327 | 202 | 170 | 166 | 175 |
| the prediction | | same | same | same | same | differs |

Three conclusions:

- **Scalar quality is the larger part.** C's scalar loops take 42 to 49 % off an epoch; SSE2 takes another 14 to 16 % off what is left, AVX2 almost nothing more.
- **Removing bounds checks gains little** once they are written well: nothing to 15 %.
- **Vectors don't have to change a bit of the result.** In both of nn's products the lanes hold different sums, so each sum keeps its order.

## A. Scalar code

**What it is.** A1, instruction forms: a check as one compare with memory, floats straight into their registers. A2, `float32` temporaries that hold a single, with `addss` and `mulss` in place of double arithmetic and rounding. A3, work moved out of loops: a list's pointer and length, the check of a whole range, addresses that step instead of being computed. A4, aarch64's temporaries in registers.

**Cost.** A1 is local to [[selfhost/ir_x86.my]] (4,113 lines). A2 changes what the IR says a `float32` temporary is, so the lowering, all three back ends and everything that reads one (hashes, printing, the debugger) change at once; [[MYLA-1020]] lists them. A3 is a pass beside [[selfhost/hoist.my]] (431 lines) and [[selfhost/ranges.my]] (340), whose size the estimate goes by. A4 adapts the 800-line allocator of x86-64.

**Seeds.** None needs a `Stage:` commit: the compiler learns to emit better code and uses nothing the seed lacks.

**Interpreter.** Unchanged. It computes `float32` by rounding each double, which gives the same bits as single instructions for `+ - * /` and the square root ([[MYLA-1918]]).

**Risks.** A3 has to trap at the same element as today, after the same writes: the unchecked loop runs only where the range check passed, else the checked one. A2 is broad but testable, as the picture suites compare bits.

**Also considered.**

- *Register allocation with splitting* ([[MYLA-257]]) is where SHA-256 and the blur's many locals point. It was tried twice in November and set aside both times, slower than before. I would wait for A3, which removes many of those values.
- *Wider inlining, and small structs kept in registers* would help `Vec3`, `Complex` and the n-body program ([[Development/Benchmarks]]). Not measured in this round; 3 to 6 weeks is a guess.
- *Strength reduction* is part of A3. Division by constants wasn't looked at.

## B. SIMD

**The widths.** Three of the four targets always have 128-bit vectors: SSE2 is part of x86-64, NEON of aarch64. On wasm32 simd128 is an extension that a module needs to load at all: Chrome has it since 91, Firefox 89, Safari 16.4, together about 97 % of users by [caniuse](https://caniuse.com/wasm-simd). So with 128 bits there is nothing to detect. AVX2 needs `cpuid` and `xgetbv` at the start (two instructions, no libc) and a second copy of each loop; on nn it gave 2 to 7 % over SSE2.

### B1. A fixed set of loops in the runtime

Each loop (`d += k·x` for one and four rows, four dot products side by side, a blended span, RGBA to BGRX) has a body in Myla that defines it. The compiler replaces its call by a routine of the target's runtime file, as it does `list.filled` today.

- **Cost.** About eight loops for three instruction sets at 30 to 60 lines each, tests that hold every routine to its Myla body, and the calls.
- **Touches.** [[selfhost/runtime_x86.my]], [[selfhost/runtime_a64.my]], [[selfhost/runtime_wasm.my]], the lowering, `lib/std` and [[lib/nn/kernels.my]]. The loops belong in std: only std may read raw memory, and nn isn't part of it (the probe ran into that).
- **Seeds.** Only if a std module the compiler itself imports calls a new routine; nn, `std.image` and `std.draw` aren't among them.
- **Interpreter.** Runs the Myla bodies. Nothing to do.
- **Gain.** nn 2.0 and 2.3 times as measured. For bytes, C's vector loops are 11 to 14 times as fast as Myla's today.
- **Risk.** Low. The set doesn't help a loop that isn't in it.

### B2. Vector values in the language

`F32x4` and its siblings as types the compiler knows, in a module `std.simd`.

- **Cost.** Every IR temporary is 8 bytes today. This needs a 16-byte class, with loads, stores, constants, frame alignment, a rule for calls (no `%xmm` register survives one) and allocation, in three back ends, then some 60 operations each. The aarch64 and wasm back ends are 1,610 and 1,571 lines, x86-64's 4,113; adding a quarter to a third to each is the estimate's basis.
- **Interpreter.** A vector is its lanes, computed one after the other. IEEE 754 fixes the results of `+ - * /`, so they agree. `min`, `max` and NaN payloads differ between x86-64, NEON and wasm and need a rule of ours.
- **Seeds.** One `Stage:` commit before std uses the types.
- **Risk.** An API that has to be lived with. A length-independent `Simd<T, N>`, as [[Architecture/Neural-networks]] sketches, needs number parameters, which Myla's generics lack.

### B3. Vectorized loops

The compiler does it by itself. Myla has one advantage over C here: a list made unique before a loop can't overlap another, so no test for overlap is needed. But it needs A3's analysis first (an index check in the loop stops it) and B2's back ends. By the table it gives element-wise loops a factor of 2 to 8 and sums nothing.

## C. Threads

**What the runtime permits today.** An async function can start children, each on its own worker, and each gets deep copies of what it is given (D92), because reference counts aren't atomic and heaps belong to workers. Split by hand over four tasks:

| Numbers | One task | Four tasks | A task that only receives both inputs |
| --- | --: | --: | --: |
| 128 x 128 | 3.2 ms | 1.8 ms | 0.03 ms |
| 256 x 256 | 24 ms | 12.8 ms | 0.13 ms |
| 512 x 512 | 200 ms | 89 ms | 0.5 ms |
| 1024 x 1024 | 1,598 ms | 682 ms | 4 ms |

The answers are equal bit for bit. The machine was never quite idle, so these are lower bounds; single runs reached 3 to 4 times.

- **The copy isn't what hurts a matrix product**: n² against n³. For a blur or a blend, which touch each byte once or a few times, the copy costs about as much as the work.
- **What stops nn** is that `fit` is synchronous, and only async code starts tasks.
- **A shared buffer nobody writes** needs no atomic counts: static strings live with a count of 2^62 that lost updates can't bring to zero. A list lent to children could get such a count for that time, and its old one back when they have ended. An idea, not tried.
- **A buffer several tasks write parts of** needs a view of part of a list, which the language lacks. Until then a child returns its rows and the parent joins them.

**Cost.** The lending, a loop that a synchronous function can call, and the race tests: 600 to 1,200 lines in [[lib/std/task.my]], [[lib/std/rt.my]] and the lowering. wasm32 has one worker and would run it in turn. The interpreter too.

## D. GPU

### What stands in the way

A GPU's driver is, on every system, a library in the program's own process. Where that library comes from decides everything:

| Target | What is needed first | Cheapest credible first step | Shaders |
| --- | --- | --- | --- |
| **Page** (WebGL2, WebGPU) | Nothing: JavaScript has both, and `window_host.mjs` already serves our imports | A few quads through WebGL2 | text the browser compiles: GLSL ES, WGSL |
| **Windows** (Direct3D 11) | Little: std loads system DLLs by name, and `win_call` calls any address, through a COM vtable too, with up to twelve words. Calls with floats by value would need a routine | A device and a swap chain on a std.window window, cleared to a colour | HLSL text through `d3dcompiler_47.dll`, [part of Windows since 8.1](https://walbourn.github.io/hlsl-fxc-and-d3dcompile) |
| **Linux** (OpenGL ES, Vulkan) | A dynamically linked program and C calls | The option to link so, then `gl_probe.c`'s calls from Myla | GLSL ES text; Vulkan takes only SPIR-V, made beforehand or generated |
| **macOS** (Metal) | The target itself ([[MYLA-164]]). It links dynamically in any case: Apple [doesn't support static programs](https://developer.apple.com/library/archive/qa/qa1118/_index.html) | None before that | Metal's language as text, compiled at run time by [`newLibraryWithSource`](https://developer.apple.com/documentation/metal/shader-library-and-archive-creation) |

**Linux, tried here** (`probes.py gl`). A Myla program linked with `-dynamic-linker /lib64/ld-linux-x86-64.so.2` against `libEGL.so.1` and `libc.so.6`, with its own start and a C function standing in for the binding, makes an OpenGL ES context without a window, clears a texture and reads back the colour, on Mesa's software driver. It is 30 KB, and no loader of our own was needed.

With one task in the program it crashes: glibc finds its thread's data through `%fs`, which our workers use for their own state. Using `%gs` instead, by replacing it in the assembly, repairs that. The workers themselves still are no threads of glibc's, so only the main one may call C. This is [[MYLA-2037]].

**The ways around it are worse:**

- *Loading the driver into a static program.* It has been done: [SoLo](https://github.com/pg83/solo) maps the system's Vulkan driver into a static program and stands in for glibc. How much that is can be seen here: Mesa's driver library is 44 MB, brings some 30 other libraries, imports 361 functions of glibc and asks for thread-local storage at fixed offsets.
- *The kernel alone.* A [render node](https://docs.kernel.org/gpu/drm-uapi.html) (`/dev/dri/renderD*`) can be opened by any user, but what it accepts beyond sharing buffers is each driver's own command format. That means writing a driver for each family of GPUs. tinygrad does it [for some of AMD's](https://docs.tinygrad.org/developer/am/), for compute. The simple "dumb" buffers are [not allowed on render nodes](https://github.com/torvalds/linux/blob/master/drivers/gpu/drm/drm_ioctl.c) and accelerate nothing.
- *Direct output to the compositor.* `linux-dmabuf` lets a Wayland client hand over a GPU buffer by its file descriptor ([protocol](https://wayland.app/protocols/linux-dmabuf-v1); Mesa's older `wl_drm` is on its way out). std.window speaks enough Wayland for that, and it saves the copy at the end; but something has to draw into the buffer first.

### D1. Drawing

lib/ui paints by a list of operations, so the seam is there: [[lib/ui/paint.my]] is 657 lines. A GPU renderer would do rectangles, images and glyphs from an atlas itself and take masks for paths and shadows from `std.draw`.

- **Gain.** None that I can show. After E1 and E2 a full 4K frame of the to-do example is about 2.4 ms of painting and 10 of converting, of 16.7. What stays slow is translucent fills and images ([[MYLA-1402]]: 6 to 40 ns a pixel) and large pictures of shadows, each with a software answer.
- **"The same pixels on every target"** ends for windows drawn that way. Tests would go on with the software renderer; the GPU's pictures would be compared with a tolerance, as [[Project/GUI-plan/Testing-and-automation]] foresees.
- **Cost.** 2,000 to 3,500 lines of Myla for the renderer (std.draw is 3,906) and 500 to 1,500 for each system's calls (the Wayland window is 1,741). Two shaders or three, written once in each language by hand: a shading language of Myla's own would pay only with many more.
- **The software renderer stays**: a machine without a driver, a virtual one, the tests.

### D2. Training

- **`float32` only.** WebGPU's shading language [has no 64-bit float](https://www.w3.org/TR/WGSL/), and elsewhere it is optional or slow. nn computes in `float64` today because `float32` is slower; A2 comes first.
- **Not the same bits.** WGSL lets an implementation reorder and fuse operations and allows a division an error of 2.5 units. D598 (the same seed, the same weights everywhere) couldn't hold.
- **Too little work to send.** The largest matrix product in training MNIST's dense network is 32 x 784 x 128, 3 million multiply-adds: about 0.4 ms with vector loops at the table's speed in `float32`. Sending work to a GPU and reading it back has a fixed price, which I couldn't measure here.
- **What it takes.** The tensors' data would live on the GPU, so nn's 20 operations, and not only its two products, need shaders ([[Architecture/Neural-networks]] says which loops).

Compute on Windows would be `cs_5_0` shaders, which Direct3D 11 hardware of [feature level 11.0](https://learn.microsoft.com/en-us/windows/win32/direct3d11/overviews-direct3d-11-devices-downlevel-compute-shaders) has to support; [WARP](https://learn.microsoft.com/en-us/windows/win32/direct3darticles/directx-warp), Windows' own software device, would let CI test it. In a page it would be WebGPU: on by default in Chrome, in Safari 26, and in Firefox on Windows and Apple's processors; on Linux only in part ([status](https://github.com/gpuweb/gpuweb/wiki/Implementation-Status)).

## E. What beats them per week of work

- **E1. Two copies of the canvas** ([[MYLA-2031]], [[MYLA-1391]]). `clear` keeps the cleared picture, so the first fill after it copies the canvas; `end_layer` holds on to the picture under it, so it copies as well. Above 16 MB each copy is fresh memory from the kernel, given back a moment later: 133,000 page faults in 31 frames. Six lines in a copy of `std.draw`:

  | A whole frame of the to-do example | As built | Without the copies |
  | --- | --: | --: |
  | 1920 x 1080 | 2.3 ms | 1.3 ms |
  | 3840 x 2160 | 23.1 ms | 2.4 ms |

  The controls' gallery, which has a translucent layer and large fills, gained less: 18 ms to 11.
- **E2. The conversion for the screen** ([[MYLA-2032]]). 3840 x 2160: X11 98 ms, Windows 52, Wayland 8.5; C 9.4 without vectors and 4.3 with AVX2. Vectors would at most halve what a good scalar loop leaves, as memory sets the pace.
- **Both are done** (2026-12-24): a 4K frame painted in 2.1 ms, the conversions in 7 to 10, and `Window.present` as a whole, which copied the picture twice more, from 177 ms to 20 on X11 and from 116 to 12 on Windows ([[Development/Benchmarks#a-windows-frame-2026-12-24]]). `probes.py frames` now measures the library as it is.
- **`std.draw`'s translucent spans and images** ([[MYLA-1402]]), 6 to 40 ns a pixel where a blended byte costs C 1 ns.
- **`std.imgproc`'s resize** takes 20 times Pillow's time. Pictures go through a list of `int32` and back, and the coefficients are read through a struct in the innermost loop. Not taken further here.
- **Blocks in the matrix product: not now.** A step costs 1.5 ns at 128 x 128 and 1.5 to 1.9 at 1024 x 1024: the arithmetic is still slower than the memory. With `float32` vectors that changes, and B1 should measure again.
- **The gradient of a dense layer** already skips zeros, a blur is already two passes, and a convolution is already a matrix product over gathered patches: those textbook improvements are in.

## What I could not establish

- **Real GPUs.** There is none here. Every statement about what one would give is reasoning, not measurement.
- **aarch64 times.** Only instruction counts under qemu exist, from [[MYLA-929]] (2.2 to 3.1 times x86-64's), and CI's 5.7 times for the bootstrap. A4's gain is inferred from them.
- **Threads on an idle machine**, and with more than four cores.
- **The last steps of the display path**: what X11's socket, Windows' `SetDIBitsToDevice` and a compositor add to the conversion.
- **Direct3D under Wine and WebGL2 in our page host** weren't tried.
- **The costs.** They are judged by the sizes of files that do comparable work, not by a prototype. For A2, B2 and D the upper end is the likelier one.

## Proposed decisions

Numbered P1 to P8 for the owner; accepted ones get their D numbers.

**P1. The same bits stay the rule.** Whatever runs on the processor gives the same result on every target and in the interpreter, as D598 says: vector loops keep the order of additions, or use one fixed order that is written down and that the scalar body follows too, and nothing is fused. *Alternative:* a "fast" mode per call. It would make a sum of `float64` up to 3.5 times as fast and end the bit-for-bit tests.

**P2. 128 bits, no detection.** SSE2, NEON and simd128 are the only vector instructions used. *Alternative:* AVX2 as well, chosen at the start; 2 to 7 % on nn, more in `float32` (0.17 to 0.11 ns in the matrix product).

**P3. Scalar code first.** The order above: E1, E2, A1 with A2, A4, A3, then B1. *Alternative:* B1 directly after A2, if nn matters most.

**P4. `nn.Real` becomes `float32`** when A2 and B1 are in. Half the memory, twice the lanes; saved weights change their type and a seed gives other weights than before. *Alternative:* stay with `float64`.

**P5. A page's module may use simd128 without a flag** once B1 is in. *Alternative:* a flag, for the 3 % of browsers without it.

**P6. No vector types yet.** `std.simd` is designed when three loops are on record that somebody needed and B1's set doesn't cover. *Alternative:* design it now, together with the other large changes. The IR's temporaries are a change that is cheaper before macOS adds a fourth back end's worth of code; that is the argument for not waiting too long.

**P7. No GPU renderer yet.** It comes back when a real program, after E1, E2 and [[MYLA-1402]], still needs more than 8 ms for a frame at its window's size. The first try is then WebGL2 in the page, and the software renderer stays the reference for tests.

**P8. On Linux a GPU is reached by dynamic linking**, as an option of a program that asks for it; static programs stay the default (D2). No loader of our own and no drivers over the kernel's interface. This is a requirement for the C FFI's design round ([[MYLA-166]]), not a reason to start it now.
