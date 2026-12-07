# Why Myla

What Myla is for and why it is built the way it is. The rules themselves are on [[Language]]; the reason for each is a numbered decision on [[Project/Decisions]]. To learn the language, start with the [[Tutorial]].

[TOC]

## The idea

A small language that a person can hold in their head, whose programs mean one thing, and whose whole toolchain can be read, built and changed by one person on an ordinary machine. Myla borrows freely (enums and `match` and traits from Rust, actors and `async let` from Swift, imports and f-strings from Python) and leaves out what makes those languages large: references and lifetimes, inheritance, exceptions, macros, implicit conversions.

## Values, not references

Every value in Myla is a value: assigning a struct or a list copies it, as far as the program can tell. There is no aliasing to reason about, no borrow checker to satisfy, no `null`. A function can't change its caller's data unless it says so (`var self`), and `let` is immutable all the way down. Underneath, lists and strings are copied only when a shared one is written (copy-on-write), so the model costs little.

What would be a pointer elsewhere is a value with a meaning: an `Option<T>` where a value may be missing, a `Result<T, E>` where an operation may fail, an index into a list where one thing names another.

## Mistakes caught before the program runs

The checker does the work it can do cheaply and completely:

- Types are static and inferred inside functions; nothing converts by itself (an `int64` and an `int` don't mix without `as`, an integer literal never becomes a float).
- A `match` must cover every case, nested patterns included; adding a variant shows every place that forgot it.
- A function that returns a value must return on every path; a closure can't change what it captured.
- An actor's state is reached only through its own methods, and a warning flags state checked before an `await` and changed after it (D95).

What the checker can't know, the runtime checks and reports with the position: an index out of bounds, a missing map key, an integer overflow (D175), a division by zero. A program stops at its first such error instead of going on with a wrong value.

## One meaning, two ways to run

`myla interp` interprets a program at once; `myla build` compiles it to a native binary, and `myla run` builds it (once, into a cache) and runs it. Both are the same front end, and the test suites hold them to printing the same thing for every program (the interpreter is the reference for native code, D101, [[Development/Conventions]]). So a program can be developed in the interpreter and shipped as a binary without a second set of rules.

## Few dependencies

The toolchain bootstraps from a committed seed with GNU `as` and `ld` alone (D101, D127), in about twenty seconds. A native program is a static binary without libc on Linux, or a console program that links only the system's DLLs on Windows; another target needs clang and lld. The tests need Python's standard library and nothing else. Nothing is downloaded to build or to run.

## Self-hosted

The compiler, the interpreter, the language server, the REPL, the project tool and the grammar generator are written in Myla, and the compiler compiles itself to a byte-identical fixed point ([[Development/Bootstrap]]). That keeps the language honest: every feature has been used in a large program before anyone else meets it, and what is awkward to write in Myla shows up in Myla's own code first.

## Concurrency without shared mutable state

Tasks (`async`, `await`, `async let`) are structured: a scope waits for the tasks it started, and a failure in one ends the program (D89 to D97). Values cross between tasks as copies, so two tasks never write one value; what they share is an actor, whose methods run one at a time. Native code runs tasks in parallel on every CPU, and the interpreter runs the same program one task at a time.

## What Myla is not

- Not a systems language: there are no raw pointers, no manual memory management, and the C interface is still being designed.
- Not finished: the language still changes (each change is a numbered decision), and its standard library grows with the programs written in it.
- Not Rust or Swift with other keywords: code that looks right in either usually isn't Myla. The [[Tutorial]] shows the differences as they come.
