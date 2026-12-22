# std.window

Windows, their events and a surface to show pixels on (D314, [[MYLA-985]]). It is to drawing what [[Language/Standard-library/Term]] is to text: the place the pictures of [[Language/Standard-library/Draw]] and [[Language/Standard-library/Font]] go. A window's backend is chosen when it is made: the system's (X11 on Linux, [[#on-linux-x11]]; `user32` on Windows, [[#on-windows]]) or a headless one in memory, which runs on every target and under the interpreter, for tests. There is no primitive: the headless backend is plain Myla, X11 is spoken over std.net's Unix-domain socket ([[MYLA-984]]), and Windows' windows are std.platform's. The framework above it, widgets and layout, isn't in std ([[Project/GUI-plan]]).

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
| `open(title: str, width: int, height: int) -> Result<Window, WindowError>` | The system's window: on Linux an X11 window on the display `DISPLAY` names ([[#on-linux-x11]]), on Windows a window of `user32`'s ([[#on-windows]]); `NoDisplay` when there is none, `Unsupported` on another target. With `MYLA_WINDOW=headless` in the environment, a headless one instead ([[#headless-windows]]) |
| `headless(width: int, height: int, scale: float) -> Window` | A window in memory, on every target. A size below 1 is a runtime error |
| `Window`: `async next_event(var self) -> Option<Event>` | The next event, the task waiting for it (the other tasks run) until an event, a frame due or a wake ([[#waking-a-window]]); `None` once the window is closed |
| `Window`: `waker(var self) -> Waker` | The window's waker, made at the first call (every call gives the same one): a handle any task or actor may keep, whose `wake()` ends the window's wait with `Event.Wake` ([[#waking-a-window]]) |
| `Window`: `present(var self, img: Image8, damage: [Rect]) -> Result<(), WindowError>` | The picture shown: an RGBA `Image8` as std.draw's `Canvas.image` holds it (another layout is converted), the rectangles `damage` of it, or all of it for `[]`. `Mismatch` when its size isn't the window's (paint at the size the last `Resize` gave), `Closed` after `close` |
| `Window`: `request_frame(var self)` | One `Frame` event asked for, given once the frame is due: on X11 a sixtieth of a second after the last one; headless, as soon as no other event waits. Ask again for the next |
| `Window`: `set_title(var self, title)`, `title()`, `size() -> (int, int)`, `scale() -> float`, `is_headless()`, `id() -> int64` | The title the window manager shows; the size and scale the last `Resize` gave; the system's id of the window (an X11 XID, 0 headless) |
| `Window`: `origin(var self) -> Option<(int, int)>`, `to_screen(var self, x: int, y: int) -> Option<(int, int)>` | The client area's top-left corner on the screen in device pixels, and a point of the client area there ([[MYLA-1590]]: what an accessibility bridge needs for boxes in screen coordinates): X11's from the window manager's ConfigureNotify or a TranslateCoordinates round trip ([[#on-linux-x11]]); Windows' from `ClientToScreen` at each call ([[MYLA-1615]]), negative on a screen left of or above the first; a headless window's where `set_origin` put it, (0, 0) at first. `None` in a page (a browser tells no page where its canvas is on the screen), on Wayland's own windows when they come (it has no screen coordinates), and once closed |
| `Window`: `set_origin(var self, x: int, y: int)` | A headless window moved to (`x`, `y`) of its imagined screen, as a window manager would move a real one; nothing on the other backends |
| `Window`: `screenshot(var self) -> Result<Image8, WindowError>` | What the window shows, read back from the system (X11's GetImage), RGBA; a headless window's picture |
| `Window`: `close(var self)` | The window closed: `next_event` gives `None` from then on, `present` `Closed` |
| `Window`: `set_clock(var self, now_ns: () -> int64)`, `now() -> int64` | The frame clock injected: `Frame` events carry its time. By default the system's monotonic clock, and a headless window's virtual one |
| `FRAME_NS: int64` | A frame's length, 16,666,667 ns |
| `CLIPBOARD_WAIT_MS: int` | How long `clipboard()` waits for the clipboard's owner, 2,000 ms ([[#the-clipboard-the-pointers-shape-and-the-frame]]) |

A `Window` is a struct the program owns, changed by `var self` methods, as a `TcpStream` is. A copy reaches the same connection but keeps its own size, title and queue: keep one, in one task.

## Waking a window

A task that reads a window often has other things to wait for: the results of work running in other tasks, messages from an actor, a timer. There is no `select` over channels; instead the window's wait can be ended from outside ([[MYLA-1190]], D361, proposed). `w.waker()` gives a `Waker`, a handle (copies reach the same window, as a `task.Notifier`'s do) that the other tasks keep, and `wk.wake()`, which never waits, makes the window's waiting `next_event` return `Event.Wake`, or its next one return it without waiting. The pattern: the other task posts its message (a `task.Channel`, the program's inbox) and then wakes; the window's task, after every event, takes what its inbox holds without waiting (`try_recv`).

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

How it waits: the window's task parks on the waker's notifier, and the backend's own wait (X11's socket, Windows' event) runs as a task of its own that notifies the same notifier when the window has something; the window's task then cancels it and takes what it read. A `wake()` is `notify_all()`, which the window tells from its own notification by the notifier's generation (`task.Listener.notified()`). No primitive is involved, and a window nobody asked a waker of waits as before. A headless window never waits: with nothing left (no event, no frame, no wake) `next_event` is `None`.

## The clipboard, the pointer's shape and the frame

What a framework asks of the system around its window beside pictures and events ([[MYLA-1042]], [[MYLA-1140]], [[MYLA-1043]], [[MYLA-1141]], [[MYLA-1432]]; D383, D384, proposed): text to copy and paste, the pointer's shape over a control, the title bar in the theme's colours.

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
| `Window`: `async clipboard(var self) -> Result<str, WindowError>` | The clipboard's text, whoever put it there; `""` when there is none or it holds no text. The task waits for its owner's answer, at most `CLIPBOARD_WAIT_MS` (2,000), then `Protocol` |
| `Window`: `async set_selection(var self, text)`, `async selection(var self)` | The same for the selection a middle click pastes (X11's `PRIMARY`); where the system has none (Windows, headless), the program's own |
| `Window`: `share_clipboard(var self, other: Window)` | A headless window's clipboard and selection shared with the headless window `other`'s (else nothing changes) |
| `Window`: `set_cursor(var self, c: Cursor)`, `cursor() -> Cursor` | The pointer's shape while it is over the window, until the next call; the shape asked for last (`Arrow` at first) |
| `enum Cursor { Arrow, Text, Hand, ResizeHorizontal, ResizeVertical, ResizeTopLeft, ResizeTopRight, Move, NotAllowed, Wait, Progress, Crosshair }` | The shapes: the arrow, an I-beam, a pointing hand, double arrows (`ResizeTopLeft` from the top left to the bottom right, `ResizeTopRight` the other diagonal), four arrows, a refusal, busy, busy but answering, a crosshair. `Eq`, `Hash` |
| `Window`: `set_frame_colors(var self, dark: bool, caption: Option<Color> = None, text: Option<Color> = None, border: Option<Color> = None)`, `frame_colors() -> FrameColors` | The system's frame in a theme's colours where the platform takes them: a dark title bar, and the title bar's, its text's and the border's colours (std.image's `Color`, alpha ignored; `None`: the system's). What was asked last |
| `struct FrameColors { dark: bool, caption: Option<Color>, text: Option<Color>, border: Option<Color> }`, `no_frame_colors()` | The colours asked for; the frame as it comes (light, the system's colours). `Eq` |
| `Window`: `protocol_errors(var self) -> int` | How many errors the display server reported for requests nobody waited for, after a round trip (X11: a cursor it couldn't make, a property it refused); 0 elsewhere. For tests |

**Why the clipboard is awaited** (D383). Reading another program's clipboard is a conversation on X11 (ConvertSelection, then the owner's answer as a `SelectionNotify`, a large text in pieces), and a wait for a program that holds it open on Windows, so `clipboard()` is `async`, and `set_clipboard` too, as it may wait for the same. A framework's window belongs to one task that awaits `next_event`; it reads the clipboard in that task, where a paste is handled (ctrl+v on the focused field): while it waits, the window goes on reading its connection, the events that come are kept in its queue, in order, for the next `next_event`, a wake stays pending, and the requests of other programs for this window's own clipboard are answered. Nothing is swallowed, and the paste goes to the field that asked, with no state to keep across events. The cost: no frame is painted during the wait, which is a few milliseconds from a live program, instant from the window's own clipboard (no round trip), and at most `CLIPBOARD_WAIT_MS` from one that doesn't answer. An event answering a request (`Event.Clipboard(text)`) would have made every program keep where the paste goes while focus can move, and added a variant to `Event`, which every exhaustive `match` of it would have to name.

**Text only, for now.** UTF-8 in and out. Other formats (images, file lists, rich text) would come as `set_clipboard_data(format: str, data: [uint8])` and `clipboard_data(format) -> Result<Option<[uint8]>, WindowError>` with MIME names, beside `clipboard_formats()`; X11 names its targets by MIME type already, Windows registers formats by name.

**The pointer's shape and the frame are hints** (D384): they return nothing. A shape the system lacks is shown as the nearest it has, and a frame colour the platform or the window manager ignores leaves the frame as it was; a program has nothing to do differently either way, and `cursor()` and `frame_colors()` say what was asked, which a test reads.

**Headless.** The clipboard is a window's own and its copies' (an actor's), shared with another headless window by `share_clipboard`: Myla has no global variables (D28), so two windows made apart can't meet otherwise. Its cursor and frame colours are only recorded. A test driver copies and pastes without a display.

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
| `enum WindowError { Unsupported(str), NoDisplay(str), Refused(str), Protocol(str), Mismatch(str), Closed, Io(IoError) }` | Why a window failed: no windows on the target (D132), no display to open one on, the display server refused the connection (its reason), it said something this module doesn't understand, a picture of the wrong size, the window closed, the connection's error. `Eq`, `message()`, `Format` (D168) |

## Headless windows

A headless window is a window in memory: its first event is `Resize(width, height, scale)`, then the events `inject` gives it, in order, then a `Frame` when one was asked for, then a `Wake` when its waker was woken; `next_event` is `None` once none is left (it never waits), so a program's event loop ends when its script does. `present` keeps the picture, which starts white, and a `Resize` keeps what fits of it.

| Item | Meaning |
| --- | --- |
| `Window`: `inject(var self, e: Event)` | The event given after those before it (on another backend it does nothing) |
| `Window`: `picture() -> Image8` | Every picture presented, RGBA, as the window shows it (on X11, the pictures as presented, which `screenshot()` reads back from the server) |
| `Window`: `presented() -> int` | How many pictures were presented |
| `Window`: `advance(var self, ns: int64)` | The virtual clock moved on. Each `Frame` carries the clock's time and moves it on by `FRAME_NS`, so a test of an animation needs no sleep ([[Project/GUI-plan/Testing-and-automation]]) |

`open` gives a headless window when the environment has `MYLA_WINDOW=headless`, so a whole program runs in a test: at the scale `MYLA_WINDOW_SCALE` (1 by default), with the events of the file `MYLA_WINDOW_EVENTS` (in the text form) injected. A bad file is `NoDisplay` naming the file and the line.

Pictures are the same from both runners, to the byte, but painting is about 3,000 times slower interpreted ([[Project/GUI-plan/Rendering]]): keep interpreted pictures to a few dozen pixels a side, and compare real-sized ones natively (`myla test --native`). `examples/window_counter.my` counts key presses in a headless window and prints its picture's CRC-32; run with `show`, it opens a real window.

## On Linux: X11

On x86-64 and aarch64 Linux `open` speaks the X11 core protocol itself, in Myla (`std.window_x11`, [[MYLA-986]]), so it reaches every X server and, through XWayland, every Wayland desktop. The window manager draws the frame and the title bar.

![examples/window_counter.my run with `show` on Xvfb, after three key presses](window-counter-x11.png)

- **The connection.** `DISPLAY` says where: `:0` (or `:0.0`, `unix:0`) is this machine's socket `/tmp/.X11-unix/X0`, then its abstract name; `host:0` is TCP port 6000 on `host`. The authorization is the MIT-MAGIC-COOKIE-1 of the file `XAUTHORITY` names, else `~/.Xauthority`, for this machine's host name (or any, for a wild entry); without one, nothing is sent, which a server that allows local clients accepts. A server that refuses says why (`Refused`); no display is `NoDisplay` naming what failed.
- **The setup.** The client says it is little-endian and reads the first screen's root window and visual, the image byte order and the largest request; BIG-REQUESTS is turned on when the server has it. A root visual that isn't 24-bit TrueColor in 32-bit pixels (`0xRRGGBB`) is `Unsupported`, the rare case today.
- **The window.** CreateWindow with a white background, then its title as `WM_NAME` (its ASCII) and `_NET_WM_NAME` (UTF-8), `WM_PROTOCOLS` with `WM_DELETE_WINDOW` (the close button is a `Close` event, not the connection's end), MapWindow. `set_title` changes both names; `close` destroys the window and closes the connection.
- **Pictures.** `present` converts each damaged rectangle from RGBA to the server's 32-bit words (B, G, R, 0 for LSBFirst; alpha dropped, as the window is opaque) and sends it with PutImage as a ZPixmap, cut by rows to fit the largest request. The window keeps the picture shown, so the server's Expose is answered without the program. `screenshot()` reads the window back with GetImage; `id()` is the window's XID.
- **Events.** Key press and release, with the key symbols of GetKeyboardMapping (read again when the mapping changes): the key is the unshifted symbol's meaning, the modifiers Shift, Control, Mod1 (alt) and Mod4 (the logo key), and a press types the shifted column's character (caps lock shifts a letter) as `Text`, unless control, alt or the logo key is held; Latin-1 and the Unicode range of key symbols type, the rest don't. Buttons 1 to 3 are `Left`, `Middle` and `Right`, 8 and 9 `Back` and `Forward`, 4 to 7 the wheel's `Scroll` (a press only); motion is coalesced to the last one read; focus in and out; a size change (ConfigureNotify) is a `Resize`.
- **The place on the screen** ([[MYLA-1590]]). `origin()` is the root window's coordinates of the window's corner: a window manager's synthetic ConfigureNotify (ICCCM 4.1.5: sent when it moves the frame, in the root's coordinates) is taken as it is; the server's own ConfigureNotify (in the parent's coordinates, a frame's under a reparenting window manager) and a ReparentNotify make it unknown, and the next `origin()` asks with TranslateCoordinates, a round trip, keeping the answer. A window manager that moves the frame without telling the client leaves the last answer standing.
- **Waiting.** `next_event` waits on the socket with the task suspended (std.net's reactor), so timers and other tasks run beside it; with a frame asked for, it waits at most until the frame is due, in steps no longer than a frame. With a waker, the read runs as a task of its own and the window's task waits on the waker's notifier ([[#waking-a-window]]); an idle window costs no CPU and no system call.
- **Scale.** The resource manager's `Xft.dpi` on the root window (`RESOURCE_MANAGER`), divided by 96; 1 without it. The window isn't told again when it changes.

- **The clipboard** ([[MYLA-1042]]). `set_clipboard` and `set_selection` take the `CLIPBOARD` or `PRIMARY` selection (SetSelectionOwner, then GetSelectionOwner to see it took); from then on the window answers other clients' `SelectionRequest`s while its task reads its events (in `next_event`, and during a `clipboard()` of its own): `TARGETS`, `UTF8_STRING`, `TEXT`, `text/plain;charset=utf-8` and `text/plain` as UTF-8, `STRING` as Latin-1 (`?` for what it lacks); a text past the core protocol's largest request (about 256 KiB) goes by INCR, a piece each time the requestor deletes the property. A `SelectionClear` (another client took it) forgets the text. `clipboard()` of a selection the window owns is its own text, without a round trip; else ConvertSelection as `UTF8_STRING` (then `STRING`, for an owner that refuses it) into a property of the window, the `SelectionNotify`, the property read and deleted, INCR's pieces as they come (PropertyNotify); each step waits at most `CLIPBOARD_WAIT_MS`. **The text goes with the program**: there is no hand-over to a clipboard manager (`SAVE_TARGETS`, [[MYLA-1433]]), so what a program copied can't be pasted once it has exited, unless a manager took it by itself.
- **The pointer's shape** ([[MYLA-1043]]). From the core `cursor` font, which every X server has: `left_ptr`, `xterm`, `hand2`, `sb_h_double_arrow`, `sb_v_double_arrow`, `top_left_corner`, `top_right_corner`, `fleur`, `X_cursor` (not allowed), `watch` (both busy shapes) and `crosshair`, black on white, set with ChangeWindowAttributes; each made once. On a modern desktop they look like X11 of the 1990s, not like the theme's cursors around them: the themes are Xcursor's files, which need finding and parsing and the RENDER extension's cursors ([[MYLA-1434]]).
- **The frame** ([[MYLA-1432]]). `set_frame_colors` sets `_GTK_THEME_VARIANT` to `dark` or `light` on the window, which GNOME's Mutter reads to draw a dark title bar; most other window managers (KWin, Xfwm4, Openbox, tiling ones) draw their own theme whatever it says. The colours themselves have no X11 property and are only recorded.

Not yet ([[MYLA-1041]], [[MYLA-1044]]): the shared-memory extension (pictures through shared memory instead of the socket) and input methods (composed characters of other scripts). A dead key or a compose sequence types nothing yet.

## On Windows

On x86-64 Windows `open` makes a window of `user32`'s and shows its pictures with `gdi32` ([[MYLA-1106]], `std.window_windows` over std.platform's `window_*` functions; D343, proposed). A program that opens no window imports neither DLL.

![examples/window_counter.my run with `show` under Wine on Xvfb, after three keys posted to it: Wine's rendering, not Windows'](window-counter-wine.png)

- **A thread of its own.** Windows gives a window's messages to the thread that made it, and a task may resume on any worker, so each window has a thread of the runtime's that creates it and runs its message loop; its window procedure is the runtime's too (assembly: the thread has no state of the runtime's and never allocates). The scheduler doesn't change.
- **Events.** The window procedure puts each message std.window reads in a ring of the window's, with the modifiers held then and the character the key makes, and sets an event that `next_event` waits for through the poller, the task suspended (with a waker, in a task of its own: [[#waking-a-window]]). Size (`WM_SIZE`, not while minimized), focus, the close button and alt+F4 (`WM_CLOSE`: only an event, the program decides), keys by their virtual-key codes (the number pad's digits and operators as characters, other keys by the character their key makes in the layout), typed text (`WM_CHAR`, a character past the BMP from its two halves; control characters type nothing), the pointer, its buttons (a button pressed captures the pointer until it is released; X buttons are `Back` and `Forward`) and both wheels (a notch, 120, is 1). Alt alone doesn't open the system menu, and alt with a letter doesn't beep.
- **Pictures.** `present` converts each damaged rectangle to BGRX words (std.image's `to_bgra`), copies it into the window's picture under a lock and invalidates it; the window's thread paints it with `SetDIBitsToDevice` (the class's white brush under a new size). `screenshot()` reads the window back with `BitBlt` of its DC after `UpdateWindow`; `id()` is the HWND.
- **Scale.** The process is DPI aware (`SetProcessDPIAware`): sizes are pixels and the scale is the screen's dots per inch over 96, read when the window opens.
- **Native code only.** Under the interpreter (`myla interp` on Windows; `myla run` builds) a window can't be opened ([[MYLA-1144]]).

- **The clipboard** ([[MYLA-1140]]). `CF_UNICODETEXT`, which Windows also makes of the other text formats: `set_clipboard` converts to UTF-16 in memory of `GlobalAlloc`'s and hands it over (`OpenClipboard` with the window's HWND, `EmptyClipboard`, `SetClipboardData`), `clipboard()` reads it back to its NUL (a lone surrogate becomes U+FFFD). While another program holds the clipboard open, `OpenClipboard` fails: the task tries again every 10 ms for about half a second (sleeping, the other tasks running), then `Protocol`. Unlike X11's, the text stays on the clipboard after the program exits. Windows has no selection: `set_selection` and `selection` keep the window's own text.
- **The pointer's shape** ([[MYLA-1141]]). The system's cursors (`LoadCursorW`: `IDC_ARROW`, `IDC_IBEAM`, `IDC_HAND`, `IDC_SIZEWE`, `IDC_SIZENS`, `IDC_SIZENWSE`, `IDC_SIZENESW`, `IDC_SIZEALL`, `IDC_NO`, `IDC_WAIT`, `IDC_APPSTARTING`, `IDC_CROSS`), in the user's cursor scheme and size. `set_cursor` stores the cursor in the window's record, which the window procedure gives `WM_SETCURSOR` in the client area (the frame keeps its own resize arrows); when the pointer is over the window it is put where it is (`SetCursorPos`), which makes Windows ask again, so the shape changes at once (a `PointerMove` to where the pointer already was may follow).
- **The frame** ([[MYLA-1432]]). `DwmSetWindowAttribute` of `dwmapi.dll`: `DWMWA_USE_IMMERSIVE_DARK_MODE` (20, or 19 on Windows 10 before 20H1) for `dark`, and on Windows 11 `DWMWA_CAPTION_COLOR` (35), `DWMWA_TEXT_COLOR` (36) and `DWMWA_BORDER_COLOR` (34) as COLORREFs, `DWMWA_COLOR_DEFAULT` for `None`. A Windows that doesn't know an attribute refuses it, which is no error: Windows 10 takes the dark title bar and ignores the colours. A program that never sets them doesn't import `dwmapi.dll`.

Not yet ([[MYLA-1142]] to [[MYLA-1144]]): input methods (an IME's composition), per-monitor DPI and `WM_DPICHANGED`, drag and drop.

## In a web page: wasm32

On wasm32 `open` asks the program's host for a canvas ([[MYLA-1145]], [[MYLA-1146]]; D344, D345): `std.window_page` over std.platform's `window_*` functions, which are the imports of a module of their own, `myla_window` (`open`, `size`, `present`, `take`, `title`, `frame`, `cursor`, `clipboard_set`, `clipboard_get`, `grab`, `close`, and `access` for the accessibility mirror; each gives an errno as WASI's calls do). Only a program that calls `open` imports them: a hello world's module imports WASI alone, as does a program that uses headless windows only. A page's host is `tools/wasm/window_host.mjs` (`runWindowProgram(canvas, fetch("app.wasm"), {args})`, the page `tools/wasm/window.html`); under Node `tools/wasm/run.mjs` serves a fake canvas that keeps the picture (`MYLA_CANVAS_SCALE`, `MYLA_CANVAS_EVENTS`, `MYLA_CANVAS_FRAMES`; `MYLA_CANVAS_MIRROR` names a file for its accessibility mirror's tree), which `tests/burn/test_window_page.py` compares with the headless window's. A host without a canvas (plain WASI) gives `Unsupported`.

- **Size and scale.** `open(title, width, height)` asks for `width` by `height` CSS pixels; the window's size in pixels is that times the device pixel ratio, its scale the ratio (a headless window's size is in pixels). The canvas's own pixels are the program's picture's: `present` makes them its size first. A resize of the canvas's box (its container's, on a page that lets it fill one) or a zoom is a `Resize`.
- **Events.** Records of four i32 words `[kind][a][b][c]` (resize, key, text, pointer, button, wheel, focus, close, frame), positions in eighths of a pixel. Pointer events, captured while a button is down; the wheel in notches (100 CSS pixels, a third of a line, or a page is one); keys by the DOM's `key`: a character's key is that character in lower case (so shift+1 is `!`, not `1`), named keys and F1 to F24 by name, others `Unknown(keyCode)`; text typed through a hidden text area, so dead keys and an input method's composition type what they compose; focus is the text area's. With the accessibility mirror (below) the keys, the text and the focus are its elements' instead, to the same events. Text typed in a row is one `Text` event, and motions in a row one `PointerMove`.
- **Frames and waiting.** `request_frame` asks the host for one `requestAnimationFrame`, whose `Frame` carries the system clock. The window waits on a descriptor the host gave it, through the poller: on a page `poll_oneoff` suspends the whole program (JSPI) until the canvas has an event or a timer is due, so an idle program costs nothing. The waker is std.task's notifier, as everywhere (on one worker a wake just makes the waiting task ready).
- **The clipboard** goes through `navigator.clipboard`, which the browser may refuse (no permission, not a secure context): `Unsupported`. The selection is the window's own.
- **The pointer's shape** is a CSS cursor (`default`, `text`, `pointer`, `ew-resize`, `ns-resize`, `nwse-resize`, `nesw-resize`, `move`, `not-allowed`, `wait`, `progress`, `crosshair`). The title is the document's. A page has no frame: `set_frame_colors` only records what was asked. `screenshot()` reads the canvas back; `id()` is the canvas's descriptor.
- **One window a program**, on the page's own thread; a second `open` fails. Blocking code (a busy loop, a synchronous read) holds the page.
- **The accessibility mirror** ([[MYLA-1588]], D455; [[Architecture/UI#the-browsers-mirror]]): a page's host keeps invisible elements over the canvas for screen readers (`tools/wasm/mirror.mjs`; `runWindowProgram`'s `mirror: false` keeps none). `std.window_page`'s `mirror()` is the page's (`Err(cause)` where the host has none: `UNSUPPORTED` off wasm32), `Mirror.send(text)` gives it a message (lib/ui's `ui/mirror.my` sends its accessibility tree, as JSON by element number), `Mirror.take()` takes the actions its elements were given (a screen reader's press, focus, a field's text: `<eid> <action> <bytes>:<text>\n` each), `Mirror.wait()` waits for some (its queue is a descriptor of its own, for the poller). One import does it all: `access(ptr, len, buf, cap, out)`, std.platform's `window_access(text, take)`.

Browsers: the page needs WebAssembly's JavaScript Promise Integration (`WebAssembly.Suspending`, `WebAssembly.promising`), which the Chromium here has (157, on by default, 2026-12-06); a browser without it gets a message instead of the demo (`canRunWindows()`). Node 22's V8 lacks this API.

## Other targets

wasm32 under plain WASI has no display: `open` is `Unsupported`. Headless windows work everywhere.
