# Windows on Wayland

How `std.window` opens a window on a Wayland compositor, without XWayland and without a library ([[MYLA-1940]] to [[MYLA-1947]]; decisions D599 to D605, proposed). The reader's page is [[Language/Standard-library/Window]].

[TOC]

## The parts

| Module | Has |
| --- | --- |
| `std.window.wayland` | the wire format, the connection, its one window, pictures, input, selections (`Conn`, `WlEvent`) |
| `std.window.xkb` | the keymap's text and what each key gives (`parse_keymap`, `Keymap`) |
| `std.window.keys` | shared with X11: the symbols' names and characters, dead keys, the compose key |
| `std.window.cursor` | the pointer's pictures from the desktop's cursor theme |
| `std.platform` | `sock_send_fd`, `sock_recv_fds`, `shared_memory`, `map_shared`, `open_pipe`: Linux's alone |
| `std.window` | `WaylandWindow`: `WlEvent`s made into `Event`s, the waiting |

No primitive of the compiler came with it: the platform functions are system calls through `__syscall5`, so there is nothing to stage.

## Which one a program gets

`open` tries Wayland when `WAYLAND_DISPLAY` is set, and X11 when that fails for any reason or it isn't set. `MYLA_WINDOW=x11` and `MYLA_WINDOW=wayland` force one, beside `MYLA_WINDOW=headless`. `Window.shown_by()` says which it became.

Interpreted (`myla interp`), a program has no shared memory: `shared_memory` answers `Unsupported` (`B_SHARED_MEMORY`), and the window is X11's.

## What is different from X11

- **The compositor says the size, the picture answers.** A `configure` is acknowledged only by the `present` of a picture of its size (at once when the size stays). A picture of a size that is over is not shown: the `Resize` that says so is on its way. Weston ends a client whose maximised picture has another size.
- **A window is on the screen from its first picture on.** `open` returns before.
- **Sizes are points.** `open(320, 240)` asks for that many points and gives `Resize(480, 360, 1.5)` on a screen of that scale, as in a web page. X11 takes pixels.
- **No place on the screen**: `origin()` is `None`, `id()` 0. The screen can't be read: `screenshot()` is the picture shown last.
- **Requests need a serial**: a move or a resize that of the button pressed, the clipboard that of the last key or button. A text put on the clipboard before any input is kept and offered at the first.

## Pictures

A picture is a buffer in shared memory (`memfd_create`, one `wl_shm_pool` each) that the compositor may read until it says `release`. The next one goes into another: usually two, at most four, then the one shown longest ago is written over, so a compositor that never gives one back can't stop the program.

A buffer is behind by what changed since it was written (`Buffer.stale`): those parts are copied from the one shown last, then the damage converted from RGBA, two pixels at a time. So nothing else keeps a copy of the picture, and only what changed is converted, copied and told (`damage_buffer`).

The conversion reads and writes by address, so the lengths are checked before it: `Window.present` compares the list with the picture's size on every system alike and answers `Mismatch` ([[MYLA-2120]]), and `Conn.present`, `Win.show` and `Page.show` hold what they are given to `std.pixels`' `check` again.

**Frames.** Each picture asks for a frame callback, and the next `Frame` event is due when it comes, so animations run at the screen's own rate. A compositor sends none while nobody sees the window: then a frame comes after 200 ms all the same (`UNSEEN_FRAME_NS`), so that a program that waits for one goes on. A frame without a picture is followed by the next after a sixtieth of a second.

**Scale**, the first of these that the compositor has:

1. `wp_fractional_scale_v1` with `wp_viewporter`: 120ths, the picture as large as the pixels, the viewport its points.
2. `wl_surface.preferred_buffer_scale`.
3. The largest scale of the outputs the window is on (before it is on one: of all).

## The keyboard

The keymap comes as text, 65 KB of it: every key's symbols by name, and types that say which modifiers choose which. `std.window.xkb` reads it in 2 ms and answers what X11's server answers for the X11 window, a symbol for a key at a state of the modifiers; from there on both are one (`key_events`).

- **Layouts are the file's**, all of them: nothing of a layout is in Myla. What is in Myla are the symbols' names (8 KB, `SymbolNames`): all that stand for a character, not only the layouts' own, since an on-screen keyboard makes keymaps of others (`ecircumflexacute` for `ế`). The Compose file's sequences that name Greek, Cyrillic, Hebrew or kana keys are read now as well, on X11 too.
- **`Key` in another script's layout** is the Latin letter another layout of the keymap has there, so Ctrl+C is Ctrl+C in a Russian layout beside an English one.
- **Repeating** is the client's job: the loop has the time of the next repeat, and types once however late it is.
- `Key.Unknown` is minus the key's number where the symbol has no name here (the media keys).

Not read: includes (a compositor sends none), several symbols at one level.

## The pointer

- `wp_cursor_shape_v1` where there is one. Else (GNOME before 47, Weston) the window shows a picture of its own: the theme's (`XCURSOR_THEME`, `XCURSOR_SIZE`, `XCURSOR_PATH`, the folders all programs look in, `index.theme`'s `Inherits`), its first one for a pointer that moves; a plain arrow where there is no theme. A program's own picture ([[MYLA-1436]]) is shown in the same way, also where there are shapes; it has a whole number of pixels a point, so at a fractional scale it is smaller than on X11. No pointer is `set_cursor` without a surface.
- The wheel's steps are the compositor's (`axis_value120`, `axis_discrete`). A touchpad's way is a step each 40 points, which is what lib/ui scrolls for one: what is under the fingers stays there.
- The pointer leaving is `PointerMove(-1, -1)`, for every window.

## A touch screen

A compositor makes no pointer of a finger (`wl_touch`), so `Conn.touch_says` does, as a page's canvas has it ([[MYLA-1951]], D980): the first finger is the pointer with its left button held, and once it is lifted the pointer is gone (`PointerMove(-1, -1)`), so nothing stays lit.

- **Further fingers are nothing**, and one of them isn't the first when that is gone: the next first finger is one put down on an untouched window.
- **A touch the compositor takes** (`cancel`: a gesture of its own, a window it moves) ends with the button let go at (-1, -1) and no move there before it, so nothing is clicked and a slider keeps its value.
- A finger put down with the number of one that is still held says that the other's lifting got lost: the old one is cancelled.
- Its serial moves and resizes the window as a button's does.

A finger that drags over a list doesn't scroll it: that needs touch events of their own, which neither the page nor Windows gives yet.

## The title bar

`xdg-decoration` asks for the system's frame, or for none with `framed: false`; `state().framed` is what came of it.

| | Draws a frame |
| --- | --- |
| KWin, Sway, labwc and what else is made with wlroots | yes |
| Mutter (GNOME), Weston, WSLg (from Weston, not tried) | no, never |

So a window that asked for a frame may have none: `lacks_frame()`. lib/ui then draws its own bar ([[Architecture/UI/Title-bar]]) around every program, without the program asking (`BarPlan.else_make`): 12 KB in each lib/ui program for Linux. A program over the bare window has nothing to be moved or closed by; it asks `lacks_frame()` and draws something, or is closed by the desktop.

The size a program asks for is its body's ([[MYLA-1948]]): lib/ui asks for 2 by 42 points more (`roomy`, `Window.make_room`; the bar and the line around both) before the first picture, which a client that hasn't been given a size may. Where the first `configure` names one, it holds; a window that opens maximised or tiled has the room in the size it goes back to. A bar the program asked for (`.Drawn`) is part of its size, as on every other system.

## The clipboard

`wl_data_device`, and the primary selection where there is one (else the program's own, as on Windows). Another program's text comes through a pipe, read while the task sleeps in between, given up after two seconds without a byte in which the program listened. Formats other than text ([[MYLA-1435]]) are offered and asked for by their MIME names in the same way. A text this window has goes into the other's pipe as far as that takes it, and on every 4 ms: a slow reader doesn't hold the window up.

## Input methods

`text-input-v3` ([[Architecture/UI/Input-methods]]): the compositor speaks to IBus or Fcitx itself, so lib/ui's client of IBus isn't started. A place to type enables it, a secret one or none disables it. A composition the program ends (`cancel_composition`) is forgotten by disabling and enabling again; GNOME types it all the same, so the same text with no key between is dropped once, as on Windows.

A compositor without the protocol (Weston) leaves it to the window: there lib/ui's client of IBus is started as on X11 ([[Architecture/UI/Input-methods#linux-ibus]], [[MYLA-1949]]). Sway has the protocol but nothing to say when no input method of Wayland's own runs, IBus among them ([[MYLA-2573]]).

## What is verified, and where

`tests/burn/test_window_wayland.py`, 2026-12-23.

| | A compositor of the test's own | A real one, without a screen |
| --- | --- | --- |
| Opened, shown, closed | yes, every pixel | Sway 1.9, labwc 0.7, Weston 13, Mutter 46; KWin 5.27 by hand |
| Only the damage told, buffers brought up to date | yes | |
| Resize, maximise, restore | yes | labwc, Mutter; a drag of the corner on Sway and labwc |
| Fractional and whole scales | yes | Sway, changed while it runs |
| Keys, layouts, dead keys, repeating | yes | Sway and labwc (a German keymap, wlroots' virtual keyboard), Mutter (US) |
| Every layout's keymap | | 589 of xkeyboard-config against libxkbcommon by hand, 48 in the test, and every name of a character up to U+3200 |
| Pointer, wheel, a drag by the title bar | yes | Sway, labwc; lib/ui's bar on Mutter |
| Touchpad, `axis_value120` | yes | |
| Touch | yes | Mutter, its remote desktop's screen: a tap, a second finger, the window moved by its top |
| The pointer's shape, by name and from a theme | yes | taken without an error; nobody looked |
| Clipboard, both ways, a megabyte | yes | Sway with `wl-copy` and `wl-paste` |
| Input method | yes | Sway, with an input method of the test's; **no real one** (IBus, Fcitx) |
| Input method of lib/ui's own client | a fake IBus, and IBus 1.5.29 with Unikey (Telex) | Weston: the client is started; nobody types there |
| Minimise, the window's menu | the request | Mutter minimises |
| Protocol errors, an old compositor, one that hangs | yes | |

Not seen by anybody: a real screen, a laptop with two scales, WSLg, a GNOME or Plasma session. That check is [[MYLA-1950]].

**Size** (2026-12-23): `examples/ui_todo.my` grows by 156 KB for x86-64 Linux (3.02 to 3.17 MB), 279 KB for aarch64 Linux, 11 KB for Windows and 7 KB for wasm32 (the routines that copy and free the types, which are in every target's `Window`); a program over the bare window by 136, 253, 2 and 8 KB. On x86-64: `std.window.wayland` 54 KB, `std.window.xkb` 23, the symbols' names 12, `std.window.cursor` 6, lib/ui's bar 12, the rest std.window's.

## Not yet

- Drag and drop between programs, more than one seat, `WAYLAND_SOCKET`.
- The desktop's settings (less motion, dark, the cursor theme where no variable names it) are the settings portal's ([[MYLA-1952]]).
