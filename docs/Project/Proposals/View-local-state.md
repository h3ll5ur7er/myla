# View-local state

The design round of step 3 of the GUI plan's order ([[Project/GUI-plan#where-the-plan-stands-2026-12-06]]): state that belongs to a view, with private fields (decisions 3 and 4 of [[Project/GUI-plan]], [[MYLA-433]], tier 3 of [[Project/GUI-plan/Syntax-with-grammar-change]]), now that Genbeya Lite shows what the message-based design costs. Written on 6 December 2026 at `b546d39f`; nothing here is decided. Part of [[Project/Proposals]].

[TOC]

## The problem

lib/ui is message-based (D354): one `Model<M, D>` with `update(var self, msg, cx) -> [Job]` and `body(self, cx) -> View`, every piece of state in the program's model, every change a message ([[Architecture/UI#the-app-loop]], [[Language/UI-library]]). Components are models nested by `cx.map` (D368). That was the owner's order of 2026-12-02: "message based first, state local to a view later".

The questions this page answers:

1. **State that belongs to a view.** A disclosure's open flag, a field's draft, which hit of a search is picked, whether a sheet is shown: the program never reads it, yet the model carries a field for it, the message enum a variant, `update` an arm, and a parent the plumbing.
2. **Private fields and methods of a `pub` type** ([[MYLA-433]], [[Project/Proposals/Private-fields-and-methods]]): which of the designs need them.
3. **Tier 3 of the grammar**: a `view` declaration with `state`.
4. **Gap L1**, type-erased storage ([[Project/GUI-plan/Gaps#l1-type-erased-storage]]), which state of a view's own was taken to need.

What makes it hard is the language: values, not references; no globals; no trait objects and no `Any`; closures capture by value and can't change what they capture (D93). The framework keeps state for an element across rebuilds already (focus, a caret, a scroll offset), but only state of types it knows; a program can't add a type.

## The evidence

Counted on 2026-12-06 at `b546d39f`.

### What lib/ui already keeps by element

The element tree (D353) numbers each element (`eid`); everything an element keeps is in maps keyed by that number, in six *worlds* lent to the matcher, the layout and the events each frame:

| World | Maps by element |
| --- | --- |
| `Interaction` ([[lib/ui/events.my#L27-L51]]) | `fields` (`FieldState`: a text field's text, caret, selection, scroll) |
| `ScrollWorld` ([[lib/ui/scroll.my#L62-L79]]) | `states` (`ScrollState`: offsets), `lists`, `picks`, `heights` (`RowHeights`) |
| `TextWorld` ([[lib/ui/textarea.my#L438-L480]]) | `areas` (`AreaState`: an editor's lines, caret, history), `docs`, `link_owner`, `placed`, `doubles`, `sels` (`RichSel`), `texts`, `can`, `cursors` |
| `PaneWorld` ([[lib/ui/containers.my#L358-L371]]) | `splits` (a divider's position), `grips`, `next_grips`, `trees`, `next_trees`, `expanded` (a tree's open keys) |
| `OverlayWorld` ([[lib/ui/overlay.my#L144-L172]]) | `open` (a menu's), `triggers`, `next_triggers` |
| `DragWorld` ([[lib/ui/dnd.my#L227-L252]]) | `sources`, `targets`, `next_sources`, `next_targets` |

28 maps; ten of them keep state across frames (`fields`, `states`, `picks`, `heights`, `areas`, `docs`, `sels`, `splits`, `expanded`, `open`), the rest are tables the layout writes again each frame. Each was added by hand: a field of a world, its constructor, lending it to the matcher or the engine and taking it back ([[lib/ui/app.my#L540-L595]]). It is a closed set of concrete types, which is why a program can't keep anything there.

Three mechanisms of lib/ui are what a design can build on:

- **The matcher calls closures.** `with_env((env) => view)` is a view made while matching, from what only the matcher knows (`made` in [[lib/ui/element.my#L193-L221]]). A view made from what an element keeps can be made the same way, after its element is known.
- **The runtime carries out requests.** A context menu's Copy is an action that posts an `EditCommand` to a channel of the runtime, which drains it after the event's actions (`run_edits`, [[lib/ui/app.my#L472-L490]], D387). Nothing of it goes through the model.
- **`body` isn't asked again for interaction.** The runtime rebuilds the views only when the model changed (`model_dirty`); a hover or a caret re-matches the last views ([[lib/ui/app.my#L540-L544]]).

And one finding: **nothing forgets an element's state.** Apart from `heights`, `open` and `sels` in particular cases, no map drops the entry of an element that is gone. An element number is never used again, so a gone element's state is never seen, but it stays in the map: a list's rows scrolled out come back as new elements (D360), so a text field in a row leaves a `FieldState` behind each time.

### Genbeya Lite

`examples/genbeya_lite/` (7,082 lines with its tests) has twelve components and the app's model. Each field of a component's `State` and of `App`, and each variant of a `Msg`, sorted by whom it serves:

- **own**: the view's alone; only the view writes it and nothing outside reads it (the parent only makes the first value);
- **shared**: the view's in nature (a selection, an expansion, a shown flag, a divider's position), but the program also sets or reads it (it selects the card of the task opened, expands the ancestors of a page, widens the pane for "Both");
- **requests**: variants the child doesn't handle and the parent matches around the delegation (D369); **wrappers**: variants that only carry a child's message;
- the rest is the program's data and jobs.

| File | Lines | Fields: own / shared / all | Variants: own / shared / requests / wrappers / all | Own state, in detail |
| --- | ---: | --- | --- | --- |
| `views/fields.my` | 273 | 6 / 0 / 11 | 6 / 0 / 0 / 0 / 13 | `editing_title`, `title_draft`, `label_draft`, the alert's `asking` and `question`, `refused`; `EditTitle`, `TitleDraft`, `CancelTitle`, `LabelDraft`, `Enter`, `Asking` |
| `views/editor.my` | 444 | 4 / 1 / 15 | 2 / 2 / 0 / 0 / 14 | `comparing` and `Compare`; the rendering's lag (`shown`, `rendered`, `edits`, `Paused`), driven by a job |
| `views/new_file.my` | 160 | 2 / 1 / 6 | 4 / 2 / 1 / 0 / 7 | the dialog's `form` (four values) and `error`; `Title`, `Type`, `Priority`, `Epic` |
| `views/search.my` | 157 | 2 / 0 / 5 | 3 / 0 / 2 / 0 / 5 | the hit picked, `selected`, and whether the user `chosen` it; `Pick`, `Next`, `Previous` |
| `views/column.my` | 192 | 0 / 2 / 7 | 0 / 1 / 3 / 0 / 4 | |
| `views/sidebar.my` | 139 | 0 / 2 / 8 | 0 / 2 / 2 / 0 / 4 | |
| `views/wiki_tree.my` | 118 | 0 / 2 / 4 | 0 / 1 / 1 / 0 / 2 | |
| `views/filter_bar.my` | 142 | 0 / 0 / 6 | 0 / 0 / 6 / 0 / 6 | (its `update` does nothing) |
| `views/findings.my` | 71 | 0 / 0 / 1 | 0 / 0 / 2 / 0 / 2 | (its `update` does nothing) |
| `views/task_pane.my`, `board.my`, `wiki_page.my` | 386 | 0 / 0 / 11 | 0 / 0 / 3 / 4 / 9 | |
| `app/model.my` (`App`) | 513 | 0 / 7 / 35 | 0 / 5 / 0 / 9 / 27 | shared: `palette`, `asking`, `leaving`, `checks_shown`, `sidebar_at`, `pane_at`, `pane_before` |
| **All** | | **14 / 15 / 109** | **15 / 13 / 20 / 13 / 93** | |

What the numbers say:

- **State of a view's own is a sixth of the plumbing**: 14 of 109 fields (13 %) and 15 of 93 variants (16 %), in four files; the arms of those 15 variants are 29 lines of `update`, and 143 lines of the four files mention that state (54 of `fields.my`'s 273, 35 of `editor.my`'s 444, 27 of `new_file.my`'s 160, 27 of `search.my`'s 157). Of it, 11 fields and 14 variants are changed by the user's actions only; 3 fields and 1 variant (the editor's rendering 300 ms after typing stops) are changed by a job.
- **Shared state is as large** (15 fields, 13 variants), and the app's seven are overlays' shown flags and dividers' positions that D372 and D375 make bindings. A home for a view's own state doesn't remove these; a way for the program to *set* a view's state does (`.focused(binding)` of [[MYLA-1365]] is the same need, for focus).
- **The component plumbing is the larger cost**: 20 requests and 13 wrappers. The parent writes into its children's state 35 times (`self.sidebar.epics = …`, `self.columns[i].cards = …`: `app/model.my` 21, `app/doors.my` 3, `app/editing.my` 2, `views/board.my` 7, `views/task_pane.my` 2); 25 of those writes are data the child only shows, which a function would take as parameters, 9 write the child's shared state (`sidebar.section` four times, `columns[i].selected` three times, `sidebar.dark`, `tree.expanded`), and one the editor's own bookkeeping (`pane.editor.theirs`, a reload's conflict). Two components (`filter_bar`, `findings`) have no state of their own at all: they are models only because components are.
- **Tests and previews read view state through the model**: `tests/edit_test.my` asserts on `pane.editor.shown` twice, `tests/navigation_test.my` reads `search.selected`, and `views/edit_previews.my` sets `pane.editor.comparing = true` to preview the comparison.
- **Speed is no argument.** The app's `body` takes 0.1 to 0.4 ms a frame ([[Project/Genbeya-lite]]); what a design saves is code and coupling, not time.

### The small examples

`examples/ui_todo.my`: the new item's `draft` (1 of 3 fields, `Draft` 1 of 6 variants, its reset in `Add`). `examples/ui_notes.my`: the delete alert's `asking` (1 of 8 fields, `Asking` 1 of 9 variants). `ui_counter`, `ui_settings`, `ui_timer` and `ui_converter` have none: their state is the program's.

### The tasks

- [[MYLA-1324]]: a component can't tell its parent something; D369's variants and D376's `out` list are the workarounds. It names a callback in the child's state as an option and rejects it because the state would hold functions (no `Eq`, no `#test` literal); a callback as a *parameter of a view function* has neither cost.
- [[MYLA-1365]]: focus from the model, the shared kind of state for focus.
- [[MYLA-1410]] (embedding a file's bytes) is L6's, not this round's; it was listed with L1 in the plan's gaps only.

## What the language allows

Two facts decide the designs:

1. **`body` runs before matching.** A view doesn't know its element while `body` builds it, so `body` can't look up "my state" by identity. Only the matcher can, as it does for `with_env`.
2. **A closed universal value erases any type and gives it back.** Closures erase one way only (L1: the next rebuild's typed `body` can't open the last one's erased state). But std.json's `Json` ([[lib/std/data/json.my#L24-L32]]) is one non-generic type that holds any value whose type has `ToJson` and `FromJson`, and a trait's function without `self` (D172) gets the value back typed inside a generic function: `T.from_json(j)`. Every scalar, `str`, list, `Option`, map with `str` keys and every `#derive(Json)` struct and enum has both. No language feature is missing.

The second fact as a program (tested by the wiki's blocks; the spike below is the full mechanism):

```myla
from std.data.json import Json, ToJson, FromJson

// What a view is made of, in miniature: the slot's first value and the
// view built from the stored value, both erased to std.json's `Json`.
struct Slot {
    first: Json,
    build: (Json) -> str,
}

// A slot of type `T`, read back typed; a value that doesn't decode (the
// slot's type changed under the same identity) is the first one.
fun slot<T: ToJson + FromJson>(first: T, build: (T) -> str) -> Slot {
    return Slot { first: first.to_json(), build: (j: Json) => {
        let v = match T.from_json(j) {
            Ok(x) => x
            Err(_) => first
        }
        return build(v)
    } }
}

#derive(Json, Eq)
struct Edit {
    editing: bool,
    draft: str,
}

#derive(Json, Eq)
enum Mode {
    Rendered
    Source
}

// The element tree's store: one map, any slot type, by element number.
fun show(store: [int: Json], eid: int, s: Slot) -> str {
    return (s.build)(store.get(eid).unwrap_or(s.first))
}

fun main() {
    let open = slot(false, (o) => if o { "open" } else { "closed" })
    let title = slot(Edit { editing: false, draft: "" }, (e) => if e.editing { f"editing '{e.draft}'" } else { "shown" })
    let mode = slot(Mode.Rendered, (m) => if m == Mode.Rendered { "rendered" } else { "source" })
    var store: [int: Json] = [:]
    print(f"{show(store, 1, open)}, {show(store, 2, title)}, {show(store, 3, mode)}")
    store[1] = true.to_json()
    store[2] = Edit { editing: true, draft: "New title" }.to_json()
    store[3] = Mode.Source.to_json()
    print(f"{show(store, 1, open)}, {show(store, 2, title)}, {show(store, 3, mode)}")
    // element 3 now holds a slot of another type: its first value
    print(show(store, 3, open))
}
// output:
// closed, shown, rendered
// open, editing 'New title', source
// closed
```

## The spikes

Three throwaway programs, not committed (this round changes nothing in `lib/`, `selfhost/` or `tools/`):

1. **A slot store in a miniature lib/ui** (340 lines): a non-generic `View` with a `Local(name, Json, (Json, (Json) -> Action) -> View)` node, actions as async closures, identity by position and kind as D353, a matcher that expands `Local` from a `[int: Json]` store by element, writes posted to a non-generic `task.Channel<(int, Json)>` that the runtime drains after the actions (as `run_edits` does), the store pruned to the elements the last match made. Five slots of four types (`bool`, a `#derive(Json)` struct, a `#derive(Json)` enum, `[str]`) in one store; the app's model has no field for any of them; a disclosure stays open while its parent rebuilds; the title is edited in place and only the result reaches the model. **Ran with the same output under `myla interp`, natively on x86-64, on aarch64 (built with `--target aarch64-linux`, run under qemu) and on wasm32-wasi (under `tools/wasm/run.mjs`).** Its core:

   ```myla fragment
   fun local<T: ToJson + FromJson>(name: str, initial: T, build: (Binding<T>) -> View) -> View {
       let first = initial.to_json()
       return View.Local(name, first, (j: Json, write: (Json) -> Action) => {
           let v = match T.from_json(j) {
               Ok(x) => x
               Err(_) => initial
           }
           return build(Binding { value: v, set: (x: T) => write(x.to_json()) })
       })
   }

   // in the matcher, once the element `eid` is known
   Local(_, first, make) => {
       let j = self.store.get(eid).unwrap_or(first)
       let ch = self.writes
       let me = eid
       let inner = make(j, (x: Json) => Action { fire: async () => {
           let r = await ch.send((me, x))
       } })
       let k = self.resolve(inner, if olds.len() > 0 { olds[0] } else { no_element() })
       return Element { eid: eid, tag: tag, kids: [k] }
   }
   ```

2. **Option A on today's lib/ui** (the tested block under [[#a-messages-with-library-help]]): a generic `Slots<T>` in the model and one message variant per slot type. Checks and runs interpreted and natively with `--stdlib lib`. It found that a model holding a map can't `#derive(Eq)` (maps aren't `Eq`), which `ui_todo`'s model does.
3. **What the erasure costs** (natively, three runs, medians): decoding 1,000 `bool`s from `Json` takes 7.5 µs; reading 1,000 structs of a `bool` and a `str` back typed from a `[int: Json]` store 144–146 µs, against 13 µs from a typed map; encoding 1,000 of them 37.5–37.9 µs. A window holds a dozen slots, not a thousand: a few microseconds a frame, against `body`'s 100 to 400.

What failed on the way: `Json` isn't `Eq` (a store can't tell an unchanged write, which it doesn't need), and a channel's `try_recv` is async and gives a `Result`, so the runtime drains it in an async function, as `run_edits` does.

## The options

Each option is shown with the same two views: the task's title edited in place, from Genbeya Lite's `views/fields.my` ([[examples/genbeya_lite/src/views/fields.my#L127-L142]], [[examples/genbeya_lite/src/views/fields.my#L203-L215]]), and a disclosure. Today they are written so:

```myla fragment
pub struct State {
    task: Task,
    // …
    editing_title: bool,
    title_draft: str,
    details_open: bool,       // a disclosure would need one more
}

pub enum Msg {
    // …
    EditTitle
    TitleDraft(str)
    SaveTitle
    CancelTitle
    Details(bool)
}

// in update
EditTitle => {
    self.editing_title = true
    self.title_draft = self.task.title
}
TitleDraft(s) => { self.title_draft = s }
SaveTitle => {
    self.editing_title = false
    let t = self.title_draft.trim()
    if t.len() == 0 {
        self.refused = "a task needs a title"
    } else {
        self.ask(with_field(self.task.text, "title", t))
    }
}
CancelTitle => { self.editing_title = false }
Details(on) => { self.details_open = on }

// in body
fun title(self, cx: Context<Msg, ()>) -> View {
    if self.editing_title {
        return text_field("Title", cx.bind(self.title_draft, Msg.TitleDraft))
            .font(.Title)
            .shortcut("escape", cx.send(.CancelTitle))
    }
    let t = self.task.title
    return text(if t.len() > 0 { t } else { "(no title)" })
        .font(.Title)
        .on_tap(cx.send(.EditTitle))
}

fun details(self, cx: Context<Msg, ()>) -> View {
    let open = cx.bind(self.details_open, Msg.Details)
    return vstack(alignment: .Leading) {
        button(if open.value { "v Details" } else { "> Details" }, open.set(!open.value))
        if open.value {
            text("the details")
        }
    }
}
```

### A: messages, with library help

Stay message-based; add to lib/ui what makes a view's own state cheaper to carry. Two pieces:

- **Slots in the model**: `Slots<T>`, a map from a key the view names to a `T`, with one message (`SlotSet<T>`) for every slot of that type and `slots.bind(key, initial, cx.map(Msg.Flags))` giving a `Binding<T>`.
- **Components as functions where they have no state**: a function of parameters and `(T) -> Action` callbacks, as `card` already is; `filter_bar` and `findings` could be written so today.

```myla
import ui
from ui.overlay import then
from ui.view import Action
from ui import by, Model, Context, Job, View, Binding, vstack, text, button, text_field

// A view's slots of type `T`, by key (`"details"`, `"row/12"`); not Eq:
// a map isn't (D163), so a model holding it can't derive Eq.
pub struct Slots<T> {
    by: [str: T],
}

pub fun slots<T>() -> Slots<T> {
    let m: [str: T] = [:]
    return Slots { by: m }
}

// The one message every slot of a type shares.
#derive(Eq)
pub struct SlotSet<T> {
    key: str,
    value: T,
}

impl<T> Slots<T> {
    fun get(self, key: str, initial: T) -> T {
        return self.by.get(key).unwrap_or(initial)
    }

    fun apply(var self, m: SlotSet<T>) {
        self.by[m.key] = m.value
    }

    // The slot `key` as a binding, its writes posted through `cx`.
    fun bind<D>(self, key: str, initial: T, cx: Context<SlotSet<T>, D>) -> Binding<T> {
        return cx.bind(self.get(key, initial), (v: T) => SlotSet { key: key, value: v })
    }
}

fun disclosure(title: str, open: Binding<bool>, content: View) -> View {
    return vstack {
        button(if open.value { "v " + title } else { "> " + title }, open.set(!open.value))
        if open.value {
            content
        }
    }
}

fun title_editor(title: str, editing: Binding<bool>, draft: Binding<str>, save: (str) -> Action) -> View {
    if editing.value {
        return vstack {
            text_field("Title", draft)
            button("Save", then(editing.set(false), save(draft.value)))
        }
    }
    return button(title, then(draft.set(title), editing.set(true)))
}

enum Msg {
    Flags(SlotSet<bool>)
    Texts(SlotSet<str>)
    SaveTitle(str)
}

struct Page {
    title: str,
    flags: Slots<bool>,
    texts: Slots<str>,
}

impl Model<Msg, ()> for Page {
    fun update(var self, msg: Msg, cx: Context<Msg, ()>) -> [Job] {
        match msg {
            Flags(m) => { self.flags.apply(m) }
            Texts(m) => { self.texts.apply(m) }
            SaveTitle(t) => { self.title = t }
        }
        return []
    }

    fun body(self, cx: Context<Msg, ()>) -> View {
        let fl = cx.map(Msg.Flags)
        let tx = cx.map(Msg.Texts)
        return vstack {
            title_editor(self.title, self.flags.bind("title.editing", false, fl), self.texts.bind("title.draft", "", tx), (t) => cx.send(.SaveTitle(t)))
            disclosure("Details", self.flags.bind("details", false, fl), text("the details"))
            disclosure("More", self.flags.bind("more", false, fl), text("more"))
        }
    }
}

#main
async fun main() {
    var app = ui.test(Page { title: "Old title", flags: slots(), texts: slots() }, ())
    await app.press(by.label("> Details"))
    print(app.exists(by.text("the details")))
    await app.press(by.label("Old title"))
    await app.type_into(by.role(ui.Role.TextField), " plus")
    await app.press(by.label("Save"))
    print(app.model().title)
    print(app.model().flags.by.len())
}
// output:
// true
// Old title plus
// 2
```

- **Language and compiler**: nothing.
- **lib/ui**: `Slots`, `SlotSet` and their methods (about 40 lines); guidance for function components in [[Architecture/UI#components]] and the tutorial.
- **Identity by key**: none. The keys are strings the program makes (`"row/12/open"`); a slot outlives the view it served (a row removed keeps its entry until the program removes it), and two views that pick one key share a slot.
- **D378**: unaffected; slots are model state, turned into views by `body`.
- **`#preview`, `ui.test`, the semantic tree**: unchanged; a test reads slots through `app.model()`.
- **What breaks**: nothing. A model that holds `Slots` loses `#derive(Eq)`.
- **Costs**: every slot still lives in the model and every write still goes through `update` and `body`; each component with slots keeps one field and one wrapper variant per slot type; keys are named by hand.
- **What it saves in Genbeya Lite**: per component, the own variants of one type become one: `fields.my`'s six become two (`Flags`, `Texts`), `new_file.my`'s four one, `search.my`'s three stay (they are steps, not sets). About half the own variants and arms, none of the fields' coupling, none of the shared state. Function components remove `filter_bar`'s and `findings`'s `Msg` and their two wrappers in `App` today.

### B: slots owned by the element tree

The view declares a slot; the element tree keeps its value by element, as it keeps a scroll offset; the view gets it back typed with a binding that writes it. Two places for the declaration were weighed:

- **B1, read in `body` by name**: `cx.state(key, initial)` returning a `Binding<T>`, the context carrying a snapshot of a store keyed by strings. It works with `body` as it is, but has no identity: a row needs its key by hand, a slot never dies with its view, every write must run `body` again, and a component's keys need a prefix (`cx.map` can't make one from a closure). It is A's `Slots` moved into the runtime.
- **B2, a node the matcher expands** (recommended): `local(name, initial) { (b: Binding<T>) => view }` is a view of its own kind, matched like any other (D353), and expanded by the matcher once its element is known, as `with_env` is. This is what the spike built.

```myla fragment
#derive(Json, Eq)
struct TitleEdit {
    editing: bool,
    draft: str,
}

// The title, edited in place: whether it is edited and the draft are the
// view's own; its owner hears only the title to save.
pub fun title_view(title: str, save: (str) -> Action) -> View {
    let shown = TitleEdit { editing: false, draft: "" }
    return local("title", shown) { (e) =>
        if e.value.editing {
            text_field("Title", e.map<str>((x) => x.draft, (d, x) => TitleEdit { editing: true, draft: d }))
                .font(.Title)
                .shortcut("escape", e.set(shown))
                .shortcut("enter", then(e.set(shown), save(e.value.draft)))
        } else {
            text(if title.len() > 0 { title } else { "(no title)" })
                .font(.Title)
                .on_tap(e.set(TitleEdit { editing: true, draft: title }))
        }
    }
}

pub fun disclosure(title: str, content: View) -> View {
    return local("open", false) { (open) =>
        vstack(alignment: .Leading) {
            button(if open.value { "v " + title } else { "> " + title }, open.set(!open.value))
            if open.value {
                content
            }
        }
    }
}

// fields.my keeps `SaveTitle(str)`, which checks and writes the title;
// `editing_title`, `title_draft`, `EditTitle`, `TitleDraft` and
// `CancelTitle` go
title_view(t.title, (s) => cx.send(.SaveTitle(s)))
```

One detail the real file adds: `fields.my` has one Enter shortcut for the title and the label field, dispatched by `editing_title` (a shortcut is the window's, the deepest winning), until a field has an action on Enter ([[MYLA-1220]]); with slots that dispatch can't read the title's state from outside, so the title view takes its own Enter as above, and [[MYLA-1220]] becomes a prerequisite of moving the label's draft.

**Storage, without trait objects.** The encodings weighed:

| Encoding | What it is | Verdict |
| --- | --- | --- |
| std.json's `Json` | The store is `[int: Json]`; `local` needs `T: ToJson + FromJson`; a value that doesn't decode is the initial one | Recommended: works on every target today (spike 1), costs microseconds (spike 3), covers `#derive(Json)` types; no functions, no tuples in a slot |
| Typed lanes | A store of `bools`, `ints`, `floats`, `strs`, … and a trait with `load`/`save` functions without `self` (D172) for each type | Works, but repeats std.json's traits for every program type, without a derive |
| The program's enum of slot types | `Model<M, D, L>`, the store `[int: L]` | Every component names the program's enum: no reusable component, no library view with a slot |
| `Any` | A built-in holding a value and its type's identity, `a.get<T>()` | A type through the checker, the interpreter and every back end's ownership routines (L1's estimate); buys nothing `Json` doesn't for small UI state |
| A cell primitive | L1's recommendation: `Cell<T>` handles over runtime storage | Primitives in every runtime, a second kind of shared state beside actors (D93 chose against it), and the typed recovery is still the caller's word; not needed |
| Closures alone | | Impossible (L1) |

**What lib/ui changes** (no compiler change, no primitive):

- `Kind.Local(name, Json, (Json, (Json) -> Action) -> View)` in `ui/view.my`, its tag `local:<name>`, and `local<T: ToJson + FromJson>` in the facade; `lib/ui` imports std.json.
- The matcher reads the slot of the element (`Interaction.slots: [int: Json]`, lent like the other worlds), calls the closure and resolves its one child; the layout passes proposals and sizes through, like a frame without constraints; the semantic tree has no node for it, like a group.
- A write is a request the runtime carries out: the binding's action posts `(eid, value)` to a channel of the runtime, drained after an event's actions beside `run_edits`; it marks the look dirty, not the model, so `body` isn't asked again (the matcher re-expands the last views).
- The stores forget gone elements: after each match, every map keyed by element (the slots and the ten worlds' maps above) keeps only the elements the match made. This is worth doing first on its own.

**Identity by key.** A slot is its element's: positional among unkeyed siblings, by key among keyed ones (D353), gone when its element is. Two consequences: a program resets a view's own state by giving it another key (`title_view(…).key(task.path)`, a new task's title starts unedited, as SwiftUI's `.id()`); and a slot in a list's row lives while the row is built, so a row scrolled past the margin forgets it, as it forgets its focus (D360). State that must survive scrolling is the program's.

**D378.** The rule holds unchanged: the matcher turns the slot into views before it writes their fingerprints, as it does a control's look; nothing per element enters a size. `tests/ui/memo_test.my` gains a scene with slots.

**`#preview`.** A preview starts every slot at its initial value; a preview session keeps them while it runs. A preview of another state passes it as the initial value, so a view whose state a preview needs takes its initial value as a parameter (`views/edit_previews.my`'s comparison would).

**`ui.test`.** The driver drives slots through events like any control; tests read their effect through the semantic tree. `app.local<T>(q, name)` reads a slot of the element `q` finds, for the tests that read view state through the model today (three asserts in Genbeya Lite).

**What breaks**: nothing; it is new API. A slot's type must derive `Json`.

**Costs**: a second home for state, with a rule to teach: what the program, a job or another view reads or sets is the model's; what only the view's own actions change is a slot. Slots are written by actions only: a job's answer is a message to the model (the editor's rendering lag stays model state). The `Json` bound on slot types. Rows forget slots when scrolled out.

**What it saves in Genbeya Lite**: the 11 own fields and 14 own variants that actions change, their 24 lines of arms, their initial values, and the preview's and tests' reach into them. And it enables the larger saving: with its own state in slots, a component without jobs is a function of parameters, callbacks and slots. `fields`, `new_file`, `search`, `column`, `board`, `sidebar`, `filter_bar`, `findings`, `task_pane`'s shell and `wiki_tree` would become functions; most of the 20 requests become callbacks, the app's wrappers for them go, and the 25 writes of data (21 of them in `app/model.my`, most in `refresh()`) become arguments in `body`. `editor` and `wiki_page` have jobs (saving, reading the disk) and stay models (D368). Their shared state (the selection of the card opened, the expanded ancestors of a page) stays the program's, through bindings.

### C: a `view` declaration (tier 3)

The grammar's third tier, as [[Project/GUI-plan/Syntax-with-grammar-change]] sketched it: a declaration whose `state` fields the framework keeps by identity, compiled down to B2's `local`.

```myla fragment
view title_view(title: str, save: (str) -> Action) {
    state editing = false
    state draft = ""

    body {
        if editing {
            text_field("Title", $draft)
                .font(.Title)
                .shortcut("escape") { editing = false }
                .shortcut("enter") {
                    editing = false
                    save(draft)
                }
        } else {
            text(if title.len() > 0 { title } else { "(no title)" })
                .font(.Title)
                .on_tap {
                    draft = title
                    editing = true
                }
        }
    }
}

view disclosure(title: str, content: View) {
    state open = false

    body {
        vstack(alignment: .Leading) {
            button(if open { "v " + title } else { "> " + title }) { open = !open }
            if open {
                content
            }
        }
    }
}
```

What `view disclosure` would lower to, which is B2:

```myla fragment
#derive(Json)
struct disclosure$State {
    open: bool,
}

fun disclosure(title: str, content: View) -> View {
    return local("disclosure", disclosure$State { open: false }) { (s$) =>
        vstack(alignment: .Leading) {
            button(if s$.value.open { "v " + title } else { "> " + title },
                   s$.set(disclosure$State { open: !s$.value.open }))
            if s$.value.open {
                content
            }
        }
    }
}
```

- **Language and compiler**: two soft keywords, `view` and `state` (hard ones would break 156 uses of `view` and 286 of `state` as names in `lib/`, `selfhost/`, `tools/`, `examples/` and `tests/`); `$name` for a state field's binding; the parser (`selfhost/parser.my`: a declaration, `state` fields, `body`), the AST (`selfhost/ast.my`, `selfhost/astcache.my`, so `selfhost/embedded_std.my` changes), and a lowering before the checker: the state struct with its derive, the function, every read of a state field as `s$.value.f`. The hard part is the **action block**: closures can't change what they capture (D93), so the checker must turn `{ draft = title; editing = true }` into one write of a new state value, and decide what a statement of type `Action` in such a block means (`save(draft)`: fired after the writes). The language server (hover, rename and completion of state fields: `tools/lsp/`), the grammar (`grammar/myla.ebnf`, [[Language/Grammar]], `editor/tree-sitter-myla/`), the reference pages and the skill. A `Stage:` commit (D207) only if lib/ui or std uses it, which they wouldn't at first.
- **lib/ui**: none beyond B2.
- **Identity, D378, `#preview`, `ui.test`, the semantic tree**: as B2, which it lowers to. A `view` could later skip rebuilding when its parameters are equal; not now, as views carry closures and aren't comparable (D378's reason).
- **What breaks**: nothing with soft keywords. Two ways to write a view (a function or a `view`).
- **Costs**: the largest of the three, in the compiler and every tool, for what B2 already does; decision 5 of the plan put tiers 2 and 3 after the framework has been used without them.
- **Compared from source** ([[Project/Proposals/View-declaration-compared]], 2026-12-08): four real views of Genbeya Lite and `ui_notes` as they are with slots and as they would be written as `view`s, with the rules this sketch leaves undefined and the questions they raise.
- **What it saves over B2**: the `local("…", initial) { (s) => … }` line, the state struct, `s.value.` on each read and the new value spelled out on each write. In the title view the two are the same length (B2's 15 lines and its 5-line struct, C's 22): C reads better, it isn't shorter. Measurable only once Genbeya Lite uses B2.

### The options side by side

| | A: messages and library help | B2: slots by element | C: a `view` declaration |
| --- | --- | --- | --- |
| Language change | none | none | two soft keywords, a declaration, `$`, action blocks |
| lib/ui change | `Slots`, guidance | `Kind.Local`, a store, a request channel, pruning | as B2 |
| Where a view's own state lives | the model | the element tree | the element tree |
| Dies with its view | no (keys by hand) | yes | yes |
| A write runs `update` and `body` | yes | no | no |
| Reset | by hand | another key | another key |
| A component without jobs can be a function | only without state | yes | yes |
| Saved in Genbeya Lite | about half the own variants | the own state that actions change (11 fields, 14 variants), and as functions most components' requests, wrappers and `refresh()` writes | B2's; no fewer lines in the title view, but no state struct or `.value` |
| Can ship first | yes | yes, after pruning | no: after B2 |

## Private fields

**None of the options needs them for a view's state.** In B2 and C a slot isn't reachable by the program at all: the store is the runtime's, the binding the only way in, so a view's own state is private by construction, and in a way `priv` couldn't give inside one program (below). A benefits slightly (a `Slots`'s map would be `priv`).

**They are needed for the framework itself.** lib/ui marks fields *internal* in comments ([[Architecture/UI]]): `View`'s, `Context`'s `inbox`, `waker` and `relay` ([[MYLA-1320]]), `Runtime`, the worlds, the specs. B2 adds one more (`Kind.Local`'s closure and the store), and components that stay models (`editor`, `wiki_page`) still have state a parent can write.

**The proposal stands, with one amendment.** [[Project/Proposals/Private-fields-and-methods]] recommends D: a `priv` marker, private to the *package* (std, a `--package`, the program's own modules). lib/ui is none of these: it is a second library root beside std (D350). As written, the rule doesn't say what `ui`'s package is. The amendment: **each library root is a package** (std, ui), as the loader knows the root a module came from. With it, `priv` on lib/ui's internals protects them from every program.

What D doesn't give, and the evidence shows: a component's fields protected from its parent *within* one program (Genbeya Lite's 35 writes into children's state, ten of them into state the child keeps or shares, are all in one package). The proposal's open question 4 (a file scope for a program's own modules) would; B2 takes most of that state out of the models instead, which makes the question smaller. Recommended: decide question 4 after B2.

**It can be built independently and first.** Nothing in B2 waits for it, and nothing in it waits for B2. The compiler's work, by file, as the proposal's staged plan has it:

- `selfhost/parser.my`: `struct_decl` reads `priv` before a field, the impl's method loop before `fun` (or `async`); `selfhost/tokens.my`: `priv` as a soft keyword; `grammar/myla.ebnf` (`@soft "priv"`), [[Language/Grammar]], `editor/tree-sitter-myla/` regenerated.
- `selfhost/ast.my`: a flag on `ast.Field` (methods have `FunData.is_pub` already); `selfhost/astcache.my`'s writer and reader (so `selfhost/embedded_std.my` changes at the next bootstrap).
- `selfhost/checker.my`: the rule beside `check_isolation`, called from `infer_field`, `check_lvalue`'s field branch, `infer_struct_lit`, `check_struct_pattern` and `infer_method_call`; the package of a qualified name (and of a library root, the amendment, which needs `selfhost/loader.my` to say which root a module came from); the messages, with a help naming a method of the same name where D178's getter exists.
- `selfhost/harness.my`: `repr_fn` keeps printing every field.
- `tools/lsp/` (`features.my`'s completion, hover in `types.my`), `tools/doc/doc.my` (private members left out of the reference).
- Tests: the `examples/errors/type_priv_*.my` files with pinned `.stderr`, `tests/burn/test_priv_members.py`, a harness case, a language-server scenario. Docs: [[Language/Modules#visibility]], [[Language/Methods-and-traits]], the skill's references.

About a lane for the compiler's side; then marking lib/ui (no seed needed: the seed doesn't compile `ui`) and std's modules as the proposal's stages 2 to 4.

## Recommendation

**B2: slots owned by the element tree, as a lib/ui feature with no language change; private fields beside it, independently; tier 3 later or never, decided from B2's use.**

The reasons:

- The constraint that made view-local state look like it needed a language feature (L1) doesn't hold: std.json's `Json` with `ToJson`/`FromJson` and D172's functions without `self` erase a slot's type and give it back typed, today, on every target (spike 1). Decision 4's cell primitive isn't needed, nor `Any`, nor trait objects.
- It builds on what lib/ui already does three times: state kept by element (the ten worlds), views made by the matcher (`with_env`), requests carried out by the runtime (`run_edits`). It adds one map instead of a new kind of map per widget.
- It answers the costs Genbeya Lite measured where they are. The own state goes to slots. The larger cost, the component plumbing, goes because a component without jobs no longer needs to be a model once its own state has a home: it becomes a function of parameters, `(T) -> Action` callbacks and slots, which answers [[MYLA-1324]] for those components without an event mechanism. Components with jobs stay models (D368), and D369 and D376 stay for them.
- A writes everything through the model still and saves about half the variants; C costs the most and over B2 saves notation, not lines; neither should be built before B2 has been used.

**Shared state stays the program's**, through bindings, as D372 and D375 already do for overlays, dividers and trees. The rule to write down: a view's state goes through a binding when the program must set it, and is kept by the view otherwise; a program resets a view's own state by changing its key. [[MYLA-1365]]'s `.focused(binding)` is the same rule for focus.

### Staged build order

1. **The element tree forgets gone elements** ([[MYLA-1473]]): prune every map keyed by element after a match. Ships alone; fixes the growth found above.
2. **Private fields, the compiler's side** ([[MYLA-1480]]), after the owner decides [[MYLA-433]] with the amendment; independent of everything else here. Then lib/ui's internals marked ([[MYLA-1481]]).
3. **`local` slots in lib/ui** ([[MYLA-1474]]), after 1: the node, the store, the requests, the layout's and the semantic tree's pass-through, the memo scene, tests on both runners; the driver's `local` and the preview ([[MYLA-1475]]).
4. **The rule for shared state** ([[MYLA-1478]]): `.focused(b)` ([[MYLA-1365]]), the bound-or-own rule and reset by key in the guide, with an example.
5. **Genbeya Lite's own state in slots** ([[MYLA-1476]]) and the small examples' ([[MYLA-1477]]), with the counts of this page before and after.
6. **Genbeya Lite's job-less components as functions** ([[MYLA-1479]]): the requests, wrappers and `refresh()` writes counted before and after; [[MYLA-1324]] closed for them.
7. **Tier 3 decided again** ([[MYLA-1482]]) from what 5 and 6 leave.

### Risks

- **Two homes for state.** A program may put state in a slot that the program later needs to read; moving it to the model is a refactor. The rule above and the examples are the mitigation.
- **Rows forget slots when scrolled out** (D360's laziness). A program that keeps a draft in a row's slot loses it on scrolling. Documented, and the reason the rule says "only the view's own actions".
- **The `Json` bound** keeps functions, tuples and maps with other keys out of slots, and costs a conversion per slot and frame (microseconds). A typed store generated by a derive could replace it later without changing `local`'s signature beyond its bound.
- **Identity mistakes become state mistakes.** Unkeyed siblings that change order swap their slots, as they swap focus today; slots make it visible more often. Keys, as for focus.
- **Tests reach less.** State in slots isn't in `app.model()`; tests read the tree or use `app.local`.

## Proposed decisions

Proposed, not decided: rows for [[Project/Decisions]] once the owner accepts them.

| # | Decision | Rationale |
| --- | --- | --- |
| D390 | A view's own state is a slot owned by its element: `local(name, initial) { (b: Binding<T>) => view }`, kept by element as D353 keeps focus, its value erased as std.json's `Json` and read back typed (`T: ToJson + FromJson`), a value that doesn't decode being the initial one | No language feature is missing: `Json` and D172's functions without `self` erase and recover any `#derive(Json)` type on every target, at microseconds a frame (this page's spikes), so decision 4's cell primitive isn't needed |
| D391 | A slot's write is a request the runtime carries out, as D387's editing commands are: posted with the element's number to a channel drained after the event's actions, it re-matches the last views without asking `update` or `body` | Closures can't change what they capture (D93) and the matcher has no model type; the runtime already drains such a channel for editing commands |
| D392 | After each match, every map the framework keeps by element (slots included) keeps only the elements that match made | Nothing forgets a gone element's state today (element numbers aren't reused, so it is never seen, but it stays); slots in rows would make that grow with scrolling |
| D393 | A view's state goes through a binding where the program must set it, and is kept by the view otherwise; a program resets a view's own state by changing the view's key | D375's rule for splits and trees generalized, so overlays, selections and focus ([[MYLA-1365]]) follow one rule; a key already decides an element's identity (D353) |
| D394 | A component without jobs is a function of its data, its requests as `(T) -> Action` parameters and its own state as slots; a component with jobs stays a model (D368), and D369 and D376 apply to it alone | Genbeya Lite's larger cost is the plumbing of components that are models only because their own state needed a home: 20 requests, 13 wrappers, 25 writes of data into children |
| D395 | Private fields are built first and independently, as option D of [[Project/Proposals/Private-fields-and-methods]] with one amendment: each library root (std, ui) is a package | No design of a view's state needs them, but lib/ui's internals do (D350 put ui outside std, which the proposal's packages didn't cover) |
| D396 | Gap L1 is closed for the GUI without `Any`, a cell primitive or trait objects; trait objects are decided on their own merits | The `Json` erasure covers small UI state; each of the others costs the checker, the interpreter and every back end, for a GUI that doesn't need it |
| D397 | Tier 3 (a `view` declaration) isn't built now; it is decided again from Genbeya Lite's code once it uses slots, and would lower to `local` with `view` and `state` as soft keywords | Over slots it saves the state struct and `.value`, not lines (the title view is 20 lines with slots, 22 as a `view`), at the largest cost of the options; decision 5 already put it after use |
| D398 | `ui.test` reads a slot as `app.local<T>(q, name)`; a preview starts slots at their initial values, so a view whose state a preview shows takes that value as a parameter | Tests and previews reach view state through the model today (three asserts, one preview in Genbeya Lite); slots take it out of the model |

## Tasks

Filed in `backlog` for the recommended path; none is started:

| Task | What | After |
| --- | --- | --- |
| [[MYLA-1473]] | ui: the element tree forgets the state of gone elements (D392) | |
| [[MYLA-1474]] | ui: `local` slots kept by element (D390, D391) | [[MYLA-1473]] |
| [[MYLA-1475]] | ui: slots in the test driver and in previews (D398) | [[MYLA-1474]] |
| [[MYLA-1476]] | Genbeya Lite: a view's own state in slots, counted before and after | [[MYLA-1474]], [[MYLA-1475]] |
| [[MYLA-1477]] | The small examples and the tutorial: a draft and an alert's flag in slots | [[MYLA-1474]] |
| [[MYLA-1478]] | ui: one rule for state the program may set: `.focused(b)`, bound or kept, reset by key (D393) | [[MYLA-1474]] |
| [[MYLA-1479]] | Genbeya Lite: components without jobs as functions (D394) | [[MYLA-1476]] |
| [[MYLA-1480]] | Private fields and methods: the compiler's side (D395) | the owner's decision on [[MYLA-433]] |
| [[MYLA-1481]] | ui: lib/ui's internal fields and methods `priv` | [[MYLA-1480]] |
| [[MYLA-1482]] | Tier 3 decided again from Genbeya Lite's slots (D397) | [[MYLA-1476]], [[MYLA-1479]] |

Filed with them, an idea of the same day for the website ([[MYLA-1483]]): the compiler running in wasm so that a page can compile and run GUI samples live.

## Open questions for the owner

1. B2 (recommended), or A only, or C directly?
2. The name: `local(name, initial)`, or `slot`, `own`, `keep`? (`state` is a name in 286 places.)
3. The `Json` bound, or a typed store generated by a derive of lib/ui's own (no dependency on std.json, a bound named for the purpose)?
4. Private fields: D with the amendment (library roots are packages), and question 4 of that proposal (a file scope inside a program) after B2?
5. Should a job be able to write a slot (a `Sender` to an element), or does state that a job changes always belong to the model, as recommended?

## What happened when it was used

Genbeya Lite on 2026-12-07 ([[MYLA-1476]], [[MYLA-1479]], counts on [[Project/Genbeya-lite#slots-and-components-as-functions-2026-12-07]]). The facts that bear on D397 (a `view` declaration):

- **Slots in use**: 4 in Genbeya Lite (the fields, the banner, the new file's form, the search's hit), 2 in the small examples. Three of the six hold a struct written for the purpose (`Own`, six fields; `NewTask`, made `Json`); the others a `bool` or a `str`.
- **The state struct** was written once (`Own`); `NewTask` existed. **`.value`** appears 11 times in the four Genbeya Lite files. **A write spelt out** as `var n = x; n.f = v; return n` 11 times, in `b.map` back-functions and in actions; `fresh(o)` and `said(o, why)` exist only to copy the struct with one field changed. This is what C's `state draft = ""` and `draft = d` would remove; `fields.my` grew 27 lines with slots, about what C would save.
- **What C wouldn't fix**: writes that don't compose within one event (each starts from the value the view was built with); an edit worked out where an action is built, every rebuild, unless deferred (`lazily`); the parent's requests still variants of its `Msg`. C's action blocks (`{ editing = false; save(draft) }`) would make the first visible as sequential code that isn't.
- **What read badly**: `local("fields", own_of()) { (o) => f.controls(o) }` then passing `o` to three helpers; the binding's type in every helper's signature; `.key(t.path)` as the way to reset is clear. **What read well**: no field, no variant, no arm; the Enter dispatch reads both drafts in place.
- **Unplanned**: [[MYLA-1500]] (a slot at an overlay's root), [[MYLA-1501]] (a preview can't start a slot), [[MYLA-1502]] (a keystroke's rebuild about 1 ms slower, unexplained).
