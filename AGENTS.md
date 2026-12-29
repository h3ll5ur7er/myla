<!-- genbeya:begin -->

## Tasks and wiki (Genbeya)

This project plans its work as Genbeya tasks and documents itself in a Genbeya wiki, both plain Markdown files in this repository.

- Use tasks instead of an internal todo list. Tasks are files in `tasks/` named after their ID (`MYLA-12.md`). Create one for work you plan, keep its `status` current as you go, and tick its checklist.
- Use the wiki instead of private memory files. Pages are Markdown files in `docs/`, starting at `docs/Home.md`. Read the relevant pages before you change an area, and record durable project knowledge there.
- `.genbeya.yml` holds the workflow states, the task prefix and the folders. If `git worktree list` shows a worktree inside `.git/genbeya/`, its `.genbeya-content` file says which areas (`wiki`, `tasks`, `settings`) live there (`branch`) and which in the checkout (`checkout`); without that file all three live there. Edit and commit an area on the content branch in that worktree.
- Reference tasks, pages and files as `[[MYLA-12]]`, `[[Page title]]` or `[[src/file.ts#L10-L20]]`, and name the task in commit messages and pull requests.
- The `genbeya` skill (`.agents/skills/genbeya/SKILL.md`) describes the file formats and the workflow in detail.

<!-- genbeya:end -->

## Writing Myla

Myla resembles Rust and Swift but differs from both in many details (newlines end statements and `;` is only an optional separator, `fun`, `return` required, `E.Variant`, `xs.push(v)` (a method, not `push(xs, v)`), `+=` but no `++`, no references, `int` is `int32`, `float` is `float64`). Before writing or changing any `.my` file, read the `myla` skill (`.agents/skills/myla/SKILL.md`, also in `.claude/skills/myla/`); the full language reference is `docs/Language.md`. Check unfamiliar constructs with `build/myla check file.my` (run `scripts/bootstrap.sh` first if `build/myla` is missing); `build/myla run`, `interp`, `test` and `build` run (built, from a cache), interpret, test and compile a file. There is no `python3 myla.py` any more: the Python toolchain was retired (D101).

## Working agreement

The seeds `bootstrap/seed.s`, `bootstrap/seed-aarch64.s` and `bootstrap/seed-windows.s` are updated only when they can no longer bootstrap the sources (D207): when the compiler or the standard library starts using something the seed doesn't know (a primitive, a runtime variable, an attribute), a commit of the compiler's side, then a `Stage:` commit that runs `scripts/update-seed.sh` and commits the seeds, then the use. `Stage:` commits are collected (D787): one at the beginning of a round, with only the seeds that need it. To need none, write a body in Myla first and the instruction second (D780): what a back end computes by an instruction of its own is a function with a body, which an old seed compiles, and a test holds the two to the same bits. A pull request that changes `lib/std/` commits `selfhost/embedded_std.my` (the standard library the tools carry, which `scripts/bootstrap.sh` regenerates from `lib/`). CI fails a pull request whose seed can't bootstrap its sources or whose embedded library isn't current (`scripts/check-seed.sh`), and publishes each master commit's seeds and tools as workflow artifacts.

For every programming task: write the test first where it makes sense (soft TDD) and see it fail; before reporting that you are done, self-review the whole diff and improve or clean up what you find; then report with concrete evidence (test results before/after, measurements, program output, the bootstrap fixed point). Details: `docs/Development/Conventions.md`.

When decisions wait for the owner's word, present them as one short table: the decision's number, a short description, the recommendation, the reason, and the alternatives. No prose around it beyond what the table can't hold. If a decision has implications that aren't obvious but could have a large impact, point them out after the table.
