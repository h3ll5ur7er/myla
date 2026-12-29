# Glossary

What the words in these pages mean, in short. Each links to where it is explained.

[TOC]

## A to C

- **Actor**: an object that several tasks can share; it serves one call at a time. [[Language/Concurrency#actors]]
- **Argument**: a value given to a function in a call: the `3` in `square(3)`.
- **Arm**: one `pattern => result` line of a `match`.
- **Assignment**: giving a variable a new value: `x = 5`.
- **Async function**: a function that can pause while it waits; called with `await`. [[Language/Concurrency]]
- **Attribute**: a note above a declaration, such as `#test`. [[Language/Attributes-and-testing]]
- **Binding**: a name for a value, made by `let` or `var`; also a name in a pattern.
- **Block**: the statements between `{` and `}`.
- **Bound**: what a type parameter must be able to do: `T: Ord`. [[Language/Methods-and-traits#bounds]]
- **Byte**: a number from 0 to 255 (`uint8`), the unit of files and memory. A character of a string takes one to four.
- **Capture**: a lambda's copy of a variable from around it.
- **Cast**: turning a number into another type with `as`.
- **Channel**: a queue through which tasks send values.
- **Closure**: a lambda together with the values it captured.
- **Compile**: to turn source text into a program the machine runs. `myla build` does it, and `myla run` before it runs.
- **Condition**: a `bool` that decides: `n > 3`.
- **Constant**: a value fixed for the whole program: `const MAX: int = 10`.

## D to I

- **Declaration**: what introduces a name: a function, a struct, a constant, an import.
- **Derive**: to have a trait's code written for you: `#derive(Eq)`.
- **Entry point**: where the program starts, `fun main()`.
- **Enum**: a type whose values are one of several variants. [[Language/Structs-enums-and-match#enums]]
- **Expression**: code that gives a value: `2 + 3`, `name.len()`.
- **f-string**: text with values put in: `f"{n} items"`.
- **Field**: a named part of a struct.
- **Function**: a named piece of code that takes values and may give one back.
- **Generic**: working with any type, through type parameters. [[Language/Generics]]
- **Guard**: the `if` condition of a match arm.
- **Handle**: a small value that stands for something shared, such as an actor or an open file. Copies stand for the same thing.
- **Hole**: a `{ }` in an f-string.
- **Immutable**: not changeable. What `let` names is immutable.
- **Import**: making names of another file or library usable here.
- **Index**: the position in a list, counted from 0.
- **Interpret**: to run a program directly from its text, without building it: `myla interp`.
- **Iterator**: a value that gives one element after the other. [[Language/Methods-and-traits#iterators]]

## J to P

- **Key**: what a map finds a value by.
- **Lambda**: a function without a name: `(x) => x + 1`.
- **Literal**: a value written directly in the code: `42`, `"hi"`, `[1, 2]`.
- **Loop**: code that repeats: `for`, `while`.
- **Map**: a collection of keys with their values.
- **Method**: a function called on a value: `xs.push(1)`.
- **Module**: one `.my` file. [[Language/Modules]]
- **Mutable**: changeable. What `var` names is mutable.
- **Object**: see *trait object*.
- **Overflow**: a result too big for its type.
- **Package**: a folder of modules other programs can use.
- **Panic**: to stop the program with a message.
- **Parameter**: a name a function gives to what it receives: the `n` in `fun square(n: int)`.
- **Parse**: to read text into a structured value, such as `"42"` into 42.
- **Partial application**: a call with open places, giving a function: `add(_, 1)`.
- **Pattern**: the shape a `match` compares with: `Some(x)`.
- **Payload**: the values an enum's variant carries.
- **Prelude**: the names every program has without an import.

## R to Z

- **Recursion**: a function calling itself.
- **Runtime error**: a failure while the program runs. [[Language/Attributes-and-testing#runtime-errors]]
- **Scope**: the part of the code where a name can be used.
- **Slice**: a part of a list or string: `xs[1:3]`.
- **Standard library**: the modules that come with Myla. [[Language/Standard-library]]
- **Statement**: one step of a function, usually a line.
- **Struct**: a type with named fields. [[Language/Structs-enums-and-match#structs]]
- **Tail call**: a call that is the last thing a function does. `become` makes one without using up the stack. [[Language/Statements#become]]
- **Target**: the kind of machine a program is built for.
- **Task**: a piece of work that runs beside others.
- **Trait**: a list of methods that several types can have. [[Language/Methods-and-traits#traits]]
- **Trait object**: a value of any type that has a trait, of the type `any Shape`. [[Language/Methods-and-traits#trait-objects]]
- **Tuple**: a few values in one, without names: `(1, "a")`.
- **Type**: what kind of value something is, and what can be done with it. [[Language/Types]]
- **Type annotation**: a written type: the `: int` in `let n: int = 1`.
- **Type inference**: working out a type from the value.
- **Type parameter**: a placeholder for a type: the `T` in `fun last<T>(xs: [T])`.
- **Unit**: the value `()`, when there is nothing to give.
- **Value semantics**: assigning or passing a value copies it.
- **Variable**: a name for a value that can change, made by `var`; loosely, any binding.
- **Variant**: one of the kinds of an enum.
