# Language

The reference for the Myla language: every construct, how it is written, what it does and what goes wrong. It is for looking things up. To learn Myla step by step, start with the [[Tutorial]].

[SUBPAGES]

## Myla in a page

```myla
struct Item {
    name: str,
    price: float,
}

enum Discount {
    None,
    Percent(float),
}

fun total(items: [Item], discount: Discount) -> float {
    var sum = 0.0
    for item in items {
        sum += item.price
    }
    return match discount {
        .None => sum
        .Percent(p) => sum * (1.0 - p / 100.0)
    }
}

fun main() {
    let items = [Item { name: "tea", price: 4.0 }, Item { name: "cup", price: 6.0 }]
    let sum = total(items, .Percent(10.0))
    print(f"{items.len()} items cost {sum:.2}")
}
// output:
// 2 items cost 9.00
```

- **Types are checked before the program runs.** You write the types of parameters, results and fields; for variables they are worked out from the value.
- **Nothing converts by itself.** An `int` and a `float` don't add; write `n as float`.
- **`let` can't change, `var` can.** That holds for everything inside the value too.
- **Assigning copies.** `let b = a` gives an independent value, for structs, lists and maps as well. There are no references and no `null`.
- **A new line ends a statement.** Braces group statements; indentation doesn't matter.
- **Errors are values.** A function that can fail returns an `Option` or a `Result`; `?` passes the failure on. There are no exceptions.
- **Overflow is caught.** Under `myla run` and `myla test`, a number that gets too big stops the program with an error.

## Pages

| Page | Look there for |
| --- | --- |
| [[Language/Lexical-structure]] | Comments, names, keywords, how numbers, characters and text are written, when a line continues |
| [[Language/Types]] | Every built-in type, aliases, tuples, what can be compared or printed |
| [[Language/Expressions-and-operators]] | Operators and their precedence, conversions with `as`, pipelines, `?` |
| [[Language/Statements]] | `let` and `var`, assignment, `if`, loops, `return`, `defer`, `become`, the entry point |
| [[Language/Structs-enums-and-match]] | Your own types, patterns, `match` |
| [[Language/Functions-and-closures]] | Functions, default and named arguments, lambdas, trailing blocks |
| [[Language/Collections-and-strings]] | Lists, maps, slices, strings, formatting |
| [[Language/Methods-and-traits]] | `impl`, traits, async methods, trait objects (`any Shape`), operators for your types, `#derive`, iterators |
| [[Language/Generics]] | Functions and types that work with any type |
| [[Language/Modules]] | Splitting a program into files, `pub`, `priv`, packages |
| [[Language/Attributes-and-testing]] | `#test`, `#derive` and the other attributes, constants, runtime errors, warnings |
| [[Language/Concurrency]] | `async`, `await`, tasks, actors, channels, `become await` |
| [[Language/Targets]] | Linux, Windows and WebAssembly: what works where |
| [[Language/UI-library]] | Programs with a window |
| [[Language/Neural-networks]] | Programs that learn from examples |
| [[Language/Standard-library]] | The built-in functions and every module of the library |
| [[Language/Grammar]] | The exact syntax in EBNF |
| [[Language/Glossary]] | What the words in these pages mean |

## Reading an error message

```text
type error: unknown name 'cuont'
  --> shop.my:3:11
  |
3 |     print(cuont)
  |           ^^^^^
help: did you mean 'count'?
```

The first line says what is wrong, the second where (file, line, column), and the carets mark the place. A `note` adds a fact, a `help` a fix. `parse error` means the text isn't valid Myla, `type error` that the values don't fit together, `runtime error` that the running program had to stop.
