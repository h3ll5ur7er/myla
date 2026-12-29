"""Burn tests: run each example program and assert its stdout.

These pin down end-to-end behavior (lexer -> parser -> checker -> interpreter)
and double as living documentation of what each example prints. The
self-hosted interpreter (`myla interp`, `myla run` before MYLA-1180) runs them; the table is the expectation
(it was checked with the Python interpreter until MYLA-219).
"""
import os
import subprocess
import unittest

from tests.burn._native import selfhost_run
from tests.burn._tools import STDLIB_ROOT, selfhost_tool

EXAMPLES_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), os.pardir, os.pardir, "examples")
)

# filename -> expected stdout
EXPECTED = {
    "hello.my": "Hello from Myla!\n",
    "variables.my": "10\nAnn\ntrue\n2\n",
    "functions.my": "5\n120\n120\ntrue\n",
    "loops.my": "10\n3\n2\n1\ntrue\n",
    "control_flow.my": "negative\nzero\npositive\ntrue\ntrue\ntrue\n",
    "structs.my": "3\n4\n7\n100\n3\n",
    "attributes.my": "5\n0\n",
    "tuples.my": "7\nseven\n42\n3\n2\n6\n100\n15\n25\n5\n",
    "unicode.my": "6\n6\u20ac\n{6}\n3\ntrue\n\"\nit's \U0001F600\n",
    "enums.my": "12\n12\n0\nwarm\ncool\nbig circle\nsmall circle\nother\n",
    "types_and_aliases.my": "0\n42\n9\n",
    "recursion.my": "6\n6\n3\n12\n10\n10\nbalanced pair\nbranch\n",
    "regressions.my": "zero\n5\n5\nminus one\n1\n",
    "generics.my": "42\nmyla\n10\n2\n1\n16\n",
    "generic-types.my": "42\n1\n9\n-1\n60\n3\n",
    "option-result.my": "ok\ndivide by zero\n107\n-1\n42\n",
    "operators.my": "255\n8\n14\n6\n255\n16\n-8\n15\n1\n-56\n30\n11\n",
    "constants.my": "4096\n4096\n255\ntrue\n64\n2\n5\nmyla\n",
    "lists.my": "3\n1\n6\n6\n10\n3\n99\n4\n20\n5\n6\n16\n16\n4\n",
    "maps.my": "6\n2\n3\n3\n1\n10\n4\n3\nfalse\ntrue\n3\n17\n100\n2\n",
    "strings.my": ("4\n77\n97\n5\n98\n3\n198\n10\n1\n1\n0\n"
                   "Hello, world!\nabc\n2 + 3 = 5\nlen: 5\ntrue and false\n"
                   "Hello, world!\n0123456789\na-b-c\n"),
    "methods.my": "1\n2\n12\n12\nfalse\n10\ntrue\n42\n4\n",
    "closures.my": ("36\n15\nhi, world\n24\n16\n18\n107\n60\n"
                    "6\n100\n42\n"),
    "pipelines.my": "11\n8\n21\n14\n15\n42\n18\n11\n12\n20\n",
    "traits.my": "4\n6\ntrue\ntrue\nvec\ntrue\nfalse\ntrue\ntrue\n60\n3\n4\n8\n3\n",
    "floats.my": ("0.5\n3.141592653589793\n3.75\n3.5\n1.5\n-3.141592653589793\n"
                  "0.30000000000000004\n0.3\ninf\ntrue\nfalse\n9\n3\n3\n"),
    "chars.my": "a\nλ\n😀\ntrue\nfalse\n65\nλ\ntrue\n2\n1\n5\n3\n104\n233\n955\n",
    "generic_traits.my": "0\n1\n-1\n0\n1\n-1\n",
    "iterators.my": "3\n2\n1\n15\n30\n7\n3\n",
    "trait_functions.my": "0\n400\n9\n17\n60\n-1\n",
    "interpolation.my": ("myla scored 42\n2 + 3 = 5\nset is { 1, 2 }\n"
                         "main.my:3:12: there is no error, this is just a test\n"),
    "traits_on_builtins.my": ("49\nhaha 67\n42\nI'm a teapot\nThis is not the error you are looking for. It is the answer to life, the universe, and everything.\nThis is not the error you are looking for. It is 13\nThis is not the error you are looking for. It is 15\nSuccess\n"),
    "semicolons.my": "12\nsize\n7\n15\n21\n42\n",
    "concurrency.my": "40\n30\n200\ntrue\nfalse\n150\n50\n31\n",
    "async_tail_calls.my": "even\n4\ntrue\n1000\n",
    # the November features (MYLA-299)
    "slices_and_formats.my": ("50\n3\n30\nalym\n3.14 [   42] [007] 0xff\n19.99 or about 19\n"
                              "0.30000000000000004\n0.25\n"),
    "branches_and_defaults.my": ("2\npositive\n3\nport 443\nbad port: not a digit: x\n"
                                 "Hello, Myla!\nHello, Myla?\n2\n1\nlift-off\n"),
    "time_and_math.my": "1.41\ntrue\n3.141592653589793\nanswered 7\ngave up\n7\ntrue\n",
    "transforms.my": "(243, 275)\n(320, 249)\n(235, 164)\n(320, 154)\n(320, 312)\n(397, 275)\n(320, 179)\n(405, 164)\ntrue\n",
    "images.my": ("::::::::::::::::\n----------------\n---------%%%%%--\n=========%%%%%==\n=========%%%%%==\n"
                  "+++++++++%%%%%++\n+++++++++%%%%%++\n****************\n****************\n################\n"
                  "................\n................\n................\n................\n................\n"
                  "................\ncorner 8x8, top left #b8979cff\n"
                  "palette #122f6eff #6b6aa3ff #eac07dff #af929dff\n0100100100100100\n1010101010101011\n"
                  "1111011102222210\n1101111112222211\n1111111112222211\n1111111112222233\n3333333332222233\n"
                  "3333333333222233\n3232332323233323\n2223223223222232\n0000000000000000\n0000000000000000\n"
                  "0000000000000000\n0000000000000000\n0000000000000000\n0000000000000000\n"
                  "preview: 8 lines of 16 cells\n"),
    "book_api.my": 'GET /api/books/2 -> 200 {"id":2,"title":"The Dispossessed","year":1974} (version 1)\nGET /api/books/search?q=dark -> 200 {"query":"dark","found":[{"id":1,"title":"The Left Hand of Darkness","year":1969}]} (version 1)\nGET /api/books/9 -> 404 {"error":"no book 9"} (version 1)\nPOST /api/books -> 200 {"id":4,"title":"The Lathe of Heaven","year":1971} (version 1)\nPOST /api/books -> 422 {"error":"$.title: missing field"} (version 1)\nDELETE /api/books/2 -> 405 method not allowed (version 1)\nGET / -> 200 see /api/books/{id} (version -)\n',
    "binary_data.my": "24 bytes\nNAME: 4 bytes\nCODE: 4 bytes\ntrue\ncut short\n",
    "lzw_and_packbits.my": ("GIF LZW: 256 bytes in 72, 74 as sub-blocks\ndecoded: true\nTIFF LZW: 110 bytes\n"
                            "at most 100 bytes: output longer than max_output\nPackBits: 201 bytes\n"
                            "one byte short: compressed data ends too early\n"),
    "gif_animation.my": (
        '187 bytes, 4 frames of 20x8\n'
        'loops 0 (0: forever)\n'
        'frame at (0, 0), 20x8, 120 ms, Keep\n'
        'frame at (1, 3), 5x3, 120 ms, Keep\n'
        'frame at (3, 3), 5x3, 120 ms, Keep\n'
        'frame at (5, 3), 5x3, 120 ms, Keep\n'
        'shown as made: true\n'
        '....................\n'
        '....................\n'
        '....................\n'
        '.......@@@..........\n'
        '.......@@@..........\n'
        '.......@@@..........\n'
        '==--==--==--==--==--\n'
        '==--==--==--==--==--\n'
        'info: 20x8, 4 frames\n'
    ),
    "image_files.my": ("PAM: 578 bytes, read back: the same\nPPM: 396 bytes, read back: the same\n"
                       "BMP, 32 bits: 634 bytes, read back: the same\nBMP, 24 bits: 438 bytes, read back: the same\n"
                       "QOI: 274 bytes, read back: the same\nbmp: 16x8 rgba, 8 bits a sample\n"
                       "P2\n4 2\n255\n194 178 162 146\n76 61 45 29\nQOI cut short: 20 bytes, read back: truncated input\n"),
    "png_badge.my": ("drawn: 48x20 rgba, pixels 64c3d222\nPNG: 441 bytes, 48x20 rgba, 8 bits\n"
                      "decoded back the same: true\npalette PNG: 13 colours, 279 bytes, 48x20 rgba, 4 bits\n"
                      "the same pixels: true\nerror: checksum mismatch\n"),
    "tiff_files.my": ('none      37096 bytes, read back the same: true\n'
                      'PackBits  37408 bytes, read back the same: true\n'
                      'LZW        2980 bytes, read back the same: true\n'
                      'Deflate    1108 bytes, read back the same: true\n'
                      '1 page: 96x64 rgb, 16 bits\n'
                      '  ImageWidth: 96\n'
                      '  ImageLength: 64\n'
                      '  BitsPerSample: 16, 16, 16\n'
                      '  Compression: 5\n'
                      '  PhotometricInterpretation: 2\n'
                      '  SamplesPerPixel: 3\n'
                      '  RowsPerStrip: 14\n'
                      '  XResolution: 72/1\n'
                      '  YResolution: 72/1\n'
                      '  PlanarConfiguration: 1\n'
                      '  ResolutionUnit: 2\n'
                      '  Predictor: 2\n'
                      '8 bits: pixel (48, 0) is #4000bfff\n'
                      'not a TIFF: unsupported: CMYK\n'),
    "draw_chart.my": (
        '                                                \n'
        '          @@@@  @@@  @     @@@@@  @@@@          \n'
        '         @     @   @ @     @     @              \n'
        '         @     @   @ @     @     @              \n'
        '          @@@  @@@@@ @     @@@@   @@@           \n'
        '             @ @   @ @     @         @          \n'
        '             @ @   @ @     @         @          \n'
        '         @@@@  @   @ @@@@@ @@@@@ @@@@           \n'
        '                                                \n'
        '                                                \n'
        '                                         .=.    \n'
        '   @                                    =%%.    \n'
        '   @                        ..        :#%#=--   \n'
        '   @                       +@@%*-.  .*@#-----   \n'
        '   @                     :%%+=*#@@%*%%- .----   \n'
        '   @          :.        +%#=--- .-+#+   .----   \n'
        '   @        =#@@%*-.  :#%=:----  .::::  .----   \n'
        '   @     .+%@#==*#@@%*%#: .----  .----  .----   \n'
        '   @   :*%%+----- .-+#+   .----  .----  .----   \n'
        '   @   *#=  .----  .::::  .----  .----  .----   \n'
        '   @ .::::  .----  .----  .----  .----  .----   \n'
        '   @ .----  .----  .----  .----  .----  .----   \n'
        '   @ .----  .----  .----  .----  .----  .----   \n'
        '   @ .----  .----  .----  .----  .----  .----   \n'
        '   @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@ \n'
        '                                                \n'
    ),
    "edges.my": (
        "........................................\n"
        "........................................\n"
        "........................................\n"
        ".........###............############....\n"
        "......###...###.........#..........#....\n"
        ".....##.......##.......#...........#....\n"
        ".....#.........#........#..........#....\n"
        ".....#.........#........############....\n"
        "....#...........#.......................\n"
        "....#...........#.......................\n"
        "....#...........#.......................\n"
        ".....#.........#........................\n"
        ".....#.........#........................\n"
        ".....##.......##........................\n"
        "......#########.........................\n"
        "........................................\n"
        "........................................\n"
        "threshold 39: 2 shapes\n"
        "  113 pixels in 13x13 at (4, 3), centre (10.0, 9.0)\n"
        "  60 pixels in 12x5 at (24, 3), centre (29.5, 5.0)\n"
        "|   ..:......::::::..|\n"
        "|  -#%%%*....++++++..|\n"
        "|  +%%%%%............|\n"
        "|  .=+++:............|\n"
    ),
    "window_counter.my": (
        "3 keys, title '3 keys', 1 picture\n"
        '|                                                                |\n'
        '|                                                                |\n'
        '|                                                                |\n'
        '|                                                                |\n'
        '|      @@++++++++++++++++++++++++++++++++++++++++++++++++@@      |\n'
        '|     @++++++++++++++++++++++++++++++++++++++++++++++++++++@     |\n'
        '|    @++++++++++++++++++++++++++++++++++++++++++++++++++++++@    |\n'
        '|    @++++++++++++++++++++++++++++++++++++++++++++++++++++++@    |\n'
        '|    ++++++++++++++++++++++++++++++++++++++++++++++++++++++++    |\n'
        '|    ++++++++++++++++++++++++++++++++++++++++++++++++++++++++    |\n'
        '|    ++++++++++++++++++++++++++++++++++++++++++++++++++++++++    |\n'
        '|    ++++++++++++++++++++++++++@@@@++++++++++++++++++++++++++    |\n'
        '|    +++++++++++++++++++++++++@+++@@+++++++++++++++++++++++++    |\n'
        '|    +++++++++++++++++++++++++@++++@+++++++++++++++++++++++++    |\n'
        '|    ++++++++++++++++++++++++++++++@+++++++++++++++++++++++++    |\n'
        '|    +++++++++++++++++++++++++++++@@+++++++++++++++++++++++++    |\n'
        '|    +++++++++++++++++++++++++++@@@++++++++++++++++++++++++++    |\n'
        '|    ++++++++++++++++++++++++++++++@+++++++++++++++++++++++++    |\n'
        '|    ++++++++++++++++++++++++++++++@+++++++++++++++++++++++++    |\n'
        '|    ++++++++++++++++++++++++@@++++@+++++++++++++++++++++++++    |\n'
        '|    +++++++++++++++++++++++++@++++@+++++++++++++++++++++++++    |\n'
        '|    ++++@@@++@@@++@@@+++++++++@@@@++++++++++++++++++++++++++    |\n'
        '|    ++++@@@++@@@++@@@+++++++++++++++++++++++++++++++++++++++    |\n'
        '|    ++++@@@++@@@++@@@+++++++++++++++++++++++++++++++++++++++    |\n'
        '|    @++++++++++++++++++++++++++++++++++++++++++++++++++++++@    |\n'
        '|    @++++++++++++++++++++++++++++++++++++++++++++++++++++++@    |\n'
        '|     @++++++++++++++++++++++++++++++++++++++++++++++++++++@     |\n'
        '|      @@++++++++++++++++++++++++++++++++++++++++++++++++@@      |\n'
        '|                                                                |\n'
        '|                                                                |\n'
        '|                                                                |\n'
        '|                                                                |\n'
        'crc 656441744\n'
    ),
    "font_text.my": 'Myla Test Sans Regular: 176 glyphs, 2048 units to the em\n'
        "'Hello, Myla!' at 16 px: 83.58 by 17.88 px\n"
        'V after A: 9.48 px kerned, 10.67 px not\n'
        'a paragraph at 12 px: 2 lines, 142.73 by 27.21 px\n'
        '                                                            \n'
        '                                                            \n'
        '                                                            \n'
        '                             =-                             \n'
        '  :**.       -**             %#                             \n'
        '  -@@+       #@@             %#                             \n'
        '  -@#%      :@#@             %#                             \n'
        '  -@=@-     +%+@  +-     .+- %#    -+*+-         +-     .+- \n'
        '  -@:%*     %++@  #%     =@: %#   #%*+*@#        #%     =@: \n'
        '  -@:+%.   -@:+@  -@=    #%  %#  =@-   +@-       -@=    #%  \n'
        '  -@:.@=   *# +@   %#   .@=  %#   .    :@=        %#   .@=  \n'
        '  -@: ##  .%= +@   +@:  =@.  %#    .---+@+        +@:  =@.  \n'
        '  -@: -@: =%  +@   .@+  #*   %#  .#@%###@+        .@+  #*   \n'
        '  -@:  %+ #*  +@    #% :@-   %#  #%-   :@+         #% :@-   \n'
        '  -@:  +%:@-  +@    -@:+%    %#  @*    -@+         -@:+%    \n'
        '  -@:  :@*%   +@     %*%+    %#  @*    #@+          %*%+    \n'
        '  -@:   #@+   +@     +%@:    %#  #%-.:#=@#.         +%@:    \n'
        '  -@:   =@.   +@     .@#     %#  .#@@%= +@%.        .@#     \n'
        '                     :@-           ..               :@-     \n'
        '                     *%                             *%      \n'
        '                  .:*@-                          .:*@-      \n'
        '                  +@%=                           +@%=       \n'
        '                   .                              .         \n'
        '5 glyphs drawn, 4 masks rasterised\n',
    "page_scan.my": "threshold 134: 1 outline of 227 pixels, simplified to 4 corners\n"
        "  corner (13, 9), true (14, 9)\n"
        "  corner (88, 14), true (88, 15)\n"
        "  corner (81, 55), true (80, 55)\n"
        "  corner (9, 48), true (9, 47)\n"
        "....................................\n"
        "....................................\n"
        "....................................\n"
        "......#...#.#...#.#......###........\n"
        "......##.##.#...#.#.....#...#.......\n"
        "......#.#.#..#.#..#.....#...#.......\n"
        "......#.#.#...#...#.....#####.......\n"
        "......#...#...#...#.....#...#.......\n"
        "......#...#...#...#.....#...#.......\n"
        "......#...#...#...#####.#...#.......\n"
        "....................................\n"
        "....................................\n"
        "....................................\n"
        "......########################......\n"
        "....................................\n"
        "....................................\n"
        "against the page drawn: PSNR 18.7 dB\n",
    "jpeg_decode.my": 'the arrow: 16x8 rgb\norientation 6, 300x300 dots per inch\n'
        '     .     =    \n           ==.  \n          .===. \n %%%%%%%%%%==== \n'
        ' %%%%%%%%%%==== \n          .===. \n           ==.  \n     .     =.   \n'
        "upright: 8x16, the tip's colour #d5782aff\n        \n   %%   \n   %%   \n"
        '   %%   \n   %%   \n.  %%  .\n   %%   \n   %%   \n   %%   \n   %%   \n'
        '  .%%.  \n========\n.====== \n .====. \n  .==.  \n        \n'
        'cut in the scan: still 16x8, as libjpeg reads it\n'
        'cut before the scan: truncated input\n',
    "image_formats.my": "64x48 rgba: 12288 bytes of samples\n"
        "png     392 bytes (lossless), read as png: the same\n"
        "gif    3054 bytes (lossy), read as gif: not the same\n"
        "tiff   1130 bytes (lossless), read as tiff: the same\n"
        "bmp   12410 bytes (lossless), read as bmp: the same\n"
        "pnm   12355 bytes (lossless), read as pnm: the same\n"
        "qoi    5425 bytes (lossless), read as qoi: the same\n"
        "holiday/IMG_0042.JPG: jpeg\nscan.tiff: tiff\nicon.dib: bmp\nframe.pam: pnm\nnotes.txt: no image format\n"
        "<html>: not an image of this format\nno/such/picture.png: NotFound\n",
    "jpeg_encode.my": "the picture: 64x48 rgb, 9216 bytes of samples\n"
        "quality  50, 4:2:0:   967 bytes, PSNR 26.7 dB\nquality  75, 4:2:0:  1108 bytes, PSNR 28.4 dB\n"
        "quality  90, 4:2:0:  1391 bytes, PSNR 29.8 dB\nquality  90, 4:2:2:  1481 bytes, PSNR 32.5 dB\n"
        "quality  90, 4:4:4:  1728 bytes, PSNR 38.0 dB\ngray at quality 75: 663 bytes, read back as gray\n",
    "text_wrap_unicode.my": "|Größe|\n|matters:|\n|東京は日本|\n|の首都で|\n|す。|\n|Ünïcödé|\n|text,|\n|wrapped|\n"
        "|(politely)|\n|at ten|\n|columns.|\n|New|\n|paragraph!|\n8 9 10 12 13 14 15 16 17 35\n16\n"
        "STRASSE -> strasse / Strasse\nStraße -> strasse / Straße\nstraße -> strasse / Straße\n"
        "ΣΊΣΥΦΟΣ -> σίσυφοσ / Σίσυφος\nσίσυφος -> σίσυφοσ / Σίσυφος\ntrue\n",
    "text_field.my": (
        "line 'Café au ': bytes 0 to 9, baseline 12.67, advance 52.92\n"
        "line 'lait': bytes 9 to 13, baseline 28.77, advance 17.90\n"
        'carets 0:0.0/0 1:10.1/0 2:17.9/0 3:21.8/0 4:21.8/0 5:29.6/0 6:33.5/0 7:41.2/0 8:49.0/0 9:0.0/16 10:3.1/16 11:10.9/16 12:14.0/16 13:17.9/16\n'
        'a click at (2, 5) is offset 0\n'
        'a click at (25, 5) is offset 3\n'
        'a click at (100, 5) is offset 8\n'
        'a click at (8, 30) is offset 11\n'
        'selected: x 21.79, y 0.00, 31.14 by 15.64\n'
        'selected: x 0.00, y 16.10, 3.11 by 15.64\n'
        '\n'
        '                        -------------------------------\n'
        '                        -------------------------------\n'
        '                       .----+=-------------------------\n'
        '     =**+-           -%#---+%=-------------------------\n'
        '    ##-:=%*          *= --=*---------------------------\n'
        '   *#    .#:  :==.  :#*---+*+=-------=**+---+=--=+-----\n'
        '   %:        +#==%: -#*=-##+*%=-----=%**##--%+--=@=----\n'
        '  :@.        =.  ++  *= +%---#*-----+*--=@=-%+--=@=----\n'
        '  :@          :==#*  *= *%+++#%------=+**@=-%+--=@=----\n'
        '  .@:        #*--**  *= *%*****-----+%*++@=-%+--=@=----\n'
        '   #*     *::%   +*  *= *#----------%*--=@=-%+--+@=----\n'
        '   :%+  .*% :%  :%*  *= =%=--*+-----%*--#%=-##--#@=----\n'
        '    :*%%%*   *%#+:%+ *= -+%%%#=-----+%%%+#%=+%%%+@=----\n'
        '                        ---=----------=-------=--------\n'
        '                        -------------------------------\n'
        '                        :::::::::::::::::::::::::::::::\n'
        '  ---#\n'
        '  ---%\n'
        '  -=-%        .\n'
        '  =@=%        @.\n'
        '  =@=%           +:\n'
        '  =@=%.:==.   - :%+:\n'
        '  =@=%*#==%:  @.-%+-\n'
        '  =@=%+.  ++  @. %:\n'
        '  =@=%.:==#*  @. %:\n'
        '  =@=%#*--**  @. %:\n'
        '  =@=%%   +*  @. %:\n'
        '  =@=%%  :%*  @. %-\n'
        '  =@=%*%#+:%+ @. +%*\n'
        '  ---%\n'
        '  ---%\n'
        '  :::*\n'
        "end: 'The quick brown f…', 106.71 px, truncated: true\n"
        "middle: 'The quick…lazy dog', 108.72 px, truncated: true\n"
        "start: '…over the lazy dog', 103.39 px, truncated: true\n"
        'broken: Donau / dampfs / chiff\n'
        'weight 400, italic false: Myla Test Sans Regular (400)\n'
        'weight 700, italic false: Myla Test Sans Bold (700)\n'
        'weight 900, italic true: Myla Test Sans Bold (700)\n'
        "'→' from face 0, glyph 0; 63.67 px wide\n"
    ),
    "calls.my": "12pt bold red\n9pt gray\n12pt black\n[note!]\ntyped q\none / two / three / four\n",
    "nn_xor.my": ("0  dense(4): [2] -> [4], 12 parameters\n1  tanh: [4] -> [4], 0 parameters\n"
                  "2  dense(1): [4] -> [1], 5 parameters\n17 parameters\n"
                  "epoch 20: loss 0.2389\nepoch 40: loss 0.0258\nepoch 60: loss 0.0098\nepoch 80: loss 0.0064\n"
                  "0 xor 0 = 0, should be 0\n0 xor 1 = 1, should be 1\n1 xor 0 = 1, should be 1\n1 xor 1 = 0, should be 0\n"),
    "ui_counter.my": "count 2, 1 pictures\n",
    "ui_todo.my": "3 items, 2 left, 1 pictures\n",
    "ui_converter.my": "100 °C = 212 °F, 1 pictures\n",
    "ui_animation.my": "the ball moved: true, 3 left\n",
    "ui_settings.my": "Ada: dark, notifications on, sounds on at 40 %, text 15 pt, 1 pictures\n",
    "ui_timer.my": "1 s, 0:00.0 left, running false\n",
    "ui_title_bar.my": "maximize\nmove\ntrue\n",
    "ui_notes.my": "Welcome, Ideas, Groceries; 3 saved in 1 write, 0 unsaved\n",
}

# A project example (its own folder with a myla.toml), run with these
# arguments by `myla interp` in its folder -> expected stdout. The i18n example
# (MYLA-1634) in each of its locales and the pseudo-locale.
_I18N_EN_GB = ("English (en-GB)\nCancel | Colour scheme\n"
               "No files deleted; One file deleted; 2 files deleted; 1,234 files deleted\n"
               "Alex invited you to her party; Sam invited you to their party\n"
               "Files report of 25 December 2026 at 21:30: 1,234.6 MB, 3rd place\n"
               "1,234,567.891 | 26% | -CHF\u00a01,234.50\n"
               "Friday, 25 December 2026 | 25/12/2026 | 21:30\n"
               "Alex, Sam and Kim | 3 days ago | tomorrow\n")
_I18N_FR = ("Français (fr)\n"
            "Annuler | Jeu de couleurs\n"
            "Aucun fichier supprimé; Un fichier supprimé; 2 fichiers supprimés; 1\u202f234 fichiers supprimés\n"
            "Alex t’a invité à sa fête; Sam t’a invité à sa fête\n"
            "Rapport des fichiers du 25 décembre 2026 à 21:30\u00a0: 1\u202f234,6 Mo, 3e place\n"
            "1\u202f234\u202f567,891 | 26\u00a0% | -1\u202f234,50\u00a0CHF\n"
            "vendredi 25 décembre 2026 | 25/12/2026 | 21:30\n"
            "Alex, Sam et Kim | il y a 3 jours | demain\n")
PROJECT_RUNS = {
    ("i18n_cli", "--locale", "en-GB"): _I18N_EN_GB,
    ("i18n_cli", "--locale", "en-US"): (
        "American English (en-US)\nCancel | Color scheme\n"
        "No files deleted; One file deleted; 2 files deleted; 1,234 files deleted\n"
        "Alex invited you to her party; Sam invited you to their party\n"
        "Files report of December 25, 2026 at 9:30\u202fPM: 1,234.6 MB, 3rd place\n"
        "1,234,567.891 | 26% | -CHF\u00a01,234.50\n"
        "Friday, December 25, 2026 | 12/25/26 | 9:30\u202fPM\n"
        "Alex, Sam, and Kim | 3 days ago | tomorrow\n"),
    ("i18n_cli", "--locale", "de-CH"): (
        "Deutsch (de-CH)\nAbbrechen | Farbschema\n"
        "Keine Dateien gelöscht; Eine Datei gelöscht; 2 Dateien gelöscht; 1'234 Dateien gelöscht\n"
        "Alex hat dich zu ihrer Party eingeladen; Sam hat dich zur Party eingeladen\n"
        "Bericht der Dateien vom 25. Dezember 2026 um 21:30: 1'234.6 MB, 3. Platz\n"
        "1'234'567.891 | 26% | CHF-1'234.50\n"
        "Freitag, 25. Dezember 2026 | 25.12.26 | 21:30\n"
        "Alex, Sam und Kim | vor 3 Tagen | morgen\n"),
    ("i18n_cli", "--locale", "qps"): (
        "[Éñĝĺíšĥ (qps)···]\n[Çáñçéĺ···] | [Çöĺöüř šçĥémé·····]\n"
        "[Ñö fíĺéš ďéĺéťéď······]; [Öñé fíĺé ďéĺéťéď······]; [2 fíĺéš ďéĺéťéď·····]; [1,234 fíĺéš ďéĺéťéď·····]\n"
        "[Alex íñvíťéď ýöü ťö ĥéř pářťý········]; [Sam íñvíťéď ýöü ťö ťĥéíř pářťý·········]\n"
        "[Fíĺéš řépöřť öf 25 December 2026 at 21:30: 1,234.6 MB, 3řď pĺáçé·········]\n"
        "1,234,567.891 | 26% | -CHF\u00a01,234.50\n"
        "Friday, 25 December 2026 | 25/12/2026 | 21:30\n"
        "Alex, Sam and Kim | 3 days ago | tomorrow\n"),
    ("i18n_cli", "--locale", "fr"): _I18N_FR,
    ("i18n_cli", "--locale", "fr-CH"): (
        "Français de Suisse (fr-CH)\n"
        "Annuler | Jeu de couleurs\n"
        "Aucun fichier supprimé; Un fichier supprimé; 2 fichiers supprimés; 1'234 fichiers supprimés\n"
        "Alex t’a invité à sa fête; Sam t’a invité à sa fête\n"
        "Rapport des fichiers du 25 décembre 2026 à 21:30\u00a0: 1'234,6 Mo, 3e place\n"
        "1'234'567,891 | 26% | -1'234.50\u00a0CHF\n"
        "vendredi, 25 décembre 2026 | 25.12.26 | 21:30\n"
        "Alex, Sam et Kim | il y a 3 jours | demain\n"),
    ("i18n_cli", "--locale", "it"): (
        "Italiano (it)\n"
        "Annulla | Combinazione di colori\n"
        "Nessun file eliminato; Un file eliminato; 2 file eliminati; 1234 file eliminati\n"
        "Alex ti ha invitato alla sua festa; Sam ti ha invitato alla sua festa\n"
        "Rapporto dei file del 25 dicembre 2026 alle ore 21:30: 1234,6 MB, 3º posto\n"
        "1.234.567,891 | 26% | -1234,50\u00a0CHF\n"
        "venerdì 25 dicembre 2026 | 25/12/26 | 21:30\n"
        "Alex, Sam e Kim | 3 giorni fa | domani\n"),
    ("i18n_cli", "--locale", "it-CH"): (
        "Italiano della Svizzera (it-CH)\n"
        "Annulla | Combinazione di colori\n"
        "Nessun file eliminato; Un file eliminato; 2 file eliminati; 1234 file eliminati\n"
        "Alex ti ha invitato alla sua festa; Sam ti ha invitato alla sua festa\n"
        "Rapporto dei file del 25 dicembre 2026 alle ore 21:30: 1234.6 MB, 3º posto\n"
        "1'234'567.891 | 26% | CHF-1234.50\n"
        "venerdì, 25 dicembre 2026 | 25.12.26 | 21:30\n"
        "Alex, Sam e Kim | 3 giorni fa | domani\n"),
    ("i18n_cli", "--locale", "vi"): (
        "Tiếng Việt (vi)\n"
        "Hủy | Bảng phối màu\n"
        "Không có tệp nào bị xóa; Đã xóa 1 tệp; Đã xóa 2 tệp; Đã xóa 1.234 tệp\n"
        "Alex đã mời bạn đến bữa tiệc của mình; Sam đã mời bạn đến bữa tiệc của mình\n"
        "Báo cáo tệp lúc 21:30 25 tháng 12, 2026: 1.234,6 MB, hạng 3\n"
        "1.234.567,891 | 26% | -1.234,50\u00a0CHF\n"
        "Thứ Sáu, 25 tháng 12, 2026 | 25/12/26 | 21:30\n"
        "Alex, Sam và Kim | 3 ngày trước | Ngày mai\n"),
    # a region without a catalog of its own takes its language's; a language
    # none ships, the reference
    ("i18n_cli", "--locale", "fr-BE"): _I18N_FR,
    ("i18n_cli", "--locale", "pl"): _I18N_EN_GB,
}


def run_project(name: str, args: list[str], env: dict | None = None) -> str:
    """What `myla interp args` prints in the project folder `name`."""
    proc = subprocess.run([selfhost_tool("main"), "interp", "--stdlib", STDLIB_ROOT, *args],
                          capture_output=True, text=True, cwd=os.path.join(EXAMPLES_DIR, name), env=env)
    assert (proc.stderr, proc.returncode) == ("", 0), f"myla interp in {name} failed ({proc.returncode}):\n{proc.stderr}"
    return proc.stdout


def run_file(path: str) -> str:
    """What `myla interp path` prints; it must succeed without diagnostics."""
    out, err, code = selfhost_run(path)
    assert (err, code) == ("", 0), f"myla interp {os.path.basename(path)} failed ({code}):\n{err}"
    return out


def _example_files() -> set[str]:
    return {f for f in os.listdir(EXAMPLES_DIR) if f.endswith(".my")}


class TestExamplesRun(unittest.TestCase):
    def test_every_example_has_expected_output(self):
        # Convention: every example is pinned by its expected stdout here, so a
        # new feature example can't land without run coverage.
        missing = _example_files() - set(EXPECTED)
        self.assertFalse(missing, f"examples without expected output: {sorted(missing)}")

    def test_no_stale_expectations(self):
        stale = set(EXPECTED) - _example_files()
        self.assertFalse(stale, f"expected output for missing examples: {sorted(stale)}")


def _make(name: str, expected: str):
    def test(self):
        path = os.path.join(EXAMPLES_DIR, name)
        self.assertTrue(os.path.exists(path), f"missing example {name}")
        self.assertEqual(run_file(path), expected)
    return test


for _name, _expected in EXPECTED.items():
    setattr(TestExamplesRun, f"test_{_name.replace('.', '_')}", _make(_name, _expected))


class TestProjectExamplesRun(unittest.TestCase):
    """The project examples' pinned runs (PROJECT_RUNS)."""

    def test_system_locale(self):
        # without --locale the program takes the system's: LANG, and
        # MYLA_LOCALE over it
        env = {k: v for k, v in os.environ.items() if not k.startswith(("LC_", "LANG", "MYLA_LOCALE"))}
        env["LANG"] = "de_CH.UTF-8"
        self.assertEqual(run_project("i18n_cli", [], env), PROJECT_RUNS[("i18n_cli", "--locale", "de-CH")])
        env["MYLA_LOCALE"] = "en-US"
        self.assertEqual(run_project("i18n_cli", [], env), PROJECT_RUNS[("i18n_cli", "--locale", "en-US")])


def _make_project(key: tuple, expected: str):
    def test(self):
        self.assertEqual(run_project(key[0], list(key[1:])), expected)
    return test


for _key, _expected in PROJECT_RUNS.items():
    setattr(TestProjectExamplesRun, "test_" + "_".join(_key).replace("-", "_").replace(".", "_"),
            _make_project(_key, _expected))


if __name__ == "__main__":
    unittest.main()
