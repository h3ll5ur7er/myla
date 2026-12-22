# Binary size

What a program built by `myla build` carries and why, how to find out for one, and what was done about it ([[MYLA-1730]] to [[MYLA-1739]], 2026-12-22).

[TOC]

## What a binary carries

The code generator starts at the program's entry point and at the runtime functions it calls by name, and emits what those reach ([[Architecture/Monomorphization]]). What is left out never reached the assembler; no linker has to find it.

| Part | In the binary when |
| --- | --- |
| A function or method, a lambda | an emitted function calls it, makes it a value or applies it partially. Per function, not per module |
| A generic function | the same, once for each instance |
| A trait's impl | its methods are functions like others; there are no tables of them |
| `#derive(Eq)`'s `eq` | something emitted compares two such values ([[MYLA-1731]]; before, every one of every module read was there). `Hash` and `Json` derived are source the checker reads, functions like others |
| A type's drop, clone, walks and deep copies | an emitted function needs that one of that type. The deep copies (D92) not on wasm32, whose one worker makes none (D133, [[MYLA-1733]]) |
| A string or a constant | an emitted function refers to it; equal strings are one |
| A runtime error's position | the function it can happen in is there |
| The other side of an `if` on a constant | never, see below |
| `#test` cases, checks for them | never, but under `myla test --native` |
| The symbol table (ELF), the name section (wasm) | built with `--symbols` or `-g`, or by `myla run` and `test` (D518, [[MYLA-1738]]; what reads them: [[Development/Debugging]]). In a Windows program likewise |

A project's features are such constants too ([[MYLA-1739]], D520, [[Architecture/Project-tool#features]]): `[features] ui.automation = false`.

What isn't known before the program runs keeps both sides: an environment variable (`MYLA_UI_AUTOMATION`), a `match` on a value whose variant this target never makes, a function kept in a list and never called.

### A condition on constants

An `if` on constants is decided by the compiler, and the side it doesn't take isn't lowered ([[MYLA-1731]], `Lower.known`): `bool` constants and literals, `==` and `!=` between string constants, and `!`, `&&` and `||` of those. So are an `if` used as a value, `&&`, `||` and a match arm's guard; and when the side taken leaves its block (`return`, `break`, `continue`, `panic`, `unreachable`), so is what follows.

`std.platform.TARGET`, `SOCKETS` and `PROCESSES` are such constants, each target's own. Code only one target needs goes behind them:

```myla fragment
if TARGET != "x86_64-linux" && TARGET != "aarch64-linux" {
    return Err(WindowError.Unsupported(f"windows on {TARGET}"))
}
// from here on in no other target's program
```

Both sides are still checked, on every target. Only the condition itself is looked at: `let linux = TARGET == …` and an `if linux` later is a test at run time, and so is one inside a function the condition calls. A caller that must drop what is behind such a function asks the constant itself (`atspi.ON_LINUX && atspi.atspi_wanted(…)` in [[lib/ui/app.my]]). std.window has `ON_X11`, `ON_WINDOWS` and `ON_PAGE` for its methods' arms.

## The report

`scripts/size_report.py` says where a program's bytes are, for each of the four targets:

    python3 scripts/size_report.py examples/ui_todo.my
    python3 scripts/size_report.py examples/genbeya_lite/src/main.my --root examples/genbeya_lite/src --target wasm32-wasi

prints the code and the constants by module, the largest functions and constants, and what is in the program though nothing reaches it. Two options answer the questions that follow:

    python3 scripts/size_report.py examples/ui_todo.my --without 'ui\$atspi\$|std\$dbus\$'
    python3 scripts/size_report.py examples/ui_todo.my --why 'std$compress$deflate'

`--without` is what a feature costs: the functions that match and all that only they reach. `--why` is the shortest chain of calls from the start. It needs `build/stage3` (`scripts/bootstrap.sh`), clang, `llvm-nm`, `llvm-size` and, for wasm32, `wasm-ld`.

## The guard

[[tests/burn/test_binary_size.py]] holds hello world, `examples/i18n_cli` and the to-do list to the sizes measured plus five percent. A feature that passes a bound on purpose raises it in its own commit, with what the bytes are for; a change that makes programs smaller lowers it.

## Where the bytes are

The to-do list (`examples/ui_todo.my`) on x86-64 Linux after the round, 2,357,892 bytes without the symbol table's 397 KB. Each row is what the program would be smaller by without it, so shared parts are in none, and the rows don't add up:

| | Bytes | When it runs |
| --- | ---: | --- |
| AT-SPI bridge and std.dbus | 289,928 | a desktop with an accessibility bus (D490) |
| The carried font, two faces | 206,185 | the program names no font, or its font isn't found; always in a page |
| Automation server (std.json, the audit, the PNG of a screenshot) | 190,410 | `MYLA_UI_AUTOMATION` (D434) |
| std.i18n, three locales, lib/ui's catalogs | 152,310 | a message is shown; of it the locales `de-CH` and `en-US` 20,444, lib/ui's catalogs and what only they use 95,920 |
| Deep copies of values crossing tasks | 130,048 | such a value is shared |
| X11 | 76,453 | a window that isn't headless |
| Audit | 27,031 | the automation server's `audit` |
| Recording of events and requests | 21,838 | `MYLA_UI_RECORD` |

`i18n_cli`, a command line program with three locales, is 230,151 bytes: std.i18n 87,838, std.num (decimal texts, 20,856 of it a table of powers of ten) 32,746, the runtime 38 KB, the locales 28,790, its own code and catalogs 13,814.

## The round of December 2026

`myla build`, bytes, before (`c162d31e`) and after:

| Program | x86-64 Linux | aarch64 Linux | x86-64 Windows | wasm32 |
| --- | ---: | ---: | ---: | ---: |
| hello world | 24,352 → 23,976 | 36,856 → 33,832 | 23,552 → 22,528 | 26,616 → 23,863 |
| `i18n_cli` | 279,992 → 268,424 | 507,464 → 473,144 | 260,096 → 252,928 | 418,233 → 383,782 |
| `ui_todo` | 2,867,928 → 2,757,928 | 6,864,856 → 4,611,992 | 2,528,768 → 2,058,752 | 4,614,786 → 2,869,583 |
| Genbeya Lite | 4,032,992 → 3,912,960 | 10,456,512 → 6,572,512 | 3,454,464 → 2,984,960 | 6,567,010 → 4,103,383 |

What each step took from the to-do list, in that order of targets:

| Step | x86-64 | aarch64 | Windows | wasm32 |
| --- | ---: | ---: | ---: | ---: |
| Constant conditions; derived `eq` on demand ([[MYLA-1731]]) | 45,808 | 101,616 | 96,256 | 117,990 |
| No deep copies on one worker, relocations at their length ([[MYLA-1733]]) | 0 | 0 | 0 | 680,956 |
| Each target's windows and bridges alone ([[MYLA-1732]]) | 64,192 | 122,504 | 373,760 | 852,395 |
| Copies of large values as loops ([[MYLA-1734]]) | 0 | 2,028,744 | 0 | 0 |
| Values left on wasm's stack ([[MYLA-1735]]) | 0 | 0 | 0 | 93,862 |

Without the names ([[MYLA-1738]], D518), later the same day:

| Program | x86-64 Linux | aarch64 Linux | x86-64 Windows | wasm32 |
| --- | ---: | ---: | ---: | ---: |
| hello world | 23,960 → 18,208 | 33,832 → 27,952 | 22,528, as before | 23,849 → 22,154 |
| `i18n_cli` | 268,408 → 235,424 | 473,144 → 437,272 | 252,928, as before | 383,769 → 371,280 |
| `ui_todo` | 2,778,856 → 2,380,360 | 4,647,360 → 4,193,488 | 2,076,672, as before | 2,899,236 → 2,780,323 |
| Genbeya Lite | 3,937,096 → 3,254,432 | 6,609,912 → 5,852,888 | 3,004,928, as before | 4,135,790 → 3,924,980 |

With features left out ([[MYLA-1739]], D520; `myla build --feature ui.atspi=false`), Genbeya Lite and the to-do list, bytes:

| Left out | x86-64 Linux | aarch64 Linux | x86-64 Windows | wasm32 |
| --- | ---: | ---: | ---: | ---: |
| nothing: Genbeya Lite | 3,254,432 | 5,853,640 | 3,005,440 | 3,925,843 |
| `ui.automation` | -172,648 | -282,408 | -188,416 | -32,367 |
| `ui.atspi` | -286,344 | -488,616 | 0 | 0 |
| `ui.locale_de_ch`, `ui.locale_en_us` | -1,136 | -1,664 | -1,536 | -1,671 |
| all four | -463,176 | -776,424 | -190,464 | -34,038 |
| nothing: the to-do list | 2,380,360 | 4,194,240 | 2,077,184 | 2,781,186 |
| `ui.automation` | -184,704 | -303,336 | -205,312 | -34,059 |
| `ui.atspi` | -290,440 | -495,560 | 0 | 0 |
| `ui.locale_de_ch`, `ui.locale_en_us` | -23,920 | -30,296 | -22,528 | -29,941 |
| all four | -501,848 | -833,512 | -227,840 | -64,000 |

Genbeya Lite ships the same two locales itself, so their data stays; what goes is lib/ui's words in them. A page has no server to leave out (`SOCKETS`), only what it is made of.

## What was left

- The carried font as compressed text: about 60 KB less for a decompression at each start that uses it ([[MYLA-1740]]).
- Functions that are the same but for their names (instances over types of one layout) made one: 30 KB of x86-64's code, 69 KB of aarch64's as it was. Not worth the risk to what tells functions apart (their positions, gdb's names).
- aarch64's code is still 1.9 times x86-64's: every temporary has a frame cell there ([[MYLA-1736]]).
- `as -O` picks shorter encodings: 26 KB of x86-64's code, on the machine's own assembler only.
