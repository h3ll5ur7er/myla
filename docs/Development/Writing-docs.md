# Writing docs

How the pages a reader of Myla sees are written: the language reference, the standard library's pages and doc comments, the tutorial, the course, [[Getting started]] and [[Why Myla]]. Internal pages (architecture, development, project, archive, tasks) are not covered; they follow [[Development/Conventions]].

[TOC]

## Who reads them

Someone who wants to learn Myla or look something up. They may be new to Myla, or to programming. They don't know the project's history and don't need it.

A page answers: what can I do, how do I write it, what goes wrong.

## What stays out

- Decision numbers, task ids, review rounds, plans, dates of measurements.
- Names of the compiler's source files and functions, seeds, the bootstrap.
- History: "used to", "no longer", "since version", "was replaced by".
- Reasons that matter only to the language's designers. A short reason stays where it keeps a reader from a mistake ("the end is left out, so `0..n` has `n` steps").

This material belongs in [[Project/Decisions]], the [[Architecture]] pages or the task. Notes taken out of the reference are on [[Architecture/Reference-notes]].

## The shape of a reference page

1. **The title and one paragraph**: what this is and when you use it.
2. **The parts**, one `##` heading each. Each starts with the syntax or the call, followed by a small example that runs, then the rules as short statements. For a module: the most used functions first, then the complete list as a table.
3. **Pitfalls**: what surprises people coming from Rust, Swift, Python or JavaScript, and the common errors. An error is shown with the message the compiler prints and the fix.
4. **See also**: links to related pages, the lesson of the tutorial and the glossary.

A page is complete: every construct and every public function is mentioned. A function whose name and signature say everything needs one line.

## The shape of a lesson

1. One or two paragraphs: what this is, why you need it.
2. Small steps. Each shows one new thing in a program that runs, with its output, then says what happened.
3. **Try it**: one or two exercises, with the solution in a `<details>` block.
4. **Common mistakes**: the wrong line, the message, the right line.
5. **Summary**: a few bullets.
6. **Look it up**: links to the reference pages, then the next lesson.

A lesson uses only what earlier lessons taught. If it can't avoid something new, it says so in a sentence and links to where it is explained.

## Language

- Short sentences, plain words, "you". Present tense.
- One idea per paragraph. A list for rules, a table for things to look up.
- Define a term where it first appears, or link it to [[Language/Glossary]].
- Say what happens, not what is "supported".
- Precise about limits: name the type, the error, the message.
- No jokes in the reference. The course may be playful, but its titles say what a chapter teaches.

## Code

- Every example is real Myla and is tested ([[Development/Conventions]] has the block kinds): a ```` ```myla ```` block is a whole program and, with a `main`, ends with `// output:` and what it prints. Pieces are ```` ```myla fragment ````, wrong code is ```` ```myla error ````.
- One example shows one thing. Prefer ten lines to thirty.
- Names mean something: `price`, `name`, not `foo`.
- Before stating a fact, run it. Where a page and the tools disagree, write down what the tools do and file a task.

## Doc comments

The website shows the `//` comment above each public item of `lib/std/` next to its signature. It says in one or two sentences what the item does, what it returns, and when it fails. The rules above hold for it as well. A remark for maintainers goes inside the function's body, which the site doesn't show.

## Checking

```bash
python3 scripts/test-target.py host test_doc_blocks test_doc_blocks_b test_doc_blocks_c    # every code block, a third in each
python3 -m unittest tests.burn.test_website        # coverage, the course
python3 scripts/check_tasks.py                     # links between pages and tasks
cd website && npm run build                        # the site's links
```

A page's file name, title and headings are addresses that other pages link to. When you change one, search for its links.
