# i18n_cli

A command-line program in English (en-GB, the reference, and en-US), Swiss
German, French, Italian (each with Switzerland's numbers in fr-CH and it-CH)
and Vietnamese, and the pseudo-locale `qps`: its texts are messages of the catalogs in
`locales/`, made by the functions of `src/msg.my`, which `myla i18n gen`
writes from them; numbers, dates, lists and relative times come from the
locales' CLDR data. The walk-through is the wiki's
[Translating a program](../../docs/Tutorial/Translating-a-program.md).

```sh
myla run -- --locale de-CH      # or en-GB, fr, fr-CH, it, vi, qps; without it the system's
LANG=de_CH.UTF-8 myla run
myla i18n check                 # the catalogs against en-GB.ftl, the module current
myla i18n stats                 # how far each language is
myla i18n gen                   # after changing a catalog
myla test                       # its cases, and the check
```

Its output in each locale is pinned in `tests/burn/test_examples_run.py`
(`PROJECT_RUNS`), and `tests/burn/test_i18n.py` runs it on aarch64, Windows
(Wine) and WASI.
