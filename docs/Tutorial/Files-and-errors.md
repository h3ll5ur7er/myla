# Files and errors

Chapter 10 of the [[Tutorial]].

## Reading and writing files

```myla
import std.fs as fs
from std.fs import IoError

fun main() {
    match fs.write_to_file("notes.txt", "first line\nsecond line\n") {
        Ok(()) => {},
        Err(e) => {
            print(f"cannot write: {e}")
            return
        },
    }
    match fs.read_to_string("notes.txt") {
        Ok(text) => print(text.lines().len()),
        Err(e) => print(f"cannot read: {e}"),
    }
    let missing = fs.read_to_string("no-such-file.txt")
    print(missing == Err(IoError.NotFound))
    let removed = fs.remove_file("notes.txt")
}
// output:
// 2
// true
```

Every operation that can fail returns a `Result` whose error is a value you can print (`f"{e}"` says `not found (NotFound)`), compare or `match`. Nothing is thrown. `std.fs` also lists, creates and removes directories, and opens files as streams ([[Language/Standard-library/Fs]]).

## Passing errors on

```myla
import std.fs as fs
from std.fs import IoError

fun line_count(path: str) -> Result<int, IoError> {
    let text = fs.read_to_string(path)?
    return Ok(text.lines().len())
}

fun total(paths: [str]) -> Result<int, IoError> {
    var sum = 0
    for p in paths {
        sum += line_count(p)?
    }
    return Ok(sum)
}

fun main() {
    let a = fs.write_to_file("a.txt", "1\n2\n")
    let b = fs.write_to_file("b.txt", "3\n")
    print(total(["a.txt", "b.txt"]).unwrap_or(-1))
    match total(["a.txt", "nope.txt"]) {
        Ok(n) => print(n),
        Err(e) => print(f"failed: {e}"),
    }
}
// output:
// 3
// failed: not found (NotFound)
```

`?` passes an error up as it is; each function says in its type that it can fail, and how.

## Command-line arguments and the exit status

```myla
import std.process as process

fun main() {
    let args = process.args()
    if args.len() > 5 {
        print("too many arguments")
        process.exit(2)
    }
    print(f"{args.len() - 1} arguments")
}
// output:
// 0 arguments
```

`process.args()` holds the program's path, then its arguments (`build/myla run prog.my a b` passes `a` and `b`); `process.exit(n)` ends it with that status. `std.process` also runs other programs and reads their output ([[Language/Standard-library/Process]]).

Next: [[Tutorial/Concurrency]].
