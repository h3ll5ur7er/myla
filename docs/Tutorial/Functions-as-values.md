# Functions as values

Chapter 6 of the [[Tutorial]].

## Lambdas and closures

```myla
fun apply_twice(f: (int) -> int, x: int) -> int {
    return f(f(x))
}

fun adder(k: int) -> (int) -> int {
    return (x: int) => x + k
}

fun main() {
    print(apply_twice((x: int) => x * 3, 2))
    let add5 = adder(5)
    print(add5(10))
    print(apply_twice(add5, 0))
}
// output:
// 18
// 15
// 10
```

- A lambda is `(params) => expression`, or `(params) => { …; return v }` for a body of statements. The parentheses are always there.
- `(int) -> int` is the type of a function from `int` to `int`.
- A lambda captures the values it uses by copy: `adder(5)` keeps its own `k`. A captured variable can't be changed inside.

## Pipelines

```myla
fun double(x: int) -> int {
    return 2 * x
}

fun clamp(x: int, lo: int, hi: int) -> int {
    if x < lo { return lo }
    if x > hi { return hi }
    return x
}

fun main() {
    print(7 |> double |> clamp(0, 10))
    let to_ten = clamp(_, 0, 10)
    print(to_ten(25))
    let both = double >> to_ten
    print(both(3))
}
// output:
// 10
// 10
// 6
```

- `x |> f(y)` is `f(x, y)`: data flows left to right.
- `clamp(_, 0, 10)` fills some arguments now and leaves the `_` for later (partial application).
- `f >> g` composes: first `f`, then `g`.

## On lists

```myla
fun main() {
    let words = ["pear", "fig", "banana"]
    let lengths = words.map<int>((w: str) => w.len())
    print(lengths[2])
    let long = words.filter((w: str) => w.len() > 3)
    print(long.len())
    let total = lengths.fold(0, (acc: int, n: int) => acc + n)
    print(total)
}
// output:
// 6
// 2
// 13
```

`map<U>` names the element type of its result after the method's name; `filter` and `fold` need none.

Next: [[Tutorial/Generics-and-traits]].
