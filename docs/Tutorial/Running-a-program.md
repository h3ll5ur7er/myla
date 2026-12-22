# Running a program

Lesson 1 of the [[Tutorial]].

A program is a text file with instructions. You write it in an editor, and the `myla` command turns it into something the computer can run. In this lesson you write the smallest program there is, run it, and learn what to do when Myla complains.

You need `myla` on your computer: [[Getting started]] shows how to install it. On the website you can also press **Run** under each example.

## Your first program

Make a file named `hello.my` with this text:

```myla
fun main() {
    print("Hello!")
}
// output:
// Hello!
```

Open a terminal in the same folder and type:

```bash
myla run hello.my
```

It prints `Hello!`. The parts:

- `fun main()` is where every program starts. `fun` begins a function, a named group of instructions; you will write your own in lesson 8.
- The instructions stand between `{` and `}`, one per line. They run from top to bottom.
- `print(…)` shows something on the screen. What it shows stands in the parentheses.
- `"Hello!"` is text. Text always stands between double quotes.

The lines at the end, `// output:` and so on, aren't part of the program. In this tutorial they show what it prints.

## Several instructions

```myla
fun main() {
    print("Hello!")
    print("I am a program.")
    print("Goodbye!")
}
// output:
// Hello!
// I am a program.
// Goodbye!
```

Each `print` writes one line. The four spaces at the start of the lines aren't required, but they show at a glance what belongs inside `main`.

## Comments

Everything after `//` on a line is a comment: a note for people, which Myla skips.

```myla
fun main() {
    // Greet first, then ask.
    print("Hello!")
    print("How are you?")  // a comment can follow code
}
// output:
// Hello!
// How are you?
```

## When there is a mistake

Everybody makes mistakes, and Myla finds many of them before the program starts. Leave out the second quote:

```myla error
fun main() {
    print("Hello!)
}
```

Now `myla run hello.my` prints something like this:

```text
lex error: unterminated string literal
  --> hello.my:2:11
  |
2 |     print("Hello!)
  |           ^
```

Read it in this order: **what** is wrong (a text without an end), **where** (`hello.my`, line 2, column 11), and the line itself with a mark under the place. Fix it, save, and run again.

## Try it

1. Write a program that prints your name and, on a second line, your favourite food.
2. Misspell `print` as `prnt` and run the program. What does the message suggest?

<details><summary>Solution</summary>

```myla
fun main() {
    print("Ada")
    print("Pancakes")
}
// output:
// Ada
// Pancakes
```

For the second: `unknown function 'prnt'`, and the help `did you mean 'print'?`.

</details>

## Common mistakes

- **Single quotes**, `print('Hello')`: these are for single characters. Use `"`.
- **`Print` or `Main`** with a capital: Myla tells capitals and small letters apart.
- **Instructions outside `main`**: `expected a declaration`. Move them between the `{ }`.
- **The file isn't saved**: the old program runs again.

## Summary

- A program starts at `fun main()` and runs line by line.
- `print("…")` writes a line.
- `//` begins a comment.
- An error message says what is wrong and where.

## Look it up

[[Getting started#the-commands]], [[Language/Lexical-structure]], [[Language/Glossary]].

Next: [[Tutorial/Values-and-expressions]].
