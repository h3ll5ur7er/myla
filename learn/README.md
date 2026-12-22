# The course

The exercises of the website's learn area ([MYLA-634](../tasks/Website/MYLA-634.md), D208), rustlings-style: each is a Myla program that doesn't work yet, and the tests or the output that show when it does. The site shows them at `/learn`; [docs/Architecture/Website.md](../docs/Architecture/Website.md) describes how.

## A chapter

`<NN>-<id>/chapter.md`: a header of `key: value` lines, a blank line, then the chapter's introduction in Markdown (wiki links work):

```
title: Don't Panic: First Programs
emoji: 🌌
tagline: Printing, numbers, text and variables. For people who have never programmed. Bring a towel.

Welcome aboard. …
```

The chapters follow the tutorial's path ([docs/Tutorial.md](../docs/Tutorial.md)). A chapter's title and tagline say what it teaches; its introduction says in a few plain sentences what the topic is, lists what the exercises need, and links the lessons and reference pages. An exercise uses only what its chapter's introduction, earlier exercises or its own instructions explain, and ends with a `Look it up:` line of links.

Chapters open in order: one opens when 60 % of the one before is solved. Each has exactly one boss, its last exercise.

## An exercise

`<NN>-<id>.my`, and its solution `<NN>-<id>.solution.my`. The exercise starts with a header of `//` lines:

```myla fragment
// title: The Answer
// xp: 10
// expect: The answer is 42
// hint: `6 + 7` is 13. Deep Thought used a different operator.
// hint: Which arithmetic operator makes 42 out of 6 and 7? Change only that one character.
//
// The instructions, in Markdown, up to the first line that isn't a comment.
fun main() {
    let answer = 6 + 7
    print(f"The answer is {answer}")
}
```

- `title`, `xp` (positive) and at least one `hint` are required; `boss: true` marks the chapter's boss.
- With `expect` lines (one per line of output), the exercise is solved when running it prints exactly them. Without, it is checked by its `#test` cases: Check removes the learner's cases and puts back the starter's, plus the `// hidden: <function> #test(…)[…]` ones (not shown), above their functions; all must pass. So deleting the given cases for a trivial one doesn't work. An exercise about writing tests says `// own-tests: N`: the learner's cases stay, at least N of them, and the hidden ones are added.
- Hints come in order and cost XP, so the first is a nudge and the last points at the construct or method, never the line of code itself: the solution button is for that.
- The code below the header is what the learner starts from: it must not be solved (it doesn't compile, fails a test, prints something else, or runs for more than 10 seconds). The solution must be.

## Checking

```bash
python3 -m unittest tests.burn.test_website      # with build/myla's toolchain
cd website && npm run check-course              # through play.wasm, as the browser runs them
```

Both run in CI. The references are part of the fun: keep them light, and keep the instructions exact.
