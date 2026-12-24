#!/usr/bin/env python3
"""kernels.my beside kernels.c: nanoseconds and instructions a step.

    python3 benchmarks/kernels/run.py [--rounds N] [--no-instructions] [--json FILE]

Builds Myla's (`build/myla build`) and C's with each compiler found (gcc,
clang) and each set of flags below, checks that all agree on every kernel's
answer (-ffast-math aside, which adds in another order), then runs them in
turn `--rounds` times and keeps each kernel's fastest time, as the machine may
be busy. Instructions are callgrind's (two runs of different lengths
subtracted, so that the setup is left out) and don't depend on the machine's
load; valgrind knows no AVX-512, so -march=native has none.
"""
import argparse
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
FLAGS = {
    "O0": ["-O0"],
    "O2 scalar": ["-O2", "-fno-tree-vectorize"],
    "O2 scalar checked": ["-O2", "-fno-tree-vectorize", "-fwrapv", "-DCHECKED"],
    "O2": ["-O2"],
    "O3 sse2": ["-O3"],
    "O3 native": ["-O3", "-march=native"],
    "O3 native fast-math": ["-O3", "-march=native", "-ffast-math"],
}
STEPS = {"dot64": 4096, "dot32": 4096, "matmul64": 128**3, "matmul32": 128**3,
         "conv64": 65536, "conv32": 65536, "blur8": 262144, "blend8": 262144, "fnv": 262144}


def run(cmd, **kw):
    return subprocess.run([str(c) for c in cmd], check=True, capture_output=True, text=True, **kw)


def measure(exe):
    """{kernel: (ns a step, answer)} of one run."""
    rows = (line.split() for line in run([exe]).stdout.splitlines())
    return {name: (float(ns), answer) for name, ns, answer in rows}


def instructions(exe, kernel, tmp):
    """Instructions a step, or None where callgrind can't run the program."""
    totals = []
    more = max(4, 1_000_000 // STEPS[kernel])  # printing the time costs a few hundred either way
    for repeats in (1, 1 + more):
        r = subprocess.run(["valgrind", "--tool=callgrind", f"--callgrind-out-file={tmp}/cg.out",
                            str(exe), kernel, str(repeats)], capture_output=True, text=True)
        m = re.search(r"Collected : (\d+)", r.stderr)
        if r.returncode or not m:
            return None
        totals.append(int(m.group(1)))
    return (totals[1] - totals[0]) / more / STEPS[kernel]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rounds", type=int, default=5)
    ap.add_argument("--no-instructions", action="store_true")
    ap.add_argument("--json")
    args = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        built = {"Myla": Path(tmp) / "myla"}
        run([ROOT / "build/myla", "build", HERE / "kernels.my", "-o", built["Myla"]])
        for cc in ("gcc", "clang"):
            if not shutil.which(cc):
                continue
            for name, flags in FLAGS.items():
                exe = Path(tmp) / f"{cc}-{name.replace(' ', '-')}"
                run([cc, *flags, HERE / "kernels.c", "-o", exe])
                built[f"{cc} {name}"] = exe
        best, answers = {}, {}
        for _ in range(args.rounds):
            for who, exe in built.items():
                for kernel, (ns, answer) in measure(exe).items():
                    best.setdefault(who, {})[kernel] = min(ns, best.get(who, {}).get(kernel, ns))
                    if "fast-math" not in who and answers.setdefault(kernel, answer) != answer:
                        # -march=native fuses products and sums, which rounds once less
                        if "native" not in who:
                            raise SystemExit(f"{who}: {kernel} gives {answer}, not {answers[kernel]}")
        counts = {}
        if not args.no_instructions and shutil.which("valgrind"):
            for who, exe in built.items():
                if "native" not in who:
                    counts[who] = {k: instructions(exe, k, tmp) for k in STEPS}
    for title, table in (("nanoseconds a step", best), ("instructions a step", counts)):
        if table:
            print(f"\n{title}\n{'':<28}" + "".join(f"{k:>10}" for k in STEPS))
            for who, row in table.items():
                print(f"{who:<28}" + "".join(f"{row[k]:>10.2f}" if row[k] is not None else f"{'-':>10}" for k in STEPS))
    if args.json:
        Path(args.json).write_text(json.dumps({"ns": best, "instructions": counts}, indent=1) + "\n")


if __name__ == "__main__":
    main()
