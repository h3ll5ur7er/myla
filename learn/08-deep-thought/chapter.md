title: Deep Thought: Tests, Tasks and JSON
emoji: 🧠
tagline: Write tests, do several things at once, read and write data. Seven and a half million years in the making.

This chapter turns exercises into programs: they are tested, they do several things at the same time, and they talk to others.

- `#test(3, 4)[7]` above a function is a test. This time you write them.
- An `async fun` can wait. `await f()` calls it and waits for the result; only an `async fun` can do that, so `main` becomes `async fun main()`.
- `async let x = f()` starts `f` as a **task** beside the rest; `await x` waits for it.
- An `actor` is shared by several tasks and serves one call at a time: `await lab.ask()`.
- `#derive(Json)` above a struct lets `std.data.json` write it as text and read it back.

Read along: [[Tutorial/Testing]], [[Tutorial/Concurrency]], [[Tutorial/Standard-library-tour]]. The full rules: [[Language/Attributes-and-testing]], [[Language/Concurrency]], [[Language/Standard-library/Json]]. The answer is coming. You may not like it.
