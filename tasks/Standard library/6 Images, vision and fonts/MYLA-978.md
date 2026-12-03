---
id: MYLA-978
title: "std.font: a font set with fallback, and the system's fonts"
type: feature
status: done
priority: medium
labels: [stdlib, fonts, gui]
---
Finding 4 of [[Project/GUI-plan/Rendering]]: one font at a time, a character it lacks is `.notdef`, bold and italic are other files, and nothing finds the fonts a system has.

- **Owns:** `lib/std/font.my` (or a new `lib/std/fontset.my`), `docs/Language/Standard-library/Font.md`
- **Package:** F of round 8, after [[MYLA-977]]
- Work by the lane rules of [[Project/Follow-up-plan#round-8-2026-12-01]]: touch only the files this task owns; don't commit seeds or `selfhost/embedded_std.my`.

- [x] `FontSet`: an ordered list of faces; layout takes each character's glyph from the first face that has it, so `Placed` names its face; metrics per run. `font_set(faces)`, `set.layout(text, px, opts)`, `set.measure`, `set.face_for(c)`, `glyph_cache_for(set)`; `Placed.face`. Each glyph advances by its own face's metrics, kerning only within a face; the line metrics (ascent, descent, gap) are the first face's (a taller fallback may reach past them: said in "Not yet"). Internally a glyph is a code `face << 16 | glyph`, so one-face layouts are unchanged (`layout(f, …) == font_set([f]).layout(…)`, tested)
- [x] Styles: `Font.weight` and `Font.italic` from `OS/2` (`usWeightClass`, 1 to 9 as hundreds; `fsSelection` ITALIC or OBLIQUE) else `head.macStyle`; `choose(faces, weight, italic) -> Option<Font>` by CSS's matching (slope first, then the weight order around 400 to 500)
- [x] `font.system_dirs() -> [str]` per target (Linux: the four, `$XDG_DATA_HOME/fonts` when set; Windows: `%WINDIR%\Fonts`, `%LOCALAPPDATA%\Microsoft\Windows\Fonts`; wasm32: none). `font.find(family, weight, italic)` returns `Option<FaceInfo>` rather than `Option<str>`: a `.ttc` face needs its index beside the path (`FaceInfo { path, index, family, style, weight, italic }`). `scan(dirs) -> [FaceInfo]` reads only each file's table directory and its `name`, `OS/2` (64 bytes) and `head` (2 bytes) through `fs.open` and `seek`; `find_in(faces, family, weight, italic)` over a kept scan, `find` scans each call. On this machine: 64 faces in 36 ms; `find_in(faces, "", 700, false)` is DejaVuSans-Bold.ttf, which `parse` then reads as weight 700
- [x] A default family list per target for "the system's sans serif": `default_families()`; an empty family in `find_in`/`find` means it
- [x] No embedded font here: that waits for a way to embed a file ([[Project/GUI-plan/Gaps#l6-smaller-ones]])
- [x] `Font.md` (a section "Font sets, styles and the system's fonts"), the skill's entry (both copies); cases: test functions `font_sets` (the test font and the collection's second face, which alone has U+1F600), `font_styles` (bold, italic and bold italic made by patching the test font's OS/2 and head), `system_fonts` (a temporary directory with nested `.ttf`, `.TTF`, `.ttc`, a truncated font and a text file); `#test` cases on `face_style`, `weight_rank`, `nearest_style`, `choose`. 98/98 interpreted, `--native`, `--target aarch64-linux`, `--target wasm32-wasi` (the scan included); `tests.burn.test_font` OK unchanged; `examples/text_field.my` chooses the corpus `.ttc`'s bold face by weight and lays out with a set

Speed: the paragraph of `benchmarks/images_std.my` lays out in 117 µs against 97 µs before this round's tasks (110 µs after [[MYLA-977]]), on a busy machine (2026-12-02, medians of 200 runs).

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
