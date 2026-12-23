# Internationalization

The owner asked: "Internationalization/localization/translation. Any suggestion how to implement this lean and neat yet powerful?" The coordinator answered with a sketch the owner liked enough to ask for a design round: catalogs compiled into a typed module, the locale in the view environment, mirroring for right-to-left, text kept to left-to-right scripts at first, a pseudo-locale for tests. This page tests that sketch against the code and against probes, improves it where they showed something, and sets out what the owner has to decide. Written on 10 December 2026 at `512220da` ([[MYLA-1630]]); nothing here is decided. Part of [[Project/Proposals]].

[TOC]

> [!IMPORTANT]
> This container has no web access. What the page says about the repository was **read in the code** (with the file) or **measured by a probe** (under [[#the-probes]]), and says so. What it says about CLDR (plural rules, the size of its data, its file layout), Fluent, MessageFormat 2, ICU, gettext, the platforms' locale and time zone calls, input methods and translators' tools is written **from knowledge** and marked *(from memory)* where a detail matters. The plural rules the probe evaluates were typed in from memory; they agree with the textbook cases (Polish 2, 5, 22, 1234) but were not compared with CLDR's files.

> [!NOTE]
> **Status, 2026-12-10 (lane J of round 8, in review):** layer 1's library and tool and layer 2 are built, for any program, a command-line tool included: std.i18n ([[MYLA-1631]], [[Language/Standard-library/I18n]]), `myla i18n check` and `gen` with `[i18n]` in `myla.toml` and the check in `myla test` ([[MYLA-1634]], [[Architecture/Project-tool#message-catalogs-myla-i18n]]), the CLDR subset for en-GB, en-US, de-CH, de, fr, it and vi, one module a locale, generated from Node's ICU 78.3 / CLDR 48 ([[MYLA-1632]], [[Language/Standard-library/Locale]]), formatting of numbers, percent, currency, dates, times, lists and relative times, 7,784 cases equal to ICU's ([[MYLA-1633]]), the system's locales on Linux, Windows and WASI ([[MYLA-1638]]); the example `examples/i18n_cli/` and [[Tutorial/Translating-a-program]]. As built, against this page: catalogs are compiled into the generated module as text and parsed when a catalog is made (native 65 µs for the example's three locales, a message 0.7 µs; interpreted 25 ms and 0.14 ms, against the probe's 9 ms and 1.7 ms for a smaller catalog), a variable used only in `NUMBER` is a `float` and in `DATETIME` a `DateTime` (D481 names only `int` and `str`), `Arg.Time` holds Unix seconds (so a `Message` stays `Hash`), no `qps-rtl` (D486), `myla i18n pseudo` and `stats` not yet ([[MYLA-1656]]), the page's `navigator.languages` not yet ([[MYLA-1655]]). lib/ui's part (steps 3 on) is untouched.

> [!NOTE]
> **Status, 2026-12-10 (lane K of round 10, in review):** lib/ui's part of steps 3 and 4 is built ([[Architecture/UI#languages]]): labels as messages through a trait `Labelled` (as probed; plain strings build the same views, pixels and all), made text by the matcher, which keeps each catalog it makes; the locale and the catalogs by domain in `Env.lang` (`.locale`, `.locales`, `.messages`, `Options.locale`, the system's by default, the tags in `Env.fp`); `cx.text`, `cx.locale`, `e.number`, `e.date`; `Semantic.message`, `by.message`, `by.message_key`, the recorder by message key, the protocol's `message` and `locale`, `ui.launch(…, locale:)`, `Snapshot.lang`; `Preview.locale` and the host's `locale` command ([[MYLA-1643]]: not the VS Code panel's picker); lib/ui's own words as the `ui` domain in en-GB, en-US and de-CH ([[MYLA-1637]]); Genbeya Lite in the three ([[MYLA-1640]]); the language audit in `qps` with `.verbatim()` ([[MYLA-1641]]: not the `--lint`). As built, against this page: `progress` and `text_editor` keep `str` labels (a generic parameter can't have a default), lib/ui finds a domain's catalogs only where a view or the run gives them (`.messages`), and every lib/ui program carries std.i18n and three locales' data (about 230 KB natively).

## The short answer

**Messages are values, declared in catalog files, checked by the toolchain and resolved where they are shown.** A translator edits `locales/de.ftl`, a strict subset of Fluent's syntax; `myla i18n gen` checks every locale against the reference and writes a typed module, so a program writes `text(msg.files_deleted(n))`, and a missing message, a misspelt one or an argument of the wrong type is a compile error. `msg.files_deleted(n)` is not a string but a `Message` (its key and its arguments): lib/ui resolves it against the catalog of the locale in its environment when it lays the text out, so a view needs no locale, switching the language is one modifier at the root, the semantic tree knows which message a text came from (tests find it in any language), and a model that keeps a status message shows it in the new language too. Outside lib/ui a program holds a `Catalog` value and calls `cat.text(m)`. No globals, no trait objects, no language change, no seed stage. Plural rules, number and date formats come from a small CLDR subset carried only for the locales a program ships. Right-to-left is first a mirroring of the layout; text itself stays left to right, in the scripts the fonts cover without shaping, until a later decision.

The sketch's points 1, 2 and 5 hold with one change, messages as values rather than functions returning strings (point 1's `msg.files_deleted(n)` is unchanged in the source, what it returns differs). Point 3 holds and the probe found what it needs from the test driver. Point 4 holds, with numbers: the carried font has no Greek, Cyrillic or the Latin of Romanian and Vietnamese, the system's TrueType faces give CJK through std.font's font sets, and Hebrew and Arabic come out unordered and unjoined (picture under [[#3-what-the-fonts-cover]]).

## What Myla has today

Read in the code at `512220da`:

| Area | What exists | What doesn't |
| --- | --- | --- |
| Strings | UTF-8 bytes, byte offsets; the implicit `str` methods are ASCII (`trim`, `words`, case) ([[Language/Standard-library/Str]]) | Anything locale-aware |
| std.unicode ([[Language/Standard-library/Unicode]]) | Grapheme clusters (UAX #29, conformance passes), line breaks (UAX #14), full case mapping and folding without tailoring, general categories, East Asian width; Unicode 15.1; 47 KB of tables, carried only by programs that import it (D258) | Normalisation (NFC/NFD), word and sentence boundaries, **the bidirectional algorithm**, collation, scripts, Turkish and Lithuanian casing |
| Numbers | f-string specs (`{x:>8.2}`), `num.format_float` ([[Language/Standard-library/Fmt]], [[Language/Standard-library/Num]]) | Grouping separators, a locale's decimal sign, percent, currency, compact numbers (nothing in `lib/std` mentions a locale or grouping: `grep`) |
| Dates and times | `std.time`: monotonic and wall clocks, civil time **in UTC**, RFC 3339 and ISO 8601 ([[Language/Standard-library/Time]]) | Time zones ("No time zones yet"), local time, month and weekday names, any localized format, relative times |
| The system's locale | `std.process.env(name)` | Nothing reads `LANG`, a Win32 locale call or `navigator.language` (no match for `Locale`, `GetUserDefault` or `language` in `lib/std`, `selfhost/codegen.my` or `tools/wasm`) |
| Fonts ([[Architecture/UI#fonts]], D381) | The carried Fira Code subset: Basic Latin, Latin-1, **Latin Extended-A**, General Punctuation, arrows, maths, technical, box drawing, geometric shapes, symbols, dingbats (`UNICODES` in [[scripts/gen_ui_font.py]]); std.font's `FontSet` (fallback a character at a time), `scan`/`find_in` for the system's `.ttf` and `.ttc` faces, `cmap` formats 4 and 12, GSUB types 1 and 6 | Greek, Cyrillic, Latin Extended-B and Additional in the carried font; fallback in lib/ui (it uses one face, `Env.face`, never a `FontSet`: no match for `font_set` in `lib/ui`); CFF (`.otf`) and GPOS ([[MYLA-1279]]); shaping and bidi ("out of scope" in [[Architecture/Reference-notes/Notes-on-std-images#not-yet-1]]) |
| Text layout | Glyphs placed left to right in logical order; carets at grapheme clusters; lines at UAX #14 opportunities; `Align.Left/Center/Right` | Visual reordering, mirrored brackets, joining, mark positioning; default-ignorable characters are drawn (probe 4) |
| lib/ui layout | `Leading`/`Trailing` everywhere in the API (`HAlign`, `Alignment`, `Insets`, `padding(leading:, trailing:)`, `SplitKeep`, `Placement`) but each means left/right: `h_fraction(.Leading)` is `0.0` ([[lib/ui/geometry.my#L236-L244]]) | A direction in `Env` ([[lib/ui/view.my#L102-L124]] has none) |
| lib/ui's own strings | About twenty, in English: "Cut", "Copy", "Paste", "Select all" ([[lib/ui/menu.my#L90-L97]] and [[lib/ui/shortcuts.my#L288-L291]]), "OK" ([[lib/ui/overlay.my#L274]]), "Type a command", "No matching commands" ([[lib/ui/palette.my#L163-L170]]), the chords' "Ctrl", "Alt", "Shift", "Cmd", "Space", "PageUp" … ([[lib/ui/shortcuts.my#L129-L149]]) | A way to translate them |
| The environment | `Env.values: [str: str]`, set by `.environment(name, value)` and read in `with_env` | A typed locale |
| Embedding and generation | Generated tables as base-95 `str` constants (D333; `scripts/gen_std_unicode.py`, `gen_ui_font.py`); `#derive` generates Myla source inside the checker; `selfhost/embedded_std.my` is written by `scripts/bootstrap.sh` from `lib/` | A build step or code generation hook in `myla build`; `myla.toml` accepts only `[package]` and `[dependencies]` (any other key is a `manifest error`); embedding a file's bytes ([[MYLA-1410]], backlog) |
| Input | Keys and `Text` events; X11 types Latin-1 and Unicode key symbols ([[MYLA-1044]]: no dead keys, compose or XIM) | Input methods on any platform (step 5 of [[Project/GUI-plan]]) |

## The four layers

| Layer | What it is | Today | First version | Cost |
| --- | --- | --- | --- | --- |
| 1. Messages | Catalogs, a typed module, plural and select, fallback, lib/ui's strings, the test driver and recorder | Nothing; programs write English literals | All of it | **4 to 5 rounds**: std.i18n 1, the tool 1, lib/ui and its driver 1 to 2, lib/ui's own strings ½ |
| 2. Formatting | Locale negotiation, plural rules, numbers, percent, currency, dates, times, relative times, lists; the system's locale and time zone | UTC civil time, f-string specs | Plurals, numbers, dates, times, relative times, lists for the shipped locales; system locale; time zones | **3 to 4 rounds**: CLDR subset and its generator 1, formatting 1, system locale ½, time zones 1 |
| 3. Layout | A direction in the environment, mirroring, expansion caught by tests, previews and pictures per locale, the audit | Leading/trailing names, physically left/right | All of it, with right-to-left as mirroring only | **3 rounds**: mirroring 1 to 2, audit and pseudo-locales 1, previews ½ |
| 4. Text | Fonts for more scripts, bidi, shaping, input methods | Latin in the carried font; `FontSet` in std.font only | Carried font widened (Greek, Cyrillic, the Latin of Romanian and Vietnamese), fallback to the system's faces (CJK), default-ignorables | First version **2 rounds** (+ CFF, [[MYLA-1279]], 1 to 2); bidi 3 to 5, Arabic shaping 2 to 3, Indic 4 or more, input methods 3 to 5 |

A round is one sub-agent working a few hours, as in [[Project/Proposals/Accessibility#the-options]]. The first version (layers 1 to 3 and layer 4's first part) is about **12 rounds**, several of which can run side by side ([[#order-of-work]]).

## Messages: the core decision

### The three messages and the view

Every option below writes the same three messages and the same view, so the owner can compare by reading, as [[Project/Proposals/View-declaration-compared]] did:

1. **A plain label**: "Cancel".
2. **A plural with a number**: "No files deleted", "One file deleted", "2 files deleted". Polish needs four forms ("Usunięto 2 pliki", "Usunięto 5 plików"); French says "1 fichier" for 0 and 1 in CLDR's rule but most programs want "Aucun" for 0.
3. **A select on gender with two arguments**: "Alex invited you to her party", "his party", "their party". German changes the possessive too; French needs no select at all ("Alex vous invite à sa fête"), which a checker must allow.

The view: a title, the status after a deletion, the invitation and a Cancel button.

### A: catalog files compiled to a typed module

The sketch. A catalog per locale, the reference locale's catalog defining what exists; a tool checks the others against it and writes a Myla module of typed functions.

What a translator edits (`locales/de.ftl`; the full grammar is under [[#the-catalog-syntax]]):

```ftl
cancel = Abbrechen

files_deleted = { $n ->
    [0] Keine Dateien gelöscht
    [one] Eine Datei gelöscht
   *[other] { $n } Dateien gelöscht
}

invited = { $gender ->
    [female] { $name } hat dich zu ihrer Party eingeladen
    [male] { $name } hat dich zu seiner Party eingeladen
   *[other] { $name } hat dich zur Party eingeladen
}
```

The reference (`locales/en.ftl`) declares the arguments' types in its comments, by the convention Mozilla's catalogs already use for translators (*from memory*: `# Variables:` then `$name (Type) - what it is`); a variable without one is an `int` where it selects by a number or a plural category, a `str` otherwise:

```ftl
# Shown after files were deleted.
# Variables:
#   $n (int) - how many files were deleted
files_deleted = { $n ->
    [0] No files deleted
    [one] One file deleted
   *[other] { $n } files deleted
}

# Variables:
#   $name (str) - who invited the reader
#   $gender (str) - "female", "male" or anything else
invited = { $gender ->
    [female] { $name } invited you to her party
    [male] { $name } invited you to his party
   *[other] { $name } invited you to their party
}
```

What the tool writes (`src/msg.my`, generated and committed; this is the probe's output, cut to two messages):

```myla fragment
// Generated by the probe of `myla i18n gen` from the catalogs; don't edit.
import i18n
from i18n import Message, Arg, Catalog, Layer

// Shown after files were deleted.
// en: {$n -> [0] No files deleted [one] One file deleted *[other] {$n} files deleted}
// de: {$n -> [0] Keine Dateien gelöscht [one] Eine Datei gelöscht *[other] {$n} Dateien gelöscht}
// fr: {$n -> [0] Aucun fichier supprimé [one] {$n} fichier supprimé *[other] {$n} fichiers supprimés}
// pl: {$n -> [0] Nie usunięto żadnych plików [one] Usunięto jeden plik [few] Usunięto {$n} pliki [many] Usunięto {$n} plików *[other] Usunięto {$n} pliku}
pub fun files_deleted(n: int) -> Message {
    return Message { key: "files_deleted", args: [("n", Arg.Int(n as int64))] }
}

pub fun invited(name: str, gender: str) -> Message {
    return Message { key: "invited", args: [("name", Arg.Str(name)), ("gender", Arg.Str(gender))] }
}

// The catalog of a locale ("de", "de-AT", "qps" for the pseudo-locale), with the reference behind it.
pub fun catalog(tag: str) -> Catalog { … }
```

What the programmer writes:

```myla fragment
fun files_view(m: Files, cx: Context<Msg, ()>) -> View {
    return vstack(spacing: 8) {
        text(msg.title())
        text(m.status)                              // a Message kept in the model
        text(msg.invited(m.host, m.host_gender))
        button(msg.cancel(), cx.send(.Close))
    }
}
```

- **Checked when**: the program's use by the compiler (`msg.files_deleted("x")` and `msg.files_deleted()` are type errors, `msg.file_deleted(n)` an unknown name); the catalogs by `myla i18n check` before (an unknown message, an unknown variable, a select without a default, a syntax error are errors; a missing translation and a plural key the locale never chooses are warnings). The probe's check of a broken German catalog:

  ```text
  error: broken/de.ftl:9: invited: a select needs exactly one default variant, *[…]
  error: broken/de.ftl:1: 'cancel' has no argument $count (it has none)
  warning: broken/de.ftl:3: [few] is no plural category of 'de' and is never chosen
  error: broken/de.ftl:14: 'titel' is no message of the reference locale (en.ftl)
  warning: broken/de.ftl: 'invited' isn't translated; 'de' shows the reference's text
  warning: broken/de.ftl: 'title' isn't translated; 'de' shows the reference's text
  3 errors, 3 warnings
  ```

- **A locale without recompiling**: possible, because the runtime parses catalogs anyway (the generated module carries them as text): a catalog file found beside the program at start, checked against the reference's signatures the module also carries. Not in the first version ([[MYLA-1646]]).
- **Binary size**: the probe's runtime (parser, resolver, plural rules, numbers, pseudo-locale) added **119 KB** to a program that prints one message (143,256 bytes against 24,368 for the same `print` without it), the catalogs their text (about 500 bytes a locale for these four messages). A production runtime that precompiles plural rules would be smaller; a lib/ui program is 2 MB already.
- **Runtime cost**: natively 1.2 µs to resolve a message (100,000 in the probe's loop, plural rule re-parsed at each one), 19 µs to make a catalog of two parsed layers; interpreted, 9 ms to make the Polish catalog and 1.7 ms a message: rules must be parsed once, not per call, or a `myla test` of a UI with hundreds of texts will feel it.
- **A library** (lib/ui's "Cancel", "Copy", the context menu): the library has its own catalogs and generated module, its messages in a *domain* of their own (`ui`), the environment holds a catalog per domain, and a program may add a locale the library lacks (see "lib/ui's own strings" below).
- **A package**: the same as a library: its `locales/` and its generated module are its source; its domain is its package name (D400).
- **Toolchain work**: a `myla i18n` command (check, gen, pseudo, stats), `std.i18n`, a `[i18n]` table in `myla.toml` (the reference locale, the folder). No language change, no checker change, no seed stage (D207: the compiler and std don't use the feature; only `selfhost/project.my` learns a manifest key).

### B: messages as plain Myla

No new format: the reference is a record of functions, each locale a module that fills it; the compiler checks everything, plurals are `match`es. Probed (`optB/`):

```myla fragment
pub struct Messages {
    tag: str,
    cancel: str,
    files_deleted: (int) -> str,
    invited: (str, Gender) -> str,
}

// pl.my
pub fun messages() -> Messages {
    return Messages {
        tag: "pl",
        cancel: "Anuluj",
        files_deleted: (n: int) => match plural.polish(n) {
            "zero" => "Nie usunięto żadnych plików"
            "one" => "Usunięto jeden plik"
            "few" => f"Usunięto {n} pliki"
            _ => f"Usunięto {n} plików"
        },
        invited: (name: str, g: Gender) => match g {
            Female => f"{name} zaprosiła cię na swoją imprezę"
            Male => f"{name} zaprosił cię na swoją imprezę"
            Other => f"{name} zaprasza cię na imprezę"
        },
    }
}
```

The view reads the record from the model (no lazy resolution is possible: lib/ui's `View` isn't generic and can't hold the program's `Messages`):

```myla fragment
fun files_view(m: Files, cx: Context<Msg, ()>) -> View {
    let tr = m.tr
    return vstack(spacing: 8) {
        text(tr.title)
        text(tr.files_deleted(m.deleted))
        text(tr.invited(m.host, m.host_gender))
        button(tr.cancel, cx.send(.Close))
    }
}
```

A German module that forgets `invited` doesn't compile: `type error: missing field(s) in 'messages.Messages' literal: invited` (probe). Calling `msg.files_deleted(22)` through the record works today (a field holding a function is called as a method). Strengths: zero new tooling, typed selects (a `Gender` enum), the fastest resolution, about 290 bytes a message a locale (the probe's two locales of three messages cost 1.7 KB). Weaknesses: translators edit Myla (f-strings, escapes, `match` syntax, a build to see a change); every locale ships in the binary, no locale without recompiling; plural rules are each locale's own code to get right; a library's strings need the program to pass its record down; strings are made where the view is built, so a model keeps strings in the language of the moment, tests find elements by translated label, and the semantic tree can't say which message a text is.

### C: gettext-style, the English text as the key

`tr.t("Cancel")`, `tr.tn("One file deleted", "{n} files deleted", n)`, a catalog of pairs (a `.po` file, *from memory*: `msgid`, `msgstr`, `msgid_plural`, `msgstr[0..n]` and a `Plural-Forms` C expression), extracted from the source by a tool. Probed (`optC/`) as a map lookup:

```myla fragment
fun files_view(m: Files, cx: Context<Msg, ()>) -> View {
    let tr = m.tr
    return vstack(spacing: 8) {
        text(tr.t("Files"))
        text(tr.tn("One file deleted", "{n} files deleted", m.deleted))
        text(tr.t(if m.host_gender == "female" { "{name} invited you to her party" } else { "{name} invited you to their party" }).replace("{name}", m.host))
        button(tr.t("Cancel"), cx.send(.Close))
    }
}
```

The probe's German catalog had one key with a trailing space; the program printed `Alex invited you to her party` in a German run and nothing said so. Simplest to start with and the best known to translators' tools, but nothing is checked before a run: a changed English text orphans every translation, a placeholder typo goes unnoticed, plurals have two English forms however many the target has, the `0` case and selects are the program's `if`s, and the same English word with two meanings ("Open" a file, "Open" a state) needs a context argument. Rejected here, as the sketch did.

### D: a hybrid, B as A's generated form

A's catalogs and tool, but the tool writes B's code: a function per message per locale (`match` on the plural category, f-strings), a `Catalog` that is a record of functions or one `(Message) -> str` per locale (a function value is non-generic, so lib/ui could hold it and resolve lazily as in A). No parser at run time, the fastest resolution, the compiler checks the generated code a second time. Costs: code per message per locale (B's 290 bytes against A's text of about 50), no locale without recompiling, a pseudo-locale generated rather than computed, and generated code that every `myla check` of the program reads. It is the better back end for a program with few messages and many locales only if the runtime's fixed size matters more than its growth; for lib/ui programs it doesn't. Kept as an implementation choice inside the tool: A's front end doesn't change if the tool emits D's form later.

### Side by side

| | A: catalogs → typed module (recommended) | B: plain Myla | C: gettext | D: A emitting B |
| --- | --- | --- | --- | --- |
| Programmer writes | `text(msg.files_deleted(n))` | `text(tr.files_deleted(n))` | `text(tr.tn("One file deleted", "{n} files deleted", n))` | as A |
| Translator edits | `locales/de.ftl` | `src/messages/de.my` | `de.po` | as A |
| Use checked | compile time | compile time | never | compile time |
| Catalog checked | `myla i18n check` (CI, `myla test`) | compile time | `msgfmt -c` at most | `myla i18n check`, compile time |
| Plurals | CLDR categories from data, exact numbers | each locale's code | `Plural-Forms` expression | generated code |
| Select (gender, case) | `str` key, default required | an enum | the program's `if` | as A |
| New locale without recompiling | possible (later step) | no | yes | no |
| Binary | runtime 119 KB (probe) + catalogs' text | ~290 B a message a locale | runtime + map | ~290 B a message a locale + rules as code |
| Resolution | 1.2 µs native (probe) | a call | a map lookup | a call |
| Lazy (message as a value) | yes | no | no (keys are strings, untyped) | yes |
| Library, package | its domain, its catalogs | its record passed down | its domain (`dgettext`) | its domain |
| Toolchain work | `myla i18n`, std.i18n, a manifest table | none | an extractor | as A, a bigger generator |

### The catalog syntax

Recommended: **a strict subset of Fluent's syntax** (Mozilla's Project Fluent, *from memory*: the syntax 1.0 of 2019), in files named `<tag>.ftl`. A subset, because a checker needs a closed language; Fluent's syntax, because translators' tools already open it (Pontoon reads it natively; Weblate and Crowdin list Fluent among their formats, *from memory, unverified*), the variant syntax is the clearest of the three (`[one]`, `*[other]` for the default), and it says nothing a Myla program can't check.

Grammar (the subset; where it differs from Fluent the right column says so):

```text
catalog    = { blank-line | comment | message | term }
comment    = ("#" | "##" | "###") { any char but newline } newline   # attached to the next message; ## a section, ### the file
message    = id " = " pattern { attribute }
term       = "-" id " = " pattern                                      # shared text, e.g. the product's name; no parameters
attribute  = indent "." id " = " pattern                               # a view's second text: a placeholder, an accessibility hint
id         = lower { lower | digit | "_" }                             # Myla's names; Fluent also allows "-" and capitals
pattern    = { text | placeable }                                      # lines after the first are indented; the indentation goes
placeable  = "{" ( string | variable | reference | number | datetime | select ) "}"
string     = '"' { char | "\\" | '\"' | "\u" hex hex hex hex } '"'     # escapes: { "{" }, { "}" }, a leading space { " " }
variable   = "$" id
reference  = id [ "." id ] | "-" id                                    # another message (no arguments), its attribute, a term
number     = "NUMBER(" variable [ ", " option { ", " option } ] ")"    # minimumFractionDigits, maximumFractionDigits, style: "percent"
datetime   = "DATETIME(" variable [ ", " option ] ")"                  # dateStyle, timeStyle: "short" | "medium" | "long"
select     = ( variable | number ) " ->" newline { variant } default-variant { variant } "}"
variant    = indent "[" key "]" pattern newline
default-variant = indent "*[" key "]" pattern newline
key        = "zero" | "one" | "two" | "few" | "many" | "other" | digits | id
```

How the cases look:

```ftl
### Strings of the file list.

## Toolbar

# A plain label. Comments are for translators, and the reference's say what each variable is.
cancel = Cancel

# Plural: an exact number first, then the locale's CLDR category, then the default.
# Variables:
#   $n (int) - how many files
files_deleted = { $n ->
    [0] No files deleted
    [one] One file deleted
   *[other] { $n } files deleted
}

# Nested: a select inside a variant; a number formatted with the locale's separators.
# Variables:
#   $name (str) - who shared
#   $count (int) - the photos
#   $size (float) - their size in MB
shared = { $count ->
    [one] { $name } shared a photo ({ NUMBER($size, maximumFractionDigits: 1) } MB)
   *[other] { $name } shared { $count } photos ({ NUMBER($size, maximumFractionDigits: 1) } MB)
}

# A term and an attribute: the field's label and its placeholder.
-app = Genbeya Lite
search = Search { -app }
    .placeholder = Title, tag or text

# Escaping: a brace, and spaces that would otherwise be trimmed.
braces = Write { "{" }name{ "}" } for a field
padded = { "  " }indented
```

Left out of Fluent, each for a reason: **term parameters** and attributes used as selectors (rarely used, and they make the check depend on the call); **custom functions** (only `NUMBER` and `DATETIME`, the ones the formatting layer implements); **bidi isolation marks**, which Fluent's runtimes put around every placeable by default (*from memory*: FSI and PDI, U+2068 and U+2069): the carried font has no glyph for them and std.font draws them as boxes (probe 4), and they help only a bidi renderer, which there isn't; and **runtime errors as fallbacks**, which the check replaces.

Why not **Fluent as it is**: its arguments are untyped (a runtime resolves anything), its runtimes treat errors as data, and its full grammar (terms with parameters, functions open to the host) can't be checked against a Myla program. The subset keeps files valid Fluent, so the tools still read them, and adds what Fluent lacks: types, from the comment convention.

Why not **MessageFormat 2** (Unicode's successor to ICU MessageFormat, *from memory*: final in CLDR 46 or 47, 2024 to 2025): it has the declarations a checker wants (`.input {$n :number}`), but its syntax is heavier for translators (`.match $n one {{One file}} * {{{$n} files}}`), it defines single messages, not a file of them, and few translation tools edit it yet. Its function annotations are what this subset's `NUMBER(…)` and the comment's types do. Why not **ICU MessageFormat 1** (`{n, plural, one {# file} other {# files}}`): unreadable when nested, no file format, untyped. Why not **an own syntax** with signatures in the reference (`files_deleted(n: int) = …`): cleaner to read for a Myla programmer, but no translator's tool reads it, and the comment convention gets the same information into valid Fluent.

## Dispatch without globals

Myla has no global variables and no trait objects, so "the current locale" must be a value somewhere. With messages as values the question splits: *making* a message needs nothing (`msg.files_deleted(n)` is a struct), *resolving* one needs a `Catalog`. Where that comes from:

| Where | How it knows the locale | Probed |
| --- | --- | --- |
| A view's body, any helper or `view` declaration | It doesn't need to: `text(m)` stores the message; lib/ui resolves it against the environment's catalog when it matches the tree. The locale is set at the root (`.locale(self.lang)`, or `Options`' default from the system) or for any subtree | With today's lib/ui through `.environment("locale", tag)` and `with_env` (below) |
| `update` | Keeps messages in the model (`self.status = msg.files_deleted(n)`); where a string is needed (a window title, the clipboard, a file name), `cx.text(m)` resolves against the run's catalog | The model part, yes; `cx.text` is new |
| A job | Returns messages to `update`, or captures `cx.catalog()` (a value: copied into the task, D93) or the tag and builds its catalog | No |
| A program without a window | Holds a `Catalog`: `let cat = msg.catalog(i18n.system_locale())`, `print(cat.text(msg.files_deleted(n)))` | Yes (`app.my`) |
| A test | Chooses: `msg.catalog("pl")` and `expect_eq(cat.text(…), …)`; `ui.test(model, deps).locale("de")`; queries by message (`by.message(msg.cancel())`) or id, independent of the language; a test's default is the reference locale, never the machine's | Catalog yes; driver parts new |

The candidate shapes and why the others lost:

- **An argument everywhere** (`msg.files_deleted(loc, n)`): every view helper would take a locale; the reason the environment exists.
- **A `Messages` record in the model** (option B's dispatch): works today and is typed, but strings are made in the body, so every helper takes the record, a status kept in the model is in the language it was made in, and tests match translated labels.
- **A record in the dependencies** (`cx.deps.msg`): typed and reachable from every `body` that has `cx`, but a dependency doesn't change at run time, so switching needs a restart; and helpers without `cx` still need it passed.
- **A type parameter per locale** (`fun body<L: Lang>`): static dispatch with no run-time switch; generic functions aren't values either.
- **Messages as values** (recommended): the only shape in which a view needs nothing, the semantic tree can carry the message, and a switch is one environment change.

The probe (`ui_app.my`, natively and on today's lib/ui) resolves messages inside `with_env` from a tag in the environment, which is what lib/ui would do inside `text` (lines cut):

```myla fragment
// what lib/ui's text would do with a message: resolve it where it is laid out
fun t(m: Message) -> View {
    return with_env((e) => text(msg.catalog(e.values.get_or("locale", "en")).text(m)))
}

impl Model<Msg, ()> for Files {
    fun update(var self, m: Msg, cx: Context<Msg, ()>) -> [Job] {
        match m {
            Delete => {
                self.deleted += 2
                self.status = msg.files_deleted(self.deleted)   // a message, not a string
            }
            Switch(l) => { self.lang = l }
        }
        return []
    }

    fun body(self, cx: Context<Msg, ()>) -> View {
        return vstack(spacing: 8) {
            t(msg.title())
            t(self.status).id("status")
            hstack(spacing: 8) {
                button_view(t(msg.cancel()), cx.send(.Delete)).id("delete")
                for l in msg.locales() {
                    button(l, cx.send(.Switch(l)))
                }
            }
        }
        .padding(16)
        .environment("locale", self.lang)
    }
}
```

After a press in English, a switch to Polish and another press, then a switch to the pseudo-locale, `tree()` printed (the language buttons left out):

```text
text "Files"
text "2 files deleted" #status
button #delete [focused]
…
text "Files"
text "Usunięto 4 pliki" #status
…
text "[Fïléš··]"
text "[4 fïléš délétéd·····]" #status
```

The status written in English is shown in Polish after the switch, because the model kept the message; Polish has no `title`, so it falls back to the reference. Two findings for lib/ui: **the button has no label in the tree** (`button #delete`: `button_view`'s label is the text it can see, and a `with_env` view's text is made at layout), so messages must be resolved by the matcher, not in a reader, or accessibility loses them; and in the default test window of 320 points the six buttons overflowed and `press(by.id("delete"))` **did nothing and reported nothing** (the press landed outside the window); at 800 points it worked. That second one is exactly what text expansion will cause ([[MYLA-1642]]).

Does one `text` take a string or a message? lib/ui's label parameters become generic over a trait that `str` and `Message` implement. Probed with a stand-in (`label_probe.my`), interpreted and natively:

```myla fragment
trait Labelled {
    fun label(self) -> Label           // enum Label { Plain(str), Msg(Message) }
}
impl Labelled for str { fun label(self) -> Label { return Label.Plain(self) } }
impl Labelled for Message { fun label(self) -> Label { return Label.Msg(self) } }

fun text<L: Labelled>(l: L) -> View { return View { what: l.label() } }

// text("OK"), text(f"{n} items"), text(msg.files_deleted(n)), text(msg.cancel()) all check
```

**Switching at run time** costs a rebuild and a full layout once: the locale is part of `Env.fp`, so every memoized size of text is a miss (a whole 960 × 640 frame is about 3 ms natively, [[Project/GUI-plan/Rendering]]), plus making the new catalog (19 µs natively in the probe, 9 ms interpreted until rules are parsed once).

## Formatting and locale data

What a program needs, what CLDR has for it (*from memory*), and the proposal:

| Need | CLDR source | Proposal |
| --- | --- | --- |
| Plural categories | `plurals.xml`, `ordinals.xml`: rules such as Polish's `few: v = 0 and i % 10 = 2..4 and i % 100 != 12..14`, with sample numbers for each | Rules as data, evaluated by a small interpreter (the probe's: about 120 lines, operands n i v w f t, `%`, ranges, `and`/`or`); the samples become std.i18n's tests |
| Numbers | Symbols (decimal, group, minus, percent), patterns (`#,##0.###`, `#,##0 %`), Indian grouping (`#,##,##0`) | `i18n.number(x, cat)` and `NUMBER()` in catalogs; the probe's grouping printed `1,234`, `1.234` and `1 234` |
| Percent, currency | Patterns; currency symbols and names per locale (hundreds of currencies) | Percent yes; currency by code with the shipped locales' symbols for a short list (EUR, USD, GBP, CHF, JPY …); names out |
| Dates and times | Month and weekday names (wide, abbreviated, narrow), date and time patterns (full, long, medium, short), day periods, the week's first day | `i18n.date(t, .Medium, cat)`, `time(…)`, `DATETIME()`; Gregorian only; skeletons (`yMMMd`) out at first |
| Relative times | "in 3 days", "3 days ago", "yesterday" per unit and plural category | `i18n.relative(d, cat)` |
| Lists | "A, B and C" patterns | `i18n.list(xs, cat)` |
| Collation | The root collation (DUCET's order, about 1.9 MB as `allkeys.txt`, *from memory*) plus tailorings (Swedish å ä ö after z, German phonebook) | **Out of the first version**; `sorted_by(unicode.fold)` meanwhile; later a natural sort (case- and accent-insensitive, numbers by value) needs NFD (std.unicode lacks normalisation) ([[MYLA-1654]]) |
| Case mapping | Language tailorings (Turkish İ/ı, Lithuanian) | std.unicode has the untailored mappings; Turkish and Azeri as a locale argument later |
| Time zones | Not CLDR's: the tz database (`/usr/share/zoneinfo`, verified present here) | `std.time` gets zones: TZif files on Linux, the Win32 zone on Windows, the browser's (`Intl`) on the page ([[MYLA-1639]]) |

**How big a locale is.** A German record with plural rules, number symbols and patterns, month and weekday names in two widths, four date and two time patterns, list patterns, relative-time patterns for seven units and quotation marks, written from memory as `key=value` lines, is **1,138 bytes**. Locales with more plural forms (Polish, Arabic) take 1.5 to 2 KB. All of CLDR's modern locales (about a hundred, *from memory*) would be 150 to 200 KB of std source; a program carries only what it references.

**How it is produced and carried.** A generator in the repository's style ([[scripts/gen_std_unicode.py]]): `scripts/gen_std_cldr.py --fetch DIR` reads CLDR's JSON release for a list of locales and writes **one std module per locale** (`lib/std/cldr/de.my`, a constant of D333's kind and a function), `--check` in CI. The generated `msg.my` references only the shipped locales' functions. Verified that this carries only what is referenced: a program that used one of four 50 KB constants (each behind a function of its module) was 74,416 bytes, one that reached all four through a `match` 249,584, a hello world 24,352 (probe 5). One module per locale also keeps `myla check` from lexing locales a program doesn't ship (a 100 KB literal costs about 7 ms to lex, [[MYLA-1410]]).

**The system's locale and time zone** (*from memory*, none probed but the Linux variables):

| Platform | Language for messages | Formats | Time zone |
| --- | --- | --- | --- |
| Linux | `LANGUAGE` (a `:` list, GNU), else `LC_ALL`, `LC_MESSAGES`, `LANG`: `de_DE.UTF-8` → `de-DE` (the probe's `system_tag` did this) | `LC_ALL`, `LC_NUMERIC`, `LC_TIME`, `LANG` | `TZ`, else `/etc/localtime` (a TZif file or a link into `/usr/share/zoneinfo`) |
| Windows | `GetUserPreferredUILanguages` (kernel32) | `GetUserDefaultLocaleName` (kernel32), `de-DE` | `GetDynamicTimeZoneInformation` (a Windows zone name and its rules; CLDR's `windowsZones.xml` maps it to an IANA name) |
| Browser page | `navigator.languages` through a `myla_window` import | the same | `Intl.DateTimeFormat().resolvedOptions().timeZone` |
| WASI | the environment variables the runtime passes, else none | the same | UTC |

`MYLA_LOCALE` overrides all of them, for tests and for a user who wants another language than the system's. Negotiation: the requested list against the shipped locales, exact tag, then language with region dropped (`de-AT` → `de`), script by region where it matters (`zh-TW` → `zh-Hant`), then the reference.

Formatting is Myla's own and the same on every target: no libc locale (there is no libc), no ICU, and not the browser's `Intl` either, whose output differs between browsers and versions; a picture test of a German date must give the same pixels natively and in a page.

## lib/ui

### The locale and direction in the environment

- `Env` gains a `Locale` (its tag, its direction, its CLDR record) and the **catalogs by domain** (the program's, `ui`'s, each package's); `.locale(tag)` sets them for a subtree, `Options.locale(tag)` for the run, the system's by default. Both go into `Env.fp`, so a switch is a miss for every size that holds text and nothing else.
- Label parameters take `L: Labelled` (`text`, `button`, `toggle`, `text_field`'s placeholder, `secure_field`, `link`, `label`, `picker`, `stepper`, `item`, `command`, `alert`, `alert_button`, `tab`, `menu_button`, `tooltip`, …); a plain `str` stays plain. The **matcher** resolves a message into the text a view shows (so layout, `text_content`, the semantic tree and the memo see the resolved text), and the view's fingerprint holds the message and its arguments.
- `cx.text(m)`, `cx.locale()` and `cx.catalog()` for `update` and jobs.
- Numbers lib/ui shows (a stepper's value, a slider's, a progress bar's percentage) through the locale's format.

### Mirroring

The cheapest correct first step: lay out as today, and where the layout **places** children, mirror x within the parent when the environment's direction is right-to-left: `x' = parent.x + parent.width - (x - parent.x) - width`. Because the API already says leading and trailing, almost everything follows by itself:

| Thing | In right-to-left | How |
| --- | --- | --- |
| `hstack`, a `list`'s row content, a `grid`'s columns | First child on the right | Placement mirrored |
| `HAlign`, `Alignment`, `Insets`, `padding(leading:, trailing:)` | Leading is the right | Placement mirrored (no change to the enums' meaning) |
| `split` and `SplitKeep.Leading` | The leading pane on the right, the divider dragged the other way | Placement mirrored; the drag's sign flips |
| `Placement.Leading`/`.Trailing` of popovers | Flip | Overlay placement reads the direction |
| Scroll bars | On the left (as browsers and most platforms do, *from memory*) | The scroll view's bar placement reads the direction |
| Text alignment | A paragraph's default alignment is leading, so right-aligned | std.font's `Align` chosen from the direction |
| Text itself, numbers, code, a field's caret in left-to-right text | Not mirrored | Glyph runs placed left to right inside their mirrored box |
| Icons | Directional ones flip (back and forward arrows, a disclosure triangle pointing at the content, a "reply" arrow); others must not (a clock, a check mark, a media player's play button, logos) | `.flips_in_rtl()` on an image or shape; default not |
| `.offset(x:, y:)`, custom drawing on a canvas | Physical; not mirrored | Documented; a program reads `e.direction` |
| Pointer and keys | Hit testing follows the mirrored boxes; Left and Right arrows in a slider, a picker, a tab list mean towards the start and the end | Keys read the direction |
| The semantic tree, the driver | Boxes as drawn; queries unchanged | none |

What this doesn't give: Hebrew or Arabic **text** in its right order. That is layer 4. A `qps-rtl` pseudo-locale (the pseudo-locale's text, right-to-left direction) tests mirroring without any of it, as Windows' mirrored pseudo-locale does (*from memory*).

### lib/ui's own strings

About twenty, listed under [[#what-myla-has-today]]. They become the `ui` domain's catalogs in `lib/ui/locales/` with a generated `lib/ui/messages.my` (a script, as `gen_ui_font.py` is, so the embedded library carries it), English and German first. The chord names are messages too: on German keyboards and in German Windows menus `Ctrl` is "Strg" and `Shift` "Umschalt" (*from memory*), and macOS shows symbols. A program adds a locale lib/ui lacks with `Options.messages("ui", catalog)`, which the same check verifies against lib/ui's reference.

### The semantic tree and the accessibility bridges

- `Semantic` gains the message a label came from (its domain, key and arguments), and the root the **language** of the window (its tag): AT-SPI's `Accessible.Locale` property, UI Automation's culture property, the mirror's `lang` attribute (the bridges of [[Project/Proposals/Accessibility]], D450 to D458). A screen reader picks its voice from it (*from memory*).
- Accessibility labels (`.accessibility_label(…)`, [[MYLA-1581]]) take `L: Labelled` too, so they are translated by the same catalogs; a catalog attribute is the natural home of a control's hint (`search.placeholder`, `search.hint`).

### The test driver, previews and pictures

- `ui.test(…)` runs in the **reference locale** unless told otherwise (`.locale("de")`), never the machine's: a test must not change with `LANG`.
- `by.message(msg.cancel())` finds the element whose label came from that message (with `by.message_key("files_deleted")` ignoring arguments); `by.label` keeps matching the shown text, so a test written against English labels keeps working in English and fails in German, which is what it should do.
- The recorder ([[MYLA-1556]]) already prefers an element's id over its label; it should take the message next, before the label, so a recorded session replays in any language. The automation protocol's JSON carries the message.
- Previews: `preview(model, deps).locale("de")` in the `Preview` builder (no change to the `#preview` attribute), and the preview host's protocol gets a `locale` command beside `theme`, so the VS Code panel can switch.
- Pictures per locale: a path convention (`tests/ui/pictures/files.de.png`), and the "every view at every size" generator (open in [[Project/GUI-plan/Testing-and-automation]]) gains locales, `qps` first.

### The audit's new findings

Built on [[MYLA-1582]]'s `app.audit()`, run in `qps`:

| Finding | Detectable? | How |
| --- | --- | --- |
| Text not from a message | Exactly, at run time | A `Label.Plain` with letters in it; user data (a file's name, a title the user typed) is plain too, so a view marks it (`.verbatim()`) or the test allows it by id |
| A string literal in a label position | Statically, a lint | `myla i18n check --lint`: a string or f-string literal with letters as the label argument of lib/ui's functions, through the self-hosted parser; the language server shows it as a warning in a program that has catalogs |
| Truncated or clipped text | Exactly | std.font's `TextLayout.truncated`, a text box larger than an ancestor's clip, an element outside the window |
| A message missing in a locale | Exactly | The resolver knows when it fell back to the reference |
| Concatenated messages | Partly | In `qps` each message is bracketed, so `[Delete]: [3 files]` in one text shows two messages glued together |

## Text

### Fonts and coverage

What the carried font and a font set with the system's faces cover (probe 3, characters other than spaces):

| Locale | Carried font lacks | Carried + DejaVu Sans + WenQuanYi Zen Hei lacks | Looks right? |
| --- | --- | --- | --- |
| German, French, Polish, Czech, Turkish | 0 | 0 | yes |
| Romanian (`ș ț`, Latin Extended-B) | 4 of 24 | 0 | yes with fallback |
| Vietnamese (Latin Extended Additional) | 3 of 24 | 0 | yes with fallback (mixed faces) |
| Greek | 17 of 20 | 0 | yes with fallback |
| Russian | 13 of 16 | 0 | yes with fallback |
| Chinese, Japanese, Korean | 6 of 9, 13 of 15, 10 of 13 | 0 | yes (WenQuanYi is TrueType) |
| Hebrew | 10 of 13 | 0 | **no**: drawn in logical order, so backwards |
| Arabic | 10 of 14 | 0 | **no**: backwards and unjoined |
| Hindi | 14 of 18 | 14 of 18 | **no**: no face had Devanagari; it would need shaping too |

![The probe's samples drawn by std.font from a font set of the carried Fira Code, DejaVu Sans and WenQuanYi Zen Hei, unshaped and in logical order: Latin, Greek, Cyrillic and CJK are right; Hebrew and Arabic are reversed and unjoined; Hindi is missing](internationalization-text-probe.png)

So the first version's text scope is: **the carried font widened** to Fira Code's Greek and Cyrillic and the Latin of Romanian and Vietnamese (Fira Code has Greek and Cyrillic, *from memory*; whether it covers Vietnamese is unverified, and the size is to be measured: the subset is 81 KB a face today), and **fallback in lib/ui** to the system's faces for what the carried font lacks (std.font's `FontSet` already does it; lib/ui uses one face today), which gives CJK wherever the system has a TrueType CJK face (Windows' are TrueType collections, *from memory*; on Linux Noto CJK is CFF, which needs [[MYLA-1279]], while WenQuanYi and Droid Sans Fallback are TrueType). Reading WenQuanYi (16.8 MB) and DejaVu Sans and parsing them took 241 ms in a checked build, so fallback faces are found once and loaded when a character needs them.

### Bidi

The bidirectional algorithm (UAX #9) orders the characters of a line for display: a Hebrew word in an English sentence, an English name or a number in Arabic text, mirrored brackets. Myla's rule of no libc means it is Myla code, as std.unicode's other algorithms are:

- **Data**: `Bidi_Class` for every code point (a field more in std.unicode's records, a few KB), `Bidi_Mirroring_Glyph` (a few hundred pairs) and `Bidi_Paired_Bracket` (*from memory*, about 130 pairs), from the UCD by the existing generator.
- **The algorithm**: levels, runs, weak and neutral types, brackets, the line's reordering; a few hundred to a thousand lines, tested against `BidiTest.txt` and `BidiCharacterTest.txt` as grapheme and line breaks are against theirs. 1 to 2 rounds ([[MYLA-1650]]).
- **Layout and editing**: std.font reorders each line after breaking it; a caret has a logical position and a visual one, which differ at a direction boundary; a selection becomes several rectangles; arrow keys move visually; hit testing maps back. The field, the editor and rich text in lib/ui all change. 2 to 3 rounds ([[MYLA-1651]]).

### Shaping

Arabic letters take one of four forms by their neighbours, and lam with alef is a ligature: std.font needs a joining-type table, GSUB's `init`, `medi`, `fina`, `isol`, `rlig` features with lookup type 4 (ligatures; it reads types 1 and 6 today) and GPOS's mark-to-base for vowel marks (no GPOS at all today). 2 to 3 rounds after bidi ([[MYLA-1652]]). Devanagari and the other Indic scripts reorder vowel signs, form conjuncts and need many more GSUB and GPOS features (HarfBuzz's Indic shaper is its largest, *from memory*): 4 rounds or more, out. Thai, Khmer and Burmese need dictionaries to break lines: out.

### Small things the probe found

std.font places a glyph for default-ignorable characters: Fluent's isolation marks (U+2068, U+2069), the direction marks (U+200E, U+200F) and the zero-width joiner come out as `.notdef` boxes in the carried font, and a soft hyphen (U+00AD) as a visible hyphen (probe 4). Text pasted from elsewhere contains them. A layout should skip them (and show a soft hyphen only where a line breaks at it) ([[MYLA-1647]]).

### The browser

A page draws on a canvas, so it gets nothing from the browser's text engine today. It could: the page's host could draw `Op.Text` with the canvas's `fillText` and measure with `measureText`, which brings shaping, bidi, system fonts and colour emoji at once. But carets and hit testing need each cluster's position (which `measureText` gives only per string), the pixels would differ from native ones, and the picture tests would need a second set. Not recommended for the first version; noted as the shortcut if complex scripts are wanted on the web before native. Input methods in the page come with the accessibility mirror's real `<input>` elements ([[MYLA-1589]]): the browser's composition events give them for free.

### Input methods

Step 5 of [[Project/GUI-plan]]. A text field needs a **preedit**: the text being composed, shown underlined at the caret and replaced when committed, and the platform needs the caret's position for its candidate window. Per platform (*from memory*):

- **Windows**: IMM32's composition messages (`WM_IME_STARTCOMPOSITION`, `WM_IME_COMPOSITION` with `ImmGetCompositionStringW`, `ImmSetCompositionWindow` for the candidate window's place), put by the runtime's window procedure into the ring as records, as keys are. Without handling them the system's default IME window already sends the committed text as `WM_CHAR`, so typing Chinese works crudely today (unverified). Text Services Framework (COM) is the modern path and much larger.
- **Linux**: XIM over X11 ([[MYLA-1044]]) is old and large; IBus has a D-Bus interface (input contexts, `ProcessKeyEvent`, commit and preedit signals), so std.dbus from the accessibility work (D453, [[MYLA-1584]]) makes IBus the cheaper path. Wayland's text-input protocol waits for a Wayland backend. Dead keys and compose sequences from the locale's Compose file are [[MYLA-1044]] already.
- **Browser**: the mirror's inputs.

3 to 5 rounds over the three, after bidi or without it ([[MYLA-1653]]). *Built in one lane in December 2026:* [[Architecture/UI/Input-methods]].

### Scope of the first version

**In**: left-to-right scripts that need no shaping, in the carried font widened by Greek, Cyrillic and the rest of Latin, and CJK through fallback to the system's TrueType faces; line breaking (UAX #14, there); default-ignorables skipped; right-to-left **layout** mirrored, text inside left to right.

**Deliberately out**: bidi text, Arabic and Indic shaping, vertical text, colour emoji, input methods (planned, separately), collation, non-Gregorian calendars, currency names, time zone names, ordinal plurals in catalogs (CLDR has them; added when asked). Each has a task in `backlog` or is named here; the owner decides them again after the first version is used.

## Tooling

- **`myla i18n`** (in the CLI, in Myla, using std.i18n's parser): `check` (the catalogs against the reference, the generated module current, optionally `--lint` for literals in label positions), `gen` (writes the module), `pseudo` (writes `qps.ftl` for translators' screenshots; the pseudo-locale itself is computed), `stats` (messages per locale, untranslated, unused). `myla test` in a project runs `check`; CI runs it as it runs `check-seed.sh`.
- **Extraction** isn't needed: messages are declared in the reference catalog first, as types are declared before use. What is needed is the reverse report: messages no code uses (the generated functions without callers; the language server's references give it).
- **The language server**: go to a message's definition lands on the generated function (works today: it is Myla source), and the generator writes each function's catalog line, so a second jump reaches the `.ftl`; hover should show the translations, which the generated comment holds, but hover shows signatures only today (no comment text is read in `tools/lsp/features.my`), so it needs hover to show the comment above a declaration, useful beyond messages; diagnostics in an open `.ftl` file from the same check. [[MYLA-1645]].
- **Exchanging catalogs with translators**: `.ftl` is the exchange format. XLIFF 1.2/2.0 and PO export (*from memory*: what most commercial tools and Weblate import) only if the owner works with a translation vendor; not worth building before someone asks.

## Options

| | A1: the recommended path | A2: messages first, no UI changes | B: plain Myla now |
| --- | --- | --- | --- |
| What | A with messages as values, std.i18n, `myla i18n`, CLDR subset, lib/ui's environment, driver, audit, mirroring, the widened font and fallback | A's catalogs and module and std.i18n; programs resolve with `cat.text(m)` and pass strings to lib/ui | Option B's records in programs; no toolchain work |
| Rounds | about 12 | 3 | 0 (a pattern documented) |
| Gives | Translated, mirrored, tested UIs; lib/ui itself translated | Translated texts; no lazy switching, no `by.message`, lib/ui's strings English | Translations in Myla only |
| Language or compiler change | none (a manifest table) | none | none |
| Risk | lib/ui's label parameters generic (many signatures); the memo's keys | The views' code changes twice when lib/ui takes messages later | Every program rewrites for catalogs later |

## Recommendation

**A1.** Catalogs in a Fluent subset, compiled by `myla i18n` into typed constructors of message values; lib/ui resolving them from its environment; a CLDR subset per shipped locale; right-to-left as mirroring; text widened by fonts, not by shaping, in the first version.

The reasons:

- Messages as values are the one design in which a view needs no locale, a switch is one environment change, a kept status follows the language, the semantic tree knows a text's message and tests don't depend on translations. The probe ran it on today's lib/ui through `with_env`.
- Typed constructors make the program's side as checked as option B, while translators edit a format their tools read; the check found every error planted in a German catalog.
- No language, checker or seed work: it is std, lib/ui, a CLI command and a manifest table; the generated module is ordinary Myla that the language server already understands.
- Locale data costs only what is shipped (verified), and formatting is the same on every target.
- Text that needs bidi and shaping is the expensive layer, and the first version is useful without it: most languages by speakers that use Latin, Greek, Cyrillic or CJK script work with fonts alone.

### Order of work

1. **std.i18n** ([[MYLA-1631]]): messages, the Fluent subset, plural rules parsed once, catalogs with layers and domains, negotiation, `qps` and `qps-rtl`. Proof: CLDR's plural samples as tests; the probe's four catalogs.
2. **In parallel**: the CLDR subset and its generator ([[MYLA-1632]]), then formatting ([[MYLA-1633]]); the `myla i18n` command and the manifest table ([[MYLA-1634]]); the system's locale ([[MYLA-1638]]).
3. **lib/ui**: the locale and catalogs in the environment, labels as messages resolved by the matcher, `cx.text` ([[MYLA-1635]]); the driver, recorder and protocol ([[MYLA-1636]]); lib/ui's own strings in English and German ([[MYLA-1637]]); the driver failing a press outside the window ([[MYLA-1642]]). Proof: `examples/ui_todo.my` in German, its tests by message.
4. **The proof program: Genbeya Lite in German** ([[MYLA-1640]]), with a language picker, its tests in both languages, pictures per locale; then **the audit under `qps`** ([[MYLA-1641]]) and **previews per locale** ([[MYLA-1643]]).
5. **Right-to-left mirroring** ([[MYLA-1644]]). Proof: Genbeya Lite in `qps-rtl`, pictures checked by eye by the owner.
6. **Text, first part**: default-ignorables ([[MYLA-1647]]), the carried font widened ([[MYLA-1648]]), fallback in lib/ui ([[MYLA-1649]]); CFF ([[MYLA-1279]]) if Noto CJK matters. Proof: a Greek, a Russian and a Japanese locale of the to-do list.
7. **Time zones** ([[MYLA-1639]]), the language server ([[MYLA-1645]]) and catalogs loaded at run time ([[MYLA-1646]]) whenever a lane is free.
8. **Decided again after use**: bidi ([[MYLA-1650]], [[MYLA-1651]]), Arabic shaping ([[MYLA-1652]]), input methods ([[MYLA-1653]]), collation ([[MYLA-1654]]).

Steps 1 to 6 are about 12 rounds, 7 to 8 if two lanes run side by side in steps 2 and 3.

### Risks

- **Many signatures change** in lib/ui when labels become generic; a generic function can't be a function value or partially applied, so code that passes `text` as a value breaks (none found by the probe, not searched exhaustively). Mitigation: keep `text_str` aliases if any use appears.
- **The memo** must key a text by its message and the environment's locale, or a switch shows stale sizes ([[Architecture/UI#layout]]'s rule); `tests/ui/memo_test.my` gains a scene that switches locale.
- **Plural rules from memory** in this probe; the real ones come from CLDR's files, with their samples as tests.
- **Fluent's tools** reading the subset is assumed, not checked here; the subset is designed to stay valid Fluent so that the assumption is cheap to keep.
- **Right-to-left without bidi** will look wrong to a Hebrew or Arabic reader as soon as text appears; it is a test of layout, not a feature to ship to them.
- **Interpreted speed**: 9 ms to build a catalog and 1.7 ms a message in the probe's interpreter run; parsing rules once and keeping catalogs per run make it a start-up cost only.

## The probes

Throwaway programs in the session's scratch folder, not committed; each ran natively on x86-64 Linux with the tools of `512220da` (the UI probe and the stand-in for generic labels also under `myla interp`).

### 1. A catalog pipeline in Myla

`i18n.my` (747 lines: plural rules from data, the Fluent subset's parser, catalogs with fallback layers, numbers with the locale's separators, the pseudo-locale), `gen.my` (319 lines: the check and the generator), four catalogs (`en`, `de`, `fr`, `pl`) and a broken German one. The check's output on the broken catalog is under [[#a-catalog-files-compiled-to-a-typed-module]]; on the good ones `0 errors, 1 warnings` (Polish has no `title`). The program (`app.my`) with `LANG=pl_PL.UTF-8`:

```text
system: pl-PL -> pl: Files
en: Cancel | No files deleted; One file deleted; 2 files deleted; 5 files deleted; 22 files deleted; 1,234 files deleted;
    Alex invited you to her party / Sam invited you to their party / Files
de: Abbrechen | Keine Dateien gelöscht; Eine Datei gelöscht; 2 Dateien gelöscht; 5 Dateien gelöscht; 22 Dateien gelöscht; 1.234 Dateien gelöscht;
    Alex hat dich zu ihrer Party eingeladen / Sam hat dich zur Party eingeladen / Dateien
fr: Annuler | Aucun fichier supprimé; 1 fichier supprimé; 2 fichiers supprimés; 5 fichiers supprimés; 22 fichiers supprimés; 1 234 fichiers supprimés;
    Alex vous invite à sa fête / Sam vous invite à sa fête / Fichiers
pl: Anuluj | Nie usunięto żadnych plików; Usunięto jeden plik; Usunięto 2 pliki; Usunięto 5 plików; Usunięto 22 pliki; Usunięto 1 234 pliki;
    Alex zaprosiła cię na swoją imprezę / Sam zaprasza cię na imprezę / Files
qps: [Çáñçél···] | [Ñö fïléš délétéd······]; [Öñé fïlé délétéd······]; [2 fïléš délétéd·····]; …
    [Alex ïñvïtéd ýöü tö hér pártý········] / [Sam ïñvïtéd ýöü tö théïr pártý·········] / [Fïléš··]
true
resolve: 1239 ns a message (2387895 bytes); catalog("pl"): 19155 ns
```

(`true`: two `msg.files_deleted(3)` are equal values.) Sizes and the interpreter's times are quoted above. The pseudo-locale uses only letters of Latin-1 and Latin Extended-A, so the carried font draws it.

### 2. Options B and C

`optB/` (a record of functions, a module per locale, a `match` for Polish plurals) printed `Anuluj | Nie usunięto żadnych plików; Usunięto 22 pliki; Usunięto 25 plików | Alex zaprosiła cię na swoją imprezę`, and a German module without `invited` failed to check with `missing field(s) in 'messages.Messages' literal: invited`. `optC/` (a map with English keys) printed a German "Abbrechen" and "5 Dateien gelöscht" and an English invitation for a key with a trailing space, silently.

### 3. What the fonts cover

`fonts_probe.my`: fifteen samples through the carried regular face alone and through a `FontSet` of it, DejaVu Sans (6,253 glyphs) and WenQuanYi Zen Hei (44,960 glyphs, a TrueType collection), counted with `face_for` and `glyph`, drawn at 22 px into the picture above (table under [[#fonts-and-coverage]]).

### 4. Default-ignorables

`ignorables.my`: `layout(carried, "a\u{2068}b")` places three glyphs, the middle one glyph 0, for U+2068, U+2069, U+200E, U+200F and U+200D; U+00AD has glyph 365 (a visible hyphen) and U+200B glyph 276.

### 5. What a binary carries

`dce/`: a module of four 50,000-byte constants, each behind a function. Hello world 24,352 bytes; a program calling one function 74,416; one reaching all four through a `match` 249,584. Unreferenced constants and functions are not in the binary, so per-locale data in std costs only the locales a program ships.

### 6. Messages in a lib/ui program

`ui_app.my` and `label_probe.my`, quoted under [[#dispatch-without-globals]]; `env_stale.my` checked that a `with_env` view follows both what its closure captured and the environment's values across frames (it does), which the UI probe relies on.

## Proposed decisions

> Decided by the owner on 2026-12-10 and recorded in [[Project/Decisions]] (D480 to D488), with these answers to the open questions: (1) Fluent; (2) messages must be usable in any program, a command-line tool included, which D480 gives; (3) the generated module is committed; (4) `en-GB` (the reference), `en-US` and `de-CH` first, then French, Italian and Vietnamese; (5) right-to-left, mirroring included, later (D486 as recorded differs from the row below); (6) catalogs loaded at run time later.

For the owner to accept, change or reject; not recorded in [[Project/Decisions]].

| # | Decision | Rationale |
| --- | --- | --- |
| D480 | **Messages are values.** A program's translatable texts are `i18n.Message`s (a domain, a key, typed arguments) made by generated functions (`msg.files_deleted(n)`), resolved against a `Catalog` where they are shown: by lib/ui from its environment, by `cx.text(m)` in `update`, by `cat.text(m)` elsewhere | A view needs no locale, a switch is one environment change, a kept message follows the language, the semantic tree and tests know a text's message; the probe ran the shape on today's lib/ui |
| D481 | **Catalogs are files in a strict subset of Fluent's syntax**, `locales/<tag>.ftl`, the reference locale's (English unless `myla.toml` says otherwise) defining the messages; its comments give the arguments' types by Mozilla's `Variables:` convention, else `int` for a variable that selects by number and `str` otherwise; no term parameters, custom functions or isolation marks | Translators edit text in a format their tools read; the subset is closed enough to check; files stay valid Fluent |
| D482 | **`myla i18n` checks and generates**: every locale against the reference (unknown messages and variables, selects without a default and syntax are errors; untranslated messages and plural keys a locale never chooses are warnings) and the typed module, generated and committed; `myla test` and CI run the check; a `[i18n]` table in `myla.toml`; no build hook, no loader or checker change, no seed stage | The compiler then checks every use; a committed module is ordinary source the language server understands; nothing in the compiler uses the feature (D207) |
| D483 | **No global locale.** lib/ui keeps the locale and the catalogs by domain in its environment (`.locale(tag)`, `Options.locale`, the system's by default, part of `Env.fp`); jobs return messages or capture a catalog; programs without a window hold a `Catalog`; tests choose their locale and default to the reference, never the machine's | Myla has no globals or trait objects; the environment is how a theme already reaches every view |
| D484 | **Locale data is a CLDR subset generated into std, one module per locale** (plural rules as data, number symbols and patterns, month and weekday names, date, time, relative-time and list patterns), by a script from CLDR's release, and carried only for the locales a program ships; formatting is Myla's own and the same on every target (no libc locale, ICU or `Intl`) | About 1 to 2 KB a locale; unreferenced constants aren't in a binary (verified); pictures must match across targets |
| D485 | **lib/ui's own strings are the `ui` domain's catalogs**, English and German first, the chord names included; a program may add a locale lib/ui lacks, checked against lib/ui's reference | A library's strings must be translatable without the program passing anything down |
| D486 | **Right-to-left is first a mirroring of layout**: a direction in the environment from the locale, applied where lib/ui places children; text, numbers and code stay left to right; directional icons flip by `.flips_in_rtl()`; a `qps-rtl` pseudo-locale tests it | The API already says leading and trailing; mirroring is a round, bidi text several |
| D487 | **The first version's text scope**: scripts written left to right without shaping, in the carried font widened by Greek, Cyrillic and the rest of Latin, plus the system's TrueType faces by fallback (CJK); default-ignorables skipped. Bidi, shaping, vertical text, colour emoji, collation and input methods are decided again after it is used | The probe drew Latin, Greek, Cyrillic and CJK right with fonts alone, Hebrew and Arabic wrong without bidi and shaping |
| D488 | **Pseudo-locales are built in**: `qps` (letters made accented look-alikes within the carried font, about 40 % longer, each message bracketed) and `qps-rtl`; the audit runs under them and reports plain text, truncation, clipping and elements outside the window | Untranslated, clipped and concatenated text shows without a translator; the probe's own press outside the window went unreported |

## Tasks

Filed in `backlog` for the recommended path; none is started. [[MYLA-1630]] is this round.

| Task | What | After |
| --- | --- | --- |
| [[MYLA-1631]] | std.i18n: messages, the Fluent subset, plural rules, catalogs with layers and domains, negotiation, pseudo-locales (D480, D481, D488) | |
| [[MYLA-1632]] | std: the CLDR subset, one module per locale, and its generator (D484) | |
| [[MYLA-1633]] | std.i18n: formatting numbers, percent, currency, dates, times, relative times and lists (D484) | [[MYLA-1631]], [[MYLA-1632]] |
| [[MYLA-1634]] | `myla i18n`: check, gen, pseudo, stats; `[i18n]` in `myla.toml`; `myla test` and CI (D482) | [[MYLA-1631]] |
| [[MYLA-1635]] | ui: the locale and catalogs in the environment, labels as messages resolved by the matcher, `cx.text` (D480, D483) | [[MYLA-1631]] |
| [[MYLA-1636]] | ui: the driver's locale, `by.message`, the recorder and the protocol carrying messages, the window's language in the tree (D483) | [[MYLA-1635]] |
| [[MYLA-1637]] | ui: lib/ui's own strings as the `ui` domain, English and German (D485) | [[MYLA-1634]], [[MYLA-1635]] |
| [[MYLA-1638]] | std: the system's locales on Linux, Windows, the browser and WASI; `MYLA_LOCALE` | [[MYLA-1631]] |
| [[MYLA-1639]] | std.time: time zones and local time (TZif, Windows, the browser) | |
| [[MYLA-1640]] | Genbeya Lite in German: catalogs, a language picker, tests and pictures in both | [[MYLA-1636]], [[MYLA-1637]] |
| [[MYLA-1641]] | ui: the audit under the pseudo-locales; the lint of literals in label positions (D488) | [[MYLA-1582]], [[MYLA-1635]] |
| [[MYLA-1642]] | ui: the test driver fails an action whose point is outside the window or clipped away | |
| [[MYLA-1643]] | ui: previews and pictures per locale | [[MYLA-1635]] |
| [[MYLA-1644]] | ui: right-to-left mirroring and `qps-rtl` (D486) | [[MYLA-1635]] |
| [[MYLA-1645]] | Language server: catalogs (diagnostics in `.ftl`, hover with translations, definition into the catalog) | [[MYLA-1634]] |
| [[MYLA-1646]] | std.i18n: catalogs loaded at run time, checked against the reference's signatures | [[MYLA-1634]] |
| [[MYLA-1647]] | std.font: default-ignorable characters take no glyph; the soft hyphen | |
| [[MYLA-1648]] | ui: the carried font's subset widened (Greek, Cyrillic, Latin Extended-B and Additional), measured (D487) | |
| [[MYLA-1649]] | ui: font fallback to the system's faces (D487) | |
| [[MYLA-1650]] | std.unicode: the bidirectional algorithm (UAX #9), with conformance | decision after the first version |
| [[MYLA-1651]] | std.font and ui: bidi text in layout, carets, selection and fields | [[MYLA-1650]] |
| [[MYLA-1652]] | std.font: Arabic shaping (joining, GSUB ligatures, GPOS marks) | [[MYLA-1651]], [[MYLA-1279]] |
| [[MYLA-1653]] | ui and std.window: input methods (preedit in fields; IMM32, IBus over std.dbus, the browser's inputs) | [[MYLA-1584]], [[MYLA-1589]] |
| [[MYLA-1654]] | std: sorting text for people (normalisation, a natural sort, later collation) | |

## Open questions for the owner

1. **The catalog format**: a strict subset of Fluent, valid for translators' tools, types in comments (recommended), or an own syntax with explicit signatures (`files_deleted(n: int) = …`), nicer for a programmer and readable by no tool?
2. **Messages as values resolved by lib/ui** (recommended), or strings made in `body` from a record in the model (option B's dispatch, no lib/ui change, but no lazy switching and tests by translated label)?
3. **The generated module committed** and checked in CI (recommended), or generated by the loader at every build from `locales/` (nothing to keep current, but the loader and the language server learn a second source language)?
4. **The first languages**: English and German, with Genbeya Lite as the proof (recommended)? Which language does the owner want most, and is there someone to check a translation?
5. **Right-to-left mirroring before bidi text** (recommended, tested with `qps-rtl` only), or both together later when someone needs Hebrew or Arabic?
6. **Catalogs loaded at run time** (a locale added without recompiling) in the first version, or later (recommended: later, the runtime already has what it needs)?
