# Std split

Which of the big modules of `lib/std` to split into folders, and where to cut ([[MYLA-2004]]). Written on 24 December 2026; the owner accepted the recommendations on 25 December. **`regex` and `jpeg` are split and the repairs are done** ([regex as it was split](#regex-as-it-was-split), [jpeg as it was split](#jpeg-as-it-was-split)); of the later ones, `http`, `font`, `i18n`, `compress`, `xml`, `dbus`, `imgproc` and `draw` ([the later ones as they were split](#the-later-ones-as-they-were-split)). The rest of the page is as it was written. Part of [[Project/Proposals]].

[TOC]

## The answer

**Two modules can be split now, `regex` and `jpeg`.** Their few public declarations stay in the folder's root module and everything else moves into internal parts. A program sees no difference.

**The others need two small repairs of the tools first** ([[MYLA-2140]]), because their public types would move into internal parts:

- **Error messages name the part.** `std.http`'s `Headers` in a part `message` is called `message.Headers` in a type error, where it was `http.Headers`. Messages take a name's last two segments (`unmangled_in` in [[selfhost/checker.my]]).
- **The API reference goes empty.** `tools/doc` leaves internal modules out and doesn't list what a module passes on: a split `std.digest` has 0 items, where it had 40.

After that, `imgproc` and `http` gain most. `int` and `rt` should never be split, `digest` needn't be.

**It costs a program little:** one module more takes about 0.4 million instructions to check, a tenth of a millisecond. `imgproc` in eleven parts made a check 2% and a build 0.4% dearer.

## What was tried

A script cut eleven modules along the sections they have today, on a copy outside the repository:

- Every part type-checks, and the parts pass the cases their module passed: all 3,460, natively.
- The bootstrap from today's `bootstrap/seed.s` went through with all eleven split, `i18n` and `compress` among them, which the compiler imports. So no new seed is needed on x86-64; the other two seeds weren't tried.
- The sizes below are that script's. By hand they come out a little smaller.

## What holds for every module

- **The module keeps its path and its id.** `lib/std/http/http.my` is `std.http` (D631). A declaration that moves into a part gets another id: `std$http$get` becomes `std$http$client$get`. The compiler's own tables name items of `rt` (about 80) and `compress` (1) that way, and none of the other modules split here.
- **Private helpers.** A top-level declaration without `pub` belongs to its file. One that two parts use becomes `pub` in its part, and the manifest's `"http.*"` under `internal` keeps the part from programs. `priv` fields and methods need nothing: they are hidden from other packages, not other files.
- **Circles** between the parts are allowed, so they don't stop a cut. They do show where it isn't clean.
- **Imports for methods.** In std a part must import the modules whose methods it calls (`import std.str as str_m`), even if it never writes the name. Leaving one out was the script's commonest mistake.
- **Tests.** `#test` cases stay on their functions and move with them. Test functions in a section of their own go into a part `cases`, which nothing imports, so no program loads it. In six modules a case in another part uses a helper from there (`tiny` in `font`, `unhex` in `compress`); such a helper moves to the part that needs it.
- **Links.** Pages that link a file by lines and the tests that read a module's source by path follow by hand: `test_imgproc.py` and `test_draw.py`.

## The modules

"Shared" counts the private declarations that a cut makes `pub` in an internal part, of all private ones.

### regex, 4,404 lines

Half of it is one test function with 1,935 cases. The public part is five sections' worth of small declarations: `compile`, `escape`, `Regex`, `Match`, `Captures`, `RegexError`, `ErrorKind`.

| File | Holds | Lines |
| --- | --- | --: |
| `regex.my` | errors, the public API, choosing the engine | 450 |
| `syntax.my` | the tree, byte sets, the parser | 700 |
| `program.my` | the compiler to instructions, small helpers | 310 |
| `dfa.my` | the lazy DFA | 470 |
| `pike.my` | the Pike VM | 220 |
| `cases.my` | RE2's cases | 2,270 |

Shared: 34 of 75, 15 of them the instruction and assertion codes. The engines use `Regex` and `Captures` from the root, which is a circle and harmless. **Now, first:** needs no repair, and the file a reader opens has 450 lines.

### jpeg, 2,845 lines

It has no sections, but a clear order: tables, decoder, orientation, encoder, tests.

| File | Holds | Lines |
| --- | --- | --: |
| `jpeg.my` | `info`, `decode`, `encode`, `JpegMeta`, `Subsampling`, the orientation | 400 |
| `tables.my` | quantising and Huffman tables, colour conversion, the inverse DCT | 410 |
| `decoder.my` | the decoder, which is one `impl` of 1,100 lines | 1,340 |
| `encoder.my` | the encoder | 500 |
| `cases.my` | the comparisons with libjpeg | 240 |

Shared: about 25 of 92. **Now, second.** Only `std.imageio` imports it in the library.

### imgproc, 7,156 lines

| File | Holds | Public | Lines |
| --- | --- | --: | --: |
| `imgproc.my` | what it passes on | | 30 |
| `pixels.my` | the shared types (`Border`, `Filter`, …), reading and writing samples | 12 | 1,000 |
| `color.my` | colour, point operations, thresholds, histograms | 21 | 610 |
| `geometry.my` | resizing, warping, pyramids | 10 | 850 |
| `filters.my` | convolution, blurs, gradients; bilateral, watershed, CLAHE | 15 | 1,160 |
| `morphology.my` | erode, dilate | 6 | 240 |
| `edges.my` | Canny, corners, template matching | 6 | 470 |
| `regions.my` | components, contours, shapes, moments | 19 | 1,060 |
| `quality.my` | MSE, PSNR, SSIM | 3 | 150 |
| `hough.my` | lines, segments, circles | 6 | 510 |
| `features.my` | FAST, ORB, matching, homographies | 9 | 920 |
| `motion.my` | optical flow | 1 | 290 |

Shared: about 46 of 141, nearly all in `pixels`. Circles: `pixels` with `color`, `geometry` and `filters`, only through the test functions for sizes past an image's limit, which would go into `cases`; `filters` with `color` and with `morphology`, in the code. **Later, first after the repairs:** the largest file, and the cleanest cuts.

### http, 5,351 lines

| File | Holds | Public | Lines |
| --- | --- | --: | --: |
| `http.my` | what it passes on | | 40 |
| `text.my` | errors, tokens, bytes | 1 | 500 |
| `message.my` | headers, requests, responses, writing them, content coding | 9 | 740 |
| `parser.my` | the parser | 2 | 550 |
| `wire.my` | a connection | 0 | 290 |
| `client.my` | the client | 10 | 480 |
| `server.my` | the server, its waiting connections and responses | 5 | 1,670 |
| `routes.my` | routing, files, typed endpoints | 8 | 700 |
| `cases.my` | tests of the pure parts | 0 | 500 |

Shared: 48 of 161. The server's three sections use each other's records in both directions and stay one file. `server` and `routes` are a circle (a response that is a file). **Later, second.**

### font, 4,321 lines

`sfnt` (reading, parsing, metrics, 690), `outline` (440), `shape` (GSUB, 730), `layout` (1,070), `find` (font sets and the system's fonts, 340), `cache` (200), `cases` (the test font, 890). Shared: 18 of 82, five of them the readers of big-endian numbers. `sfnt` and `outline` are a circle. lib/ui imports it in eleven modules, so its types stand in many messages. **Later, third,** after `draw`, which it imports.

### i18n, 3,566 lines

`plural` (340), `tags` (tags, the system's locales, 260), `format` (locale data, numbers, dates, lists, 650), `syntax` (the catalogs' language, 980), `catalog` (470), `checks` (680), `cases` (220). Shared: 13 of 92. `plural` and `format` are a circle. The compiler imports it (`myla i18n`); the seed loads it split. Only `myla i18n` uses `checks`, yet every translated program loads it, before and after a split. **Later.**

### compress, 3,283 lines

`inflate` (1,200), `sums` (70), `deflate` (1,120), `lzw` (LZW and PackBits, 430), `cases` (470). Shared: 16 of 103. The compiler imports it. The interpreter runs `inflate` natively and knows it as `std$compress$inflate` ([[selfhost/interp.my]]): that name must follow, or an interpreted program takes seconds to read a carried font. The results stay right, so only the slowness would show it. **Later.**

### xml, 2,947 lines

`tree` (errors and the tree, 230), `reader` (the pull reader, 1,000), `stream` (360), `text` (characters and names, 320), `parse` (170), `write` (230), `cases` (700). Shared: 21 of 91, 15 of them `text`'s for the reader. **Later.**

### dbus, 3,222 lines

`values` (limits, errors, values, signatures, 750), `wire` (490), `message` (320), `address` (140), `objects` (served objects, signals, introspection, 380), `bus` (the connection, 920), `cases` (260). Shared: 16 of 73. Its only users are two modules of lib/ui. **Later, last.**

### digest, 2,714 lines

One section per algorithm on 340 lines of shared blocks: MD5 270, SHA-1 440, SHA-256 610, SHA-512 820, HMAC 80, tests 140. Shared: 9 of 21. The cuts are easy and gain little: a reader looks for one algorithm, and its section is whole as it stands. **Never,** unless another algorithm comes.

### int, 4,663 lines

Eight `impl`s, one a width, written by [[scripts/gen_std_int.py]], and 1,826 of the lines are cases. Every program loads it without an import, so eight modules would add about 3 million instructions to the 23 million that checking a hello world takes. Nobody edits it by hand. **Never.**

### rt, 6,257 lines

The compiler calls its functions by name (about 80 of them, `std$rt$alloc`), every native program is built with it, and it is the one module of std whose bodies are always read. The executor, the timers, the descriptors and the notifiers use each other in circles. The sections that could leave (floats as text, 480 lines; the maps, 520) are named by the compiler too. **Never** as a folder.

### Not in this round

| Module | Lines | Why |
| --- | --: | --- |
| `draw` | 3,898 | Another lane is editing it. The cut for the next round: `path` (440), `raster` (430), `paint` (240), `canvas` (canvas and bitmap font, 1,310), `stroke` (390), `cases` (1,090). Shared: 16 of 79 |
| `window/window.my` | 3,653 | Being edited. It is a folder already; its window systems are out |
| `image` | 1,892 | Being edited, and under the limit |
| `platform/platform_windows.my` | 6,660 | The loader takes one file for `std.platform` on another target. Its parts would need that rule changed first |

## lib/ui

No file reaches 2,000 lines. None needs splitting now.

| File | Lines | Where it would be cut |
| --- | --: | --- |
| `textarea.my` | 1,950 | the state and its edits (990), views and matching (210), layout (400), events (300) |
| `atspi.my` | 1,844 | tables and interfaces (440), text (160), the tree (730), events and the bridge (520) |
| `richtext.my` | 1,746 | spans and rows (420), a paragraph's layout (440), tables (230), selection (650) |
| `events.my` | 1,513 | the semantic tree (390) into a module of its own: the one cut worth making early |
| `app.my` | 1,449 | no sections today |
| `overlay.my` | 1,309 | records and views (490), placing (330), events (500) |

## What a program pays

Instructions in millions (callgrind, one thread) and the size of the binary. Tools built from the whole and from the split library, each with the library it carries. The programs are a few lines that import the module and call a function or two.

**The experiment: `imgproc` alone in eleven parts and a root**

| | Whole | Split | |
| --- | --: | --: | --: |
| `myla check` | 212.3 | 216.8 | +2.1% |
| `myla build` | 668.9 | 671.3 | +0.4% |
| Binary, bytes | 90,424 | 90,600 | +176 |
| hello world, check | 23.05 | 23.06 | |

That is 0.4 million instructions for each module more. With the library read from disk (`--stdlib lib`) the split one was no dearer (220.5 and 220.2).

**All eleven modules split at once**

| Program imports | Check | | Build | |
| --- | --: | --: | --: | --: |
| `std.regex` | 64.6 → 66.5 | +3.0% | 479.2 → 481.5 | +0.5% |
| `std.http` | 266.5 → 279.9 | +5.0% | 1,022.3 → 1,046.7 | +2.4% |
| `std.i18n` and a locale | 115.9 → 123.4 | +6.5% | 577.6 → 580.9 | +0.6% |
| `std.compress` | 109.5 → 112.8 | +3.1% | 493.8 → 498.6 | +1.0% |
| `std.imgproc` | 212.3 → 221.9 | +4.5% | 668.9 → 676.6 | +1.2% |

**In time** the difference is lost in the noise of a machine that other work shares: a check took 11 to 58 ms of processor time and a build 105 to 280 ms, and either library came out ahead in some rows.

**The two for now,** `regex` and `jpeg` with their API in the root, from disk: check 66.2 → 70.1 (+5.8%) and 102.2 → 105.4 (+3.1%), build +0.2% and +0.1%.

## regex as it was split

By hand, on 25 December 2026. The cut is the table's above, but for `DFA_MIN_TEXT`, which went to `dfa` because the cases need it and the root may not show it.

| File | Lines |
| --- | --: |
| `regex.my` | 602 |
| `syntax.my` | 701 |
| `program.my` | 293 |
| `dfa.my` | 354 |
| `pike.my` | 218 |
| `cases.my` | 2,267 |

All 1,967 cases run as before (1,935 of them in `cases`, the others beside their functions), and the reference has the same items.

| Instructions, millions | Whole | Split | |
| --- | --: | --: | --: |
| `myla check` | 68.33 | 69.18 | +1.2% |
| the same, `--stdlib lib` | 69.95 | 72.45 | +3.6% |
| `myla build` | 510.2 | 511.3 | +0.2% |
| hello world, check | 22.97 | 22.97 | |
| Binary, bytes | 77,104 | 76,552 | −552 |

Only a function of the caller's own file is inlined, so a cut can cost time where a program runs. Here it costs next to nothing: compiling patterns, searching with either engine, captures and replacing over 200 kB took at most 0.8% more instructions.

## jpeg as it was split

On 25 December 2026, as `std.image.jpeg` in `lib/std/image/jpeg/`. The cut is the table's above, but for two things the first try showed:

- **The conversion to RGB is in `decoder`, not in `tables`.** In `tables`, its two functions for a pixel were calls again: a CMYK picture took 10.4% more instructions to decode, a YCCK one 12.8%. Beside their loop nothing is dearer.
- **`encode` in the root calls the encoder's `encoded`**, and the reading of the EXIF orientation is in `decoder`, which needs it for the metadata.

| File | Lines |
| --- | --: |
| `jpeg.my` | 185 |
| `tables.my` | 339 |
| `decoder.my` | 1,441 |
| `encoder.my` | 651 |
| `cases.my` | 272 |

All 89 cases run as before (18 of them in `cases`), and the reference has the same items. The public types stayed in the root, though they could be in a part now: `decoder` needs one of them and `encoder` the other, and a reader finds the whole API in one short file.

| Instructions, millions | Whole | Split | |
| --- | --: | --: | --: |
| `myla check` | 126.20 | 124.93 | −1.0% |
| the same, `--stdlib` | 127.04 | 130.43 | +2.7% |
| `myla build` | 706.5 | 707.1 | +0.1% |
| hello world, check | 22.97 | 22.98 | |
| Binary, bytes | 111,784 | 112,320 | +536 |

Decoding (4:2:0, 4:2:2, 4:4:4, gray, progressive, CMYK, YCCK) and encoding (4:2:0, 4:2:2, 4:4:4, gray) take the same number of instructions as before.

## The later ones as they were split

From 27 December 2026. The cuts are the tables' above, by section. The public types and functions live in the parts ([[Project/Decisions#d740]]), and the root only passes them on, in the order the module had them, so the reference lists the same items with the same text. The run is a program that keeps the module busy, counted in instructions too.

### http

`ONE_WRITE`, how much one write takes, went to `wire` instead of `client`: three parts use it. 43 of 161 private declarations became `pub` in an internal part.

| File | Lines |
| --- | --: |
| `http.my` | 48 |
| `text.my` | 493 |
| `message.my` | 743 |
| `parser.my` | 531 |
| `wire.my` | 285 |
| `client.my` | 469 |
| `server.my` | 1,659 |
| `routes.my` | 714 |
| `cases.my` | 495 |

All 318 cases run as before, 69 of them in `cases`.

| Instructions, millions, `--stdlib` | Whole | Split | |
| --- | --: | --: | --: |
| `myla check` | 254.6 | 261.1 | +2.5% |
| `myla build` | 908.4 | 922.3 | +1.5% |
| parsing, writing, routing | 224.4 | 224.4 | |
| Binary, bytes | 121,208 | 120,912 | −296 |

### font

Two things aren't in the table. The canvas's text methods (`impl Canvas`) stay in the root: the reference lists an `impl` of another module's type only where it stands, so in a part it went missing. And the small font that the cases of `sfnt`, `shape` and `layout` take has a part of its own, `sample`, so that no part a program loads imports `cases`; a program loads it as it loaded those lines before, because a part imports what its cases name. 22 of 82 private declarations became `pub` in an internal part.

| File | Lines |
| --- | --: |
| `font.my` | 50 |
| `sfnt.my` | 685 |
| `outline.my` | 433 |
| `shape.my` | 745 |
| `layout.my` | 1,073 |
| `find.my` | 336 |
| `cache.my` | 182 |
| `sample.my` | 244 |
| `cases.my` | 651 |

All 127 cases run as before, 19 of them in `cases`.

| Instructions, millions, `--stdlib` | Whole | Split | |
| --- | --: | --: | --: |
| `myla check` | 391.1 | 385.7 | −1.4% |
| `myla build` | 1,268.4 | 1,247.1 | −1.7% |
| parsing, layout, masks | 140.8 | 140.8 |  |
| Binary, bytes | 206,520 | 206,160 | −360 |

### i18n

The cases of `format` take `test_data`, which went there from the tests' section. 13 of 92 private declarations became `pub` in an internal part.

| File | Lines |
| --- | --: |
| `i18n.my` | 35 |
| `plural.my` | 333 |
| `tags.my` | 264 |
| `format.my` | 666 |
| `syntax.my` | 982 |
| `catalog.my` | 470 |
| `checks.my` | 680 |
| `cases.my` | 209 |

All 100 cases run as before, 21 of them in `cases`.

| Instructions, millions, `--stdlib` | Whole | Split | |
| --- | --: | --: | --: |
| `myla check` | 187.4 | 191.5 | +2.2% |
| `myla build` | 934.3 | 930.7 | −0.4% |
| numbers, dates, messages | 139.1 | 139.2 | +0.1% |
| Binary, bytes | 217,960 | 217,704 | −256 |

### compress

The cases of three parts take `unhex`, which went to `inflate`; `noise` and `samples` went to `lzw`. The interpreter knows `inflate` by its new name, `std$compress$inflate$inflate`; `tests/burn/test_selfhost_interp.py` checks that the functions it runs natively are where it looks for them. 15 of 103 private declarations became `pub` in an internal part.

| File | Lines |
| --- | --: |
| `compress.my` | 31 |
| `inflate.my` | 1,206 |
| `sums.my` | 82 |
| `deflate.my` | 1,120 |
| `lzw.my` | 472 |
| `cases.my` | 414 |

All 209 cases run as before, 9 of them in `cases`.

| Instructions, millions, `--stdlib` | Whole | Split | |
| --- | --: | --: | --: |
| `myla check` | 129.5 | 132.5 | +2.3% |
| `myla build` | 690.7 | 691.2 | +0.1% |
| every format there and back | 217.5 | 217.7 | +0.1% |
| Binary, bytes | 97,032 | 96,888 | −144 |

### xml

As in the table. 20 of 91 private declarations became `pub` in an internal part.

| File | Lines |
| --- | --: |
| `xml.my` | 33 |
| `tree.my` | 233 |
| `parse.my` | 166 |
| `reader.my` | 994 |
| `stream.my` | 331 |
| `text.my` | 314 |
| `write.my` | 226 |
| `cases.my` | 699 |

All 118 cases run as before, 19 of them in `cases`.

| Instructions, millions, `--stdlib` | Whole | Split | |
| --- | --: | --: | --: |
| `myla check` | 108.2 | 109.7 | +1.4% |
| `myla build` | 618.4 | 617.4 | −0.2% |
| reading and writing | 535.7 | 535.7 |  |
| Binary, bytes | 86,488 | 86,368 | −120 |

### dbus

As in the table. 15 of 73 private declarations became `pub` in an internal part.

| File | Lines |
| --- | --: |
| `dbus.my` | 45 |
| `values.my` | 733 |
| `wire.my` | 494 |
| `message.my` | 316 |
| `address.my` | 135 |
| `objects.my` | 384 |
| `bus.my` | 926 |
| `cases.my` | 259 |

All 124 cases run as before, 10 of them in `cases`.

| Instructions, millions, `--stdlib` | Whole | Split | |
| --- | --: | --: | --: |
| `myla check` | 170.2 | 173.6 | +2.0% |
| `myla build` | 699.6 | 702.2 | +0.4% |
| encoding and decoding | 414.6 | 414.6 |  |
| Binary, bytes | 100,256 | 100,000 | −256 |

### imgproc

As in the table; `rect_morph` and the two passes under it went to `morphology`, which leaves one circle less. The tests of sizes past the limits are `cases`. 46 of 147 private declarations became `pub` in an internal part.

Only a function of the caller's own file is copied into a loop. Cut plainly, `clahe` took 31% more instructions, `canny` 19%, `optical_flow` 18% and `hough_circles` 9%, for the calls of `clampi`, `ifloor` and `f32r`. A second copy of these stands where such a loop is, and `canny` and `flood_fill` take std.int's `abs`, a method, which is copied. Then every function takes the instructions it took, but for `clahe` (+3.2%). The parts `rows` and `median` came later the same day, with [[MYLA-2330]]'s faster filters. Since [[MYLA-2392]] a small function is copied from any file, and the second copies are gone.

| File | Lines |
| --- | --: |
| `imgproc.my` | 43 |
| `pixels.my` | 1,071 |
| `color.my` | 611 |
| `geometry.my` | 856 |
| `filters.my` | 1,058 |
| `morphology.my` | 373 |
| `edges.my` | 475 |
| `regions.my` | 1,065 |
| `quality.my` | 105 |
| `hough.my` | 521 |
| `features.my` | 907 |
| `motion.my` | 298 |
| `cases.my` | 219 |

All 229 cases run as before, 34 of them in `cases`.

| Instructions, millions, `--stdlib` | Whole | Split | |
| --- | --: | --: | --: |
| `myla check` | 403.7 | 418.9 | +3.8% |
| `myla build` | 1,870.1 | 1,881.8 | +0.6% |
| every function once | 1,886.6 | 1,885.2 | −0.1% |
| Binary, bytes | 346,120 | 346,032 | −88 |

### draw

As in the table; `div255` went to `canvas`, the only part that calls it. 12 of 79 private declarations became `pub` in an internal part. Every operation takes the instructions it took, but for `draw_image_scaled` (+2.5% and +3.2%), whose `clamp_to` is in `raster`.

| File | Lines |
| --- | --: |
| `draw.my` | 27 |
| `path.my` | 449 |
| `raster.my` | 431 |
| `paint.my` | 235 |
| `canvas.my` | 1,334 |
| `stroke.my` | 390 |
| `cases.my` | 1,102 |

All 120 cases run as before, 35 of them in `cases`.

| Instructions, millions, `--stdlib` | Whole | Split | |
| --- | --: | --: | --: |
| `myla check` | 334.2 | 331.8 | −0.7% |
| `myla build` | 1,189.2 | 1,182.1 | −0.6% |
| fills, strokes, pictures, text | 1,200.9 | 1,209.4 | +0.7% |
| Binary, bytes | 207,632 | 207,192 | −440 |

## Tests that reach lib/ui's inside

[[MYLA-2006]] is written up here and not built: the way in belongs to the test tools, which another lane is changing, and it frees few modules.

**What could become internal.** Beside `automation`, `heights` and `ibus`, which are: `atspi`, `uia` and `mirror`, each imported by one file of `tests/ui`; and `element`, imported by ten. No program in the repository or page of the docs imports them. `ui.host` looks internal and isn't: `myla preview` writes a program that imports it ([[selfhost/preview_cmd.my]]).

| Way in | For | Against |
| --- | --- | --- |
| A module `ui.forge` in a copy of lib/ui, as `std.forge` (D529) | known already | 13 test files change their imports; it passes on every name they use |
| **A copy of lib/ui whose manifest has no list** | no test file changes, and the list can grow | `myla test tests/ui/atspi_test.my` by hand needs `--stdlib <copy>`, as with `ui.forge` |
| The tests in `lib/ui/tests/` | they are the package's own, no copy | the tools would carry them, the embedding and the website would have to skip them |
| A flag of `myla test` that lets a file in | works by hand and in an editor's task | a hole in the rule, for one user |

**Recommended:** the second, once the lane on the test tools is done. `test_ui`'s `_test` gives `tests/ui`'s files a library root whose `ui` is links to the real files beside a manifest without `[modules]`; the modules of `lib/ui` itself are tested as today.

## For the owner

Answer a line with yes, no or another cut. Every part but a module's root is internal in the manifest.

| Module | Lines | Proposed files | Recommendation |
| --- | --: | --- | --- |
| `regex` | 4,404 | `regex`, `syntax`, `program`, `dfa`, `pike`, `cases` | **now**, 1st |
| `jpeg` | 2,845 | `jpeg`, `tables`, `decoder`, `encoder`, `cases` | **now**, 2nd |
| the repairs ([[MYLA-2140]]) | | messages and the reference name the public module | **now**, 3rd: the rest waits for it |
| `imgproc` | 7,156 | `imgproc`, `pixels`, `color`, `geometry`, `filters`, `morphology`, `edges`, `regions`, `quality`, `hough`, `features`, `motion` | later, 4th |
| `http` | 5,351 | `http`, `text`, `message`, `parser`, `wire`, `client`, `server`, `routes`, `cases` | later, 5th |
| `draw` | 3,898 | `draw`, `path`, `raster`, `paint`, `canvas`, `stroke`, `cases` | next round, 6th |
| `font` | 4,321 | `font`, `sfnt`, `outline`, `shape`, `layout`, `find`, `cache`, `cases` | later, 7th |
| `i18n` | 3,566 | `i18n`, `plural`, `tags`, `format`, `syntax`, `catalog`, `checks`, `cases` | later, 8th |
| `compress` | 3,283 | `compress`, `inflate`, `sums`, `deflate`, `lzw`, `cases` | later, 9th, with the interpreter's name |
| `xml` | 2,947 | `xml`, `tree`, `text`, `reader`, `stream`, `parse`, `write`, `cases` | later, 10th |
| `dbus` | 3,222 | `dbus`, `values`, `wire`, `message`, `address`, `objects`, `bus`, `cases` | later, last |
| `digest` | 2,714 | | never |
| `int` | 4,663 | | never |
| `rt` | 6,257 | | never |
| `window`, `platform_windows` | 3,653, 6,660 | | next round: look again |
| lib/ui | up to 1,950 | | not now; `events`' semantic tree first |
| `atspi`, `uia`, `mirror`, `element` of lib/ui | | internal, tests through a copy without the list | later, after the test tools' lane |
