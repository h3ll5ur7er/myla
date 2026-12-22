# std.locale_*

How a language and region write numbers, dates, currencies and lists. Import the ones your program needs and hand them to the functions of [[Language/Standard-library/I18n]].

```myla
import std.i18n as i18n
import std.locale_en_gb as en_gb
import std.locale_it as it

fun main() {
    for loc in [en_gb.locale(), it.locale()] {
        print(i18n.number(1234567.5, loc))
        print(i18n.list(["1", "2", "3"], loc))
    }
}
// output:
// 1,234,567.5
// 1, 2 and 3
// 1.234.567,5
// 1, 2 e 3
```

[TOC]

## The modules

| Module | Tag | Language |
| --- | --- | --- |
| `std.locale_en_gb` | `en-GB` | English, United Kingdom |
| `std.locale_en_us` | `en-US` | English, United States |
| `std.locale_de` | `de` | German |
| `std.locale_de_ch` | `de-CH` | German, Switzerland |
| `std.locale_fr` | `fr` | French |
| `std.locale_fr_ch` | `fr-CH` | French, Switzerland |
| `std.locale_it` | `it` | Italian |
| `std.locale_it_ch` | `it-CH` | Italian, Switzerland |
| `std.locale_vi` | `vi` | Vietnamese |

Each has two functions:

| Function | Gives |
| --- | --- |
| `locale() -> Locale` | what the functions of `std.i18n` want |
| `data() -> LocaleData` | the same as raw data |

Only the locales you import are in your program. The first adds about 116 KB to it, each further one about 10 KB.

## The data

To change a detail, take the `data()` of a locale, change a field, and make a locale of it again:

```myla
import std.i18n as i18n
import std.locale_de as de

fun main() {
    var mine = de.data()
    mine.group = " "
    print(i18n.integer(1234567, i18n.locale_of(mine)))
}
// output:
// 1 234 567
```

| Field of `LocaleData` | Is | For `de-CH` |
| --- | --- | --- |
| `tag` | its name | `de-CH` |
| `decimal`, `group`, `minus` | the signs in numbers | `.`, `'`, `-` |
| `currency_decimal` | the sign before the cents, where it differs from other numbers: Swiss French writes `1'234,5` but `1'234.50 CHF` | `.` |
| `min_grouping` | how many digits must stand before the first separator: with 2, `1234` but `12.345` | 1 |
| `percent` | `#` is the number | `#%` |
| `currencies` | for each a `Currency`: `code`, `positive`, `negative`, `digits` | `CHF #`, `CHF-#`, 2 |
| `months_wide`, `months_abbr`, `days_wide` | names of the months from January, of the days from Monday | `Januar`, `Jan.`, `Montag` |
| `date_patterns`, `time_patterns`, `datetime_patterns` | full, long, medium, short | `d. MMMM y`, `HH:mm`, `{1}' um '{0}` |
| `am`, `pm`, `utc_short`, `utc_long` | words used in times | `UTC`, `Koordinierte Weltzeit` |
| `list_and`, `list_or` | how a list starts, goes on, ends, and looks with two | `{0} und {1}` |
| `relative` | words for near times | `gestern` |
| `plural`, `ordinal` | the rules for plural forms and for 1st, 2nd | `one: i = 1 and v = 0` |

The data comes from the Unicode CLDR, which operating systems and browsers use too.

## Pitfalls

- **Only imported locales are in your program.** A reader with another one gets the fallback you choose.
- **A locale that isn't in the list** has no module. Take the nearest one and change its data.
- **Some spaces are special**: French puts a narrow space between groups of digits, which looks like a space and isn't equal to one. Keep that in mind when you compare texts in a test.

## See also

[[Language/Standard-library/I18n]], the lesson [[Tutorial/Translating-a-program]].
