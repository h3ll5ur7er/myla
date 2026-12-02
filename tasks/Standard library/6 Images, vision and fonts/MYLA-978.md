---
id: MYLA-978
title: "std.font: a font set with fallback, and the system's fonts"
type: feature
status: in-progress
priority: medium
labels: [stdlib, fonts, gui]
---
Finding 4 of [[Project/GUI-plan/Rendering]]: one font at a time, a character it lacks is `.notdef`, bold and italic are other files, and nothing finds the fonts a system has.

- **Owns:** `lib/std/font.my` (or a new `lib/std/fontset.my`), `docs/Language/Standard-library/Font.md`
- **Package:** F of round 8, after [[MYLA-977]]
- Work by the lane rules of [[Project/Follow-up-plan#round-8-2026-12-01]]: touch only the files this task owns; don't commit seeds or `selfhost/embedded_std.my`.

- [ ] `FontSet`: an ordered list of faces; layout takes each character's glyph from the first face that has it, so `Placed` names its face; metrics per run
- [ ] Styles: a family's regular, bold, italic and bold italic faces chosen by a request (`weight`, `italic`) from `OS/2` and `head`
- [ ] `font.system_dirs() -> [str]` per target (Linux: `/usr/share/fonts`, `/usr/local/share/fonts`, `~/.fonts`, `~/.local/share/fonts`; Windows: `%WINDIR%\Fonts`, the user's; wasm32: none) and `font.find(family, weight, italic) -> Option<str>` over a scan that reads only each file's `name` and `OS/2` tables; the scan cached by the caller
- [ ] A default family list per target for "the system's sans serif"
- [ ] No embedded font here: that waits for a way to embed a file ([[Project/GUI-plan/Gaps#l6-smaller-ones]])
- [ ] `Font.md`; cases with the vendored `.ttf` and `.ttc`; the scan tested against a temporary directory
