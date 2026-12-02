# std.window

Windows, their events and a surface to show pixels on (D314, [[MYLA-985]]). It is to drawing what [[Language/Standard-library/Term]] is to text: the place the pictures of [[Language/Standard-library/Draw]] and [[Language/Standard-library/Font]] go. A window's backend is chosen when it is made: the system's (X11 on Linux, [[#on-linux-x11]]) or a headless one in memory, which runs on every target and under the interpreter, for tests. There is no primitive: the headless backend is plain Myla, and X11 is spoken over std.net's Unix-domain socket ([[MYLA-984]]). The framework above it, widgets and layout, isn't in std ([[Project/GUI-plan]]).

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
| `open(title: str, width: int, height: int) -> Result<Window, WindowError>` | The system's window: on Linux an X11 window on the display `DISPLAY` names ([[#on-linux-x11]]); `NoDisplay` when there is none, `Unsupported` on another target. With `MYLA_WINDOW=headless` in the environment, a headless one instead ([[#headless-windows]]) |
| `headless(width: int, height: int, scale: float) -> Window` | A window in memory, on every target. A size below 1 is a runtime error |
| `Window`: `async next_event(var self) -> Option<Event>` | The next event, the task waiting for it (the other tasks run); `None` once the window is closed |
| `Window`: `present(var self, img: Image8, damage: [Rect]) -> Result<(), WindowError>` | The picture shown: an RGBA `Image8` as std.draw's `Canvas.image` holds it (another layout is converted), the rectangles `damage` of it, or all of it for `[]`. `Mismatch` when its size isn't the window's (paint at the size the last `Resize` gave), `Closed` after `close` |
| `Window`: `request_frame(var self)` | One `Frame` event asked for, given once the frame is due: on X11 a sixtieth of a second after the last one; headless, as soon as no other event waits. Ask again for the next |
| `Window`: `set_title(var self, title)`, `title()`, `size() -> (int, int)`, `scale() -> float`, `is_headless()` | The title the window manager shows; the size and scale the last `Resize` gave |
| `Window`: `close(var self)` | The window closed: `next_event` gives `None` from then on, `present` `Closed` |
| `Window`: `set_clock(var self, now_ns: () -> int64)`, `now() -> int64` | The frame clock injected: `Frame` events carry its time. By default the system's monotonic clock, and a headless window's virtual one |
| `FRAME_NS: int64` | A frame's length, 16,666,667 ns |

A `Window` is a struct the program owns, changed by `var self` methods, as a `TcpStream` is. A copy reaches the same connection but keeps its own size, title and queue: keep one, in one task.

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

| Item | Meaning |
| --- | --- |
| `enum Key { Char(char), Enter, Tab, Backspace, Escape, Up, Down, Left, Right, Home, End, PageUp, PageDown, Insert, Delete, F(int), Shift, Control, Alt, Meta, CapsLock, Unknown(int) }` | A key by its meaning: a character's key is that character, lower case for a letter; shift is in the modifiers and the typed text is the `Text` event. `Unknown` holds the system's code (an X11 key symbol). `Eq`, `Hash` |
| `struct Modifiers { shift: bool, ctrl: bool, alt: bool, meta: bool }`, `modifiers(shift, ctrl, alt, meta)`, `no_modifiers()` | The modifier keys held (`meta`: the logo key). `Eq`, `Hash` |
| `enum Button { Left, Middle, Right, Back, Forward, Other(int) }` | A pointer's button. `Eq`, `Hash` |
| `term_key(k: Key, m: Modifiers) -> Option<term.Key>` | The key as std.term reads it from a terminal: `Ctrl(c)`, `Alt(c)`, shift's upper-case letter; `None` for a modifier key alone or an unknown one. Code that handles keys can serve a window and a terminal alike |
| `Event`'s `Format`, `parse_event(line) -> Result<Event, str>`, `parse_events(text) -> Result<[Event], str>` | The text form, one event a line (the table above); `parse_events` skips empty lines and lines starting with `#`, and its error names the line (`2: unknown event 'wiggle'`). A `Text` event holds the rest of its line, so a text with a line break has no text form |
| `key_name(k) -> str`, `key_of_name(name) -> Option<Key>` | A key's name in the text form: its character, `space`, or its name in lower case (`pageup`, `f5`, `unknown:65027`) |
| `enum WindowError { Unsupported(str), NoDisplay(str), Refused(str), Protocol(str), Mismatch(str), Closed, Io(IoError) }` | Why a window failed: no windows on the target (D132), no display to open one on, the display server refused the connection (its reason), it said something this module doesn't understand, a picture of the wrong size, the window closed, the connection's error. `Eq`, `message()`, `Format` (D168) |

## Headless windows

A headless window is a window in memory: its first event is `Resize(width, height, scale)`, then the events `inject` gives it, in order, then a `Frame` when one was asked for; `next_event` is `None` once neither is left, so a program's event loop ends when its script does. `present` keeps the picture, which starts white, and a `Resize` keeps what fits of it.

| Item | Meaning |
| --- | --- |
| `Window`: `inject(var self, e: Event)` | The event given after those before it (on another backend it does nothing) |
| `Window`: `picture() -> Image8` | Every picture presented, RGBA, as the window shows it (blank on another backend) |
| `Window`: `presented() -> int` | How many pictures were presented |
| `Window`: `advance(var self, ns: int64)` | The virtual clock moved on. Each `Frame` carries the clock's time and moves it on by `FRAME_NS`, so a test of an animation needs no sleep ([[Project/GUI-plan/Testing-and-automation]]) |

`open` gives a headless window when the environment has `MYLA_WINDOW=headless`, so a whole program runs in a test: at the scale `MYLA_WINDOW_SCALE` (1 by default), with the events of the file `MYLA_WINDOW_EVENTS` (in the text form) injected. A bad file is `NoDisplay` naming the file and the line.

Pictures are the same from both runners, to the byte, but painting is about 3,000 times slower interpreted ([[Project/GUI-plan/Rendering]]): keep interpreted pictures to a few dozen pixels a side, and compare real-sized ones natively (`myla test --native`). `examples/window_counter.my` counts key presses in a headless window and prints its picture's CRC-32; run with `show`, it opens a real window.

## On Linux: X11

Not yet: X11 comes with [[MYLA-986]]; `open` without `MYLA_WINDOW=headless` is `NoDisplay` without `DISPLAY` and `Unsupported` with it.

## Other targets

Windows (`user32` and `gdi32`) and the browser (a canvas) are later backends, `Unsupported` until then; wasm32 under WASI has no display at all. Headless windows work everywhere.
