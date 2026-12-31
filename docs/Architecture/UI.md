# UI

The declarative GUI framework in `lib/ui/`, pure Myla over [[Language/Standard-library/Window]], [[Language/Standard-library/Draw]] and [[Language/Standard-library/Font]] (round 9, [[MYLA-1182]] to [[MYLA-1187]]). A program describes its window as a value of one type, `View`, built by functions of its model; the framework keeps a retained tree beside it, lays it out, paints what changed and turns events into the program's messages. The plan it comes from is [[Project/GUI-plan]]; this page is what was built, and says where it stops. Every public function and type, by module, is on [[Language/UI-library]]; a reader's introduction is [[Tutorial/Building-a-user-interface]].

The owner's choices of 2026-12-02 hold: a model with messages (state local to a view came later, as slots erased to std.data.json's `Json`: [[#a-views-own-state]]), the framework in `lib/ui` beside `lib/std`, functions in lower case, no primitive and no raw memory. The library is a package of its own (D395), and its internals are `priv` ([[MYLA-1481]]): the fields and helper methods of the types the modules share (the runtime's, the element tree's, the interaction's tables, the layout's and painter's, the worlds', the specs', a slot's) can't be read, written or called by a program, nor such a type built by a struct literal. What the repository's own tests and examples read from outside (the driver's runtime, the display list's nodes, a few tables' maps) stays public, so that no program lost what it could do: [[Architecture/UI-library-internals]] lists it. Below, *internal* means `priv` or, for a function, not in the facade.

`ui` is a library root beside `std` ([[MYLA-1181]]): a program writes `import ui` (the facade, `lib/ui/ui.my`) or `import ui.app as app`, and in a checkout passes `--stdlib lib` until a bootstrap has embedded the library. The framework's modules import each other relatively (`tests/burn/test_ui_library.py` checks that none imports `ui.…`): `ui` is an ordinary name (the owner's decision of 2026-12-03), looked up in the program's root before the library's, so an absolute `ui.layout` inside the library would be a program's own `ui/layout.my` where it has one; relatively, a program's module never replaces one of the framework's, and the two are separate modules of one program ([[Language/Modules]]). Its tests are `tests/ui/*.my` (run by `tests/burn/test_ui.py` and its four siblings, `test_ui_b`, `test_ui_c` and `test_ui_d` interpreted, `test_ui_native` natively) and the `#test` cases of its modules; its examples are `examples/ui_counter.my`, `ui_todo.my`, `ui_converter.my`, `ui_settings.my`, `ui_timer.my` and `ui_notes.my`. The programs under [[#scrolling]], [[#lists-and-grids]] and [[#testing]] are tested ones; the other blocks on this page are fragments of a program.

[TOC]

## The modules

| Module | Holds | Public |
| --- | --- | --- |
| `ui/geometry.my` | `Size`, `Point`, `Rect`, `Insets`, `Proposal`, the alignments | all |
| `ui/theme.my` | `Color` and `Font` (roles a view names), `Theme` (the tokens), `light()`, `dark()`, `theme_from_toml` | all |
| `ui/view.my` | `View`, `Kind`, `Mod`, `Action`, the leaves, containers and modifiers | the functions and methods; `View`'s fields are `priv` |
| `ui/layout.my` | `Env` (what flows down the tree), the layout engine, `Node` and `Op` (the display list) | `Env`; `layout_of(view, size, env)` for tests |
| `ui/element.my` | The element tree: identity across rebuilds, the state an element keeps | `Element`; internal otherwise |
| `ui/paint.my` | Painting a display list onto a `draw.Canvas` at the display's scale, damage | `picture(view, w, h, env)`; `Painter` and `damage` internal |
| `ui/events.my` | Hit testing, pressed and hover, focus and Tab, keys, the semantic tree | `Semantic`, `tree_text`; `Interaction` internal |
| `ui/app.my` | `Model<M, D>`, `Context<M, D>` (with `map` for a component's, [[#components]]), `Job`, `Sender<T>`, `run`, `run_with`, `run_on`, `Options`, `context_for_tests`, `context_with` | all but `Runtime` and `Input` |
| `ui/binding.my` | `Binding<T>`, `map`, `constant` | all |
| `ui/controls.my` | The controls ([[#controls]]): `toggle`, `checkbox`, `text_field`, `secure_field`, `slider`, `stepper`, `picker`, `progress`, `progress_indeterminate`, `label`, `link`; their states and styles; the layout helpers `track`, `overlay`, `mark`; `.on_double_click`, `.cursor` | all but `Ctl`, `Styles` and `Part` |
| `ui/textfield.my` | The text field's editing, caret, selection and scrolling ([[#the-text-field]]) | `caret_x`, `offset_at`, `BLINK_NS`; internal otherwise |
| `ui/scroll.my` | `scroll_view`, `ScrollAxes`, `.scroll_to(id)`; the offsets (`ScrollWorld`), the scroll bars, the blit's damage | the functions and methods; the rest internal |
| `ui/list.my` | `list(items, key, row)` and its modifiers, `grid` | the functions and methods; the rest internal |
| `ui/heights.my` | A list's rows of their own heights ([[#rows-of-their-own-heights]]): the index of their sums (`RowIndex`), the state kept by element (`RowHeights`) | internal |
| `ui/textarea.my` | `text_editor` and its modifiers and styles ([[#the-text-editor]]); the editors' state, `TextWorld` | the views, modifiers and styles; the rest internal |
| `ui/richtext.my` | `span`, `rich_text`, `measured_rows` ([[#styled-text-and-markdown]]); `Op.Glyphs`, paragraphs broken into lines, rows of measured heights, tables | the views and `Span`'s methods; the rest internal |
| `ui/markdown.my` | `markdown`, `parse_markdown` and the tree | the view, the parser and the tree; the rest internal |
| `ui/overlay.my` | The overlay layer ([[#overlays]]): `popover`, `dialog`, `sheet`, `alert`, `tooltip`, `Placement`, `ButtonRole`; the layer's layout and events, the floating views | the views and modifiers; the rest internal |
| `ui/menu.my` | Menus: `menu_button`, `.context_menu`, `item`, `separator`, `submenu`, `menu_picker` | the views and modifiers; the rest internal |
| `ui/shortcuts.my` | Shortcuts and commands ([[#shortcuts-and-commands]]): `.shortcut`, `.commands`, `command`, `menu_from`, chords | the functions and methods; the rest internal |
| `ui/palette.my` | The command palette: `.command_palette`, `fuzzy_score` | the same |
| `ui/test.my`, `ui/by.my`, `ui/aim.my` | The test driver, its queries, and what keeps the pointer from an element | all |
| `ui/access.my` | Accessibility ([[#accessibility]]): an element's actions done by its number (`Runtime.perform`), the snapshot, its diff and the bridges' ports ([[#the-snapshot-and-the-bridges-api]]) | `Snapshot`, `Change`, `Update`, `AccessPort`, `AccessRequest`, `diff`; `perform`, `bridge`, `serve_access`, `publish` for the loop and the driver |
| `ui/ibus.my` | Input methods on Linux, a client of IBus ([[Architecture/UI/Input-methods]]) | `ibus_wanted`, `ibus_method`, `text_of`, `composed` |
| `ui/uia.my` | Windows' accessibility bridge, UI Automation ([[Architecture/UI/Windows-accessibility]]) | `UiaTree`, `UiaValue`, `UiaAnswer`, `UiaEvent`, `uia_tree`, `uia_events`, `uia_bridge`, `ON_WINDOWS` |
| `ui/audit.my` | The accessibility audit ([[#accessibility]]) | `Finding`, `findings_text`, `audit_of` |
| `ui/preview.my` | `Preview`, `preview`, `preview_with`, `preview_view`; a preview's loop for a host (`Session`, `Command`, `Shown`, `serve_model`) ([[#previews-and-the-host]]) | `Preview` and its functions in the facade; the rest a host's |
| `ui/host.my` | `myla preview`'s host: protocol 1 on the standard streams (`serve`, `Entry`, `commands_of`) | a host's, not in the facade |
| `ui/dnd.my` | Drag and drop ([[#drag-and-drop]]): `.draggable`, `.drop_target`, `.reorderable`, `drag_source`, `drop_zone`, their states and looks; the driver's drags | the functions, methods and states; the rest internal |
| `ui/containers.my` | `split`, `tabs`, `tree` ([[#split-panes-tabs-and-trees]]), their states and looks | the functions, methods and states; the rest internal |
| `ui/titlebar.my` | A title bar of the program's own ([[Architecture/UI/Title-bar]]), also where a Wayland compositor draws none ([[Architecture/UI/Wayland]]): `title_bar` and its parts, `.moves_window`, `Env.window`, the window's edges; `BarPlan`, `FrameWorld` | the views, states and styles; the rest internal |
| `ui/lang.my` | Labels that are messages ([[#languages]]): `Label`, `Labelled`, `Lang` (the locales asked for, the catalogs by domain), numbers and dates in a language | all |
| `ui/features.my` | What a build can leave out, a constant each (D520, [[Architecture/Project-tool#features]]): `ui_loop` and `automation.start` ask `AUTOMATION`, `ui_loop` `ATSPI` and `UIA`, `ui/messages.my` the locales' | `AUTOMATION`, `ATSPI`, `UIA`, `LOCALE_DE_CH`, … |
| `ui/messages.my` | lib/ui's own words, the `ui` domain, generated by `myla i18n gen` from `ui/locales/*.ftl` | the messages, `catalog_for`, `sources` |
| `ui/motion.my` | Animation ([[Architecture/UI/Animation]]): curves, transitions, `with_animation`, `.animation`, `.transition`; what is on its way (`Motion`) and what is painted for it | `Animation`, `Transition`, `Edge`, `MotionSetting`, the functions and methods; `Motion` internal |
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
pub struct Action { fire: async () -> (), … }   // and how what it changes is animated

impl<M, D> Context<M, D> {
    fun send(self, m: M) -> Action          // posts Input.Message(m) to the UI task's inbox
    fun sender<T>(self, f: (T) -> M) -> Sender<T>
    fun bind<T>(self, value: T, to: (T) -> M) -> Binding<T>
}
```

A variant with a payload is the function that builds it (D319), and it fixes a generic call's type parameters (D363, [[MYLA-1192]]): `cx.sender(Msg.Progress)` is a `Sender<int>`, as `cx.bind(self.name, Msg.Rename)` is a `Binding<str>`.

`cx.send(msg)` captures the message and the inbox, a `task.Channel` (a handle whose copies reach one queue); firing it posts the message. The closure is async because a channel's `send` is ([[Project/GUI-plan/Concurrency#gaps-this-shows]]); only the UI task fires actions, from its loop. Every message meets the model as it is when it arrives, never as it was when the view was built.

## Identity and the element tree

Each frame `body` gives a new tree of views. The framework matches it with the last one (D353, proposed):

- A child with a `key` (set by `for_each` or `.key(k)`) is the element of the last frame's child with the same key and the same kind, wherever it moved among its siblings.
- A child without a key is the element of the last frame's unkeyed child at the same position among the unkeyed siblings, if that was the same kind.
- Otherwise it is a new element with a new number (`eid`), and the old one is gone with what it kept.

What an element keeps across rebuilds lives in the tree's state, by `eid`: its box (the last layout), whether it is pressed, hovered or focused, a text field's text and caret. A scroll view's offset is kept the same way, by `eid`, in the interaction's `ScrollWorld` ([[#scrolling]]). A view's kind is its *tag*: `text`, `vstack`, `button`… Inserting a row at the top of an unkeyed list gives every row below the element of the row above it (its focus and caret move with the position); with keys they stay with the item. A test shows both.

**A gone element's state goes with it** (D392, [[MYLA-1473]]). Element numbers are never used again, so nothing would ever read the state of an element that is gone, but it used to stay in the maps: a list's rows scrolled out come back as new elements (D360), and each text field in a row left its `FieldState` behind. The matcher now collects, as it matches, the elements of the last tree that no view took (`Matcher.gone`: a keyed child whose key is gone, the unkeyed children past the last matched, an element whose kind changed, and everything inside each), and the runtime removes them from every map that keeps state by element (`Interaction.forget`: the fields, the scroll states, the lists' infos and picks, the rows' heights, the editors' and pages' states, the rich text selections and texts, the menus' editing bits, the splits, the trees' expanded keys, the open menus); the tables the layout writes again each frame need nothing. The cost is a few map lookups for each gone element and none for a frame that keeps every element, such as a hover's (Genbeya Lite's `--bench=targets:40` the same before and after, within its noise: [[MYLA-1473]]). `tests/ui/forget_test.my` scrolls a list of rows with text fields through and back and toggles a scroll view and an editor away, and counts what the maps keep of elements the last match didn't make: nothing.

## Layout

SwiftUI's protocol (D352, proposed): the parent proposes a size, the child answers with the size it takes, the parent places it.

- `Proposal { width: Option<float>, height: Option<float> }`: `None` asks for the ideal size, a number is the space offered (`INFINITY`, 1e9, for as much as wanted).
- `size_of(view, proposal) -> Size` answers. Text wraps at the proposed width and measures through std.font (std.draw's bitmap font without one); a shape takes what it is offered (10 points for `None`); a spacer is flexible along its stack's axis; padding and frames adjust the proposal and the answer.
- **Stacks** offer the space left to their children in order of flexibility: each child is measured with the smallest and the largest proposal along the axis, the least flexible go first, each offered an equal share of what is left, or all it would like where the others of its priority get theirs too (a padded label that chose first was offered half the row and wrapped though the row had room, [[MYLA-1832]]); a higher `layout_priority` goes before all lower ones. Children are aligned across the axis by the stack's alignment.
- `place(view, rect)` gives each element its box, in points from the window's top left, rounded to the device's pixels so edges stay sharp at every scale.
- Answers are kept across frames (the memo, below), so a deep tree isn't measured three times per level, and a frame measures only what changed.

**The memo** ([[MYLA-1379]], [[MYLA-1229]], the proposed D378). A size is a pure function of the resolved view (its kind's data, its modifiers, its children), the part of the environment sizes read, the axis of the stack it is in and the proposal; per-element state never enters it, as the matcher has already turned that state into views (a control's look, a list's rows, an editor's lines). So answers are kept by fingerprints, not by element:

- `View.fp`, written by the matcher bottom-up as it resolves (`layout_fp` in `ui/element.my`): a hash (std.hash) of the view's tag, the data its size reads (a text's string, an image's size, a stack's spacing and alignments, a list's count and row height, a scroll view's axes, a paragraph's spans, a table's cells), every modifier with its data (a style or a button style by its kind alone: its result is in the children), and its children's fingerprints. Functions (actions, bindings) aren't in it: they change no size. 0 is a view the matcher didn't see, which is never kept across frames.
- `Env.fp`: what sizes read of the environment, the theme, the scale, the face (its family, style, metrics and size of data), the font and the line limit, hashed at the root each layout (`env_fp`) and mixed again by `env_with` for `.font`, `.line_limit` and `.theme`. The axis a stack sets for its children goes into the key beside it.
- The memo, one map from a `uint64` key to an `Answer` that holds the whole key (the fingerprint, the environment's, how many of the view's modifiers, the proposal's two dimensions as bits) and is checked whole, so a collision of keys is a miss; the size, a stack's children's sizes (`stack_sizes`, asked again by placing), and the last frame that used it. Every 16 layouts the answers no frame used in the last two go.
- Not kept across frames: a view with no fingerprint (made during layout), and everything with `Engine.keep` false, which is the memo off: answers by element within one frame, as before it. Placing (boxes, the display list, handlers) runs every frame; only measuring is skipped.

What invalidates an answer is a change of its key, so the rule for a change to the framework is: anything a size reads must be in the view's fingerprint or in `Env.fp`. A new kind or modifier whose size depends on data adds that data to `layout_fp`; a new environment value that sizes read is mixed into `Env.fp` where it is set; state read by element during layout must not decide a size (it would be a stale answer: make the matcher turn it into views, as the looks are). `tests/ui/memo_test.my` holds the rule: ten scenes (a card whose theme, font and line limit change around children that stay the same, every control, an editor typed in, a scroll view mid-scroll, a list of 1,000, a list of measured rows that change height and width, menus and a submenu, a drag in flight, panes, tabs and a tree, the environment read by a view with rich text and Markdown) run with the memo and without, the display lists compared after each of about 90 steps on both runners, the pictures natively (`memo_pictures_test.my`); genbeya_lite's `tests/memo_test.my` does the same with seeded random events on its board. Taking the font, the line limit or a text's string out of the keys fails them.

Points are the unit; the window's scale (from its `Resize`) turns them into pixels when painting.

## Painting and damage

Placing a view also writes its *display list*: a flat list of `Node`s in painting order, each with its element, box, clip, the operations drawn before its children (`pre`: shadow, background, a pushed clip or layer, its own content) and after (`post`: border, popped clip). `Op` is plain data with `Eq` (`Fill`, `Stroke`, `Text`, `Image`, `Shadow`, `PushClip`, `PopClip`, `PushLayer`, `PopLayer`). A frame compares its nodes with the last frame's by element: a node whose operations changed damages its old and new bounds, a new or removed one its bounds, and so does one drawn before or after others it wasn't: of the nodes found in both lists, those outside a longest rising sequence of their old places (`out_of_order`), as of each pair that changed places one is among them ([[MYLA-1275]]). Only the damaged rectangles are cleared and repainted (`Canvas.clip_to`) and presented (`Window.present(img, damage)`); a test checks that a damaged repaint gives the picture a full one gives. Within a region, the part that the last opaque rectangle hides (a pane's background, within the clips open there, none in a layer or a rounded clip) is painted from that fill on, the bands around it as usual (`hiding_fill`); a clip apart from the region is an empty rectangle, not a rounded mask; an opaque rectangle on whole pixels is a `clear` of them, a row at a time, rather than a rasterised path ([[MYLA-1326]]: a task opened in genbeya_lite painted its pane three times). A layer (an opacity) apart from the region is left out, and a rounded clip whose corners the region doesn't reach is clipped as its rectangle ([[MYLA-1379]]). Which node is which in the last frame's list is found at its index where the lists line up, through a map of the old nodes only where they don't.

Text is laid out at the size times the scale and drawn through a `font.GlyphCache` with a size limit; layouts are cached by text, size and width.

## Fonts

**The carried font** ([[MYLA-1762]], D532 to D538; until then Fira Code, [[MYLA-1283]]). A program that names no font draws with Myla Mono, which the tools carry: `lib/ui/mylamono.my` holds a subset of Monaspace Neon 1.400 (GitHub and Lettermatic) in regular, bold, italic and bold italic: Latin with Vietnamese, Greek, Cyrillic, punctuation, arrows, mathematical operators, technical symbols, box drawing, block elements, geometric shapes, symbols and dingbats, with its texture healing (`calt`: an `m` beside an `i` takes some of its cell) and its ligatures; no hinting and no `GPOS`. It is renamed because its licence reserves the names "Monaspace", "Neon", "Argon", "Xenon", "Radon" and "Krypton" (`lib/ui/fonts/README.md`). `scripts/gen_ui_font.py` makes the module from the release, checked by SHA-256. So a window, `myla preview` (no `--font` needed) and the VS Code panel draw the same pixels on every machine; the system's default family is no longer what a program gets by accident.

**How it is stored, and when it is decoded.** A face is deflated, then written as one base-95 string literal, the library's way for generated data (D333, D536): 896 KB of faces are 414 KB deflated and 518 KB in a binary. `ui.fonts` decodes the regular face when a run starts; the others stay packed (`PackedFace`, private to `Typeface`) until text in their style is laid out (`TextWorld.face_of`), once, and the painter takes them from the layout (`Painter.share`). `Typeface.face(i)` decodes one for a program, `unpacked()` all of them. A face is 2 ms natively and 0.43 s interpreted; in a page 20 ms for the first, whose code is still being compiled, and 4.5 for the next (2026-12-22). Interpreted it was 2.9 s before the interpreter ran `std.compress.inflate` as the function compiled into it ([[MYLA-1786]], `inflated_value` in `selfhost/interp.my`).

**One font in the library.** The tools carry every module of `lib/`, so a second font would make `myla` and `myla-lsp` larger for everybody; Fira Code's module is no longer there. `scripts/gen_ui_font.py --family firacode --out firacode.my` makes it for a program that wants it, and `--family argon`, `xenon`, `radon` and `krypton`, with fewer faces or less coverage if asked, the rest of Monaspace: `.typeface(fira_code())` draws with it. A program carries the default font even when it names another, as the one it falls back to when a file or a family isn't found.

**A letter and its accents** ([[MYLA-1764]]). std.font draws a letter and the combining marks after it as the one character they are (`unicode.compose`) where the face has it, so decomposed Vietnamese (`e`, U+0323, U+0302) is drawn as the composed form is, healing included, and a caret stops at the letter. A mark that doesn't compose keeps a glyph of its own, the missing one in Myla Mono, which has no combining marks.

**A typeface, not a face.** The environment carries `Env.faces: Typeface`: the regular face (`Env.face`, which sizes and plain text read), a bold, an italic and a bold italic face where the family has them, whether the regular face is monospaced, and the features that are its ligatures (`ligatures`: Myla Mono's `calt`, `liga` and `ss01` to `ss10`). A feature all text takes (Myla Mono's healing) is on in the faces themselves. `Options` chooses it (`typeface_of`): a whole typeface (`.typeface(tf)`), faces given (`.face(f, bold:)`), a file (`.font_file(path)`: a `.ttc`'s bold and italic faces are taken too), a system family by name (`.font_family(name)`, `""` for the system's sans serif: std.font's `find_in` at weights 400 and 700, upright and italic), else the carried font; a file or a family that isn't found leaves the carried font. The painter keeps a glyph cache a face.

**What is real and what is synthesized.** Bold is the bold face when the family has one (the carried font, a `.ttc` with a bold face, a system family's bold): a bold span is laid out and drawn in it (`GlyphRun.face`), else struck twice a fraction of a pixel apart. Italic is the family's italic face ([[MYLA-1413]]), laid out in it and cached as upright glyphs are; without one (the test font) the span's outlines are sheared by 0.2. A bold italic is its own face, else the italic face struck twice, else the bold face sheared: the slope first, then the weight, as CSS chooses (`Typeface.styled`). A view's text is bold by `.bold()` (`Env.bold`), else by its style's weight in the theme (`Theme.weight`, D981: the headline's is 700, the others' 400; `Env.is_bold`), and so are fields, editors and spans in it; `TextRun` and `GlyphRun` carry the face's number and whether it is struck twice. Monospaced text in a monospaced face is the face's own layout; in a proportional face it is the face laid on a grid of its digits' width, as before.

**Ligatures.** std.font reads GSUB's substitutions that keep a glyph a character ([[Language/Standard-library/Font#inside-a-font]]), which is what Myla Mono's ligatures come to: `->` becomes an empty glyph and an arrow glyph that reaches back over the first cell, each of the characters' advance, so the carets, clicks and selections stay where the characters are. Code takes them: Markdown's code spans and fenced blocks (spans marked `code()`) and a monospaced editor; other text doesn't; `.ligatures(false)` on any view turns them off inside it, `.ligatures(true)` turns them on for every editor inside it. The face with its ligatures on (`Typeface.ligatures`) is made once a face (`TextWorld.code_face`).

**Tests compare numbers in the test font, pictures in the carried one** ([[MYLA-1417]], D976). `ui.test` draws with `tests/burn/data/images/fonts/MylaTestSans.ttf` (a proportional face, its bold synthesized; looked for from the working directory up), whose sizes the layout tests state; every pinned picture is drawn with `.typeface(ui.carried())`, as a program's window is. The carried font is 518 KB of a UI program's binary ([[Architecture/Binary-size]]); a program that doesn't import `ui` pays nothing.

**Several families in a window** ([[MYLA-1415]]). A theme names a family for text and one for code (`Theme.family`), and a part of a window may have a theme of its own, so the environment has `Env.faces` (text), `Env.code` and `Env.families`, all the window draws with so far: the run's own is number 0 and stands in for a name that isn't there. A face's number in a drawing operation is four times its family's and its style's (`Typeface.number_of`); the painter makes a glyph cache the first time it draws with one. `FontBook` (`ui/fonts.my`) holds the families and finds more: those the program named (`Options.named_font`), the carried one, then the font folders.

**A character no face has** ([[MYLA-1649]], D487). `font.Font` can have others behind it (`with_fallback`), so whatever lays text out, measures or paints it takes the missing characters from them without knowing (`Placed.face` says which font; the editor's grid, `cell_layout`, asks them itself). Finding them is the runtime's work, since the layout and the environment have no state to do it in:

1. Where a text is laid out anew (`text_size`, `run_layout`, a field's and an editor's line), its characters without a glyph go to `TextWorld.missing`, and a theme's unknown families to `TextWorld.unknown`. ASCII isn't looked at, a layout that is kept was looked at when it was made, and nothing is noted for a window that looks nowhere.
2. After the layout `Runtime.find_fonts` hands both to the book. With something found, every family gets the new fonts behind it, what was measured, laid out and decoded is forgotten, and the frame is laid out again before anything is painted. Each name and each character is looked for once, so this ends.
3. `FontBook.find_characters` asks the carried regular face first (a window in a system family without arrows, say), then the folders' fonts, scanned at the first need: the families of the character's writing (`writing_of`: kana and hangul say it, else the window's locales, else simplified Chinese), the system's usual ones, the symbols', then all others, upright and regular ones first. `FaceInfo.covers` reads a file's character map alone.

A run in a window that is shown looks in `font.system_dirs()`; a headless one, `ui.test` and `myla preview` look nowhere, so that their pixels are the same on every machine. WebAssembly has no folders: a page's program puts its own fonts behind the family (`Typeface.with_fallback`). The fonts found are regular ones, drawn twice in a bold text and upright in an italic one. Arabic, Hebrew and the Indian scripts get their letters but neither their order nor their joining (D486).

A found face is `font.open`'s: its tables without the outlines, each of which is read from the file when it is first drawn (the mask is kept by the glyph cache). WenQuanYi Zen Hei, 16.8 MB, takes 0.37 MB so and 5 to 12 ms to open, against 77 to 216 ms to read whole. Mapping the file instead would need a primitive on every target, and a file cut short while it is mapped ends the program; read a glyph at a time, it is a glyph that isn't drawn. On a loaded machine with 376 faces (2026-12-31): the scan 25 ms, asking all of them for a character 3 to 17 ms, a window's first Japanese text 25 ms in all, once; ASCII text costs nothing.

## Sizes that hold text

The rule ([[MYLA-1420]], the proposed D382): a size that has to hold text is made of the text's metrics, never a number tuned for one font. Layouts were tuned and pinned with the test font, whose lines are 1.12 em; the carried font's are 1.245 em and its characters a third wider, so constants that fitted (a card of 92 points for two lines of title and a row of chips) ate their padding when the font changed, and nothing failed.

- **What exists**: a text's own size is measured (`text_size`), and padding and frames around it add to it, so a control's height is its label's plus its padding by construction (the theme's `min_height` is a floor that body text passes with both fonts). What has to be decided before the text is laid out, a list's one row height above all, could not be stated in the text's terms.
- **`Env.text_height(f, lines:)`**: the whole points that `lines` lines of the style `f` take in an environment (its face, its theme's sizes and line height, its scale), never less than such a text measures and less than a point more (`tests/ui/metrics_test.my` checks that at four scales, three fonts and four styles). It reads only what `Env.fp` holds, so a size made of it is keyed right by the memo. A program reads it in `with_env`: `with_env((e) => list(…).row_height(e.text_height(.Callout, lines: 2) + 30))`. `Env.text_width(s, f)` is its partner across, for a width that must hold some text (a column a title's line of characters wide).
- **Defaults**: a list's rows without a `.row_height` are a body line and 15 points, a tree's a body line and 11: the 32 and 28 points they had with the test font, 34 and 30 with the carried one. The matcher decides it (it has the environment) and writes it into the list's spec, so the layout, the interaction and the fingerprint read the number.
- **A row of one height** that must hold its content says how tall that content is from the metrics, and lays it out so it can't overflow (a title cut at two lines inside a frame of two lines, chips on one line). Rows whose content differs take their own heights ([[#rows-of-their-own-heights]]): genbeya_lite's cards are as tall as their titles (one line or two), `card_size` in `examples/genbeya_lite/src/views/card.my` giving the column its estimate.

## Events

The window's events go to the element tree, not to views:

- **Pointer**: the topmost node under the pointer that takes input (not hidden, not disabled, inside its clips) is hit. A press on a button marks it pressed and captures the pointer; the release over it fires its action. Moving marks the hovered element.
- **Focus**: buttons, toggles, text fields, sliders, steppers, pickers, links, scroll views and lists take focus, in the order they are drawn, unless disabled; Tab and shift+Tab move it, a click gives it. A control disabled while it has the focus keeps it but takes no keys and no text ([[MYLA-1245]]). Enter and space fire the focused button or link or flip the toggle; the arrows, Home and End move a slider, a stepper or a picker; `Text` events and the editing keys go to the focused text field ([[#the-text-field]]). A control of `ui/controls.my` handles keys through `Handler.Keys`, a function from the key and the modifiers to actions.
- **The semantic tree** ([[MYLA-1221]] for the selection): each node's role (`Button`, `Text`, `TextField`, `Toggle`, `Slider`, `Stepper`, `Picker`, `Progress`, `Link`, `Image`, `Shape`, `Separator`, `Group`, `ScrollView`, `List`, `Row`, `TextArea`, `Menu`, `MenuItem`, `Dialog`, `Tooltip`), label, value, states and box, and a text's selection: `Semantic.selection` (a field's or an editor's anchor and caret as byte offsets in its value; (-1, -1) for none and for rich text, whose positions are in its document) and `Semantic.selected` (the text, its first 1,000 bytes; a secure field's dots), filled by `semantics_of(nodes, ui)` from the interaction's state, shown by `tree()` as `selected "…"`, read by the driver's `selection(q)` and `selected_text(q)`. What is inside a button, a toggle, a field, a slider, a link or a progress bar (its look) is left out; a stepper's minus and plus and a picker's segments stay, as a pointer operates them. Tests query it, and assistive technology reads it ([[#accessibility]]).
- **Double and triple clicks** ([[MYLA-1216]]): std.window's press carries no count, so the framework counts (`Interaction.clicks`, `click_count`): a press within 500 ms on the frame clock (`CLICK_NS`; later a platform's setting) and 4 points (`CLICK_SLOP`) of the last is the next of a multiple click, 1, 2, 3 and then 1 again; a key or typed text between makes them single clicks. The runtime moves the clock to the window's `now()` before each input event (`ui_loop`, the preview's loop), so presses seconds apart without a frame between aren't a double click; the test driver's presses are all at one time, so a test that means two clicks advances the clock (`advance`), and `double_click(q)`, `triple_click(q)` and `pointer_drag(…, n: 2)` make them. A field and an editor select a word on a double click (`word_at`: a run of letters, digits and `_`, of spaces, or of other characters; std.unicode has no UAX #29 word boundaries, [[MYLA-1453]]) and all (the editor: the logical line with its break) on a triple click, a drag after it extending by words (lines); rich text the same, a paragraph on a triple click. A button or a draggable takes two clicks as two, as before; `.on_double_click(action)` (a wrapper control, `Ctl.Clicks`, which the semantic tree passes over) fires its action after the second press's own, inside the view or around what it hits, never while a layer is open. A split's divider keeps the double click it had (400 ms). Genbeya Lite's wiki tree opens and folds a page on a double click.
- **The clock**: the runtime keeps the frame clock's time (each `Frame` event's, or the test driver's `advance`) and the earliest time at which something drawn by it changes (`wake`: a caret's next blink, an indeterminate progress bar's next frame). `tick(now)` rebuilds when that time comes, and the loop asks a window for a frame when it is within one frame; a later one (a caret's blink, a tooltip) is waited for by a timer in the run's group that wakes the window, so a focused field costs a handful of wake-ups a blink and not sixty a second ([[MYLA-1281]]).

## Accessibility

The semantic tree is what assistive technology reads ([[Project/Proposals/Accessibility]], D450 to D458): a screen reader asks the system's accessibility interface what is in a window, and lib/ui, which draws every pixel itself, answers from this tree. Its first step ([[MYLA-1580]], D451) made it carry what every platform's interface needs, with no platform bridge yet:

- **Identity.** `Semantic.eid` is the element's number (`Node.eid`, D353): the same across frames while the element lives, never used again after. `Semantic.parent` is its parent element's number, the nearest one kept in the tree (a `.on_double_click`, `.cursor`, `.focused` or `local` wrapper passes its parent on); `0` is the window, the tree's root, whose children are the root view and each open layer (a dialog, a menu, a tooltip). The tree printed by `tree()` doesn't show the window: it is implicit, so the printed form didn't change.
- **States as states** (`AccessState`, `Semantic.has(s)`, `states()`): `Disabled`, `Focused`, `Pressed`, `Hovered` (the interaction's), `Focusable`; `Checked` (a toggle on, a menu item checked), `Mixed` (none of lib/ui's controls is three-state yet), `Selected` (a list's or tree's row, a tab), `Expandable` and `Expanded` (a tree's row with children and its disclosure mark, a menu's button), `Editable`, `ReadOnly`, `MultiLine`, `Secure` (fields and editors), `Modal` (a modal layer's content: a dialog, a sheet, an alert), `Busy` (an indeterminate progress bar), `Draggable` and `Dragging` (a drag source). These were words in `value` before (`"on"`, `"off"`, `"selected"`, `"expanded"`, `"collapsed"`, `"checked"`, `"busy"`, `"draggable"`, `"dragging"`, `"selected, dragging"`); the layout writes them as bits on the node (`Node.states`), the semantic tree adds the interaction's. `tree()` prints the ones that were words, first in the brackets: `toggle "Wi-Fi" [checked, focused]`, `row [selected]`, `disclosure "/docs" [collapsed]`, `progress "Sync" [busy]`. A drop target's `"accepts"`/`"refuses"` stays a word in the value: no platform has a state for it.
- **Numbers as numbers**: `Semantic.range`, a `ValueRange { min, max, step, now }`, on a slider (its step the arrows' twentieth), a stepper and a determinate progress bar (step 0); the value keeps the text (`"2.50"`, `"3"`, `"40%"`), which the platforms take as the value's text.
- **Structure**: `level`, a heading's level (Markdown's headings; `.accessibility_heading(n)` on any view) or a tree's row's depth from 1; `index` and `count`, a list's row's place from 1 and the list's count, the rows not built included (a lazy list of 1,000 says `index 3 of 1000` for the rows it built, D360).
- **Text in characters**: `Semantic.chars`, the selection's anchor and caret in characters (code points, AT-SPI's unit) beside `selection`'s bytes, for fields (a secure field's characters are its dots) and editors (counted over the lines before the caret).
- **Actions by name** (`AccessAction`, `Semantic.can(a)`, `actions()`): what can be done to an element without a pointer, from its handler, role and states: `Press` (a button, a link, a menu item, a tab, a view with `.on_tap`), `Toggle`, `Increment` and `Decrement` (a slider, a stepper, a picker, a tab bar), `SetValue` (a slider), `SetText` (a field), `Expand` or `Collapse` (a tree's row and its mark), `ShowMenu` (a menu's button), `Select` (a row of a list with a selection), `Focus` (what takes focus), `ScrollIntoView` (anything inside a scroll view, a list or an editor). A disabled element offers only `ScrollIntoView`. `Runtime.perform(eid, a, text)` (`ui/access.my`) does one by the element's number: the element's own handler fired (a button's action, a toggle's flip, a field's binding set to the text, a row picked, a tree's row toggled), the keyboard's arrows for the steps (the element focused first), a menu opened as its keys open it, a scroll view's offset moved as a focus moved there moves it; nothing is pressed under a pointer, so it reaches a button scrolled out of view as well. The driver's `act(q, a, text)` is it for tests.
- **Names, descriptions, decoration, announcements** ([[MYLA-1581]]): `.accessibility_label(s)` names a view (`Semantic.label`, what `by.label` finds), in place of its text: an `image` and a `button_view` of an icon have no other name. A text field's name is its label, else its placeholder; with a label, the placeholder becomes its description (`hint`), as ARIA treats a placeholder. `.accessibility_hint(s)` is the description, `.accessibility_hidden()` leaves a view and its inside out of the tree while it is still drawn and takes input. The modifiers are the view's own (they don't inherit), written into `Node.access` by the layout; the outermost wins. `.live(how)` makes a live region: the layout notes each live element's text (its label and value, then those of what the tree shows inside it: `Engine.lives`, nothing for a frame without one), and the runtime compares them with the last frame's after a rebuild (`hear_lives`) and announces each that changed, not one that appeared. `cx.announce(text, how)` is a `Job` that runs nothing: `apply` takes what it says as `update` returns it. Both are kept only while something hears them (`Runtime.hearing`: the test driver, a bridge that listens), so a run nobody reads keeps nothing; the driver's `announcements()` lists them.
- **The audit** ([[MYLA-1582]], D457; `ui/audit.my`): `TestApp.audit()` and `RemoteApp.audit()` (the protocol's `{"audit": true}`) check a window as it is now, from the semantic tree and the display list, no pixels: a control or an image without a name; each text's colour against what is painted under the middle of its box before it (the window's colour, then every fill over that point in order, a layer's opacity applied to what is in it; a picture under it with no opaque fill over the picture leaves it unchecked), below 4.5:1, or 3:1 from 24 points (the theme's `LargeTitle` and `Title`), disabled text exempt; something to press under 24×24 points whose circle of 24 points around its centre touches another target, unless an element around it offers the same actions (a disclosure mark in its row) or it is a link in a paragraph (WCAG 2.5.8's exceptions); Tab stepping to an element above it in the same column or to the left on the same line (columns side by side are read one after another, so a step from the bottom of one to the top of the next is fine). Boxes are the part that shows, within the clips around the element. Each finding names its element by the recorder's query (`record.query_for`: its id, its label, else within an element that has one). The examples and Genbeya Lite are audited in their tests; what was found is on [[MYLA-1582]].
- **The themes meet the audit's contrast rule** (D462, [[MYLA-1715]]): `tests/ui/contrast_test.my` walks every built-in style at rest, focused, hovered and pressed, on the window and on a surface, in both themes, and finds nothing below 4.5:1. The pairs that decide the tokens are the bordered button's: the accent (and an alert's danger colour) on the border colour while pressed, 4.50:1 to 4.52:1, and the secondary text on the control colour, 4.52:1 and 4.55:1. A token changed in `ui/theme.my` goes through that test. Below the rule still: a link or secondary text on the accent's tint of a selection ([[MYLA-1716]]), the light theme's success colour on the control colour (3.90:1; no style of lib/ui's uses it there), and the borders themselves, which are no text (1.4:1 to 1.7:1 on a surface, where WCAG 1.4.11 wants 3:1 of a control's boundary that nothing else shows).
- **The protocol**: the automation protocol's element (`host.my`'s `node_json`, `node_of`) carries all of it within protocol 2, as members an older client passes over ([[Architecture/UI/Automation-protocol]]).

### The snapshot and the bridges' API

What every platform's bridge reads ([[MYLA-1583]], D450, D456; `ui/access.my`), so that no bridge waits for the UI task:

```mermaid
sequenceDiagram
    participant B as bridge (a task of the run's group)
    participant L as UI task (ui_loop)
    B->>L: port.listen() (a request, the window woken)
    Note over L: requests served after the inbox: listening on, a whole snapshot due
    L->>B: Update { snapshot, changes: [], whole: true }
    Note over L: an event, a frame whose tree changed
    L->>B: Update { snapshot, changes: [Named, States, Focus, Said, …] }
    B->>L: port.act(eid, .Press)
    Note over L: Runtime.perform, its messages applied, the frame
    L->>B: Update { …, refused: [] }
```

- **A bridge** is an `async (AccessPort) -> ()` given to `Options.bridge(f, listening: false)`; `ui_loop` starts each as a task of the run's group with its port, from its start until the window closes (`MYLA_UI_ACCESSIBILITY=off`: none). The AT-SPI bridge ([[MYLA-1585]], [[#the-at-spi2-bridge]]) is such a function, started by lib/ui itself where a desktop has an accessibility bus; the browser's mirror ([[MYLA-1588]], [[#the-browsers-mirror]]) is one with `listening: true` (D456: it must exist before a screen reader looks), which lib/ui starts itself on a page's window and whose body copies each update into the page through an import; Windows' ([[MYLA-1591]], [[Architecture/UI/Windows-accessibility]]) one that answers UI Automation's calls, which the runtime hands to its task. A test gets one from the driver: `app.listen()`.
- **`AccessPort`** (copies reach one connection): `listen(on)` (sent updates from now on, or no more: a bridge listens while it has a client), `act(eid, a, text)` (an action by element number, done at the loop's next turn by `Runtime.perform`), `whole()` (a whole snapshot at the next turn), `next()` (waits for the next update; None once the run ended), `poll()` (those waiting). Requests go on a channel and wake the window, as the automation server's do (D361); the loop takes them after the inbox each turn (`serve_access`, one comparison while no bridge has a port), and the actions' messages are applied before the frame.
- **`Update { snapshot, changes, whole, refused, origin, active }`**: after each frame whose tree was rebuilt (and after a turn that served a `listen` or `whole`, though no frame is due) the loop builds a `Snapshot { title, width, height, scale, focus, nodes: [Semantic] }` and the `Change`s since the last one sent (`diff(a, b)`, by element number): `Removed(eid, parent)`, `Added(Semantic)` (an element whose parent changed is both), then each kept element's `Named`, `Valued` (or `Edited(eid, at, gone, came)` in characters for a field or an editor), `Described`, `States(eid, gained, lost)` (focus, hover and the press aside), `Ranged`, `Caret` (the selection in characters), then `Focus(from, to)` and `Title`; and `Said(Announcement)` for what was announced or what a live region changed to. A first update, or one asked for, is `whole`, its changes only what was said. A rebuild to the same tree (a caret's blink) sends nothing. `refused` says why actions couldn't be done (`element 12 can't toggle`). `Update.text()` prints the changes a line each: `focus 3 -> 5`, `states 5 +checked`, `text 12 at 0 -"" +"Tea"`, `said polite "Saved"`.
- **What each bridge makes of it** (from the proposal's tables): AT-SPI emits `ChildrenChanged` for `Added`/`Removed` (on the parent), `PropertyChange` for `Named`/`Valued`/`Described`, `StateChanged` for each state gained or lost and for `Focus`, `TextChanged` and `TextCaretMoved` for `Edited` and `Caret`, `Announcement` for `Said`, and answers `GetChildren`, `GetExtents`, `GetState` from the snapshot; UIA raises structure, property, focus and notification events; the mirror adds, removes and updates DOM elements by number.
- **Cost.** Nothing is built while no bridge listens: the loop's added work is one comparison a turn (`bridged`), another after a frame (`hub_on`), and the test driver's `publish` returns at once. Measured natively (2026-12-10, `s7/A1`, a to-do list of 12 and of 200 items in a scroll view, 400×300 points at scale 2, a keystroke into its field and the frame after it through the driver, best of five runs of 200): without a listener 381–437 µs before the change and 413–481 µs after (12 items), 3,356–3,960 µs and 3,370–3,956 µs (200 items), the same within the shared machine's noise; through `run_on`'s loop, 400 keystrokes 127.5–136.2 ms before and 131.3–143.7 ms after (best of seven, three runs each). Listening, each keystroke's update (the semantic tree, the snapshot, the diff) adds about 120 µs at 12 items (450 → 580 µs) and about 1.1 ms at 200 (3.4 → 4.5 ms).
- **The window** ([[MYLA-1585]]): an update also carries `origin`, the window's top-left corner on the screen in pixels (`Window.origin()`, [[MYLA-1590]]; `None` where the system doesn't say), and `active`, whether it has the keyboard's focus (the window's `Focus` events); `publish(title, origin, active)` sends an update when either changes, though the tree didn't.
- **Not yet**: characters' and lines' boxes for a text interface (gap 5: the snapshot has the selection in characters, not the geometry), bounds changes in the diff (a bridge reads the boxes from the snapshot), a headless run that waits for a bridge's requests as it waits for the automation server's.

### The AT-SPI2 bridge

Linux's bridge ([[MYLA-1585]], [[MYLA-1586]], D453; `ui/atspi.my`): AT-SPI2 spoken in Myla over [[Language/Standard-library/Dbus]], a bridge of the kind above that lib/ui starts by itself. What it serves was checked against libatspi 2.52 (the library Orca uses) and at-spi2-core's registry on a private bus ([[MYLA-1587]], `tests/burn/test_atspi.py`); what a screen reader *says* with it is unverified until someone with Orca checks ([[MYLA-1592]]).

```mermaid
sequenceDiagram
    participant C as client (Orca, libatspi)
    participant R as registry
    participant B as bridge (a task of the run's group)
    participant L as UI task (ui_loop)
    B->>R: Socket.Embed((unique name, /org/a11y/atspi/accessible/root))
    R-->>B: the desktop's reference
    C->>B: GetChildren, GetRole, Name, GetState, GetExtents, …
    Note over B: the first: port.listen(), a wait for the first snapshot
    B->>L: port.listen()
    L->>B: Update (whole)
    B-->>C: answered from the snapshot
    C->>B: Action.DoAction(0)
    B->>L: port.act(eid, .Press)
    B-->>C: true (at once)
    L->>B: Update { changes }
    B->>C: object:state-changed, children-changed, … (signals)
```

- **When it runs.** `ui_loop` starts it beside `Options.bridge`'s on x86-64 and aarch64 Linux unless `MYLA_UI_ACCESSIBILITY=off`; for a headless window only when `AT_SPI_BUS_ADDRESS` names a bus (a test's), so that no test run reaches a desktop's bus (`atspi_wanted`). Windows and wasm32 have bridges of their own. It finds the accessibility bus in `AT_SPI_BUS_ADDRESS`, else by `org.a11y.Bus.GetAddress` on the session bus; with neither (no desktop, no at-spi2-core) it ends without a word. X11's `AT_SPI_BUS` root property, libatspi's other place, isn't read.
- **Registering.** It connects (3 s at most), serves every element at once with one handler (`export_tree` under `/org/a11y/atspi/accessible`: the application `…/root`, the window `…/0`, each element `…/<eid>`), an empty `org.a11y.atspi.Cache.GetItems` (libatspi asks for it first; empty, it asks each element), calls the registry's `Socket.Embed` and keeps the desktop's reference as the root's parent, then asks the registry for its listeners (`GetRegisteredEvents`) and subscribes to `EventListenerRegistered`. The registry's own call (`Properties.Set` of the application's `Id`) isn't a client's.
- **Nothing before a client** (D456). Listening starts at a client's first call (any but the `Application` interface's) or when an event listener is registered (a screen reader already running, or starting later); that first call waits for the loop's first snapshot (3 s at most). Until then the bridge has built nothing and sent nothing: `test_atspi.WithoutAClient` watches the bus with `dbus-monitor` while a check box is pressed and text typed, and sees only `Hello`, `Embed`, `GetRegisteredEvents`, `AddMatch` from the program and the registry's `Set` to it.
- **Answers** come from the latest snapshot (`AtspiTree.answer` and `property`, pure functions the bridge's actor runs): no query waits for the UI task, and a call that arrives while the program calls the registry is answered all the same (std.dbus answers each call in a task of its own). **Actions** (`Action.DoAction`, `Component.GrabFocus` and `ScrollTo`, `Selection.SelectChild`, `Value.CurrentValue` set, `EditableText`) go to the loop as `port.act` and are answered `true` at once, as AT-SPI allows; what they change comes back as events.
- **Events** from each update's changes (`events_of`), as signals `(siiva{sv})` on the element's path, properties empty: `Added` → `object:children-changed:add` on the parent with the child's index and reference, `Removed` → `…:remove` (its index in the snapshot before); `Named` → `object:property-change:accessible-name`, `Described` → `accessible-description`, `Valued` → `accessible-value` (its text; an element with a range gives its number on `Ranged` instead); `States` → `object:state-changed:<name>` per the states table, both directions; `Focus(a, b)` → `state-changed:focused` 0 on `a`, 1 on `b`, and `focus:` on `b`; `Edited` → `object:text-changed:delete` then `:insert` (offset and length in characters, a secure field's as dots); `Caret` → `object:text-caret-moved` and, when there is or was a selection, `text-selection-changed`; `Said` → `object:announcement` (1 polite, 2 assertive; on the live element, or the window); `Title` → `accessible-name` on the window; `active` changed → `window:activate`/`window:deactivate` and `state-changed:active` on the window. The first update after listening starts gives `window:create`, `window:activate` and the focus's `state-changed:focused`.
- **A bus that misbehaves** (refuses, never answers, hangs up, sends what is no message; `test_atspi.HostileBus` with test_dbus's fake bus) ends the bridge with one line on stderr, `myla-ui-atspi: the accessibility bus ended: malformed message: the byte order 71`; the program runs on. The run's end cancels the bridge, which closes its connection without a word.

The mapping (numbers from `atspi-constants.h`, at-spi2-core 2.52; `role_number`, `state_bits`, `state_events`, `action_label`):

| lib/ui `Role` | AT-SPI role | Interfaces besides `Accessible`, `Component` |
| --- | --- | --- |
| the application (root) | `APPLICATION` (75), the program's file name | `Application` (`ToolkitName` "Myla"), no `Component` |
| the window (element 0) | `FRAME` (23), the window's title | |
| `Group` | `PANEL` (39) | |
| `Text` | `LABEL` (29); `HEADING` (83) with a level | `Text` (its label) |
| `Image` | `IMAGE` (27) | |
| `Shape` | left out (decoration) | |
| `Button` | `PUSH_BUTTON` (43) | `Action` |
| `Toggle` | `CHECK_BOX` (7) | `Action` ("toggle") |
| `TextField` | `ENTRY` (79); `PASSWORD_TEXT` (40) when secure | `Text`, `EditableText` |
| `TextArea` | `TEXT` (61) | `Text` |
| `Slider` | `SLIDER` (51) | `Value` (settable), `Action` |
| `Stepper` | `SPIN_BUTTON` (52) | `Value`, `Action` |
| `Picker` | `PANEL` (39) | `Action` |
| `Progress` | `PROGRESS_BAR` (42) | `Value` |
| `Link` | `LINK` (88) | `Action` |
| `ScrollView` | `SCROLL_PANE` (49) | |
| `List` | `LIST` (31); `TREE` (65) when its rows have levels | `Selection` |
| `Row` | `LIST_ITEM` (32); `TREE_ITEM` (91) with a level | `Action` ("select", "expand", "collapse") |
| `Menu`, `MenuItem` | `POPUP_MENU` (41), `MENU_ITEM` (35) | `Action` |
| `Dialog` | `DIALOG` (16) | |
| `Tooltip` | `TOOL_TIP` (64) | |
| `TabList`, `Tab` | `PAGE_TAB_LIST` (38), `PAGE_TAB` (37) | `Selection` (its tabs, which sit inside the tab bar's look); `Action` |
| `Separator` | `SEPARATOR` (50) | |

| lib/ui | AT-SPI state (`GetState`) | event name |
| --- | --- | --- |
| always | `VISIBLE`; `SHOWING` when its box is in the window | |
| not `disabled` | `ENABLED`, `SENSITIVE` | `enabled`, `sensitive` |
| `Focusable`, `focused`, `pressed` | `FOCUSABLE`, `FOCUSED`, `PRESSED` | `focusable`; `focused` from `Focus` |
| a toggle; `Checked`; `Mixed` | `CHECKABLE`; `CHECKED`; `INDETERMINATE` | `checked`; `indeterminate` |
| a row or a tab; `Selected` | `SELECTABLE`; `SELECTED` | `selected` |
| `Expandable`; `Expanded` | `EXPANDABLE`, `COLLAPSED` or `EXPANDED`; a menu's button `HAS_POPUP` | `expandable`; `expanded` and `collapsed` |
| `Editable`, `ReadOnly`, `MultiLine` (a field without: `SINGLE_LINE`) | `EDITABLE`, `READ_ONLY`, `MULTI_LINE` | `editable`, `read-only`, `multi-line` |
| `Modal`, `Busy` | `MODAL`, `BUSY` and `INDETERMINATE` | `modal`, `busy` |
| a text, a field, an editor | `SELECTABLE_TEXT` | |
| a slider | `HORIZONTAL` | |
| the window | `ACTIVE` while it has the keyboard's focus, `RESIZABLE` | `active`, `window:activate` |
| `Secure`, `Draggable`, `Dragging`, `Hovered` | none | none |

`AccessAction` as AT-SPI's actions: `Press` "click", `Toggle` "toggle", `Increment`/`Decrement`, `Expand`/`Collapse`, `ShowMenu` "showmenu", `Select`, in that order (a client's "activate" is the first); `Focus` is `Component.GrabFocus`, `ScrollIntoView` `Component.ScrollTo`, `SetValue` the `Value.CurrentValue` property, `SetText` `EditableText`. `GetAttributes` gives `toolkit` (Myla), `id`, `level`, `posinset`/`setsize` (a row's index and its list's count, rows not built included), `live`/`container-live`. `Description` is the hint, `AccessibleId` the `id`. Boxes (`GetExtents`) are the element's in pixels (points × scale), in the window, its parent or on the screen (the window's `origin` added; on Wayland, which has no screen coordinates, the window's). `GetAccessibleAtPoint` gives the last drawn element under the point.

**Text** ([[MYLA-1586]]): `Text` on fields (their value; a secure field's as dots), editors and texts (their label), offsets in characters: `CharacterCount`, `CaretOffset` (`Semantic.chars`), `GetText`, `GetStringAtOffset` by character, word (a run of letters and digits, or of the rest), sentence (to `.`, `!`, `?` or a line's end), line and paragraph (both the text's own lines, its `\n`s), the older `GetTextAt/Before/AfterOffset` by their boundaries, `GetCharacterAtOffset`, `GetNSelections`/`GetSelection` (the field's or editor's selection). `EditableText` on what offers `SetText`: `SetTextContents`, `InsertText` and `DeleteText`/`CutText` (each the whole new text set), `CopyText` (nothing: the bridge has no clipboard), `PasteText` (false). What the snapshot doesn't give: characters' boxes (`GetCharacterExtents` and `GetRangeExtents` answer the element's box), the lines a text wraps into on the screen, text attributes (none), `GetOffsetAtPoint` (-1), setting the caret or the selection (`SetCaretOffset`, `SetSelection`, `AddSelection`: false), rich text's links (`Hypertext`).

**What a client sees**: the to-do list (`examples/ui_todo.my`), walked by libatspi (`Atspi.get_desktop(0)`; roles, names and states as libatspi gives them):

```text
application 'ui_todo'
  frame 'To do' [active, enabled, resizable, sensitive, showing, visible]
    panel '' [enabled, sensitive, showing, visible]
      label 'To do' [enabled, selectable-text, sensitive, showing, visible]
      panel '' [enabled, sensitive, showing, visible]
        entry 'New item' [editable, enabled, focusable, selectable-text, sensitive, showing, single-line, visible]
        push button 'Add' [showing, visible]
      separator '' [enabled, sensitive, showing, visible]
      panel '' [enabled, sensitive, showing, visible]
        panel '' [enabled, focusable, sensitive, showing, visible]
          panel '' [enabled, sensitive, showing, visible]
            check box 'Buy pears' [checkable, checked, enabled, focusable, sensitive, showing, visible]
            push button 'Remove' [enabled, focusable, sensitive, showing, visible]
      panel '' [enabled, sensitive, showing, visible]
        panel '' [enabled, focusable, sensitive, showing, visible]
          panel '' [enabled, sensitive, showing, visible]
            check box 'Write the UI guide' [checkable, enabled, focusable, sensitive, showing, visible]
            push button 'Remove' [enabled, focusable, sensitive, showing, visible]
      panel '' [enabled, sensitive, showing, visible]
        label '1 left' [enabled, selectable-text, sensitive, showing, visible]
        panel '' [enabled, sensitive, visible]
        push button 'Clear done' [enabled, focusable, sensitive, showing, visible]
```

("Add" is disabled while the field is empty; the unnamed panels that are focusable are the rows' drag sources, which have no name of their own ([[MYLA-1670]]), the others the stacks, [[MYLA-1671]].)

**Cost** (native, x86-64, 2026-12-10 at `7db6fa49` plus this change; the to-do list served headless through the automation server, a start up to its first settled frame and 200 keystrokes into its field each answered after its frame, five runs each): before the change 6.2–7.2 ms to start and 837–865 µs a keystroke; after it, without a bus 5.2–7.0 ms and 871–1,036 µs, with the bus and the registry but no client 5.7–9.2 ms and 905–957 µs (the same within the shared machine's noise: nothing is built), with libatspi listening for events 6.5–7.8 ms and 964–1,032 µs (the snapshot, the diff and the signals). The to-do list's binary grows from 2,267,376 to 2,615,376 bytes (+348 KB: std.dbus and the bridge, in every lib/ui program for Linux).

**Not yet**: what a screen reader says (unverified: the names of actions Orca expects, whether it wants properties in the events' dictionary, whether it needs key events through the registry's `DeviceEventController`, which GTK 3 forwarded), characters' boxes and wrapped lines ([[MYLA-1672]]), the caret and the selection set by a client ([[MYLA-1673]]), `Hypertext` for rich text's links, `Table` for grids, relations (`GetRelationSet` is empty), X11's `AT_SPI_BUS` property, `org.a11y.Status`'s `IsEnabled` (the bridge connects regardless, as GTK does).

What stays open of the twelve gaps the proposal lists is on [[Project/Proposals/Accessibility#what-the-semantic-tree-is-missing]].

### Windows: UI Automation

On Windows the bridge implements UI Automation's provider interfaces, COM objects whose methods the runtime hands to the bridge's task ([[MYLA-1591]]; `ui/uia.my` over `std.window.com`). Which interface and why, how a call is answered, the mapping, the events and what is verified where: [[Architecture/UI/Windows-accessibility]].

### The browser's mirror

In a page a window is a `<canvas>` ([[Language/Standard-library/Window#on-each-system]]), which has no accessibility tree. The page's host keeps a **mirror** over it ([[MYLA-1588]], [[MYLA-1589]], D455; `ui/mirror.my`, `tools/wasm/mirror.mjs`): one invisible element per element of the snapshot, with its ARIA role, name, description, states, value and range, heading level and place in its set, absolutely positioned in the element's box over the canvas, the canvas `aria-hidden`. The browser bridges the mirror to the system's interface (UIA, AT-SPI, NSAccessibility), so one bridge serves every screen reader.

```mermaid
flowchart LR
    L["UI task<br/>snapshot + diff"] -->|"Update (port)"| B["ui/mirror.my<br/>a bridge task"]
    B -->|"JSON by element number<br/>myla_window.access"| H["mirror.mjs<br/>elements over the canvas"]
    H -->|"actions as text<br/>(press, toggle, focus, set-text)"| B
    B -->|"port.act(eid, a, text)"| L
    H -->|"keys, text typed<br/>(KEY, TEXT records)"| L
```

- **Started by lib/ui.** `ui_loop` adds the mirror's bridge to the program's (`with_mirror`) when its window is a page's whose host keeps a mirror (std.window.mirror's `mirror()`: the host answers the `access` import; a fake canvas under Node doesn't unless asked, `MYLA_CANVAS_MIRROR`), listening from the first frame (D456). `MYLA_UI_ACCESSIBILITY=off` starts none; `runWindowProgram(…, {mirror: false})` (`window.html?…&mirror=0`) keeps the page without one, as before it.
- **What goes to the page** (`encode`): JSON by element number, a whole tree first, then what changed: the elements that came (`add`) and went (`gone`, from the diff's `Added` and `Removed`), the changed members of the others (`set`: name, value, description, box, states, actions, level, place in the list, range, the selection in characters; compared here, as the page needs every box, which the diff leaves to the snapshot), every element's number in order after elements came or went, the focus, the size, the title, and what was said. Each element is `{"e", "p", "r", "n", "v", "d", "b", "s", "a", "l", "i", "c", "g", "k", "id"}` (number, parent, role, name, value, description, box in points, states and actions as `state_bit`'s and `action_bit`'s bits, level, index, count, range, selection, id), empty members left out. The page updates in the same animation frame as the picture.
- **The elements.** `opacity: 0` on the mirror's root (which keeps it in the tree, where `display: none` and `visibility: hidden` wouldn't), `pointer-events: none` (the canvas keeps the pointer: a click lands on the canvas as before), `overflow: clip` (not a scroll container a focused element could scroll). Roles: a button `button`, anything else that can be pressed (a tappable text, a stepper's minus) `button`, a picker's segments `radio` in a `radiogroup` (`aria-checked` from the picker's value), a toggle `checkbox` (`aria-checked`), a slider `slider`, a stepper `spinbutton` and a progress bar `progressbar` (`aria-valuemin`, `-max`, `-now`, `-valuetext`; an indeterminate one `aria-busy`), a heading `heading` (`aria-level`), a list `list` of `listitem`s, `listbox` of `option`s when its rows can be selected, `tree` of `treeitem`s when they have levels (`aria-posinset`, `aria-setsize`, `aria-selected`, `aria-expanded`), a menu, a dialog (`aria-modal`), a tab list, a separator, an image `img`; a text is its text, a group with a name `group`, without one a plain element; a shape no one presses `aria-hidden`. Descriptions are `aria-description`, disabled `aria-disabled`. The root is a `region` named by the window's title; the document's `lang` is left alone.
- **Fields are inputs** ([[MYLA-1589]]): a text field an `<input>` (`type=password` when secure: its value the field's dots), an editor a `<textarea>`, kept to the program's text and selection (in characters on lib/ui's side, UTF-16 units on the page's). **The program owns the text and the caret**; the element is a view of them, set again at each update that changes them, never while an input method composes. What is typed in the element goes to the program as the keyboard's text did before (KEY and TEXT records: dead keys and dictation that types; what an input method composes as COMPOSE records: [[Architecture/UI/Input-methods#the-browser]]); an insertion without a key (dictation, a screen reader's typing) goes as text typed where the program's caret is; any other change (a replacement, a deletion not made by a key) as the field's whole new text (`set-text`). A caret moved by the screen reader itself, and an editor's replacements, don't come back yet ([[MYLA-1685]]).
- **Focus.** While the window has the keyboard, the DOM's focus is on the element of lib/ui's focus (the root when it has none): a screen reader follows it. Keys are taken from the mirror (the hidden `<textarea>` a page without a mirror takes them from isn't made), so whichever element has the DOM's focus the program gets every key as before; on an element that isn't a field a key's character is the text the textarea would have taken. The window's focus (`Event.Focus`) is the mirror's as a whole: focus moving inside it is lib/ui's focus moving. A screen reader moving focus to an element (`focus()` without the program asking) sends a `focus` action.
- **Actions.** A click on a mirror element (the pointer can't make one, so it is assistive technology's "activate": Chromium turns a screen reader's default action into a click on the element, from knowledge, unverified with a screen reader) sends the element's first action of toggle, press, select, expand, collapse, focus, by element number (`<eid> <action> <bytes>:<text>\n`, `parse_actions`) through the `access` import's queue (its own descriptor, which the bridge's task waits on), and the bridge hands it to the loop (`port.act`): never a synthesized pointer event.
- **Announcements**: two live regions (polite, assertive), a line added for each `Said` (two in one update, and the same text twice, are each said), taken away after five seconds.
- **Cost.** Measured in Chromium 157 (2026-12-10, `s9/B2`, the to-do list, 30 Tab presses each waited for until its frame): the main thread busy 182.6 ms with the mirror and 173.9 ms without (about 0.3 ms a frame), of which the page's applying 9.5 ms (0.32 ms an update); the first frame 130–142 ms with it and 120–129 ms without (three loads each). Natively the encoding of an update takes 10 µs at 12 toggles and 116 µs at 200 in a scroll view (212 and 5,797 bytes: a Tab that scrolls moves every box), on top of the snapshot's own cost (above). The demos' wasm modules grow by 47 KB (1.3 %); a native program by 28 KB (the bridge is compiled in, never started).
- **Tested** by `tests/burn/test_window_mirror.py` in headless Chromium through Playwright: Chromium's accessibility tree of the mirror against the automation protocol's tree for the three demos and a page of every kind of element, at device scale factors 1 and 2 (roles, names, states, numbers, boxes within a pixel, the canvas out of the tree, no element under the pointer), presses, toggles and focus through the mirror, keys and text, a live region. What a screen reader says is [[MYLA-1592]]'s check; Firefox and Safari [[MYLA-1686]].

## Controls

| Control | Value | Keys | Role and value in the tree |
| --- | --- | --- | --- |
| `button(label, action)` | an action | Enter, Space | `Button` |
| `toggle(label, b: Binding<bool>)`, `checkbox(label, b)` | on or off | Enter, Space | `Toggle`, state `checked` when on |
| `text_field(placeholder, b: Binding<str>)`, `secure_field(placeholder, b)` | text | editing ([[#the-text-field]]) | `TextField`, the text (a dot a cluster when secure) |
| `slider(b: Binding<float>, min:, max:)` | a number | arrows (a twentieth), Home, End | `Slider`, the number; its range |
| `stepper(label, b: Binding<int>, min:, max:, step:)` | a whole number | arrows, Home, End; its minus and plus | `Stepper`, the number; its range |
| `picker(label, b: Binding<T>, choices: [T]) { (c) => title }` | one of `choices` (`T: Eq`), as segments | arrows, Home, End; a segment | `Picker`, the chosen title |
| `progress(x, label:)`, `progress_indeterminate(label:)` | 0 to 1, or not known (animated) | none | `Progress`, `65%` and its range, or state `busy` |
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
| `stepper_style(f)` | `StepperState { label, value, text, can_decrement, can_increment, decrement, increment, hovered, focused, enabled }` | `standard_stepper` |
| `picker_style(f)` | `PickerState { label, options, selected, choose, hovered, focused, enabled }` | `segmented_picker` |
| `progress_style(f)` | `ProgressState { label, fraction, phase }` | `bar_progress` |
| `link_style(f)` | `LinkState { label, pressed, hovered, focused, enabled }` | `underlined_link` |
| `disclosure_style(f)` ([[MYLA-1490]]) | `DisclosureState { label, open, pressed, hovered, focused, enabled }` | `standard_disclosure` |
| `menu_item_style(f)`, `palette_row_style(f)` ([[MYLA-1341]]) | `MenuItemState { label, shortcut, checked, checks, submenu, highlighted, enabled }` | `standard_menu_item` |
| `panel_style(f)` | `PanelState { content, kind }`, what a popover, a dialog, a sheet, an alert, the palette and a menu are framed in | `standard_panel` |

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
- **Words** ([[lib/ui/words.my]], [[MYLA-1453]]) are std.unicode's (UAX #29: `don't`, `3.14`, `l'été`, a letter with its marks) in a field, an editor, rich text and AT-SPI alike, for ctrl with an arrow or Backspace, a double click and the drag after it. Two rules are lib/ui's own (D1009, proposed): `.` and `:` between letters part words (CLDR's root does so for the colon), so that `self.held` in an editor is two; and in scripts without spaces (Chinese, Japanese, Thai), where the standard has a boundary after each character, neighbours of one script are one word, hiragana, katakana and ideographs apart, as Firefox does without a dictionary. A double click between words takes the run of spaces or of signs.
- **The keys**: the arrows move the caret by a cluster, with ctrl by a word (over the separators, then the word), with shift selecting; an arrow without shift collapses a selection to its side; Home goes to the start, End to the end, and so do Up and Down when no shortcut takes them; ctrl+a selects all. Backspace and Delete remove the selection, else a cluster, with ctrl a word. Typed text replaces the selection; control characters (a tab, a line break) aren't typed, a field holding one line.
- **The caret** is a point wide, in the accent colour, shown only while the field has the focus and nothing is selected; it blinks on the frame clock, 530 ms shown and 530 ms hidden from the last edit or move (`BLINK_NS`), so a test controls it with `advance(ms)`. A blink repaints only the caret's damage.
- **Scrolling**: a text wider than the field scrolls sideways to keep the caret in view, and back when the text gets shorter, so no room is left empty at its end.
- **The program's value**: an edit fires the binding's action with the new text; the value the program gives back replaces the text only when it differs from both its last value and the text typed (a program that rejects or rewrites input), so the caret stays where it was while the model echoes what was typed.
- **The placeholder** shows while the text is empty, also with the focus. **A secure field** draws a dot a cluster (no font needed), its value in the tree is the dots, and ctrl with an arrow goes to its ends: it doesn't tell its words apart.

Double and triple clicks ([[#events]]), the clipboard ([[#the-clipboard]]) and the I-beam ([[#the-pointers-shape]]) came with step 1 of the GUI plan. What an input method composes stands in the text, underlined, until it is typed: [[Architecture/UI/Input-methods]]. Enter is the nearest `.on_submit`'s around the field ([[MYLA-1220]]): asked before the shortcuts and an alert's default button (`submit_around`), a wrapper of the kind `Ctl.Hook`, as `.on_focus_change` and `.on_window_close` are; the layout notes each hook by its element (`OverlayWorld.hooks`), and the semantic tree passes over it. `.on_focus_change(f)` is told by comparing the hooks around the focus with those it was last said to be in (`focus_news`), after each event and once a frame has shown a move of the program's; another window in front moves nothing. Not yet: X11's `PRIMARY` selection and a middle click's paste ([[MYLA-1456]]). Many lines are the text editor's ([[#the-text-editor]]).

## The text editor

`text_editor(b, placeholder:)` edits many lines of a binding's text ([[MYLA-1302]], the proposed D370). It has the text field's keys and pointer, and Up and Down (keeping the column the caret wants across short lines), PgUp and PgDn (a page of rows less one, the view moving with the caret), ctrl+Home and ctrl+End, Home and End on the row a line wraps to; Enter keeps the indentation of the line it breaks; Tab inserts spaces to the next stop of four, or indents the lines a selection spans (shift+Tab outdents), and Escape then Tab lets the focus go on, as editors do (a read-only editor's Tab, and ctrl+Tab, always do). `.wraps(false)` scrolls sideways instead of wrapping, `.line_numbers()` adds a gutter, `.monospaced()` lays the window's font on a grid (the face as it is when it is monospaced, as the carried font is, with its ligatures), `.read_only()` keeps it selectable, `.text_editor_style(f)` gives it a look (D357: `framed_editor`, `plain_editor`).

**The model.** The text is a list of lines and a caret and an anchor, each a line and a byte offset at a cluster's start (`Pos`), kept by element in `ScrollWorld.text` (`AreaState`), beside the scroll views' offsets, so the matcher, the layout and the events reach it the way they reach a scroll view's. An edit replaces the text between two places with a string (`replace`): the lines touched are spliced (one list copied, the strings shared), the edit goes to the history, and the binding's action is fired with the lines joined. A piece table or a rope wasn't needed: typing in the middle of 5,000 lines costs about what 50 cost (below), and what grows with the text is the join the binding needs and the list's copy, both a memory copy.

**Only what shows is laid out.** The matcher builds an element for each line the viewport shows and three more each way (and one for the caret); the layout lays each line out with std.font when it is built, kept by its text and the wrap width (600 at most), and places it from row counts: a line's rows once it has been laid out, else estimated from its bytes and what the lines measured so far take a byte (wrapped), or one (not). The rows before each line are summed once after a change (`tops`), and a row's line found by halving. When the lines built don't cover what shows (a first frame, a jump, the caret brought into view, a resize), the layout asks for a second pass, as a list's does. A line is a node of its own, hidden from the tree but drawn: its gutter and number, the caret line's tint, its part of the selection (and the line break's, a cell's width), its glyphs (`Op.Glyphs`, the layout drawn as laid out, so the caret, clicks and the selection agree with the glyphs); the caret is a node too, so a blink damages a caret, a keystroke one line.

**Scrolling** is a scroll view's: the part that scrolls is a node with a `Scroller` handler and a `ScrollState`, so the wheel, the bars, the thumb and the pixels moved on a notch are the scroll views' ([[#scrolling]]); the editor's own events run before the scroll views' (`Interaction.area_event`), so its arrows move the caret rather than the view. The caret is brought into view after each move, sideways a quarter of the view at a time so that typing at the edge doesn't move (and repaint) the view at every keystroke. A drag past an edge scrolls toward the pointer. The default style keeps the text 5 points inside its border: the scroll damage counts a border whose band reaches the viewport as drawn over all of it, and the text would be repainted whole at each notch ([[MYLA-1332]]).

**With overlays and shortcuts** ([[MYLA-1303]]): the overlay layer sees an event first, then the editor, then the scroll views. A window's shortcut fires unless the focused editor takes the key itself (`area_takes`: every key without ctrl, alt or the logo key but the function keys and Escape, and ctrl with a, c, x, v, z, y, the arrows, Home, End, Backspace and Delete), so ctrl+s saves while typing and an `enter` shortcut doesn't steal a new line. Inside a layer the layer wins what it owns: Escape closes the dialog or popover (from the editor too: a user expects Escape to dismiss what is on top, and the editor's own Escape, which arms Tab to leave, is only needed where Tab would otherwise indent), and in a modal layer Tab moves the focus within it (it doesn't indent, as a text box in a dialog does on the web); Enter goes to a focused editor (a new line), not to the dialog's default button. A secondary click opens a context menu without moving the caret or firing a link.

**The program's value** is the whole text, a `str`. An edit sends the lines joined; the value that comes back is compared first with the one sent (`reconcile`): the same string when the model stores it, which natively is one cell, equal at once without reading it (std.rt's `str_eq` compares addresses first); then with the program's last value; only a value that is neither replaces the text (a program that loads a file, or rewrites what was typed), the caret kept where it can be and the history dropped. So an echo costs nothing per frame, and a keystroke one join.

**Undo** keeps edits (where, what went, what came, the selection before), at most 500 and 4 MB of text, the oldest dropped. Typing joins the last edit while it continues it within a second on the frame clock and doesn't start a word (a space after a letter starts a group); Backspace and Delete join theirs the same way; anything else, and a redone edit, is an edit of its own.

**The semantic tree**: `text_editor` (the chrome), then the part that scrolls, `textarea` (role `TextArea`, its label the placeholder, its value the text's first 1,000 bytes cut at a cluster, then `…`; focused), then its `caret` (label `line:column`, from 1, the column in clusters). The lines are hidden from it.

**Measured** natively, typing in the middle line of a text of prose lines (52 bytes) in a window of 700 by 500 points at scale 2 with line numbers (`tests/ui/textarea_bench.my`; medians of 100 keystrokes, the spread of four runs on a shared machine, 2026-12-03, `392db0f4`):

| Text | The event and the model's update | The frame (body, matching, layout, the damage painted) | Of which joining the lines |
| --- | --- | --- | --- |
| 50 lines, 2 kB | 0.03–0.05 ms | 1.45–1.69 ms | 0.001 ms |
| 5,000 lines, 254 kB | 0.24–0.30 ms | 1.49–2.60 ms | 0.06–0.08 ms |
| 20,000 lines, 1 MB | 0.92–1.15 ms | 1.78–2.98 ms | 0.33–0.49 ms |

A keystroke's frame repaints one line (1346 by 45 pixels); a wheel's notch over the editor moves the pixels and paints the strip: 5.8–10.3 ms in that 1400 by 1000 pixel window. Before the measurement, the layout split the whole text again every frame (an `unwrap_or` whose argument is evaluated first: 4.1 ms a frame at 1 MB), and a notch repainted the whole window (31 ms, the border above).

Pasting 1 MB (15,800 lines) into an editor of 700 by 500 points at scale 2, natively (`tests/ui/paste_bench.my`, three runs, 2026-12-06): the event (the clipboard read from the headless window, the lines spliced, the binding's action) 15–19 ms, the frame after it 78–92 ms (the caret brought to the end, the view painted whole), a keystroke after it 2.1–2.9 ms and its frame 6.4–9.9 ms; the paste is one step of the history. Not yet: the bitmap font wrapping (without a font the lines don't wrap), a width for a line not laid out (without wrapping, the content's width is the widest line seen).

## Scrolling

`scroll_view(axes: .Vertical, bars: true, spacing: 8) { … }` stacks its children (a `vstack`, an `hstack` for `.Horizontal`) and shows a window onto them ([[MYLA-1187]]). The content is offered the view's width and as much height as it wants (both, for `.Both`), so it takes its ideal size along the axes that scroll; it is clipped to the view.

```myla
import ui
from std.window import modifiers
from ui import by, Model, Context, Job, View, text, button, scroll_view

enum Msg { Top }

struct Notes {
    lines: int,
}

impl Model<Msg, ()> for Notes {
    fun update(var self, msg: Msg, cx: Context<Msg, ()>) -> [Job] {
        return []
    }

    fun body(self, cx: Context<Msg, ()>) -> View {
        return scroll_view(spacing: 0) {
            for i in 0..self.lines {
                text(f"Line {i}").frame(height: 30)
            }
            button("Last", cx.send(.Top)).frame(height: 30).id("last")
        }
        .id("notes")
        .frame(width: 200, height: 120)
    }
}

#main
async fun main() {
    var app = ui.test(Notes { lines: 20 }, ()).size(200, 120)
    // a wheel's notch is 40 points; the offset is the view's value
    await app.scroll(by.id("notes"), 0.0, 1.0)
    print(app.find(by.id("notes")).value)
    // the view takes focus first (its keys scroll it); the next Tab
    // focuses the button below the fold, and the view brings it in
    await app.key(.Tab)
    await app.key(.Tab)
    print(app.find(by.id("notes")).value)
    // back to the view: Home scrolls to the top
    await app.key(.Tab, modifiers(true, false, false, false))
    await app.key(.Home)
    print(app.find(by.id("notes")).value)
}
// output:
// 0,40
// 0,510
// 0,0
```

- **The offset** is kept by element (D359, proposed): `ScrollWorld`, beside the interaction state, holds a `ScrollState` per scroll view's `eid` (the offset, the content's and the view's size, the pointer's place and a drag). The events move it; the matcher and the layout borrow it each rebuild and give it back. Offsets are clamped to `0 … content - view` and rounded to the device's pixels, so content never lands between pixels.
- **Input.** The wheel (`Scroll` events, 40 points a notch, each axis on its own) scrolls the innermost view under the pointer that can still move that way: a nested view takes the wheel until it reaches its end, then its parent does. A focused view takes the arrows (40 points), PgUp/PgDn and Space/shift+Space (a view's height less 40), Home and End. A scroll bar's thumb can be dragged; a press on its track jumps a page towards the pointer.
- **Bars** are drawn over the content while the pointer is over the view, its thumb is held or it has the focus: a thumb 6 points wide, 2 from the view's edge, as long as the part shown is of the content (at least 24 points), placed by the offset. A press on the track's zone (the bar's line and a few points around it) is the bar's; `bars: false` leaves the bars and their zones out, so the edge is the content's.
- **Into view.** `.scroll_to(id)` on a scroll view brings the descendant with that `.id` into view when the id changes (the program sets it from its model); a descendant that takes focus (Tab, a click) is brought into view the same way, as little as needed.
- **Keys from inside** ([[MYLA-1228]]). A key the focused control has no use for (`keeps_key`: not one it takes itself, no chord) moves the innermost scroll view around it that can still move that way.
- **Sideways.** A view that scrolls only sideways answers its content's height, within what it is offered ([[MYLA-1372]]); one that scrolls down takes the width it is offered, so that its bar stands at the edge of the room.
- **The semantic tree**: a `ScrollView` node whose value is the offset in points, `"x,y"`; tests read it.

**Moving pixels.** When the only change in a frame is that a scroll view's offset moved by whole device pixels, and what is beneath it is a plain fill, the frame doesn't repaint the view: `scroll_damage` gives a `Blit` (`Canvas.scroll` of the view's pixels, [[MYLA-982]]) and damages only the strip that comes in, the nodes inside whose operations changed after the move (a row that just got built, the bar), and what is drawn over the view. A scroll view whose bars alone appeared or went damages only the bars' column. Anything else (a scale that isn't whole, a background that isn't a plain fill, a move larger than the view) is painted as before. "Plain" is judged with the clips open at each operation: nothing inside a clip apart from the view draws on it, and a fill covers it only inside clips that cover it too (before [[MYLA-1326]] a clip anywhere earlier, the list of the column beside, made every list after it be painted whole). `tests/ui/scroll_pictures_test.my` checks, natively at scales 1 and 2 and at steps of 1, ½, 3, -2, 100 and -¼ notches, that the moved picture is the one a full repaint gives and that only the strip and the bar's column were painted.

## Lists and grids

`list(items, key, row)` is a scroll view of rows that builds only the rows it shows (D360, proposed). It keeps the items and two closures, `key_at(i)` and `row_at(i)`, not views: the matcher asks the list's scroll state where the view is and builds the rows from the first shown to the last, plus two each way (`rows_shown`), each a row view keyed by `f"{key(item)}"`. A row keeps its element (focus, hover, a toggle's state) by key while it is built, wherever it moves; a row scrolled out of the margin is gone, and comes back as a new element. The layout places row `i` at `i * height - offset` and reports the content as `count * height`, so the scroll bar is the whole list's. When a scroll moves further than the rows built, the layout asks for a second pass and the matcher builds the rows now shown (at most two passes a frame).

```myla
import ui
from ui import by, Model, Context, Job, View, Role, text, list

struct Inbox {
    count: int,
    selected: str,
}

impl Model<str, ()> for Inbox {
    fun update(var self, msg: str, cx: Context<str, ()>) -> [Job] {
        self.selected = msg
        return []
    }

    fun body(self, cx: Context<str, ()>) -> View {
        var ids: [int] = []
        for i in 0..self.count {
            ids.push(i)
        }
        return list(ids, (i) => i) { (i) => text(f"Message {i}").padding(h: 8, v: 0) }
            .row_height(30)
            .separators()
            .selection(cx.bind(self.selected, (s) => s))
            .id("inbox")
            .frame(width: 200, height: 150)
    }
}

#main
async fun main() {
    // 100,000 items, 150 points of 30-point rows: five shown, two more each way
    var app = ui.test(Inbox { count: 100000, selected: "" }, ()).size(200, 150)
    print(app.count(by.role(Role.Row)))
    await app.press(by.text("Message 2"))
    await app.key(.End)
    print(app.model().selected)
    print(app.find(by.id("inbox")).value)
    print(app.count(by.role(Role.Row)))
}
// output:
// 7
// 99999
// 0,2999850
// 7
```

- `.row_height(h)`: rows have one height; without one it is a body line and 15 points (a tree's a body line and 11), so rows grow with the face's lines: 32 points with the test font, 34 with the carried one ([[#sizes-that-hold-text]]). `.row_height(estimated: h)`: rows of their own heights (below). Sections with headers: [[#sections]].
- `.separators()` draws a line of one device pixel under each row but the last, from 8 points in.
- **Selection** is by key text, through a binding: `.selection(Binding<str>)` for one row, `.selections(Binding<[str]>)` for several. A press selects a row (shift: the range from the last row picked; control or command: one more or one less). A focused list takes Up, Down, PgUp, PgDn, Home and End to move the selection (shift extends it), and keeps the selected row in view, also when the program changes the selection. A selected row is drawn with the accent's tint and reads `selected` in the semantic tree.
- **Letters typed** ([[MYLA-1356]]) on a focused list or tree with a selection pick the next row whose name starts with those typed within a second (`type_ahead_in` of `ui/menu.my`, the menus' search). A row's name (`row_name`) is its `.accessibility_label`, else its first text; it is made from the row's view as the search comes by, so a search that finds nothing builds every row's view: 95 ms at 100,000 rows of three views. A space belongs to the name while one is typed, else it is the page's or the tree's.
- **The semantic tree**: a `List` node (its value the offset, like a scroll view's) with a `Row` node per row built.

### Sections

`sections(groups, id, items, key, header, row)` ([[MYLA-1444]], D1049 proposed) is a list whose rows are, flat, each group's header and its items; `ListSpec.heads` holds the headers' row numbers, in order. Everything about places counts all rows (`row_top`, `row_under`, the heights by index), so both ways of placing work as they do without sections, and the rest asks `heads` by halving: `section_of`, `is_head`, `landing` (where a key goes that aims at a header), `header_over` (the header that must stay in sight above a row brought into view), `place_in` (a place between rows as a section and an index there).

- A header's key is `section:` and its id. Its node is a `Group` tagged `header` whose first text is a heading of level 2 (`headed`), which AT-SPI and UI Automation map as they do any heading; its handler is a `Row` marked `head`, which a press, a selection and `Select` pass over and Tab's search for the next control (`seeks_row`) needs. "Row n of m" counts items.
- **The header at the top** ([[MYLA-1445]], D1050 proposed: on unless `.sticky_headers(false)`). The matcher takes the last header at or above the row at the offset (`ListSpec.pinned`) and builds it first when its own row is above those built (`lead`). `place_list_rows` puts it at the top, or as much higher as the next header needs (`pinned_y`), and **cuts the rows off at its lower edge** instead of drawing it over them: a clip around each row it would cover. So the header needs no opaque background (what is behind the list shows behind it), a press on it can't reach a row, and the tree's order stays the reading order. The blit works unchanged: the header didn't move with the pixels and the clips did change, so both are painted again (`tests/ui/sections_pictures_test.my` against a full repaint at three scales). A layout that moves the offset to another section asks for a second pass, as one that shows rows not built does.
- **Dragging.** Over a header (the one at the top too) a row goes after it; a section's end is the gap before the next header. `DropInfo.section` and `.index` say the place; `.reorderable`'s index counts items only.

### Rows of their own heights

`list(items, key) { row }.row_height(estimated: 48)` ([[MYLA-1226]], D385 proposed): each row as high as its view is at the list's width, rounded up to a whole point, measured when it is built; 48 points is the guess until rows are measured, then the rows not measured are the mean of those measured. Opt-in: `.row_height(h)` and no call keep one height and the code path they had (`list_bench.my` before and after: the same), because measuring by default would shrink every list without a `row_height` to its text.

- **Where the heights live.** By the list's element, as its offset does (D359): `ScrollWorld.heights[eid]`, a `RowHeights` (`ui/heights.my`): the width and `Env.fp` they hold for, the heights by key (so they follow the items) and by index, the keys of the rows built last, the row still to bring into view, and the corrections the anchor made. The matcher reads it to choose the rows to build (`measured_shown`), the layout measures the rows built (`Engine.size_of`, which the memo keeps by the row's fingerprint) and writes it (`place_measured`), the events read it (`row_top`, `row_span`, `row_under`, `insertion_at`). The layout takes it out of the world while it changes it, so that it has one owner: shared, the first measurement would copy 100,000 heights.
- **The memo's rule** holds: the list's own size is the proposal, or `count × estimate` for an ideal one, a function of its spec (count, guess and mode are in its fingerprint); the heights only place rows, and placing runs every frame. A row's height may depend on its item, the list's width and the environment; a new width or `Env.fp` (a resize, the scale, the font, the theme) forgets them all, and they are measured again as rows are built, under the anchor.
- **The index** (`RowIndex`): two Fenwick trees over the rows by index, the heights measured and how many. A row's top is `i·E + S(i) − E·C(i)` (E the estimate), the row at an offset a binary lifting over the trees' blocks, a measurement two point updates: O(log n) each, and the estimate changes without touching the trees. Built in one pass (O(n)) when the list first shows or its items change. Tested against naive sums under random updates.
- **The anchor.** Each layout takes the row at the offset (under the heights the events saw) and how far the viewport's top is into it, measures the rows built, and sets the offset to that row's new top plus as far: corrections above it don't move what is shown. A list at its end stays at its end, so a jump there lands there. Each correction is added to `RowHeights.shift`, and the node's `ScrollInfo.y` is the offset less it: the blit moves what moved, not the correction (`measured_list_pictures_test.my` compares a scroll down, a jump and a scroll up through rows not measured with a full repaint at scales 1 and 2).
- **Items that come and go.** The keys of the rows built are compared with the last layout's at the same indices: a difference, or another count without rows in common, means that rows moved. First the anchor's key is looked for where as many rows more above it would put it, then up to 64 rows around (`moved_by`); found there, with the rows beside it moved as far, the heights move by index as many rows (`RowIndex.moved`), and one above the change is another row's until it is built ([[MYLA-1446]]: an insert at the top of 100,000 rows 1.6 to 1.9 ms where it was 7 to 8). The matcher does the same to build the rows shown where they are now, so that their elements stay however many came in. Otherwise the heights are found again by key (a pass of `key_at` over the items) and the anchor by its key. Either way an insert above keeps the same item at the top (a list of one height keeps its offset in points, as before). Another count with the rows built unchanged keeps the heights by index (the change is below). A reorder elsewhere leaves heights at the wrong rows until they are built, where they are corrected under the anchor.
- **The scroll bar** shows `n·E + S − E·C`: measured heights and the estimate for the rest; the thumb drifts as rows are measured (below).
- **Keys.** PgDn goes to the row a viewport's height below the current row's top, PgUp to the row a viewport above its bottom (at least a row each); the row picked is brought into view with the heights known and again once it has been built and measured (`RowHeights.reveal`), as is a selection the program sets and `.scroll_to(key)`'s row.
- **Drag-reorder.** The gap is the dragged view's height, the index the nearest boundary between rows, the keyboard's picture at the row's top. **A tree** is a list: `tree(…).row_height(estimated: h)` measures its rows, and a node opening above the view keeps what is shown.

Measured natively (`tests/ui/measured_list_bench.my`, 100,000 rows of one to five lines of wrapped text, 400 by 300 points at scale 2, the test font; three runs on a shared machine, 2026-12-06, lane M's tip), against the same list with one height:

| What | One height | Measured |
| --- | --- | --- |
| The first frame | 5.2–9.5 ms | 4.5–7.9 ms |
| A wheel's notch (median) | 0.5–0.8 ms | 0.6–0.9 ms |
| A jump to the end | 1.7–3.8 ms | 2.1–4.7 ms |
| An item inserted at the top | 1.2–2.3 ms | 5.3–11.9 ms (the heights found again by key) |
| Elements alive at most | 19 | 21 |

The content's height moved 0.79 % from the first frame to after 150 notches and the jump (at most 4.7 % in a frame, at the start, while the mean is made of a screenful); the last row ends at the viewport's bottom after the jump. `list_bench.my` (one height) before and after: first frame 3.3–4.9 ms both, a notch 0.33–0.46 ms both.

`grid(columns: 2, spacing: 8) { … }` lays its children out in rows of `columns` cells of equal width (the width less the spacing, shared), each row as high as its tallest cell, the last row filled with empty cells. It is built of stacks and is not virtual. `grid_list(items, key, columns) { cell }` is ([[MYLA-1230]]): a list whose `ListSpec.columns` is more than 1, its kids the cells of the rows shown, each keyed by its item, so that a cell keeps its element when an insertion sends it to the next row. Its rows are of one height, and don't reorder; Left and Right go by a cell, Up, Down and the pages by rows. 100,000 cells of four to a row on 800 by 600 pixels: first frame 4.8 ms, a notch 1.3 ms, 321 elements alive, as with 1,000 (2026-12-23, `248de5bc`).

**The focus in rows** ([[MYLA-1228]]). A list scrolls to the control of a row that the keys or the program focused; a press leaves the rows where they are, under the pointer. Tab at the last row built (shift+Tab at the first) with more beyond asks for a `Seek`: the matcher lays the next rows out by themselves, at most 500, until one has something to focus, the list builds that row and the layout focuses its first control (backwards its last); where none has, the focus leaves the list.

**A press on a selection of several** ([[MYLA-1371]]) keeps it until the release on that row, which picks the row alone; a drag that starts meanwhile leaves it, so that a drop finds the model's selection whole.

**Text on the tint** ([[MYLA-1716]]). In a selected row, text in the accent's or the secondary text's colour takes the text's own (`on_tint`, by `Env.tinted`), unless a ground of its own is between; in selected rich text the part selected does (`inked`). Both were 3 to 4.4:1 on the tint.

## Styled text and Markdown

**Spans** ([[MYLA-1306]], the proposed D371): `rich_text(spans, on_link:)` breaks spans of different sizes and styles into lines as one paragraph. std.font lays out one font at one size a call ([[Language/Standard-library/Font]]), so the line breaking is here (`Engine.para_layout`): the spans' texts are joined, std.unicode's line-break opportunities taken across the whole (`unicode.line_breaks`), each span laid out once at its size (kept, by its text and size), a word's width summed from the carets of the spans it crosses, and the words filled into lines; a word longer than a line is cut between clusters. A soft hyphen (U+00AD) ends a line only where the rest of its word doesn't fit, and only where its hyphen does, as in std.font: `Piece.hyphen` is the hyphen's width, drawn as a run of its own after the piece ([[MYLA-2588]]); `cell_layout`, the grid of a monospaced editor and of code, gives it a cell. Each line's pieces stand on one baseline, under the tallest ascent, the line a ninth taller than its tallest glyphs. The pieces are laid out again alone for drawing (kept the same way) and drawn with `Op.Glyphs`; backgrounds, underlines and strikes are fills. A paragraph's layout is kept by its spans, width and scale (4,000 at most).

**Bold and italic are real where the family has the faces** ([[#fonts]]), as the carried font does: a bold span is laid out and drawn in the bold face, else struck twice `px/22` device pixels apart; an italic span in the italic face, else its glyph outlines are sheared by 0.2 and filled one by one (not cached: about 12 µs a glyph). Code spans and blocks take the face's ligatures. What std.font lacks for runs in one call is [[MYLA-1330]].

**Links** are a span's: a paragraph has two elements a link, its first piece (which takes focus, so Tab reaches each link) and the rest when it wraps (clickable, hidden when empty); a click, Enter or Space fires `on_link(target)`; the pointer over either tints the link (the matcher learns which from `TextWorld.link_owner`); a focused link is ringed.

**Rows of measured heights** (`measured_rows(count, key, estimate, build)`; a frame is laid out again, up to `PASSES` times, while the rows built leave room below them, as rows lower than estimated do: [[MYLA-1763]]): a scroll view whose rows are built only while they show, two more each way, like a list's, but each measured at the view's width when it is built. `DocState` keeps them in the list's index ([[#rows-of-their-own-heights]], `RowIndex`; [[MYLA-1443]]), so a row's top and the row at an offset cost O(log n). A list knows nothing of a row not measured and takes the mean; here each row has an estimate of its own (a paragraph's length, a code block's lines), so the index is made of the estimates as if they were measured, and a measurement replaces one. While rows above the first one shown are measured, the first one shown stays where it was, and `DocState.shift` keeps the correction out of the blit's offset, so the pixels are moved rather than painted again; at another width or for other rows (`key`), the row at the top stays the row at the top (`DocState.fitted`); a page at its end stays at its end. `RowsSpec.go` brings a row to the top: it stays pending while the rows around it are built and measured.

**Markdown** (`markdown(source, on_link:, on_tick:, link_style:, anchor:)`): `parse_markdown` is a pure function from the text to a small tree (`Block`, `Inline`, `Item`), tested by table (`outline_of`'s cases in `ui/markdown.my`); the view makes a row of each block, of each row of a table and of each item of a list at the top level, so a page of 2,000 lines, a long list or a table of 357 rows builds what shows. Headings, paragraphs, emphasis, strong, strikethrough, code spans and fenced blocks (monospaced on a background, not highlighted), lists (nested, numbered) and task boxes (a checkbox labelled by its item, firing `on_tick` with its line), quotes, rules, tables (columns of their content's width while they fit, else the widest cut to a common width and their cells wrapped; kept by the table), links, autolinks, `[[wiki links]]` (their target as written, or `[[target|text]]`), `[TOC]` (the headings of levels 2 and 3), front matter (as a code block) and raw HTML (as text). Not: setext headings, indented code, reference links, images, footnotes; a bullet is a dot drawn, as fonts may lack U+2022.

**Measured** on `docs/Project/Decisions.md` (337 kB, 3,572 lines, 1,431 blocks, a table of 357 rows at its top) natively in a window of 700 by 500 points at scale 2 (`tests/ui/markdown_bench.my`, three runs, 2026-12-03, `392db0f4`): the parse 4.1–10.9 ms; the first frame 22.7–34.9 ms (the parse again in `body`, the table's column widths from all its 1,428 cells, 43 elements built); a wheel's notch, median 5.9–9.9 ms (worst 10.8–18.7 ms, where a row comes in); 161 elements alive at most.

**The tree is kept** ([[MYLA-1366]]). `markdown` returns a `RichPart.Page` that holds the source, the parser and what to make of the tree; the matcher, which knows the element, parses the source only when it isn't the one whose tree it keeps (`Interaction.pages`, forgotten with the element). So a program calls `markdown(source)` in `body` and a message that leaves the source alone costs a comparison of two strings. What depends on anything but the source (the actions, a link's look) isn't in the tree. A general memo of a view's derived values isn't there: the kept value would have to be erased and got back typed, and nothing else needs one yet. On `docs/Project/Decisions.md` (584 kB, 3,255 blocks; `tests/ui/markdown_bench.my`, four runs before and after in turns on a shared machine, 2026-12-31): a message that changes nothing on the page 25.4–32.9 ms before, 1.1–1.2 ms after; a notch at the top, over the table of all the decisions, 7.5–11.0 ms before, 2.6–6.3 ms after (each table row's fingerprint read every cell of the table; it is the table's key now, and a table's cells become spans when their row shows).

**Anchors** ([[MYLA-1363]]). A link to a heading of the page is the page's own: `Page.on_link` looks the target up in `PageTree.anchors` and, where there is a heading, writes `Went` (its row, and how many times a link was followed, so that the same link works twice) into the page element's slot, as a `view`'s state is written; `RowsSpec.go` does the rest. `anchor:` is the program's way to the same, acted on once a change, and not before the page has rows (a page is often opened before its text is read).

**A link's look** ([[MYLA-1360]]) is asked by target, `link_style: (str) -> LinkLook`, for the rows that show. A tooltip is `.tooltip` around the link's two nodes and the link's hint for a screen reader.

Not yet: images.

## Selecting rich text

[[MYLA-1333]], the proposed D386. `rich_text` and `markdown` can be selected with the pointer: a drag within a paragraph across its spans, across a page's paragraphs and blocks (a heading, a list's items, a table's cells, a code block), a double click a word, a triple click a paragraph, shift and a click extending, ctrl+a in the focused page (or with nothing focused) all of it, drawn behind the glyphs in the accent's tint (fainter when another selection was made since), its text available as a string (what a copy takes, [[#the-clipboard]]).

**A selection is two positions in a document, not in elements.** A page builds only the rows that show, so a selection that runs past them can't be a pair of elements: `TextPos { row, para, at }` is a row of the page, a paragraph of that row and a byte offset in the paragraph's text (its spans' texts joined). A paragraph alone is a document of one row and one paragraph. `markdown` numbers its paragraphs as it builds a row (`paragraph_at(spans, on_link, row, para)`: a heading, a paragraph, a code block, a quote's and an item's blocks, a table's cells, a `[TOC]`'s entries, in order) and hands the framework the page's text by rows from the parsed tree (`DocText { count, paras }`, `paras(i)` row `i`'s paragraphs each with what separates it from the one before: a line break, a tab between a table's cells) through `document_rows`. The text of a selection is then `doc_between`: the rows from the first to the last asked for, each computed from the tree, so ctrl+a and a copy of a page of 300 paragraphs of which 20 are built give all 300 (`tests/ui/selection_test.my`), and only the rows inside a selection cost anything. What is copied is the visible text: paragraphs and list items a line each, a table's cells by tabs and its rows by lines, links as their text, no markers (a list's bullet, a task's box).

**Where it lives.** The selection (`RichSel`: the anchor, the caret, what a drag extends by and what the double or triple click selected) is kept by its scope's element in `TextWorld.sels`: a page's (`place_rows` sets `TextWorld.scope` while it places its rows) or the paragraph's own. The layout notes each paragraph where its text is (`ParaPlaced`: its scope and place in the document, its text, its box, its lines and their pieces with the run layouts they are drawn with), which the events read to turn a point into a position (`offset_at`: above a paragraph its start, below it its end, else the nearer side of the character on the line there) and the nearest paragraph of the scope while a drag goes on (`nearest_in`; past a page's edge it scrolls toward the pointer). `place_para` draws its part (`selection_ops`) between the spans' backgrounds and the glyphs: backgrounds now come first, so a span's background no longer covers the glyph of the span before it (`rich-spans-2x.png` re-pinned). A selection never decides a size (it is drawn when placing, never measured), so the memo's rule holds; `tests/ui/memo_test.my`'s rich text scene selects a word and a drag across its page's paragraphs.

**What it doesn't take.** A press on a control over the text keeps its meaning: a link fires on a click (a press that moves 4 points selects from there: `TextWorld.pending`), a task box ticks, a button or a list's row is pressed, a draggable drags (`dnd.armed`). Only a press on the paragraph itself, or through a scroll view around it, selects; a press elsewhere drops the selection unless it is on a button, a toggle, a slider, a stepper or a picker (a "Copy" button needs it). `.selectable(false)` turns it off below; a plain `text` is a label and isn't selectable unless `.selectable()` on it makes it a paragraph of one span, as on the platforms (SwiftUI's `Text` needs `.textSelection`, GTK's labels aren't): a drag on a card's title or a click on a row's label must not start a selection. The semantic tree shows a page's (or a paragraph's) selected text on its node.

## The clipboard

[[MYLA-1215]], the proposed D387, on std.window's API ([[MYLA-1042]]'s "API for lib/ui": `await w.set_clipboard(t)`, `await w.clipboard()`, D383). A text field, the editor and selected rich text take ctrl+c, ctrl+x and ctrl+v (and ctrl+Insert, shift+Delete, shift+Insert); a secure field neither copies nor cuts (its keys do nothing) and pastes; rich text only copies. A paste replaces the selection: its line breaks and tabs become spaces in a field (`one_line`), are kept in the editor (`many_lines`: a `\r\n` a `\n`, other control characters dropped), one step of the editor's history.

**The runtime does the window's part.** The interaction has no window: a key leaves its request (`Interaction.copy_out`, the text; `paste_into`, the element that asked), and the runtime carries it out after the event (`Runtime.clip_with(w)`): it awaits `set_clipboard`, or `clipboard()` and gives the text to the element that asked (`Interaction.paste`). The window keeps its events while it waits (D383), so the paste goes where it was asked for even if the focus moves meanwhile. A window that answers `Unsupported` (X11 and Windows until lane W's backends land) turns the clipboard's commands off quietly (`TextWorld.clip`): their menu items show disabled, nothing fails. The test driver holds a headless window for its clipboard (`TestApp.win`): `app.clipboard()`, `app.set_clipboard(t)`, and `b.share_clipboard(a.clipboard_window())` gives two test apps one, so a test copies in one app and pastes in another.

**Commands and menus.** The commands are values (`enum EditCommand { Cut, Copy, Paste, SelectAll, CopyText(str) }`) that go through a queue the interaction owns (`TextWorld.edits`, a `task.Channel`), so an action can ask for one: the runtime runs what the actions of an event queued (`run_edits`) on the focused text view, or, while a menu or its button has the focus, on the text view in use before it (`TextWorld.last_text`). The environment carries the queue and what the focused view can do (`Env.edit: EditPort`, written each rebuild by `refresh_edits`): `edit_commands(e)` gives a program's menu or palette Cut, Copy, Paste and Select all enabled as they apply, and `copy_action(e, text)` copies a text of the program's (Genbeya Lite's "Copy DEMO-4" on a card). A field, an editor and a `markdown` page have a context menu of their own (`text_menu`: Cut, Copy, Paste, Select all, enabled as they apply; a page's Copy and Select all; their chords shown, not registered, as the view takes the keys itself); a secondary click focuses the field or editor it lands on (the caret stays). A program's own `.context_menu` around such a view replaces it (`MenuSpec.fallback`: the innermost context menu wins, but a program's before the framework's), so a program that wants both lists `edit_commands` in its own. The framework's menu is a layer inside the view's look and passes its `.id` on to the view it wraps; the semantic tree passes over it. Inside a preview, copy and paste use the headless window's clipboard, which a host bridges to its own ([[MYLA-1455]]): the loop says each copy (`Shown.Copied`) and, after a `Command.Bridge`, keeps a paste waiting for the host's `Clipboard` (`Shown.Pasting`), so the host's text is read only when a paste needs it.

## The pointer's shape

[[MYLA-1219]]. After each pointer event the interaction works out the shape at the pointer (`Interaction.cursor_at`), and the runtime gives it to the window when it changes (`w.set_cursor`, D384): while a drag is under way the move shape, not-allowed over a target that refuses; over a split's divider (held or under the pointer) the resize arrows of its axis; a `.cursor(shape)` view's own (the innermost; a wrapper control the tree passes over); the arrow over a disabled control; the I-beam over a text field, an editor and text that can be selected; a hand over a link; the arrow everywhere else, buttons included, as desktop toolkits do (a hand over a button is the web's custom). The driver's `cursor()` says which is current; the preview host sends an optional `{"cursor": …}` line when it changes (protocol 1 unchanged), which the VS Code panel follows ([[MYLA-1454]]).

## The window's frame

[[MYLA-1432]]'s last box. A run gives the window's frame the theme's colours at the start and whenever the run's theme changes (`frame_colors_of(t)`: dark when the theme's window colour is darker than its text, the title bar in its surface colour, its title in its text colour, the border in its border colour), through `w.set_frame_colors` (a hint: the platform shows what it can, D384); `ui.options().system_frame()` leaves the system's frame alone. A preview has no frame of its own. A title bar the program draws itself, on a window without the system's frame: [[Architecture/UI/Title-bar]].
## Components

A view with state and messages of its own, nested in a parent without one giant message type (D368, proposed; worked out in `examples/genbeya_lite/`, [[MYLA-1301]]). A component is a model: a module with its `State`, its `Msg` and `impl Model<Msg, D> for State`, so it runs alone (`ui.test(state, ())`, `ui.preview(state, ())`). Its parent keeps the child's state in a field and wraps the child's messages in a variant of its own, a variant being the function that builds it (D319), and gives the child `cx.map(wrap)`, a `Context<ChildMsg, D>` whose actions, bindings, senders and jobs post `wrap(child_msg)` to the parent's inbox:

```myla
import ui
from ui import by, Model, Context, Job, View, vstack, text, button

enum CMsg { Inc }

struct Counter {
    name: str,
    count: int,
}

impl Model<CMsg, ()> for Counter {
    fun update(var self, msg: CMsg, cx: Context<CMsg, ()>) -> [Job] {
        self.count += 1
        return []
    }

    fun body(self, cx: Context<CMsg, ()>) -> View {
        return button(f"{self.name} {self.count}", cx.send(.Inc))
    }
}

enum Msg {
    Left(CMsg)
    Row(int, CMsg)
}

struct Page {
    left: Counter,
    rows: [Counter],
}

impl Model<Msg, ()> for Page {
    fun update(var self, msg: Msg, cx: Context<Msg, ()>) -> [Job] {
        match msg {
            Left(m) => { return self.left.update(m, cx.map(Msg.Left)) }
            Row(i, m) => { return self.rows[i].update(m, cx.map((c) => Msg.Row(i, c))) }
        }
        return []
    }

    fun body(self, cx: Context<Msg, ()>) -> View {
        return vstack {
            self.left.body(cx.map(Msg.Left))
            for i in 0..self.rows.len() {
                self.rows[i].body(cx.map((c) => Msg.Row(i, c)))
            }
        }
    }
}

#main
async fun main() {
    var app = ui.test(Page { left: Counter { name: "a", count: 0 }, rows: [Counter { name: "b", count: 5 }] }, ())
    await app.press(by.label("b 5"))
    await app.press(by.label("a 0"))
    print(f"{app.model().left.count} {app.model().rows[0].count}")
}
// output:
// 1 6
```

`map` makes the child's context post through the parent's (`Context.relay`, a closure: the parent's poster with `wrap` applied), so the nesting goes as deep as wanted (the example's app holds a board that holds its columns: `Msg.Board(board.Msg.Column(i, column.Msg.Select(key)))`). A child's jobs are the parent's jobs: their answers come back wrapped. `tests/ui/component_test.my` tests actions, bindings, jobs and senders through `map`.

**A component without jobs is a function** (D394, [[MYLA-1479]]): of its data, its requests as `(T) -> Action` parameters and its own state as slots (declared as a `view`'s `state` since D419: Genbeya Lite's fields, search hits, new-file form and conflict banner, [[MYLA-1540]]). Genbeya Lite's filter bar, findings panel, search, new-file dialog, task fields, sidebar, columns, board, wiki tree and the task pane's shell are written so; only the two editors (the task pane's and the wiki page's), which run jobs, stay models. The parent passes what the view shows and builds each request from a message of its own:

```myla fragment
// the view: its data, a binding for what the program may set, its requests
pub fun bar_view(filter: Binding<Filter>, offer: Offer) -> View { … }
pub fun findings_view(lines: [(str, str)], open: (str) -> Action, hide: Action) -> View { … }

// the parent's body
filter_bar.bar_view(cx.bind(self.filter, Msg.Filter), self.offer)
findings.findings_view(self.checks, (k) => cx.send(Msg.Do(Do.Open(k))), cx.send(Msg.Do(Do.Findings)))
```

What it changes and what it doesn't, counted in the example (2026-12-07, [[Project/Genbeya-lite#components-as-functions-2026-12-07]]): the wrappers and the child's `update` go, and a request is matched once, by the app, under its own name; but each request is still a variant of the app's `Msg` (ten new ones, where the old wrappers were nine), state the app also sets (a column's selection, the section, the tree's expansion) and data it computes once per change (the cards, the counts) stay in the app's model as plain structs, and a view with several requests takes a struct of callbacks (`column.Asks`). A function view is tested and previewed through a host model (`views/host.my`'s `Still` and `Asking`), not alone.

What stays clumsy, from writing the example (its README and [[MYLA-1301]] say more):

- **A child can't send something to its parent.** A message the child means for the parent (open this task, tick this box, follow a reference) is a variant of the child's `Msg` that the child's `update` ignores and the parent matches before or after delegating. Nothing marks which is which; Elm's answer, an `update` that returns events beside its jobs, would be a second return value every component carries ([[MYLA-1324]]).
- **The parent writes what a child shows** (a column's cards, the sidebar's counts) into the child's state, and must know when to do it again (the example's `refresh()` after every message that changes the tasks or the filter). With no private fields ([[MYLA-433]]) it can write the child's own state as well.
- **State that is the view's own** (which card is selected, which section is shown) lived in the model and travelled through messages; slots ([[#a-views-own-state]]) are its home now, and a component without jobs can be a function of its data, its requests and its slots (D394).
- **A child's context carries a channel nobody reads**: `Context.inbox` is a `task.Channel<Input<M>>`, so `map` makes one of the child's type each call (an actor, per child per frame). The inbox belongs in the runtime and the context's fields should be private ([[MYLA-1320]]).

## A view's own state

State that only the view's own actions change, a disclosure's open flag or a title's draft while it is edited, is a *slot* its element keeps, as it keeps a scroll offset (D390 to D393, [[MYLA-1474]], [[Project/Proposals/View-local-state]]). The model has no field for it, the message enum no variant, `update` no arm. A program usually declares it with a `view` ([[#the-view-declaration]], D419), which is a slot underneath; `local` is the slot itself:

```myla
import ui
from ui import by, Model, Context, Job, View, vstack, text, button, local

enum Msg { Add }

struct Page {
    count: int,
}

// A disclosure: whether it is open is the view's own.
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

impl Model<Msg, ()> for Page {
    fun update(var self, msg: Msg, cx: Context<Msg, ()>) -> [Job] {
        self.count += 1
        return []
    }

    fun body(self, cx: Context<Msg, ()>) -> View {
        return vstack {
            button("Add", cx.send(.Add))
            disclosure("Details", text(f"{self.count} added"))
        }
    }
}

#main
async fun main() {
    var app = ui.test(Page { count: 0 }, ())
    await app.press(by.label("> Details"))
    await app.press(by.label("Add"))
    print(f"{app.exists(by.text("1 added"))} after {app.rt.bodies} bodies")
}
// output:
// true after 2 bodies
```

How it works, in lib/ui alone (no language feature, no primitive):

- **The value is kept erased.** `local<T: ToJson + FromJson>(name, initial, build)` makes a view of its own kind, `Kind.Local(LocalSpec, [View])` (`ui/local.my`), whose spec holds the name, the first value as std.data.json's `Json` and a closure that turns a stored `Json` back into a `T` (`T.from_json`, a trait's function without `self`, D172) and calls `build` with a `Binding<T>`. A value that doesn't decode (another type under the same name and place) is the initial one. The store is one map, `Interaction.slots: [int: Json]`, by element.
- **The matcher expands it once its element is known**, as it makes a `with_env` view: the element's tag is `local:<name>`, the value is read from the store (lent to the matcher with the worlds, `Matcher.slots`), the closure called, and its one child resolved like any other (a group or a reader it makes is made as `made` makes them). The layout passes a slot through, its child taking its box as a wrapper's does; the semantic tree has no node for it (an `id` on it is its child's).
- **A write is a request** (D391), as D387's editing commands are: the binding's action posts the element's number and the new value to a channel of the runtime (`Interaction.slot_queue`), which `Runtime.run_slots` drains after the event's actions (and after a paste's): the value is stored and the look marked dirty, not the model, so the next frame matches the last views again without `update` or `body` (`Runtime.bodies` counts the bodies asked). A write to a slot the last match didn't expand (its element gone) is dropped (`Interaction.locals`).
- **Two writes in one event compose** (D416 proposed): a binding's value is the one the view was built with, so each write is worked out from that value, and two of them (an alert's button, then its dismissal through a mapped binding; two actions joined by `then`) would each undo the other's change, the last winning. `run_slots` keeps, for each slot written in the drain, the value the views were built with, and stores a second write as what it changed from that value laid over the slot's value now (`local.merged`): an object field by field (a field absent, an `Option`'s `None`, counts as a value), anything else whole, a field both changed the later's. The first write of an event is stored as it is. What it can't tell: a write that sets a field back to the value the view was built with leaves an earlier write's change of it standing (the write's own value of the field is no change). `tests/ui/local_test.my`'s `two_writes_in_one_action_compose_field_by_field` and `an_alerts_button_and_its_dismissal_compose`.
- **A slot is its element's**: positional among unkeyed siblings, by key among keyed ones, and gone with its element ([[#identity-and-the-element-tree]], D392), so a program resets a view's own state by giving it another key (D393, as SwiftUI's `.id()`), and a list's row scrolled past the margin forgets its slots as it forgets its focus (D360): state that must survive scrolling is the model's.
- **The memo** (D378) needs nothing: the matcher turns the slot into views before it writes their fingerprints, so a slot's change is a change of its child's fingerprint. `tests/ui/memo_test.my`'s slot scene runs with the memo and without, and natively (`memo_pictures_test.my`) compares the picture painted where the damage said with the whole one repainted after each write.

The rule (D393): a view's state goes through a binding where the program must set or read it, and is kept by the view otherwise. A slot's type must derive `Json` (no functions, no tuples); its cost is a conversion a slot and a match, microseconds (the proposal's spikes). A slot's write against the same change as a message, natively (`tests/ui/local_bench.my`: a disclosure above 200 rows of text, 400 by 300 points at scale 2, medians of 40 clicks, three runs, 2026-12-07): the rebuild after it 0.50–0.55 ms as a slot, 0.52–0.54 ms as a message, the whole click with its frame 2.8–3.0 ms either way; the slot asked `body` no time, the message 40 times. Tests: `tests/ui/local_test.my` (both runners and wasm32-wasi: a disclosure open while its parent rebuilds, slots of four types, rows keyed and unkeyed, a key changed, a type changed, a row scrolled away, the semantic tree).

### The `view` declaration

A program writes a view's own state as a `view` (tier 3, D419 to D426, [[MYLA-1522]] to [[MYLA-1526]]), which the compiler's front end lowers to a slot, so the interpreter and the back ends see ordinary code. `selfhost/parser.my`'s `lower_view` makes, of

```myla fragment
view counter(label: str) {
    key label
    state count = 0

    fun bump(by: int) -> Action {
        return action { count += by }
    }

    body {
        button(f"{label}: {count}", bump(1))
    }
}
```

these declarations (written as source here; the parser builds the nodes, each at the place of the code it came from):

```myla fragment
import ui.view as %vw                  // once a file: what the lowering names
import ui.binding as %vb
import ui.local as %vl

#derive(Json)
struct counter$State { count: %state }  // the field's type: its first value's, by the checker

fun counter(label: str) -> %vw.View {
    return %vl.local("view:counter#" + format("{}", label), counter$State { count: 0 }, (%s) => counter$body(label, %s))
}

fun counter$body(%_label: str, %s: %vb.Binding<counter$State>) -> %vw.View {
    let label = %_label                 // the parameters, under names no code shadows
    let count = %s.value.count          // each state field, at its `state` line
    return button(f"{label}: {count}", counter$bump(%_label, %s, 1))
}

fun counter$bump(%_label: str, %s: %vb.Binding<counter$State>, by: int) -> Action {
    let label = %_label
    let count = %s.value.count
    return action { count += by }      // the checker lowers this (below)
}
```

- **Names no program spells.** `$` and `%` are in no identifier a program writes (`$` only in the loader's qualified names), so the generated struct, functions, parameters and imports can't collide with the program's; a message unmangles `counter$bump` as `counter.bump`, and the messages about a view name its parts as written ("the helper 'bump' of the view 'counter' expects 1 argument(s), got 2"). Each declaration carries `#%view(role, view)`, by which the checker, the language server and `myla doc` tell a view's parts.
- **The state's types** are the checker's (`resolve_view_states`, after the impls, so a first value may call a method): each field without a written type gets its first value's, inferred with the view's parameters in scope; the struct's `#derive(Json)` is written then (`synthesize_derives` leaves it), and a field that isn't `ToJson + FromJson` is an error at its `state` line (D426).
- **An action block** (`action { … }`, a trailing block where an `Action` is expected) is the checker's too, as only the expected type tells it from a lambda or a collecting block (`infer_action`). It becomes `view_action((%acts_0) => { var count = %s.value.count; var %acts = %acts_0; …; return view_fire(%s, counter$State { count: count }, %acts) })`: the block's code runs when the action fires (`ui.view.view_action`, D411), each state field it may change is a `var` copy (a read after an assignment sees it), its statements of type `Action` are pushed to `%acts` as a collecting block's are (D321), and `ui.local.view_fire` writes the new state, when it differs, before firing them in order. A block that changes no state fires its actions (`view_fire_all`). Two blocks of one event compose as two slot writes do (D416): each is made from the value the view was built with, so the later's changed fields are laid over the earlier's result.
- **`$f`** is `view_bind(%s, %s.value.f, (%t, %v) => { var %n = %t; %n.f = %v; return %n })` (`ui.local.view_bind`), `$form.title` the same with the path.
- **Keys.** The `key` text joins the slot's name, which is its element's kind (`local:view:counter#a`): another key is another element, beside a caller's `.key(…)` on the view.
- **Tests and previews** find a view's slot by its tag (`ui.local.is_view_tag`, `events.view_slot_around`) and a field in its stored object: `TestApp.state`, `set_state`, `Preview.set_state` (D423).
- The lexer keeps a view's helpers' bodies where it skips function bodies (an implicit module's, MYLA-359), as the parser lowers them with the view. Nothing of this is in `selfhost/`, `tools/` or `lib/` (D207): the seed knows no `view`.

### State the program may set

One rule (D393, [[MYLA-1478]]): a view's state goes through a binding where the program must set or read it, and is kept by the view otherwise; a program resets a view's own state by changing the view's key. Each kind of state the views have follows it:

| State | Set by the program | Kept by the view |
| --- | --- | --- |
| An overlay shown | `.popover`, `.dialog`, `.sheet`, `.alert(is_presented: b)` (D372) | the same with a slot's binding: `local("open", false) { (o) => button("i", o.set(true)).popover(is_presented: o) { … } }` |
| A list's selection | `.selection(b)`, `.selections(b)` | `.selection` with a slot's binding (no selection at all without one: the list's rows then take no press) |
| A tree's expansion, a split's position | `.expansion(b)`, `.split_position(b)` (D375) | the element's own without the modifier (kept before slots existed; the same rule) |
| Which tab | `tabs(selection: b, …)` | `tabs` with a slot's binding |
| The focus | `.focused(b)` | the interaction's own (`Marks.focused`): Tab and clicks move it |

`.focused(b)` ([[MYLA-1365]] taken in) wraps the view in a control of its own (`Ctl.Focus`, tag `focus_binding`, which the semantic tree passes over, as `.on_double_click`'s). The layout records each such view's binding by element (`OverlayWorld.next_binds`), and after the layers are placed (`Engine.bound_focus`) compares it with the last layout's: a binding that turned true (or a view that appeared with it true) sends the focus to the view's first focusable element, one that turned false while the focus is inside sends it nowhere, through the same second pass a layer that opens uses; a layer that opens or closes comes first, and a view under a modal layer it isn't in is passed over. The other way, `Interaction.handle` compares the focus before and after an event and adds the writes the move asks for (`focus_moved`: false to the view it left, true to the one it entered, where the binding doesn't say so already), fired with the event's other actions. It is edge-triggered: a binding left true while the focus is elsewhere (a dialog took it) doesn't take it back; only a change does. `tests/ui/focused_test.my`.

The rule and the key together, as Genbeya Lite's title is edited: the draft is the view's (a slot), the note open and whether the title is edited are the program's (its Rename button sets them):

```myla
import ui
from std.window import Event
from ui import by, Model, Context, Job, View, vstack, hstack, text, button, text_field, local

enum Msg { Open(str), Edit(bool), Rename(str) }

struct Notes {
    names: [str],
    // set by the program: through bindings
    open: str,
    editing: bool,
}

impl Model<Msg, ()> for Notes {
    fun update(var self, msg: Msg, cx: Context<Msg, ()>) -> [Job] {
        match msg {
            Open(n) => { self.open = n }
            Edit(on) => { self.editing = on }
            Rename(n) => {
                self.names = self.names.map((x) => if x == self.open { n } else { x })
                self.open = n
                self.editing = false
            }
        }
        return []
    }

    fun body(self, cx: Context<Msg, ()>) -> View {
        return vstack(alignment: .Leading) {
            hstack {
                for n in self.names {
                    button(n, cx.send(Msg.Open(n)))
                }
                button("Rename", cx.send(Msg.Edit(true)))
            }
            // the draft is the view's own, and another note's key starts it
            // again; the focus is bound, as the Rename button sets it
            local("draft", self.open) { (d) =>
                hstack {
                    text_field("Title", d)
                        .focused(cx.bind(self.editing, Msg.Edit))
                        .id("title")
                    button("Save", cx.send(Msg.Rename(d.value)))
                }
            }
            .key(self.open)
        }
    }
}

#main
async fun main() {
    var app = ui.test(Notes { names: ["Plan", "Ideas"], open: "Plan", editing: false }, ())
    await app.press(by.label("Rename"))
    print(app.find(by.id("title")).focused)
    await app.send(Event.Text(" B"))
    print(app.find(by.id("title")).value)
    await app.press(by.label("Ideas"))
    // another note: a fresh draft, and the focus went with the press
    print(app.find(by.id("title")).value)
    print(app.model().editing)
}
// output:
// true
// Plan B
// Ideas
// false
```

## Overlays

Views above the window's content: popovers, dialogs, sheets, alerts, menus, the command palette and tooltips ([[MYLA-1303]], [[MYLA-1217]], the proposed D372). A program presents one with a modifier on the view it belongs to, its *anchor*, while a binding of its model is true, its content a function of the model like any view:

```myla fragment
button("Delete", cx.send(.AskDelete))
    .alert("Delete the note?", "It can't be undone.", is_presented: cx.bind(self.asking, Msg.Asking)) {
        alert_button("Cancel", no_action(), role: .Cancel)
        alert_button("Delete", cx.send(.Delete), role: .Destructive)
    }
row(note).context_menu() {
    item("Rename", cx.send(.Rename(note.id))).shortcut("f2")
    separator()
    item("Delete…", cx.send(.AskDelete))
}
```

`.popover(is_presented:, placement:, takes_focus:) { … }`, `.dialog`, `.sheet`, `.alert` and `.command_palette` are open while their binding is true; the framework sets it to false when they are dismissed (Escape; a press outside a popover or the palette; an alert's button after its action). A menu opened by a button (`menu_button`) or a secondary click (`.context_menu()`) and a tooltip are not the model's business: the framework keeps whether they are open by element, in the interaction state, as it keeps hover and focus.

**The layer.** Each is a view of one kind, `Kind.Layer(LayerSpec, [View])` (`ui/overlay.my`), its anchor first and its content after. The matcher keeps the content only while it is open (a closed menu costs its anchor; its items' shortcuts stay in its spec; `.context_menu_of(f)` keeps the function in the spec, `MenuSpec.make`, and calls it when the menu opens, so that a list's rows build no items, and registers no shortcuts, which it can't know: [[MYLA-1392]]). The layout places the anchor in the flow and keeps the content; after the whole tree it places each kept content (`Engine.place_layers`) at the anchor, `placed`: below, above or beside it, flipped to the other side where it doesn't fit and that side has more room, shifted to stay 4 points inside the window, or at the window's centre or 12 points below its top; a context menu at the pointer, a submenu beside its item, a tooltip below the pointer, a menu picker's menu over the picker (`Placement.Over`): placed once, then moved so that the checked item's title is on the title the picker shows (`over_choice`), kept inside the window, the choice highlighted ([[MYLA-1342]]). A content opened inside another (a menu in a sheet) is placed after it, so above it. So the layer is the end of the display list: painted last, hit first, and at the semantic tree's top level (roles `Dialog`, `Menu` with `MenuItem`s, `Tooltip`). Nothing in the painter, the damage or the driver had to change for it.

**Events.** `Interaction.handle` asks `overlay_event` first. The top layer that takes input (a tooltip never does) gets the pointer and the keys before the tree: a press outside it is used up, with its release, and dismisses it unless it is modal; behind a modal one (a dialog, a sheet, an alert) nothing takes a press, a hover, the wheel, a key or typed text, and Tab and shift+Tab cycle inside it. Escape dismisses the top layer (an alert's cancel button). A menu longer than the window scrolls (its items are in a `menu_scroll`: a scroll view that takes no part while they fit, never takes the focus and is passed over by the semantic tree, [[MYLA-1376]]): the wheel over it, and the item the keys reach brought into view. The wheel reaches what is under a popover, which follows its anchor as it scrolls (it is placed from the anchor's box each layout), and nothing behind a menu or a modal layer. A menu takes every key while it is open: Up, Down, Home, End and Tab move through its enabled items, Enter and Space fire one, Right opens a submenu and Left closes it, letters typed within a second find an item by the start of its title; the pointer on an item highlights it (the focus follows it) and opens its submenu. The pointer on its way from an item to the submenu it opened crosses the items between: while it stays in the triangle from where it left the item to the submenu's nearer side (`heads_for`), the submenu stays and the item crossed is only noted (`OverlayWorld.toward`); if the pointer stops there for `HEADING_NS` (300 ms on the frame clock), that item is taken in the rebuild the clock then wakes (`stopped_on`). An item fired closes every menu.

**A quiet popover** (`takes_focus: false`, `LayerKind.Quiet`; [[MYLA-1361]]) is for completions: it leaves the focus and the keys where they are. It is a layer to the layout (placed, painted and hit above the content) but not to `top_layer`, so everything beneath, the driver's check of what is in the way and the title bar go on as if it weren't there. `quiet_event` comes before the shortcuts and takes what is meant for it: Escape closes it; while the focus is inside its anchor, Up and Down move the pick (`OverlayWorld.pick`, an element) through its buttons, items and switches, past an end to none and then the other end, and Enter fires the one picked, else goes on to the field; typing picks none again. The one picked is drawn as focused is (an item highlighted, a button ringed), has the state `Selected` in the semantic tree and is brought into view by a scroll view inside. A press in it does its work and leaves the focus (`OverlayWorld.keep`), unless it is on a field; one outside it and its anchor closes it and goes on to what it hits (`OverlayWorld.before`: the dismissal comes first), so a dialog beneath still keeps what is behind it. Its content's role is `Group`, not `Dialog`: nobody goes there.

**Focus.** A layer that opens takes the focus: its first element that takes it (an alert's default button; a menu opened by the keys, its first item; one opened by the pointer, none), and a modal one takes it even when nothing in it can. When a layer closes and the focus was in it (or is nowhere), it goes back to where it was when the layer opened. Both happen in the rebuild that shows the change: the layout records the element to focus, and a second pass of the same rebuild (the one a list asks for when its rows didn't cover what it shows) draws the focus where it went. A `.focused(b)` that the program turned on in the same frame wins over the focus given back: a palette's command may focus a field.

**Damage.** A layer's nodes are ordinary nodes, compared by element like any other: opening damages what the content covers (and the anchor's look, a focus ring moving), closing the same, moving it its old and new boxes. A modal layer's scrim is a node of its own (the window's box filled with the theme's `Shadow` colour, hidden from hit testing and the tree), so a dialog repaints the window it dims. The picture tests check, at scales 1 and 2, that a damaged repaint after opening and after closing a popover, a dialog, an alert, a menu, a submenu, a picker's menu, the palette and a tooltip is the picture a whole repaint gives. A panel has a hairline border and no shadow: a shadow of radius 2 under a menu costs 14 ms of a frame at scale 2 (std.draw's blur, [[MYLA-1218]]; [[#measurements]]).

**A floating view.** For a picture that follows the pointer (a dragged view, [[MYLA-1304]]), `OverlayWorld.float(v, x, y)` from an `impl Interaction` method paints `v` at its ideal size at `(x, y)` points above everything, layers included, from the next rebuild on until `clear_floating()`: it is resolved with element numbers of its own (from 1,500,000,000), damaged like any node, and takes no input and isn't in the semantic tree (its nodes are hidden). The top of `ui/overlay.my` documents it.

**The menu key** has no name in std.window: X11's `Menu` and Windows' `VK_APPS` arrive as `Key.Unknown(65383)` and `Key.Unknown(93)`, which `is_menu_key` takes, with shift+F10 ([[MYLA-1340]]).

## Shortcuts and commands

Shortcuts are views too (`ui/shortcuts.my`, the proposed D373): `.shortcut("ctrl+s", action)` on a view is active while the view is placed and enabled; `.commands(list)` on the root is a window's table; a menu item's `.shortcut("f2")` shows `F2` at its right and fires the item while its menu is closed (a context menu's only while the focus is inside its view). The layout collects them with their depth (a layer's count deeper than the tree's); a key goes, after the top layer's own handling, to the focused control when it is one it takes itself (`takes_own`: a text field's typing, editing keys, ctrl+a and the clipboard's and undo's keys, but not Up, Down, PgUp and PgDn, which mean nothing in one line and move a list of suggestions around it, [[MYLA-1378]]; a slider's, stepper's, picker's, scroll view's or list's arrows and paging keys; a button's Enter and Space), then to the deepest enabled shortcut with that chord (the later of two as deep), only the top layer's while it is modal, none while a menu is open. `.focused_shortcut` gives one to the focused view (a method of its own, as a trailing block fills a method's last parameter: `.shortcut(chord) { … }` leaves no room for a flag after the action): its `KeyEntry.within` is the view's element, it counts only while the focus is inside that element and then before every other shortcut whatever its depth, and an Escape of the top layer's own focused view goes before the layer's dismissal (`own_escape`). Two at one level are a mistake `TestApp.shortcut_conflicts()` reports, as are texts that aren't chords; the program doesn't check at run time.

A chord is std.window's text form: modifiers then a key name, `ctrl+shift+p`, `alt+enter`, `f2`, `ctrl++`, case ignored. `cmd+…` and `primary+…` are the platform's primary modifier: ctrl on Linux and Windows; `primary_is_meta` is the one place to say meta on a macOS target, when there is one. A menu shows `Ctrl+Shift+P`.

Commands are values: `command(id, title, action).shortcut("ctrl+o").enabled(cond)`. A program gives its list as a function of its model; `.commands(list)` registers their shortcuts, `menu_from(list)` makes them a menu's items, and `.command_palette(is_presented:, commands:)` does both and shows, while the binding is true, a field over the enabled commands that match what is typed: `fuzzy_score` takes the letters in order, ignoring case, and scores them higher together (8 a letter) and at a word's start (6), lower the later the first one and the longer the title, the best first, ten rows around the one picked. Up and Down pick, Enter or a click fires and closes it, Escape or a press outside closes it. What is typed and the row picked are the framework's (the layers' state), and a palette opens again empty.

## Drag and drop

A view says what it carries and another what it takes; a drop is a message ([[MYLA-1304]], D374, proposed):

```myla
import ui
from ui import by, Model, Context, Job, View, vstack, hstack, text, spacer

enum Msg { Move(str, str) }

struct Board {
    status: [str: str],
}

fun column(b: Board, name: str, cx: Context<Msg, ()>) -> View {
    return vstack(alignment: .Leading) {
        text(name)
        for id in b.status.keys().sorted() {
            if b.status[id] == name {
                text(id).padding(4).background(.Control).draggable("task", id).key(id)
            }
        }
        spacer()
    }
    .padding(8)
    .frame(width: 100, height: 120, alignment: .TopLeading)
    .drop_target(accepts: (p) => p.kind == "task" && (name != "done" || b.status[p.text] == "doing"),
                 on_drop: (p, at) => cx.send(Msg.Move(p.text, name)))
    .id(name)
}

impl Model<Msg, ()> for Board {
    fun update(var self, msg: Msg, cx: Context<Msg, ()>) -> [Job] {
        match msg {
            Move(id, to) => { self.status[id] = to }
        }
        return []
    }

    fun body(self, cx: Context<Msg, ()>) -> View {
        return hstack {
            for c in ["todo", "doing", "done"] {
                column(self, c, cx)
            }
        }
    }
}

#main
async fun main() {
    var app = ui.test(Board { status: ["T1": "todo", "T2": "todo"] }, ()).size(340, 140)
    await app.drag(by.text("T1"), by.id("doing"))
    print(app.model().status["T1"])
    // "done" takes only what is doing: held over it, it refuses
    await app.drag_over(by.text("T2"), by.id("done"))
    print(app.find(by.id("done")).value)
    await app.drop_held()
    print(app.model().status["T2"])
    // the keys: Tab to the card T2, Space picks it up, an arrow moves it
    // to the next column, Enter drops it
    await app.key(.Tab)
    await app.key(.Char(' '))
    await app.key(.Right)
    await app.key(.Enter)
    print(app.model().status["T2"])
}
// output:
// doing
// refuses
// todo
// doing
```

**The payload is erased** (D374): a `DragPayload` of a kind and a text, as a pasteboard holds, the program encoding an id. `View` isn't generic (D351), so a typed payload would have to cross from the source to the target through something both see; closures erase a type only where one function knows both ends (`picker<T>` makes `(int) -> Action` from its `T` because it holds the choices), and a source and a target are made apart. A kind and an id read well at the call site (`card(t).draggable("task", t.id)`, `column.drop_target(accepts: (p) => p.kind == "task", on_drop: (p, at) => cx.send(.Move(p.text, col)))`), and the target's `accepts` is a function of the model like everything else: a rule ("done only from doing") is plain code there.

**A drag** starts when the pointer has moved 4 points with the button down on a draggable (`Interaction.drag_event`, first in `handle`): a press that doesn't move stays a click, so a button inside a card still works; a press that went to something that drags on its own (a slider, a text field's selection, a scroll bar's thumb) never becomes one. Starting cancels the press (the button pressed doesn't fire) and the framework holds the pointer: every move is the drag's, which finds the target under the pointer, the innermost that takes the payload, else the innermost there (refusing), never the source or one inside it. A release over a target that takes it fires `on_drop(payload, DropInfo { x, y, index })`, the point inside the target and, for a target with a list inside, the index a row would take; Escape, focus lost, or a release over nothing or over a refusing target changes nothing.

**States, not flags.** A draggable's look is a function of a `DragState` (dragging, the lifted picture, focused) and a target's of a `DropState` (a drag under way, over it, taken, the index, what is dragged; where nothing takes it, a view's target is told before a list's own, which has no look, [[MYLA-1374]]), as controls' styles are (D357): `drag_source(kind, text, look)`, `drop_zone(accepts, on_drop, look)`; `.draggable` and `.drop_target` use the built-in looks (the source faded to 40 % while dragged, a target ringed in the accent colour while it takes what is over it, in the danger colour while it refuses). The matcher asks for the look each frame from the drag's state (`Matcher.dnd_look`), which the layout and the events share: `DragWorld`, kept with the scroll views' state (`ScrollWorld.dnd`), which the app lends to the matcher and the layout each rebuild. The layout notes each draggable (its payload, look, environment and box) and each target (its closures, the list inside it) for the next events; a draggable takes the focus. Draggables made in a loop want a key (`.key(id)`), so that the focus stays with the card that moved.

**The picture above everything** is a floating view of the overlay layer ([[#overlays]]): when a drag starts and each time it moves, `Interaction.lift` floats the source's look with `lifted`, framed to the source's size, opaque (on the surface colour where it has no ground) with a hairline in its own corner radius ([[MYLA-1375]]: at 85 % the text under it showed through; a shadow would be blurred anew at every move), in the source's theme and font, at the pointer less where it was grabbed (from the keys: in the target, at the row's place in a list), and clears it when the drag ends. The layer places it after the whole tree and every layer, so it is above an open menu or dialog too, takes no input and isn't in the semantic tree; its elements are numbered apart and the same from frame to frame, so the damage of a move is what the picture leaves and what it enters, compared node by node as any change is; `tests/ui/dnd_pictures_test.my` checks at scales 1 and 2 that the damaged repaint is the picture a full repaint gives. If the source scrolls out of a list, the picture keeps the look it had.

**With the layers.** `Interaction.handle` asks a drag under way first (`drag_held`: it holds the pointer and the keys, so Escape ends the drag and not a popover under it, and no shortcut fires), and a divider held or pressed (`pane_held`), then the layers, then the rest (`drag_event`, `pane_event`): a press arms a draggable (or takes a divider or a disclosure mark) only inside the top layer when one is open, a secondary click opens a context menu and never drags, and while a modal layer is open only targets inside it are found. A drag starting puts a tooltip away.

**Lists.** `.reorderable(on_move: (key, to) => ...)` makes each row a draggable carrying the list's kind and its key, and the list a target of its own rows: a drop fires `on_move` with the index the row takes once moved out of its place. A list inside a target reports where a row would go (`DropInfo.index`), so moving between lists is a target around each. Over a list that takes the drag a gap opens where the row would land (the rows from there on placed a row lower, the content a row longer: cheap, only the rows built move), and while the pointer rests within 24 points of the list's top or bottom edge the list scrolls, at up to 600 points a second by how deep in, on the frame clock (`Engine.list_drag` asks for the next frame; `TestApp.advance` drives it). A list of 100,000 rows keeps what a list keeps alive: the rows shown and two each way (`tests/ui/dnd_test.my` asserts it while the edge scrolls).

**The keyboard and the tree.** Space on a focused draggable picks it up; the targets are then taken in the order they are drawn, starting with the one around the source: left and right (and up and down outside a list) go to the next or the one before, up and down in a list move the row's place; Space or Enter drops, Escape puts it back. Space on a focused reorderable list with a selection picks its selected row up. The semantic tree shows a `draggable` in the state `draggable` or `dragging`, what it carries after it (`draggable [draggable] carries "1"`), and a `drop` that `accepts` or `refuses` while a drag is under way. The driver's `drag(source, to)`, `drag_to_index(source, list, i)`, `drag_over` and `drop_held` go through the pointer's events.

**What a source carries is no name** ([[MYLA-1670]], [[MYLA-1687]]). The payload's text is `Semantic.payload`, for tests (`by.payload("1")`, the recorder's query for a row nothing else tells from the others, the protocol's `payload`); the label is empty unless `.accessibility_label` gives one, and no bridge says the payload. No name is made from the content either: a source is a group, and neither ARIA (the role `group` takes its name from the author only) nor Chromium (measured: a focusable `group` around a text and a check box has the name "") names a group by what is inside, nor does AT-SPI's toolkits' panel; the content is read as itself, and a name made of it would be said twice. A source takes the focus, so one whose content doesn't say what it is deserves a name: `.accessibility_label("Move Buy pears")` ([[MYLA-1717]]).

## Split panes, tabs and trees

[[MYLA-1305]], D375 (proposed).

```myla fragment
split(axis: .Horizontal, at: 220.0, keep: .Leading) {
    tree(folders, (f) => f.kids, (f) => f.path) { (f) => text(f.name) }
        .selection(cx.bind(self.page, Msg.Open))
        .frame(min_width: 160)
    tabs(selection: cx.bind(self.view, Msg.View)) {
        tab(Pane.Board, "Board") { board(self, cx) }
        tab(Pane.Wiki, "Wiki") { page(self, cx) }
    }
}
.split_position(cx.bind(self.sidebar, Msg.Sidebar))
```

**A split** (`Kind.Pane`, ui/containers.my) takes the space it is offered and gives it to its first two children with a divider of a point between them; the matcher clips each pane and adds the divider as an element of its own, so it can take the focus. Each pane keeps the least it says, its own `.frame(min_width: 120)` with the padding around it, whatever is inside ([[MYLA-1373]]); one that says none, the size it answers to a proposal of none along the axis. The position is a value whose meaning `keep` gives: the leading pane's proportion (`.Ratio`, kept when the window is resized), or the leading or the trailing pane's points (`.Leading`: a sidebar that stays 220 points). It is the element's own, by element as a scroll view's offset is (D359, in `PaneWorld`, `ScrollWorld.panes`), or a binding's (`.split_position(b)`). The divider is dragged by the pointer (its hit area 4 points each side, found before anything under it), moved 10 points an arrow while focused (Home and End: as far as the panes allow), and a double click (two presses without a move within 400 ms of the frame clock) or Enter puts it back where it started. Three panes are a split in a split.

**Tabs** are a tab bar over the selected tab's content: `tab(value, title) { content }` takes the content as a function, and `tabs` calls only the selected one's, keyed by its tab. So the other tabs are not built at all, and what their elements kept (a scroll offset, a caret, a split's position) is dropped when the tab is left (D375): a program that wants a tab's state back keeps it in its model. Keeping it would mean keeping elements that no view describes, which the matcher doesn't do anywhere else. The bar takes the focus (role `TabList`, its value the selected title); the arrows, Home and End choose, and a press on a tab (role `Tab`) does. Each tab's look is a function of its `TabState` (`.tab_style(f)`, `underlined_tab` by default).

**A tree** is a list (`ListSpec.tree`): `tree(roots, children, key) { (it) => row }` keeps a function that lists the nodes shown for a set of expanded keys (depth first, without recursion), which the matcher calls with the binding's keys (`.expansion(b)`) or the element's own, once for a call of `tree` and a set of keys ([[MYLA-1355]]: each call names itself, `TreeSpec.made`, and the last layout's rows are taken when it and the keys are the same); the list then builds the rows shown as any list does, each indented 16 points a level with a disclosure mark when its node has children. `children` is called for the nodes expanded and for the rows built (to know whether to draw the mark), never for the rest: a tree of 100,000 roots with three expanded (103,000 nodes shown) builds 12 rows and keeps what a list keeps alive. Selection, separators and row height are the list's. A press on a mark toggles its node; on a focused tree with a selection, right expands (then goes to the first child), left collapses (then goes to the parent), Enter and Space toggle. Rows of their own heights: `.row_height(estimated: h)`, as a list's.

## Languages

Every label is a std.i18n `Message` or a string ([[Project/Proposals/Internationalization]], D480 to D485; [[MYLA-1635]] to [[MYLA-1637]], [[MYLA-1641]], [[MYLA-1643]]). A program's messages come from the module `myla i18n gen` writes from its catalogs ([[Tutorial/Translating-a-program]]); lib/ui gives each to the view as a value and makes it text where the view is placed, in the language of the environment there, so a message kept in the model follows a switch of language, and the semantic tree knows which message a text came from.

```myla fragment
fun body(self, cx: Context<Msg, ()>) -> View {
    return vstack(spacing: 8) {
        text(msg.title())
        text(self.status)                                   // a Message kept in the model
        button(msg.cancel(), cx.send(.Close))
        toggle(msg.wifi(), cx.bind(self.wifi, Msg.Wifi))
        text_field(msg.name(), cx.bind(self.name, Msg.Name)).verbatim()
        button("Deutsch", cx.send(.Speak("de-CH")))         // a string stays a string
    }
    .messages(msg.DOMAIN, msg.catalog_for)                  // the program's catalogs
    .locale(self.lang)                                      // "" leaves the system's
}
```

- **`Labelled`** (`ui/lang.my`) is the trait of what a label may be: `str` (an f-string is one), `Message` and `Label` (`enum Label { Plain(str), Said(Message) }`, what a model keeps when it holds either). Every function that takes a label is generic over it: `text`, `button`, `toggle`, `checkbox`, `text_field` and `secure_field` (the placeholder), `stepper`, `picker` (its label and each choice's title: `title: (T) -> I`), `label`, `link`, `item`, `menu_button`, `submenu`, `command`, `tab`, `alert` (title and message), `alert_button`, `.tooltip`, `.accessibility_label`, `.accessibility_hint`, `Options.title`, `cx.announce`. A plain string builds the view it always did (the same kinds, the same fingerprints, the same pixels); a message builds `Kind.Said(message, build)`, which the matcher makes (`Matcher.made`): the text in the environment's language, then `build(text)`, the message noted on the result as `Mod.Message`, which the layout writes into the node's `Access.message` and the semantic tree into `Semantic.message`. A button's label is made before its look (`said_made`), as the tree reads it; a menu item, a tab, an alert's default button and a palette's commands are made where the matcher handles them (`shortcut_text`, `pane_look`, `layer_view`, `palette_view`). Modifiers that change a view's kind (`.checked`, `.shortcut` on an item, `.tab_style`, a palette's row) reach through a message's view with `View.through(f)`. `progress`'s and `text_editor`'s labels, which have defaults, stay `str` (a generic parameter can't have a default).
- **The language** is `Env.lang: Lang`: the tags asked for (`[]`: each domain's reference; `["qps"]` the pseudo-locale), a catalog maker for each domain (a generated module's `catalog_for`; lib/ui's own `ui` always) and the catalogs made so far. `.locale(tag)` (`""` leaves it as it is) and `.locales(tags)` set the tags for a subtree, `.messages(domain, f)` a domain's catalogs; `Options.locale(tag)` and `Options.messages(domain, f)` a run's, whose default is the system's (`i18n.system_locales()`, `MYLA_LOCALE` first). The tags are in `Env.fp` (D378's rule), mixed in by `env_with`, so a switch is a miss for every size that holds text; `memo_test`'s `a_language_switched` holds it.
- **Catalogs are made lazily**: when a message of a domain is first shown in a list of tags, by the matcher, which keeps it (`Matcher.cats`, the runtime's `cats` lent to it and taken back, keyed `domain|tags`); `Env.lang.made` gives them to `with_env`'s readers (`e.text_of(m)`), `cx.lang` to `update` (`cx.text(m)`, `cx.locale()`, `cx.lang().catalog(d)` for a job), as the window's root speaks after the last frame. A program that shows no message parses no catalog. A message of a domain nobody gave catalogs for shows `{domain:key}`.
- **Numbers and dates** in the environment's locale: `e.number(x)`, `e.integer(n)`, `e.date(t, style)`, `e.time_of_day(t, style)` in `with_env`, `cx.locale()` with std.i18n's functions in `update`. The locale is the program's first domain's catalog's, else lib/ui's. **The numbers lib/ui shows or says itself** ([[MYLA-1719]]) are written in it too: the value of a stepper (drawn, `StepperState.text`, and in the tree), of a slider and of a progress bar (in the tree, so what a live region says of them): the digits English has, with the locale's decimal sign and minus, a percentage in its pattern (`2,50`, `40 %` in French). They have no group separators, in English neither, as lib/ui can't tell a stepper's quantity from its year; a program that wants them writes `e.integer(s.value)` in a style of its own. What a program compares is `Semantic.range`, numbers. A row's place and count, a heading's level and the range go to the bridges as numbers, which each platform's reader says in its own words. With no language asked for and no messages of the program's no catalog is made for them.
- **lib/ui's own words** are the `ui` domain (D485): `lib/ui/locales/en-GB.ftl` (the reference), `en-US.ftl`, `de-CH.ftl`, `fr.ftl`, `it.ftl`, `vi.ftl`, and `lib/ui/messages.my`, which `myla i18n gen --locales lib/ui/locales --module lib/ui/messages.my --domain ui --features` writes (from the repository's root): a text's context menu and the editing commands, an alert's OK, the palette's prompt and its empty line, and the key names of a shortcut as a menu shows it (`shortcut_words`: the names printed on the keyboards people use. A Swiss keyboard has the English ones in every language, so `de-CH` has them, and `fr-CH` and `it-CH` are small catalogs that put them back over `fr`'s and `it`'s, a French and an Italian keyboard's (Maj, Suppr; Maiusc, Canc); Vietnam uses US keyboards). A program adds a locale lib/ui lacks with `.messages(ui.UI_DOMAIN, f)`, its `f` lib/ui's sources and its own (`ui.messages.sources()`, `tests/ui/ui_words_test.my`).
- **The language in the tree** ([[MYLA-1718]]), so that a screen reader reads each part in its own voice: `Snapshot.lang`, the window's, the negotiated tag of the root's main catalog (`Runtime.lang_tag`), and `Semantic.lang` on an element that speaks another than what is around it (a `.locale(tag)` inside the window; a layer opened from such a part, whose parent is the window), "" everywhere else. The tag is the locale shown, not the one asked for: `.locale("fr")` with no French catalog shows the reference and says `en-GB`. The layout writes it where a view has a `.locale` (`Access.lang`), negotiating once a catalog and list of tags (`Engine.tongues`), and the semantic tree carries it past the wrappers that are no elements. AT-SPI answers `Accessible.Locale` with the nearest one around the element and `Application.GetLocale` with the window's, as POSIX locales (`de_CH`; a script has no place there); the mirror has it as `lang` on its root, which holds the live regions, and on such an element. A title that is a message is made again when the language changes. Not known: the language of a plain string in the program or of a document (Markdown in German in an English window), which only a `.locale` around it can say.
- **Tests**: `ui.test(…)` speaks the reference unless `.locale(tag)` says otherwise, never the machine's; `.messages(domain, f)` gives catalogs; `by.message(m)` finds the element whose label came from `m` (its arguments too), `by.message_key("key")` or `"domain:key"` whatever the arguments; the recorder prefers an id, then a message's key, then a label, so a recording replays in any language; the protocol's element carries `"message"` (`{"domain", "key", "args"}`), a query `{"by": "message", "message": …}`, and `{"locale": tag}` switches a served window (`RemoteApp.set_locale`); `ui.launch(…, locale: tag)` starts a program in a locale, its reference by default (`MYLA_LOCALE=C`). A `Preview` takes `.locale(tag)`, and the preview host `{"locale": "de-CH"}`.
- **The language audit** ([[MYLA-1641]], D488): `TestApp.language_audit()`, in `qps`, reports `plain-text` (a label with letters and no bracket: no message made it; `.verbatim()` marks user content, ids and code, which it passes over), `truncated` (text cut by its line limit or wider than its box; a control's label inside it too), `clipped` (an element an ancestor's clip cuts) and `outside` (partly outside the window); and in any locale but the reference `wrapped` ([[MYLA-1707]]): a control's label (a button's, a toggle's, a link's, a menu item's, a tab's, a stepper's, a picker's) on more lines than in the reference, where it takes one. For that the driver lays the same run out in the reference beside it (a copy, whose elements have the same numbers). In a shipped locale only `wrapped`, `clipped`, `outside` and `truncated` mean something, as real words have no brackets: a test there asks for the rule it wants (`fs.filter((f) => f.rule == "wrapped")`). A body that sets its own `.locale(tag)` is in that language both times, so nothing is found.

**Cost.** A view that takes a string costs what it did: the generic functions build the same views. A message costs a closure, its catalog's lookup in the matcher's map and `Catalog.text` each rebuild; a catalog is parsed once a run. Measured on [[MYLA-1640]].

## Measurements

Natively, with the test font, in a window of 400 by 300 points at scale 2 (800 by 600 pixels), on the merged tree of round 9 (2026-12-03; `tests/ui/frame_bench.my`, `gallery_bench.my`, `scroll_bench.my`, `list_bench.my`; the spread of three to five runs):

| What | Time |
| --- | --- |
| The to-do example, a whole frame (body, matching, layout, a full paint) | 1.6–2.1 ms |
| … a frame after one toggle (rebuild, the damage painted) | 0.86–1.07 ms (0.58–0.68 ms before the controls' styles and focus ring; 0.83–0.89 ms before the canvas copy went); with the memo 0.56–0.58 ms, the rebuild 135–143 µs, against 1.29–1.73 ms and 473–681 µs before it on the same machine ([[MYLA-1379]], 2026-12-04, `04925351`) |
| The controls' gallery, a whole frame | 47 ms with the card's `.shadow()`, 5.8 ms without ([[MYLA-1218]]) |
| A page of every control, a whole frame | 10.6 ms |
| A wheel's notch in a scroll view of 200 rows: the rebuild (all the content is laid out, [[MYLA-1229]]) | 4.0–4.9 ms; with the memo (nothing measured again) 1.55–1.57 ms, against 6.2–9.3 ms before it on the same machine (2026-12-04, `04925351`) |
| … then its pixels moved and the strip painted (64,700 of 480,000 pixels) | 1.8–2.2 ms |
| … or the view painted whole | 2.7–3.3 ms |
| A list of 100,000 items: the first frame | 4.1–6.9 ms (one run of four: 11.7 ms) |
| … a wheel's notch (rebuild and paint) | median 1.7–2.1 ms, mean 1.7–2.3 ms |
| A drag's step over the gallery's card (240 by 260 points; the event, the rebuild, the picture placed, the damage painted: 221,000 of 480,000 pixels; `tests/ui/dnd_bench.my`, 2026-12-03, `843f70e`) | median 10.3–12.6 ms; the same frame painted whole 10.2–11.2 ms |
| A tree of 100,000 roots, three expanded (103,000 nodes shown): the first frame (`tests/ui/containers_bench.my`, 2026-12-03, `0c237a8`) | 15.7–21.3 ms |
| … a wheel's notch (the nodes listed again, the rows built, the damage painted) | median 6.2–6.8 ms |
| A split's divider dragged a step (a tree and a text) | median 0.72–0.88 ms |
| Opening a menu of six items over the gallery (the press, the rebuild, its damage painted; [[MYLA-1303]], `tests/ui/overlay_bench.my`, 2026-12-03) | best 7.8–8.1 ms, median 8.0–9.8 ms (22 ms with a shadow of radius 2 under the menu) |
| … closing it (Escape) | best 3.0–3.2 ms |
| A keystroke in a command palette of 500 commands (filter, rebuild, damage painted) | best 1.7–1.8 ms, median 3.1–3.2 ms |
| A menu's panel alone, 180 by 200 points, painted with a shadow of radius 2, and without | 16.2–16.4 ms, and 1.7–1.8 ms |

A drag's step costs what a whole frame does because a large picture's old and new places overlap and are painted as one rectangle, the source under it included; a picture painted once into an image and moved would cost less ([[MYLA-1351]]). A tree's notch is three times a list's: the nodes shown are listed again each rebuild ([[MYLA-1355]]).

**What a frame costs** depends on what it paints: a frame after a change paints only the damage (about 1 ms above), a whole frame paints every pixel. The reports' "1.2 ms a frame" and "45 ms" are both true: the first is a damaged frame (a toggle, a caret's blink, a row), the second a whole frame of the gallery, whose card's shadow alone is about 41 ms at scale 2 (std.draw blurs it with a Gaussian kernel per pixel of the box, [[MYLA-1218]]); a whole frame comes at the first frame, a resize and a theme change, and a damaged repaint that touches the card pays the shadow again.

The toggle's frame copied the window's canvas (1.9 MB) every frame: `frame()` took the painter out of the runtime to paint, and the copy shared its pixel buffer, so the first pixel written cloned it (30% of the frame's instructions under callgrind). It paints in place now. What is left is std.draw's rasterising (about 70% of the bench's instructions under callgrind, the styles' rounded shapes, lines and focus ring among them) and the layout's cache of answers ([[MYLA-1229]]).

Moving pixels is about a third cheaper than painting the view whole, not more, because `Canvas.scroll` itself costs about 1.5 ms for 800 by 600 pixels (a byte at a time in std.draw, [[MYLA-1225]]).

On 2026-12-04 (round 10, lane D; the same benches, natively, a noisy shared machine, best runs, before and after at `e6b4b0b5` and the lane's tip): std.draw's scroll, clear and opaque fills became block copies (`list.copy_within`, [[MYLA-1225]]) and a shadow is blurred only where its windows differ, its mask kept by the painter ([[MYLA-1218]]), every picture the same bytes. The to-do example's whole frame 3.7 ms before, 2.3 ms after (a toggle's frame 1.66 ms, 1.36 ms); the gallery's whole frame with the card's shadow 71.5 ms, 7.8 ms (without it 8.3 ms, 6.4 ms); a notch's pixels moved and the strip painted 2.7 ms, 0.7 ms, the view painted whole 2.2 ms, 1.1 ms; opening a menu over the gallery, best 9.5 ms after; a menu's panel with its shadow of radius 2 2.8 ms, without 0.85 ms (16.2 and 1.7 ms on 2026-12-03). The card's shadow the first time is 3.8 ms (2.7 ms the mask), from the kept mask 1.1 ms; the rest is the compiler's code for these loops ([[MYLA-1400]], [[MYLA-1401]]).

**genbeya_lite on this repository's board** (823 tasks, 1280 by 800 points at scale 2, natively; `myla run ../.. --bench=targets:40` in `examples/genbeya_lite/`, medians of 40 frames, two runs each, the library before round 10's lane L and after, on the same machine, 2026-12-04, `04925351`; [[MYLA-1379]]):

| What | Before | After |
| --- | --- | --- |
| The first frame | 141.0–230.8 ms | 134.8–142.1 ms |
| A wheel's notch in `done` (626 cards; the event, the rebuild, the paint) | 18.9–20.5 ms | 11.2–11.5 ms (the paint 6.7–6.9 ms, `Canvas.scroll` of 472 by 1520 pixels and a strip of 38,460) |
| A card selected by the arrow | 52.0–52.1 ms | 38.4–54.9 ms (the paint 25–44 ms: 1.31 million pixels, the task pane, std.draw's) |
| A keystroke in a 515-line task's source: the rebuild | 16.9–18.1 ms | 4.7–6.8 ms |
| … its paint (80,230 pixels) | 46.5–49.9 ms | 2.6–4.3 ms |

In instructions (callgrind): a notch's rebuild 77 M before, 20 M after; a keystroke's 67 M, 18 M; what is left of a rebuild is the matching (8 M: the views built again, a list's rows by the program's closures among them), placing every element (6 M) and comparing every node for the damage (2 M), which keeping the nodes of subtrees that didn't change would cut ([[MYLA-1393]]). Before, a keystroke's paint was a copy of the canvas: a disabled button's opacity is a layer, every layer of the window was begun and ended for each region painted, and std.draw's `end_layer` copies the canvas it composites onto ([[MYLA-1391]]); a layer apart from the region is now left out.

The list of 100,000 keeps 81 elements alive at most, the same as a list of 1,000 (`only_the_visible_rows_are_built` and `scrolling_builds_the_rows_that_come_in` in `tests/ui/list_test.my` assert it); its memory is the items (10.3 MB for 100,000 structs of an int, a string and a bool), 2.5 MB for the window and its first frame, and 1 MB more after 200 notches.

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

**The loop sleeps until a window event, a frame due or a post** ([[MYLA-1190]], D361, proposed). `run` takes the window's waker ([[Language/Standard-library/Window#wake-the-window-from-another-task]]) into the context, and every post to the inbox wakes it after sending: an action's message, a sender's (from a job, a task beside the run or an actor), a `perform`'s result and a job's end. The window's wait then ends with `Event.Wake`, and the loop drains the inbox as after any event; wakes that come before it looks are one `Wake`, and none is lost. Nothing turns while nothing happens: a frame is asked for only when something changed, and a program whose jobs run for seconds uses no CPU meanwhile (measured under Xvfb: a 6 s job, 0.000 s of CPU and about a dozen system calls a second, against 2 % and 1,400 a second when the loop asked for a frame each turn). A headless window never waits: once its events are used up the loop waits on the inbox while jobs run, and ends once none runs and the inbox is empty.

**Closing** ([[MYLA-1276]]). `Event.Close`, of the system's button or of a title bar's own ([[Architecture/UI/Title-bar]]), asks the last enabled `.on_window_close` drawn (`close_asks`); without one the run ends. `cx.close_window()` is a job without work, like `cx.announce`: it sets `Runtime.closing`, which the loop reads after it drained the inbox. The automation server's `close` ends the program without asking.

**The window's ground** is the `Window` colour of the theme the root view sets (`Runtime.root_theme`, [[MYLA-1244]]), past the title bar the library draws around it and the slots of a view with state; the frame's tint and the audits' contrast go by it too.

**In a web page** ([[MYLA-1146]], D345) the same loop runs unchanged, built for wasm32: `run` opens the page's canvas ([[Language/Standard-library/Window#on-each-system]]), and the loop's wait, the poller's `poll_oneoff`, suspends the whole program through the browser's promise integration (JSPI) until a DOM event, an animation frame or a timer, so the page goes on between events. Frames come from `requestAnimationFrame`. An idle counter cost the page's renderer about 5 ms of CPU a second in headless Chromium (2026-12-06), what the page itself costs; a focused text field's caret asked for a frame each animation frame while it blinked (before [[MYLA-1281]]; not measured again). `examples/ui_counter.my`, `ui_settings.my` and `ui_todo.my` run on the website's `/demos` page ([[Architecture/Website]]).

## Previews and the host

A function under `#preview` ([[Language/Attributes-and-testing#preview]], [[MYLA-1263]], the proposed D364) returns a `View` or a `ui.Preview`; `myla preview file.my` ([[MYLA-1264]], the proposed D365) shows one in an editor's panel ([[Project/Editor-plan#the-preview]]). Three pieces:

- **`Preview` erases a model** (`ui/preview.my`). `preview(model, deps)` returns a struct whose `run: async (Session) -> ()` is a closure made inside the generic function, so it calls `serve_model<S, M, D>` with the model's types while its own type names none: the host isn't generic. The closure captures the model and the dependencies by value; the loop it starts owns them from then on, as `run_on` owns its model. The plan's first idea, `async (Window) -> ()`, doesn't work as such: a window is a value, and a host can't inject events into the copy it handed over. So the `Session` carries a `task.Channel<Command>` (an event in points, a size, a theme, the tree, a redraw, quit) and a `task.Notifier`, the bell; the context's waker (D361) is made of the same notifier, so the loop sleeps on one thing and wakes for a command, a post to the inbox or a job's end alike. A plain view is hosted as `preview_view(v)`, a model with one message nobody sends; `preview_with(model, deps, first)` applies messages before the first frame.
- **The loop** (`serve_model`) is `run_on`'s, run by hand as the test driver runs it (the `Runtime`'s `event`, `drain`, `start_jobs`, `tick`, `frame`), on a headless window of the session's size whose clock is real time (`set_clock`). Each turn: the commands taken (an event injected into the window and its events applied at once, so a `tree` after a press sees the press; a theme replaces the painter and repaints all; a redraw marks the frame full), the inbox drained and the jobs started, the clock ticked, a frame painted if anything changed, shown as the window's picture and the union of its damage; then a wait on the bell, with a timeout when the clock wants a frame (`Runtime.wake`: a caret's blink, an indeterminate bar), without one otherwise. An idle preview uses no CPU (0.00 s in 3 s, measured); a focused field wakes twice a second for its caret.
- **The host** (`ui/host.my`) is what the program `myla preview` builds calls: the file with its entry point blanked and a generated `#main` that hands `ui.host.serve` the previews (as `Entry`s: name, the attribute's sizes, a function making the `Preview`) and the listing. `serve` picks the preview (`--only`), its size (the attribute's, else the `Preview`'s, else 320×240 points at scale 1, as `ui.test`), its font (`--font`, else the carried font, [[#fonts]]), writes `hello`, reads the lines already waiting (so a panel's theme and size count for the first frame), then runs the preview beside a task that reads the standard input a line at a time (`read_line_async`), turns each line into commands (`commands_of`) and rings the bell, and a task that ends the process when its parent, `myla preview`, has gone (a look at `/proc/self/stat` a second). Frames go out as PNG (level 1) in base64, the union of the damage: a toggle's is 46×30 pixels, 1.7 KB, 1.6 ms from the press; a whole 760×1040 picture 88 KB, about 100 ms (55 ms painting, 78 ms encoding). `myla preview` itself ([[selfhost/preview_cmd.my]]) builds into the run cache (D349, its own entry), runs the program on its standard input and output, and turns a runtime error on its stderr into the protocol's `error` line.

A preview's slots ([[#a-views-own-state]], D398) start at their initial values, as each session's runtime is new, and keep what the session's events write: the loop's `event` drains the slots' writes as the window's does (`tests/burn/test_preview.py`'s `SlotTests`, through the protocol; `tests/burn/data/preview/slots.my`). A preview of a view in another state passes that state as the view's initial value, so such a view takes it as a parameter. A model's preview can't pass a slot inside its `body` a value (the model has no field for it: that is the point of the slot), so `Preview.set_local(q, name, value)` starts one (D415 proposed, [[MYLA-1501]]): the preview keeps the starts (`Preview.slots`), the host hands them to `run`, and the loop, after `first`'s messages and before the first frame, finds each slot as the test driver's `set_local` does (`events.slot_around`: around the element the query finds, else inside it) and stores the value, rebuilding between them, so that a slot inside a layer an earlier start opened is found. A start that finds nothing is said on stderr; the preview goes on.

The protocol is the core of the automation server ([[#the-automation-server]]): the commands are the events a user makes, the answers what a user sees.

## The automation server

Any program's run can be driven from another process ([[MYLA-1282]], [[MYLA-1550]] to [[MYLA-1552]]; [[Project/GUI-plan/Testing-and-automation#5-end-to-end]]): `MYLA_UI_AUTOMATION=127.0.0.1:0` (a loopback address and a port, 0 for one the system picks) or `unix:PATH` turns on a server in the loop of `run_on` and `run_titled` (so of `run` and `run_with` too) that speaks protocol 2, JSON lines over the socket: [[Architecture/UI/Automation-protocol]] is its reference. `ui.launch(program, args)` is the client ([[Language/UI-library#the-built-program]]).

```mermaid
sequenceDiagram
    participant T as test (ui.launch)
    participant A as accepting task
    participant L as UI task (ui_loop)
    T->>A: {"press": {"by": "label", "text": "Add"}}
    A->>L: Request on a channel, then the window's waker
    Note over L: the inbox drained, the request done by TestApp.press,<br/>its jobs started, the frame painted and shown
    L->>T: {"ok": true}
```

- **In the loop, not beside it** (`lib/ui/automation.my`). `ui_loop` asks for the server as it starts (`automation.start`: one environment lookup; off, nothing else happens, and the loop is the one it was). On, the server listens, says where on stderr (`myla-ui-automation: listening on 127.0.0.1:40213`: how a launcher learns the port), and starts a task in the run's group that accepts a client, checks its `hello` (and the token of `MYLA_UI_AUTOMATION_TOKEN`), and turns each line into a request on a channel, waking the window with its waker as a post to the inbox does (D361). The loop serves the requests after it has drained the inbox and started the jobs, one at a time and in order: a request is done on the runtime and the window, the jobs it caused are started, the frame that followed is painted and shown (`present`), then the answer is written. The loop paints that frame itself, not `serve`: what is left of the request waits as the server's `after`, and `serve` is called again. An async function works on a copy of the state it is given, and the first pixel drawn with two holders of the canvas copies all of it ([[MYLA-2073]]). A request that waits (`settle`, `wait`, a real window's `advance`) stays the server's `pending` and is looked at again each turn; a task of the group wakes the window when its time runs out.
- **One connection, whatever carries it** ([[MYLA-2483]]). A client is an `any AsyncRead + AsyncWrite + Close` and what the server listens at an `any Door + Close` (`Door`: the next client, and the place the announcement names; TCP's and the Unix listener's impls). Another carrier is an impl of `Door` and an arm in `door_at`. Lines are `io.Buffered`'s with a limit of 1 MiB. Half a line at the connection's end is no request (`Buffered` gives it, `cut_off` tells): a client that dies while it writes does nothing by it.
- **Input goes to the runtime, not to the window.** The preview's loop injects events into its headless window; a real window takes no injected events (`inject` is the headless backend's), so the server gives them to the runtime as the in-process driver does, which works on both. Only a resize goes through a headless window (whose picture has to change size); a real window is resized by its user.
- **The actions are `TestApp`'s.** The loop wraps its runtime and window in a `TestApp` for the request (`driver`) and takes them back after, so `press`, `double_click`, `type_into`, `scroll`, `drag` (`dnd.my`'s) and the rest are the in-process driver's methods, event for event, the window being the loop's own (its clipboard too). Queries are `by.my`'s `Query`, which has a JSON form (`query_json`, `query_of`), matched by `matches` on `semantics_of` as the driver matches them; before an action its queries are checked to match one element each, which the pointer reaches (`TestApp.reach`; the driver would fail the process otherwise), and an answer says why not, with the tree. The client turns the tree's JSON back into `Semantic`s (`host.node_of`), so a remote `tree()` is `tree_text` of the same elements and prints what `TestApp.tree()` prints (`tests/ui_automation/todo_test.my` compares the two), and a remote `expect_picture` is `check_picture`.
- **A headless window waits.** Without the server a headless run ends when its events are used up and no job runs; with it the loop waits on the window's waker's notifier instead (a listener taken before it looks, so that no wake is lost), and the run ends at `close` or when the client goes away. A real window waits for its events as it always does, the server's wakes among them.
- **Time.** A headless window's frame clock is virtual (`Clock.Virtual`: a frame moves it 1/60 s), so `advance(ms)` moves it at once and paints: a caret's blink and an indeterminate bar follow it, as with the driver's `advance`. A real window's clock is the system's, so `advance` waits that long before it answers. Jobs run in real time either way, as in the program, which is why `settle` has a limit (a job that never ends, as Genbeya Lite's look at the files on disk, never settles) and `wait` waits for what a test expects to see.
- **Security.** It listens on loopback or a Unix socket only: any other address in the variable is refused with a line on stderr and the run goes on without the server. A loopback port is open to every user of the machine, so a client must give the token when one is set, which `ui.launch` always does (a fresh UUID). The model and the messages aren't reachable: only what a user sees and does.
- **Recording.** `MYLA_UI_RECORD=PATH` writes the window events the loop takes (`automation.Recorder`, a line an event in std.window's text form), which `MYLA_WINDOW_EVENTS` replays in a headless window: a session in the real window becomes a file a test replays through `ui.launch` ([[MYLA-1553]]; [[Architecture/UI/Automation-protocol#recording]]). `MYLA_UI_RECORD_REQUESTS=PATH` records a session as the protocol's requests by query instead (`record.my`'s `Scribe`, [[MYLA-1556]]): the loop hands it each event with the semantic tree before it, and it groups them into actions on elements (a press's down and up a `press`, a second within `CLICK_NS` a `double_click`, a press moved past the drag's slop a `drag` to what is under the release, text into the field a press focused a `type_into`, keys protocol 1's `key`), each after a `wait` for its element. An element's query is its id, else its label, else its label or role within the nearest element around it that has a query of its own, each checked to find that element alone; the element is the one on top under the pointer, or the next one out up to what takes the press (`hit`). An element nothing finds alone is pressed at the point (protocol 1's `pointer`), which replays at the recording's size only. `RemoteApp.replay(path)` sends a recording's requests; `record.test_source` prints one as a Myla test.
- **One window.** lib/ui has one window a run, so `windows` lists one; several runs at once in one program would each serve on a port of their own.
- **The client** (`lib/ui/remote.my`) starts the program with `MYLA_UI_AUTOMATION=127.0.0.1:0`, the token and `MYLA_WINDOW=headless` (unless `window: true`), its stdout and stderr piped, reads stderr up to the server's line, connects (`std.net`), says `hello`, and offers the driver's calls as async methods, each a request and its answer within `answer_ms`. The program's output is read whenever it has some (a full pipe would block it) and kept: `stderr()`, `stdout()`. A call that fails kills the program, then fails the test with its stderr; `close()` closes the window and gives the exit status. A test process that dies closes its connection, which ends the program: no program is left behind.

**Measured** (2026-12-09, lane X, natively, the to-do list headless at 400×300): a `press` answered in 3.8 ms, a `tree` in 0.3 ms, a screenshot (encoding the whole window as PNG, level 1) in 6.4 ms; Genbeya Lite at 1920×900, a card's drag in 55 to 78 ms and its screenshot in 130 ms. Off, the loop's cost is the same: 400 keystrokes into the to-do list's field through `run_on`'s loop (the server and the recorder in it) took 73.8 to 76.1 ms before and 73.4 to 76.4 ms after, and in a noisier second round 75.0 to 80.4 ms before and 76.6 to 79.3 ms after (best of seven, three runs each, compared against the same binary of before). The code is in every lib/ui program: the to-do list's binary grew by 189 KB (1.92 to 2.11 MB, mostly std.net and the PNG encoder it didn't use before), Genbeya Lite's by 127 KB (3.14 to 3.27 MB, unchecked builds).

**Platforms.** Linux x86-64 and aarch64 (std.net's TCP and Unix sockets), x86-64 Windows (TCP over Winsock; no Unix sockets in std.net there): the end-to-end tests pass natively on x86-64 Linux, under qemu for aarch64 and under Wine for Windows (`tests/burn/test_ui_automation.py`, which `scripts/test-target.py` runs for each target); CI's native Windows and aarch64 runners run it as a host suite too (not run natively on Windows here). On wasm32 (WASI preview 1) there are no sockets and no processes: a program says `not served` and runs on, and the end-to-end tests are skipped with that reason.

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
- An action of the pointer on an element fails when the pointer doesn't reach the element's centre ([[MYLA-1642]], `ui/aim.my`): the point lies outside the window or a clip around the element, a view drawn over it takes the pointer there, a layer (a dialog, a popover, a menu) is open over it, or, for a press, a scroll bar, a divider or the window's resizing edge is there. The message names the element and what is in the way. A view under or around the element that takes the pointer in its place (a button and its text) isn't in the way, and a drag out of a popover may drop outside it. `press_at(x, y)` presses a point whatever is there. Views that are painted over an element but take no input aren't seen: the pointer goes through them.
- `settle()` runs the jobs `update` returned and applies the messages they post, until none runs and the inbox is empty; jobs run only there (D355, proposed), so a test decides when work happens. `settle_for(n)` stops after `n` messages, for a model whose jobs never end, and `post(m)` applies a message without a job ([[MYLA-1241]]). `advance(ms)` moves the test's frame clock and paints a frame: a caret's blink and an indeterminate progress bar follow it (no model reads time yet).
- A test app has no window: it works the run's state (`Runtime`) directly, the events it makes are the ones a window gives (`PointerMove`, `PointerButton`, `Key`, `Text`, `Scroll`), at the size and scale it was given (`.size(w, h)`, `.scale(k)`, `.theme(t)`).
- The same calls against the built program in a process of its own: `ui.launch` ([[#the-automation-server]]).
- `tree()` is the semantic tree as text; `expect_picture(path)` compares the picture with the PNG at `path` (from the folder of the test's file, `beside_test`, by std.test's `file()`: [[MYLA-1277]]; an absolute path as it is), writes `<path>.new.png` and a difference picture `<path>.diff.png` when they differ or it is missing, and accepts with `MYLA_PIN_PICTURES=1`. Pictures are compared natively (`myla test --native`); under the interpreter tests compare trees and boxes.


A view's own state ([[#a-views-own-state]]) isn't in `app.model()`. A test reads its effect in the semantic tree first; `app.local<T>(q, name)` reads the slot `name` around the element `q` finds (the nearest slot of that name enclosing it, through `Semantic.node` and the nodes' parents), else the first inside it, decoded as a `T` (its initial value until a write; None for none), and `app.set_local(q, name, v)` sets it as a write would, the views matched again without `body` (D398, [[MYLA-1475]]; `tests/ui/local_test.my`).
## What it doesn't do yet

A list's sections ([[MYLA-1444]]) and sticky headers ([[MYLA-1445]]), formats other than text on the clipboard, X11's `PRIMARY` ([[MYLA-1456]]), right-to-left text ([[MYLA-1650]], [[MYLA-1651]]). See the tasks for what each step left.
