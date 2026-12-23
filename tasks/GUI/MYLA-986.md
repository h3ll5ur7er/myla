---
id: MYLA-986
title: "std.window on Linux: X11"
type: feature
status: done
priority: medium
labels: [stdlib, gui, platforms, linux]
---
The first real window ([[Project/GUI-plan/Architecture#platforms]]): the X11 core protocol over [[MYLA-984]]'s Unix socket, in Myla, with no primitive of its own. Every Wayland desktop runs it through XWayland.

- **Owns:** `lib/std/window_x11.my` (new, imported by `lib/std/window.my`), `docs/Language/Standard-library/Window.md`'s Linux section
- **Needs:** [[MYLA-984]], [[MYLA-985]], [[MYLA-982]]'s `to_bgra`
- **Package:** W of round 8, last

- [x] The connection: `DISPLAY` (a local display's socket `/tmp/.X11-unix/Xn` and its abstract twin; `host:n` over TCP), the authority file (`XAUTHORITY`, `~/.Xauthority`, MIT-MAGIC-COOKIE-1), the setup reply (the root window, its visual and depth, the byte order)
- [x] A window: create, map, title (`_NET_WM_NAME`), the close button (`WM_DELETE_WINDOW`), resize; the window manager draws the frame
- [x] `present`: `PutImage` of the damaged rectangles as ZPixmap (BGRX), split to the server's maximum request size, BIG-REQUESTS when offered. The shared-memory extension is a later box with its measurement
- [x] Events: expose, configure, key press and release (key symbols from `GetKeyboardMapping`, the modifiers; text for the Latin-1 and Unicode keysym ranges), pointer motion and buttons, the wheel as scroll, focus, the close message; motion coalesced to one a frame
- [x] The socket waited on through std.net's reactor, so `next_event` suspends its task and timers run beside it
- [x] Display scale from `Xft.dpi` in the resource manager's property, else 1
- [x] Tests: the protocol's encoders and decoders as `#test` cases on bytes; an end-to-end test under `Xvfb` where the machine has it (skipped with an annotation where not), comparing a screenshot (`GetImage`) with the headless picture
- [x] aarch64 by the same code; the example of [[MYLA-985]] opened by hand on a desktop, with a screenshot in the evidence
- [x] Not here: the clipboard, the cursor's shape, input methods, drag and drop (their own tasks once this stands)

## What was built (2026-12-02, round 8 lane W)

**A real X server was reached**: Xvfb is installed here (`/usr/bin/Xvfb`), and the end-to-end tests run against it. No desktop with a window manager was at hand, so "by hand on a desktop" is the example under Xvfb, screenshot below; a window manager's own behaviour (reparenting, its ConfigureNotify) was not seen.

- [[lib/std/window/x11.my]]: the protocol in Myla, no primitive. `parse_display`, `socket_paths` (the file, then the abstract name), `parse_xauthority`, `pick_cookie`, `setup_request`, `parse_setup`, the request encoders (`create_window`, `map_window`, `destroy_window`, `intern_atom`, `change_property`, `get_property`, `create_gc`, `put_image` in both length forms, `get_image`, `get_keyboard_mapping`, `query_extension`, `big_requests_enable`, `send_event`), `decode_event`, `keysym_char`, `scale_of_resources`, and `Conn` (setup, BIG-REQUESTS, the keymap, replies with events held, PutImage cut by rows, GetImage, `wait` on the reactor, `poll`).
- [[lib/std/window/window.my]]: the X11 backend (`X11Window`): events turned into std.window's (`key_of_keysym`, the modifiers, typed text with shift and caps lock, buttons and the wheel, motion coalesced, Expose answered from the picture shown, ConfigureNotify as `Resize`, `WM_DELETE_WINDOW` as `Close`, MappingNotify reloading the keymap); `next_event` waits on the socket with the task suspended, or sleeps until a frame asked for is due.
- **The private pixel conversion** the coordinator replaces with [[MYLA-982]]'s `to_bgra`: `rgba_to_bgrx` in `window_x11.my` (and its inverse `bgrx_to_rgba`, for GetImage).
- Follow-ups: [[MYLA-1041]] (MIT-SHM), [[MYLA-1042]] (the clipboard), [[MYLA-1043]] (the cursor's shape), [[MYLA-1044]] (input methods, dead keys, compose), [[MYLA-1045]] (drag and drop).

**Evidence.**

- `build/myla test lib/std/window_x11.my --stdlib lib`: 37/37; `--native`: 37/37 (the setup's bytes, CreateWindow, InternAtom, PutImage both forms, the pixel conversions, `DISPLAY` texts, an authority file's cookie picked, the decoded events, keysym characters, `Xft.dpi`).
- `python3 -m unittest tests.burn.test_window`: 7 tests OK. Under Xvfb, interpreted and built: a 64×32 window presented whole and by a damaged rectangle, read back with GetImage, `screenshot matches headless: true`; then a shifted key press (`key shift+a down`, `text A`), its release, a button, the wheel (`scroll 0 -1`), motion, focus and the close button, sent by a Python X client with SendEvent, printed in order, `closed, 2 pictures`. The scale from `Xft.dpi: 192` (`resize 64 32 2`) and back to 1; a display over TCP (`localhost:n`); a display that isn't there (`NoDisplay`); `DISPLAY=nonsense`. A first version of the test lost the program's `resize` line in about one run of ten: the test's `communicate()` skipped what `readline()` had already buffered; reading on through the same stream fixed it (40 of 40 runs of the built program right, where 4 of 40 had been wrong).
- [[docs/Language/Standard-library/window-counter-x11.png]]: `examples/window_counter.my show` on Xvfb after three key presses, the screen grabbed with GetImage.
- aarch64: the same code; `build/myla build examples/window_counter.my --target aarch64-linux` gives an aarch64 ELF; not run (no qemu or aarch64 machine here).
- `scripts/bootstrap.sh`: `OK: byte-identical fixpoint reached`.

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
