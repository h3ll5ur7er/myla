# std.term

The terminal: whether a standard stream is one, its size, raw mode, styles and colours, the escape sequences that move the cursor, keys, and a line editor ([[MYLA-350]]). Nothing here is an `ioctl` or a termios byte: those are the platform's, so a port to another system changes the platform layer only ([[#porting-to-another-system]]): on Windows the terminal is the console ([[MYLA-707]]). On wasm32 nothing is a terminal, the size is `None` and raw mode is `Unsupported`.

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
| `enum TermError { NotATerminal, Unsupported, Interrupted, Other(int) }` | Why the terminal can't: not a terminal, a target without them, Ctrl-C while a line was edited, another cause. `Eq`, `message()`, `Format` (D168) |

## Raw mode and keys

`raw_mode()` puts the terminal on the standard input in raw mode: each key comes as it is typed, not echoed, Ctrl-C and Ctrl-Z as keys rather than signals, special keys as their escape sequences. Output is unchanged, so `"\n"` still starts a line. It gives a `RawMode` whose `restore()` puts the terminal back as it was; restore it with `defer`, so every way out does.

The terminal is put back however the program ends, too (D187, [[MYLA-426]]): entering raw mode registers an exit hook with the runtime (`__term_raw` keeps the mode it found), which puts that mode back on every end of the program, a return from `main`, `exit`, a panic, any other runtime error, a stack overflow or a failed task, interpreted and natively, where a `defer` doesn't run (D135). `restore()` (any `__term_set` back to that mode) removes the hook. Raw mode entered again while it is on keeps the first mode, so a nested `raw_mode` and its `restore` leave the outer one's hook in place. A signal doesn't leave the terminal raw either (D192, [[MYLA-548]]): while it is raw, the runtime catches a hang-up, an interrupt, a quit and a request to terminate (SIGHUP, SIGINT, SIGQUIT, SIGTERM) whose default would end the program, puts the mode back as the hook does and ends the program as the signal would have (the parent sees it killed by that signal; a quit's core dump as the system's limit allows), interpreted and natively. A signal the program ignores (a `nohup`'s hang-up) stays ignored, and one std.signal listens for goes to the listener (when the listener lets go, raw mode's handler is back); raw mode left, all four are as they were. Before, such a death left the terminal raw. In raw mode Ctrl-C is a key, not SIGINT, so these come from outside: `kill`, a closed terminal. SIGKILL can't be caught and still leaves the terminal raw, as do the signals that aren't the four (SIGUSR1, SIGALRM: rare for a terminal program). On Windows the console's control events take their place ([[#porting-to-another-system]]): while the console is raw and nobody listens, a Ctrl-Break, a closed console, a logoff or a shutdown puts the mode back before Windows' default ends the program (`STATUS_CONTROL_C_EXIT`); `TerminateProcess` leaves it raw, as SIGKILL does.

| Item | Meaning |
| --- | --- |
| `raw_mode() -> Result<RawMode, TermError>` | Raw mode on the input: `NotATerminal` when it isn't one |
| `cbreak_mode() -> Result<RawMode, TermError>` | A key at a time, as raw mode has it, but echoed, with Ctrl-C and Ctrl-Z still signals and the line ends as they were ([[MYLA-548]]): what a program keeps while it is busy, so what is typed meanwhile waits whole for it, where the terminal's own line editing keeps 4,095 bytes of a line and drops the rest (`myla repl` between lines). A read of the input gets the keys as typed, without that editing. It ends with the program, signals included, as raw mode does; a `raw_mode` inside it restores to it |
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
| `width(s) -> int`, `char_width(c) -> int` | The columns a text takes, escapes left out: two for a wide (East Asian) character or an emoji, none for a combining mark or a control character. A hand list of ranges, which differs from the Unicode data on some characters (Hangul vowels and final consonants, combining marks outside U+0300 to U+036F, emoji outside U+1F300 to U+1F64F): `std.unicode`'s `width` and `char_width` follow the data ([[Language/Standard-library/Unicode]], D348) |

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

`LineEdit`'s `insert`, `delete_back`, `delete_here` and `go_history` are the steps of `apply`, public only because a method can't be private yet ([[MYLA-433]]); a program has no need of them.

## Primitives

The module rests on these ([[MYLA-350]]), each a function of `std.rt` over `std.platform`'s of the same name, and in the interpreter the host's own. Each sets `__io_errno()`, 0 on success, to a cause code of std.ioerror's (D209): NOT_A_TERMINAL (35) for a descriptor that isn't a terminal, BAD_HANDLE (34) for a negative one, UNSUPPORTED (9) on wasm32. The tables below name the system's errors, which the platform module maps.

| Primitive | x86-64 and aarch64 Linux | Windows ([[MYLA-707]]) | wasm32 |
| --- | --- | --- | --- |
| `__term_is_tty(fd) -> int` | 1 when `ioctl(TCGETS)` works, else 0 | 1 when `GetConsoleMode` works on the handle | 0 |
| `__term_size(fd) -> int` | `ioctl(TIOCGWINSZ)`: the columns times 65536 plus the rows, or -1 | `GetConsoleScreenBufferInfo`'s window; the input's of `CONOUT$` | -1, ENOSYS |
| `__term_get(fd) -> str` | `ioctl(TCGETS)`: the kernel's `struct termios`, 36 bytes, `""` on an error | The handle's console mode, 4 bytes | `""`, ENOSYS |
| `__term_set(fd, mode: str) -> int` | `ioctl(TCSETS)` with what `__term_get` gave; EINVAL for another size. The mode the exit hook keeps for `fd` set again removes the hook | `SetConsoleMode`; the rest as on Linux | -1, ENOSYS |
| `__term_raw(fd) -> int` | The mode now without ECHO, ICANON, ISIG, IEXTEN, ICRNL, IXON, BRKINT, INPCK, ISTRIP, with CS8, VMIN 1 and VTIME 0; OPOST kept. The mode before it is kept for the exit hook, unless the hook keeps one already (D187), and the signals' handlers set (D192) | Without `ENABLE_LINE_INPUT`, `ENABLE_ECHO_INPUT`, `ENABLE_PROCESSED_INPUT`, with `ENABLE_VIRTUAL_TERMINAL_INPUT` (without it on a console that has none); the hook and the control handler as on Linux | -1, ENOSYS |
| `__term_cbreak(fd) -> int` | The mode now without ICANON, with VMIN 1 and VTIME 0, the rest kept ([[MYLA-548]]); the exit hook and the handlers as for `__term_raw` | Without `ENABLE_LINE_INPUT` and `ENABLE_ECHO_INPUT` (no echo: Windows echoes only a line it edits), with `ENABLE_VIRTUAL_TERMINAL_INPUT` | -1, ENOSYS |
| `__term_vt(fd) -> int` | 0 for a terminal (Linux's always interprets escapes), else -1 | `ENABLE_VIRTUAL_TERMINAL_PROCESSING` set on a screen buffer (the first one's mode before kept, put back at the exit); 0 for the console's input, which nothing is written to | -1, ENOSYS |

## Porting to another system

A port gives `std.platform`'s terminal functions again: `term_is_tty(fd)`, `term_size(fd)`, `term_get_mode(fd, buf)`, `term_set_mode(fd, mode)`, `term_make_raw(fd)`, `term_make_cbreak(fd)` and `term_enable_vt(fd)`, each 0 or more or minus a cause code ([[Language/Targets#the-terminal-and-signals-on-another-system]]), and `raw_signals(on)` with its handler `raw_signal(sig)` (D192), which the code generator names `__on_raw_signal` in every program: the handler puts the exit hook's mode back without allocating and ends the program as the signal would. `std.term` and `std.rt` stay as they are. Windows' (`platform_windows.my`, over the console API, [[MYLA-707]]):

- **Streams.** `fd` 0 to 2 are `GetStdHandle(STD_INPUT_HANDLE)`, `STD_OUTPUT_HANDLE` and `STD_ERROR_HANDLE`. `term_is_tty` is whether `GetConsoleMode` succeeds on the handle; a redirected stream is a file or a pipe and gives NOT_A_TERMINAL elsewhere.
- **Size.** `term_size` is `GetConsoleScreenBufferInfo`'s window, `srWindow.Right - srWindow.Left + 1` columns by `srWindow.Bottom - srWindow.Top + 1` rows (not the buffer's size), packed as `cols << 16 | rows`. The console's input has no screen buffer of its own: its size is that of the active one, `CONOUT$` opened for it, as Linux gives a terminal's size on each of its descriptors.
- **Mode.** `term_get_mode` writes the handle's console mode (`GetConsoleMode`, a 32-bit word) into the block, and `term_set_mode` gives it back (`SetConsoleMode`). The block is the port's own: `std.term` keeps it and hands it back unread. Raw mode is the input's, so restoring it leaves the output's escape sequences on.
- **Raw mode.** `term_make_raw` clears `ENABLE_LINE_INPUT`, `ENABLE_ECHO_INPUT` and `ENABLE_PROCESSED_INPUT` (so Ctrl-C is a key, as without ISIG, and Enter a CR) and sets `ENABLE_VIRTUAL_TERMINAL_INPUT`, so the arrows and the other special keys arrive as the same escape sequences `parse_key` decodes (a console that refuses it is set without). `term_make_cbreak` clears line input and echo: Windows echoes only a line it edits, so a key at a time comes unechoed there. The input is read as UTF-8 bytes (the console's input code page 65001), through `__read` as on Linux.
- **Escape sequences.** `term_enable_vt` sets `ENABLE_VIRTUAL_TERMINAL_PROCESSING` on the screen buffer's mode: 0 when the console accepts it, NOT_A_TERMINAL for a handle that isn't a console, 0 for the console's input (its mode's bits mean other things). Without it a Windows console prints the escapes, which is why `colors` asks first. The first screen buffer it changes and the mode it had are put back at the program's exit, with the code pages (D215).
- **Signals in raw mode (D192).** The console's control handler (the runtime's `__win_on_ctrl`, [[Language/Standard-library/Signal#porting-to-another-system]]) is added once raw mode begins; while the exit hook holds a mode and nobody listens, it calls `raw_signal` on the event's own thread (no state block there: it allocates nothing), which puts the mode back with the code pages and the output mode, and passes the event on, so that Windows' default ends the program. Raw mode left, the hook is empty and the handler passes the event on at once.
- **Errors.** `ERROR_INVALID_HANDLE` maps to the cause BAD_HANDLE, a handle that isn't a console to NOT_A_TERMINAL; another code to OTHER plus it (D209).
