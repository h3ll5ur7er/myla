#!/usr/bin/env python3
"""Benchmarks: the gap to C (MYLA-242).

    python3 benchmarks/run.py [name ...] [--runs N] [--no-callgrind] [--json FILE]
                              [--compare FILE] [--target wasm32-wasi]

Each benchmark is a directory under benchmarks/ with `<name>.my`, `<name>.c`
(idiomatic C), `<name>_myla.c` (C with Myla's semantics, myla_rt.h) and
`bench.json` (`size` for the timing, `profile_size` for callgrind,
`test_size` for tests/burn/test_benchmarks.py). It builds five versions:

    myla           the Myla program, `build/myla build`
    c              idiomatic C, gcc -O2
    c_myla_gcc     C with Myla's semantics, gcc -O2
    c_myla_clang   the same, clang -O2 (LLVM's optimizer on the same semantics)
    c_myla_O0      the same, gcc -O0 (an unoptimizing compiler)

checks that they print the same, and measures each: wall time (the median
of --runs runs at `size`), peak memory, binary size, and the instructions
callgrind counts at `profile_size` (exact, so a noisy machine doesn't
matter). For the Myla version it also lists the functions the instructions
went to. All C is compiled with -fwrapv (Myla's integers wrap) and linked
with -lm.

On an aarch64 machine it does the same, without callgrind's counts unless
valgrind is there. `--target wasm32-wasi` builds each version for wasm and runs
it under Node through tools/wasm/run.mjs (MYLA-270): Myla's against C by clang,
which needs a libc for WASI (Ubuntu: wasi-libc, libclang-rt-18-dev-wasm32); the
C versions are left out without one. The peak memory is the linear memory then,
and the time has Node's start in it, given beside the machine.

`--json FILE` saves the results with the date, the commit and the machine;
`--compare FILE` adds, for the Myla version, its change against such a file
(benchmarks/results/ keeps the baseline, MYLA-242).
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
OUT = os.path.join(REPO, "build", "bench")

VARIANTS = ["myla", "c", "c_clang", "c_myla_gcc", "c_myla_clang", "c_myla_O0", "c_myla_clang_O0"]
LABELS = {
    "myla": "Myla",
    "c": "C, gcc -O2",
    "c_clang": "C, clang -O2",
    "c_myla_gcc": "C + Myla semantics, gcc -O2",
    "c_myla_clang": "C + Myla semantics, clang -O2",
    "c_myla_O0": "C + Myla semantics, gcc -O0",
    "c_myla_clang_O0": "C + Myla semantics, clang -O0",
}
WASM = "wasm32-wasi"
# what is measured: the machine's programs, or wasm's (gcc has no wasm)
MEASURED = {"": ["myla", "c", "c_myla_gcc", "c_myla_clang", "c_myla_O0"],
            WASM: ["myla", "c_clang", "c_myla_clang", "c_myla_clang_O0"]}
# where the libc for WASI is (include/wasm32-wasi, lib/wasm32-wasi)
WASI_SYSROOT = os.environ.get("WASI_SYSROOT", "/usr")
# the features `myla build` uses too (D125), and as large a stack
WASM_C = ["--target=wasm32-wasi", f"--sysroot={WASI_SYSROOT}", "-mbulk-memory", "-mnontrapping-fptoint", "-msign-ext",
          "-msimd128", "-Wl,-z,stack-size=8388608"]


def benchmarks() -> list[str]:
    return sorted(d for d in os.listdir(HERE) if os.path.isfile(os.path.join(HERE, d, "bench.json")))


def config(name: str) -> dict:
    with open(os.path.join(HERE, name, "bench.json"), encoding="utf-8") as fh:
        return json.load(fh)


def runner(target: str) -> list[str]:
    """The command a program for `target` runs under."""
    return ["node", "--stack-size=7000", os.path.join(REPO, "tools", "wasm", "run.mjs")] if target == WASM else []


def build(name: str, variant: str, myla: str, target: str = "") -> str | None:
    """The binary of `variant`, built into build/bench/; None when its
    compiler, or wasm's libc, is missing."""
    src = os.path.join(HERE, name)
    exe = os.path.join(OUT, f"{name}.{variant}" + (".wasm" if target == WASM else ""))
    os.makedirs(OUT, exist_ok=True)
    if variant == "myla":
        cmd = [myla, "build", os.path.join(src, f"{name}.my"), "-o", exe]
        cmd += ["--target", target] if target else ["--symbols"]   # the names callgrind's addresses are given
    else:
        cc, opt = {"c": ("gcc", "-O2"), "c_clang": ("clang", "-O2"), "c_myla_gcc": ("gcc", "-O2"),
                   "c_myla_clang": ("clang", "-O2"), "c_myla_O0": ("gcc", "-O0"), "c_myla_clang_O0": ("clang", "-O0")}[variant]
        if shutil.which(cc) is None or target == WASM and not os.path.isdir(os.path.join(WASI_SYSROOT, "lib", WASM)):
            return None
        file = f"{name}_myla.c" if "_myla_" in variant else f"{name}.c"
        cmd = [cc, opt, *(WASM_C if target == WASM else []), "-fwrapv", "-o", exe, os.path.join(src, file), "-lm"]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise SystemExit(f"building {name} ({variant}) failed:\n{proc.stdout}{proc.stderr}")
    return exe


def run_once(exe: str, size: int, target: str = "") -> tuple[str, float, object, int]:
    """Output, wall seconds, resource usage and peak memory (KB) of one run."""
    with tempfile.TemporaryFile() as out, tempfile.TemporaryDirectory() as tmp:
        linear = os.path.join(tmp, "memory")
        start = time.perf_counter()
        proc = subprocess.Popen([*runner(target), exe, str(size)], stdout=out, stderr=subprocess.PIPE,
                                env=dict(os.environ, MYLA_WASM_MEMORY_OUT=linear) if target == WASM else None)
        _, status, usage = os.wait4(proc.pid, 0)
        wall = time.perf_counter() - start
        proc.returncode = os.waitstatus_to_exitcode(status)
        err = proc.stderr.read().decode()
        proc.stderr.close()
        if proc.returncode != 0:
            raise SystemExit(f"{exe} {size} failed ({proc.returncode}): {err}")
        out.seek(0)
        kb = usage.ru_maxrss
        if target == WASM:    # (Node's own memory isn't the program's)
            with open(linear, encoding="ascii") as fh:
                kb = int(fh.read()) // 1024
        return out.read().decode(), wall, usage, kb


def start_seconds(myla: str, target: str, runs: int) -> float:
    """The median time of a program that does nothing: what of each time is
    the runner's start."""
    with tempfile.TemporaryDirectory() as tmp:
        src, exe = os.path.join(tmp, "nothing.my"), os.path.join(tmp, "nothing")
        with open(src, "w", encoding="utf-8") as fh:
            fh.write("fun main() {}\n")
        subprocess.run([myla, "build", src, "-o", exe, *(["--target", target] if target else [])], check=True)
        return statistics.median(run_once(exe, 0, target)[1] for _ in range(runs))


def symbols(exe: str) -> list[tuple[int, str]]:
    """The binary's symbols by address. Myla's labels have no symbol type, so
    valgrind shows their addresses only."""
    proc = subprocess.run(["nm", "-n", exe], capture_output=True, text=True)
    out = []
    for line in proc.stdout.splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[1] in "tT":
            out.append((int(parts[0], 16), parts[2]))
    return out


def name_of(where: str, syms: list[tuple[int, str]]) -> str:
    """A function as callgrind_annotate names it, an address made a symbol."""
    m = re.match(r"0x([0-9a-f]+)('\d+)?$", where)
    if not m:
        return where
    addr = int(m.group(1), 16)
    best = where
    for a, name in syms:
        if a > addr:
            break
        best = name if a == addr else f"{name}+{addr - a:#x}"
    return best


def callgrind(exe: str, size: int, top: int) -> tuple[int, list[tuple[int, str]]]:
    """Instructions of a run at `size`, and the `top` functions they went to
    (instructions spent in the function itself)."""
    with tempfile.TemporaryDirectory() as tmp:
        data = os.path.join(tmp, "callgrind.out")
        proc = subprocess.run(["valgrind", "--tool=callgrind", f"--callgrind-out-file={data}", exe, str(size)],
                              capture_output=True, text=True)
        m = re.search(r"Collected : (\d+)", proc.stderr)
        if proc.returncode != 0 or not m:
            raise SystemExit(f"callgrind on {exe} failed:\n{proc.stderr[-2000:]}")
        total = int(m.group(1))
        functions: list[tuple[int, str]] = []
        syms = symbols(exe)
        if top:
            ann = subprocess.run(["callgrind_annotate", "--threshold=100", data], capture_output=True, text=True)
            for line in ann.stdout.splitlines():
                f = re.match(r"\s*([\d,]+)\s+\([\d.]+%\)\s+(.*)$", line)
                if f and "PROGRAM TOTALS" not in line and ":" in f.group(2):
                    where = f.group(2).split(" [")[0]
                    functions.append((int(f.group(1).replace(",", "")), name_of(where.split(":", 1)[1], syms)))
            functions = functions[:top]
        return total, functions


def measure(name: str, myla: str, runs: int, use_callgrind: bool, top: int, target: str = "") -> dict:
    cfg = config(name)
    result = {"name": name, "measures": cfg.get("measures", ""), "size": cfg["size"],
              "profile_size": cfg["profile_size"], "variants": {}}
    reference = None
    for variant in MEASURED[target]:
        exe = build(name, variant, myla, target)
        if exe is None:
            continue
        outputs, walls, users, systems, faults, rss = set(), [], [], [], [], 0
        for _ in range(runs):
            out, wall, usage, kb = run_once(exe, cfg["size"], target)
            outputs.add(out)
            walls.append(wall)
            users.append(usage.ru_utime)
            systems.append(usage.ru_stime)
            faults.append(usage.ru_minflt)
            rss = max(rss, kb)
        out = outputs.pop()
        if outputs:
            raise SystemExit(f"{name} ({variant}) printed different things on different runs")
        if reference is None:
            reference = out
        elif out != reference:
            raise SystemExit(f"{name}: {variant} printed\n{out}\nbut Myla printed\n{reference}")
        entry = {"seconds": statistics.median(walls), "user_seconds": statistics.median(users),
                 "system_seconds": statistics.median(systems), "page_faults": int(statistics.median(faults)),
                 "max_rss_kb": rss, "binary_bytes": os.path.getsize(exe)}
        if use_callgrind:
            entry["instructions"], functions = callgrind(exe, cfg["profile_size"], top if variant == "myla" else 0)
            if variant == "myla":
                entry["top_functions"] = functions
        result["variants"][variant] = entry
        print(f"  {name:14} {LABELS[variant]:32} {entry['seconds'] * 1000:9.1f} ms", file=sys.stderr)
    return result


def machine() -> dict:
    """What the timings depend on: the processor and the cores."""
    model = ""
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("model name"):
                    model = line.split(":", 1)[1].strip()
                    break
    except OSError:
        pass
    if not model and shutil.which("lscpu"):    # (aarch64's cpuinfo has numbers only)
        said = subprocess.run(["lscpu"], capture_output=True, text=True, env=dict(os.environ, LC_ALL="C")).stdout
        found = re.search(r"^\s*Model name:\s*(.+)$", said, re.M)
        model = found[1].strip() if found else ""
    return {"cpu": model, "cores": os.cpu_count(), "arch": platform.machine()}


def commit() -> str:
    proc = subprocess.run(["git", "-C", REPO, "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
    return proc.stdout.strip()


def load_results(path: str) -> dict[str, dict]:
    """The results saved by --json, by benchmark name."""
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    results = data["results"] if isinstance(data, dict) else data
    return {r["name"]: r for r in results}


def summary(results: list[dict]) -> str:
    """One row per benchmark: each version's time, and Myla's by the C's with
    its semantics (gcc's, or clang's for wasm)."""
    there = [v for v in VARIANTS if any(v in r["variants"] for r in results)]
    against = next((v for v in ("c_myla_gcc", "c_myla_clang") if v in there), None)
    head = ["Benchmark (size)", *(LABELS[v] for v in there), *([f"Myla ÷ {LABELS[against]}"] if against else [])]
    lines = ["| " + " | ".join(head) + " |", "|---|" + "---:|" * (len(head) - 1)]
    ratios = []
    for r in results:
        secs = {v: e["seconds"] for v, e in r["variants"].items()}
        row = [f"{r['name']} ({r['size']:,})", *(f"{secs[v] * 1000:,.0f} ms" if v in secs else "–" for v in there)]
        if against:
            ratios.append(secs["myla"] / secs[against])
            row.append(f"{ratios[-1]:.2f}×")
        lines.append("| " + " | ".join(row) + " |")
    if ratios:
        lines.append(f"\nMyla ÷ {LABELS[against]}, geometric mean: {statistics.geometric_mean(ratios):.2f}×.")
    return "\n".join(lines) + "\n"


def table(results: list[dict], baseline: dict[str, dict] | None = None) -> str:
    lines = []
    for r in results:
        v = r["variants"]
        lines.append(f"### {r['name']}\n\n{r['measures']}; size {r['size']}, instructions at {r['profile_size']}.\n")
        lines.append("| Version | Time | × Myla | User | System | Page faults | Instructions | × Myla | Peak memory | Binary |")
        lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        base = v["myla"]
        for variant in VARIANTS:
            if variant not in v:
                continue
            e = v[variant]
            t_ratio = e["seconds"] / base["seconds"]
            ins = e.get("instructions")
            ins_txt = f"{ins:,}" if ins else "–"
            ins_ratio = f"{ins / base['instructions']:.2f}" if ins and base.get("instructions") else "–"
            lines.append(f"| {LABELS[variant]} | {e['seconds'] * 1000:.0f} ms | {t_ratio:.2f} "
                         f"| {e['user_seconds'] * 1000:.0f} ms | {e['system_seconds'] * 1000:.0f} ms | {e['page_faults']:,} "
                         f"| {ins_txt} | {ins_ratio} "
                         f"| {e['max_rss_kb'] / 1024:.1f} MB | {e['binary_bytes'] / 1024:.0f} KB |")
        before = (baseline or {}).get(r["name"], {}).get("variants", {}).get("myla")
        if before:
            parts = [f"time {before['seconds'] * 1000:.0f} → {base['seconds'] * 1000:.0f} ms "
                     f"({before['seconds'] / base['seconds']:.2f}× as fast)"]
            if before.get("instructions") and base.get("instructions"):
                parts.append(f"instructions {before['instructions'] / base['instructions']:.2f}× fewer")
            parts.append(f"peak memory {before['max_rss_kb'] / 1024:.0f} → {base['max_rss_kb'] / 1024:.0f} MB")
            lines.append("\nAgainst the baseline: " + ", ".join(parts) + ".")
        top = base.get("top_functions")
        if top:
            total = base["instructions"]
            lines.append("\nWhere Myla's instructions go (in the function itself):\n")
            for count, fn in top:
                lines.append(f"- `{fn}`: {100 * count / total:.1f} %")
        lines.append("")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*", help="benchmarks to run (default: all)")
    ap.add_argument("--runs", type=int, default=5, help="timed runs per version (default 5)")
    ap.add_argument("--no-callgrind", action="store_true", help="skip counting instructions")
    ap.add_argument("--top", type=int, default=8, help="functions to list for the Myla version")
    ap.add_argument("--json", help="also write the results to this file")
    ap.add_argument("--compare", help="results saved by --json to compare the Myla version with")
    ap.add_argument("--target", choices=[WASM], default="", help="build for wasm and run under Node (default: this machine)")
    ap.add_argument("--myla", default=os.path.join(REPO, "build", "myla"), help="the myla CLI")
    args = ap.parse_args()
    names = args.names or benchmarks()
    use_callgrind = not args.no_callgrind and not args.target and shutil.which("valgrind") is not None
    on = {**machine(), **({"target": args.target} if args.target else {}), "start_seconds": start_seconds(args.myla, args.target, args.runs)}
    results = [measure(n, args.myla, args.runs, use_callgrind, args.top, args.target) for n in names]
    baseline = load_results(args.compare) if args.compare else None
    print(f"On {on['cpu'] or on['arch']}, {on['cores']} cores{', ' + args.target + ' under Node' if args.target else ''}; "
          f"a program that does nothing takes {on['start_seconds'] * 1000:.0f} ms.\n")
    print(summary(results))
    print(table(results, baseline))
    if args.json:
        os.makedirs(os.path.dirname(os.path.abspath(args.json)), exist_ok=True)
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump({"date": time.strftime("%Y-%m-%d"), "commit": commit(), "machine": on,
                       "results": results}, fh, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
