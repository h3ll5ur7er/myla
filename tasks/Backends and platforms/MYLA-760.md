---
id: MYLA-760
title: "A key at a time on Windows' console: Enter is a CR, where Linux gives a LF"
type: bug
status: done
priority: low
labels: [platforms, windows]
---
Found with [[MYLA-734]]. On Linux `cbreak_mode` (std.term, a key at a time, what `myla repl` keeps while an input runs) clears only `ICANON`, so the terminal still reads Enter's CR as a LF (`ICRNL`); on Windows it is the console's input without `ENABLE_LINE_INPUT` and `ENABLE_ECHO_INPUT` (D231), whose Enter is the CR alone. [[MYLA-734]] gives a cooked read's CR LF as `\n`, but not a read in this mode, so a program that reads a line (`read_line`) while the console takes keys one at a time waits on Windows for a `\n` that doesn't come: a program the REPL runs that reads its input, for one.

Reproduction (Windows only: under Wine the pseudo-terminal's own `ICRNL` makes the CR a LF before Wine's console sees it, so it prints Linux's line there too):

```myla fragment
import std.term as term
import std.io as io

fun main() {
    let m = term.cbreak_mode()
    print("ready")
    var input = io.fd_stream(0)
    match input.read(16) {
        Ok(b) => {
            var s = ""
            for c in b { s = s + f" {c}" }
            print(s)
        }
        Err(e) => print(f"error {e}")
    }
}
```

`hi` and Enter typed after `ready`: Linux prints ` 104 105 10`; Windows' console is expected to give ` 104 105 13` (to be confirmed on [[MYLA-708]]'s runner).

- [x] What Windows' console gives in this mode, on the runner (a case of `RUNNER_CASES`) *(passed on CI's native Windows runner, run 46864869789; ticked at the board audit of 2026-12-03)*
- [x] If it is the CR: std.platform's `read` of the console with processed input and without line input gives a CR as `\n`, as `ICRNL` does (raw mode, which clears processed input too, keeps it: std.term's `Key.Enter`)

## Evidence

(lane N, round 8 wave 2, 2026-12-02)

- **Fix** (`lib/std/platform_windows.my`, `read`): a read of a standard stream that is the console in a key-at-a-time mode (`key_at_a_time`: ENABLE_PROCESSED_INPUT without ENABLE_LINE_INPUT, std.term's cbreak mode) gives each CR as `\n`, as Linux's ICRNL; raw mode (no processed input) keeps the CR for `Key.Enter`; the CR is looked for first (`first_cr`), so the console's mode is asked only for a read that holds one. `key_at_a_time`'s cases: `myla test lib/std/platform_windows.my --stdlib lib --target x86_64-windows --only key_at_a_time` 6/6.
- **Under Wine, made to show the console's CR**: the task's note holds (the pseudo-terminal's ICRNL makes Enter a LF before Wine's console sees it), but with ICRNL cleared on the pty after the program is in cbreak mode, Wine's console hands the program the CR. `test_windows.Console.test_enter_a_key_at_a_time` does that: before the fix it read `read 104 105 13`, after `read 104 105 10`. The whole `test_windows` suite passes under Wine (`scripts/test-target.py x86_64-windows test_windows`, 169 s).
- **Windows itself**: a runner case, `terminal/13-cbreak` (RUNNER_CASES: `h`, `i`, Enter typed into a real console with WriteConsoleInputW), expects `cbreak line 0 processed 1` / `read 104 105 10`. Under Wine the runner skips its console cases (they need Windows' Python); it runs on CI's `windows` job. The first box (what Windows' console gives without the fix) is answered by Wine's console with the pty's ICRNL off (the CR); the runner case confirms the fixed behaviour on Windows on its first run.

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).
