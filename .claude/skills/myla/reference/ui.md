# lib/ui: writing a program with a window

Read from `lib/ui/` at `73b8fc72` (2026-12-03, round 9's core). The guide is `docs/Tutorial/Building-a-user-interface.md`, every public item `docs/Language/UI-library.md`, the design `docs/Architecture/UI.md`; whole programs are `examples/ui_*.my`.

## The skeleton

A model (a struct), its messages (an enum), `impl Model<Msg, Deps> for M` with `update` and `body`. `update` changes the model and returns jobs (never waits); `body` builds a `View` from it. `import ui` is the facade; in a checkout pass `--stdlib lib` to every `build/myla` command when `lib/ui` changed since the bootstrap.

```myla
import ui
from ui import by, Model, Context, Job, View, vstack, hstack, text, button, text_field

enum Msg {
    Add
    Draft(str)
}

struct Tally {
    names: [str],
    draft: str,
}

impl Model<Msg, ()> for Tally {
    fun update(var self, msg: Msg, cx: Context<Msg, ()>) -> [Job] {
        match msg {
            Draft(s) => { self.draft = s }
            Add => {
                self.names.push(self.draft)
                self.draft = ""
            }
        }
        return []
    }

    fun body(self, cx: Context<Msg, ()>) -> View {
        return vstack(spacing: 8, alignment: .Leading) {
            hstack {
                text_field("Name", cx.bind(self.draft, Msg.Draft))
                    .id("name")
                button("Add", cx.send(.Add))
                    .disabled(self.draft.len() == 0)
            }
            for n in self.names {
                text(n)
            }
            text(f"{self.names.len()} names")
                .font(.Caption)
                .foreground(.SecondaryText)
        }
        .padding(16)
    }
}

#main
async fun main() {
    // the test driver; a real window is `await ui.run(Tally { … }, ())`
    var app = ui.test(Tally { names: [], draft: "" }, ())
    await app.type_into(by.id("name"), "Ada")
    await app.press(by.label("Add"))
    print(app.model().names.len())
    print(app.exists(by.text("1 names")))
}
// output:
// 1
// true
```

To open a window: `match await ui.run_with(model, deps, ui.options().title("T").size(400, 300), []) { Ok(end) => …, Err(e) => … }` (the last argument the first messages; or `ui.run(model, deps)`). `build/myla run app.my --stdlib lib` builds and runs it; `build/myla interp` paints every frame interpreted (seconds a frame).

## Views and modifiers

| Kind | Calls |
| --- | --- |
| Leaves | `text(s)`, `image(img)` (`.resizable(.Fit)`, `.Fill`, `.Stretch`), `rectangle()`, `rounded(r)`, `capsule()`, `circle()`, `spacer(min: 0)`, `divider()`, `empty()` |
| Containers (children last: a trailing block collects them) | `vstack(spacing: 8, alignment: .Leading) { … }` (`HAlign`), `hstack(spacing:, alignment: .Top) { … }` (`VAlign`), `zstack(alignment: .Center) { … }` (`Alignment`), `group { … }`, `for_each(items, (it) => it.id) { (it) => row(it) }`, `with_env((env) => view)`, `vstack(children: views)` for a list; `scroll_view(axes: .Vertical) { … }` (wheel, keys, bar; `.scroll_to(id)`), `list(items, (it) => it.id) { (it) => row(it) }.row_height(32).separators().selection(cx.bind(self.sel, Msg.Sel))` (only the visible rows built; selection by key text, `.selections` for `[str]`; rows of their own heights: `.row_height(estimated: 48)`, each measured as it is built; `.scroll_to(key)`; letters typed select the next row whose first text, or `.accessibility_label`, starts with them), `sections(days, (d) => d.date, (d) => d.mails, (m) => m.id, (d) => section_header(d.name)) { (m) => row(m) }` (a list in groups: id, items, item key, header, row; headers aren't selectable and stay at the top, `.sticky_headers(false)`; as high as the rows unless `.row_height(estimated:)`; `.scroll_to("section:" + id)`; `.reorderable_in_sections(on_move: (key, section, index) => …)`), `grid(columns: 3) { … }` (every cell built), `grid_list(items, (it) => it.id, 3) { (it) => cell(it) }` (a list with 3 cells a row, only the visible ones built); `hstack(alignment: .FirstBaseline)` (text of several sizes on one line; `.baseline(at: 12)` for a view of your own) |
| Panes | `split(axis: .Horizontal, at: 220.0, keep: .Leading) { sidebar; detail }` (a divider the pointer and the arrows move; a pane's minimum is its own `.frame(min_width:)`, whatever is inside; `.split_position(cx.bind(self.w, Msg.W))`, else the element keeps it; `SplitKeep.Ratio` makes `at` a proportion), `tabs(selection: cx.bind(self.page, Msg.Page)) { tab(Page.A, "A") { view_a } }` (only the selected tab's content is built; `T: Eq`), `tree(roots, (n) => n.kids, (n) => n.id) { (n) => text(n.name) }` (a list: `.selection`, `.row_height` apply; `.expansion(cx.bind(self.open, Msg.Open))` for the keys expanded, else the element keeps them) |
| Drag and drop | `v.draggable("task", t.id)` (a kind and a text: the payload is no typed value, and no name: a test finds the source by `by.payload(t.id)`, `.accessibility_label` names it), `v.drop_target(accepts: (p) => p.kind == "task", on_drop: (p, at) => cx.send(Msg.Move(p.text, col)))` (`at.x`, `at.y` in the target; `at.index` with a list inside, in `at.section` when it is `sections`), `list(…).reorderable(on_move: (key, to) => cx.send(Msg.Move(key, to)), kind: "row")`; key draggables made in a loop (`.key(id)`); custom looks `drag_source(kind, text) { (s: DragState) => … }`, `drop_zone(accepts, on_drop) { (s: DropState) => … }` (`s.payload` is what is dragged); a list with `.selections` keeps them while one is dragged: move the model's selection |
| Controls | `button(label, cx.send(.Msg))`, `button_view(view, action)`, `toggle(label, cx.bind(self.on, Msg.On))`, `text_field(placeholder, cx.bind(self.s, Msg.S))`, `slider(cx.bind(self.x, Msg.X), min: 0.0, max: 100.0)` (float; no step: round in `update`), `checkbox(label, b)`, `secure_field(placeholder, b)`, `stepper(label, cx.bind(self.n, Msg.N), min: 0, max: 9)`, `picker(label, cx.bind(self.size, Msg.Size), choices, (c) => title)`, `progress(0.6, label: "Loading")`, `progress_indeterminate()`, `label(title, icon: v)`, `link(title, action)`, `disclosure("Details") { text("…") }` (a title that shows and hides its block, its own state; `open: true` at first; `disclosure_view(label_view, cx.bind(self.open, Msg.Open)) { … }` where the program sets it; closed, its views don't exist); styles `.toggle_style(checkbox_toggle)` and the like (a `fun f(s: ToggleState) -> View`) |
| Text (MYLA-1302, MYLA-1306) | `text_editor(cx.bind(self.notes, Msg.Notes), placeholder: "…")` (many lines; `.wraps(false)`, `.line_numbers()`, `.monospaced()`, `.read_only()`, `.keeps_indent(false)`, `.text_editor_style(f)`; Escape then Tab leaves it, its Tab indents; ctrl+z/ctrl+shift+z; role `TextArea`, a child `caret "line:col"`), `rich_text([span("a").bold(), span("b").italic().link("t")], on_link: (t) => cx.send(.Open(t)))` (`Span` methods `bold`, `italic`, `monospaced`, `code` (ligatures), `font(.Title)`, `color(c)`, `background(c)`, `strike`, `underline`, `link(target)`, `link(target, link_look().color(c).strike().tooltip("why"))`; bold and italic the family's faces where it has them, else synthesized), `markdown(source, on_link:, on_tick:, link_style: (target) => link_look(), anchor: "keys")` (a page that scrolls and builds only what shows, parsed once a source; `on_tick(line)` from a task box; links to its own headings and `[TOC]` scroll by themselves, `anchor` scrolls to a heading each time it changes), `measured_rows(count, key, estimate, build)` |
| Wrapping modifiers (in order written) | `.padding(8)`, `.padding(h: 12, v: 4)`, `.frame(width: 120, height: 40, max_width: INFINITY, alignment: .Leading)`, `.fill(alignment: .TopLeading)`, `.fill_width()`, `.background(.Surface)`, `.border(.Border, width: 1)`, `.corner_radius(8)`, `.shadow()`, `.opacity(0.5)`, `.clipped()`, `.offset(x: 2)`, `.hidden()` |
| Inherited modifiers | `.font(.Title)` (`LargeTitle Title Headline Body Callout Caption`, `Font.Size(n)`), `.bold()` (`Headline` is bold by itself: `t.weight.headline`), `.foreground(.Danger)` (`Window Surface Control Text SecondaryText Accent OnAccent Border Separator Danger Success Shadow Clear`, `Color.Rgb(r, g, b)`), `.disabled(cond)`, `.line_limit(n)`, `.button_style(plain)` (or a `fun f(s: ButtonState) -> View`), `.theme(dark())`, `.environment(name, value)`, `.environment_value(name, v)` with `e.value<T>(name)`, `.ligatures(false)` (code takes the face's ligatures by default) |
| Attributes | `.id("save")` (for `by.id`), `.key(k)`, `.on_tap(action)`, `.on_double_click(action)` (500 ms on the frame clock, 4 points), `.cursor(.Crosshair)` (std.window's `Cursor`), `.layout_priority(n)`, `.on_submit(action)` (Enter in a field inside), `.focused(cx.bind(self.editing, Msg.Edit))`, `.on_focus_change((on) => action)`, `.on_window_close(action, enabled: self.unsaved)` (the close button asks; `return [cx.close_window()]` closes) |
| Animation (`lib/ui/motion.my`, `docs/Architecture/UI/Animation.md`) | `with_animation(.EaseOut(0.2), action)` or with a block in a `view`, `b.animation()` on a binding, `return [cx.animate()]` from `update`, `.animation(.Default, value: v)` on a view (`v: Hash`); `.transition(.Slide(.Top))`, `.Opacity`, `.Offset(x, y)`, `.Instant`; curves `Default`, `Linear(s)`, `EaseIn(s)`, `EaseOut(s)`, `EaseInOut(s)`, `Spring(s, bounce)`, `After(s, a)`, seconds as floats. `ui.test` shows the end at once unless `.motion(.Full)`, then `advance(ms)` steps; headless runs too (`MYLA_UI_MOTION=full`) |
| Text selection and the clipboard (MYLA-1215, MYLA-1216, MYLA-1333) | fields and editors: ctrl+c/x/v, a double click a word, a triple click the line, their own context menu (a program's `.context_menu` around them replaces it); `rich_text`/`markdown` select with the pointer (across a page's paragraphs, rows not built included) and copy, `.selectable(false)` off; plain `text` doesn't unless `text(s).selectable()`; `with_env((e) => menu_button("Edit") { menu_from(edit_commands(e)) })`, `with_env((e) => item("Copy id", copy_action(e, id)))`; `ui.options().system_frame()` keeps the system's frame (else it takes the theme's colours) |
| A title bar of the program's own (MYLA-1431) | `ui.options().title_bar(.Drawn)` (the library's bar above the body) or `.Own` (the body holds `title_bar { … }`: its children, then the window's buttons; without children the title); `window_title()`, `window_buttons()`, `window_button(.Close)`, `.moves_window()` on any view; `with_env((e) => … e.window.active, .maximized, .title, .framed …)`, `e.window.request(.Minimize)` an `Action`; styles `.title_bar_style(f)`, `.window_button_style(f)`; tests: `ui.test(…).title_bar(.Own, title: "T")`, `app.window_requests() == [.Move, .Close]` (`from std.window import WindowRequest`); a window opened by hand: `window.open(t, w, h, framed: false)` |
| Overlays (MYLA-1303; open while a binding is true, closed by setting it false) | `.popover(is_presented: b, placement: .Below) { … }` (`takes_focus: false`: completions under a field, which keeps the focus and the typing; Up/Down pick a button or `item` in it, Enter takes it, a press elsewhere closes it and goes on), `.dialog(is_presented: b) { … }`, `.sheet(is_presented: b) { … }`, `.alert("Title", "Message", is_presented: b) { alert_button("Cancel", a, role: .Cancel); alert_button("Delete", a, role: .Destructive) }` (`ButtonRole`: `Normal Default Cancel Destructive`; Enter the default, Escape the cancel), `.tooltip("text")` (after 600 ms on the frame clock) |
| Menus (open by themselves) | `menu_button("File") { item("New", a).shortcut("ctrl+n"); separator(); item("Lock", a).disabled(); item("Wrap", a).checked(on); submenu("Export") { … } }`, `.context_menu() { … }` (**with `()`**: `.context_menu { }` is a parse error), `.context_menu_of(() => [item(…), …])` (made when it opens, for a list's rows; its items' shortcuts are only shown), looks `.menu_item_style(f)`, `.palette_row_style(f)`, `.panel_style(f)`, `.picker_style(menu_picker)` |
| Shortcuts and commands | `.shortcut("ctrl+s", action)` (`cmd+` is ctrl on Linux and Windows; a focused text field keeps its own keys), `.focused_shortcut("escape", a)` (only while the focus is inside the view, before all others and before a dialog's Escape), `.commands(list)`, `command(id, title, action).shortcut("ctrl+o").enabled(b)`, `menu_from(list)`, `.command_palette(is_presented: b, commands: list)` |
| A view's own state, declared (D419 to D426) | `view disclosure(title: str, content: View) { state open = false  body { vstack { button(if open { "v " + title } else { "> " + title }) { open = !open }; if open { content } } } }` (members one per line): `state f = initial` (`state f: [str] = []` where the value says no type; `T: ToJson + FromJson`; a parameter can't share its name), reads as a plain name in `body` and helper `fun`s beside it; changed only in an **action block**, `action { … }` or a trailing block where an `Action` is expected (`button("+") { n += 1 }`, `.on_tap { … }`, `alert_button("Yes", role: .Default) { … }`), which runs when it fires: its assignments (`=`, `+=`, `form.title = …`, `log.push(x)`) are one write, then its `Action` statements fire in order (their arguments evaluated where they stand); `$f`/`$form.title` is a `Binding` to a field (`text_field("Name", $name)`, `is_presented: $asking`); `key expr` keys the state by the parameters; assigning state in `body` is an error. A view is called like a function (`disclosure("More", text("…"))`); it lowers to `local` below |
| A view's own state, by hand (MYLA-1474, D390) | `local("open", false) { (open) => button(if open.value { "Less" } else { "More" }, open.set(!open.value)) }`: a slot its element keeps (`T: ToJson + FromJson`: scalars, `str`, lists, `#derive(Json)` types; no tuples, no functions); a write re-matches without `update` or `body`; gone with its element (another `.key(k)` resets it, a list's row scrolled away forgets it); state the program reads or sets stays in the model. For a one-off flag in a function |
| Context | `cx.send(m)` an `Action`; `cx.bind(value, Msg.Variant)` a `Binding`; `cx.sender(Msg.V)` a `Sender` (`await s.post(x)`; `T` from the variant); `cx.perform(async () => await f(), Msg.Done)` a job posting its result (`key: "tick"` replaces the one running); `cx.close_window()`; `job(f)`, `keyed_job(key, f)`; `cx.deps` the dependencies |

Sizes are whole points (`int`). A size that must hold text is made of the font's metrics, not a number tuned for one font (MYLA-1420): `with_env((e) => list(…).row_height(e.text_height(.Callout, lines: 2) + 30))`, `e.text_width("Filter by id")`; a list's rows by default are a body line and 15 points. `.background(.Surface).corner_radius(8)` rounds the background; `.padding(8).background(…)` puts it behind the padding.

## Fonts

A program that names no font draws with the font the tools carry: Myla Mono (`ui.fonts`, a subset of Monaspace Neon in `lib/ui/mylamono.my`): monospaced, real bold, italic and bold italic, Vietnamese, Greek and Cyrillic, ligatures in code (Markdown's code, `span(..).code()`, a monospaced editor). Its bold and italic faces are decoded when first needed: `tf.face(1)` or `carried().unpacked()` where a test wants them (`tf.bold` is None until then). Another font: `ui.options().font_file(path)`, `.face(f, bold: b)`, `.font_family("DejaVu Sans")`, or a whole typeface, `.typeface(tf)`; `scripts/gen_ui_font.py --family firacode --out firacode.my` makes a module of Fira Code. `ui.test` keeps the test font (sizes in layout tests); pinned pictures use `.typeface(ui.carried())`. A theme names families (`t.family.text`, `t.family.code`; `ui.options().named_font("Prose", tf)` for one the program brings). A character the font lacks is drawn with an installed font, looked for when it first shows, in a shown window only; `.font_folders([...])` says where (tests: nowhere without it), `tf.with_fallback([f])` puts a program's own font behind (a page has no other).

## The driver (`ui.test(model, deps)`)

`.size(w, h)`, `.scale(k)`, `.theme(t)`; `.font_file(path)`/`.face(f)`; `await app.press(q)` (it and every pointer action fail when the element's centre is out of the window, scrolled away, covered or behind an open layer: `.size(…)`, `act(q, .ScrollIntoView)`; `press_at(x, y)` presses a point whatever is there, such as outside a menu), `type_into(q, s)`, `compose("tiê")` then `commit("tiến")` (an input method: shown underlined, `Semantic.composing`, not in `value` until typed), `key(ui.Key.Tab)`, `hover(q)`, `secondary_press(q)` (a context menu), `shortcut_conflicts()`, `press_and_hold(q)`/`release()`, `double_click(q)`, `triple_click(q)`, `pointer_drag(x0, y0, x1, y1, steps: 4, n: 1, shift: false)` (points; presses at one clock time count as a double click: `advance(600)` between separate ones), `selection(q)`/`selected_text(q)`, `rich_selection()`, `await clipboard()`/`set_clipboard(t)`, `b.share_clipboard(a.clipboard_window())`, `cursor()`, `scroll(q, dx, dy)`, `send(event)`; `drag(from_q, to_q)`, `drag_to_index(from_q, list_q, i)`, `drag_over(…)` then `drop_held()` (a picture mid-drag); `app.state<T>(q, "field")` (an `Option<T>`: a field of the nearest `view`'s state around, else inside, what `q` finds; `"view_name.field"` to name the view) and `app.set_state(q, "field", v)`, `app.local<T>(q, "open")` and `app.set_local(q, "open", true)` for a `local` slot by name (`Preview.set_state`/`set_local` likewise); `settle()` runs jobs (they run only there) until none runs, `settle_for(5)` until they sent 5 messages (a ticking clock), `post(msg)` applies one; `is_closed()`; `app.model()`, `tree()` (`button "Save" #save [disabled, focused]`), `find(q)` (exactly one, else a failure with the tree; a `Semantic` with `label`, `value`, `rect`, `disabled`, `focused`, `pressed`, `hovered`), `count(q)`, `exists(q)`, `picture()`, `expect_picture(path)` (natively; `MYLA_PIN_PICTURES=1` accepts). Queries: `by.id`, `by.label` (a button's whole text content, a field's placeholder, a menu item's title), `by.text` (a text, or a field's value), `by.role(ui.Role.Button)` (overlays: `Menu`, `MenuItem`, `Dialog`, `Tooltip`, at the tree's top level), `by.within(outer, inner)`. `#test` of `update` alone: `let cx: Context<Msg, ()> = context_for_tests()`. An editor's state for a test: `app.rt.ui.scroll.text.areas` (`AreaState`: `lines`, `caret`, `anchor` as `Pos { line, at }`, `text_x`, `text_y`, `row`), after `app.fresh()`.

## Previews (MYLA-1263, MYLA-1264)

`#preview` on a parameterless, non-generic, non-async function returning `View` or `ui.Preview` (lib/ui's by identity: a program's own `View` is refused); optional `("Title", width: 380, height: 520, scale: 2)`. `ui.preview(model, deps)` (whole app loop), `ui.preview_with(model, deps, first)`, `ui.preview_view(v)`; `.theme(t)` (then the panel's theme picker is ignored), `.size(w, h)`, `.scale(k)` (the attribute's sizes win; default 320×240 at 1). Only the entry file's count; `myla run`/`test` ignore them, a test may call one. `build/myla preview file.my --list --stdlib lib` lists them; `build/myla preview file.my --only name --font tests/burn/data/images/fonts/MylaTestSans.ttf --stdlib lib` serves one on stdin/stdout (protocol 1 on `docs/Project/Editor-plan.md`; host `lib/ui/host.my`, loop `lib/ui/preview.my`'s `serve_model`, tests `tests/burn/test_preview.py`, `tests/ui/preview_test.my`). Without `--font` the font the tools carry is used (Fira Code, as `ui.run` draws), so pictures match `ui.test(…).typeface(ui.carried())`'s; `ui.test` alone draws with the test font.

## Mistakes made writing the examples

1. **`self = defaults()` in `update`** is `cannot reassign 'self'` (a struct's `var self` changes fields): reset field by field.
2. **A model with `deps`** is tested with `let cx: Context<Msg, Store> = context_with(store)` (`context_for_tests()` has none).
3. **An actor in `deps` needs `await`** in a test too: `assert(await shelf.count() == 3)`, not `shelf.count()`.
4. **Counting Tabs** in a scripted headless run (`window.headless`, `w.inject`, `run_on`): disabled controls aren't in the focus order, a row added by an earlier key shifts the rest, Tab wraps. Prefer `ui.test` with `by.id` for anything but an example's printed line.
5. **`from` is a keyword**: a parameter or variable named `from` is a parse error (`expected variable name, found 'from'`); write `source`, `was`.
6. **A view helper in `examples/`** that returns a `View` needs no `#test` case (it has no `Eq`): the example's `ui.test` functions cover it. Any other function that returns a value needs a case or a `#test` function that calls it.

Also: `.theme(dark())` on the root view colours the window's background too. A job whose message asks for the next job (a ticking clock) never lets `settle()` return: `settle_for(n)`. Functions that return a `View` can't have `#test(args)[expected]` (no `Eq`): test them through `ui.test`.
