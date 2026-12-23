title: The Multiverse: The Standard Library
emoji: 🌀
tagline: Sorting, searching, formatting, sets and iterators, one universe at a time.

Much of what you need has been written already. In this chapter you find it and use it; the standard library is the same in every universe.

- Text: `s.trim()`, `s.to_lower()`, `s.split(",")`, `s.words()`, `s.replace(a, b)`, `s.repeat(n)`.
- Lists: `xs.sorted()`, `xs.reversed()`, the part `xs[:3]`, the last element `xs[^1]`.
- Neat output: `{n:03}` fills with zeros, `{x:.2}` rounds, `{n:x}` is hexadecimal, `{s:>8}` stands on the right.
- Characters: `c.is_alpha()`, `c.is_digit()`, `c.to_lower()`.
- `import std.set as set` brings a module in, which you then use as `set.new<str>()`.
- `std.iter` works through values one at a time, with steps joined by `|>`.

Read along: [[Tutorial/Standard-library-tour]], [[Tutorial/Iterators]]. All of it: [[Language/Standard-library]], [[Language/Collections-and-strings#format-specs]]. Engage.
