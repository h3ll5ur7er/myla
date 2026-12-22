# std.algebra

For generic code that needs a zero or a one of a type it doesn't know, such as a sum over any kind of number.

| Trait or function | Gives |
| --- | --- |
| `Zero`: `T.zero()` | what changes nothing when added |
| `One`: `T.one()` | what changes nothing when multiplied; for a vector, all ones |
| `Identity`: `T.identity()` | the matrix or rotation that changes nothing |
| `sum(xs)`, `product(xs)` | the elements of a list added or multiplied; 0 and 1 for an empty list |

They are called on the type, `int.zero()`, `Vec3.zero()`, `Mat4.identity()`, or on a type parameter with the bound, `T: Zero`. All number types have `Zero` and `One`; vectors, matrices and quaternions have theirs.

```myla
import std.algebra as algebra
from std.algebra import Zero

fun total<T: Add + Zero>(xs: [T]) -> T {
    var acc = T.zero()
    for x in xs {
        acc = acc + x
    }
    return acc
}

fun main() {
    print(total([1, 2, 3]))
    print(total([0.5, 0.25]))
    print(algebra.product([2.0, 3.0, 4.0]))
    print(uint8.one())
}
// output:
// 6
// 0.75
// 24
// 1
```

## Pitfalls

- **`0.zero()`** doesn't work: it is called on the type, `int.zero()`.
- **A `zero` of your own for `int`** collides with this module's: `duplicate method`.

## See also

[[Language/Methods-and-traits#functions-without-self]], [[Language/Generics]], [[Language/Standard-library/Vector]].
