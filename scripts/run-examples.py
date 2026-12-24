#!/usr/bin/env python3
"""run-examples.py MYLA [EXAMPLE...]: every example built by MYLA for this
machine prints what MYLA's interpreter prints, and ends with its status
(MYLA-2059; CI's bootstrap-arm64 and bootstrap-windows run it with the
`build/myla` they bootstrapped).

Each of examples/*.my (or the files named) is built, interpreted and run,
with nothing on its standard input; its two outputs together, in the order
written, and its status must be the same bytes both ways. As many examples
at once as there are CPUs (`-j N` to change). Exits 1 if one didn't build or
differs, after naming each with the first lines that do."""
from __future__ import annotations

import argparse
import concurrent.futures
import difflib
import glob
import os
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def output(argv: list[str]) -> tuple[bytes, int]:
    """What `argv` wrote and its status (its low byte, as a shell reads it)."""
    p = subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=ROOT)
    return p.stdout, p.returncode & 0xFF


def check(myla: str, example: str, directory: str) -> str:
    """Why the example isn't right, "" when it is."""
    exe = os.path.join(directory, os.path.basename(example)[:-3] + (".exe" if os.name == "nt" else ""))
    said, status = output([myla, "build", example, "-o", exe])
    if status:
        return f"build failed: {example}\n{said.decode(errors='replace')}"
    want, got = output([myla, "interp", example]), output([exe])
    os.remove(exe)
    if want == got:
        return ""
    lines = [text.decode(errors="replace").splitlines() + [f"exit {code}"] for text, code in (want, got)]
    diff = list(difflib.unified_diff(*lines, "interpreted", "built", lineterm=""))[:20]
    # (a line's end alone may differ)
    return "\n".join([f"differs: {example}", *(diff or [f"{want[0][-200:]!r}", f"{got[0][-200:]!r}"])])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.partition("\n")[0])
    ap.add_argument("myla")
    ap.add_argument("examples", nargs="*")
    ap.add_argument("-j", type=int, default=os.cpu_count() or 1)
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    examples = args.examples or sorted(os.path.relpath(p, ROOT).replace(os.sep, "/")
                                       for p in glob.glob(os.path.join(ROOT, "examples", "*.my")))
    if not examples:
        print("no examples", file=sys.stderr)
        return 1
    # those with a window first: interpreted, they take longest
    examples.sort(key=lambda e: not os.path.basename(e).startswith("ui_"))
    start = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="myla-examples-") as tmp, \
            concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.j)) as pool:
        myla = os.path.abspath(args.myla)
        wrong = [why for why in pool.map(lambda e: check(myla, e, tmp), examples) if why]
    for why in wrong:
        print(why)
    print(f"{len(examples) - len(wrong)} of {len(examples)} examples give what the interpreter gives"
          f" ({time.monotonic() - start:.0f} s, {args.j} at once)")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
