# std.font

Use TrueType fonts (`.ttf` and `.ttc` files): find out how wide a text is, break it into lines, and draw it into a picture with [[Language/Standard-library/Draw]]. The scripts that work are those written from left to right with one sign for each letter, such as Latin, Greek and Cyrillic.

In a program with a window you rarely need this module: the [[Language/UI-library]] uses it for you.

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

`parse` checks the file and keeps its bytes; it takes only microseconds. `family` and `style` are the font's names. `weight` goes from 100 (thin) over 400 (regular) and 700 (bold) to 900. `ascender`, `descender` (negative) and `line_gap` say how much room a line needs. All measures are in font units, `units_per_em` of them to the size of the font, with y growing upward; `f.scale(px)` turns them into pixels.

A `FontError` (with `message()`) says why a file can't be used: `Truncated` (cut off), `BadSignature` (no TrueType font), `MissingTable(name)`, `Unsupported` (such as the CFF outlines of most `.otf` files), `Corrupt`, or `NoFace(i)` (a collection has fewer faces).

| Method | What it gives |
| --- | --- |
| `f.glyph(c: char) -> int` | The glyph of `c` through `cmap`, 0 (`.notdef`) for a character the font lacks |
| `f.advance(g) -> int`, `f.lsb(g) -> int` | Glyph `g`'s advance width and left side bearing (`hmtx`); 0 past the glyphs |
| `f.kerning(a, b) -> int` | The `kern` table's value for the pair, to add to `a`'s advance; 0 without one |
| `f.outline(g) -> Option<draw.Path>` | The glyph's contours in font units, y up: lines and quadratic curves, a closed subpath a contour; `None` for a glyph without contours (a space), past the glyphs, or broken |
| `f.scale(px: float32) -> float32` | Pixels a font unit at `px` pixels to the em |

A character the font lacks is glyph 0.

A letter followed by combining marks, as in `e\u{301}`, is laid out as the one letter they are (`é`) when the font has it. A mark that has no such letter gets a sign of its own.

A glyph can be made of others, as `é` often is of `e` and an accent; `outline` puts them together.

### Glyph substitution

```myla fragment
fun with_features(self, tags: [str]) -> Font      // a method of Font: ["calt", "liga"] turns on a coding font's ligatures
fun features(self) -> [str]                       // the GSUB feature tags the face has
pub fun substitute(f: Font, gs: [int]) -> [int]   // glyphs (-1: not the face's) with f's features applied
pub fun glyphs_of(f: Font, text: str) -> [int]    // a glyph a character, f's features applied
```

Some fonts can replace signs by others, for example to draw `->` as one arrow (ligatures) or a zero with a slash. `f.features()` lists the names of what a font offers, `f.with_features(tags)` gives the font with some of them switched on, such as `["calt"]`. `layout` then uses them. The result always has one sign for each character, so positions in the text stay right; a font whose `fi` is a single sign keeps its two letters; the fonts of a font set after the first aren't replaced.

## Glyph masks

```myla fragment
pub fun render_glyph(f: Font, g: int, px: float32, dx: float32 = 0.0) -> Mask   // std.draw's Mask
```

`render_glyph` draws glyph `g` at `px` pixels as a mask, moved right by `dx` (less than a pixel). The mask's top left corner is at `(m.x, m.y)` from the point where the pen stands on the baseline, with y growing downward, so `m.y` is usually negative. A space gives an empty mask.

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

`layout` breaks a text into lines and places every sign. Lines end at `\n` and, with a `max_width`, at a space or another place where a line may break. A word wider than `max_width` stays whole unless you set `break_words`. A tab moves to the next multiple of `tab` spaces. Lines are `line_height` times the font's own height apart, and are aligned within `max_width`, or within the widest line without one.

The result holds the placed glyphs (not the spaces, tabs and breaks), each at its pen position on its line's baseline from the layout's top left corner, with the byte offset in the text of the character it shows and its face (0, or an index of a font set's faces); `width`, the widest line's advance (trailing spaces not counted); `height`, from the first line's ascender to the last line's descender; the number of lines (0 for an empty text, 2 for a text that ends in `\n`); and the size. `measure` is `layout` with the default options, as `(width, height)`.

The `with_max_width`, `with_align`, `with_line_height`, `with_tab`, `with_kerning`, `with_max_lines`, `with_truncation` and `with_break_words` methods give a changed copy of the options.

### Truncation and a line limit

To fit a label into its place, cut it instead of wrapping: `max_lines` keeps that many lines, and `truncation` puts an ellipsis (`…`) at the `End`, the `Start` or the `Middle` of what was cut. `truncated` is true when something was left out, so you can offer the whole text elsewhere.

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

For a text field you need to know where the caret stands, which character a click hits, and what a selection covers. A layout keeps that too: every `Placed` sign has the `offset` of its character in the text, in bytes; `text_lines` holds each line's `start`, `end`, `baseline`, `x` and `advance`; `stops` the places where the caret can stand, one before each character as a reader sees it and one at the end.

- `l.caret(offset)` gives the caret's top as `(x, y, height)`, measured from the layout's top left corner.
- `l.offset_at(x, y)` gives the offset that a click at this point means.
- `l.selection_rects(start, end)` gives one `TextRect` for each line of a selection; draw it with `c.fill_rect(x + r.x, y + r.y, r.w, r.h, paint)`.

```myla fragment
let text = "Caf\u{E9} au lait"
let l = font.layout(f, text, 14.0, font.layout_options().with_max_width(60.0))  // "Café au " and "lait"
let (x, y, h) = l.caret(9)          // 0.0, 16.10, 15.64: the second line's start
let at = l.offset_at(25.0, 5.0)     // 3: before 'é', the nearer side of it
for r in l.selection_rects(3, 10) { // "é au " on the first line, "l" on the second
    c.fill_rect(2.0 + r.x, 1.0 + r.y, r.w, r.h, Paint.Solid(image.rgb(150u8, 190u8, 255u8)))
}
```

`examples/text_field.my` draws a selection and a caret this way. Offsets are bytes, and carets stop at grapheme clusters: `e\u{301}` (an `e` and a combining acute) is one stop, so a cursor moved from stop to stop, or by `unicode.next_grapheme` and `prev_grapheme`, moves by user-perceived characters.

The segmentation costs a program that lays text out std.unicode's tables and a layout that wraps the time of `line_breaks`.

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

One font rarely covers a whole text: a symbol, another script or an emoji is another font's. A `FontSet` holds faces tried in turn: `set.layout` takes each character's glyph from the first face that has one (`set.face_for(c)` says which; a character none has is the first face's `.notdef`), and each `Placed` glyph names its `face`, an index of `faces`. Each glyph is advanced by its own face's metrics at the size, kerning applies between two glyphs of one face, and the line metrics (ascent, descent, line gap) are the first face's. `font_set([f]).layout(…)` is `layout(f, …)`. `glyph_cache_for(set)` makes a cache that renders each glyph from its face.

Bold and italic are other faces of a family, other files or other faces of a collection. `choose(faces, weight, italic)` picks the face of `faces` nearest a request as CSS does: the slope first (an italic face for italic, else an upright one, and the other way round when there is none), then the weight: from 400 to 500 the weights up to 500 first, then the lighter ones, then the heavier; below 400 the lighter first, above 500 the heavier first.

`find(family, weight, italic)` looks for a font installed on this computer; an empty family means the system's usual one. It searches the disk each time, so to find several fonts, call `scan(system_dirs())` once and use `find_in(faces, family, weight, italic)` on the result. `scan` works on any folders. `default_families()` are the names tried for the usual font. WebAssembly has no system fonts.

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

No font is built into std.font: that waits for a way to embed a file in a program.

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

Masks are placed in pixels, so `masks` ignores a canvas's transform: shapes drawn at scale 2 and text through `masks` don't line up. `cache.masks_on(c, l, x, y)` gives a layout's masks for the canvas `c`, with the layout's top left corner at `(x, y)` in `c`'s user space. When `c`'s transform is a translation and a uniform scale `k` (a display's scale, a zoom), the masks are the cache's at `px × k`, placed at the transformed pens: the same as laying the text out at `px × k`, since advances are linear in the size, and as cheap as `masks` once cached (0.1 µs a glyph). Under any other transform (a rotation, a skew, unequal scales, a flip) each glyph's outline is transformed and filled within `c`'s clip: exact, but rasterised every time and not cached, about 12 µs a glyph at 16 px natively, so animated or rotated text costs a rasteriser's pass a glyph a frame.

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

## Pitfalls

- **`parse` takes the file's bytes**: `fs.read_bytes(path)` first.
- **A character the font lacks** is drawn as a box. Use a `FontSet` with a second font for symbols and emoji.
- **OpenType fonts with CFF outlines** (most `.otf` files) are `Unsupported`.
- **Arabic, Hebrew and Indian scripts** need shaping and right-to-left text, which isn't available.
- **Drawing the same letters often**: keep a glyph cache, or every letter is computed again.

## See also

[[Language/Standard-library/Draw]], [[Language/Standard-library/Image]], [[Language/Standard-library/Unicode]].
