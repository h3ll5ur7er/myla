# Genbeya Lite

A bigger example program for `lib/ui`: a desktop client for this repository's own task board and wiki, in `examples/genbeya_lite/`. Planned on 3 December 2026 at the owner's request, to see how the framework scales: nested controls, each with state and messages of its own, and a workflow with rules. It is a test, not a replacement for Genbeya. What `lib/ui` is today: [[Architecture/UI]].

[TOC]

## What it is

One window over a repository that has a `.genbeya.yml`:

```
┌──────────┬───────────────────────────────────────────┬──────────────────┐
│ Board    │ backlog   todo     review    done         │ MYLA-1275  bug   │
│ Wiki     │ ┌──────┐ ┌──────┐ ┌──────┐  ┌──────┐      │ ui: damage …     │
│ Search   │ │ card │ │ card │ │ card │  │ card │      │ status priority  │
│──────────│ │ card │ │ card │ └──────┘  │ …    │      │ labels           │
│ epics    │ │ …    │ └──────┘           └──────┘      │ ☑ box  ☐ box     │
│ filters  │ └──────┘                                  │ body (Markdown)  │
└──────────┴───────────────────────────────────────────┴──────────────────┘
```

- **The board**: the workflow's columns from `.genbeya.yml`, a card per task (id, title, type, priority, labels, how many boxes are ticked), grouped or filtered by epic (the folder), label, type and text; 760 tasks, so columns are lists that build only what shows.
- **A task**: its front matter as controls, its checklist as checkboxes that write the file, its body rendered from Markdown with `[[links]]` that navigate, and an editor for the source.
- **The wiki**: the tree of `docs/`, a page rendered, `[[links]]`, back and forward, an editor.
- **The workflow**: a card dragged to another column changes `status`; to `review` only with an `## Evidence` heading; to `done` with unticked boxes only after a question; an editor with unsaved changes holds navigation back; the board check (`scripts/check_tasks.py`'s rules, in Myla) runs as a job and shows its findings where they belong; a file changed on disk by someone else is seen.
- **Later**: the agent chat of `feature/agentic-harness` as a panel that acts on the task shown ([[MYLA-1311]]).

## How it is built

A project of its own (`examples/genbeya_lite/myla.toml`), in layers that don't know the ones above:

| Folder | What | Tested by |
| --- | --- | --- |
| `src/core/` | The domain without any UI: front matter, tasks, pages, links, the workflow's rules, the board check, a store over a directory | `#test` cases beside the code; fixtures in `tests/fixtures/` |
| `src/app/` | The app's model and messages, navigation, the jobs that load and save | The model's `update` as values; `ui.test` |
| `src/views/` | Components: each a file with its view function, its own state and messages where it has any, and `#preview` functions | `ui.test`, pictures |
| `tests/` | Integration tests (the app on a fixture repository, through the driver) and end-to-end tests (the built program driven through lib/ui's automation server with `ui.launch`, [[MYLA-1555]]) | `myla test`; a burn suite |

**Components** are the question the example exists to answer: how a view with its own state and messages (a column, a card, the editor, the filter bar) nests in a parent without one giant message type. The app's first lane proposes the pattern (a child's message wrapped by the parent's variant, D319; whether `Context` needs a `map`), uses it everywhere, and writes down what hurts.

## What the framework lacks for it

| Gap | Task |
| --- | --- |
| A multi-line text editor | [[MYLA-1302]] |
| Styled text in runs, with links, for rendered Markdown | [[MYLA-1306]] |
| A layer above the window's content: menus, dialogs, a command palette; keyboard shortcuts | [[MYLA-1303]] |
| Drag and drop | [[MYLA-1304]] |
| Split panes, tabs, a tree | [[MYLA-1305]] |
| The clipboard | [[MYLA-1042]], [[MYLA-1140]], [[MYLA-1215]] (not in this plan's waves) |

## Waves

| Wave | Lane | Tasks | Files |
| --- | --- | --- | --- |
| 1 | **APP** | [[MYLA-1300]] (the core), then [[MYLA-1301]] (the shell, the board and a task read-only, previews) | `examples/genbeya_lite/` |
| 1 | **T** text | [[MYLA-1302]], then [[MYLA-1306]] | `lib/ui/textarea.my`, `lib/ui/richtext.my` (new) |
| 1 | **O** overlays | [[MYLA-1303]] | `lib/ui/overlay.my`, `lib/ui/shortcuts.my` (new) |
| 1 | **D** drag and containers | [[MYLA-1304]], then [[MYLA-1305]] | `lib/ui/dnd.my`, `lib/ui/containers.my` (new) |
| 2 | APP lanes on the merged framework | [[MYLA-1307]] (editing), [[MYLA-1308]] (drag and the workflow's rules), [[MYLA-1309]] (search, filters, palette, history), [[MYLA-1310]] (end to end, files changing, the check job) | `examples/genbeya_lite/` |
| later | | [[MYLA-1311]] (the agent panel) | |

The framework lanes share `lib/ui`'s `view.my`, `element.my`, `events.my`, `layout.my` and `paint.my`: each keeps its code in its own new module and adds only a variant and a one-line arm at the end of an enum or a match there, as round 9's wave 2 did. The coordinator reviews, merges, runs the suites and sends the owner pictures of the app as it grows.

| Lane | Decision numbers | Task IDs for follow-ups |
| --- | --- | --- |
| APP | D368, D369 | MYLA-1320 to 1329 |
| T | D370, D371 | MYLA-1330 to 1339 |
| O | D372, D373 | MYLA-1340 to 1349 |
| D | D374, D375 | MYLA-1350 to 1359 |

## Outcome (2026-12-03)

Both waves were built in one day, by eight lanes (four in each wave: APP, T, O, D; then A and B on the app, the framework lanes integrating themselves), reviewed and merged by the coordinator, while the owner followed by pictures. The bootstrap's fixed point holds; the suites the work touches pass on the merged tree (`test_ui` on both runners, `test_genbeya_lite` with 16 tests of which the end-to-end class drives the built program, `test_examples_run`, `test_doc_blocks`, `test_website`, `test_preview`).

| | Before | After |
| --- | --- | --- |
| `lib/ui` | about 7,000 lines | about 15,000 |
| `examples/genbeya_lite` | | 55 files, about 8,600 lines of Myla; 264 test cases natively |

**What the program does.** A board of the workflow's columns over this repository's own tasks (about 800), filtered by epic, label, type, priority and text; cards dragged between columns under the workflow's rules (review needs evidence; done with unticked boxes asks), several moved at once, a move undone; a task's fields as controls that each write one line of its file; its body rendered from Markdown with links that navigate and boxes that tick; its source edited beside the rendering, with an unsaved mark, a guard on every way of leaving, and a banner when the file changed on disk; the wiki as a tree with pages rendered and edited the same way; search over tasks and pages as a job; a command palette, shortcuts and a menu from one list of commands; back and forward; split panes; light and dark; new tasks and pages from a dialog.

**What the framework gained** ([[Architecture/UI]]): a multi-line editor that lays out only what shows, styled text and Markdown, the overlay layer (popovers, dialogs, sheets, alerts, menus, tooltips), shortcuts and commands with a palette, drag and drop with reorderable lists, split panes, tabs and a tree, `Context.map` for components, a window title, and two painting fixes found by the board (columns never moved their pixels when scrolled; regions under an opaque fill were painted three times).

**What the example showed about scale** (the first users' notes are in [[MYLA-1301]], [[MYLA-1307]] and [[MYLA-1309]]):

- *Components work, with friction.* A component is a model whose parent wraps its messages (D368); the app nests three deep. But a child can't tell its parent anything except through variants the parent matches (D369, D376, [[MYLA-1324]]), the parent writes the child's data in, nothing can move the focus from the model ([[MYLA-1365]], [[MYLA-1370]]), and shortcuts belong to the window rather than to what has the focus ([[MYLA-1364]]). This is the evidence for state local to a view and private fields.
- *Speed is the framework's, not the app's.* The app's `body` takes 0.1 to 0.4 ms a frame. A wheel's notch in the 626-card column went from 43–68 ms to 12–24 ms and a selection from 67–180 ms to 29–65 ms, against a target of 8: what is left is the layout rebuilding every node each frame ([[MYLA-1379]], [[MYLA-1229]]) and std.draw copying bytes one at a time ([[MYLA-1225]]). A keystroke in a 515-line task rebuilds in 9–21 ms and paints in 30–68 ms ([[MYLA-1367]]). Round 10's lane L ([[MYLA-1379]]) kept sizes across frames by fingerprints and stopped a layer's canvas copy: on the same machine a notch went from 19–21 to 11 ms (the rest std.draw's `Canvas.scroll`), a keystroke's rebuild from 17–18 to 5–7 ms and its paint from 47–50 to 3–4 ms; a selection is std.draw painting 1.3 million pixels.
- *Fonts.* One face only: bold is struck twice, italic sheared, code is the same face on a background, and box-drawing characters have no glyph ([[MYLA-1331]], [[MYLA-1283]]).

**Not done**: the clipboard, so nothing can be copied ([[MYLA-1215]]); pane positions remembered between runs ([[MYLA-1377]]); a drag carrying several cards ([[MYLA-1371]]); anchors scrolled to ([[MYLA-1363]]); a new task can reuse an archived id ([[MYLA-1368]]); new files on disk noticed; a real window, Windows and aarch64 (every run here was headless); the agent panel ([[MYLA-1311]]). D368 to D377 are on [[Project/Decisions]] as proposed.

**Accepted (2026-12-04).** The owner tested the result, merged it (PR #94) and accepted D364 to D377, unsure only about the single font face with synthesized bold and italic ([[MYLA-1331]], [[MYLA-1283]], now high). Next: the cheap speed-ups, [[MYLA-1379]] and [[MYLA-1229]] (layout), [[MYLA-1225]] (std.draw's copies and fills) and [[MYLA-1218]] (shadows).

## The cheap speed-ups (2026-12-04)

Two lanes, measured on this repository's board (830 tasks, 1280 by 800 points at scale 2, natively, medians of 40 frames; `myla run ../.. --bench=targets:40` in `examples/genbeya_lite/`; a shared machine, so the spreads are wide):

| | Before | After | Target |
| --- | --- | --- | --- |
| A wheel's notch in `done` (626 cards) | 18.9–20.5 ms | 5.8 ms | under 8 |
| A keystroke in a 515-line task: the rebuild | 16.9–18.1 ms | 4.3 ms | under 5 |
| … its paint | 46.5–49.9 ms | 1.3 ms | under 8 |
| The first frame | 141–231 ms | 94 ms | no worse |
| A card selected | 52 ms | 35 ms | under 8: not met |
| `Canvas.scroll`, 1600 by 1200 | 8.4 ms | 0.32 ms | 0.3 |
| A card's shadow at scale 2 | about 63 ms | 3.8 ms, 1.1 ms kept | 2 and 0.3: not met |
| The gallery's frame with its shadow | 71.5 ms | 7.8 ms | under 10 |

- **The framework** ([[MYLA-1379]], [[MYLA-1229]], [[MYLA-1367]]; D378, proposed): sizes kept across frames by fingerprints of the view and the environment; layers and rounded clips that miss the painted region skipped (a disabled button's opacity had copied the 16 MB canvas for every painted region: the keystroke's 40 ms); the glyph cache changed in place. Tested by drawing nine scenes and the example under random events with the memo on and off, byte for byte.
- **std.draw** ([[MYLA-1225]], [[MYLA-1218]]; D379, D380, proposed): `list.copy_within` moves blocks (no new primitive, no seed stage), used by the scroll, the clear and the fills; the shadow is the same Gaussian to the bit, summed only where windows differ, and its mask kept by the painter. No picture changed.
- **A slip and its guard.** The interpreter's first `copy_within` cloned the whole list at every call, so the example's interpreted headless run went from 177 s to over 30 minutes; the lanes' own benchmarks used canvases too small to show it, and it was merged before the whole suite had run on the combined tree. It is an update in place now (112–125 s), and `test_check_cost.InterpretedPaintCost` bounds an interpreted paint's instructions.
- **Left**: a selection repaints the task pane, 1.3 million pixels at about 350 instructions each in std.draw (fills over fills, clip paths, blends: [[MYLA-1401]], [[MYLA-1402]]); list equality byte by byte ([[MYLA-1400]], which would bring the kept shadow to about 0.4 ms); the nodes of unchanged subtrees kept ([[MYLA-1393]]); the compiler copying a receiver's list ([[MYLA-1390]]).

## Slots and components as functions (2026-12-07)

The proof of view-local state at this size ([[Project/Proposals/View-local-state]], D390 to D398): [[MYLA-1476]] moved what a view alone changes into slots (`local`), [[MYLA-1479]] made every component that runs no job a function of its data, its requests (`(T) -> Action`) and its slots (D394). Counted with the proposal's rules over `views/` and `app/` (fields of a `State`, of `App` and of the plain structs the app now keeps for a view; variants of `Msg`; lines of `update` and `handle`):

| | Before | Slots (`7cc8e99d`) | Functions |
| --- | ---: | ---: | ---: |
| State fields | 109 | 99 | 93 (55 in the three models, 38 in structs the app keeps for views) |
| Message variants | 93 | 73 | 47 (App 30, editor 13, wiki page 4) |
| `update` arms / lines | 82 / 462 | 61 / 392 | 47 / 266 |
| Components that are models | 12 | 12 | 2 (the editor, the wiki page) |
| Wrapper variants | 13 | 13 | 3 |
| Requests a parent matches in a child's `Msg` | 20 | 20 | 0 (callbacks; 10 new App variants, the rest `Do`'s) |
| Lines of `views/` and `app/` | 5,112 | 5,171 | 5,133 |
| Lines of `src/` / `tests/` | 7,506 / 1,778 | 7,566 / 1,786 | 7,527 / 1,781 |

- **What moved into slots**: the fields' six (`editing`, the title's draft, the label typed, the move asked about and its question, the refusal: one slot, so the one Enter shortcut still knows which field it is for, without [[MYLA-1220]]), the banner's comparison, the new file's form, the search's picked hit (keyed by the query). **What stayed in the model**: the editor's rendering lag (a job drives it), the new-file dialog's error (the app writes it from a job's answer), and every shared state: the section, the look, a column's selection, the tree's expansion, the dividers.
- **Where slots read worse**: `fields.my` grew from 273 to 300 lines: the state struct, its first value, and each write spelt out (`var n = x; n.title = d; return n`, seven times, four in `new_file.my`); a binding's value is the one the view was built with, so two writes in one event don't compose (the last wins); a slot at an overlay's root is hidden from `app.local` ([[MYLA-1500]]); a preview of a model can't start a slot in a state ([[MYLA-1501]]), so "Changed on disk" and "A new task" show the comparison closed and the form blank (their pinned pictures, set with `set_local`, are unchanged). An edit worked out in the view must be made lazily (`lazily`), or it runs in every rebuild.
- **Where functions read worse**: a request still needs a variant of the app's `Msg`; a view with four requests takes a struct of callbacks (`column.Asks`); `refresh()` still writes the views' data, now into structs the app keeps (19 writes) rather than into children (35); a function view is tested through a host model (`views/host.my`).
- **Behaviour**: every test (unit, integration, end to end through `--automation`) and every pinned picture as before. By design of slots, going back to the search shows the best hit selected again, and a title being edited closes when the pane leaves the window. The pinned pictures `edit_both_dirty`, `edit_conflict` and `edit_asking` showed the fields enabled over unsaved changes, a state the app can't reach (the previews change the source without a message), while the pane kept a synced `editable` flag; on 2026-12-08 the flag went (the pane works it out from the editor, `editable()`) and the three pictures were pinned again with the fields disabled ([[MYLA-1520]]).
- **Speed** (`--bench=targets:40`, the versions interleaved on one shared machine, medians of 40 frames, three rounds): the first frame and a wheel's notch unchanged; a keystroke's rebuild 4.5–5.1 ms before, 5.3–6.2 ms after. The cause, found on 2026-12-08 ([[MYLA-1502]]): the fields' three menu pickers took a binding whose `set` worked out the file's new text (`with_field`, `with_status` over the 515-line task), and a menu picker's look makes every choice's action at each match, so each keystroke edited the text once per state, priority and type: 25.4 M instructions a keystroke (47.2 M before the slots, 72.6 M after them, callgrind). The sets are lazy now (`lazily`): 47.4 M, and 4.7 ms against 4.8 ms before the slots (medians of seven interleaved rounds). The lesson for a function view: an action made from a binding's `set` may be made many times a rebuild, so work it out when it fires.

## Views declared (2026-12-09)

The first real program to use the `view` declaration (D419 to D433; the stand-alone copies are `tests/ui/view_*_test.my`, [[Project/Proposals/View-declaration-compared]]): [[MYLA-1540]] made each of the four slots a `view` with `state` fields and action blocks, and moved the tests from `app.local`/`set_local` to `app.state`/`set_state` (D423).

| File | Before: lines (code) | After | What changed |
| --- | ---: | ---: | --- |
| `views/fields.my` | 303 (229) | 255 (195) | `Fields`, `Own`, `own_of`, `fresh`, `said`, `lazily`, `when_editable` and the import of `then` went; six `state`s, `key t.path`, four helpers that return `action { … }` |
| `views/new_file.my` | 160 (124) | 135 (102) | `state form = blank()`, `$form.title`; the three converting pickers keep a hand-written `Binding` whose `set` is an action block; the `vstack` around the slot went ([[MYLA-1500]] put it in lib/ui) |
| `views/search.my` | 148 (105) | 150 (105) | `view hits_view` with `state picked`; the selection's binding is written by hand (`action { picked = k }`), as the list shows the best hit when none is picked |
| `views/editor.my` | 447 (353) | 449 (353) | the banner and its comparison are `view conflict_view(mine, theirs, reload, keep)`, moved out of the model's `body` (a view is top-level only) and given its two answers as actions instead of the context |
| the four together | 1,058 (811) | 989 (755) | |

- **Clearer.** The fields read as what they do: `button("×") { ask(…) }`, `.on_tap { editing = true … }`, a state read by its name. The seven `var n = x; n.f = v; return n` writes and the `Binding<Own>` threaded through every helper are gone. `lazily`, the guard [[MYLA-1502]] needed so an edit isn't worked out at every match of a menu picker, is gone too: an action block runs when it fires, so the hazard can't be written by accident (`components_test`'s `never_made` write still proves it).
- **Worse, or no better.** The fields' six action blocks each start with `if editable { … }` where one `when_editable` wrapped a built action. Effects are not in written order: in `save_title`, `editing = false` is the block's write and the refusal `ask(…)` clears is a second write after it, which D416 composes but a reader must know. A control that does more than set its field (the title's and the label's fields also clear the refusal; the search's selection falls back to the best hit; the form's pickers convert) can't use `$f` and takes a `Binding { value: …, set: (x) => action { … } }` written out, one line longer than the slot's `picked.set`. The editor's flag, a one-off inside a model's `body`, was as short as a `local` (D425 keeps `local` for those); as a `view` it is the same length and testable by name.
- **What the syntax couldn't express.** Nothing the conversion needed. A view's helpers can't carry `#test` cases (the old `fresh` had one; its behaviour is the tests' through the window now), and a view can't be declared inside a function, so the editor's banner left the model's `body`.
- **The rule for the other components.** A component without state stays a `fun` (D425), and a trailing block replaces an action argument only where the action is built on the spot: nothing outside the four views built one by hand (no `then`, `Action { fire: … }` or `lazily`), so `button("Hide", hide)`, `.on_tap(open(k))` and the filter bar's `item(l, set(f.toggled(l)))` stay; `{ hide }` would add a closure and say nothing more.
- **Behaviour.** Every test and every pinned picture as before, natively with `GENBEYA_PICTURES=1` (281 cases: the one fewer is `fresh`'s); no picture was pinned again. The semantic trees through 30 states the slots reach (the title edited, saved and reverted, every refusal, the alert's Cancel and Move, labels added from the field and the offers and removed, the search's arrows and a new query, the dialog filled, cancelled, refused and made, the banner compared and answered) are line for line the same. One change on purpose: the title's field takes the focus as it opens (`.focused(constant(true))`, D417, [[MYLA-1365]]), so what is typed after the click goes in; a click elsewhere keeps the draft, as before. The source editor that ctrl+e shows doesn't take it yet ([[MYLA-1541]]).
- **Speed** (callgrind, `--bench=keys:40` minus `keys:10` over 30, at `572006ae` and with the views): a keystroke in the 515-line task 47.05 M instructions before, 47.07 M after (0.05 %); the rebuild's median 3.7 ms before and 3.9 ms after over seven interleaved rounds on a shared machine (2026-12-09, `572006ae` and `ef36a4c7`), within its spread. A view lowers to the slot it replaces.

## Languages

Genbeya Lite is lib/ui's proof of [[Project/Proposals/Internationalization]] ([[MYLA-1640]], [[MYLA-1641]]): it speaks British English (the reference), American English, Swiss German and, since [[MYLA-1832]], French, Italian and Vietnamese (written by a coding agent; a native speaker's review is open). Its 152 messages are in `examples/genbeya_lite/locales/en-GB.ftl` (every one with its comment; `en-US.ftl` differs in nothing but its numbers and dates, `de-CH.ftl`, `fr.ftl`, `it.ftl` and `vi.ftl` translate all; `fr-CH.ftl` and `it-CH.ftl` hold what Switzerland writes otherwise and bring its numbers), `myla i18n gen` writes `src/msg.my` (committed, `[i18n]` in `myla.toml`), and `myla i18n check` is clean. Its words are what the window says about the board, never the board's own (states, types, labels, epics, titles, the files' text), which are marked `.verbatim()`.

- **Where the language comes from**: the system's (`MYLA_LOCALE`, `LANG`, …) when it starts; the Commands menu and the palette list each language by its own name ("Language: Deutsch (Schweiz)", `Do.Speak`), and the window speaks it at the next frame: the root view's `.locale(self.lang)`, the catalogs `.messages(tr.DOMAIN, tr.catalog_for)`. The window's title goes through the model's catalog (`App.cat`, made when the language changes), as `run_titled`'s title is a string.
- **Kept as messages**: the status line (`sidebar.status`), the notice over the board (`App.notice`) and the editor's news are `ui.Label`s, so "Move undone" becomes "Verschiebung rückgängig gemacht" when the language changes after it was said. So are the rules' reasons (`Refusal`, `core/workflow.my`), the board check's findings (`Finding.said`, whose words in the reference are the script's, so `--check` prints them by the en-GB catalog), a link that leads nowhere and why a file wasn't written ([[MYLA-1703]]). A `view`'s state can't keep a message (D426: it must be JSON), so `fields.my` keeps the reason's name and makes the message when it draws.
- **Tests**: the existing ones run in the reference locale, unchanged but for three comparisons of the editor's news, which is a label now (`news_words`); every English picture is the same, pixel for pixel. `tests/locale_test.my` runs the board, a task, the context menu, the palette and an alert in de-CH, switches at run time (the notice and the status follow), finds elements by message in de-CH and `qps`, and runs the language audit in `qps`, which finds nothing. Three pictures are pinned in de-CH: `tests/pictures/window.de-CH.png`, `task_pane.de-CH.png`, `sidebar.de-CH.png`.
- **What the audit found** (in `qps`, at 1280 × 800 and 800 × 500): the task pane's field names were in a column of 64 points, which the longer words overflowed (now as wide as the longest name needs, 64 points at least); the editor's mode picker had a fixed width of 130 points, which the longer word overflowed, out of the pane (now 130 or what the longest mode's word needs); and about 300 findings of text that is the board's data, now marked `.verbatim()`. Not caught: in de-CH the sidebar's "Neu laden" wraps onto two lines in its button, which still fits its box. In de-CH the sidebar's "Neu laden" wrapped inside its button ([[MYLA-1707]]): the two buttons stand one under the other in a language whose words don't fit side by side (`two_buttons`, by `Env.text_width`).
- **What is still English**: what the system says about a file (std's error texts, inside "Not saved: …"), and a `.genbeya.yml` that doesn't parse.
- **What the further languages found** ([[MYLA-1832]]; `locale_test.my`'s `audited` walks the board, a task, the editor's modes, a conflict, the alerts, the dialogs, the search and the wiki in each): the alert about unsaved changes ran out of its box in de-CH already (lib/ui stacks buttons that don't fit), a message's view lost its `.layout_priority`, a label wrapped in a row that had room (both lib/ui's), the fields' values stood out of line beside longer names, and the label field cut its placeholder.
- **Awkward**: `msg` is also the name of every `update`'s parameter, so `model.my` and `editor.my` import the module as `tr`; a component shown outside the app (a test's `Still`, a preview) needs the catalogs too, which `views/host.my` gives (`preview_view` there wraps lib/ui's).

