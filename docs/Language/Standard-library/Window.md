# std.window

Open a window, show a picture in it, and react to keys and the mouse. This is the bare window, for games and for tools that draw everything themselves with [[Language/Standard-library/Draw]]. For buttons, text fields and lists, use the [[Language/UI-library]].

This program shows a square and moves it with the arrow keys. It ends when the window is closed.

```myla fragment
import std.draw as draw
import std.image as image
import std.window as window
from std.window import Event, Key

#main
async fun main() {
    var w = window.open("Square", 320, 240).expect("no window")
    var x = 100.0f32
    while let Some(event) = await w.next_event() {
        match event {
            Resize(_, _, _) => w.request_frame()
            Key(Key.Left, _, true) => { x -= 10.0; w.request_frame() }
            Key(Key.Right, _, true) => { x += 10.0; w.request_frame() }
            Frame(_) => {
                let (width, height) = w.size()
                var c = draw.blank(width, height, image.rgb(255, 255, 255))
                c.fill_rect(x, 100.0, 40.0, 40.0, draw.Paint.Solid(image.rgb(200, 0, 0)))
                let _ = w.present(c.image, [])
            }
            Close => w.close()
            _ => {}
        }
    }
}
```

It works in a circle: something happens, `next_event` tells you, you ask for a *frame*, and when it is time you draw a new picture and `present` it.

[TOC]

## The window

| Function or method | Does |
| --- | --- |
| `open(title: str, width: int, height: int, framed: bool = true) -> Result<Window, WindowError>` | opens a window; with `framed: false` [without the system's title bar](#without-the-systems-title-bar) |
| `next_event() -> Option<Event>` (async) | waits for the next [event](#events); `None` once the window is closed. Other tasks go on |
| `request_frame()` | asks for one `Frame` event, at most 60 a second. Ask again for the next one |
| `present(img: Image8, damage: [Rect]) -> Result<(), WindowError>` | shows a picture, which must have the size of the window and as many samples as that takes, else `Mismatch`. `damage` are the parts that changed; `[]` means everything |
| `size() -> (int, int)`, `scale() -> float` | its size in pixels; how many pixels a point has, 2.0 on many sharp screens |
| `title() -> str`, `set_title(title: str)` | the text at its top |
| `close()` | closes it |

Keep the window in one place, in one task: a copy of the value doesn't notice when its size changes.

## Events

| `Event` | When |
| --- | --- |
| `Resize(width, height, scale)` | at the start, and when the size changes. Draw anew |
| `Frame(time)` | it is time to draw, after `request_frame`. `time` in nanoseconds, for animations |
| `Close` | the user wants to close the window. It stays until you call `close()` |
| `Key(key, modifiers, down)` | a key goes down (`true`) or up |
| `Text(s)` | what the user typed, for writing |
| `Compose(c)` | what the user is still composing, see [below](#text-from-an-input-method) |
| `PointerMove(x, y)` | the mouse moved, in pixels from the top left |
| `PointerButton(button, down, x, y)` | a mouse button goes down or up |
| `Scroll(x, y)` | the wheel; one step down is `y` 1 |
| `Focus(yes)` | the window gets the keyboard, or loses it |
| `State(state)` | the window was maximised or put back, see [below](#without-the-systems-title-bar) |
| `Wake` | another task has called, see [below](#wake-the-window-from-another-task) |

- A **`Key`** is `Char('a')` (always the small letter), `Enter`, `Tab`, `Backspace`, `Escape`, `Up`, `Down`, `Left`, `Right`, `Home`, `End`, `PageUp`, `PageDown`, `Insert`, `Delete`, `F(1)`, `Shift`, `Control`, `Alt`, `Meta`, `CapsLock` or `Unknown(code)`.
- **`Modifiers`** say what is held with it: `shift`, `ctrl`, `alt`, `meta`. `modifiers(shift, ctrl, alt, meta)` and `no_modifiers()` make them.
- A **`Button`** is `Left`, `Middle`, `Right`, `Back`, `Forward` or `Other(n)`.

## Text from an input method

Many languages are typed with an *input method*: several keys make one character, and a list offers a choice. While it works, it has a text that isn't typed yet. If your program lets people write, show that text where the typed text will stand, underlined:

```myla fragment
match event {
    Text(s) => {
        written += s
        composing = ""
        w.request_frame()
    }
    Compose(c) => {
        composing = c.text
        w.request_frame()
    }
    _ => {}
}
```

Each `Compose` replaces the one before. The next `Text` is what the user chose in the end; a `Compose` with an empty text means that nothing was. The text fields of the [[Language/UI-library]] do all this for you.

| Method | Does |
| --- | --- |
| `set_text_input(input: Option<TextInput>)` | says where the text caret is, so that the list opens beside it. `None` while nobody is writing: then keys are just keys. Call it again whenever the caret moves |
| `text_input() -> Option<TextInput>` | what you said last |
| `composing() -> bool` | whether a text is being composed |
| `cancel_composition()` | makes the input method forget its text, for instance after a click elsewhere |

- A **`TextInput`** has `x`, `y`, `width` and `height` of the caret in pixels, `secure` for a password (nothing is composed there), and `multiline`.
- A **`Composition`** has the `text`, the `caret` in it, the part the user is choosing now (`target`, start and end, `(0, 0)` for none), and `keep`: whether to type the text or drop it when something else, such as a click, ends it. Positions are in bytes. `composition(text)` makes one, for tests.

Accents typed with a dead key or the compose key come the same way.

On Linux, only accents work in a bare window. Input methods need the [[Language/UI-library]].

## Without a screen

A *headless* window exists only in memory. Give it events, and look at the picture. Tests use it, and it works everywhere:

```myla
import std.draw as draw
import std.image as image
import std.window as window
from std.window import Event, Key

#main
async fun main() {
    var w = window.headless(32, 16, 1.0)
    w.inject(Event.Key(Key.Char('r'), window.no_modifiers(), true))
    var color = image.rgb(255, 255, 255)
    while let Some(event) = await w.next_event() {
        print(event)
        match event {
            Key(Key.Char('r'), _, true) => {
                color = image.rgb(200, 0, 0)
                w.request_frame()
            }
            Frame(_) => { let _ = w.present(draw.blank(32, 16, color).image, []) }
            _ => {}
        }
    }
    print(w.picture().color_at(2, 2))
}
// output:
// resize 32 16 1
// key r down
// frame 0
// #c80000ff
```

When no event is left, `next_event` gives `None`, so the loop ends.

| Function or method | Does |
| --- | --- |
| `headless(width: int, height: int, scale: float, framed: bool = true) -> Window` | a window in memory |
| `inject(e: Event)` | an event to come |
| `picture() -> Image8`, `presented() -> int` | what it shows; how many pictures were presented |
| `advance(ns: int64)` | lets time pass, for animations. Each frame takes `FRAME_NS`, a sixtieth of a second |
| `set_origin(x: int, y: int)` | moves it on an imagined screen |
| `share_clipboard(other: Window)` | gives two headless windows one clipboard |
| `is_headless() -> bool` | whether it is one |
| `reduces_motion() -> bool` | whether the user asked the system for fewer animations (Windows; false elsewhere) |

To run a whole program so, set `MYLA_WINDOW=headless`: then `open` gives a headless window. `MYLA_WINDOW_SCALE` sets its scale, and `MYLA_WINDOW_EVENTS` names a file with events to inject.

**Events as text.** An event prints as `key ctrl+shift+a down`, `text A`, `move 10 20.5`, `button left down 10 20`, `scroll 0 -1`, `resize 640 480 2`, `focus in`, `state maximized`, `close`. This is also the form in the file, one on each line.

| Function | Gives |
| --- | --- |
| `parse_event(line: str) -> Result<Event, str>`, `parse_events(text: str) -> Result<[Event], str>` | the event, the events of a text |
| `key_name(k: Key) -> str`, `key_of_name(name: str) -> Option<Key>` | the name of a key in it: `pageup`, `f5`; and back |

## Clipboard, pointer and frame

```myla
import std.window as window
from std.window import Cursor

#main
async fun main() {
    var w = window.headless(32, 16, 1.0)
    let _ = await w.set_clipboard("copied")
    print((await w.clipboard()).unwrap_or(""))
    w.set_cursor(Cursor.Hand)
}
// output:
// copied
```

| Method | Does |
| --- | --- |
| `set_clipboard(text: str) -> Result<(), WindowError>` (async) | puts text on the clipboard |
| `clipboard() -> Result<str, WindowError>` (async) | the text on it, `""` if there is none |
| `set_selection(text: str)`, `selection()` (async) | the same for what a middle click pastes on Linux |
| `set_clipboard_data(formats: [(str, [uint8])]) -> Result<(), WindowError>` (async) | puts [a picture, a page or files](#more-than-text) on the clipboard |
| `clipboard_data(format: str) -> Result<Option<[uint8]>, WindowError>` (async) | what is on it in that format; `None` if it isn't there so |
| `clipboard_formats() -> Result<[str], WindowError>` (async) | the formats it has |
| `set_cursor(c: Cursor)`, `cursor() -> Cursor` | the shape of the mouse pointer |
| `set_frame_colors(dark: bool, caption: Option<Color> = None, text: Option<Color> = None, border: Option<Color> = None)` | the colours of the title bar, where the system allows it |
| `frame_colors() -> FrameColors` | what was asked for: `dark`, `caption`, `text`, `border`; `no_frame_colors()` is the system's own look |

A `Cursor` is `Arrow`, `Text`, `Hand`, `ResizeHorizontal`, `ResizeVertical`, `ResizeTopLeft`, `ResizeTopRight`, `Move`, `NotAllowed`, `Wait`, `Progress` or `Crosshair`. `Hidden` shows none, for instance while the user types. `Picture(CursorImage { image: img, x: 8, y: 8 })` shows an image of your own, in the window's pixels; `x` and `y` say which pixel of it points. Keep it below 128 by 128, as browsers show no larger ones.

Use the clipboard in the task that reads the events. Reading may take a moment, because another program has to answer; when nothing comes for `CLIPBOARD_WAIT_MS` (2 seconds), it is given up.

### More than text

A program that copies a picture or a formatted text offers it in several *formats*, and the program that pastes takes the one it knows best. A format is a MIME name with its bytes: `image/png`, `text/html`, `text/uri-list` for files. `text/plain` is the plain text, in UTF-8.

```myla
import std.bytes as bytes
import std.window as window

#main
async fun main() {
    var w = window.headless(32, 16, 1.0)
    let _ = await w.set_clipboard_data([("text/html", bytes.from_str("<b>Hello</b>")), ("text/plain", bytes.from_str("Hello"))])
    print((await w.clipboard()).unwrap_or(""))
    for format in (await w.clipboard_formats()).unwrap_or([]) { print(format) }

    let _ = await w.set_clipboard_data([("text/uri-list", window.file_list(["/tmp/my notes.txt"]))])
    if let Ok(Some(list)) = await w.clipboard_data("text/uri-list") {
        for path in window.file_list_paths(list) { print(path) }
    }
}
// output:
// Hello
// text/html
// text/plain
// /tmp/my notes.txt
```

| Function | Gives |
| --- | --- |
| `file_list(paths: [str]) -> [uint8]` | files as `text/uri-list` has them; the paths are absolute |
| `file_list_paths(list: [uint8]) -> [str]` | the paths in such a list |

For a picture, `png.encode(img)` of [[Language/Standard-library/Png]] makes the bytes, and `png.decode` reads them.

This works on Linux. On Windows and in a web page, only the plain text gets to the clipboard; for any other format you get `Unsupported`.

## Without the system's title bar

A window opened with `framed: false` is only your picture: no title, no buttons, no border. You draw them, and *ask* for what they do. The system still does the work, so the window snaps to edges and moves as every other one. (In the UI library, all of this is [[Language/UI-library#your-own-title-bar|one option]].)

```myla
import std.window as window
from std.window import Event, Button, WindowRequest

const BAR: float = 30.0

#main
async fun main() {
    var w = window.headless(300, 200, 1.0, framed: false)     // a real one: window.open("Mine", 300, 200, framed: false)
    w.inject(Event.PointerButton(Button.Left, true, 100.0, 10.0))
    w.inject(Event.PointerButton(Button.Left, true, 290.0, 10.0))
    while let Some(event) = await w.next_event() {
        if let PointerButton(Button.Left, true, x, y) = event {
            if y < BAR && x > 270.0 {
                w.request(if w.state().maximized { WindowRequest.Restore } else { WindowRequest.Maximize })
            } else if y < BAR {
                w.request(WindowRequest.Move)
            }
        }
    }
    for r in w.requested() { print(r) }
    print(w.state().maximized)
}
// output:
// move
// maximize
// true
```

| `WindowRequest` | Asks |
| --- | --- |
| `Move` | that the mouse, whose left button is down, moves the window until it is let go |
| `Resize(edge)` | the same for an edge: `Top`, `Bottom`, `Left`, `Right`, `TopLeft`, `TopRight`, `BottomLeft` or `BottomRight` of `WindowEdge` |
| `Minimize`, `Maximize`, `Restore` | to put it away, to fill the screen, to go back to the size before |
| `Close` | for a `Close` event |
| `Menu(x, y)` | for the system's menu of the window, at a point of it. Not every desktop has one |

| Method | Does |
| --- | --- |
| `request(r: WindowRequest)` | asks. The answer comes later, as a `State` or `Resize` event |
| `state() -> WindowState` | how the window stands: `maximized`; `framed`, when the system draws a frame after all; `can_minimize` and `can_maximize`, whether that works here |
| `lacks_frame() -> bool` | you asked for the system's title bar, and it has none |
| `make_room(width: int, height: int)` | makes such a window larger by so many points, before its first picture, so that your title bar takes nothing from the size you asked for. The size comes as a `Resize`. Other windows stay as they are |
| `set_parts(parts: [(WindowPart, Rect)])`, `parts()` | tells Windows where your title bar is: rectangles in pixels that are `Caption`, `MaximizeButton` or `Content`, the last one winning. Windows then moves the window itself, and offers its layouts over the maximise button. Other systems ignore it |
| `requested() -> [WindowRequest]` | what a headless window was asked |

When the mouse leaves such a window, a `PointerMove(-1, -1)` says so, to end a highlight.

## Wake the window from another task

While `next_event` waits, a result may arrive from other work. A `Waker` ends the waiting:

```myla
import std.task as task
import std.window as window
from std.window import Event, Waker

async fun work(results: task.Channel<int>, waker: Waker) {
    let _ = await results.send(42)     // first the result,
    waker.wake()                       // then the call
}

#main
async fun main() {
    var w = window.headless(32, 16, 1.0)
    let results: task.Channel<int> = task.unbounded()
    let waker = w.waker()
    async let job = work(results, waker)
    await job
    while let Some(event) = await w.next_event() {
        if event == Event.Wake {
            while let Ok(v) = await results.try_recv() { print(v) }
        }
    }
}
// output:
// 42
```

`waker() -> Waker` gives a handle that other tasks may keep. `wake()` never waits and never gets lost, but several calls may give a single `Wake`. So take everything that has arrived.

## Everything else

| Function or method | Does |
| --- | --- |
| `screenshot() -> Result<Image8, WindowError>` | what the window really shows, read back from the system; on Wayland the picture shown last |
| `origin() -> Option<(int, int)>`, `to_screen(x: int, y: int) -> Option<(int, int)>` | where its content is on the screen; where a point of it is |
| `set_clock(now_ns: () -> int64)`, `now() -> int64` | another clock for the `Frame` events; its time |
| `frame() -> Event` | the next frame event, for a loop of your own |
| `shown_by() -> str` | what shows the window: `"x11"`, `"wayland"`, `"windows"`, `"page"` or `"headless"` |
| `id() -> int64`, `protocol_errors() -> int` | the system's number for the window; errors the system reported |
| `term_key(k: Key, m: Modifiers) -> Option<Key>` | the key as [[Language/Standard-library/Term]] has it, for code that serves windows and terminals |
| `key_of_keysym(sym)`, `key_of_vk(vk, ch)`, `key_of_page(code)` | the key for a code of X11, Windows, a web page |
| `symbol_char(sym)` | the character a key symbol of X11 types, if it types one |

## Errors

A `WindowError` can be printed; `message()` says it in words.

| Error | Cause |
| --- | --- |
| `NoDisplay(str)` | there is no screen, as on a server |
| `Unsupported(str)` | this system has no windows |
| `Mismatch(str)` | the picture doesn't have the size of the window |
| `Closed` | the window is closed |
| `Refused(str)`, `Protocol(str)`, `Io(IoError)` | the system's display refused, or the connection to it failed |

## On each system

- **Linux**: the window opens on the Wayland desktop that `WAYLAND_DISPLAY` names, else on the X11 display that `DISPLAY` names. `MYLA_WINDOW=x11` or `MYLA_WINDOW=wayland` chooses one; `shown_by()` tells which it is. Whether the title bar takes your colours depends on the desktop. A few old window managers keep their title bar when you ask for none; `state().framed` says so.
- **On X11**: what your program copied stays on the clipboard after it ends if the desktop has a clipboard manager, as most do. Close the window with `close()`, which hands it over.
- **On Wayland**: the window appears with its first picture. `width` and `height` are points: on a screen of scale 2 the first `Resize` is twice as large. GNOME draws no title bar around any window, so yours can't be moved or closed with the mouse unless you draw one; `lacks_frame()` tells you. (The UI library does it for you.) Nobody learns where a window is on the screen: `origin()` is `None`. On a touch screen the first finger is the left button; further fingers do nothing.
- **Windows**: on Windows 11 the title bar takes your colours, on Windows 10 only light or dark. Start the program with `myla run`, not `myla interp`.
- **A web page**: a program built for `wasm32-wasi` draws into the page. The page loads `tools/wasm/window_host.mjs` and calls `runWindowProgram`; `canRunWindows()` tells whether the browser can do it. There is one window for each program, `framed: false` changes nothing, the clipboard needs the browser's permission, and a long computation without `await` freezes the page.

## Pitfalls

- **`Unsupported` or `NoDisplay`**: there is no screen. Use a headless window (`MYLA_WINDOW=headless`).
- **Sizes are in pixels.** On a sharp screen, multiply by `scale()`, or everything is tiny.
- **`Mismatch` after a resize**: draw with the size of the last `Resize`, or `w.size()`.
- **The window doesn't redraw itself.** After a `Resize`, present a new picture.
- **Closing is an event**: the window stays until your program closes it.
- **`Key` and `Text` differ**: `Key` is the key pressed, `Text` what the user typed with it. For writing, use `Text`.

## See also

[[Language/UI-library]], [[Language/Standard-library/Draw]], [[Language/Standard-library/Image]], [[Language/Targets]].
