# A title bar of the program's own

How a program draws its window's title bar and the window still behaves as every other one ([[MYLA-1430]], [[MYLA-1431]]; decisions D584 to D590, proposed). The reader's pages: [[Language/UI-library#your-own-title-bar]], [[Language/Standard-library/Window#without-the-systems-title-bar]].

[TOC]

## The rule: ask, don't imitate

What a system frame does (moving with snapping, tiling, double click, the window's menu, animations) belongs to the window manager. So the program draws and *asks*; it does itself only what nobody else does.

| Layer | Has |
| --- | --- |
| `std.window` | `open(…, framed: false)`; `request(WindowRequest)`; `state()` and `Event.State`; `set_parts` for Windows |
| `ui/titlebar.my` | the views, `FrameWorld` in the interaction, the run's `BarPlan` |

`request` is one method with an enum: a headless window records it (`requested()`), the test driver and the automation server show it, and lib/ui queues it as data. `WindowState` is one struct in one event, so a later field (fullscreen) changes no `match`.

## X11

`std.window.x11_wm`, `X11Window.bare_event` and `ask`.

- **No frame**: `_MOTIF_WM_HINTS` (decorations 0) before the window is mapped.
- **What the window manager takes** is asked once: `_NET_SUPPORTING_WM_CHECK` (a name left by one that ended doesn't count), `_NET_SUPPORTED`, and who has the root's SubstructureRedirect for one older than EWMH.
- **Requests**: `_NET_WM_MOVERESIZE` after an UngrabPointer, `_NET_WM_STATE`, `WM_CHANGE_STATE`, `_GTK_SHOW_WINDOW_MENU` where supported.
- **State**: `_NET_WM_STATE` and `_NET_FRAME_EXTENTS` read again at their PropertyNotify. A frame of 9 pixels or more above the window means the hint was ignored: `framed`. For a window manager without EWMH the ReparentNotify says it.
- **Without a window manager, or with one that can't move windows**, the window moves and resizes itself (`dragged`, ConfigureWindow), and without EWMH it makes itself as large as the screen. `can_minimize` is false when nobody could bring it back.
- The pointer leaving is `PointerMove(-1, -1)` (LeaveNotify, not while a button is held or a grab begins), else the close button would stay lit. A grab's FocusOut isn't told: the bar would flicker while it is dragged.
- No shadow and no rounded corners: that needs a window with alpha and `_GTK_FRAME_EXTENTS`. lib/ui draws a line around the window instead.

## Windows

`emit_windows_bare` ([[selfhost/runtime_x86.my]]), a part of the window procedure that only a window with `WB_BARE` enters. The styles stay `WS_OVERLAPPEDWINDOW`, so the shadow, the rounded corners, Aero Snap and the invisible borders at the left, right and bottom are the system's.

| Message | Answer |
| --- | --- |
| `WM_NCCALCSIZE` | `DefWindowProcW`'s, but the client area starts at the window's top; maximised, a border's thickness below it, since that much lies above the screen |
| `WM_NCHITTEST` | in the client area: the top border and its corners, then the last of the parts (`WB_PARTS`, `set_parts`) that has the point: `HTCAPTION`, `HTMAXBUTTON`, `HTCLIENT`; outside `DefWindowProcW`'s |
| `WM_NCMOUSEMOVE`; `WM_NCLBUTTONDOWN`, `UP` on `HTMAXBUTTON` | recorded as the client area's, so that the program's button lights up and works while Windows 11 shows its layouts over it |
| `WM_NCRBUTTONUP` on the caption, `request(.Menu)` | `WM_POPUPSYSTEMMENU` (0x313, undocumented, what the task bar sends), which gives the menu with the right items enabled |
| `WM_NCACTIVATE`, 0xAE, 0xAF | without drawing a caption |
| `WM_MOUSELEAVE`, `WM_NCMOUSELEAVE` | a move to (-1, -1), unless the pointer is held or still over the window |
| `WM_APP + 3` | `request`: the pointer let go, then the system menu's command |

Alt and space now reaches `DefWindowProcW` in every window: it was swallowed with the other `WM_SYSCHAR`s, so the system menu didn't open.

The parts are lib/ui's (`Interaction.window_parts`), told after each frame: the handles, what takes input over them, the maximise button, in drawing order, the last at a point counting; under an open menu everything is content, so that a press closes it. The caption's clicks therefore never reach lib/ui on Windows.

## Wayland

`xdg-decoration` instead of the hint, `xdg_toplevel`'s requests instead of the window manager's messages ([[Architecture/UI/Wayland#the-title-bar]]). GNOME draws no frame around any window; `Window.lacks_frame()` says that one was asked for in vain, and then `BarPlan.else_make` is the bar: `.Drawn` where the program said `.System`.

## A page

A canvas has no frame. `framed: false` changes nothing and `state().framed` is true: the browser's tab has the title and the close button. A `title_bar` with views in it shows them; an empty one is nothing.

## lib/ui

- **The bar is a view.** `.moves_window()` is a wrapper with a tag; the hit test is "the last of the parts at the point", the same list Windows gets, so both ways agree.
- **`frame_event` comes before everything else** in `dispatch`: the edges (5 points, corners 14), the caption, the window's buttons. So the bar and the buttons work while a dialog is open, as the system's do. An open menu or popover is closed by a press on the bar first.
- **A drag asks for `Move` after 4 points**, not at the press: the window manager would take the pointer, and a double click could never be counted.
- **The buttons**: a press leaves the focus where it was; Tab reaches them after everything else; a screen reader presses them as any button. Their names are messages of the `ui` domain. The styles are `Option`s in `Styles`, and `Options.title_bar` holds the function that makes the bar, so that a program that never asks for one doesn't carry it.
- **`Env.window`** has the title, active, maximised, and an action for each request, through the editing commands' queue (`EditCommand.AskWindow`, `run_edits`). The loop gives the requests to the window at the end of each turn (`Runtime.ask_window`).
- **With animations** ([[Architecture/UI/Animation]]): the parts, the edges and the buttons are read from `Runtime.nodes`, the end of a change, never from what is painted on the way. So the bar works from a dialog's first frame to its last, and a dialog on its way out no longer covers it. The bar itself doesn't animate, and maximising is the window manager's to animate.
- **With an input method** ([[Architecture/UI/Input-methods]]): a field in the bar composes as any other. A press on the bar or on a window's button types what is composed and then does its work. While an X11 window manager moves the window it borrows the focus; neither lib/ui nor IBus hears of it (`X11Window.borrowed_focus`), so an engine doesn't give up a word. In Windows' window record the input method has word 208 and the title bar 216 and 224; their messages are `WM_APP + 2` and `+ 3`.
- **The line around the window** keeps its room when maximised, so the elements stay the same ones and keep their state.

## What is verified, and where

| | Injected events (`tests/ui/titlebar_test.my`, both runners) | A real pointer (`tests/burn/test_window_bare.py`, xdotool) |
| --- | --- | --- |
| The bar, the buttons, edges, dialogs, menus, keyboard, audit, languages | yes | |
| Moved, resized, maximised, restored, closed | the requests | Openbox 3.6, Xfwm4, Metacity, Mutter, KWin on X11, and no window manager |
| Minimised | the request | the same, but for none |
| A frame that stays | the state | twm |
| Windows' hit test, insets, maximise, restore, minimise, double click | | Wine 9, from another process; the caption and the top border dragged by X11's pointer |

Under Wine the test sets its X11 driver's `Decorated` to N: by default Wine lets the X11 window manager put a title bar over any window with `WS_CAPTION`, whatever its `WM_NCCALCSIZE` says. Wine makes room for that bar even without a window manager: its X11 window is a caption's height shorter than the window (a client area of 301 × 97 is an X11 window of 301 × 67, Wine 9.0), so a frameless window's first 30 rows are not on the screen, and `screenshot()`, which reads the window's DC, has them black, while `picture()` is whole ([[MYLA-2074]]). Nothing in the window's messages can tell Wine otherwise; someone who runs a Myla program under Wine sets `Decorated` to N (`wine reg add 'HKCU\Software\Wine\X11 Driver' /v Decorated /d N`, or winecfg's "Allow the window manager to decorate the windows"). Not seen anywhere yet: Windows 10 and 11 themselves (CI's burn-windows job runs the probe; nobody looks), the snap layouts, the shadow and the corners there, WSLg, `_GTK_SHOW_WINDOW_MENU`'s menu, a screen with another scale.

## Limits

- Fullscreen isn't asked for ([[MYLA-1891]]). The order and place of the buttons follow no desktop setting ([[MYLA-1892]]).
- Selectable text in the bar moves the window on Windows; `text` in it isn't selectable by default.
- On Windows 10 the line at the window's top is missing (the client area covers it).
- A maximised window on Windows covers a task bar that hides itself.
