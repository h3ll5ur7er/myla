# Files and the command line

Lesson 19 of the [[Tutorial]].

Until now everything a program knew stood in its code. Real programs read files, take arguments, and ask questions. All of this can fail, so the results come as `Result` values ([[Tutorial/Missing-values-and-errors]]).

## Writing and reading a file

```myla
import std.fs as fs

fun main() {
    match fs.write_to_file("notes.txt", "milk\nbread\ntea\n") {
        Ok(()) => print("saved")
        Err(e) => print(f"could not save: {e}")
    }

    match fs.read_to_string("notes.txt") {
        Ok(text) => {
            for line in text.lines() { print(f"- {line}") }
        }
        Err(e) => print(f"could not read: {e}")
    }

    match fs.read_to_string("missing.txt") {
        Ok(text) => print(text)
        Err(e) => print(f"could not read: {e}")
    }
}
// output:
// saved
// - milk
// - bread
// - tea
// could not read: not found (NotFound)
```

- `write_to_file(path, text)` creates the file or replaces what is in it. There is nothing to give back on success, so it is `Ok(())`: `()` means "nothing".
- `read_to_string(path)` gives the whole content as a text.
- `text.lines()` cuts it into lines.

The path is relative to the folder you run the program in.

## Errors all the way

With `?` you write the steps without a `match` for each, and handle the error once at the top:

```myla
import std.fs as fs
from std.fs import IoError

fun add_line(path: str, line: str) -> Result<int, IoError> {
    let old = if fs.exists(path) { fs.read_to_string(path)? } else { "" }
    let text = old + line + "\n"
    fs.write_to_file(path, text)?
    return Ok(text.lines().len())
}

fun main() {
    let _ = fs.remove_file("log.txt")    // start afresh; it's fine if there is none
    for line in ["first", "second"] {
        match add_line("log.txt", line) {
            Ok(n) => print(f"{n} lines")
            Err(e) => print(f"failed: {e}")
        }
    }
}
// output:
// 1 lines
// 2 lines
```

`IoError` is the type of all errors of files. You can compare it, `e == IoError.NotFound`, or print it.

## Folders

```myla
import std.fs as fs
import std.path as path
from std.fs import IoError

fun work() -> Result<(), IoError> {
    fs.make_dir_all("photos/2026")?
    fs.write_to_file(path.join("photos", "readme.txt"), "my photos")?
    for name in fs.list_dir("photos")? {
        let full = path.join("photos", name)
        print(if fs.is_dir(full) { name + "/" } else { name })
    }
    return Ok(())
}

fun main() {
    if let Err(e) = work() { print(f"failed: {e}") }
}
// output:
// 2026/
// readme.txt
```

`path.join` puts the parts of a path together the way the system wants it.

## Arguments

What stands after the file name on the command line goes to the program: `myla run greet.my Ada Grace`.

```myla
import std.process as process

fun main() {
    let args = process.args()
    let names = args[1:]
    if names.len() == 0 {
        print("usage: greet <name>...")
        return
    }
    for name in names { print(f"Hello, {name}!") }
}
// output:
// usage: greet <name>...
```

`args[0]` is the program itself, so the arguments start at 1. For options such as `--verbose`, use [[Language/Standard-library/Args]]; it also writes the help text.

## Asking the user

```myla
from std.io import stdin

fun main() {
    print("What is your name?")
    var input = stdin()
    match input.read_line() {
        Ok(Some(name)) => print(f"Hello, {name}!")
        Ok(None) => print("No answer.")
        Err(e) => print(f"could not read: {e}")
    }
}
// output:
// What is your name?
// No answer.
```

(Here nobody typed anything. Run it yourself to answer.) `read_line` gives `Ok(Some(line))`, or `Ok(None)` when the input has ended. The variable must be a `var`, because reading moves it forward.

## Telling the system how it went

A program ends with a number, its exit status: 0 for success, anything else for a problem. Other programs look at it. `process.exit(1)` ends with status 1. Print error messages with `eprintln` from `std.io`, so that they don't mix with the results.

## Try it

Write a program that counts the lines, words and characters of a file named on the command line, and says so when the file can't be read.

<details><summary>Solution</summary>

```myla
import std.fs as fs
import std.process as process
from std.io import eprintln

fun main() {
    let args = process.args()
    if args.len() < 2 {
        print("usage: count <file>")
        return
    }
    match fs.read_to_string(args[1]) {
        Ok(text) => print(f"{text.lines().len()} lines, {text.words().len()} words, {text.chars().len()} characters")
        Err(e) => {
            eprintln(f"{args[1]}: {e}")
            process.exit(1)
        }
    }
}
// output:
// usage: count <file>
```

</details>

## Common mistakes

- **`not found`** for a file that is there: the program runs in another folder than you think. `fs.current_dir()` tells which.
- **Dropping the result** of `write_to_file`: Myla warns, because the file may not have been written.
- **`args[1]` without checking**: `list index 1 out of bounds (len 1)` when no argument is given.
- **`let input = stdin()`**: reading needs a `var`.

## Summary

- `fs.read_to_string` and `fs.write_to_file` handle whole files and return a `Result`.
- `process.args()[1:]` are the arguments, `stdin()` reads what is typed.
- `process.exit(n)` sets the exit status.

## Look it up

[[Language/Standard-library/Fs]], [[Language/Standard-library/Path]], [[Language/Standard-library/Io]], [[Language/Standard-library/Process]], [[Language/Standard-library/Args]].

Next: [[Tutorial/Standard-library-tour]].
