---
id: MYLA-985
title: "std.window: windows, events and a surface; the headless backend"
type: feature
status: done
priority: high
labels: [stdlib, gui, platforms, design]
---
D314: the window layer is a std module. This task is its interface and the backend that needs no display ([[Project/GUI-plan/Architecture#the-window-module]], [[Project/GUI-plan/Testing-and-automation]]).

- **Owns:** `lib/std/window.my` (new), `docs/Language/Standard-library/Window.md`, a row of the index, [[Language/Targets]]' new row
- **Package:** W of round 8, beside [[MYLA-984]]
- Work by the lane rules of [[Project/Follow-up-plan#round-8-2026-12-01]]: touch only the files this task owns; don't commit seeds or `selfhost/embedded_std.my`.

- [x] The interface, as a short proposal in this task first (the owner reads it before the X11 backend builds on it): `Window`, `Event` (close, resize with scale, frame, key, text, pointer move and button, scroll, focus), `Key` and `Modifiers` (shared with or converted from `std.term.Key`), `WindowError` with `Unsupported` (D132), `open(title, width, height)`, `await w.next_event()`, `w.present(img: Image8, damage: [Rect])`, `w.request_frame()`, `w.set_title`, `w.close()`

## Proposal: the interface (2026-12-02, before the code)

`import std.window as window`, `from std.window import Window, Event, Key, Modifiers, Button`. One struct, `Window`, whose backend is chosen when it is made; the program owns it (`var w`) and calls `var self` methods on it, as it does a `TcpStream`'s. Not an actor: an actor's every call is async and `present` is not; a copy of a window reaches the same connection but keeps its own size and queue, so keep one.

```myla fragment
pub enum Event {
    Close                              // the close button, the window manager's close
    Resize(int, int, float)            // the size in pixels and the display scale; the first event of every window
    Frame(int64)                       // a frame asked for by request_frame is due: the clock's time, in ns
    Key(Key, Modifiers, bool)          // a key pressed (true) or released, by its meaning in the layout
    Text(str)                          // the characters a key press typed
    PointerMove(float, float)          // in pixels, from the top left
    PointerButton(Button, bool, float, float)
    Scroll(float, float)               // steps: x right, y down (a wheel's notch is 1)
    Focus(bool)
}
pub enum Key { Char(char), Enter, Tab, Backspace, Escape, Up, Down, Left, Right, Home, End, PageUp, PageDown,
               Insert, Delete, F(int), Shift, Control, Alt, Meta, CapsLock, Unknown(int) }
pub struct Modifiers { shift: bool, ctrl: bool, alt: bool, meta: bool }
pub enum Button { Left, Middle, Right, Back, Forward, Other(int) }
pub enum WindowError { Unsupported(str), NoDisplay(str), Refused(str), Protocol(str), Mismatch(str), Closed, Io(IoError) }

pub fun open(title: str, width: int, height: int) -> Result<Window, WindowError>   // the system's, or MYLA_WINDOW's
pub fun headless(width: int, height: int, scale: float) -> Window                  // always, every target
pub fun term_key(k: Key, m: Modifiers) -> Option<term.Key>                         // the shared meaning with std.term
pub fun parse_events(text: str) -> Result<[Event], str>                           // `key ctrl+a down`, one a line; Event's Format writes them
// impl Window:
//     async fun next_event(var self) -> Option<Event>        // None once closed (headless: once nothing is left)
//     fun present(var self, img: Image8, damage: [Rect]) -> Result<(), WindowError>   // RGBA as std.draw paints; [] = all
//     fun request_frame(var self)                             // one Frame event, at the next frame
//     fun set_title(var self, title: str)
//     fun close(var self)
//     fun size(self) -> (int, int); fun scale(self) -> float; fun title(self) -> str
//     fun set_clock(var self, now_ns: () -> int64)           // the frame clock, injected
// headless only (on another backend inject does nothing, picture is blank):
//     fun inject(var self, e: Event); fun picture(self) -> Image8; fun presented(self) -> int
//     fun advance(var self, ns: int64); fun now(self) -> int64
```

- `Key` is the window's own: a window has releases, modifiers apart from the key, and modifier keys of their own, which `std.term.Key` (`Ctrl(char)`, `Alt(char)`) folds together. `term_key` converts, so code that handles keys can serve both.
- A frame is asked for, never pushed: `request_frame()`, then one `Frame(t)` once the frame is due (60 a second on X11). Headless, it comes as soon as no injected event is waiting, at the virtual clock's time, which then moves on by a sixtieth of a second; `advance` moves it too; `set_clock` replaces it on any backend.
- `MYLA_WINDOW=headless` makes `open` headless (scale `MYLA_WINDOW_SCALE`, 1 by default; its events `MYLA_WINDOW_EVENTS`, a file in `parse_events`' form), so a whole program runs in a test.
- No primitive: the headless backend is plain Myla; X11 ([[MYLA-986]]) is std.net's Unix socket.

Proposed decision:

| # | Date | Decision | Rationale |
|---|------|----------|-----------|
| D328 | 2026-12-02 | **`std.window`'s `Window` is a struct the program owns, with `var self` methods; `next_event` is the only async one** ([[MYLA-985]]). Its `Key` is its own enum with `term_key` to std.term's; a frame is asked for (`request_frame`) and comes as an event with the injected clock's time; the headless backend is chosen by `headless(…)` or by `MYLA_WINDOW=headless` at `open` | An actor would make `present` and every setter async and can't implement a trait; a window's keys have releases and separate modifiers, which std.term's can't hold; frames on request let an idle program sleep and a test count them; an environment variable lets the same program run headless in a suite |

- [x] Backends chosen at `open`: `window.headless(width, height, scale)` always; the system's by `open`; `MYLA_WINDOW=headless` makes `open` headless, for tests of whole programs
- [x] The headless backend: `present` keeps the picture (`w.picture() -> Image8`), events are injected (`w.inject(e)`), frames come when asked for; no primitive, so it runs interpreted and on every target
- [x] The frame clock injected, so a test advances time ([[Project/GUI-plan/Testing-and-automation#what-it-needs]])
- [x] An example: a window that draws a counter with std.draw and std.font and counts key presses, run headless in the suites (its picture compared natively) and by hand on a display once [[MYLA-986]] exists
- [x] `Window.md`; the lazy-loading guard (D258, D283) unchanged for a hello world

## What was built (2026-12-02, round 8 lane W)

The interface as proposed above, plus `id()` and `screenshot()` (X11's XID and GetImage; a headless window's picture), which the end-to-end test of [[MYLA-986]] needed. Public names of `std.window`: `open`, `headless`, `Window` (`next_event`, `present`, `request_frame`, `set_title`, `title`, `size`, `scale`, `close`, `is_headless`, `id`, `screenshot`, `set_clock`, `now`, `inject`, `picture`, `presented`, `advance`), `Event`, `Key`, `Modifiers`, `modifiers`, `no_modifiers`, `Button`, `WindowError`, `FRAME_NS`, `term_key`, `key_name`, `key_of_name`, `key_of_keysym`, `parse_event`, `parse_events`.

**Evidence.**

- Before: `python3 -m unittest tests.burn.test_window` failed 4 of 4 (no module `std.window`). After: the headless tests pass (events in order, frames and their virtual clock, a picture whole and by a damaged rectangle, `Mismatch`, a resize keeping the picture, the close; `MYLA_WINDOW=headless` with an events file and a bad one; `NoDisplay` without `DISPLAY`), interpreter and native output equal.
- `build/myla test lib/std/window.my --stdlib lib`: 39/39; `--native`: 39/39 (the text form, key names, `term_key`, keysyms, modifiers, scroll buttons). `build/myla check … --target aarch64-linux | wasm32-wasi | x86_64-windows`: ok.
- `examples/window_counter.my`: registered in `test_examples_run` and `test_examples_compile`; its two `#test` cases pass interpreted and `--native` (the bitmap-font picture's CRC-32 `4013380165`); headless it prints the 64×32 picture a character a pixel and `crc 656441744`, the same from `myla run` and the built program. Run with `show` on Xvfb and three key presses sent: [[docs/Language/Standard-library/window-counter-x11.png]] (sha256 `0fc1443d…bd8ef`), the digit 3 in the test font and three bars; it printed `3 keys` after Escape.
- [[Language/Standard-library/Window]], an index row on [[Language/Standard-library]], [[Language/Targets]]' row, the skill's section (both copies). Its tested block prints the same from both runners.
- The lazy-loading guard: `python3 -m unittest tests.burn.test_lazy_std`, 11 tests OK (a hello world loads none of it).
- `scripts/bootstrap.sh`: `OK: byte-identical fixpoint reached`.

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
