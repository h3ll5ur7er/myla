"""Burn test: std.time.zone against Python's zoneinfo over the system's own
database (MYLA-1639).

One program, `PROBE`, reads questions a line each and answers them; Python
answers the same ones. Both read the same TZif files.

- `Database`: every zone of the database that differs from the others, at
  each of its changes and a second before and after, at moments spread over
  the years 1 to 9999, and around the changes its rule makes in years no
  file lists; and the other way, dates and times beside each change, those
  skipped and those shown twice among them. On a target other than the
  machine's a sample of the zones, and under the interpreter a smaller one.
- `Rules`: files made here, whose last line has each form POSIX's TZ and
  RFC 9636 allow and the database uses little or not: times before 0 and
  after 24 hours, a summer clock behind the winter one, offsets with
  seconds, names in `<…>`; and `Jn` and `n` days and summer time all year,
  in TZ itself, against GNU's `date`.
- `System`: what TZ may say, a missing database, a name that leaves its
  folder; a damaged file is an error, whichever byte it ends at.
- `Page`: the files tools/wasm/visitor.mjs makes of what the browser (here
  Node) says of a zone, and the languages it passes on (MYLA-1655).
"""
from __future__ import annotations

import datetime
import json
import os
import random
import shutil
import struct
import subprocess
import tempfile
import unittest
import zoneinfo

from ._native import BUILD_TARGET, CAN_BUILD_NATIVE, ON_WINDOWS, SKIP_REASON, TEST_TARGET, assemble, run_argv, target_flags
from ._tools import STDLIB_ROOT, native_compiler, selfhost_tool
from .test_wasm import HAVE_WASM, WASM_SKIP, build_wasm

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))
WINDOWS = BUILD_TARGET == "x86_64-windows"
UTC = datetime.timezone.utc
EPOCH = datetime.datetime(1970, 1, 1)
# two days inside the years 1 to 9999
LOW, HIGH = -62135596800 + 172800, 253402300799 - 172800

PROBE = '''import std.fs as fs
import std.num as num
import std.process as process
import std.time as time
import std.time.zone as zone
from std.time import Zoned
from std.time.zone import Zone, Readings

fun shown(z: Zoned) -> str {
    return f"{z} {z.abbreviation}"
}

fun reading(z: Zone, secs: int64) -> str {
    let local = time.from_unix(secs, 0).expect("a year from 1 to 9999")
    let text = match z.readings(local) {
        Once(a) => shown(a)
        Twice(a, b) => f"{shown(a)} twice {shown(b)}"
        Never(a, b) => f"{shown(a)} never {shown(b)}"
    }
    return f"{text} is {z.from_local(local)}"
}

fun main() {
    let lines = fs.read_to_string(process.args()[1]).expect("the questions").split("\\n")
    var z = zone.utc()
    for line in lines {
        let w = line.split(" ")
        if w[0] == "zone" {
            match zone.named(line[5:]) {
                Ok(found) => { z = found }
                Err(e) => print(f"{e}")
            }
        } else if w[0] == "local" {
            z = zone.local()
            print(z.name)
        } else if w[0] == "at" {
            print(shown(z.at(time.from_unix(num.parse_int(w[1]).expect("a number"), 0).expect("a year from 1 to 9999"))))
        } else if w[0] == "wall" {
            print(reading(z, num.parse_int(w[1]).expect("a number")))
        }
    }
}
'''


def moment(secs: int) -> datetime.datetime:
    return EPOCH + datetime.timedelta(seconds=secs)


def shown(t: datetime.datetime) -> str:
    text = t.isoformat()
    return (text[:-6] + "Z" if text.endswith("+00:00") else text) + " " + t.tzname()


def at(zone: zoneinfo.ZoneInfo, secs: int) -> str:
    return shown(moment(secs).replace(tzinfo=UTC).astimezone(zone))


def wall(zone: zoneinfo.ZoneInfo, secs: int) -> str:
    """What Python makes of the date and time `secs`: PEP 495's two folds are
    the first and second reading, or in a gap the later and the earlier."""
    local = moment(secs)
    a, b = (local.replace(tzinfo=zone, fold=f).astimezone(UTC).astimezone(zone) for f in (0, 1))
    if a.utcoffset() == b.utcoffset():
        text, chosen = shown(a), a
    elif a.replace(tzinfo=None, fold=0) == local:
        text, chosen = f"{shown(a)} twice {shown(b)}", a
    else:
        text, chosen = f"{shown(b)} never {shown(a)}", a
    return f"{text} is {shown(chosen).rsplit(' ', 1)[0]}"


def file_changes(path: str) -> list[int]:
    """The changes a TZif file lists: where to look, not what to expect."""
    with open(path, "rb") as fh:
        b = fh.read()
    count = lambda at: struct.unpack(">6I", b[at + 20:at + 44])
    isut, isstd, leaps, times, types, chars = count(0)
    second = 44 + times * 5 + types * 6 + chars + leaps * 8 + isstd + isut
    times = count(second)[3]
    return [t for t in struct.unpack(f">{times}q", b[second + 44:second + 44 + 8 * times]) if LOW < t < HIGH]


def later_changes(zone: zoneinfo.ZoneInfo, year: int) -> list[int]:
    """The changes in `year`, past any file's list."""
    offset = lambda t: moment(t).replace(tzinfo=UTC).astimezone(zone).utcoffset()
    start = int((datetime.datetime(year, 1, 1) - EPOCH).total_seconds())
    out = []
    for lo in range(start, start + 366 * 86400, 7 * 86400):
        hi = lo + 7 * 86400
        if offset(lo) == offset(hi):
            continue
        while hi - lo > 1:
            mid = (lo + hi) // 2
            lo, hi = (mid, hi) if offset(mid) == offset(lo) else (lo, mid)
        out.append(hi)
    return out


def questions(zone: zoneinfo.ZoneInfo, changes: list[int], rng: random.Random, spread: int) -> list[tuple[str, int]]:
    out = []
    offset = lambda t: int(moment(t).replace(tzinfo=UTC).astimezone(zone).utcoffset().total_seconds())
    for t in changes:
        out += [("at", t - 1), ("at", t), ("at", t + 1)]
        # the wall clock before the change and after it: between the two is
        # what is skipped or shown twice
        a, b = sorted((t + offset(t - 1), t + offset(t)))
        out += [("wall", s) for s in sorted({a - 1, a, (a + b) // 2, b - 1, b, b + 1})]
    for _ in range(spread):
        out += [(what, rng.randrange(LOW, HIGH)) for what in ("at", "wall")]
        out += [(what, rng.randrange(-2208988800, 4102444800)) for what in ("at", "wall")]  # 1900 to 2100
    return out


def database() -> str:
    for folder in zoneinfo.TZPATH:
        if os.path.isdir(folder):
            return folder
    return ""


def names() -> list[str]:
    """The zones of the database whose files differ."""
    seen: dict[bytes, str] = {}
    for name in sorted(zoneinfo.available_timezones()):
        path = os.path.join(database(), name)
        if os.path.isfile(path):
            with open(path, "rb") as fh:
                seen.setdefault(fh.read(), name)
    return sorted(seen.values())


# a summer in the south, half an hour of it, a winter clock behind a summer
# one by name, a day skipped, two changes a year by a rule before midnight,
# no summer, offsets of quarters of an hour and, long ago, of seconds
SAMPLE = ["Europe/Zurich", "America/New_York", "Australia/Lord_Howe", "America/Santiago", "Europe/Dublin", "Pacific/Apia",
          "America/Nuuk", "Asia/Kathmandu", "Pacific/Chatham", "Africa/Monrovia", "Asia/Jerusalem", "Africa/Casablanca",
          "Antarctica/Troll", "Etc/GMT+5"]


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class Zones(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.source = os.path.join(cls.tmp.name, "probe.my")
        with open(cls.source, "w", encoding="utf-8") as fh:
            fh.write(PROBE)
        asm = os.path.join(cls.tmp.name, "probe.s")
        with open(asm, "wb") as fh:
            subprocess.run([native_compiler(), cls.source, STDLIB_ROOT, *target_flags()], stdout=fh, check=True)
        cls.binary = os.path.join(cls.tmp.name, "probe" + (".exe" if WINDOWS else ""))
        assemble(asm, cls.binary)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def ask(self, lines: list[str], env: dict[str, str] | None = None, interpreted: bool = False) -> list[str]:
        path = os.path.join(self.tmp.name, "questions")
        # (Windows' "\\r" before each line's end would be part of a number)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(lines))
        if interpreted:
            argv, exe = [selfhost_tool("main"), "interp", "--stdlib", STDLIB_ROOT, self.source, path], None
        else:
            argv, exe = run_argv(self.binary, args=[path])
        whole = {k: v for k, v in os.environ.items() if k not in ("TZ", "TZDIR")}
        ran = subprocess.run(argv, executable=exe, capture_output=True, env={**whole, **(env or {})}, timeout=900)
        self.assertEqual((ran.returncode, ran.stderr.decode()), (0, ""))
        return ran.stdout.decode().replace("\r\n", "\n").splitlines()

    def compare(self, folder: str, zones: dict[str, list[tuple[str, int]]], interpreted: bool = False) -> int:
        """Ask the program and Python the same; the number of answers."""
        lines, wanted, asked = [], [], []
        for name, qs in zones.items():
            with open(os.path.join(folder, name), "rb") as fh:
                zone = zoneinfo.ZoneInfo.from_file(fh, key=name)
            lines.append(f"zone {name}")
            for what, secs in qs:
                lines.append(f"{what} {secs}")
                asked.append(f"{name}: {what} {secs} ({moment(secs)})")
                wanted.append((at if what == "at" else wall)(zone, secs))
        got = self.ask(lines, {"TZDIR": folder}, interpreted)
        wrong = [f"{q}\n    got  {g}\n    want {w}" for q, g, w in zip(asked, got, wanted) if g != w]
        self.assertEqual(wrong[:10], [], f"{len(wrong)} of {len(wanted)} answers differ")
        self.assertEqual(len(got), len(wanted))
        return len(wanted)


@unittest.skipUnless(database(), "it needs the system's time zone database")
class Database(Zones):
    def asked(self, chosen: list[str], spread: int, sparse: int = 1) -> dict[str, list[tuple[str, int]]]:
        rng = random.Random(1639)
        out = {}
        for name in chosen:
            zone = zoneinfo.ZoneInfo(name)
            changes = file_changes(os.path.join(database(), name))[::sparse]
            changes += later_changes(zone, 2050) + later_changes(zone, 9996)
            out[name] = questions(zone, changes, rng, spread)
        return out

    def test_as_zoneinfo_has_it(self):
        chosen = SAMPLE if TEST_TARGET else names()
        n = self.compare(database(), self.asked(chosen, 40))
        self.assertGreater(n, 1000 * len(chosen) // 4)

    def test_interpreted(self):
        self.compare(database(), self.asked(SAMPLE[:6], 5, sparse=9), interpreted=True)


# (what it is, the last line of a file whose list ends in 2000)
RULES = {
    "north": "AAA-1BBB,M3.5.0,M10.5.0/3",
    "south": "AAA-10BBB,M10.1.0,M4.1.0/3",
    "fixed": "<+0545>-5:45",
    "before-midnight": "<-02>2<-01>,M3.5.0/-1,M10.5.0/0",
    "two-days-later": "AAA-2BBB,M3.4.4/50,M10.4.4/50",
    "week-later": "AAA-2BBB,M3.1.4/167,M10.1.4/-167",
    "behind": "AAA-1BBB0,M10.5.0,M3.5.0/1",
    "seconds": "AAA-0:19:32BBB-1:19:32,M4.1.0/2:30:15,M9.5.6/3:04:05",
    "two-hours": "<+00>0<+02>-2,M3.5.0/1,M10.5.0/3",
    "over-new-year": "AAA-1BBB,M12.5.6/23:30,M1.1.0/0:15",
}

# those by a day of the year, which `date` answers instead: zoneinfo has
# `J59` a day late in leap years and `n` a day early
DAYS = ["AAA3BBB,J59/1,J60/3", "AAA3BBB,59/1,300/3", "AAA3BBB,J100,364/3", "AAA-3BBB,J300,J59/2:30"]


def tzif(footer: str, changes: list[tuple[int, int]], kinds: list[tuple[int, bool, str]], version: bytes = b"2") -> bytes:
    names = b"".join(n.encode() + b"\0" for _, _, n in kinds)
    starts, at_byte = [], 0
    for _, _, n in kinds:
        starts.append(at_byte)
        at_byte += len(n) + 1

    def block(size: str) -> bytes:
        return (b"TZif" + version + b"\0" * 15 + struct.pack(">6I", 0, 0, 0, len(changes), len(kinds), len(names))
                + struct.pack(f">{len(changes)}{size}", *(t for t, _ in changes)) + bytes(k for _, k in changes)
                + b"".join(struct.pack(">iBB", o, d, s) for (o, d, _), s in zip(kinds, starts)) + names)
    return block("i") + (block("q") + b"\n" + footer.encode() + b"\n" if version != b"\0" else b"")


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class Rules(Zones):
    def test_each_form(self):
        rng = random.Random(9636)
        with tempfile.TemporaryDirectory() as folder:
            asked = {}
            for name, rule in RULES.items():
                with open(os.path.join(folder, name), "wb") as fh:
                    fh.write(tzif(rule, [(-86400, 1), (946684800, 0)], [(-1234, False, "LMT"), (5400, True, "WWW")]))
                with open(os.path.join(folder, name), "rb") as fh:
                    zone = zoneinfo.ZoneInfo.from_file(fh)
                changes = [t for year in (2001, 2004, 2023, 2100, 2400, 9996) for t in later_changes(zone, year)]
                asked[name] = questions(zone, changes, rng, 100)
            self.compare(folder, asked)

    @unittest.skipUnless(shutil.which("date") and not ON_WINDOWS, "it asks GNU's date")
    def test_a_day_of_the_year(self):
        rng = random.Random(8536)
        # each hour of the days around each change, in years leap and not
        hours = [int((datetime.datetime(y, 1, 1) - EPOCH).total_seconds()) + (day * 24 + h) * 3600
                 for y in (2023, 2024, 2100) for day in (-1, 0, 57, 58, 59, 60, 98, 99, 100, 299, 300, 301, 363, 364, 365)
                 for h in range(24)] + [rng.randrange(0, 2 ** 36) for _ in range(300)]
        for rule in DAYS:
            with self.subTest(rule=rule):
                want = subprocess.run(["date", "-f", "-", "+%Y-%m-%dT%H:%M:%S%:z %Z"], input="".join(f"@{t}\n" for t in hours),
                                      env={**os.environ, "TZ": rule}, capture_output=True, text=True, check=True).stdout
                got = self.ask(["local", *(f"at {t}" for t in hours)], {"TZ": rule})
                self.assertEqual(got, [rule, *want.splitlines()])

    def test_summer_time_all_year(self):
        # RFC 9636's form of it: the end of each year's is the start of the
        # next one's (`date` and zoneinfo have an hour of winter there)
        new_year = 1704067200
        hours = [new_year + h * 3600 for h in range(-30, 30)] + [new_year + d * 86400 for d in range(0, 366, 30)]
        got = self.ask(["local", *(f"at {t}" for t in hours)], {"TZ": "AAA3BBB,0/0,J365/25"})
        self.assertEqual(got[1:], [f"{moment(t - 7200).isoformat()}-02:00 BBB" for t in hours])

    def test_the_first_version(self):
        # 32-bit times alone, and no rule: the last clock stays
        with tempfile.TemporaryDirectory() as folder:
            data = tzif("", [(-2 ** 31, 1), (946684800, 0)], [(3600, False, "AAA"), (7200, True, "BBB")], version=b"\0")
            with open(os.path.join(folder, "old"), "wb") as fh:
                fh.write(data)
            self.compare(folder, {"old": [("at", t) for t in (-2 ** 31 - 1, -2 ** 31, 946684799, 946684800, HIGH)]})


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class System(Zones):
    """1780000000 is 2026-05-28T20:26:40Z."""

    def local(self, tz: str | None, **env: str) -> list[str]:
        return self.ask(["local", "at 1780000000"], env if tz is None else {**env, "TZ": tz})

    def test_what_tz_says(self):
        with tempfile.TemporaryDirectory() as folder:
            os.mkdir(os.path.join(folder, "Aa"))
            for name in ("Aa/Bb", "EST5EDT"):
                with open(os.path.join(folder, name), "wb") as fh:
                    fh.write(tzif("CCC-3", [], [(0, False, "CCC")]))
            there = ["2026-05-28T23:26:40+03:00 CCC"]
            self.assertEqual(self.local("Aa/Bb", TZDIR=folder), ["Aa/Bb", *there])
            self.assertEqual(self.local(":Aa/Bb", TZDIR=folder), ["Aa/Bb", *there])
            # a file before the rule of the same name
            self.assertEqual(self.local("EST5EDT", TZDIR=folder), ["EST5EDT", *there])
            self.assertEqual(self.local("XST5XDT", TZDIR=folder), ["XST5XDT", "2026-05-28T16:26:40-04:00 XDT"])
            self.assertEqual(self.local("<+0330>-3:30", TZDIR=folder), ["<+0330>-3:30", "2026-05-28T23:56:40+03:30 +0330"])
            if not WINDOWS:
                # Windows paths have a drive; and there a TZ that says
                # nothing leaves the system's zone
                self.assertEqual(self.local(folder + "/Aa/Bb", TZDIR=folder), ["local", *there])
                for nothing in ("", "Aa/Cc", "../" + os.path.basename(folder) + "/Aa/Bb", "/dev/zero", folder):
                    with self.subTest(tz=nothing):
                        self.assertEqual(self.local(nothing, TZDIR=folder), ["UTC", "2026-05-28T20:26:40Z UTC"])

    @unittest.skipIf(WINDOWS, "Windows keeps its zone elsewhere (WindowsZones)")
    def test_the_systems_own(self):
        env = {k: v for k, v in os.environ.items() if k != "TZ"}
        want = subprocess.run(["date", "-d", "@1780000000", "+%Y-%m-%dT%H:%M:%S%:z %Z"], env=env, capture_output=True,
                              text=True, check=True).stdout.strip().replace("+00:00", "Z")
        self.assertEqual(self.local(None)[1], want)

    def test_no_such_zone(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(self.ask(["zone Europe/Nowhere", "zone UTC", "at 0"], {"TZDIR": folder}),
                             ["no time zone 'Europe/Nowhere'", "1970-01-01T00:00:00Z UTC"])
            missing = os.path.join(folder, "gone")
            self.assertEqual(self.ask(["zone Europe/Zurich"], {"TZDIR": missing}),
                             ["this system has no time zone database (TZDIR may name a folder with one)"])

    def test_a_damaged_file(self):
        good = tzif("AAA-1BBB,M3.5.0,M10.5.0/3", [(0, 1), (946684800, 0)], [(3600, False, "AAA"), (7200, True, "BBB")])
        second = good.index(b"TZif", 4)
        header = second + 44
        broken = {f"cut-{n}": good[:n] for n in range(len(good))}
        broken["no-tzif"] = b"X" + good[1:]
        broken["order"] = good[:header] + good[header + 8:header + 16] + good[header:header + 8] + good[header + 16:]
        broken["kind"] = good[:header + 16] + b"\2" + good[header + 17:]
        broken["name"] = good[:header + 18 + 5] + b"\x08" + good[header + 18 + 6:]
        broken["offset"] = good[:header + 18] + b"\x7f" + good[header + 19:]
        broken["rule"] = good.replace(b"M10.5.0", b"M13.5.0")
        broken["huge"] = good[:second + 32] + b"\xff" * 12 + good[header:]
        broken["leaps"] = good[:second + 28] + b"\0\0\0\1" + good[second + 32:header] + good[header:-27] + b"\0" * 12 + good[-27:]
        with tempfile.TemporaryDirectory() as folder:
            for name, data in {**broken, "good": good}.items():
                with open(os.path.join(folder, name), "wb") as fh:
                    fh.write(data)
            got = self.ask([f"zone {name}" for name in broken] + ["zone good", "at 1780000000"], {"TZDIR": folder})
        self.assertEqual(got[-1], "2026-05-28T22:26:40+02:00 BBB")
        self.assertEqual(len(got), len(broken) + 1)
        why = dict(zip(broken, got))
        for name, text in why.items():
            self.assertTrue(text.startswith(f"the time zone '{name}' can't be read: "), text)
        said = lambda name: why[name].split(": ", 1)[1]
        self.assertEqual(said("no-tzif"), "it isn't a TZif file")
        self.assertEqual(said("order"), "its changes aren't in order")
        self.assertEqual(said("kind"), "a change is to no clock of it")
        self.assertEqual(said("name"), "a clock of it is damaged")
        self.assertEqual(said("offset"), "a clock of it is damaged")
        self.assertEqual(said("rule"), "its rule 'AAA-1BBB,M3.5.0,M13.5.0/3' is damaged")
        self.assertEqual(said("huge"), "the file is cut short")
        self.assertEqual(said("leaps"), "it counts leap seconds")


@unittest.skipUnless(WINDOWS, "Windows' own zones")
class WindowsZones(Zones):
    def test_a_zone_by_windows_name(self):
        # the registry's rules by year: Eastern time's changed in 2007
        got = self.ask(["zone Nowhere Standard Time", "zone Eastern Standard Time", "at 1143961199", "at 1143961200",
                        "at 1173596399", "at 1173596400", "at 1194155999", "at 1194156000", "at 4102444800"])
        self.assertEqual(got[0], "this system has no time zone database (TZDIR may name a folder with one)")
        self.assertEqual(got[1:], [
            "2006-04-02T01:59:59-05:00 -05:00", "2006-04-02T03:00:00-04:00 -04:00",
            "2007-03-11T01:59:59-05:00 -05:00", "2007-03-11T03:00:00-04:00 -04:00",
            "2007-11-04T01:59:59-04:00 -04:00", "2007-11-04T01:00:00-05:00 -05:00",
            "2099-12-31T19:00:00-05:00 -05:00"])

    def test_the_systems_own(self):
        got = self.ask(["local", "at 1780000000"])
        self.assertEqual(len(got), 2)
        self.assertNotEqual(got[0], "local")
        self.assertRegex(got[0], r"Time|UTC")


# Runs a module through myla.mjs's class, as a page runs one.
IN_PAGE = """import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
const { Myla } = await import(pathToFileURL(process.argv[1] + "/myla.mjs"));
if (process.argv[4]) Object.defineProperty(globalThis, "navigator", { value: { languages: JSON.parse(process.argv[4]) } });
const myla = new Myla(await WebAssembly.compile(readFileSync(process.argv[2])));
const r = await myla.call(["/questions"], { "questions": readFileSync(process.argv[3], "utf8") });
process.stderr.write(r.stderr);
process.stdout.write(r.stdout);
process.exitCode = r.exitCode;
"""


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(HAVE_WASM, WASM_SKIP)
class Page(unittest.TestCase):
    def in_page(self, source: str, questions: str, tz: str = "UTC", languages: list[str] | None = None) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            src, wasm, asked = (os.path.join(tmp, n) for n in ("p.my", "p.wasm", "questions"))
            for path, text in ((src, source), (asked, questions)):
                with open(path, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(text)
            build_wasm(src, wasm)
            ran = subprocess.run(["node", "--input-type=module", "-e", IN_PAGE, os.path.join(_REPO, "tools", "wasm"), wasm, asked,
                                  *([json.dumps(languages)] if languages is not None else [])],
                                 capture_output=True, text=True, env={**os.environ, "TZ": tz}, timeout=300)
            self.assertEqual((ran.returncode, ran.stderr), (0, ""))
            return ran.stdout.splitlines()

    def test_the_browsers_zones(self):
        # fixed answers: the browser's database is another version than the
        # system's. A named zone by a rule before midnight (in 2200 only the
        # rule fitted to it knows), one of the south, a change of 1986, and a
        # skipped date and time
        got = self.in_page(PROBE, "\n".join([
            "local", "at 1780000000", "wall 1774751400",
            "zone America/Nuuk", "at 4078429199", "at 4078429200", "at 7273800000",
            "zone Australia/Lord_Howe", "at 1767225600", "at 1780000000",
            "zone Asia/Kathmandu", "at 504901799", "at 504901800",
            "zone Asia/Nowhere"]), tz="Europe/Zurich")
        self.assertEqual(got, [
            "Europe/Zurich", "2026-05-28T22:26:40+02:00 CEST",
            "2026-03-29T01:30:00+01:00 CET never 2026-03-29T03:30:00+02:00 CEST is 2026-03-29T03:30:00+02:00",
            "2099-03-28T22:59:59-02:00 -02", "2099-03-29T00:00:00-01:00 -01", "2200-07-01T11:00:00-01:00 -01",
            "2026-01-01T11:00:00+11:00 LHDT", "2026-05-29T06:56:40+10:30 LHST",
            "1985-12-31T23:59:59+05:30 +0530", "1986-01-01T00:15:00+05:45 +0545",
            "no time zone 'Asia/Nowhere'"])

    LANGUAGES = 'import std.i18n as i18n\n\nfun main() {\n    for l in i18n.system_locales() { print(l) }\n}\n'

    def test_the_browsers_languages(self):
        self.assertEqual(self.in_page(self.LANGUAGES, "", languages=["de-CH", "de", "en-US"]), ["de-CH", "de", "en-US"])
        self.assertEqual(self.in_page(self.LANGUAGES, "", languages=[]), [])


if __name__ == "__main__":
    unittest.main()
