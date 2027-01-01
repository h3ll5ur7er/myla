# Automation protocol

The protocol of lib/ui's automation server, version 2 ([[MYLA-1282]], [[MYLA-1550]]; how it is built: [[Architecture/UI#the-automation-server]]). Version 1 is `myla preview`'s ([[Project/Editor-plan#myla-preview]], `lib/ui/host.my`); version 2 takes its lines as they are and keeps its answers' shapes, and adds requests on elements, waits, the clock and a screenshot. The client in Myla is `ui.launch` ([[Language/UI-library#the-built-program]]); `tests/burn/test_ui_automation.py` speaks it from Python.

[TOC]

## Turning it on

| Variable | Means |
| --- | --- |
| `MYLA_UI_AUTOMATION=HOST:PORT` | Listen on TCP at a loopback address: `127.0.0.1` (any `127.x.y.z`), `[::1]`, or `localhost` (127.0.0.1). Port 0: one the system picks |
| `MYLA_UI_AUTOMATION=unix:PATH` | Listen on a Unix-domain socket at `PATH` (Linux; the file is removed when the run ends). Not on Windows, whose std.net has none |
| unset or empty | No server: one environment lookup a run, nothing else |
| `MYLA_UI_AUTOMATION_TOKEN=SECRET` | A client's `hello` must carry `SECRET` |

Anything else (`0.0.0.0:0`, another machine's address, a name) is refused: the server never listens on another interface. The program says where it listens, or why not, in one line on its standard error as its run starts, before its first frame:

```text
myla-ui-automation: listening on 127.0.0.1:40213
myla-ui-automation: listening on unix:/tmp/app.sock
myla-ui-automation: not served: 0.0.0.0:0 is not a loopback address (the server listens on loopback or a Unix socket only)
myla-ui-automation: not served: no listening on 127.0.0.1:0: unsupported (Unsupported)
```

That line is how a launcher learns the port. A run that isn't served goes on without the server (wasm32 has no sockets: the last line). Each run of a program (each `ui.run`, `run_with`, `run_on`, `run_titled`) serves; the environment is inherited by the program's children, which serve too if they are lib/ui programs.

**Security.** Loopback is reachable by every user of the machine, and a Unix socket by whoever can reach its file: a client that connects can do anything the window's user can. Set a token whenever the machine is shared (`ui.launch` always sets a fresh one); a Unix socket in a directory only you can enter is private without one. Nothing else (the model, the program's messages, the files) is exposed: only what a user could see and do.

## The session

One client at a time, one JSON object a line (UTF-8, `\n`, a line at most 1 MiB), one answer line for each request, in order. The client speaks first:

```json
{"hello": {"protocol": 2, "token": "SECRET"}}
{"hello": {"protocol": 2, "windows": [{"id": 0, "title": "To do", "width": 400, "height": 300, "scale": 1.0, "headless": true}]}}
```

A first line that isn't a `hello`, a wrong token, another protocol, or no line in ten seconds (so that a client that says nothing can't hold the server) is answered `{"error": …}` and the connection closed; the program goes on and waits for another client. Once a session has started, its end (the client closed the connection, or died) is `close`: the program's window closes and its run ends, so a test that fails takes its program with it.

Requests are served one at a time by the UI task, after the program's own messages: a request is done, the jobs it started are started, the frame that followed is painted and shown, and then it is answered. A request that waits (`settle`, `wait`, a real window's `advance`) holds the ones after it until it is answered.

## Queries

An element is found the way the in-process driver finds it (`by.my`), in the semantic tree:

| Query | Matches |
| --- | --- |
| `{"by": "id", "text": "save"}` | The element the program named `.id("save")` |
| `{"by": "label", "text": "+"}` | An element whose label is `+`: a button's or a toggle's text, a field's placeholder, a text |
| `{"by": "text", "text": "3 left"}` | A text showing `3 left`, or a field holding it |
| `{"by": "role", "role": "Button"}` | An element of the role (a `Role`'s name: `Button`, `Toggle`, `TextField`, `List`, `Row`, …) |
| `{"by": "message", "message": {"domain": "ui", "key": "copy", "args": []}}`, `{"by": "message_key", "text": "ui:copy"}` | The element whose label came from that message, in any language (its arguments too; `message_key` whatever they are: [[MYLA-1636]]) |
| `{"by": "payload", "text": "1"}` | The drag source that carries `1` (`.draggable(kind, "1")`, [[MYLA-1670]]) |
| `{…, "within": Q}` | What the query matches inside an element `Q` matches |

An action's query must match exactly one element; otherwise the answer is an error with the tree, and nothing is done.

## Requests

| Request | Does | Answer |
| --- | --- | --- |
| `{"tree": true}` | | `{"tree": {"nodes": [N, …]}}` |
| `{"find": Q}` | Every element `Q` matches | `{"found": {"nodes": [N, …]}}` (maybe none) |
| `{"press": Q}`, `{"double_click": Q}`, `{"triple_click": Q}`, `{"secondary_press": Q}`, `{"hover": Q}`, `{"press_and_hold": Q}` | The in-process driver's action of that name at the element's centre. Where the pointer doesn't reach the element there (it is outside the window, scrolled away, covered by another view or behind an open layer) the answer is an error naming what is in the way, with the tree, and nothing is done ([[MYLA-1642]]); so for `type_into` and `scroll` | `{"ok": true}` |
| `{"release": true}` | The pointer let go | `{"ok": true}` |
| `{"type_into": Q, "text": "Tea"}` | The element pressed (so focused), then the text typed | `{"ok": true}` |
| `{"compose": "tiê", "caret": 4, "target": [0, 0], "keep": true}` | What an input method composes, shown in the focused field and not typed yet ([[MYLA-1871]]); all but the text may be left out (the caret at its end, no part being converted, typed when something interrupts it); `""` ends it. `{"text": …}` types what it comes to | `{"ok": true}` |
| `{"scroll": Q, "dx": 0, "dy": -3}` | A wheel's steps over the element | `{"ok": true}` |
| `{"drag": Q, "to": Q2}` | The element dragged to `Q2`'s centre and dropped. The pointer must reach both centres, else an error, as for `press` ([[MYLA-1555]]) | `{"ok": true}` |
| `{"settle": true, "timeout": 5000}` | Until no job runs and nothing is left to paint, at most `timeout` ms (5000 without) | `{"settled": true}`, or `{"settled": false, "jobs": 1}` at the timeout: a job that never ends (a file watcher) never settles |
| `{"wait": Q, "gone": false, "timeout": 5000}` | Until `Q` matches an element (with `"gone": true`, none), the frames painted meanwhile | `{"found": {"nodes": [...]}}`, or an error at the timeout, with the tree |
| `{"advance": 250}` | The frame clock moved on by 250 ms: a headless window's virtual clock at once; a real window's by waiting that long | `{"ok": true}` |
| `{"screenshot": true}` | | Protocol 1's `frame` of the whole window: `{"frame": {"width", "height", "scale", "x": 0, "y": 0, "w", "h", "png"}}`, the PNG in base64, pixels |
| `{"windows": true}` | | `{"windows": [W]}`: lib/ui has one window a run. One without the system's frame has two fields more ([[MYLA-1431]]): `state` (the event's text, `"state maximized can-minimize can-maximize"`) and `requests`, what its title bar asked of a headless one (`["move", "resize left", "maximize"]`) |
| `{"audit": true}` | The accessibility audit of the window now, as `TestApp.audit()` ([[MYLA-1582]]) | `{"audit": [{"rule", "query", "eid", "kind", "x", "y", "w", "h", "detail"}, …]}` (none: `[]`) |
| `{"close": true}` (or protocol 1's `{"quit": true}`) | The window closed as its user closes it: the run ends, the program goes on after it | `{"ok": true}` |
| Protocol 1's lines: `{"key": "Tab", "mods": "ctrl+shift", "down": true}`, `{"text": "abc"}`, `{"pointer": "down", "x": 10, "y": 20, "button": "left"}`, `{"scroll": {"x", "y", "dx", "dy"}}`, `{"resize": {"width", "height", "scale"}}`, `{"theme": "dark"}`, `{"locale": "de-CH"}` (the window speaks it from now on, unless the program's root says otherwise: [[MYLA-1636]]), `{"redraw": true}` | As in protocol 1 (positions and sizes in points; a key without `down` is pressed and released); `resize` on a headless window only | `{"ok": true}` (`tree` as above) |

Errors are `{"error": "why"}`, with `"tree"` (the tree as text, `TestApp.tree()`'s form) when a query is concerned: `{"error": "by.label(\"Nope\") matches 0 elements, not one", "tree": "vstack\n  text \"To do\"\n…"}`, `{"error": "not a request of protocol 2"}`, `{"error": "not JSON: …"}`, `{"error": "a real window is resized by its user"}`.

An element `N` is protocol 1's (`role`: the tag `tree()` prints, `label`, `value`, `id`, `x`, `y`, `w`, `h` in points, `depth`, `disabled`, `focused`, `pressed`, `hovered`) with three more: `kind` (the `Role`'s name, as a query names it), `selection` (`[anchor, caret]`, byte offsets in the value; `[-1, -1]` for none) and `selected` (the text selected, its first 1,000 bytes).

What assistive technology needs of an element ([[MYLA-1580]], D451) came later within protocol 2, as members a client that doesn't know them passes over (the protocol's number stays 2, and `ui.launch` reads an element without them as before: states from the four flags, no actions, element number 0):

| Member | Is |
| --- | --- |
| `eid`, `parent` | The element's number, the same across frames while it lives, and its parent's (`0`: the window, the tree's root) |
| `states` | Its states by name: `disabled`, `focused`, `pressed`, `hovered`, `focusable`, `checked`, `mixed`, `selected`, `expandable`, `expanded`, `editable`, `read-only`, `multi-line`, `secure`, `modal`, `busy`, `draggable`, `dragging` |
| `actions` | What can be done to it without a pointer: `press`, `toggle`, `increment`, `decrement`, `expand`, `collapse`, `show-menu`, `scroll-into-view`, `set-value`, `set-text`, `focus`, `select` |
| `chars` | `selection` in characters (code points) |
| `composing` | Only on a field or an editor an input method composes in: what it composes, no part of `value` |
| `range` | Only on a slider, a stepper and a progress bar: `{"min", "max", "step", "now"}` (a progress bar's step 0) |
| `level` | Only on a heading (1 to 6) and a tree's row (its depth from 1) |
| `index`, `count` | Only on a list's row: its place from 1 and the list's count, the rows not built included |
| `hint`, `live` | Only when set: the description (`.accessibility_hint`), `polite` or `assertive` (`.live`) |
| `message` | Only when its label came from a message ([[MYLA-1636]]): `{"domain", "key", "args"}`, each argument `[name, {"int"|"float"|"str"|"time": value}]` |
| `lang` | Only where its locale isn't the one around it: the tag, `de-CH` ([[MYLA-1718]]) |
| `payload` | Only on a drag source: the text it carries, which is not its label ([[MYLA-1670]]) |

A toggle's, a tab's, a row's, a menu item's, a disclosure mark's, an indeterminate progress bar's and a draggable's state is no longer a word in `value` (`"on"`, `"selected"`, `"busy"`, …): it is in `states`.

A window `W` is `{"id": 0, "title", "width", "height" (points), "scale", "headless"}`.

## Recording

`MYLA_UI_RECORD=PATH` ([[MYLA-1553]]) writes each window event a run's loop takes, but frames and wakes, to `PATH`, a line each in std.window's text form (`resize 400 300 1`, `key tab down`, `text Tea`, `button left down 40 30`; positions in pixels), which is what `MYLA_WINDOW_EVENTS` feeds a headless window: a person's session in the real window, replayed in a test by `ui.launch(program, args, env: [("MYLA_WINDOW_EVENTS", path)])`, then looked at through the server (`tests/ui_automation/todo_test.my`'s `a_recorded_run_replays`). The server's own requests aren't events of the window and aren't recorded. A replay presses where the recording pressed, so it wants the same size, scale and font.

### By query

`MYLA_UI_RECORD_REQUESTS=PATH` ([[MYLA-1556]]) records the session as this protocol's requests instead, a JSON line each, which replay at any size, scale or font, and read as a test:

```json
{"wait":{"by":"id","text":"draft"},"timeout":10000}
{"type_into":{"by":"id","text":"draft"},"text":"Tea"}
{"wait":{"by":"label","text":"Add"},"timeout":10000}
{"press":{"by":"label","text":"Add"}}
{"wait":{"by":"label","text":"Buy pears"},"timeout":10000}
{"wait":{"by":"label","text":"Write the UI guide"},"timeout":10000}
{"drag":{"by":"label","text":"Write the UI guide"},"to":{"by":"label","text":"Buy pears"}}
{"key":"tab"}
{"wait":{"by":"label","text":"Remove","within":{"by":"payload","text":"3"}},"timeout":10000}
{"press":{"by":"label","text":"Remove","within":{"by":"payload","text":"3"}}}
```

| The person did | Recorded |
| --- | --- |
| A press and release of the left button on one element, without moving past the drag's slop (4 points) | `{"press": Q}`; a second and a third on it within a click's time (500 ms on the frame clock, 4 points) make it `double_click`, `triple_click` |
| The secondary button's press and release | `{"secondary_press": Q}` |
| A press, moves past the slop, a release | `{"drag": Q, "to": Q2}`, `Q2` what is under the release |
| Text typed into the field a press focused | the press becomes `{"type_into": Q, "text": …}`, the text up to the next action; into a focus the keys moved, `{"text": …}` |
| A key (but a character typed into a field, which comes as text, and a modifier alone) | protocol 1's `{"key": "tab", "mods": "ctrl"}` (pressed and released) |
| A wheel's steps over an element | `{"scroll": Q, "dx": …, "dy": …}`, the steps in a row over one element added up |
| Moves without a button, the window's size, its focus | nothing: a replay runs at its own size |

Before each action a `{"wait": Q, "timeout": 10000}` for what it finds (but where the action before found the same), so that a replay waits for the jobs the person waited for. The element is the one on top under the pointer, else the next one out up to the one that takes the press; its query is `by.id` where it has an id, else `by.message_key` where its label came from a message (a recording replays in any language), else `by.label`, else `by.payload` for a drag source, else its label, else its role, within the nearest element around it that has a query of its own, each checked against the tree of the moment to find that element alone. An element no query finds alone, or whose centre a replay's pointer wouldn't reach (a press outside an open menu, a row half scrolled away with nothing around it), is recorded as protocol 1's `pointer` lines at the point (and a wheel as its `scroll` at a point), which replay at the recording's size only.

`RemoteApp.replay(path)` sends a recording's lines through `ui.launch`'s connection, each answered before the next (a wait that runs out fails the test, with the tree); `ui.record`'s `test_source(recording, name, start, imports)` prints it as a Myla test file, a call of `RemoteApp` for each request (`await app.press(by.label("Add"))`), anything else through `app.request(…)`. `tests/ui_automation/todo_test.my` records a session on the to-do list from pixel events, compares the recording with `todo_session.jsonl` and replays it in a window of another size; `todo_recorded_test.my` is its printed test.

## Time

Animated changes ([[Architecture/UI/Animation]]) show their end at once in a headless window; with `MYLA_UI_MOTION=full` in the program's environment `advance` goes through them. In a real window they run, so a screenshot right after an action shows the start of one: `advance` past it, or start the program with `MYLA_UI_MOTION=reduced`.

A headless window's frame clock is virtual: it moves only by its frames (a sixtieth of a second each) and `advance`, so what the clock draws (a caret's blink, an indeterminate progress bar, a tooltip's delay) is reproducible. Jobs run in real time, as they do in the program: `task.sleep` in a job is real (std.task's virtual time is the interpreter's `MYLA_TIME=virtual`, not native code's), which is why `wait` exists.
