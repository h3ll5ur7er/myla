#!/usr/bin/env python3
"""play-module.py DIR: whether the `play.wasm` of each machine is one module
(MYLA-2058, D652).

`tests/burn/test_wasm_page.py` and its other half `_b` interpret every example
in that module on x86-64 Linux only. On aarch64 and Windows it builds the module and runs a few
examples in it; that the rest would run as on Linux rests on its being the
same module. So on each machine the suite, once its examples passed, writes a
record (with MYLA_PLAY_RECORD naming a directory, as CI sets it), and this
compares the records found under DIR:

- the assembly our compiler wrote is the same, byte for byte, everywhere;
- where a machine's clang and wasm-ld are of Linux's versions, so is the
  module they made of it (another version may encode it otherwise);
- the Linux machine ran every example once: its two suites, whose shards may
  be two jobs, each write a record of their half, of the same module (MYLA-2412).

Another machine without a record, or with two, is a problem too. Exits 1 with the
problems printed if there are any."""
from __future__ import annotations

import glob
import hashlib
import json
import os
import subprocess
import sys

RUNS_ALL = "x86_64-linux"
MACHINES = [RUNS_ALL, "aarch64-linux", "x86_64-windows"]


def _digest(path: str) -> str:
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _version(tool: str) -> str:
    """The first line of `tool --version`, "" without the tool."""
    try:
        return subprocess.run([tool, "--version"], capture_output=True, text=True).stdout.partition("\n")[0].strip()
    except OSError:
        return ""


def write(directory: str, machine: str, wasm: str, ran: list[str], examples: list[str], suite: str = "") -> None:
    """The record of `machine`, whose module `wasm` (its assembly beside it,
    `<wasm>.s`) ran `ran` of the `examples`, in the suite `suite` where the
    machine has several."""
    os.makedirs(directory, exist_ok=True)
    record = {"machine": machine, "assembly": _digest(wasm + ".s"), "module": _digest(wasm),
              "tools": [_version("clang"), _version("wasm-ld")], "ran": ran, "examples": examples}
    with open(os.path.join(directory, f"{machine}{suite and '-' + suite}.json"), "w", encoding="utf-8") as fh:
        json.dump(record, fh, indent=1)


def compare(records: list[dict]) -> tuple[list[str], list[str]]:
    """The problems of the machines' records, and what they prove."""
    problems, proved = [], []
    by_machine = {}
    for machine in MACHINES:
        found = [r for r in records if r["machine"] == machine]
        if machine == RUNS_ALL and len(found) > 1:
            if any(r[k] != found[0][k] for r in found for k in ("assembly", "module", "examples")):
                problems.append(f"the suites of {machine} ran other modules, or had other examples")
            by_machine[machine] = found[0] | {"ran": [name for r in found for name in r["ran"]]}
        elif len(found) != 1:
            problems.append(f"{len(found) or 'no'} record{'s' if len(found) > 1 else ''} of {machine}")
        else:
            by_machine[machine] = found[0]
    whole = by_machine.pop(RUNS_ALL, None)
    if whole is None:
        return problems, proved
    if sorted(whole["ran"]) != sorted(whole["examples"]) or not whole["ran"]:
        missing = sorted(set(whole["examples"]) - set(whole["ran"]))
        problems.append(f"{RUNS_ALL} ran {len(whole['ran'])} of {len(whole['examples'])} examples"
                        + (f", without {', '.join(missing)}" if missing else ""))
    proved.append(f"{RUNS_ALL}: {len(whole['ran'])} examples ran in the module {whole['module'][:16]}")
    for machine, r in by_machine.items():
        if r["assembly"] != whole["assembly"]:
            problems.append(f"{machine}: the compiler wrote other assembly than on {RUNS_ALL}")
        elif r["module"] == whole["module"]:
            proved.append(f"{machine}: the same module, byte for byte; {len(r['ran'])} examples ran in it")
        elif r["tools"] == whole["tools"]:
            problems.append(f"{machine}: the same assembly and tools made another module than on {RUNS_ALL}")
        else:
            proved.append(f"{machine}: the same assembly, made a module by {', '.join(r['tools'])}"
                          f" (on {RUNS_ALL} {', '.join(whole['tools'])}); {len(r['ran'])} examples ran in it")
    return problems, proved


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__.partition("\n")[0], file=sys.stderr)
        return 2
    records = []
    for path in sorted(glob.glob(os.path.join(sys.argv[1], "**", "*.json"), recursive=True)):
        with open(path, encoding="utf-8") as fh:
            records.append(json.load(fh))
    problems, proved = compare(records)
    for line in proved:
        print(line)
    for line in problems:
        print("FAIL", line)
    if not problems:
        print("one module on every machine")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
