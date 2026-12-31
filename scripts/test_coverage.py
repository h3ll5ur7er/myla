#!/usr/bin/env python3
"""test_coverage.py: the share of value-returning functions with `#test`
cases, per module of `selfhost/` and overall (D109, MYLA-184), and the check
that no module's share falls (D990, MYLA-2556).

    scripts/test_coverage.py [DIR]     # the report; default: selfhost
    scripts/test_coverage.py --check   # does a module of selfhost/, lib/ or tools/ fall below the table?
    scripts/test_coverage.py --write   # raise the table to what the modules have now
    scripts/test_coverage.py --one-answer   # the functions whose cases only see one answer

Counts free functions and methods that return a value; a function counts as
tested when it carries at least one `#test` case. Every such case runs under
`myla test`: one on a method of an imported type too since MYLA-1165, which
the runners skipped while this counted it, and
`tests/burn/test_selfhost_coverage.py` holds the functions counted here to
those `myla test --list` names. The target is 80 %, softly enforced: that
test warns below it.

The table (`tests/burn/data/test-coverage.txt`) holds for each module how
many of its value-returning functions are covered, and of how many: with a
case of their own, or named in a test function, as those that can't carry a
case are tested (a generic one, one that gives a view), in the module itself or
in the test files of its area (`tests/ui` for `lib/ui`). A module falls when
its share is lower than the table's and more functions than the table's are
without a test, so taking out a tested function is no fall. That a function
is covered says nothing about how well: `scripts/test_faults.py` does.
"""

from __future__ import annotations

import argparse
import collections
import glob
import os
import re
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TARGET = 0.80
TABLE = os.path.join("tests", "burn", "data", "test-coverage.txt")
# where an area's test functions are that aren't in its modules
TESTS_OF = {"lib/ui/": "tests/ui", "lib/nn/": "tests/nn"}

# a function or method with a result and a body on its line (Myla code keeps
# a signature on one line; a trait's signatures have no body)
_FUN = re.compile(r"^\s*(pub\s+)?(async\s+)?fun\s+(\w+).*\)\s*->.*\{")


def tested_functions(path: str) -> tuple[list[str], int]:
    """The names of the tested value-returning functions of one source file
    (a method's without its type), and how many value-returning functions
    it has: a function counts as tested when a `#test` attribute stands
    above it (attributes, comments and blank lines may come between)."""
    with open(path, encoding="utf-8") as fh:
        lines = fh.read().split("\n")
    tested: list[str] = []
    total = 0
    for i, line in enumerate(lines):
        m = _FUN.match(line)
        if not m:
            continue
        total += 1
        if _has_case(lines, i):
            tested.append(m.group(3))
    return tested, total


def _has_case(lines: list[str], i: int) -> bool:
    """Whether a `#test` stands above the function on line `i` (from 0)."""
    j = i - 1
    while j >= 0:
        above = lines[j].strip()
        if above.startswith("#test"):
            return True
        if not (above == "" or above.startswith("#") or above.startswith("//")):
            return False
        j -= 1
    return False


def module_counts(path: str) -> tuple[int, int]:
    """(tested, value-returning functions) of one source file."""
    tested, total = tested_functions(path)
    return len(tested), total


def case_function(case: str) -> str:
    """The function of a case as `myla test --list` names it: `T.m` of
    `T.m #2 (label)`, `t` of a test function `t`."""
    name = case
    if " (" in name:
        name = name[:name.index(" (")]
    if " #" in name:
        name = name[:name.rindex(" #")]
    return name


def listed_functions(listing: str) -> list[str]:
    """The functions `myla test --list` printed `listing` for, once each,
    without their types and an operator method's suffix (`[str].m` and
    `T.m` are `m` twice, `V.mul$float64` is `mul`): as `tested_functions`
    names them."""
    out = []
    for f in sorted({case_function(c) for c in listing.splitlines() if c}):
        f = f[f.rindex(".") + 1:] if "." in f else f
        out.append(f.split("$")[0])
    return out


def coverage(directory: str) -> list[tuple[str, int, int]]:
    """(file name, tested, value-returning) per `.my` file, sorted by name."""
    out = []
    for name in sorted(os.listdir(directory)):
        if name.endswith(".my"):
            tested, total = module_counts(os.path.join(directory, name))
            out.append((name, tested, total))
    return out


def report(rows: list[tuple[str, int, int]]) -> str:
    lines = [f"{'module':24} {'tested':>7} {'of':>6} {'share':>7}"]
    for name, tested, total in rows:
        share = f"{100 * tested / total:.0f} %" if total else "-"
        lines.append(f"{name:24} {tested:7} {total:6} {share:>7}")
    tested = sum(r[1] for r in rows)
    total = sum(r[2] for r in rows)
    lines.append(f"{'overall':24} {tested:7} {total:6} {100 * tested / max(total, 1):5.0f} %")
    return "\n".join(lines)


def overall(rows: list[tuple[str, int, int]]) -> float:
    total = sum(r[2] for r in rows)
    return sum(r[1] for r in rows) / total if total else 1.0


# ---- the ratchet (D990) ----

def modules(repo: str) -> list[str]:
    """The modules the table holds: the compiler's, the libraries' and the
    tools', but for the generated copy of the standard library."""
    found = [os.path.relpath(p, repo) for area in ("selfhost", "lib", "tools")
             for p in glob.glob(os.path.join(repo, area, "**", "*.my"), recursive=True)]
    return sorted(p.replace(os.sep, "/") for p in found if not p.endswith("embedded_std.my"))


def called_in_tests(source: str, whole: bool) -> set[str]:
    """The names called in the bare `#test` functions of `source`, or
    anywhere in it (`whole`, for a file that is all tests)."""
    lines = source.split("\n")
    names: set[str] = set()
    i = 0
    while i < len(lines):
        if whole:
            names.update(re.findall(r"(\w+)\(", lines[i]))
        elif lines[i].strip() == "#test":
            indent = lines[i][:lines[i].index("#")]
            i += 2
            while i < len(lines) and lines[i] != indent + "}":
                names.update(re.findall(r"(\w+)\(", lines[i]))
                i += 1
        i += 1
    return names


def uncovered(source: str, elsewhere: set[str]) -> tuple[list[str], int]:
    """The value-returning functions of `source` with neither a case nor a
    test function that calls them (`elsewhere`: the names other files' test
    functions call), and how many value-returning functions there are."""
    lines = source.split("\n")
    called = elsewhere | called_in_tests(source, False)
    missing, total = [], 0
    for i, line in enumerate(lines):
        m = _FUN.match(line)
        if m:
            total += 1
            if m.group(3) not in called and not _has_case(lines, i):
                missing.append(m.group(3))
    return missing, total


def _read(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _elsewhere(repo: str) -> dict[str, set[str]]:
    return {area: set().union(*(called_in_tests(_read(p), True) for p in glob.glob(os.path.join(repo, tests, "*.my"))))
            for area, tests in TESTS_OF.items()}


def table_rows(repo: str) -> dict[str, tuple[int, int]]:
    """(covered, value-returning functions) of each module as it is."""
    other = _elsewhere(repo)
    rows = {}
    for m in modules(repo):
        missing, total = uncovered(_read(os.path.join(repo, m)), next((n for a, n in other.items() if m.startswith(a)), set()))
        rows[m] = (total - len(missing), total)
    return rows


def read_table(path: str) -> dict[str, tuple[int, int]]:
    rows = {}
    for line in _read(path).split("\n"):
        if line and not line.startswith("#"):
            name, covered, total = line.split()
            rows[name] = (int(covered), int(total))
    return rows


def write_table(path: str, rows: dict[str, tuple[int, int]]) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("# module, its value-returning functions with a test, and all of them (D990):\n"
                 "# written by `python3 scripts/test_coverage.py --write`, which only raises a share\n")
        fh.writelines(f"{name} {covered} {total}\n" for name, (covered, total) in sorted(rows.items()))


def falls(now: tuple[int, int], was: tuple[int, int]) -> bool:
    """Whether a module's share fell from `was`: lower, and more functions
    without a test (taking out a tested one lowers only the share)."""
    return now[0] * was[1] < was[0] * now[1] and now[1] - now[0] > was[1] - was[0]


def is_new_below(now: tuple[int, int]) -> bool:
    """Whether a module the table doesn't have is below the target."""
    return now[0] < TARGET * now[1]


def _new_uncovered(repo: str, module: str) -> list[str]:
    """The functions of `module` without a test now that weren't so in the
    commit that wrote the table last; none where git can't say (a clone
    without that commit)."""
    def git(*args: str) -> str:
        r = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
        return r.stdout if r.returncode == 0 else ""
    other = next((n for a, n in _elsewhere(repo).items() if module.startswith(a)), set())
    now = collections.Counter(uncovered(_read(os.path.join(repo, module)), other)[0])
    commit = git("log", "-1", "--format=%H", "--", TABLE).strip()
    before = git("show", f"{commit}:{module}") if commit else ""
    return list((now - collections.Counter(uncovered(before, other)[0])).elements()) if before else []


def fallen(repo: str, table: dict[str, tuple[int, int]]) -> list[str]:
    """A message for each module whose share fell below the table's, or
    which is new and below the target."""
    out = []
    for m, now in table_rows(repo).items():
        was = table.get(m)
        if was is None:
            if is_new_below(now):
                out.append(f"{m} is new and has a test for {now[0]} of its {now[1]} value-returning functions, below {TARGET:.0%}")
        elif falls(now, was):
            names = _new_uncovered(repo, m)
            out.append(f"{m}: {now[0]} of {now[1]} value-returning functions have a test, {was[0]} of {was[1]} had one"
                       + (f"; without one since: {', '.join(names[:12])}" if names else ""))
    return out


ADVICE = f"""The share of functions with a test may not fall in any module (D990). Give the
new functions a `#test(args)[expected]` case that fails when they are wrong, or
call them from a `#test` function (docs/Development/Test-quality.md). Where
that makes no sense (functions moved from another module without theirs), lower
that module's row and say why in the commit:
    python3 scripts/test_coverage.py --write --allow-lower <module>
The table is {TABLE}."""


# ---- cases that see one answer only ----

_CASE = re.compile(r"^#test\(.*\)\[(.*)\]\s*(//.*)?$")
_EMPTY = {"0", "-1", '""', "[]", "[:]", "0.0"}


def one_answer(source: str) -> list[tuple[int, str, str]]:
    """The functions whose cases can't tell them from one that always gives
    the same: a `bool`, `Option` or `Result` that is always the same side,
    another result that is always empty (line, name, the answer). A
    function that exists to be compared with `true` is among them, rightly
    or not: this is a list to read, not a check."""
    out = []
    answers: list[str] = []
    for i, line in enumerate(source.split("\n")):
        s = line.strip()
        m = _CASE.match(s)
        if m:
            answers.append(m.group(1))
            continue
        f = _FUN.match(line)
        if f and answers:
            result = line[line.rindex("->") + 2:].split("{")[0].strip()
            sides = {re.sub(r"^(Some|Ok|Err)\(.*", r"\1", a) for a in answers}
            if len(sides) == 1:
                (side,) = sides
                if result == "bool" or result.startswith(("Option<", "Result<")) or side in _EMPTY:
                    out.append((i + 1, f.group(3), side))
        if s and not s.startswith(("//", "#")):
            answers = []
    return out


def main() -> int:
    p = argparse.ArgumentParser(description="The share of value-returning functions with tests, per module.")
    p.add_argument("directory", nargs="?", default=os.path.join(REPO, "selfhost"))
    p.add_argument("--check", action="store_true", help="fail when a module's share fell below the table's")
    p.add_argument("--write", action="store_true", help="raise the table to what the modules have")
    p.add_argument("--allow-lower", action="append", default=[], metavar="MODULE", help="with --write: lower this module's row too")
    p.add_argument("--one-answer", action="store_true", help="list the functions whose cases only see one answer")
    args = p.parse_args()
    table = os.path.join(REPO, TABLE)
    if args.one_answer:
        for m in modules(REPO):
            for line, name, answer in one_answer(_read(os.path.join(REPO, m))):
                print(f"{m}:{line}: {name}: always {answer}")
        return 0
    if args.write:
        was = read_table(table) if os.path.exists(table) else {}
        rows, kept = table_rows(REPO), []
        for m, now in rows.items():
            if m in was and falls(now, was[m]) and m not in args.allow_lower:
                rows[m] = was[m]
                kept.append(m)
        write_table(table, rows)
        for m in kept:
            print(f"{m} fell and keeps its row; --allow-lower {m} lowers it")
        return 1 if kept else 0
    if args.check:
        messages = fallen(REPO, read_table(table))
        if messages:
            print("\n".join([*messages, "", ADVICE]))
        return 1 if messages else 0
    rows = coverage(args.directory)
    print(report(rows))
    share = overall(rows)
    if share < TARGET:
        print(f"below the target of {TARGET:.0%} (D109)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
