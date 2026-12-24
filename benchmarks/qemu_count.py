#!/usr/bin/env python3
"""The instructions an aarch64 program executes, counted under qemu-aarch64.

    build/myla build prog.my -o prog --target aarch64-linux
    python3 benchmarks/qemu_count.py ./prog [args ...]

For a machine without an aarch64 processor: exact counts, no times
(MYLA-929, MYLA-1021). qemu writes each block it translates (`in_asm`) and
each it runs (`exec,nochain`) into a pipe; a block's instructions times its
runs add up to the total. Also the share of loads and stores, and of those
relative to sp (the frame). One worker thread, unless MYLA_THREADS says
otherwise. About 10 million instructions a second.
"""
from __future__ import annotations

import collections
import os
import subprocess
import sys
import tempfile


def count(argv: list[str]) -> tuple[int, int, int]:
    """(instructions, loads and stores, those of the frame) of one run."""
    runs: collections.Counter[str] = collections.Counter()
    blocks: dict[str, list[int]] = {}
    with tempfile.TemporaryDirectory() as tmp:
        pipe = os.path.join(tmp, "log")
        os.mkfifo(pipe)
        env = {"MYLA_THREADS": "1", **os.environ}
        proc = subprocess.Popen(["qemu-aarch64", "-d", "in_asm,exec,nochain", "-D", pipe, *argv],
                                stdout=subprocess.DEVNULL, env=env)
        at, block = "", [0, 0, 0]
        with open(pipe, encoding="ascii", errors="replace") as log:
            for line in log:
                if line.startswith("Trace"):
                    # Trace 0: <host address> [<flags>/<pc>/…]
                    runs[line.split("/", 2)[1]] += 1
                elif line.startswith("0x"):
                    at = line[2:line.index(":")].zfill(16)
                    block = blocks[at] = [0, 0, 0]
                elif line.startswith(("OBJD-T: ", "        ")):
                    text = line[8:].strip()
                    for i in range(0, len(text), 8):
                        word = int.from_bytes(bytes.fromhex(text[i:i + 8]), "little")
                        memory = word & 0x0A000000 == 0x08000000
                        block[0] += 1
                        block[1] += memory
                        block[2] += memory and word >> 5 & 31 == 31
        proc.wait()
    total = [sum(n * blocks[pc][k] for pc, n in runs.items()) for k in range(3)]
    return total[0], total[1], total[2]


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    n, memory, frame = count(sys.argv[1:])
    print(f"{n:,} instructions, {100 * memory / n:.1f} % loads and stores, {100 * frame / n:.1f} % of the frame")


if __name__ == "__main__":
    main()
