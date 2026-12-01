---
id: MYLA-986
title: "std.window on Linux: X11"
type: feature
status: todo
priority: medium
labels: [stdlib, gui, platforms, linux]
---
The first real window ([[Project/GUI-plan/Architecture#platforms]]): the X11 core protocol over [[MYLA-984]]'s Unix socket, in Myla, with no primitive of its own. Every Wayland desktop runs it through XWayland.

- **Owns:** `lib/std/window_x11.my` (new, imported by `lib/std/window.my`), `docs/Language/Standard-library/Window.md`'s Linux section
- **Needs:** [[MYLA-984]], [[MYLA-985]], [[MYLA-982]]'s `to_bgra`
- **Package:** W of round 8, last

- [ ] The connection: `DISPLAY` (a local display's socket `/tmp/.X11-unix/Xn` and its abstract twin; `host:n` over TCP), the authority file (`XAUTHORITY`, `~/.Xauthority`, MIT-MAGIC-COOKIE-1), the setup reply (the root window, its visual and depth, the byte order)
- [ ] A window: create, map, title (`_NET_WM_NAME`), the close button (`WM_DELETE_WINDOW`), resize; the window manager draws the frame
- [ ] `present`: `PutImage` of the damaged rectangles as ZPixmap (BGRX), split to the server's maximum request size, BIG-REQUESTS when offered. The shared-memory extension is a later box with its measurement
- [ ] Events: expose, configure, key press and release (key symbols from `GetKeyboardMapping`, the modifiers; text for the Latin-1 and Unicode keysym ranges), pointer motion and buttons, the wheel as scroll, focus, the close message; motion coalesced to one a frame
- [ ] The socket waited on through std.net's reactor, so `next_event` suspends its task and timers run beside it
- [ ] Display scale from `Xft.dpi` in the resource manager's property, else 1
- [ ] Tests: the protocol's encoders and decoders as `#test` cases on bytes; an end-to-end test under `Xvfb` where the machine has it (skipped with an annotation where not), comparing a screenshot (`GetImage`) with the headless picture
- [ ] aarch64 by the same code; the example of [[MYLA-985]] opened by hand on a desktop, with a screenshot in the evidence
- [ ] Not here: the clipboard, the cursor's shape, input methods, drag and drop (their own tasks once this stands)
