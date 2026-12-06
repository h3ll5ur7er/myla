---
id: MYLA-799
title: "R7-10 Website: the skip link, the phone layout, lost output, the storage value, the reference"
type: bug
status: done
priority: medium
labels: [website, round-7]
---
Work package of [[Project/Review-2026-11-17]], lane "Website" (section 5). Files: `website/`. The reproducers are in the review's bundle (`repro-r6/`, with a README per area); each fix turns its reproducer into a test that fails before it. No owner's decision. New tasks it files take ids 877–884.

- [x] [[MYLA-630]] (reopened): the skip link goes to the home page on every deep route; `/quickstart` scrolls sideways on a phone; CodeMirror is 376 kB, not the 66 kB the task states
- [x] **M16**: output printed before a time-out or Stop is lost; recursion is ten times shallower than native (250 against 2,400) and says so nowhere; `{"version":1,"solved":null}` in the browser's storage breaks the learn area, and Import accepts it; 26 reference signatures drop default values; seven docs examples offer Run and can't work in a browser ([[MYLA-631]] to [[MYLA-634]])
- [x] A build that fails on a dead link
- [x] Low: links to `/reference/rt` and `/reference/slice`; `#track_caller`'s anchor is dead; the Windows twins listed as modules; muted text below WCAG AA; the course says an async `main` needs `#main`; four exercises accept a wrong answer; `website/test-results/.last-run.json` is committed
- [x] Not run in round 7's lanes: another agent develops the website meanwhile; this package waits for the owner

## Evidence (round 8, lane X, branch `r8/X`)

Run here: `npm ci`, `npm run build:pages`, `npm test` (node --test 23/23, Vitest 43/43), `npm run e2e` (36/36, Chromium at `/opt/pw-browsers/chromium`), `npm run check-course` (59/59: 55 exercises and 4 wrong answers), `python3 -m unittest tests.burn.test_website` (5/5). The review's bundle (`repro-r6/`) isn't in the repository: each finding was reproduced from its description, as a test that failed before the fix (the e2e tests against the build of `e70eda2`).

**[[MYLA-630]]'s three items**
- Skip link: `href="#main"` resolved against `<base href="/myla/">`, so it went to the home page. It now moves the focus to `<main>` and stays (`App.skip`). e2e "the skip link moves to the content of a deep route, by keyboard": before, the URL became `/myla/#main`; after, Tab focuses the link (visible: screenshot at 390 px shows it over the header), Enter keeps `/myla/docs/types` and focuses `main#main`, the next Tab lands inside the content.
- `/quickstart` on a phone: the steps' grid column grew to the long `git clone` command (272 px too wide at 390 px). One `minmax(0, 1fr)` column and `min-width: 0`: the command scrolls in its own box. The phone test now visits every page of the site (16), not five: before `quickstart` 272 > 0, after 0 on all. Screenshots at 390 and 1280 px look right.
- CodeMirror's size: the 66 kB chunk imported a shared 310 kB one, which the landing page's and the reference's static highlighter pulled in too (it imported `StringStream` from `@codemirror/language`). The tokenizer is now `editor/myla-tokens.ts`, and `highlight.ts` takes `StringStream` from `@codemirror/streamparser` (5 kB, now a direct dependency): CodeMirror is one lazy chunk of 371 kB raw, 103 kB transferred, loaded only with an editor. e2e "highlighted code without an editor near loads no CodeMirror" (`/reference/ioerror`: 613 highlighted tokens, no CodeMirror script). [[MYLA-630]]'s evidence is corrected.

**M16**
- Lost output: the worker posts each write of stdout and stderr (`{id, stream, bytes}`, a patch of `Wasi.prototype.io` in `src/worker/myla.worker.mjs`); `ToolchainService` keeps it (`Printed`) and a Stop or the time limit returns it; the editor shows it while the program runs. e2e "output printed before a Stop is kept" and "… before the time limit is kept" (stdout `one\n`, stderr `two\n` after 10 s): before, the output was empty. Cost: a program printing 20,000 lines took about 0.5 s against 0.3–0.46 s without (noisy, shared machine).
- Recursion: measured 200–250 levels in a browser worker against 1,600–3,200 with `myla run` (`depth(n)` doubling). It can't be raised from a page; a stack overflow now says so in the editor and in an exercise's verdict (`stackNote`, Vitest).
- `{"version":1,"solved":null}`: `readProgress` (`gamification.ts`) keeps what is well formed and drops the rest; Import accepts a file only when nothing was dropped. Vitest (4 cases) and e2e "a damaged progress in storage leaves the learn area working" (four learn pages, no console error) and "Import refuses a damaged progress file": both failed before.
- Default values: `scripts/lib/signature.mjs` puts back what the outline drops, from the declaration in the source (node tests). 131 signatures now show their defaults (127 functions whose source has one, by a separate count: 0 missed); e2e: `fun spec(name: str, about: str = "")` on `/reference/args`. Proper fix in `tools/doc`: [[MYLA-1090]].
- Examples that can't run in a browser: the build runs every `run` example through `play.wasm` (`scripts/lib/browser-examples.mjs`, cached by hash). Of the seven, std.fs's needed a `/tmp` (the worker now gives the in-memory files one, and it runs: e2e); the other six (std.http's, two of std.net's, two of std.process's, std.signal's) become `native`: Check instead of Run, a chip "needs a machine" and a note with what the browser said (e2e on `/reference/process`, screenshot).

**A build that fails on a dead link**: `scripts/lib/links.mjs` (node tests) checks every link of the generated HTML: routes, anchors, files of the repository. On the tree of `e70eda2` it found exactly the review's: `#track_caller` twice, `/reference/rt`, `/reference/slice` (twice). The build now throws on any.

**Low**
- `/reference/rt`, `/reference/slice`: a module's wiki page links to its reference only when the site documents the module, else to GitHub.
- `#track_caller`: the slug keeps `_` as GitHub's does (node test). Item anchors change accordingly (`#function-zip_read`).
- Windows twins: `path_style`, `path_style_windows` and `system_error_windows` are left out of the reference (79 → 76 modules); `path_windows` stays, as any program may import it (Path.md). e2e checks the list.
- Muted text: `--text-faint` was 3.97:1 (dark, on `--bg-raised`) and 3.44:1 (light, on `--bg-sunken`); now 4.82:1 and 4.58:1 at the worst, AA. `--text-muted` was already 6.9:1 or more.
- The course's async `main`: `async fun main()` runs without `#main` (checked with `build/myla run`); chapter 8's introduction and exercise 2 no longer say otherwise, and the `#main` lines are gone from its files.
- Four exercises: Quantum Pair, Combined Power, Pym Particles and The Guide Entry had parameterised functions with one visible case and no hidden one, so returning that case's answer passed. Each has hidden cases now; `check-course.mjs` keeps the four wrong answers and requires them refused (before: "4 wrong", after: 0).
- `website/test-results/` is ignored and its `.last-run.json` removed from git.

`learn/` was edited (the course's files) though the lane owns `website/`: no other lane touches it.

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
