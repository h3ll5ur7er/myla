# std.linalg.algebra

For generic code that needs a zero or a one of a type it doesn't know, such as a sum over any kind of number.

```myla
from std.linalg.algebra import Zero

fun total<T: Add + Zero>(xs: [T]) -> T {
    var sum = T.zero()
    for x in xs { sum = sum + x }
    return sum
}

fun main() {
    print(total([1, 2, 3]))
    print(total([0.5, 0.25]))
}
// output:
// 6
// 0.75
```

[TOC]

## Traits

| Trait | Function | Gives |
| --- | --- | --- |
| `Zero` | `T.zero()` | what changes nothing when added |
| `One` | `T.one()` | what changes nothing when multiplied; for a vector, all ones |
| `Identity` | `T.identity()` | the matrix or rotation that changes nothing |

They are called on a type: `int.zero()`, `Vec3.one()`, `Mat4.identity()`, or `T.zero()` in a function with `T: Zero`.

All number types have `Zero` and `One`. So have the types of [[Language/Standard-library/Vector]]; those of [[Language/Standard-library/Matrix]] have `Zero` and `Identity`, and `Quat` has `Identity`.

## Functions

| Function | Gives |
| --- | --- |
| `sum<T: Add + Zero>(xs: [T]) -> T` | the items added; zero for an empty list |
| `product<T: Mul + One>(xs: [T]) -> T` | the items multiplied; one for an empty list |

## Pitfalls

- **`0.zero()`** doesn't work: it is called on the type, `int.zero()`.
- **A `zero` of your own for `int`** collides with this module's: `duplicate method`.

## See also

[[Language/Methods-and-traits#functions-without-self]], [[Language/Generics]], [[Language/Standard-library/Vector]].
