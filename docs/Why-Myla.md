# Why Myla

What Myla is good for, what it does differently, and when to choose something else. To learn it, start with the [[Tutorial]].

[TOC]

## What it is for

Programs you want to be able to trust and understand: command-line tools, small servers, puzzles and simulations, tools that read and write files, programs with a window. One person can know the whole language. A finished program is one file that needs nothing else installed.

## Mistakes show before the program runs

Myla checks the whole program first:

- Texts, numbers and your own types can't be mixed up. Nothing converts by itself.
- A value that may be missing is an `Option`, an operation that may fail gives a `Result`. You have to look, so there is no "null pointer" and no forgotten error.
- A `match` must cover every case. Add a case to an enum, and Myla shows every place that has to know about it.
- A function that promises a result must return one on every way.

What can only be seen while the program runs stops it at once, with the place: a position outside a list, a division by zero, a number too big for its type. It doesn't go on with a wrong value.

## Values behave like numbers

When you assign a list or a struct, you get an independent copy, just as with a number. A function can't change your data unless its method says so, and what `let` names never changes. There are no references to keep in mind. The copies are cheap: Myla copies the content only when one of them is changed.

## Try quickly, ship one file

`myla run` starts a program at once. `myla build` makes a file for the machine, for another system, or for the web. Tests stand next to the code and run with `myla test`. All of them do the same thing with the same program.

## Several things at once, without the usual traps

Tasks run on all processors. They get copies of values, so two of them can't spoil each other's data; what they share is an actor, which serves one call at a time. No task outlives the function that started it.

## Everything is included

Myla brings its library with it: text, files, JSON, dates, the network, pictures, windows. A project uses other packages by a folder or a Git address; there is no central registry.

## What Myla is not

- **Not for the lowest level**: there are no raw pointers and no manual memory management, and C libraries can't be called.
- **Not finished**: the language still changes between versions.
- **Not big**: there are few ready-made packages, and few people to ask.
- **Not encrypted networking**: `https` isn't available yet.
- **Not Rust, Swift or Python with other keywords**: code that looks right in one of them usually needs changes. The "Pitfalls" at the end of each reference page say which.

## See also

[[Getting started]], [[Tutorial]], [[Language]].
