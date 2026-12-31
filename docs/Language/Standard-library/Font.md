# std.font

Use TrueType fonts (`.ttf` and `.ttc` files): find out how wide a text is, break it into lines, and draw it into a picture with [[Language/Standard-library/Draw]].

In a program with a window you rarely need this module: the [[Language/UI-library]] uses it for you.

```myla
import std.draw as draw
import std.font as font
import std.image as image
from std.draw import Paint
from ui.fonts import carried_regular

fun main() {
    let f = carried_regular()      // the font that comes with the UI library
    let (width, height) = font.measure(f, "Hello, Myla!", 16.0)
    print(width > 50.0 && height > 10.0)

    var c = draw.blank(200, 40, image.rgb(255, 255, 255))
    c.fill_text(f, "Hello, Myla!", 10.0, 8.0, 16.0, Paint.Solid(image.rgb(0, 0, 0)))
}
// output:
// true
```

`16.0` is the size of the text in pixels. The position is the top left corner.

It works for scripts written from left to right with one sign for each letter, such as Latin, Greek and Cyrillic.

[TOC]

## Get a font

From a file:

```myla fragment
let f = font.parse(fs.read_bytes("fonts/Mine.ttf")?, 0)?
print(f"{f.family} {f.style}, weight {f.weight}")
```

| Function | Gives |
| --- | --- |
| `parse(b: [uint8], index: int = 0) -> Result<Font, FontError>` | the font in the bytes of a file; `index` chooses one of a `.ttc`, which holds several |
| `face_count(b: [uint8]) -> int` | how many fonts are in the file; 0 if it is none |

From the system:

```myla fragment
if let Some(info) = font.find("DejaVu Sans", 400, false) {
    let f = font.open(info.path, info.index)
}
```

| Function | Gives |
| --- | --- |
| `find(family: str, weight: int, italic: bool) -> Option<FaceInfo>` | an installed font; `""` for the system's usual one. The weight is 400 for regular, 700 for bold |
| `scan(dirs: [str]) -> [FaceInfo]` | all fonts in these folders |
| `find_in(faces: [FaceInfo], family: str, weight: int, italic: bool) -> Option<FaceInfo>` | the same as `find` in such a list. To find several, scan once and use this |
| `open(path: str, index: int = 0) -> Option<Font>` | the font in a file. It leaves the shapes of the letters in the file and reads each when it is drawn, so that a Chinese font of 16 MB takes less than half a megabyte. `None` if the file isn't there or can't be used; the file must stay where it is |
| `info.covers(cs: [char]) -> [bool]` | which of these characters a font in the list has |
| `system_dirs() -> [str]`, `default_families() -> [str]` | where the system keeps fonts; the names tried for the usual one |

A `FaceInfo` has `path`, `index`, `family`, `style`, `weight` and `italic`. WebAssembly has no system fonts.

A `FontError` says why a file can't be used: `Truncated`, `BadSignature` (not a TrueType font), `MissingTable(name)`, `Unsupported(what)`, `Corrupt(what)` or `NoFace(index)`. `message()` says it in words.

```myla
import std.font as font

fun main() {
    if let Err(e) = font.parse("no font at all".bytes()) { print(e) }
}
// output:
// not a TrueType font
```

## Draw text

| Method of a `Canvas` | Does |
| --- | --- |
| `fill_text(f: Font, text: str, x: float32, y: float32, px: float32, paint: Paint)` | draws a text with its top left corner at `(x, y)` |
| `fill_masks(ms: [Mask], paint: Paint)` | draws the letters that a cache gives, see below |

**When you draw often**, as in a window, keep a `GlyphCache`. It draws each letter once and remembers it:

```myla
import std.draw as draw
import std.font as font
import std.image as image
from std.draw import Paint
from ui.fonts import carried_regular

fun main() {
    let f = carried_regular()
    let black = Paint.Solid(image.rgb(0, 0, 0))
    var c = draw.blank(120, 50, image.rgb(255, 255, 255))
    var cache = font.glyph_cache(f)
    var y: float32 = 4.0
    for line in ["first line", "second line"] {
        c.fill_masks(cache.masks(font.layout(f, line, 14.0), 6.0, y), black)
        y += 20.0
    }
    print(cache.count() > 0)
}
// output:
// true
```

| Function or method | Does |
| --- | --- |
| `glyph_cache(f: Font) -> GlyphCache` | an empty cache for a font |
| `glyph_cache_for(set: FontSet) -> GlyphCache` | one for [several fonts](#several-fonts) |
| `masks(l: TextLayout, x: float32, y: float32) -> [Mask]` | the letters of a layout at this place, for `fill_masks` |
| `masks_on(c: Canvas, l: TextLayout, x: float32, y: float32) -> [Mask]` | the same for a canvas that is scaled, moved or turned |
| `mask(g: int, px: float32, x: float32, y: float32) -> Mask` | a single sign |
| `with_limit(bytes: int) -> GlyphCache` | a cache that forgets the oldest letters past this size; for programs that zoom |
| `bytes() -> int`, `count() -> int`, `face(i: int) -> Font` | how much it holds; how many letters; its fonts |

## Break text into lines

`layout` places every letter. Give it a width, and it breaks the text at spaces:

```myla
import std.font as font
from std.font import Align
from ui.fonts import carried_regular

fun main() {
    let f = carried_regular()
    let text = "The quick brown fox jumps over the lazy dog."
    let options = font.layout_options().with_max_width(200.0).with_align(Align.Center)
    let l = font.layout(f, text, 14.0, options)
    print(l.lines > 1)
    print(l.width <= 200.0)
    let first = l.text_lines[0]
    print(text[first.start:first.end].starts_with("The quick"))
}
// output:
// true
// true
// true
```

| Function | Gives |
| --- | --- |
| `layout(f: Font, text: str, px: float32, opts: LayoutOptions = layout_options()) -> TextLayout` | the text in lines |
| `measure(f: Font, text: str, px: float32) -> (float32, float32)` | only width and height |
| `layout_options() -> LayoutOptions` | the usual options, to be changed with the methods below |

| Method of `LayoutOptions` | Sets |
| --- | --- |
| `with_max_width(w: float32)` | the width at which lines break; without it, only at `\n` |
| `with_align(a: Align)` | `Left`, `Center` or `Right` |
| `with_line_height(k: float32)` | the distance of the lines: 1.0 is what the font suggests |
| `with_max_lines(n: int)` | at most `n` lines |
| `with_truncation(t: Truncation)` | where `…` stands in a text that is cut: `End`, `Middle` or `Start`; `Off` for none |
| `with_break_words(on: bool)` | whether a word that is too long may be broken |
| `with_tab(n: int)` | the width of a tab, in spaces (4) |
| `with_kerning(on: bool)` | whether pairs such as `AV` move together (they do) |

To fit a label into its place: `with_max_width(110.0).with_max_lines(1).with_truncation(Truncation.End)` gives `The quick brown f…`.

| Field of `TextLayout` | Is |
| --- | --- |
| `width`, `height` | the size |
| `lines: int`, `text_lines: [TextLine]` | how many lines; for each `start` and `end` (positions in the text), `x`, `baseline`, `advance` |
| `truncated: bool` | whether something was left out |
| `glyphs: [Placed]` | every sign: `glyph`, `x`, `y`, `offset` (its position in the text), `face` |
| `stops: [CaretStop]` | every place where a cursor can stand: `offset`, `x`, `line` |
| `ascent`, `descent`, `px` | how far it reaches above and below the baseline; the size of the text |

## Cursor, click and selection

For a text field of your own you need to know where the cursor stands and what a click means:

| Method of `TextLayout` | Gives |
| --- | --- |
| `caret(offset: int) -> (float32, float32, float32)` | the cursor before this position: `x`, `y` and height |
| `offset_at(x: float32, y: float32) -> int` | the position in the text that a click at this point means |
| `selection_rects(start: int, end: int) -> [TextRect]` | what to colour for a selection: one rectangle (`x`, `y`, `w`, `h`) for each line |
| `stop_index(offset: int) -> int` | the number of the place in `stops` |

```myla
import std.font as font
from ui.fonts import carried_regular

fun main() {
    let l = font.layout(carried_regular(), "Café au lait", 14.0)
    let (x, y, height) = l.caret(5)       // behind "Café": é has two bytes
    print(l.offset_at(x, y))
    print(l.selection_rects(0, 5).len())
}
// output:
// 5
// 1
```

Everything is measured from the top left corner of the layout. Positions in the text count bytes. A cursor never stops inside a character, also when it consists of several, as a flag does.

Characters that show nothing, such as a direction mark, a joiner or a zero-width space, take no room. A soft hyphen (`\u{AD}`) says where a word may be divided: it shows as a hyphen when a line ends at it, and not at all elsewhere.

## Several fonts

One font rarely has every sign. A `FontSet` tries several in turn:

```myla fragment
let set = font.font_set([body, symbols])
let l = set.layout("done ✓", 16.0)
var cache = font.glyph_cache_for(set)
c.fill_masks(cache.masks(l, 10.0, 10.0), ink)
```

| Function or method | Gives |
| --- | --- |
| `font_set(faces: [Font]) -> FontSet` | a set; the first font decides the height of the lines |
| `set.layout(text, px, opts)`, `set.measure(text, px)` | as above, with each sign from the first font that has it |
| `set.face_for(c: char) -> int` | which font that is |
| `f.with_fallback(faces: [Font]) -> Font` | the font with others behind it: `layout`, `measure` and `glyph_cache` then work as with a set |
| `f.face(i: int) -> Font`, `f.faces() -> [Font]` | the font that a sign of a layout comes from (`Placed.face`); all of them |
| `lacking(f: Font, text: str) -> [char]` | the characters of a text that none of them has |
| `choose(faces: [Font], weight: int, italic: bool) -> Option<Font>` | of the fonts of one family, the one nearest to what you want |

Bold and italic are fonts of their own, usually in files of their own.

## Inside a font

A `Font` has the fields `family`, `style`, `weight` (100 thin to 900 black), `italic`, `glyph_count`, and the measures `units_per_em`, `ascender`, `descender` and `line_gap`, in the font's own units. A *glyph* is one sign in a font, with a number.

| Method | Gives |
| --- | --- |
| `glyph(c: char) -> int` | the number of the sign for a character; 0 if the font has none |
| `scale(px: float32) -> float32` | how many pixels a unit is at this size |
| `advance(g: int) -> int`, `lsb(g: int) -> int`, `kerning(a: int, b: int) -> int` | how far the pen moves; where the sign starts; how two move together. In units |
| `outline(g: int) -> Option<Path>` | the shape as a path to draw, in units, with `y` **upwards** |
| `points(g: int) -> Option<Outline>` | the shape as points, as the file has it |
| `features() -> [str]`, `with_features(tags: [str]) -> Font` | what the font can replace, such as `->` by an arrow (`calt`, `liga`) or a zero by one with a slash (`zero`); the font with some of it switched on |

| Function | Gives |
| --- | --- |
| `render_glyph(f: Font, g: int, px: float32, dx: float32 = 0.0) -> Mask` | one sign as a mask, placed relative to the pen on the baseline |
| `glyphs_of(f: Font, text: str) -> [int]`, `substitute(f: Font, gs: [int]) -> [int]` | the signs of a text; signs with the font's replacements made |

A letter followed by a combining accent, `e\u{301}`, is drawn as the one letter `é` when the font has it.

(The fields `data` and `lookups` are the font's own; `MAX_DEPTH` is how deeply signs may be made of other signs.)

## Pitfalls

- **`parse` takes the file's bytes**, not its path.
- **A character the font lacks** is drawn as a box. Put a second font behind it with `with_fallback`, or use a `FontSet`.
- **Most `.otf` files** are `Unsupported`. Look for the `.ttf` version.
- **Arabic, Hebrew and Indian scripts** need more than this module does.
- **Slow text**: keep a glyph cache, or every letter is computed again.
- **Sizes and positions are `float32`**: `let y: float32 = 4.0`.

## See also

[[Language/Standard-library/Draw]], [[Language/Standard-library/Image]], [[Language/Standard-library/Unicode]].
