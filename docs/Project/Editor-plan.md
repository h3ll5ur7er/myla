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
- `ui.Preview` is a model with its dependencies, erased: `ui.preview(model, deps)` keeps an `async (Window) -> ()` that runs the app loop on the window it is given, so the preview's host isn't generic.
- Like `#test` and `#main`, only the entry file's count (MYLA-360, D362). A program built or run normally ignores them: they cost nothing, and the functions are ordinary functions (a test can call one and picture it).
- `myla test` could picture every preview as a test for free (`--previews`): later, in [[MYLA-1267]].

### `myla preview`

`myla preview file.my [--list] [--only name]` builds the file with a generated `main` (as `myla test --native` does for cases) into the run cache (D349) and runs it. With `--list` it prints the previews (name, title, line, size) as JSON and ends; the language server uses the same listing for a code lens. Otherwise it serves one preview on its standard streams:

| To the process (a JSON object a line) | Meaning |
| --- | --- |
| `{"pointer": "move"\|"down"\|"up", "x", "y", "button", "mods"}` | In points |
| `{"scroll": {"x", "y", "dx", "dy"}}`, `{"key": "Tab", "mods", "down"}`, `{"text": "a"}` | As std.window's events |
| `{"resize": {"width", "height", "scale"}}`, `{"theme": "light"\|"dark"}` | The panel's pickers |
| `{"tree": true}` | Ask for the semantic tree |
| `{"quit": true}` | End |

| From the process | Meaning |
| --- | --- |
| `{"hello": {"protocol": 1, "previews": […], "showing": name}}` | Once |
| `{"frame": {"width", "height", "scale", "x", "y", "w", "h", "png": base64}}` | The damaged rectangle of a frame, after each frame that painted |
| `{"tree": {…}}` | Roles, labels, values, states, rectangles |
| `{"error": {"message", "file", "line"}}` | A runtime error, then the process ends |

Frames are PNG of the damaged rectangle only: a toggle's frame is a few hundred bytes, and std.png is there. A whole 760×1040 picture costs tens of milliseconds to encode, once per size. If encoding shows up, raw BGRA through a second pipe is the fallback, and the protocol's version says which.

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

- Fonts: a preview needs a font file as a program does; whether the tools should carry a default UI font is [[Project/GUI-plan/Gaps#l6-smaller-ones]]'s embedding question, and the preview makes it more pressing.
- Whether `#preview` functions may take the environment (`fun p(env: ui.Env) -> View`) so the panel's theme picker reaches a plain view without a model. The plan assumes the host wraps the view in the theme instead.
