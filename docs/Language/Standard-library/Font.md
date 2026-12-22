# std.font

TrueType fonts ([[MYLA-969]], D313): `.ttf` files and `.ttc` collections parsed, glyph outlines as std.draw paths ([[Language/Standard-library/Draw]]), glyphs rasterised unhinted into coverage masks at a quarter of a pixel, and a simple text layout: characters to glyphs through `cmap`, advances, `kern` pairs, lines broken within a width at Unicode's line-break opportunities and at `\n`, carets at grapheme clusters (both from [[Language/Standard-library/Unicode]]), left, centred or right aligned. That is enough for Latin, Greek and Cyrillic UI text. The plan is [[Project/Standard-library-roadmap/Images-vision-and-fonts#std.font: TrueType and text (MYLA-969)]].

A font is untrusted input, read with every offset checked: a broken file is an `Err`, a broken glyph no outline, never a failure.

```myla
import std.font as font
from std.font import FontError, Align

fun main() {
    // the first bytes of a TrueType font, an OpenType CFF font and a collection
    for b in [[0u8, 1u8, 0u8, 0u8, 0u8, 0u8], [79u8, 84u8, 84u8, 79u8], [116u8, 116u8, 99u8, 102u8, 0u8, 1u8, 0u8, 0u8, 0u8, 0u8, 0u8, 3u8]] {
        print(f"{b.len()} bytes, {font.face_count(b)} face(s)")
    }
    // parsing bytes that are not a whole font is an error, never a failure
    let header = [0u8, 1u8, 0u8, 0u8, 0u8, 0u8, 0u8, 0u8, 0u8, 0u8, 0u8, 0u8]
    for (bytes, face) in [(header, 0), (header[:6], 0), (header, 2), ([1u8, 2u8, 3u8, 4u8, 5u8, 6u8, 7u8, 8u8, 9u8, 10u8, 11u8, 12u8], 0)] {
        match font.parse(bytes, face) {
            Ok(f) => print(f.family)
            Err(e) => print(f"{e}")
        }
    }
    // the layout's options, changed by copies
    let opts = font.layout_options().with_max_width(200.0).with_align(Align.Center).with_line_height(1.2)
    print(f"wrap at {opts.max_width} px, line height x{opts.line_height}, tabs of {opts.tab} spaces, kerned: {opts.kerning}")
}
// output:
// 6 bytes, 1 face(s)
// 4 bytes, 1 face(s)
// 12 bytes, 3 face(s)
// missing table 'head'
// truncated font
// no face 2 in the file
// not a TrueType font
// wrap at 200 px, line height x1.2, tabs of 4 spaces, kerned: true
```

With a font file, as `examples/font_text.my` does with the test font of the image corpus (`tests/burn/data/images/fonts/MylaTestSans.ttf`, a subset of Liberation Sans):

```myla fragment
let f = font.parse(fs.read_bytes(path)?, 0)?          // a Result<Font, FontError>
print(f"{f.family} {f.style}: {f.glyph_count} glyphs")  // Myla Test Sans Regular: 176 glyphs
let (w, h) = font.measure(f, "Hello, Myla!", 16.0)      // 83.58 by 17.88 px
let opts = font.layout_options().with_max_width(150.0).with_align(Align.Center)
let l = font.layout(f, "The quick brown fox jumps over the lazy dog.", 12.0, opts)   // 2 lines
var c = draw.blank(200, 40, image.rgb(255u8, 255u8, 255u8))
var cache = font.glyph_cache(f)
c.fill_masks(cache.masks(l, 4.0, 2.0), Paint.Solid(image.rgb(0u8, 0u8, 0u8)))
```

[TOC]

## Fonts

```myla fragment
pub fun parse(b: [uint8], index: int = 0) -> Result<Font, FontError>   // index: a face of a .ttc collection
pub fun face_count(b: [uint8]) -> int                                 // a collection's faces, 1 for a font, 0 for neither
pub struct Font { family: str, style: str, units_per_em: int, ascender: int, descender: int, line_gap: int,
    glyph_count: int, weight: int, italic: bool, … }
pub enum FontError { Truncated, BadSignature, MissingTable(str), Unsupported(str), Corrupt(str), NoFace(int) }
```

`parse` reads the tables `head`, `hhea`, `hmtx`, `maxp`, `cmap`, `loca` and `glyf`, which a font must have, and `kern`, `name`, `OS/2` and `GSUB` (where it is) when it has them. It checks where each table is and that the arrays it uses fit, and keeps the file's bytes: the glyphs are read when they are asked for, so parsing takes a few microseconds whatever the font's size. `family` and `style` are the names 1 and 2 of the `name` table: a Windows Unicode record (UTF-16, English first), else a Unicode one, else a Mac Roman one; `""` without a `name` table. `ascender`, `descender` (negative) and `line_gap` are `hhea`'s, or `OS/2`'s typographic metrics when its `USE_TYPO_METRICS` bit says so. Every value is in font units, `units_per_em` to the em, y up from the baseline. `weight` is the face's weight class (100 thin to 900 black: 400 regular, 700 bold), `OS/2`'s `usWeightClass` (1 to 9 read as hundreds), else 700 or 400 by `head`'s `macStyle` bold bit; `italic` is `OS/2`'s `fsSelection` bit ITALIC or OBLIQUE, or `macStyle`'s italic bit.

`FontError` is a bare enum with `message()` and `Format` (D168), separate from std.image's `ImageError`: a font is no image, and its errors name tables and faces. `Truncated` is a file that ends inside its header, its table directory or a table; `BadSignature` one that is no TrueType font; `MissingTable("glyf")` a table the font needs; `Unsupported` CFF outlines (an OpenType `OTTO` font) or a font without a Unicode `cmap` of format 4 or 12; `Corrupt` numbers out of their range (units per em outside 16 to 16384, a `loca` format other than 0 or 1, more horizontal metrics than glyphs); `NoFace(i)` a face index past the file's faces.

| Method | What it gives |
| --- | --- |
| `f.glyph(c: char) -> int` | The glyph of `c` through `cmap`, 0 (`.notdef`) for a character the font lacks |
| `f.advance(g) -> int`, `f.lsb(g) -> int` | Glyph `g`'s advance width and left side bearing (`hmtx`); 0 past the glyphs |
| `f.kerning(a, b) -> int` | The `kern` table's value for the pair, to add to `a`'s advance; 0 without one |
| `f.outline(g) -> Option<draw.Path>` | The glyph's contours in font units, y up: lines and quadratic curves, a closed subpath a contour; `None` for a glyph without contours (a space), past the glyphs, or broken |
| `f.scale(px: float32) -> float32` | Pixels a font unit at `px` pixels to the em |

The `cmap` subtable used is the best of the Unicode ones: (3, 10) of format 12, a Unicode platform one of format 12, (3, 1) of format 4, a Unicode platform one of format 4, then (3, 1) of format 12 and a symbol font's (3, 0). Format 12 covers the whole of Unicode, format 4 the Basic Multilingual Plane. Each is checked to fit in its table, and a glyph number past the font's glyphs is 0.

Glyphs are simple or composite. A simple glyph's points come with flags for on- and off-curve points, repeated flags and short coordinates; two off-curve points in a row have an implied on-curve point half way, and a contour that starts off the curve starts at its last point or half way between its last and first. A composite glyph places other glyphs, by offsets (scaled when `SCALED_COMPONENT_OFFSET` says so, x by the length of the matrix's first row and y by its second's, as FreeType does) or by matching a point of the component with a point of the glyph so far, with a scale, two scales or a 2 by 2 matrix. Components nest at most `MAX_DEPTH` (8) deep, and one glyph expands to at most 4096 components and 262,144 points, so a font that repeats its parts at every level stays small. The `kern` table is read in Microsoft's format: the first horizontal format 0 subtable, its pairs found by binary search.

### Glyph substitution

```myla fragment
fun with_features(self, tags: [str]) -> Font      // a method of Font: ["calt"] turns on Fira Code's ligatures
fun features(self) -> [str]                       // the GSUB feature tags the face has
pub fun substitute(f: Font, gs: [int]) -> [int]   // glyphs (-1: not the face's) with f's features applied
pub fun glyphs_of(f: Font, text: str) -> [int]    // a glyph a character, f's features applied
```

[[MYLA-1283]]. `f.with_features(tags)` is the face with the lookups of its `GSUB` features `tags` on (none by default); `layout`, `substitute` and `glyphs_of` then apply them, each lookup in turn over the whole text from its start, as OpenType's shaping does: a lookup tried at each glyph whose set of first glyphs (made by `with_features`, a bit a glyph) holds it, a chained context's nested lookups applied at their positions and the text taken up again after its input. Read: the script list (Latin's default language system, else the default script's, else the first script's; a required feature too), the feature list, the lookup list, extension subtables (type 7), single (type 1), multiple (type 2) and ligature (type 4) substitutions, context (type 5) and chained context (type 6) substitutions of formats 1, 2 and 3, with coverage and class definition tables of both formats; every number read past the table's end is 0, so a broken table matches nothing rather than failing. The result has one glyph a character. Fira Code's ligatures keep that by themselves: `->` becomes an empty glyph and an arrow that reaches back over its cell, both the characters' advance, so a layout's carets and clicks stay where the characters are. Monaspace's ([[MYLA-1760]]: `liga` and `ss01` to `ss10`) join the characters into one glyph and then split it into the empty ones and itself, which ends the same. Characters that end as fewer or more glyphs than they are (`fi` as one glyph, one character as two) keep their own glyphs. A context applies at most 64 nested lookups a glyph and 16,384 more, and the glyphs never grow past eight times the text's, so a broken table's rules end; a coverage table's glyphs are read once each, ascending. 3,000 mutations of Monaspace Neon's `GSUB` with every feature on, checked: no failure, the slowest 0.5 s (2026-12-22). A layout uses the substituted glyphs of its first face (a font set's fallback faces aren't substituted, and a character of another face breaks a context). `tests/ui/ligatures_test.my` compares the glyphs of 125 strings in the carried Fira Code's two faces with HarfBuzz's (`scripts/gen_ui_font.py --cases`): all equal. Monaspace 1.400's five families were compared once in regular, bold, italic and bold italic over 21,385 strings (operators, words, Greek, Cyrillic, Vietnamese) with `calt`, `liga` and `ss01` to `ss10` on: no string differs (2026-12-22).

## Glyph masks

```myla fragment
pub fun render_glyph(f: Font, g: int, px: float32, dx: float32 = 0.0) -> Mask   // std.draw's Mask
```

`render_glyph` gives glyph `g` at `px` pixels to the em, its outline moved right by `dx` pixels (the fraction of a pen position), as a coverage mask placed from the pen on the baseline: the mask's top left pixel is `(m.x, m.y)` pixels from it, y down, so a capital's mask has a negative `m.y`. The outline is unhinted and each pixel gets the exact area of it the outline covers, through std.draw's rasteriser. As FreeType does it, the points are first put on a grid of 1/64 pixel, and each quadratic curve is cut into 2^k lines of equal parameter steps, the fewest for which each piece's second difference is within a quarter pixel (its chord within 1/16 pixel of the curve), the points in 1/256 pixel: FreeType's `gray_render_conic`. That makes the masks match FreeType's unhinted renderer to a few levels. A glyph without an outline gives an empty mask (0 by 0), and so does a size that isn't positive.

## Layout

```myla fragment
pub fun layout(f: Font, text: str, px: float32, opts: LayoutOptions = layout_options()) -> TextLayout
pub fun measure(f: Font, text: str, px: float32) -> (float32, float32)
pub struct LayoutOptions { max_width: float32, align: Align, line_height: float32, tab: int, kerning: bool,
    max_lines: int, truncation: Truncation, break_words: bool }
pub fun layout_options() -> LayoutOptions   // no wrapping, Align.Left, 1.0, 4, kerned, any lines, nothing cut, words whole
pub enum Align { Left, Center, Right }
pub enum Truncation { Off, End, Middle, Start }
pub struct TextLayout { glyphs: [Placed], width: float32, height: float32, lines: int, px: float32,
    text_lines: [TextLine], stops: [CaretStop], ascent: float32, descent: float32, truncated: bool }
pub struct Placed { glyph: int, x: float32, y: float32, offset: int, face: int }
pub struct TextLine { start: int, end: int, baseline: float32, x: float32, advance: float32 }
pub struct CaretStop { offset: int, x: float32, line: int }
```

`layout` places each character's glyph at its pen position: the pen moves by the glyphs' advances and the `kern` table's pairs (with `kerning`), in pixels, unrounded. A line ends at `\n` and, with a `max_width` other than 0, before a word that would pass it; a word wider than `max_width` stays whole on its line. A word runs from one of UAX #14's break opportunities to the next (`unicode.line_breaks`, [[MYLA-1050]]): after the spaces between words, after a hyphen, between ideographs, never at a no-break space nor before a closing mark (`AB !` stays together, its space inside the word), so Latin text breaks after its spaces as before and text without spaces breaks too. Spaces at a break are dropped; spaces that start a paragraph indent it. A tab moves the pen to the next multiple of `tab` spaces' width. Lines are `line_height` times the font's line height apart (ascender minus descender plus line gap), the first baseline the ascender below the top. They are aligned within `max_width`, or within the widest line without one. Characters below U+0020 other than `\t` and `\n` are left out, and a character the font lacks is its `.notdef` glyph. With `break_words`, a word wider than `max_width` is broken between grapheme clusters instead: as many as fit on each line, at least one.

The result holds the placed glyphs (not the spaces, tabs and breaks), each at its pen position on its line's baseline from the layout's top left corner, with the byte offset in the text of the character it shows and its face (0, or an index of a font set's faces); `width`, the widest line's advance (trailing spaces not counted); `height`, from the first line's ascender to the last line's descender; the number of lines (0 for an empty text, 2 for a text that ends in `\n`); and the size. `measure` is `layout` with the default options, as `(width, height)`.

The `with_max_width`, `with_align`, `with_line_height`, `with_tab`, `with_kerning`, `with_max_lines`, `with_truncation` and `with_break_words` methods give a changed copy of the options.

### Truncation and a line limit

A label that must fit can be cut instead of wrapped ([[MYLA-977]]). With `max_lines` other than 0 the lines past them are left out. With a `truncation` other than `Off`, the last line kept is then cut and shows an ellipsis, `…` (U+2026), or three full stops when the font lacks it: `End` keeps as many grapheme clusters of its paragraph (to the next `\n`) as fit `max_width` with the ellipsis after them, `Start` the ellipsis and as many of the text's last paragraph as fit, `Middle` the start and the end around it (a character of the start, then one of the end, while they fit). Spaces beside the ellipsis are dropped. Without a `max_width`, `End` keeps the line as it was and adds the ellipsis, `Start` shows the ellipsis and the text's last line, `Middle` both. A truncation also cuts a line wider than `max_width` (a word that didn't break) to fit it, at its end, middle or start. `truncated` is true when lines were left out or cut, so a view can offer the whole text in a tooltip.

```myla fragment
let opts = font.layout_options().with_max_width(110.0).with_max_lines(1)
font.layout(f, label, 12.0, opts.with_truncation(Truncation.End))     // "The quick brown f…", truncated
font.layout(f, label, 12.0, opts.with_truncation(Truncation.Middle))  // "The quick…lazy dog"
font.layout(f, label, 12.0, opts.with_truncation(Truncation.Start))   // "…over the lazy dog"
```

A cut line's glyphs come from both sides of the text: each `Placed` keeps its character's offset, the ellipsis' glyphs have the offset of the first character hidden, and the hidden characters share one caret stop before the ellipsis, so `caret`, `offset_at` and `selection_rects` still work on the line, whose bytes run to the end of what it stands for (the text's end, for the last line kept). Lines left out without a truncation have one stop at the kept line's end.

## Where every character is

```myla fragment
// l.caret(offset: int) -> (float32, float32, float32)         (x, y, height): the caret before byte `offset`
// l.offset_at(x: float32, y: float32) -> int                  the byte offset a click at (x, y) lands on
// l.selection_rects(start: int, end: int) -> [TextRect]       a rectangle a line for a selected range
pub struct TextRect { x: float32, y: float32, w: float32, h: float32 }
```

A text field needs three things a layout's glyphs alone don't give: where its caret stands, which offset a click lands on, and what a selection covers ([[MYLA-976]]). So a layout also keeps every character, spaces, tabs and `\n` included. Each `Placed` glyph has the byte `offset` of its character. `text_lines` are the lines: each line's bytes (`start` to `end`, the spaces and tabs at its end included, the `\n` that ends it not), its `baseline` from the layout's top, its left edge `x` where the alignment put it, and its `advance`, the pen after its last character, trailing spaces included, so that a caret can stand after a trailing space. An empty text has one line too (and `lines` 0), so that its caret has a place. `stops` holds a caret stop for every grapheme cluster (UAX #29's extended clusters, `unicode.grapheme_ranges`: a letter with its combining accents, an emoji with its modifier, a flag) and one for the text's end, in the order of their offsets: where the caret stands before it, on which line. `ascent` and `descent` are the font's, in pixels, both positive: a caret reaches that far above and below its baseline.

`l.caret(offset)` is `(x, y, height)`, the caret's top `(x, y)` from the layout's top left corner and its height (`ascent + descent`). Every offset from 0 to the text's length has one: an offset inside a cluster is that cluster's start, one before the text 0, one past it the end. At a line that was wrapped the offset after its last character is the next line's first, and the caret stands at that line's start; at a `\n` the caret stands at its line's end, after its trailing spaces. `l.offset_at(x, y)` is the offset a click lands on: the line whose top is the last at or above `y` (above the first line, the first; below the last, the last), and on it the caret stop nearest `x`, the nearer side of the character under the point. On a wrapped line, a click past its end is its last character's start, since the offset after it stands on the next line. `l.selection_rects(start, end)` gives a `TextRect` a line for the bytes from `start` to `end` (either order, clamped to the text): from the caret at the range's first character on that line to the caret after its last, a caret's height tall; an empty range gives none. The rectangles are in floating-point pixels, so they aren't std.image's `Rect`: draw one with `c.fill_rect(x + r.x, y + r.y, r.w, r.h, paint)`.

```myla fragment
let text = "Caf\u{E9} au lait"
let l = font.layout(f, text, 14.0, font.layout_options().with_max_width(60.0))  // "Café au " and "lait"
let (x, y, h) = l.caret(9)          // 0.0, 16.10, 15.64: the second line's start
let at = l.offset_at(25.0, 5.0)     // 3: before 'é', the nearer side of it
for r in l.selection_rects(3, 10) { // "é au " on the first line, "l" on the second
    c.fill_rect(2.0 + r.x, 1.0 + r.y, r.w, r.h, Paint.Solid(image.rgb(150u8, 190u8, 255u8)))
}
```

`examples/text_field.my` draws a selection and a caret this way. Offsets are bytes, and carets stop at grapheme clusters ([[MYLA-1050]]): `e\u{301}` (an `e` and a combining acute) is one stop, so a cursor moved from stop to stop, or by `unicode.next_grapheme` and `prev_grapheme`, moves by user-perceived characters.

The segmentation costs a program that lays text out std.unicode's tables (measured 2026-12-02 on `examples/text_field.my`: its binary 353 → 407 KB, `myla check` about 10 ms more) and a layout that wraps the time of `line_breaks` (5,400 bytes of English wrapped into 60 lines natively 0.49 → 0.67 ms; without wrapping 0.47 → 0.52 ms, since the breaks matter only to wrapping and ASCII text has its clusters without the tables).

## Font sets, styles and the system's fonts

```myla fragment
pub struct FontSet { faces: [Font] }
pub fun font_set(faces: [Font]) -> FontSet
// set.layout(text: str, px: float32, opts: LayoutOptions = layout_options()) -> TextLayout
// set.measure(text: str, px: float32) -> (float32, float32)
// set.face_for(c: char) -> int
pub fun choose(faces: [Font], weight: int, italic: bool) -> Option<Font>
pub struct FaceInfo { path: str, index: int, family: str, style: str, weight: int, italic: bool }
pub fun system_dirs() -> [str]
pub fun default_families() -> [str]
pub fun scan(dirs: [str]) -> [FaceInfo]
pub fun find_in(faces: [FaceInfo], family: str, weight: int, italic: bool) -> Option<FaceInfo>
pub fun find(family: str, weight: int, italic: bool) -> Option<FaceInfo>
pub fun glyph_cache_for(set: FontSet) -> GlyphCache
```

One font rarely covers a whole text: a symbol, another script or an emoji is another font's ([[MYLA-978]]). A `FontSet` holds faces tried in turn: `set.layout` takes each character's glyph from the first face that has one (`set.face_for(c)` says which; a character none has is the first face's `.notdef`), and each `Placed` glyph names its `face`, an index of `faces`. Each glyph is advanced by its own face's metrics at the size, kerning applies between two glyphs of one face, and the line metrics (ascent, descent, line gap) are the first face's. `font_set([f]).layout(…)` is `layout(f, …)`. `glyph_cache_for(set)` makes a cache that renders each glyph from its face.

Bold and italic are other faces of a family, other files or other faces of a collection. `choose(faces, weight, italic)` picks the face of `faces` nearest a request as CSS does: the slope first (an italic face for italic, else an upright one, and the other way round when there is none), then the weight: from 400 to 500 the weights up to 500 first, then the lighter ones, then the heavier; below 400 the lighter first, above 500 the heavier first.

`scan(dirs)` lists the faces of the `.ttf` and `.ttc` files in directories and their subdirectories (8 deep), reading only each file's table directory and its `name`, `OS/2` and `head` tables: their family (the typographic family, name 16, else name 1), style, weight and slope, with the file's path and the face's index in a collection. `system_dirs()` are the places a system keeps fonts: on Linux `/usr/share/fonts`, `/usr/local/share/fonts`, `~/.fonts` and `~/.local/share/fonts` (or `$XDG_DATA_HOME/fonts`); on Windows `%WINDIR%\Fonts` and the user's `%LOCALAPPDATA%\Microsoft\Windows\Fonts`; none on wasm32. `find_in(faces, family, weight, italic)` is the face of a family (its name in either case) nearest a weight and slope; an empty family stands for the system's sans serif, the first of `default_families()` found (DejaVu Sans, Liberation Sans, Noto Sans, Cantarell, Ubuntu, FreeSans, Arial on Linux; Segoe UI, Arial, Tahoma, Verdana on Windows). `find(family, weight, italic)` scans `system_dirs()` each time it is called (36 ms for 64 faces on a Linux machine, 2026-12-02), so a program that looks for several faces scans once and keeps the result.

```myla fragment
let faces = font.scan(font.system_dirs())
let body = font.find_in(faces, "", 400, false)        // e.g. DejaVuSans.ttf, face 0
let bold = font.find_in(faces, "", 700, false)        // DejaVuSans-Bold.ttf
let cjk = font.find_in(faces, "IPAGothic", 400, false)
var loaded: [Font] = []
for info in [body, cjk] {
    if let Some(i) = info {
        loaded.push(font.parse(fs.read_bytes(i.path)?, i.index)?)
    }
}
let set = font.font_set(loaded)                       // Latin from DejaVu Sans, the rest from IPAGothic
```

No font is built into std.font: that waits for a way to embed a file in a program ([[Project/GUI-plan/Gaps#l6-smaller-ones]]).

## The glyph cache and drawing

```myla fragment
pub fun glyph_cache(f: Font) -> GlyphCache
// cache.masks(var self, l: TextLayout, x: float32, y: float32) -> [Mask]
// cache.mask(var self, g: int, px: float32, x: float32, y: float32) -> Mask
// cache.count(self) -> int
// cache.masks_on(var self, c: Canvas, l: TextLayout, x: float32, y: float32) -> [Mask]
// cache.with_limit(self, bytes: int) -> GlyphCache
// cache.bytes(self) -> int
// c.fill_masks(var self, ms: [Mask], paint: Paint)                               (a Canvas method)
// c.fill_text(var self, f: Font, text: str, x: float32, y: float32, px: float32, paint: Paint)
```

A `GlyphCache` keeps the masks it has rasterised, one per glyph, size and quarter-pixel offset. `masks` gives a layout's glyphs placed with its top left corner at `(x, y)` (pixels): each pen position's x is rounded to a quarter of a pixel and its y to a pixel, and the cache's mask for that glyph and quarter is moved there. Glyphs without an outline are left out. `mask` is the same for one glyph with its pen at `(x, y)` on the baseline.

The masks go onto a canvas with std.draw's `c.fill_mask(m, paint)`, or all at once with `c.fill_masks(ms, paint)`, which std.font adds to `Canvas`. `c.fill_text(f, text, x, y, px, paint)` lays out and draws in one call, with a cache of its own for that call, following the canvas's transform as `masks_on` does.

### Text under a canvas's transform

Masks are placed in pixels, so `masks` ignores a canvas's transform: shapes drawn at scale 2 and text through `masks` don't line up. `cache.masks_on(c, l, x, y)` gives a layout's masks for the canvas `c`, with the layout's top left corner at `(x, y)` in `c`'s user space ([[MYLA-979]]). When `c`'s transform is a translation and a uniform scale `k` (a display's scale, a zoom), the masks are the cache's at `px × k`, placed at the transformed pens: the same as laying the text out at `px × k`, since advances are linear in the size, and as cheap as `masks` once cached (0.1 µs a glyph). Under any other transform (a rotation, a skew, unequal scales, a flip) each glyph's outline is transformed and filled within `c`'s clip: exact, but rasterised every time and not cached, about 12 µs a glyph at 16 px natively (2026-12-02), so animated or rotated text costs a rasteriser's pass a glyph a frame.

```myla fragment
c.scale(2.0, 2.0)                                       // a window at scale 2
c.fill(draw.rounded_rect(0.0, 0.0, 80.0, 24.0, 5.0), blue)
c.fill_masks(cache.masks_on(c, font.layout(f, "Button", 15.0), 10.0, 3.0), ink)   // 30 px glyphs at (20, 6)
```

The cache is a separate value from the canvas because a call can change only one value (its `var self`): `masks_on` changes the cache, `fill_masks` the canvas. A `c.fill_layout(cache, …)` would draw with a copy of the cache and lose the masks it made.

### A bounded cache

A cache keeps every mask it makes, one per face, glyph, size and quarter pixel, so a program that zooms text grows it without end. `cache.with_limit(bytes)` gives a copy that keeps about that many bytes of mask samples: when a new mask takes it past the limit, the least recently used masks go, down to three quarters of the limit (so that the cache isn't sorted for every new mask; the newest stays even if it alone is larger). `cache.bytes()` is what the masks hold now; without a limit (the default, `limit` 0) nothing goes.

```myla fragment
var cache = font.glyph_cache(f).with_limit(4 * 1024 * 1024)   // about 4 MB of masks
``` A cache is changed by `masks` (it is a `var self` method), and a canvas by its methods, so they stay two values: the cache gives the masks, the canvas draws them, and neither is copied.

```myla fragment
var cache = font.glyph_cache(f)
for line in ["first", "second"] {
    c.fill_masks(cache.masks(font.layout(f, line, 16.0), 10.0, y), paint)   // each glyph rasterised once
    y += 20.0
}
```

## Accuracy and speed

- **References** (`tests/burn/test_font.py`, against MYLA-971's corpus). Parsing is compared with a TrueType reader in Python: both faces' names and metrics, every glyph's advance, left side bearing and outline box (the box of its `glyf` header, composites included), every character of the `cmap` and every kerning pair. The 48 unhinted FreeType renderings of `A`, `g`, `@` and the composite `é` at 12, 24 and 48 px, at offsets of 0, ¼, ½ and ¾ pixel, have the same bitmap box and differ by at most 5 levels a pixel, 0.37 on average for the worst glyph (2026-11-25); the advances are FreeType's to 1/65536 pixel. Two strings with each glyph at its exact pen fraction differ by at most 5 levels; drawn through the cache, at quarter pixels, by at most 33 and 2.2 on average. Every glyph's mask at 48 px covers its curves' exact area within its perimeter times 1/16 px. Layouts of fixed and 200 random texts match a layout in Python by the rules above to 0.001 px.
- **Fuzzing**: every truncation of the `.ttf` and the `.ttc` up to 512 bytes and every 17th after, and 10,000 seeded mutations, each parsed in every face with every glyph outlined and rendered and a text laid out, natively plain and `--checked`: each an `Ok` or an `Err`, never a failure.
- **Speed**, natively (2026-11-25, a shared 4-core x86-64 machine): `parse` of the test font about 3 µs; the 804 characters of `benchmarks/images_pillow.py`'s paragraph at 16 px wrapped at 780 px, laid out in about 0.1 ms; laid out, rasterised with a new cache (153 masks) and drawn on an 800 by 400 canvas in about 5.5 ms, of which 2.9 ms make the canvas (`draw.blank`); with the cache kept, 3.8 ms. Pillow does the same work in 25 ms (`benchmarks/images_std.my`).

## Not yet

- `GPOS` pair kerning (the test font's `kern` table has the same pairs), `CFF` outlines (`.otf` fonts are `Unsupported`), WOFF 1.
- Of `GSUB`, a substitution that ends with another number of glyphs than characters isn't shown (a font whose `liga` joins `f` and `i` into one glyph: the letters keep their own), alternates (3) and reverse chaining (8) are skipped, and lookup flags aren't honoured (a lookup that would skip marks matches them); a language system other than the default one isn't chosen ([[MYLA-1414]]).
- Complex shaping (Arabic, Indic), bidirectional text, hinting, colour and bitmap glyphs, subpixel (LCD) antialiasing, vertical metrics and WOFF 2 are out of scope.
- A font set's line metrics are its first face's: a fallback face with taller glyphs may reach past a line's ascent.
- No hyphenation, and of UAX #14's required breaks only `\n` ends a line (a `\r`, U+2028 or U+2029 is a break opportunity, not a line's end). A fallback face is chosen a character at a time, so a combining mark may come from another face than its letter.
