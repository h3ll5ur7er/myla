# Changelog

## Unreleased

- **Preview** (MYLA-1265): *Myla: Open Preview* and *Open Preview to the Side* (the editor title's preview button) and a **Preview** code lens above each `#preview` function open a panel that shows the function's view, drawn by `myla preview file.my`, and forwards pointer, wheel and keys to it. A toolbar picks the preview, the theme (VS Code's by default), the scale and the size. A save checks, builds and swaps to the new process at its first frame; errors show over the dimmed picture with a link to their line. Settings `myla.preview.rebuildOnSave`, `myla.preview.defaultScale`, `myla.preview.theme` and `myla.preview.font`. Not in Restricted Mode.
- The preview's toolbar picks a language (MYLA-1704); the pointer over the picture has the shape the program gives it (MYLA-1454); copy, cut and paste in the preview, by `Ctrl` or its menus, use VS Code's clipboard (MYLA-1455).
- The `myla` CLI is found as `build/myla.exe` (and `myla.exe` on PATH) on Windows, and a `myla.cliPath` with backslashes is a path.
- The language server: a quick fix writes the methods an `impl` lacks, `async` where the trait's are; signature help shows the method of the receiver's type. `any` is coloured as a keyword only before a trait's name (MYLA-2499).
- The language server: hover, definition, completion and rename know the type of a lambda's parameter, of the variables of a loop over pairs, and of an `if`'s or a `match`'s value (MYLA-1291), and read a type where it is declared (MYLA-2580); signatures show their parameters' defaults (MYLA-1090); attributes complete after `#` (MYLA-1296); the files of a project's `tests/` resolve what they import from `src/` (MYLA-2638).
- *Restart Language Server* starts a new server also when the old one hangs: it ended with an error and left none (MYLA-1298).
- `vscode-languageclient` 12 with `minimatch` 11, which mends four advisories of `minimatch` 10 (MYLA-2151).
- `<`, `>` and the arrow of `=>` are no brackets any more: VS Code showed them red, as brackets without a partner (MYLA-1298).

- Snippets for `actor` (with its `impl`), `async fun`, `async let` and an async `#main` (MYLA-196).
- The TextMate grammar is generated from the grammar description (MYLA-154): `defer` is a keyword, compound assignments (`+=`, `<<=`) are one operator, `..` a range.
- The language server: a completion with nothing typed lists the document's names, the keywords and the names in scope, and the workspace's other names only as a word is typed, a page at a time; a cancelled request is answered as cancelled, and requests are answered while a long check runs (MYLA-188); a named argument's name goes to its parameter (MYLA-1002).
- Requires VS Code 1.91 or later: `vscode-languageclient` 10, which writes its log to the *Myla* output channel, now a log channel (MYLA-199).
- Development dependencies: `@vscode/vsce` 4.1 and the advisory of `@azure/msal-node` it pulled in fixed (Dependabot's updates, MYLA-199).
- The Python toolchain is retired (MYLA-219): the repository is found by `selfhost/main.my` instead of `myla.py`, and `myla.compilerPath` names the repository root (a file directly in it, such as an old `myla.py` setting, still works); the commands no longer fall back to `python3 myla.py`, so run, test, build and debugging need `build/myla` (`scripts/bootstrap.sh`) or `myla.cliPath`; the language server gets `--stdlib <root>/lib`, where the standard library moved.

## 0.1.0

- **Projects in the language server** (MYLA-97): a file inside a project (`myla.toml`) is checked with the project's dependencies, so their imports resolve and definition, references, hover and completion reach into them; manifest errors show on `myla.toml`. The file watcher also reports changes to `myla.toml` and `myla.lock`.
- **Debugger** (`myla` debug type, MYLA-99): `F5` on a `.my` file builds it with `myla build -g` (a project, its directory or `myla.toml`, with the project's own `myla build -g`, MYLA-94) and debugs it with gdb through the extension's own debug adapter (GDB/MI, no other extension needed). Line, conditional, hit-count and function breakpoints; continue, step over/in/out, pause; the call stack with Myla names; locals and arguments with expandable structs, tuples, enums and lists, and heap strings and lists inside them shown as values; evaluate and hover; `-exec` gdb commands in the Debug Console; stops on runtime errors with their message; program output and exit code in the Debug Console; Run Without Debugging. A build error stops the launch with the compiler's message and a jump to it. gdb loads the pretty-printers a `-g` binary embeds, so value summaries show heap values inside aggregates as values too (`Bag {items: [4, 5], label: "two"}`, MYLA-66).
- **Commands and tasks** (MYLA-100): *Run Current File*, *Run Tests in Current File*, *Build Current File* and *Debug Current File*, in the command palette and the editor title's run menu; tasks of type `myla` with a `$myla` problem matcher; *Show Output*. The placeholder *Show Extension Info* is gone.
- New settings `myla.cliPath` (the `myla` CLI: `build/myla`, else `python3 myla.py`) and `myla.debug.gdbPath`.
- A language status item shows whether the language server runs and restarts it.
- In untrusted workspaces the path settings come from user settings only.
- Bundled with esbuild: the `.vsix` holds two scripts and the static files, no `node_modules`. An icon, a license (MIT), and the template's leftovers removed.
- Built, tested and packaged in CI; each run uploads the `.vsix` (MYLA-101).

## Before 0.1.0

- The Python language server is retired: the extension starts only `build/myla-lsp`, and says how to build it when it is missing; the settings `myla.server` and `myla.pythonPath` are gone.
- Starts the language server written in Myla (`build/myla-lsp`); the `**/*.my` file watcher reports changes on disk to it.
- The grammar and snippets follow the real language: no Rust-dialect keywords, the real type names and literal forms, `;` as an optional separator; every snippet is valid Myla.
- `myla.trace.server` works, `myla.diagnostics.enable = false` hides only the diagnostics, and `${workspaceFolder}` is expanded in path settings.
- 0.0.1: highlighting, snippets and the Python language server client.
