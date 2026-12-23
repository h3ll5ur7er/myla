title: Shadow Clone Jutsu: Functions
emoji: 🍥
tagline: Write your own functions, let them call themselves, and pass them around. Believe it!

A ninja learns a technique once and uses it everywhere. A function is the same: a piece of code with a name, written once, called as often as you like.

- `fun area(w: int, h: int) -> int { … }` has two parameters and gives back an `int`.
- `return` gives the result back. Every way through the function needs one.
- A parameter can have a default: `level: int = 1`.
- A function can call itself. That is **recursion**, a shadow clone summoning another.
- A function is also a value: `(x: int) => x * 2` is a small one without a name, a **lambda**.

Read along: [[Tutorial/Functions]], then [[Tutorial/Functions-as-values]] for the last exercises. The full rules: [[Language/Functions-and-closures]]. Dattebayo!
