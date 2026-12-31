# Website

The Myla website (D208, [[MYLA-159]]): an Angular app in `website/`, static, deployed to GitHub Pages by CI on every push to master. Its docs, reference and course are generated from the repository, and every code example on it runs the real toolchain in the browser.

[TOC]

## What it is made of

| Part | Where | What |
| --- | --- | --- |
| The app | `website/src/app` | Angular 22: standalone components, signals, zoneless change detection, a lazy route per page. `core/` holds the services (content, toolchain, progress, search, theme), `editor/` the editor, `content/` the renderer of converted pages, `shell/` the header, footer, search palette and toasts, `pages/` the pages |
| The design | `website/src/styles.scss` | Tokens on `:root` (dark first, `[data-theme="light"]` for light), three self-hosted typefaces (Space Grotesk, Inter, JetBrains Mono), the prose of converted pages |
| The docs | `docs/Language*.md`, `docs/Getting-started.md` | Converted at build time by `website/scripts/content.mjs` (below): the wiki is the single source |
| The tutorial | `docs/Tutorial.md`, `docs/Tutorial/*.md` | The lessons at `/tutorial`, in the order `Tutorial.md` lists them, converted as the docs are ([[MYLA-1778]]) |
| The reference | `lib/std/` | `tools/doc` ([[MYLA-632]]) gives each module's public API with its doc comments and `#test` cases, from the self-hosted parser (the language server's outline); each module's page joins it with the module's wiki page A module's page is `/reference/` and the last part of its path (`std.data.json`: `/reference/json`), its wiki page's name; two modules of one name stop the build ([[MYLA-2170]]). |
| The course | `learn/` | Chapters of exercises ([[MYLA-634]], `learn/README.md`) |
| The toolchain | `selfhost/play_main.my`, `tools/wasm/*.mjs` | `play.wasm` ([[MYLA-158]]), the checker and interpreter built for wasm32-wasi, run in a Web Worker |
| The samples | `website/src/app/pages/home/samples/*.my` | The landing page's programs, imported as text (`angular.json`'s loader for `.my`), each ending with its expected output |

## The build

`npm run build` (or `npm run build:pages` for GitHub Pages' base path `/myla/`) runs, in `website/`:

1. `scripts/prepare.mjs`, with the toolchain of `scripts/bootstrap.sh` (`build/myla`, or `$MYLA`):
   - `play.wasm` built from `selfhost/play_main.my`, and `tools/wasm/{myla,wasi,mem_fs,visitor}.mjs` and `src/worker/myla.worker.mjs` copied, into `public/play/`;
   - the live UI demos ([[MYLA-1146]]): `examples/ui_counter.my`, `ui_settings.my` and `ui_todo.my` built for wasm32-wasi into `public/demos/` (`counter.wasm`, …, 2.8 MB each, about 1.1 MB gzipped; the three builds add about 15 s), with `demos.json` (each one's title, file, size and source) and `tools/wasm/{window_host,canvas,mirror,wasi,mem_fs}.mjs`; each demo has the accessibility mirror over its canvas ([[Architecture/UI#the-browsers-mirror]]), which takes the keyboard's focus when the demo starts. The page `/demos` (`src/app/pages/demos/`) shows each beside its source and runs it on a canvas only when the visitor presses its button (a dynamic `import()` of `demos/window_host.mjs`, then `runWindowProgram`; the first frame 100 to 200 ms after the click in the Chromium here), never on load; a browser without JSPI is told it can't run them ([[Language/Standard-library/Window#on-each-system]]). `--skip-wasm` keeps demos already built. Genbeya Lite isn't among them yet ([[MYLA-1463]]);
   - `tools/doc/main.my` built natively and run over the standard library (it leaves out what `lib/std/myla.toml` keeps internal; the script leaves out `platform`, `slice`, `window.com` and `window.mirror`, public but nothing for a reader): `build/website/api.json`;
   - `scripts/content.mjs` writing `public/content/`: `site.json` (the navigation), `search.json` (the search index), `docs/<slug>.json`, `tutorial/<slug>.json`, `reference/<module>.json`, `quickstart.json`, `playground.json` (the repository's single-file examples) and `learn.json`. A signature's default values, which the parser's outline leaves out, come back from the declaration in the source (`scripts/lib/signature.mjs`, [[MYLA-799]]). Then every link in the generated HTML is checked (`scripts/lib/links.mjs`): a route the site doesn't have, an anchor its page doesn't have, or a file of the repository that doesn't exist fails the build, with the list;
   - every `run` example of the docs, the tutorial and the reference run through `play.wasm` as the site's worker runs it (`scripts/lib/browser-examples.mjs`): one that ends without printing its expected output becomes `native` (below). One still running at the time limit stays runnable, as on a busy machine that says nothing. The answers are kept in `build/website/browser-examples.json` by `play.wasm`'s hash and the example, so a rebuild runs only what changed (160 examples, about 40 s on a loaded machine the first time).
2. `ng build`, into `dist/`.
3. `scripts/postbuild.mjs`: `dist/404.html`, a copy of the app, so GitHub Pages answers a deep link (`/myla/docs/types`) with the app, which routes it.

`public/play/`, `public/content/` and `public/demos/` are generated and ignored by git. `npm start` prepares without rebuilding `play.wasm` when there is one, then serves the app with `ng serve`.

### Converting a wiki page

`scripts/lib/markdown.mjs` turns a page into `{ title, html, examples, toc }`:

- The first `#` heading is the title. The `##` and `###` headings get GitHub's anchors (an underscore kept: `#track_caller`) and make the table of contents.
- `[[…]]` links become links to the site's routes: [[Language]] is `/docs`, a `Language/…` page `/docs/<name>`, [[Language/Standard-library]] `/reference`, a module's page `/reference/<module>` when the site documents the module (std.rt's and std.slice's pages link to GitHub), [[Getting-started]] `/quickstart`, [[Tutorial]] `/tutorial` and a lesson `/tutorial/<name>`. Other pages, tasks and files link to the repository on GitHub. Links inside code are left alone.
- A `myla` block becomes `<div class="myla-example" data-i="N">` and the N-th example: its source, its expected output (its trailing `// output:` comment) and its kind. The kinds are `run` (it has a `main`), `check`, `fragment` (`myla fragment`, shown only) and `error` (`myla error`, meant to fail the checker); the build adds `native` for a `run` example a browser can't run (a socket to listen on, a child process, a signal), with what the browser said (`browser`): the editor offers Check, not Run, and says it runs with `myla run`.
- Tables are wrapped to scroll on their own on a narrow screen. Genbeya's `[TOC]` and `[SUBPAGES]` markers are dropped: the site has its own contents.

The app's `DocContentComponent` sets the HTML and mounts an editor on each example's placeholder. It routes the page's links in the app, and rewrites them under the base path, so they open in a new tab too.

## The editor

`<myla-editor>` (`editor/editor.component.ts`) is used everywhere: in converted pages, on the landing page, in the playground and in the exercises.

- **Loading:** it shows its code as plain text first. CodeMirror 6 (`editor/codemirror.ts`, one lazy chunk of 371 kB, 103 kB transferred) loads when the editor comes within 400 px of the screen, so a reference page with dozens of examples stays light, and a page with highlighted code and no editor near doesn't load it at all.
- **The toolchain:** it loads on the first edit or run, not with the page.
- **Syntax:** the tokenizer (`editor/myla-tokens.ts`) follows `docs/Language/Lexical-structure.md`. It handles f-strings with their nested expressions, numbers with suffixes, chars, attributes, and block comments that don't nest. The Myla mode (`editor/myla-language.ts`) makes it a CodeMirror stream language; `editor/highlight.ts` uses it to colour code shown without an editor (signatures, `#test` examples) with nothing of CodeMirror's but its 5 kB `StringStream` (`@codemirror/streamparser`), so those pages don't load CodeMirror ([[MYLA-799]]).
- **Actions:** Run, Test (when the code has `#test` cases), Check (for `check` and `error` examples), Reset, Copy, and Open in the playground, which carries the code in the URL. Ctrl+Enter does the editor's main action. Diagnostics from `play check` show as you type.
- **Output:** shown while the program runs (the worker posts each write to stdout and stderr), and kept when a Stop or the time limit ends it; compared with the example's expected output when it has one. A stack overflow says that a browser goes about 200 calls deep (a Web Worker's stack), `myla run` about 2,400 and a built program far more.

`play.wasm` checks and interprets (`play check`, `run`, `test`: `cmd_interp` and `cmd_test`); nothing is compiled in the page. So what `myla interp` runs, the site runs, whatever the native back ends can build: trait objects, for one.

`ToolchainService` fetches and compiles `play.wasm` once and shares the compiled module with Web Workers (`public/play/worker.mjs`).
- **Checks** go to one worker that lives on.
- **Runs and tests** each get a worker of their own. A Stop, or the time limit of 10 seconds, terminates it, so a program that never ends doesn't hang the page. What it printed until then came to the page as it was written (`{id, stream, bytes}` messages; `Printed` in `toolchain.service.ts`), at a cost of about a third more time for a program that prints 20,000 lines.
- **Files:** a program's files are in memory (`mem_fs.mjs`), with a `/tmp` (the worker adds it), so std.fs's `make_temp_dir` works.

## The course

`learn/<NN-chapter>/` holds a chapter: `chapter.md` (`title`, `emoji`, `tagline`, then its introduction) and its exercises. An exercise is `<NN-name>.my`, with its solution beside it as `<NN-name>.solution.my`. Its header comment gives its `title`, `xp`, optionally `boss: true`, its `hint`s, `expect` lines when it is checked by its output, and `hidden` cases and `own-tests` when by its tests. The rest of the header is the instructions, in Markdown; the code below the header is what the learner starts from (`learn/README.md` has the details).

**The Check button:** an exercise with `expect` lines is solved when running it prints exactly them. Any other is checked by `core/exercise-check.ts`: the learner's `#test` cases are replaced by the starter's and the exercise's hidden ones (`// hidden:`), so deleting the given cases for a trivial one fails; with `// own-tests: N` the learner's stay (at least N) and the hidden ones are added. All must pass. Both have a time limit of 10 seconds. `scripts/check-course.mjs` uses the same module (Node strips its types), and `tests/burn/test_website.py` mirrors it in Python.

The rules are pure functions in `core/gamification.ts`, tested in `gamification.spec.ts`:
- **XP:** each hint takes 15 % off an exercise's XP, down to half; showing the solution first makes it worth nothing.
- **Levels:** 20, from Mostly Harmless to Pirate King, by way of Muggle, Padawan, DedSec Operative, the Wolf School and the bridge of a starship. The top needs about 83 % of the course's XP, so it is reachable with some hints.
- **Streaks:** days in a row with at least one solve.
- **Achievements:** 28, from Don't Panic to Expecto Patronum (back after a week away) and Wasted (ten failed checks on one exercise).
- **Unlocks:** a chapter opens at 60 % of the one before; a boss once the rest of its chapter is solved. "sudo mode" opens everything.

`ProgressService` keeps the progress in `localStorage` (`myla.progress.v1`): the site has no backend. The profile page exports and imports it as a file. Both are read by `readProgress` (`gamification.ts`): a stored value keeps what is well formed (`{"version":1,"solved":null}` reads as no solves, not as a learn area that throws), and an imported file is taken only when all of it is.

## Running it locally

```bash
scripts/bootstrap.sh                 # build/myla
cd website && npm ci
npm start                            # prepares, then ng serve on http://localhost:4200
npm test                             # the content pipeline's tests (node --test), then the app's (Vitest)
npm run build:pages                  # dist/ for /myla/
npm run e2e                          # the built site in Chromium (scripts/serve.mjs serves dist/ as GitHub Pages does)
npm run check-course                 # every exercise through play.wasm
```

`npm run e2e` installs nothing. In a session with a preinstalled Chromium of another Playwright version, point the tests at it: `PW_CHROMIUM=/opt/pw-browsers/chromium npm run e2e`.

## Tests

| Where | What |
| --- | --- |
| `website/scripts/test/*.test.mjs` | The content pipeline: routes, wiki links (not inside code), anchors, examples with their output and kind, tables; the dead-link check; the signatures' default values; the downloads and the Windows zip; the course's format |
| `website/src/**/*.spec.ts` | The gamification (levels, rewards, streaks across months, unlocks, every achievement, a damaged stored progress), the search's ranking, the Myla mode's tokens, the static highlighter, the sample's output trailer, the streamed output, the stack overflow's note |
| `website/e2e/site.spec.ts` | Every page renders without an error; the hero's program and a docs example run and match their output; an exercise is solved, earns XP and stays solved; a wrong answer isn't accepted; the search finds a method; the theme is kept; a shared playground link runs; no page scrolls sideways on a phone; the skip link by keyboard on a deep route; output kept at a Stop and at the time limit; a damaged progress and its import; an example a browser can't run; std.fs's example; a default value and no Windows twins in the reference; no CodeMirror without an editor; the Windows download; a UI demo starts on its button, not on load, and its "+" counts ([[MYLA-1146]]) |
| `website/scripts/check-course.mjs` | Every exercise in `play.wasm`: unsolved as given, solved by its solution; and four wrong answers that once passed, refused |
| `tests/burn/test_website.py` | The same with the native toolchain; the course's files well formed (one boss a chapter, at least 42 exercises); the landing page's samples print their output; `tools/doc` documents every module |

## Deploying

CI's `website` job builds the site for `/myla/`, runs all of the above, and on a push to master uploads it. The `pages` job then adds the master build's tools (the Linux tarballs, and the windows job's myla.exe and myla-lsp.exe as `myla-x86_64-windows.zip`, [[MYLA-739]]) and the VS Code extension under `downloads/`, with `manifest.json` for the download page (`scripts/downloads.mjs`), and deploys to GitHub Pages. The repository's Pages source must be set to GitHub Actions (Settings, Pages).
