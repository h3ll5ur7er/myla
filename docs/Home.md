# Home

Myla is a small programming language. Its programs are checked before they run, start at once, and become a single file you can give away, for Linux, Windows and the web. It reads a little like Python and Swift, and it has no surprises: nothing converts by itself, nothing changes behind your back, and a missing value or an error can't be overlooked.

```myla
enum Shape {
    Circle(float),
    Rect(float, float),
}

#test(Shape.Rect(2.0, 3.0))[6.0]
fun area(s: Shape) -> float {
    return match s {
        .Circle(r) => 3.14 * r * r
        .Rect(w, h) => w * h
    }
}

fun main() {
    for s in [Shape.Circle(1.0), Shape.Rect(2.0, 3.0)] {
        print(f"area: {area(s):.2}")
    }
}
// output:
// area: 3.14
// area: 6.00
```

## Learn and look up

| You want to… | Read |
| --- | --- |
| install Myla and run a first program | [[Getting started]] |
| learn it from the beginning, also without having programmed before | [[Tutorial]] |
| know what Myla is good for, and what not | [[Why Myla]] |
| look up how something is written | [[Language]] |
| find a function, for text, files, dates, the network, … | [[Language/Standard-library]] |
| keep values of different types in one list | [[Tutorial/Values-of-different-types]], then [[Language/Methods-and-traits#trait-objects]] |
| make a program with a window | [[Tutorial/Building-a-user-interface]], then [[Language/UI-library]] |
| train a neural network | [[Tutorial/Training-a-network]], then [[Language/Neural-networks]] |
| make a loop over many numbers faster | [[Tutorial/Making-a-loop-faster]], then [[Language/Standard-library/Simd]] |
| know what a word means | [[Language/Glossary]] |

The website has the same pages, with examples you can change and run in the browser, and a course with exercises.

## Work on Myla itself

These pages are for the people who build Myla. They name decisions, tasks and source files.

| You want to… | Read |
| --- | --- |
| understand how the tools work inside | [[Architecture]] |
| change them: tests, bootstrap, conventions | [[Development]] |
| write documentation | [[Development/Writing-docs]] |
| see the status, plans, decisions and known problems | [[Project]] |
| read the original design documents | [[Archive]] |

The work is planned as tasks in `tasks/`; knowledge that lasts goes into this wiki ([[Development/Conventions]]).
