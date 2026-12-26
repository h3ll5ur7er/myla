# Seeds

What the three seeds cost the repository, and whether fewer, smaller or no committed seeds would be better. The owner's concern of 26 December 2026: "seed commits of huge assembly files all the time". Measured and written that day at `e791daf4`; no seed or script was changed. The owner accepted it that day as D785 to D789 below. Part of [[Project/Proposals]]; its other half is [[Project/Proposals/Low-level-Myla]].

[TOC]

## The answer

- **The seeds are 71 % of the repository's history**: 247 of 346 MB. But 215 of those 247 MB came in the twelve days before D207, when each pull request brought its own. Since then it has been seven commits in 38 days and 15 MB.
- **One seed instead of three works.** The x86-64 Linux seed builds the aarch64 and Windows compilers byte for byte as their own seeds do. It would cut the future growth by about 70 %. It would also end "a fresh clone bootstraps itself" on two of the three machines.
- **Smaller files are no help.** Compressed or shortened seeds make the repository grow faster, because Git can no longer store the difference to the last one.
- **I recommend** to keep the three seeds as they are, to give the next target (macOS) none of its own, and to stop optimizations from needing seeds at all (D780 on [[Project/Proposals/Low-level-Myla#proposed-decisions]]).

## What the seeds cost today

| Seed | Text, MB | Compressed by `xz -9e`, KB | Versions in the history | In the history, MB |
| --- | --: | --: | --: | --: |
| `seed.s` (x86-64 Linux) | 16.2 | 950 | 221 | 103.0 |
| `seed-aarch64.s` | 26.3 | 1,176 | 112 | 137.5 |
| `seed-windows.s` | 16.4 | 965 | 7 | 6.1 |
| together | 58.8 | 3,091 | 340 | 246.6 |

- **A checkout** is 130 MB, 59 of them seeds.
- **`selfhost/embedded_std.my`** is next: 14 MB in 285 versions, then the tree-sitter parser with 3.7.
- **The aarch64 seed shrinks at the next update.** It was made before that back end used registers ([[MYLA-1021]]). The whole compiler's assembly went from 64.6 to 52.7 MB, so I expect about 21 MB instead of 26.

### How often they change

| | Days | Versions | MB in the history | MB a day |
| --- | --: | --: | --: | --: |
| 1 to 12 November: a seed in each pull request (D156) | 12 | 293 | 214.9 | 18 |
| 13 November: the last day of that | 1 | 28 | 16.8 | 17 |
| 16 November to 24 December (D207) | 38 | 19 | 14.9 | 0.4 |

Each commit since:

| Commit | Date | What for | MB |
| --- | --- | --- | --: |
| `2d6fd450` | 16 November | the Windows seed | 0.2 |
| `c984abf3` | 19 November | `__read_link`, sockets' waiting | 4.6 |
| `fba1b75c` | 2 December | `__clock_ts` | 2.8 |
| `d752a5db` | 2 December | the seeds of `fba1b75c` had a wrong offset on aarch64 | 0.01 |
| `92fc239f` | 2 December | Windows' window calls | 0.2 |
| `ae3411a3` | 22 December | `priv`, `view`, one Windows call | 5.9 |
| `d3312626` | 24 December | the platform's modules in their folder | 1.1 |

A commit costs by how much the compiler has changed since the last one, not by what it was made for. At this pace a year adds about 140 MB.

### What a clone costs

| | Time here | `.git`, MB |
| --- | --: | --: |
| `git clone`, all branches | 46 s | 332 |
| `git clone --single-branch` | 20 s | 330 |
| `git clone --filter=blob:none` (history, old files when asked for) | 6 s | 33 |
| `git clone --depth 1` | 4 s | 29 |

So who only wants to build Myla can already avoid the history, and CI does: `actions/checkout` fetches one commit.

## (a) One seed instead of three

### It was tried

In a copy of the tree, from the seeds at `e791daf4`:

| Target | Its own seed gives, first stage | The x86-64 Linux seed gives with `--target` | Fixed point by its own seed | Fixed point by the x86-64 compiler |
| --- | --: | --- | --: | --- |
| aarch64 Linux, under qemu | 64,586,243 bytes | **the same bytes** | 52,722,880 bytes | **the same bytes** |
| x86-64 Windows, under Wine | 53,600,188 bytes | **the same bytes** | 53,405,765 bytes | **the same bytes** |

Building both takes 7 s on x86-64 Linux. So the two other seeds hold nothing that the first doesn't.

### What would change

| | |
| --- | --- |
| `bootstrap/` | `seed.s` alone, 16.2 MB instead of 58.8 |
| [[scripts/bootstrap.sh]] | where the machine isn't x86-64 Linux: takes stage 1 from outside, then compiles stages 2 and 3 and compares them as today |
| [[scripts/check-seed.sh]] | on x86-64 Linux checks the seed and writes the two others' stage 1; elsewhere checks the embedded library and the fixed point |
| CI: `bootstrap` | builds the stage 1 for aarch64 and Windows as well and hands them on as artifacts |
| CI: `bootstrap-arm64`, `bootstrap-windows` | take the artifact, then as today. They wait for `bootstrap`; how long wasn't measured in CI |
| CI: `burn-arm64`, `burn-windows` | seven jobs build their test tools from their own seed today; they would wait for the same artifact when the cache is empty |

**A contributor on an aarch64 or Windows machine** needs one of three things:

1. **An emulator.** On aarch64 Linux `qemu-user` runs the x86-64 seed. That step took 28 s here under `qemu-x86_64`, where it takes 4 directly. A Raspberry Pi 4 would take minutes (a guess). On Windows it is WSL, where it is installed.
2. **A download**: the compiler of a master commit, checked against a digest in the repository. That is (b), with its needs.
3. **Another machine** that is x86-64 Linux.

**What it saves.** The seven versions since November in a repository of their own, packed by `git gc --aggressive`:

| | MB |
| --- | --: |
| three seeds, as committed | 11.7 |
| `seed.s` alone | 3.3 |

That is 70 % of the growth, 80 to 100 MB a year at today's pace, and 43 MB of each checkout. What is in the history stays.

**The risk.** "A fresh clone bootstraps itself with `as` and `ld`" would hold on x86-64 Linux only. Nothing is lost in what CI checks: each machine would still compile the compiler twice and compare.

**One detail.** The other machines' stage 1 should come from the current compiler (x86-64 Linux's stage 3 with `--target`), not from the seed directly. On 2 December a seed with a mistake in its aarch64 code could not build the sources there, and a second set of seeds was needed (`d752a5db`). The current compiler has the correction.

## (b) Seeds outside Git, with a digest

`bootstrap/seeds.lock` would name an address and a SHA-256 for each seed; `bootstrap.sh` would download, check and keep it.

- **Saves** all of the growth, and 59 MB of a checkout. A download is 1 to 1.2 MB, compressed.
- **Breaks** the first build without a network, and one behind a proxy that `curl` doesn't know. The bootstrap would need `curl` and `xz` besides `as` and `ld`.
- **Where.** CI's artifacts last 90 days, too short. A release's files stay, as long as the account and the release do. Every commit ever made needs its release, or it can't be built any more.
- **A `Stage:` commit gets harder**: the file must be published before the pull request that names it can pass, so a branch publishes releases.
- D207 looked at this and left it for later, for the first two reasons.

## (c) A smaller seed

Everything measured on `seed.s`, and the growth over the same seven versions:

| Form | File, MB | Growth, MB | Remarks |
| --- | --: | --: | --- |
| as today | 16.2 | **3.3** | |
| labels shortened (`.Lir_a64$a64_once_13` to `.L1x`) | 13.4 | 8.0 | the same program; but each label's number moves with every change |
| `xz -9e` | 0.95 | 5.9 | no difference to the last version can be stored |
| all three, `xz -9e` | 3.1 | 19.7 | against 11.7 today |
| the linked program, stripped | 3.0 | not measured | nobody can read it or see where it came from |
| without the other targets' back ends | about 15.2 | not measured | 0.94 MB of functions; and stage 0 couldn't build for another target, which (a) needs |

- **The plain text is the best form for Git.** Two versions differ in few places and are stored as such.
- **A subset compiler** (no diagnostics, no optimizations, only what the sources use) could be perhaps half as large. It would be a second compiler to keep working with every language change. The checker alone is 4.9 MB of the 16.2, and a seed without it would make a wrong compiler of a mistake in the sources.
- **The checkout** would shrink by 56 MB with `xz`. That is the only gain, and it costs 8 MB more history in these seven versions.

## (d) As today, with fewer reasons for a new seed

D207 already took away 97 % of the growth. What is left comes from three kinds of reasons:

| Reason | Of the seven | Can it be avoided? |
| --- | --: | --- |
| a new primitive or runtime routine | 4 | an optimization's: yes, with a body in Myla (D780). A system call's: no, but several can wait for one commit |
| new syntax used by the library | 1, in one of the four | only by not using it |
| a file's place, a correction, a new target | 3 | seldom comes again |

- **D780 matters most here**: vector types, bit operations and whatever comes after them never ask for a seed.
- **Collect.** A `Stage:` commit costs the same for one new primitive as for five. A round that needs several makes one, at its beginning.
- **Update only what must be.** `scripts/update-seed.sh x86_64-windows` exists. A Windows call needs a Windows seed alone, if [[lib/std/platform/platform_windows.my]] is the only file that uses it.

## Compared

| | Fresh clone builds itself, offline | Growth a year, about | Checkout | New needs |
| --- | --- | --: | --: | --- |
| (a) one seed | on x86-64 Linux only | 30 MB | −43 MB | an emulator, a download or a second machine; CI's jobs wait |
| (b) outside Git | nowhere | 0 | −59 MB | network, `curl`, `xz`, releases kept for good |
| (c) compressed | everywhere, with `xz` | 190 MB | −56 MB | `xz` |
| (d) as today | everywhere | 110 to 140 MB, less with D780 | | none |

**The history.** No option takes back the 247 MB. Rewriting it would (the rest is about 100 MB), and it would change the name of every commit: the wiki, the tasks, the seeds' own headers and every open branch name commits by them. Not worth it; the two cheap ways to clone are.

## What was measured, and what wasn't

- **Measured:** sizes and versions in a full clone of 26 December (`git cat-file --batch-check` with `objectsize:disk`); the byte-for-byte comparisons; the packed trials; the clones, once each.
- **Depends on the pack.** How much a version takes in the history depends on what Git chose to store it against. GitHub's pack gives 14.9 MB for the seven commits, a careful one 11.7.
- **Estimated:** a year's growth, from 38 days.
- **Not measured:** (a) in CI, on a real aarch64 or Windows machine, or on a Raspberry Pi. Wine and qemu stood in for the machines.

## Proposed decisions

| | Proposal | Recommendation | Reason | Alternatives |
| --- | --- | --- | --- | --- |
| **D785** | The three seeds stay in the repository, as plain assembly. D207 stays as it is | **Yes** | it is the only form in which each machine builds itself from a clone; the text is what Git stores best; growth is down by 97 % | (a) one seed; (b) a digest and a download; (c) `xz` |
| **D786** | A new target gets no seed. Its stage 1 is built on x86-64 Linux with `--target`, and its CI job takes it from there | **Yes** | proven for two targets; a fourth seed would add a third to every `Stage:` commit; there is no such machine's user yet to lose anything | a seed for each target, as today |
| **D787** | `Stage:` commits are collected: one at the beginning of a round, only the seeds that need it | **Yes** | a commit costs the same for one reason as for five | as each branch needs them |
| **D788** | We look at (a) again when the seeds have grown by 100 MB since 16 November 2026, or when macOS has shown that D786 works | **Yes** | then the machinery exists and only two files have to go | do it now, if a small repository matters more to you than a Raspberry Pi that builds Myla offline |
| **D789** | The README and [[Development/Bootstrap]] name the two cheap ways to clone; the history isn't rewritten | **Yes** | 4 to 6 s and 30 MB instead of 46 s and 332; nothing breaks | a rewritten history |

Tasks: [[MYLA-2260]] (the clones, the rules in the documentation), [[MYLA-2261]] (a stage 1 from another machine, with macOS), [[MYLA-2262]] (one seed, if D785 is declined).

## Open question

Does anybody bootstrap Myla on a Raspberry Pi or on Windows from a fresh clone, today or soon? If not, and the size bothers you, (a) is ready to be built and loses less than this page assumes.
