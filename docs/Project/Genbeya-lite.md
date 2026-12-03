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
| `tests/` | Integration tests (the app on a fixture repository, through the driver) and end-to-end tests (the built program driven through `myla preview`'s protocol, or the automation server when there is one) | `myla test`; a burn suite |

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
