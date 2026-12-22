# Enums and match

Lesson 12 of the [[Tutorial]].

A traffic light is red, yellow or green, never anything else. An enum describes such a choice: a type with a fixed set of possible values. Together with `match` it makes sure that you handle every one of them.

## A choice

```myla
enum Light {
    Red,
    Yellow,
    Green,
}

fun advice(light: Light) -> str {
    return match light {
        .Red => "stop"
        .Yellow => "get ready"
        .Green => "go"
    }
}

fun main() {
    let now = Light.Yellow
    print(advice(now))
    print(advice(Light.Green))
}
// output:
// get ready
// go
```

- `enum Light { … }` lists the possible values, called **variants**.
- `Light.Red` is one of them.
- In the `match`, `.Red` is short for `Light.Red`: Myla knows that `light` is a `Light`.

You could use strings, `"red"` and so on. But a string can be anything, `"rde"` included. With an enum, a typing mistake is an error before the program starts.

## Nothing forgotten

Leave out a case:

```myla error
enum Light {
    Red,
    Yellow,
    Green,
}

fun advice(light: Light) -> str {
    return match light {
        .Red => "stop"
        .Green => "go"
    }
}
```

```text
type error: non-exhaustive match on 'Light': missing variant(s) Yellow (add them or a '_' arm)
```

If you add a variant later, Myla shows you every `match` that has to learn about it.

## Variants that carry values

Each variant can bring its own data:

```myla
enum Shape {
    Circle(float),
    Rect(float, float),
    Dot,
}

fun area(shape: Shape) -> float {
    return match shape {
        .Circle(radius) => 3.14 * radius * radius
        .Rect(width, height) => width * height
        .Dot => 0.0
    }
}

fun main() {
    let shapes = [Shape.Circle(1.0), Shape.Rect(2.0, 3.0), Shape.Dot]
    for s in shapes {
        print(f"{area(s):.2}")
    }
}
// output:
// 3.14
// 6.00
// 0.00
```

`Shape.Circle(1.0)` makes a circle that carries its radius. In the `match`, `.Circle(radius)` takes the radius out and names it. This works because only a circle has one: you can't ask a dot for its radius by accident.

A struct has all its parts at once; an enum value is one variant at a time.

## More about patterns

What stands on the left of `=>` is a **pattern**. It can be more precise:

```myla
enum Event {
    Key(char),
    Click(int, int),
    Close,
}

fun react(event: Event) -> str {
    return match event {
        .Key('q') | .Close => "bye"
        .Key(c) if c.is_digit() => f"number {c}"
        .Key(c) => f"letter {c}"
        .Click(x, _) => f"clicked at column {x}"
    }
}

fun main() {
    print(react(Event.Key('q')))
    print(react(Event.Key('7')))
    print(react(Event.Key('x')))
    print(react(Event.Click(12, 40)))
}
// output:
// bye
// number 7
// letter x
// clicked at column 12
```

- A value inside a pattern must be equal: `.Key('q')`.
- `|` gives alternatives.
- `if` adds a condition.
- `_` stands for a part you don't need.

The first arm that fits wins, so special cases come first.

## A block as a result

When an arm needs several steps, use a block. Its last line is the value:

```myla
fun grade(points: int) -> str {
    return match points {
        0 => "nothing yet"
        _ => {
            let percent = points * 100 / 40
            f"{percent} %"
        }
    }
}

fun main() {
    print(grade(30))
}
// output:
// 75 %
```

## Try it

Write an enum `Command` with `Go(str)`, `Take(str)` and `Quit`, and a function that describes a command: `you walk north`, `you take the lamp`, `the end`.

<details><summary>Solution</summary>

```myla
enum Command {
    Go(str),
    Take(str),
    Quit,
}

fun describe(c: Command) -> str {
    return match c {
        .Go(direction) => f"you walk {direction}"
        .Take(item) => f"you take the {item}"
        .Quit => "the end"
    }
}

fun main() {
    for c in [Command.Go("north"), Command.Take("lamp"), Command.Quit] {
        print(describe(c))
    }
}
// output:
// you walk north
// you take the lamp
// the end
```

</details>

## Common mistakes

- **`Red` instead of `Light.Red`**: `unknown name 'Red'`. Outside a `match`, name the enum.
- **A pattern without the dot**: `Red => …` works too, but a misspelt `Rde => …` is a new name that fits everything. You get only a warning, `'Rde' is no variant of 'Light' but a new name, which matches every value here`, and none for a name further off. With the dot, `.Rde` is an error.
- **`_` on your own enums**: it hides the cases you add later. Name them all when you can.

## Summary

- An enum lists all possible values of a type; variants can carry data.
- `match` picks an arm by pattern and must cover every case.
- Patterns take the data out: `.Circle(r) => …`.

## Look it up

[[Language/Structs-enums-and-match]].

Next: [[Tutorial/Missing-values-and-errors]].
