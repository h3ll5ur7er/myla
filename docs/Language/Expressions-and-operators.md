# Expressions and operators

An expression is a piece of code that gives a value: `2`, `a + b`, `name.len()`, `if ok { 1 } else { 0 }`. This page lists the operators, how they combine, and how to convert values.

[TOC]

## Operators

```myla
fun main() {
    print(7 / 2)              // whole numbers divide without a fraction
    print(7 % 2)              // the remainder
    print(7.0 / 2.0)
    print("Hello, " + "Ada")  // + joins strings
    print(3 < 5 && !(2 == 3))
    print(6 & 3)              // bit by bit
}
// output:
// 3
// 1
// 3.5
// Hello, Ada
// true
// 2
```

| Operators | On | Gives |
| --- | --- | --- |
| `+` `-` `*` `/` `%` | two numbers of the same type | that type |
| `+` | two `str` | the joined `str` |
| `-x` | a number | the negative |
| `==` `!=` | two values of one type that has `==` ([[Language/Types#equality-and-printing-by-type]]) | `bool` |
| `<` `<=` `>` `>=` | two numbers, two `char`, two `str`, or types with `Ord` | `bool` |
| `&&` `\|\|` `!` | `bool`: and, or, not | `bool` |
| `&` `\|` `^` `~` | integers: bitwise and, or, exclusive or, not | that type |
| `<<` `>>` | an integer and the number of places to shift | the left type |
| `\|>` `>>` `_` | functions, see [below](#pipelines-composition-partial-application) | |

Your own structs and enums can have operators too ([[Language/Methods-and-traits#operator-overloading]]).

## Precedence

From the loosest to the tightest. Operators of one row are read from left to right.

| Level | Operators |
| --- | --- |
| 1 | `\|>` |
| 2 | `\|\|` |
| 3 | `&&` |
| 4 | `==` `!=` |
| 5 | `<` `<=` `>` `>=` |
| 6 | `\|` |
| 7 | `^` |
| 8 | `&` |
| 9 | `<<` `>>` |
| 10 | `+` `-` |
| 11 | `*` `/` `%` |
| 12 | `as` |
| 13 | `-x` `!x` `~x` |
| 14 | `f(…)` `x[i]` `x.f` `t.0` `x?` |

So `a + b * c` is `a + (b * c)`, `a & b == c` is `(a & b) == c` (other than in C), and `-x as int64` is `(-x) as int64`. When in doubt, write parentheses.

## Typing rules

Both sides of an operator have the same type; nothing is converted for you. A literal takes the type of the other side: with `big: int64`, both `big + 1` and `1 + big` work.

### Division

- Between integers, `/` cuts off the fraction, toward zero: `-7 / 2` is `-3`. `%` has the sign of the left side: `-7 % 2` is `-1`.
- Dividing an integer by zero is the runtime error `division by zero`.
- Floats divide by zero without an error: the result is `inf`, `-inf` or `nan`.

### Overflow

A result that doesn't fit its integer type is the runtime error `integer overflow`: under `myla run`, `myla interp`, `myla test`, `myla repl` and in a program built with `myla build --checked`. This includes `0 - 1` in an unsigned type. A plain `myla build` doesn't check: there the number wraps around.

Say it when you want something else, and it holds everywhere:

| To | Write |
| --- | --- |
| wrap around | `a.wrapping_add(b)`, `wrapping_sub`, `wrapping_mul`, `x.wrapping_neg()` |
| find out | `a.checked_add(b)` (an `Option`) and its siblings |
| stop at the limit | `a.saturating_add(b)` and its siblings |

They are methods of every integer type ([[Language/Standard-library/Int]]).

### Shifts

`x << n` and `x >> n` lose the bits that fall out, without an error. `>>` keeps the sign of a signed number. The count must be less than the width of the type, else it is an error: `shift amount out of range`.

### Characters

The distance between two characters is an `int`; a character plus an `int` is a character:

```myla
fun main() {
    print('d' - 'a')
    print('a' + 3)
    var counts = [0, 0, 0]
    for c in "abacab" { counts[c - 'a'] += 1 }
    print(counts[0])
}
// output:
// 3
// d
// 3
```

The character stands on the left (`3 + 'a'` is a number, 100). A result that is no valid character is the runtime error `invalid char`.

## Casts

`x as T` converts a number to another number type, and between integers and `char`:

```myla
fun main() {
    let n = 7
    print(n as float / 2.0)
    print(3.99 as int)
    print(300 as uint8)
    print('A' as int)
    print(66 as char)
}
// output:
// 3.5
// 3
// 44
// 65
// B
```

| From, to | What happens |
| --- | --- |
| integer to integer | keeps the low bits: a value that doesn't fit changes (`300 as uint8` is 44) |
| integer to float | the nearest value the float type has, halfway cases to the even one (`16777217 as float32` is 16777216) |
| float to integer | cuts off the fraction; too large or small gives the type's limit, NaN gives 0 |
| `float64` to `float32` | rounds |
| integer to `char` | the character with that number; an invalid one is a runtime error |
| `char` to integer | the character's number |

`as` doesn't convert text or `bool`. For text to number see [[Language/Standard-library/Num]]; for number to text write `f"{n}"`; for `bool` to number `if b { 1 } else { 0 }`.

`as` binds tighter than `*`: `a * b as float` is `a * (b as float)`.

## Values from if and match

`if` and `match` are expressions when you use their value; each branch gives one, and an `if` needs its `else`:

```myla
fun main() {
    let n = 7
    let kind = if n % 2 == 0 { "even" } else { "odd" }
    let size = match n {
        0 => "none"
        1 | 2 => "few"
        _ => "many"
    }
    print(f"{kind}, {size}")
}
// output:
// odd, many
```

More on [[Language/Statements#if-else]] and [[Language/Structs-enums-and-match#match]].

## The question mark operator

`e?` takes the value out of a `Some` or `Ok`. When `e` is `None` or `Err`, the function returns it at once.

```myla
fun digit(c: uint8) -> Result<int, str> {
    if c >= '0' && c <= '9' {
        return Ok((c - '0') as int)
    }
    return Err("not a digit")
}

fun sum(s: str) -> Result<int, str> {
    let a = digit(s[0])?
    let b = digit(s[1])?
    return Ok(a + b)
}

fun main() {
    for s in ["47", "4x"] {
        match sum(s) {
            Ok(n) => print(n)
            Err(e) => print(e)
        }
    }
}
// output:
// 11
// not a digit
```

- The function must return an `Option` for a `?` on an `Option`, and a `Result` with the same error type for one on a `Result`. Errors aren't converted: use `map_err` from [[Language/Standard-library/Option]].
- Inside a lambda, `?` returns from the lambda. The lambda's result type must be known, so annotate it: `let f: (int) -> Option<int> = (x: int) => Some(half(x)? + 1)`.

## Pipelines, composition, partial application

```myla
fun inc(x: int) -> int { return x + 1 }
fun mul(x: int, k: int) -> int { return x * k }

fun main() {
    print(5 |> inc |> mul(3))   // mul(inc(5), 3)
    let twice = inc >> inc      // first inc, then inc
    let triple = mul(_, 3)      // mul with its first argument left open
    print(twice(1))
    print(triple(4))
}
// output:
// 18
// 3
// 12
```

- `x |> f` is `f(x)`, `x |> f(a, b)` is `f(x, a, b)`. The steps read in the order they happen.
- `f >> g` is a function that calls `f`, then `g` with its result.
- `f(_, 3)` is a function of the arguments marked `_`. The other arguments are evaluated once, right there. Every parameter must be listed. Generic functions can't be partially applied.

## Evaluation order

Everything is evaluated from left to right: operands, arguments, the elements of a literal. `&&` and `||` skip the right side when the left side decides.

- A method's receiver comes before its arguments; `x |> f(y)` evaluates `x` first.
- An assignment evaluates the value first, then the place: in `xs[i()] = v()`, `v` runs before `i`.
- An operand keeps the value it had when it was evaluated, even when a later part of the expression changes the variable.
- Named arguments run in the order of the parameters, not in the order written.

## Pitfalls

- **`a and b`, `not a`**: `expected '{', found 'and'`. Write `a && b`, `!a`.
- **`c ? 1 : 2`** doesn't exist. Write `if c { 1 } else { 2 }`.
- **`x++`**: `expected an expression, found '+'`. Write `x += 1`.
- **`0 < x < 5`** is an error: `type mismatch: 'bool' vs 'int32'`. Write `0 < x && x < 5`.
- **`x as int < 5`**: `expected a type, found '5'`, because `int < …` is read as a generic type. Write `(x as int) < 5`.
- **`7 / 2` is `3`.** For 3.5, divide floats: `7.0 / 2.0`, or `n as float / 2.0`.
- **`"a" + 1`**: `cannot concatenate 'str' with 'int32'`. Write `f"a{1}"`.
- **`a == b` on your own struct**: `operator '==' is not defined for 'P'`. Put `#derive(Eq)` above the struct.

## See also

[[Language/Types]], [[Language/Statements]], [[Language/Standard-library/Math]], the lessons [[Tutorial/Values-and-expressions]] and [[Tutorial/Functions-as-values]].
