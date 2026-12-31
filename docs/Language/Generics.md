# Generics

A generic function or type works with values of any type. Instead of a fixed type it has a **type parameter**, a placeholder such as `T`, which each use fills in. `[T]`, `Option<T>` and `sorted()` are generic; you can write your own.

[TOC]

## Generic functions

```myla
fun last_of<T>(xs: [T], default: T) -> T {
    if xs.len() == 0 { return default }
    return xs[^1]
}

fun main() {
    print(last_of([1, 2, 3], 0))
    print(last_of(["a", "b"], ""))
    let none: [int] = []
    print(last_of(none, -1))
}
// output:
// 3
// b
// -1
```

The type parameters stand in `< >` after the name. Inside, a `T` can be kept, passed on and returned. To compare, add or print it, `T` needs a **bound**:

```myla
fun largest<T: Ord>(xs: [T]) -> T {
    var best = xs[0]
    for x in xs {
        if x > best { best = x }
    }
    return best
}

fun main() {
    print(largest([3, 9, 4]))
    print(largest(["kiwi", "plum", "fig"]))
}
// output:
// 9
// plum
```

A generic function is checked once, where you write it, and only its bounds count there: a `>` on a `T` without `Ord` is an error even if every call passes numbers, and even if nothing calls the function.

```myla error
fun largest<T>(xs: [T]) -> T {
    var best = xs[0]
    for x in xs {
        if x > best { best = x }
    }
    return best
}
```

The message points at the `>`: `operator '>' on a value of type parameter 'T' requires the bound 'T: Ord'`. Once the function is right, a call can only go wrong at the call: `largest` with a list of a struct without `Ord` is reported there, `type 'P' does not satisfy the bound 'T: Ord' required by 'largest'`.

All bounds are on [[Language/Methods-and-traits#bounds]].

In each call, `T` is one type. For values of different types together, such as a list of different shapes, use a trait object, `[any Shape]`: [[Language/Methods-and-traits#trait-objects]].

## Generic types

```myla
struct Pair<A, B> {
    first: A,
    second: B,
}

impl<A, B> Pair<A, B> {
    fun swapped(self) -> Pair<B, A> {
        return Pair { first: self.second, second: self.first }
    }
}

enum Tree<T> {
    Leaf,
    Node(Tree<T>, T, Tree<T>),
}

fun size<T>(t: Tree<T>) -> int {
    return match t {
        Leaf => 0
        Node(left, _, right) => size(left) + 1 + size(right)
    }
}

fun main() {
    let p = Pair { first: 1, second: "one" }.swapped()
    print(f"{p.first} {p.second}")
    let t: Tree<int> = Tree.Node(Tree.Leaf, 5, Tree.Leaf)
    print(size(t))
}
// output:
// one 1
// 1
```

- As a type, write the arguments: `Pair<int, str>`. In a literal, leave them out.
- An `impl` for a generic type covers all of its forms: `impl<T> Box<T>`, not `impl Box<int>`. Methods that need more get an `impl` with a bound: `impl<T: Add> Box<T> { … }`.
- Bounds go on functions and `impl` blocks, not on the type's declaration.
- Traits and actors can be generic too.

## Type arguments

Usually the type arguments are worked out for you:

1. from the arguments, left to right: in `last_of([1, 2], 0)` the list says that `T` is `int`;
2. from what is expected: `let xs: [int] = empty()`, a parameter, a `return`, a field.

When neither says it, write them between the name and the parentheses:

```myla
fun empty<T>() -> [T] {
    return []
}

fun main() {
    let a: [int] = empty()
    let b = empty<str>()
    print(a.len() + b.len())
    let words = [1, 2].map<str>((n) => f"#{n}")
    print(words[1])
}
// output:
// 0
// #2
```

- A lambda's parameter types come from the arguments before it: `xs.map((x) => x + 1)` needs none.
- The first argument decides: with `big: int64`, `max_of(big, 1)` works and `max_of(1, big)` doesn't.
- The elements of a list and the branches of an `if` or `match` help each other: `[None, Some(2)]` is a list of `Option<int>`.

## Defaults

A parameter whose type is a type parameter can have a default. When a call leaves the argument out, the type parameter is the default's type:

```myla
trait Labelled {
    fun shown(self) -> str
}

impl Labelled for str {
    fun shown(self) -> str { return self }
}

impl Labelled for int {
    fun shown(self) -> str { return f"no. {self}" }
}

fun progress<L: Labelled>(percent: int, label: L = "working") -> str {
    return f"{label.shown()}: {percent} %"
}

fun main() {
    print(progress(10))
    print(progress(20, "copying"))
    print(progress(30, label: 4))
}
// output:
// working: 10 %
// copying: 20 %
// no. 4: 30 %
```

- The default's type must meet the bounds of the type parameter.
- What the call expects doesn't change it: with `fun start<N>(n: N = 0) -> N`, `let x: int64 = start()` is an error, as `0` alone is an `int`. Pass the argument: `start(0i64)`.
- The type parameter may be the type of this one parameter only. In `fun larger<T: Ord>(a: T, b: T = 0)` both `a` and the default would say what `T` is: `parameter 'b' can't have a default: its type 'T' is in the type of 'a' too, which may fix it otherwise`.
- In a method, a type parameter of the `impl` can't get its type from a default: the value the method is called on says it.

## Limits

- A generic function can't be used as a value or partially applied. Wrap it in a lambda.
- `#test` and `#main` don't work on generic functions. Test one through a small function that isn't generic, or a test function.
- A generic function may not call itself with an ever larger type (`grow<T>` calling `grow<[T]>`): `the instances of 'grow' nest without end`.
- In a list or tuple literal, `[pair<int, str>(1, "a")]` is read as two comparisons, because of the comma. Put the call in a `let` first.

## Pitfalls

- **Different types for one `T`**: with `fun largest<S: Shape>(xs: [S])`, `largest([square, circle])` is a `type mismatch`. Give the list its type first: `let xs: [any Shape] = [square, circle]`.
- **`mk::<int>()`**: `expected newline, ';' or '}', found ':'`. Write `mk<int>()`.
- **`let x = mk()`** with nothing to go by: `cannot infer type parameter(s) T for 'mk' from the arguments; add a type annotation to guide inference`.
- **`print(x)` of a `T`**: `print() cannot print a value of type 'T'`. Add the bound `T: Format`.
- **`struct Box<T: Add>`**: `type-parameter bounds are not supported on a struct`. Put the bound on the `impl`.
- **`Box<int> { value: 1 }`**: a literal takes no type arguments. Write `Box { value: 1 }`, and annotate the variable if needed.
- **A type that lacks the bound**: `type 'P' does not satisfy the bound 'T: Ord' required by 'big'`. Implement the trait for it.

## See also

[[Language/Methods-and-traits]], [[Language/Types]], the lessons [[Tutorial/Generics-and-traits]] and [[Tutorial/Values-of-different-types]].
