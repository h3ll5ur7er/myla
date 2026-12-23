# std.term

What a program in a terminal needs beyond `print`: colours and bold text, the width of the window, single key presses without Enter, moving the cursor, and a line the user can edit with a history.

```myla
import std.term as term
from std.term import Color, Stream

fun main() {
    let warning = term.style().fg(Color.Yellow).bold()
    if term.colors(Stream.Stdout) {
        print(warning.paint("careful"))
    } else {
        print("careful")
    }
}
// output:
// careful
```

It works on Linux and Windows. On WebAssembly nothing is a terminal.

[TOC]

## Is it a terminal?

The output of a program may go to a file or another program. Colours would be garbage there, so ask first.

| Function | Gives |
| --- | --- |
| `colors(s: Stream) -> bool` | whether to write colours: it is a terminal, and the user hasn't switched them off (`NO_COLOR` is set, or `TERM` is `dumb`) |
| `is_tty(s: Stream) -> bool` | whether it is a terminal |
| `size() -> Option<(int, int)>` | columns and rows of the window; `None` without a terminal |
| `size_of(s: Stream) -> Option<(int, int)>` | the same for one stream |
| `enable_ansi(s: Stream) -> bool` | switches on colours and cursor moves in a Windows console; `colors` does it for you |

A `Stream` is `Stdin`, `Stdout` or `Stderr`.

## Colours and styles

Start with `style()`, add what you want, and `paint` a text:

| Function or method | Gives |
| --- | --- |
| `style() -> Style` | a plain style |
| `fg(c: Color)`, `bg(c: Color)` | with this text colour, this background |
| `bold()`, `dim()`, `italic()`, `underline()`, `reverse()`, `strike()` | with this look; `reverse` swaps text and background |
| `paint(text: str) -> str` | the text in this style |
| `colored(text: str, c: Color) -> str` | short for `style().fg(c).paint(text)` |
| `sgr() -> str`, `reset() -> str` | only the codes that switch the style on, and back to plain |
| `is_plain() -> bool`, `with(a: int) -> Style` | whether nothing is added; adds a style code by its number |

`Color` has `Default`, `Black`, `Red`, `Green`, `Yellow`, `Blue`, `Magenta`, `Cyan`, `White`, and brighter ones: `BrightBlack`, `BrightRed`, `BrightGreen`, `BrightYellow`, `BrightBlue`, `BrightMagenta`, `BrightCyan`, `BrightWhite`. `Rgb(r, g, b)` is any colour with parts from 0 to 255, `Index(n)` one of the terminal's 256.

A coloured text contains codes that nobody sees. To line up columns, count what is seen:

```myla
import std.term as term
from std.term import Color

fun main() {
    let text = term.colored("ok", Color.Green)
    print(text.len())
    print(term.width(text))
    print(term.width("日本"))
    print(term.strip(text))
}
// output:
// 11
// 2
// 4
// ok
```

| Function | Gives |
| --- | --- |
| `width(s: str) -> int`, `char_width(c: char) -> int` | the columns it takes: 2 for Chinese or Japanese characters and emoji |
| `strip(s: str) -> str` | the text without colours and other codes |

For rare characters, the functions of the same name in [[Language/Standard-library/Unicode]] are more exact.

## Cursor and screen

These functions give a code as a text. Write it with `io.write(1, code)` from [[Language/Standard-library/Io]], which adds no line break:

| Function | Does |
| --- | --- |
| `clear_screen()`, `clear_line()`, `clear_to_end()` | clears everything, the line, from the cursor on |
| `move_to(row: int, col: int)` | puts the cursor there; `1, 1` is the top left |
| `cursor_up(n)`, `cursor_down(n)`, `cursor_left(n)`, `cursor_right(n)` | moves it |
| `cursor_column(col: int)` | moves it within the line |
| `hide_cursor()`, `show_cursor()` | hides and shows it |

## Single keys

Normally a program gets a line when the user presses Enter. In *raw mode* it gets each key at once, and nothing is shown by itself. Switch it off again with `defer`:

```myla fragment
import std.term as term
from std.term import Key, TermError

fun wait_for_q() -> Result<(), TermError> {
    let raw = term.raw_mode()?
    defer { let _ = raw.restore() }
    var keys = term.key_reader()
    while let Some(key) = keys.next()? {
        match key {
            Key.Up => print("up")
            Key.Char('q') => { return Ok(()) }
            Key.Ctrl('c') => { return Ok(()) }
            _ => {}
        }
    }
    return Ok(())
}
```

| Function or method | Does |
| --- | --- |
| `raw_mode() -> Result<RawMode, TermError>` | switches raw mode on |
| `restore() -> Result<(), TermError>` | on a `RawMode`: puts the terminal back |
| `key_reader() -> KeyReader` | reads keys |
| `next() -> Result<Option<Key>, TermError>` | waits for the next key; `None` at the end of the input |
| `cbreak_mode() -> Result<RawMode, TermError>` | single keys too, but they are shown, and Ctrl+C still ends the program |
| `parse_key(s: str) -> Option<(Key, int)>` | the first key in a text of codes, and how many bytes it takes |

A `Key` is one of:

- `Char(c)`, a character; `Ctrl(c)` and `Alt(c)`, one with that key held: `Ctrl('c')`.
- `Enter`, `Tab`, `Backspace`, `Escape`, `Insert`, `Delete`, `Up`, `Down`, `Left`, `Right`, `Home`, `End`, `PageUp`, `PageDown`.
- `F(n)`, a function key; `Unknown(s)`, codes that mean none of these.

The terminal is also put back when the program ends by `exit`, a runtime error or a signal.

## Let the user edit a line

An `Editor` reads a line with everything a shell offers: arrow keys, deleting words, and Up for earlier lines.

```myla fragment
import std.term as term

fun main() {
    var editor = term.editor(term.Stream.Stdout)
    while let Ok(Some(line)) = editor.read_line("> ") {
        editor.add_history(line)
        print(f"you typed {line}")
    }
}
```

| Function or method | Does |
| --- | --- |
| `editor(out: Stream) -> Editor` | an editor that shows the line on `out` |
| `read_line(prompt: str) -> Result<Option<str>, TermError>` | one line; `None` for Ctrl+D, the error `Interrupted` for Ctrl+C |
| `add_history(line: str)` | makes the line available with Up |

To build an editor of your own, use the part without input and output. A `LineEdit` takes keys and tells what to show:

| Function or method | Does |
| --- | --- |
| `line_edit(history: int) -> LineEdit` | an empty line; `history` is the number of earlier lines |
| `apply(k: Key, history: [str]) -> EditStep` | applies a key. The result is `Editing`, `Accept` (Enter), `EndOfInput` (Ctrl+D on an empty line) or `Cancel` (Ctrl+C) |
| `text() -> str`, `cursor` | the line so far; where the cursor is |
| `render(prompt: str, cols: int) -> str` | the codes that show it in a window `cols` wide |

## Errors

A `TermError` is `NotATerminal`, `Unsupported` (WebAssembly), `Interrupted` (Ctrl+C while a line was edited) or `Other(code)`. `message()` says it in words.

## Pitfalls

- **Colours in a file**: ask `term.colors(Stdout)` first, so that `myla run app.my > out.txt` gets plain text.
- **Always `restore()` raw mode**, with `defer` directly after switching it on. Otherwise the terminal shows no input after your program.
- **In raw mode Ctrl+C is only a key.** Handle it, or the user can't stop the program.
- **Coloured text has more bytes than it shows.** Use `width`.

## See also

[[Language/Standard-library/Io]], [[Language/Standard-library/Signal]], [[Language/Standard-library/Unicode]].
