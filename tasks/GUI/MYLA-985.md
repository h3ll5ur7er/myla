---
id: MYLA-985
title: "std.window: windows, events and a surface; the headless backend"
type: feature
status: todo
priority: high
labels: [stdlib, gui, platforms, design]
---
D314: the window layer is a std module. This task is its interface and the backend that needs no display ([[Project/GUI-plan/Architecture#the-window-module]], [[Project/GUI-plan/Testing-and-automation]]).

- **Owns:** `lib/std/window.my` (new), `docs/Language/Standard-library/Window.md`, a row of the index, [[Language/Targets]]' new row
- **Package:** W of round 8, beside [[MYLA-984]]
- Work by the lane rules of [[Project/Follow-up-plan#round-8-2026-12-01]]: touch only the files this task owns; don't commit seeds or `selfhost/embedded_std.my`.

- [ ] The interface, as a short proposal in this task first (the owner reads it before the X11 backend builds on it): `Window`, `Event` (close, resize with scale, frame, key, text, pointer move and button, scroll, focus), `Key` and `Modifiers` (shared with or converted from `std.term.Key`), `WindowError` with `Unsupported` (D132), `open(title, width, height)`, `await w.next_event()`, `w.present(img: Image8, damage: [Rect])`, `w.request_frame()`, `w.set_title`, `w.close()`
- [ ] Backends chosen at `open`: `window.headless(width, height, scale)` always; the system's by `open`; `MYLA_WINDOW=headless` makes `open` headless, for tests of whole programs
- [ ] The headless backend: `present` keeps the picture (`w.picture() -> Image8`), events are injected (`w.inject(e)`), frames come when asked for; no primitive, so it runs interpreted and on every target
- [ ] The frame clock injected, so a test advances time ([[Project/GUI-plan/Testing-and-automation#what-it-needs]])
- [ ] An example: a window that draws a counter with std.draw and std.font and counts key presses, run headless in the suites (its picture compared natively) and by hand on a display once [[MYLA-986]] exists
- [ ] `Window.md`; the lazy-loading guard (D258, D283) unchanged for a hello world
