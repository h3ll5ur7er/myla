#!/usr/bin/env python3
"""Generate the locale modules of `lib/std/` (`locale_en_gb.my`, …) from CLDR,
as ICU ships it (D484, MYLA-1632).

There is no CLDR release in the repository and no web access where it was
written; Node's `Intl` carries ICU with CLDR's data, so the generator asks it:
number symbols and patterns, currencies, month and weekday names, date, time
and date-time patterns (rebuilt in CLDR's pattern syntax from
`formatToParts`), day periods, list patterns and relative times. Each module
names the CLDR and ICU versions it came from (not Node's: another Node with the
same ICU writes the same module).

What `Intl` doesn't give is the text of the plural rules (it only selects): the
rules below are CLDR's, typed from memory, and the generator checks them
against `Intl.PluralRules` over integers and decimals before it writes
anything; a rule that disagrees stops it.

    scripts/gen_std_cldr.py            write the modules
    scripts/gen_std_cldr.py --check    exit 1 if a module differs from what
                                       would be written (CI's way)
    scripts/gen_std_cldr.py --oracle   write tests/burn/data/i18n_oracle.json,
                                       Intl's output for the formatting cases
                                       test_i18n.py compares std.i18n's with

Needs `node` with full ICU (`node -p process.versions.icu`).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
STD = os.path.join(REPO, "lib", "std")
ORACLE = os.path.join(REPO, "tests", "burn", "data", "i18n_oracle.json")

# The shipped locales: the owner's first ones (D484/D485: en-GB the reference,
# en-US, de-CH; then French, Italian, Vietnamese), German, which de-CH falls
# back to, and Switzerland's French and Italian, whose numbers and dates
# differ from France's and Italy's (1'234, 25.12.26).
LOCALES = ["en-GB", "en-US", "de-CH", "de", "fr", "fr-CH", "it", "it-CH", "vi"]

# CLDR's plural rules (cardinal, ordinal), typed from memory and checked
# against Intl.PluralRules by `verify_rules`.
RULES = {
    "en": ("one: i = 1 and v = 0",
           "one: n % 10 = 1 and n % 100 != 11; two: n % 10 = 2 and n % 100 != 12; few: n % 10 = 3 and n % 100 != 13"),
    "de": ("one: i = 1 and v = 0", ""),
    "fr": ("one: i = 0,1; many: e = 0 and i != 0 and i % 1000000 = 0 and v = 0 or e != 0..5", "one: n = 1"),
    "it": ("one: i = 1 and v = 0; many: e = 0 and i != 0 and i % 1000000 = 0 and v = 0 or e != 0..5",
           "many: n = 11,8,80,800"),
    "vi": ("", "one: n = 1"),
}

CURRENCIES = ["EUR", "USD", "GBP", "CHF", "JPY", "VND", "CAD", "AUD", "CNY", "SEK"]

UNITS = ["second", "minute", "hour", "day", "week", "month", "quarter", "year"]

EXTRACT_JS = r"""
const ARGV = [null, ...JSON.parse(require("fs").readFileSync(0, "utf8"))];
const tags = JSON.parse(ARGV[1]);
const cats = JSON.parse(ARGV[2]);
const out = { icu: process.versions.icu, cldr: process.versions.cldr, unicode: process.versions.unicode, locales: {} };
const UTC = "UTC";
function d(y, m, day, h, mi, s) { return new Date(Date.UTC(y, m - 1, day, h, mi, s)); }
function numPattern(parts) {
  // a number's parts collapsed to "#", the rest as it is
  let s = "", inNum = false;
  for (const p of parts) {
    if (["integer", "group", "decimal", "fraction"].includes(p.type)) {
      if (!inNum) s += "#";
      inNum = true;
    } else {
      inNum = false;
      if (p.type === "minusSign") s += "-";
      else s += p.value;
    }
  }
  return s;
}
for (const tag of tags) {
  const L = {};
  const nf = new Intl.NumberFormat(tag);
  const np = nf.formatToParts(-1234567.891);
  L.decimal = np.find(p => p.type === "decimal").value;
  L.group = np.find(p => p.type === "group").value;
  // an amount's decimal sign: its own in Swiss French (1'234,5 but 1'234.50 CHF)
  L.currency_decimal = new Intl.NumberFormat(tag, { style: "currency", currency: "CHF" }).formatToParts(1.5).find(p => p.type === "decimal").value;
  L.minus = np.find(p => p.type === "minusSign").value;
  L.min_grouping = nf.formatToParts(1000).some(p => p.type === "group") ? 1 :
                   (nf.formatToParts(10000).some(p => p.type === "group") ? 2 : 3);
  L.percent = numPattern(new Intl.NumberFormat(tag, { style: "percent" }).formatToParts(0.25));
  L.currencies = [];
  for (const code of JSON.parse(ARGV[3])) {
    const cf = new Intl.NumberFormat(tag, { style: "currency", currency: code });
    L.currencies.push({ code, positive: numPattern(cf.formatToParts(1234.5)),
                        negative: numPattern(cf.formatToParts(-1234.5)),
                        digits: cf.resolvedOptions().maximumFractionDigits });
  }
  const monthsOf = (opts) => [...Array(12).keys()].map(m =>
    new Intl.DateTimeFormat(tag, { ...opts, timeZone: UTC }).formatToParts(d(2026, m + 1, 5, 9, 7, 3)).find(p => p.type === "month").value);
  L.months_wide = monthsOf({ month: "long", day: "numeric" });
  L.months_abbr = monthsOf({ month: "short", day: "numeric" });
  // 2026-01-05 is a Monday
  L.days_wide = [...Array(7).keys()].map(k =>
    new Intl.DateTimeFormat(tag, { weekday: "long", timeZone: UTC }).format(d(2026, 1, 5 + k, 12, 0, 0)));
  const am = new Intl.DateTimeFormat(tag, { hour: "numeric", hour12: true, timeZone: UTC }).formatToParts(d(2026, 1, 5, 9, 0, 0));
  const pm = new Intl.DateTimeFormat(tag, { hour: "numeric", hour12: true, timeZone: UTC }).formatToParts(d(2026, 1, 5, 21, 0, 0));
  L.am = am.find(p => p.type === "dayPeriod").value;
  L.pm = pm.find(p => p.type === "dayPeriod").value;
  L.date_parts = {}; L.time_parts = {}; L.datetime = {};
  const sample = d(2026, 1, 5, 9, 7, 3);
  for (const s of ["full", "long", "medium", "short"]) {
    // every month, so that the name table a pattern uses can be told
    L.date_parts[s] = [...Array(12).keys()].map(m =>
      new Intl.DateTimeFormat(tag, { dateStyle: s, timeZone: UTC }).formatToParts(d(2026, m + 1, 5, 9, 7, 3)));
    const tf = new Intl.DateTimeFormat(tag, { timeStyle: s, timeZone: UTC });
    L.time_parts[s] = { parts: tf.formatToParts(sample), cycle: tf.resolvedOptions().hourCycle };
    const both = new Intl.DateTimeFormat(tag, { dateStyle: s, timeStyle: "short", timeZone: UTC }).format(sample);
    const dOnly = new Intl.DateTimeFormat(tag, { dateStyle: s, timeZone: UTC }).format(sample);
    const tOnly = new Intl.DateTimeFormat(tag, { timeStyle: "short", timeZone: UTC }).format(sample);
    L.datetime[s] = { both, date: dOnly, time: tOnly };
  }
  const lists = {};
  for (const type of ["conjunction", "disjunction"]) {
    const lf = new Intl.ListFormat(tag, { type });
    const lit = (xs) => lf.formatToParts(xs).filter(p => p.type === "literal").map(p => p.value);
    const two = lit(["A", "B"]), three = lit(["A", "B", "C"]), four = lit(["A", "B", "C", "D"]);
    lists[type] = ["{0}" + three[0] + "{1}", "{0}" + four[1] + "{1}", "{0}" + three[1] + "{1}", "{0}" + two[0] + "{1}"];
  }
  L.list_and = lists.conjunction; L.list_or = lists.disjunction;
  const pr = new Intl.PluralRules(tag);
  const samples = [];
  for (let n = 1; n <= 200; n++) samples.push(n);
  samples.push(0, 1000000, 2000000);
  L.relative = [];
  for (const unit of JSON.parse(ARGV[4])) {
    const always = new Intl.RelativeTimeFormat(tag, { numeric: "always" });
    const auto = new Intl.RelativeTimeFormat(tag, { numeric: "auto" });
    for (let o = -2; o <= 2; o++) {
      const a = auto.format(o, unit);
      if (a !== always.format(o, unit)) L.relative.push([unit + ":" + o, a]);
    }
    for (const dir of ["past", "future"]) {
      for (const cat of cats[tag]) {
        const n = samples.find(x => pr.select(x) === cat);
        if (n === undefined) continue;
        const p = numPattern(always.formatToParts(dir === "past" ? -n : n, unit)).replace("#", "{0}");
        L.relative.push([unit + ":" + dir + ":" + cat, p]);
      }
    }
  }
  out.locales[tag] = L;
}
console.log(JSON.stringify(out));
"""

# The cases test_i18n.py formats with std.i18n and compares with these.
ORACLE_JS = r"""
const ARGV = [null, ...JSON.parse(require("fs").readFileSync(0, "utf8"))];
const tags = JSON.parse(ARGV[1]);
const cases = JSON.parse(ARGV[2]);
const out = { icu: process.versions.icu, cldr: process.versions.cldr, locales: {} };
for (const tag of tags) {
  const R = {};
  R.number = cases.numbers.map(x => new Intl.NumberFormat(tag, { maximumFractionDigits: 3 }).format(x));
  R.number2 = cases.numbers.map(x => new Intl.NumberFormat(tag, { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(x));
  R.integer = cases.integers.map(x => new Intl.NumberFormat(tag).format(BigInt(x)));
  R.percent = cases.fractions.map(x => new Intl.NumberFormat(tag, { style: "percent" }).format(x));
  R.currency = cases.currencies.map(([x, c]) => new Intl.NumberFormat(tag, { style: "currency", currency: c }).format(x));
  R.plural = cases.plurals.map(([x, v]) => new Intl.PluralRules(tag, { minimumFractionDigits: v, maximumFractionDigits: v }).select(x));
  R.ordinal = cases.integers.filter(x => Number(x) >= 0 && Number(x) < 1e15).map(x => new Intl.PluralRules(tag, { type: "ordinal" }).select(Number(x)));
  R.date = []; R.time = []; R.datetime = [];
  for (const [y, m, dd, h, mi, s] of cases.dates) {
    const t = new Date(Date.UTC(y, m - 1, dd, h, mi, s));
    t.setUTCFullYear(y);
    for (const st of ["full", "long", "medium", "short"]) {
      R.date.push(new Intl.DateTimeFormat(tag, { dateStyle: st, timeZone: "UTC" }).formatToParts(t).map(p => p.value).join(""));
      R.time.push(new Intl.DateTimeFormat(tag, { timeStyle: st, timeZone: "UTC" }).formatToParts(t).map(p => p.value).join(""));
      R.datetime.push(new Intl.DateTimeFormat(tag, { dateStyle: st, timeStyle: "short", timeZone: "UTC" }).formatToParts(t).map(p => p.value).join(""));
    }
  }
  R.list = cases.lists.map(xs => new Intl.ListFormat(tag).format(xs));
  R.list_or = cases.lists.map(xs => new Intl.ListFormat(tag, { type: "disjunction" }).format(xs));
  const rt = new Intl.RelativeTimeFormat(tag, { numeric: "auto" });
  R.relative = cases.relative.map(([n, u]) => rt.format(n, u));
  out.locales[tag] = R;
}
console.log(JSON.stringify(out));
"""


def oracle_cases() -> dict:
    """The values the oracle formats: many numbers (signs, rounding edges,
    grouping widths), dates over the years and hours, lists, relative times."""
    numbers = [0.0, -0.0, 1.0, -1.0, 0.5, 1.5, 2.5, 1.005, 2.675, 0.125, 9.9995, 123.456789, -0.0004,
               1234.5, 12345.678, 999999.9995, 1e21, 3.14159, 1e-7, 1000.0, 10000.0, 100000.0, -9876543.21]
    for k in range(0, 40):
        numbers.append(round((k * 7919.37) % 1234567.0 - 500000.0, (k % 5)))
    integers = ["0", "1", "-1", "7", "12", "999", "1000", "-1000", "9999", "10000", "123456", "1234567",
                "-9223372036854775808", "9223372036854775807", "21", "22", "23", "101", "111", "112", "113",
                "1000000", "2000000"]
    fractions = [0.0, 0.25, 0.256, 1.0, -0.5, 12.345, 0.001, 0.005, 100.0]
    currencies = [[x, c] for c in CURRENCIES for x in (0.0, 1234.5, -1234.5, 0.004, 1.005, 99999.999)]
    plurals = []
    for n in list(range(0, 130)) + [1000, 1001, 1000000, 2000000, 3000000, 1000001]:
        plurals.append([n, 0])
    for v in (1, 2, 3):
        for n in (0, 1, 2, 5, 11, 21, 1000000):
            for f in (0, 1, 5):
                plurals.append([round(n + f / 10, 3), v])
    dates = []
    for k in range(0, 48):
        dates.append([1 + (k * 211) % 9999, 1 + k % 12, 1 + (k * 7) % 28, (k * 5) % 24, (k * 13) % 60, (k * 17) % 60])
    lists = [[], ["a"], ["a", "b"], ["a", "b", "c"], ["a", "b", "c", "d"], ["un", "deux", "trois", "quatre", "cinq"]]
    relative = []
    for u in UNITS:
        for n in (-1000000, -22, -3, -2, -1, 0, 1, 2, 3, 22, 1000000):
            relative.append([n, u])
    return {"numbers": numbers, "integers": integers, "fractions": fractions, "currencies": currencies,
            "plurals": plurals, "dates": dates, "lists": lists, "relative": relative}


def node(script: str, *args: str) -> dict:
    proc = subprocess.run(["node", "-e", script], input=json.dumps(list(args)), capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        sys.exit(f"gen_std_cldr: node failed:\n{proc.stderr}")
    return json.loads(proc.stdout)


# --- Plural rules, evaluated here to check them ------------------------------------------

def operands(text: str) -> dict:
    """CLDR's operands of a decimal text."""
    t = text.lstrip("-")
    ip, _, fp = t.partition(".")
    tt = fp.rstrip("0")
    return {"n": float(t), "i": int(ip), "v": len(fp), "f": int(fp or "0"), "w": len(tt), "t": int(tt or "0"),
            "e": 0, "c": 0}


def holds(rel: str, o: dict) -> bool:
    words = rel.replace("!=", " != ").replace("%", " % ").replace(" = ", " = ").split()
    name = words[0]
    k = 1
    mod = 0
    if words[k] == "%":
        mod = int(words[k + 1])
        k += 2
    op = words[k]
    ranges = "".join(words[k + 1:])
    x = o[name]
    whole = True
    if name == "n":
        whole = o["f"] == 0
        x = o["i"]
    if mod:
        x %= mod
    hit = False
    if whole:
        for r in ranges.split(","):
            lo, _, hi = r.partition("..")
            if int(lo) <= x <= int(hi or lo):
                hit = True
    return hit if op == "=" else not hit


def select(rules: str, o: dict) -> str:
    for rule in filter(None, (r.strip() for r in rules.split(";"))):
        cat, cond = (s.strip() for s in rule.split(":", 1))
        for alt in cond.split(" or "):
            if all(holds(rel.strip(), o) for rel in alt.split(" and ")):
                return cat
    return "other"


VERIFY_JS = r"""
const ARGV = [null, ...JSON.parse(require("fs").readFileSync(0, "utf8"))];
const tag = ARGV[1];
const cases = JSON.parse(ARGV[2]);
console.log(JSON.stringify(cases.map(([x, v, type]) =>
  new Intl.PluralRules(tag, { type, minimumFractionDigits: v, maximumFractionDigits: v }).select(x))));
"""


def verify_rules() -> None:
    """Every rule against Intl.PluralRules: integers to 3000, millions, and
    decimals with one to three fraction digits; ordinals over the integers."""
    for lang, (cardinal, ordinal) in RULES.items():
        cases = []
        for n in list(range(0, 3001)) + [10000, 100000, 1000000, 2000000, 1000001, 10000000]:
            cases.append([n, 0, "cardinal"])
            cases.append([n, 0, "ordinal"])
        for v in (1, 2, 3):
            for n in range(0, 30):
                for f in (0, 1, 2, 5, 9):
                    cases.append([round(n + f / 10, 3), v, "cardinal"])
        got = node(VERIFY_JS, lang, json.dumps(cases))
        for (x, v, kind), want in zip(cases, got):
            text = f"{x:.{v}f}"
            mine = select(cardinal if kind == "cardinal" else ordinal, operands(text))
            if mine != want:
                sys.exit(f"gen_std_cldr: the {kind} rule of '{lang}' gives {mine} for {text}, Intl {want}")


def categories(lang: str) -> list[str]:
    """The categories a language's cardinal rule names, `other` last."""
    out = [r.split(":")[0].strip() for r in RULES[lang][0].split(";") if r.strip()]
    return out + ["other"]


# --- Patterns from formatToParts ---------------------------------------------------------

def quote(lit: str) -> str:
    """A literal of a CLDR pattern: quoted where it has a letter or a quote."""
    if any(c.isalpha() or c == "'" for c in lit):
        return "'" + lit.replace("'", "''") + "'"
    return lit


def date_pattern(tag: str, L: dict, style: str) -> str:
    months = L["date_parts"][style]
    out = []
    for k, p in enumerate(months[0]):
        typ, val = p["type"], p["value"]
        if typ == "literal":
            out.append(quote(val))
        elif typ == "year":
            out.append("yy" if len(val) == 2 else "y")
        elif typ == "day":
            out.append("dd" if len(val) == 2 else "d")
        elif typ == "weekday":
            if val != L["days_wide"][0]:
                sys.exit(f"gen_std_cldr: {tag} {style}: weekday '{val}' isn't the wide name")
            out.append("EEEE")
        elif typ == "month":
            values = [m[k]["value"] for m in months]
            if val.isdigit():
                out.append("MM" if len(val) == 2 else "M")
            elif values == L["months_wide"]:
                out.append("MMMM")
            elif values == L["months_abbr"]:
                out.append("MMM")
            else:
                sys.exit(f"gen_std_cldr: {tag} {style}: months {values} match no name table")
        else:
            sys.exit(f"gen_std_cldr: {tag} {style}: a date part '{typ}'")
    return "".join(out)


def time_pattern(tag: str, L: dict, style: str) -> tuple[str, str, str]:
    """The pattern, and the zone's name if the style shows one (short, long)."""
    info = L["time_parts"][style]
    h12 = info["cycle"] in ("h11", "h12")
    out = []
    zone = ("", "")
    for p in info["parts"]:
        typ, val = p["type"], p["value"]
        if typ == "literal":
            out.append(quote(val))
        elif typ == "hour":
            out.append(("h" if h12 else "H") * len(val))
        elif typ == "minute":
            out.append("mm")
        elif typ == "second":
            out.append("ss")
        elif typ == "dayPeriod":
            out.append("a")
        elif typ == "timeZoneName":
            if style == "full":
                out.append("zzzz")
                zone = ("", val)
            else:
                out.append("z")
                zone = (val, "")
        else:
            sys.exit(f"gen_std_cldr: {tag} {style}: a time part '{typ}'")
    return "".join(out), zone[0], zone[1]


def datetime_pattern(tag: str, L: dict, style: str) -> str:
    dt = L["datetime"][style]
    both, date, time = dt["both"], dt["date"], dt["time"]
    i, j = both.find(date), both.find(time)
    if i < 0 or j < 0:
        sys.exit(f"gen_std_cldr: {tag} {style}: '{both}' holds neither '{date}' nor '{time}'")
    pieces = sorted([(i, len(date), "{1}"), (j, len(time), "{0}")])
    out, at = [], 0
    for start, n, mark in pieces:
        out.append(quote(both[at:start]))
        out.append(mark)
        at = start + n
    out.append(quote(both[at:]))
    return "".join(out)


# --- Writing Myla ------------------------------------------------------------------------

def lit(s: str) -> str:
    """A Myla string literal; spaces other than U+0020 and format characters
    written as escapes, so that they can be seen."""
    out = []
    for c in s:
        if c == "\\":
            out.append("\\\\")
        elif c == '"':
            out.append('\\"')
        elif c == "\n":
            out.append("\\n")
        elif (c.isspace() and c != " ") or ord(c) in (0x200E, 0x200F, 0x061C) or ord(c) < 0x20:
            out.append("\\u{%x}" % ord(c))
        else:
            out.append(c)
    return '"' + "".join(out) + '"'


def lits(xs: list[str]) -> str:
    return "[" + ", ".join(lit(x) for x in xs) + "]"


def module_name(tag: str) -> str:
    return "locale_" + tag.lower().replace("-", "_")


def module_text(tag: str, L: dict, versions: dict) -> str:
    lang = tag.split("-")[0]
    cardinal, ordinal = RULES[lang]
    dates = [date_pattern(tag, L, s) for s in ("full", "long", "medium", "short")]
    times, utc_short, utc_long = [], "UTC", "UTC"
    for s in ("full", "long", "medium", "short"):
        p, zs, zl = time_pattern(tag, L, s)
        times.append(p)
        if zs:
            utc_short = zs
        if zl:
            utc_long = zl
    dts = [datetime_pattern(tag, L, s) for s in ("full", "long", "medium", "short")]
    cur = ",\n            ".join(
        f"Currency {{ code: {lit(c['code'])}, positive: {lit(c['positive'])}, negative: {lit(c['negative'])}, digits: {c['digits']} }}"
        for c in L["currencies"])
    rel = ",\n            ".join(f"({lit(k)}, {lit(v)})" for k, v in L["relative"])
    name = module_name(tag)
    return f"""// std.{name}: the locale data of {tag} (D484, MYLA-1632), a CLDR subset.
//
// Generated by scripts/gen_std_cldr.py from CLDR {versions['cldr']} as ICU {versions['icu']} carries it
// (Node's Intl); the plural rules were typed from memory
// and checked against Intl.PluralRules. Don't edit: regenerate.

import std.i18n as i18n
from std.i18n import Locale, LocaleData, Currency

// The locale, its plural rules parsed: what `i18n.number(x, loc)` and the
// other formatting functions and a catalog's layer take.
pub fun locale() -> Locale {{
    return i18n.locale_of(data())
}}

// The data as it is.
pub fun data() -> LocaleData {{
    return LocaleData {{
        tag: {lit(tag)},
        plural: {lit(cardinal)},
        ordinal: {lit(ordinal)},
        decimal: {lit(L['decimal'])},
        currency_decimal: {lit(L['currency_decimal'])},
        group: {lit(L['group'])},
        minus: {lit(L['minus'])},
        min_grouping: {L['min_grouping']},
        percent: {lit(L['percent'])},
        currencies: [
            {cur},
        ],
        months_wide: {lits(L['months_wide'])},
        months_abbr: {lits(L['months_abbr'])},
        days_wide: {lits(L['days_wide'])},
        date_patterns: {lits(dates)},
        time_patterns: {lits(times)},
        datetime_patterns: {lits(dts)},
        am: {lit(L['am'])},
        pm: {lit(L['pm'])},
        utc_short: {lit(utc_short)},
        utc_long: {lit(utc_long)},
        list_and: {lits(L['list_and'])},
        list_or: {lits(L['list_or'])},
        relative: [
            {rel},
        ],
    }}
}}
"""


def generate() -> dict[str, str]:
    verify_rules()
    cats = {t: categories(t.split("-")[0]) for t in LOCALES}
    data = node(EXTRACT_JS, json.dumps(LOCALES), json.dumps(cats), json.dumps(CURRENCIES), json.dumps(UNITS))
    versions = {k: data[k] for k in ("icu", "cldr", "unicode")}
    return {os.path.join(STD, module_name(t) + ".my"): module_text(t, data["locales"][t], versions) for t in LOCALES}


def main() -> int:
    if "--oracle" in sys.argv:
        cases = oracle_cases()
        out = node(ORACLE_JS, json.dumps(LOCALES), json.dumps(cases))
        out["cases"] = cases
        with open(ORACLE, "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=0, sort_keys=True)
            fh.write("\n")
        print(f"wrote {os.path.relpath(ORACLE, REPO)}")
        return 0
    files = generate()
    if "--check" in sys.argv:
        stale = []
        for path, text in files.items():
            try:
                with open(path, encoding="utf-8") as fh:
                    if fh.read() != text:
                        stale.append(path)
            except FileNotFoundError:
                stale.append(path)
        for p in stale:
            print(f"stale: {os.path.relpath(p, REPO)} (run scripts/gen_std_cldr.py)")
        return 1 if stale else 0
    for path, text in files.items():
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        print(f"wrote {os.path.relpath(path, REPO)} ({len(text.encode())} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
