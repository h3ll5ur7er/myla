# std.test

Checks for test functions, and temporary folders that clean up after themselves. How to write tests is on [[Language/Attributes-and-testing#test]].

```myla
import std.test as test
import std.fs as fs

fun double(n: int) -> int { return n * 2 }

#test
fun doubling() {
    test.expect_eq(double(4), 8)
    test.expect_ne(double(4), 4)
    test.expect(double(0) == 0, "zero stays zero")
}

#test
fun saving() -> Result<(), fs.IoError> {
    let path = test.temp_dir() + "/note.txt"
    fs.write_to_file(path, "hi")?
    test.expect_eq(fs.read_to_string(path)?, "hi")
    return Ok(())
}

fun main() {}
```

| Function | Does |
| --- | --- |
| `expect(cond: bool, msg: str = "expectation failed")` | fails the test unless `cond` holds |
| `expect_eq(got: T, want: T)` | fails with `expected 8, got 9` unless they are equal |
| `expect_ne(got: T, other: T)` | fails when they are equal |
| `fail(msg: str)` | fails the test |
| `temp_dir() -> str` | a new, empty folder, removed after the test |
| `temp_file() -> str` | a new, empty file, removed after the test |
| `file() -> str` | the absolute path of the file whose tests run, to find files beside it |
| `program() -> str` | the path of the project's built program, in the files of `tests/` |

A failed check points at the line that called it. The checks also work outside tests: then a failure stops the program.

The other public names of this module belong to the program that `myla test` builds; you don't need them.

## Testing the finished program

In a project, a file in `tests/` can start the program and look at what it prints:

```myla fragment
import std.process as process
import std.test as test
import std.bytes as bytes

#test
fun says_hello() {
    match process.command(test.program()).arg("Ada").output() {
        Ok(out) => test.expect_eq(bytes.to_str(out.stdout), "Hello, Ada!\n")
        Err(e) => test.fail(f"{e}")
    }
}
```

## Pitfalls

- **`expect_eq` on lists, tuples or an `Option`** doesn't work, because they can't be printed: use `test.expect(got == want)`.
- **`temp_dir()` outside a test** is a runtime error.
- **The order**: what you got comes first, what you want second.

## See also

[[Language/Attributes-and-testing]], [[Language/Standard-library/Bench]], the lesson [[Tutorial/Testing]].
