title: Infinity Stones: Lists, Maps and Text
emoji: 💎
tagline: Keep many values together, count them, change them. Collect all six.

One variable holds one value. A **list** holds many in order, a **map** finds a value by its key.

- `[1, 2, 3]` is a list of type `[int]`. `xs[0]` is its first element, `xs.len()` the number of elements, `xs.push(v)` adds one.
- `for x in xs { … }` visits the elements.
- Assigning or passing a list copies it. A parameter can't be changed, so copy it into a `var` first.
- `xs.filter(f)` keeps some elements, `xs.map(f)` changes each. They take a function, such as `(x: int) => x > 0`.
- `["a": 1]` is a map of type `[str: int]`. `m[k] = v` stores, `m.get_or(k, 0)` reads with a default.
- Text can be cut up with `split` and put together with `join`.

Read along: [[Tutorial/Lists]], [[Tutorial/Maps-and-sets]]. All methods: [[Language/Standard-library/List]], [[Language/Standard-library/Map]], [[Language/Standard-library/Str]]. Perfectly balanced, as all things should be.
