# Genbeya Lite

A desktop client for a [Genbeya](https://github.com/genbeya/genbeya) task board and wiki, written in Myla with `lib/ui`: the example of the UI framework at the size of a real program ([docs/Project/Genbeya-lite.md](../../docs/Project/Genbeya-lite.md), tasks MYLA-1300 and MYLA-1301). It reads a repository that has a `.genbeya.yml`: Markdown task files with front matter in `tasks/` (a folder below it is an epic), a wiki in `docs/`.

What it does in this first version: the board's columns side by side (one per workflow state, each a list that builds only the cards it shows), the sidebar (board, wiki, the epics with their counts, filtering by epic), a task in the pane beside the board (its fields as controls, the board check's findings in its file, how far its checklist is, its file rendered from Markdown or edited as source: see "Editing" below), the wiki's pages as a tree that folds and a page rendered and edited the same way, light and dark. The board check of `scripts/check_tasks.py` runs as a job and marks the cards it has something to say about.

Wave 2's board (MYLA-1308 to MYLA-1310): a filter bar (epic, labels, type, priority, text; its chips; the window's title says it), a search over the tasks and the wiki as a job that the next keystroke cancels, the command palette (`ctrl+k`) and shortcuts for everything from one list of commands (also the sidebar's Commands menu), back and forward (`alt+left`, `alt+right`), panes the user resizes (`split`), cards dragged between columns under the workflow's rules (a refusing column says why, done with open boxes asks), several at once, a card's menu, undo of the last move (`ctrl+z`), files changed on disk seen, the board check's findings in a panel (`ctrl+shift+f`). Editing (MYLA-1307): below.

## Languages

Genbeya Lite speaks British English (the reference), American English, Swiss German, French, Italian and Vietnamese (MYLA-1640, MYLA-1832): its words are messages of the catalogs in `locales/` (`fr-CH.ftl` and `it-CH.ftl` hold only what Switzerland writes otherwise), which `myla i18n gen` turns into `src/msg.my` (committed; `myla i18n check` and `myla test` check them). It starts in the system's language (`MYLA_LOCALE=de-CH ../../build/myla run ../..`, or `LANG`); the Commands menu and the palette (`ctrl+k`, type "language" or "Sprache") switch it at once. The board's own words (states, types, labels, epics, titles) are data and stay as they are.

## Running it

From this folder, with `build/myla` bootstrapped (`scripts/bootstrap.sh` at the repository's root):

```sh
../../build/myla run ../..                 # a window on this repository's own board
../../build/myla run ../.. --title-bar     # the same, its title bar drawn by lib/ui in the app's colours
../../build/myla run tests/fixtures/repo   # on the small fixture board
../../build/myla run ../.. --headless      # no display: the app in a headless window, one line
../../build/myla run ../.. --check         # the board check, printed as scripts/check_tasks.py prints it
../../build/myla run ../.. --measure       # load, first frame, a wheel's notch, a card selected
../../build/myla run COPY --measure-edit          # typing in a 500-line task (writes a task into COPY: a copy of tasks/, docs/, .genbeya.yml)
../../build/myla run COPY --edit-pictures=DIR --open=tasks/GUI/MYLA-1188.md   # four PNGs of editing that task
../../build/myla run ../.. --bench=notch:20  # a frame by phase (body, rebuild, paint); also select, first, search
../../build/myla run ../.. --bench=targets:40 # MYLA-1379's five numbers (first frame, notch, selection, a keystroke's rebuild and paint), medians, on a temporary copy of the board
../../build/myla run ../.. --picture=out.png --scene=search:drag --size=1280x800   # also filter:…, palette:…, drag:refused, drag:ask
MYLA_WINDOW=headless MYLA_UI_AUTOMATION=127.0.0.1:0 build/genbeya_lite tests/fixtures/repo
                                           # driven through lib/ui's automation server, as the end-to-end tests drive it (ui.launch)
../../build/myla run ../.. --picture=board.png [--open=tasks/GUI/MYLA-1301.md | --wiki=Home] [--dark]   # --wiki takes a title shown in the tree
../../build/myla test                      # every #test of src/ and tests/ (add --native for native code)
```

The repository is the first argument without `--` (the working directory by default). The previews of each component are listed and shown with `myla preview` on the file that has them, for example `../../build/myla preview src/views/previews.my --root src --list` (the root by hand: MYLA-1325), and in the VS Code extension's preview panel.

## The code

```
myla.toml
src/
  main.my            the entry: a window, or one of the modes above
  core/              the board without any UI: plain values and functions
    frontmatter.my     the `---` block read as the check script reads it, written back one line at a time
    settings.my        .genbeya.yml: states, types, prefix, folders
    task.my            a task as a value; tick a box, set the status: text in, text out
    edit.my            the other edits (a field, the labels), the next free id, a new task's and page's text
    body.my            a file's body as its rendering gets it: the line it starts on, references to nothing struck
    links.my           [[references]] found outside code and classified
    wiki.my            pages, titles, the tree's order, what a reference resolves to
    workflow.my        can_move(settings, task, to) -> Verdict: the workflow's rules
    check.my           the rules of scripts/check_tasks.py, its words in the reference locale
    store.my           the files on disk: find, read, save atomically, notice changes
    filter.my          what the board shows: epic, labels, type, priority, text
    search.my          a document matched against a query, ranked
  app/
    model.my           the app's model and messages; the components wired together
    doors.my           its doors: navigation (one `go`), commands, moves, files on disk
    jobs.my            loading in batches, the check, a save
    nav.my             where a reference leads; the ways of leaving and the guard
    editing.my         the guard carried out, the editors' requests, new files (methods of App)
    headless.my        the app without a display: summary, pictures, measurements
    edit_headless.my   editing without a display: its pictures and measurements
    history.my         the places the window has been: back and forward
    commands.my        everything the app can do, one list (palette, shortcuts, menu)
    moves.my           cards moved under the workflow's rules: the plan, the notice
    searching.my       the search as a keyed job, in batches
    watch.my           files changed on disk, looked at by a job
    headless.my        the app without a display: summary, pictures, measurements
    bench.my           a frame's time by phase, for a profiler
  views/             one view a file (functions, but the two editors)
    card.my            a card (a function: no state of its own)
    column.my          a column: a function of its cards, the selection and its requests
    board.my           the columns side by side
    host.my            a function view hosted as a model, for tests and previews
    sidebar.my         places, epics, the status line, the look
    task_pane.my       the task opened: its fields above, its file below
    fields.my          the front matter as controls, under the workflow's rules
    editor.my          a file rendered and edited: source, both, unsaved changes, saving, conflicts
    new_file.my        the dialog that makes a task or a page
    wiki_tree.my       the pages as a tree that folds
    wiki_page.my       a page, read by a job of its own, in the editor
    edit_previews.my   the previews of editing, light and dark
    filter_bar.my      the filter's controls and chips
    search.my          the search's field and hits
    findings.my        the board check's findings in a panel
    shell.my           the window's frame: split panes for sidebar, content, pane
    previews.my        the #preview functions, on the fixture's tasks
    board_previews.my  wave 2's board's previews: filter bar, search, palette, drag, alert
tests/
  fixture.my         where the fixture is, and a copy of it to change
  fixtures/repo/     a small board: two epics, a dozen tasks, every case the check reports, five pages
  fixtures/check_expected.txt   what the check script prints for it
  store_test.my, check_test.my  the core on the fixture
  app_test.my        the whole app driven with ui.test
  edit_test.my       editing a task: each field its line, refusals, the source, conflicts
  nav_test.my        every way of leaving with unsaved changes, each answer; pages; new files
  components_test.my the fields and the editor alone
  edit_pictures_test.my  pictures of editing (native, GENBEYA_PICTURES=1)
  navigation_test.my the filter, the search, the palette, back and forward
  workflow_test.my   cards dragged, moved from their menu, several at once, undo
  watch_test.my      files changed on disk
  pictures_test.my   pictures of the main previews (native, GENBEYA_PICTURES=1)
  card_test.my       a card's padding as numbers, in both fonts
  e2e.my             the end-to-end tests' start (ui.launch on a copy of the fixture), files and waits
  automation_test.my the built program driven through lib/ui's automation server: board, drag, search, palette, files changed on disk, a monkey
  automation_edit_test.my  the same for editing: save, leaving with unsaved changes, a status refused, a conflict
```

**Which pictures use which font.** `tests/pictures/carried_*.png` (the window with a task open, light and dark; the cards in each state, light and dark; the task pane; the search) are drawn in Myla Mono, the font the tools carry and a window draws with; every other picture of `tests/pictures/` is drawn in the test font (`tests/burn/data/images/fonts/MylaTestSans.ttf`, a proportional face), which the layouts were first tuned with. `--picture` and `--edit-pictures` draw in the carried font, with `--test-font` in the test font. Sizes that hold text come from the font's metrics (MYLA-1420): a card is as tall as its lines (`card_size`: 92 points in the test font, 97 in Myla Mono), a column as wide as a title line of 28 characters (`column_width`), the search's, the findings' and the filter bar's rows the same way; `tests/card_test.my` asserts the card's padding in both.

The layers only look down: `core` knows no UI, `views` know `core` but not `app`, `app` puts them together. Every public function of `core` has `#test` cases beside it.

## Components

Two kinds (D394, MYLA-1479). **A view that runs no job is a function** of its data, its requests as `(T) -> Action` parameters and, where it has state of its own, a `view` declaration (D419, MYLA-1540) whose `state` fields lower to a slot (`local`, MYLA-1476): the filter bar, the findings, the search, the new-file dialog, the task's fields, the sidebar, a column, the board, the wiki's tree and the task pane's shell. The app keeps what they show (`sidebar.State`, `board.State`, `search.Results`, `new_file.Dialog`, …, plain structs with no `Msg`) and builds each request from a message of its own:

```myla fragment
filter_bar.bar_view(cx.bind(self.filter, Msg.Filter), self.offer)
findings.findings_view(self.checks, (k) => cx.send(Msg.Do(Do.Open(k))), cx.send(Msg.Do(Do.Findings)))
task_pane.pane_view(self.pane, cx.map(Msg.Editor), cx.send(Msg.Do(Do.Close)), cx.send(Msg.NewTask))
```

What a view alone keeps (a title's draft, the label typed, the hit picked in the search, the new file's form, whether the banner compares the two texts) is the state of a `view`: no field, no message, no arm. Four views have state (`fields_view`, keyed by the task's file; `search.hits_view`, keyed by its caller with the query; `new_file.dialog_view`; `editor.conflict_view`), and their changes are action blocks (`button("×") { ask(…) }`, `.on_tap { … }`); every other component is a plain `fun`, its actions passed in as values (`button("Hide", hide)`), since a trailing block that only names an action given (`{ hide }`) says nothing more. Tests and previews show a function view through `views/host.my` (`Still`, or `Asking`, which records what the view asked for), and read a view's state with `app.state` or start it with `app.set_state` (D423).

**A view that runs jobs stays a model** (`State`, `Msg`, `impl Model<Msg, ()> for State`): the editor (saving, the pause before the rendering follows) and the wiki's page (reading its file). Its parent keeps its state in a field and wraps its messages, a variant being a function (D319): `Editor(editor.Msg)`, `Page(wiki_page.Msg)`, with `cx.map(Msg.Editor)` as its context (D368); its requests are in `out` (`take_out`), D369 and D376.

What stays clumsy, honestly:

- **A request is still the app's message.** A function view's callback must make an `Action`, so each request is a variant of the app's `Msg` (`Pick(int, [str])`, `Search(str)`, `MakeFile(NewTask)`, …) or one it had (`Do.Open`): fewer variants than the wrappers and children's messages they replace, but not none. A view with several requests takes a struct of callbacks (`column.Asks`).
- **The app still writes what the views show** into the structs it keeps for them (`refresh()` after every message that changes the tasks or the filter): data computed once per change rather than in `body` on every keystroke.
- **State the app also sets** (a column's selection, the section, the tree's expansion, the dividers) stays the app's, through bindings.
- **A view's guard is repeated**: each of the fields' action blocks starts with `if editable { … }` (six of them), where the slot version had one helper (`when_editable`) around a built action.
- **Effects don't happen in the order they are written**: in an action block the state's assignments are one write and its `Action` statements fire after it, so in `save_title` the `editing = false` written first and the refusal `ask(…)` clears are two writes, the second after the first; an action that needs a value stands before the line that changes it (D421).

## Editing

A task's file and a wiki page are shown by one component, `views/editor.my`: rendered from Markdown (references and links navigate, one to a heading scrolls to it; a reference that names nothing is struck through, and says so under the pointer and when followed; an external link shows its address under the pointer, and says it can't be opened, there being no way to start a browser from std; a task box ticks and writes the file), as source in a text editor with line numbers, or both side by side in a `split`, the pane widened for it (ctrl+e switches; the rendering follows the source 300 ms after typing stops). ctrl+s saves through the store: written beside the file and renamed over it, refused when the file on disk isn't the text the edit was made to. A file changed on disk is seen by the app's look at the files (and by the store refusing a save), as a card the board moved is: reloaded when nothing is unsaved, else a banner asks whose text to keep (Reload theirs, Keep mine, Compare). The task's fields (`views/fields.my`) are controls: the status a menu of the workflow's states under `can_move` (an allowed move is written, a question asks in an alert, a refusal says why and writes nothing), the priority and the type menus, the labels chips with a remove mark and a field that offers the labels in use, the title edited in place (its field has the focus as it opens, `.focused`; Enter saves, Escape reverts). Each change is one line of the file changed through the core and saved like the source, and the pane shows the saved state, not the one asked for; while the source has unsaved changes the fields wait.

Unsaved changes show as a dot in the pane's header and in `App.dirty` (for the cards); every way of leaving (another card, Close, Escape, a link, the sidebar, the wiki's tree, a search's hit, the palette, back and forward) goes through the app's one door, `App.go` and `App.travel` (the guard, `src/app/editing.my`, in front of `App.pass` and `App.travel_now`), which asks in an alert: Save (then go, or stay when the save fails), Discard, Cancel. Save, Revert, the three ways of showing a file, New task (ctrl+n) and New page are commands of the one list (the palette, the shortcuts, the Commands menu); New task and New page open a dialog; the core gives the next free id and the front matter, the store writes the file and never over another.

Not done: undo across saves (the editor's own undo, ctrl+z, is all there is), renaming and deleting files, scrolling to a `#heading` (the rendering can't yet), a file of the repository opened in the editor.
