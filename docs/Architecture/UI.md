# UI

The declarative GUI framework in `lib/ui/`, pure Myla over [[Language/Standard-library/Window]], [[Language/Standard-library/Draw]] and [[Language/Standard-library/Font]] (round 9, [[MYLA-1182]] to [[MYLA-1186]]). A program describes its window as a value of one type, `View`, built by functions of its model; the framework keeps a retained tree beside it, lays it out, paints what changed and turns events into the program's messages. The plan it comes from is [[Project/GUI-plan]]; this page is what was built, and says where it stops. Every public function and type, by module, is on [[Language/UI-library]]; a reader's introduction is [[Tutorial/Building-a-user-interface]].

The owner's choices of 2026-12-02 hold: a model with messages (state local to a view comes later, with the type-erased storage it needs), the framework in `lib/ui` beside `lib/std`, functions in lower case, no primitive and no raw memory. Myla has no private fields yet ([[MYLA-433]]): every struct's fields can be read, and the ones marked *internal* below are not API and will become private.

`ui` is a library root beside `std` ([[MYLA-1181]]): a program writes `import ui` (the facade, `lib/ui/ui.my`) or `import ui.app as app`, and in a checkout passes `--stdlib lib` until a bootstrap has embedded the library. The framework's modules import each other relatively. Its tests are `tests/ui/*.my` (run by `tests/burn/test_ui.py` on both runners) and the `#test` cases of its modules; its examples are `examples/ui_counter.my`, `ui_todo.my`, `ui_converter.my`, `ui_settings.my`, `ui_timer.my` and `ui_notes.my`. The program under [[#testing]] is a tested one; the other blocks on this page are fragments of a program.

[TOC]

## The modules

| Module | Holds | Public |
| --- | --- | --- |
| `ui/geometry.my` | `Size`, `Point`, `Rect`, `Insets`, `Proposal`, the alignments | all |
| `ui/theme.my` | `Color` and `Font` (roles a view names), `Theme` (the tokens), `light()`, `dark()`, `theme_from_toml` | all |
| `ui/view.my` | `View`, `Kind`, `Mod`, `Action`, the leaves, containers and modifiers | the functions and methods; `View`'s fields are internal |
| `ui/layout.my` | `Env` (what flows down the tree), the layout engine, `Node` and `Op` (the display list) | `Env`; `layout_of(view, size, env)` for tests |
| `ui/element.my` | The element tree: identity across rebuilds, the state an element keeps | `Element`; internal otherwise |
| `ui/paint.my` | Painting a display list onto a `draw.Canvas` at the display's scale, damage | `picture(view, w, h, env)`; `Painter` and `damage` internal |
| `ui/events.my` | Hit testing, pressed and hover, focus and Tab, keys, the semantic tree | `Semantic`, `tree_text`; `Interaction` internal |
| `ui/app.my` | `Model<M, D>`, `Context<M, D>`, `Job`, `Sender<T>`, `run`, `run_with`, `run_on`, `Options`, `context_for_tests` | all but `Runtime` and `Input` |
| `ui/binding.my` | `Binding<T>`, `map`, `constant` | all |
| `ui/controls.my` | The controls ([[#controls]]): `toggle`, `checkbox`, `text_field`, `secure_field`, `slider`, `stepper`, `picker`, `progress`, `progress_indeterminate`, `label`, `link`; their states and styles; the layout helpers `track`, `overlay`, `mark` | all but `Ctl`, `Styles` and `Part` |
| `ui/textfield.my` | The text field's editing, caret, selection and scrolling ([[#the-text-field]]) | `caret_x`, `offset_at`, `BLINK_NS`; internal otherwise |
| `ui/test.my`, `ui/by.my` | The test driver and its queries | all |
| `ui/ui.my` | The facade: re-exports the public names, so a program needs one import | all |

## Views

```myla fragment
fun body(self, cx: Context<Msg, ()>) -> View {
    return vstack(spacing: 8, alignment: .Leading) {
        text(f"{self.name}: {self.count}")
            .font(.Title)
        hstack {
            button("-", cx.send(.Decrement))
            button("+", cx.send(.Increment))
        }
        if self.count > 9 {
            text("big").foreground(.Danger)
        }
        for_each(self.items, (it) => it.id) { (it) => text(it.name) }
    }
    .padding(16)
}
```

**One non-generic type** (D351, proposed). `View` is a struct: a `kind` (an enum: the leaf or container it is, with a container's children as `[View]`) and `mods`, the modifiers in the order they were applied, plus a few attributes (`key`, `id`, `on_tap`, `priority`) and `eid`, the identity the framework writes in (internal). A generic `View<M>` would make `text("x").font(f)` fail to infer `M` through the method chain ([[Project/GUI-plan#what-was-measured-and-tried]]); with one type nothing is inferred and every view function returns the same thing.

**Containers** take their children last, as `[View]`, so a trailing block collects them (D321) and the settings come first as named arguments (D317): `vstack(spacing: 8, alignment: .Leading) { … }`, `hstack(spacing: 8, alignment: .Center) { … }`, `zstack(alignment: .Center) { … }`, and with a list, `vstack(children: views)`. `group { … }` has no layout of its own: its children join the container it is in, each with the group's modifiers. `for_each(items, key) { (it) => row(it) }` is a group whose rows carry the key (`f"{key(it)}"`), for identity. An `if` without `else` and a `for` collect too, in a block and in a list literal (D316).

**Leaves**: `text(s)`, `image(img)` (an `Image8`, its pixels as points), `rectangle()`, `rounded(r)`, `capsule()`, `circle()`, `spacer(min: 0)`, `divider()`, `empty()`. The controls are `button(label, action)` (and `button_view(view, action)`) and those of [[#controls]].

**Modifiers** are methods that return a changed copy. Numbers of points are whole (`int`) at the API (D352): an integer literal never becomes a float in Myla, and `padding(8)` reads better than `padding(8.0)`; layout computes in `float`.

| Modifier | Applies to | Effect |
| --- | --- | --- |
| `padding(all)`, `padding(h:, v:)`, `padding(top:, leading:, bottom:, trailing:)` | the view (wraps) | Space around it |
| `frame(width:, height:, min_width:, max_width:, min_height:, max_height:, alignment:)` | wraps | A fixed or flexible frame; `INFINITY` as a maximum fills; `fill()`, `fill_width()` are `frame(max_width: INFINITY …)` |
| `background(color)`, `border(color, width:)`, `corner_radius(r)`, `shadow(radius:, x:, y:, color:)`, `opacity(x)`, `clipped()`, `offset(x:, y:)` | wraps | Drawn behind, over, or around what is inside, in the order written: `.background(.Surface).corner_radius(8)` rounds the background, `.corner_radius(8).background(.Surface)` doesn't |
| `hidden()` | the view | Keeps its place, draws nothing, takes no input |
| `font(f)`, `foreground(c)`, `disabled()`, `line_limit(n)`, `button_style(f)`, `toggle_style(f)`, `text_field_style(f)`, `slider_style(f)`, `stepper_style(f)`, `picker_style(f)`, `progress_style(f)`, `link_style(f)`, `theme(t)`, `environment(name, value)` | everything inside (inherits) | Sets a value of the environment for the subtree |
| `id(s)`, `key(s)`, `on_tap(action)`, `layout_priority(n)` | the view | Attributes: the test driver's id, identity among siblings, an action on a tap, a stack's order of offering space |

| `overlay(alignment:) { … }` | the view (wraps) | Views over it, placed in its box; its size stays its own |

A modifier that wraps sees the box of what is inside it; one that inherits doesn't change any box. `with_env((env) => view)` is a view made from the environment where it is placed: how a style reads the theme.

## Actions

A button can't hold the program's `Msg`, as `View` isn't generic. It holds an `Action`, a struct of an async closure the program's typed code made (D354, proposed):

```myla fragment
pub struct Action { fire: async () -> () }

impl<M, D> Context<M, D> {
    fun send(self, m: M) -> Action          // posts Input.Message(m) to the UI task's inbox
    fun sender<T>(self, f: (T) -> M) -> Sender<T>
    fun bind<T>(self, value: T, to: (T) -> M) -> Binding<T>
}
```

A variant with a payload is the function that builds it (D319), but a generic method's type argument isn't inferred from one: `cx.sender<int>(Msg.Progress)`, while `cx.bind(self.name, Msg.Rename)` works as the value fixes `T`.

`cx.send(msg)` captures the message and the inbox, a `task.Channel` (a handle whose copies reach one queue); firing it posts the message. The closure is async because a channel's `send` is ([[Project/GUI-plan/Concurrency#gaps-this-shows]]); only the UI task fires actions, from its loop. Every message meets the model as it is when it arrives, never as it was when the view was built.

## Identity and the element tree

Each frame `body` gives a new tree of views. The framework matches it with the last one (D353, proposed):

- A child with a `key` (set by `for_each` or `.key(k)`) is the element of the last frame's child with the same key and the same kind, wherever it moved among its siblings.
- A child without a key is the element of the last frame's unkeyed child at the same position among the unkeyed siblings, if that was the same kind.
- Otherwise it is a new element with a new number (`eid`), and the old one is gone with what it kept.

What an element keeps across rebuilds lives in the tree's state, by `eid`: its box (the last layout), whether it is pressed, hovered or focused, a text field's text and caret, and later scroll offsets. A view's kind is its *tag*: `text`, `vstack`, `button`… Inserting a row at the top of an unkeyed list gives every row below the element of the row above it (its focus and caret move with the position); with keys they stay with the item. A test shows both.

## Layout

SwiftUI's protocol (D352, proposed): the parent proposes a size, the child answers with the size it takes, the parent places it.

- `Proposal { width: Option<float>, height: Option<float> }`: `None` asks for the ideal size, a number is the space offered (`INFINITY`, 1e9, for as much as wanted).
- `size_of(view, proposal) -> Size` answers. Text wraps at the proposed width and measures through std.font (std.draw's bitmap font without one); a shape takes what it is offered (10 points for `None`); a spacer is flexible along its stack's axis; padding and frames adjust the proposal and the answer.
- **Stacks** offer the space left to their children in order of flexibility: each child is measured with the smallest and the largest proposal along the axis, the least flexible go first, each offered an equal share of what is left; a higher `layout_priority` goes before all lower ones. Children are aligned across the axis by the stack's alignment.
- `place(view, rect)` gives each element its box, in points from the window's top left, rounded to the device's pixels so edges stay sharp at every scale.
- Answers are kept per element and proposal within a layout, so a deep tree isn't measured three times per level.

Points are the unit; the window's scale (from its `Resize`) turns them into pixels when painting.

## Painting and damage

Placing a view also writes its *display list*: a flat list of `Node`s in painting order, each with its element, box, clip, the operations drawn before its children (`pre`: shadow, background, a pushed clip or layer, its own content) and after (`post`: border, popped clip). `Op` is plain data with `Eq` (`Fill`, `Stroke`, `Text`, `Image`, `Shadow`, `PushClip`, `PopClip`, `PushLayer`, `PopLayer`). A frame compares its nodes with the last frame's by element: a node whose operations changed damages its old and new bounds, a new or removed one its bounds. Only the damaged rectangles are cleared and repainted (`Canvas.clip_to`) and presented (`Window.present(img, damage)`); a test checks that a damaged repaint gives the picture a full one gives.

Text is laid out at the size times the scale and drawn through a `font.GlyphCache` with a size limit; layouts are cached by text, size and width.

## Events

The window's events go to the element tree, not to views:

- **Pointer**: the topmost node under the pointer that takes input (not hidden, not disabled, inside its clips) is hit. A press on a button marks it pressed and captures the pointer; the release over it fires its action. Moving marks the hovered element.
- **Focus**: buttons, toggles, text fields, sliders, steppers, pickers and links take focus, in the order they are drawn, unless disabled; Tab and shift+Tab move it, a click gives it. Enter and space fire the focused button or link or flip the toggle; the arrows, Home and End move a slider, a stepper or a picker; `Text` events and the editing keys go to the focused text field ([[#the-text-field]]). A control of `ui/controls.my` handles keys through `Handler.Keys`, a function from the key and the modifiers to actions.
- **The semantic tree**: each node's role (`Button`, `Text`, `TextField`, `Toggle`, `Slider`, `Stepper`, `Picker`, `Progress`, `Link`, `Image`, `Shape`, `Separator`, `Group`), label, value, states (disabled, focused, pressed, hovered, on) and box. What is inside a button, a toggle, a field, a slider, a link or a progress bar (its look) is left out; a stepper's minus and plus and a picker's segments stay, as a pointer operates them. Tests query it; accessibility will read it later.
- **The clock**: the runtime keeps the frame clock's time (each `Frame` event's, or the test driver's `advance`) and the earliest time at which something drawn by it changes (`wake`: a caret's next blink, an indeterminate progress bar's next frame). `tick(now)` rebuilds when that time comes, and the loop asks a window for frames while there is one.

## Controls

| Control | Value | Keys | Role and value in the tree |
| --- | --- | --- | --- |
| `button(label, action)` | an action | Enter, Space | `Button` |
| `toggle(label, b: Binding<bool>)`, `checkbox(label, b)` | on or off | Enter, Space | `Toggle`, `on`/`off` |
| `text_field(placeholder, b: Binding<str>)`, `secure_field(placeholder, b)` | text | editing ([[#the-text-field]]) | `TextField`, the text (a dot a cluster when secure) |
| `slider(b: Binding<float>, min:, max:)` | a number | arrows (a twentieth), Home, End | `Slider`, the number |
| `stepper(label, b: Binding<int>, min:, max:, step:)` | a whole number | arrows, Home, End; its minus and plus | `Stepper`, the number |
| `picker(label, b: Binding<T>, choices: [T]) { (c) => title }` | one of `choices` (`T: Eq`), as segments | arrows, Home, End; a segment | `Picker`, the chosen title |
| `progress(x, label:)`, `progress_indeterminate(label:)` | 0 to 1, or not known (animated) | none | `Progress`, `65%` or `busy` |
| `label(title, icon: View)` | an icon and a title | none | a group with its text |
| `link(title, action)` | an action | Enter, Space | `Link` |

Each takes `.disabled()`: it is drawn faded, takes no input and no focus. A checkbox is a toggle with the checkbox style, as in SwiftUI.

**Styles are functions of a control's state** (D357, proposed; [[Project/GUI-plan/Styling#control-styles]]). A control's look is not built in: matching asks the environment's style for it, a plain function from the control's state to a `View`, each frame:

| Modifier | State | Built in |
| --- | --- | --- |
| `button_style(f)` | `ButtonState { label, pressed, hovered, focused, enabled }` | `prominent` (the default), `bordered`, `plain` |
| `toggle_style(f)` | `ToggleState { label, on, pressed, hovered, focused, enabled }` | `switch_toggle`, `checkbox_toggle` |
| `text_field_style(f)` | `TextFieldState { content, focused, hovered, enabled, empty }` | `rounded_field`, `plain_field` |
| `slider_style(f)` | `SliderState { value, fraction, min, max, pressed, hovered, focused, enabled }` | `standard_slider` |
| `stepper_style(f)` | `StepperState { label, value, can_decrement, can_increment, decrement, increment, hovered, focused, enabled }` | `standard_stepper` |
| `picker_style(f)` | `PickerState { label, options, selected, choose, hovered, focused, enabled }` | `segmented_picker` |
| `progress_style(f)` | `ProgressState { label, fraction, phase }` | `bar_progress` |
| `link_style(f)` | `LinkState { label, pressed, hovered, focused, enabled }` | `underlined_link` |

The built-in styles are written with the public API, so a program can read one and copy it. A style set on a container applies to the controls inside, the innermost winning (the styles travel in the environment as one `Styles` value, which `Mod.Style` changes). A text field's style gets its text as `content`, a leaf that draws the text, its selection and its caret, and places it in its chrome; a stepper's gets the actions that step it and a picker's an action for each choice, for the parts it draws (`.on_tap(a)`). `focus_ring(v, focused, radius)` is the built-in styles' ring: 2 points of the accent colour 3 points around the control, its room kept when not focused, so that focus moves nothing; `faded(v, enabled)` their disabled look. `track(fraction, filled, rest, thumb)` lays out a slider's or a progress bar's parts, `mark(.Check)` (`.Minus`, `.Plus`) draws a mark with lines (`Op.Lines`).

```myla fragment
fun pill(s: ToggleState) -> View {
    return hstack {
        s.label
        spacer()
        text(if s.on { "ON" } else { "OFF" })
            .foreground(if s.on { .OnAccent } else { .Text })
            .padding(h: 10, v: 4)
            .background(if s.on { .Accent } else { .Control })
            .corner_radius(12)
    }
}

vstack {
    toggle("Wi-Fi", cx.bind(self.wifi, Msg.Wifi))
    checkbox("Remember me", cx.bind(self.remember, Msg.Remember))   // keeps its own style
}
.toggle_style(pill)
```

## The text field

`text_field` and `secure_field` keep, by element, the text typed, the caret and the selection's other end (byte offsets that stop at grapheme clusters), the sideways scroll, when the caret last moved, and where the text was last drawn (`FieldState`, D358, proposed). std.font's layout gives the positions: `caret` where the caret stands, `offset_at` where a click lands, `selection_rects` what a selection covers ([[Language/Standard-library/Font]]).

- **The pointer**: a press places the caret at the nearer side of the character under it and gives the field the focus; a drag selects from there; shift and a press extend the selection.
- **The keys**: the arrows move the caret by a cluster, with ctrl by a word (over the separators, then the word; a letter, a digit or `_` is a word's), with shift selecting; an arrow without shift collapses a selection to its side; Home and Up go to the start, End and Down to the end; ctrl+a selects all. Backspace and Delete remove the selection, else a cluster, with ctrl a word. Typed text replaces the selection; control characters (a tab, a line break) aren't typed, a field holding one line.
- **The caret** is a point wide, in the accent colour, shown only while the field has the focus and nothing is selected; it blinks on the frame clock, 530 ms shown and 530 ms hidden from the last edit or move (`BLINK_NS`), so a test controls it with `advance(ms)`. A blink repaints only the caret's damage.
- **Scrolling**: a text wider than the field scrolls sideways to keep the caret in view, and back when the text gets shorter, so no room is left empty at its end.
- **The program's value**: an edit fires the binding's action with the new text; the value the program gives back replaces the text only when it differs from both its last value and the text typed (a program that rejects or rewrites input), so the caret stays where it was while the model echoes what was typed.
- **The placeholder** shows while the text is empty, also with the focus. **A secure field** draws a dot a cluster (no font needed), its value in the tree is the dots, and ctrl with an arrow goes to its ends: it doesn't tell its words apart.

Not yet: copy, cut and paste (std.window has no clipboard, [[MYLA-1215]]; ctrl+c, x and v do nothing), double and triple clicks ([[MYLA-1216]]), an action on Enter ([[MYLA-1220]]), the I-beam cursor ([[MYLA-1219]]), input methods ([[MYLA-1044]]), more than one line.

## The app loop

```myla fragment
pub trait Model<M, D> {
    fun update(var self, msg: M, cx: Context<M, D>) -> [Job]
    fun body(self, cx: Context<M, D>) -> View
}

#main
async fun main() {
    let end = await ui.run(Counter { count: 0 }, ())
}
```

The contract (D354, proposed):

- **One UI task owns the model.** `run` opens a window, then loops in its task: it is the only code that calls `update` and `body`, lays out and paints. The model is a value there; nothing else can reach it.
- **One inbox**, an unbounded `task.Channel<Input<M>>`, takes the messages of actions, of senders and of jobs. The window's events are read by the same task, which drains the inbox after each event.
- **`update` never waits.** It returns `Job`s: `job(f)` runs the async closure `f` as a task of the run's `task.group`, `keyed_job(key, f)` first cancels the running job with that key (the latest wins), and `cx.perform(f, to_msg)` posts `f`'s result as a message. Jobs are cancelled when the window closes, and the group waits for them.
- **A rebuild and a frame only when something changed**: a message applied, an element's state changed (pressed, hover, focus, text), a resize. Then `body` runs once, the tree is matched, laid out, and the damaged rectangles painted on the next `Frame`.
- **Dependencies** are a third value beside the model and the message: `run(model, deps)`, read in `update` as `cx.deps`. Services stay out of the model, so the model stays plain data ([[Project/GUI-plan/Dependency-injection]]).
- **The environment** carries the theme, the scale, the font and the values a program sets with `.environment(name, value)` down the tree; `with_env` reads it.

**The loop sleeps until a window event, a frame due or a post** ([[MYLA-1190]], D361, proposed). `run` takes the window's waker ([[Language/Standard-library/Window#waking-a-window]]) into the context, and every post to the inbox wakes it after sending: an action's message, a sender's (from a job, a task beside the run or an actor), a `perform`'s result and a job's end. The window's wait then ends with `Event.Wake`, and the loop drains the inbox as after any event; wakes that come before it looks are one `Wake`, and none is lost. Nothing turns while nothing happens: a frame is asked for only when something changed, and a program whose jobs run for seconds uses no CPU meanwhile (measured under Xvfb: a 6 s job, 0.000 s of CPU and about a dozen system calls a second, against 2 % and 1,400 a second when the loop asked for a frame each turn). A headless window never waits: once its events are used up the loop waits on the inbox while jobs run, and ends once none runs and the inbox is empty.

## Testing

`ui.test(model, deps)` gives a driver over a headless window with the vendored test font ([[MYLA-1185]]):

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
    // the test driver: no window, the events a user makes
    var app = ui.test(Counter { count: 0 }, ())
    await app.press(by.label("+"))
    await app.press(by.label("+"))
    print(app.model().count)
    print(app.tree())
}
// output:
// 2
// vstack
//   text "2"
//   hstack
//     button "-"
//     button "+" [focused]
```

- Queries go through the semantic tree: `by.id`, `by.label`, `by.text`, `by.role`, `within(outer, inner)`; one that matches no node or several fails with the tree printed.
- Actions go through the events a user makes: `press` is a pointer press and release at the node's centre, `type_into` focuses a field and sends `Text`, `key`, `scroll`, `hover`.
- `settle()` runs the jobs `update` returned and applies the messages they post, until none runs and the inbox is empty; jobs run only there (D355, proposed), so a test decides when work happens. `advance(ms)` moves the test's frame clock and paints a frame: a caret's blink and an indeterminate progress bar follow it (no model reads time yet).
- A test app has no window: it works the run's state (`Runtime`) directly, the events it makes are the ones a window gives (`PointerMove`, `PointerButton`, `Key`, `Text`, `Scroll`), at the size and scale it was given (`.size(w, h)`, `.scale(k)`, `.theme(t)`).
- `tree()` is the semantic tree as text; `expect_picture(path)` compares the picture with the PNG at `path` (from where tests run, the repository's root), writes `<path>.new.png` and a difference picture `<path>.diff.png` when they differ or it is missing, and accepts with `MYLA_PIN_PICTURES=1`. Pictures are compared natively (`myla test --native`); under the interpreter tests compare trees and boxes.

## What it doesn't do yet

State local to a view, scroll views and lists ([[MYLA-1187]]), a menu-style picker and other popups ([[MYLA-1217]]), the clipboard ([[MYLA-1215]]), animation beyond the caret and the progress bar, the automation server, input methods, right-to-left text. See the tasks for what each step left.
