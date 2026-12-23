# View declaration compared

> [!NOTE]
> **Built, 2026-12-09** (D419 to D426, [[MYLA-1522]] to [[MYLA-1530]]): the four (b) views below compile and run as `tests/ui/view_fields_test.my`, `view_form_test.my`, `view_search_test.my` and `view_alert_test.my` (interpreted, natively and on wasm32-wasi), adapted to stand alone with a small stand-in for Genbeya Lite's core. Their lines (code): the fields 202 (170), the form 46 (42), the search's hit 40 (30), the alert 14 (10). Where reality differed from the sketch:
>
> - **A4 is gone.** Since D416 two writes of one event compose field by field, so an action block that calls a helper's (`save_title` calling `ask`) no longer undoes the first block's writes: each changes the fields it assigns. The fields view keeps the sketch's three `match`es, which still read well, but needn't.
> - **A10:** a test names a field, not the view and the field: `t.state<str>(q, "picked")`, `"hits_view.picked"` where another view's state is nearer (D423); `set_state` likewise, and `Preview.set_state`.
> - **The form** is one `state form = blank()` with `$form.title` and hand-written bindings for the pickers that convert (D424): 46 lines, not 50; the picture test fills it with one `set_state` of a `NewTask`.
> - **A9:** a view may key its own state, `key t.path` (D422); the fields keep the caller's `.key(t.path)`, which works beside it.
> - **Two parser additions** the sketch took for granted: `.on_tap { … }`, a method called with only a trailing block, and a trailing block after named arguments being the last parameter no argument gives (`alert_button("Move", role: .Default) { … }`).
> - The helpers, `action { }` in a binding's `set`, the parameter renamed from the state's name (A6) and the hand-written selection binding were as sketched.

> [!NOTE]
> **In the program, 2026-12-09** ([[MYLA-1540]], [[Project/Genbeya-lite#views-declared-2026-12-09]]): Genbeya Lite itself now uses the views, with its real core: `views/fields.my` 303 lines (229 code) before and 255 (195) after, `new_file.my` 160 (124) and 135 (102), `search.my` 148 (105) and 150 (105), and the editor's banner, a fifth slot this page left out, 447 (353) and 449 (353) as `view conflict_view`. The views are the (b) sides above but for the real core's names and two things: the fields key their own state (`key t.path`, A9) instead of the caller, and `save_title` and `add_label` call `ask` rather than repeat its `match`, which since D416 composes. Tests, pinned pictures and the semantic trees through 30 states stayed the same, and a keystroke costs the same (47.05 M instructions against 47.07 M). What read worse: the six `if editable` guards (one `when_editable` before), effects that aren't in written order (an action block's writes first, its actions after), and hand-written bindings for every control that does more than set its field. Nothing the program needed was beyond the syntax.

The first step of [[MYLA-1482]]: the owner decides D397 (whether to build tier 3, a `view` declaration with `state` fields, [[Project/Proposals/View-local-state#c-a-view-declaration-tier-3]]) later, from source. This page shows four real views of Genbeya Lite and `ui_notes` twice: **(a)** as they are in the repository, with slots (`local`, D390), quoted from the files at `f02291e7`; **(b)** as they would be written with a `view` declaration under option C's rules, as well as those rules honestly allow. Written on 8 December 2026; nothing here is decided, and nothing is recommended. Part of [[Project/Proposals]].

The (b) code is a sketch: it isn't compiled, and its fences are `myla fragment`, as the proposal's are, so the wiki's block test skips them. The (a) code is quoted as it stands; where a quote leaves something out, a line says so. Lines are counted from the quotes as shown: all lines, and "code" lines (neither blank nor a comment).

[TOC]

## Option C's rules, and what the examples needed beyond them

What [[Project/Proposals/View-local-state#c-a-view-declaration-tier-3]] sketches: `view name(parameters) { state f = initial … body { … } }`; a state field is read by its name; `$f` is a binding to it; a block after a modifier or a button (`.on_tap { … }`, `.shortcut("escape") { editing = false }`) is an **action block**: its assignments to state fields become one write of a new state value, and a statement of type `Action` in it (`save(draft)`) fires after the writes. It lowers to B2's `local`, with a generated `#derive(Json)` struct of the state fields.

The four views need more than the sketch defines. Each assumption below is marked where (b) relies on it:

| | Left undefined by the sketch | Assumed here |
| --- | --- | --- |
| A1 | Helpers. Real views split their body into functions (`fields.my` has seven that read its state). Myla has no nested functions | A `view` may declare `fun`s beside `body`; they see the parameters and the state as `body` does (the lowering passes them the parameters and the slot's binding). A helper's name can't be a state field's (`title` becomes `title_row`) |
| A2 | An action that isn't a trailing block: a helper that returns one, a binding's `set`, an action where the parameter isn't last | `action { … }` is an expression of type `Action`; a trailing block where an `Action` is expected is the same thing, also after named arguments (`alert_button("Move", role: .Default) { … }`) |
| A3 | When an action block's code runs | When it fires (lowered as Genbeya Lite's `lazily`), so what it computes is computed then; its own assignments first, as one write, then its `Action` statements in order |
| A4 | Reads and writes inside a block, and two blocks in one event | A read after an assignment in the same block sees the assigned value (the block works on a copy of the state); a read before it, and every read in another block, sees the value the view was built with. Each block writes a whole state value (D391), so of two blocks that fire in one event the second wins. A helper's action block called from another block that also assigns would undo that block's writes |
| A5 | Bindings to something other than a state field | `$f` binds the field `f` alone; a binding to a derived value or with a side effect is written by hand: `Binding { value: …, set: (v) => action { … } }` |
| A6 | A state's first value from a parameter | Allowed (`state asking = starts_asking`), used only when the slot is new; a parameter and a state field can't share a name |
| A7 | What `body` holds | `let`s, then one view (a builder block, D320 and D321) |
| A8 | The slot's name and type | Named after the view; the generated struct isn't nameable in source; each state field's type needs `ToJson` and `FromJson` |
| A9 | Resetting by key | `body`'s `.key(…)` keys the root inside the slot, not the slot, so the caller keys the view: `fields_view(…).key(t.path)` |
| A10 | Tests and pictures reaching the state (D398's `app.local<T>(q, name)` and `set_local`) | `app.state<T>(q, view, field)` and `app.set_state(q, view, field, v)`, one field at a time (the struct can't be named, A8) |

## 1. The task's fields (`views/fields.my`)

What the fields own: whether the title is edited and its draft, the label typed, the state a move asks about and its question, and the last refusal. Every change but a refusal clears the refusal; nothing changes while the source has unsaved changes (`editable`); an edit of the file's text is asked for with `write(text)`.

### (a) With a slot, today

[[examples/genbeya_lite/src/views/fields.my#L40-L282]], the whole view (left out above it: the header comment, the imports, `shown_value` and `written_value`; below it: `field` and `sample_fields`, which (b) uses unchanged):

```myla fragment
// What the controls are made of: the view's parameters.
struct Fields {
    task: Task,
    settings: Settings,
    // the labels of the whole board, for completion
    in_use: [str],
    // false while the source has unsaved changes or a save runs
    editable: bool,
    // the task's text as a change makes it, to write
    write: (str) -> Action,
}

// The fields' own state: whether the title is edited and its draft, the
// label typed, the state a move asks about and the question, why the last
// change was refused. Every change but a refusal clears the refusal.
#derive(Eq, Json)
pub struct Own {
    editing: bool,
    title: str,
    label: str,
    asking: str,
    question: str,
    refused: str,
}

pub fun own_of() -> Own {
    return Own { editing: false, title: "", label: "", asking: "", question: "", refused: "" }
}

// `o` with no refusal: what every change starts from.
#test(Own { editing: true, title: "t", label: "", asking: "", question: "", refused: "no" })[Own { editing: true, title: "t", label: "", asking: "", question: "", refused: "" }]
pub fun fresh(o: Own) -> Own {
    var n = o
    n.refused = ""
    return n
}

// The task `t`'s front matter as controls under the board's settings
// `s`, the labels `in_use` offered; `write(text)` asks for the file's new
// text, while `editable`.
pub fun fields_view(t: Task, s: Settings, in_use: [str], editable: bool, write: (str) -> Action) -> View {
    let f = Fields { task: t, settings: s, in_use: in_use, editable: editable, write: write }
    // another task's fields start again
    return local("fields", own_of()) { (o) => f.controls(o) }
        .key(t.path)
}

impl Fields {
    // The action of a change: the task's text as `edited` makes it asked
    // for and the fields' own state set to `after`; an edit that fails (a
    // file without front matter) is said, not asked. Nothing while the
    // fields can't change the file.
    fun ask(self, edited: Result<str, str>, o: Binding<Own>, after: Own) -> Action {
        if !self.editable {
            return no_action()
        }
        return match edited {
            Ok(t) => if t != self.task.text { then(o.set(after), self.write(t)) } else { o.set(after) }
            Err(e) => o.set(said(after, e))
        }
    }

    // The status `to` picked, under the workflow's rules: written, asked
    // about in the alert, or refused.
    fun status(self, to: str, o: Binding<Own>) -> Action {
        let v = fresh(o.value)
        return match can_move(self.settings, self.task, to) {
            Allowed => self.ask(with_status(self.task.text, to), o, v)
            Ask(why) => {
                var n = v
                n.asking = to
                n.question = why
                self.when_editable(o.set(n))
            }
            Refused(why) => self.when_editable(o.set(said(v, why)))
        }
    }

    // The title's draft saved (the field closed): an empty one refused.
    fun save_title(self, o: Binding<Own>) -> Action {
        var n = fresh(o.value)
        n.editing = false
        let t = n.title.trim()
        if t.len() == 0 {
            return self.when_editable(o.set(said(n, "a task needs a title")))
        }
        return self.ask(with_field(self.task.text, "title", t), o, n)
    }

    // The label `l` added (the field emptied), unless it is there.
    fun add_label(self, l: str, o: Binding<Own>) -> Action {
        var n = fresh(o.value)
        n.label = ""
        let name = l.trim()
        if name.len() == 0 || self.task.labels.contains(name) {
            return self.when_editable(o.set(n))
        }
        var ls = self.task.labels
        ls.push(name)
        return self.ask(with_labels(self.task.text, ls), o, n)
    }

    fun when_editable(self, a: Action) -> Action {
        return if self.editable { a } else { no_action() }
    }
}

// The action `make()` makes, made when it fires: an edit of the file's
// text is worked out on a press, not in every rebuild (a remove mark each
// label, on a file of hundreds of lines). A menu picker's binding needs it
// too: its look makes the action of every choice (`set(choice)`) each
// time it is matched, so an eager `set` worked out the file's text for
// each state, priority and type at every keystroke (MYLA-1502).
pub fun lazily(make: () -> Action) -> Action {
    return Action { fire: async () => {
        let a = make()
        await a.fire()
    } }
}

// `o` refused for `why`.
pub fun said(o: Own, why: str) -> Own {
    var n = o
    n.refused = why
    return n
}

impl Fields {
    fun controls(self, o: Binding<Own>) -> View {
        let t = self.task
        let v = o.value
        // a type the board doesn't list (the check reports it) is still shown
        let listed = ["none"].concat(self.settings.types)
        let types = if t.type.len() > 0 && !listed.contains(t.type) { listed.concat([t.type]) } else { listed }
        let statuses = if self.settings.statuses.contains(t.status) { self.settings.statuses } else { self.settings.statuses.concat([t.status]) }
        let s = self
        var closed = fresh(v)
        closed.asking = ""
        return vstack(spacing: 6, alignment: .Leading) {
            self.title(o)
            field("Status", picker("", Binding { value: t.status, set: (to: str) => lazily(() => s.status(to, o)) }, statuses, (x) => x)
                .picker_style(menu_picker)
                .id("status-menu")
                .alert(f"Move {t.id} to {v.asking}?", v.question, is_presented: o.map<bool>((x) => x.asking.len() > 0, (on, x) => if on { x } else { closed })) {
                    alert_button("Cancel", o.set(closed), role: .Cancel)
                    alert_button("Move", lazily(() => if v.asking.len() > 0 { s.ask(with_status(t.text, v.asking), o, fresh(v)) } else { no_action() }), role: .Default)
                })
            if v.refused.len() > 0 {
                text(v.refused)
                    .font(.Caption)
                    .foreground(.Danger)
                    .id("refused")
            }
            field("Priority", hstack(spacing: 6) {
                circle()
                    .foreground(priority_color(t.priority))
                    .frame(width: 8, height: 8)
                picker("", Binding { value: shown_value(t.priority), set: (p: str) => lazily(() => s.ask(with_field(t.text, "priority", written_value(p)), o, fresh(v))) }, ["none"].concat(PRIORITIES.split(",")), (x) => x)
                    .picker_style(menu_picker)
                    .id("priority-menu")
            })
            field("Type", picker("", Binding { value: shown_value(t.type), set: (x: str) => lazily(() => s.ask(with_field(t.text, "type", written_value(x)), o, fresh(v))) }, types, (x) => x)
                .picker_style(menu_picker)
                .id("type-menu"))
            field("Epic", text(if t.epic.len() > 0 { t.epic } else { "none" }))
            field("Labels", self.labels(o))
            field("File", text(t.path).foreground(.SecondaryText).line_limit(1))
        }
        .disabled(!self.editable)
        // one Enter for both fields: a shortcut is the window's, the deepest
        // winning, not the focused field's (an action on Enter: MYLA-1220);
        // the slot holds both drafts, so it can tell which
        .shortcut("enter", lazily(() => if v.editing { s.save_title(o) } else { s.add_label(v.label, o) }))
    }

    // The title as text a click edits, or the field it is edited in.
    fun title(self, o: Binding<Own>) -> View {
        let v = fresh(o.value)
        if v.editing {
            var cancel = v
            cancel.editing = false
            return text_field("Title", o.map<str>((x) => x.title, (d, x) => {
                var n = fresh(x)
                n.title = d
                return n
            }))
                .font(.Title)
                .id("title-field")
                .shortcut("escape", self.when_editable(o.set(cancel)))
        }
        let t = self.task.title
        var edit = v
        edit.editing = true
        edit.title = t
        return text(if t.len() > 0 { t } else { "(no title)" })
            .font(.Title)
            .on_tap(self.when_editable(o.set(edit)))
            .id("title")
            .tooltip("Click to edit the title")
    }

    // The labels as chips with a remove mark, a field to add one and,
    // while something is typed, the labels in use that match it.
    fun labels(self, o: Binding<Own>) -> View {
        let draft = o.value.label
        let offered = if draft.trim().len() > 0 { completions(draft, self.in_use, self.task.labels, 5) } else { [] }
        let t = self.task
        let s = self
        return vstack(spacing: 4, alignment: .Leading) {
            hstack(spacing: 4) {
                for l in t.labels {
                    hstack(spacing: 2) {
                        text(l).font(.Caption)
                        button("×", lazily(() => s.ask(with_labels(t.text, t.labels.filter((x) => x != l)), o, fresh(o.value))))
                            .button_style(ui.plain)
                            .font(.Caption)
                            .id(f"remove-{l}")
                            .tooltip(f"Remove the label {l}")
                    }
                    .padding(h: 6, v: 1)
                    .background(Color.Rgba(128, 128, 128, 40))
                    .corner_radius(4)
                }
            }
            text_field("Add a label", o.map<str>((x) => x.label, (d, x) => {
                var n = fresh(x)
                n.label = d
                return n
            }))
                .id("label-field")
                .frame(width: 160)
            // SEAM (MYLA-1361): a popover takes the focus and the keys from
            // the field, so the completions are listed under it
            if offered.len() > 0 {
                hstack(spacing: 4) {
                    for c in offered {
                        button(c, lazily(() => s.add_label(c, o)))
                            .font(.Caption)
                            .id(f"offer-{c}")
                    }
                }
                .id("completions")
            }
```

The caller, [[examples/genbeya_lite/src/views/task_pane.my]]:

```myla fragment
fields.fields_view(
    t,
    self.settings,
    self.in_use,
    self.editable(),
    (text) => ecx.send(editor.Msg.Write(text))
)
```

### (b) As a `view`

```myla fragment
// The task `t`'s front matter as controls under the board's settings
// `s`, the labels `in_use` offered; `write(text)` asks for the file's new
// text, while `editable`. The caller keys it by the task's file
// (`fields_view(…).key(t.path)`): another task's fields start again.
pub view fields_view(t: Task, s: Settings, in_use: [str], editable: bool, write: (str) -> Action) {
    // whether the title is edited and its draft, the label typed, the
    // state a move asks about and the question, why the last change was
    // refused; every change but a refusal clears the refusal
    state editing = false
    state title = ""
    state label = ""
    state asking = ""
    state question = ""
    state refused = ""

    // An edit of the file's text asked for, or said when it fails; nothing
    // while the fields can't change the file. The only write of its event:
    // a block that changes other state can't call it (its write would
    // start from the state the view was built with and undo theirs), so
    // those spell the `match` out. Called inside `action { }`, so the edit
    // is worked out when the change fires, not at every rebuild.
    fun ask(edited: Result<str, str>) -> Action {
        return action {
            if editable {
                refused = ""
                match edited {
                    Ok(x) => { if x != t.text { write(x) } }
                    Err(e) => { refused = e }
                }
            }
        }
    }

    // The status `to` picked, under the workflow's rules: written, asked
    // about in the alert, or refused.
    fun status(to: str) -> Action {
        return action {
            match can_move(s, t, to) {
                Allowed => { ask(with_status(t.text, to)) }
                Ask(why) => {
                    if editable {
                        refused = ""
                        asking = to
                        question = why
                    }
                }
                Refused(why) => { if editable { refused = why } }
            }
        }
    }

    // The title's draft saved (the field closed): an empty one refused.
    fun save_title() -> Action {
        return action {
            if editable {
                editing = false
                refused = ""
                let x = title.trim()
                if x.len() == 0 {
                    refused = "a task needs a title"
                } else {
                    match with_field(t.text, "title", x) {
                        Ok(n) => { if n != t.text { write(n) } }
                        Err(e) => { refused = e }
                    }
                }
            }
        }
    }

    // The label `l` added (the field emptied), unless it is there.
    fun add_label(l: str) -> Action {
        return action {
            if editable {
                label = ""
                refused = ""
                let name = l.trim()
                if name.len() > 0 && !t.labels.contains(name) {
                    var ls = t.labels
                    ls.push(name)
                    match with_labels(t.text, ls) {
                        Ok(n) => { if n != t.text { write(n) } }
                        Err(e) => { refused = e }
                    }
                }
            }
        }
    }

    body {
        // a type the board doesn't list (the check reports it) is still shown
        let listed = ["none"].concat(s.types)
        let types = if t.type.len() > 0 && !listed.contains(t.type) { listed.concat([t.type]) } else { listed }
        let statuses = if s.statuses.contains(t.status) { s.statuses } else { s.statuses.concat([t.status]) }
        vstack(spacing: 6, alignment: .Leading) {
            title_row()
            field("Status", picker("", Binding { value: t.status, set: (to: str) => status(to) }, statuses, (x) => x)
                .picker_style(menu_picker)
                .id("status-menu")
                .alert(f"Move {t.id} to {asking}?", question, is_presented: Binding { value: asking.len() > 0, set: (on: bool) => action { if !on { refused = ""; asking = "" } } }) {
                    alert_button("Cancel", role: .Cancel) {
                        refused = ""
                        asking = ""
                    }
                    alert_button("Move", role: .Default) {
                        if asking.len() > 0 { ask(with_status(t.text, asking)) }
                    }
                })
            if refused.len() > 0 {
                text(refused)
                    .font(.Caption)
                    .foreground(.Danger)
                    .id("refused")
            }
            field("Priority", hstack(spacing: 6) {
                circle()
                    .foreground(priority_color(t.priority))
                    .frame(width: 8, height: 8)
                picker("", Binding { value: shown_value(t.priority), set: (p: str) => action { ask(with_field(t.text, "priority", written_value(p))) } }, ["none"].concat(PRIORITIES.split(",")), (x) => x)
                    .picker_style(menu_picker)
                    .id("priority-menu")
            })
            field("Type", picker("", Binding { value: shown_value(t.type), set: (x: str) => action { ask(with_field(t.text, "type", written_value(x))) } }, types, (x) => x)
                .picker_style(menu_picker)
                .id("type-menu"))
            field("Epic", text(if t.epic.len() > 0 { t.epic } else { "none" }))
            field("Labels", labels())
            field("File", text(t.path).foreground(.SecondaryText).line_limit(1))
        }
        .disabled(!editable)
        // one Enter for both fields: a shortcut is the window's, the deepest
        // winning, not the focused field's (an action on Enter: MYLA-1220);
        // the view's state holds both drafts, so it can tell which
        .shortcut("enter") {
            if editing { save_title() } else { add_label(label) }
        }
    }

    // The title as text a click edits, or the field it is edited in (not
    // `title`: that is a state field's name now).
    fun title_row() -> View {
        if editing {
            // not `$title`: typing clears the refusal too
            return text_field("Title", Binding { value: title, set: (d: str) => action { title = d; refused = "" } })
                .font(.Title)
                .id("title-field")
                .shortcut("escape") {
                    if editable {
                        editing = false
                        refused = ""
                    }
                }
        }
        let shown = t.title
        return text(if shown.len() > 0 { shown } else { "(no title)" })
            .font(.Title)
            .on_tap {
                if editable {
                    refused = ""
                    editing = true
                    title = shown
                }
            }
            .id("title")
            .tooltip("Click to edit the title")
    }

    // The labels as chips with a remove mark, a field to add one and,
    // while something is typed, the labels in use that match it.
    fun labels() -> View {
        let offered = if label.trim().len() > 0 { completions(label, in_use, t.labels, 5) } else { [] }
        return vstack(spacing: 4, alignment: .Leading) {
            hstack(spacing: 4) {
                for l in t.labels {
                    hstack(spacing: 2) {
                        text(l).font(.Caption)
                        button("×") { ask(with_labels(t.text, t.labels.filter((x) => x != l))) }
                            .button_style(ui.plain)
                            .font(.Caption)
                            .id(f"remove-{l}")
                            .tooltip(f"Remove the label {l}")
                    }
                    .padding(h: 6, v: 1)
                    .background(Color.Rgba(128, 128, 128, 40))
                    .corner_radius(4)
                }
            }
            text_field("Add a label", Binding { value: label, set: (d: str) => action { label = d; refused = "" } })
                .id("label-field")
                .frame(width: 160)
            // SEAM (MYLA-1361): a popover takes the focus and the keys from
            // the field, so the completions are listed under it
            if offered.len() > 0 {
                hstack(spacing: 4) {
                    for c in offered {
                        button(c) { add_label(c) }
                            .font(.Caption)
                            .id(f"offer-{c}")
                    }
                }
                .id("completions")
            }
        }
    }
}

// in views/task_pane.my: the key moves to the caller
fields.fields_view(
    t,
    self.settings,
    self.in_use,
    self.editable(),
    (text) => ecx.send(editor.Msg.Write(text))
)
    .key(t.path)
```

### Compared

| | (a) slot | (b) `view` |
| --- | ---: | ---: |
| Lines (code) | 243 (193) | 205 (170) |
| Types and functions besides the view | `Fields`, `Own`, `own_of`, `fresh`, `said`, `lazily` | none |
| `.value` reads / writes spelt as `var n = x; n.f = v` | 7 / 7 | 0 / 0 |
| `o: Binding<Own>` passed to a helper | 7 | 0 |
| `match edited { Ok … Err … }` written out | 1 (`ask`) | 3 (`ask`, `save_title`, `add_label`) |
| Bindings to the state: `o.map` / by hand / `$f` | 3 / 0 / 0 (the title, the label, the alert) | 0 / 3 / 0 |

- **What the reader holds in their head.** (a): that `o.value` is the state as the view was built with and a write is a whole new `Own` (`fresh(o.value)` first, so every change clears the refusal: the reader must notice it in each helper); that `then(o.set(after), self.write(t))` sends both; that an edit must be wrapped in `lazily` or it runs at every rebuild (MYLA-1502, which was exactly that mistake in three pickers). (b): the state reads as variables, and `editing = false` reads as an assignment, which it isn't: it is a write that lands after the block, made from the state the view was built with (A4). The rule "a helper's action can't be called from a block that also assigns" has to be known; it is why `save_title` and `add_label` repeat `ask`'s `match` instead of calling it. Where an argument is computed matters again: `ask(with_field(…))` inside `action { }` is worked out when it fires, outside it at every rebuild (A3).
- **What a maintainer would trip over.** (a): forgetting `fresh` (the refusal would stay), forgetting `lazily`, and the six-field `Own` literals (`own_of`, the `#test` of `fresh`). (b): calling `ask` from `save_title` would type-check and undo `editing = false` in the running app (the second write wins); `$title` instead of the hand-written binding would type-check and keep a stale refusal while typing; renaming a helper to a state field's name is an error to learn (A1); the key moved to the caller, so a second caller that forgets `.key(t.path)` would carry a draft from one task to another (A9).
- **When a field is added** (say a "the epic is being picked" flag). (a): a field of `Own`, `own_of()`'s literal and the two literals of `fresh`'s `#test`, then each write as `var n = …; n.f = v; return n` in a `map` or an action. (b): one `state picking = false` line, then plain assignments in the blocks that change it.

## 2. The new-task form (`views/new_file.my`)

The dialog's form is its own: blank each time it opens; Create sends the filled form to the app, which checks it and makes the file; the error under it is the app's (a job's answer), so it stays in `Dialog`.

### (a) With a slot, today

[[examples/genbeya_lite/src/views/new_file.my#L42-L44]] and [[examples/genbeya_lite/src/views/new_file.my#L79-L149]] (left out: `Kind`, `Out`, `Dialog` and its methods, `row`; `NewTask` is `core.edit`'s, `#derive(Json)` for the slot). The app presents it with `.dialog(is_presented: …) { new_file.dialog_view(self.new_file, (f) => cx.send(Msg.MakeFile(f)), cx.send(Msg.FileDialog(false))) }` ([[examples/genbeya_lite/src/app/model.my]]), and the picture test fills it in with `t.set_local(ui.by.id("new-title"), "form", NewTask { title: "Fold the wiki's tree", type: "", priority: "high", epic: "Editor" })`.

```myla fragment
pub fun blank() -> NewTask {
    return NewTask { title: "", type: "", priority: "", epic: "" }
}

// The dialog's content: the app presents it (`.dialog`) while `kind` is
// Some, so its form starts blank each time.
pub fun dialog_view(d: Dialog, create: (NewTask) -> Action, cancel: Action) -> View {
    // SEAM (MYLA-1500): an overlay names its content's root after its
    // kind, which hides a slot there from `app.local`: a stack around it
    return vstack {
        local("form", blank()) { (f) => d.form(f, create, cancel) }
    }
}

impl Dialog {
    fun form(self, form: Binding<NewTask>, create_with: (NewTask) -> Action, cancel: Action) -> View {
        let task = self.kind == Some(Kind.Task)
        let f = form.value
        let create = create_with(f)
        return vstack(spacing: 10, alignment: .Leading) {
            text(if task { "New task" } else { "New page" })
                .font(.Headline)
            text_field("Title", form.map<str>((x) => x.title, (t, x) => {
                var n = x
                n.title = t
                return n
            }))
                .id("new-title")
                .shortcut("enter", create)
                .frame(width: 360)
            if task {
                row("Type", picker("", form.map<str>((x) => shown_value(x.type), (t, x) => {
                    var n = x
                    n.type = written_value(t)
                    return n
                }), ["none"].concat(self.types), (s) => s)
                    .picker_style(menu_picker)
                    .id("new-type"))
                row("Priority", picker("", form.map<str>((x) => shown_value(x.priority), (p, x) => {
                    var n = x
                    n.priority = written_value(p)
                    return n
                }), ["none"].concat(PRIORITIES.split(",")), (s) => s)
                    .picker_style(menu_picker)
                    .id("new-priority"))
                row("Epic", picker("", form.map<str>((x) => if x.epic.len() > 0 { x.epic } else { "(no epic)" }, (e, x) => {
                    var n = x
                    n.epic = if e == "(no epic)" { "" } else { e }
                    return n
                }), ["(no epic)"].concat(self.epics), (s) => s)
                    .picker_style(menu_picker)
                    .id("new-epic"))
            }
            if self.error.len() > 0 {
                text(self.error)
                    .font(.Caption)
                    .foreground(.Danger)
                    .id("new-error")
            }
            hstack(spacing: 8) {
                spacer()
                button("Cancel", cancel)

                    .button_style(ui.bordered)
                    .id("new-cancel")
                button("Create", create)

                    .button_style(ui.prominent)
                    .id("new-create")
            }
        }
        .padding(16)
        .frame(width: 400)
    }
}
```

### (b) As a `view`

Four state fields rather than one `state form = blank()`: a binding to a field of a state struct (`$form.title`) is nothing the sketch defines, and with one struct every picker would spell a write of the whole `NewTask` as (a) does.

```myla fragment
// The dialog's content: the app presents it (`.dialog`) while `kind` is
// Some, so its form starts blank each time.
pub view dialog_view(d: Dialog, create: (NewTask) -> Action, cancel: Action) {
    // the form: a task's title, type, priority and epic, a page's title
    state title = ""
    state type = ""
    state priority = ""
    state epic = ""

    body {
        let task = d.kind == Some(Kind.Task)
        let filled = NewTask { title: title, type: type, priority: priority, epic: epic }
        vstack(spacing: 10, alignment: .Leading) {
            text(if task { "New task" } else { "New page" })
                .font(.Headline)
            text_field("Title", $title)
                .id("new-title")
                .shortcut("enter", create(filled))
                .frame(width: 360)
            if task {
                row("Type", picker("", Binding { value: shown_value(type), set: (x: str) => action { type = written_value(x) } }, ["none"].concat(d.types), (s) => s)
                    .picker_style(menu_picker)
                    .id("new-type"))
                row("Priority", picker("", Binding { value: shown_value(priority), set: (p: str) => action { priority = written_value(p) } }, ["none"].concat(PRIORITIES.split(",")), (s) => s)
                    .picker_style(menu_picker)
                    .id("new-priority"))
                row("Epic", picker("", Binding { value: if epic.len() > 0 { epic } else { "(no epic)" }, set: (e: str) => action { epic = if e == "(no epic)" { "" } else { e } } }, ["(no epic)"].concat(d.epics), (s) => s)
                    .picker_style(menu_picker)
                    .id("new-epic"))
            }
            if d.error.len() > 0 {
                text(d.error)
                    .font(.Caption)
                    .foreground(.Danger)
                    .id("new-error")
            }
            hstack(spacing: 8) {
                spacer()
                button("Cancel", cancel)
                    .button_style(ui.bordered)
                    .id("new-cancel")
                button("Create", create(filled))
                    .button_style(ui.prominent)
                    .id("new-create")
            }
        }
        .padding(16)
        .frame(width: 400)
    }
}

// in app/model.my: the overlay names its content's root after its kind,
// which is now the view's slot (MYLA-1500), so the stack moves here
.dialog(is_presented: cx.bind(self.new_file.kind != None, Msg.FileDialog)) {
    vstack {
        new_file.dialog_view(self.new_file, (f) => cx.send(Msg.MakeFile(f)), cx.send(Msg.FileDialog(false)))
    }
}

// in tests/edit_pictures_test.my: half filled in, field by field
t.set_state(ui.by.id("new-title"), "dialog_view", "title", "Fold the wiki's tree")
t.set_state(ui.by.id("new-title"), "dialog_view", "priority", "high")
t.set_state(ui.by.id("new-title"), "dialog_view", "epic", "Editor")
```

### Compared

| | (a) slot | (b) `view` |
| --- | ---: | ---: |
| Lines (code) | 75 (67) | 50 (46) |
| Writes spelt as `var n = x; n.f = v; return n` | 4 | 0 |
| `form.map` bindings / hand-written `Binding`s / `$f` | 4 / 0 / 0 | 0 / 3 / 1 |
| The stack around the slot (an overlay renames its content's root, MYLA-1500) | inside the view | at the caller |
| The picture test's writes | 1 (`set_local` of a `NewTask`) | 3 (`set_state`, one field each) |

- **What the reader holds in their head.** (a): `form.map<str>(get, put)`'s two functions per control, and that the slot holds a `NewTask`, the type `create` sends (so the slot's type is the request's, and needs `Json`). (b): the four fields and the `NewTask` literal made of them (`filled`); the pickers' bindings are still written by hand because each converts ("none" to "", "(no epic)" to "").
- **What a maintainer would trip over.** (a): little; the write spelt out four times is long but uniform. (b): the stack that hides the slot from the test driver must stay at the caller, where nothing says why; a fifth form field must be added in two places (a `state` and `filled`), where in (a) it is one place (`NewTask`) plus its control.
- **When a field is added** (a form's "labels"). (a): `NewTask` gains it (every `NewTask` literal, `blank()` among them, and the core that makes the file), plus a control with a 5-line `form.map`. (b): `NewTask` gains it all the same (it is what `create` carries), plus a `state`, a field of `filled` and a control.

## 3. The search's picked hit (`views/search.my`)

The hit picked is the list's own: the best hit until the user picks another, started again by a new query (the slot keyed by the query); the arrows and Enter work from the field, a shortcut being the window's.

### (a) With a slot, today

[[examples/genbeya_lite/src/views/search.my#L69-L104]] (left out: `Results`, `row_key`, `selected_of`, `stepped`, `counted`, `hit_height`, `hit_row`). The test reads it with `t.local<str>(by.id("search-hits"), "picked")` ([[examples/genbeya_lite/tests/navigation_test.my]]).

```myla fragment
// The search `r`: `query(q)` searches again for what the field says,
// `open(row)` opens a hit by its row key.
pub fun search_view(r: Results, query: (str) -> Action, open: (str) -> Action) -> View {
    let tasks = r.hits.count((h) => h.kind == "task")
    let pages = r.hits.len() - tasks
    let found = f"{counted(tasks, "task")}, {counted(pages, "page")}"
    let status = if r.query.trim().len() == 0 { "Type to search the tasks and the wiki" } else if r.done { found } else { f"Searching… {found} so far" }
    let hits = r.hits
    return vstack(spacing: 8, alignment: .Leading) {
        text_field("Search tasks and pages", Binding { value: r.query, set: query })
            .id("search-field")
        text(status)
            .font(.Caption)
            .foreground(.SecondaryText)
            .id("search-status")
        // the arrows move the selection from the field too, Enter opens
        // it: a shortcut is the window's
        local("picked", "") { (p) =>
            hits_view(hits, p, open)
        }
        .key(r.query)
    }
    .padding(12)
}

// The hits as a list, the selection `picked`'s (`selected_of`).
fun hits_view(hits: [Hit], picked: Binding<str>, open: (str) -> Action) -> View {
    let sel = selected_of(hits, picked.value)
    return ui.with_env((e) => list(hits, row_key) { (h) => hit_row(h, row_key(h) == sel, open(row_key(h))) }
        .row_height(hit_height(e))
        .selection(Binding { value: sel, set: picked.set })
        .id("search-hits"))
        .shortcut("down", picked.set(stepped(hits, sel, 1)))
        .shortcut("up", picked.set(stepped(hits, sel, -1)))
        .shortcut("enter", open(sel))
}
```

### (b) As a `view`

```myla fragment
// The search `r`: `query(q)` searches again for what the field says,
// `open(row)` opens a hit by its row key.
pub fun search_view(r: Results, query: (str) -> Action, open: (str) -> Action) -> View {
    let tasks = r.hits.count((h) => h.kind == "task")
    let pages = r.hits.len() - tasks
    let found = f"{counted(tasks, "task")}, {counted(pages, "page")}"
    let status = if r.query.trim().len() == 0 { "Type to search the tasks and the wiki" } else if r.done { found } else { f"Searching… {found} so far" }
    return vstack(spacing: 8, alignment: .Leading) {
        text_field("Search tasks and pages", Binding { value: r.query, set: query })
            .id("search-field")
        text(status)
            .font(.Caption)
            .foreground(.SecondaryText)
            .id("search-status")
        // the arrows move the selection from the field too, Enter opens
        // it: a shortcut is the window's
        hits_view(r.hits, open)
            .key(r.query)
    }
    .padding(12)
}

// The hits as a list; the selection is the hit picked while it is among
// them, else the best (`selected_of`).
view hits_view(hits: [Hit], open: (str) -> Action) {
    // the row key picked, "" for none
    state picked = ""

    body {
        let sel = selected_of(hits, picked)
        ui.with_env((e) => list(hits, row_key) { (h) => hit_row(h, row_key(h) == sel, open(row_key(h))) }
            .row_height(hit_height(e))
            // not `$picked`: the list shows `sel`, which falls back to the best
            .selection(Binding { value: sel, set: (k: str) => action { picked = k } })
            .id("search-hits"))
            .shortcut("down") { picked = stepped(hits, sel, 1) }
            .shortcut("up") { picked = stepped(hits, sel, -1) }
            .shortcut("enter", open(sel))
    }
}

// in tests/navigation_test.my
let picked = t.state<str>(by.id("search-hits"), "hits_view", "picked").unwrap_or("none")
```

### Compared

| | (a) slot | (b) `view` |
| --- | ---: | ---: |
| Lines (code) | 36 (30) | 40 (30) |
| Declarations | a function and a helper taking `Binding<str>` | a function and a `view` |
| The test's read | `t.local<str>(q, "picked")` | `t.state<str>(q, "hits_view", "picked")` |

- **What the reader holds in their head.** (a): `local("picked", "") { (p) => … }.key(r.query)`: a name, a first value and a closure around the helper; `picked.set(…)` and `.value`. (b): a `view` whose state is a line, and plain `picked = …` in the shortcuts. The selection's binding is written by hand in both, because the list shows `sel` (the picked hit or the best), not `picked`.
- **What a maintainer would trip over.** (a): nothing in particular. (b): `$picked` in `.selection` would type-check and show no selection until the user picks one; the reset by key reads the same in both (at the call).
- **When a field is added** (whether the user `chosen` the hit, which it was before [[MYLA-1476]]). (a): the slot's `str` becomes a `#derive(Json)` struct with a first value, every read `.value.picked`, each write spelt out, and the test's `local<str>` changes type. (b): one `state chosen = false` line.

## 4. A small one: the delete alert (`ui_notes.my`)

Whether the alert asks is the button's own; a preview starts it asking.

### (a) With a slot, today

[[examples/ui_notes.my#L133-L145]]; its two uses and the test (`app.local<bool>(ui.by.label("Delete"), "asking") == Some(false)`) are the same in both forms but for the test's call, and the preview passes `asking: true`.

```myla fragment

// A note's deletion behind a question: `anchor` made with the binding that
// opens it (a button, a row's menu), the alert while it is true. Whether
// it is asked is the view's own (a slot); `asking` is how it starts.
pub fun asking_delete(anchor: (Binding<bool>) -> View, delete: Action, asking: bool = false) -> View {
    return local("asking", asking) { (ask) =>
        anchor(ask)
            .alert("Delete the note?", "It can't be undone.", is_presented: ask) {
                alert_button("Cancel", no_action(), role: .Cancel)
                alert_button("Delete", delete, role: .Destructive)
            }
    }
}
```

### (b) As a `view`

```myla fragment
// A note's deletion behind a question: `anchor` made with the binding that
// opens it (a button, a row's menu), the alert while it is true. Whether
// it is asked is the view's own; `starts_asking` is how it starts.
pub view asking_delete(anchor: (Binding<bool>) -> View, delete: Action, starts_asking: bool = false) {
    state asking = starts_asking

    body {
        anchor($asking)
            .alert("Delete the note?", "It can't be undone.", is_presented: $asking) {
                alert_button("Cancel", no_action(), role: .Cancel)
                alert_button("Delete", delete, role: .Destructive)
            }
    }
}

// the uses, the test and the preview
asking_delete((ask) => row(n, dirty.contains(n.id)).context_menu() {
    item("Delete…", then(cx.send(Msg.Select(n.id)), ask.set(true)))
}, cx.send(Msg.Delete(n.id)))
asking_delete((ask) => button("Delete", ask.set(true)), cx.send(Msg.Delete(self.selected)))
assert(app.state<bool>(ui.by.label("Delete"), "asking_delete", "asking") == Some(false))
return asking_delete((ask) => button("Delete", ask.set(true)), no_action(), starts_asking: true)
```

### Compared

| | (a) slot | (b) `view` |
| --- | ---: | ---: |
| Lines (code) | 13 (9) | 14 (10) |
| The preview's argument | `asking: true` | `starts_asking: true` (A6: not the state's name) |

- **What the reader holds in their head.** (a): `local("asking", asking) { (ask) => … }`, the binding passed on as is. (b): `$asking` twice; the parameter renamed because it can't share the state's name.
- **What a maintainer would trip over.** Neither form has much to trip over; it is the case both read well.
- **When a field is added**: as for the search: a struct and `.value` in (a), a line in (b).

## Summary

| View | (a) lines (code) | (b) lines (code) | What (b) removes | What (b) adds or moves |
| --- | ---: | ---: | --- | --- |
| The task's fields | 243 (193) | 205 (170) | `Own`, `own_of`, `fresh`, `said`, `Fields`, `lazily`; `.value`; whole-value writes | `action { }` blocks whose writes land after them (A4); `ask`'s `match` repeated; the key at the caller; a renamed helper |
| The new-task form | 75 (67) | 50 (46) | `form.map`'s get-and-put pairs; `blank()` | four `state`s and the `NewTask` they make; the overlay's stack at the caller; three test writes for one |
| The search's hit | 36 (30) | 40 (30) | the `local` line, `Binding<str>` in a signature, `.value` | a `view` declaration; a three-argument test read |
| The delete alert | 13 (9) | 14 (10) | the `local` line | a renamed parameter |

Read across the four: (b) is shorter where state is a struct written field by field (the fields, the form), and the same length where a slot holds one value (the search, the alert). What (b) removes is bookkeeping a reader can see (`fresh`, `var n = x`, `.value`); what it adds is a rule a reader can't see in the code: an action block's assignments are a write that lands after it, made from the state the view was built with, so two blocks or a helper's block in one event don't compose (A4). In (a) the same rule holds and is visible as `o.set(…)` of a value built from `o.value`. Both forms still need laziness where an action computes something: (a) by `lazily`, (b) by putting the computation inside the block (A3). What neither changes: requests to the parent are parameters, `(T) -> Action`; shared state stays the app's; a reset is a key at the call.

## Open questions for the owner

1. **Composition of writes.** Is A4 acceptable (each action block writes a whole state value from the build-time state, last wins), or must C's blocks compose within one event? Composing needs lib/ui to read a slot's current value when an action fires (or merge field-wise writes), which B2 slots would gain too.
2. **Helpers.** Should a `view` declare helper `fun`s that see its state (A1), or must helpers outside take `$`-bindings as parameters, as (a)'s take `Binding<Own>`? `fields.my` has seven.
3. **Action blocks as expressions.** `action { … }` (A2) for helpers and a binding's `set`, or only trailing blocks, which a binding's `set` can't use?
4. **Keys.** Does a `view` key its own slot (a `key` clause), or is resetting always the caller's `.key(…)` (A9)?
5. **Tests and previews.** How does a test name a view's state when its struct has no name (A10), and does a preview set it as `set_local` does, or only through parameters (A6, D398)?
6. **Bindings to parts.** `$form.title` (a binding to a field of a struct state), or one `state` per field as (b) writes the form?
7. **Two ways to write a view.** C keeps functions with `local` beside `view`s (Genbeya Lite would have both: `search_view` is a function around `hits_view`). Is one of them to be preferred in the guide, and which?
