# UI library

The reference of `lib/ui`, the declarative UI framework: every public function, type, modifier and driver call, by module, read from the source (round 9, at `73b8fc72`). How to use it is [[Tutorial/Building-a-user-interface]]; how it works inside, and the decisions behind it (D351 to D355, proposed), [[Architecture/UI]].

`ui` is a library root beside `std` ([[MYLA-1181]]), not a module of it: `import ui` gives the facade (`lib/ui/ui.my`), which re-exports the public names of the modules below, so one import is enough; `import ui.app as app` or `from ui.view import text` reach a module directly. In a checkout where `lib/ui` changed since the last bootstrap, pass `--stdlib lib`. The framework is pure Myla over [[Language/Standard-library/Window]], [[Language/Standard-library/Draw]] and [[Language/Standard-library/Font]]: no primitive, no raw memory.

Myla has no private fields or functions yet ([[MYLA-433]]), so the modules' `pub` items include the framework's own machinery; [[#internal]] lists them, and they are no API. Every `pub` item of `lib/ui` is named on this page: `tests/burn/test_website.py` (`Reference`) fails when one is missing.

[TOC]

## What `import ui` gives

| From | Names |
| --- | --- |
| `ui.geometry` | `Size`, `Point`, `Rect`, `Insets`, `Proposal`, `HAlign`, `VAlign`, `Alignment`, `INFINITY` |
| `ui.theme` | `Color`, `Font`, `Theme`, `light`, `dark`, `theme_from_toml`, `theme_to_toml` |
| `ui.view` | `View`, `Action`, `Env`, `ButtonState`, `Role`, `no_action`, `text`, `image`, `rectangle`, `rounded`, `capsule`, `circle`, `spacer`, `divider`, `empty`, `vstack`, `hstack`, `zstack`, `group`, `for_each`, `with_env`, `button`, `button_view`, `prominent`, `plain` |
| `ui.controls` | `toggle`, `text_field`, `slider` |
| `ui.binding` | `Binding`, `constant` |
| `ui.app` | `Model`, `Context`, `Job`, `Sender`, `Options`, `job`, `keyed_job`, `options`, `run`, `run_with`, `run_on`, `context_for_tests` |
| `ui.paint` | `picture` |
| `ui.layout` | `layout_of`, `boxes` |
| `ui.events` | `Semantic`, `tree_text` |
| `ui.test` | `TestApp`, `test`, `TEST_FONT` |
| `ui.by` | the module itself, as `by` (`ui.by.label("+")`, or `from ui import by`) |

The driver's keys are std.window's: `from std.window import Key, modifiers` ([[MYLA-1242]]).

## Views: `ui.view`

A `View` is one non-generic value (D351): what it is (`kind`), the modifiers applied to it in order (`mods`), and a few attributes. Its fields are internal: build views with the functions and change them with the methods below. Numbers of points are whole (`int`) at the API (D352).

### Leaves

| Function | Does |
| --- | --- |
| `text(s: str) -> View` | Text in the environment's font and foreground, wrapped at the width it is offered |
| `image(img: Image8) -> View` | An image, a pixel to a point |
| `rectangle() -> View`, `rounded(radius: int) -> View`, `capsule() -> View`, `circle() -> View` | Shapes: they take the space they are offered and fill it with the foreground colour |
| `spacer(min: int = 0) -> View` | Flexible space along its stack's axis, at least `min` points |
| `divider() -> View` | A thin line across its stack |
| `empty() -> View` | Nothing: no size, no drawing |

### Containers

Children come last, as `[View]`, so a trailing block collects them (D321); settings come first, by name (D317). An `if` without `else` and a `for` collect too, in a block and in a list literal (D316).

| Function | Does |
| --- | --- |
| `vstack(spacing: int = 8, alignment: HAlign = .Center, children: [View] = []) -> View` | Children one under another, `spacing` points apart, aligned across |
| `hstack(spacing: int = 8, alignment: VAlign = .Center, children: [View] = []) -> View` | Children side by side, aligned down |
| `zstack(alignment: Alignment = .Center, children: [View] = []) -> View` | Children over one another, the first at the back |
| `group(children: [View] = []) -> View` | Children that join the container the group is in, each with the group's modifiers |
| `for_each<T, K: Format>(items: [T], key: (T) -> K, row: (T) -> View) -> View` | A group with a row for each item, keyed by `f"{key(it)}"` for identity (D353) |
| `with_env(f: (Env) -> View) -> View` | A view made from the environment where it is placed: how a style reads the theme |

### Buttons and their styles

| Item | Does |
| --- | --- |
| `button(label: str, action: Action) -> View` | A button with a text label; a press and release over it, or Enter or space while it has the focus, fires `action` |
| `button_view(label: View, action: Action) -> View` | A button with any view as its label (its label for queries is the view's text, joined: `text_content`) |
| `struct ButtonState { label: View, pressed: bool, hovered: bool, focused: bool, enabled: bool }` | What a button style is given |
| `prominent(s: ButtonState) -> View` | The default style: the label on the accent colour, rounded; darker pressed, lighter hovered, ringed focused, faded disabled |
| `plain(s: ButtonState) -> View` | The label in the accent colour, no background |
| `struct Action { fire: async () -> () }` | What a button holds: an async closure the program's typed code made (`cx.send(m)`), fired only by the UI task (D354) |
| `no_action() -> Action` | An action that does nothing |

`toggle`, `text_field` and `slider` are in [[#controls-uicontrols]].

### Modifiers

Methods of `View`, each returning a changed copy. Those that wrap see the box of what is inside them and apply in the order written; those that inherit set a value of the environment for everything inside.

| Method | Kind | Does |
| --- | --- | --- |
| `padding(all: int = 8, h: int = -1, v: int = -1, top: int = -1, leading: int = -1, bottom: int = -1, trailing: int = -1)` | wraps | Space around the view: `all`, or `h` across and `v` down, or each side; a side not given takes the more general value |
| `frame(width: int = -1, height: int = -1, min_width: int = -1, max_width: int = -1, min_height: int = -1, max_height: int = -1, alignment: Alignment = .Center)` | wraps | A fixed or flexible frame, the view placed in it by `alignment`; `INFINITY` as a maximum takes all the space offered |
| `fill(alignment: Alignment = .Center)` | wraps | `frame(max_width: INFINITY, max_height: INFINITY, alignment:)` |
| `fill_width(alignment: Alignment = .Center)` | wraps | `frame(max_width: INFINITY, alignment:)` |
| `background(c: Color)` | wraps | A fill behind the view's box |
| `border(c: Color, width: int = 1)` | wraps | A line around the box |
| `corner_radius(r: int)` | wraps | Rounds what is inside (its background) and clips it |
| `shadow(radius: int = 4, x: int = 0, y: int = 2, color: Color = .Shadow)` | wraps | A blurred shadow of the box, moved by `x` and `y` |
| `opacity(x: float)` | wraps | Drawn at `x` (0.0 to 1.0) |
| `clipped()` | wraps | Nothing inside drawn outside the box |
| `offset(x: int = 0, y: int = 0)` | wraps | Drawn moved; the layout doesn't see it |
| `hidden(yes: bool = true)` | the view | Keeps its place, draws nothing, takes no input |
| `font(f: Font)` | inherits | The text style inside |
| `foreground(c: Color)` | inherits | The colour of text and shapes inside |
| `disabled(yes: bool = true)` | inherits | The controls inside take no input (by pointer; see [[MYLA-1245]]) and show it |
| `line_limit(n: int)` | inherits | Text inside wraps to at most `n` lines, the last cut with an ellipsis |
| `button_style(f: (ButtonState) -> View)` | inherits | The style of the buttons inside |
| `theme(t: Theme)` | inherits | The theme inside (the window's own background stays the run's, [[MYLA-1244]]) |
| `environment(name: str, value: str)` | inherits | A value for everything inside, read with `with_env` (`env.values`) |
| `id(s: str)` | attribute | The test driver's name for the view (`by.id(s)`) |
| `key(s: str)` | attribute | Identity among its siblings (D353) |
| `on_tap(a: Action)` | attribute | An action fired by a tap on the view |
| `layout_priority(n: int)` | attribute | A stack offers space to higher priorities first |

Also methods of `View`, for the framework and for tests: `with(m: Mod) -> View` (a modifier added), `tag() -> str` (the kind's name: `"text"`, `"vstack"`, `"button"`…, what identity compares), `children() -> [View]`, `with_children(kids: [View]) -> View`, `text_content() -> str` (the text a view shows, its children's joined with spaces).

### The environment

`struct Env` is what flows down the tree: `theme: Theme`, `scale: float` (pixels a point), `face: Option<font.Font>`, `font: Font`, `foreground: Option<Color>`, `disabled: bool`, `line_limit: int`, `button_style: (ButtonState) -> View`, `values: [str: str]` (the program's, from `environment`), and `axis`, `hidden` (internal). A program reads it in `with_env`.

`enum Role { Group, Text, Image, Shape, Button, Toggle, TextField, Slider, Separator }` is what an element is to the semantic tree: `by.role(Role.Button)`.

## Controls: `ui.controls`

The controls that take a `Binding` (they never change the model: they fire the binding's action with the new value).

| Function | Does |
| --- | --- |
| `toggle(label: str, b: Binding<bool>) -> View` | A switch with a label, on when the value is true; a press, Enter or space flips it |
| `text_field(placeholder: str, b: Binding<str>) -> View` | One line of text; `placeholder` shows while it is empty; each edit fires the binding with the whole new text |
| `slider(b: Binding<float>, min: float = 0.0, max: float = 1.0) -> View` | A value from `min` to `max`: set by a press or a drag, moved a twentieth of the range by the arrow keys |

### Controls (MYLA-1186)

To be completed when [[MYLA-1186]] is merged: the full text field (caret, selection, clipboard), the styles as functions of a control's state, `checkbox`, `stepper`, the segmented `picker`, `progress`, `label`, `link`. Until then the core's three controls above and `button` are all there is.

## Scroll views and lists (MYLA-1187)

To be completed when [[MYLA-1187]] is merged: `scroll_view`, `list` and perhaps `grid`. Until then a list is a `vstack` of rows (`for_each`), cut off where the window ends; `TestApp.scroll` sends the wheel's events, which nothing takes yet.

## Bindings: `ui.binding`

| Item | Does |
| --- | --- |
| `struct Binding<T> { value: T, set: (T) -> Action }` | A value and the action that sets a new one. `cx.bind(value, to)` makes one |
| `constant<T>(v: T) -> Binding<T>` | A value nothing changes (a preview, a disabled control) |
| `b.map<U>(to: (T) -> U, back: (U, T) -> T) -> Binding<U>` | The binding seen as a `U`: `to` converts the value, `back` a new `U` with the old value (for input that doesn't convert) |

## Themes: `ui.theme`

| Item | Does |
| --- | --- |
| `enum Color { Window, Surface, Control, Text, SecondaryText, Accent, OnAccent, Border, Separator, Danger, Success, Shadow, Clear, Rgb(int, int, int), Rgba(int, int, int, int) }` | A colour by its role, or a literal one (0 to 255 a channel) |
| `enum Font { LargeTitle, Title, Headline, Body, Callout, Caption, Size(int) }` | A text style by its role, or a size in points |
| `struct Theme { name: str, colors: Colors, text: TextStyles, spacing: Spacing, radius: Radii, control: ControlSizes }` | Every token a view can name; `#derive(Eq, Toml)` |
| `struct Colors` | The roles' colours as `#rrggbb` or `#rrggbbaa`: `window`, `surface`, `control`, `text`, `secondary_text`, `accent`, `on_accent`, `border`, `separator`, `danger`, `success`, `shadow` |
| `struct TextStyles` | The styles' sizes in points (`large_title`, `title`, `headline`, `body`, `callout`, `caption`) and `line_height`, a percentage |
| `struct Spacing` | The spacing scale in points: `xs`, `s`, `m`, `l`, `xl` |
| `struct Radii` | Corner radii: `control`, `card` |
| `struct ControlSizes` | `padding_h`, `padding_v`, `min_height`, `field_width` |
| `light() -> Theme`, `dark() -> Theme` | Myla's two themes; light is the default |
| `theme_from_toml(text: str) -> Result<Theme, str>` | A theme read from TOML, every key named |
| `theme_to_toml(t: Theme) -> str` | A theme as TOML |
| `t.color(c: Color) -> image.Color` | The colour a role has in the theme |
| `t.size_of(f: Font) -> int` | A text style's size in points |
| `hex(s: str) -> image.Color` | `#rrggbb` or `#rrggbbaa` as a colour; magenta for anything else, so a mistake shows |

## Geometry: `ui.geometry`

Points are `float` inside the framework and whole at the API.

| Item | Does |
| --- | --- |
| `const INFINITY: int` | As much as a child wants (1e9 points): `frame(max_width: INFINITY)` |
| `struct Size { width: float, height: float }` | Prints as `30x15` (`impl Format`, `format`, as `Rect` has) |
| `struct Point { x: float, y: float }` | |
| `struct Rect { x: float, y: float, width: float, height: float }` | From the top left corner, y down; prints as `12,21 60x20` |
| `struct Insets { top: float, leading: float, bottom: float, trailing: float }` | `horizontal()`, `vertical()` |
| `struct Proposal { width: Option<float>, height: Option<float> }` | What a parent offers a child: `None` for its ideal size; `shrunk(dw, dh)` |
| `enum HAlign { Leading, Center, Trailing }` | Across a `vstack`, or within a frame's width |
| `enum VAlign { Top, Center, Bottom }` | Across an `hstack`, or within a frame's height |
| `enum Alignment { TopLeading, Top, TopTrailing, Leading, Center, Trailing, BottomLeading, Bottom, BottomTrailing }` | Within a frame or a `zstack`, both ways |
| `Rect`'s methods | `max_x()`, `max_y()`, `contains(x, y)`, `is_empty()`, `intersect(o)`, `union(o)`, `inset(i)`, `outset(d)`, `moved(dx, dy)`, `center()`, `snapped(scale)` (each edge on the device's pixel grid) |
| `size(width, height)`, `point(x, y)`, `rect(x, y, width, height)`, `insets(all)`, `proposal(width, height)`, `exactly(s: Size)`, `ideal()` | Constructors |
| `num(x: float) -> str` | A number of points as text: whole without a fraction, else two decimals |
| `aligned(outer, inner, fraction) -> float`, `h_fraction(a: HAlign) -> float`, `v_fraction(a: VAlign) -> float`, `fractions(a: Alignment) -> (float, float)` | Alignment arithmetic |

## The app: `ui.app`

| Item | Does |
| --- | --- |
| `trait Model<M, D> { fun update(var self, msg: M, cx: Context<M, D>) -> [Job]; fun body(self, cx: Context<M, D>) -> View }` | A program's model: `update` applies a message and may ask for jobs (it never waits); `body` describes the window. `M` is the message type, `D` the dependencies |
| `struct Context<M, D> { inbox, deps: D }` | What `update` and `body` are given; `deps` the program's dependencies, `inbox` internal |
| `cx.send(m: M) -> Action` | An action that posts `m` |
| `cx.sender<T>(f: (T) -> M) -> Sender<T>` | A way back for a job, a task or an actor: posts `f(x)`. Name `T`: `cx.sender<int>(Msg.Progress)` |
| `cx.bind<T>(value: T, to: (T) -> M) -> Binding<T>` | The value and, for a new one, the action posting `to(new)`: `cx.bind(self.name, Msg.Rename)` |
| `cx.perform<T>(f: async () -> T, to: (T) -> M) -> Job` | A job that runs `f` and posts `to(result)` |
| `struct Sender<T> { post: async (T) -> () }` | `await s.post(x)` posts the message made of `x` |
| `struct Job { key: str, run: async () -> () }` | Work `update` asks for, run as a task of the run's group |
| `job(f: async () -> ()) -> Job` | A job |
| `keyed_job(key: str, f: async () -> ()) -> Job` | A job that first cancels the running job with the same key (the latest wins) |
| `struct Options { title: str, width: int, height: int, theme: Theme, face: Option<font.Font>, font_path: str }` | How a run starts |
| `options() -> Options` | Title `"Myla"`, 480 by 320 points, light, the system's default font |
| `o.title(t: str)`, `o.size(w: int, h: int)`, `o.theme(t: Theme)`, `o.face(f: font.Font)`, `o.font_file(path: str)` | Each an `Options` changed |
| `run<S: Model<M, D>, M, D>(model: S, deps: D) -> Result<S, window.WindowError>` | `async`: the model run in a window of its own with the default options, until it is closed: the model as it ended |
| `run_with<S: Model<M, D>, M, D>(model: S, deps: D, o: Options, first: [M]) -> Result<S, window.WindowError>` | `async`: the same with options; `first` are messages applied before the first frame |
| `run_on<S: Model<M, D>, M, D>(model: S, deps: D, o: Options, first: [M], win: Window) -> (S, Window)` | `async`: the model run in a window the program opened (a headless one, `window.headless(w, h, scale)`, ends when its events are used up and no job runs): the model and the window as they end |
| `context_for_tests<M>() -> Context<M, ()>` | A context without dependencies whose inbox nobody reads, for `#test` cases of `update` and `body` |

## Testing: `ui.test` and `ui.by`

`test<S: Model<M, D>, M, D>(model: S, deps: D) -> TestApp<S, M, D>` gives a driver over a window in memory, 320 by 240 points at scale 1, light, with the test font if it is found (`TEST_FONT`, a path from the repository's root, else std.draw's bitmap font). Jobs run only in `settle()` (D355).

| `TestApp` method | Does |
| --- | --- |
| `size(w: int, h: int)`, `scale(k: float)`, `theme(th: Theme)` | The driver with another window (the model kept) |
| `model() -> S` | The model now |
| `tree() -> str` | The semantic tree as text, a line an element: `button "Save" #save [disabled, focused]` |
| `nodes() -> [Semantic]` | The semantic tree |
| `find(q: Query) -> Semantic` | The one element `q` matches; a failure, with the tree, for none or several |
| `count(q: Query) -> int`, `exists(q: Query) -> bool` | How many match; whether any does (neither fails) |
| `press(q: Query)` | `async`: a pointer press and release at the element's centre |
| `press_and_hold(q: Query)`, `release()` | `async`: pressed and held; let go (away from everything) |
| `hover(q: Query)` | `async`: the pointer moved over the element |
| `type_into(q: Query, s: str)` | `async`: the element pressed (so focused), then `s` typed |
| `key(k: Key, mods: Modifiers = no_modifiers())` | `async`: a key pressed and released |
| `scroll(q: Query, dx: float, dy: float)` | `async`: a wheel's steps over the element |
| `send(e: Event)` | `async`: any window event, then the messages its actions posted applied |
| `settle()` | `async`: the jobs asked for run, and the messages they post applied, until none runs and the inbox is empty |
| `advance(ms: int)` | The frame clock moved on, a frame painted |
| `picture() -> Image8` | The window's picture now |
| `expect_picture(path: str)` | The picture compared with the PNG at `path`; a failure, with `<path>.new.png` and `<path>.diff.png` written, when it differs or is missing; `MYLA_PIN_PICTURES=1` accepts. Natively (`myla test --native`): painting interpreted takes seconds |

Also `remake()`, `fresh()` (internal). `struct TestApp<S, M, D>`'s fields are internal.

| `ui.by` | Matches |
| --- | --- |
| `id(s: str) -> Query` | The element named with `.id(s)` |
| `label(s: str) -> Query` | An element whose label is `s`: a button's or toggle's text, a field's placeholder, a text |
| `text(s: str) -> Query` | A text showing `s`, or a field holding it |
| `role(r: Role) -> Query` | Elements of a role |
| `within(outer: Query, inner: Query) -> Query` | What `inner` matches inside an element `outer` matches |
| `struct Query` | A query (fields internal); prints as it was written (`impl Format`, `format`): `by.label("+")` |

`struct Semantic { role: Role, tag: str, label: str, value: str, id: str, rect: Rect, depth: int, disabled: bool, focused: bool, pressed: bool, hovered: bool }` (in `ui.events`) is an element as a test sees it; `tree_text(ss: [Semantic]) -> str` writes a tree as `tree()` does.

## Pictures and layout without a model

| Function | Does |
| --- | --- |
| `picture(v: View, width: int, height: int, e: Env) -> Image8` (`ui.paint`) | The picture of one view in a window of `width` by `height` points at the environment's scale |
| `layout_of(v: View, width: int, height: int, e: Env) -> [Node]` (`ui.layout`) | The nodes of a view laid out in such a window |
| `boxes(nodes: [Node]) -> [str]` (`ui.layout`) | Each node as `tag x,y wxh` |

An `Env` for them comes from `env(theme, scale, face)` in `ui.view` (not in the facade).

## Internal

`pub` only because Myla has no private items yet ([[MYLA-433]]); they change without notice. By module:

- `ui.app`: `Input` (a message or a job's end, as the inbox holds them), `Runtime` and `runtime` (a run's state, which the driver works step by step: its methods `dirty`, `stale`, `apply`, `drain`, `take`, `start_jobs`, `event`, `rebuild`, `frame`), `face_of` (the font a run uses).
- `ui.view`: `Kind` and `Mod` (a view's kind and its modifiers), `Axis`, `Shape`, `StackSpec`, `FrameSpec`, `view_of`, `env`, `env_inside`, `env_with`, `switch_look` (a toggle's look), `toggle_of`, `field_of`, `slider_of` (the controls without a binding).
- `ui.element`: `Element`, `Marks`, `Matcher` (with `resolve`), `no_marks`, `no_element`, `matcher`, `flatten`, `eids`: the element tree and matching (D353).
- `ui.layout`: `Outline`, `TextRun`, `Op` and `Handler` (the display list), `Node`, `FieldState`, `Engine` (with `text_size`, `size_of`, `size_at`, `kind_size`, `look_size`, `stack_sizes`, `place`, `field_ops`), `engine`, `bitmap_scale`, `lay_out`.
- `ui.paint`: `Painter` (with `text_layout`, `run_op`, `run_ops`, `paint_region`, `paint_all`), `painter`, `device`, `op_bounds`, `node_bounds`, `merged`, `damage`.
- `ui.events`: `Interaction` (with `mark`, `field`, `edit`, `handle`, `key`), `interaction`, `hit`, `find`, `focus_order`, `next_focus`, `slider_value`, `insert`, `semantics`, `describe`.
- `ui.test`: `test_face`, `difference`, `check_picture`; `ui.by`: `role_name`, `matches`.
