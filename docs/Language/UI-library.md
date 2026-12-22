# UI library

The reference of `lib/ui`, the declarative UI framework: every public function, type, modifier and driver call, by module, read from the source (round 9, with the controls of [[MYLA-1186]] and the scroll views and lists of [[MYLA-1187]]). How to use it is [[Tutorial/Building-a-user-interface]]; how it works inside, and the decisions behind it (D351 to D360, proposed), [[Architecture/UI]].

`ui` is a library root beside `std` ([[MYLA-1181]]), not a module of it: `import ui` gives the facade (`lib/ui/ui.my`), which re-exports the public names of the modules below, so one import is enough; `import ui.app as app` or `from ui.view import text` reach a module directly. `ui` is not a reserved name: a program may have its own `ui.my` or `ui/` folder, whose modules its imports reach first, module by module (its `ui/views.my` is `ui.views`, and `ui.app` is still the library's); an error that follows from a module of the program hiding one of the library's says where the library has the name ([[Language/Modules]]). In a checkout where `lib/ui` changed since the last bootstrap, pass `--stdlib lib`. The framework is pure Myla over [[Language/Standard-library/Window]], [[Language/Standard-library/Draw]] and [[Language/Standard-library/Font]]: no primitive, no raw memory.

A module's `pub` items include the framework's own machinery, which its modules share; [[#internal]] lists them, and they are no API. Their fields and helper methods are `priv` (D395, [[MYLA-1481]]): `ui` is a package of its own, so a program can't read, write or call them (`field 'kind' of 'view.View' is private to the UI library`) nor build such a type with a struct literal; this page lists no `priv` member. Every `pub` item of `lib/ui` is named on this page: `tests/burn/test_website.py` (`Reference`) fails when one is missing.

[TOC]

## What `import ui` gives

| From | Names |
| --- | --- |
| `ui.geometry` | `Size`, `Point`, `Rect`, `Insets`, `Proposal`, `HAlign`, `VAlign`, `Alignment`, `INFINITY` |
| `ui.theme` | `Color`, `Font`, `Theme`, `light`, `dark`, `theme_from_toml`, `theme_to_toml` |
| `ui.view` | `View`, `Action`, `Env`, `ButtonState`, `Role`, `AccessState`, `AccessAction`, `Live`, `ValueRange`, `Announcement`, `no_action`, `text`, `image`, `rectangle`, `rounded`, `capsule`, `circle`, `spacer`, `divider`, `empty`, `vstack`, `hstack`, `zstack`, `group`, `for_each`, `with_env`, `button`, `button_view`, `prominent`, `plain` |
| `ui.controls` | `toggle`, `checkbox`, `text_field`, `secure_field`, `slider`, `stepper`, `picker`, `progress`, `progress_indeterminate`, `label`, `link`, `mark`, `track`, `focus_ring`, `faded`, `bordered`, `switch_toggle`, `checkbox_toggle`, `rounded_field`, `plain_field`, `standard_slider`, `standard_stepper`, `segmented_picker`, `bar_progress`, `underlined_link`, `ToggleState`, `TextFieldState`, `SliderState`, `StepperState`, `PickerState`, `ProgressState`, `LinkState`, `MarkShape` |
| `ui.textfield` | `caret_x`, `offset_at`, `BLINK_NS` |
| `ui.scroll` | `scroll_view`, `ScrollAxes` |
| `ui.list` | `list`, `grid` |
| `ui.overlay` | `Placement`, `ButtonRole`, `AlertButton`, `alert_button`, `TOOLTIP_NS` |
| `ui.menu` | `item`, `separator`, `submenu`, `menu_button`, `menu_picker`, `glyph`, `GlyphShape` |
| `ui.shortcuts` | `Chord`, `Command`, `command`, `menu_from`, `parse_chord`, `chord_text` |
| `ui.palette` | `fuzzy_score` |
| `ui.binding` | `Binding`, `constant` |
| `ui.app` | `Model`, `Context`, `Job`, `Sender`, `Options`, `job`, `keyed_job`, `options`, `run`, `run_with`, `run_on`, `run_titled`, `context_for_tests` |
| `ui.fonts` | `Typeface`, `typeface`, `carried`, `CARRIED_FAMILY` |
| `ui.paint` | `picture` |
| `ui.layout` | `layout_of`, `boxes` |
| `ui.events` | `Semantic`, `tree_text` |
| `ui.test` | `TestApp`, `test`, `TEST_FONT` |
| `ui.audit` | `Finding`, `findings_text` |
| `ui.access` | `Snapshot`, `Change`, `Update`, `AccessPort`, `AccessRequest` |
| `ui.remote` | `RemoteApp`, `launch` |
| `ui.preview` | `Preview`, `preview`, `preview_with`, `preview_view` |
| `ui.textarea` | `text_editor`, `framed_editor`, `plain_editor`, `TextEditorState` |
| `ui.richtext` | `Span`, `span`, `rich_text`, `measured_rows` |
| `ui.markdown` | `markdown`, `parse_markdown`, `Block`, `Inline`, `Item` |
| `ui.dnd` | `DragPayload`, `DropInfo`, `DragState`, `DropState`, `drag_payload`, `drag_source`, `drop_zone`, `dimmed_while_dragged`, `ringed_while_over` |
| `ui.containers` | `SplitKeep`, `TabState`, `TabItem`, `split`, `tab`, `tabs`, `tree`, `underlined_tab` (and `Axis` of `ui.view`) |
| `ui.local` | `local` |
| `ui.by` | the module itself, as `by` (`ui.by.label("+")`, or `from ui import by`) |

The driver's keys are std.window's: `from std.window import Key, modifiers` ([[MYLA-1242]]).

## Views: `ui.view`

A `View` is one non-generic value (D351): what it is (`kind`), the modifiers applied to it in order (`mods`), and a few attributes. Its fields are internal: build views with the functions and change them with the methods below. Numbers of points are whole (`int`) at the API (D352).

### Leaves

| Function | Does |
| --- | --- |
| `text(s: str) -> View` | Text in the environment's font and foreground, wrapped at the width it is offered; in prose (a text with a space) a word wider than that width breaks between clusters, a one-word label stays whole |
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

The other controls, and the styles of each, are in [[#controls-uicontrols]].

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
| `disabled(yes: bool = true)` | inherits | The controls inside take no input and no focus, and show it; one disabled while it has the focus keeps it, inert, until Tab moves on ([[MYLA-1245]]) |
| `line_limit(n: int)` | inherits | Text inside wraps to at most `n` lines, the last cut with an ellipsis |
| `button_style(f: (ButtonState) -> View)` | inherits | The style of the buttons inside |
| `theme(t: Theme)` | inherits | The theme inside (the window's own background stays the run's, [[MYLA-1244]]) |
| `environment(name: str, value: str)` | inherits | A value for everything inside, read with `with_env` (`env.values`) |
| `ligatures(on: bool = true)` | inherits | The face's ligatures (the carried Fira Code's `->`, `!=`, `===`, `//`, which keep a caret stop a character) on for every editor inside, or (`false`) off for everything inside. Without it, code takes them (Markdown's code spans and blocks, a span marked `code()`, a monospaced editor) and other text doesn't ([[MYLA-1283]]) |
| `accessibility_label(s: str)` | the view | Its name to assistive technology ([[MYLA-1581]]): what a screen reader says and `by.label` finds, in place of its text. An `image`, a `button_view` of an icon have none without it. On a text field it wins over the placeholder, which then becomes its description: the name is the label, else the placeholder |
| `accessibility_hint(s: str)` | the view | Its description (`Semantic.hint`): said after its name and role |
| `accessibility_hidden(yes: bool = true)` | the view | It and what is inside it left out of the semantic tree, still drawn and taking input: decoration (an icon beside a text that says the same). `hidden()` hides it from the eye too |
| `live(how: Live = .Polite)` | the view | A live region (ARIA's `aria-live`): a change of its text (its label and value, and those of what the tree shows inside it) is announced, `.Polite`ly or `.Assertive`ly; its first showing isn't |
| `accessibility_heading(level: int = 1)` | the view | A heading of that level (1 to 6) to assistive technology ([[MYLA-1580]]): `Semantic.level`. Markdown's headings are |
| `id(s: str)` | attribute | The test driver's name for the view (`by.id(s)`) |
| `focused(b: Binding<bool>)` | wraps | The focus bound ([[MYLA-1478]], D393): the view's first element that takes focus gets it when the binding turns true (or the view appears with it true) and loses it when the binding turns false; the user moving the focus into the view writes true, out of it false. A change while a modal layer the view isn't in is open is passed over. A field shown to be typed into at once: `text_field("Title", t).focused(cx.bind(self.editing, Msg.Edit))` ([[Architecture/UI#state-the-program-may-set]]) |
| `key(s: str)` | attribute | Identity among its siblings (D353) |
| `on_tap(a: Action)` | attribute | An action fired by a tap on the view |
| `layout_priority(n: int)` | attribute | A stack offers space to higher priorities first |

Also methods of `View`, for the framework and for tests: `with(m: Mod) -> View` (a modifier added), `tag() -> str` (the kind's name: `"text"`, `"vstack"`, `"button"`…, what identity compares), `children() -> [View]`, `with_children(kids: [View]) -> View`, `text_content() -> str` (the text a view shows, its children's joined with spaces).

### The environment

`struct Env` is what flows down the tree: `theme: Theme`, `scale: float` (pixels a point), `face: Option<font.Font>` (the regular face; None: std.draw's bitmap font), `faces: Typeface` (the family: its bold and italic faces, whether it is monospaced, its ligatures), `font: Font`, `foreground: Option<Color>`, `disabled: bool`, `line_limit: int`, `button_style: (ButtonState) -> View`, `values: [str: str]` (the program's, from `environment`), and `axis`, `hidden`, `styles: Styles` (the other controls' styles) and `now: int64` (the frame clock's time, ns) (internal). A program reads it in `with_env`, where `e.text_height(f: Font = .Body, lines: int = 1) -> int` is the whole points that many lines of a text style take in its face, theme and scale (never less than such a text measures, less than a point more): a size that holds text is made of it, not of a number tuned for one font (`e.text_height(.Callout, lines: 2) + 16`, MYLA-1420), and `e.text_width(s: str, f: Font = .Body) -> int` the whole points the text `s` takes across on one line.

### Languages: `ui.lang`

Every label is a `str` or a std.i18n `Message` ([[Architecture/UI#languages]], [[MYLA-1635]]): `trait Labelled { fun label(self) -> Label }` with impls for `str`, `Message` and `enum Label { Plain(str), Said(Message) }` (what a model keeps that holds either; `Format` writes a message as `{domain:key}`). The label parameters of `text`, `button`, `toggle`, `checkbox`, `text_field`, `secure_field`, `stepper`, `picker` (and its `title: (T) -> I`), `label`, `link`, `item`, `menu_button`, `submenu`, `command`, `tab`, `View.alert`, `alert_button`, `.tooltip`, `.accessibility_label`, `.accessibility_hint`, `Options.title` and `Context.announce` are `L: Labelled`. A function of a program takes one the same way: `labelled(l, build: (str) -> View)` builds `build`'s view of the label's text (a message's where it is placed), `labelled_all(ls: [Label], build: ([str]) -> View)` of several; `plain_text(s)` is `text` of a string, a function value where a generic `text` can't be.

| Modifier or call | Does |
| --- | --- |
| `.locale(tag: str)`, `.locales(tags: [str])` | The views inside speak `tag` (`"de-CH"`; `"qps"` the pseudo-locale; `""` leaves the locale as it is around it), or the first of `tags` a catalog ships (`[]`: each domain's reference) |
| `.messages(domain: str, make: ([str]) -> Catalog)` | The catalogs of `domain`'s messages inside: a generated module's `catalog_for`; `ui.UI_DOMAIN` (`"ui"`) replaces lib/ui's own |
| `.verbatim(yes: bool = true)` | The text inside isn't translated on purpose (user content, ids, code): the language audit passes over it |
| `.through(f: (View) -> View)` | `f` of the view, reaching into a message's view (for a modifier that changes a view's kind) |
| `e.text_of(l)`, `e.locale()`, `e.number(x, min_fraction:, max_fraction:)`, `e.integer(n)`, `e.date(t, style)`, `e.time_of_day(t, style)` | In `with_env`: a label's text, the locale, numbers and dates as it writes them |
| `cx.text(l)`, `cx.locale()`, `cx.lang()` | In `update`: the same, in the language the window's root spoke in the last frame; `cx.lang().catalog(domain)` is a value a job can take |
| `Options.locale(tag)`, `Options.messages(domain, make)` | A run's language (by default the system's: `i18n.system_locales()`) and catalogs |
| `ui.messages` | lib/ui's own words (`ui.messages.copy()`, `sources()`, `catalog_for(tags)`) |

Beside them: `ui.lang`'s `catalog_key(domain, tags)` (where a catalog is kept), `plain_of(l)` (a plain label's text, `""` for a message), `unknown_domain(m)` (`{domain:key}`, what a message of a domain without catalogs shows), `number_in(l, x)`, `integer_in`, `percent_in`, `date_in`, `time_in` (a `Lang`'s numbers and dates), `digits_in(text, loc)` and `percent_text(text, loc)` (a number's English digits as a locale writes them, without groups: what lib/ui shows itself), `Lang.speaks(domain)`; `ui.app`'s `lang_from(o)` (the language a run of the options starts in), `Options.title_text()` (the title as it opens), `Runtime.speak(o)`, `set_lang(l)`, `lang()` and `lang_tag()`; `ui.view`'s `VERBATIM` (the environment's value `.verbatim()` sets) and `said_message(v)` (the message a view's text came from); `ui.shortcuts`' `shortcut_words(text)` (a shortcut's words, a key's name a message); `ui.host`'s `message_json(m)` and `message_of(j)` (the protocol's form of a message); `ui.audit`'s `language_audit_of(nodes, ns, face, w, h, reference, tag)` with `labels_of(nodes, ns, face)` (what each control shows and on how many lines, a `Shown { text, lines }`) and `plain_words(label)`; `RemoteApp.set_locale(tag)`. `ui.messages`, generated, has `DOMAIN`, `REFERENCE`, a function a message (`cut`, `copy`, `paste`, `select_all`, `ok`, `palette_prompt`, `palette_none`, and the key names `key_ctrl`, `key_alt`, `key_shift`, `key_cmd`, `key_meta`, `key_control`, `key_space`, `key_enter`, `key_tab`, `key_backspace`, `key_escape`, `key_up`, `key_down`, `key_left`, `key_right`, `key_home`, `key_end`, `key_page_up`, `key_page_down`, `key_insert`, `key_delete`, `key_caps_lock`), `locales()`, `catalog(tag)`, `catalog_for(tags)` and `sources()`.

`struct Lang { tags: [str], … }` with `lang_of(tags)`, `with_tags`, `with_messages`, `catalog(domain) -> Option<Catalog>`, `text(m)`, `text_of(l)`, `locale()` and `tag()` (the negotiated tag shown) is the language a subtree speaks.

`enum Role { Group, Text, Image, Shape, Button, Toggle, TextField, Slider, Separator, Stepper, Picker, Progress, Link, ScrollView, List, Row, Menu, MenuItem, Dialog, Tooltip, Tab, TabList }` is what an element is to the semantic tree: `by.role(Role.Button)`.

## Controls: `ui.controls`

The controls that take a `Binding` never change the model: they fire the binding's action with the new value ([[MYLA-1186]]). Each takes `.disabled()`, which fades it and stops its input and its focus.

| Function | Does |
| --- | --- |
| `toggle(label: str, b: Binding<bool>) -> View` | A switch with a label, on when the value is true; a press, Enter or space flips it |
| `checkbox(label: str, b: Binding<bool>) -> View` | A toggle with the checkbox style |
| `text_field(placeholder: str, b: Binding<str>) -> View` | One line of text with a caret and a selection ([[#the-text-field-uitextfield]]); `placeholder` shows while it is empty; each edit fires the binding with the whole new text |
| `secure_field(placeholder: str, b: Binding<str>) -> View` | A text field that shows a dot for each grapheme cluster (a password) |
| `slider(b: Binding<float>, min: float = 0.0, max: float = 1.0) -> View` | A value from `min` to `max`: set by a press or a drag, moved a twentieth of the range by the arrow keys, to its ends by Home and End |
| `stepper(label: str, b: Binding<int>, min: int = -2147483648, max: int = 2147483647, step: int = 1) -> View` | A whole number stepped by `step` between `min` and `max`, by its minus and plus or the arrow keys |
| `picker<T: Eq>(label: str, b: Binding<T>, choices: [T], title: (T) -> str) -> View` | One of `choices`, as a row of segments titled by `title`; a press on a segment or the arrow keys choose |
| `progress(value: float, label: str = "") -> View` | How much of a task is done, `value` from 0 to 1 (`65%` in the semantic tree) |
| `progress_indeterminate(label: str = "") -> View` | A task under way whose end isn't known, animated on the frame clock (`busy`) |
| `label(title: str, icon: View) -> View` | A title with an icon before it |
| `link(title: str, action: Action) -> View` | Text that fires `action` when clicked, or on Enter or space while focused |

**Styles** are functions from a control's state to a `View` (D357), set on any container and inherited, the innermost winning:

| Modifier of `View` | State given (`struct`, its fields) | Built-in styles |
| --- | --- | --- |
| `button_style(f)` | `ButtonState` ([[#buttons-and-their-styles]]) | `prominent`, `bordered(s: ButtonState) -> View`, `plain` |
| `toggle_style(f: (ToggleState) -> View)` | `ToggleState { label: View, on: bool, pressed, hovered, focused, enabled: bool }` | `switch_toggle` (the default), `checkbox_toggle` |
| `text_field_style(f: (TextFieldState) -> View)` | `TextFieldState { content: View, focused, hovered, enabled, empty: bool }`; `content` draws the text, its selection and its caret | `rounded_field` (the default), `plain_field` |
| `slider_style(f: (SliderState) -> View)` | `SliderState { value, fraction, min, max: float, pressed, hovered, focused, enabled: bool }` | `standard_slider` |
| `stepper_style(f: (StepperState) -> View)` | `StepperState { label: View, value: int, text: str` (the value as the language writes it, [[MYLA-1719]])`, can_decrement, can_increment: bool, decrement, increment: Action, hovered, focused, enabled: bool }` | `standard_stepper` |
| `picker_style(f: (PickerState) -> View)` | `PickerState { label: View, options: [str], selected: int, choose: [Action], hovered, focused, enabled: bool }` | `segmented_picker` |
| `progress_style(f: (ProgressState) -> View)` | `ProgressState { label: View, fraction: Option<float>, phase: float }` | `bar_progress` |
| `link_style(f: (LinkState) -> View)` | `LinkState { label: View, pressed, hovered, focused, enabled: bool }` | `underlined_link` |

The built-in styles are written with these helpers, which a program's styles can use too:

| Item | Does |
| --- | --- |
| `focus_ring(v: View, focused: bool, radius: int) -> View` | Room for a focus ring around `v`, kept when not focused so that focus moves nothing; the ring, 2 points of the accent 3 points out, while focused |
| `faded(v: View, enabled: bool) -> View` | `v` faded when not enabled |
| `track(fraction: float, filled: View, rest: View, thumb: View) -> View` | A slider's or a progress bar's parts: `thumb` at `fraction` of the way, `filled` before it, `rest` after |
| `mark(shape: MarkShape) -> View`, `enum MarkShape { Check, Minus, Plus }` | A check mark, a minus or a plus drawn with lines in the foreground colour across its box |
| `overlay(alignment: Alignment = .Center, content: [View] = [])` | A method of `View`: `content` over the view, placed in its box; the view's size is its own |

### The text field: `ui.textfield`

A text field keeps, by element, its text, its caret and selection (byte offsets at grapheme clusters) and its sideways scroll. The pointer places the caret and drags a selection (shift extends it); the arrows move by a cluster (ctrl: a word), shift selects, Home and End go to the ends, ctrl+a selects all, Backspace and Delete remove (ctrl: a word). The caret blinks on the frame clock. Public for tests and styles:

| Item | Does |
| --- | --- |
| `BLINK_NS: int64` | Half a blink: the caret shows 530 ms, then hides as long, from its last move |
| `caret_x(st: FieldState, offset: int) -> float` | Where the caret before byte `offset` stands, in points from the text's start, by the field's last layout |
| `offset_at(st: FieldState, x: float) -> int` | The offset a click at `x` points lands on |
| `word_at(t: str, at: int) -> (int, int)` | The word a double click at byte `at` selects: the run of letters, digits and `_` around it, or of spaces, or of other characters (std.unicode has no UAX #29 word boundaries yet, [[MYLA-1453]]) |
| `by_words(t: str, lo: int, hi: int, to: int) -> (int, int)` | The anchor and caret of a drag to `to` after a double click selected `lo` to `hi`: from that word to the word at the pointer |

A double click selects a word, a triple click all (a secure field: all on a double click), a drag after a double click extends by words ([[MYLA-1216]]). ctrl+c, ctrl+x and ctrl+v (and ctrl+Insert, shift+Delete, shift+Insert) copy, cut and paste through the window's clipboard, a paste's line breaks and tabs turned into spaces; a secure field neither copies nor cuts, and pastes ([[MYLA-1215]]). A secondary click opens the field's own context menu (Cut, Copy, Paste, Select all), which a program's `.context_menu` around it replaces. Not yet: an action on Enter ([[MYLA-1220]]), more than one line.

## Scroll views and lists: `ui.scroll`, `ui.list`

| Item | Does |
| --- | --- |
| `scroll_view(axes: ScrollAxes = .Vertical, bars: bool = true, spacing: int = 8, children: [View] = []) -> View` | Its children stacked (a `vstack`, an `hstack` for `.Horizontal`) and seen through the view's box, clipped. The wheel scrolls the innermost view under the pointer that can still move (40 points a notch); a focused view takes the arrows, PgUp/PgDn, Space, Home and End; its bar's thumb drags and its track pages. Its value in the semantic tree is the offset, `"x,y"` (role `ScrollView`) |
| `enum ScrollAxes { Vertical, Horizontal, Both }` | Which ways a scroll view scrolls |
| `scroll_to(id: str)` | A method of `View`, on a scroll view: brings the descendant with that `.id` into view when `id` changes. A descendant that takes the focus is brought into view the same way. On a list: the row whose key's text is `id` |
| `list<T, K: Format>(items: [T], key: (T) -> K, row: (T) -> View) -> View` | A scroll view of rows that builds only the rows shown and 2 more each way, each keyed by `f"{key(it)}"`: 100,000 items cost what 1,000 do. Roles `List` (its value the offset) and `Row` |
| `row_height(h: int = 0, estimated: int = 0)` | On a list: the rows' height in points (every row has it; by default a body line and 15 points, a tree's a body line and 11: 32 and 28 with the test font, 34 and 30 with the carried one). With `estimated:`, rows of their own heights ([[MYLA-1226]], D385 proposed): each row as high as its view is at the list's width (rounded up to a whole point), measured when it is built, `estimated` points until rows are measured, then the mean of those measured; the first row shown stays where it is while rows above it are measured, a list at its end stays at its end, and selection, keys, `scroll_to`, drag-reorder and trees work as with one height |
| `separators(yes: bool = true)` | On a list: a line under each row but the last |
| `selection(b: Binding<str>)` | On a list: one row selected, by its key's text; a press selects, a focused list's Up, Down, PgUp, PgDn, Home and End move the selection and keep it in view. A selected row reads `selected` |
| `selections(b: Binding<[str]>)` | On a list: several rows selected; shift and a press (or an arrow) select a range, ctrl or command and a press add or remove one |
| `grid(columns: int = 2, spacing: int = 8, children: [View] = []) -> View` | Its children in rows of `columns` cells of equal width, each row as high as its tallest cell; not virtual ([[MYLA-1230]]) |

`TestApp.scroll(q, dx, dy)` sends a wheel's steps over an element; `by.role(Role.Row)` finds a list's rows built.

## The text editor: `ui.textarea`

Many lines of a binding's text ([[MYLA-1302]], [[Architecture/UI#the-text-editor]]): kept as lines, of which only those shown are laid out and drawn; a caret and a selection across lines; the text field's keys and clicks, and Up and Down (keeping the wanted column), PgUp and PgDn, ctrl+Home and ctrl+End, Home and End on the row a line wraps to; Enter keeps the indentation; Tab inserts spaces to the next stop or indents the lines selected (shift+Tab outdents), and Escape then Tab moves the focus on (a read-only editor's Tab always does; in a modal dialog Tab moves inside it and Escape closes it, Enter still making a new line); a focused editor's keys come before a window's shortcuts but ctrl+s and the like; ctrl+z undoes, ctrl+shift+z and ctrl+y redo, typing grouped into words and pauses of a second.

| Item | Does |
| --- | --- |
| `text_editor(b: Binding<str>, placeholder: str = "") -> View` | The editor. An edit sends the whole text; a value the program gives that isn't the one sent replaces it (the caret kept where it can be, the history dropped). Role `TextArea`, its label the placeholder, its value the text's first 1,000 bytes (then `…`); a child `caret` whose label is the caret's line and column, from 1 (`caret "3:7"`) |
| `wraps(yes: bool = true)` | A method of `View`, on an editor: lines wrap at its width (the default), else it scrolls sideways, a quarter of the view at a time |
| `line_numbers(yes: bool = true)` | On an editor: the lines' numbers in a gutter, the caret's line's darker |
| `monospaced(yes: bool = true)` | On an editor: each grapheme cluster in a cell as wide as the font's digits (two for a wide one, a tab to the next fourth), its glyph centred: in a monospaced face (the carried Fira Code) the face as it is, in another the window's font on a grid. A monospaced editor takes the face's ligatures unless `.ligatures(false)` is above it; any editor does under `.ligatures(true)` |
| `read_only(yes: bool = true)` | On an editor: selectable and focusable, not editable |
| `keeps_indent(yes: bool = true)` | On an editor: whether Enter starts the new line with the indentation of the line before (it does by default) |
| `text_editor_style(f: (TextEditorState) -> View)` | On an editor: its look. `TextEditorState { content: View, focused, hovered, enabled, editable, empty: bool }`; `content` is the text, its caret, selection and scroll bars. The built-in `framed_editor` (the default: the surface colour, a hairline border, the accent's 2 points while focused, the text 5 points in so that it scrolls by moving pixels) and `plain_editor` |

## Styled text and Markdown: `ui.richtext`, `ui.markdown`

[[MYLA-1306]], [[Architecture/UI#styled-text-and-markdown]].

| Item | Does |
| --- | --- |
| `span(text: str) -> Span` | A span of text. Its methods give styled copies: `bold()`, `italic()`, `monospaced()`, `code()` (the face's ligatures, unless `.ligatures(false)` is above), `font(f: Font)` (a text style's size), `color(c: Color)`, `background(c: Color)`, `strike()`, `underline()`, `link(target: str)`. Bold is the family's bold face where it has one (the carried font has), else synthesized (the glyphs struck twice a fraction of a pixel apart); italic is the family's italic face where it has one ([[MYLA-1413]]), else the outlines sheared (Fira Code and the test font have none) |
| `rich_text(spans: [Span], on_link: (str) -> Action = ignore_link) -> View` | The spans broken into lines together, at std.unicode's line-break opportunities, a word longer than a line between clusters; each line's spans on one baseline. Role `Text` (its label the whole text); each link a `Link` node (its label the link's text, its value its target) that the pointer and Tab reach, a click and Enter firing `on_link(target)` |
| `markdown(source: str, on_link: (str) -> Action = ignore_link, on_tick: (int) -> Action = ignore_tick) -> View` | A Markdown page that scrolls, of which only the rows that show are built: headings, paragraphs, emphasis, strong, strikethrough, code spans and fenced blocks (monospaced on a background), lists nested and numbered, task boxes (a `Toggle` labelled by its item, which fires `on_tick` with its line, from 1), quotes, rules, tables (columns sized by their content, cells wrapped), links, autolinks, `[[wiki links]]` (their target as written), `[TOC]` (the headings of levels 2 and 3, links to `#slug`), front matter as a code block, raw HTML as text |
| `parse_markdown(source: str) -> [Block]` | The page as a tree: `enum Block { Heading(int, [Inline]), Para([Inline]), Code(str, [str]), Quote([Block]), List(bool, int, [Item]), Rule, Table([int], [[[Inline]]]), Html([str]), Toc }`, `struct Item { task: int, line: int, blocks: [Block] }`, `enum Inline { Text(str), Emph([Inline]), Strong([Inline]), Strike([Inline]), Code(str), Link(str, [Inline]), Wiki(str) }` |
| `selectable(yes: bool = true)` | A method of `View`: whether the rich text inside can be selected with the pointer ([[MYLA-1333]]; it can by default, `false` turns it off). On a `text` view itself, `true` makes it a paragraph of one span that can be selected: plain text is a label and isn't selectable by default. `SELECTABLE` is the environment's key it sets |
| `measured_rows(count: int, key: str, estimate: (int, float) -> float, build: (int) -> View, spacing: int = 0) -> View` | `count` rows that scroll, `build(i)` called only for those that show and two more each way; each measured at the view's width when built, `estimate(i, width)` standing in until then; the first row shown stays where it is while rows above it are measured; `key` names the rows (a change forgets the heights). Role `ScrollView` |
**Selecting rich text** ([[MYLA-1333]], [[Architecture/UI#selecting-rich-text]]): a press and a drag select within a paragraph across its spans and, in a `markdown` page, across its paragraphs and blocks, rows not built included; a double click selects a word, a triple click a paragraph, shift and a click extend; ctrl+a in the focused page (or with nothing focused) selects all of it, ctrl+c copies. A click on a link still fires it (a press that moves selects from it), a task box still ticks, a draggable still drags. What is copied is the visible text: paragraphs and list items a line each, a table's cells separated by tabs, links as their text. A `markdown` page's context menu has Copy and Select all.

| Item | Does |
| --- | --- |
| `struct TextPos { row: int, para: int, at: int }`, `text_pos(row: int, para: int, at: int) -> TextPos`, `pos_less(a: TextPos, b: TextPos) -> bool` | A place in a document of rich text: a page's row (0 for a paragraph alone), a paragraph of the row, a byte offset in it; `TextPos` prints as `row.para:at`; their order |
| `paragraph_at(spans: [Span], on_link: (str) -> Action, row: int, para: int) -> View` | `rich_text` that is the paragraph `para` of the row `row` of its page's document (how `markdown` numbers its paragraphs) |
| `document_rows(count: int, key: str, estimate: (int, float) -> float, build: (int) -> View, doc: DocText) -> View` | `measured_rows` that are one document: a selection goes across their paragraphs, its text from `doc` |
| `struct DocText { count: int, paras: (int) -> [(str, str)] }` | A document's text by rows: row `i`'s paragraphs, each as what separates it from the one before (`"\n"`, a `"\t"` between a table's cells) and its text, from the parsed tree, so a selection over rows not built knows its text |
| `doc_between(d: DocText, a: TextPos, b: TextPos, limit: int) -> str` | A document's text from `a` to `b`, at most about `limit` bytes |

## Overlays, menus and shortcuts: `ui.overlay`, `ui.menu`, `ui.shortcuts`, `ui.palette`

Views above the window's content ([[MYLA-1303]], D372 and D373, proposed; [[Architecture/UI#overlays]]). A modifier on the view an overlay belongs to presents it while a binding is true (the framework sets it to false on Escape, a press outside a non-modal one, an alert's button); a menu opened by a button or a secondary click and a tooltip are the framework's own state. Their content is laid out above everything, at the anchor (flipped and shifted to stay inside the window) or the window's centre; the top one takes the keys and the pointer first, focus moves into it and back.

| Item | Does |
| --- | --- |
| `popover(is_presented: Binding<bool>, placement: Placement = .Below, content: [View] = [])` | A method of `View`: `content` in a panel beside the view while the binding is true; not modal (a press outside closes it and is used up; the wheel reaches what is under it, and the popover follows its anchor) |
| `enum Placement { Below, Above, Leading, Trailing, Center, Top }` | Where a popover goes: beside its anchor, flipped where it doesn't fit; or the window's centre, or its top |
| `dialog(is_presented: Binding<bool>, content: [View] = [])`, `sheet(is_presented: Binding<bool>, content: [View] = [])` | Methods of `View`: `content` in a panel at the window's centre (a sheet: at its top), modal: the window behind is dimmed and takes no input, Tab stays inside, Escape closes it |
| `alert(title: str, message: str, is_presented: Binding<bool>, buttons: [AlertButton] = [])` | A method of `View`: a modal alert, its buttons in a row (none: an OK); each closes it after its action; Enter presses the default one (the one so marked, else the last that doesn't cancel), Escape the cancel one. Role `Dialog` |
| `alert_button(title: str, action: Action, role: ButtonRole = .Normal) -> AlertButton`, `struct AlertButton { title, action, role }` | An alert's button |
| `enum ButtonRole { Normal, Default, Cancel, Destructive }` | The default button is drawn prominent and pressed by Enter, the cancel one by Escape, a destructive one is in the danger colour |
| `menu_button(label: str, items: [View] = []) -> View` | A button with a chevron that opens a menu of `items` below it (the arrows, Home, End, Enter, Space, letters typed, Escape; the pointer). Roles `Menu` and `MenuItem` |
| `context_menu(items: [View] = [])` | A method of `View`: a menu opened at the pointer by a secondary click on the view, or by the menu key or shift+F10 while the focus is inside it |
| `item(title: str, action: Action) -> View` | A menu item; firing one closes every menu |
| `checked(yes: bool = true)` | A method of `View`, on an item: a check mark before its title (its value `checked` in the tree) |
| `separator() -> View` | A line between items |
| `submenu(title: str, items: [View] = []) -> View` | An item that opens a menu beside it (the pointer resting on it, Right, Enter; Left closes it) |
| `menu_picker(s: PickerState) -> View` | A picker's style (`.picker_style(menu_picker)`): a button showing the chosen title that opens a menu of the choices, the chosen one checked; Enter or Space opens it, the arrows still choose |
| `glyph(shape: GlyphShape) -> View`, `enum GlyphShape { ChevronDown, ChevronRight, Check }` | A small shape drawn with lines in the foreground colour |
| `tooltip(text: str)` | A method of `View`: `text` below the pointer once it has rested on the view `TOOLTIP_NS` (600 ms on the frame clock; tests `advance` it); gone when it moves or a button is pressed; it takes no input. Role `Tooltip` |
| `shortcut(chord: str, action: Action = no_action())` | A method of `View`: the keys fire `action` while the view is placed and enabled, unless the focused control takes them itself (a field's typing, arrows and ctrl+a; a slider's arrows; a button's Enter); the deepest view's wins, only a modal layer's count while one is open. On a menu item: its keys, shown at its right and firing it while its menu is closed (a context menu's only while the focus is inside its view) |
| `commands(list: [Command])` | A method of `View`: the enabled commands' shortcuts, a window's table on its root |
| `command(id: str, title: str, action: Action) -> Command`, `struct Command { id, title, action, chord, enabled }` | A command, for the table, a menu and the palette; its methods `shortcut(chord: str)` and `enabled(yes: bool)` |
| `menu_from(list: [Command]) -> [View]` | The commands as menu items, with their keys, disabled where they are |
| `edit_commands(e: Env) -> [Command]` | The editing commands of the focused text view ([[MYLA-1215]]): `edit.cut`, `edit.copy`, `edit.paste`, `edit.select_all` with their chords, each enabled as the view can (the clipboard's off where the window has none), for a program's menu or palette: `with_env((e) => menu_button("Edit") { menu_from(edit_commands(e)) })`. While a menu (or its button) has the focus they act on the text view in use before it |
| `copy_action(e: Env, text: str) -> Action` | The action that puts `text` on the clipboard: a menu's "Copy id" (`with_env((e) => item("Copy id", copy_action(e, id)))`) |
| `enum EditCommand { Cut, Copy, Paste, SelectAll, CopyText(str) }` (`ui.events`) | The commands; `struct EditPort { requests, can: int }` in `Env.edit` is where they go and what the focused view can do (`edit_bit(c)`), `edit_action(port, c)` the action, `no_edit_port()` none |
| `on_double_click(action: Action)` | A method of `View` (`ui.controls`): `action` on a double click inside the view ([[MYLA-1216]]: two presses within 500 ms on the frame clock, `CLICK_NS`, and 4 points, `CLICK_SLOP`), after what the presses do; the wrapper isn't in the semantic tree (an `.id` on it is the view's) |
| `cursor(c: Cursor)` | A method of `View`: the pointer's shape over the view ([[MYLA-1219]]), in place of the framework's (an I-beam over text that can be edited or selected, a hand over a link, the resize arrows over a split's divider, the move shape during a drag and not-allowed over a target that refuses it, the arrow over buttons and disabled controls); the innermost wins |
| `command_palette(is_presented: Binding<bool>, commands: [Command] = [])` | A method of `View`: while the binding is true, a field (`#palette-query`) over the enabled commands matching what is typed, the best first, ten rows around the one picked, each with its keys; Up and Down pick, Enter or a click fires and closes, Escape or a press outside closes. The commands' shortcuts are active all along |
| `fuzzy_score(query: str, text: str) -> int` | -1 when `query`'s letters aren't in `text` in order (ignoring case), else higher the better: letters together and at a word's start count more, a late start and a long text less |
| `parse_chord(text: str) -> Option<Chord>`, `chord_text(c: Chord) -> str`, `struct Chord { key: Key, mods: Modifiers }` | A chord in std.window's text form (`ctrl+shift+p`, `f2`, `alt+enter`, `ctrl++`; `cmd+` and `primary+` the platform's primary modifier, ctrl on Linux and Windows) and as a menu shows it (`Ctrl+Shift+P`) |

The driver adds `secondary_press(q: Query)` (`async`: a press and release of the secondary button at the element's centre) and `shortcut_conflicts() -> [str]` (texts that aren't chords, and one chord given twice at one level among the shortcuts now active). Roles `Menu`, `MenuItem`, `Dialog` (popovers, dialogs, sheets, alerts, the palette) and `Tooltip` are `Role`'s.

## Drag and drop: `ui.dnd`

A view says what it carries, another what it takes, and a drop is a message ([[MYLA-1304]], [[Architecture/UI#drag-and-drop]]). A press that moves 4 points is a drag (one that doesn't stays a click); the picture of the dragged view follows the pointer above everything; Escape, or a release over nothing or over a target that refuses, changes nothing. The keyboard: Space picks a focused draggable up (a draggable takes the focus), the arrows move it between the targets (up and down: between a list's rows), Space or Enter drops it, Escape puts it back.

| Item | Does |
| --- | --- |
| `draggable(kind: str, text: str)` | A method of `View`: the view can be dragged, carrying `kind` (what sort of thing) and `text` (which one: an id); faded while dragged, ringed while focused. In the semantic tree a `draggable` (role `Group`) in the state `draggable` or `dragging`, `text` its `payload` (`by.payload(text)` finds it) and not its label: `.accessibility_label` names it |
| `drop_target(accepts: (DragPayload) -> bool, on_drop: (DragPayload, DropInfo) -> Action)` | A method of `View`: the view takes what `accepts` answers yes to; a release over it fires `on_drop`'s action. Ringed in the accent colour while what is over it is taken, in the danger colour while refused. In the tree a `drop`, its value `accepts` or `refuses` during a drag. The innermost target that takes the payload wins, so a list that reorders inside a target that takes other lists' rows works |
| `reorderable(on_move: (str, int) -> Action, kind: str = "row")` | A method of `View`, on a list: its rows can be dragged, carrying `kind` and their key; dropped in the list, `on_move(key, index)` fires with the index the row takes once moved; a gap opens where it would go, and the list scrolls while the pointer rests near its top or bottom edge. Space on the focused list picks its selected row up; up and down move it |
| `struct DragPayload { kind: str, text: str }`, `drag_payload(kind: str, text: str) -> DragPayload` | What is dragged |
| `struct DropInfo { x: float, y: float, index: int }` | Where a drop landed, in points from the target's top left; with a list inside the target, the index a row would take there (else -1) |
| `drag_source(kind: str, text: str, look: (DragState) -> View) -> View` | A draggable whose look is a function of its state (`.draggable` is `drag_source(kind, text, (s) => dimmed_while_dragged(v, s))`) |
| `drop_zone(accepts, on_drop, look: (DropState) -> View) -> View` | A target whose look is a function of its state |
| `struct DragState { dragging: bool, lifted: bool, focused: bool }` | A draggable's state: the source left behind while dragged; `lifted` for the picture that follows the pointer |
| `struct DropState { active: bool, over: bool, accepts: bool, index: int }` | A target's state: a drag under way, over this target, taken, the index a row would take |
| `dimmed_while_dragged(v: View, s: DragState) -> View`, `ringed_while_over(v: View, s: DropState) -> View` | The built-in looks |

| `TestApp` method (`ui.dnd`) | Does |
| --- | --- |
| `drag(source: Query, to: Query)` | `async`: pressed on `source`, moved past the slop and on to the centre of `to` in steps, released there: the same events a pointer makes. A failure when the window doesn't show either centre (the element scrolled out of view or past the window's edge, where the press would miss the source and the release find no target: `drag_aim`, [[MYLA-1555]]) |
| `drag_over(source: Query, to: Query)`, `drop_held()` | The same, held before the release (for a picture of a drag in flight); the release where the pointer is |
| `drag_to_index(source: Query, to: Query, index: int)`, `drag_over_index(…)` | To where a row would take `index` in the list `to` (a list, or a view around one) |
| `drag_points(x: float, y: float, tx: float, ty: float)`, `pointer_to(x: float, y: float)` | From and to points; the pointer moved |

## Split panes, tabs and trees: `ui.containers`

[[MYLA-1305]], [[Architecture/UI#split-panes-tabs-and-trees]].

| Item | Does |
| --- | --- |
| `split(axis: Axis = .Horizontal, at: float = 0.5, keep: SplitKeep = .Ratio, children: [View] = []) -> View` | Its first two children side by side (`.Vertical`: one over the other), each clipped, a divider of a point between them: the pointer drags it (its hit area 4 points each side), a focused one moves 10 points an arrow, Home and End go to its ends, a double click or Enter puts it back. A pane keeps its size for a proposal of none (`.frame(min_width: 120)`). The position starts at `at` and is the element's own; in the tree a `split` and a `splitter` (role `Separator`, its value the leading pane's points). Three panes: a split in a split |
| `enum SplitKeep { Ratio, Leading, Trailing }` | What a split keeps when it is resized, and what its position means: the proportion of the leading pane (0 to 1), or the leading or the trailing pane's size in points |
| `split_position(b: Binding<float>)` | A method of `View`, on a split: the position is the binding's, and the divider sets it |
| `tabs<T: Eq>(selection: Binding<T>, children: [TabItem<T>]) -> View` | A tab bar over the selected tab's content; only that content is built, and what the others' elements kept is gone (D375, proposed). A press on a tab, or an arrow, Home or End while the bar has the focus, sets the binding. In the tree a `tablist` (role `TabList`, its value the selected title) with a `tab` each (role `Tab`, `selected`) |
| `tab<T>(value: T, title: str, content: () -> View) -> TabItem<T>`, `struct TabItem<T>` | A tab: the value the selection takes, its title, its content as a function (made only while selected) |
| `tab_style(f: (TabState) -> View)` | A method of `View`, on tabs: each tab's look |
| `struct TabState { title: str, selected: bool, hovered: bool, pressed: bool, focused: bool }`, `underlined_tab(s: TabState) -> View` | A tab's state; the default look, the title over an accent line while selected |
| `tree<T, K: Format>(roots: [T], children: (T) -> [T], key: (T) -> K, row: (T) -> View) -> View` | A list (all of a list's modifiers apply) of the roots and, under a node expanded, its children, indented 16 points a level with a disclosure mark; `children` is asked only for expanded nodes and the rows built. A press on a mark toggles its node; on a focused tree with a selection, right expands then goes to the first child, left collapses then goes to the parent, Enter and Space toggle. A mark is a `disclosure` in the tree, its label the node's key, its value `expanded` or `collapsed` |
| `expansion(b: Binding<[str]>)` | A method of `View`, on a tree: the nodes expanded are the binding's keys (else the element's own) |

## A view's own state: `view` declarations and `ui.local`

State that only the view's own actions change (a disclosure's open flag, a title's draft while it is edited, which mode a pane shows) is a *slot* its element keeps (D390 to D393, [[MYLA-1474]], [[Architecture/UI#a-views-own-state]]); the model has no field, no message and no arm for it. A program declares it with a `view` (D419 to D426, [[Tutorial/Building-a-user-interface#a-views-own-state]]), which the compiler lowers to `local` (the forms below; a whole example in the tutorial):

| Form | Is |
| --- | --- |
| `view name(parameters) { members }`, `pub view` | A function `name(parameters) -> View`; with state, `local("view:name", …)` around its body. A view without state is its body as a function. `#preview` stands on a view without parameters |
| `state f = initial`, `state f: T = initial` | A field of the view's state, a generated `#derive(Json)` struct no program names; `T` must be `ToJson + FromJson` (D426). `initial` sees the parameters only and counts when the view first appears; a parameter and a state field can't share a name |
| `body { … }` | The view shown: `let`s, then a view (or an `if` with every `else`). State reads as names; it can't be assigned here |
| `fun helper(…) -> R { … }` | A helper (D420), seeing the parameters and the state; called `helper(x)`, or `helper` as a function value. Not named as a state field, a parameter or `body`; no attributes |
| `key expression` | The state keyed by the parameters (D422): the key's text joins the slot's name, so another key is another element, and a caller's `.key(…)` works beside it |
| `action { … }` | An `Action` (D421, anywhere, not only in a view): its code runs when it fires; assignments to the view's state (`=`, `op=`, a struct state's fields, a mutating method such as `push`) are one write of the state, a read after an assignment sees it, and its `Action` statements fire after the write, in order. Outside a view it has no state to assign and fires its actions. A trailing block where an `Action` is expected is one: `button("+") { n += 1 }`, `.on_tap { … }` (a method with only a trailing block leaves out its `()`), `alert_button("Yes", role: .Default) { … }` (after named arguments, the last parameter no argument gives) |
| `$f`, `$form.title` | A `Binding` to the state field `f`, or to a field of a struct state (a plain path; `$open.set(true)` calls the binding's method). Anything else is a `Binding` written by hand with `action { … }` in its `set` |


| Item | Does |
| --- | --- |
| `local<T: ToJson + FromJson>(name: str, initial: T, build: (Binding<T>) -> View) -> View` | The view `build` makes of the slot's value: `initial` until a write through the binding changes it. `local("open", false) { (open) => button(if open.value { "Less" } else { "More" }, open.set(!open.value)) }`. A write (`b.set(x)`, or a control the binding is given) doesn't post a message: the runtime stores the value after the event's actions and matches the last views again, without `update` or `body` (D391). `T` is anything std.json encodes and decodes (scalars, `str`, lists, `Option`, maps with `str` keys, `#derive(Json)` structs and enums; no functions, no tuples): the value is kept as a `Json` and read back typed, and one that doesn't decode (another type under the same name and place) is `initial` again. Two writes to one slot in one event (an alert's button, then its dismissal) compose: each is worked out from the value the view was built with, so the later's changes are laid over the earlier's result, field by field for a struct (D416 proposed) |

A slot is its element's ([[Architecture/UI#identity-and-the-element-tree]]): positional among unkeyed siblings, by key among keyed ones (`for_each`, `.key(k)`), and gone with its element, so another key resets it (`title_view(t).key(t.path)`: a new task's title starts unedited, D393), a list's row scrolled past the margin forgets it as it forgets its focus (D360), and a view toggled away and back starts again. `name` is part of the element's kind (`local:<name>`): two slots in one place with different names are different elements. State the program, a job or another view reads or sets belongs in the model, through a binding (D393): one rule for a view's state ([[Architecture/UI#state-the-program-may-set]]), so a list's selection, an overlay's presence, a split's position and the focus are a binding the program gives where it sets them, and otherwise a slot around the view (`local("picked", "") { (s) => list(…).selection(s) }`) or the element's own (a tree's expansion, a split's position). The semantic tree has no element for a slot (an `id` set on it is its child's); the layout passes through it. In tests, a slot's effect is read in the tree ([[#testing-uitest-and-uiby]]).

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
| `struct Context<M, D> { inbox, deps: D, waker, relay }` | What `update` and `body` are given; `deps` the program's dependencies, the rest internal |
| `cx.send(m: M) -> Action` | An action that posts `m` |
| `cx.sender<T>(f: (T) -> M) -> Sender<T>` | A way back for a job, a task or an actor: posts `f(x)`: `cx.sender(Msg.Progress)` (`T` from the variant's payload) |
| `cx.bind<T>(value: T, to: (T) -> M) -> Binding<T>` | The value and, for a new one, the action posting `to(new)`: `cx.bind(self.name, Msg.Rename)` |
| `cx.perform<T>(f: async () -> T, to: (T) -> M) -> Job` | A job that runs `f` and posts `to(result)` |
| `cx.announce(text: str, how: Live = .Polite) -> Job` | `text` said by a screen reader though nothing on screen shows it ("Saved", [[MYLA-1581]]): returned from `update`, it is announced as `update` returns (it runs nothing, so no `settle` is needed); `.Assertive` interrupts |
| `cx.map<C>(wrap: (C) -> M) -> Context<C, D>` | A component's context (D368, proposed): its actions, bindings, senders and jobs post `wrap(c)` here; `cx.map(Msg.Sidebar)`, `cx.map((c) => Msg.Column(i, c))` ([[Architecture/UI#components]]) |
| `cx.poster() -> async (M) -> ()` | How a message of the context reaches the UI task (what `send`, `bind`, `sender`, `perform` and `map` use) |
| `struct Sender<T> { post: async (T) -> () }` | `await s.post(x)` posts the message made of `x` |
| `struct Job { key: str, run: async () -> () }` | Work `update` asks for, run as a task of the run's group |
| `job(f: async () -> ()) -> Job` | A job |
| `keyed_job(key: str, f: async () -> ()) -> Job` | A job that first cancels the running job with the same key (the latest wins) |
| `struct Options { title: str, width: int, height: int, theme: Theme, face: Option<font.Font>, bold_face: Option<font.Font>, font_path: str, family: Option<str>, system_frame: bool }` | How a run starts |
| `o.system_frame(yes: bool = true)` | The window's frame (title bar, border) left in the system's colours; by default a run gives it the theme's ([[MYLA-1432]]): dark for a dark theme, the title bar in its surface colour, where the platform takes them |
| `frame_colors_of(t: Theme) -> FrameColors` | The frame colours a run gives the window for the theme `t` (std.window's `FrameColors`): dark when its window colour is darker than its text, the surface's, the text's and the border's colours |
| `options() -> Options` | Title `"Myla"`, 480 by 320 points, light, the font the tools carry (Fira Code Regular and Bold, `ui.fonts`): the same pictures on every machine ([[MYLA-1283]]) |
| `o.title(t: str)`, `o.size(w: int, h: int)`, `o.theme(t: Theme)` | Each an `Options` changed |
| `o.face(f: font.Font, bold: Option<font.Font> = None)` | Faces given: `f`, and `bold` for bold text (None: bold synthesized from `f`) |
| `o.font_file(path: str)` | The font of a file: a `.ttf`, or a `.ttc` whose first face is the regular one and whose faces of the same family of weight 600 or more, and italic ones, are the bold and italic ones |
| `o.typeface(tf: Typeface)` | A whole family: `o.typeface(myla_mono())` with `from ui.mylamono import myla_mono` |
| `o.font_family(name: str)` | A family of the system's fonts by name (`""`: the system's sans serif, std.font's `default_families`), its face nearest weight 400 and, when there is one of 600 or more, its bold face, and its italic faces. A file or a family not found leaves the carried font |
| `run<S: Model<M, D>, M, D>(model: S, deps: D) -> Result<S, window.WindowError>` | `async`: the model run in a window of its own with the default options, until it is closed: the model as it ended |
| `run_with<S: Model<M, D>, M, D>(model: S, deps: D, o: Options, first: [M]) -> Result<S, window.WindowError>` | `async`: the same with options; `first` are messages applied before the first frame |
| `run_on<S: Model<M, D>, M, D>(model: S, deps: D, o: Options, first: [M], win: Window) -> (S, Window)` | `async`: the model run in a window the program opened (a headless one, `window.headless(w, h, scale)`, ends when its events are used up and no job runs): the model and the window as they end |
| `run_titled<S: Model<M, D>, M, D>(model: S, deps: D, o: Options, first: [M], win: Window, title: (S) -> str) -> (S, Window)` | `async`: `run_on` with the window's title a function of the model, set again after each turn that changes it (genbeya_lite's filter, [[MYLA-1309]]) |
| `o.bridge(f: async (AccessPort) -> (), listening: bool = false)` | An accessibility bridge started with the run ([[MYLA-1583]], [[Architecture/UI#the-snapshot-and-the-bridges-api]]) |
| Linux's screen readers | Nothing to write: on x86-64 and aarch64 Linux every run serves its window to AT-SPI2 (Orca, Accerciser) where the desktop has an accessibility bus ([[MYLA-1585]], [[Architecture/UI#the-at-spi2-bridge]]); nothing is built until a client asks. `MYLA_UI_ACCESSIBILITY=off` turns it off; a headless run serves only the bus `AT_SPI_BUS_ADDRESS` names (a test's). Windows and the browser: not yet ([[MYLA-1591]], [[MYLA-1588]]) |
| `context_for_tests<M>() -> Context<M, ()>` | A context without dependencies whose inbox nobody reads, for `#test` cases of `update` and `body` |
| `context_with<M, D>(deps: D) -> Context<M, D>` | The same with dependencies (`from ui.app import context_with`; not in the facade yet) |
| `typeface_of(o: Options) -> Typeface` | The faces a run with `o` draws with (`face_of(o)` its regular face) |
| `file_typeface(path: str) -> Option<Typeface>` | A file's faces as `font_file` takes them; None when it can't be read or parsed |

## Fonts: `ui.fonts`

The faces lib/ui draws text with ([[MYLA-1283]], [[MYLA-1331]], [[Architecture/UI#fonts]]). The tools carry a subset of Fira Code 6.2, Regular and Bold (`ui.firacode`, written by `scripts/gen_ui_font.py`; sources and the SIL Open Font License in `lib/ui/fonts/`): a program that names no font draws with it. It has no italic face (an italic is sheared) and is monospaced.

| Item | Does |
| --- | --- |
| `struct Typeface { regular: Option<font.Font>, bold: Option<font.Font>, italic: Option<font.Font>, bold_italic: Option<font.Font>, monospaced: bool, ligatures: [str] }` | A family as the environment carries it: the regular face (None: std.draw's bitmap font), a bold face (None: bold synthesized), an italic and a bold italic one (None: slanted), whether the regular face gives every character one advance, and the features code is drawn with |
| `typeface(regular: Option<font.Font>, bold: Option<font.Font> = None, italic: Option<font.Font> = None, bold_italic: Option<font.Font> = None, ligatures: [str] = ["calt"]) -> Typeface` | The faces, `monospaced` worked out (`is_monospaced(f: font.Font) -> bool`: "i", "M", "0" and " " of one advance) |
| `carried() -> Typeface`, `carried_regular() -> font.Font` | The carried font, decoded at the call (about 1 ms a face natively, 0.45 s interpreted): keep it |
| `CARRIED_FAMILY` | `"Fira Code"` |
| `myla_mono() -> Typeface` | In `ui.mylamono`, not in the facade: Myla Mono (from Monaspace Neon) in four faces, with Vietnamese, Greek and Cyrillic, texture healing and ligatures ([[Architecture/UI#fonts]]). Decoded at the call (7 ms natively, 12 s interpreted): keep it. It adds 545 KB to a program that imports it |
| `tf.styled(bold: bool, italic: bool) -> Drawn` | A method of `Typeface`: the face nearest a style, the slope first, then the weight |
| `struct Drawn { face: Option<font.Font>, index: int, strike: bool, slant: bool }` | That face, its number (0 regular, 1 bold, 2 italic, 3 bold italic), and what it lacks: struck twice for bold, slanted for italic |
| `packed_face(digits: str, n: int, on: [str]) -> font.Font` | A face of a generated font module (`scripts/gen_ui_font.py --family`): `n` deflated bytes as base-95 digits, inflated and parsed, the features `on` turned on |
| `decode95(s: str, n: int) -> [uint8]` | `n` bytes from base-95 digits as the generator writes them (five digits, the byte `32 + digit`, for four bytes, big-endian) |
| `REGULAR`, `REGULAR_LEN`, `BOLD`, `BOLD_LEN` (`ui.firacode`) | The faces' digits and lengths in bytes |

## Testing: `ui.test` and `ui.by`

`test<S: Model<M, D>, M, D>(model: S, deps: D) -> TestApp<S, M, D>` gives a driver over a window in memory, 320 by 240 points at scale 1, light, with the test font if it is found (`TEST_FONT`, a path from the repository's root, else std.draw's bitmap font). Jobs run only in `settle()` (D355).

| `TestApp` method | Does |
| --- | --- |
| `size(w: int, h: int)`, `scale(k: float)`, `theme(th: Theme)` | The driver with another window (the model kept) |
| `locale(tag: str)`, `messages(domain, make)`, `lang_tag() -> str` | The driver speaking `tag` (by default the reference, never the machine's: [[MYLA-1636]]), with a domain's catalogs; the negotiated tag the window speaks |
| `language_audit() -> [Finding]` | In `qps`: labels that are no message (`plain-text`), text cut or too wide (`truncated`), elements clipped (`clipped`) or outside the window (`outside`) ([[MYLA-1641]]); in any locale but the reference, a control's label on more lines than there (`wrapped`, [[MYLA-1707]]) |
| `typeface(tf: Typeface)` | The driver drawing with the faces `tf`: `.typeface(ui.carried())` tests a program as it runs, in the carried font (the test font's bold is synthesized, so the pictures pinned with it stay as they were) |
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
| `double_click(q: Query)`, `triple_click(q: Query)` | `async`: two (three) presses and releases at the element's centre at one time on the frame clock ([[MYLA-1216]]); `clicks(q, n)` for `n`. Presses apart in time (`advance`) or more than 4 points apart, or with a key or text between, are separate clicks |
| `pointer_drag(x0: float, y0: float, x1: float, y1: float, steps: int = 4, n: int = 1, shift: bool = false)` | `async`: the pointer pressed at `(x0, y0)` points (after `n - 1` clicks: 2 is a double click's drag), moved to `(x1, y1)` in `steps` steps, released; shift held with `shift` |
| `selection(q: Query) -> (int, int)`, `selected_text(q: Query) -> str` | The element's selection as `Semantic` holds it: anchor and caret, its text selected ([[MYLA-1221]]) |
| `listen() -> AccessPort` | A bridge's port to the app, listening ([[MYLA-1583]], [[Architecture/UI#the-snapshot-and-the-bridges-api]]): after each step that changed the tree (an event, `act`, `settle`; `advance_and_publish(ms)` for the clock) an `Update` comes on it (`port.poll()`); the actions it asks for (`port.act(eid, a, text)`) are done at `settle()` |
| `audit() -> [Finding]` | What an accessibility audit finds wrong with the window now ([[MYLA-1582]], D457; `ui.audit`): `name` (a control or an image without a name), `contrast` (text below 4.5:1 against what is painted under it, 3:1 from 24 points; disabled text is exempt), `target` (something to press under 24×24 points whose 24-point circle touches another target, unless an element around it does the same or it is a link in a paragraph), `focus-order` (Tab going up a column or left along a line). `struct Finding { rule: str, query: str, eid: int, role: Role, rect: Rect, detail: str }` prints as `contrast by.id("faint") at 8,101 29x17: "faint" 1.54:1, needs 4.5:1 (#c8c8c8 on #f5f5f7)`; `findings_text(fs)` writes them a line each ("" for none), `audit_of(nodes, ns, bg, w, h)` is the audit of any display list, `finding_json` and `finding_of` the protocol's form |
| `announcements() -> [Announcement]` | What was said to assistive technology so far ([[MYLA-1581]]): `cx.announce`'s texts (element 0) and the live regions' texts that changed, `struct Announcement { text: str, live: Live, eid: int }`, printed `polite "Saved"` |
| `act(q: Query, a: AccessAction, text: str = "")` | `async`: the action `a` done to the element as assistive technology does it, without a pointer ([[MYLA-1580]], `Runtime.perform`): `.Press`, `.Toggle`, `.Increment`, `.Decrement`, `.SetValue` (`text` a number), `.SetText` (`text` the field's new text), `.Expand`, `.Collapse`, `.ShowMenu`, `.Select`, `.Focus`, `.ScrollIntoView`; then the messages posted applied. A failure when the element doesn't offer it (`Semantic.can`) |
| `rich_selection() -> str` | The whole text of the rich text selected now: what a copy takes |
| `clipboard() -> str`, `set_clipboard(t: str)` | `async`: the clipboard of the driver's headless window, read or set as another program would ([[MYLA-1215]]) |
| `clipboard_window() -> Window`, `share_clipboard(w: Window)` | The window holding the app's clipboard; the clipboard shared with another's (`b.share_clipboard(a.clipboard_window())`: a copy in one pastes in the other) |
| `cursor() -> Cursor` | The pointer's shape now, std.window's `Cursor` ([[MYLA-1219]]): what the window was given |
| `local<T: FromJson>(q: Query, name: str) -> Option<T>` | The slot `name` ([[#a-views-own-state-uilocal]], D398) around the element `q` finds (the nearest enclosing it), else the first inside it: its value now, the initial one until a write; None for no such slot or a value that isn't a `T`. For what a test can't read in the tree |
| `set_local<T: ToJson>(q: Query, name: str, v: T)` | That slot set to `v`, as a write through its binding would (the views matched again, no `body`): a test starts a view in a state; a failure without such a slot |
| `state<T: FromJson>(q: Query, path: str) -> Option<T>` | A field of a `view`'s state (D423): `"field"` of the nearest view around the element `q` finds (else the first inside it, as `local` finds a slot), `"view_name.field"` of that view's; None for no such view, field or value of that type |
| `set_state<T: ToJson>(q: Query, path: str, v: T)` | That field set to `v`, as an action block's write would; a failure without such a view or field |
| `expect_picture(path: str)` | The picture compared with the PNG at `path`; a failure, with `<path>.new.png` and `<path>.diff.png` written, when it differs or is missing; `MYLA_PIN_PICTURES=1` accepts. Natively (`myla test --native`): painting interpreted takes seconds |

Also `fresh()` (the tree rebuilt if it is behind). `struct TestApp<S, M, D>`'s fields are `priv` but `rt` (the runtime, which a test may look into: `app.rt.bodies`, `app.rt.ui.kept_elements()`), `face` and `scale`.

| `ui.by` | Matches |
| --- | --- |
| `id(s: str) -> Query` | The element named with `.id(s)` |
| `label(s: str) -> Query` | An element whose label is `s`: a button's or toggle's text, a field's placeholder, a text |
| `text(s: str) -> Query` | A text showing `s`, or a field holding it |
| `role(r: Role) -> Query` | Elements of a role |
| `message(m: Message) -> Query`, `message_key(key: str) -> Query` | The element whose label came from the message `m` (its key and arguments), in whatever language; `message_key("cancel")` or `"demo:cancel"` whatever its arguments ([[MYLA-1636]]) |
| `payload(s: str) -> Query` | The drag source that carries `s` (`.draggable(kind, s)`; [[MYLA-1670]]) |
| `within(outer: Query, inner: Query) -> Query` | What `inner` matches inside an element `outer` matches |
| `struct Query` | A query (its fields `priv`); prints as it was written (`impl Format`, `format`): `by.label("+")` |

`struct Semantic { role: Role, tag: str, label: str, value: str, id: str, rect: Rect, depth: int, disabled: bool, focused: bool, pressed: bool, hovered: bool, selection: (int, int), selected: str, eid: int, parent: int, range: Option<ValueRange>, level: int, index: int, count: int, hint: str, live: Live, chars: (int, int), message: Option<Message>, payload: str, lang: str, … }` (in `ui.events`) is an element as a test and assistive technology see it (its states and actions as bits and `node`, its node's index in the display list, are internal); `selection` a field's or an editor's anchor and caret as byte offsets in its value ((-1, -1): none, and for rich text), `selected` the text selected, its first 1,000 bytes (a field's, an editor's `textarea`, a paragraph's, a `markdown` page's `rows`), which `tree()` shows as `selected "…"`. For assistive technology ([[MYLA-1580]], [[Architecture/UI#accessibility]]): `eid` the element's number (the same across frames), `parent` its parent's (0: the window); `has(s: AccessState) -> bool` and `states() -> [AccessState]` its states, `can(a: AccessAction) -> bool` and `actions() -> [AccessAction]` what can be done to it without a pointer; `range` a slider's, a stepper's or a progress bar's `ValueRange { min, max, step, now }`; `level` a heading's level or a tree row's depth from 1 (0: none); `index` and `count` a list row's place from 1 and the list's count (0: none); `hint` its description and `live` how a change of its text is announced ([[MYLA-1581]]); `chars` the selection in characters (code points); `message` the message its label came from ([[MYLA-1636]]); `payload` the text a drag source carries ("" for any other), which `tree()` shows as `carries "…"`; `lang` the tag of its locale where that isn't the one around it ([[MYLA-1718]]). `enum AccessState { Disabled, Focused, Pressed, Hovered, Focusable, Checked, Mixed, Selected, Expandable, Expanded, Editable, ReadOnly, MultiLine, Secure, Modal, Busy, Draggable, Dragging }`, `enum AccessAction { Press, Toggle, Increment, Decrement, Expand, Collapse, ShowMenu, ScrollIntoView, SetValue, SetText, Focus, Select }` and `enum Live { Off, Polite, Assertive }` and `struct Announcement` are `ui.view`'s, with `state_name`, `state_of_name`, `action_name`, `action_of_name` (the protocol's names: `read-only`, `show-menu`). `tree_text(ss: [Semantic]) -> str` writes a tree as `tree()` does; `semantics_of(nodes: [Node], ui: Interaction) -> [Semantic]` is the tree with the selections (`semantics_with(nodes, marks, sel)` with a function of each node giving its `Picked { bytes, text, chars, payload }`).

## Previews: `ui.preview` and `ui.host`

A function marked `#preview` ([[Language/Attributes-and-testing#preview]], [[MYLA-1263]]) returns a `View` or a `Preview`; `myla preview file.my` shows it in an editor ([[Architecture/UI#previews-and-the-host]]).

| Item | Does |
| --- | --- |
| `struct Preview { theme: Option<Theme>, width: int, height: int, scale: float, run: async (Session, [SlotStart]) -> () }` | A model and its dependencies, erased: `run` runs the model's app loop for a host, starting the slots given (kept in a `priv` field by `set_local`); the rest is what the preview asks for (0: the host's choice) |
| `preview<S: Model<M, D>, M, D>(model: S, deps: D) -> Preview` | The preview of a model: the whole app loop runs, controls work, jobs run |
| `preview_with<S: Model<M, D>, M, D>(model: S, deps: D, first: [M]) -> Preview` | The same, `first` applied before the first frame (a job the model starts at once) |
| `preview_view(v: View) -> Preview` | A view in a model that does nothing: drawn, hover and focus work, and slots ([[#a-views-own-state-uilocal]]) keep what its events write. `myla preview` wraps a `#preview` that returns a `View` in it |
| (slots) | Every slot of a preview starts at its initial value and keeps what the session's events write; a new session starts again (D398). A view whose state a preview shows takes that state's first value as a parameter, or the preview starts the slot with `set_local` |
| `p.set_local<T: ToJson>(q: Query, name: str, value: T) -> Preview` | The slot `name` around the element `q` finds (the nearest enclosing it, else the first inside it, as the test driver's `set_local` finds it) started at `value`: after `first`'s messages, before the first frame, in the order given (D415 proposed, [[MYLA-1501]]). `preview(app(), ()).set_local(by.id("title"), "form", "Draft")` shows a model's dialog half filled in. A slot not found is said on stderr and passed over |
| `p.set_state<T: ToJson>(q: Query, path: str, value: T) -> Preview` | A field of a `view`'s state (`"field"`, `"view_name.field"`, found as `TestApp.set_state` finds it) started at `value`, with `set_local`'s slots (D423) |
| `struct SlotStart` | A slot a preview starts, as `set_local` keeps it (its fields `priv`: the query, the slot's name, the value as a `Json`, and for `set_state` the field) |
| `p.theme(t: Theme)`, `p.size(w: int, h: int)`, `p.scale(k: float)` | Each a `Preview` changed: its own theme (the host's theme picker leaves it), size in points, scale. A `#preview`'s `width:`, `height:` and `scale:` come before `size` and `scale` |

What a host gives a preview and gets back, in `ui.preview` (not in the facade):

| Item | Does |
| --- | --- |
| `struct Session { commands: task.Channel<Command>, bell: Notifier, faces: Typeface, theme: Theme, own_theme: bool, width: int, height: int, scale: float, show: async (Shown) -> () }` | The host's side: it posts commands and notifies `bell`; the loop shows frames and trees through `show` |
| `enum Command { Input(Event), Resize(int, int, float), Retheme(Theme), Tree, Redraw, Quit }` | A window event (positions in points), a size in points and a scale (0: kept), a theme, the tree, the whole picture again, the end |
| `enum Shown { Frame(Image8, image.Rect, float), Tree([Semantic]), Pointer(Cursor) }` | A frame's whole picture, the rectangle that changed (pixels, the union of the damage) and the scale; the semantic tree; the pointer's shape changed |
| `serve_model<S: Model<M, D>, M, D>(model: S, deps: D, first: [M], s: Session)` | `async`: the loop `run` calls: the model on a headless window of the session's size, the frame clock in real time, until `Quit` |
| `serve_slots<S: Model<M, D>, M, D>(model: S, deps: D, first: [M], slots: [SlotStart], s: Session)` | `async`: `serve_model`, the slots `slots` started after `first` |

`ui.host` is `myla preview`'s host, which the program it builds calls (protocol 1, [[Project/Editor-plan#myla-preview]]):

| Item | Does |
| --- | --- |
| `struct Entry { name: str, width: int, height: int, scale: float, make: () -> Preview }`, `entry(name: str, width: int, height: int, scale: float, make: () -> Preview) -> Entry` | A preview of the file: its name, its attribute's sizes (0: not given), the function that makes it |
| `serve(listing: str, entries: [Entry])` | `async`: the preview `--only` names (else the first) served on the standard streams, with `--font`'s font, else the carried one (as `ui.run` draws: the picture is the same on every machine); `listing` is `--list`'s JSON, which `hello` repeats. Ends the process |
| `commands_of(line: str) -> Result<[Command], str>` | A line of the protocol as commands, or why it is none |
| `frame_line(img: Image8, r: image.Rect, k: float) -> str` | A `frame` line: the rectangle `r` of `img` as a PNG in base64 |
| `cursor_line(c: Cursor) -> str` | A `cursor` line (optional in protocol 1, [[MYLA-1219]]): `{"cursor":"text"}`, CSS's names (`default`, `pointer`, `not-allowed`; `resize-horizontal` and the like) |
| `PROTOCOL` | The protocol's version, 1 |

## End to end: `ui.launch` and the automation server

Every run (`run`, `run_with`, `run_on`, `run_titled`) serves the automation protocol when `MYLA_UI_AUTOMATION` asks for it (a loopback `HOST:PORT`, or `unix:PATH`; [[Architecture/UI#the-automation-server]], the protocol: [[Architecture/UI/Automation-protocol]], [[MYLA-1282]]). `ui.remote` is its client: the in-process driver's calls against a program in a process of its own.

`launch(program: str, args: [str], env: [(str, str)] = [], window: bool = false, answer_ms: int = 30000) -> Result<RemoteApp, str>` is `async`: `program` started with `args`, the server turned on (`127.0.0.1:0`, a fresh token), its window headless unless `window`, the variables `env` added; its stderr read up to the server's line (a minute at most), the connection made, `hello` said. `Err` says why not (it doesn't start, isn't served, ends, doesn't answer), with what the program wrote on stderr; the program is ended then. In a project's `tests/`, `test.program()` is the built program to launch.

| `RemoteApp` method | Does |
| --- | --- |
| `tree() -> str`, `nodes() -> [Semantic]` | `async`: the semantic tree, as `TestApp`'s (`node` is -1: the display list stays in the program) |
| `find(q: Query) -> Semantic`, `find_all(q: Query) -> [Semantic]` | `async`: the one element `q` matches (a failure, with the tree, for none or several); every one |
| `count(q: Query) -> int`, `exists(q: Query) -> bool` | `async`: how many match; whether any does |
| `press(q: Query)`, `double_click(q: Query)`, `triple_click(q: Query)`, `secondary_press(q: Query)`, `hover(q: Query)`, `press_and_hold(q: Query)`, `release()` | `async`: `TestApp`'s actions of those names, done by the program's server with `TestApp`'s methods |
| `type_into(q: Query, s: str)`, `type_text(s: str)` | `async`: the element pressed, then `s` typed; `s` typed where the focus is |
| `key(k: Key, mods: Modifiers = no_modifiers())` | `async`: a key pressed and released |
| `scroll(q: Query, dx: float, dy: float)`, `drag(source: Query, to: Query)` | `async`: a wheel's steps over the element; the element dragged to `to`'s centre and dropped (a failure, with the tree, when the window doesn't show either centre: scrolled out of view, past the window's edge; [[MYLA-1555]]) |
| `replay(path: str) -> int` | `async`: the requests of a recording (`MYLA_UI_RECORD_REQUESTS`, a line each) sent in order, each answered before the next: how many; a failure, with the tree, for an error answer ([[MYLA-1556]]) |
| `request(req: Json) -> Json` | `async`: any line of the protocol sent as it is (protocol 1's events at a point among them, `{"pointer": "down", "x": 10, "y": 20}`), its answer; a failure for an error answer. A monkey's events, a recording's requests ([[MYLA-1555]]) |
| `resize(w: int, h: int)`, `set_theme(name: str)` | `async`: a headless window's size in points; the theme `"light"` or `"dark"` |
| `settle(timeout_ms: int = 5000) -> bool` | `async`: until no job runs and nothing is left to paint, at most `timeout_ms`: whether that happened (jobs run on their own in the program: one that never ends never settles) |
| `wait_for(q: Query, timeout_ms: int = 10000) -> [Semantic]`, `wait_gone(q: Query, timeout_ms: int = 10000)` | `async`: until `q` matches (its elements), until it matches nothing; a failure, with the tree, at the timeout |
| `advance(ms: int)` | `async`: the frame clock moved on (a headless window's virtual clock at once, a real window's in real time) and a frame painted |
| `picture() -> Image8`, `expect_picture(path: str)` | `async`: the window's screenshot, RGBA; compared with the PNG at `path` as `TestApp.expect_picture` compares it |
| `audit() -> [Finding]` | `async`: the accessibility audit done by the program, as `TestApp.audit()` ([[MYLA-1582]]) |
| `close() -> int` | `async`: the window closed as its user closes it, the program waited for: its exit status (-1 for a signal, or killed when it doesn't end within `answer_ms`) |
| `kill()` | The program killed at once (for a `defer`; nothing once it ended) |
| `stdout() -> str`, `stderr() -> str` | What the program wrote so far (all of it once `close` returned) |
| `size() -> (int, int)`, `scale() -> float` | The window's size in points and its scale, as `hello` gave them |

A call that fails (an element not found, the program gone, an answer later than `answer_ms`) kills the program, then fails the test with the program's stderr. The program also ends when its connection does, so a test process that dies leaves nothing behind.

What the protocol is made of, shared by the server, the client and the preview's host (not in the facade):

| Item | Does |
| --- | --- |
| `AUTOMATION_PROTOCOL`, `ANNOUNCE` (`ui.automation`) | The protocol's version, 2; what starts the server's line on stderr, `"myla-ui-automation: "` |
| `start(k: Waker, g: Group<()>) -> Server`, `server_off() -> Server`, `struct Server` (`ui.automation`) | `async`: the server `MYLA_UI_AUTOMATION` asks for, started in the run's group, waking the window through `k`; a server that is off. Its fields and methods are `priv`: the loop's |
| `serve<S: Model<M, D>, M, D>(sv: Server, rt: Runtime<S, M, D>, w: Window, g: Group<()>) -> Served<S, M, D>`, `struct Served<S, M, D> { server: Server, rt: Runtime<S, M, D>, win: Window, going: bool }` (`ui.automation`) | `async`: the requests waiting served, one at a time, each answered after its frame; the run's state as they leave it, and whether it goes on |
| `query_json(q: Query) -> Json`, `query_of(j: Json) -> Result<Query, str>` (`ui.by`) | A query in the protocol's form (`{"by":"label","text":"+"}`, `{"by":"role","role":"Button"}`, `"within"`), and back |
| `role_of_name(name: str) -> Option<Role>` (`ui.by`) | The role `role_name` names so |
| `tree_line(ns: [Semantic]) -> str`, `nodes_json(ns: [Semantic]) -> Json` (`ui.host`) | A `tree` line; the elements as a `tree` and a `found` hold them |
| `node_of(j: Json) -> Result<Semantic, str>`, `nodes_of(j: Json) -> Result<[Semantic], str>` (`ui.host`) | An element of a tree's JSON, and the elements of `{"nodes": [...]}` |
| `recorder_from_env() -> Recorder`, `struct Recorder` (`ui.automation`) | The recorder `MYLA_UI_RECORD` asks for (off without it): each window event the loop takes, but frames and wakes, written to the file it names in std.window's text form, which `MYLA_WINDOW_EVENTS` replays in a headless window ([[MYLA-1553]]). Its field and methods are `priv`: the loop's |
| `scribe_from_env() -> Scribe`, `scribe_off() -> Scribe`, `struct Scribe` (`ui.record`) | The recorder `MYLA_UI_RECORD_REQUESTS` asks for (off without it): the session as protocol 2's requests by query, a JSON line each ([[MYLA-1556]], [[Architecture/UI/Automation-protocol#by-query]]). Its fields and methods are `priv`: the loop's |
| `test_source(recording: str, name: str, start: str, imports: [str]) -> Result<str, str>`, `statement_of(line: str, n: int) -> Result<str, str>`, `query_source(q: Query) -> str`, `source_str(s: str) -> str` (`ui.record`) | A recording printed as a Myla test file: a `#test` function `name` that starts the program with the expression `start` (brought by the lines `imports`), does each request with `RemoteApp`'s call for it and closes the window, expecting 0; why not, for a line that isn't a request. One request as a statement; a query, a string as Myla source |
| `pixels(n: int, scale: float) -> int`, `scaled(e: Event, k: float) -> Event` (`ui.preview`) | Points in pixels; an event's positions in points in pixels at `k` |

## Pictures and layout without a model

| Function | Does |
| --- | --- |
| `picture(v: View, width: int, height: int, e: Env) -> Image8` (`ui.paint`) | The picture of one view in a window of `width` by `height` points at the environment's scale |
| `layout_of(v: View, width: int, height: int, e: Env) -> [Node]` (`ui.layout`) | The nodes of a view laid out in such a window |
| `boxes(nodes: [Node]) -> [str]` (`ui.layout`) | Each node as `tag x,y wxh` |

An `Env` for them comes from `env(theme, scale, face)` or `env_for(theme, scale, faces: Typeface)` in `ui.view` (not in the facade).

## Internal

`pub` because the library's modules share them; they change without notice. Their fields and helper methods are `priv` ([[MYLA-1481]], D395), which no program reaches, but what the repository's own users (the examples, Genbeya Lite, `tests/ui/`, the previews' data and the wiki's blocks) read from outside the library, which stays public so that no program loses what it could do:

- `Runtime` (`TestApp.rt`): its fields `model`, `model_dirty`, `look_dirty`, `full`, `cx`, `ui`, `nodes`, `element`, `engine`, `damage`, `blits`, `bodies`, `wake`, and its methods `apply`, `drain`, `event`, `rebuild`, `frame`, `tick`; `Context.inbox`.
- What a `view` lowers to (D419, D421, D424): `view_action`, `view_fire_all` (`ui.view`), `view_fire`, `view_bind`, and for tests and previews `is_view_tag`, `state_path`, `json_field`, `json_with` (`ui.local`), `view_slot_around` (`ui.events`).
- `Interaction`: `fields`, `marks`, `scroll`, `overlay`, `slots`, its methods `handle` and `kept_elements` (the elements the maps kept by element hold, for a test of D392); `Marks.focused`, `hovered`; `Element.eid`, `tag`, `key`, `kids`.
- `Node`: all its fields (the display list, which tests read and the pictures' tests check); `Outline.rect`; `FieldState.anchor`, `caret`, `origin`, `scroll`; `Engine.keep` and `para_layout`; `Painter.canvas`, `paint_all`, `paint_ops`, `paint_region`.
- `ScrollWorld.states`, `text`, `panes`, `dnd`, `px`, `py`; `ScrollState.content`; `PaneWorld.splits`; `DragWorld.over`, `px`; `TextWorld.areas`; `AreaState.anchor`, `caret`, `lines`, `port`, `reveal`, `row`, `rows`, `text_x`, `text_y`, `view`; `ParaLayout.lines`, `ParaLine.pieces`, `height`; `Piece.span`; `GlyphRun.layout`, `y`; `OverlayWorld.float`.

By module:

- Accessibility ([[MYLA-1580]] to [[MYLA-1583]]): `ui.view`'s `Access` (`Node.access`: a node's name, hint, live, hidden, range, level, index and count), `no_access`, `state_bit` and `action_bit` (a state's and an action's bit), `access_states` and `access_actions` (each, in order); `Part`'s `with_states`, `with_state`, `with_range` (`ui.controls`); `chars_before` (`ui.events`: the characters before a byte offset); `query_for` (`ui.record`: the query that finds an element alone, the audit's too); `live_name`, `live_of_name` (`ui.host`); `ui.audit`'s `luminance`, `contrast`, `TARGET` (24 points) and `LARGE_TEXT` (24 points); `ui.access`'s `AccessHub` and `no_hub` (a run's bridges), `bridges_off` (`MYLA_UI_ACCESSIBILITY=off`), `text_edit` (the edit from one text to another, in characters), the runtime's `perform`, `bridge`, `bridged`, `hub_on`, `listen_from_start`, `serve_access` and `publish`, and `AccessPort`'s `listen`, `act`, `whole`, `next`, `poll`; `Update`'s `origin` and `active` (the window's place on the screen and its focus). `ui.atspi` ([[MYLA-1585]], [[MYLA-1586]]): `atspi_bridge` (the bridge), `atspi_wanted` (whether a run starts it) and `ON_LINUX` (whether the target has one at all), `AtspiTree` with `atspi_tree`, `no_snapshot` and its `answer(m)` and `property(path, iface, name)` (a client's call answered from a snapshot, and the action it asks for: `Answer { reply, act }`), `events_of(t, was, changes)` and `first_events(t)` (the events of an update: `Event { path, iface, member, detail, one, two, value }`, `signal_of(e)` its signal), `tree_dump(t)` (the tree as a client walks it), `atspi_interfaces()`, the mapping `role_number`, `role_name`, `state_bits`, `state_names`, `state_events`, `action_label`, `interfaces_of`, `actions_of`, and text in characters `text_of`, `chars_range`, `unit_at`, `unit_beside`, `spliced`, `path_of`, `eid_of`. The browser's mirror ([[MYLA-1588]], [[MYLA-1589]], [[Architecture/UI#the-browsers-mirror]]; `ui.mirror`): `with_mirror(bridges, window)` (the program's bridges with the page's mirror's added, where the window is a page's whose host keeps one: `ui_loop` calls it, so every program in a page has one), `encode(u: Update, last: Option<Snapshot>) -> str` (an update as the page takes it, JSON by element number), `element_json(s: Semantic)`, `changed_members(a, b)`, `json_text(s)`, `role_name(r: Role)`, and `parse_actions(s) -> [(int, AccessAction, str)]` and `action_named(name)` (what the page's elements were given, read back).
- `ui.app`: `Input` (a message or a job's end, as the inbox holds them), `Runtime`, `runtime` and `runtime_with` (a run's state, with a face or with a `Typeface`, which the driver works step by step: its methods `dirty`, `stale`, `apply`, `drain`, `take`, `start_jobs`, `event`, `rebuild`, `frame`), `face_of` (the font a run uses); the runtime's `tick` (the frame clock moved on, a rebuild when something drawn by it is due).
- `ui.view`: `Kind` and `Mod` (a view's kind and its modifiers), `Axis`, `Shape`, `StackSpec`, `FrameSpec`, `view_of`, `env`, `env_inside`, `env_with`, `toggle_of`, `field_of`, `slider_of` (the controls without a binding).
- `ui.element`: `Element`, `Marks`, `Matcher` (with `resolve`; `drop` and `drop_all` collect the old elements no view took, `Matcher.gone`, D392), `no_marks`, `no_element`, `matcher`, `flatten`, `eids`: the element tree and matching (D353).
- `ui.local` ([[MYLA-1474]]): `LocalSpec` (a slot's view before it is matched: its name, its first value as a `Json`, what makes its child; `Kind.Local`), `local_tag` and `is_local_tag` (its kind's name, `local:<name>`, which the semantic tree passes over), `SlotQueue` (the runtime's queue of writes), `slot_write` (the action a binding's write is), `local_child` (the child made from the value stored), `merged` and `same` (two writes in one event composed, D416; `Json` compared); the slots' values are `Interaction.slots` by element, the slots of the last match `Interaction.locals`, and the runtime's `run_slots` stores the writes after an event's actions.
- `ui.layout`: `breaks_words` (whether a text breaks a word wider than its width: prose, a text with a space, does), `Outline`, `TextRun`, `Op` and `Handler` (the display list), `Node`, `FieldState`, `Engine` (with `text_size`, `size_of`, `measure` and `recall` (the memo: sizes kept across frames by the views' and the environment's fingerprints, MYLA-1379), `size_at`, `kind_size`, `look_size`, `stack_sizes`, `place`, `lay_out_root`), `engine`, `bitmap_scale`, `lay_out`, `NEVER` (no time: nothing drawn changes with the clock).
- `ui.paint`: `Painter` (with `text_layout`, `run_op`, `run_ops`, `paint_region`, `paint_ops`, `paint_all`; a glyph cache for each face), `painter`, `painter_for` (with a `Typeface`), `device`, `op_bounds`, `node_bounds`, `merged`, `damage`; `in_order` (the operations in painting order), `solid_pixels`, `aligned`, `hiding_fill` and `around` (a region's part an opaque rectangle hides, and the bands around it, MYLA-1326).
- `ui.events`: `Interaction` (with `mark`, `field`, `edit`, `handle`, `dispatch`, `key`; the multiple click: `double_click_at`, `click_count`; the selections in the tree: `selection_of`; editing commands and the clipboard: `with_edits`, `edit_can`, `edit_target`, `edit_key`, `refresh_edits`, `paste`, `focus_for_menu`; the pointer's shape: `cursor_at`, `scrolls`), `interaction`, `forget` (`Interaction.forget`: the maps kept by element without the elements gone, D392), `slot_around` (the element of a slot around or inside a node: the test driver's and a preview's `set_local`), `hit`, `find`, `focus_order`, `next_focus`, `slider_value`, `insert`, `semantics`, `describe`, `one_line` and `many_lines` (a pasted text for a field and for an editor), `CLICKS_TAG`, `CURSOR_TAG`, `FOCUS_TAG` and `EDIT_MENU_TAG` (`ui.controls`, `ui.overlay`: the wrappers the tree passes over); `Interaction.focus_moved` and `bind_around` (`.focused`'s writes when the focus moves), `Engine.bound_focus` (where a `.focused` binding's change sends the focus).
- `ui.richtext` (selection, [[MYLA-1333]]): `RichSel`, `ParaPlaced` (with `pos`, `offset_at`, `x_of`, `distance`), `PlacedLine`, `PlacedPiece`, `selection_ops`; `TextWorld.selected_text`, `select_all` and `fresh_frame`; `Interaction.rich_event`, `para_under`, `nearest_in`, `put_sel`, `select_press`, `select_to`, `drop_selection`, `rich_selected`.
- `ui.textarea`: `AreaState.selection_info`, `offset_of`, `selected`, `put_text`, `select_everything`, `unit_at`; `Matcher.edit_port`; `ui.menu`: `text_menu` (a text view's context menu) and `View.edit_context_menu`; `ui.app`: the runtime's `run_edits`, `clip_with` and `clipboard_failed`; `ui.test`: `clicks`.
- `ui.test`: `test_face`, `difference`, `check_picture`; `ui.by`: `role_name`, `matches`.
- `ui.controls`: `Styles` and `default_styles` (the styles in effect), `Ctl` (the kinds the module adds, `Kind.Control`), `StepperSpec`, `PickerSpec`, `control_tag`, `control_text`, `hides_inside`, `sweep` (an indeterminate bar's phase), `Part` and `part` (what placing a control gives its node), `lines_path`, `lines_stroke`, `lines_bounds`; `Matcher.look` (a control's look from its state), `Engine.control_size`, `Engine.place_look`, `Engine.place_part`.
- `ui.textfield`: `new_field_state`, `editor_view`, `dots`, `stops_of`, `word_before`, `word_after`, `printable`; `Interaction.field_state`, `put_field`, `field_replace`, `field_move`, `field_press`, `field_drag`, `field_text`, `field_key`; `Engine.place_field`, `editor_ops`.
- `ui.scroll`: `ScrollSpec` (a scroll view's settings), `ScrollState`, `ScrollWorld` and `scroll_world` (the offsets by element, D359), `ScrollInfo` (a scroll node's handler), `Placed`, `Blit` (pixels to move), `LINE` (a notch, 40 points), `fresh_state`, `clamped`, `revealed`, `bar` (a bar's track and thumb), `scroll_damage` (the damage and the blits between two frames); `Engine.scroll_size`, `rect_where`, `place_scroll`, `bars`; `ScrollWorld.track`, `move_to`, `move_by`, `wheel`, `drag_to`, `press_bar`; `Interaction.scroll_event`.
- `ui.list`: `ListSpec` (a list's items as closures, D360), `ListInfo` and `info_of`, `RowInfo`; `Matcher.list_rows` (the rows shown built), `Engine.list_size`, `place_list`, `place_measured` (rows of their own heights), `dress_row`; `row_top`, `row_span`, `row_under`, `insertion_at` (a row's place for the events, with one height or measured); `Interaction.pick_row`, `list_press`, `list_key`.
- `ui.heights` ([[MYLA-1226]]): `RowIndex` (two Fenwick trees over the rows' measured heights, with `estimate`, `height`, `set`, `prefix`, `top`, `content`, `row_at`), `row_index`, `index_from`, `snapped_up`; `RowHeights` (a measured list's state by element, `ScrollWorld.heights`, with `key_seen`) and `row_heights`.
- `ui.textarea`: `Pos` and `pos` (a line and a byte offset, `Format` as `line:at`), `Edit` (an edit the history keeps), `split_lines`, `bounded` (the tree's value), `AreaSpec` (an editor's settings), `Area` (its parts, `Kind.TextArea`: `Whole`, `Port`, `Line`, `Caret`) and `area_tag`, `AreaState` (the editor's state by element) and `new_area`, `TextWorld` and `text_world` (the editors' and the rich text's state, in `ScrollWorld.text`; `TextWorld.code_face`, a face with `calt` on, made once), `ligatures_on` and `LIGATURES` (whether text takes ligatures, the environment's key of `.ligatures`), `cell_layout` (text on a grid as a std.font layout, a ligature face's glyphs substituted), `AreaPlaced`; `AreaState.span`, `end`, `clamp`, `reconcile` (the program's value taken in), `configure`, `line_layout`, `make_layout`, `rows_of`, `ensure_tops`, `top_row`, `total_rows`, `line_at_row`, `lines_shown`, `caret_box`, `row_in_line`, `pos_at`, `vertical`, `row_ends`, `back`, `forward`, `go`, `fire`, `replace`, `splice`, `undo_one`, `redo_one`, `indent_lines`, `line_ops`; `Matcher.area_resolve`; `Engine.area_size`, `place_area`, `place_port`; `Interaction.area_of`, `put_area`, `area_event` (the editors' events, before the scroll views'), `area_key`; `area_takes` (the keys a focused editor takes before a shortcut).
- `ui.richtext`: `GlyphRun` and `glyph_run` (`Op.Glyphs`: a std.font layout drawn, with `moved`, `bounds`), `Painter.paint_glyphs`, `ParaSpec`, `ignore_link`, `RichPart` (`Kind.Rich`: `Para`, `LinkPart`, `Rows`, `Cells`) and `rich_tag`, `Piece`, `ParaLine`, `ParaLayout`, `run_layout_of`, `RichPlaced`, `RowsSpec`, `DocState` (with `height`, `top`, `row_at`, `shown`), `TableSpec`, `fitted` (columns' widths in a width), `table_row`; `Engine.run_layout`, `para_layout`, `place_para`, `table_widths`, `rich_size`, `place_rich`, `place_rows`; `Matcher.rich_resolve`.
- `ui.markdown`: `inlines`, `plain`, `outline` and `outline_of` (a tree as text, for tests), `slug` (a heading's anchor); a page's views are made by its `para`, `block`, `item`, `table` and `row`.
- `ui.overlay`: `LayerSpec` (a layer view's settings, `Kind.Layer`), `LayerKind`, `Presented`, `LayerInfo` (a layer as the last layout placed it), `Pending`, `Floating`, `OverlayWorld` and `overlay_world` (the layers' state, lent to the matcher and the layout), its `float` and `clear_floating` (a view painted above everything at a point, taking no input: lane D's dragged picture), `then` (one action, then another), `panel`, `presented`, `kind_name`, `layer_tag`, `layer_text`, `placed` (where a layer goes), `TOOLTIP_NS`; `Matcher.layer_view`, `tip_view`; `Engine.layer_size`, `place_layer_view`, `queue_layer`, `place_layers`, `node_of`, `first_focus`, `place_floating`; `Interaction.take_overlay`, `top_layer`, `chain_bottom`, `layer_with`, `dismiss`, `focus_in`, `tip_shown`, `rest_on`, `reenter`, `overlay_event`, `menu_opening`, `menu_event`.
- `ui.menu`: `MenuSpec`, `ItemSpec`, `Opened`, `TYPE_AHEAD_NS`, `is_menu_key`, `type_ahead`; `Matcher.menu_view`; `Engine.place_menu`, `glyph_size`; `Interaction.open_menu`, `close_menus`, `close_menus_above`.
- `ui.shortcuts`: `Shortcut`, `KeyEntry`, `primary_is_meta`, `shortcut_title`, `is_chord`, `takes_own` (whether a focused control takes a key itself), `shortcuts_of`, `chosen`, `conflicts`; `Engine.register_keys`; `Interaction.shortcut_for`.
- `ui.palette`: `PaletteSpec`, `filtered`; `Matcher.palette_view`; `Engine.place_palette`; `Interaction.palette_event`.
- `ui.dnd`: `DndKind` (the kinds it adds, `Kind.Dnd`), `DragSpec`, `DropSpec`, `Reorder`, `dnd_tag`, `drag_row` (a list's row made draggable), `SourceInfo`, `TargetInfo`, `DragWorld` and `drag_world` (a drag's state, `ScrollWorld.dnd`; its `reset`, and `payload_of(eid)`, what a source carries), `insertion_index`; `Matcher.dnd_look`; `Engine.dnd_size`, `place_dnd`, `list_drag`, `last_pass`; `TestApp.drag_aim`; `Interaction.drag_held`, `drag_over_with`, `lift` (the picture on the overlay layer), `source_bounds`, `drag_bounds`, `drag_event`, `source_at`, `holds_its_own_drag`, `drag_start`, `target_at`, `index_in`, `drag_move`, `drag_drop`, `dropped`, `drag_key`, `keyboard_targets`, `aim`, `drag_step`.
- `ui.containers`: `PaneKind` (the kinds it adds, `Kind.Pane`), `SplitSpec`, `TabBarSpec`, `TabSpec`, `pane_tag`, `TreeSpec` and `TreeRows` (a tree's list, `ListSpec.tree`), `GripInfo`, `TreeInfo`, `PaneWorld` and `pane_world` (the panes' state, `ScrollWorld.panes`), `first_of`, `value_of`; `Matcher.pane_look`, `tree_spec`; `Engine.pane_size`, `place_pane`, `note_tree`, `panes_settled`; `Interaction.pane_held`, `pane_event`, `grip_at`, `move_grip`, `disclosure_press`, `toggle`, `tree_key`.
