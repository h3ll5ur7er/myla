# std.args

Read a program's command line: flags such as `--verbose`, options with a value such as `--out file`, plain arguments and subcommands. You describe what your program accepts; the module does the reading, the error messages and the help text.

```myla
import std.args as args

fun main() {
    let spec = args.spec("shrink", "Makes pictures smaller.")
        .flag("verbose", 'v', "say what happens")
        .option("out", 'o', "FILE", "where to write", Some("small.png"))
        .positional("input", "the picture")

    match args.parse(spec, ["-v", "--out=a.png", "photo.png"]) {
        Ok(a) => print(f"{a.flag("verbose")} {a.get_or("out", "")} {a.get_or("input", "")}")
        Err(e) => print(e.message())
    }
    match args.parse(spec, ["--fast"]) {
        Ok(_) => print("fine")
        Err(e) => print(e.message())
    }
    print(spec.help())
}
// output:
// true a.png photo.png
// unknown option '--fast'
// Makes pictures smaller.
//
// usage: shrink [options] <input>
//
// Arguments:
//   <input>         the picture
//
// Options:
//   -v, --verbose   say what happens
//   -o, --out FILE  where to write (default: small.png)
//   -h, --help      print this help
```

A real program gives the arguments it was started with and lets the module handle errors: `let a = args.parse_or_exit(spec, process.args()[1:])`.

[TOC]

## Describing the arguments

`args.spec(name: str, about: str = "")` begins a description. Each method adds to it:

| Method | Adds |
| --- | --- |
| `flag(name, short, help)` | `--name`, `-c`: there or not |
| `option(name, short, value, help, default)` | `--name value`; `value` is the word shown in the help, `default` an `Option<str>` |
| `positional(name, help, required: bool = true)` | the next plain argument |
| `many(name, help)` | all further plain arguments |
| `command(name, sub: Spec)` | a subcommand with a description of its own |

Everything but the name has a default, so name what you give: `.option("level", help: "from 1 to 9")`. The short form is one character.

| Method | Gives |
| --- | --- |
| `usage() -> str` | the usage line |
| `help() -> str` | the whole help text |

## Reading them

| Function | Does |
| --- | --- |
| `parse(s: Spec, argv: [str]) -> Result<Args, ArgsError>` | reads the arguments; without the program's name |
| `parse_or_exit(s: Spec, argv: [str]) -> Args` | the same; prints the help for `--help` and ends with status 0, or prints the error and ends with status 2 |

What the user can write: `--out x`, `--out=x`, `-o x`, `-ox`; several short flags together, `-vq`; options before, between and after the plain arguments; `--` before arguments that start with `-`.

`Args` holds the answers:

| Method | Gives |
| --- | --- |
| `flag(name) -> bool` | whether the flag was given |
| `count(name) -> int` | how many times: `-vvv` is 3 |
| `get(name) -> Option<str>` | the value of an option or plain argument, or the default |
| `get_or(name, d) -> str` | the same, or `d` |
| `all(name) -> [str]` | all values of a repeated option, or of `many` |
| `command() -> Option<(str, Args)>` | the subcommand and its arguments |

## Subcommands

```myla
import std.args as args

fun main() {
    let add = args.spec("add", "Adds a note.").positional("text")
    let list = args.spec("list", "Shows all notes.")
    let spec = args.spec("notes").command("add", add).command("list", list)
    match args.parse(spec, ["add", "buy milk"]) {
        Ok(a) => {
            match a.command() {
                Some(("add", sub)) => print("adding: " + sub.get_or("text", ""))
                Some(("list", _)) => print("listing")
                _ => print(spec.usage())
            }
        }
        Err(e) => print(e.message())
    }
}
// output:
// adding: buy milk
```

## Errors

`e.message()` gives the sentence for the user. The kinds, for a `match`:

| `ArgsError` | When |
| --- | --- |
| `Help(text)` | `--help` or `-h` was given; the text is the help |
| `UnknownOption(name)` | `--fast` isn't described |
| `MissingValue(name)` | an option without its value |
| `UnexpectedValue(name)` | `--verbose=1` for a flag |
| `MissingPositional(name)` | a required argument is missing |
| `UnexpectedPositional(arg)` | one argument too many |
| `UnknownCommand(name)` | no such subcommand |

## Pitfalls

- **`process.args()` begins with the program.** Pass `process.args()[1:]`.
- **All values are text.** Turn numbers with `num.parse_int32`.
- **A wrong description stops the program**, with a message at the line that made it: a name used twice, a required argument after an optional one, `many` before another argument.
- **Asking for a name you didn't describe** stops the program too: `args: 'nme' is not an argument of the spec`.
- **`-h`** is the help unless you use the letter yourself.

(`check_name` and `check_option` are the module's own checks.)

## See also

[[Language/Standard-library/Process]], [[Language/Standard-library/Num]], the lesson [[Tutorial/Files-and-the-command-line]].
