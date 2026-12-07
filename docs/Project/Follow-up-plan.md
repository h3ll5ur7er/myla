# Follow-up plan after wave 4

The open follow-ups the standard library waves left ([[Project/Standard-library-roadmap]]), grouped by the compiler files they touch so that the batches run side by side with trivial merges, and shipped in two pull requests with one seed each (D156). Planned 2026-11-09; [[MYLA-385]] (`#derive(Json)`) and [[MYLA-376]] (the private helpers) run beside them.

| Batch | Tasks | Files | Pull request |
| --- | --- | --- | --- |
| 1 Test harness | [[MYLA-357]] (an empty-list receiver natively), [[MYLA-361]] (a large `uint64` in reports), [[MYLA-370]] (wasm32 stops at the first panic) | `selfhost/harness.my`, the test runners | toolchain fixes |
| 2 Checker | [[MYLA-382]] (`fill_in` rebuilds every body), [[MYLA-383]] (diagnostics), [[MYLA-388]] (`cancel` inside `std.task`), [[MYLA-394]] (D95 inside expressions), [[MYLA-316]] (a doc) | `selfhost/checker.my` | toolchain fixes |
| 3 Lowering and syntax | [[MYLA-392]] (an `await` in a nested `match`), [[MYLA-389]] (wasm32 release of deep values), [[MYLA-390]] (`for (k, v) in`, D174's slice bound, `append_char`) | `selfhost/lower.my`, `anf.my`, the drop routines, the parser | toolchain fixes |
| 4 Platform | [[MYLA-378]], [[MYLA-363]] (`stat`/`lstat`, a child's streams inherited or null, a descriptor as stdin, `close`'s errno), [[MYLA-369]] (`str` ↔ `[uint8]` in one copy, a builder's capacity) | `lib/std/platform*.my`, the primitive tables, `std.fs`, `std.process` | platform and gaps |
| 5 Language gaps | [[MYLA-379]] (`==` on `Option`/`Result`, `#derive` on generic types, D173's `IoError` text, `io.copy`'s buffer) | the checker's derive, after MYLA-385 | platform and gaps |

Left for later: [[MYLA-317]] and [[MYLA-368]] (research on the interpreter's and x86-64's speed), [[MYLA-377]] (`std.num` on `std.bigint`: an import cycle and check time), [[MYLA-314]] (the roadmap's umbrella). [[MYLA-311]] is decided (D175: overflow traps where the program is checked, `int` stays `int32`); [[MYLA-395]] implements it in its own pull request after the toolchain fixes.

## Round 3 (2026-11-09)

After #53, #54 and #55, in one pull request with one seed:

| Lane | Tasks |
| --- | --- |
| Small modules | [[MYLA-402]] (the TOML writer), [[MYLA-403]] (`std.bench`), [[MYLA-404]] (`std.cache`) |
| Check time | [[MYLA-396]] (an imported module's `#test` cases unparsed), then [[MYLA-359]] (the implicit modules' check time) |
| Small fixes | [[MYLA-400]] (the last Option helpers), [[MYLA-332]]'s streaming CSV, [[MYLA-321]]'s page, [[MYLA-362]]'s wasm32 burn test |

Left for later: [[MYLA-397]], [[MYLA-398]], [[MYLA-401]] (language gaps), [[MYLA-399]] (the owner's decision), [[MYLA-377]], and roadmap rows #10, #39 and #40.

## Round 4 (2026-11-09)

After #56, in one pull request with one seed:

| Lane | Tasks |
| --- | --- |
| Loading | [[MYLA-359]]'s last box: an implicit module's function bodies parsed only once called, toward 5 ms for a hello world |
| Streams | [[MYLA-399]] (D177: `Read` and `Write` in bytes only), [[MYLA-405]] (`CsvError.message()`), [[MYLA-397]] (a platform module tested on its own target) |
| Language | [[MYLA-401]] (a list literal's element type from all its elements), [[MYLA-406]] (a field and a method of the same name), [[MYLA-398]] (a bound naming a module's trait) |

## Round 5 (2026-11-10)

The fixes of [[Project/Review-2026-11-09]] and [[Project/Review-2026-11-10]], as their work packages, after the owner's answers (D178 to D187). The packages are tasks in the epic `tasks/Round 5/`; the reopened tasks name theirs.

| Step | Packages | Pull request |
| --- | --- | --- |
| 0 | The board and the decisions (this section); [[MYLA-431]] P17, the seed size | two, no seed and the seed's own |
| A1 Toolchain | [[MYLA-414]] P1 interpreter, [[MYLA-415]] P2 lowering and native copies, [[MYLA-416]] P3a lexer and parser, [[MYLA-417]] P3b checker, [[MYLA-418]] P4 test harness | one, one seed |
| A2 Library | [[MYLA-419]] P5 runtime handles and processes, [[MYLA-420]] P6 text and streams, [[MYLA-421]] P7 regex, [[MYLA-422]] P8 HTTP and URL, [[MYLA-423]] P9 archives, [[MYLA-424]] P10 formats, [[MYLA-425]] P11 numbers and containers, [[MYLA-426]] P12 terminal and small modules, [[MYLA-427]] P13 docs and board; four or five lanes at a time | one, one seed |
| B | [[MYLA-428]] P14 helpers, [[MYLA-429]] P15 map compaction, [[MYLA-430]] P16 `--checked` with the overflow flag, [[MYLA-432]] P18 check time | one or two |

Why A1 comes first: the interpreter is the oracle, and it is wrong about generic integers (H1). Once it traps there, library cases that rely on wrapping will fail as they did after D175, and the library lanes should meet that at their start. A1 before A2 also orders the two cross-package dependencies: `lib/std/rt.my` (P2, then P5) and `std.bench` on unit closures (P3b's `()` as a type argument, then P12).

Each lane turns its reproducers into failing tests first. Before a wave is pushed, its reproducers from both reviews' bundles are re-run on the integrated tip, on every runner they name.

Left for later: [[MYLA-433]] (private fields and methods, a design), [[MYLA-434]] (async trait methods), [[MYLA-435]], [[MYLA-377]], [[MYLA-317]], [[MYLA-368]], and roadmap rows #10, #39 and #40. Part 2 of the review, the whole-codebase pass, is still to come.

## Round 6 (2026-11-12)

What [[Project/Review-2026-11-12]] left after round 5: six tasks reopened by narrow fixes, one bug raised to `high`, and thirteen packages, the tasks of the epic `tasks/Round 6/`. Round 5 itself is closed: its other 46 tasks are `done`.

The lanes are grouped by the files they touch, so they run side by side; a reopened task belongs to the lane of its file.

| Lane | Tasks | Files |
| --- | --- | --- |
| Lowering | [[MYLA-415]] (a closure that captures a recursive enum, copied to a task), [[MYLA-543]] R1 (a use-after-free across operands, an order, two leaks, recursive-enum keys), [[MYLA-542]] | `selfhost/lower.my`, `anf.my`, the drop and copy routines |
| Checker | [[MYLA-417]] (D178's call error on an actor's getter), [[MYLA-394]] (D95 in a shared head), [[MYLA-538]] (an unchecked impl bound, `high`), [[MYLA-544]] R2 | `selfhost/checker.my` |
| Lexer, parser, loader | [[MYLA-413]] (a program's own `std/` read lazily), [[MYLA-545]] R3 | `selfhost/lexer.my`, `parser.my`, `loader.my` |
| Interpreter | [[MYLA-414]] (a lost binding, the memo's growth, packed bytes in a report), [[MYLA-546]] R4 | `selfhost/interp.my` |
| Test harness | [[MYLA-547]] R5 | `selfhost/harness.my`, `lib/std/test.my` |
| Runtime | [[MYLA-548]] R6 | `lib/std/rt.my`, `net.my`, `term.my`, the platform modules |
| HTTP | [[MYLA-549]] R7 (a begun request holds a worker) | `lib/std/http.my` |
| Library | [[MYLA-460]] (the XML stream reader), [[MYLA-550]] R8 (D184's second pass), [[MYLA-553]] R11 | `lib/std/xml.my`; `yaml.my`, `io.my`, `bigint.my`, `archive.my`; `args.my`, the containers |
| Back ends | [[MYLA-551]] R9 (`--checked` traps out of line) | `selfhost/ir_x86.my`, `ir_a64.my` |
| Check time and seeds | [[MYLA-552]] R10 | the loader's cache, `scripts/` |
| Docs and board | [[MYLA-554]] R12 | `docs/`, `tasks/` |
| Generated tests | [[MYLA-555]] R13 | `tests/burn/`, the workflow |

Order: the lowering, checker, interpreter, HTTP and library lanes hold the high findings and come first. R13 only adds tests, so it can start at once, and its generators then guard the other lanes. R10 follows the parser lane, which shares the loader. Toolchain lanes end in one seed (D156).

The owner took the five recommendations of the review's section 4 (2026-11-12): D191, the test child's report as a framed record ([[MYLA-547]]); D192, raw mode restored on SIGINT, SIGTERM and SIGHUP, and D195, a wait on a closed notifier returning at once ([[MYLA-548]]); D193, the receiver's place before the arguments, and D194, a recursive enum as a map key natively ([[MYLA-543]]).

The waves, each one pull request with one seed:

| Wave | Lanes |
| --- | --- |
| 1 | Lowering ([[MYLA-415]], [[MYLA-543]], [[MYLA-542]]), checker ([[MYLA-417]], [[MYLA-394]], [[MYLA-538]], [[MYLA-544]]), interpreter ([[MYLA-414]], [[MYLA-546]]), library A ([[MYLA-460]], [[MYLA-550]]), HTTP ([[MYLA-549]]), generated tests ([[MYLA-555]]) |
| 2 | Lexer, parser and loader ([[MYLA-413]], [[MYLA-545]]), test harness ([[MYLA-547]]), runtime ([[MYLA-548]]), back ends ([[MYLA-551]]), library B ([[MYLA-553]]), and the leftovers of wave 1 (the rest of [[MYLA-546]], [[MYLA-564]], [[MYLA-565]]) |
| 3 | Check time and seeds ([[MYLA-552]], after the loader), docs and board ([[MYLA-554]], last, as it touches every task) |

**Built (2026-11-13).** All three waves are built and every package and reopened task is in `review`, waiting for the owner's sign-off. Wave 1 is pull request #65, merged; waves 2 and 3 are each one pull request still to be opened, wave 2's with its seed commit (`dafd287`, D156), wave 3's to end with one.

The round filed these tasks. Five were fixed in it and wait in `review` with their lanes' packages; the others are candidates for the next round, by area:

| Area | Fixed in the round (`review`) | Candidates for the next round |
| --- | --- | --- |
| Checker and loader | [[MYLA-564]]: an impl type parameter that only a bound names is said so, not told to apply to an impossible type | [[MYLA-584]]: a program's own `std/` directory gets the library's privileges in the checker (raw memory, `__` primitives), as it goes by the `std$` prefix of a name, not by the loader's root (`medium`); [[MYLA-609]]: an integer literal past `int32` in an `if` or `match` arm doesn't take another arm's `int64` |
| Interpreter | [[MYLA-565]]: an invalid spec of `x.format(spec)` on a builtin `T: Format` is reported at the call on every runner | [[MYLA-600]]: a `StringBuilder` holds each byte in a word (a 20 MB string takes 280 MB to build); [[MYLA-604]]: every turn of the scheduler polls every task that waits for a descriptor; [[MYLA-605]]: a builtin's call is found by comparing its name with each builtin's (14 percent of reading lines) |
| Native runtime and back ends | [[MYLA-572]]: a read of `n` bytes no longer allocates `n` before it reads (4 MiB at most); [[MYLA-576]]: an actor's method called from outside no longer leaks 8 bytes a call | [[MYLA-588]]: x86-64 passes `exit`'s status zero-extended; [[MYLA-592]]: a SIGSEGV sent by `kill` is swallowed once; [[MYLA-608]]: a third of a hello world's check is page faults, and huge pages for the heap's chunks take a millisecond off it (`medium`, a decision) |
| Standard library | [[MYLA-580]]: `math.ldexp` clamps the exponent first (`ldexp(1.5, 2147483647)` took 18 s interpreted, 2026-11-12, `b71e0e5`) | [[MYLA-610]]: two comments in `std.task` and `std.time` weigh an import by its check cost before the lazy modules |

The next design is [[MYLA-433]], private fields and methods, as the review suggests: until it, the library's own steps are public and its pages list them as such (`args.check_name`, `bitset.past`, `http.finish`, …, [[MYLA-554]]).

Left for later, as before: [[MYLA-433]] (the one to start next, as a proposal), [[MYLA-434]], [[MYLA-435]], [[MYLA-504]], [[MYLA-530]], [[MYLA-531]], [[MYLA-377]], [[MYLA-317]], [[MYLA-368]]. Part 2 of the review of 9 November, the whole-codebase pass, is still to come.

## Windows (2026-11-14)

The owner's plan for the Windows target ([[MYLA-165]]), decisions D209 to D216. Its tasks are numbered from MYLA-700, apart from the ids other work takes meanwhile.

| Wave | Tasks | Files |
|---|---|---|
| 1 | [[MYLA-700]] the target record (the part of [[MYLA-262]] the port needs); [[MYLA-701]] the platform interface in Myla's terms (D209) | the driver and the backends' target switches; `lib/std/platform*.my`, std.rt, std.fs, std.process, std.io, std.net, the interpreter's primitives |
| 2 | [[MYLA-702]] hello world as a static `.exe`, Wine in CI (D210 to D212, D215) | `selfhost/ir_x86.my`, `runtime_x86.my`, a `platform_windows.my`, the harness |
| 3 | [[MYLA-703]] memory, threads, thread-local state, stack overflow; [[MYLA-704]] files and paths; [[MYLA-705]] processes | `platform_windows.my`, std.rt's runtime, std.path |
| 4 | [[MYLA-706]] IOCP and Winsock; [[MYLA-707]] the terminal and signals; [[MYLA-708]] the Windows runner | `platform_windows.my`, std.rt's reactor, CI |
| 5 | [[MYLA-709]] bootstrapping on Windows (D214, D238 to D241); the hang of wave 4's socket case ([[MYLA-753]], [[MYLA-754]], [[MYLA-756]], D242, D243) | the scripts, a third seed, CI; the poller, std.rt's lock, std.http's keeper |
| 6 | The host's own modules, scratch directories and console lines ([[MYLA-723]], [[MYLA-729]], [[MYLA-734]]); signals and the poller's glances ([[MYLA-744]], [[MYLA-755]]); the platform interface's leftovers ([[MYLA-716]]); debug information on Windows ([[MYLA-757]]); portable process cases and the language server's builtin calls ([[MYLA-727]], [[MYLA-710]]) | the loader and the driver; `platform_windows.my`, the runtime, std.rt; the platform modules, std.io, std.process, std.http; `selfhost/dwarf.my`, the target record; std.process's cases, the language server |

Each wave is one pull request. Wave 1 changes `lib/std/platform_wasm.my`'s interface with the others; a web application developed alongside may touch the same file, so the waves merge master often.

## Round 7 (2026-11-17)

What [[Project/Review-2026-11-17]] left of round 6, the features of 13 November, the website and the Windows waves: of the 78 tasks that waited in `review`, 64 are `done` and 14 are reopened, [[MYLA-715]] is raised to `high`, and eleven packages are the tasks of the epic `tasks/Round 7/`. Master's CI was red at the reviewed commit (`e153ee08`): [[MYLA-705]]'s case on the Windows runner, which comes first in its lane.

The lanes are grouped by the files they touch, so they run side by side; a reopened task belongs to the lane of its file.

| Lane | Package | Reopened tasks in it | Files |
| --- | --- | --- | --- |
| Checker | [[MYLA-790]] R7-1 | [[MYLA-612]] (an operator impl's bounds unchecked), [[MYLA-584]] (`exit` and `cancel` by name) | `selfhost/checker.my` |
| Lowering and ANF | [[MYLA-791]] R7-2 | [[MYLA-543]] (`m.contains(k())`), [[MYLA-551]] (far trap branches on aarch64) | `selfhost/lower.my`, `anf.my`, `ir_a64.my` |
| Interpreter and harness | [[MYLA-792]] R7-3 | [[MYLA-435]] (a generic `#track_caller` function), [[MYLA-547]] (the record in one write); [[MYLA-715]] | `selfhost/interp.my`, `harness.my`, `lib/std/test.my` |
| Parser and loader | [[MYLA-793]] R7-4 | | `selfhost/parser.my`, `loader.my` |
| HTTP | [[MYLA-794]] R7-5 | [[MYLA-549]] (eviction closes the newcomer), [[MYLA-755]] (glances by turns or time) | `lib/std/http.my`, `rt.my` |
| Router and JSON | [[MYLA-795]] R7-6 | [[MYLA-613]] (`static_files` on Windows, patterns) | the router in `lib/std/http.my`, `json.my` |
| Numerics | [[MYLA-796]] R7-7 | [[MYLA-587]] (matrix shapes, `inverse`, cases), [[MYLA-585]] (`sinh`, `tanh`, the implicit module's cost) | `lib/std/matrix*.my`, `float.my`, `math.my`, `fmt.my` |
| XML | [[MYLA-797]] R7-8 | [[MYLA-460]] (a cut character, the DOCTYPE scan) | `lib/std/xml.my` |
| Windows | [[MYLA-798]] R7-9 | [[MYLA-705]] (the red case, `env`'s case, batch names) | `lib/std/platform_windows.my`, `scripts/windows-runner.py` |
| Website | [[MYLA-799]] R7-10 | [[MYLA-630]] (the skip link, a phone's width, the sizes) | `website/`, `learn/` |
| Docs, skill, CI | [[MYLA-800]] R7-11, last | | `docs/`, `.agents/`, `.github/` |

Order: the checker, lowering, interpreter, HTTP, router and numerics lanes hold the high findings and come first. The HTTP and router lanes share `http.my`, and `rt.my` is touched by the HTTP lane's glances, by [[MYLA-547]]'s record and by the lowering lane's ready ring: order them or split by function. The async place writes of [[MYLA-791]] need a test with a second expectation (the same statement in a function that isn't async), as every runner agrees on the wrong answer. Each package names the range of ids its new tasks take (801 to 884).

Eight decisions are the owner's (section 4 of the review), taken on 2026-11-17 as D255 to D262: as the review recommends, except who may add an operator impl, where any module may implement any trait for any type and two impls of the same signature are an error (D257). They are a folder named `std`, `async` on a trait impl's method and who may add an operator impl ([[MYLA-790]]), an implicit module's cost ([[MYLA-793]], [[MYLA-796]]), a case's time limit ([[MYLA-792]]), `static_files`' policy ([[MYLA-795]]), long paths on Windows ([[MYLA-798]]) and the generated tests' full size ([[MYLA-800]]).

They run in two waves on the 4 CPUs of the machine that integrates them: first the checker, lowering, interpreter, HTTP and Windows lanes, then the parser and loader, router, numerics, XML and docs lanes. The website lane waits: another agent works on the website meanwhile.

Left for later, as before: [[MYLA-433]], [[MYLA-434]], [[MYLA-504]], [[MYLA-530]], [[MYLA-531]], [[MYLA-377]], [[MYLA-317]], [[MYLA-368]], and [[MYLA-885]] (the poller in Myla's terms, the box [[MYLA-716]] left). Part 2 of the review of 9 November, the whole-codebase pass, is still to come.

## Round 7's follow-ups (2026-11-18)

What round 7 left open, grouped by the files it touches so that lanes running side by side merge with few conflicts. Master's x86_64-windows suites and its `windows` job were red after round 7's merges, so the concurrency and Windows lane comes first and is merged on its own. Its causes: a hang under Wine ([[MYLA-759]]) and the last of 20 HTTP requests lost on real Windows ([[MYLA-863]]). The Wine prefix's setup, also part of it, is fixed before the wave (PR #83).

**Wave 1**, five lanes side by side:

| Lane | Tasks | Files | Shares, by function, with |
| --- | --- | --- | --- |
| Concurrency and Windows CI | [[MYLA-759]], [[MYLA-863]], [[MYLA-781]], [[MYLA-861]], [[MYLA-819]]'s Windows part (job objects), [[MYLA-745]] | `lib/std/rt.my` (the executor, `await`), `platform_windows.my` (the heap, the poller), `http.my`'s `serve_with` and `Tally`, `tests/burn` | rt.my with Numerics; platform_windows.my with Linux platform; interp.my's `await` with Interpreter |
| Interpreter and harness | [[MYLA-817]], [[MYLA-818]], [[MYLA-819]]'s Linux part | `selfhost/interp.my`, `harness.my`, `driver.my`, `main.my`, `lib/std/test.my` | interp.my with both others |
| Compiler | [[MYLA-802]], [[MYLA-826]] | `selfhost/checker.my`, `ir_a64.my`; the wasm32 tools' stack (`tools/wasm/`, the website's agent's) | |
| Numerics | [[MYLA-843]], [[MYLA-849]], [[MYLA-850]], [[MYLA-851]] | `lib/std/num.my`, `hash.my`, `json.my`, `scripts/gen_std_linalg.py`; rt.my's float printing; interp.my and lower.my for a caller's position | rt.my |
| Linux platform | [[MYLA-758]], [[MYLA-862]] | `platform.my` and `platform_aarch64.my` made one module over per-architecture call numbers; `process.my` | platform_windows.my's `run_with` |

The concurrency lane is merged on its own as soon as it is done; the other four together after it, the Linux platform last, as it reshapes two whole modules. Each lane's new tasks take ids from its own range of 886 to 925.

**Wave 2**, after wave 1 (PRs #83 and #84): one lane, HTTP and files: [[MYLA-833]] (a slow reader parked), [[MYLA-841]] (where a link leads) and [[MYLA-842]] (the check and the open as two steps). Both 833 and 841 need a new primitive, so this lane alone stages the seeds (D207), once for both; 841's primitive goes into the one Linux module wave 1 made. After that `Stage:` commit it lands [[MYLA-758]]'s second half (`platform_aarch64.my` removed, branch `myla-758-second-half`), which aarch64's seed couldn't bootstrap before, and [[MYLA-819]]'s last part (`myla test` itself in a job object on Windows, `selfhost/driver.my`).

**Then, the native runners** ([[MYLA-926]], D296): CI's tests on `ubuntu-24.04-arm` and `windows-latest` instead of qemu and Wine, which stay for local experiments only.

Not in a wave: [[MYLA-885]] (the poller in Myla's terms) would rewrite the poller in every platform module, after both platform lanes; [[MYLA-799]] (the website) waits for its agent. The tasks round 7 left in `review` wait for the owner's sign-off.

## Round 8 (2026-12-01)

The open tasks grouped into packages that run side by side, each by one sub-agent (Claude Opus 5.5) in a worktree of its own, with one coordinator that hands out the packages, merges them and keeps master building. Planned on 2026-12-01 at `ef259b4`, when 160 of 621 tasks were open: 75 waiting for the owner's review, 85 to work on, to which this round adds 17 new ones ([[MYLA-976]] to [[MYLA-992]]) from the GUI plan ([[Project/GUI-plan]], D314) and the owner's request for the language changes (long statements over several lines, a call's trailing block, and the small forms beside them).

The packages are cut by the files they touch. Two packages that share a file touch different functions of it, and their merge order is given.

### Wave 1: twelve packages side by side

| Package | Tasks, in the lane's order | Files | Merges |
| --- | --- | --- | --- |
| **L1** Lines and lists | [[MYLA-589]] (long statements over several lines), [[MYLA-988]] (`if` and `for` as list elements) | `selfhost/lexer.my`, the parser's list literal, `grammar/`, the tree-sitter grammar, the language pages, the skill | 4th |
| **L2** Calls | [[MYLA-987]] (named arguments), [[MYLA-989]] (`.Title` where an enum is expected), [[MYLA-991]] (a variant as a function value), [[MYLA-990]] (a call's trailing block, its two steps) | the parser's calls and primary expressions, `selfhost/checker.my` (`fill_in`, expected types), `grammar/`, the language pages, the skill | 5th, on L1 |
| **C** Compiler bugs | [[MYLA-948]], [[MYLA-952]], [[MYLA-953]], [[MYLA-954]], [[MYLA-972]], [[MYLA-902]], [[MYLA-624]], [[MYLA-775]], [[MYLA-718]], [[MYLA-724]] | `selfhost/checker.my`, `lower.my`, `interp.my`, `harness.my`, `gen_main.my`, the assembly's symbol names | 1st |
| **S** Native speed | [[MYLA-949]] (`list.filled`), [[MYLA-951]] (slices), [[MYLA-950]] (`float32` through `float64`), [[MYLA-947]] (small `var self` methods across modules), then [[MYLA-929]] (aarch64's 5×: find the cause, fix what is one), and [[MYLA-368]] as far as time allows | `selfhost/lower.my`, `inline.my`, `ir_x86.my`, `ir_a64.my`, `lib/std/list.my`, `lib/std/slice.my`, `benchmarks/` | 2nd |
| **T** Tasks and the runtime | [[MYLA-992]] (a task group), [[MYLA-296]] (the timer lock), [[MYLA-531]] (four events a wait), [[MYLA-885]] (the poller in Myla's terms), [[MYLA-887]], [[MYLA-928]] (a worker's address space), [[MYLA-504]] | `lib/std/task.my`, `lib/std/rt.my`, the poller's functions of `lib/std/platform*.my` | 3rd |
| **W** Windows on a screen | [[MYLA-984]] (Unix sockets) beside [[MYLA-985]] (std.window and its headless backend), then [[MYLA-986]] (X11) | `lib/std/net.my`, the socket functions of `lib/std/platform*.my`, `lib/std/window*.my` (new) | 6th |
| **F** Fonts | [[MYLA-976]] (where every character is), [[MYLA-977]] (truncation), [[MYLA-978]] (a font set, the system's fonts), [[MYLA-979]] (text under a scale, a bounded cache) | `lib/std/font.my` | any |
| **D** Drawing | [[MYLA-980]] (clip to a path), [[MYLA-981]] (layers, shadows), [[MYLA-982]] (scroll, BGRA, a faster mask blend) | `lib/std/draw.my`, one function of `lib/std/image.my` | any |
| **U** Unicode | [[MYLA-983]] | `lib/std/unicode.my` (new), its generator, the vendored conformance files | any |
| **M** Library leftovers | [[MYLA-910]], [[MYLA-911]] (floats' shortest digits), [[MYLA-377]] (`std.num` on `std.bigint`), [[MYLA-628]] (panics that point at the caller), [[MYLA-927]], [[MYLA-530]] (std.http's parked responses and keep-alive cost), [[MYLA-189]] (the helpers duplicated across the tools) | `lib/std/num.my`, `lib/std/http.my`, the modules [[MYLA-628]] names, `tools/` | any |
| **X** Website | [[MYLA-630]], [[MYLA-799]], [[MYLA-739]], under [[MYLA-159]] | `website/` | any |
| **B** Board and documents | [[MYLA-193]] (a heading per decision), [[MYLA-194]] (the board validated in CI), [[MYLA-582]] (the skill's stale claims), [[MYLA-288]] (hard expectations for the recorded answers), [[MYLA-234]] (a tutorial and a Why Myla page), [[MYLA-195]], [[MYLA-155]] (the project tool's lock file and the language server's dependencies) | `docs/`, `tasks/`, `.github/`, the skill, `tests/burn/` golden files, `selfhost/project*.my`, `tools/lsp/` | last (it rewrites `Decisions.md`) |

**X** and **B** need no compiler and can start at once on any day.

Dependencies between packages, each answered inside the lane so that nobody waits:

- **W on D**: X11 shows BGRA words, which [[MYLA-982]] adds to std.image. Until D is merged, W keeps a private conversion in `window_x11.my` and names it on the task; the coordinator replaces it.
- **F on U**: [[MYLA-976]]'s cursor moves by characters until std.unicode's grapheme clusters exist; the box that uses them stays open on the task.
- **L2 on L1**: [[MYLA-989]]'s rule for a line that starts with `.` is [[MYLA-589]]'s. L2 starts from L1's first commit for [[MYLA-589]] (the coordinator hands it over as soon as its tests pass), not from the end of L1.
- **C, S and L2 share `checker.my` or `lower.my`** in different functions (C: name resolution, the harness's defaults, the lowering of a `match` arm; S: the lowering of list builtins and method calls; L2: call arguments). The merge order above puts the bug fixes under the features.

### Wave 2: after wave 1 is merged

| Package | Tasks | Why it waits |
| --- | --- | --- |
| **G** Grammar tooling | [[MYLA-154]] (the TextMate grammar from the EBNF), [[MYLA-583]] (Myla's own keyword list), [[MYLA-188]] (the language server's completion and cancellation), [[MYLA-196]] (snippets) | It generates from the grammar that L1 and L2 change |
| **K** One table for builtins | [[MYLA-181]], [[MYLA-185]] (layout constants and a typed table of runtime helpers) | It rewrites the dispatch in the checker, the interpreter and the lowering, which five packages of wave 1 touch. Alone, on the merged tree |
| **H** The `#test` convention | [[MYLA-184]] (1,164 functions of `selfhost/` without cases) | Mechanical and everywhere in `selfhost/`; split by file among several agents once nothing else is open there |
| **N** Windows on Windows | [[MYLA-930]], [[MYLA-932]], [[MYLA-940]], [[MYLA-944]], [[MYLA-863]], [[MYLA-760]], [[MYLA-780]], [[MYLA-886]], [[MYLA-888]], [[MYLA-945]], [[MYLA-946]], under [[MYLA-926]] and [[MYLA-165]] | Its tests run on CI's Windows runner (D296), so the lane works through pull-request runs, one change at a time; it can run beside wave 1 if the coordinator opens its pull request early |
| **V** std.window's other backends | Windows (`user32`, `gdi32`, a window procedure on a thread of the platform layer's), the browser (a canvas and a host-driven loop): tasks to write once [[MYLA-985]]'s interface is accepted | The interface first; Windows also needs N's runner |

### Not in this round

| Tasks | Why |
| --- | --- |
| The 75 tasks in `review` | Built; they wait for the owner. A review round as [[Project/Review-2026-11-17]] was (read-only agents that re-run each task's evidence and write verdicts) can run beside wave 1 on request: package **R** |
| [[MYLA-433]] (private fields), [[MYLA-434]] (async trait methods), [[MYLA-227]] (bodies checked against bounds), [[MYLA-274]] (non-reentrant actor methods) | Each starts with a design the owner decides. One agent can write the four proposals beside wave 1 (package **P**, documents only); [[MYLA-433]] is the one the GUI plan asks for before a framework's API is published |
| [[MYLA-245]], [[MYLA-262]], [[MYLA-265]], [[MYLA-269]], [[MYLA-272]], [[MYLA-62]] | The platform and toolchain structure: design rounds, partly decided since (D130, D209, D305, D306, D314) |
| [[MYLA-166]], [[MYLA-241]], [[MYLA-505]], [[MYLA-164]] | The C FFI both ways and macOS: large, and each a design first |
| [[MYLA-257]], [[MYLA-317]], [[MYLA-260]], [[MYLA-259]], [[MYLA-270]], [[MYLA-776]], [[MYLA-777]], [[MYLA-116]] | Research or large backend work (register allocation, the interpreter's speed, debug information), or work that needs hardware ([[MYLA-270]]) |
| [[MYLA-63]], [[MYLA-314]], [[MYLA-165]], [[MYLA-159]], [[MYLA-926]] | Umbrellas: they close when their tasks do |

### Rules for a lane

An agent is given its package's tasks and this section.

1. Read `AGENTS.md`, the `myla` skill and your tasks. Work in a worktree of your own, on a branch `r8/<package>` from the round's branch. Take your tasks in the order given; set each to `in-progress` when you start it.
2. Change only the files your package owns. A helper you need from another package is written privately in your own file and named on the task.
3. Write the test first and see it fail. A language or compiler change is tested on both runners (`run_source_both_now`), registered for aarch64 and wasm32, and keeps the bootstrap's fixed point (`scripts/bootstrap.sh`). A library change passes `myla test lib/std/<m>.my --stdlib lib`, then `--native`.
4. Never run `scripts/update-seed.sh` and never commit a seed or `selfhost/embedded_std.my`; don't commit the generated tree-sitter files either (`editor/tree-sitter-myla/src/`, `grammar.js`): say on the task that the grammar changed. If your work can't go on without a new seed (the compiler or std must *use* what you added, D207), stop at the compiler's side and tell the coordinator.
5. New syntax isn't used in `selfhost/` or `lib/std/` in this round.
6. A decision your task proposes is written into the task as a proposed row, with the number the coordinator gave your package, not into `Decisions.md`. A follow-up you find is a new task with an ID from your package's block.
7. When a task is done: self-review the diff, tick its boxes with evidence (test output before and after, measurements, program output), set it to `review`, commit with the task's ID, and report to the coordinator. A task you can't finish stays `in-progress` with what blocks it written down.

| Package | Decision numbers | Task IDs for follow-ups |
| --- | --- | --- |
| L1 | D315, D316 | MYLA-993 to 999 |
| L2 | D317 to D321 | MYLA-1000 to 1009 |
| C | D322, D323 | MYLA-1010 to 1019 |
| S | D324, D325 | MYLA-1020 to 1029 |
| T | D326, D327 | MYLA-1030 to 1039 |
| W | D328 to D330 | MYLA-1040 to 1049 |
| F | D331 | MYLA-1050 to 1059 |
| D | D332 | MYLA-1060 to 1069 |
| U | D333 | MYLA-1070 to 1079 |
| M | D334 | MYLA-1080 to 1089 |
| X, B | D335, D336 | MYLA-1090 to 1099 |

Unused numbers are given back at the end; the image branch had to renumber its tasks and its decision past master's, which this table avoids.

### The coordinator

1. Opens the round's branch, starts the lanes, and answers their questions; hands L2 its start from L1.
2. Merges finished lanes in the order of the table, one at a time. After each merge: regenerates `selfhost/embedded_std.my` and the tree-sitter grammar, runs `scripts/bootstrap.sh` (the fixed point) and `scripts/check-seed.sh`, then the suites the merge touches, then `scripts/test.sh` before the round's pull request.
3. Makes the `Stage:` commits (D207), at most one after the compiler packages and one after the library ones.
4. Writes the proposed decisions into `Decisions.md` for the owner to accept, replaces the private helpers, renumbers nothing.
5. Re-runs the GUI plan's probes on the merged tree ([[Project/GUI-plan/Rendering]]: the frame's times and the picture's bytes) and records what the speed and drawing packages changed.
6. Opens one pull request for wave 1 with every lane's evidence linked, and reports what is left.

### Wave 1's outcome (2026-12-02)

All twelve packages and the two side lanes (R, the review; P, the proposals) ran and are merged on the round's branch, in 156 commits. The board went from 85 tasks to work on to 128 in `review`, 13 `in-progress` and 69 in `todo` or `backlog` (671 tasks, the round's follow-ups included).

| Package | Result |
| --- | --- |
| L1, L2 | [[MYLA-589]], [[MYLA-988]], [[MYLA-987]], [[MYLA-989]], [[MYLA-991]] and [[MYLA-990]] (both steps) built; D315 to D321 proposed. Where the two met (a leading `.` after a block's `{`, the grammar's sampler, the tree-sitter conflicts of a trailing block) was settled after the merge |
| C | Eleven bugs fixed, among them the review's native miscompile ([[MYLA-1101]]) and [[MYLA-1100]]; [[MYLA-902]] in part |
| S | [[MYLA-949]], [[MYLA-951]] and [[MYLA-929]]'s first step built; [[MYLA-950]], [[MYLA-947]] and [[MYLA-368]] in part ([[MYLA-1020]], [[MYLA-1021]]) |
| T | [[MYLA-992]], [[MYLA-531]], [[MYLA-296]], [[MYLA-885]] and, after the `Stage:` commit, [[MYLA-887]]; [[MYLA-928]] in part ([[MYLA-1030]]); [[MYLA-504]] left, with the reason |
| W | [[MYLA-984]], [[MYLA-985]], [[MYLA-986]]: a window on a real X server (Xvfb), no primitive of its own |
| F, D, U | [[MYLA-976]] to [[MYLA-982]] and [[MYLA-983]]; then [[MYLA-1102]] from the review |
| M | [[MYLA-628]], [[MYLA-911]] with [[MYLA-910]], [[MYLA-927]], [[MYLA-189]]'s tools; [[MYLA-530]] and [[MYLA-377]] measured and found not worth doing |
| X | [[MYLA-799]], [[MYLA-630]], [[MYLA-739]] |
| B | [[MYLA-194]], [[MYLA-582]], [[MYLA-195]], [[MYLA-155]], [[MYLA-234]], [[MYLA-193]]; [[MYLA-288]] in part |
| R | [[Project/Review-2026-12-02]]: 50 accept, 13 with a note, 4 reopen, 8 that need Windows; four bugs, [[MYLA-1101]] to [[MYLA-1104]] |
| P | [[Project/Proposals]]: four proposals for the owner |

What the coordinator did beside merging: the seeds staged once (all three are the current compiler, so `lib/std/` and `selfhost/` may use the round's syntax); D315 to D334 written as proposed decisions; the tree-sitter grammar's conflicts for a trailing block; `Truncation.Off` and the X11 events' `MouseButton`, two variant names that read as other names; the pinned expectations re-pinned (115 token files lose NEWLINE tokens, no tree changes).

What the full suite found on the merged tree (`scripts/test.sh`, 2,167 tests): aarch64 programs with tasks didn't assemble, because [[MYLA-887]]'s `__clock_ts` sits at offset 4800 of a worker's block and an `add`'s immediate holds 12 bits (no lane could see it: the offset is used only after the `Stage:` commit); and five expectations the round's changes moved. With those fixed every suite that had failed passes when run again; the one failure left is [[MYLA-1105]], an image test that depends on the installed Pillow. The whole suite wasn't run a second time after those fixes.

What a lane couldn't check: nothing ran on Windows or on aarch64 hardware (CI's `burn-windows` and arm jobs do); aarch64 ran under qemu. The container was restarted once with fourteen lanes at work, most likely out of memory; six at a time went through.

Rendering, measured before and after on the GUI plan's probe ([[Project/GUI-plan/Rendering#after-round-8]]): a 960×640 frame 3.2 ms → 0.85 ms, a 1080p page of 5,680 glyphs 16–17 ms → 5.1 ms, the picture the same bytes.

Left for wave 2 beside its table above: [[MYLA-1103]], [[MYLA-1104]] (the review's two unassigned bugs), `#track_caller` on four of std.list's methods ([[MYLA-628]]'s open box), and the follow-ups the lanes filed (MYLA-993 to 996, 1000 to 1002, 1010, 1020, 1021, 1030, 1040 to 1045, 1050, 1060, 1061, 1070, 1071, 1080 to 1082, 1090, 1095).

### Wave 2, as started (2026-12-02)

Wave 1 is pull request #91. Wave 2 goes on from its tip, at most six lanes at a time (fourteen at once ran the machine out of memory), with the same rules for a lane. The packages as cut now, the table of wave 2 above refined by what wave 1 left:

| Package | Tasks | Files | When |
| --- | --- | --- | --- |
| **G** Grammar tooling | [[MYLA-583]] (Myla's own keyword list), [[MYLA-154]] (the TextMate grammar from the EBNF), [[MYLA-993]] (tree-sitter's external scanner for continued lines), [[MYLA-1002]] (a named argument resolved to its parameter), [[MYLA-188]] (completion, cancellation), [[MYLA-196]] (snippets), [[MYLA-1001]] | `grammar/`, `tools/grammar/`, `tools/lsp/`, `editor/`, `vscode-extension/` | now |
| **C2** Compiler follow-ups | [[MYLA-1103]] (a deferred block's verdict), [[MYLA-1104]] (module ids), [[MYLA-996]] (the checker types a list with `if` and `for` elements), [[MYLA-1000]] (messages in a collecting block), [[MYLA-994]] (a warning for a lone `- x` line), [[MYLA-1010]] (a dropped `Result` warns, D322) | `selfhost/checker.my`, `loader.my`, `harness.my`, `interp.my`, `parser.my` | now |
| **L3** Library follow-ups | [[MYLA-628]]'s open box (`#track_caller` on four of std.list's methods), [[MYLA-1050]] (carets at grapheme clusters, breaks by line-break class), [[MYLA-1060]], [[MYLA-1061]] (unbounded radii and lines in std.imgproc and std.draw), [[MYLA-1080]] (a float32's shortest digits), [[MYLA-1070]] (std.term's widths: the options measured for the owner), [[MYLA-1105]] (the Pillow-dependent test) | `lib/std/list.my`, `font.my`, `imgproc.my`, `draw.my`, `num.my`, `rt.my`'s float32 printing, the image tests | now |
| **V** Windows and the browser | [[MYLA-1106]] (std.window on Windows), then [[MYLA-1107]]'s design and prototypes | `lib/std/window_windows.my`, `platform_windows.my`'s window functions, the import table, the runtime's window procedure; `tools/wasm/` | now |
| **N** Windows on Windows | the tasks under [[MYLA-926]] and [[MYLA-165]] listed in wave 2's first table | by pull request #91's Windows jobs | once #91's first run says what fails there |
| **K** One table for builtins | [[MYLA-181]], [[MYLA-185]] | the dispatch of builtins in `checker.my`, `interp.my`, `lower.my` | after C2 is merged, alone in those files |
| **H** The `#test` convention | [[MYLA-184]] | every file of `selfhost/` | last, split by file |

| Package | Decision numbers | Task IDs for follow-ups |
| --- | --- | --- |
| G | D337 | MYLA-1110 to 1119 |
| C2 | D338 to D340 | MYLA-1120 to 1129 |
| L3 | D341, D342 | MYLA-1130 to 1139 |
| V | D343 to D345 | MYLA-1140 to 1149 |
| K | D346 | MYLA-1150 to 1159 |
| H | – | MYLA-1160 to 1169 |

New in wave 2: `lib/std/` and `selfhost/` may use round 8's syntax, since the seeds know it; a lane that does says so on its task. Each lane commits after every step and runs one heavy thing at a time.

### Wave 2's outcome (2026-12-02)

Nine lanes ran, at most five at a time, and are merged on pull request #91's branch.

| Package | Result |
| --- | --- |
| G | [[MYLA-583]], [[MYLA-993]], [[MYLA-154]], [[MYLA-1002]], [[MYLA-1001]], [[MYLA-188]], [[MYLA-196]]; D337 proposed |
| C2 | [[MYLA-1103]], [[MYLA-1104]], [[MYLA-996]], [[MYLA-1000]], [[MYLA-994]]; [[MYLA-1010]] measured (31 warnings in the repository's own sources) and left for D322's acceptance; D338 proposed |
| L3 | [[MYLA-628]]'s list methods, [[MYLA-1050]], [[MYLA-1105]], [[MYLA-1060]], [[MYLA-1061]], [[MYLA-1080]]; [[MYLA-1070]]'s three options measured for the owner; D341, D342 proposed |
| V | [[MYLA-1106]]: std.window on Windows, its end-to-end test passing on CI's Windows runner; [[MYLA-1107]]'s three loops measured, the choice the owner's; D343 to D345 proposed |
| N | Every Windows failure of the pull request's first runs traced to a test or its setup and fixed; [[MYLA-760]], [[MYLA-888]], [[MYLA-780]]; [[MYLA-930]], [[MYLA-932]], [[MYLA-940]], [[MYLA-944]] to review. Left: [[MYLA-863]], [[MYLA-945]], [[MYLA-946]] (measurements on the native runner), [[MYLA-886]] |
| K | [[MYLA-181]]: one table of builtins for the checker, the interpreter and the lowering, the generated code of 34 compared files unchanged; D346 proposed. [[MYLA-185]] not started |
| T, again | The poller's wait without an allocation ([[MYLA-885]]), after CI's native aarch64 runner failed `test_reactor_scaling`'s round trips twice (about 2× beside 50,000 waiting frames, where master passed). No cause was found by counting: the branch does no more work beside the crowd than master. The test passed on the third run; it now prints its three timings on every run |
| H1, H2 | [[MYLA-184]]: 813 cases added, no behaviour changed; the share of value-returning functions with cases 60 % → 74 % (the front end's files 81 %, the back end's 78 %; `embedded_std.my`'s 183 generated functions count against it). [[MYLA-1165]] found: a `#test` on a method whose `impl` is in another module than its type never runs |

What CI showed that the lanes' machine couldn't: the aarch64 seed staged before the aarch64 offset fix was itself a compiler with the bug (staged again); the Windows runner's bundle lacked the font two new examples read; six suites on the native Windows runner and two under Wine failed on wave 1's new tests; and pushes made while a run was going cancelled its long jobs, so no run completed until pushes were held back. The first complete run with every job passing was on `2543b8a9`.

Open after wave 2: the round-trips test on native aarch64 (to be watched through its printed timings); [[MYLA-1165]]; [[MYLA-1010]]; [[MYLA-185]]; the tasks done in part in wave 1 ([[MYLA-950]], [[MYLA-947]], [[MYLA-368]], [[MYLA-902]], [[MYLA-928]], [[MYLA-288]]); the follow-ups filed (MYLA-1110 to 1112, 1120, 1130, 1131, 1140 to 1146, 1150); and the owner's choices: D315 to D346 as proposed, the page's loop (D345), std.term's widths ([[MYLA-1070]]), the four proposals of [[Project/Proposals]].

### Accepted (2026-12-02)

The owner reviewed and accepted D315 to D346 as proposed (the 21 of those numbers that were used); pull request #91 with both waves is merged. With D322 accepted, [[MYLA-1010]] (a dropped `Result` warns) can be built: its 31 places in the repository's own sources are listed on the task. With D345, [[MYLA-1146]] builds the page's loop on the browsers' promise integration first.

## Round 9 (2026-12-02)

The declarative framework itself, on what round 8 built, by the owner's choices of 2026-12-02: a model with messages first and view-local state later; the framework in `lib/ui`, next to `lib/std`; private fields ([[MYLA-433]]) later, together with view-local state; and `myla run` as build-and-run with a new `myla interp` for the interpreter. Round 8's rules for a lane hold.

### Wave 1

| Package | Tasks, in order | Files |
| --- | --- | --- |
| **U** The framework's core | [[MYLA-1182]] (views, modifiers, layout), [[MYLA-1183]] (the element tree, events, painting), [[MYLA-1184]] (the app loop), [[MYLA-1185]] (the test driver and pictures) | `lib/ui/` (new), `docs/Architecture/UI.md` |
| **R** `run` and `interp` | [[MYLA-1180]] | `selfhost/main.my`, `driver.my`, the docs, the skill, the suites' helpers |
| **P** A second library | [[MYLA-1181]] | `selfhost/loader.my`, `stdroot.my`, the embedding, the project tool, the language server |
| **F** Two open findings | [[MYLA-1165]] (a `#test` on a method whose `impl` is in another module never runs), then [[MYLA-1010]] (a dropped `Result` warns, D322) | `selfhost/interp.my`, `harness.my`, `checker.my`; the 31 places |

U doesn't wait for P: inside `lib/ui` the modules import each other relatively, and its tests are files of that directory, run with `--stdlib lib`. `import ui.…` from a program outside comes with P, and the examples in `examples/` with wave 2.

### Wave 2

[[MYLA-1186]] (the controls), [[MYLA-1187]] (scroll views and lists), [[MYLA-1188]] (examples, the guide, the reference), side by side once U is merged.

| Package | Decision numbers | Task IDs for follow-ups |
| --- | --- | --- |
| U | D351 to D355 | MYLA-1190 to 1199 |
| R | D349 | MYLA-1200 to 1204 |
| P | D350 | MYLA-1205 to 1209 |
| F | D356 | MYLA-1210 to 1214 |

### Outcome (2026-12-03)

Both waves are merged on the round's branch; the bootstrap reaches its fixed point, the committed seed builds the sources (no `Stage:` commit was needed), and the suites the round touches pass on the merged tree, run one at a time. Wave 2 ran as six lanes, the last of them merging the others into itself where nine files of `lib/ui` conflicted.

| Package | Tasks | What it left |
| --- | --- | --- |
| U | [[MYLA-1182]] to [[MYLA-1185]], in review | `lib/ui`: views, layout, the element tree, painting, the app loop, the test driver; [[Architecture/UI]] |
| R | [[MYLA-1180]], in review | `myla run` builds into a cache and runs; `myla interp` interprets (D349). A runtime error under `run` has no source line yet ([[MYLA-1201]]) |
| P | [[MYLA-1181]], in review | `ui` is a library root beside `std` (D350). Its modules are read whole, dearer than std's ([[MYLA-1205]]) |
| F | [[MYLA-1165]], [[MYLA-1010]], in review | Cases on methods of imported types run (none had been failing unseen); a dropped `Result` warns, and the 31 places are handled; `let _ =` may repeat (D356) |
| UC | [[MYLA-1186]], in review | The text field (caret, selection, keys by grapheme cluster), styles as functions for every control (D357, D358), checkbox, stepper, segmented picker, progress, label, link. Waiting for std.window: the clipboard ([[MYLA-1215]]), click counts ([[MYLA-1216]]), cursors ([[MYLA-1219]]); popups ([[MYLA-1217]]) |
| US | [[MYLA-1187]], [[MYLA-1245]], in review | `scroll_view`, `list` (100,000 items keep 81 elements alive; a wheel's notch about 2 ms), `grid` (D359, D360). Measured rows and sections are [[MYLA-1226]]; a scroll view still lays out all its content ([[MYLA-1229]]) |
| UG | [[MYLA-1188]], in review | Four examples (`ui_converter`, `ui_settings`, `ui_timer`, `ui_notes`), [[Tutorial/Building-a-user-interface]], [[Language/UI-library]] kept complete by a test, the skill's `reference/ui.md`. A first user's notes: [[MYLA-1241]] to [[MYLA-1244]] |
| W2 | [[MYLA-1190]], in review | `w.waker()` and `Event.Wake` (D361): the loop sleeps; a model with a running job went from 1,484 system calls a second to 13 |
| C | [[MYLA-1191]], [[MYLA-1192]], in review | Only the entry file's `#main` counts (D362); a variant value solves a generic call's type parameters (D363) |

**Open after the round.** Two native-code bugs with the same shape, an async lambda with an expression body of unit type that the interpreter runs and `myla build` refuses with an internal error ([[MYLA-1240]], [[MYLA-1235]]). A whole frame with a shadow at scale 2 costs about 45 ms, without one 6 ms, a frame after one change about 1 ms: the shadow is std.draw's ([[MYLA-1218]]), as are `Canvas.scroll` and fills copying a byte at a time ([[MYLA-1225]]). Nothing of `lib/ui` has run in a window on Windows or on a real display with real input: under Xvfb the loop and the waker were measured, the pictures are the headless window's. D349 to D363 are on [[Project/Decisions]] as proposed, for the owner.

### Accepted (2026-12-03)

The owner ran the examples under WSL and on Windows 11 ("what I tested so far works like a charm") and accepted D349 and D351 to D363. D350 stays proposed: a file or folder called `ui` is common in programs, and refusing it is the kind of friction Myla is meant to avoid; what replaces part (3) of it is open.

D350 was accepted the same day with its part (3) replaced: only `std` is reserved, `ui` is looked up as any other name (the program, its packages, the library, each for the whole path), a program's own `ui` modules live beside the library's, and a clash that leads to an error gets a note ([[MYLA-1181]]). The language server now follows a module's `pub from … import` lines, so a name imported through the `ui` facade resolves to its declaration.
