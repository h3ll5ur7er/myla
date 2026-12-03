#!/usr/bin/env python3
"""Record a session of `myla preview` (MYLA-1264) for the editor panel's
tests (MYLA-1265): the real process driven through protocol 1 with real
pipes, every line both ways written to
tests/burn/data/preview/session-1.jsonl, one JSON object a line:

    {"dir": "in" | "out", "ms": <milliseconds since the start>, "line": "<the exact line, without its end>"}

`in` is a line sent to the process, `out` one it wrote. The session:
hello, the first frame, a tree, a pointer move, a press and release on the
toggle, a key (Tab), a text, a resize, a theme switch, a redraw, a tree,
quit.
After each input it waits until no frame has come for a while, so the
frames each input made follow it. The preview is
tests/burn/data/preview/gallery.my's `the_form`, with the vendored test
font. Run from anywhere, after scripts/bootstrap.sh:

    python3 scripts/record_preview_session.py [--myla build/myla] [--out path]
"""
from __future__ import annotations

import argparse
import json
import os
import queue
import subprocess
import sys
import tempfile
import threading
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--myla", default=os.path.join(REPO, "build", "myla"))
    ap.add_argument("--out", default=os.path.join(REPO, "tests", "burn", "data", "preview", "session-1.jsonl"))
    args = ap.parse_args()
    with tempfile.TemporaryDirectory() as cache:
        env = dict(os.environ, XDG_CACHE_HOME=cache)
        proc = subprocess.Popen([args.myla, "preview", "tests/burn/data/preview/gallery.my", "--only", "the_form",
                                 "--font", "tests/burn/data/images/fonts/MylaTestSans.ttf", "--stdlib", "lib"],
                                cwd=REPO, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        lines: queue.Queue = queue.Queue()
        threading.Thread(target=lambda: [lines.put(l) for l in proc.stdout] + [lines.put(None)], daemon=True).start()
        start = time.monotonic()
        record: list[dict] = []

        def note(direction: str, line: str) -> None:
            record.append({"dir": direction, "ms": round((time.monotonic() - start) * 1000), "line": line})

        def read(timeout: float) -> dict | None:
            line = lines.get(timeout=timeout)
            if line is None:
                return None
            line = line.rstrip("\n")
            note("out", line)
            return json.loads(line)

        def settle(quiet: float = 0.5) -> list[dict]:
            got = []
            while True:
                try:
                    obj = read(quiet)
                except queue.Empty:
                    return got
                if obj is None:
                    return got
                got.append(obj)

        def send(obj: dict) -> None:
            line = json.dumps(obj, separators=(",", ":"))
            note("in", line)
            proc.stdin.write(line + "\n")
            proc.stdin.flush()

        assert "hello" in read(120)
        assert "frame" in read(60)
        send({"tree": True})
        tree = read(30)["tree"]["nodes"]
        toggle = next(n for n in tree if n["id"] == "wifi")
        x, y = toggle["x"] + toggle["w"] / 2, toggle["y"] + toggle["h"] / 2
        send({"pointer": "move", "x": x, "y": y})
        settle()
        send({"pointer": "down", "x": x, "y": y, "button": "left"})
        send({"pointer": "up", "x": x, "y": y, "button": "left"})
        settle()
        send({"key": "tab"})
        settle()
        send({"text": "hi"})
        settle()
        send({"resize": {"width": 300, "height": 220, "scale": 1}})
        settle()
        send({"theme": "dark"})
        settle()
        send({"redraw": True})
        settle()
        send({"tree": True})
        settle()
        send({"quit": True})
        settle(5)
        code = proc.wait(timeout=20)
        if code != 0:
            print(f"the preview ended with {code}", file=sys.stderr)
            return 1
    with open(args.out, "w", encoding="utf-8") as fh:
        for r in record:
            fh.write(json.dumps(r, separators=(",", ":")) + "\n")
    print(f"wrote {len(record)} lines to {os.path.relpath(args.out, REPO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
