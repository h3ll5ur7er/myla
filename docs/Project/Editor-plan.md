# Editor plan

A preview of `lib/ui` programs in VS Code, and a language server that answers by what a name means across files. Planned on 3 December 2026 at the owner's request, after round 9 ([[Project/Follow-up-plan#round-9-2026-12-02]]); the board was audited first. What exists today is on [[Architecture/Editor-tooling]] and [[Architecture/UI]].

[TOC]

## What the owner decided

- A preview is marked with a new attribute, `#preview`, not a naming convention.
- The plan is this page with tasks ([[MYLA-1260]] to [[MYLA-1268]]); work starts after the board is cleaned up.

## The preview

### The shape

```
editor (VS Code)                        the preview process
┌──────────────────────────┐  stdio   ┌───────────────────────────────┐
│ webview: a canvas         │◄─frames──│ the file, built natively with │
│ pointer, keys, size,      │──events─►│ a generated main: a headless  │
│ theme, scale, which one   │          │ window, the app loop of lib/ui│
└──────────────────────────┘          └───────────────────────────────┘
```

Everything on the right exists but the generated `main` and the protocol: `lib/ui` paints into a window in memory, and its pictures are the same bytes on every target ([[Architecture/UI]]). The same protocol is the automation server of [[Project/GUI-plan/Testing-and-automation#5-end-to-end]], so the preview's work gives end-to-end tests their server.

**Built natively, not interpreted.** Measured on 2026-12-03 for `examples/ui_settings.my`: `myla build` 1.6 s, `myla check` 0.2 s, the headless run interpreted 19.6 s. A save shows its picture after about two seconds; a check's errors come first and are shown in the panel in place of a stale picture.

**Not wasm in the webview, for now.** The program compiled to wasm32 and running in the webview itself would need no process and no copying of frames, but std.window in a page ([[MYLA-1107]]) is in progress and its loop (D345) is the hard part. The protocol below doesn't depend on where the program runs, so the panel can change sides later.

### `#preview`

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

- On a function without parameters that returns `View` or `ui.Preview`; anything else is an error at the attribute. Optional arguments: a title (the function's name otherwise), `width:`, `height:`, `scale:`.
- `ui.Preview` is a model with its dependencies, erased: `ui.preview(model, deps)` keeps an `async (Session) -> ()` that runs the app loop of that model, so the preview's host isn't generic. Built so ([[MYLA-1263]]) rather than as the `async (Window) -> ()` first planned: a window is a value, so a host can't feed one it handed over; the session carries a channel of commands and a notifier the loop wakes on, beside the size, theme and font ([[Architecture/UI#previews-and-the-host]]). A plain view is hosted as a model that does nothing (`ui.preview_view(v)`); `ui.preview_with(model, deps, first)` applies messages before the first frame.
- Like `#test` and `#main`, only the entry file's count (MYLA-360, D362). A program built or run normally ignores them: they cost nothing, and the functions are ordinary functions (a test can call one and picture it).
- `myla test` could picture every preview as a test for free (`--previews`): later, in [[MYLA-1267]].

### `myla preview`

`myla preview file.my [--list] [--only name] [--font path]` (options before or after the file, `--stdlib` among them) builds the file with a generated `main` (as `myla test --native` does for cases) into the run cache (D349, an entry of its own beside `myla run`'s) and runs it. With `--list` it prints the previews as a JSON array from the parse and the check, building nothing, and ends: `[{"name", "title", "line", "column", "width", "height", "scale", "kind"}]`, `line` and `column` the `#preview` attribute's (1-based), `width`, `height` (points) and `scale` the attribute's or `null`, `kind` `"view"` or `"model"`; a file with errors prints `myla check`'s on stderr and ends with 1. The language server can use the same listing for a code lens. Otherwise it serves one preview (`--only`'s, else the first; an unknown name lists the file's and ends with 1) on its standard streams, protocol 1, a JSON object a line both ways (settled by [[MYLA-1264]] on 2026-12-03; D365, proposed):

| To the process (a JSON object a line) | Meaning |
| --- | --- |
| `{"pointer": "move"\|"down"\|"up", "x", "y", "button", "mods"}` | `x`, `y` in points from the top left. `button` (`"left"`, `"middle"`, `"right"`, `"back"`, `"forward"`; `"left"` when left out) is read with `down` and `up`, ignored with `move`; a `down` or `up` moves the pointer there first. `mods` is accepted and ignored: std.window's button events carry none |
| `{"scroll": {"x", "y", "dx", "dy"}}` | The pointer moved to `x`, `y` (points), then std.window's `Scroll(dx, dy)`: steps, a wheel's notch 1 (lib/ui scrolls 40 points a notch), x to the right, y down |
| `{"key": "tab", "mods": "ctrl+shift", "down": true}` | std.window's key names, as `key_name` writes them: a character's key is the character (`"a"`, `"space"`), the others lower case (`"tab"`, `"enter"`, `"backspace"`, `"escape"`, `"left"`, `"pageup"`, `"f5"`); a name longer than a character is taken in any case. `mods` as std.window's text form writes them, `ctrl`, `alt`, `shift`, `meta` joined by `+`, `""` or left out for none. Without `down`, a press and a release |
| `{"text": "a"}` | std.window's `Text`: what a key press typed |
| `{"resize": {"width", "height", "scale"}}` | The panel's size picker: `width`, `height` in points (1 to 8192), `scale` pixels a point (0 or left out: kept). The window is relaid out and the next frame is the whole picture (a resize to the same size too) |
| `{"theme": "light"\|"dark"}` | The panel's theme picker: the whole picture again in that theme; ignored by a preview that set its own (`.theme(t)`) |
| `{"locale": "de-CH"}` | The panel's language picker ([[MYLA-1704]]): a tag, `"qps"` the pseudo-locale, `""` the texts' own; ignored by a preview that set its own (`.locale(tag)`) |
| `{"bridge": "clipboard"}` | The client's clipboard is the program's from now on ([[MYLA-1455]]): each paste sends a `paste` and waits for the client's `clipboard`. Without it the program has a clipboard of its own |
| `{"clipboard": "text"}` | The text on the client's clipboard, the answer to a `paste` |
| `{"tree": true}` | Ask for the semantic tree |
| `{"redraw": true}` | The whole picture again in the next frame (the panel shown again) |
| `{"quit": true}` | End: the process ends with 0, as when its input closes |

Lines that come before the first frame (a panel's theme and size, written as it starts the process) are applied before it is painted, so they count for it. A line that is no command is said on stderr and skipped.

| From the process | Meaning |
| --- | --- |
| `{"hello": {"protocol": 1, "previews": […], "showing": name}}` | Once, first: `previews` is `--list`'s array |
| `{"frame": {"width", "height", "scale", "x", "y", "w", "h", "png": base64}}` | After each frame that painted. Every number is pixels but `scale` (pixels a point): `width`×`height` the whole picture, `x`, `y`, `w`, `h` the rectangle the PNG covers. The first frame, and the next after a resize, theme, scale change or redraw, is the whole picture; the others the union of the frame's damaged rectangles, one `frame` a frame |
| `{"tree": {"nodes": [{"role", "label", "value", "id", "x", "y", "w", "h", "depth", "disabled", "focused", "pressed", "hovered"}]}}` | The semantic tree in order (lib/ui's `Semantic`): `role` its tag (`"button"`, `"toggle"`, `"field"`, `"text"`, `"vstack"`…), the rectangle in points, `depth` from 0 |
| `{"cursor": "text"}` | Optional ([[MYLA-1219]]): the pointer's shape over the preview changed, by CSS's names (`default`, `text`, `pointer`, `move`, `not-allowed`, `wait`, `progress`, `crosshair`, `none` for a hidden one; a picture of the program's own is said as `default`; `resize-horizontal`, `resize-vertical`, `resize-top-left`, `resize-top-right`). The protocol stays 1: a client that doesn't know it passes it over; the extension's panel follows it ([[MYLA-1454]]) |
| `{"clipboard": "text"}` | Optional: the program copied the text |
| `{"paste": true}` | After a `bridge` only: the program pastes and waits for the client's `clipboard`, so the client's text is read when a paste needs it and never else. Asked once for a paste; the preview goes on meanwhile |
| `{"error": {"message", "file", "line", "column"}}` | A runtime error (`message` without `runtime error: `), `file` an absolute path, with `/` on every platform as the tools show paths ([[MYLA-926]]), `line` and `column` 1-based; then the process ends with 1 |

The process reads the built program's stderr and passes it on as it comes ([[MYLA-1285]]); the program ends when its input closes, on `quit`, and within a second of `myla preview` being killed (on Linux it watches its parent; on Windows `myla preview` runs it in a job object of its own, which ends it with `myla preview`, [[MYLA-1380]]), so no process is left behind. Frames come without input too, when the clock asks for one (a caret blinks, a job posts); an idle preview sleeps (0.00 s of CPU in 3 s, measured). So a client matches a `tree` to its request by its kind, not by its place: frames may come before it.

Frames are PNG (std.png, level 1) of the damaged rectangle only. Measured on 2026-12-03 (4 cores, `examples/ui_settings.my` and `tests/burn/data/preview/gallery.my`): a toggle's frame is 46×30 pixels, a line of 1.7 to 2 KB, 1.6 ms from the press to the line; a whole 760×1040 picture (380×520 at scale 2) a line of 88 KB, about 100 ms after the resize (55 ms painting, 78 ms encoding measured apart). If encoding shows up, raw BGRA through a second pipe is the fallback, and the protocol's version says which.

**A recorded session** for the panel's tests ([[MYLA-1265]]): `tests/burn/data/preview/session-1.jsonl`, one JSON object a line, `{"dir": "in"|"out", "ms": n, "line": "<the exact line, without its end>"}` (`in` sent to the process, `ms` since the start): hello, the first frame, a tree, a pointer move, a press and release on a toggle, a key, a text, a resize, a theme switch, a redraw, a tree, quit, on `gallery.my`'s `the_form`. `scripts/record_preview_session.py` makes it again from the real process.

### The panel

A webview beside the editor (`Myla: Open Preview`, and a code lens "Preview" above each `#preview` function): a canvas the frames are drawn on, a bar with the previews of the file, light or dark, scale 1 or 2, and sizes. It forwards pointer and keys while it has the focus. On save: check, build, start the new process, swap when its first frame arrives, so the picture never goes blank; an error is shown over the dimmed last picture with a link to its line. One process per panel; closing the panel ends it.

Later ([[MYLA-1267]]): keeping the model across a rebuild by replaying the messages it received (they are values, [[Project/GUI-plan/Testing-and-automation#record-and-replay]]); click an element to go to the line that built it (needs a source position on a `View`).

## The language server

What it does today ([[Architecture/Editor-tooling#language-server]]): inside one document, definition, hover and completion walk the parsed tree with scopes, imports and the receiver's type. What goes by name:

| Request | Today | Wrong when |
| --- | --- | --- |
| References to a global | Every identifier of that name in the workspace's other files, less their locals | Two modules declare the same name (`update`, `new`, `Msg`) |
| Definition and hover where nothing resolves | The first declaration of that name in the workspace, files in sorted order | Almost always a guess |
| Semantic tokens of identifiers | Neighbours and capitals | A constant named like a type, a function value |

Missing: rename, workspace symbols, code actions, inlay hints, incremental sync.

Package L ([[MYLA-1260]] to [[MYLA-1262]], 3 December 2026) replaced the three rows above by resolution and added rename and workspace symbols: [[Architecture/Editor-tooling#language-server]] says how, with the measurements.

The step everything else stands on is **an index by resolution** ([[MYLA-1260]]): each file of the workspace resolved once (`resolve.my` already does this for the open document), kept by content, giving for every declaration the places that refer to it. References, rename and workspace symbols read it; the by-name fallback stays only for a file that doesn't parse. The cost has to be measured against the repository itself (about 220 files): the first request may take seconds, and the limits of `TestMylaLspLimits` ([[MYLA-188]]) hold.

## Packages

| Package | Tasks, in order | Files |
| --- | --- | --- |
| **L** The index | [[MYLA-1260]] (index, references), [[MYLA-1261]] (rename), [[MYLA-1262]] (workspace symbols, semantic tokens by resolution) | `tools/lsp/` |
| **P** The preview's back | [[MYLA-1263]] (`#preview`, `ui.Preview`), [[MYLA-1264]] (`myla preview`, the protocol, the listing) | `selfhost/` (checker, harness, driver), `lib/ui/` |
| **X** The panel | [[MYLA-1265]] (the webview, against a recorded session first, then the real process) | `vscode-extension/myla/` |
| **A** After L | [[MYLA-1266]] (code actions from a diagnostic's help, inlay hints), [[MYLA-1268]] (incremental sync) | `tools/lsp/` |
| Later | [[MYLA-1267]] (state kept across rebuilds, previews as picture tests, click to source) | |

L, P and X share no files and run side by side; X starts against the protocol as written here and a recorded session, and meets P at the end. `#preview` is a new attribute the compiler's own sources don't use, so no `Stage:` commit is expected (D207).

## Open questions

- Fonts: `--font path`, else the font the tools carry (Fira Code, [[MYLA-1283]], [[Architecture/UI#fonts]]), as `ui.run` draws: a preview's picture is the same on every machine. (Until December 2026 it was the system's default family, so a picture depended on the machine's fonts.)
- Whether `#preview` functions may take the environment (`fun p(env: ui.Env) -> View`) so the panel's theme picker reaches a plain view without a model. The plan assumes the host wraps the view in the theme instead.
