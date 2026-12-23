# GUI plan

A brainstorm of 18 November 2026 for the next phase of development: a cross-platform, declarative GUI system that looks and feels close to SwiftUI ([[MYLA-63]]). Nothing here is decided. The pages below hold the findings, the answers to the five questions the owner asked, and proposals to choose from; no tasks were created, and no existing page or task was changed beyond the links that lead here.

Brought up to date with master on 2026-11-27 (at `28fc64a`): std.draw, std.font, std.image and std.png exist now (D313, [[MYLA-956]]), so text and drawing are no longer missing and phase 3 builds on them; D313 also says where drawing and fonts live, which touches decision 1; [[MYLA-758]] (one Linux platform layer) and [[MYLA-861]] (Windows' heap commit) are built and in review, and round 7's proposals were accepted. The program and the probes' error messages were checked again and still hold.

Brought up to date again on 2026-12-01 (at `ef259b4`), this time by using the new modules: a view was laid out and painted with std.draw and std.font ([[Project/GUI-plan/Rendering]]). Natively a whole 960×640 frame takes 3 ms and a changed label 0.15 ms; interpreted the same frame takes 9 s, with the same picture to the byte. That reorders the phases (pixels come with the core, not after it), settles decision 2 in practice, and adds decision 8: how `myla run` runs a GUI program. Since 27 November master also got the comparison with other languages and the 32-bit division ([[MYLA-973]], [[MYLA-974]], [[MYLA-975]]).

Since then (2026-12-01) the owner decided that the window layer is a std module (D314) and asked for tasks: [[MYLA-976]] to [[MYLA-982]] for std.font and std.draw, [[MYLA-983]] for std.unicode, [[MYLA-984]] to [[MYLA-986]] for Unix sockets, std.window and X11, [[MYLA-987]] to [[MYLA-991]] and the widened [[MYLA-589]] for the language changes of tiers 1 and 2, and [[MYLA-992]] for a task group. They are packages of round 8, with every other open task ([[Project/Follow-up-plan#round-8-2026-12-01]]). The declarative framework itself has no tasks yet.

[SUBPAGES]

| Page | Answers |
| --- | --- |
| [[Project/GUI-plan/Prerequisites]] | Which planned tasks must be finished before starting, which before a given platform, and which don't matter |
| [[Project/GUI-plan/Gaps]] | The language, standard library, runtime and platform gaps that no task covers yet |
| [[Project/GUI-plan/Architecture]] | The layers from the platform's window up to the app, the frame pipeline, the state model, the platforms, the phases |
| [[Project/GUI-plan/Syntax-without-grammar-change]] | What a SwiftUI-like API looks like in today's Myla, with a program that runs |
| [[Project/GUI-plan/Syntax-with-grammar-change]] | Grammar changes in three tiers, from small general features to a `view` declaration |
| [[Project/GUI-plan/Data-bindings]] | How a control reads and writes state: bindings as values, conversions, what a message per field costs |
| [[Project/GUI-plan/Testing-and-automation]] | Five levels from `#test` on a model to the built program driven over a socket; pictures, replay, generated tests |
| [[Project/GUI-plan/Styling]] | Themes as data, inherited attributes, control styles as functions, named styles, the platform look |
| [[Project/GUI-plan/Concurrency]] | The UI task and its inbox, jobs, actors as services, what crosses between tasks, cancelling, and the task group that is missing |
| [[Project/GUI-plan/Rendering]] | A view painted with std.draw and std.font: the picture, the times native and interpreted, ten findings, and four ways to run GUI programs under `myla run` |
| [[Project/GUI-plan/Dependency-injection]] | Three forms that work today (records of functions, bounds, a type alone), services kept out of the model, and context parameters (`using`) as a language proposal |

[TOC]

## Built in round 9 (2026-12-03)

The framework's core was built in round 9 ([[MYLA-1182]] to [[MYLA-1185]], at `73b8fc72`): [[Architecture/UI]] is what exists, [[Language/UI-library]] its API, [[Tutorial/Building-a-user-interface]] the guide, and `examples/ui_*.my` six programs written against it ([[MYLA-1188]], whose first user's notes list what was awkward). This plan's pages are left as they were written.

**As planned:** a non-generic `View` whose actions are erased by closures (D351); a model with messages, `update` returning jobs and never waiting, one UI task that owns the model, an inbox that is a `task.Channel` ([[Project/GUI-plan/Concurrency]], D354); views as values with lower-case functions and modifiers as methods (decision 6); tiers 1 and 2 of [[Project/GUI-plan/Syntax-with-grammar-change]], built in round 8 (D315 to D321), which the framework's signatures use throughout, so its code reads as the tier 2 sketch does; `Binding<T>` with a two-way `map` ([[Project/GUI-plan/Data-bindings]]); themes as data read from TOML, roles for colours and fonts, inherited attributes and button styles as functions of the button's state ([[Project/GUI-plan/Styling]]); SwiftUI's layout protocol; the retained element tree with keys; Myla drawing every pixel, a display list and damage rectangles (phases 2 and 3); the test levels 1 to 4 of [[Project/GUI-plan/Testing-and-automation]] (`#test` on `update`, the driver over the semantic tree, pictures); dependencies as a value beside the model, `Model<M, D>` and `cx.deps` ([[Project/GUI-plan/Dependency-injection]]).

**Different from the plan:**

- **Where it lives** (decision 1): `lib/ui`, a second library root beside `lib/std` that the toolchain carries ([[MYLA-1181]]), not a package; the owner's choice of 2026-12-02.
- **How `myla run` runs it** (decision 8): no display-list primitive; `myla run` builds every program and `myla interp` interprets ([[MYLA-1180]]). Interpreted, a frame still takes seconds.
- **The context** is `Context<M, D>` (`cx.send(.Increment)`, `cx.bind(self.name, Msg.Rename)`), not `Ui<Msg>` with `ui.send_text`; a variant names the function that builds it (D319), so the plan's lambdas went.
- **Window events** are read by the UI task from the window, not posted to the inbox; std.window has no waker yet, so a message from outside a job is seen at the next window event ([[MYLA-1190]]).
- **Jobs** run in the run's `task.group` as `job`, `keyed_job` (the latest wins) and `cx.perform`, not through `task.workers`; under the test driver they run only in `settle()` (D355).
- **Not built yet:** state that belongs to a view (decisions 3 and 4, with private fields, [[MYLA-433]]), tier 3's `view` declaration, scroll views and lists ([[MYLA-1187]]), most controls ([[MYLA-1186]]), named styles and the platform look, animation, level 5 of testing (the automation server), record and replay, accessibility, input methods; the targets past X11 and Windows' user32 (decision 7).

## Where the plan stands (2026-12-06)

Read again at the owner's request, after rounds 8 to 10, the editor plan and Genbeya Lite ([[Project/Follow-up-plan]], [[Project/Editor-plan]], [[Project/Genbeya-lite]]). What was built is on [[Architecture/UI]]; this section only maps the plan onto it.

| The plan's phase | State |
| --- | --- |
| 1. Decisions and prerequisites | Done: decisions 1 to 8 taken (D314 to D321, D349 to D355); tier 1 and tier 2 of the grammar built; tier 3 (a `view` declaration) not |
| 2. The declarative core | Done and well past it: views, layout, the element tree, events, focus, the semantic tree, controls with styles as functions, a text field and editor, styled text and Markdown, scroll views, lists, grids, overlays, shortcuts and commands, drag and drop, split panes, tabs, a tree, components by `cx.map`; a carried font (D381) |
| 3. The display list and the interpreter | Done differently: damage and a display list exist; `myla run` builds (D349) instead of a display-list primitive; interpreted, a UI is for tests only |
| 4. The first window: X11 | Done, and run by the owner under WSL |
| 5. Windows, then the browser | Windows done and run by the owner. The browser: built ([[MYLA-1145]], [[MYLA-1146]]): std.window on a page's canvas through `myla_window`'s imports, the loop through JSPI (Chromium; other browsers are told they can't), three examples live on the website's `/demos`; Genbeya Lite in a page not yet ([[MYLA-1463]]) |
| 6. Later | Not started: Wayland, macOS ([[MYLA-164]]), the system's accessibility interface, input methods, animation beyond the caret and the progress bar, a GPU renderer |

**Of the subpages:**

- *Testing and automation*: levels 1 to 4 built (model, view, interaction, pictures), level 5 for one program (Genbeya Lite served the preview's protocol on its own model, D377), then for every program (the automation server and `ui.launch`, [[MYLA-1282]], 2026-12-09; Genbeya Lite's tests moved onto it, [[MYLA-1555]]), and a session recorded as requests by query and printed as a test ([[MYLA-1556]]); the audit (unlabelled controls, contrast) and the "every view at every size" generator are open. The preview in VS Code ([[Project/Editor-plan]]) wasn't in the plan and is built.
- *Styling*: the theme's tokens, inherited attributes and control styles built (D357); named styles, the platform look and animated style changes open; a theme naming its font families is [[MYLA-1415]].
- *Data bindings*: bindings with conversions built; validation and formatting helpers, and undo as a framework service, open (the editor has its own undo).
- *Concurrency*: built as planned (one UI task, an inbox, jobs in a group, a waker, D354, D361).
- *Dependency injection*: the record of functions beside the model is what is used (`cx.deps`); context parameters (the page's proposal A) not decided.
- *Gaps*: L5 (named arguments) closed; L1 (type-erased storage), with it state that belongs to a view, and private fields ([[MYLA-433]]) open by the owner's choice, and Genbeya Lite collected the evidence for them ([[MYLA-1324]], [[MYLA-1365]]); L6's embedding is [[MYLA-1410]]; R2 (a host-driven loop on wasm) is the browser's open half; R3 (bulk memory) closed by `list.copy_within` (D379); the clipboard ([[MYLA-1042]], [[MYLA-1140]], [[MYLA-1215]]) and pointer shapes ([[MYLA-1219]]) open.

**The browser.** The plan covers it as a target (decision 7, phase 5, [[Project/GUI-plan/Gaps#r2-a-host-driven-loop-on-wasm]], the Platforms table of [[Project/GUI-plan/Architecture]]), not the website's playground. The VS Code preview is not a step toward it: its webview only shows pictures that a natively built program sends over a pipe. What a page needs is std.window's canvas backend and loop ([[MYLA-1145]], [[MYLA-1146]]); the playground interprets programs, which is far too slow for a UI, so the first use on the web is prebuilt examples as live demos, and editing a UI in the playground needs the compiler in the page (an idea to design: [[MYLA-1483]]).

**A suggested order for what is open:**

1. What a user meets first: the clipboard ([[MYLA-1042]], [[MYLA-1140]], [[MYLA-1215]]), pointer shapes ([[MYLA-1219]]), click counts ([[MYLA-1216]]), list rows of measured heights ([[MYLA-1226]]), and sizes that follow the font's metrics (the spacing found on 2026-12-06). With them, at the owner's request of the same day: the system's title bar tinted in the theme's colours where a platform allows ([[MYLA-1432]]).
   *Built on 2026-12-06 (three lanes, merged and tested on the branch):* the clipboard, the pointer's shape and the frame's colours in std.window on X11 and Windows with a headless backend (D383, D384; the Windows half ran under Wine only until CI's runner has), copy, cut and paste with a default context menu, click counts, rich text that can be selected, pointer shapes over controls and the frame tinted from the theme in `lib/ui` (D386, D387), list rows of measured heights (D385) and sizes from the font's metrics (D382). Left of this step: sections and sticky headers ([[MYLA-1444]], [[MYLA-1445]]), X11's `PRIMARY` in lib/ui ([[MYLA-1456]]), the preview's cursor and clipboard in the VS Code panel ([[MYLA-1454]], [[MYLA-1455]]).
2. The browser: [[MYLA-1145]], then [[MYLA-1146]] and live demos on the website.
3. State that belongs to a view, with private fields: one design round (decisions 3 and 4, [[MYLA-433]], tier 3), now that there is a program that shows what it would save.
   *Designed on 2026-12-06, for the owner to decide:* [[Project/Proposals/View-local-state]]. It recommends slots kept by element in lib/ui (`local(name, initial) { (b) => view }`, the value erased as std.json's `Json`: no language change, no `Any`, no cell primitive), components without jobs as functions, private fields built first and independently (with library roots as packages), tier 3 decided again after use; D390 to D398 proposed, [[MYLA-1473]] to [[MYLA-1482]] filed.
   *Built by 2026-12-09, on the branch:* slots (`local`, D390 to D398, D415 to D418), private fields and package names (D395, D399, D400, D412 to D414), and tier 3, the `view` declaration as sugar over slots (D419 to D433: `state`, `$f`, action blocks, helpers, `key`), with the guide teaching `view` first; Genbeya Lite uses all of it ([[Project/Genbeya-lite]], [[MYLA-1540]]). Open from it: std's internals `priv` ([[MYLA-1484]]), a view's helpers with `#test` cases, the source editor's focus ([[MYLA-1541]]).
4. The automation server ([[MYLA-1282]]) with record and replay, then the system's accessibility interface on top of the same semantic tree.
   *Built on 2026-12-09, on the branch:* the automation server in every program's run (`MYLA_UI_AUTOMATION`, protocol 2 over loopback or a Unix socket, the in-process driver's actions by query, `settle`, `wait`, `advance` on a headless window's virtual clock, a screenshot, `close`) and its client `ui.launch` with the driver's calls; end-to-end tests of the to-do list and Genbeya Lite, headless, on Linux x86-64, aarch64 (qemu) and Windows (Wine) ([[MYLA-1550]] to [[MYLA-1552]], [[Architecture/UI#the-automation-server]]). A run's window events are recorded (`MYLA_UI_RECORD`) and replayed (`MYLA_WINDOW_EVENTS`) ([[MYLA-1553]]). Then a session recorded as requests by query, replayed at any size and printed as a test ([[MYLA-1556]]), and Genbeya Lite's end-to-end tests on the server, its `--automation` mode retired ([[MYLA-1555]]).
   *Designed on 2026-12-09, for the owner to decide:* [[Project/Proposals/Accessibility]]. It recommends one accessibility snapshot of the semantic tree, published by the UI loop, from which each platform's bridge answers without waiting for the UI task: the tree completed (identities, states, names for images, ranges) and audited first, then the browser's ARIA mirror over the canvas and AT-SPI2 spoken in Myla (a std.dbus module; a probe served AT-SPI-shaped D-Bus calls natively, on aarch64 and interpreted) side by side, then MSAA on Windows from routines of the runtime that read the snapshot under the window's lock; UI Automation decided again after a check with screen readers; D450 to D458 proposed, [[MYLA-1580]] to [[MYLA-1594]] filed. *Steps 1 and 2 built on 2026-12-10* (lane A1): the tree for assistive technology ([[MYLA-1580]]), its modifiers and announcements ([[MYLA-1581]]), `app.audit()` ([[MYLA-1582]]) and the snapshot with its diff and the bridges' ports ([[MYLA-1583]]), in lib/ui with no platform bridge yet ([[Architecture/UI#accessibility]]). *Linux's bridge built the same day* (lane B1): AT-SPI2 spoken in Myla over std.dbus ([[MYLA-1585]], [[MYLA-1586]]), started by every run on Linux and building nothing until a client asks, tested end to end against libatspi and at-spi2-core's registry on a private bus ([[MYLA-1587]], [[Architecture/UI#the-at-spi2-bridge]]); what Orca says waits for someone who uses it ([[MYLA-1592]]).
5. Animation (*built on 2026-12-22:* [[Architecture/UI/Animation]], [[MYLA-1850]]) and input methods (*built the same day:* [[Architecture/UI/Input-methods]], [[MYLA-1870]]), and a title bar of the program's own on a window without the system's frame ([[MYLA-1430]], [[MYLA-1431]]: the owner, 2026-12-06: "ultimately both, but first, tint is enough"); then Wayland and macOS; a GPU renderer last.
   *The title bar built on 2026-12-22* (lane F3): `window.open(…, framed: false)` with requests the system carries out, on X11 and Windows, and `options().title_bar(.Drawn | .Own)` with `title_bar { … }` in lib/ui; Genbeya Lite draws its own with `--title-bar` ([[Architecture/UI/Title-bar]]; D584 to D590). Real Windows desktops, WSLg and GNOME wait for somebody to look ([[MYLA-1890]]).
   *Wayland built on 2026-12-23* (lane W1): `window.open` speaks to the compositor itself where there is one, X11 otherwise; keymaps, fractional scales, the clipboard, `text-input-v3`, and lib/ui's title bar as the default where the compositor draws none (GNOME) ([[Architecture/UI/Wayland]], [[MYLA-1940]]; D599 to D605 proposed). Tried without a screen under Sway, labwc, Weston, Mutter and KWin; on a real desktop by nobody yet ([[MYLA-1950]]). macOS and the GPU renderer are left of this list.
   *Designed on 2026-12-10, for the owner to decide, at the owner's question about translation:* [[Project/Proposals/Internationalization]]. It recommends messages as values: catalogs in a strict subset of Fluent's syntax, checked by a `myla i18n` command and compiled into typed constructors (`msg.files_deleted(n)` returns a `Message`), resolved by lib/ui from the locale in its environment, so views need no locale and tests find texts by message; a CLDR subset per shipped locale for plurals, numbers and dates; right-to-left first as mirroring of layout; text widened by fonts (Greek, Cyrillic, CJK through fallback to the system's faces), with bidi, shaping and input methods (this step's) decided again after a first version; D480 to D488 proposed, [[MYLA-1630]] to [[MYLA-1654]] filed. *Built in lib/ui on 2026-12-10* ([[MYLA-1635]] to [[MYLA-1637]], [[MYLA-1640]], [[MYLA-1641]], [[MYLA-1643]]): every label takes a message, the locale and the catalogs are in the environment, the driver, the recorder, the protocol and previews speak a locale, lib/ui's own words are the `ui` domain in en-GB, en-US and de-CH, Genbeya Lite speaks Swiss German, and the language audit runs in `qps` ([[Architecture/UI#languages]]).

## The short answers

**1. Planned tasks to finish first** ([[Project/GUI-plan/Prerequisites]]). Before any GUI code: round 7's review queue closed (the native memory and place-write bugs are in exactly the code shapes a view tree uses; the fixes are in master and wave A's proposals were accepted as D263 to D278, but the tasks still wait in review), the design round on what std is and how code is chosen per target ([[MYLA-245]]), leading-dot continuation ([[MYLA-589]]) and private fields ([[MYLA-433]]). Before the first real window: one Linux platform layer ([[MYLA-758]], built since and in review) and the poller in Myla's terms ([[MYLA-265]], [[MYLA-885]]). The C FFI ([[MYLA-166]]), macOS ([[MYLA-164]]) and wasm exports ([[MYLA-241]]) gate single platforms, not the start.

**2. Gaps no task covers** ([[Project/GUI-plan/Gaps]]). The three that shape the design:
- **No type-erased storage with typed recovery** (no trait objects, no `Any`, no shared cell): SwiftUI's `@State`, state that belongs to a view and survives its parent's rebuild, can't be written in Myla today. A model with messages can.
- **No way to hand a window's pixels to the system**: Unix-domain sockets, shared memory, descriptor passing, Windows' `user32`/`gdi32` with a callback, a canvas import on wasm.
- **Text for editing**: std.font parses TrueType, rasterises glyphs and breaks lines at spaces ([[MYLA-969]]), but there is no `std.unicode` (grapheme clusters, line-break classes), a laid-out glyph doesn't say which character it came from (a text cursor needs that), and there is no shaping or bidirectional text.

**3. Architecture** ([[Project/GUI-plan/Architecture]]). Six layers: a per-target window layer in `std.platform`, a `window` module (events, a surface), a software renderer that executes a display list (over std.draw, which exists now), text (over std.font), the declarative core (view values, a retained element tree, layout, events, state), and the widgets. Myla draws every pixel itself, so a view looks the same on every target and can be tested as a picture without a display. The display list is the seam where `myla run` hands over to compiled code: interpreted pixel loops are about 1,200 times slower than native ones (measured below).

**4. Syntax without a grammar change** ([[Project/GUI-plan/Syntax-without-grammar-change]]). Views are values built by functions, children are list literals, modifiers are methods; state is a model struct with an `update` for messages. It type-checks and runs today, interpreted and native:

```myla fragment
fun body(self, ui: Ui<Msg>) -> View {
    return vstack([
        text(f"{self.name}: {self.count}")
            .font(Font.Title),
        hstack([
            button("-", ui.send(Msg.Decrement)),
            button("+", ui.send(Msg.Increment)),
        ])
            .padding(8),
        text_field(self.name, ui.send_text((s) => Msg.Rename(s))),
        if self.count > 9 { text("big") } else { empty() },
    ])
}
```

**5. Syntax with a grammar change** ([[Project/GUI-plan/Syntax-with-grammar-change]]). Three tiers, each usable without the next: (1) small general features (named arguments, `if` and `for` as list elements, `.title` for an expected enum, leading-dot continuation); (2) trailing blocks that collect views; (3) a `view` declaration with `state`:

```myla fragment
view Counter(title: str) {
    state count = 0

    body {
        VStack(spacing: 8) {
            Text(f"{title}: {count}")
                .font(.title)
            HStack {
                Button("-") { count -= 1 }
                Button("+") { count += 1 }
            }
            if count > 9 {
                Text("big")
            }
        }
        .padding(16)
    }
}
```

## What was measured and tried

Done on 2026-11-18 at `dd57b05`, on a 4-CPU Xeon at 2.1 GHz, with the tools built by `scripts/bootstrap.sh`:

| Probe | Result |
| --- | --- |
| A non-generic `View` whose actions are erased by closures, a model with messages, a text field, a conditional child | Checks; prints the same under `myla run` and natively (the program on [[Project/GUI-plan/Syntax-without-grammar-change]]) |
| A generic `View<M>` (the message type in the view's type) | `text("x").font(f)` fails: `cannot infer type parameter(s) M for 'text'`. The expected type doesn't reach a call through a method chain, so leaves would be written `text<Msg>("x")` |
| A leading-dot modifier chain | Works inside `[ ]` and `( )`, where line breaks don't end statements, so in every child list. Fails only on the outermost view ([[MYLA-589]]) |
| An enum variant as a function value (`ui.send_text(Msg.Rename)`) | `variant 'Msg.Rename' takes 1 argument(s); call it like 'Msg.Rename(...)'`: a lambda is needed |
| `xs + ys` on lists | `operator '+' requires numeric or string operands`; `xs.concat(ys)` works |
| A function named `Text` | Accepted: capitalised function names are only a convention |
| `f(1) { … }`, `f(1, y: 3)`, `g(.Title)`, `[1, if c { 2 }]` | Each is a parse error today, so none of the proposed forms changes the meaning of a valid program |
| Bindings (`Binding<T>` with a two-way `map`), a view found by its id and edited, a theme decoded with `#derive(Toml)`, a button style as a function of its state, a message log encoded to JSON and replayed | Checks; prints the same under `myla run` and natively (at `4ad9493`) |
| A UI task over an inbox channel, actions that post messages, jobs run by `task.workers`, an actor reporting progress through a sender while a scripted user keeps pressing a button (182 lines) | Checks and runs under `myla run` and natively: the presses land between the progress reports ([[Project/GUI-plan/Concurrency]], at `f78f57c`) |
| Services as a record of functions (async ones and an actor behind it), as a bounded type parameter, and as a type alone; a fake swapped in under `#test` | Checks; passes under `myla test`, prints the same under `myla run` and natively (at `c507ef2`). `impl Trait for` an actor and `#derive(Eq)` on a struct with a function field are refused |
| The counter view laid out and painted at 960×640 with std.draw and std.font, hit-tested, encoded as PNG (185 lines, at `ef259b4`, 2026-12-01) | Native: 3.2 ms a whole frame, 0.15 ms for a changed label, 16 to 17 ms for a 1080p page of 5,680 glyphs. Interpreted: 9.3 s a frame. The same PNG bytes from both ([[Project/GUI-plan/Rendering]]) |
| Filling a 1920×1080 `[uint32]` in a plain Myla loop, native | 4 ms a frame (2 ns a pixel) |
| Source-over blending the same area, native | 10 to 15 ms a frame |
| The same two loops under `myla run` (at 192×108, scaled by 100) | 4.9 s and 24 s a frame: about 1,200 and 1,600 to 2,400 times slower |

Checked again on 2026-11-27 at `28fc64a`: the program on [[Project/GUI-plan/Syntax-without-grammar-change]] checks and prints its output under `myla run` and natively, every error message in the table is unchanged, and so are the forms that are parse errors. std.draw has measured its own compositing since: about 100 million translucent pixels a second natively ([[Architecture/Reference-notes/Notes-on-std-images#accuracy-and-speed]]), of the same order as the blending row.

## Decisions the owner would have to take

In the order they block work. Each has a recommendation on the page that discusses it.

| # | Decision | Recommendation |
| --- | --- | --- |
| 1 | **Where the GUI lives**: std, an official package, or both ([[MYLA-245]]; the owner leaned toward std). Since D313 (2026-11-24) 2D drawing and TrueType fonts are std modules, std.draw and std.font, and the roadmap's "left out" says displays, windows and the GUI stay out of std | Both: the window layer, the renderer and text in std (the window layer needs primitives, the renderer compiled speed under `myla run`), the declarative framework as a package of pure Myla. D313 settled the renderer's and text's foundations as recommended, and D314 (2026-12-01) the window layer: `std.window` ([[MYLA-985]]). Where the framework lives is what is left, with [[MYLA-245]] |
| 2 | **Who draws**: Myla's own renderer everywhere, or each system's drawing and text | Myla's own: the same pixels on every target, golden-image tests, no FFI for Linux. Native text and GPU drawing can replace the renderer behind the display list later. Settled in practice since D313: std.draw and std.font exist, give the same picture interpreted and natively, and paint a window in 3 ms ([[Project/GUI-plan/Rendering]]) |
| 3 | **The state model**: a model with messages, shared state cells, or both | Both, in that order: the model with messages first (no language change, testable with `#test`), then cells for a view's own state once type-erased storage exists |
| 4 | **Type-erased storage**: a cell primitive in std, an `Any` type, or trait objects | A cell primitive first (small, std-only), trait objects as a language feature of their own later |
| 5 | **Grammar**: none, tier 1, tier 2 or tier 3 | Tier 1 before the framework's API is published (named arguments change every signature); tiers 2 and 3 after the framework has been used without them |
| 6 | **Names**: `vstack` and `text` (Myla's convention for functions) or `VStack` and `Text` (SwiftUI's look) | Lower-case for functions; capitalised only where a `view` declaration makes them types (tier 3) |
| 7 | **The first targets** | A headless target that draws into a `Canvas` (and the terminal, off the critical path), then X11 on Linux, Windows, the browser, then Wayland and macOS |
| 8 | **How `myla run` runs a GUI program**: std.draw is pure Myla (D313), so interpreted it paints a frame in 9 s. Build and run natively, compiled std modules under the interpreter, a display-list primitive, or wait for a faster interpreter ([[Project/GUI-plan/Rendering#under-the-interpreter]]) | A display-list primitive for the framework, and `myla run` building natively (0.4 s for the probe) until it exists. The owner chose `myla run` building for every program (2026-12-02): [[MYLA-1180]], `myla interp` the interpreter |

## Proposed phases

Each phase ends with something that runs and is tested; none needs the one after it.

1. **Decisions and prerequisites**: the table above, and the tasks of [[Project/GUI-plan/Prerequisites]].
2. **The declarative core, drawing from the start**: view values, state, the element tree, layout, events and focus, against a headless target that paints into a std.draw `Canvas` and dumps its tree; pictures compared natively (`myla test --native`). In parallel, as std work that doesn't wait for the GUI's design: std.font's cursor positions and truncation, std.draw's path clip ([[Project/GUI-plan/Rendering#what-the-probe-found-missing-or-awkward]]). The terminal target is optional here: it tests state, identity and focus under the interpreter in milliseconds, but nothing waits for it.
3. **The display list and the interpreter**: the display list between the core and std.draw, damage rectangles, and decision 8's answer, so that `myla run` shows a window at a usable speed.
4. **The first window**: X11 on Linux, both architectures.
5. **Windows**, then **the browser**.
6. **Later**: Wayland, macOS, accessibility, input methods, animation, a GPU renderer.
