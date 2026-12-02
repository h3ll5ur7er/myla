#!/usr/bin/env python3
"""test_coverage.py: the share of value-returning functions with `#test`
cases, per module of `selfhost/` and overall (D109, MYLA-184).

    scripts/test_coverage.py [DIR]     # default: selfhost

Counts free functions and methods that return a value; a function counts as
tested when it carries at least one `#test` case. Every such case runs under
`myla test`: one on a method of an imported type too since MYLA-1165, which
the runners skipped while this counted it, and
`tests/burn/test_selfhost_coverage.py` holds the functions counted here to
those `myla test --list` names. The target is 80 %, softly enforced: that
test warns below it.
"""

from __future__ import annotations

import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TARGET = 0.80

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
        j = i - 1
        while j >= 0:
            above = lines[j].strip()
            if above.startswith("#test"):
                tested.append(m.group(3))
                break
            if not (above == "" or above.startswith("#") or above.startswith("//")):
                break
            j -= 1
    return tested, total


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


def main() -> int:
    directory = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "selfhost")
    rows = coverage(directory)
    print(report(rows))
    share = overall(rows)
    if share < TARGET:
        print(f"below the target of {TARGET:.0%} (D109)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
