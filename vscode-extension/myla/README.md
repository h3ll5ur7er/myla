# Myla for VS Code

Support for the [Myla](https://github.com/h3ll5ur7er/myla) programming language (`.my` files): highlighting, the Myla language server, commands to run, test and build, a debugger built on gdb, and a live preview of `lib/ui` views.

## Features

- **Editing:** syntax highlighting (a TextMate grammar, plus semantic highlighting from the language server), snippets, comment toggling, bracket matching and auto-closing, `// region` folding.
- **Language server** (`build/myla-lsp`, written in Myla): the compiler's diagnostics, document outline, go to definition, find references and hover resolved by scope, imports and type, and completion of members after `.` and of the names in scope, and a quick fix that writes the methods an `impl` lacks. A file inside a project (`myla.toml`) is checked with the project's dependencies, and manifest errors show on `myla.toml`.
- **Run, test, build:** *Myla: Run Current File*, *Myla: Run Tests in Current File* and *Myla: Build Current File* (also the ▷ menu in the editor title) run `myla run`, `myla test` and `myla build` in a terminal; errors land in the Problems view. The same commands are tasks of type `myla` for `tasks.json`.
- **Debugger:** `F5` on a `.my` file builds it with `myla build -g` and debugs it with gdb, no launch configuration needed:
  - line breakpoints (conditions and hit counts too), function breakpoints such as `main` or `Point.len`;
  - continue, step over, step in, step out, pause; the call stack with Myla function names;
  - locals and arguments, with structs, tuples, enums and lists to expand, and strings and lists inside structs shown as values;
  - evaluate in the Debug Console and on hover (gdb's Rust syntax, which is close to Myla's: `xs[1] * 10`, `p.x`); `-exec <command>` runs a gdb command;
  - stop where a runtime error happens (division by zero, an index out of range, `panic`, `assert`) with its message, the program's output in the Debug Console, and its exit code.

## Preview

A `lib/ui` view or app, live beside its source. Mark a function without parameters that returns a `View` or a `ui.Preview` with `#preview`:

```myla fragment
#preview
fun counter_at_three() -> View {
    return counter_view(3)                 // a view: drawn, hover and focus work, nothing changes
}

#preview("Settings, dark", width: 380, height: 520)
fun settings_dark() -> ui.Preview {
    return ui.preview(Settings.defaults(), ())   // a model: the whole app loop runs, controls work
        .theme(dark())
}
```

*Myla: Open Preview to the Side* (the preview button in the editor title of a `.my` file; with `Alt`, *Open Preview* in the same column) or the **Preview** code lens above a `#preview` function opens a panel. It runs `myla preview file.my` (built natively, the program's own window loop in memory) and draws its frames; pointer, wheel and keys go to the preview while the picture has the focus (VS Code keeps its own chords: `Ctrl`/`Cmd` with anything but editing keys, and `F1`). `Ctrl+C`, `Ctrl+X` and `Ctrl+V` copy and paste between the preview and everything else. The toolbar picks the file's preview, light or dark or VS Code's theme, a language, scale 1× or 2× (sharp on a high-density display) and a size; ⟳ starts it again.

The languages are those of the project's catalogs (`locales/*.ftl`), those of the library's own words, and *Pseudo (qps)*, whose accented, longer texts show what isn't translated and what gets cut. A preview that sets its own (`.locale(tag)`) keeps it.

The theme picker reaches a view; a preview whose model sets its own theme (`.theme(t)`, as the Settings example's dark-mode toggle does) keeps it. Text is drawn with `myla.preview.font` if set, else the font the tools carry (Myla Mono, as a program that names no font draws), so a preview looks the same on every machine. Without a `myla` CLI that has `myla preview` (`build/myla` from `scripts/bootstrap.sh`, or `myla.cliPath`), the panel says how to get one.

On save the file is checked (`myla preview --list`, which also gives the previews' sizes), built and started again; the old picture stays until the new one's first frame, and an error (from the check, the build or the running program) shows over the dimmed picture with a link to its line. One process runs per panel and ends with it. The panel shows one file and doesn't follow the active editor; opening the preview of another file opens a panel of its own. Panels come back after a window reload. In Restricted Mode the preview doesn't start: it runs the workspace's code.

| Setting | Meaning |
| --- | --- |
| `myla.preview.rebuildOnSave` | Rebuild an open preview when its file is saved (default on). |
| `myla.preview.defaultScale` | `auto` (the display's pixel ratio, rounded to 1 or 2), `1` or `2`. |
| `myla.preview.theme` | `follow` (VS Code's light or dark), `light` or `dark`. |
| `myla.preview.font` | A font file (`.ttf`, `.ttc`) for the preview's text (`myla preview --font`). Empty (the default): the font the tools carry. |

## Requirements

- x86-64 Linux: Myla compiles to native Linux binaries.
- The Myla toolchain: a checkout of the repository with `scripts/bootstrap.sh` run, which builds `build/myla` and `build/myla-lsp` from the committed seed with GNU `as` and `ld` alone. Open the repository as a workspace folder, or point `myla.compilerPath` at it. Without `build/myla` the commands say how to build it.
- For debugging: gdb (`sudo apt install gdb`), and GNU `as`/`ld` for the build.

## Settings

| Setting | Meaning |
| --- | --- |
| `myla.compilerPath` | The repository root, the folder with `selfhost/main.my` (a file directly in it works too). Empty: the workspace folder that has a `selfhost/main.my`. The language server gets the standard library from its `lib` folder. |
| `myla.serverPath` | The language server. Empty: `build/myla-lsp` in the repository. |
| `myla.cliPath` | The `myla` CLI for run, test, build and debugging. Empty: `build/myla` in the repository. |
| `myla.debug.gdbPath` | The gdb to debug with (default `gdb`). |
| `myla.diagnostics.enable` | Show the compiler's diagnostics (the server keeps running when off). |
| `myla.trace.server` | Trace the language server protocol in the Myla output channel. |

`${workspaceFolder}`, `${userHome}` and `~` are expanded in the path settings. In an untrusted workspace, the path settings are read from your user settings only.

## Debugging

Without a `launch.json`, `F5` (or *Myla: Debug Current File*) debugs the active file. A launch configuration can name the program, its arguments and more:

```json
{
  "type": "myla",
  "request": "launch",
  "name": "Debug main.my",
  "program": "${workspaceFolder}/main.my",
  "args": ["input.txt"],
  "cwd": "${workspaceFolder}",
  "stopOnEntry": false
}
```

| Attribute | Meaning |
| --- | --- |
| `program` | The `.my` file to build and debug (a binary built with `-g` works too). |
| `args`, `cwd`, `env` | The program's arguments, working directory and extra environment variables. |
| `stdin` | A file the program reads as standard input (default: none). |
| `stopOnEntry` | Stop at the first line of `main`. |
| `gdbPath` | The gdb for this configuration. |
| `trace` | Show the adapter's conversation with gdb (GDB/MI) in the Debug Console. |

The debug build goes to the extension's storage folder, not into your workspace. Runtime errors stop the program by default; untick *Runtime errors* in the Breakpoints view to let them end it.

## Development

```bash
npm ci
npm run build        # bundle src/ into out/ with esbuild (npm run watch to rebuild on change)
npm run typecheck    # tsc, no output
npm run lint         # eslint
npm test             # unit tests and the debugger against real gdb (with the repository's build/myla)
npm run test:browser # the preview page in Chromium (needs Playwright; not in CI's extension job)
npx vsce package     # myla-language-support-<version>.vsix
```

`npm test` runs the preview's session against the real `build/myla preview` when the repository's CLI is built (`test/integration/preview.test.ts`), and the browser test feeds the page the real process's frames too. `test/fixtures/fake-myla`, a stand-in `myla` that serves a few coloured rectangles (set `myla.cliPath` to it), drives the unit tests; `test/fixtures/fake-preview.mjs` lists the environment variables that make it slow, fail or crash.

Open this folder in VS Code and press `F5` to start an Extension Development Host. The debug adapter also runs on its own, speaking DAP on stdio: `node out/debugAdapter.js`.
