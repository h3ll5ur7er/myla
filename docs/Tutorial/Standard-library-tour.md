# A tour of the standard library

Lesson 21 of the [[Tutorial]].

Much of what a program needs has been written already. The standard library comes with Myla: you import a module and use it. This lesson shows what is there, so that you know where to look. You needn't remember the details; every module has a page in the [[Language/Standard-library|reference]].

## How to use a module

1. Find it: by the table below, or with the search on the website.
2. Import it: `import std.random as random`.
3. Read the first example on its page.

The methods of text, numbers, lists, maps and `Option` need no import.

## Chance

```myla
import std.random as random

fun main() {
    var dice = random.seeded(1)
    for i in 0..3 { print(dice.int_in(1, 7)) }
    print(dice.shuffled(["a", "b", "c", "d"]).len())
}
// output:
// 5
// 4
// 4
// 4
```

`seeded(1)` gives the same numbers in every run, which is good for tests. `random.from_os()` gives new ones each time. `int_in(1, 7)` is from 1 to 6.

## Dates and time

```myla
import std.time as time

fun day_after(year: int, month: int, day: int) -> Result<str, time.TimeError> {
    let date = time.date(year, month, day)?
    let next = date.add(time.hours(24))?
    return Ok(time.format_date(next))
}

fun main() {
    print(day_after(2026, 2, 28).unwrap_or("no such day"))
    let start = time.now()
    let took = start.elapsed()
    print(took < time.seconds(5))
}
// output:
// 2026-03-01
// true
```

`time.now_utc()` is the date and time of this moment, `time.now()` a stopwatch.

## Searching text by a pattern

```myla
import std.regex as regex

fun main() {
    match regex.compile("[0-9]+") {
        Ok(number) => {
            let text = "3 apples and 12 pears"
            for m in number.find_all(text) { print(text[m.start:m.end]) }
            print(number.replace_all(text, "many"))
        }
        Err(e) => print(f"{e}")
    }
}
// output:
// 3
// 12
// many apples and many pears
```

A regular expression describes what to look for: `[0-9]+` means "one or more digits".

## Data in files: JSON

JSON is a text format that nearly every program can read. `#derive(Json)` lets a struct be written and read:

```myla
import std.data.json as json

#derive(Json)
struct Player {
    name: str,
    score: int,
}

fun main() {
    let text = json.encode([Player { name: "Ann", score: 3 }])
    print(text)
    match json.decode<[Player]>("[{\"name\": \"Bob\", \"score\": 8}]") {
        Ok(players) => print(players[0].name)
        Err(e) => print(f"{e}")
    }
}
// output:
// [{"name":"Ann","score":3}]
// Bob
```

Combine this with [[Tutorial/Files-and-the-command-line]] and your program remembers things between two runs.

## More collections

```myla
import std.collections.heap as heap
import std.collections.deque as deque

fun main() {
    // a queue: first in, first out
    var line = deque.new<str>()
    line.push_back("Ann")
    line.push_back("Bob")
    print(line.pop_front().unwrap_or("nobody"))

    // a heap always gives the smallest
    var jobs = heap.new<int>()
    for j in [5, 1, 3] { jobs.push(j) }
    print(jobs.pop().unwrap_or(0))
}
// output:
// Ann
// 1
```

## What is there, by need

| I want to… | Look at |
| --- | --- |
| work with text | [[Language/Standard-library/Str]], [[Language/Standard-library/Text]], [[Language/Standard-library/Regex]], [[Language/Standard-library/Unicode]] |
| turn text into numbers and back | [[Language/Standard-library/Num]], [[Language/Standard-library/Fmt]] |
| calculate | [[Language/Standard-library/Math]], [[Language/Standard-library/Float]], [[Language/Standard-library/Int]], [[Language/Standard-library/Bigint]] |
| read and write files | [[Language/Standard-library/Fs]], [[Language/Standard-library/Path]], [[Language/Standard-library/Glob]], [[Language/Standard-library/Io]] |
| read the command line, run other programs | [[Language/Standard-library/Args]], [[Language/Standard-library/Process]] |
| colour the terminal, read single keys | [[Language/Standard-library/Term]] |
| store data | [[Language/Standard-library/Json]], [[Language/Standard-library/Toml]], [[Language/Standard-library/Csv]], [[Language/Standard-library/Yaml]], [[Language/Standard-library/Xml]], [[Language/Standard-library/Ini]] |
| keep things in order, in a queue, without duplicates | [[Language/Standard-library/List]], [[Language/Standard-library/Map]], [[Language/Standard-library/Set]], [[Language/Standard-library/Deque]], [[Language/Standard-library/Heap]], [[Language/Standard-library/Btree]] |
| work on a grid, or find a way through a graph | [[Language/Standard-library/Grid]], [[Language/Standard-library/Graph]] |
| measure time, know the date | [[Language/Standard-library/Time]] |
| roll dice | [[Language/Standard-library/Random]] |
| load a web page, run a web server | [[Language/Standard-library/Http]], [[Language/Standard-library/Net]] |
| do several things at once | [[Language/Standard-library/Task]] |
| open, change or draw pictures | [[Language/Standard-library/Imageio]], [[Language/Standard-library/Image]], [[Language/Standard-library/Draw]] |
| compress, make archives, checksums | [[Language/Standard-library/Compress]], [[Language/Standard-library/Archive]], [[Language/Standard-library/Digest]] |
| test and measure | [[Language/Standard-library/Test]], [[Language/Standard-library/Bench]], [[Language/Standard-library/Log]] |
| make a window with buttons | [[Language/UI-library]] |
| train a neural network | [[Language/Neural-networks]] |
| speed up a loop over many numbers | [[Language/Standard-library/Simd]] |

## Try it

Write a program that rolls two dice 1000 times and prints how often each sum came up. Use `random.seeded(7)` and a map.

<details><summary>Solution</summary>

```myla
import std.random as random

fun main() {
    var dice = random.seeded(7)
    var counts: [int: int] = [:]
    for i in 0..1000 {
        let sum = dice.int_in(1, 7) + dice.int_in(1, 7)
        counts[sum] = counts.get_or(sum, 0) + 1
    }
    var total = 0
    for sum in 2..13 { total += counts.get_or(sum, 0) }
    print(total)
}
// output:
// 1000
```

To see the table, print `f"{sum:>2}: {counts.get_or(sum, 0)}"` in the last loop.

</details>

## Common mistakes

- **`import std.random` without `as`**: then the name is the whole `std.random`. Write `import std.random as random`.
- **`let dice = random.seeded(1)`**: drawing a number changes the generator, so it needs a `var`.
- **`set.new()` without a type**: `cannot infer type parameter(s)`. Write `set.new<str>()`.

## Summary

- Import a module, look at the first example of its page, use it.
- The table above is your map; the reference has every function.

## Look it up

[[Language/Standard-library]].

Next: [[Tutorial/Concurrency]].
