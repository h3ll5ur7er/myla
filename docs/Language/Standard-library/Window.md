# std.window

Open a window, show a picture in it, and react to keys and the mouse. This is the bare window, for games and for tools that draw everything themselves with [[Language/Standard-library/Draw]]. For buttons, text fields and lists, use the [[Language/UI-library]].

A program reads events in a loop with `await w.next_event()` and shows a new picture with `present`. A **headless** window exists only in memory; tests use it, and it works everywhere.

[TOC]

## A window and its events

```myla
import std.window as window
from std.window import Event, Key
import std.draw as draw
import std.image as image

#main
async fun main() {
    var w = window.headless(32, 16, 1.0)
    // what a user would do, given to the headless window
    w.inject(Event.Key(Key.Char('q'), window.modifiers(false, true, false, false), true))
    var quit = false
    while let Some(e) = await w.next_event() {
        print(f"{e}")
        match e {
            Resize(_, _, _) => { w.request_frame() }
            Frame(_) => {
                var c = draw.blank(32, 16, image.rgb(255u8, 255u8, 255u8))
                c.fill_rect(0.0, 0.0, 8.0, 8.0, draw.Paint.Solid(image.rgb(200u8, 0u8, 0u8)))
                let shown = w.present(c.image, [])
                if quit {
                    w.close()
                }
            }
            Key(Key.Char('q'), m, true) => {
                quit = m.ctrl
                w.request_frame()
            }
            _ => {}
        }
    }
    print(f"{w.picture().color_at(2, 2)} after {w.presented()} picture")
}
// output:
// resize 32 16 1
// key ctrl+q down
// frame 0
// #c80000ff after 1 picture
```

A frame asked for comes once no other event waits: here the key came first, then the one frame both asked for.

| Item | Meaning |
| --- | --- |
| `open(title: str, width: int, height: int) -> Result<Window, WindowError>` | The system's window: on Linux an X11 window on the display `DISPLAY` names, on Windows a window of `user32`'s ([[#on-windows]]); `NoDisplay` when there is none, `Unsupported` on another target. With `MYLA_WINDOW=headless` in the environment, a headless one instead ([[#headless-windows]]) |
| `headless(width: int, height: int, scale: float) -> Window` | A window in memory, on every target. A size below 1 is a runtime error |
| `Window`: `async next_event(var self) -> Option<Event>` | The next event, the task waiting for it (the other tasks run) until an event, a frame due or a wake ([[#waking-a-window]]); `None` once the window is closed |
| `Window`: `waker(var self) -> Waker` | The window's waker, made at the first call (every call gives the same one): a handle any task or actor may keep, whose `wake()` ends the window's wait with `Event.Wake` ([[#waking-a-window]]) |
| `Window`: `present(var self, img: Image8, damage: [Rect]) -> Result<(), WindowError>` | The picture shown: an RGBA `Image8` as std.draw's `Canvas.image` holds it (another layout is converted), the rectangles `damage` of it, or all of it for `[]`. `Mismatch` when its size isn't the window's (paint at the size the last `Resize` gave), `Closed` after `close` |
| `Window`: `request_frame(var self)` | One `Frame` event asked for, given once the frame is due: on X11 a sixtieth of a second after the last one; headless, as soon as no other event waits. Ask again for the next |
| `Window`: `set_title(var self, title)`, `title()`, `size() -> (int, int)`, `scale() -> float`, `is_headless()`, `id() -> int64` | The title the window manager shows; the size and scale the last `Resize` gave; the system's id of the window (an X11 XID, 0 headless) |
| `Window`: `origin(var self) -> Option<(int, int)>`, `to_screen(var self, x: int, y: int) -> Option<(int, int)>` | The client area's top-left corner on the screen in device pixels, and a point of the client area there: X11's from the window manager's ConfigureNotify or a TranslateCoordinates round trip; a headless window's where `set_origin` put it, (0, 0) at first. |
| `Window`: `set_origin(var self, x: int, y: int)` | A headless window moved to (`x`, `y`) of its imagined screen, as a window manager would move a real one; nothing on the other backends |
| `Window`: `screenshot(var self) -> Result<Image8, WindowError>` | What the window shows, read back from the system (X11's GetImage), RGBA; a headless window's picture |
| `Window`: `close(var self)` | The window closed: `next_event` gives `None` from then on, `present` `Closed` |
| `Window`: `set_clock(var self, now_ns: () -> int64)`, `now() -> int64` | The frame clock injected: `Frame` events carry its time. By default the system's monotonic clock, and a headless window's virtual one |
| `FRAME_NS: int64` | A frame's length, 16,666,667 ns |
| `CLIPBOARD_WAIT_MS: int` | How long `clipboard()` waits for the clipboard's owner, 2,000 ms ([[#the-clipboard-the-pointers-shape-and-the-frame]]) |

A `Window` is a struct the program owns, changed by `var self` methods, as a `TcpStream` is. A copy reaches the same connection but keeps its own size, title and queue: keep one, in one task.

## Waking a window

A task that reads a window often has other things to wait for: the results of work running in other tasks, messages from an actor, a timer. There is no `select` over channels; instead the window's wait can be ended from outside (proposed). `w.waker()` gives a `Waker`, a handle (copies reach the same window, as a `task.Notifier`'s do) that the other tasks keep, and `wk.wake()`, which never waits, makes the window's waiting `next_event` return `Event.Wake`, or its next one return it without waiting. The pattern: the other task posts its message (a `task.Channel`, the program's inbox) and then wakes; the window's task, after every event, takes what its inbox holds without waiting (`try_recv`).

```myla
import std.window as window
import std.task as task
from std.window import Event, Waker

async fun work(results: task.Channel<int>, wk: Waker) {
    let r = await results.send(42)
    wk.wake()
}

#main
async fun main() {
    var w = window.headless(32, 16, 1.0)
    let results: task.Channel<int> = task.unbounded()
    let wk = w.waker()
    async let job = work(results, wk)
    // (a headless window never waits: let the work finish first)
    await job
    while let Some(e) = await w.next_event() {
        print(f"{e}")
        if e == Event.Wake {
            while let Ok(v) = await results.try_recv() {
                print(f"result {v}")
            }
        }
    }
}
// output:
// resize 32 16 1
// wake
// result 42
```

The contract of a wake:

- **None is lost**, on any number of workers: a `wake()` that lands while the window's task is between "nothing pending" and "start waiting" still ends that wait. The window listens to its waker's notifier before it looks at anything, as `task.Notifier`'s `listen()` is meant to be used.
- **Wakes coalesce.** Several `wake()`s before the window looks give one `Wake`; there are never more `Wake`s than `wake()`s, and never a `Wake` without one.
- **After what is already there.** A `Wake` comes after the events already received and a frame that is due, so a storm of wakes can't starve input or painting; a reader looks at its inbox after every event anyway.
- **Harmless after the close.** A `wake()` after `close()` does nothing (a job that ends late doesn't fail).

How it waits: the window's task parks on the waker's notifier, and the backend's own wait (X11's socket, Windows' event) runs as a task of its own that notifies the same notifier when the window has something; the window's task then cancels it and takes what it read. A `wake()` is `notify_all()`, which the window tells from its own notification by the notifier's generation (`task.Listener.notified()`). A headless window never waits: with nothing left (no event, no frame, no wake) `next_event` is `None`.

## The clipboard, the pointer's shape and the frame

What a framework asks of the system around its window beside pictures and events: text to copy and paste, the pointer's shape over a control, the title bar in the theme's colours.

```myla
import std.window as window
import std.image as image
from std.window import Cursor

#main
async fun main() {
    var w = window.headless(32, 16, 1.0)
    var other = window.headless(32, 16, 1.0)
    other.share_clipboard(w)
    let copied = await w.set_clipboard("grüße")
    match await other.clipboard() {
        Ok(text) => print(f"pasted {text}")
        Err(e) => print(f"{e}")
    }
    w.set_cursor(Cursor.Text)
    w.set_frame_colors(true, caption: Some(image.rgb(32u8, 33u8, 36u8)))
    print(f"{w.cursor() == Cursor.Text} {w.frame_colors().dark}")
}
// output:
// pasted grüße
// true true
```

| Item | Meaning |
| --- | --- |
| `Window`: `async set_clipboard(var self, text: str) -> Result<(), WindowError>` | `text` on the system's clipboard (X11's `CLIPBOARD`) for this and other programs, until another puts something there. `Closed` after `close` |
| `Window`: `async clipboard(var self) -> Result<str, WindowError>` | The clipboard's text, whoever put it there; `""` when there is none or it holds no text. |
| `Window`: `async set_selection(var self, text)`, `async selection(var self)` | The same for the selection a middle click pastes (X11's `PRIMARY`); where the system has none (Windows, headless), the program's own |
| `Window`: `share_clipboard(var self, other: Window)` | A headless window's clipboard and selection shared with the headless window `other`'s (else nothing changes) |
| `Window`: `set_cursor(var self, c: Cursor)`, `cursor() -> Cursor` | The pointer's shape while it is over the window, until the next call; the shape asked for last (`Arrow` at first) |
| `enum Cursor { Arrow, Text, Hand, ResizeHorizontal, ResizeVertical, ResizeTopLeft, ResizeTopRight, Move, NotAllowed, Wait, Progress, Crosshair }` | The shapes: the arrow, an I-beam, a pointing hand, double arrows (`ResizeTopLeft` from the top left to the bottom right, `ResizeTopRight` the other diagonal), four arrows, a refusal, busy, busy but answering, a crosshair. `Eq`, `Hash` |
| `Window`: `set_frame_colors(var self, dark: bool, caption: Option<Color> = None, text: Option<Color> = None, border: Option<Color> = None)`, `frame_colors() -> FrameColors` | The system's frame in a theme's colours where the platform takes them: a dark title bar, and the title bar's, its text's and the border's colours (std.image's `Color`, alpha ignored; `None`: the system's). What was asked last |
| `struct FrameColors { dark: bool, caption: Option<Color>, text: Option<Color>, border: Option<Color> }`, `no_frame_colors()` | The colours asked for; the frame as it comes (light, the system's colours). `Eq` |
| `Window`: `protocol_errors(var self) -> int` | How many errors the display server reported for requests nobody waited for, after a round trip (X11: a cursor it couldn't make, a property it refused); 0 elsewhere. For tests |

**Why the clipboard is awaited**. Reading another program's clipboard is a conversation on X11, and a wait for a program that holds it open on Windows, so `clipboard()` is `async`, and `set_clipboard` too, as it may wait for the same. A framework's window belongs to one task that awaits `next_event`; it reads the clipboard in that task, where a paste is handled (ctrl+v on the focused field): while it waits, the window goes on reading its connection, the events that come are kept in its queue, in order, for the next `next_event`, a wake stays pending, and the requests of other programs for this window's own clipboard are answered. Nothing is swallowed, and the paste goes to the field that asked, with no state to keep across events. The cost: no frame is painted during the wait, which is a few milliseconds from a live program, instant from the window's own clipboard (no round trip), and at most `CLIPBOARD_WAIT_MS` from one that doesn't answer. An event answering a request (`Event.Clipboard(text)`) would have made every program keep where the paste goes while focus can move, and added a variant to `Event`, which every exhaustive `match` of it would have to name.

**Text only, for now.** UTF-8 in and out. Other formats (images, file lists, rich text) would come as `set_clipboard_data(format: str, data: [uint8])` and `clipboard_data(format) -> Result<Option<[uint8]>, WindowError>` with MIME names, beside `clipboard_formats()`; X11 names its targets by MIME type already, Windows registers formats by name.

**The pointer's shape and the frame are hints**: they return nothing. A shape the system lacks is shown as the nearest it has, and a frame colour the platform or the window manager ignores leaves the frame as it was; a program has nothing to do differently either way, and `cursor()` and `frame_colors()` say what was asked, which a test reads.

**Headless.** The clipboard is a window's own and its copies' (an actor's), shared with another headless window by `share_clipboard`: Myla has no global variables, so two windows made apart can't meet otherwise. Its cursor and frame colours are only recorded. A test driver copies and pastes without a display.

## Events

| `Event` | When | Text form |
| --- | --- | --- |
| `Close` | The close button, or the window manager closing the window. The program decides: `close()` ends it | `close` |
| `Resize(int, int, float)` | The size in pixels and the display's scale (2 on a screen of twice the usual density). The first event of every window | `resize 640 480 2` |
| `Frame(int64)` | A frame asked for is due: the frame clock's time in nanoseconds | `frame 16666667` |
| `Key(Key, Modifiers, bool)` | A key pressed (true) or released, by its meaning in the keyboard's layout | `key ctrl+shift+a down` |
| `Text(str)` | The characters a key press typed, after the layout and shift | `text A` |
| `PointerMove(float, float)` | The pointer, in pixels from the window's top left | `move 10 20.5` |
| `PointerButton(Button, bool, float, float)` | A button pressed (true) or released, where the pointer is | `button left down 10 20` |
| `Scroll(float, float)` | A wheel or a touchpad, in steps: x to the right, y down; a wheel's notch is 1 | `scroll 0 -1` |
| `Focus(bool)` | The keyboard's focus gained (true) or lost | `focus in`, `focus out` |
| `Wake` | The window's `Waker` was woken, once or more, since the last `Wake` ([[#waking-a-window]]) | `wake` |

| Item | Meaning |
| --- | --- |
| `enum Key { Char(char), Enter, Tab, Backspace, Escape, Up, Down, Left, Right, Home, End, PageUp, PageDown, Insert, Delete, F(int), Shift, Control, Alt, Meta, CapsLock, Unknown(int) }` | A key by its meaning: a character's key is that character, lower case for a letter; shift is in the modifiers and the typed text is the `Text` event. `Unknown` holds the system's code (an X11 key symbol). `Eq`, `Hash` |
| `struct Modifiers { shift: bool, ctrl: bool, alt: bool, meta: bool }`, `modifiers(shift, ctrl, alt, meta)`, `no_modifiers()` | The modifier keys held (`meta`: the logo key). `Eq`, `Hash` |
| `enum Button { Left, Middle, Right, Back, Forward, Other(int) }` | A pointer's button. `Eq`, `Hash` |
| `term_key(k: Key, m: Modifiers) -> Option<term.Key>` | The key as std.term reads it from a terminal: `Ctrl(c)`, `Alt(c)`, shift's upper-case letter; `None` for a modifier key alone or an unknown one. Code that handles keys can serve a window and a terminal alike |
| `Event`'s `Format`, `parse_event(line) -> Result<Event, str>`, `parse_events(text) -> Result<[Event], str>` | The text form, one event a line (the table above); `parse_events` skips empty lines and lines starting with `#`, and its error names the line (`2: unknown event 'wiggle'`). A `Text` event holds the rest of its line, so a text with a line break has no text form |
| `key_name(k) -> str`, `key_of_name(name) -> Option<Key>` | A key's name in the text form: its character, `space`, or its name in lower case (`pageup`, `f5`, `unknown:65027`) |
| `enum WindowError { Unsupported(str), NoDisplay(str), Refused(str), Protocol(str), Mismatch(str), Closed, Io(IoError) }` | Why a window failed: no windows on the target, no display to open one on, the display server refused the connection (its reason), it said something this module doesn't understand, a picture of the wrong size, the window closed, the connection's error. `Eq`, `message()`, `Format` |

## Headless windows

A headless window is a window in memory: its first event is `Resize(width, height, scale)`, then the events `inject` gives it, in order, then a `Frame` when one was asked for, then a `Wake` when its waker was woken; `next_event` is `None` once none is left (it never waits), so a program's event loop ends when its script does. `present` keeps the picture, which starts white, and a `Resize` keeps what fits of it.

| Item | Meaning |
| --- | --- |
| `Window`: `inject(var self, e: Event)` | The event given after those before it (on another backend it does nothing) |
| `Window`: `picture() -> Image8` | Every picture presented, RGBA, as the window shows it (on X11, the pictures as presented, which `screenshot()` reads back from the server) |
| `Window`: `presented() -> int` | How many pictures were presented |
| `Window`: `advance(var self, ns: int64)` | The virtual clock moved on. Each `Frame` carries the clock's time and moves it on by `FRAME_NS`, so a test of an animation needs no sleep |

`open` gives a headless window when the environment has `MYLA_WINDOW=headless`, so a whole program runs in a test: at the scale `MYLA_WINDOW_SCALE` (1 by default), with the events of the file `MYLA_WINDOW_EVENTS` (in the text form) injected. A bad file is `NoDisplay` naming the file and the line.

Pictures are the same from both runners, to the byte, but painting is about 3,000 times slower interpreted: keep interpreted pictures to a few dozen pixels a side, and compare real-sized ones natively (`myla test --native`). `examples/window_counter.my` counts key presses in a headless window and prints its picture's CRC-32; run with `show`, it opens a real window.

## On Linux

The window opens on the X11 display that `DISPLAY` names; on a Wayland desktop this works through XWayland. Without a display, `open` fails with `NoDisplay`. The title bar is the desktop's own; whether it follows the colours of `set_frame_colors` depends on the desktop. Accents typed with a dead key, and input methods for scripts such as Chinese, aren't supported yet.

## On Windows

The window, the clipboard and the cursors are the system's. On Windows 11 the title bar takes the colours of `set_frame_colors`, on Windows 10 only light or dark. Under `myla interp` a real window can't be opened; use `myla run`. Input methods aren't supported yet.

## In a web page: wasm32

A program built for `wasm32-wasi` draws on a canvas of the page. The page loads `tools/wasm/window_host.mjs`, whose `runWindowProgram` starts the program. The browser needs WebAssembly's JavaScript Promise Integration; `canRunWindows()` tells whether it has it.

- One window for each program; its title is the page's.
- The clipboard needs the browser's permission.
- A long computation without `await` freezes the page.

Without a page, as under Node, `open` gives `Unsupported`.

## Pitfalls

- **`Unsupported` or `NoDisplay`**: there is no screen, as on a server. Use a headless window (`MYLA_WINDOW=headless`).
- **Sizes are in pixels.** On a high-resolution screen, look at the window's scale.
- **The window doesn't redraw itself.** After a `Resize`, present a new picture.
- **Closing is an event**: the window stays until your program closes it.
- **`Key` and `Text` differ**: `Key` is the key pressed, `Text` what the user typed with it. For writing, use `Text`.

## See also

[[Language/UI-library]], [[Language/Standard-library/Draw]], [[Language/Standard-library/Image]], [[Language/Targets]].
