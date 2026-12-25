# Proposals

Language designs written for the owner to decide, one page each: the problem with examples from the repository, what other languages do, the alternatives with what each costs the checker, the interpreter, the back ends and existing code (measured), a recommendation, the decision row as it would be worded, a staged plan and the open questions. A proposal decides nothing: an accepted one becomes a row of [[Project/Decisions]] and its task's work.

[SUBPAGES]

| Page | Task | Recommendation |
| --- | --- | --- |
| [[Project/Proposals/Private-fields-and-methods]] | [[MYLA-433]] | A `priv` marker on fields and methods, private to the package (std, a `--package`, the program); nothing breaks, std can hide 627 of its 706 public fields |
| [[Project/Proposals/Async-trait-methods]] | [[MYLA-434]] | Async methods in traits, resolved per instance as every trait call is; then actors implementing all-async traits. std.io gets `AsyncRead` and `AsyncWrite` and one buffered reader |
| [[Project/Proposals/Generic-bodies-and-bounds]] | [[MYLA-227]] | Already met: the checker checks generic bodies once. Record it, document what an instance still decides, refuse `impl Format for` a list (a bug found here) |
| [[Project/Proposals/Non-reentrant-actor-methods]] | [[MYLA-274]] | No method kind: a turn in std.task (a notifier with one permit), which works today, and the pattern documented |
| [[Project/Proposals/View-local-state]] | [[MYLA-433]], [[MYLA-1324]] | A view's own state in slots kept by element (`local`), erased as std.json's `Json` with no language change; components without jobs as functions; private fields first, a library root a package; tier 3 later (step 3 of the GUI plan, 2026-12-06) |
| [[Project/Proposals/View-declaration-compared]] | [[MYLA-1482]] | None (for the owner to judge D397 from source): four real views written with slots and as a `view` declaration, line counts, what each makes the reader hold, the assumptions option C needed and the open questions |
| [[Project/Proposals/Accessibility]] | [[MYLA-1594]] | One accessibility snapshot of the semantic tree that each platform's bridge answers from: the tree completed and audited first, then the browser's ARIA mirror and AT-SPI2 in Myla (a std.dbus module) side by side, then MSAA in the runtime on Windows; UI Automation decided again after a check with screen readers (step 4 of the GUI plan, 2026-12-09) |
| [[Project/Proposals/Internationalization]] | [[MYLA-1630]] | Messages as values: catalogs in a strict Fluent subset, checked by `myla i18n` and compiled into typed constructors (`msg.files_deleted(n)`), resolved by lib/ui from the locale in its environment; a CLDR subset per shipped locale; right-to-left first as mirroring; text widened by fonts (Greek, Cyrillic, CJK by fallback), bidi and shaping decided later (2026-12-10) |
| [[Project/Proposals/Hardware-acceleration]] | [[MYLA-2030]] | SIMD, threads and GPU, measured: scalar code first (two copies and a slow conversion in the way of a 4K frame, real `float32`, registers on aarch64), then a small set of 128-bit loops in the runtime that keep every bit; vector types and a GPU renderer wait for a need that is on record (2026-12-24) |
| [[Project/Proposals/CI-time]] | [[MYLA-2050]] | Where CI's 72 minutes go, measured: one job decides, the whole suite on one aarch64 runner. Waiting and repeated work are out already; the burn jobs in shards bring a pull request to about 18 minutes, texts and website changes to about 7; no test runs later than today (2026-12-24) |
| [[Project/Proposals/Std-split]] | [[MYLA-2004]], [[MYLA-2006]] | Which big modules of lib/std to split into folders, tried on a copy and measured: `regex` and `jpeg` now, `imgproc`, `http` and the others once messages and the reference name the public module, `int`, `rt` and `digest` never; how tests could reach lib/ui's inside (2026-12-24) |

Written on 2 December 2026 at `e70eda2`, for round 8 ([[Project/Follow-up-plan]]). The measurements of [[Project/Proposals/Private-fields-and-methods]] come from a copy of the checker that logged every member reached across modules; the copy isn't part of the repository.
