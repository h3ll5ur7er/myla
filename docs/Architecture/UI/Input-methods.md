# Input methods

How text that isn't one key a character reaches a lib/ui program ([[MYLA-1870]] to [[MYLA-1876]]): Vietnamese typed as Telex, Chinese, Japanese and Korean, accents typed with a dead key or the compose key. An *input method* turns several keys into text and shows what it has so far, the *composition* (or pre-edit text), where the text will stand; its list of candidates opens beside the caret. The program's author does nothing for it: every `text_field` and `text_editor` composes.

[TOC]

## The parts

```mermaid
flowchart LR
    K["keys"] --> S["the system's input method<br/>IBus, Fcitx 5 · IMM32 · the browser"]
    S -->|"Compose, Text"| W["std.window"]
    K -->|"dead keys, compose key (X11)"| C["std.window.keys"] --> W
    W -->|"Event"| R["ui_loop"]
    R --> F["the focused field or editor<br/>draws the composition"]
    R -->|"set_text_input: the caret's box<br/>cancel_composition"| W
    W --> S
```

One model for every platform, in two events and two calls of std.window:

| | Means |
| --- | --- |
| `Event.Compose(Composition)` | What is composed now, in place of the last one: the text, the caret in it, the part being converted (`target`), and whether an interruption types it (`keep`). An empty text ends it |
| `Event.Text(s)` | What is typed in the end, as ever. It ends the composition and takes its place |
| `Window.set_text_input(Option<TextInput>)` | Where text is typed (the caret's box in pixels), whether it is secret, whether it has many lines. None: nowhere, and the input method has nothing to do with the keys |
| `Window.cancel_composition()` | The program typed or dropped the text itself: the input method forgets it |

A key the input method takes is no `Key` event. A commit without a composition is a `Text` alone. So a program over the bare window that knows nothing of this keeps working: on Windows and in a page it gets what it got before until it first calls `set_text_input` (the system's own window for the composition, then the text).

## In a field and an editor

- **The composition is not the program's text** (D576, proposed). The binding's action fires once, with the committed text. A field keeps it apart (`FieldState.pre`) and draws `shown()`: the text with the composition in place of the selection. An editor puts it into its lines (`AreaState.compose`), so that wrapping, row counts and scrolling are the text's own, and remembers what it covered; everything that looks from outside (the value in the tree, the selection, an edit) looks at `settled()`.
- **It stands in place of the selection**, which comes back when the composition is given up, and is replaced when it is typed: one edit of the editor's history, whose undo selects the old text again.
- **How it looks** (D577, proposed): underlined 1 point thick in the text's colour, the part being converted 2 points, the caret where the input method puts it. No colours of its own, so it is readable in every theme.
- **What ends it** (`Interaction.end_composition`; D578, proposed): a key that reaches the window (not a modifier alone), a press of a button, the window's focus lost, the focus moved by the program. The text is then typed as it stands into the field it was in, unless the input method said it shouldn't be (`keep`: an unfinished pinyin is dropped, a Vietnamese word kept), and the window's input method is told to forget it, so nothing is typed twice. A program that replaces the field's text drops it.
- **A secure field composes nothing**: the window says so to the system, and a composition that comes anyway isn't shown. Dead keys type there.
- **The list of candidates** stands at the start of the composition, or of the part being converted, so it doesn't walk along with each key (`FieldState.spot`, `AreaState.spot`).
- **The semantic tree** says the program's text as the value and the composition beside it: `Semantic.composing`, `composing "tiế"` in `tree()`, the `composing` member of the automation protocol. The accessibility bridges pass on the value only: a screen reader hears the input method itself (unverified).
- **After each frame** `Runtime.tell_input` gives the window the caret's place, and compares what the window composes with what the tree shows; there is no other state to keep in step.

**In tests**: `app.compose("tiê")`, `app.commit("tiến")`, `app.compose("")` in both drivers, the automation protocol's `{"compose": "tiê"}`, a line `compose 4 0 0 keep tiê` (the caret, the part being converted, what an interruption does, the text) in a file of events. A session recorded as requests keeps what was typed, not how.

## Linux: IBus

`ui/ibus.my` is a client of IBus over [[Language/Standard-library/Dbus|std.dbus]], started by `ui_loop` for each X11 window (D579, D580, proposed) and for a Wayland window whose compositor speaks to no input method (`Window.wants_input_method`, [[MYLA-1949]]).

| | IBus over D-Bus | Fcitx 5 over D-Bus | XIM |
| --- | --- | --- | --- |
| Who runs it | GNOME's own; Debian's, Fedora's and Ubuntu's usual one | KDE's usual one | Both offer it, as the old way in |
| What it needs | std.dbus, which every lib/ui program for Linux carries for the screen readers | The same | A protocol of its own inside X11's client messages, with its own encodings of text |
| The composition inline | Yes | Yes | "On the spot" style, rarely complete |
| Reaches | IBus **and Fcitx 5**, which answers IBus' protocol (`fcitx5-ibusfrontend`, part of its package) | Fcitx only | Both |

So one client reaches both. It speaks to `org.freedesktop.IBus` at the address IBus writes in `~/.config/ibus/bus/<machine>-unix-<display>` (`IBUS_ADDRESS` first), makes an input context, and:

- **Keys.** The window asks before a key becomes an event (`std.window`'s `InputMethod.key`): `ProcessKeyEvent` with the symbol, the code and the modifiers, answered with whether the engine took it. The window's task waits for the answer; the keys behind it wait in the socket, so their order is kept. A key press isn't asked about while an event before it is still to be given: that event may move the focus.
- **Signals.** `UpdatePreeditTextWithMode` (its attributes: a background or a double underline over a part is the `target`; its mode is `keep`), `HidePreeditText`, `CommitText`, `ForwardKeyEvent` go through a channel, and the window's waker rings.
- **What it is told.** `FocusIn` while the window has the keyboard and text that isn't secret is typed there, `FocusOut` else, `SetCursorLocation` on the screen, `Reset`. `ClientCommitPreedit` says that the program types an interrupted composition itself. Fcitx 5 says "clear" for every engine and leaves it to its clients: there an interruption always types.
- **When it isn't well.** No IBus: nothing is started, and it is looked for again when the window next gets the focus. An answer that takes more than half a second lets the key through; three in a row, and the client says so on stderr and gives up until the focus comes back. One that ends is looked for again after a second.
- `MYLA_UI_INPUT_METHOD=off` starts none.
- **On Wayland** (Weston; any compositor without `text-input-v3`) the same questions are asked, a repeated key's too. The keys behind one that waits stay with the connection (`Conn.put_back`). Nobody knows where the window is on the screen, so the caret's place is the window's, in points (`SetCursorLocationRelative`).

**Dead keys and the compose key** need no input method: `std.window.keys`, in std.window itself, so bare windows have them too ([[MYLA-1872]], D581, proposed). A dead key's accent and the letter after it are composed by Unicode's rules (`std.unicode.compose`), several accents in either order, with no file: `´ e` é, `^ ´ a` ấ. An accent with a letter it doesn't go with types both (`´q`), as Windows does; libX11 drops them. The compose key reads the locale's Compose file (`XCOMPOSEFILE`, `~/.XCompose`, else the system's by `compose.dir`) at its first press, 11 ms once (2026-12-23; 24 ms before the names were a table). What is pending shows as a composition that an interruption drops. The levels of AltGr and the second group of a keymap came with it, and the older sets of key symbols (Latin-2 to 4, Cyrillic, Greek, Thai, Hebrew, Arabic, the number pad), which typed nothing before.

Against libX11's own table (`en_US.UTF-8/Compose`): 1,111 of its 1,536 sequences of dead keys give the same without the file, all of the accented letters of the European languages and Vietnamese among them. The rest are kana, sub- and superscript signs, hooked letters of African languages and an accent on a letter that already has one. Of the compose key's 3,201 sequences, 3,092 are read (2,255 before the names of Greek, Cyrillic, Hebrew and kana keys came with Wayland's keymaps, [[MYLA-1943]]).

## Windows: IMM32

The window procedure hands over `WM_IME_COMPOSITION` ([[MYLA-1874]], [[MYLA-1142]]; D582, proposed). IMM32 rather than the Text Services Framework: every input method on Windows answers it (Windows itself bridges TSF's to it), it is a handful of calls on the window's thread, and TSF would be a dozen COM interfaces of the program's own describing its text. What TSF would add: conversion of text already typed, dictation and handwriting that know the text around.

- **From the first `set_text_input` on.** `std.platform.window_text_input` loads `imm32.dll` (no import: a program that never types doesn't touch it), puts its six functions in a block of the window's record (word 208) and posts `WM_APP + 2` with the caret's box. Before that the window procedure passes every message of an input method on to `DefWindowProcW`.
- `WM_IME_SETCONTEXT` loses `ISC_SHOWUICOMPOSITIONWINDOW` and `WM_IME_STARTCOMPOSITION` isn't passed on: the system's own window for the composition stays away, its list of candidates stays.
- `WM_IME_COMPOSITION`: the result (`GCS_RESULTSTR`), then the composition with its caret and attributes (`GCS_COMPSTR`, `GCS_CURSORPOS`, `GCS_COMPATTR`), each a head record and a record a UTF-16 unit in the window's ring, put together by `win32.Composer`; at most 1,024 units.
- `WM_KILLFOCUS`: the composition is completed first (`CPS_COMPLETE`), so its text comes before `Focus(false)`.
- `WM_APP + 2` places the candidates (`ImmSetCandidateWindow`, `CFS_EXCLUDE` the caret's box: below the line, or above it at the screen's edge) and takes the input context away while nothing or something secret is typed (`ImmAssociateContextEx`), or cancels (`CPS_CANCEL`).
- A key it took comes as `VK_PROCESSKEY`, which is dropped. An input method that types a cancelled composition all the same (Wine's with IBus does) is heard once: the same text again, with no key between, is dropped.

UniKey, the usual Vietnamese keyboard on Windows, composes nothing: it sends Backspaces and characters, which are keys and text as any others (unverified).

## The browser

The page's own hidden element composes, and the page passes that on ([[MYLA-1875]]; D583, proposed): the mirror's `<input>` or `<textarea>` of the focused field ([[Architecture/UI#the-browsers-mirror]]), or the one hidden `<textarea>` without a mirror (`window_host.mjs`).

- **`COMPOSE` records** (10: how many code points, the caret after how many; then a `COMPOSED`, 11, for each) from the element's `input` events between `compositionstart` and `compositionend`; the final text as `TEXT`.
- **The import `text_input`** (`how`, x, y, width, height) says where text is typed; `how`'s bit 8 drops the composition: the element's focus goes and comes back, unseen by the program.
- **The element stands at the program's caret** while it composes, one line high and two characters wide: the browser scrolls its own caret into it, and tells the system that place for the candidates.
- **A touch screen's keyboard** comes up for a focused text element and only for one: the mirror's elements are what they are, the hidden `<textarea>` has `inputmode="none"` while nothing is typed.
- EditContext, made for canvases, would be the cleaner way; only Chromium has it.

## What was tried, and what wasn't

| | With a real input method | With events of a test's own |
| --- | --- | --- |
| lib/ui's model | (below) | `tests/ui/compose_test.my`, both runners; pictures `compose-*.png` |
| Linux, X11 on Xvfb | IBus 1.5.29: **ibus-unikey (Telex)**, ibus-m17n (`vi:telex`), ibus-hangul, ibus-libpinyin; **Fcitx 5.1.7 with fcitx5-unikey**, all in `examples/ui_todo.my` on 2026-12-22. Telex with Unikey is a test (`RealIbus`, and in a Wayland window `OnWayland`), skipped where it isn't installed (CI) | A fake IBus in Myla (`FakeIbus`; `OnWayland` beside a compositor of the tests' own): typing, interruptions, focus, one that hangs, one that goes and one that comes |
| Dead keys, compose key, AltGr | Not on a real keyboard | `test_window.py`, a keymap of the test's own on Xvfb |
| Windows | **Not on Windows.** Under Wine 9.0: Unikey through Wine's own imm32 (IBus as its X input method) in a field and an editor (`UnderWine`), the candidates' place and the secure field read back from imm32 | `decode` and `Composer`'s cases |
| Browser | None | Chromium's `Input.imeSetComposition` through Playwright, with the mirror and without (`Browser`). No touch screen, no Firefox, no Safari |

No list of candidates was ever on a screen: the tests run IBus without its panel. A person's check of all this is [[MYLA-1878]].

**Sizes** (2026-12-22, with this change and without it, one compiler): `examples/ui_todo.my` grows by 108 KB for x86-64 Linux (2.86 to 2.97 MB), 187 KB for aarch64 Linux, 30 KB for Windows, 38 KB for wasm32; a program over the bare window (`examples/window_counter.my`) by 59, 110, 7 and 11 KB.

## Not yet

- Text around the caret for the input method (`SetSurroundingText`, `IMR_DOCUMENTFEED`): converting typed text again, engines that work without a composition ([[MYLA-1877]]).
- A Wayland compositor that has `text-input-v3` and no input method behind it: Sway with IBus ([[MYLA-2573]]). Where the protocol is, the compositor is trusted to speak to the input method itself, and this client isn't started ([[Architecture/UI/Wayland#input-methods]]).
- Swipe typing and autocorrection that replace typed text in an editor on a touch screen: an editor takes no whole new text yet ([[MYLA-1685]]).
