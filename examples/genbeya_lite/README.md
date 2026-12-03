# Genbeya Lite

A desktop client for a [Genbeya](https://github.com/genbeya/genbeya) task board and wiki, written in Myla with `lib/ui`: the example of the UI framework at the size of a real program ([docs/Project/Genbeya-lite.md](../../docs/Project/Genbeya-lite.md), tasks MYLA-1300 and MYLA-1301). It reads a repository that has a `.genbeya.yml`: Markdown task files with front matter in `tasks/` (a folder below it is an epic), a wiki in `docs/`.

What it does in this first version: the board's columns side by side (one per workflow state, each a list that builds only the cards it shows), the sidebar (board, wiki, the epics with their counts, filtering by epic), a task in the pane beside the board (its fields, the board check's findings in its file, its checklist, whose boxes tick and write the file, its body as plain text, its references as buttons), the wiki's pages as an indented tree and a page as plain text with its references, light and dark. The board check of `scripts/check_tasks.py` runs as a job and marks the cards it has something to say about.

Wave 2's board (MYLA-1308 to MYLA-1310): a filter bar (epic, labels, type, priority, text; its chips; the window's title says it), a search over the tasks and the wiki as a job that the next keystroke cancels, the command palette (`ctrl+k`) and shortcuts for everything from one list of commands (also the sidebar's Commands menu), back and forward (`alt+left`, `alt+right`), panes the user resizes (`split`), cards dragged between columns under the workflow's rules (a refusing column says why, done with open boxes asks), several at once, a card's menu, undo of the last move (`ctrl+z`), files changed on disk seen, the board check's findings in a panel (`ctrl+shift+f`). Not yet, marked `SEAM`: editing the text and Markdown rendered (MYLA-1307, MYLA-1306: lane A's), a tree that folds for the wiki.

## Running it

From this folder, with `build/myla` bootstrapped (`scripts/bootstrap.sh` at the repository's root):

```sh
../../build/myla run ../..                 # a window on this repository's own board
../../build/myla run tests/fixtures/repo   # on the small fixture board
../../build/myla run ../.. --headless      # no display: the app in a headless window, one line
../../build/myla run ../.. --check         # the board check, printed as scripts/check_tasks.py prints it
../../build/myla run ../.. --measure       # load, first frame, a wheel's notch, a card selected
../../build/myla run ../.. --bench=notch:20  # a frame by phase (body, rebuild, paint); also select, first, search
../../build/myla run ../.. --picture=out.png --scene=search:drag --size=1280x800   # also filter:…, palette:…, drag:refused, drag:ask
build/genbeya_lite tests/fixtures/repo --automation --font ../../tests/burn/data/images/fonts/MylaTestSans.ttf
                                           # served over the preview protocol on stdin/stdout: the end-to-end tests'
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
    links.my           [[references]] found outside code and classified
    wiki.my            pages, titles, the tree's order, what a reference resolves to
    workflow.my        can_move(settings, task, to) -> Verdict: the workflow's rules
    check.my           the rules of scripts/check_tasks.py, in its words
    store.my           the files on disk: find, read, save atomically, notice changes
    filter.my          what the board shows: epic, labels, type, priority, text
    search.my          a document matched against a query, ranked
  app/
    model.my           the app's model and messages; the components wired together
    doors.my           its doors: navigation (one `go`), commands, moves, files on disk
    jobs.my            loading in batches, the check, a save
    nav.my             where a reference leads
    history.my         the places the window has been: back and forward
    commands.my        everything the app can do, one list (palette, shortcuts, menu)
    moves.my           cards moved under the workflow's rules: the plan, the notice
    searching.my       the search as a keyed job, in batches
    watch.my           files changed on disk, looked at by a job
    headless.my        the app without a display: summary, pictures, measurements
    bench.my           a frame's time by phase, for a profiler
  views/             one component a file, each with its previews
    card.my            a card (a function: no state of its own)
    column.my          a column: a component (its cards, the selection)
    board.my           the columns side by side: a component of components
    sidebar.my         places, epics, the status line, the look
    task_pane.my       the task opened
    wiki_tree.my       the pages as a tree
    wiki_page.my       a page, read by a job of its own
    references.my      a text's references as buttons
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
  navigation_test.my the filter, the search, the palette, back and forward
  workflow_test.my   cards dragged, moved from their menu, several at once, undo
  watch_test.my      files changed on disk
  pictures_test.my   pictures of the main previews (native, GENBEYA_PICTURES=1)
```

The layers only look down: `core` knows no UI, `views` know `core` but not `app`, `app` puts them together. Every public function of `core` has `#test` cases beside it.

## Components

A view with state and messages of its own (a column, the board, the sidebar, the task pane, the wiki's tree and page) is a module with a `State`, a `Msg` and `impl Model<Msg, ()> for State`: `update` and `body` as any app's. Because it is a model, it runs alone: `ui.test(column_of(...), ())` tests it and `ui.preview(state, ())` previews it.

A parent keeps the child's state in a field and wraps its messages in a variant of its own, a variant being a function (D319):

```myla fragment
pub enum Msg {
    Sidebar(sidebar.Msg)
    Board(board.Msg)
}

// in the parent's update and body
Sidebar(m) => { return self.sidebar.update(m, cx.map(Msg.Sidebar)) }
self.board.body(cx.map(Msg.Board))

// a child in a list, by its place
Column(i, m) => { return self.columns[i].update(m, cx.map((c) => Msg.Column(i, c))) }
```

`cx.map(wrap)` (added to `lib/ui/app.my` for this, D368, proposed) gives the child a `Context<ChildMsg, D>` whose actions, bindings, senders and jobs post `wrap(child_msg)` to the parent's inbox. A child's jobs are the parent's jobs: `wiki_page.my` reads its file in a job, and the answer comes back as `Msg.Page(wiki_page.Msg.Read(...))` without the app knowing.

What stays clumsy, honestly:

- **A child's messages that are meant for the parent** (open this task, tick this box, follow this reference) are variants of the child's `Msg` that the child's `update` ignores and the parent matches after or instead of delegating: `Board(m) => { … match m { Column(_, Select(key)) => self.open_task(key) } }`. Nothing says which messages are requests and which the child handles; a child can't return "events" beside its jobs.
- **The parent sets what a child shows** (`column.cards`, `sidebar.epics`, `pane.task`) by writing the child's fields, and has to know when to do it again (`refresh()` after every message that changes the tasks or the filter). With no private fields (MYLA-433) the parent can also write the child's own state, and nothing stops it.
- **State that is really the view's** (a column's selection, the sidebar's section) lives in the model and travels through messages. A list keeps its scroll offset itself (by element), which shows how view-local state would feel; selection can't do that yet.
- **A child's context carries an unread channel**: `Context` holds the inbox as a field of type `Channel<Input<M>>`, so a `Context<ChildMsg, D>` needs one of its own, made each time `map` is called (an actor's allocation per child per frame). Posting goes through the parent's closure; the channel is never used. Context's fields should be private and the inbox a closure (MYLA-1320).
