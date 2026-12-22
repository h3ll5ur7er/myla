# Training a network

A neural network is a function you don't write yourself. You show it examples, questions with their answers, and it adjusts its numbers until its answers come close. In this lesson you train one to tell two kinds of points apart, look at how it does on points it has never seen, and save it.

The package `nn` does the work. It lies in the folder `lib/nn` of Myla's repository; name it when you run a program:

```bash
myla run points.my --package nn=path/to/myla/lib/nn
```

## The question

Points on a square. Those near the middle belong to class 1, the others to class 0. A rule for that is easy to write, which makes it easy to see whether the network finds it.

```myla
import nn as nn
import std.random as random

fun points(n: int, seed: uint64) -> nn.Dataset {
    var rng = random.seeded(seed)
    var places: [[nn.Real]] = []
    var classes: [int] = []
    for i in 0..n {
        let x = rng.float() * 2.0 - 1.0
        let y = rng.float() * 2.0 - 1.0
        places.push([x, y])
        classes.push(if x * x + y * y < 0.4 { 1 } else { 0 })
    }
    return nn.classified(places, classes)
}

fun main() {
    let data = points(100, 1)
    print(f"{data.len()} points")
}
// output:
// 100 points
```

`classified` puts the questions (`places`, two numbers each) and the answers (`classes`) together.

## The network

```myla
import nn as nn

fun main() {
    let net = nn.sequential([2], [
        nn.dense(12),
        nn.tanh(),
        nn.dense(2),
    ], 1)
    print(net.summary())
}
// output:
// 0  dense(12): [2] -> [12], 36 parameters
// 1  tanh: [12] -> [12], 0 parameters
// 2  dense(2): [12] -> [2], 26 parameters
// 62 parameters
```

Read it from top to bottom:

- `[2]` is the shape of a question: two numbers.
- `dense(12)` makes twelve new numbers. Each is the two inputs times two weights, plus a third number, the bias. Those 36 numbers are what training changes.
- `tanh()` bends them. Without a bend in between, two dense layers could do no more than one, which can only draw a straight line.
- `dense(2)` gives a score for each class. The larger one is the answer.

The `1` at the end is the seed. The weights start as random numbers, and the seed says which.

## Training

```myla
import nn as nn
import std.random as random

fun points(n: int, seed: uint64) -> nn.Dataset {
    var rng = random.seeded(seed)
    var places: [[nn.Real]] = []
    var classes: [int] = []
    for i in 0..n {
        let x = rng.float() * 2.0 - 1.0
        let y = rng.float() * 2.0 - 1.0
        places.push([x, y])
        classes.push(if x * x + y * y < 0.4 { 1 } else { 0 })
    }
    return nn.classified(places, classes)
}

fun main() {
    var net = nn.sequential([2], [nn.dense(12), nn.tanh(), nn.dense(2)], 1)
    let how = nn.training(40, 10, nn.adam(0.03), nn.Loss.CrossEntropy)
    net.fit(points(100, 1), how.watched((e) => {
        if e.number % 10 == 0 { print(e.line()) }
        return true
    }))

    let score = net.evaluate(points(200, 2), nn.Loss.CrossEntropy)
    print(f"right for {score.accuracy * 100.0:.0}% of 200 new points")
    print(f"the middle is class {net.classify([0.0, 0.0])}, a corner class {net.classify([0.9, 0.9])}")
}
// output:
// epoch 10: loss 0.6421
// epoch 20: loss 0.4420
// epoch 30: loss 0.2858
// epoch 40: loss 0.1745
// right for 97% of 200 new points
// the middle is class 1, a corner class 0
```

`training` has four parts:

- **40 epochs**: 40 times through all the points.
- **10 points a batch**: after every ten points the weights change once.
- **`adam(0.03)`**: how they change. For each weight the network knows in which direction the loss gets smaller, its gradient; `adam` takes a step that way, and 0.03 says how large.
- **`Loss.CrossEntropy`**: what should get smaller. It is large when the network is sure of the wrong class, near 0 when it is sure of the right one.

`fit` calls the function you give to `watched` after each epoch. The loss falls: it learns.

`evaluate` asks about points it hasn't seen. That is the number that counts. A network can learn its examples by heart and still know nothing else.

## Keeping it

```myla fragment
match net.save("points.safetensors") {
    Ok(()) => print("saved")
    Err(e) => print(f"can't save: {e}")
}
```

The file holds the weights, not the layers. To use it, make the same network and call `net.load("points.safetensors")`.

## Try it

1. Take the `tanh()` out. How many points does it get right, and why?
2. Train for 5 epochs, then for 200. What happens to the loss, and what to the new points?

<details>
<summary>Solutions</summary>

1. About as many as there are points outside the middle: without the bend the network can only cut the square with a straight line, and no line puts the middle on one side.
2. After 5 epochs it has only begun. After 200 the loss is far smaller, while the new points hardly get better: what is left are points right at the edge of the circle, for which 100 examples don't say enough.

</details>

## Common mistakes

- **`cannot resolve import 'nn'`**: the package isn't named. Add `--package nn=…/lib/nn`.
- **`cannot call the mutating method 'fit' on an immutable receiver`**: `let net`. Training changes the network, so write `var net`.
- **`runtime error: a sample has 3 numbers, the network takes [2], 2 numbers`**: the shape given to `sequential` isn't that of your samples.
- **The loss stays where it started**: try a rate ten times larger or smaller.

## Summary

- A network is a list of layers, each making new numbers from the ones before.
- `fit` changes the weights so that the loss on your examples gets smaller.
- Judge it by examples it didn't learn from.
- The same seed gives the same network.

## Look it up

[[Language/Neural-networks]] has every layer, loss and optimizer. The repository's `examples/neural_networks` has larger programs: a network that reads drawn digits, one that learns a rhyme letter by letter, and one for the handwritten digits of MNIST.

This was the last lesson. From here: the [[Language]] reference, the [[Language/Standard-library]], and the example programs listed in [[Getting started#the-examples-in-reading-order]].
