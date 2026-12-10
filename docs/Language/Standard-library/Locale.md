# std.locale_*

The data of each shipped locale, one module a locale (D484, [[MYLA-1632]]): `std.locale_en_gb` (the owner's reference locale), `std.locale_en_us`, `std.locale_de_ch`, `std.locale_de` (what de-CH's catalogs fall back to), `std.locale_fr`, `std.locale_it` and `std.locale_vi`. Each has `locale() -> i18n.Locale`, the data with its plural rules parsed, which [[Language/Standard-library/I18n]]'s formatting functions and a catalog's layers take, and `data() -> i18n.LocaleData`, the record as it is. A program carries the modules it imports and nothing else, and a `myla check` of one that imports none reads none.

```myla
import std.i18n as i18n
import std.locale_fr as fr
import std.locale_it as it

fun main() {
    print(i18n.number(1234567.5, it.locale()) + " | " + i18n.integer(1234, it.locale()))
    print(i18n.list(["un", "deux", "trois"], fr.locale()))
    print(fr.locale().plural(1000000).key())
}
// output:
// 1.234.567,5 | 1234
// un, deux et trois
// many
```

## What a record holds

| Field | What | de-CH |
| --- | --- | --- |
| `plural`, `ordinal` | CLDR's cardinal and ordinal plural rules | `one: i = 1 and v = 0`, `` |
| `decimal`, `group`, `minus`, `min_grouping` | Number symbols; the least count of digits before a group separator (it: 2, so `1234` but `12.345`) | `.`, `'`, `-`, 1 |
| `percent` | The percent pattern, `#` the number | `#%` |
| `currencies` | `Currency { code, positive, negative, digits }` for EUR, USD, GBP, CHF, JPY, VND, CAD, AUD, CNY and SEK, the patterns with `#` for the number | `CHF #`, `CHF-#`, 2 |
| `months_wide`, `months_abbr`, `days_wide` | Month names (January first) as dates use them, weekday names (Monday first) | `Januar`, `Jan.`, `Montag` |
| `date_patterns`, `time_patterns`, `datetime_patterns` | Full, long, medium and short, in CLDR's pattern syntax; the date-time ones with `{1}` the date and `{0}` the time | `d. MMMM y`, `HH:mm`, `{1}' um '{0}` |
| `am`, `pm`, `utc_short`, `utc_long` | Day periods; UTC's names in the long and full times | `AM`, `PM`, `UTC`, `Koordinierte Weltzeit` |
| `list_and`, `list_or` | List patterns: start, middle, end, two | `{0}, {1}`, `{0} und {1}` |
| `relative` | Relative times: `day:-1` → `gestern`, `day:past:one` → `vor {0} Tag` | |

A module is about 5 to 6 KB of source; in a binary the first locale with its formatting costs about 116 KB (std.i18n's code, the shortest-decimal conversion of std.num), each further one about 9.5 KB (hello world 24,400 bytes, one locale's `number` 140,472, all seven 206,816; 2026-12-10, on `bc9881db`'s tools).

## Where the data comes from

`scripts/gen_std_cldr.py` writes the modules. There is no CLDR release in the repository, so it asks Node's `Intl`, which carries ICU and CLDR (when it ran: Node v22.23.5, ICU 78.3, **CLDR 48.0**; each module names its versions): number symbols and patterns from `NumberFormat.formatToParts`, currencies, month and weekday names, date and time patterns rebuilt in CLDR's syntax from `DateTimeFormat.formatToParts` (every field checked against the name tables, a pattern that doesn't rebuild stops the generator), list patterns from `ListFormat`, relative times from `RelativeTimeFormat` (the named ones where `numeric: "auto"` differs from the number's form).

`Intl` doesn't give the plural rules' text, only their choices: the rules in the generator were **typed from memory** in CLDR's syntax and are checked against `Intl.PluralRules` before anything is written, over the integers 0 to 3,000 and millions, decimals with one to three fraction digits, and every integer's ordinal; a rule that chooses otherwise stops the generator. They are:

| Language | Cardinal | Ordinal |
| --- | --- | --- |
| en | `one: i = 1 and v = 0` | `one: n % 10 = 1 and n % 100 != 11; two: n % 10 = 2 and n % 100 != 12; few: n % 10 = 3 and n % 100 != 13` |
| de | `one: i = 1 and v = 0` | |
| fr | `one: i = 0,1; many: e = 0 and i != 0 and i % 1000000 = 0 and v = 0 or e != 0..5` | `one: n = 1` |
| it | `one: i = 1 and v = 0; many: e = 0 and i != 0 and i % 1000000 = 0 and v = 0 or e != 0..5` | `many: n = 11,8,80,800` |
| vi | | `one: n = 1` |

`e` (the exponent of a compact number) is always 0 here. Two things in CLDR 48 that differ from what one might expect: de-CH groups with an ASCII apostrophe (`1'234.50`, U+0027), not with `’`, and en-US puts a narrow no-break space (U+202F) before `AM` and `PM`; std.i18n follows CLDR in both.

```sh
scripts/gen_std_cldr.py            # write lib/std/locale_*.my
scripts/gen_std_cldr.py --check    # exit 1 if a module isn't what it would write
scripts/gen_std_cldr.py --oracle   # write tests/burn/data/i18n_oracle.json, Intl's answers
```

A locale is added by adding its tag to `LOCALES` in the generator (and its language's rules to `RULES`), to `data_tags` in [[selfhost/i18n_cmd.my]] (a test checks the two lists agree), running the generator and `--oracle`, and bootstrapping.
