"""A client of a program served over the preview protocol (protocol 1,
docs/Project/Editor-plan.md; lib/ui/host.my), as a user drives it: it
finds elements in the `tree` by role, label, text or id (never by
coordinates written in a test), presses, types, sends keys, and waits for
the tree to show something by asking for it again (no sleeps of a fixed
length). genbeya_lite's end-to-end tests (MYLA-1310) use it on the built
program's `--automation` mode; nothing in it is genbeya_lite's.
"""
from __future__ import annotations

import json
import queue
import subprocess
import threading
import time
from typing import Callable


class Node(dict):
    """An element of the tree: role, label, value, id, x, y, w, h, depth,
    disabled, focused, pressed, hovered."""

    @property
    def centre(self) -> tuple[float, float]:
        return self["x"] + self["w"] / 2, self["y"] + self["h"] / 2


class Driven:
    """A program on real pipes. Its stdout's lines (frames and trees) and
    stderr are read by threads; `tree()` asks for the tree and skips the
    frames before it."""

    def __init__(self, argv: list[str], cwd: str, env: dict | None = None) -> None:
        self.proc = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, text=True, bufsize=1)
        self.lines: queue.Queue = queue.Queue()
        self.stderr: list[str] = []
        self.sent: list[dict] = []
        threading.Thread(target=self._read, daemon=True).start()
        threading.Thread(target=self._read_err, daemon=True).start()
        hello = self._next(120.0)
        assert hello is not None and "hello" in hello, f"no hello: {hello}; stderr: {self.err()}"

    def _read(self) -> None:
        for line in self.proc.stdout:
            self.lines.put(line.rstrip("\n"))
        self.lines.put(None)

    def _read_err(self) -> None:
        for line in self.proc.stderr:
            self.stderr.append(line)

    def err(self) -> str:
        return "".join(self.stderr)[-4000:]

    def _next(self, timeout: float) -> dict | None:
        try:
            line = self.lines.get(timeout=timeout)
        except queue.Empty:
            raise AssertionError(f"no line from the program in {timeout} s; stderr: {self.err()}") from None
        return None if line is None else json.loads(line)

    def send(self, obj: dict) -> None:
        self.sent.append(obj)
        self.proc.stdin.write(json.dumps(obj) + "\n")
        self.proc.stdin.flush()

    # --- what the window shows ------------------------------------------------

    def tree(self) -> list[Node]:
        self.send({"tree": True})
        while True:
            msg = self._next(60.0)
            if msg is None:
                raise AssertionError(f"the program ended; stderr: {self.err()}")
            if "tree" in msg:
                return [Node(n) for n in msg["tree"]["nodes"]]

    @staticmethod
    def matches(n: Node, role: str | None, label: str | None, id: str | None, contains: str | None) -> bool:
        return ((role is None or n["role"] == role) and (label is None or n["label"] == label)
                and (id is None or n["id"] == id) and (contains is None or contains in n["label"]))

    def all(self, role: str | None = None, label: str | None = None, id: str | None = None,
            contains: str | None = None) -> list[Node]:
        return [n for n in self.tree() if self.matches(n, role, label, id, contains)]

    def find(self, **query: str) -> Node:
        found = self.all(**query)
        assert len(found) == 1, f"{query} matches {len(found)} elements"
        return found[0]

    def wait_for(self, what: Callable[[list[Node]], bool], why: str, timeout: float = 60.0) -> list[Node]:
        """The tree, asked for again until `what` holds of it; a failure
        naming `why` after `timeout` seconds."""
        end = time.monotonic() + timeout
        while True:
            t = self.tree()
            if what(t):
                return t
            if time.monotonic() > end:
                labels = [f"{n['role']} {n['label'][:40]!r} #{n['id']}" for n in t][:80]
                raise AssertionError(f"waited {timeout} s for {why}; the tree: {labels}; stderr: {self.err()}")

    def wait_until(self, holds: Callable[[], bool], why: str, timeout: float = 60.0) -> None:
        """Something outside the window (a file) waited for: the tree asked
        for between looks, so the program turns meanwhile."""
        end = time.monotonic() + timeout
        while not holds():
            if time.monotonic() > end:
                raise AssertionError(f"waited {timeout} s for {why}; stderr: {self.err()}")
            self.tree()

    def exists(self, **query: str) -> bool:
        return len(self.all(**query)) > 0

    # --- what a user does -----------------------------------------------------

    def press(self, n: Node, button: str = "left", mods: str = "") -> None:
        x, y = n.centre
        self.send({"pointer": "down", "x": x, "y": y, "button": button, "mods": mods})
        self.send({"pointer": "up", "x": x, "y": y, "button": button, "mods": mods})

    def press_at(self, x: float, y: float, button: str = "left") -> None:
        self.send({"pointer": "down", "x": x, "y": y, "button": button})
        self.send({"pointer": "up", "x": x, "y": y, "button": button})

    def drag(self, a: Node, b: Node) -> None:
        (x0, y0), (x1, y1) = a.centre, b.centre
        self.send({"pointer": "down", "x": x0, "y": y0})
        for k in range(1, 9):
            self.send({"pointer": "move", "x": x0 + (x1 - x0) * k / 8, "y": y0 + (y1 - y0) * k / 8})
        self.send({"pointer": "up", "x": x1, "y": y1})

    def type(self, text: str) -> None:
        self.send({"text": text})

    def key(self, name: str, mods: str = "") -> None:
        self.send({"key": name, "mods": mods})

    def close(self) -> int:
        try:
            self.send({"quit": True})
            self.proc.stdin.close()
        except (BrokenPipeError, ValueError):
            pass
        try:
            return self.proc.wait(timeout=30)
        finally:
            if self.proc.poll() is None:
                self.proc.kill()
                self.proc.wait(timeout=10)
            self.proc.stdout.close()
            self.proc.stderr.close()
