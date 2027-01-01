# Notes on std images

What [[Architecture/Reference-notes]] describes, for the pages named below.

[TOC]

## Draw

From [[Language/Standard-library/Draw]].

**std.draw**

The module is a folder ([[MYLA-2004]]): [[lib/std/draw/draw.my]] only passes on what is public; the parts are internal: `path` (paths and shapes), `raster` (the rasteriser and masks), `paint` (gradients and what a canvas draws with), `canvas` (with pixel art and the bitmap font), `stroke` and `cases` (the tests of the whole, which no program loads).

- 2D vector drawing ([[MYLA-968]], D313): paths of lines and Bézier curves, a rasteriser that gives each pixel the exact share of it a path covers, strokes with joins, caps and dashes, and an RGBA canvas that fills, strokes and composites onto an `Image8` ([[Language/Standard-library/Image]]). It has a built-in bitmap font, so a program can write text with no font file; TrueType text goes through std.font, which hands this module its glyph outlines. The plan is [[Project/Standard-library-roadmap/Images-vision-and-fonts#std.draw: 2D vector drawing (MYLA-968)]].

**Rasterising**

- `rasterize_clipped` gives a mask over the part within `clip`, and `coverage` gives a whole `width` by `height` Gray image at the origin. Either is a failure past what it can hold: `rasterize_clipped` a mask of more than 2^28 pixels (as `rasterize`), `coverage` an image `image.new` refuses (a negative size, more than 2147483647 samples), with `image.new`'s message. A clip may reach past the `int` range: its end is counted in `int64` ([[MYLA-1102]]).

**Clipping to a path**

- A clip whose coverage is all whole pixels, such as a rectangle at whole numbers, keeps no mask: the clip stays a rectangle, which costs nothing per pixel. A mask costs a byte a pixel of its rectangle and one multiplication a drawn pixel. Measured natively at 1920 × 1080 (2026-12-02, shared 4-core x86-64, the best of 10): `clip_path` to a 1000 × 800 rounded rectangle takes 6.7 ms (rasterising it and multiplying it into the old clip), and filling the whole canvas through it 10.3 ms, where the same fill through a rectangle clip of that size takes 5.3 ms.

**Layers and shadows**

- Each blurred value is the sum of its window's inputs in order, so two windows that hold the same inputs give the same value to the bit, and the blur sums only where they don't (MYLA-1218): a row of the mask equal to the one above gives the same row across, a window whose inputs and the one before it are all one value (a run of `2 ceil(3 blur) + 2`) gives the value before it, and a column across equal to the one before it gives the same column down. A shape with straight edges is mostly such runs: only the values near its edges and corners are summed, and the result is the bytes summing every value gives (a module test holds it to the summing blur). `c.shadow_mask(path, blur, dx, dy)` gives the blurred coverage over the whole canvas, whatever the clip; filling it with `fill_mask` draws what `shadow` draws, to the byte, so a painter can keep it: lib/ui's keeps a view's shadow by its outline, blur, offset, scale and the canvas's size, up to 4 MB of masks, and a repaint fills the kept mask.
- Costs, natively at 1920 × 1080 (2026-12-02, shared 4-core x86-64, the best of 10): a layer is a buffer of 4 bytes a pixel of its rectangle, made transparent, and one compositing pass over it. An empty layer over the whole canvas takes 11.6 ms, nearly all of it making the 8 MB buffer (`list.filled`, [[MYLA-949]]); the same layer with the whole canvas filled in it 37 to 40 ms; a 300 × 200 layer with a rounded rectangle in it 1.8 ms. A shadow of a 300 × 200 rounded rectangle blurred by 8 pixels takes 11 ms (two passes of 49 taps), without a blur 0.8 ms.
- On 2026-12-04 (`benchmarks/draw_ops.my`, the same kind of machine, noisy), the shadow of lib/ui's gallery card (280 × 220 points, corners of 10, a blur of `radius × scale` pixels): radius 4 at scale 2 63 ms before the blur summed only where windows differ, 3.8 ms after (2.7 ms the mask, 1.1 ms its fill); radius 2 at scale 1 9.3 ms, 0.8 ms; radius 8 at scale 2 133 ms, 10.6 ms; radius 24 at scale 2 603 ms, 101 ms. Filling a kept mask is the 1.1 ms (0.42 ms once [[MYLA-1400]] compares rows as blocks).

**What a window needs**

- A window repaints what changed and hands its pixels to the system. `c.scroll(r, dx, dy)` moves the pixels of the rectangle `r` (canvas pixels, narrowed to the clip's rectangle) by `(dx, dy)` within it, so a scrolled view paints only the strip that comes in: what lands outside `r` is dropped, the strip it uncovers keeps its old pixels, and overlapping moves are copied in the right order whichever way they go. It copies pixels as they are, without blending or a clip path. Moving a whole 1920 × 1080 canvas by 40 rows took 6 to 8 ms natively (2026-12-02); since rows move with `copy_within` (whole rows as one block, MYLA-1225), a 1600 × 1200 canvas moves by 80 rows or columns in 0.3 to 0.36 ms, where the byte loop took 8.4 to 10.3 ms (2026-12-04). std.image's `to_bgra(img, r, opaque)` gives a rectangle of the canvas's RGBA as the BGRA (premultiplied) or BGRX bytes X11 and Windows show ([[Language/Standard-library/Image#change-a-picture]]); the browser's `putImageData` takes `c.image.data` as it is.
- Text is many small masks, so `fill_mask` with a solid paint and no clip path takes a path of its own: one clip test a mask, then a row at a time over the canvas's list taken out of it, the blend written out (the result is `blend`'s to the byte; a module test compares them over opaque, translucent and transparent pixels), and `clear` fills its rows the same way. Since MYLA-1225 `clear` writes a row's first pixel, copies it over the row in doubling runs and the row over the others, block copies natively (`copy_within`): 0.17 ns a pixel at 1598 × 1198, where writing every pixel took 2.1 to 2.5 ns. A solid fill without a clip path fills the runs of 8 cells no edge touched (the rasteriser marks the others) as spans, an opaque span copied from the row above or doubled: `fill_rect` of 1598 × 1198 opaque 0.47 ns a pixel (7.4 before), a 400 × 300 rounded rectangle 0.08 ms (1.34); a translucent span is still blended a pixel at a time ([[MYLA-1402]]). Nothing keeps the cleared picture for the next `clear`, as the canvas once did (`cleared`): the canvas then shared its list, and the first pixel drawn copied all of it, over 16 MiB into fresh memory of the system's each frame ([[MYLA-2031]]).
- **Who else holds the picture.** A list with two holders is copied whole at the next write, so nothing on a frame's way may keep the canvas's picture past the frame: not the canvas (above), not `end_layer`, whose popped `Layer` hands the picture under the layer over (`self.image = l.parent`, the field's last use, which the compiler moves: [[MYLA-2070]]), not the window, which keeps a copy of its own (`Window.shown`). `test_window_pixels.py` counts the page faults of a frame, which such a copy multiplies.
- `benchmarks/text_page_std.my` lays out and paints a 1920 × 1080 page of text with std.font (`font.layout` wrapped at the page's width, `cache.masks`, `c.fill_masks`), 6,437 glyphs at 20 px in 46 lines with the suites' test font. Natively, 2026-12-02 on a 4-core 2.1 GHz Xeon shared with other work, the best of 30 frames, the programs before and after the change run in turn four times: the whole frame (clear, layout, masks from a warm cache, fill) went from 21.5 to 6.9 ms, 3.3 to 1.07 µs a glyph; `clear` from 9.7 ms to nothing, and `fill_masks` from 10.1 to 5.5 ms, 1.56 to 0.85 µs a glyph, the 0.7 ms copy of the cleared image included (4.8 ms, 0.75 µs a glyph, without it). Layout and masks, std.font's, take the other 1.5 ms.

**Pixel art and the bitmap font**

- `c.line_aliased(x0, y0, x1, y1, color)`: A line of whole pixels, both ends included (Bresenham's), `color` blended onto each. Only the part within the clip's bounds is walked: the walk's pixel after k steps along the longer axis is in closed form, so a line from x = −2³¹ to 2³¹ − 1 costs the pixels it crosses on the canvas, and lights the same pixels as the whole walk ([[MYLA-1061]]). `text_bitmap` likewise counts its cells in `int64` and cuts each to the clip

### Accuracy and speed

- **References** (`tests/burn/test_draw.py`). Random polygons, including convex, star-shaped, self-intersecting and clipped ones, by both rules, are compared with exact per-pixel areas computed in Python, within one level. Circles, ellipses, rounded rectangles, an even-odd ring and strokes of every join, cap and a dash pattern, at 0.01 px, are compared with numpy references sampled 32 × 32 a pixel, within 4 levels, 0.4 on average. Lines are compared with Pillow's `ImageDraw.line`, rectangles with `ImageDraw.rectangle`, and scaling with `Image.resize` (nearest: equal; bilinear upscaling: within one level).
- **Speed**, natively on 1024 × 1024 (measured on 2026-11-25 on a shared 4-core x86-64 machine, the working tree of [[MYLA-968]] over `0ad529e`): 10,000 random triangles within 64-pixel boxes, translucent, fill in about 0.11 s; 10,000 triangles with vertices anywhere on the canvas (about 90,000 pixels each) in about 8.5 s, about 100 million composited pixels a second; a polyline of 1000 random points, 3 pixels wide, strokes in 0.05 to 0.07 s depending on the join.
- At the default tolerance the chords of a curve lie inside it, by at most a quarter of a pixel. A thin, small circle loses a little area this way, as in other renderers that flatten. Pass a smaller tolerance to `rasterize` or `coverage` for more exact curves.

### Not yet

- Hairlines thinner than a pixel get their exact area, which makes them faint, with no minimum width.
- No conical (two-circle) gradients, no repeat or reflect spread, no transformed images (draw an image through `Paint.Pattern` for that), and no blend modes other than source-over.

## Font

From [[Language/Standard-library/Font]].

**std.font**

The module is a folder ([[MYLA-2004]]): [[lib/std/font/font.my]] passes on what is public and has the text methods of a canvas (`fill_text`, `fill_masks`); the parts are internal: `sfnt` (the tables, the metrics, the character map), `outline`, `shape` (GSUB), `layout` (and masks), `find` (font sets, the system's fonts), `cache`, `sample` (a small font made in memory, which the cases of three parts and `cases` use) and `cases` (the tests of the whole, which no program loads).

- TrueType fonts ([[MYLA-969]], D313): `.ttf` files and `.ttc` collections parsed, glyph outlines as std.draw paths ([[Language/Standard-library/Draw]]), glyphs rasterised unhinted into coverage masks at a quarter of a pixel, and a simple text layout: characters to glyphs through `cmap`, advances, `kern` pairs, lines broken within a width at Unicode's line-break opportunities and at `\n`, carets at grapheme clusters (both from [[Language/Standard-library/Unicode]]), left, centred or right aligned. That is enough for Latin, Greek and Cyrillic UI text. The plan is [[Project/Standard-library-roadmap/Images-vision-and-fonts#std.font: TrueType and text (MYLA-969)]].

**Fonts**

- `FontError` is a bare enum with `message()` and `Format` (D168), separate from std.image's `ImageError`: a font is no image, and its errors name tables and faces. `Truncated` is a file that ends inside its header, its table directory or a table; `BadSignature` one that is no TrueType font; `MissingTable("glyf")` a table the font needs; `Unsupported` CFF outlines (an OpenType `OTTO` font) or a font without a Unicode `cmap` of format 4 or 12; `Corrupt` numbers out of their range (units per em outside 16 to 16384, a `loca` format other than 0 or 1, more horizontal metrics than glyphs); `NoFace(i)` a face index past the file's faces.

**Glyph substitution**

- [[MYLA-1283]]. `f.with_features(tags)` is the face with the lookups of its `GSUB` features `tags` on (none by default); `layout`, `substitute` and `glyphs_of` then apply them, each lookup in turn over the whole text from its start, as OpenType's shaping does: a lookup tried at each glyph whose set of first glyphs (made by `with_features`, a bit a glyph) holds it, a chained context's nested lookups applied at their positions and the text taken up again after its input. Read: the script list (Latin's default language system, else the default script's, else the first script's; a required feature too), the feature list, the lookup list, extension subtables (type 7), single substitutions (type 1, formats 1 and 2) and chained context substitutions (type 6, formats 1, 2 and 3), with coverage and class definition tables of both formats; every number read past the table's end is 0, so a broken table matches nothing rather than failing. These keep one glyph a character, which is how Fira Code makes its ligatures: `->` is an empty glyph and an arrow that reaches back over its cell, both the characters' advance, so a layout's carets and clicks stay where the characters are. A layout uses the substituted glyphs of its first face (a font set's fallback faces aren't substituted, and a character of another face breaks a context). `tests/ui/ligatures_test.my` compares the glyphs of 125 strings in the carried Fira Code's two faces with HarfBuzz's (`scripts/gen_ui_font.py --cases`): all equal.

**Layout**

- `layout` places each character's glyph at its pen position: the pen moves by the glyphs' advances and the `kern` table's pairs (with `kerning`), in pixels, unrounded. A line ends at `\n` and, with a `max_width` other than 0, before a word that would pass it; a word wider than `max_width` stays whole on its line. A word runs from one of UAX #14's break opportunities to the next (`unicode.line_breaks`, [[MYLA-1050]]): after the spaces between words, after a hyphen, between ideographs, never at a no-break space nor before a closing mark (`AB !` stays together, its space inside the word), so Latin text breaks after its spaces as before and text without spaces breaks too. Spaces at a break are dropped; spaces that start a paragraph indent it. A tab moves the pen to the next multiple of `tab` spaces' width. Lines are `line_height` times the font's line height apart (ascender minus descender plus line gap), the first baseline the ascender below the top. They are aligned within `max_width`, or within the widest line without one. Characters below U+0020 other than `\t` and `\n` and the Default_Ignorable_Code_Point ones (`unicode.is_default_ignorable`, D487, [[MYLA-1647]]) take no glyph and no advance (kerning goes over them), and a character the font lacks is its `.notdef` glyph. With `break_words`, a word wider than `max_width` is broken between grapheme clusters instead: as many as fit on each line, at least one.
- A soft hyphen (U+00AD) is a break opportunity that shows. The layout keeps the parts of a word at its soft hyphens together and divides it only when it doesn't fit: after the last part that fits with its hyphen (U+2010, or `-` where the font lacks it), else the whole word goes to the next line, else, on a line of its own, at the first soft hyphen, or inside a part with `break_words`. The hyphen's glyph has the soft hyphen's offset. lib/ui's rich text and its grid of cells break lines themselves and show no hyphen there ([[MYLA-2588]]).

**Truncation and a line limit**

- A label that must fit can be cut instead of wrapped ([[MYLA-977]]). With `max_lines` other than 0 the lines past them are left out. With a `truncation` other than `Off`, the last line kept is then cut and shows an ellipsis, `…` (U+2026), or three full stops when the font lacks it: `End` keeps as many grapheme clusters of its paragraph (to the next `\n`) as fit `max_width` with the ellipsis after them, `Start` the ellipsis and as many of the text's last paragraph as fit, `Middle` the start and the end around it (a character of the start, then one of the end, while they fit). Spaces beside the ellipsis are dropped. Without a `max_width`, `End` keeps the line as it was and adds the ellipsis, `Start` shows the ellipsis and the text's last line, `Middle` both. A truncation also cuts a line wider than `max_width` (a word that didn't break) to fit it, at its end, middle or start. `truncated` is true when lines were left out or cut, so a view can offer the whole text in a tooltip.

**Where every character is**

- A text field needs three things a layout's glyphs alone don't give: where its caret stands, which offset a click lands on, and what a selection covers ([[MYLA-976]]). So a layout also keeps every character, spaces, tabs and `\n` included. Each `Placed` glyph has the byte `offset` of its character. `text_lines` are the lines: each line's bytes (`start` to `end`, the spaces and tabs at its end included, the `\n` that ends it not), its `baseline` from the layout's top, its left edge `x` where the alignment put it, and its `advance`, the pen after its last character, trailing spaces included, so that a caret can stand after a trailing space. An empty text has one line too (and `lines` 0), so that its caret has a place. `stops` holds a caret stop for every grapheme cluster (UAX #29's extended clusters, `unicode.grapheme_ranges`: a letter with its combining accents, an emoji with its modifier, a flag) and one for the text's end, in the order of their offsets: where the caret stands before it, on which line. `ascent` and `descent` are the font's, in pixels, both positive: a caret reaches that far above and below its baseline.
- `examples/text_field.my` draws a selection and a caret this way. Offsets are bytes, and carets stop at grapheme clusters ([[MYLA-1050]]): `e\u{301}` (an `e` and a combining acute) is one stop, so a cursor moved from stop to stop, or by `unicode.next_grapheme` and `prev_grapheme`, moves by user-perceived characters.
- The segmentation costs a program that lays text out std.unicode's tables (measured 2026-12-02 on `examples/text_field.my`: its binary 353 → 407 KB, `myla check` about 10 ms more) and a layout that wraps the time of `line_breaks` (5,400 bytes of English wrapped into 60 lines natively 0.49 → 0.67 ms; without wrapping 0.47 → 0.52 ms, since the breaks matter only to wrapping and ASCII text has its clusters without the tables).

**Font sets, styles and the system's fonts**

- One font rarely covers a whole text: a symbol, another script or an emoji is another font's ([[MYLA-978]]). A `FontSet` holds faces tried in turn: `set.layout` takes each character's glyph from the first face that has one (`set.face_for(c)` says which; a character none has is the first face's `.notdef`), and each `Placed` glyph names its `face`, an index of `faces`. Each glyph is advanced by its own face's metrics at the size, kerning applies between two glyphs of one face, and the line metrics (ascent, descent, line gap) are the first face's. `font_set([f]).layout(…)` is `layout(f, …)`. `glyph_cache_for(set)` makes a cache that renders each glyph from its face.
- `scan(dirs)` lists the faces of the `.ttf` and `.ttc` files in directories and their subdirectories (8 deep), reading only each file's table directory and its `name`, `OS/2` and `head` tables: their family (the typographic family, name 16, else name 1), style, weight and slope, with the file's path and the face's index in a collection. `system_dirs()` are the places a system keeps fonts: on Linux `/usr/share/fonts`, `/usr/local/share/fonts`, `~/.fonts` and `~/.local/share/fonts` (or `$XDG_DATA_HOME/fonts`); on Windows `%WINDIR%\Fonts` and the user's `%LOCALAPPDATA%\Microsoft\Windows\Fonts`; none on wasm32. `find_in(faces, family, weight, italic)` is the face of a family (its name in either case) nearest a weight and slope; an empty family stands for the system's sans serif, the first of `default_families()` found (DejaVu Sans, Liberation Sans, Noto Sans, Cantarell, Ubuntu, FreeSans, Arial on Linux; Segoe UI, Arial, Tahoma, Verdana on Windows). `find(family, weight, italic)` scans `system_dirs()` each time it is called (36 ms for 64 faces on a Linux machine, 2026-12-02), so a program that looks for several faces scans once and keeps the result.

**Text under a canvas's transform**

- Masks are placed in pixels, so `masks` ignores a canvas's transform: shapes drawn at scale 2 and text through `masks` don't line up. `cache.masks_on(c, l, x, y)` gives a layout's masks for the canvas `c`, with the layout's top left corner at `(x, y)` in `c`'s user space ([[MYLA-979]]). When `c`'s transform is a translation and a uniform scale `k` (a display's scale, a zoom), the masks are the cache's at `px × k`, placed at the transformed pens: the same as laying the text out at `px × k`, since advances are linear in the size, and as cheap as `masks` once cached (0.1 µs a glyph). Under any other transform (a rotation, a skew, unequal scales, a flip) each glyph's outline is transformed and filled within `c`'s clip: exact, but rasterised every time and not cached, about 12 µs a glyph at 16 px natively (2026-12-02), so animated or rotated text costs a rasteriser's pass a glyph a frame.

### Accuracy and speed

- **References** (`tests/burn/test_font.py`, against MYLA-971's corpus). Parsing is compared with a TrueType reader in Python: both faces' names and metrics, every glyph's advance, left side bearing and outline box (the box of its `glyf` header, composites included), every character of the `cmap` and every kerning pair. The 48 unhinted FreeType renderings of `A`, `g`, `@` and the composite `é` at 12, 24 and 48 px, at offsets of 0, ¼, ½ and ¾ pixel, have the same bitmap box and differ by at most 5 levels a pixel, 0.37 on average for the worst glyph (2026-11-25); the advances are FreeType's to 1/65536 pixel. Two strings with each glyph at its exact pen fraction differ by at most 5 levels; drawn through the cache, at quarter pixels, by at most 33 and 2.2 on average. Every glyph's mask at 48 px covers its curves' exact area within its perimeter times 1/16 px. Layouts of fixed and 200 random texts match a layout in Python by the rules above to 0.001 px.
- **Fuzzing**: every truncation of the `.ttf` and the `.ttc` up to 512 bytes and every 17th after, and 10,000 seeded mutations, each parsed in every face with every glyph outlined and rendered and a text laid out, natively plain and `--checked`: each an `Ok` or an `Err`, never a failure.
- **Speed**, natively (2026-11-25, a shared 4-core x86-64 machine): `parse` of the test font about 3 µs; the 804 characters of `benchmarks/images_pillow.py`'s paragraph at 16 px wrapped at 780 px, laid out in about 0.1 ms; laid out, rasterised with a new cache (153 masks) and drawn on an 800 by 400 canvas in about 5.5 ms, of which 2.9 ms make the canvas (`draw.blank`); with the cache kept, 3.8 ms. Pillow does the same work in 25 ms (`benchmarks/images_std.my`).

### Not yet

- `GPOS` pair kerning (the test font's `kern` table has the same pairs), `CFF` outlines (`.otf` fonts are `Unsupported`), WOFF 1.
- Of `GSUB`, the substitutions that change the number of glyphs (multiple and ligature substitutions, types 2 and 4: a font whose `liga` joins `f` and `i` into one glyph), alternates (3), unchained contexts (5) and reverse chaining (8) are skipped, and lookup flags aren't honoured (a lookup that would skip marks matches them); a language system other than the default one isn't chosen ([[MYLA-1414]]).
- Complex shaping (Arabic, Indic), bidirectional text, hinting, colour and bitmap glyphs, subpixel (LCD) antialiasing, vertical metrics and WOFF 2 are out of scope.
- A font set's line metrics are its first face's: a fallback face with taller glyphs may reach past a line's ascent.
- No hyphenation, and of UAX #14's required breaks only `\n` ends a line (a `\r`, U+2028 or U+2029 is a break opportunity, not a line's end). A fallback face is chosen a character at a time, so a combining mark may come from another face than its letter.

## Image

From [[Language/Standard-library/Image]].

**std.image**

- The image type the codecs, std.image.imgproc, std.draw and std.font share ([[MYLA-959]], D313, the plan [[Project/Standard-library-roadmap/Images-vision-and-fonts]]): `Image<S>` of `uint8`, `uint16` or `float32` samples in one of four layouts, colours and rectangles, the one error type of every codec, layout and sample conversions, the exact geometry, quantizing to a palette, and a preview in the terminal. It reads and writes no file format: the codecs do.

**Making and reading images**

- `new<S: Sample>(width, height, layout, fill: S) -> Image<S>`: Every sample `fill`. A negative size or more than 2^31 − 1 samples is a failure, as for `grid.new` (D184); `convert`, `ix.to_image()` and `to_bgra` count their results the same way, and `merge` returns `TooLarge` ([[MYLA-1102]])

**Geometry and alpha**

- `to_bgra(img: Image8, r: Rect, opaque: bool = false) -> [uint8]`: The pixels inside `r` (clipped to the image; none if it misses it) as BGRA bytes, row by row: the little-endian `0xAARRGGBB` words of X11's and Windows' 32-bit pixmaps and DIBs. The colour premultiplied by alpha, rounded as `premultiplied` rounds it, or with `opaque` as it is and the alpha 255 (BGRX). Any layout; one without alpha is opaque. A free function of `Image8` ([[MYLA-982]]). Opaque RGBA goes through std.pixels, two pixels at a time (3840 × 2160 in 18 to 20 ms, half of it the new list's memory; 31 to 33 ms before, [[MYLA-2032]]), premultiplied a pixel at a time

**Errors**

- `ImageError` is the error of every codec, std.image.imageio and std.image.imgproc (D168): `Truncated`, `BadSignature`, `Unsupported(str)`, `Corrupt(str)`, `Checksum`, `TooLarge(int64)` (the pixels asked for), `Mismatch(str)` and `Io(IoError)`, with `e.message()` and `f"{e}"`.

### Speed

The operations work on `data` with index arithmetic, a loop for each case and no allocation for a pixel, so natively they run about as fast as the loop a program writes by hand. Natively (`myla build`, bounds checks on, a shared x86-64 machine whose runs vary by 10 to 15 %, 2026-11-24, `6f95a1a`), the fastest of five to ten runs, over several runs, on a 4096×4096 RGBA image:

| Work | std.image | The loop by hand |
| --- | --- | --- |
| `convert(Layout.Gray)` | 76 to 90 ms | 74 to 86 ms |
| `flip_h()` | 200 to 228 ms | 197 to 226 ms |
| `premultiplied()` | 222 to 232 ms | 226 to 228 ms |
| `to_f32()` | 1.44 to 1.50 s | 1.36 s |

**Moves in blocks** ([[MYLA-2071]], 2026-12-24; the table is older). `crop`, `paste` and `flip_v` copy rows with std.pixels' `copy_runs`; `flip_h` and the turns move a pixel of 3, 4, 8 or 16 bytes without a check for each sample (`move_pixels`). A generic function doesn't know its sample's size: the primitive `__plain_size` gives it (D790, [[MYLA-2270]]; until 2026-12-26 `sample_size` read it off a new list's capacity, D701). It says 0, and the plain loop runs, in the interpreter and for a sample type that holds a heap reference; a `float64` sample copies in blocks too now. A picture whose list is shorter than its size says goes to the plain loop too, which fails at the first bad index as before. `moves_are_a_pixel_at_a_time` holds both ways to the same pixels, for every layout and sample type. The times are in [[Development/Benchmarks#a-windows-frame-2026-12-24]].

Lists of `float32` are the slow part natively: making one this size alone took 0.48 s. `quantize` of a 1024×1024 image of about a million colours to 256 took 0.53 to 0.59 s with dithering and 0.69 to 0.70 s without (the nearest colour of each distinct colour), most of it the nearest-colour search; an image of 256 colours or fewer takes a sort, 0.09 s. The interpreter is much slower ([[Project/Standard-library-roadmap/Images-vision-and-fonts#What was measured]]), so `#test` cases use images of a few pixels.

## Imageio

From [[Language/Standard-library/Imageio]].

**std.image.imageio**

- Images read and written in every format the standard library knows ([[MYLA-966]], the plan [[Project/Standard-library-roadmap/Images-vision-and-fonts#std.imageio (MYLA-966)]]): PNG, JPEG, GIF, TIFF, BMP, the Netpbm formats (PBM, PGM, PPM, PAM) and QOI, through [[Language/Standard-library/Png]], [[Language/Standard-library/Jpeg]], [[Language/Standard-library/Gif]], [[Language/Standard-library/Tiff]], [[Language/Standard-library/Bmp]], [[Language/Standard-library/Pnm]] and [[Language/Standard-library/Qoi]]. It is the module most programs import: `load` a file whatever its format, `save` one in the format its name asks for. A file is read by its contents, never by its name; it is written by its name. Images and errors are [[Language/Standard-library/Image]]'s (`Image8`, `Image16`, `ImageInfo`, `ImageError`).

**Writing**

- JPEG: baseline 4:2:0 at `quality`, std.image.jpeg's `encode` ([[MYLA-963]], the bytes libjpeg writes); a side of 0 or past 65535 is a failure of `encode` and `Unsupported` from `save`

**Cost**

- std.image.imageio imports all seven codecs, so it costs a program more to check and to build than one codec does. A program that loads an image and prints its size through `imageio.load`, against the same through `png.decode` alone, one that imports the seven codecs itself (and calls each one's `info`), and `print("hi")`, on a shared 4-core x86-64 machine (2026-11-25, the best of seven runs of `build/myla` with the library it embeds):

### Tests

The module's `#test` cases (on `sniff`, `format_of`, `info`, `decode`, `decode16`, `encode`, `encode16`, the extension rules) and test functions (every lossless format and layout in memory and through a temporary directory, 16 bits, GIF's colours, a file named for another format, the Netpbm kinds by extension, a JPEG turned by `load`, the errors, JPEG saved once std.image.jpeg encodes) pass interpreted and natively. `tests/burn/test_imageio.py` runs the image corpus (`tests/burn/data/images/`, MYLA-971) through `decode` against the manifest's pixels natively, `--checked` and the smallest file of each format interpreted, and fuzzes it plain and `--checked`; checks that `decode` and `info` are each codec's on every file, that `sniff` names every readable file's format, that a file under a wrong extension or none loads by its contents, that `load` turns the corpus's EXIF-oriented JPEGs to Pillow's `exif_transpose` pixels (vendored hashes), that every readable file saved and loaded in each format comes back with the same pixels (16-bit files through `save16` and `load16` too), and, with Pillow installed, that Pillow reads what `save` wrote as the same pixels.

## Imgproc

From [[Language/Standard-library/Imgproc]].

**std.image.imgproc**

The module is a folder ([[MYLA-2004]]): [[lib/std/image/imgproc/imgproc.my]] only passes on what is public; the parts are internal: `pixels` (the public types, samples and borders, the filters' inner loops), `color` (with thresholds and histograms), `geometry` (resizing, warps, pyramids), `filters` (with the bilateral filter, the watershed and CLAHE), `median`, `rows` (float filters a row at a time), `morphology`, `edges` (corners and templates too), `regions` (components, contours, shapes), `quality`, `hough`, `features` (and the maps estimated from them), `motion` and `cases` (tests of sizes at the limits, which no program loads). The small functions that loops of several parts call (`clampi`, `ifloor`, `f32r`) are in `pixels` alone: the compiler copies them into the loops ([[MYLA-2392]]).

**How the filters are computed** ([[MYLA-2249]], [[MYLA-2330]])

- **Every sum keeps its order.** `add_row` and `add_four_rows` add a row times a weight to a row of sums, with vectors where there are some and a plain loop for the rest: each sum gets its products in the order of the weights, so the bits are the same everywhere.
- **Rows, not pictures.** `Lines` ([[lib/std/image/imgproc/rows.my]]) keeps as many rows as a filter is tall. The rows a filter reads at once follow each other, so row `y` is in place `y % tall`; only `Border.Wrap` and a kernel taller than the picture keep every row. `Passes` is a filter in two passes on it. `sep_f` does the same with whole lists, for `adaptive_threshold` and `pyr_up`.
- **Samples to `float64` and back** ([[MYLA-2390]]). `take_bytes_as_floats` and `put_floats_as_bytes`, and their siblings for `uint16` and `float32` ([[lib/std/pixels.my]]), convert with std.simd: a half added, the fraction cut off, held to the type's range, which is what the plain loop gives for every number, a NaN included.
- **`warp_core`** (`rotate`, the warps) still turns the whole picture into `float64` first. Converting each sample where the four pixels are read took twice as long: a generic `Sample`'s methods are calls.
- **`box_blur`** keeps the sums down the columns in int32, where the squares' sums fit (8 bits up to a radius of 1450, 16 bits up to 90), and divides by multiplying with a `float32` a little below 1 / d: the quotient is right or one too small, which what is left tells.
- **`median`** of radius 1 and 2 sorts the columns of the square once for the row, then takes the median from the sorted ranks with a network of `min` and `max`. The network was found by a search; one case runs it on every five sorted columns of zeros and ones, which proves it for all numbers. Larger radii count the values (Huang's way), as the interpreter always does.

- Image processing over std.image's `Image<S>` ([[Project/Standard-library-roadmap/Images-vision-and-fonts#std.imgproc (MYLA-967, MYLA-970)]]). Tier A ([[MYLA-967]]): colour and point operations, resizing and warps, filters and derivatives, morphology, Canny's edges, corners, template matching, connected components, the distance transform and quality measures. Tier B ([[MYLA-970]]): contours and shapes, Hough transforms, FAST and ORB features and their matching, robust homographies and affine maps (RANSAC), optical flow, and the bilateral filter, fast rectangle morphology, the watershed and CLAHE. The module imports std.image, std.linalg.vector32, std.linalg.matrix32, std.collections.unionfind, std.random, std.float, std.list, std.option and std.math.

**Conventions**

- **Failures.** A size or layout that doesn't fit (`abs_diff` of two sizes, a template larger than the image, `ssim` of an image under 11 by 11) is `Err(ImageError.Mismatch(…))`. A bad argument that is a programming error (a kernel of the wrong length, a negative radius to `pad`, a singular matrix to a warp, an even block to `adaptive_threshold`) is a failure, as an index out of range is. So is a result of more than 2147483647 samples, which no list holds: `resize`, `thumbnail`, `warp_affine`, `warp_perspective`, `rotate`, `pad`, `pyr_up` and `median`'s padded plane count their sizes in `int64` and name them (`resize: 65536 by 65536 pixels of 1 channels are more than 2147483647 samples`), as `image.new` does ([[MYLA-1102]]), where they used to overflow an `int` interpreted and index or allocate wrongly natively; and so are a structuring element or a kernel past that many weights, and a resize whose filter weights (its output side times the taps a pixel) are past it. The radii of the blurs count in `int64` too ([[MYLA-1060]]): `gaussian_blur` refuses a kernel of more weights than a list holds (σ past about 3.6·10⁸: `gaussian_blur: a sigma of 1000000000 needs 6000000001 weights, more than 2147483647`) and `bilateral` a disc or a padded image past it; `box_blur` and `adaptive_threshold` take any radius or block.

**Regions and quality**

- `flood_fill(img: Image8, x: int, y: int, value: Color, tolerance: int = 0, connectivity: int = 4) -> Image8`: The pixels joined to the seed whose every channel is within `tolerance` of the seed's, set to `value`

**Lines and circles**

- `hough_segments(img: Image8, rho: float32, theta: float32, threshold: int, min_length: int, max_gap: int, seed: uint64 = 1u64) -> [Segment]`: The progressive probabilistic transform (OpenCV's `HoughLinesP`): pixels in a random order (std.random seeded by `seed`) vote until a line has `threshold`; its segment is walked both ways across gaps of up to `max_gap`, kept if it spans `min_length` in x or y, and its pixels removed. `Segment { x0, y0, x1, y1: int }`

**Estimation and motion**

- `find_homography(src: [Vec2], dst: [Vec2], threshold: float32 = 3.0f32, seed: uint64 = 1u64, max_iters: int = 2000) -> Option<(Mat3, [bool])>`: The homography taking `src` to `dst` despite outliers: RANSAC over samples of four (std.random seeded by `seed`, so the result is reproducible; at most `max_iters` samples, fewer once a 0.995 confidence is reached; collinear samples skipped), the one that takes the most points within `threshold` pixels of their match, refitted to those by the normalised direct linear transform (Hartley; the smallest eigenvector of AᵀA by Jacobi's rotations) until they stay the same. The matrix (bottom right 1, source to destination as `warp_perspective` takes it) and the inliers; None for fewer than four pairs, lists of different lengths or only degenerate samples
- `find_affine(src, dst, threshold = 3.0f32, seed = 1u64, max_iters = 2000) -> Option<(Mat3, [bool])>`: The same for an affine map: samples of three, a least-squares refit

### How it is tested and how fast it is

`tests/burn/test_imgproc.py` runs 110 cases natively against references independent of the module, vendored once by `python3 -m tests.burn.test_imgproc --vendor` (Pillow and numpy, which the test itself doesn't need): Pillow's `convert`, `ImageOps.invert`, `histogram`, `ImageChops.difference`, `resize` with each filter (gray and RGB, shrinking and enlarging), `BOX`, `MedianFilter`, `MinFilter` and `MaxFilter`, which std.image.imgproc matches exactly; `colorsys`; `numpy.pad` (each border, exactly) and `numpy.linalg.solve`; and textbook numpy for the rest. All but four cases match exactly: `resize` with `Area` at a fraction and `gaussian_blur` of an `Image8` (gray and RGB) are within 1 (fixed point), and the float `resize` within 10⁻⁷.

Natively at 1024 by 1024 gray (x86-64, `myla build`, 2026-11-25; the best of five), beside Pillow 13 on the same machine:

| Work | std.image.imgproc | Pillow |
| --- | --- | --- |
| `gray` of RGB | 3.7 ms | 0.64 ms |
| `resize` to 640×480: `Nearest`, `Bilinear`, `Bicubic`, `Area`, `Lanczos3` | 0.8, 12.6, 15.3, 10.1, 22.1 ms | 0.08, 2.3, 3.7, 1.5 (`BOX`), 5.4 ms |
| `resize` of RGB, `Bilinear` | 35.8 ms | 5.5 ms |
| `gaussian_blur` σ 2 | 47 ms | 9.0 ms (`GaussianBlur(2)`, box approximations) |
| `box_blur` r 2 | 27 ms | 4.0 ms |
| `median` r 2 | 102 ms | 330 ms (`MedianFilter(5)`) |
| `erode` 5 by 5 | 33 ms | 228 ms (`MinFilter(5)`) |
| `sobel` | 33 ms | |
| `canny` | 37 ms | |
| `components` of a threshold | 20 ms | |
| `distance_transform` | 87 ms | |
| `warp_affine` (a turn) | 59 ms | 10 ms (`rotate(17, BILINEAR)`) |

C with SIMD and no bounds checks is 4 to 10 times faster per pixel at the regular kernels; Huang's median and the run-based morphology are faster than Pillow's rank filters.

Tier B's `tests/burn/test_imgproc_b.py` runs 39 cases natively against references vendored once by `python -m tests.burn.test_imgproc_b --vendor` with OpenCV 5.1 (`opencv-python-headless` and numpy, which the test doesn't need), or against ground truth where std.image.imgproc's method is its own. OpenCV's results are matched exactly by `find_contours` (each mode, the nesting, every point in order), `bounding_rect`, `convex_hull` (up to the start), `hough_lines` (lines, angles and votes), `fast` (keypoints and scores), `erode` and `dilate` with large rectangles, `watershed` and `clahe`; within 10⁻¹² to 10⁻⁶ relative by `contour_area`, `arc_length`, both `moments`, `hu_moments` and `polygon_distance`; `min_area_rect`'s area within 10⁻³, its box OpenCV's or another of the same area holding every point; `bilateral` within 1. Ground truth: `approx_poly` finds the corners of four polygons within 1.5 pixels; `hough_segments` gives only segments within 3 pixels of five drawn lines and covers 80% of each; `hough_circles` finds three discs at subpixel centres within 1 pixel, their radii within 1; `orb` as above; `find_homography` and `find_affine` of 1000 pairs, half of them outliers, find exactly the inliers and a map within 0.01 pixel of the true one (0.25 with noise of ±0.5); `optical_flow` follows a smooth scene's subpixel move (2.3, -1.6) within 0.05 pixel at 54 points (0.1 with a 9 by 9 window).

Natively at 1024 by 1024 gray (x86-64, `myla build`, 2026-11-25, the best of five, with five other jobs on the machine's four cores), beside OpenCV 5.1 on one thread:

| Work | std.image.imgproc | OpenCV |
| --- | --- | --- |
| `find_contours` of a threshold (8,900 borders) | 8.0 ms | 12 ms |
| `hough_lines` of Canny's edges (1°, 36 lines) | 48 ms | 8.6 ms |
| `fast` (threshold 20, 800 corners) | 11 ms | 0.33 ms |
| `orb`, 500 features | 124 ms | 9.0 ms |
| `find_homography`, 1000 pairs, 50% outliers | 3.8 ms | 1.7 ms |
| `optical_flow`, 200 points, window 21, 3 levels | 42 ms | 4.8 ms |
| `bilateral`, d 9 | 134 ms | 25 ms |
| `erode` 15 by 15 | 33 ms | 0.44 ms |
| `clahe` | 44 ms | 4.4 ms |
| `watershed`, 64 seeds | 97 ms | 58 ms |

## Png

From [[Language/Standard-library/Png]].

**std.image.png**

- PNG images read and written ([[MYLA-961]], D313, the plan [[Project/Standard-library-roadmap/Images-vision-and-fonts]]): every colour type and bit depth, transparency, interlacing and the five filters on the way in, with every chunk's CRC checked; adaptive filtering, zlib at any level and the smallest lossless colour type on the way out. Its images are std.image's ([[Language/Standard-library/Image]]); the compression is std.compress's ([[Language/Standard-library/Compress]]).

### Encoding

```myla fragment
pub enum Filter { NoFilter, Sub, Up, Average, Paeth, Adaptive }
```

`Adaptive` filters each row by the filter whose output has the smallest sum of absolute values, each byte read as a signed one: libpng's heuristic. The others filter every row the same way. The rows go through std.compress's `zlib_compress(level)`, in IDAT chunks of up to 64 KiB.

The colour type is the smallest that loses nothing: gray if every pixel's red, green and blue are equal, no alpha if every alpha is full. So a `decode` of an `encode` gives the same samples, in that smaller layout when it applied; `img.convert(layout)` brings it back. `encode16` keeps 16 bits even when they would fit 8.

### Speed

Natively, on the shared 4-core x86-64 machine of 2026-11-25, the 12-megapixel picture of `benchmarks/images_std.my` (a photo-like RGB image):

| Work | std.image.png | Pillow 13 (libpng, zlib-ng) |
| --- | --- | --- |
| Decode | 400 ms (inflate 255 ms, chunks and CRC 60 ms, unfiltering about 85 ms) | 196 ms |
| Encode, level 6, adaptive | 5.2 s (deflate 4.7 s, choosing and applying filters 0.48 s) | 3.1 s |
| File size | 13.66 MB | 14.7 MB |

Most of the time is std.compress's: the PNG side is the unfiltering (in place in the inflated data, an 8-bit image's samples are that list itself) and the filter choice, whose Paeth predictor is computed without branches.

### Not yet

APNG (`acTL`, `fcTL`, `fdAT`: the first frame is what `decode` gives), writing metadata chunks, lower bit depths for gray (a gray image whose levels fit 4 bits is written at 8), and colour management (`gAMA` and `iCCP` are kept, not applied).

## Jpeg

From [[Language/Standard-library/Jpeg]].

**std.image.jpeg**

- JPEG decoding ([[MYLA-962]], D313, the plan [[Project/Standard-library-roadmap/Images-vision-and-fonts]]): baseline, extended sequential and progressive JPEG, Huffman coded, 8 bits a sample, gray, YCbCr, RGB and Adobe's CMYK and YCCK, every sampling factor libjpeg reads, restart intervals, and the metadata beside the pixels (JFIF's density, EXIF and its orientation, the ICC profile). It decodes to the same pixels as libjpeg with its defaults, bit for bit, so to what Pillow gives, on every target. And baseline encoding ([[MYLA-963]], [below](#encoding)): a JFIF file at a quality of 1 to 100 with the chroma at 4:4:4, 4:2:2 or 4:2:0, byte for byte the file libjpeg (Pillow) writes with the same settings. Images are std.image's ([[Language/Standard-library/Image]]).

### Exactness

The decoder is libjpeg's, step by step, so a JPEG decodes to the same pixels everywhere and to what Pillow (libjpeg-turbo) gives (D313, decision 7):

- the **IDCT** is jidctint.c's "islow": integers with 13 bits of fraction, two passes with 2 more bits between them, and the output through its range limit (which wraps at 1024, so a wild value gives what libjpeg gives); here in `int64`, so no input overflows;
- **upsampling** is jdsample.c's "fancy" one: the triangle filter across for 2x1 (`h2v1`), down for 1x2 (`h1v2`) and both for 2x2 (`h2v2`), each output sample 3/4 of the nearer input sample and 1/4 of the further, with libjpeg's rounding (alternately 1 and 2, or 8 and 7 in sixteenths) and the edges repeated; a component 2 samples wide or less is repeated instead, as libjpeg does, and so are the other ratios (4:1:1's 4x1);
- **colour** is jdcolor.c's fixed point: YCbCr to RGB by its four tables at 16 bits of fraction, the result clamped. A JFIF file is YCbCr; without JFIF, Adobe's transform says (0 RGB, 1 YCbCr), and without either, components named `R`, `G`, `B` are RGB.

The corpus of [[MYLA-971]] (`tests/burn/data/images/jpeg/`) holds every sampling factor, progressive files with spectral selection, successive approximation and restart markers, optimised tables, Adobe CMYK and EXIF orientations: each decodes to Pillow's pixels exactly, natively and `--checked`, under qemu-aarch64 and on wasm32 under Node; so do 12-megapixel baseline (4:2:0, 4:4:4) and progressive photos ([below](#speed)). Not covered by the corpus: YCCK, and a progressive file whose scans leave a coefficient not fully known, where libjpeg smooths the blocks (`do_block_smoothing`) and this decoder doesn't.

### CMYK and YCCK

Four components are CMYK (Adobe's transform 0, or no APP14) or YCCK (transform 2, or any other, as libjpeg assumes), stored inverted as Adobe writes them; YCCK becomes CMYK by libjpeg's conversion, and CMYK becomes RGB as Pillow's CMYK image converts: each of R, G and B is `round(C' * K' / 255)` of the stored (inverted) samples, which is `(255 - C) * (255 - K) / 255` of the uninverted ones.

### How it works

The module is a folder ([[MYLA-2004]]): [[lib/std/image/jpeg/jpeg.my]] has everything public; the parts are internal: `tables` (what both directions share, and the inverse DCT), `decoder`, `encoder`, and `cases` (the tests against libjpeg, which no program loads). The conversion from YCbCr and CMYK is in `decoder`, beside the loop that calls it for each pixel: a function is inlined only into its own file (a small method also into others), and in `tables` it made a CMYK or YCCK picture 10 to 13 % slower to decode.

`Decoder.run` walks the markers from SOI and decodes each scan as it meets it. The frame header allocates every component's plane, padded to whole MCUs (and, for a progressive file, its coefficients). A sequential scan turns each block into samples at once: Huffman decoding with a table of 9 bits ahead (a code of up to 9 bits in one look, longer ones by length, as F.2.2.3), the coefficients dequantised as they are read, then `Idct.block` into the plane (a block whose AC coefficients are all zero is one value, as the full computation gives). A progressive scan adds its bits to the coefficients, which become samples after the last scan. `finish` then upsamples each component a row at a time and converts the colours.

The scans' bit buffer is std.bytes's `jpeg_reader` ([[Language/Standard-library/Bytes#bits-in-jpeg-files]]), which undoes the 0xFF 0x00 stuffing and stops at markers; the hot loops keep its `acc` and `n` in local variables and give them back only to call `refill()` ([[Language/Standard-library/Bytes#single-bits]]). Loading the bytes by hand in the loop instead measured no faster.

The tables both directions share are in [[lib/std/image/jpeg/tables.my]]: the zigzag order (`natural_order`), Annex K's quantisation tables and Huffman tables (`luma_quant`, `chroma_quant`, `std_huffman`), IJG's quality scaling (`quality_scale`, `scaled_quant`), and the colour conversion's fixed point (`SCALEBITS`, `ONE_HALF`).

### Speed

Natively (`myla build`, bounds checks on), the fastest of 5 runs, over several runs on the shared 4-core x86-64 machine (other work running, so runs vary by 10 to 15 %), 2026-11-25, beside Pillow 13 (libjpeg-turbo 3.2 with SIMD) on the same files: `benchmarks/images_pillow.py`'s 4000x3000 photo saved by Pillow at quality 85 (`benchmarks/images_std.my` times a JPEG file given as an argument):

| File | std.image.jpeg | Pillow | Ratio |
| --- | --- | --- | --- |
| baseline 4:2:0, 3.3 MB | 400 to 430 ms | 74 ms | 5.5 |
| baseline 4:4:4, 3.5 MB | 465 to 500 ms | 77 ms | 6.2 |
| progressive 4:2:0, 2.9 MB | 650 to 780 ms | 177 ms | 3.9 |

Where the time of the baseline 4:2:0 decode goes (phases timed with std.time): the scan about 225 ms (allocating the planes 45, Huffman decoding about 100, the IDCT about 80), then `finish` about 210 ms (allocating the output 85, upsampling 60, colour conversion 65). A third of the whole is `list.filled`, which pushes an element at a time ([[MYLA-949]]): 18 MB of planes and 36 MB of output here, and the 18 million coefficients of a progressive file (60 ms more). The progressive decode's scans take about 330 ms (their Huffman decoding about 225) and its IDCT 145.

### Tests

The cases in `lib/std/image/jpeg/` (each file its own, and `cases.my`) pass interpreted, natively, under qemu-aarch64 and on wasm32 under Node: `#test` cases on the tables, the colour conversion, the range limit, the IDCT, EXIF's orientation in both byte orders, and `apply_orientation` for all 8 values; test functions that decode small files by Pillow (gray, 4:2:0, 4:2:2 with partial MCUs, progressive, restart markers, Adobe CMYK, an image too narrow for the triangle filter) to Pillow's pixels, and broken ones as Pillow does (cut in a scan, a restart interval cut short or lost, sequential and progressive, a component without a scan), read the metadata, refuse the unsupported kinds by name, and decode cuts and changed bytes to an `Err` or an image. `tests/burn/test_images.py`'s `JpegDecoder` runs `tests/burn/drivers/jpeg.my` over the corpus (exact, natively and `--checked`, the smallest files interpreted) and its fuzz cases (every truncation of the smallest files up to 512 bytes and 10,000 seeded mutations, natively plain and `--checked`): `Ok` or `Err`, never a runtime error.

### Encoding

```myla fragment
import std.image.jpeg as jpeg
from std.image.jpeg import Subsampling
import std.image as image
from std.image import Layout
import std.image.imgproc as imgproc

fun main() {
    // a 24x16 picture: red rising to the right, blue downwards
    var img = image.new(24, 16, Layout.Rgb, 80u8)
    for y in 0..16 {
        for x in 0..24 {
            img[(x, y, 0)] = (x * 10) as uint8
            img[(x, y, 2)] = (y * 15) as uint8
        }
    }
    for s in [Subsampling.S444, Subsampling.S420] {
        let b = jpeg.encode(img, 90, s)
        let back = jpeg.decode(b).unwrap_or(img)
        let p = imgproc.psnr(img, back).unwrap_or(0.0)
        let name = if s == Subsampling.S444 { "4:4:4" } else { "4:2:0" }
        print(f"quality 90, {name}: {b.len()} bytes, PSNR {p:.1} dB")
    }
    // gray (and gray + alpha) is one component; quality 85, 4:2:0 by default
    let g = jpeg.encode(img.convert(Layout.Gray))
    match jpeg.info(g) {
        Ok(i) => print(f"{g.len()} bytes: {i.width}x{i.height} {i.layout}")
        Err(e) => print(f"error: {e}")
    }
    // what JPEG can't hold gives no bytes
    print(jpeg.encode(image.new(70000, 1, Layout.Gray, 0u8)).len())
}
// output:
// quality 90, 4:4:4: 731 bytes, PSNR 46.3 dB
// quality 90, 4:2:0: 696 bytes, PSNR 40.4 dB
// 364 bytes: 24x16 gray
// 0
```

```myla fragment
#derive(Eq)
pub enum Subsampling {
    S444    // Cb and Cr at every pixel
    S422    // at every other column (the MCU 16x8)
    S420    // at every other column of every other row (16x16)
}
```

`encode` writes what libjpeg writes with its defaults and Pillow's settings (`Image.save(f, "JPEG", quality=q, subsampling=s)`, `optimize` off, not progressive): SOI; a JFIF APP0 of version 1.01 with no unit and a 1:1 density; a DQT for each quantisation table, Annex K's luminance table (and for colour the chrominance one) scaled by IJG's formula for `quality` (`scaled_quant`, each value 1 to 255); SOF0 with the components 1, 2 and 3 (Y sampled 1x1, 2x1 or 2x2, Cb and Cr 1x1); a DHT for each of Annex K's standard Huffman tables it uses; one interleaved scan (one component for gray), no restart markers; EOI. The file is Pillow's byte for byte ([tested](#tests-of-the-encoder)); only a `dpi` given to Pillow changes its JFIF density. Pillow's default quality is 75, `encode`'s 85; Pillow writes a gray image's sampling factors as its `subsampling` says, which changes no other byte, and `encode` always writes 1x1.

Step by step, each as libjpeg-turbo does it:

- **colour** (jccolor.c): RGB to YCbCr in fixed point with 16 bits of fraction, `Y = (19595 R + 38470 G + 7471 B + 32768) >> 16`, Cb and Cr rounded with a half less 1/65536 (`(32768 B - 11059 R - 21709 G + (128 << 16) + 32767) >> 16`), so 255 can't round up to 256. Gray is taken as it is; alpha is dropped (Pillow refuses to write it).
- **edges** (jcprepct.c, jcsample.c): the image's last column is repeated out to whole blocks, and its last row to a whole row group (2 rows at 4:2:0); below that the last row of each component, *after* downsampling, is repeated to the bottom of the MCU row. A partial MCU's blocks wholly outside the image are dummies (jccoefct.c): AC zero and the DC of the block before.
- **downsampling** (jcsample.c, smoothing off as Pillow leaves it): each Cb or Cr sample the mean of its 2 (4:2:2, `h2v1`) or 4 (4:2:0, `h2v2`) pixels, rounded with a bias that alternates along the row, 0 and 1 halves or 1 and 2 quarters, so the roundings even out.
- **DCT** (jfdctint.c): the "islow" forward DCT, 13 bits of fraction, rows then columns with 2 bits more between them, the result 8 times the true DCT's; in `int` (it can't overflow for 8-bit samples).
- **quantisation** (jcdctmgr.c): libjpeg-turbo divides by 8q with a reciprocal, `((|x| + c) * f) >> r` with its `compute_reciprocal`'s `f`, `c` and `r` (`reciprocal`), the sign put back after. For 8-bit samples that is exactly `(|x| + 4q) / 8q` (a half rounded away from zero; checked for every q from 1 to 255 and every |x| up to 8200), here by the same multiplication, which is faster than the division. A coefficient of a magnitude below 4q is 0 without it.
- **Huffman coding** (jchuff.c): the DC's difference from the component's previous one, the AC coefficients as runs of zeros with ZRL and EOB, each 0xFF byte followed by 0x00, the last byte filled with 1 bits.

The encoder works an MCU row at a time: the row's pixels converted into full-resolution strips (16 rows at 4:2:0, 8 otherwise), the chroma downsampled into strips of its own, then each MCU's blocks transformed, quantised and coded at once. The bit buffer is in local variables while a block is coded, and whole bytes go out when it holds 32 bits ([[Language/Standard-library/Bytes#single-bits]] says why not `jpeg_writer`).

### Speed of the encoder

Natively (`myla build`, bounds checks on), the fastest of 5 runs on the shared 4-core x86-64 machine, 2026-11-25, beside Pillow 13 (libjpeg-turbo 3.2 with SIMD) on `benchmarks/images_pillow.py`'s 4000x3000 picture, quality 85 (`benchmarks/images_std.my`):

| Subsampling | std.image.jpeg | Pillow | Ratio | File (both) |
| --- | --- | --- | --- | --- |
| 4:2:0 | 300 to 305 ms | 45 ms | 6.7 | 3,278,764 bytes |
| 4:4:4 | 390 to 430 ms | 59 ms | 7.0 | 3,467,440 bytes |

Where a 4:2:0 encode's time goes (instructions counted with callgrind): the DCT about 40 %, the colour conversion and downsampling a third, quantisation and Huffman coding a quarter. The first version took 507 ms; quantising in the Huffman coder's loop, with the coefficients below a table's threshold taken as zero without the multiplication, made it 329 ms, and converting the colours and downsampling the chroma in one loop 300 ms. What remains is the compiler's: every sample, coefficient and table access is a bounds-checked list access and every value lives on the stack, where libjpeg-turbo's SIMD code does 8 or 16 at once.

### Tests of the encoder

The cases in `lib/std/image/jpeg/encoder.my` and `cases.my` pass interpreted, natively, under qemu-aarch64 and on wasm32 under Node: `#test` cases on the colour conversion, the reciprocals and the quantisation, the Huffman code assignment and the forward DCT; test functions that encode small images (4:4:4, 4:2:2 and 4:2:0, gray, RGBA, gray + alpha, 1x1, partial MCUs with dummy blocks, qualities 1 and 100) to the bytes Pillow writes for them, every quality from -5 to 101 to a file the decoder reads, and refuse what JPEG can't hold. `tests/burn/test_jpeg_encode.py` runs `tests/burn/drivers/jpeg_encode.my` over 1,053 cases: every 8-bit still image of the corpus with its pixels at quality 75 in each subsampling, its photo-like JPEG images at qualities 50, 75, 90 and 95, a colour and a gray image at every quality from 1 to 100, generated images of 15 odd sizes (1x1 to 40x1) in all four layouts, and the 12-megapixel picture at quality 85 in each subsampling and at 50 to 95 in 4:2:0. Every file is Pillow's byte for byte (the size and the first 16 hex digits of the SHA-256 of Pillow's are vendored in `tests/burn/data/jpeg_encode.json`, so CI needs no Pillow; `--vendor` makes them again), and its PSNR and size are those of Pillow's file (the task asked for within 0.5 dB and 10 %). Some run again built `--checked` and in the interpreter; all of it passes for aarch64 under qemu and for wasm32 under Node too (`scripts/test-target.py`). With Pillow installed, Pillow decodes every file to the samples std.image.jpeg decodes, its encoder is asked again, and 300 random images of random sizes, layouts, qualities and subsamplings must come out as Pillow writes them.

## Gif

From [[Language/Standard-library/Gif]].

**std.image.gif**

- GIF images and animations ([[MYLA-964]], D313): GIF87a and GIF89a, global and local palettes, transparency, interlacing, each frame's delay and disposal (the graphic control extension) and the NETSCAPE2.0 loop count, read and written. The pixel data is LZW, from [[Language/Standard-library/Compress#compression-in-pictures]]; the images are [[Language/Standard-library/Image]]'s `Image8`, and the encoder reduces colours with its `quantize`. The plan is [[Project/Standard-library-roadmap/Images-vision-and-fonts#std.gif (MYLA-964)]].

### Encoding

| Function | Result |
| --- | --- |
| `encode(img: Image8, dither: bool = true) -> [uint8]` | One frame, any layout |
| `encode_all(a: Animation, dither: bool = true) -> [uint8]` | Every frame as `composite(a)` shows it, with its delay and `a.loops` |

- **Colours:** a pixel with alpha below 128 is transparent, the others opaque. A frame of at most 256 colours keeps them exactly (255 when it needs the transparent entry); one with more goes through `image.quantize` (median cut), with Floyd–Steinberg dithering if `dither`. Each frame gets its palette: the first frame's is the global one, the others are local where they differ.
- **Frames:** `encode_all` writes the first frame whole and each later one as the rectangle of what changed since the one before, with `Keep`; where pixels become transparent, the frame before is disposed of with `Background` over a rectangle that holds them. So a decoder's frames differ from `a.frames`, but `composite` of what it reads is `composite(a)` with alpha made all or nothing (exactly, for frames of at most 256 colours). Delays are rounded to hundredths of a second; `a.loops` below 0 writes no loop extension. Pillow reads the output to the same frames, delays and loop count (`tests/burn/test_gif.py`).
- **Header:** `GIF87a` for one frame without transparency or a delay, else `GIF89a`. More than 65535 pixels wide or high, or an animation without frames, is a failure.

### Speed

Natively on x86-64, on a machine shared with other work (2026-11-25), against Pillow 13 on the same machine:

| Work | std.image.gif | Pillow |
| --- | --- | --- |
| decode a 1024x1024 frame of 256 colours | 25 ms | 4 ms |
| encode a 1024x1024 photograph-like image (quantised to 256, dithered) | 550 ms | 600 ms (its quantize alone 540 ms) |
| encode a 1024x1024 image of 4 colours | 130 ms | |
| `encode_all` of 100 frames of 256x256, every pixel changing (quantised) | 4.2 s | |
| `encode_all` of 100 frames of 256x256, a moving square (4 colours) | 0.15 s, 13 KB | |
| `decode_all` and `composite` of those 100 frames | 0.13 s and 0.04 s; 3 ms and 7 ms | |

Most of a decode is allocating its buffers: std.list's `filled` pushes one sample at a time ([[MYLA-949]]); the encoder's time is `image.quantize`'s.

## Bmp

From [[Language/Standard-library/Bmp]].

**std.image.bmp**

- Windows bitmaps ([[MYLA-960]], the plan [[Project/Standard-library-roadmap/Images-vision-and-fonts]]): the format of Windows' clipboard and of the images inside icons. It reads what is in use, from 1-bit palettes to 32 bits with an alpha mask, uncompressed or run-length encoded, and writes 24 bits, or 32 when the image has alpha. Images are [[Language/Standard-library/Image]]'s.

### Speed

Natively (`myla build`, a shared 4-core x86-64 machine, 2026-11-25), the best of three runs on a 4096×4096 RGB image (50 MB, 24 bits): `encode` 120 to 124 ms, `decode` 113 to 114 ms, about 420 MB a second; most of the time is making the 50 MB list.

### Tests

The module's 22 cases pass interpreted, natively and on wasm32 under Node: `#test` cases on `info`, `decode`, `encode` and the helpers, and test functions with files built by hand for each depth, palette, both RLEs (runs, stretches, jumps, ends, overruns), 5-6-5 and 5-5-5, alpha masks, a core header, images of no pixels with a side of 2^31 - 1 (read and written at once, not row by row) and the errors, and every layout round-tripping through `encode`. The corpus (`tests/burn/data/images/bmp/`, written by Pillow and by `_images_vendor.py`) decodes to Pillow's pixels (`tests.burn.test_images`' `BmpDecoder`), natively, `--checked` and interpreted, and its truncations and 10,000 seeded mutations are `Ok` or `Err`, never a runtime error; Pillow reads every file `encode` writes from the corpus to the same pixels (`tests.burn.test_simple_images`).

## Tiff

From [[Language/Standard-library/Tiff]].

**std.image.tiff**

- Baseline TIFF files, read and written ([[MYLA-965]], D313, the plan [[Project/Standard-library-roadmap/Images-vision-and-fonts]]): every page of a file, strips and tiles, both planar configurations, the compressions none, PackBits, LZW and Deflate with their predictors, 1 to 16-bit samples and 32-bit floats, bilevel, gray, RGB and palette images with an alpha sample; every tag of a page as stored. The pixels come as a [[Language/Standard-library/Image]] `Image8`, `Image16` or `ImageF`. The compression is [[Language/Standard-library/Compress]]'s.

**What the decoders read**

- Pages: The chain of IFDs, walked with a guard: an IFD met a second time ends it, and so does one that takes the IFDs' bytes past the file's size, which only IFDs that overlap do (`pages` and `info` stop there; a page past it is `Mismatch`). `info` and a page's decoder read only where each IFD before it points, not its tags, so a long hostile chain costs time in proportion to the file ([[MYLA-965]]'s review: 20,000 overlapping IFDs of 20,000 entries each, 320 KB, took `info` 9 s; now 2 ms)

### Speed

Natively on x86-64, the best of three runs on a 4096×4096 RGB picture (50 MB of samples: smooth gradients and a little noise), in memory, on a machine shared with other work (2026-11-25, `d784466`):

| Compression | File | `encode` | `decode` | Pillow 13's save and load (libtiff, no predictor) |
| --- | --- | --- | --- | --- |
| Uncompressed | 50.4 MB | 114 ms, 440 MB/s | 111 ms, 452 MB/s | 61 and 42 ms |
| LZW, predictor | 16.2 MB | 781 ms, 64 MB/s | 511 ms, 98 MB/s | 828 and 268 ms (45.1 MB) |
| Deflate, predictor | 14.3 MB | 3678 ms, 14 MB/s | 578 ms, 87 MB/s | 1367 and 327 ms (27.0 MB) |
| PackBits | 50.7 MB | 463 ms, 109 MB/s | 207 ms, 243 MB/s | 173 and 38 ms |

The compression is std.compress's (its own speed is on [[Language/Standard-library/Compress]]): Deflate's encoder at level 6 dominates its row. An uncompressed file whose strips lie one after the other is taken in one slice of the file; even so, copying a list natively costs about 2 ns a byte, a slice as much as a loop of `push`es ([[MYLA-951]]), which is most of the 111 ms. An 8-bit gray or RGB(A) page is the stored samples as they are; other pages go through a table a channel from each stored value to the sample (a page of fewer pixels than a sample has values converts each sample on its own, which keeps the interpreter fast on small 16-bit images).

### Tests

The module's 73 cases pass interpreted, natively, on aarch64 under qemu and on wasm32 under Node: hand-picked errors (empty and short headers, other signatures, BigTIFF in both byte orders, no IFD, an IFD outside the file or cut short, `max_pixels`, pages that aren't there, the JPEG, CCITT, CMYK and YCbCr codes, wrong sizes and offsets, more tiles than the file can hold), the helpers' vectors (both predictors in both byte orders, the bit unpacking, the type sizes and signed values, `TagValue`'s format, the encoder's exact bytes for a 2×1 image), and test functions over 17 small files made by the corpus's own TIFF writer (`tests/burn/_images_vendor.py`): strips in both byte orders, every compression, tiles with a cropped edge, planar configuration 2, 1-bit WhiteIsZero with `FillOrder` 2, 4-bit gray, a 4-bit palette, 16-bit samples with the predictor in both byte orders, floats with predictor 3 (Deflate big endian, LZW little endian), associated and unassociated alpha, `ExtraSamples` 0, three pages with tags of every field type, an IFD that points at itself, a chain of IFDs that overlap, and images of 0 by 2^31 − 1 and 2^31 − 1 by 0 written at once; each file is read alike by Pillow, but for the big-endian floats with predictor 3, which Pillow 13 misreads (it swaps the bytes libtiff's predictor already made native; libtiff itself, through ImageMagick, reads the samples written, and so does this module). Every layout and compression goes through `encode` and `encode16` and back, and a 300×30 image in several strips.

`tests/burn/test_images.py` runs three drivers over the corpus's TIFF folder (`tests/burn/data/images/tiff/`, 41 files: Pillow's decode of each is the expected pixels): `tiff` (`decode` of page 0; it calls `pages`, `info` and `tags` on each input too), `tiff16_last_page` (`decode16` of the last page `pages` finds: the multi-page file's 16-bit third page) and `tiff_f32` (`decode_f32` of the float files), each natively, `--checked` and in the interpreter on its smallest files, and fuzzed: every truncation of the six smallest files up to 512 bytes and 10,000 seeded mutations of all of them, plain and `--checked`, each `Ok` or `Err` and never a runtime error (also 30,000 mutations with each of three other seeds).

## Pnm

From [[Language/Standard-library/Pnm]].

**std.image.pnm**

- The Netpbm formats ([[MYLA-960]], the plan [[Project/Standard-library-roadmap/Images-vision-and-fonts]]): PBM (bilevel), PGM (gray) and PPM (RGB), each in its plain (ASCII) and its binary form, and PAM with every tuple type of one to four channels, at any MAXVAL from 1 to 65535. They are the simplest image files there are, a short text header and the samples as they are, so the image tests write their expected pixels in PAM, and any program can read or write them with no library at all. Images are [[Language/Standard-library/Image]]'s.

### Speed

Natively (`myla build`, a shared 4-core x86-64 machine, 2026-11-25), the best of three runs on a 4096×4096 RGB image (50 MB): `encode` (P6) 108 to 110 ms and `decode` 114 to 116 ms, about 450 MB a second. Both are a copy of the samples behind the header, and most of the time is making the 50 MB list. Decoding another MAXVAL goes through a table of every raw value, and the plain forms parse a number a sample.

### Tests

The module's 45 cases pass interpreted, natively and on wasm32 under Node: `#test` cases on every public function and the helpers, and test functions for every kind in both forms round-tripping at 8 and 16 bits, the exact bytes written, the 70-byte lines, comments, PAM's tuple types, an image of no pixels with a side of 2^31 - 1 (read and written at once, not row by row) and the errors. The corpus (`tests/burn/data/images/pnm/`: every kind, MAXVALs 15 and 1000, 16 bits, broken files) decodes to Pillow's pixels through `decode` and `decode16` (`tests.burn.test_images`' `PnmDecoder` and `Pnm16Decoder`), natively, `--checked` and interpreted, and its truncations and 10,000 seeded mutations are `Ok` or `Err`, never a runtime error. `tests.burn.test_simple_images` writes every file of the three simple formats in every kind and form, reads it back, and has Pillow read the PBM, PGM and PPM files.

## Qoi

From [[Language/Standard-library/Qoi]].

**std.image.qoi**

- The Quite OK Image format ([[MYLA-960]], the plan [[Project/Standard-library-roadmap/Images-vision-and-fonts]]): lossless RGB and RGBA in a format whose whole specification ([qoiformat.org](https://qoiformat.org/qoi-specification.pdf), version 1.0) is a page. Its files are larger than PNG's but much quicker to write and read: for output when PNG's size doesn't matter. Images are [[Language/Standard-library/Image]]'s.

**The format**

- After the header (`qoif`, width and height as 32-bit big-endian numbers, channels, colour space) each pixel is one of: a run of 1 to 62 copies of the pixel before, an entry of a table of 64 colours seen recently (by a hash of the colour), a difference of -2 to 1 from the pixel before in each of red, green and blue, a "luma" difference (green -32 to 31, red and blue -8 to 7 relative to green's), or the colour itself, as RGB or RGBA. The pixel before the first is opaque black, and the arithmetic wraps around 256. Eight bytes, seven zeros and a one, end the file.

### Speed

Natively (`myla build`, a shared 4-core x86-64 machine, 2026-11-25), the best of three runs on a 4096×4096 RGB picture of gradients with noise and flat bands (50 MB of samples, 23.6 MB as QOI): `encode` 259 to 298 ms (about 60 megapixels a second), `decode` 337 to 363 ms (about 48 megapixels a second), of which some 100 ms is making the 50 MB list. The loops keep the pixel before in local variables and the table as 64 packed `uint32`s (red, green, blue and alpha), which took encoding from 425 ms down; reading the samples into a list made up front or a push at a time costs the same.

### Tests

The module's 12 cases pass interpreted, natively and on wasm32 under Node: `#test` cases on `info`, `encode` and `decode` with every operation, and test functions for Pillow's encoding of a 70-pixel row (a run of 62 and one, a difference, colours as they are, the table, an alpha change) read and written back byte for byte, pseudo-random RGB, RGBA and gray images round-tripping, runs to the end, an empty image, every truncation and the errors. The corpus (`tests/burn/data/images/qoi/`) decodes to Pillow's pixels (`tests.burn.test_images`' `QoiDecoder`), natively, `--checked` and interpreted, and its truncations and 10,000 seeded mutations are `Ok` or `Err`, never a runtime error; `tests.burn.test_simple_images` checks the encoder against the corpus's files byte for byte and has Pillow read what it writes. Once, on 2026-11-25, the eight reference test images of qoiformat.org (`qoi_test_images.zip`, 5.6 MB, not vendored: past the corpus's size limit) decoded to their PNGs' pixels as Pillow reads them, and seven of them encoded again byte for byte. The eighth, `edgecase.qoi`, takes the colour of an opening run (opaque black) from the table later on, which a decoder must allow (it stores every pixel's colour, a run's too) but `qoi.h`'s encoder never writes, as its table only gets colours it wrote out.
