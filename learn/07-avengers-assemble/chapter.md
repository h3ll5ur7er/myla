title: Avengers, Assemble: Traits and Generics
emoji: 🛡️
tagline: One function for many types, and operators for your own. Earth's mightiest abstractions.

Different heroes, one team. A **trait** says what a type can do, and **generic** code works with every type that can do it.

- `trait Hero { fun name(self) -> str }` lists methods. `impl Hero for Thor { … }` provides them for one type.
- `fun assemble<T: Hero>(h: T)` works for every type `T` that is a `Hero`. The part after the colon is called a bound.
- Structs can be generic too: `struct Pair<T> { first: T, second: T }` holds two values of any one type.
- Operators are traits: `impl Add for Power` gives `a + b`, `impl Mul<int> for Power` gives `p * 3`.

Read along: [[Tutorial/Generics-and-traits]]. The full rules: [[Language/Methods-and-traits]], [[Language/Generics]]. Whatever it takes.
