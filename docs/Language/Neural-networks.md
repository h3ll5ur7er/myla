# Neural networks

The package `nn` builds and trains neural networks: dense layers, convolutions for images, recurrent layers for sequences, and the usual ways to train them. It runs on the CPU, on one core. That is enough to learn from thousands of samples in seconds to minutes; it is not made for large models.

New to it? Start with [[Tutorial/Training-a-network]].

[TOC]

## Using it

`nn` comes with Myla. Import it:

```myla
import nn as nn

fun main() {
    let questions: [[nn.Real]] = [[0.0, 0.0], [0.0, 1.0], [1.0, 0.0], [1.0, 1.0]]
    let data = nn.samples(questions, [[0.0], [1.0], [1.0], [0.0]])

    var net = nn.sequential([2], [
        nn.dense(4),
        nn.tanh(),
        nn.dense(1),
    ], 1)
    net.fit(data, nn.training(60, 4, nn.adam(0.1), nn.Loss.BinaryCrossEntropy))

    for q in questions {
        let yes = net.predict(q)[0] > 0.0
        print(f"{q[0]} xor {q[1]}: {yes}")
    }
}
// output:
// 0 xor 0: false
// 0 xor 1: true
// 1 xor 0: true
// 1 xor 1: false
```

- `nn.sequential(input, layers, seed)` makes a network for samples of the shape `input`.
- `net.fit(data, how)` trains it, `net.predict(sample)` asks it.
- The number type is `nn.Real`, which is `float32`. Literals fit it by themselves; convert a `float64`, as `rng.float()` or a parsed number is, with `x as nn.Real`.

## Shapes

A shape is a list of sizes. Give the shape of one sample; the library adds the batch in front.

| Samples | Shape | Layers that take it |
| --- | --- | --- |
| numbers | `[features]` | `dense` |
| images | `[channels, height, width]` | `conv2d`, `max_pool`, `avg_pool` |
| sequences | `[steps, features]` | `rnn`, `lstm`, `gru`, and `dense` for each step |

A sample itself is always a flat list: an image is its rows one after the other, a sequence its steps. A layer that can't take what the one before it gives is a runtime error when the network is made:

```text
runtime error: layer 1, dense(10), can't take [4, 6, 6]: it takes [features] or [steps, features]: put flatten() before it
```

## Layers

Each is a function that returns a `Layer`.

| Call | What it does |
| --- | --- |
| `dense(units, init: Init.Xavier)` | each unit is a weighted sum of all features plus a bias |
| `relu()`, `leaky_relu(slope: 0.01)`, `sigmoid()`, `tanh()` | a function on every number: an `Activation` |
| `softmax()` | a row of scores as probabilities; not needed before `Loss.CrossEntropy` |
| `dropout(rate)` | drops that share of the numbers while training |
| `batch_norm()` | brings each feature or channel to mean 0 and deviation 1, then scales and shifts it |
| `flatten()` | an image or a sequence as one row of features |
| `conv2d(channels, size, stride: 1, padding: 0, init: Init.He)` | `channels` kernels of `size` x `size` slide over the image |
| `max_pool(size, stride: size)`, `avg_pool(size, stride: size)` | the largest pixel, or the mean, of each window |
| `rnn(units, every_step: false)` | a simple recurrent layer |
| `lstm(units, every_step: false)`, `gru(units, every_step: false)` | recurrent layers with gates (`Cell`), which remember for longer |

- A recurrent layer gives its memory after the last step. With `every_step: true` it gives it after each one, for another recurrent layer or an answer at every step.
- `Init` says how the weights start: `Xavier` before `tanh` or `sigmoid`, `He` before `relu`, `Normal(deviation)`, or `Zeros`.
- `net.summary()` lists the layers with their shapes and numbers of parameters; `net.trained_size()` is their sum. `layer_text(layer)` is one layer as text.

```myla
import nn as nn

fun main() {
    let net = nn.sequential([1, 8, 8], [
        nn.conv2d(4, 3, padding: 1), nn.relu(), nn.max_pool(2),
        nn.flatten(),
        nn.dense(10),
    ], 1)
    print(net.summary())
}
// output:
// 0  conv2d(4, size 3, stride 1, padding 1): [1, 8, 8] -> [4, 8, 8], 40 parameters
// 1  relu: [4, 8, 8] -> [4, 8, 8], 0 parameters
// 2  max_pool(2, stride 2): [4, 8, 8] -> [4, 4, 4], 0 parameters
// 3  flatten: [4, 4, 4] -> [64], 0 parameters
// 4  dense(10): [64] -> [10], 650 parameters
// 690 parameters
```

## Data

A `Dataset` holds inputs and what the network should answer.

| Call | Gives |
| --- | --- |
| `samples(inputs, targets)` | samples whose targets are rows of numbers |
| `classified(inputs, classes)` | samples that each belong to a class, numbered from 0 |
| `data.len()` | how many samples |
| `data.split(share, seed)` | two datasets, the first with that share of the samples, picked at random |
| `data.picked(indices)` | the samples with these numbers |

`nn.idx` reads the files of MNIST and sets like it, plain or `.gz`: `idx.load(pictures, classes, limit)` is a `Result<Dataset, str>`, `idx.parse(bytes, limit)` one file's `Tensor`. It is a module of its own:

```myla fragment
import nn as nn
import nn.idx as idx

let train = idx.load("train-images-idx3-ubyte.gz", "train-labels-idx1-ubyte.gz")?
```

## Training

`training(epochs, batch, optimizer, loss)` says how: how often to go through all samples, how many to take for one update, how to update, and what to make small.

| Loss | For | The network's last layer |
| --- | --- | --- |
| `Loss.MeanSquared` | numbers | `dense` with one unit for each number |
| `Loss.CrossEntropy` | one of several classes | `dense` with a unit for each class |
| `Loss.BinaryCrossEntropy` | yes or no, 1 or 0 | `dense` with a unit for each question |

For both cross-entropies the last layer gives plain scores, without `softmax` or `sigmoid`.

A `Training` takes more:

- `.watched((e) => { …; return true })` calls you after each `Epoch` (`e.number`, `e.loss`, `e.validation`, `e.line()` as text). Return `false` to stop.
- `.validated_on(data)` tries the network on other samples after each epoch.

`fit` returns the list of epochs. Then ask the network:

| Call | Gives |
| --- | --- |
| `net.predict(sample)` | the numbers of the last layer |
| `net.classify(sample)` | the class with the largest score |
| `net.predict_all(batch)` | the answers to a `Tensor` of samples at once |
| `net.evaluate(data, loss)` | a `Score`: the `loss`, and `accuracy`, the share it gets right (0 for `Loss.MeanSquared`) |

These are methods of a `var`: they reuse the network's memory.

## Optimizers

| Call | How it steps |
| --- | --- |
| `sgd(rate)` | against the gradient |
| `momentum(rate, keep: 0.9)` | keeps its speed from step to step |
| `nesterov(rate, keep: 0.9)` | momentum that looks ahead |
| `rmsprop(rate, keep: 0.99)` | divides by the recent size of each weight's gradients |
| `adagrad(rate)` | divides by the size of all its gradients so far |
| `adam(rate, keep: 0.9, keep_squares: 0.999)` | momentum and `rmsprop` together |
| `adamw(rate, decay: 0.01)` | `adam` with weights that shrink a little at every step |

The last four also take `epsilon`, which keeps them from dividing by 0. Start with `adam(0.001)`; for `sgd`, try 0.1 and go down.

An `Optimizer` can be changed:

- `.with_decay(k)` pulls weights towards 0. Biases are left alone.
- `.with_clip(longest)` shortens gradients that are longer. Use it with recurrent layers.
- `.with_schedule(s)` changes the rate while training. `s` gets the number of the update and returns a factor. `step_decay(every, factor)`, `cosine(updates, floor: 0.0)` and `warmup(updates, after)` make schedules, `constant()` is the one every optimizer starts with, and so is any function of yours:

```myla
import nn as nn

fun main() {
    // ten updates to warm up, then down to nothing over ninety
    let schedule = nn.warmup(10, nn.cosine(90))
    for n in [0, 9, 55, 100] {
        print(f"{n}: {schedule(n):.2}")
    }
    let optimizer = nn.adam(0.01).with_schedule(schedule).with_clip(1.0)
    print(optimizer.rate)
}
// output:
// 0: 0.10
// 9: 1.00
// 55: 0.50
// 100: 0.00
// 0.01
```

## Saving and loading

`net.save(path)` writes the weights to a file, `net.load(path)` reads them into a network with the same layers. `load` returns a `Result<(), WeightsError>`; on an error the network stays as it was. The error is `Io`, `Format` (not such a file), `Missing` (it lacks a weight) or `Shape` (another size), and `e.message()` says it in words.

```myla fragment
match net.load("digits.safetensors") {
    Ok(()) => print(net.classify(picture))
    Err(e) => print(f"can't load the weights: {e}")
}
```

The format is [safetensors](https://github.com/huggingface/safetensors), which Python's libraries read as well. The names are the layer's number and the part, `0.weight`, `0.bias`. A dense layer's weight has the shape `[features, units]`, the transpose of PyTorch's; a convolution's is the same as there. The layers themselves are not in the file.

`save` writes the numbers as `F32`. `load` takes `F32` and `F64`: a file with `float64` numbers is read too, each rounded to the nearest `float32`.

## The same result every time

The seed fixes everything random: the first weights, the order of the samples, dropout. The same program with the same seed gives the same network, to the last bit, on every system Myla runs on. Another seed gives another network, often one that learns a little better or worse.

## A calculation of your own

Below the layers is the `Graph`. It computes with tensors, remembers each step, and finds the gradients by going backwards. Use it for a network that isn't one layer after the other, or a loss that isn't listed.

```myla
import nn as nn

fun main() {
    var g = nn.graph(1)
    // y = w x, with w to be found from x = 3, y = 12
    let w = g.param("w", nn.tensor([1, 1], [0.0]))
    for step in 0..50 {
        g.reset()
        let x = g.input(nn.tensor([1, 1], [3.0]))
        let y = g.matmul(x, w)
        let loss = g.mean_squared(y, g.input(nn.tensor([1, 1], [12.0])))
        g.backward(loss)
        g.update(nn.sgd(0.05))
    }
    print(f"{g.value(w).at([0, 0]):.3}")
}
// output:
// 4.000
```

The order is always the same: make the parameters once, then for each update `reset`, compute, `backward`, `update`.

| Methods of `Graph` | |
| --- | --- |
| `param(name, start)`, `memory(name, start)` | a tensor to train; one that is kept and saved but not trained |
| `input(tensor)`, `input_rows(tensor, rows)` | a tensor for this pass; some rows of one |
| `reset()` | forgets everything but the parameters |
| `matmul(a, b)`, `add_bias(x, bias, axis)` | the matrix product; a bias along an axis |
| `add(a, b)`, `sub(a, b)`, `mul(a, b)`, `scale(a, k, c: 0.0)` | number by number, for equal shapes; `k * a + c` |
| `activation(x, f)`, `relu(x)`, `sigmoid(x)`, `tanh(x)`, `softmax(x)` | as the layers |
| `reshape(x, shape)`, `dropout(x, rate)` | as `flatten` for any shape; as the layer |
| `conv2d(x, weights, stride: 1, padding: 0)`, `max_pool(x, size, stride)`, `avg_pool(x, size, stride)` | on `[batch, channels, height, width]` |
| `batch_norm(x, scale, shift, mean, variance, momentum: 0.1)` | the last two are memories |
| `step(x, t)`, `stack(steps)` | one step of `[batch, steps, features]`; steps put together |
| `mean(x)`, `mean_squared(a, b)`, `cross_entropy(scores, classes)`, `binary_cross_entropy(scores, targets)` | losses: a single number |
| `backward(loss)`, `gradient(v)`, `gradient_norm()`, `clip_gradients(longest)` | the gradients |
| `update(optimizer)`, `forget_updates()` | one step of an optimizer; its memory cleared |
| `value(v)`, `set_value(v, tensor)`, `shape(v)` | the numbers of a `Var` |
| `parameters()`, `is_trained(v)`, `trained_size()` | what is trained |
| `place(name, layer, shape)`, `apply(placed, x)` | a `Layer` in a graph: a `Placed` holds its parameters |
| `weights()`, `set_weights(bytes)` | what `save` writes and `load` reads |

`g.training = false` turns dropout off and makes `batch_norm` use its memories. `activate(f, x)` is an activation of a single number.

A network has its graph as `net.graph`. `net.forward(x)` applies its layers to a batch in it, and `net.train_batch(data, rows, loss, optimizer)` makes one update and returns the loss, for a training loop of your own.

### Tensors

A `Tensor` is a `shape` and a flat list `data`, the last size running fastest.

| Call | Gives |
| --- | --- |
| `tensor(shape, data)`, `zeros(shape)`, `filled(shape, value)`, `from_rows(rows)` | a tensor |
| `x.at([i, j])`, `x.row(i)`, `x.size()`, `x.row_size()`, `x.reshaped(shape)` | a number, a row, how many numbers it or a row has, another shape |
| `argmax(numbers)` | where the largest is |
| `size_of(shape)`, `shape_text(shape)`, `real_bits()` | the product of the sizes, `[2, 3]` as text, the width of `Real` |

The type of an optimizer's formula is `Rule`, the network's `Model`.

## How fast it is

To give you an idea: on one core of a server, a dense network with 100,000 parameters trains on some 10,000 images of 28 x 28 pixels a second, a small convolutional one on some 900. Build programs that train for long with `myla build`: `myla run` also checks for integer overflow and takes a third longer. `myla interp` takes about a thousand times as long.

## Pitfalls

- **The loss doesn't move.** Try another rate, ten times smaller or larger. Give the inputs a size around 1: divide pixels by 255.
- **It says 2.3026 and stays there, for ten classes.** That is a guess at random. Lower the rate, use `Init.He` with `relu`, or put `batch_norm()` after the convolutions.
- **It knows its samples and nothing else.** Keep some samples apart with `split` and watch them with `validated_on`. More data, `dropout` or `adamw` help.
- **`softmax()` as the last layer with `Loss.CrossEntropy`**: the loss takes it again, and learning is slow. Leave it out.
- **`g.value(g.relu(x))`** is an index error or an old value: `g` is read before the argument changes it. Write `let y = g.relu(x)`, then `g.value(y)`.
- **`cannot call the mutating method 'predict' on an immutable receiver`**: declare the network with `var`.
- **`type mismatch: 'float64' vs 'float32'`**, or `push value must be '[float32]', found '[float64]'`: write `x as nn.Real` for a number of another type.

## See also

[[Tutorial/Training-a-network]], [[Language/Standard-library/Matrix]], [[Language/Standard-library/Random]], [[Language/Modules#packages-dependencies]].
