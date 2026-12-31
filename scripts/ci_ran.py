#!/usr/bin/env python3
"""ci_ran.py DIR: whether every test of tests/burn ran on one of CI's machines
(MYLA-2558).

A test skips where its machine lacks what it needs, and that a second machine
has it is easily believed: when qemu and Wine left CI (D940), whole suites ran
nowhere and every job was green. So each job that runs suites writes a record
(`scripts/test-target.py --record`), and this puts those under DIR together:

- a test that ran on none of the machines is a problem, unless
  tests/burn/_local_only.py says why, and what holds the same on CI;
- so is an entry there whose tests ran after all, or are gone;
- and a machine without a record, whose tests can't be told.

It prints too what is local only, and the tests of which every machine skipped
a part. Exits 1 with the problems if there are any."""
from __future__ import annotations

import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tests.burn._local_only import LOCAL_ONLY  # noqa: E402

MACHINES = ["x86_64-linux", "aarch64-linux", "x86_64-windows", "wasm32-wasi"]


def short(test: str) -> str:
    return test.removeprefix("tests.burn.")


def entry_of(test: str, local_only: dict[str, str]) -> str | None:
    """The entry that names `test`, itself or its class."""
    return next((k for k in local_only if test == k or test.startswith(k + ".")), None)


def compare(records: list[dict], local_only: dict[str, str]) -> tuple[list[str], list[str]]:
    """The problems of the machines' records, and what is worth knowing."""
    problems = [f"no record of {m}" for m in MACHINES if m not in [r["machine"] for r in records]]
    ran = {short(t) for r in records for t in r["ran"]}
    skipped: dict[str, dict[str, str]] = {}      # test -> why, on each machine
    for r in records:
        for t, why in r["skipped"].items():
            skipped.setdefault(short(t), {})[r["machine"]] = why
    nowhere = {t: why for t, why in sorted(skipped.items()) if t not in ran}
    unlisted: dict[str, list[str]] = {}
    held: dict[str, int] = {}
    for t in nowhere:
        k = entry_of(t, local_only)
        if k is None:
            unlisted.setdefault(t.partition(".")[0], []).append(t)
        else:
            held[k] = held.get(k, 0) + 1
    for suite, tests in unlisted.items():
        if not any(t.startswith(suite + ".") for t in ran):
            problems.append(f"the suite {suite} is skipped whole on every machine")
        for t in tests:
            whys = "; ".join(f"{m}: {why}" for m, why in nowhere[t].items())
            problems.append(f"{t} runs on no machine ({whys})")
    for k in local_only:
        there = [t for t in ran if entry_of(t, {k: ""})]
        if there:
            problems.append(f"_local_only.py names {k}, but CI runs {', '.join(sorted(there))}")
        elif k not in held:
            problems.append(f"_local_only.py names {k}, which no machine has")
    told = [f"{sum(held.values())} tests run on no machine of CI's, as _local_only.py says:"]
    told += [f"  {k} ({n}): {local_only[k]}" for k, n in held.items()]
    whole = {short(t) for r in records for t in r["ran"] if t not in r["parts"]}
    parts = {short(t): p for r in records for t, p in r["parts"].items() if short(t) not in whole}
    if parts:
        told.append("Every machine that runs these skips a part of them:")
        told += [f"  {t}: {n} parts, such as: {why.partition(chr(10))[0]}" for t, (n, why) in sorted(parts.items())]
    told.append(f"{len(ran)} tests ran, on {len(records)} records of {len({r['machine'] for r in records})} machines")
    return problems, told


def main() -> int:
    records = []
    for path in sorted(glob.glob(os.path.join(sys.argv[1], "**", "*.json"), recursive=True)):
        with open(path, encoding="utf-8") as fh:
            records.append(json.load(fh))
    problems, told = compare(records, LOCAL_ONLY)
    print("\n".join(told))
    for p in problems:
        print(f"::error::{p}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
