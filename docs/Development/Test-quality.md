# Test quality

What the tests notice, how to measure it, and what a good case looks like here. The audit behind this page is [[MYLA-2556]] (the owner's question, 2026-12-31: do the tests test anything, or are they pro-forma?). How to run the suites is on [[Development/Testing]].

[TOC]

## The short answer

- Most tests test something. In std nearly nine of ten small faults (298 of 335) in a function with cases of its own are noticed, in the compiler about three of four (247 of 331).
- The pro-forma tests are in the compiler. In November 2026 cases were generated for D109's share, each recording what one call gave ([[MYLA-184]]); many of them call a function in an empty state and pin its "nothing": `is_actor` of a program without actors is `false`. Of the 903 functions of `selfhost/` with cases that give a `bool`, an `Option` or a `Result`, 326 were only ever seen to give one side; with those whose result is always 0 or empty, for 482 of about 2,340 functions their own cases can't tell the function from a constant.
- A number of functions have no test that would notice much: the bounds of ranges (`'9'`, 65,535), the second half of a pair (big-endian next to little-endian), what an error says, and helpers that only one path uses.
- A few suites compare a thing with itself. `test_grammar` compared the wiki's grammar and the grammar file, both written out by the same function: with that function giving "" for everything, it passed.

## Measuring it

Two tools, neither of which replaces reading a test.

**`scripts/test_faults.py`** puts one small fault at a time into a copy of a module (a comparison turned, an operator or a number changed, a branch never taken, a statement left out, an empty result), runs the module's tests, and names the faults nobody noticed, by function:

```bash
python3 scripts/test_faults.py lib/std/url.my                 # 40 faults, drawn by --seed 1
python3 scripts/test_faults.py lib/std/url.my --only is_ipv6 --faults 0   # every fault of one function
python3 scripts/test_faults.py lib/ui/markdown.my --tests tests/ui/richtext_test.my
python3 scripts/test_faults.py lib/std/draw/stroke.my --at 274:20 --suite test_draw
python3 scripts/test_faults.py selfhost/anf.my --list         # name them, run nothing
```

A run that the system killed (signal 9: the machine was out of memory) says nothing about its fault: the report counts it neither way and names it, to be run again with `--at`. All runs of one call together may take 3 GB.

A module's 40 faults take between 2 seconds (std.path) and about 10 minutes (the checker, the interpreter) on two processes. The module's own cases run first, then the test files of its area, then the burn suites named with `--suite`. For a module of the compiler a suite rebuilds the compiler for every fault: name few (`--at`).

**`scripts/test_coverage.py --one-answer`** lists the functions whose cases always see the same answer. It reads the source only and takes a second. A function made to be compared (`reads_back(…)[true]`) is listed too, so it is a list to read.

### Reading a survivor

Each fault that is left is one of three:

1. **A gap**: nothing calls the function, or not with what would show the fault. It needs a case.
2. **A test that can't fail**: the function has cases, and they miss the fault because of what they pass or compare. It needs another case, or a better one in its place.
3. **An equivalent fault**: no caller can see it. A buffer's size, a threshold between two ways to the same result, `<` for `<=` where both sides give the same. It needs nothing. About one in five survivors was one; don't write a test for it, and don't aim for 100 %.

The number is for comparing a module with itself, before and after. It says nothing between modules: a table of tuning constants has many equivalent faults, a checker of characters has none.

## What we hold

- **No module's share falls** (D990). `tests/burn/data/test-coverage.txt` holds, for each module of `selfhost/`, `lib/` and `tools/`, how many value-returning functions have a test (a case, or a call from a test function, which is how a generic function or one that gives a view is tested) and of how many. `test_selfhost_coverage` fails when a module's share is lower than its row and more of its functions than before have none; it names them. Taking a tested function out is no fall. A new module starts at 80 %.
- After a round that added tests, `python3 scripts/test_coverage.py --write` raises the table. It won't lower a row: `--allow-lower <module>` does, with the reason in the commit.
- The overall 80 % of `selfhost/` stays a warning (D109).
- A share is no goal of its own: a case that can't fail raises it and helps nobody. New cases are checked with `test_faults.py --only <function> --faults 0`.

## What a good case looks like

**Ask what the function could get wrong, then write the input that shows it.** For a yes-or-no function that is a yes and a no at least; for a range both ends and the first value outside; for a pair of ways (big- and little-endian, open and closed) both.

### A case that couldn't fail

`entries_await` of `selfhost/anf.my` says whether an entry of a map literal waits. Its only case had no entry, and eight functions beside it were tested the same way:

```text
#test([])[false]
fun entries_await(ents: [MapEntry]) -> bool {
```

With `return false` as its body, everything passed. It now sees both answers, and each of the two places an `await` can stand in:

```text
#test([MapEntry { key: expr_of("a"), value: expr_of("b") }])[false]
#test([MapEntry { key: expr_of("await f()"), value: expr_of("b") }])[true]
#test([MapEntry { key: expr_of("a"), value: expr_of("await f()") }])[true]
```

The rewriting itself, which had no case, got one function that gives its result as text and sixteen programs of one line. The same 40 faults: 19 noticed before, 33 after.

### A pass of the optimizer

A pass that acts wrongly gives a wrong program, so its cases are above all programs in which it must not act: each condition the pass asks for gets one where nothing but that condition fails. Two forms, one line each ([[MYLA-2592]]):

- **IR in, what changed out** ([[selfhost/ir_text.my]]): `ir_of` reads the IR's text form, `ir_changes` says per block what a pass made of what, and "" for nothing.

```text
#test("%t1 = load $1; %t2 = + int %t1, %t1; store.1 [%t9], %t2", "ret")["L1: %t2 = + int32 %t1, %t1 => %t2 = + int64 %t1, %t1"]
#test("%t1 = load $1; %t2 = + int %t1, %t1; %t3 = / int %t2, %t1", "ret")[""] // a division reads all of it
```

- **Source in, what it decided out**, where the IR of one loop is a page: `told` of [[selfhost/loopchecks.my]] gives the tests before a loop and the elements it then reads unchecked, as expressions of the program's variables, so that a reader can check them; `lowered` of [[selfhost/vectors.my]] the code of one statement with a small std.simd of its own.

```text
#test("xs: [int], n: int", "for i in 0..n { if i > 0 { s += xs[i - 1] } }")["if len(xs) u<= MAX && (n - 1) u<= len(xs) { xs + i * 4 + 16 - 4 read }"]
#test("xs: [int], n: int", "for i in 0..n { if i > 0 || s == 3 { s += xs[i - 1] } }")[""]
```

Where many small functions ask the same question of every instruction (`only_reads`, `is_word_atomic`), one case a question lists all for which it holds (`insts_that` of [[selfhost/ir.my]]), and what an instruction reads and writes is compared with the temporaries its text names (`misread`).

### A reader of what others send

Its cases for good input are the easy half. The other half ([[MYLA-2595]], which found four bugs so):

- **Every prefix of a good input**, in a loop: `refuses_values_cut_short` of [[lib/std/dbus/cases.my]] cuts ten messages after each byte, and each cut has to give the same error, never a runtime error.
- **A limit's last value and the first past it**, whole and cut where a line or a number ends: `limits_at_their_ends` of [[lib/std/http/cases.my]] found that a line at its limit was refused when its CR and its LF came apart. A limit of 64 MiB is asked of the function that compares, with a length and without the bytes.
- **What is written at the limit is read back, and one more is refused on both sides.** A writer and a reader that count differently pass every round trip below the limit.
- **Bytes that all differ**, written down in the test: with 0 or 7 in most places, a shift by the wrong number or the other byte order gives the same.
- **The set a class or a range lets in, all 256 of it** as text (`class_bytes` of [[lib/std/regex/cases.my]]: `48-57 65-90 95 97-122`), in place of a few members.

### Tasks: count, don't time

"At most three at once" holds for a pool that runs one. A gate that opens when three tasks have come to it makes it exact: with fewer at once the program stops with "every task waits for another one", with more the count says so. A task that waits for a notifier nobody wakes ends only by being cancelled, so whoever returns after it has cancelled it ([[tests/burn/concurrency_stress/t48_what_ends_and_what_is_left.my]]). Neither needs a sleep, and the same numbers come out on 1, 4 and 16 workers.

Where the thing tested is a time limit of a server, the test sets the limits it doesn't test far beyond its own patience (`NEVER_MS` of `test_http`): a held worker is then an answer that doesn't come, not one that comes late.

### A rule of the checker

A wrong decision there lets a wrong program through, or refuses a right one. Its cases are small programs in and what the checker says out, each rule as a pair: a program that breaks nothing but the rule, and its neighbour that keeps it. Four helpers in [[selfhost/checker.my]], one line a case ([[MYLA-2593]]):

- `said(program)`: every error and warning with its line and column, or `ok`. For what is asked of declarations and statements.
- `typed(program, expression, wanted)`: the expression's type at the end of the program's last function, where a `wanted` (`""` for none) is expected, or its error. For the rules of expressions.
- `said_beside(library, program)`: `said` of a program that imports a module of another package; `said_apart` of one that doesn't.
- `at_end(program)`: the checker itself, standing at the end of the last function with its variables, bounds, result and actor known: the receiver of a method's own cases. No state is built by hand.

```text
#test("fun f(xs: [int]) { xs.push(2) }")["1:20 push() needs a mutable list (declare it with 'var')"]
#test("fun f(xs: [int]) { var ys = xs\nys.push(2) }")["ok"]
#test("fun f(a: int8) { }", "a << 7", "")["int8"]
#test("fun f(a: int8) { }", "a << 8", "")["1:6 shift amount 8 is out of range for 'int8' (valid range is 0..7)"]
```

`before_phase(program, n)` is the checker before a phase of the declarations with room for one more error, for the phases, which give nothing but "go on" or "stop". The programs have no prelude: one that needs `Option` or `Hash` declares it, or the case would pass for a bound that was dropped as unknown. A case's text is written by hand and its answer read before it is kept: three wrong answers of the checker were found that way.

### A case that passes for the wrong reason

`BigInt.cmp` compares the signs first, then the sizes. Its case for the signs was -7 and 2, expected -1. Without the comparison of signs the sizes give 7 > 2, turned round for a negative number: -1 as well. The case that tells the two apart has the smaller size on the negative side:

```text
#test(BigInt { negative: true, mag: [2u64] }, BigInt { negative: false, mag: [7u64] })[-1] // the sign before the size
```

### A comparison of a thing with itself

`test_grammar` runs `grammar canon` on the wiki's EBNF and on `grammar/myla.ebnf` and compares the two outputs. What `canon` loses, it loses twice. Of 40 faults in `tools/grammar/ebnf.my` its own cases noticed 8, and the suite 21 of the other 32: not a lost alternative, not an empty output. `canonical` now holds rules against texts written by hand, errors included: 38 of 40. Two outputs of the same code are only worth comparing when one of them is also held to something written down. (Native against interpreted is such a pair, and the examples' pinned output is what is written down.)

### An assertion that accepts too much

`test_simd` checked where an error is reported with `assertIn("main.my:", err)`. Any line of the program passed: with `#track_caller` taken away the error moved to another line and the test stayed green. It now compares the whole place, computed from the program's text.

Other forms of the same: `assertGreater(len(found), 3)`, "no server error", an `or` of two rules of which one always holds, the shortest of all loops being short enough, a field read back that was just set.

### What stays as it is

- A test without an assertion of its own that ends in a helper which asserts (`await list_scene(false)` in `tests/ui/memo_test.my` compares two renderings).
- A test that only asks for exit status 0 where the program it ran does the checking (`test_the_driver_module_s_cases`).
- One that must only not crash, when that is the promise: hostile input, a fuzz run. It says so in its name.

## The state per area

Measured on 2026-12-31 at `9e44a8aa`, seed 1, 40 faults a module (60 for std.path). "With cases" counts only faults in functions that have cases of their own. The suites that build and run programs aren't in these numbers but where a line says so.

| Area | Noticed | With cases | By module, of 40 |
| --- | --- | --- | --- |
| std: text, numbers, containers | 314 of 380 (82 %) | 181 of 201 (90 %) | `args` 34, `bigint` 28, `checksum` 38, `list` 31, `path` 55 of 60, `str` 34, `task` 25, `time` 36, `url` 33 |
| std: formats and protocols | 158 of 200 (79 %) | 25 of 29 (86 %) | `deflate` 26, `yaml` 34, `wire` 34, `parser` 32, `syntax` 32 |
| std: pictures, text layout, linear algebra | 180 of 240 (75 %) | 92 of 105 (87 %) | `raster` 29, `stroke` 26, `layout` 30, `geometry` 25, `png` 34, `matrix` 36 |
| std: windows | 10 of 40 (25 %) | 3 of 5 (60 %) | `x11` 10 |
| lib/nn | 29 of 40 (72 %) | 0 of 0 | `optim` 29 |
| lib/ui | 41 of 92 (44 %) | 4 of 4 (100 %) | `layout` 18, `menu` 6 of 12, `markdown` 17 |
| Compiler: front end | 117 of 200 (58 %) | 110 of 147 (74 %) | `checker` 26, `diag` 31, `harness` 27, `objects` 16, `parser` 17 |
| Compiler: middle and passes | 118 of 200 (59 %) | 108 of 143 (75 %) | `anf` 19, `ir` 29, `lowbits` 27, `lower` 8, `ranges` 35 |
| Compiler: x86 code, interpreter | 33 of 78 (42 %) | 29 of 41 (70 %) | `interp` 18 of 38, `ir_x86` 15 |
| Tools | 68 of 120 (56 %) | 50 of 60 (83 %) | `ebnf` 8, `rename` 33, `text` 27 |

`menu` and `interp` stopped at the time limit. `anf`, `url`, `rename` and `ebnf` are as they were found; after their repair they are at 33, 38, 38 and 38. Since [[MYLA-2592]] the optimizer's passes are at (before): `lowbits` 36 (27), `ranges` 39 (35), `rechecks` 35 (21), `ir` 39 (29), `fieldloads` 32 (20), `vector_values` 36 (27), `loopchecks` 32 (20), `partmoves` 34 (24), `anf` 38 (33), `vectors` 30 (it had no case); what is left there was read and is nearly all equivalent but for `loopchecks` and `vectors`, whose rest `test_loop_checks` and `test_simd` run as programs.

The survivors were sorted by reading the line, not by proof: of the 522, about 100 change nothing, about 110 are in functions whose cases miss them, and about 310 are gaps.

Since [[MYLA-2595]], of 120 faults a module (before): `dbus/wire` 117 (96), `http/parser` 110 (94), `data/yaml` 110 (99), `regex/syntax` 116 (100), `compress/deflate` 85 (82), `time/time` 117 (107), `args` 117 (105), `task` 104 (82), `lib/nn/optim` 113 (98). What is left there is equivalent, but for `deflate`, whose thresholds need more input than a case should have; `test_compress` has it.

What the burn suites add, on what the cases left of five modules:

| Module | Suites | Noticed of what was left |
| --- | --- | --- |
| `selfhost/objects.my` | `test_trait_objects`, `test_error_corpus` | 10 of 15 tried |
| `tools/grammar/ebnf.my` | `test_grammar` | 21 of 32 |
| `lib/std/dbus/wire.my` | `test_dbus` | 2 of 6 |
| `lib/std/draw/raster.my` | `test_draw` | 1 of 11 |
| `lib/std/draw/stroke.my` | `test_draw` | 0 of 14 |

So the compiler's low numbers say how little its cases hold by themselves, not how little it is tested; a library's are close to the whole truth.

The Python suites themselves: 1,730 test methods in about 200 files. None is without an assertion, its helpers followed; five of `test_wasm`'s only skip, each with its reason (they take out an inherited test that WASI can't run). 25 only look at an exit status or a bound, each rightly, as above. In `tests/ui`, `tests/nn`, `tests/ui_automation` and `examples/genbeya_lite` every one of 775 test functions asserts, itself or through its helper. What is weak there is what single tests accept: the list is in [[MYLA-2599]].

## What is to be done

One task a lane, the highest risk first:

| Task | Area | Why there |
| --- | --- | --- |
| [[MYLA-2592]] | The optimizer's passes: `lowbits`, `loopchecks`, `vectors`, `ranges`, `rechecks`, `ir` | A wrong answer is a miscompiled program, and most of the deciding functions have no case |
| [[MYLA-2593]] | The checker's one-answer cases | 222 functions; the largest number of tests that can't fail |
| [[MYLA-2594]] | Lowering, code generation, parser, interpreter | 202 one-answer functions; much is held by the suites, so measure with them first |
| [[MYLA-2595]] | std: bytes from outside (D-Bus, HTTP, YAML, regex, DEFLATE) and std.task | Fed with what others send |
| [[MYLA-2596]] | std: drawing, images, text layout | Strokes: 14 survivors, none noticed by `test_draw` |
| [[MYLA-2597]] | The UI library: Markdown, layout, languages, motion | The lowest share noticed of the libraries |
| [[MYLA-2598]] | The language server and the grammar tool | Few functions with cases; the server's suite covers the paths, not the bounds |
| [[MYLA-2599]] | Burn suites that accept too much | The reviewers' findings |
