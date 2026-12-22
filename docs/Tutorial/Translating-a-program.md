# Translating a program

Lesson 23 of the [[Tutorial]].

A program that speaks more than one language keeps its texts out of its code: in **catalogs**, one file a locale, which translators edit. Myla checks them against each other and turns them into ordinary functions, so a missing or misspelt message is an error before the program runs. This lesson walks through the example `examples/i18n_cli/`, a command-line program in English, German, French, Italian and Vietnamese; the same works in a program with a window. The reference is [[Language/Standard-library/I18n]].

[TOC]

## 1. Say where the catalogs are

A project names its catalogs in `myla.toml`; every key has a default, so `[i18n]` alone is enough:

```toml
[package]
name = "i18n_cli"
version = "0.1.0"

[i18n]
reference = "en-GB"     # the locale whose catalog defines the messages
locales = "locales"     # one <tag>.ftl per locale
module = "src/msg.my"   # what `myla i18n gen` writes
```

## 2. Write the reference catalog

`locales/en-GB.ftl` declares every message. The syntax is Fluent's (translators' tools read it): `id = text`, `{ $name }` for an argument, and a select for what changes with a number or a word. The comment above a message is for the translator; its `Variables:` lines give the arguments' types, which become the function's parameters:

```text
# The button that closes a dialog and changes nothing.
cancel = Cancel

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

`[0]` is the exact number 0, `[one]` the plural category CLDR gives 1 in English, and `*[other]` the default, which every select must have. `{ NUMBER($size, maximumFractionDigits: 1) }` and `{ DATETIME($when, dateStyle: "long") }` format by the reader's locale.

## 3. Generate the module

```sh
myla i18n gen
```

writes `src/msg.my`: a function per message that returns a `Message` (a value: its key and its arguments, not yet text), and `catalog(tag)`, which gives the catalog that turns messages into text for a locale. Commit it beside the catalogs; it is ordinary Myla, so the editor finds `msg.files_deleted` and shows its texts.

```myla fragment
// src/msg.my, as `myla i18n gen` writes it (cut)
// Shown after files were deleted.
// en-GB: {$n -> [0] No files deleted [one] One file deleted *[other] {$n} files deleted}
// de-CH: {$n -> [0] Keine Dateien gelöscht [one] Eine Datei gelöscht *[other] {$n} Dateien gelöscht}
pub fun files_deleted(n: int) -> Message {
    return Message { domain: DOMAIN, key: "files_deleted", args: [("n", Arg.Int(n as int64))] }
}
```

## 4. Use the messages

The program gets a catalog once, for the locale it was asked for or the system's (`LANG`, `LANGUAGE`, Windows' languages; `MYLA_LOCALE` over them), and asks it for text where it prints:

```myla fragment
import std.process as process
import std.i18n as i18n
import msg

fun main() {
    let cat = msg.catalog_for(i18n.system_locales())
    print(cat.text(msg.cancel()))
    for n in [0, 1, 2, 1234] {
        print(cat.text(msg.files_deleted(n)))
    }
    print(cat.text(msg.invited("Alex", "female")))
    print(i18n.number(1234567.891, cat.locale()))
}
```

`msg.files_deleted("x")`, `msg.files_deleted()` and a misspelt `msg.file_deleted(n)` don't compile. Numbers, dates, lists and relative times without a message are formatted by the locale's data directly: `i18n.number`, `i18n.date`, `i18n.list`, `i18n.relative`.

## 5. Add a locale

A translator copies the reference and translates it, `locales/de-CH.ftl`:

```text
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

A locale translates what it needs: `locales/en-US.ftl` of the example holds only `colour_scheme = Color scheme` and its own `language`, and takes the rest from en-GB (with American dates). Then `myla i18n gen` again, and the program speaks Swiss German:

```text
$ myla run -- --locale de-CH
Deutsch (de-CH)
Abbrechen | Farbschema
Keine Dateien gelöscht; Eine Datei gelöscht; 2 Dateien gelöscht; 1'234 Dateien gelöscht
Alex hat dich zu ihrer Party eingeladen; Sam hat dich zur Party eingeladen
Bericht der Dateien vom 25. Dezember 2026 um 21:30: 1'234.6 MB, 3. Platz
1'234'567.891 | 26% | CHF-1'234.50
Freitag, 25. Dezember 2026 | 25.12.26 | 21:30
Alex, Sam und Kim | vor 3 Tagen | morgen
```

### Another language, step by step

To add French:

1. Copy `locales/en-GB.ftl` to `locales/fr.ftl`. The file's name is the language's tag; use the language alone (`fr`), so that readers in France, Switzerland and Canada all get it.
2. Translate the texts. Keep the names on the left and the arguments in braces as they are; move an argument to where the language wants it.
3. Give each select the forms the language has. French has one more than English, `[many]` for round millions (`1 000 000 de fichiers`); Vietnamese has only one, so its text needs no select at all. A form you forgot is a warning of `myla i18n check`.
4. Run `myla i18n gen`, then `myla run -- --locale fr`.

```text
files_deleted = { $n ->
    [0] Aucun fichier supprimé
    [one] Un fichier supprimé
    [many] { $n } de fichiers supprimés
   *[other] { $n } fichiers supprimés
}
```

A region writes numbers and dates its own way: 1 234,6 in France is 1'234,6 in Switzerland. For that, a second catalog with the region's tag, `locales/fr-CH.ftl`, needs only what differs, here one line:

```text
language = Français de Suisse ({ $tag })
```

It takes the other texts from `fr.ftl`. A reader from a region without a catalog (`fr-BE`) gets the language's, a reader of a language you don't ship the reference's.

`myla i18n stats` says how far each language is:

```text
en-GB  6 messages, the reference
de-CH  6 of 6 translated (100%)
en-US  2 of its own, 4 from en-GB
fr     6 of 6 translated (100%)
fr-CH  1 of its own, 5 from fr
…
```

Let a person who speaks the language read the texts in the running program before you ship it.

`--locale qps` shows the pseudo-locale: every text accented, longer and in brackets (`[Çáñçéĺ···]`), so that a text that isn't a message, or one that doesn't fit, shows before anyone translates.

## 6. Check the catalogs

```sh
myla i18n check
```

compares every locale with the reference and the module with the catalogs. A mistake is an error with its line and how to fix it; a missing translation is a warning. On a German catalog with mistakes:

```text
error: locales/de-CH.ftl:1: 'cancel' has no argument $count (it has none)
warning: locales/de-CH.ftl:5: 'files_deleted': [few] is no plural category of 'de-CH' and is never chosen
error: locales/de-CH.ftl:9:11: a select needs exactly one default variant, *[other] …; it has none
error: locales/de-CH.ftl:16: 'titel' is no message of the reference locale (en-GB.ftl); remove it or add it there (did you mean 'title'?)
warning: locales/de-CH.ftl: 'title' isn't translated; 'de-CH' shows the reference's text
…
```

`myla test` runs the check in a project with `[i18n]`, so a broken translation or a module you forgot to regenerate fails the tests.

## 7. In a window

A program with a window passes messages to its views instead of strings, and lib/ui makes them text in the window's language, which a user can switch while it runs: [[Tutorial/Building-a-user-interface#speaking-more-than-one-language]].

## Common mistakes

- **Changing a catalog without running `myla i18n gen`**: the program still shows the old text. `myla i18n check` says so.
- **Building a sentence from pieces** in the code, such as `n + " files"`: other languages order words differently. Make the whole sentence one message with an argument.
- **Printing a `Message`**: it is not a text yet. Ask the catalog: `cat.text(msg.cancel())`.

## Summary

- Catalogs hold the texts, one file for each language; `myla i18n gen` turns them into functions.
- `cat.text(msg.name(arguments))` gives the text in the reader's language.
- `myla i18n check` finds what is missing or wrong, `myla i18n stats` counts what is translated.
- A language's catalog is named by the language (`fr`); a region's (`fr-CH`) holds only what differs.

## Look it up

[[Language/Standard-library/I18n]], [[Language/Standard-library/Locale]].

This was the last lesson. From here: the [[Language]] reference, the [[Language/Standard-library]], and the example programs listed in [[Getting started#the-examples-in-reading-order]].
