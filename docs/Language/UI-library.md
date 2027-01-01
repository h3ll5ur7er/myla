# UI library

Build programs with a window: buttons, text fields, lists, menus, themes. You describe what the window shows, and the library draws it, handles mouse and keyboard, and updates it when your data changes. To learn it, start with the lesson [[Tutorial/Building-a-user-interface]]; this page is for looking things up.

```myla
import ui
from ui import by, Model, Context, Job, View, vstack, text, button

enum Msg { Add }

struct Counter { count: int }

impl Model<Msg, ()> for Counter {
    fun update(var self, msg: Msg, cx: Context<Msg, ()>) -> [Job] {
        match msg { .Add => { self.count += 1 } }
        return []
    }

    fun body(self, cx: Context<Msg, ()>) -> View {
        return vstack(spacing: 8) {
            text(f"Pressed {self.count} times")
            button("Press me", cx.send(.Add))
        }
        .padding(16)
    }
}

async fun main() {
    // a test presses the button; a real program calls `ui.run`
    var app = ui.test(Counter { count: 0 }, ())
    await app.press(by.label("Press me"))
    print(app.model().count)
}
// output:
// 1
```

- The **model** (`Counter`) is your data.
- **`body`** describes the window for the data as it is now.
- A **message** (`Msg`) says what the user did. **`update`** changes the data; it is the only place that may. Then `body` is asked again.

`import ui` makes everything on this page available. A folder `ui` or a file `ui.my` of your own program hides the library ([[Language/Modules#names-from-mylas-own-libraries]]).

The shorter examples below are views without a program around them.

[TOC]

## The program

### Open a window

```myla fragment
async fun main() {
    let o = ui.options().title("Counter").size(300, 200)
    let ended = await ui.run_with(Counter { count: 0 }, (), o, [])
    if let Err(e) = ended { print(f"no window: {e}") }
}
```

| Function (async) | Does |
| --- | --- |
| `run(model: S, deps: D) -> Result<S, WindowError>` | shows the model in a window until it is closed; gives the model as it was at the end |
| `run_with(model: S, deps: D, o: Options, first: [M]) -> Result<S, WindowError>` | the same with options; the messages in `first` are applied before the window appears |
| `run_on(model: S, deps: D, o: Options, first: [M], win: Window) -> (S, Window)` | in a window you have opened yourself ([[Language/Standard-library/Window]]) |
| `run_titled(model: S, deps: D, o: Options, first: [M], win: Window, title: (S) -> str) -> (S, Window)` | the same, with a title that follows the model |

`deps` is anything your model needs from outside, such as a database; `()` for nothing. `cx.deps` gives it back.

`options()` starts with the title "Myla", 480 by 320 points and the light theme. Its methods each give changed `Options`:

| Method | Sets |
| --- | --- |
| `title(t)`, `size(w: int, h: int)`, `theme(t: Theme)` | the title, the size in points, the [theme](#themes) |
| `system_frame(yes: bool = true)` | leaves the window's frame in the system's colours instead of the theme's |
| `title_bar(t: TitleBar)` | who draws the [title bar](#your-own-title-bar): `.System`, `.Drawn` or `.Own` |
| `font_family(name: str)`, `font_file(path: str)`, `typeface(tf: Typeface)`, `face(f: Font, bold: Option<Font> = None)` | the [font](#fonts) |
| `named_font(name: str, tf: Typeface)`, `font_folders(folders: [str])` | a font your [theme](#themes) names; where [missing characters and named fonts](#characters-the-font-lacks) are looked for |
| `motion(m: MotionSetting)` | whether animations run: `.Full`, else each change is at its end at once |
| `locale(tag: str)`, `messages(domain, make)` | the [language](#translation) |
| `bridge(f, listening: bool = false)` | an accessibility service of your own |

(The fields of `Options` are `title`, `width`, `height`, `theme`, `face`, `bold_face`, `font_path`, `family` and `system_frame`.)

### The model

A model implements `Model<M, D>`: `M` is the type of its messages, `D` that of its dependencies.

- `update(var self, msg: M, cx: Context<M, D>) -> [Job]` applies one message. It returns the background work to start, `[]` for none.
- `body(self, cx: Context<M, D>) -> View` describes the window.

Both get the `Context`, `cx`, which connects views and work to your messages:

| Method of `cx` | Gives |
| --- | --- |
| `send(m: M) -> Action` | an action that sends a message: for buttons and menus |
| `bind(value: T, to: (T) -> M) -> Binding<T>` | a value for a control, and the message for a new one: `cx.bind(self.name, Msg.Rename)` |
| `perform(f: async () -> T, to: (T) -> M, key: str = "") -> Job` | background work, whose result comes as a message; with a `key` it first stops the running work of the same key |
| `sender(f: (T) -> M) -> Sender<T>` | a way to send several messages from background work: `await s.post(x)` |
| `close_window() -> Job` | [closes the window](#before-the-window-closes) |
| `announce(text: str, how: Live = .Polite) -> Job` | something for a screen reader to say, such as "Saved" |
| `map(wrap: (C) -> M) -> Context<C, D>` | a context for a part of the program with messages of its own type |
| `text(l)`, `locale()`, `lang()` | the language now, see [Translation](#translation) |
| `poster()` | how the others deliver a message; rarely needed |

An **`Action`** is what a button, a menu item or a tap does. `cx.send(.Add)` makes one; `no_action()` does nothing; in a [view with state](#state-that-belongs-to-a-view), `action { … }` holds code.

### Background work

`update` must return quickly, because the window waits for it. Longer work goes into a `Job`:

```myla
import ui
from ui import by, Model, Context, Job, View, vstack, text, button
import std.task as task

enum Msg { Load, Loaded(str) }

struct Page { content: str }

async fun fetch() -> str {
    await task.sleep(10)       // a slow answer from somewhere
    return "42 new messages"
}

impl Model<Msg, ()> for Page {
    fun update(var self, msg: Msg, cx: Context<Msg, ()>) -> [Job] {
        match msg {
            .Load => {
                self.content = "loading …"
                return [cx.perform(fetch, Msg.Loaded)]
            }
            .Loaded(s) => { self.content = s }
        }
        return []
    }

    fun body(self, cx: Context<Msg, ()>) -> View {
        return vstack {
            text(self.content)
            button("Load", cx.send(.Load))
        }
    }
}

async fun main() {
    var app = ui.test(Page { content: "" }, ())
    await app.press(by.label("Load"))
    print(app.exists(by.text("loading …")))
    await app.settle()         // waits for the job
    print(app.exists(by.text("42 new messages")))
}
// output:
// true
// true
```

| Function | Makes |
| --- | --- |
| `cx.perform(f, to)` | a job with a result |
| `job(f: async () -> ()) -> Job` | a job without one |
| `keyed_job(key: str, f: async () -> ()) -> Job` | a job that first stops the running one with the same key: for a search while the user types |

### Before the window closes

The window closes when its close button is pressed. To ask first, put `.on_window_close(action, enabled: bool = true)` on a view: while it is enabled, the button does `action` instead. When everything is settled, return `cx.close_window()` from `update`.

```myla
import ui
from ui import by, Model, Context, Job, View, Event, vstack, text_field, button

enum Msg { Write(str), Close, Save, Discard }

struct Note { text: str, saved: str, asking: bool }

impl Model<Msg, ()> for Note {
    fun update(var self, msg: Msg, cx: Context<Msg, ()>) -> [Job] {
        match msg {
            .Write(s) => { self.text = s }
            .Close => { self.asking = true }
            .Save => {
                self.saved = self.text
                return [cx.close_window()]
            }
            .Discard => { return [cx.close_window()] }
        }
        return []
    }

    fun body(self, cx: Context<Msg, ()>) -> View {
        return vstack {
            text_field("Note", cx.bind(self.text, Msg.Write))
            if self.asking {
                button("Save", cx.send(.Save))
                button("Discard", cx.send(.Discard))
            }
        }
        .on_window_close(cx.send(.Close), enabled: self.text != self.saved)
    }
}

async fun main() {
    var app = ui.test(Note { text: "", saved: "", asking: false }, ())
    await app.type_into(by.label("Note"), "Buy milk")
    await app.send(Event.Close)
    print(app.is_closed())
    await app.press(by.label("Save"))
    print(app.is_closed())
}
// output:
// false
// true
```

`cx.close_window()` stops the jobs that still run. To save in the background, close when the message says that it is done.

### Bindings

A control such as a text field needs a value to show and something to do with a new one. A `Binding<T>` has both, as `value` and `set`.

| Function or method | Gives |
| --- | --- |
| `cx.bind(self.name, Msg.Rename)` | a binding to a field of the model |
| `$name` | a binding to the state of a [view](#state-that-belongs-to-a-view) |
| `constant(v: T) -> Binding<T>` | one that never changes, for a preview |
| `b.map(to: (T) -> U, back: (U, T) -> T) -> Binding<U>` | one seen as another type, for example a number as text; `back` also gets the old value, for input that doesn't fit |

A control never changes the model itself. If `update` ignores the message, the control shows the old value again.

## Layout

A `View` is a value: a text, a button, or a container with other views. Sizes are whole *points*; on most screens a point is a pixel, on sharp ones two.

```myla
from ui import View, vstack, hstack, text, spacer, divider

view order(name: str, price: str) {
    body {
        vstack(spacing: 4, alignment: .Leading) {
            hstack {
                text(name).font(.Headline)
                spacer()
                text(price)
            }
            divider()
            text("ready tomorrow").foreground(.SecondaryText)
        }
        .padding(12)
    }
}
```

The name is on the left, the price on the right, because the `spacer` takes all the room between them.

### Containers

The children stand in a block after the call. `if` and `for` work in it.

| Function | Arranges its children |
| --- | --- |
| `vstack(spacing: int = 8, alignment: HAlign = .Center)` | one under another; `.Leading`, `.Center` or `.Trailing` across |
| `hstack(spacing: int = 8, alignment: VAlign = .Center)` | side by side; `.Top`, `.Center` or `.Bottom`, or `.FirstBaseline`: large and small text on one line |
| `zstack(alignment: Alignment = .Center)` | on top of each other, the first at the back |
| `grid(columns: int = 2, spacing: int = 8)` | in rows of equally wide cells; for very many, see [`grid_list`](#grids-of-many-cells) |
| `group()` | not at all: they belong to the container around, and a modifier applies to each |

| Function | Is |
| --- | --- |
| `spacer(min: int = 0)` | room that grows as far as it can |
| `divider()` | a thin line across the stack |
| `empty()` | nothing |
| `for_each(items: [T], key: (T) -> K, row: (T) -> View)` | a view for each item; `key` says which row belongs to which item, so that focus and state stay with it when the order changes |

### Size and place

Modifiers are methods that give a changed view. **They apply in the order you write them**: `.padding(8).background(.Surface)` colours the padding too, `.background(.Surface).padding(8)` doesn't.

| Modifier | Does |
| --- | --- |
| `padding(all: int = 8, h:, v:, top:, leading:, bottom:, trailing:)` | room around the view: everywhere, left and right (`h`), above and below (`v`), or on one side |
| `frame(width:, height:, min_width:, max_width:, min_height:, max_height:, alignment: Alignment = .Center)` | a fixed size, or limits; `INFINITY` as a maximum takes all there is |
| `fill(alignment: Alignment = .Center)`, `fill_width(alignment: Alignment = .Center)` | as large, as wide as possible |
| `offset(x: int = 0, y: int = 0)` | drawn elsewhere, without moving the others |
| `overlay(alignment: Alignment = .Center) { … }` | something on top of the view, such as a badge |
| `baseline(at: int)` | in a row with `.FirstBaseline`: the view stands on the line `at` points below its top. Text and controls know theirs |
| `layout_priority(n: int)` | gets its room before views with a lower number |
| `hidden(yes: bool = true)` | invisible, but keeps its place |

`Alignment` has nine values: `TopLeading`, `Top`, `TopTrailing`, `Leading`, `Center`, `Trailing`, `BottomLeading`, `Bottom`, `BottomTrailing`.

### Scrolling

`scroll_view(axes: ScrollAxes = .Vertical, bars: bool = true, spacing: int = 8) { … }` shows a part of something larger. `ScrollAxes` is `Vertical`, `Horizontal` or `Both`. The mouse wheel, the bars and the arrow keys scroll; also when a button inside has the focus. A view that scrolls only sideways is as high as its content.

`.scroll_to(id: str)` on it brings the view with this `.id(…)` into sight whenever `id` changes. A view that gets the focus comes into sight by itself. For many rows, use a [list](#lists).

### Divided windows

`split(axis: Axis = .Horizontal, at: float = 0.5, keep: SplitKeep = .Ratio) { … }` puts two views side by side (`.Vertical`: one over the other) with a line between them that the user can drag:

```myla
from ui import View, split, list, text, SplitKeep

view mail(folders: [str], message: str) {
    body {
        split(at: 160.0, keep: SplitKeep.Leading) {
            list(folders, (f) => f, (f) => text(f)).frame(min_width: 100)
            text(message)
        }
    }
}
```

Neither part gets smaller than its own `.frame(min_width:)` says; without one, its content decides.

`keep` says what `at` means and what stays the same when the window grows: `Ratio` the proportion (0 to 1), `Leading` or `Trailing` the size of the first or second part in points. `.split_position(b: Binding<float>)` lets your program know and set the position. For three parts, put a split into a split.

## Text, pictures and shapes

| Function | Shows |
| --- | --- |
| `text(s)` | text; it breaks into lines where the room ends |
| `image(img: Image8)` | a picture ([[Language/Standard-library/Image]]), one pixel for a point |
| `image(img).resizable(fit: ImageFit = .Fit)` | the picture in the size it is given: whole (`.Fit`), covering the room and cut (`.Fill`), or distorted (`.Stretch`) |
| `label(title, icon: View)` | a text with a small picture before it |
| `rectangle()`, `rounded(radius: int)`, `capsule()`, `circle()` | a shape in the colour of the text, as large as there is room |
| `glyph(shape: GlyphShape)`, `mark(shape: MarkShape)` | small signs: `ChevronDown`, `ChevronRight`, `Check`; `Check`, `Minus`, `Plus` |

### Colour and font

```myla
from ui import View, vstack, text, circle

view status(ok: bool) {
    body {
        vstack {
            circle().foreground(if ok { .Success } else { .Danger }).frame(width: 12, height: 12)
            text(if ok { "all is well" } else { "no connection" }).font(.Caption)
        }
        .padding(12)
        .background(.Surface)
        .corner_radius(8)
        .shadow()
    }
}
```

| Modifier | Sets |
| --- | --- |
| `foreground(c: Color)` | the colour of text and shapes inside |
| `font(f: Font)` | the size and weight of text inside |
| `bold(yes: bool = true)` | bold text inside, or with `false` none |
| `line_limit(n: int)` | at most `n` lines; more is cut with `…` |
| `background(c: Color)`, `border(c: Color, width: int = 1)` | a colour behind, a line around |
| `corner_radius(r: int)` | round corners |
| `shadow(radius: int = 4, x: int = 0, y: int = 2, color: Color = .Shadow)` | a shadow |
| `opacity(x: float)` | see-through: 0.0 to 1.0 |
| `clipped()` | cuts off what sticks out |

**`Color`** names a role, so that it fits light and dark [themes](#themes): `Text`, `SecondaryText`, `Accent`, `OnAccent` (text on the accent colour), `Window`, `Surface` (cards), `Control`, `Border`, `Separator`, `Danger`, `Success`, `Shadow`, `Clear` (nothing). `Rgb(r, g, b)` and `Rgba(r, g, b, a)` are fixed colours, 0 to 255 each.

**`Font`** names a role too: `LargeTitle`, `Title`, `Headline`, `Body`, `Callout`, `Caption`, or `Size(points)`. A `Headline` is as large as the `Body` and bold; the others are regular, unless you write `.bold()` or your [theme](#themes) says otherwise.

### Text with several styles

`rich_text(spans: [Span], on_link: (str) -> Action) -> View` shows a paragraph of pieces with different looks. `span(text)` makes a piece; its methods change it:

```myla
from ui import View, rich_text, span

view hint() {
    body {
        rich_text([
            span("Press "),
            span("Save").bold(),
            span(" or type "),
            span("ctrl+s").monospaced().background(.Control),
        ])
    }
}
```

The methods of a `Span`: `bold()`, `italic()`, `underline()`, `strike()`, `monospaced()`, `code()`, `font(f: Font)`, `color(c: Color)`, `background(c: Color)`, `link(target: str, look: LinkLook)`. A click on a link fires `on_link(target)`.

The look of a link can be left out: it is then in the accent colour. `link_look()` makes one, and its methods change it: `color(c: Color)`, `strike()`, and `tooltip(text)` (a `str` or a message), shown when the pointer rests on the link and read by a screen reader.

```myla
from ui import View, rich_text, span, link_look

view broken() {
    body {
        rich_text([
            span("See "),
            span("the old page").link("old", link_look().color(.SecondaryText).strike().tooltip("This page is gone")),
        ])
    }
}
```

The user can select and copy rich text. `.selectable(false)` switches that off; `.selectable()` on a plain `text` switches it on.

### Markdown

`markdown(source: str, on_link: (str) -> Action, on_tick: (int) -> Action, link_style: (str) -> LinkLook, anchor: str) -> View` shows a whole page that scrolls: headings, lists, tables, code, quotes, links. Everything but the source can be left out.

- A click on a link fires `on_link(target)`; a click on a task box (`- [ ]`) fires `on_tick(line)`, with the number of its line.
- A link to a heading of the page scrolls to it by itself, and `on_link` isn't called: `[the keys](#the-keys)`, `[[#The keys]]` and the links of `[TOC]`. The heading's name after `#` is its text in lower case, with `-` for each space and without other punctuation; a second heading with the same text gets `-1`, a third `-2`. `on_link` gets a `#` target that names no heading.
- `[[target]]` and `[[target|text]]` are links to `target`.
- `link_style(target)` says how a link looks, as a `LinkLook`.
- `anchor` is the name of a heading to scroll to, without the `#`, for opening a page at a section. The page goes there each time `anchor` changes, so the reader can scroll away afterwards.

```myla
import ui
from ui import by, Model, Context, Job, View, LinkLook, link_look, markdown

struct Guide {
    opened: str,
}

fun look(target: str) -> LinkLook {
    return if target.contains("://") { link_look().tooltip(target) } else { link_look() }
}

impl Model<str, ()> for Guide {
    fun update(var self, msg: str, cx: Context<str, ()>) -> [Job] {
        self.opened = msg
        return []
    }

    fun body(self, cx: Context<str, ()>) -> View {
        let source = "# Guide\n\nSee [the site](https://example.org).\n\n## Keys\n\nEnter saves."
        return markdown(source, on_link: (target) => cx.send(target), link_style: look, anchor: "keys")
    }
}

#main
async fun main() {
    var app = ui.test(Guide { opened: "" }, ())
    await app.press(by.label("the site"))
    print(app.model().opened)
}
// output:
// https://example.org
```

`parse_markdown(source: str) -> [Block]` gives the page as data: a `Block` is `Heading(level, inlines)`, `Para(inlines)`, `Code(language, lines)`, `Quote(blocks)`, `List(ordered, start, items)`, `Rule`, `Table(aligns, rows)`, `Html(lines)` or `Toc`; an `Inline` is `Text`, `Emph`, `Strong`, `Strike`, `Code`, `Link` or `Wiki`; an `Item` of a list has `task`, `line` and `blocks`.

### Long pages of your own

`measured_rows(count: int, key: str, estimate: (int, float) -> float, build: (int) -> View, spacing: int = 0) -> View` scrolls through `count` rows of any height and builds only those in sight. `estimate(i, width)` guesses the height of a row that wasn't built yet. A new `key` means "other rows".

To let the user select text across such rows, use, from `ui.richtext`, `document_rows(count, key, estimate, build, doc: DocText, go: [(str, int)])`, which works the same way (`go` can be left out: each entry is a name and a row, and the row is brought to the top each time the name changes), and make the paragraphs with `paragraph_at(spans, on_link, row: int, para: int)`. A `DocText` gives the text of each row (`count`, and `paras(i)`: pairs of separator and text). A `TextPos` is a place in such a document (`row`, `para`, `at`), made by `text_pos`; `pos_less` compares two; `doc_between(d, a, b, limit)` gives the text between them.

## Buttons and other controls

```myla
from ui import View, vstack, text, toggle, slider, stepper, picker, button

view settings() {
    state wifi = true
    state volume = 0.5
    state copies = 1
    state size = "medium"

    body {
        vstack(alignment: .Leading) {
            toggle("Wi-Fi", $wifi)
            slider($volume)
            stepper("Copies", $copies, min: 1, max: 99)
            picker("Size", $size, ["small", "medium", "large"], (s) => s)
            button("Quiet") { volume = 0.0 }.disabled(volume == 0.0)
        }
    }
}
```

| Function | Is |
| --- | --- |
| `button(label, action: Action)` | a button; Enter and Space press it too |
| `button_view(label: View, action: Action)` | a button with any view on it, such as an icon |
| `link(title, action: Action)` | text that acts when clicked |
| `toggle(label, b: Binding<bool>)`, `checkbox(label, b: Binding<bool>)` | a switch, a box to tick |
| `slider(b: Binding<float>, min: float = 0.0, max: float = 1.0)` | a value between two limits, set by dragging |
| `stepper(label, b: Binding<int>, min:, max:, step: int = 1)` | a whole number with minus and plus |
| `picker(label, b: Binding<T>, choices: [T], title: (T) -> str)` | one of several choices |
| `progress(value: float, label = "")` | how much is done, 0.0 to 1.0 |
| `progress_indeterminate(label = "")` | "busy", when nobody knows how long |
| `disclosure(title, open: bool = false) { … }` | a title that shows and hides the views in its block |
| `disclosure_view(label: View, open: Binding<bool>) { … }` | the same with any view as its label; your program says whether it is open |

| Modifier | Does |
| --- | --- |
| `disabled(yes: bool = true)` | the controls inside don't react and look faded |
| `on_tap(a: Action)`, `on_double_click(a: Action)` | makes any view react to a click |
| `focused(b: Binding<bool>)` | gives the focus to the view when the binding becomes true, and tells when the user moves it |
| `on_focus_change(f: (bool) -> Action)` | does `f(true)` when the focus comes into the view and `f(false)` when it leaves, for example to check what was typed |
| `cursor(c: Cursor)` | the shape of the mouse pointer over it |
| `tooltip(text)` | a hint that appears when the pointer rests on it |

A disclosure remembers by itself whether it is open:

```myla
from ui import View, vstack, text, toggle, disclosure

view advanced() {
    state logs = false

    body {
        vstack(alignment: .Leading) {
            text("Network")
            disclosure("Advanced") {
                toggle("Write a log", $logs)
            }
        }
    }
}
```

While it is closed the views inside don't exist, so they forget what they kept for themselves.

A picker with many choices is better as a menu: `.picker_style(menu_picker)`. The menu opens over the picker, with the chosen entry where the picker shows it. To change how a control looks, see [Your own look](#your-own-look).

## Text input

```myla
from ui import View, vstack, text_field, secure_field, button, Action

view login(enter: (str, str) -> Action) {
    state name = ""
    state password = ""

    body {
        vstack {
            text_field("Name", $name)
            secure_field("Password", $password)
            button("Log in") { enter(name, password) }.disabled(name == "")
        }
        .on_submit { enter(name, password) }
    }
}
```

| Function | Is |
| --- | --- |
| `text_field(placeholder, b: Binding<str>)` | one line; the placeholder shows while it is empty |
| `secure_field(placeholder, b: Binding<str>)` | the same with dots, for passwords |
| `text_editor(b: Binding<str>, placeholder = "")` | many lines, with undo and redo |

`.on_submit(action: Action)` on a field, or around several, says what Enter does there: log in, add the item, search.

Up, Down, PgUp and PgDn in a field of one line are free for a [shortcut](#keys-and-commands) around it, for example to move through suggestions.

The usual keys work: arrows (with ctrl word by word), shift to select, Home, End, ctrl+A, ctrl+C, ctrl+X, ctrl+V; in an editor ctrl+Z and ctrl+Y. A double click selects a word, a secondary click opens a menu with Copy and Paste.

Vietnamese, Chinese, Japanese, Korean and other languages can be typed with the input method of the system. What it composes is underlined in the field, and your binding gets the text when it is finished. On Linux that is IBus or Fcitx 5; `MYLA_UI_INPUT_METHOD=off` in the environment switches it off.

Modifiers for a `text_editor`:

| Modifier | Does |
| --- | --- |
| `wraps(yes: bool = true)` | breaks long lines (the default), or scrolls sideways with `false` |
| `line_numbers(yes: bool = true)` | shows line numbers |
| `monospaced(yes: bool = true)` | gives every character the same width, for code |
| `read_only(yes: bool = true)` | lets the user select and copy, but not change |
| `keeps_indent(yes: bool = true)` | starts a new line as far in as the one before (the default) |
| `ligatures(on: bool = true)` | joins signs such as `->` where the font can |

In an editor, Tab writes spaces. Press Escape, then Tab, to move on to the next control.

## Lists

`list` shows any number of rows and builds only those in sight, so 100,000 rows are as fast as 100.

```myla
from ui import View, list, text

struct Person { id: int, name: str }

view people(all: [Person]) {
    state chosen = ""

    body {
        list(all, (p) => p.id, (p) => text(p.name)).selection($chosen)
    }
}
```

`list(items: [T], key: (T) -> K, row: (T) -> View) -> View` needs a **key** for each item, a value that belongs to the item and to no other: an id, not the position.

| Modifier of a list | Does |
| --- | --- |
| `selection(b: Binding<str>)` | one row can be chosen; the binding is its key as text |
| `selections(b: Binding<[str]>)` | several, with shift and ctrl |
| `row_height(h: int)` | the height of every row, if the default doesn't fit |
| `row_height(estimated: int)` | rows of different heights; the number is a guess for those not built yet |
| `separators(yes: bool = true)` | lines between the rows |
| `reorderable(on_move: (str, int) -> Action, kind: str = "row")` | the user can drag rows; `on_move(key, index)` says which row goes where |
| `scroll_to(id: str)` | brings the row with this key into sight |

Tab goes from the controls of one row to those of the next, also to rows that aren't in sight yet. Pressing a row of several chosen ones and dragging it leaves all of them chosen, so your program can move them together.

In a list whose rows can be chosen, typing chooses too: the next row whose first text starts with the letters, as in a file manager. Letters typed within a second belong together. Where a row's first text isn't its name, say the name with `.accessibility_label(name)`.

### Lists in sections

`sections` is a list whose rows come in groups, each under a header:

```myla
from ui import View, sections, section_header, text

struct Mail { id: int, subject: str }
struct Day { date: str, name: str, mails: [Mail] }

view inbox(days: [Day]) {
    state chosen = ""

    body {
        sections(days, (d) => d.date, (d) => d.mails, (m) => m.id, (d) => section_header(d.name)) { (m) =>
            text(m.subject)
        }
        .selection($chosen)
    }
}
```

`sections(groups: [G], id: (G) -> H, items: (G) -> [T], key: (T) -> K, header: (G) -> View, row: (T) -> View) -> View` takes the groups, what names a group, its items, and then what `list` takes, with the header's view before the row's. `section_header(title)` is the usual header; any view will do.

- A header can't be chosen, and the arrow keys and letters pass over it. A group without items shows its header.
- The header of the group at the top stays there while its rows scroll by, until the next one takes its place. `.sticky_headers(false)` turns that off.
- The modifiers of a list work. A header is as high as the rows; with `row_height(estimated:)` it has its own height.
- `.scroll_to("section:" + id)` brings a group's header into sight.
- `.reorderable_in_sections(on_move: (str, str, int) -> Action, kind: str = "row")` lets the user drag rows from group to group: `on_move(key, section, index)` gives the row, the group's id as text and the place in the group. (`index` of `reorderable` counts through all groups, so it can't tell the end of one from the start of the next.)

### Grids of many cells

`grid_list(items: [T], key: (T) -> K, columns: int, cell: (T) -> View) -> View` is a list with several items side by side, for example pictures. It builds only the cells in sight, and the arrow keys go in all four directions. The modifiers of a list work, except `reorderable` and `row_height(estimated:)`: all cells have one size.

```myla
from ui import View, grid_list, text

view colours(names: [str]) {
    state chosen = ""

    body {
        grid_list(names, (n) => n, 4, (n) => text(n)).row_height(60).selection($chosen)
    }
}
```

### Trees

`tree(roots: [T], children: (T) -> [T], key: (T) -> K, row: (T) -> View) -> View` is a list whose rows can be opened to show their children. `children` is asked only for open rows. All modifiers of a list work; `.expansion(b: Binding<[str]>)` lets your program know and set which rows are open.

```myla
from ui import View, tree, text

struct Folder { path: str, name: str }

view folders(top: [Folder], inside: (Folder) -> [Folder]) {
    state chosen = ""

    body {
        tree(top, inside, (f) => f.path, (f) => text(f.name)).selection($chosen)
    }
}
```

## Tabs, menus and dialogs

### Tabs

```myla
from ui import View, tabs, tab, text

view preferences() {
    state page = "general"

    body {
        tabs($page) {
            tab("general", "General", () => text("the general settings"))
            tab("keys", "Keyboard", () => text("the shortcuts"))
        }
    }
}
```

`tabs(selection: Binding<T>) { … }` shows a bar and the chosen page. `tab(value: T, title, content: () -> View) -> TabItem<T>` is one page. Only the chosen page exists: what the others kept (a scroll position, state of a view) is lost when you leave them.

### Menus

```myla
from ui import View, menu_button, item, separator, submenu, no_action, text

view file_menu() {
    state ask = false

    body {
        menu_button("File") {
            item("New", no_action()).shortcut("ctrl+n")
            submenu("Export") {
                item("As PDF", no_action())
                item("As text", no_action())
            }
            separator()
            item("Ask before closing") { ask = !ask }.checked(ask)
        }
    }
}
```

| Function or modifier | Is |
| --- | --- |
| `menu_button(label) { … }` | a button that opens a menu |
| `.context_menu() { … }` | a menu for a secondary click on the view (also the menu key, or shift+F10) |
| `.context_menu_of(() => [ … ])` | the same, its entries made only when it opens: for the rows of a long list. The keys of its entries are shown, but work only if a [shortcut](#keys-and-commands) says so too |
| `item(title, action: Action)` | an entry; `.checked(yes)` puts a check mark before it, `.disabled()` fades it |
| `separator()`, `submenu(title) { … }` | a line; an entry that opens another menu |

A menu that is longer than the window scrolls. A submenu stays open while the pointer is on its way to it, also across other entries.

### Dialogs

They are shown while a binding is true. The library sets it to false when the user closes them.

```myla
from ui import View, Action, button, alert_button, no_action

view asking_delete(delete: Action) {
    state asking = false

    body {
        button("Delete …") { asking = true }
            .alert("Delete the note?", "It can't be undone.", is_presented: $asking) {
                alert_button("Cancel", no_action(), role: .Cancel)
                alert_button("Delete", delete, role: .Destructive)
            }
    }
}
```

| Modifier | Shows |
| --- | --- |
| `alert(title, message, is_presented: Binding<bool>) { … }` | a question with buttons, one under the other when they don't fit side by side; without any, an OK |
| `dialog(is_presented: Binding<bool>) { … }`, `sheet(is_presented: Binding<bool>) { … }` | anything in the middle, or at the top, of the window; nothing else can be used meanwhile |
| `popover(is_presented: Binding<bool>, placement: Placement = .Below, takes_focus: bool = true) { … }` | something beside the view; a click elsewhere closes it |

`alert_button(title, action: Action, role: ButtonRole = .Normal) -> AlertButton`: `Default` is pressed by Enter, `Cancel` by Escape, `Destructive` is red. `Placement` is `Below`, `Above`, `Leading`, `Trailing`, `Over` (on the view itself), `Center` or `Top`.

A popover takes the keyboard when it opens. With `takes_focus: false` the text field it belongs to keeps it, so you can offer suggestions while someone types:

```myla
from ui import View, Binding, text_field, item, vstack

view fruit_field(all: [str]) {
    state name = ""
    state shut = false

    body {
        let found = all.filter((x) => name.len() > 0 && x.starts_with(name))
        text_field("Fruit", Binding { value: name, set: (s) => action { name = s; shut = false } })
            .popover(is_presented: Binding { value: found.len() > 0 && !shut, set: (open) => action { shut = !open } }, takes_focus: false) {
                vstack(spacing: 0) {
                    for x in found { item(x) { name = x; shut = true } }
                }
            }
    }
}
```

Up and Down pick one of the buttons or items in it, Enter takes the one picked, Escape closes it. While none is picked, Enter does what it does in the field. A click elsewhere closes it and also does what it does there.

### Keys and commands

`.shortcut(chord: str, action: Action)` on any view reacts to keys while the view is there. A chord is written `ctrl+s`, `ctrl+shift+p`, `f2`, `alt+enter`; `cmd+` is the platform's usual one (ctrl on Linux and Windows). A text field keeps the keys it needs itself.

`.focused_shortcut(chord: str, action: Action)` is the same, but the keys work only while the focus is inside the view, and before the same keys of any other view. So a field can have an Escape of its own, also in a dialog, which Escape would close otherwise:

```myla fragment
text_field("Title", $draft)
    .focused_shortcut("escape") { editing = false }
```

A `Command` is something your program can do, with a name and keys. One list of them serves as shortcuts, menu and search:

```myla
from ui import View, Action, vstack, text, menu_button, menu_from, command

view editor(save: Action, find: Action) {
    state searching = false

    body {
        let all = [
            command("save", "Save", save).shortcut("ctrl+s"),
            command("find", "Find …", find).shortcut("ctrl+f"),
        ]
        vstack {
            menu_button("Edit") { menu_from(all) }
            text("the document")
        }
        .command_palette(is_presented: $searching, commands: all)
        .shortcut("ctrl+shift+p", action { searching = true })
    }
}
```

| Function or modifier | Does |
| --- | --- |
| `command(id: str, title, action: Action) -> Command` | a command; `shortcut(chord)` and `enabled(yes: bool)` change it |
| `.commands(list: [Command])` | makes their keys work |
| `menu_from(list: [Command]) -> [View]` | them as menu items |
| `.command_palette(is_presented: Binding<bool>, commands: [Command])` | a window to search and run them; their keys work too |
| `edit_commands(e: Env) -> [Command]` | cut, copy, paste and select all for the text in use, for an Edit menu: `with_env((e) => menu_button("Edit") { menu_from(edit_commands(e)) })` |
| `copy_action(e: Env, text: str) -> Action` | puts a text on the clipboard |
| `parse_chord(text: str) -> Option<Chord>`, `chord_text(c: Chord) -> str` | a chord from text, and as a menu shows it |
| `fuzzy_score(query: str, text: str) -> int` | how well a text fits what was typed, as the palette counts it; -1 if it doesn't |

## State that belongs to a view

Whether a part is open, or a text while it is being edited, often interests nobody but the view. Declare it with `view`, and the model needs no field and no message for it:

```myla
from ui import View, vstack, text, button

view more(title: str, details: str) {
    state open = false

    body {
        vstack(alignment: .Leading) {
            button(title) { open = !open }
            if open { text(details) }
        }
    }
}
```

`more("Info", "…")` is then a function that gives a `View`.

| In a `view` | Is |
| --- | --- |
| `state name = value`, `state name: T = value` | a value the view keeps; the first value may use the parameters. `T` must have a JSON form ([[Language/Standard-library/Json]]) |
| `body { … }` | what is shown: `let`s, then a view |
| `fun helper(…) -> R { … }` | a function that sees the parameters and the state |
| `key expression` | another key means another view with fresh state: `key note.id` |
| `action { … }` | code that runs when something happens. Only here may state change. A block after `button(…)` or `.on_tap` is one |
| `$name`, `$form.title` | a `Binding` to the state, for a control |

- The state is kept as long as the view stays at its place. It is gone when the view disappears, also when a list's row scrolls far away.
- State that another part of the program must see belongs in the model.

Without a `view` declaration, `local(name: str, initial: T, build: (Binding<T>) -> View) -> View` gives a view one value: `local("open", false) { (open) => button("More", open.set(!open.value)) }`.

## Animation

A change is shown at once unless you ask for it to be animated. Then what moved slides to its new place, colours and sizes change over, and views that come or go fade.

Wrap the action that makes the change in `with_animation`:

```myla
from ui import View, vstack, text, button, with_animation

view more(title: str, details: str) {
    state open = false

    body {
        vstack(alignment: .Leading) {
            button(title) { with_animation(.EaseOut(0.2)) { open = !open } }
            if open {
                text(details).transition(.Slide(.Top))
            }
            text("What is below makes room.")
        }
    }
}
```

| To animate | Write |
| --- | --- |
| what an action changes | `with_animation(a: Animation, then: Action) -> Action`: `button("Sort", with_animation(.Default, cx.send(.Sort)))` |
| what a control changes through its binding | `toggle("Details", b.animation())`, or `b.animation(.Linear(0.5))` |
| what a message changes, whoever sent it | return `cx.animate(a: Animation = .Default)` from `update`, with your other jobs |
| one view, when a value changes | `.animation(a: Animation, value: v)` on the view; `v` is anything that can be a map's key |

`with_animation` and `cx.animate` animate everything in the window that the change moves. `.animation` animates only its view and what is inside, and there it wins.

| `Animation` | Goes |
| --- | --- |
| `.Default` | as `.EaseOut(0.2)` |
| `.Linear(seconds)` | at one speed |
| `.EaseIn(seconds)`, `.EaseOut(seconds)`, `.EaseInOut(seconds)` | slowly at the start, at the end, at both |
| `.Spring(seconds, bounce)` | like a spring; with a `bounce` from 0 to 1 it goes past the end and comes back |
| `.After(seconds, animation)` | the other, after a wait |

`a.at(t: float) -> float` says how much of the way is done after `t` seconds, `a.seconds() -> float` how long it takes.

`.transition(t: Transition, animation: Option<Animation> = None)` says how a view comes and goes:

| `Transition` | The view |
| --- | --- |
| `.Opacity` | fades; so does a view without a `.transition` |
| `.Slide(edge)` | fades and moves in from an `Edge` (`.Top`, `.Leading`, `.Bottom`, `.Trailing`), by its own size |
| `.Offset(x, y)` | fades and moves in from so many points away |
| `.Instant` | is there, or gone, at once |

With `animation: Some(a)` it comes and goes so in any change, animated or not.

- A change in the middle of another is no problem: everything goes on from where it is.
- Clicks, tests and screen readers see the end of the change from the start. A view that is fading out takes no clicks.
- A text gets its new words, size and line breaks at once; only its place and colour change over.
- Rows need a key (`for_each`, `list`) to move to their new place. Give a view that comes and goes beside others of its kind a `.transition(…)` or a `.key(…)`, so that it isn't taken for its neighbour.

Many people ask their system for less motion. Animations then show their end at once, and `with_env((e) => …)` finds `e.reduce_motion` true, for a view of yours that moves by itself. `options().motion(m: MotionSetting)` decides it for your program: `.System` (the default), `.Full`, `.Reduced`. The environment variable `MYLA_UI_MOTION`, `full` or `reduced`, goes before both.

Switches, checkboxes, pickers, progress bars, trees, dialogs, sheets, alerts and popovers of the library are animated already.

## Drag and drop

One view says what it carries, another what it takes:

```myla
from ui import View, Action, hstack, vstack, for_each, text, rounded

view board(open: [str], close: (str) -> Action) {
    body {
        hstack {
            vstack {
                for_each(open, (t) => t, (t) => text(t).draggable("task", t))
            }
            rounded(8).foreground(.Control).frame(width: 100, height: 100)
                .drop_target((d) => d.kind == "task", (d, at) => close(d.text))
        }
    }
}
```

| Modifier | Does |
| --- | --- |
| `draggable(kind: str, text: str)` | the view can be dragged; `kind` says what sort of thing it is, `text` which one |
| `drop_target(accepts: (DragPayload) -> bool, on_drop: (DragPayload, DropInfo) -> Action)` | the view takes what `accepts` agrees to |
| `reorderable(on_move, kind: str = "row")` | on a [list](#lists): its rows can be moved |
| `reorderable_in_sections(on_move, kind: str = "row")` | on a [list in sections](#lists-in-sections): its rows can be moved, also to another section |

A `DragPayload` has `kind` and `text`. A `DropInfo` has `x` and `y`, where it was dropped, and `index`, the place among the rows of a list in the target (-1 without one). If that list has sections, `section` is the id of the one it was dropped in and `index` the place there. It works from the keyboard too: Space picks up, the arrows choose, Space drops, Escape cancels.

For a look of your own while dragging, use `drag_source(kind, text, look: (DragState) -> View)` and `drop_zone(accepts, on_drop, look: (DropState) -> View)`. A `DragState` has `dragging`, `lifted` (the picture under the pointer) and `focused`; a `DropState` `active`, `over`, `accepts`, `index` and `payload` (what is being dragged), so that a target can say why it doesn't take it. The usual looks are `dimmed_while_dragged(v, s)` and `ringed_while_over(v, s)`. `drag_payload(kind, text)` makes a payload.

## Themes

A theme says how the roles look: which colour is `Accent`, how large `Title` is, how much room a button has. `light()` is the default, `dark()` the other one that comes with the library.

```myla fragment
let o = ui.options().theme(ui.dark())
```

`.theme(t)` on a view sets it for a part of the window; on the outermost view, the window's background follows. So a program can switch between light and dark while it runs. To make your own, change one, or read it from a file:

```myla
from ui import light, theme_to_toml, theme_from_toml

fun main() {
    var mine = light()
    mine.name = "mine"
    mine.colors.accent = "#b0261c"
    let text = theme_to_toml(mine)
    match theme_from_toml(text) {
        Ok(t) => print(t.colors.accent)
        Err(e) => print(e)
    }
}
// output:
// #b0261c
```

| Part of a `Theme` | Has |
| --- | --- |
| `colors: Colors` | a text such as `#b0261c` for each role: `window`, `surface`, `control`, `text`, `secondary_text`, `accent`, `on_accent`, `border`, `separator`, `danger`, `success`, `shadow` |
| `text: TextStyles` | sizes in points: `large_title`, `title`, `headline`, `body`, `callout`, `caption`; and `line_height`, a percentage |
| `weight: Weights` | how heavy each of these six is: 400 is regular, and from 600 on it is bold |
| `family: Families` | the font families `text` and `code` by name, see [Fonts](#fonts); `""` for the window's own |
| `spacing: Spacing` | `xs`, `s`, `m`, `l`, `xl` |
| `radius: Radii` | round corners: `control`, `card` |
| `control: ControlSizes` | `padding_h`, `padding_v`, `min_height`, `field_width` |

| Function or method | Gives |
| --- | --- |
| `theme_to_toml(t: Theme) -> str`, `theme_from_toml(text: str) -> Result<Theme, str>` | as TOML, and back; every key must be there, but the tables `[weight]` and `[family]` may be left out |
| `t.color(c: Color)`, `t.size_of(f: Font) -> int`, `t.weight_of(f: Font) -> int` | what a role is in this theme: a colour of [[Language/Standard-library/Image]], a size, a weight |
| `hex(s: str)` | the colour of a text such as `#b0261c`; magenta for a mistake |

The window's frame gets the theme's colours where the system allows it (`frame_colors_of(t)` says which). To draw the title bar as well, see [Your own title bar](#your-own-title-bar).

### What a view can ask

`with_env((e) => …)` makes a view that depends on where it stands. `e`, the `Env`, has the `theme`, the `scale` (pixels for a point), the `font`, the `foreground` colour, whether it is `disabled`, the `line_limit`, the [`window`](#the-window-as-a-view-sees-it), `reduce_motion` (less motion wanted, [[#animation]]), and `values`, your own: `.environment(name: str, value: str)` on a view sets one for everything inside. For a value of your own type, use `.environment_value(name: str, value: T)` and read it with `e.value<T>(name) -> Option<T>`; `T` needs a JSON form.

A size that must hold text should come from the font: `e.text_height(f: Font = .Body, lines: int = 1) -> int` and `e.text_width(s: str, f: Font = .Body) -> int` measure it in points.

`e.is_bold(f: Font) -> bool` says whether text of a style is bold there.

(Its other fields are for the library: `face`, `faces`, `code`, `bold`, `button_style`, `styles`, `axis`, `hidden`, `now`, `edit`.)

## Fonts

A program that names no font draws with Myla Mono (`CARRIED_FAMILY`), so it looks the same on every computer. It is a font of fixed width with real bold and italic letters, Latin (Vietnamese too), Greek and Cyrillic, and ligatures in code. It adds about 0.5 MB to a program.

```myla fragment
let system = ui.options().font_family("")            // the system's usual font
let named = ui.options().font_family("DejaVu Sans")  // one that is installed
let file = ui.options().font_file("fonts/Mine.ttf")
```

A name or file that isn't found leaves the font as it was.

A [theme](#themes) can name one family for text and another for code: Markdown's code, `span(…).code()` and `.monospaced()`, and a monospaced editor. `"Myla Mono"` is always there. Other names are fonts that your program brings, or installed ones:

```myla
import ui
from ui import light

fun main() {
    var t = light()
    t.family.text = "Prose"
    t.family.code = "Myla Mono"
    let prose = ui.carried()      // in a real program: the font you bring
    let o = ui.options().theme(t).named_font("Prose", prose)
    print(o.theme.family.text)
}
// output:
// Prose
```

### Characters the font lacks

Myla Mono has no Japanese, Chinese, Korean or Hebrew letters. When a window shows such a character for the first time, the library looks for an installed font that has it, and draws the character with that font from then on. A program that never needs one doesn't look. For Chinese characters the window's [language](#translation) decides whether the Chinese, the Japanese or the Korean form is preferred.

- **On a page** there are no installed fonts. Bring one: `ui.options().typeface(ui.carried().with_fallback([noto]))`, where `noto` is a font of [[Language/Standard-library/Font]]. The same works everywhere, and yours is asked first.
- **In a test**, and in a window that isn't shown, nothing is looked for, so that it gives the same result on every computer. `font_folders(["tests/fonts"])` names folders to look in.
- `ui.options().font_folders([])` switches the search off.
- Only TrueType fonts can be used (`.ttf`, `.ttc`). A character that no font has shows as a box.
- Hebrew and Arabic are drawn from left to right, so they can't be read as they should.

| Item | Is |
| --- | --- |
| `Typeface` | a family: `regular`, `bold`, `italic`, `bold_italic` (each may be missing and is then imitated), `monospaced`, `ligatures` |
| `typeface(regular, bold = None, italic = None, bold_italic = None, ligatures: [str] = ["calt"]) -> Typeface` | a family from fonts of [[Language/Standard-library/Font]] |
| `carried() -> Typeface`, `carried_regular()` | the font that comes with the library; keep it, making it takes a moment. `myla_mono()` in `ui.mylamono` is the same |
| `tf.with_fallback(faces: [Font]) -> Typeface` | the family with other fonts behind it, for the characters it lacks |
| `file_typeface(path: str) -> Option<Typeface>` | the family in a file (in `ui.app`) |
| `is_monospaced(f) -> bool` | whether all characters have the same width |
| `tf.styled(bold: bool, italic: bool) -> Drawn` | the font of a family for a style, and what has to be imitated: `index` (0 regular, 1 bold, 2 italic, 3 bold italic), `strike`, `slant` |
| `tf.face(index: int) -> Option<Font>`, `tf.has(index: int) -> bool` | the font of that number; whether the family has one |
| `tf.unpacked() -> Typeface`, `tf.is_packed(index: int) -> bool` | the family with every font decoded; whether one isn't yet. `carried()` leaves `bold`, `italic` and `bold_italic` empty until text needs them, so ask with `face` |

`.ligatures(on: bool = true)` on a view lets text join signs such as `->` or `!=`, or with `false` keeps code from doing so.

## Your own look

A *style* is a function that gets the state of a control and gives the view to show. Set it on the control or on anything around it:

```myla
from ui import View, ButtonState, vstack, button, no_action, focus_ring

fun round(s: ButtonState) -> View {
    let look = s.label
        .foreground(.OnAccent)
        .padding(h: 16, v: 6)
        .background(if s.pressed { .Text } else { .Accent })
        .corner_radius(20)
        .opacity(if s.enabled { 1.0 } else { 0.4 })
    return focus_ring(look, s.focused, 20)
}

view choices() {
    body {
        vstack {
            button("Yes", no_action())
            button("No", no_action())
        }
        .button_style(round)
    }
}
```

| Modifier | The function gets | Ready styles |
| --- | --- | --- |
| `button_style(f)` | `ButtonState`: `label`, `pressed`, `hovered`, `focused`, `enabled` | `prominent` (the default), `bordered`, `plain` |
| `toggle_style(f)` | `ToggleState`: also `on` | `switch_toggle` (the default), `checkbox_toggle` |
| `text_field_style(f)` | `TextFieldState`: `content` (the text with its caret), `focused`, `hovered`, `enabled`, `empty` | `rounded_field` (the default), `plain_field` |
| `text_editor_style(f)` | `TextEditorState`: the same and `editable` | `framed_editor` (the default), `plain_editor` |
| `slider_style(f)` | `SliderState`: `value`, `fraction` (0 to 1), `min`, `max` and the usual ones | `standard_slider` |
| `stepper_style(f)` | `StepperState`: `label`, `value`, `text`, `can_decrement`, `can_increment`, `decrement`, `increment` | `standard_stepper` |
| `picker_style(f)` | `PickerState`: `label`, `options`, `selected`, `choose` (an action for each) | `segmented_picker` (the default), `menu_picker` |
| `progress_style(f)` | `ProgressState`: `label`, `fraction` (`None` when unknown), `phase` | `bar_progress` |
| `link_style(f)` | `LinkState`: like a button's | `underlined_link` |
| `disclosure_style(f)` | `DisclosureState`: like a button's and `open`; it draws the title, not the views under it | `standard_disclosure` |
| `tab_style(f)` | `TabState`: `title`, `selected`, `hovered`, `pressed`, `focused` | `underlined_tab` |
| `menu_item_style(f)` | `MenuItemState`: `label`, `shortcut` (its keys as text), `checked`, `checks` (whether entries here keep room for a check mark), `submenu`, `highlighted`, `enabled` | `standard_menu_item` |
| `palette_row_style(f)` | the same, for a row of the command palette | `standard_menu_item` |
| `panel_style(f)` | `PanelState`: `content`, `kind` (`PanelKind`: `Popover`, `Dialog`, `Sheet`, `Alert`, `Palette`, `Menu`) | `standard_panel` |

Parts to build styles from:

| Function | Makes |
| --- | --- |
| `focus_ring(v: View, focused: bool, radius: int)` | room for the ring that shows the focus, and the ring |
| `faded(v: View, enabled: bool)` | the view, pale when it isn't enabled |
| `track(fraction: float, filled: View, rest: View, thumb: View)` | the parts of a slider or a progress bar |
| `mark(shape: MarkShape)` | a sign of lines: `Check`, `Minus`, `Plus`, `Cross`, `Square`, `Squares`, `Right`, `Down` |

Modifiers can be put into functions as well: `.through(f: (View) -> View)` applies one in a chain.

## Your own title bar

The system draws a title bar above your views. With one option the library draws it instead, in the look of your program:

```myla fragment
let o = ui.options().title("Notes").title_bar(.Drawn)
```

With `.Own` there is none until your views have one. A `title_bar` holds what you put into it, then the window's buttons:

```myla
import ui
from ui import by, Model, Context, Job, View, vstack, text, spacer, title_bar, window_title, text_field

struct Notes { query: str }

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
            }
            text("Buy milk").padding(16)
        }
        .fill(alignment: .TopLeading)
    }
}

#main
async fun main() {
    // to show it: ui.run_with(Notes { query: "" }, (), ui.options().title_bar(.Own), [])
    var app = ui.test(Notes { query: "" }, ()).size(480, 200).title_bar(.Own, title: "Notes")
    await app.press(by.label("Maximise"))
    await app.press(by.label("Close"))
    for request in app.window_requests() { print(request) }
}
// output:
// maximize
// close
```

The window behaves as every other one: dragging the bar moves it, a double click fills the screen, the edges resize it, a right click opens the system's menu where there is one. Buttons, fields and menus in the bar keep their clicks; plain text and empty space belong to the bar.

| Function | Shows |
| --- | --- |
| `title_bar(height: int = 40) { … }` | the bar. Without anything in it, the window's title |
| `window_title()` | the title of the window, on one line |
| `window_buttons()` | minimise, maximise or restore, and close, as far as they work here |
| `window_button(b: WindowButton)` | one of them: `.Minimize`, `.Maximize` or `.Close` |

Put `.moves_window()` on any other view to move the window by it.

Some systems insist on their own title bar, and in a web page the browser has it. Then the buttons and the title are left out, and a `title_bar` shows only what you put into it. GNOME on Wayland has none at all: there the library draws its own, also when you ask for `.System`, and makes the window as much larger, so your views get the size you asked for. (With `.Drawn` the bar is part of that size everywhere.)

### Its look

Two [styles](#your-own-look) draw it:

| Modifier | The function gets | Ready style |
| --- | --- | --- |
| `title_bar_style(f)` | `TitleBarState`: `content`, `buttons`, `height`, `active`, `maximized` | `standard_title_bar` |
| `window_button_style(f)` | `WindowButtonState`: `button`, `maximized`, `active`, `pressed`, `hovered`, `focused` | `standard_window_button` |

### The window, as a view sees it

`with_env((e) => …)` gives you `e.window`, a `WindowInfo`: its `title`, whether it is `active` (has the keyboard) and `maximized`, whether it is `framed` by somebody else, and `can_minimize` and `can_maximize`. `e.window.request(r)` is an action that asks for `.Minimize`, `.Maximize`, `.Restore` or `.Close`, for a menu item for example. It works under the system's title bar too.

## Accessibility

People who don't see the window use a screen reader, which reads out the controls and works them. Most of it happens by itself, because buttons, fields and lists tell what they are. Your part is to name what has no text:

```myla
from ui import View, button_view, glyph, no_action

view next() {
    body {
        button_view(glyph(.ChevronRight), no_action())
            .accessibility_label("Next page")
    }
}
```

| Modifier | Says |
| --- | --- |
| `accessibility_label(s)` | the name of a view: needed for pictures, for buttons without text, and for what can be dragged ("Move the task") |
| `accessibility_hint(s)` | more about it, read after the name |
| `accessibility_heading(level: int = 1)` | that it is a heading, 1 to 6 |
| `accessibility_hidden(yes: bool = true)` | that it is decoration, to be passed over |
| `live(how: Live = .Polite)` | that changes of its text should be read out: `Polite` when there is time, `Assertive` at once, `Off` |

`cx.announce("Saved")` reads something out that isn't shown.

Screen readers work with every program: Orca on Linux, Narrator and NVDA on Windows (there a field's text is read whole, not yet word by word). The environment variable `MYLA_UI_ACCESSIBILITY=off` switches that off. In a browser, the page gets hidden elements that a screen reader finds.

`app.audit()` in a [test](#testing) finds missing names, weak contrast and targets that are too small.

A bridge of your own to another service gets an `AccessPort` (see `Options.bridge`): the window as a `Snapshot`, each `Update` with its `Change`s, and it sends back `AccessRequest`s.

## Translation

Every label may be a text or a message of [[Language/Standard-library/I18n]], which the library shows in the language of the window. The lesson [[Tutorial/Translating-a-program]] shows the whole way.

| Modifier or method | Does |
| --- | --- |
| `Options.locale(tag: str)` | starts in this language; without it, in the system's |
| `Options.messages(domain: str, make)` | brings the translations: `catalog_for` of the module that `myla i18n gen` writes |
| `.locale(tag: str)`, `.locales(tags: [str])` | another language for a part of the window: the first of `tags` that there is |
| `.messages(domain: str, make)` | translations for a part of the window |
| `.verbatim(yes: bool = true)` | says that the text inside needs no translation: names, code |

To show numbers and dates in the language:

| In `body`, from `with_env((e) => …)` | In `update`, from `cx` | Gives |
| --- | --- | --- |
| `e.text_of(l)` | `cx.text(l)` | the text of a label |
| `e.locale()` | `cx.locale()` | the locale ([[Language/Standard-library/Locale]]) |
| `e.number(x, min_fraction:, max_fraction:)`, `e.integer(n)` | | a number |
| `e.date(t, style)`, `e.time_of_day(t, style)` | | a date, a time |
| | `cx.lang()` | the language with its translations, a `Lang`, for a job |

A function of yours that takes a label should accept both kinds: `fun card<L: Labelled>(title: L) -> View { return labelled(title, (s) => plain_text(s).font(.Title)) }`. `labelled_all(ls: [Label], build)` does it for several. A `Label` is `Plain(text)` or `Said(message)`.

A `Lang` has the methods `text(m)`, `text_of(l)`, `locale()`, `tag()`, `speaks(domain)`, `catalog(domain)`, `with_tags(tags)` and `with_messages(domain, make)`; `lang_of(tags)` makes one. The library's own words ("Copy", "Paste") are in `ui.messages`, whose domain is `UI_DOMAIN`.

## Testing

`ui.test(model, deps) -> TestApp` runs your program without a window. The test finds things as a user does, by their text, and presses them:

```myla
import ui
from ui import by, Model, Context, Job, View, vstack, text, text_field, button

enum Msg { Name(str), Greet }

struct Hello { name: str, greeting: str }

impl Model<Msg, ()> for Hello {
    fun update(var self, msg: Msg, cx: Context<Msg, ()>) -> [Job] {
        match msg {
            .Name(s) => { self.name = s }
            .Greet => { self.greeting = f"Hello, {self.name}!" }
        }
        return []
    }

    fun body(self, cx: Context<Msg, ()>) -> View {
        return vstack {
            text_field("Your name", cx.bind(self.name, Msg.Name))
            button("Greet", cx.send(.Greet)).disabled(self.name == "")
            text(self.greeting)
        }
    }
}

async fun main() {
    var app = ui.test(Hello { name: "", greeting: "" }, ())
    print(app.find(by.label("Greet")).disabled)
    await app.type_into(by.label("Your name"), "Ada")
    await app.press(by.label("Greet"))
    print(app.exists(by.text("Hello, Ada!")))
    print(app.tree())
}
// output:
// true
// true
// vstack
//   field "Your name" = "Ada"
//   button "Greet" [focused]
//   text "Hello, Ada!"
```

`tree()` writes everything the window shows, which helps when a test doesn't find something.

### Find

| Query | Fits |
| --- | --- |
| `by.label(s: str)` | the button, field or text with this name |
| `by.text(s: str)` | a text that shows it, or a field that holds it |
| `by.id(s: str)` | the view with `.id(s)` |
| `by.role(r: Role)` | everything of a kind: `Role.Button`, `Role.Row`, … |
| `by.within(outer: Query, inner: Query)` | `inner` inside `outer` |
| `by.message(m)`, `by.message_key(key: str)` | the label that comes from a message, in any language |
| `by.payload(s: str)` | what carries this when it is dragged |

| Method of `TestApp` | Gives |
| --- | --- |
| `find(q: Query) -> Semantic` | the one element that fits; the test fails for none or several |
| `exists(q: Query) -> bool`, `count(q: Query) -> int` | whether, how many |
| `tree() -> str`, `nodes() -> [Semantic]` | all elements, as text or as values |
| `model() -> S` | your data now |

What you can ask a `Semantic`: its `role`, `label`, `value`, `id`, `rect` (place and size), `disabled`, `focused`, `pressed`, `hovered`; `selection` and `selected` (positions and text of what is selected); `level`, `index` and `count` (of a heading or a row); `range` (`min`, `max`, `step`, `now` of a slider); `hint`, `live`, `message`, `lang`, `payload`; and the methods `has(s: AccessState)`, `states()`, `can(a: AccessAction)`, `actions()`.

`Role` is one of `Group`, `Text`, `Image`, `Shape`, `Button`, `Toggle`, `TextField`, `TextArea`, `Slider`, `Separator`, `Stepper`, `Picker`, `Progress`, `Link`, `ScrollView`, `List`, `Row`, `Menu`, `MenuItem`, `Dialog`, `Tooltip`, `Tab`, `TabList`.

### Act

These are async; write `await` before them.

| Method | Does |
| --- | --- |
| `press(q)`, `double_click(q)`, `triple_click(q)`, `clicks(q, n: int)`, `secondary_press(q)` | clicks |
| `press_at(x: float, y: float)` | clicks a point of the window, whatever is there |
| `press_and_hold(q)`, `release()`, `hover(q)` | presses without letting go; lets go; moves the pointer there |
| `type_into(q, s: str)` | clicks a field and types |
| `compose(text: str)`, `commit(text: str)` | what an input method shows before the text is typed, and what it types in the end |
| `key(k: Key, mods: Modifiers = no_modifiers())` | presses a key: `ui.Key.Tab`, `ui.modifiers(shift, ctrl, alt, meta)` |
| `scroll(q, dx: float, dy: float)` | turns the wheel |
| `drag(source: Query, to: Query)`, `drag_to_index(source, to, index: int)` | drags one thing onto another, or to a place in a list |
| `drag_over(source, to)`, `drag_over_index(source, to, index)`, `drop_held()` | the same in two steps, to look in between |
| `drag_points(x, y, tx, ty)`, `pointer_drag(x0, y0, x1, y1, steps:, n:, shift:)`, `pointer_to(x, y)` | from point to point |
| `settle()` | waits until all background work is done; jobs run only here |
| `settle_for(messages: int)` | the same for work that never ends, such as a clock: until it has sent this many messages |
| `act(q, a: AccessAction, text: str = "")` | does what a screen reader does: `.Press`, `.Toggle`, `.Increment`, `.Decrement`, `.Expand`, `.Collapse`, `.ShowMenu`, `.ScrollIntoView`, `.SetValue`, `.SetText`, `.Focus`, `.Select` |
| `send(e: Event)` | sends any event of a window, such as `ui.Event.Close` |

An action on an element goes to its middle, as a user's pointer would. If the pointer can't reach it there, because it is outside the window, scrolled away, or behind something else such as an open menu, the test fails and says what is in the way. Make the window larger with `size`, scroll with `scroll` or `act(q, .ScrollIntoView)`, or close what is open. To press outside an open menu on purpose, use `press_at`.

`post(m: M)` applies a message as if a job had sent it (not async).

`advance(ms: int)` moves the clock on, for tooltips and animations (not async). A test sees the end of an animated change at once; with `.motion(.Full)` on the driver, `advance` goes through it.

### Set up and look

| Method | Does |
| --- | --- |
| `size(w: int, h: int)`, `scale(k: float)`, `theme(th: Theme)` | the driver with another window; 320 by 240 points unless you change it |
| `face(f: Font, bold: Option<Font> = None)`, `font_file(path: str)`, `typeface(tf: Typeface)` | the driver with another [font](#fonts); a missing file fails the test. `typeface(ui.carried())` tests what your users see |
| `named_font(name: str, tf: Typeface)`, `font_folders(folders: [str])` | fonts for a theme's names and for [missing characters](#characters-the-font-lacks) |
| `locale(tag: str)`, `messages(domain, make)`, `lang_tag() -> str` | its language |
| `picture() -> Image8` | the window as a picture |
| `expect_picture(path: str)` | compares it with a PNG; `path` starts at the folder of the test's file (`pictures/settings.png`), wherever you run the test from. When they differ, the test fails and writes `….new.png` and `….diff.png`. Run it with `MYLA_PIN_PICTURES=1` to accept the new picture, and with `myla test --native`, which is much faster |
| `is_closed() -> bool` | whether the window has closed |
| `audit() -> [Finding]` | problems for people who use a screen reader or see badly; `findings_text(fs)` as text |
| `language_audit() -> [Finding]` | texts that aren't translated or don't fit |
| `announcements() -> [Announcement]` | what a screen reader was told to say |
| `shortcut_conflicts() -> [str]` | the same keys used twice |
| `selection(q) -> (int, int)`, `selected_text(q) -> str`, `rich_selection() -> str` | what is selected |
| `clipboard() -> str`, `set_clipboard(t: str)` (async), `clipboard_window()`, `share_clipboard(w: Window)` | the clipboard; one shared by two apps |
| `cursor() -> Cursor` | the shape of the pointer |
| `title_bar(t: TitleBar, title: str = "")` | the driver with a [title bar of your own](#your-own-title-bar) |
| `window_requests() -> [WindowRequest]` | what the title bar has asked of the window: `.Move`, `.Minimize`, …. `window_parts()` says which part of the window it covers |
| `state<T>(q, path: str) -> Option<T>`, `set_state<T>(q, path: str, v: T)` | a field of a `view`'s state: `"open"`, or `"more.open"` for the view `more` |
| `local<T>(q, name: str) -> Option<T>`, `set_local<T>(q, name: str, v: T)` | the same for `local` |
| `listen() -> AccessPort`, `advance_and_publish(ms: int)` | for testing an accessibility bridge |
| `fresh()` | brings the tree up to date; the others do it themselves |

A `Finding` has `rule`, `query`, `eid`, `role`, `rect` and `detail`, and prints as one line. An `Announcement` has `text`, `live` and `eid`.

To test `update` alone, call it with a context nobody reads: `context_for_tests()`, or `context_with(deps)` for a model with dependencies.

### The built program

`ui.launch(program: str, args: [str], env: [(str, str)] = [], window: bool = false, answer_ms: int = 30000) -> Result<RemoteApp, str>` (async) starts your built program and drives it from outside. In a project's `tests/`, `test.program()` is that program.

```myla fragment
#test
async fun the_built_program_counts() {
    var app = (await ui.launch(test.program(), [])).expect("started")
    await app.press(by.label("Press me"))
    await app.wait_for(by.text("Pressed 1 times"))
    expect_eq(await app.close(), 0)
}
```

A `RemoteApp` has the methods of a `TestApp` under the same names, all async: `tree`, `nodes`, `find`, `count`, `exists`, `press`, `double_click`, `triple_click`, `secondary_press`, `hover`, `press_and_hold`, `release`, `type_into`, `compose`, `commit`, `key`, `scroll`, `drag`, `advance`, `picture`, `expect_picture`, `audit`. And:

| Method | Does |
| --- | --- |
| `find_all(q) -> [Semantic]` | every element that fits |
| `wait_for(q, timeout_ms: int = 10000)`, `wait_gone(q, timeout_ms: int = 10000)` | waits until something is there, or gone |
| `settle(timeout_ms: int = 5000) -> bool` | waits until nothing is going on |
| `type_text(s: str)` | types where the focus is |
| `resize(w: int, h: int)`, `set_theme(name: str)`, `set_locale(tag: str)` | changes the window |
| `window_requests() -> [str]` | what a title bar of your own has asked of the window: `"move"`, `"minimize"`, … |
| `close() -> int`, `kill()` | closes the window and gives the exit status; ends the program at once |
| `stdout() -> str`, `stderr() -> str` | what it has written so far |
| `size() -> (int, int)`, `scale() -> float` | the window's size in points, and its scale |
| `replay(path: str) -> int`, `request(req: Json) -> Json` | repeats a recorded session; sends one request as JSON |

To record a session, start the program with `MYLA_UI_RECORD_REQUESTS=file`.

## Previews

A function marked `#preview` shows a view or a whole program in your editor, or with `myla preview file.my`, without starting the program ([[Language/Attributes-and-testing#preview]]).

```myla fragment
#preview
fun order_preview() -> View {
    return order("Tea", "4.50")
}
```

| Function or method | Gives |
| --- | --- |
| `preview(model: S, deps: D, title_bar: TitleBar = .System) -> Preview` | a whole program: controls and jobs work |
| `preview_with(model: S, deps: D, first: [M], title_bar: TitleBar = .System) -> Preview` | the same after some messages |
| `preview_view(v: View) -> Preview` | a view; a `#preview` that returns a `View` does this by itself |
| `theme(t: Theme)`, `size(w: int, h: int)`, `scale(k: float)` | the preview with this look or size |
| `set_state(q: Query, path: str, value: T)`, `set_local(q: Query, name: str, value: T)` | the preview with a view's state set, such as an open dialog |

(A `Preview` has the fields `theme`, `width`, `height`, `scale` and `run`; `SlotStart` is a state it starts with.)

## Pictures and layout without a program

| Function | Gives |
| --- | --- |
| `picture(v: View, width: int, height: int, e: Env) -> Image8` | a view as a picture |
| `layout_of(v: View, width: int, height: int, e: Env) -> [Node]`, `boxes(nodes: [Node]) -> [str]` | where everything in it goes; as text, `text 12,8 60x20` |

An `Env` comes from `env(theme, scale, face)` or `env_for(theme, scale, faces: Typeface)` in `ui.view`.

## Geometry

Positions and sizes that the library gives you are `float` points, `x` to the right and `y` down. Sizes, rectangles, positions in rich text and queries can be printed (they have a `format`).

| Type | Has |
| --- | --- |
| `Point` | `x`, `y` |
| `Size` | `width`, `height`; prints as `30x15` |
| `Rect` | `x`, `y`, `width`, `height`; prints as `12,21 60x20`. Methods: `max_x()`, `max_y()`, `center()`, `contains(x, y)`, `is_empty()`, `intersect(o)`, `union(o)`, `moved(dx, dy)`, `inset(i: Insets)`, `outset(d)`, `snapped(scale)` |
| `Insets` | `top`, `leading`, `bottom`, `trailing`; `horizontal()`, `vertical()` |
| `Proposal` | the `width` and `height` offered to a view, each an `Option`; `shrunk(dw, dh)` |

Made by `point(x, y)`, `size(width, height)`, `rect(x, y, width, height)`, `insets(all)`, `proposal(width, height)`, `exactly(s: Size)` and `ideal()`. `INFINITY` means "as much as there is". `num(x) -> str` writes a number of points. `aligned(outer, inner, fraction)`, `h_fraction(a)`, `v_fraction(a)` and `fractions(a)` calculate alignments.

## Leaving parts out

Some parts of the library are in every program although it may never use them. A project that needs a small program can turn them off, each by its name, in `myla.toml` or for one build with `--feature` ([[Language/Modules#parts-a-program-can-be-built-without]]):

```toml
[features]
ui.automation = false
```

| Feature | Without it | Smaller by (x86-64) |
| --- | --- | ---: |
| `ui.automation` | `ui.launch`, and tools that drive the program from outside, can't reach it. With `MYLA_UI_AUTOMATION` set the program says `not served` and goes on. `ui.test` and `myla preview` work as before | 170 to 190 KB |
| `ui.atspi` | Screen readers and other assistive tools can't read the program on Linux | about 290 KB |
| `ui.uia` | Screen readers can't read the program on Windows | about 75 KB, on Windows only |
| `ui.locale_de_ch`, `ui.locale_en_us`, `ui.locale_fr`, `ui.locale_fr_ch`, `ui.locale_it`, `ui.locale_it_ch`, `ui.locale_vi` | The library's own words (Cut, Copy, OK, …), and numbers and dates, are in British English there, unless the program brings that language itself | 85 KB for all seven when the program has no translations of its own, else 4 KB |

`fr_ch` and `it_ch` take most of their words from `fr` and `it`: leave those in when you keep the Swiss ones. In code each feature is a constant of `ui.features`: `AUTOMATION`, `ATSPI`, `UIA`, `LOCALE_DE_CH`, `LOCALE_EN_US`, `LOCALE_FR`, `LOCALE_FR_CH`, `LOCALE_IT`, `LOCALE_IT_CH`, `LOCALE_VI`.

Leave `ui.atspi` and `ui.uia` on in every program other people use: people who depend on a screen reader can't use it otherwise. Turning `ui.automation` off for a release only (`myla build --feature ui.automation=false`) keeps it for your tests.

## Where the names come from

`import ui` collects them from smaller modules, which can be imported alone (`from ui.theme import dark`):

| Module | Names |
| --- | --- |
| `ui.geometry` | `Size`, `Point`, `Rect`, `Insets`, `Proposal`, `HAlign`, `VAlign`, `Alignment`, `INFINITY` |
| `ui.theme` | `Color`, `Font`, `Theme`, `light`, `dark`, `theme_from_toml`, `theme_to_toml` |
| `ui.view` | `View`, `Action`, `Env`, `ButtonState`, `Role`, `AccessState`, `AccessAction`, `Live`, `ValueRange`, `Announcement`, `Axis`, `ImageFit`, `no_action`, `text`, `image`, the shapes, `spacer`, `divider`, `empty`, the stacks, `group`, `for_each`, `with_env`, `button`, `button_view`, `prominent`, `plain` |
| `ui.controls` | the other controls, their states and styles, `label`, `link`, `mark`, `track`, `focus_ring`, `faded` |
| `ui.scroll`, `ui.list`, `ui.containers` | `scroll_view`, `ScrollAxes`; `list`, `sections`, `section_header`, `grid`, `grid_list`; `split`, `SplitKeep`, `tabs`, `tab`, `TabItem`, `TabState`, `underlined_tab`, `tree` |
| `ui.textfield`, `ui.textarea` | `caret_x`, `offset_at`, `BLINK_NS`; `text_editor`, `framed_editor`, `plain_editor`, `TextEditorState` |
| `ui.richtext`, `ui.markdown` | `Span`, `span`, `LinkLook`, `link_look`, `rich_text`, `measured_rows`; `markdown`, `parse_markdown`, `Block`, `Inline`, `Item` |
| `ui.overlay`, `ui.menu` | `Placement`, `ButtonRole`, `AlertButton`, `alert_button`, `TOOLTIP_NS`, `PanelKind`, `PanelState`, `standard_panel`; `item`, `separator`, `submenu`, `menu_button`, `menu_picker`, `glyph`, `GlyphShape`, `MenuItemState`, `standard_menu_item` |
| `ui.shortcuts`, `ui.palette` | `Chord`, `Command`, `command`, `menu_from`, `parse_chord`, `chord_text`; `fuzzy_score` |
| `ui.motion` | `Animation`, `Transition`, `Edge`, `MotionSetting`, `with_animation` |
| `ui.binding`, `ui.local`, `ui.dnd` | `Binding`, `constant`; `local`; the types and functions of drag and drop |
| `ui.app` | `Model`, `Context`, `Job`, `Sender`, `Options`, `job`, `keyed_job`, `options`, `run`, `run_with`, `run_on`, `run_titled`, `context_for_tests`, `context_with` |
| `ui.fonts`, `ui.paint`, `ui.layout` | `Typeface`, `typeface`, `carried`, `CARRIED_FAMILY`; `picture`; `layout_of`, `boxes` |
| `ui.titlebar` | `TitleBar`, `WindowButton`, `WindowInfo`, `TitleBarState`, `WindowButtonState`, `title_bar`, `window_title`, `window_buttons`, `window_button`, `standard_title_bar`, `standard_window_button` |
| `ui.lang` | `Labelled`, `Label`, `Lang`, `labelled`, `labelled_all`, `plain_text`, `UI_DOMAIN` |
| `ui.test`, `ui.by`, `ui.audit`, `ui.remote` | `TestApp`, `test`, `TEST_FONT`; the queries, as `by`; `Finding`, `findings_text`; `RemoteApp`, `launch` |
| `ui.events`, `ui.access` | `Semantic`, `tree_text`; `Snapshot`, `Change`, `Update`, `AccessPort`, `AccessRequest` |
| `ui.preview` | `Preview`, `preview`, `preview_with`, `preview_view` |

`Key`, `Modifiers`, `modifiers`, `no_modifiers`, `Event`, `Cursor` and `WindowRequest` are those of [[Language/Standard-library/Window]].

A few more, for special cases: `caret_x(st, offset)` and `offset_at(st, x)` relate positions in a text field to points, and `word_at(t, at)` and `by_words(t, lo, hi, to)` tell what a double click selects; `BLINK_NS` is how long the caret blinks, `TOOLTIP_NS` how long the pointer must rest for a tooltip; `CLICK_NS` and `CLICK_SLOP` how close in time and place two clicks must be for a double click; `TEST_FONT` is the path of the font tests use.

## Pitfalls

- **Nothing happens when a button is pressed**: only `update` changes the model, and only for a message that was sent. Look whether the `match` in `update` handles it.
- **Changing `self` in `body`** isn't possible: `body` only describes. Send a message.
- **A row of a list keeps the wrong text or focus**: give rows a key that belongs to the item, not its position.
- **A slow computation in `update` freezes the window.** Return a job instead.
- **The background doesn't cover the padding**: modifiers apply in the order written. `.padding(…)` first, then `.background(…)`.
- **`vstack { }`** without anything is read as a struct literal. Write `vstack() { }`.
- **A row jumps instead of moving**, or its neighbour fades: it has no key, so it isn't known as the same row.
- **A test never sees the result of a job**: jobs run only in `await app.settle()`.
- **No screen**: under a test or on a server, use `ui.test`, which needs no window.

## See also

[[Tutorial/Building-a-user-interface]], [[Tutorial/Translating-a-program]], [[Language/Functions-and-closures#a-collecting-block]], [[Language/Standard-library/Window]], [[Language/Standard-library/Draw]].
