# Neural networks

How `lib/nn` is built ([[MYLA-1910]]): classic networks (MLP, CNN, RNN) trained on the CPU. What a program uses is on [[Language/Neural-networks]]. The aims, in this order: clear code, right gradients, and a small layer of kernels, which compute with vectors and which a GPU could replace later.

[TOC]

## The modules

```mermaid
flowchart BT
    tensor["tensor: Real, Tensor"] --> kernels["kernels: every hot loop"]
    kernels --> graph["graph: operations and backward"]
    graph --> layers["layers: descriptions, forward"]
    init --> layers
    graph --> optim["optim: Graph.update"]
    layers --> model["model: sequential, fit"]
    optim --> model
    data --> model
    model --> weights["weights: safetensors"]
    data --> idx["idx: MNIST's files"]
```

[[lib/nn/nn.my]] exports the names of all but `nn.idx`, which needs `std.compress`.

## Where it lives

In `lib/nn`, flat, as `lib/ui` is, so `import nn` is `lib/nn/nn.my` under the library's root. The tools carry it as they carry `lib/ui` (`carried` in [[tools/embed/main.my]]; D591 as the owner accepted it), so an installed `myla` can `import nn` without a flag; that makes each tool about its text larger, 115 KB (1.0 % of `build/myla`). Programs that don't import it are the same either way.

A project's `[dependencies]` can't name it yet: a path dependency's modules are in `src/` ([[Architecture/Project-tool#directory-layout]]).

## Numbers

A `Tensor` is a shape (`[int]`) and a flat, row-major list of `Real`, and `Real` is a `typealias` in [[lib/nn/tensor.my]]: `float32` ([[MYLA-2034]], D643), `float64` until December 2026. `Reals` beside it is the vector of them that the kernels compute with, `float32x4`.

- **Why float32.** Half the memory for the same time or less since native code computes it in single precision ([[MYLA-1020]]; the times are on [[Development/Benchmarks]], "Loops over std.simd's vectors"), and four numbers in a vector register, not two. Accuracy is no reason against it: the trainings of the tests and the examples reach what they reached.
- **What float64 is still for.** Finite differences check a gradient to six digits in float64 and to two in float32. So `tests.burn.test_nn` runs every case natively a second time, on a copy of the library with the two lines changed back.
- **Why an alias, not `Tensor<T>`.** Generics cost nothing at run time, but every type and function here would carry `<T: Real>`, and a program has no use for two widths at once. Another width is a change of two lines, which that same test holds.
- **What a program sees of it.** `std.random` and `std.num` give `float64`, so numbers of its own need `as nn.Real`. A file of weights says each tensor's type, and both load.

## Gradients: a tape

`Graph` keeps every operation of a pass as a node: its value, its gradient, and an `Op`, an enum that says how it was made and from which nodes, by number. `backward` walks the list from the loss to the first operation and lets `pull_back` give each node's inputs their share. That is reverse-mode automatic differentiation.

The alternative was a hand-written `backward` for each layer. The tape won for three reasons:

- **Layers hold no state.** Myla has no references and no trait objects. Layers with weights and caches of their own would sit in an enum in a list, and changing one means taking its payload out of the `match`, which copies its weights (the slot still holds them). With the tape a `Layer` is an immutable description, and everything that changes is in one struct, in flat lists.
- **Recurrent layers are their formulas.** Backpropagation through time is the same walk over the nodes that the steps made. LSTM and GRU have no backward code.
- **Fewer rules.** There are 20 operations with a gradient of a few lines each, checked one by one, and any network of them is right.

What it costs: a `match` and a few small lists for each operation, invisible beside a matrix product of a batch.

An optimizer is an immutable description too. What it remembers (running averages) is kept in the graph beside the parameters, as the parameters, the gradients and the averages must be written by methods of one owner.

## Memory

`reset` keeps the nodes, and `Graph.node` takes the buffers of the node that stood at the same place in the pass before when the size is the same. Training then allocates no tensor after the first batch; a last batch of another size allocates its buffers anew, twice an epoch. `backward` clears gradients in place.

Copy-on-write decides whether a write is in place, so:

- A kernel is a method of its destination, `self.nodes[y].value.add_product(…, self.nodes[a].value, …)`: arguments are borrowed, nothing is copied.
- A loop writes `self.data[i]`. The compiler checks once, before the loop, that the list has one owner, and there too that a row's indexes are in bounds ([[MYLA-1919]], [[Architecture/IR#optimisations]]).
- Don't keep `g.value(v)` in a variable across an update: the parameter then has two owners, and the first write copies it. That is right, only slower.

## Kernels

[[lib/nn/kernels.my]] has every loop that matters. Two carry nearly everything:

- `add_product`: `C += A B`, with A row-major or transposed (`Matrix`), four rows of B a pass. Skips four zeros in A.
- `add_product_transposed`: `C += A Bᵀ`, four rows of B a pass.

**Vectors** ([[MYLA-2246]], std.simd). Both products, `add_scaled` and the optimizers' `fade_and_add`, `fade_and_add_squares` and `step_down` compute four numbers at once and end with the plain loop over the rest of the row. Built, the dense epoch of [[Development/Benchmarks]] takes less than half the time.

- **The same order.** A row added number by number has no order to keep. A dot product has: so `four_dots` keeps the sums of four *different* rows in one vector, each of which adds up from its first number to its last, and turns the rows' numbers four by four to lie that way. It is the one kernel that depends on the number of lanes, so there is one for each width, behind the trait `FourDots`.
- **The interpreter** computes a vector lane by lane, far slower than the plain loop. There `simd.native()` is false and the rest loop, which starts at 0 then, does the whole row. So each loop has its plain twin without a second function, and `kernels_test.my` holds both to plain loops to the last bit, interpreted and built.
- **No helpers that take vectors**: one passed to a function goes through memory ([[MYLA-2281]]). The kernels take lists and numbers.

A dense layer is one forward and both backward. A convolution is the same: `gather_patches` writes what the window sees at each place as the columns of a matrix, and the product with the kernels' matrix is the convolution. The patches are kept for one image, not for the batch, and gathered again on the way back.

A backend for a GPU replaces this file. A GPU would keep `Tensor.data` on its side, so the few loops over `data` elsewhere (the activations, softmax, `batch_norm` and the losses in `graph`) would have to become kernels as well.

## The same bits everywhere

The random numbers are `std.random`'s, the functions (`exp`, `ln`, `tanh`, `cos`) `std.math`'s, both written in Myla, and no backend fuses a multiplication with an addition. So the interpreter and native code for x86-64 Linux, aarch64 Linux, wasm32 and Windows train the same network to the last bit. `tests/nn/same_bits.my` compares a checksum of the weights of an MLP, a CNN, an LSTM and a GRU; `tests.burn.test_nn` runs it for each target.

This ends with a kernel that adds in another order. The vectors add in the plain loops' order ([[#kernels]]); a GPU wouldn't. float32 and float64 give different networks.

## Weight files

safetensors: the length of the header, a JSON header with each tensor's name, type, shape and offsets, then the numbers. It is simple enough to write in a page, and Python reads it. A format of our own would have saved `std.data.json` in programs that save weights, and nothing else.

## Tests

- **Finite differences** for each operation (`tests/nn/gradient_test.my`) and for whole networks with every layer (`layers_test.my`). A wrong sign or a missing term in `pull_back` fails them.
- The products and the patches against their definitions at every size around the groups of four (`kernels_test.my`), the optimizers' first two steps against numbers worked out by hand (`optimizer_test.my`), the recurrent cells against their formulas.
- Trainings that must reach every sample right from a fixed seed (`training_test.my`, `learning_test.my`; the second runs natively only).
- Once, by hand: 200 updates of Adam on a network of three dense layers, from the same start, against NumPy: the losses agree to 11 digits, the weights to 1.5e-11.

## How fast it is

Native, one core of a Xeon at 2.1 GHz, float64 (2026-12-22, ecc4bf0e and this branch):

| Program | Parameters | Samples a second, training | Result |
| --- | --- | --- | --- |
| `spirals.my`, 2-32-32-2, batches of 20 | 1,218 | about 180,000 | 100 % of new points after 200 epochs |
| `digits.my`, two convolutions, 12 x 12 pixels, batches of 20 | 2,746 | about 9,000 | 99.4 % of 500 new digits after 6 epochs |
| `next_letter.my`, GRU of 32 over 10 letters, batches of 10 | 6,135 | about 6,000 | the whole rhyme |
| MNIST, 784-128-10, batches of 32 | 101,770 | about 10,500 | 95.9 % after 1 epoch (6 s), 97.6 % after 5 |
| MNIST, two convolutions of 5 x 5, batches of 32 | 5,994 | about 880 | 97.7 % after 1 epoch (71 s), 98.6 % after 3 |

Training on all of MNIST takes 444 MB, nearly all of it the images as float64.

`myla run` builds with overflow checks, which cost next to nothing in these loops: they are made before them. The interpreter takes about a thousand times as long (`same_bits.my`: 4.4 s and 4 ms), so the suite interprets only tiny trainings.

A program is about 190 KB larger than an empty one (7 KB more since [[MYLA-2246]]): `nn_xor.my` 207 KB, `digits.my` 215 KB, `mnist.my`, with decompression, PNG and JSON, 327 KB.

Where the time of the MNIST trainings goes (instructions, callgrind, 1,000 images, without reading the files):

| | dense | convolutional |
| --- | --- | --- |
| `add_product` | 60 % | 50 % |
| `add_product_transposed` | 1 % | 27 % |
| `gather_patches`, `scatter_patches` | | 11 % |
| the optimizer | 17 % | below 1 % |
| the rest | 22 % | 12 % |

(From before [[MYLA-1919]].) A multiply-add of `add_product` is about 5 instructions, two of them arithmetic; it was 18 while each index was computed, sign-extended and compared with the length.

## What faster kernels need from the language

In the order of what they give:

1. **float32 in single precision**: done ([[MYLA-1020]]). float32 is as fast as float64, with half the memory.
2. **One bounds check for a run of indices**: done ([[MYLA-1919]]). `xs[r + j]` for `j` in `0..m` is checked before the loop. What is left there: `xs[src + p * across]` with a stride that isn't a constant.
3. **Vectors**: done (std.simd, [[MYLA-2246]]).
4. **A view of part of a list** that doesn't copy, to hand a kernel one row. Today it gets the list and an offset.
5. **Threads over one buffer.** Tasks get deep copies of what they are given, so splitting a product between cores copies its inputs. Splitting a batch works today: a copy of the network for each task, the gradients added up; worth it for large batches only.

## Not here

Truncated backpropagation through time, a state carried between batches, convolutions in one or three dimensions, padding of pools, embeddings, gradient accumulation, and pictures of another type than float while they wait in a `Dataset`.
