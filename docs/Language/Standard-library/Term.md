# std.term

What a program in a terminal needs beyond `print`: colours and bold text, the width of the window, single key presses without Enter, moving the cursor, and a line the user can edit with a history.

It works on Linux and Windows. On WebAssembly nothing is a terminal and raw mode is `Unsupported`.

[TOC]

## Streams and size

| Item | Meaning |
| --- | --- |
| `enum Stream { Stdin, Stdout, Stderr }` | A standard stream. `Eq`, `Hash` |
| `is_tty(s: Stream) -> bool` | Whether `s` is a terminal |
| `size() -> Option<(int, int)>` | The terminal's columns and rows: the standard output's, else the standard error's, else the input's; `None` when none is a terminal (or it doesn't know its size) |
| `size_of(s: Stream) -> Option<(int, int)>` | The columns and rows of the terminal `s` is |
| `enable_ansi(s: Stream) -> bool` | Escape sequences written to `s` interpreted from now on: the system asked to where it must be (a Windows console); false when `s` isn't a terminal |
| `colors(s: Stream) -> bool` | Whether `s` should get colours: a terminal (`enable_ansi`), `TERM` not `dumb`, `NO_COLOR` unset or empty |
| `enum TermError { NotATerminal, Unsupported, Interrupted, Other(int) }` | Why the terminal can't: not a terminal, a target without them, Ctrl-C while a line was edited, another cause. `Eq`, `message()`, `Format` |

## Raw mode and keys

`raw_mode()` puts the terminal on the standard input in raw mode: each key comes as it is typed, not echoed, Ctrl-C and Ctrl-Z as keys rather than signals, special keys as their escape sequences. Output is unchanged, so `"\n"` still starts a line. It gives a `RawMode` whose `restore()` puts the terminal back as it was; restore it with `defer`, so every way out does.

The terminal is also put back when the program ends in another way: by `exit`, a runtime error or Ctrl+C sent from outside.

| Item | Meaning |
| --- | --- |
| `raw_mode() -> Result<RawMode, TermError>` | Raw mode on the input: `NotATerminal` when it isn't one |
| `cbreak_mode() -> Result<RawMode, TermError>` | A key at a time, as raw mode has it, but echoed, with Ctrl-C and Ctrl-Z still signals and the line ends as they were: what a program keeps while it is busy, so what is typed meanwhile waits whole for it, where the terminal's own line editing keeps 4,095 bytes of a line and drops the rest (`myla repl` between lines). A read of the input gets the keys as typed, without that editing. It ends with the program, signals included, as raw mode does; a `raw_mode` inside it restores to it |
| `RawMode`: `restore() -> Result<(), TermError>` | The mode from before `raw_mode` |
| `enum Key { Char(char), Ctrl(char), Alt(char), Enter, Tab, Backspace, Escape, Up, Down, Left, Right, Home, End, PageUp, PageDown, Insert, Delete, F(int), Unknown(str) }` | A key. `Ctrl('c')` is Ctrl-C; `Alt(c)` is ESC and a character; an arrow with a modifier is the arrow. `Eq`, `Hash` |
| `parse_key(s: str) -> Option<(Key, int)>` | The first key in the bytes `s` and how many bytes it takes; `None` when `s` is the start of one cut short (an escape sequence, a character's UTF-8) |
| `key_reader() -> KeyReader`; `KeyReader`: `next() -> Result<Option<Key>, TermError>` | The keys typed on the input, waiting for each; `None` at the input's end. A lone ESC is `Escape` once 50 ms pass without the rest of a sequence |

```myla fragment
let raw = term.raw_mode()?
defer {
    let r = raw.restore()
}
var keys = term.key_reader()
while let Ok(Some(k)) = keys.next() {
    if k == Key.Ctrl('c') || k == Key.Char('q') {
        break
    }
}
```

## Styles and colours

| Item | Meaning |
| --- | --- |
| `enum Color { Default, Black, Red, Green, Yellow, Blue, Magenta, Cyan, White, BrightBlack, …, BrightWhite, Index(int), Rgb(int, int, int) }` | The terminal's own, the 16 named ones, the 256 of the extended palette, or 24-bit. `Eq`, `Hash` |
| `style() -> Style` | The plain style |
| `Style`: `fg(c)`, `bg(c)`, `bold()`, `dim()`, `italic()`, `underline()`, `reverse()`, `strike()` | A new style with that added |
| `Style`: `sgr() -> str`, `paint(text) -> str`, `is_plain()` | Its escape sequence (SGR, `""` for the plain style); `text` between it and the reset |
| `colored(text, c)`, `reset()` | `style().fg(c).paint(text)`; the sequence back to the plain style |
| `strip(s) -> str` | `s` without its escape sequences: CSI (styles, cursor moves), OSC (titles, links), the two-byte ones |
| `width(s) -> int`, `char_width(c) -> int` | The columns a text takes, escapes left out: two for a wide (East Asian) character or an emoji, none for a combining mark or a control character. A hand list of ranges, which differs from the Unicode data on some characters (Hangul vowels and final consonants, combining marks outside U+0300 to U+036F, emoji outside U+1F300 to U+1F64F): `std.unicode`'s `width` and `char_width` follow the data ([[Language/Standard-library/Unicode]]) |

Write styles only where `colors(stream)` says so; `paint` doesn't ask.

```myla
import std.term as term
from std.term import Color, Key, Stream

fun main() {
    let warn = term.style().fg(Color.Yellow).bold()
    let text = warn.paint("careful") + " 日本"
    print(f"{term.strip(text)}: {term.width(text)} columns, {text.len()} bytes")
    print(f"colours on stdout: {term.colors(Stream.Stdout)}")
    match term.parse_key("\u{1b}[A") {
        Some((k, n)) => print(f"{n} bytes, up: {k == Key.Up}")
        None => print("cut short")
    }
}
// output:
// careful 日本: 12 columns, 25 bytes
// colours on stdout: false
// 3 bytes, up: true
```

## The cursor and the screen

`cursor_up(n)`, `cursor_down(n)`, `cursor_right(n)`, `cursor_left(n)` (`""` for `n <= 0`), `cursor_column(col)`, `move_to(row, col)` (1, 1 the top left), `clear_screen()`, `clear_line()`, `clear_to_end()`, `hide_cursor()` and `show_cursor()` give the escape sequences; write them yourself.

## Editing a line

A `LineEdit` is a line being edited, a value with no input or output, so it is tested without a terminal. An `Editor` reads lines with it from a terminal, which is what `myla repl` does there.

| Item | Meaning |
| --- | --- |
| `line_edit(history: int) -> LineEdit` | An empty line, with a history of `history` lines behind it |
| `LineEdit`: `apply(k, history) -> EditStep`, `text()`, `render(prompt, cols) -> str` | The key applied: typing inserts at the cursor; Left, Right, Home, End (and Ctrl-B, F, A, E; Alt-B, F a word) move; Backspace, Delete, Ctrl-K (to the end), Ctrl-U (to the start), Ctrl-W (a word) delete; Up and Down (Ctrl-P, N) go through the history; Tab inserts four spaces. `render` redraws it on one row, scrolling sideways to keep the cursor in view |
| `enum EditStep { Editing, Accept, EndOfInput, Cancel }` | What the key did: Enter accepts, Ctrl-D on an empty line ends the input (else it deletes), Ctrl-C cancels |
| `editor(out: Stream) -> Editor` | An editor drawing on `out` |
| `Editor`: `read_line(prompt) -> Result<Option<str>, TermError>`, `add_history(line)` | A line read in raw mode, restored before it returns: `None` at the input's end, `Interrupted` for Ctrl-C; a line added to the history (not a blank one, nor the last again) |

## Pitfalls

- **Colours in a file**: ask `term.colors(Stdout)` first, so that `myla run app.my > out.txt` gets plain text.
- **Always `restore()` raw mode**, with `defer` directly after switching it on. Otherwise the terminal shows no input after your program.
- **In raw mode Ctrl+C is only a key.** Handle it, or the user can't stop the program.
- **Coloured text has more bytes than it shows.** `width(s)` counts what is seen.

## See also

[[Language/Standard-library/Io]], [[Language/Standard-library/Signal]], [[Language/Standard-library/Unicode]].
