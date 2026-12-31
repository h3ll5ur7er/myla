# Building a user interface

Lesson 23 of the [[Tutorial]].

In this lesson your programs get a window with buttons, text fields and lists. You describe what the window should show for the current state of the program, and the UI library does the rest: it draws, reacts to the mouse and the keyboard, and repaints what changed.

It works in a circle. Your data, the **model**, is a struct. Its method `body` turns the data into a description of the window, a **view**. When the user presses a button, a **message** arrives in the model's method `update`, which changes the data. Then `body` is asked again.

You need structs, enums, traits and lambdas ([[Tutorial/Structs-and-methods]] to [[Tutorial/Functions-as-values]]), and for background work [[Tutorial/Concurrency]].

[TOC]

## Before you start

The UI library comes with Myla. `import ui` makes it available, and `from ui import …` takes single names from it.

The programs on this page don't open a window. Their `main` presses the buttons itself, with the library's test driver, and prints what a user would see. That way every example can run here and show its output. [[#running-it]] shows the few lines that open a real window.

If your program has a folder `ui` or a file `ui.my` of its own, `import ui` means that one. Give yours another name.

## A counter

```myla
import ui
from ui import by, Model, Context, Job, View, vstack, hstack, text, button

enum Msg { Increment, Decrement }

struct Counter {
    count: int,
}

impl Model<Msg, ()> for Counter {
    fun update(var self, msg: Msg, cx: Context<Msg, ()>) -> [Job] {
        match msg {
            Increment => { self.count += 1 }
            Decrement => { self.count -= 1 }
        }
        return []
    }

    fun body(self, cx: Context<Msg, ()>) -> View {
        return vstack(spacing: 8) {
            text(f"{self.count}")
                .font(.Title)
            hstack {
                button("-", cx.send(.Decrement))
                button("+", cx.send(.Increment))
            }
        }
        .padding(16)
    }
}

#main
async fun main() {
    var app = ui.test(Counter { count: 0 }, ())
    await app.press(by.label("+"))
    await app.press(by.label("+"))
    await app.press(by.label("-"))
    print(app.model().count)
    print(app.tree())
}
// output:
// 1
// vstack
//   text "1"
//   hstack
//     button "-" [focused]
//     button "+"
```

The parts:

- **The model** is a plain struct, `Counter`: everything the window shows comes from it. **The messages** are an enum, `Msg`: everything that can happen to the model.
- **`impl Model<Msg, ()> for Counter`** makes it a program's model. The trait has two functions. `update` applies a message: it is the only place the model changes, and it returns the background work it asks for (none here, `[]`, see [[#background-work-jobs]]). `body` describes the window for the model as it is now.
- **`cx`**, the `Context`, is how the views reach back: `cx.send(.Increment)` is an `Action` that posts `Msg.Increment` when the button fires. `.Increment` is enough where a `Msg` is expected. The `()` in `Model<Msg, ()>` and `Context<Msg, ()>` is the program's dependencies, none here ([[#dependencies]]).
- **`main`** runs the model under the test driver, `ui.test(model, deps)`: a window that exists only in memory, 320 by 240 points. `press` finds the one element whose label is `"+"`, as a user would, and presses and releases the pointer at its centre. `app.model()` is the model now, `app.tree()` what the window shows, as text. The `-` button is focused because the last press went to it.

`update` changes `self` in place (`var self`); `body` only reads it. Both are called by the framework, never by the program.

## Views and modifiers

A view is a value. Leaves show something: `text(s)`, `image(img)`, the shapes `rectangle()`, `rounded(r)`, `capsule()` and `circle()`, `spacer()`, `divider()`. Containers arrange their children: `vstack` one under another, `hstack` side by side, `zstack` on top of one another. A container takes its settings as named arguments and its children in a block after the call (a trailing block): each expression in it is a child, an `if` adds its children only when it holds, and a `for` adds them for each turn.

**Modifiers** are methods that return a changed copy of the view, written one a line under it:

```myla fragment
text("Saved")
    .font(.Caption)
    .foreground(.SecondaryText)
    .padding(h: 8, v: 4)
    .background(.Surface)
    .corner_radius(6)
```

Some wrap the view: `padding`, `frame`, `background`, `border`, `corner_radius`, `shadow`, `opacity`, `offset`, `clipped`, `hidden`. They apply in the order written, each to what is inside it: `.padding(8).background(.Surface)` puts the background behind the padding, `.background(.Surface).padding(8)` leaves the padding bare. Others set something for everything inside: `font`, `foreground`, `disabled`, `line_limit`, `theme`, `button_style`. Sizes are whole points (`padding(8)`, `frame(width: 120)`).

Layout is SwiftUI's: a parent offers its child a size, the child takes what it needs, the parent places it. A text takes its own size, a shape or a spacer all that is offered, and `fill()` or `fill_width()` makes any view take all the space there is. The driver says where each element ended up:

```myla
import ui
from ui import by, Model, Context, Job, View, vstack, hstack, text, button, spacer

enum Msg { Save }

struct Bar {
    saved: int,
}

impl Model<Msg, ()> for Bar {
    fun update(var self, msg: Msg, cx: Context<Msg, ()>) -> [Job] {
        self.saved += 1
        return []
    }

    fun body(self, cx: Context<Msg, ()>) -> View {
        return vstack(alignment: .Leading) {
            hstack {
                text("Draft")
                spacer()
                button("Save", cx.send(.Save))
            }
            text(f"saved {self.saved} times")
                .font(.Caption)
                .foreground(.SecondaryText)
        }
        .padding(12)
        .fill(alignment: .TopLeading)
    }
}

#main
async fun main() {
    var app = ui.test(Bar { saved: 0 }, ()).size(300, 200)
    print(app.find(by.label("Draft")).rect)
    print(app.find(by.label("Save")).rect)
    print(app.find(by.text("saved 0 times")).rect)
}
// output:
// 12,21 60x20
// 210,12 78x38
// 12,58 78x10
```

The rectangles are `x,y width x height` in points from the window's top left. The spacer pushed the button to the right edge, 12 points in (300 − 12 = 210 + 78), and the `hstack` centred its children down: the text's middle and the button's are both at 31. The caption comes 8 points (the `vstack`'s default spacing) under the row. The button is taller than its label: the default button style adds padding and room for a focus ring. These numbers come from std.draw's bitmap font, which the test driver uses where it doesn't find the repository's test font; with a real font, the test font or the one a run carries ([[#running-it]]), they differ.

A view of the program's own is a function that returns a `View`. When its last parameter is a list of views, a call takes a trailing block too:

```myla fragment
fun card(title: str, rows: [View]) -> View {
    return vstack(spacing: 6, alignment: .Leading) {
        text(title).font(.Headline)
        vstack(alignment: .Leading, children: rows)
            .padding(12)
            .background(.Surface)
            .corner_radius(10)
    }
}

// in a body:
card("Sound") {
    toggle("Sounds", cx.bind(self.sounds, Msg.Sounds))
    slider(cx.bind(self.volume, Msg.Volume), max: 100.0)
}
```

## State and bindings

A control that edits a value takes a `Binding`: the value and the way to set a new one. `cx.bind(self.name, Msg.Rename)` gives the value of `self.name` and, for a new one, the action that posts `Msg.Rename(new)`; a variant with a payload is the function that builds it. The control never changes the model itself: it posts the message, `update` decides, and the next `body` shows the result.

```myla
import ui
from ui import by, Model, Context, Job, View, vstack, text, toggle, text_field

enum Msg {
    Rename(str)
    Shout(bool)
}

struct Greeter {
    name: str,
    shout: bool,
}

impl Greeter {
    fun greeting(self) -> str {
        let name = if self.name.trim().len() > 0 { self.name.trim() } else { "stranger" }
        let g = f"Hello, {name}!"
        return if self.shout { g.to_upper() } else { g }
    }
}

impl Model<Msg, ()> for Greeter {
    fun update(var self, msg: Msg, cx: Context<Msg, ()>) -> [Job] {
        match msg {
            Rename(s) => { self.name = s }
            Shout(on) => { self.shout = on }
        }
        return []
    }

    fun body(self, cx: Context<Msg, ()>) -> View {
        return vstack(spacing: 10, alignment: .Leading) {
            text_field("Your name", cx.bind(self.name, Msg.Rename))
                .id("name")
            toggle("Shout", cx.bind(self.shout, Msg.Shout))
            text(self.greeting())
                .font(.Headline)
        }
        .padding(16)
    }
}

#main
async fun main() {
    var app = ui.test(Greeter { name: "", shout: false }, ())
    print(app.find(by.role(ui.Role.Text)).label)
    await app.type_into(by.id("name"), "Ada")
    await app.press(by.label("Shout"))
    print(app.model().greeting())
    print(app.tree())
}
// output:
// Hello, stranger!
// HELLO, ADA!
// vstack
//   field "Your name" = "Ada" #name
//   toggle "Shout" [checked, focused]
//   text "HELLO, ADA!"
```

- The greeting is derived: it isn't stored, `body` computes it from the model each time.
- `.id("name")` names an element for tests; `by.id("name")` finds it. A text field is found by its placeholder too (`by.label("Your name")`), a text by what it shows (`by.text(…)`).
- `.on_submit(cx.send(.Greet))` on a field, or around a form, does something when Enter is pressed there. `.on_focus_change((on) => …)` tells when the focus comes and goes, to check an input once it is left.
- `type_into` clicks the field (giving it focus) and types; each change posts `Rename` with the whole new text.
- The controls are `button`, `toggle`, `checkbox`, `text_field` and `secure_field` (one line, with a caret and a selection), `slider(binding, min:, max:)`, `stepper(label, binding, min:, max:)`, `picker(label, binding, choices) { (c) => title }`, `progress(x)`, `label(title, icon:)` and `link(title, action)`; each takes a binding or an action like the field, and a style of your own ([[Language/UI-library#buttons-and-other-controls]]).
- For more than one line, `text_editor(cx.bind(self.notes, Msg.Notes))` edits a whole text: lines that wrap (or `.wraps(false)`), `.line_numbers()`, undo with ctrl+z; Escape then Tab leaves it, since its Tab indents ([[Language/UI-library#text-input]]). To show text rather than edit it, `rich_text([span("Hello, "), span("world").bold()])` styles spans of one paragraph, and `markdown(source, on_link: (t) => cx.send(.Open(t)))` shows a Markdown page that builds only what is on screen ([[Language/UI-library#text-with-several-styles]]). Both can be selected with the pointer and copied (ctrl+c, or their context menu); a plain `text` is a label and isn't, unless `.selectable()`.
- Fields and editors know the clipboard by themselves: ctrl+c, ctrl+x, ctrl+v and a context menu with Cut, Copy, Paste and Select all; a double click selects a word, a triple click the line. For an Edit menu of your own, `with_env((e) => menu_button("Edit") { menu_from(edit_commands(e)) })` lists the commands for the focused view; `copy_action(e, text)` copies a text of yours (an id). `.on_double_click(action)` reacts to a double click on any view, `.cursor(.Crosshair)` sets the pointer's shape over one. In a test, `app.double_click(q)`, `app.clipboard()` and `app.cursor()` check them.

## Lists and identity

`for_each(items, key) { (it) => row(it) }` makes a row for each item and gives each the key `key(it)`. The framework matches each frame's views with the last frame's to keep what an element holds (its focus, a field's caret): by key where there is one, else by position. Give rows of a list that changes a key that stays with the item, its id, not its index:

```myla
import ui
from ui import by, Model, Context, Job, View, vstack, hstack, text, button, spacer, for_each

struct Item {
    id: int,
    name: str,
}

enum Msg {
    Add
    Remove(int)
}

struct Basket {
    items: [Item],
    next: int,
}

impl Model<Msg, ()> for Basket {
    fun update(var self, msg: Msg, cx: Context<Msg, ()>) -> [Job] {
        match msg {
            Add => {
                self.items.push(Item { id: self.next, name: f"Item {self.next}" })
                self.next += 1
            }
            Remove(id) => { self.items = self.items.filter((it) => it.id != id) }
        }
        return []
    }

    fun body(self, cx: Context<Msg, ()>) -> View {
        return vstack(alignment: .Leading) {
            for_each(self.items, (it) => it.id) { (it) =>
                hstack {
                    text(it.name)
                    spacer()
                    button("Remove", cx.send(.Remove(it.id)))
                        .id(f"remove-{it.id}")
                }
            }
            if self.items.len() == 0 {
                text("Empty")
            }
            button("Add", cx.send(.Add))
        }
        .padding(12)
    }
}

#main
async fun main() {
    var app = ui.test(Basket { items: [], next: 1 }, ())
    await app.press(by.label("Add"))
    await app.press(by.label("Add"))
    await app.press(by.id("remove-1"))
    print(app.count(by.label("Remove")))
    print(app.tree())
}
// output:
// 1
// vstack
//   hstack
//     text "Item 2"
//     spacer
//     button "Remove" #remove-2
//   button "Add"
```

`cx.send(.Remove(it.id))` builds a message with the row's id: the action holds the message, so each row's button removes its own item. The focus was on the button of the row that went, so nothing is focused afterwards; with keys, the second row's button stays the second row's element even though it moved up (without them it would take the first row's place, and with it the focus). `app.count(q)` counts what a query matches; `find` fails, printing the tree, unless it matches exactly one element.

A `vstack` of rows is cut off where the window ends. For more rows than fit, put them in `scroll_view { … }`, which the wheel, the keys and its scroll bar scroll; for many, use `list(self.items, (it) => it.id) { (it) => row(it) }.row_height(32)`, which builds only the rows on screen (100,000 items cost what 1,000 do) and selects rows through a binding: `.selection(cx.bind(self.selected, Msg.Select))`, with the key's text as the value ([[Language/UI-library#lists]]). Rows whose content differs in height (a title and a wrapped note) take `.row_height(estimated: 48)` instead: each row is measured as it is built, 48 points the guess for the rest, and the rows shown stay put while those above them are measured.

Rows can be dragged: `.draggable("task", it.id)` on a row and `.drop_target(accepts: (p) => p.kind == "task", on_drop: (p, at) => cx.send(Msg.Move(p.text, i)))` on the place it goes make a drop a message like any other (`examples/ui_todo.my` reorders its rows so; the id is data, not a name: `by.payload("3")` finds the row in a test, and `.accessibility_label` names it for a screen reader); a list reorders its own with `.reorderable(on_move: (key, to) => cx.send(Msg.Move(key, to)))`. For a window of several parts, `split { sidebar; detail }` puts a divider between two panes, `tabs(selection: b) { tab(v, "Title") { content } }` shows one of several, and `tree(roots, children, key) { (it) => row }` a list of nested items ([[Language/UI-library#drag-and-drop]], [[Language/UI-library#tabs-menus-and-dialogs]]).

## A view's own state

Some state belongs to a view and to nobody else: whether a disclosure is open, a title's draft while it is being edited, how many times a counter was pressed. The program never reads it, so it needs no field in the model, no message and no arm in `update`. A `view` declares it:

```myla
import ui
from ui import by, Model, Context, Job, View, Action, vstack, hstack, text, button, text_field

// A title that shows and hides a view: whether it does is its own.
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

// The title edited in place: whether it is edited and the draft are the
// view's, the saved title the program's (`save`).
view title_editor(title: str, save: (str) -> Action) {
    state editing = false
    state draft = ""

    body {
        if editing {
            hstack {
                text_field("Title", $draft).id("draft")
                button("Save") {
                    save(draft)
                    editing = false
                }
            }
        } else {
            button(title) {
                draft = title
                editing = true
            }
        }
    }
}

enum Msg { Rename(str) }

struct Notes {
    title: str,
    body: str,
}

impl Model<Msg, ()> for Notes {
    fun update(var self, msg: Msg, cx: Context<Msg, ()>) -> [Job] {
        match msg {
            Rename(t) => { self.title = t }
        }
        return []
    }

    fun body(self, cx: Context<Msg, ()>) -> View {
        return vstack(alignment: .Leading) {
            title_editor(self.title, (t) => cx.send(.Rename(t)))
            disclosure("Notes", text(self.body))
        }
    }
}

#main
async fun main() {
    var app = ui.test(Notes { title: "Shopping", body: "Buy milk" }, ())
    print(app.exists(by.text("Buy milk")))
    await app.press(by.label("> Notes"))
    print(app.exists(by.text("Buy milk")))
    await app.press(by.label("Shopping"))
    await app.type_into(by.id("draft"), " list")
    print(app.model().title)
    await app.press(by.label("Save"))
    print(app.model().title)
    print(app.state<bool>(by.label("v Notes"), "open") == Some(true))
}
// output:
// false
// true
// Shopping
// Shopping list
// true
```

- `view name(parameters) { … }` is a function that returns a `View`: it is called like one, `disclosure("Notes", text(…))`, with named arguments and defaults. `pub view` exports it.
- `state f = initial` declares a piece of the view's state; its type is its first value's, or written when that says none (`state items: [str] = []`). The first value may use the parameters (`state draft = title`), and counts only when the view first appears. A state's type must be one std.data.json encodes: numbers, `bool`, `str`, lists, `Option`, and your own structs and enums with `#derive(Json)`. A parameter and a state field can't share a name.
- `body { … }` builds the view: `let`s, then the view it shows (an `if` with every `else` too). In it, and in the view's helpers, a state field reads as a name. It can't be assigned there: the body only builds.
- An **action block** changes the state: `action { … }` is an `Action`, and a trailing block where an `Action` is expected is one too, after a button (`button("+") { n += 1 }`), a modifier (`.on_tap { … }`, `.shortcut("escape") { … }`) or named arguments (`alert_button("Delete", role: .Destructive) { … }`). Its code runs when the action fires. Its assignments to state (`=`, `+=`, `form.title = …`, `log.push(x)`) become one write of the view's state, and a read after an assignment in the block sees the new value. Its statements of type `Action` (`save(draft)`, `cx.send(…)`) fire after the write, in order, made with the values they had where they stand: `save(draft)` written after `draft = ""` would save the empty text, so an action that needs a value stands before the line that changes it.
- `$f` is a `Binding` to the state field `f`, for a control (`text_field("Title", $draft)`, `toggle("Done", $done)`, `.alert(…, is_presented: $asking)`); `$form.title` binds a field of a struct state. A binding that converts or does more is written by hand, with an action block in its `set`: `Binding { value: shown(kind), set: (s: str) => action { kind = parsed(s) } }`.
- `fun`s beside `body` are the view's helpers: they see its parameters and its state as the body does, and are called by their names (`row(item)`, or `row` as a function, `for_each(items, (it) => it.id, row)`); a helper can't have a state field's name.
- A write doesn't go through `update`: the window is matched again with the views it has, and `body` isn't asked. Two action blocks that fire in one event (an alert's button and its dismissal) both take: each changes the fields it assigns.
- A view's state lives as long as its element ([[#lists-and-identity]]): another key resets it, a list's row scrolled out of view forgets it, and a view that leaves the window starts again when it comes back. A `key k` line among the view's members keys its state by its parameters (`key task.path`: another task's view starts again); a caller's `.key(…)` works beside it, and either one changing starts the state again.
- The rule: what the program, a job or another view reads or sets goes in the model, through `cx.bind`; what only the view's own actions change is the view's state. It holds for every kind of a view's state: whether an overlay shows, a list's selection, a split's position and the focus are a binding where the program sets them, and the view's own otherwise. The focus is bound with `.focused(b)`: `text_field("Title", t).focused(cx.bind(self.editing, Msg.Edit))` takes the focus when `editing` turns true, so a field shown to be typed into needs no click first, and sets `editing` to false when the user moves on ([[Architecture/UI#state-the-program-may-set]] has an example with a key too). `examples/ui_todo.my` keeps its new item's draft in a view (`new_item`: Add sends `Msg.Add(text)` and empties the field, so the model hears only the text).
- In a test, read the state's effect in the window first (`exists`, `find`); `app.state<T>(query, "field")` reads a field of the nearest view's state around (or else inside) the element the query finds, `"view_name.field"` where another view's is nearer, and `app.set_state(query, "field", value)` starts a view in a state. A preview starts every view at its first values; a view whose state a preview should show takes that value as a parameter (`state open = starts_open`), or a model's preview starts it: `ui.preview(app, ()).set_state(by.label("> Notes"), "open", true)`.
- A view without state is a function: write it as `fun`, or as a `view` with only a `body`.
- The library has this disclosure ready, with a mark that turns, and read as open or closed by a screen reader: `disclosure("Notes") { text(self.body) }` ([[Language/UI-library#buttons-and-other-controls]]). The one above shows how such a view is made.

### What a view is made of: `local`

A `view` with state is a function around a *slot*, `local(name, initial) { (b) => view }`: a value its element keeps, as a list keeps a row's focus, and a `Binding` to it. The view's state fields are one struct, the slot's value; a read is `b.value.f`, an action block's write `b.set(…)` of a struct with the fields it changed. `local` is there to use directly for a one-off flag inside a function, where a declaration is too much:

```myla
import ui
from ui import by, Model, Context, Job, View, vstack, text, button, local

fun disclosure(title: str, content: View) -> View {
    return local("open", false) { (open) =>
        vstack(alignment: .Leading) {
            button(if open.value { "v " + title } else { "> " + title }, open.set(!open.value))
            if open.value {
                content
            }
        }
    }
}

struct Notes {
    body: str,
}

impl Model<(), ()> for Notes {
    fun update(var self, msg: (), cx: Context<(), ()>) -> [Job] {
        return []
    }

    fun body(self, cx: Context<(), ()>) -> View {
        return disclosure("Notes", text(self.body))
    }
}

#main
async fun main() {
    var app = ui.test(Notes { body: "Buy milk" }, ())
    print(app.exists(by.text("Buy milk")))
    await app.press(by.label("> Notes"))
    print(app.exists(by.text("Buy milk")))
    print(app.local<bool>(by.label("v Notes"), "open") == Some(true))
}
// output:
// false
// true
// true
```

`app.local<T>(query, name)` and `app.set_local(query, name, value)` read and start a slot by its name, and `Preview.set_local` starts one in a preview. A slot's write is the whole value, made from the one the view was built with: two writes of one event compose field by field.

## Changes that move

A list that is sorted, or a part that opens, is easier to follow when it moves. Wrap the action in `with_animation`, and everything the change moves goes there over a moment:

```myla
import ui
from ui import by, Model, Context, Job, View, vstack, text, button, for_each, with_animation

enum Msg { Sort }

struct Fruit {
    names: [str],
}

impl Model<Msg, ()> for Fruit {
    fun update(var self, msg: Msg, cx: Context<Msg, ()>) -> [Job] {
        self.names = self.names.sorted()
        return []
    }

    fun body(self, cx: Context<Msg, ()>) -> View {
        return vstack {
            button("Sort", with_animation(.EaseOut(0.3), cx.send(.Sort)))
            for_each(self.names, (n) => n) { (n) => text(n) }
        }
    }
}

#main
async fun main() {
    var app = ui.test(Fruit { names: ["Pears", "Apples"] }, ())
    await app.press(by.label("Sort"))
    print(app.tree())
}
// output:
// vstack
//   button "Sort" [focused]
//   text "Apples"
//   text "Pears"
```

- `.EaseOut(0.3)` is the curve and the time: 0.3 seconds, fast at first. `.Default` is a good choice when you have none; `.Spring(0.4, 0.3)` bounces a little.
- The rows need their key, the name here: it is how the library knows that "Pears" is the row that was at the top.
- The test sees the sorted list at once. Animations only change what is painted.

A view that comes or goes fades. `.transition(.Slide(.Top))` lets it slide in as well. `examples/ui_animation.my` shows it all in one window, and [[Language/UI-library#animation]] lists the curves and transitions.

## Background work: jobs

`update` never waits: it can't `await`, and it isn't async. Work that takes time (a file, the network, a timer) is a `Job` that `update` returns, which the framework runs as a task of its own; its result comes back as a message. `cx.perform(f, to)` runs the async function `f` and posts `to(result)`:

```myla
import ui
import std.task as task
from ui import by, Model, Context, Job, View, vstack, text, button

async fun fetch_quote(n: int) -> str {
    await task.sleep(20)
    return f"quote number {n}"
}

enum Msg {
    Fetch
    Got(str)
}

struct Quotes {
    quote: str,
    loading: bool,
    asked: int,
}

impl Model<Msg, ()> for Quotes {
    fun update(var self, msg: Msg, cx: Context<Msg, ()>) -> [Job] {
        match msg {
            Fetch => {
                self.loading = true
                self.asked += 1
                let n = self.asked
                return [cx.perform(async () => await fetch_quote(n), Msg.Got)]
            }
            Got(q) => {
                self.quote = q
                self.loading = false
            }
        }
        return []
    }

    fun body(self, cx: Context<Msg, ()>) -> View {
        return vstack {
            text(if self.loading { "Loading…" } else { self.quote })
            button("Another", cx.send(.Fetch))
                .disabled(self.loading)
        }
        .padding(16)
    }
}

#main
async fun main() {
    var app = ui.test(Quotes { quote: "none yet", loading: false, asked: 0 }, ())
    await app.press(by.label("Another"))
    print(app.find(by.role(ui.Role.Text)).label)
    print(app.find(by.label("Another")).disabled)
    await app.settle()
    print(app.find(by.role(ui.Role.Text)).label)
    print(app.find(by.label("Another")).disabled)
}
// output:
// Loading…
// true
// quote number 1
// false
```

- The job is an async closure; it captures what it needs as values (`n`), never the model. Every message meets the model as it is when it arrives.
- Under the test driver jobs run only in `settle()`, which runs them and applies the messages they post until none is left. In a window they start as soon as `update` returns, and the window stays responsive meanwhile.
- `job(f)` is a job without a result; `keyed_job(key, f)` first cancels the running job with the same key, so the latest wins (a search as the user types, a timer's next tick). Jobs are cancelled when the window closes.
- A job, a task or an actor that reports more than once uses a `Sender`: `let s = cx.sender(Msg.Progress)` in `update` (a `Sender<int>`: the variant's payload gives the type), then `await s.post(n)` from anywhere. `examples/ui_notes.my` saves through an actor that reports its progress this way.

A job that posts a message whose `update` asks for another job (a ticking clock) keeps `settle()` going for as long as it ticks. `await app.settle_for(10)` stops after ten messages, and `app.post(.Tick(now))` applies a message without a job; `examples/ui_timer.my` is tested with both.

### Dependencies

The second type argument of `Model<M, D>` is the program's dependencies: services the model uses but doesn't hold, such as a store, a clock or a client. `ui.run(model, deps)` and `ui.test(model, deps)` take them, and `update` reads them as `cx.deps`. The model stays plain data, and a test passes a fake:

```myla fragment
trait Clock {
    async fun now(self) -> int64
    async fun sleep(self, ms: int)
}

impl Model<Msg, any Clock> for Timer {
    fun update(var self, msg: Msg, cx: Context<Msg, any Clock>) -> [Job] {
        let clock = cx.deps
        …
    }
}

// the program: ui.run(timer(10), SystemClock {})
// a test:      ui.test(timer(2), FakeClock { ms: 0 })
```

`any Clock` holds a value of any type that implements the trait ([[Language/Methods-and-traits#trait-objects]]). The fake clock is an actor, so the model's jobs all read one clock. `examples/ui_timer.my` is the whole program. One with several services puts them in a struct, `struct Deps { clock: any Clock, store: any Store }`, and uses that as its second type argument.

## Themes and styles

A view names colours and fonts by their role, not their value: `.foreground(.Danger)`, `.background(.Surface)`, `.font(.Headline)`. The theme in the view's environment gives the values. `light()` is the default and `dark()` the other built-in one; `.theme(t)` sets one for everything inside a view, and `options().theme(t)` for the whole run. The colour roles are `Window`, `Surface`, `Control`, `Text`, `SecondaryText`, `Accent`, `OnAccent`, `Border`, `Separator`, `Danger`, `Success`, `Shadow` and `Clear`, and `Color.Rgb(r, g, b)` when a role won't do; the font roles `LargeTitle`, `Title`, `Headline`, `Body`, `Callout`, `Caption`, and `Font.Size(n)`. A headline is bold; `.bold()` makes any other text so. A theme is data: `theme_to_toml(dark())` writes one as TOML and `theme_from_toml(text)` reads it back.

The window's own background is the run's theme, so a model that switches themes fills the window with the root view (`examples/ui_settings.my`):

```myla fragment
return vstack { … }
    .fill(alignment: .TopLeading)
    .background(.Window)
    .theme(if self.dark { dark() } else { light() })
```

A **button style** is a function from the button's state to its look. `prominent` (the default) and `plain` are the framework's; a program writes its own the same way and sets it with `.button_style(f)` on a button or on a container, for every button inside:

```myla
import ui
from ui import by, Model, Context, Job, View, ButtonState, Color, vstack, text, button

fun pill(s: ButtonState) -> View {
    let fill = if s.pressed { Color.Accent } else if s.hovered { Color.Control } else { Color.Surface }
    return s.label
        .padding(h: 14, v: 6)
        .background(fill)
        .corner_radius(14)
        .border(if s.focused { Color.Accent } else { Color.Border })
        .opacity(if s.enabled { 1.0 } else { 0.4 })
}

enum Msg { Tap }

struct Taps {
    n: int,
}

impl Model<Msg, ()> for Taps {
    fun update(var self, msg: Msg, cx: Context<Msg, ()>) -> [Job] {
        self.n += 1
        return []
    }

    fun body(self, cx: Context<Msg, ()>) -> View {
        return vstack {
            text(f"{self.n} taps")
            button("Tap", cx.send(.Tap))
            button("Tap again", cx.send(.Tap))
        }
        .button_style(pill)
        .padding(16)
    }
}

#main
async fun main() {
    var app = ui.test(Taps { n: 0 }, ())
    await app.press(by.label("Tap"))
    await app.press(by.label("Tap again"))
    print(app.model().n)
    print(app.find(by.label("Tap")).rect)
}
// output:
// 2
// 128,98 64x32
```

`ButtonState` has the `label` (a view), `pressed`, `hovered`, `focused` and `enabled`. A style that needs the theme's values rather than its roles reads them with `with_env((env) => …)`, as `prominent` does.

## Menus, alerts and shortcuts

Things that appear above the window are modifiers on the view they belong to. An alert, a dialog, a sheet or a popover is open while a binding of the model is true, and closes by setting it to false (Escape, a button of the alert, a press outside a popover):

```myla fragment
button("Delete", cx.send(.Asking(true)))
    .alert("Delete the note?", "It can't be undone.", is_presented: cx.bind(self.asking, Msg.Asking)) {
        alert_button("Cancel", no_action(), role: .Cancel)
        alert_button("Delete", cx.send(.Delete), role: .Destructive)
    }
```

Where nothing but the view itself opens it, the flag can be the view's own state ([[#a-views-own-state]]), and the model needs neither the flag nor `Asking`:

```myla fragment
view asking_delete(delete: Action) {
    state asking = false

    body {
        button("Delete") { asking = true }
            .alert("Delete the note?", "It can't be undone.", is_presented: $asking) {
                alert_button("Cancel", no_action(), role: .Cancel)
                alert_button("Delete", delete, role: .Destructive)
            }
    }
}
```

Menus open by themselves: `menu_button("File") { item("New", cx.send(.New)).shortcut("ctrl+n"); separator(); submenu("Export") { … } }` from a button, `.context_menu() { item(…) }` from a secondary click (or the menu key) on a view, `.picker_style(menu_picker)` for a picker with many choices. `.shortcut("ctrl+s", cx.send(.Save))` on any view makes keys that work while it is shown, unless the focused control wants them (a text field keeps its ctrl+a); `cmd+` means ctrl on Linux and Windows. Commands bring it together: `command("save", "Save", cx.send(.Save)).shortcut("ctrl+s")` values, a list of which `.commands(list)` makes the window's shortcuts, `menu_from(list)` a menu, and `.command_palette(is_presented: …, commands: list)` a searchable palette. `.tooltip("Save the note")` shows a hint when the pointer rests on a view. In a test, `app.press(by.label("File"))` opens a menu, `app.press(by.label("New"))` presses an item, `app.secondary_press(q)` opens a context menu, `app.advance(600)` lets a tooltip show. `examples/ui_notes.my` asks before deleting and has a menu on its rows; [[Architecture/UI#overlays]] says how it all works.

## Testing it

There are two levels, and a program uses both:

- **`update` alone**, in a `#test` function: a model, a message, the model after. `context_for_tests()` gives a context nobody reads, for a model without dependencies.
- **Through the window**, with `ui.test`: what a user does (`press`, `type_into`, `key`, `hover`, `scroll`), what a user sees (`find`, `exists`, `count`, `tree()`), `settle()` for jobs.

```myla fragment
#test
fun incrementing_twice() {
    let cx: Context<Msg, ()> = context_for_tests()
    var c = Counter { count: 0 }
    let a = c.update(Msg.Increment, cx)
    let b = c.update(Msg.Increment, cx)
    assert(c.count == 2)
}

#test
async fun the_buttons_count() {
    var app = ui.test(Counter { count: 0 }, ()).size(200, 100)
    await app.press(by.label("+"))
    assert(app.exists(by.text("1")))
    assert(app.find(by.label("-")).focused == false)
}
```

`build/myla test counter.my` runs both, interpreted; `--native` runs them built. The queries are `by.id`, `by.label`, `by.text`, `by.role(Role.Button)` and `by.within(outer, inner)`; `find` gives a `Semantic`, whose `label`, `value`, `rect`, `disabled`, `focused`, `pressed` and `hovered` a test may check. A key is pressed with `await app.key(ui.Key.Tab)`. `.size(w, h)`, `.scale(k)` and `.theme(t)` set the driver's window.

**Pictures**: `app.expect_picture("pictures/counter.png")` compares the window's pixels with a PNG, whose path starts at the folder of the test's file. When they differ or the file is missing it fails and writes `counter.png.new.png` and a difference picture `counter.png.diff.png` beside it; `MYLA_PIN_PICTURES=1` accepts the new picture. Compare pictures in native tests (`myla test --native`): painting a frame interpreted takes seconds. A picture depends on the font: `ui.test(…).typeface(ui.carried())` draws with the one your window has, and `.font_file(path)` with your own.

**End to end**: the built program, started as a user starts it, in a process of its own. Every program that calls `ui.run` (or `run_with`, `run_on`, `run_titled`) has an automation server, off until `MYLA_UI_AUTOMATION` names a loopback port or a Unix socket; `ui.launch(program, args)` starts the program with it on and its window headless, and gives a `RemoteApp` with the driver's calls, `await`ed because each is a request to the other process. In a project's `tests/`, `test.program()` is the built program:

```myla fragment
import std.test as test
from std.test import expect
import ui
from ui import by

#test
async fun the_built_counter_counts() {
    var app = (await ui.launch(test.program(), [])).expect("the counter starts")
    defer {
        app.kill()
    }
    await app.press(by.label("+"))
    expect((await app.find(by.text("1"))).label == "1")
    print(await app.tree())
    expect(await app.close() == 0)
}
```

What changes: jobs run on their own, as in the program (there is no `model()`; check what the window shows, and `wait_for(q)` until it shows it, as `settle()` can't end while a job runs forever); `advance(ms)` moves a headless window's frame clock; `picture()` is a screenshot. A failed call ends the program first, with what it wrote on stderr in the message; `close()` closes the window as its user would and gives the exit status, after which `stdout()` has all the program printed. The protocol is JSON lines, so a script in any language can drive a program too ([[Architecture/UI/Automation-protocol]]).

**A session recorded as a test**: run the program with `MYLA_UI_RECORD_REQUESTS=session.jsonl` and use it; each press, drag, text typed into a field and key is written as the request a test would send, on the element found by its id or label (`{"press": {"by": "label", "text": "+"}}`), with a wait for that element before it. Such a recording replays at any window size (`await app.replay("session.jsonl")`), and `ui.record`'s `test_source` prints it as a test to keep and add expectations to:

```myla fragment
import std.fs as fs
from ui.record import test_source

fun main() {
    let rec = fs.read_to_string("session.jsonl").unwrap_or("")
    match test_source(rec, "a_recorded_session", "started()", ["from .launch import started"]) {
        Ok(src) => print(src)
        Err(why) => print(why)
    }
}
```

It prints a `#test` that starts the program with `started()` (from the imports you give), does each step with `RemoteApp`'s call (`await app.press(by.label("+"))`) after `wait_for` its element, and closes the window; what the session should have ended with is yours to add. An element without an id or a label of its own is found within one that has one; where none is, the press is recorded at its point, which replays only at the recording's size: give such elements an `.id`.

## Accessibility

A screen reader reads a window through its **semantic tree**, the same tree the tests query: each element's role, name, value and states. lib/ui fills it in by itself for what has text (a button's label, a toggle's, a field's placeholder), but not for what has none, and it can't know what a picture means. Three habits keep a window usable without a mouse or without sight:

- **Name what has no text.** An `image`, a `button_view` made of an icon, a slider: `.accessibility_label("Delete")` gives the name a screen reader says (and `by.label` finds). A field whose name is a text beside it gets the name too; its placeholder then becomes its description. `.accessibility_hint("Removes the task")` adds a description when the name isn't enough.
- **Hide decoration, announce changes.** `.accessibility_hidden()` leaves an ornament out of the tree (it is still drawn). `.live()` on a status line makes a screen reader say its new text when it changes; `cx.announce("Saved")`, returned from `update`, says something that isn't on screen.
- **Run the audit in a test.** `app.audit()` lists what an assistive tool would trip over: a control or an image without a name, text whose colour against what is under it is below 4.5:1 (3:1 for large text), something to press smaller than 24 by 24 points next to another, Tab going against the reading order. Each finding names its element by a query and says why. lib/ui's two themes pass it with every built-in style in every state; a theme of your own, or a colour you give a text yourself, is what it finds.

```myla
import ui
from ui import by, Model, Context, Job, View, vstack, hstack, text, button_view, circle

enum Msg { Add }

struct Cart {
    n: int,
}

impl Model<Msg, ()> for Cart {
    fun update(var self, msg: Msg, cx: Context<Msg, ()>) -> [Job] {
        self.n += 1
        return [cx.announce("Added")]
    }

    fun body(self, cx: Context<Msg, ()>) -> View {
        return vstack(spacing: 8) {
            text(f"{self.n} in the cart").live()
            hstack {
                button_view(circle().frame(width: 16, height: 16), cx.send(.Add))
                button_view(circle().frame(width: 16, height: 16), cx.send(.Add))
                    .accessibility_label("Add one")
            }
        }
        .padding(16)
    }
}

#main
async fun main() {
    var app = ui.test(Cart { n: 0 }, ())
    for f in app.audit() {
        print(f"{f.rule} {f.query}: {f.detail}")
    }
    await app.press(by.label("Add one"))
    for a in app.announcements() {
        print(a)
    }
}
// output:
// name element 4: a button without a name: give it .accessibility_label (or .accessibility_hidden for decoration)
// polite "Added"
// polite "1 in the cart"
```

The first button is found: a screen reader would say only "button". `app.audit()` in a project's own tests keeps it from coming back; `ui.launch`'s `RemoteApp` has `audit()` too.

The same tree reaches a screen reader without any code of the program's. Built for the browser (`--target wasm32-wasi`, on a page through `tools/wasm/window_host.mjs`, as the website's demos are), a window is a canvas, and lib/ui keeps invisible elements over it, one for each element of the tree, with its role, name and states, where the canvas draws it: the browser hands them to the system's screen reader, a text field is a real input field, and what the screen reader does to an element (press it, focus it, type into it) comes back to the program as the keyboard's would ([[Architecture/UI#the-browsers-mirror]]). So a name given with `.accessibility_label` is what a visitor of the page hears too. On Linux and Windows the window's tree goes to the system's own accessibility interface, which Orca, Narrator and NVDA read.

### Trying it with a screen reader on Linux

On Linux nothing needs to be written: a lib/ui program serves its window to the desktop's accessibility interface, AT-SPI2, by itself ([[Architecture/UI#the-at-spi2-bridge]]), and builds nothing for it until a screen reader or an inspector asks. To hear it, start Orca (GNOME's screen reader, `orca`, or Super+Alt+S in GNOME), run the program in its window (`build/myla run examples/ui_todo.my show`), and press Tab: Orca should say each control's name and role ("New item, entry", "Buy pears, check box, checked"), and the text typed into a field. To look at the tree instead of listening, Accerciser (`accerciser`, at-spi2-core's inspector) shows the program under its file's name with its window, the elements' roles, names, states and boxes, and can press a button through its actions.

This was checked with libatspi, the library Orca and Accerciser are built on. If nothing shows, the desktop may not run an accessibility bus (`gsettings set org.gnome.desktop.interface toolkit-accessibility true` turns it on in GNOME), and `MYLA_UI_ACCESSIBILITY=off` must not be set.

## Running it

To open a window, `main` calls `ui.run(model, deps)`, or `ui.run_with(model, deps, options, first)` to set the title, the size, the theme and the font:

```myla fragment
import ui

#main
async fun main() {
    let o = ui.options().title("Counter").size(240, 180).font_file("fonts/Inter.ttf")
    match await ui.run_with(Counter { count: 0 }, (), o, []) {
        Ok(end) => print(f"ended at {end.count}")
        Err(e) => print(f"no window: {e}")
    }
}
```

- `build/myla run counter.my` builds the program and runs it (`--stdlib lib` in a checkout, [[#before-you-start]]). On Linux the window is an X11 one; on Windows a user32 one ([[Language/Standard-library/Window]]). `run` returns when the window is closed, with the model as it ended.
- A program with something to save puts `.on_window_close(cx.send(.AskFirst), enabled: self.unsaved)` on its outermost view: the close button then sends the message instead, and `cx.close_window()`, returned from `update`, closes the window ([[Language/UI-library#before-the-window-closes]]).
- `build/myla interp counter.my` interprets it: the same behaviour, but each frame is painted by interpreted code, which takes seconds for a large window. Use it for tests that compare trees, `myla run` to look at the window.
- Without a font named, the run draws with the font the tools carry, Myla Mono (monospaced, with real bold and italics, Vietnamese, Greek and Cyrillic letters, and ligatures in code), so the window looks the same on every machine. `ui.options().font_file(path)` takes a file, `.face(f, bold: b)` parsed faces, `.font_family("DejaVu Sans")` a family of the system's fonts with its bold face. A character the font lacks, such as a Japanese one, is drawn with a font the system has ([[Language/UI-library#characters-the-font-lacks]]).
- `MYLA_WINDOW=headless` gives a window without a display; `MYLA_WINDOW_EVENTS=<file>` feeds it events, one a line (`key tab down`, `text Ada`, `button left down 40 30`). Such a run ends when its events are used up and no job runs. The examples use the same thing from their code (`window.headless`, `run_on`) to print a line when they're run without `show`.

The examples in `examples/` are whole programs to read next: `ui_counter.my`, `ui_todo.my` (a text field and a keyed list), `ui_converter.my` (fields bound both ways), `ui_settings.my` (sections, toggles, sliders, themes), `ui_animation.my` (moving rows, a part that opens, curves), `ui_timer.my` (a ticking job, a clock as a dependency) and `ui_notes.my` (master and detail, a store that saves in the background). Each runs headless without an argument and opens a window with `show` (`build/myla run examples/ui_notes.my show`). `examples/genbeya_lite/` is a project of a few thousand lines: a client for this repository's task board, built of components ([[Architecture/UI#components]]), with previews and integration tests.

## Previews

A function marked `#preview` is a picture an editor shows beside the code and redraws on each save: a view, or a whole model whose controls work ([[Language/Attributes-and-testing#preview]]):

```myla fragment
#preview("Counter at three", width: 240, height: 180)
fun three() -> ui.Preview {
    return ui.preview(Counter { count: 3 }, ())
}

#preview
fun big_number() -> View {
    return text("42").font(.LargeTitle)
}
```

It takes no parameters and returns a `View` or a `ui.Preview`; the title, `width:` and `height:` (points) and `scale:` are optional, and `.theme(ui.dark())` on a `Preview` fixes its theme. Nothing else changes: `myla run` and `myla test` ignore the attribute, and a test may call the function. `build/myla preview counter.my --list` lists a file's previews; the VS Code extension's panel runs `myla preview` and draws its frames ([[Getting-started#myla-preview]]). `examples/ui_counter.my`, `ui_todo.my` and `ui_settings.my` have some.

## Speaking more than one language

A program that speaks several languages keeps its words in catalogs, `locales/en-GB.ftl` and its siblings, and `myla i18n gen` turns them into a module of functions that make messages ([[Tutorial/Translating-a-program]] walks through it for a program without a window). In a window, a view takes a message wherever it takes a label, and shows it in the language of where it is placed:

```myla fragment
import msg

fun body(self, cx: Context<Msg, ()>) -> View {
    return vstack(spacing: 8) {
        text(msg.title())
        text(self.status)                               // a Message the model keeps
        button(msg.delete(), cx.send(.Delete))
        text(self.file_name).verbatim()                 // the user's: never translated
        with_env((e) => text(e.number(self.size)))     // 1,234.5 or 1'234.5
    }
    .messages(msg.DOMAIN, msg.catalog_for)
    .locale(self.lang)                                  // "": the system's language
}
```

Keep messages, not strings, in the model (`self.status = msg.files_deleted(n)`): when the user picks another language (`self.lang = "de-CH"` in `update`), the next frame shows everything in it, the status too. Where `update` needs a string (the clipboard, a file's name) `cx.text(m)` gives it.

Tests speak the reference locale unless they say otherwise, and find elements by message, so one test runs in every language:

```myla fragment
var app = ui.test(Files { … }, ()).locale("de-CH")
await app.press(by.message(msg.delete()))
assert(app.find(by.id("status")).label == "2 Dateien gelöscht")
let found = app.locale("qps").language_audit()     // words that aren't messages, text that doesn't fit
```

The pseudo-locale `qps` makes every message longer and bracketed: text a catalog didn't make shows at once, and so does text that won't fit once it is translated. In a language you ship, the finding `wrapped` is a button's label that takes a second line there and not in the reference: `app.locale("de-CH").language_audit().filter((f) => f.rule == "wrapped")`. A stepper's number, a slider's value and a progress bar's percentage are in the window's language by themselves, and a screen reader is told which language it is. Genbeya Lite speaks English, German, French, Italian and Vietnamese this way ([[Project/Genbeya-lite#languages]]).

## A title bar of your own

Until now the system drew the bar above your views. One option makes the library draw it, in the colours of your theme, with the window's title and its buttons:

```myla fragment
let o = ui.options().title("Notes").title_bar(.Drawn)
```

The space beside the title is a good place for something you always need, such as a search field. For that, ask for `.Own` instead of `.Drawn` and put a `title_bar` at the top of your `body`. It takes views as `hstack` does, and adds the window's buttons at its end:

```myla
import ui
from ui import by, Model, Context, Job, View, vstack, text, spacer, list, title_bar, window_title, text_field

struct Notes {
    all: [str],
    query: str,
}

impl Notes {
    fun found(self) -> [str] {
        return self.all.filter((n) => n.to_lower().contains(self.query.to_lower()))
    }
}

impl Model<str, ()> for Notes {
    fun update(var self, query: str, cx: Context<str, ()>) -> [Job] {
        self.query = query
        return []
    }

    fun body(self, cx: Context<str, ()>) -> View {
        return vstack(spacing: 0, alignment: .Leading) {
            title_bar {
                window_title()
                spacer()
                text_field("Search", cx.bind(self.query, (q) => q))
                    .frame(width: 160)
            }
            list(self.found(), (n) => n) { (n) => text(n).padding(h: 16, v: 0) }
        }
        .fill(alignment: .TopLeading)
        .background(.Window)
    }
}

fun some_notes() -> Notes {
    return Notes { all: ["Buy milk", "Call Ada", "Milk the goat", "Water the plants"], query: "" }
}

#main
async fun main() {
    // to show it: ui.run_with(some_notes(), (), ui.options().title("Notes").title_bar(.Own), [])
    var app = ui.test(some_notes(), ()).size(480, 200).title_bar(.Own, title: "Notes")
    await app.type_into(by.label("Search"), "milk")
    print(app.model().found().join(", "))
    await app.press(by.label("Maximise"))
    await app.press(by.label("Close"))
    for request in app.window_requests() { print(request) }
}
// output:
// Buy milk, Milk the goat
// maximize
// close
```

![The window: a bar with the title Notes, a search field holding "milk" and three window buttons, above a list of the two notes with milk in them](building-title-bar.png)

`window_title()` shows the title you gave the window, and `spacer()` pushes the field to the right. The field is an ordinary text field: it sends what is typed, and `body` lists the notes that match. You write nothing for moving the window: dragging the title or the empty part of the bar moves it, a double click there fills the screen, and the buttons do what they say. `app.window_requests()` tells a test what the window was asked to do.

In a web page the browser has its own bar, so yours shows only what you put into it. The bar's look, and buttons of your own for the window, are in [[Language/UI-library#your-own-title-bar]]. `examples/ui_title_bar.my` is a larger one with a menu in the bar.

## What isn't there yet

Sections with headers in lists, formats other than text on the clipboard, and text that runs from right to left (Arabic, Hebrew).
