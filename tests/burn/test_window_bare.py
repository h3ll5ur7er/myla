"""Burn test: a window without the system's frame (MYLA-1430,
docs/Architecture/UI/Title-bar.md), `window.open(…, framed: false)`.

- `Headless`: the requests recorded, the state they lead to, the parts, the
  text form, interpreted and natively.
- `WindowManagers`: `data/bare_window.my` under Xvfb with each of the window
  managers in MANAGERS that is installed, and with none: a real pointer and
  real keys (xdotool, XTEST) drag its caption and its corner, maximise,
  restore, minimise and close it; the geometry and the window manager's
  properties are read back. `twm`, which ignores the hint and keeps its
  frame, must be told apart. Skipped, saying so, without Xvfb and xdotool.
- `Wine`: the window's answers to WM_NCHITTEST and the rest asked by
  `data/bare_window.c` from another process, then the caption and the top
  border dragged and the caption double-clicked by X11's pointer. Wine draws
  no frame of its own there (its X11 driver's `Decorated` is N): by default
  it lets the X11 window manager put a title bar over the window's top,
  which Windows doesn't do.
- `OnWindows` (CI's burn-windows job): the same C program, which drags with
  SendInput there."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import time
import unittest

from ._native import (BUILD_TARGET, CAN_BUILD_NATIVE, ON_WINDOWS, SKIP_REASON, Program, build_and_run_full, native_build,
                      selfhost_run, wine, wine_server, write_program)
from ._tools import STDLIB_ROOT, selfhost_tool
from .test_window import xvfb_display

DATA = os.path.join(os.path.dirname(__file__), "data")
SOURCE = os.path.join(DATA, "bare_window.my")
QUIET = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}

HEADLESS = """import std.window as window
from std.window import Window, WindowRequest, WindowEdge, WindowPart, Event
import std.image as image

async fun shown(win: Window) -> Window {
    var w = win
    while let Some(e) = await w.next_event() { print(f"  {e}") }
    return w
}

#main
async fun main() {
    var w = window.headless(40, 20, 1.0, framed: false)
    w = await shown(w)
    for r in [WindowRequest.Move, WindowRequest.Resize(WindowEdge.Left), WindowRequest.Maximize, WindowRequest.Maximize,
              WindowRequest.Minimize, WindowRequest.Menu(3, 4), WindowRequest.Restore, WindowRequest.Close] {
        w.request(r)
        w = await shown(w)
    }
    print(w.requested().len())
    print(w.requested()[1] == WindowRequest.Resize(WindowEdge.Left))
    w.set_parts([(WindowPart.Caption, image.rect(0, 0, 40, 10))])
    print(w.parts().len())
    w.close()
    w.request(WindowRequest.Minimize)
    print(w.requested().len())
    print(window.headless(4, 4, 1.0).state().framed)
}
"""
HEADLESS_OUT = """  resize 40 20 1
  state maximized can-minimize can-maximize
  state can-minimize can-maximize
  close
8
true
1
8
true
"""


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class Headless(unittest.TestCase):
    def test_requests_are_kept_and_answered(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, HEADLESS)
            self.assertEqual(selfhost_run(path), (HEADLESS_OUT, "", 0))
            self.assertEqual(build_and_run_full(Program(path), argv0=path), (HEADLESS_OUT, "", 0))


class _Display:
    """An Xvfb display with a window manager, and xdotool on it."""

    def __init__(self, case: type[unittest.TestCase] | unittest.TestCase, manager: list[str], tmp: str) -> None:
        self.name = f":{xvfb_display()}"
        # every file a window manager writes (settings, sockets) in `tmp`
        self.env = {k: v for k, v in os.environ.items() if k not in ("MYLA_WINDOW", "TMPDIR", "WAYLAND_DISPLAY")}
        # (LC_ALL: twm finds no fonts for the UTF-8 locale Python gives its children)
        self.env |= {"DISPLAY": self.name, "XAUTHORITY": "/nonexistent", "HOME": tmp, "XDG_RUNTIME_DIR": tmp, "LC_ALL": "C"}
        add = case.addClassCleanup if isinstance(case, type) else case.addCleanup
        self.procs: list[subprocess.Popen] = []
        self.managed = bool(manager)
        add(self.stop)
        self.start(["Xvfb", self.name, "-screen", "0", "640x480x24", "-nolisten", "tcp", "-noreset"])
        for _ in range(200):
            if os.path.exists(f"/tmp/.X11-unix/X{self.name[1:]}"):
                break
            time.sleep(0.05)
        if manager:
            time.sleep(1)               # the server listens before it is ready
            self.start(manager)
            time.sleep(2)
            # one that follows EWMH says when it manages the screen, which
            # takes mutter and kwin longer than that on a busy machine (twm
            # says nothing)
            for _ in range(200 if manager[0] != "twm" else 0):
                told = subprocess.run(["xprop", "-root", "_NET_SUPPORTED"], env=self.env, capture_output=True, text=True, timeout=30).stdout
                if "_NET_WM_ACTION_MINIMIZE" in told or self.procs[-1].poll() is not None:
                    break
                time.sleep(0.1)
            if self.procs[-1].poll() is not None:
                raise AssertionError(f"{manager[0]} ended at once")

    def start(self, argv: list[str]) -> None:
        self.procs.append(subprocess.Popen(argv, env=self.env, cwd=self.env["HOME"], **QUIET))

    def stop(self) -> None:
        for p in reversed(self.procs):
            p.terminate()           # killed, an X server leaves its lock behind
            try:
                p.wait(10)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait(10)

    def tool(self, *words: object) -> str:
        return subprocess.run(["xdotool", *map(str, words)], env=self.env, capture_output=True, text=True, timeout=30).stdout

    def box(self, wid: str) -> tuple[int, int, int, int]:
        out = dict(line.split("=") for line in self.tool("getwindowgeometry", "--shell", wid).splitlines() if "=" in line)
        return int(out["X"]), int(out["Y"]), int(out["WIDTH"]), int(out["HEIGHT"])

    def becomes(self, wid: str, want: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
        """The window's box once it is `want`, or as it is after five seconds."""
        for _ in range(50):
            got = self.box(wid)
            if got == want:
                break
            time.sleep(0.1)
        return got

    def drag(self, wid: str, x: int, y: int, dx: int, dy: int) -> None:
        """The left button pressed at (x, y), moved and let go. It is held
        until the window follows: a manager takes the pointer over some time
        after the program asked it to, and on a busy machine a press let go
        after a fifth of a second was over by then. (One that moves an outline
        alone changes nothing before the end.)"""
        before = self.box(wid)
        self.tool("mousemove", x, y, "sleep", 0.2, "mousedown", 1, "sleep", 0.2)
        end = time.monotonic() + 3
        nudge = 0
        while self.box(wid) == before and time.monotonic() < end:
            self.tool("mousemove", x + dx // 2 + nudge, y + dy // 2, "sleep", 0.1)
            nudge ^= 1
        self.tool("mousemove", x + dx, y + dy, "sleep", 0.2, "mouseup", 1, "sleep", 0.2)

    def prop(self, wid: str, name: str) -> str:
        return subprocess.run(["xprop", "-id", wid, name], env=self.env, capture_output=True, text=True, timeout=30).stdout


MANAGERS = {"none": [], "openbox": ["openbox"], "xfwm4": ["xfwm4"], "metacity": ["metacity"],
            "mutter": ["mutter", "--x11", "--sm-disable"], "kwin_x11": ["kwin_x11"]}


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(all(shutil.which(t) for t in ("Xvfb", "xdotool", "xprop")), "the window managers' tests need Xvfb, xdotool and xprop")
@unittest.skipIf(BUILD_TARGET in ("wasm32-wasi", "x86_64-windows"), "Linux's X11")
class WindowManagers(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.dir = tempfile.mkdtemp(prefix="myla_bare_")
        cls.addClassCleanup(shutil.rmtree, cls.dir, True)
        cls.binary = os.path.join(cls.dir, "bare")
        native_build(Program(SOURCE), cls.binary)

    def open(self, d: _Display) -> tuple[subprocess.Popen, str, str]:
        proc = subprocess.Popen([self.binary], stdout=subprocess.PIPE, text=True, env=d.env)
        self.addCleanup(proc.stdout.close)
        self.addCleanup(proc.wait, 10)
        self.addCleanup(proc.kill)
        ready = proc.stdout.readline()
        got = re.fullmatch(r"ready (\d+) (state.*)\n", ready)
        self.assertIsNotNone(got, ready)
        # a window manager that follows ICCCM puts WM_STATE on a window once
        # it manages it, and places it then: on a busy machine kwin did after
        # the window's box was read (found at the screen's middle, not where
        # it was dragged to)
        for _ in range(100 if d.managed else 0):
            if "window state" in d.prop(got.group(1), "WM_STATE"):
                break
            time.sleep(0.1)
        time.sleep(0.7)
        return proc, got.group(1), got.group(2)

    def test_it_is_moved_resized_maximised_and_minimised(self) -> None:
        for name, argv in MANAGERS.items():
            with self.subTest(manager=name):
                if argv and not shutil.which(argv[0]):
                    self.skipTest(f"{name} isn't installed")
                home = tempfile.mkdtemp(dir=self.dir)
                d = _Display(self, argv, home)
                proc, wid, state = self.open(d)
                self.assertEqual(state, "state can-maximize" if name == "none" else "state can-minimize can-maximize")
                x, y, w, h = d.box(wid)
                self.assertEqual((w, h), (200, 120))
                d.drag(wid, x + 100, y + 15, 60, 40)
                x, y = x + 60, y + 40
                self.assertEqual(d.becomes(wid, (x, y, w, h)), (x, y, w, h), "moved")
                d.drag(wid, x + w - 4, y + h - 4, 40, 30)
                w, h = w + 40, h + 30
                self.assertEqual(d.becomes(wid, (x, y, w, h)), (x, y, w, h), "resized")
                d.tool("windowfocus", wid, "sleep", 0.3, "key", "m")
                self.assertEqual(d.becomes(wid, (0, 0, 640, 480)), (0, 0, 640, 480), "maximised")
                if argv:
                    self.assertIn("_NET_WM_STATE_MAXIMIZED_VERT", d.prop(wid, "_NET_WM_STATE"))
                time.sleep(0.3)
                d.tool("key", "m")
                self.assertEqual(d.becomes(wid, (x, y, w, h)), (x, y, w, h), "restored")
                if argv:
                    d.tool("sleep", 0.3, "key", "i", "sleep", 0.5)
                    self.assertIn("Iconic", d.prop(wid, "WM_STATE"))
                    d.tool("windowmap", wid, "sleep", 0.5)
                d.tool("mousemove", 2, 2, "sleep", 0.3, "windowfocus", wid, "sleep", 0.3, "key", "q")
                out = proc.stdout.read()
                self.assertEqual(proc.wait(30), 0)
                self.assertIn("state maximized ", out)
                self.assertRegex(out, r"(?s)state maximized .*\nstate can-.*left\n.*close\nclosed\n$")
                self.assertNotIn("framed", out)
                d.stop()

    @unittest.skipUnless(shutil.which("twm"), "twm isn't installed: the window manager that keeps its frame")
    def test_a_frame_the_window_manager_keeps_is_told(self) -> None:
        home = tempfile.mkdtemp(dir=self.dir)
        with open(os.path.join(home, ".twmrc"), "w", encoding="utf-8") as fh:
            fh.write("RandomPlacement\n")
        d = _Display(self, ["twm"], home)
        proc, wid, _ = self.open(d)
        d.tool("mousemove", d.box(wid)[0] + 20, d.box(wid)[1] + 60, "sleep", 0.3, "key", "q")
        self.assertIn("\nstate framed can-minimize can-maximize\n", proc.stdout.read())

    @unittest.skipUnless(shutil.which("twm"), "twm isn't installed: the window manager that keeps its frame")
    def test_a_window_manager_that_comes_later_is_known_by_its_frame(self) -> None:
        """An old window manager started after the window (or not yet ready
        when the window asked who redirects the root, as on CI's aarch64 in
        December 2026) minimises all the same: its frame says that it is
        there."""
        home = tempfile.mkdtemp(dir=self.dir)
        with open(os.path.join(home, ".twmrc"), "w", encoding="utf-8") as fh:
            fh.write("RandomPlacement\n")
        d = _Display(self, [], home)
        proc, wid, state = self.open(d)
        self.assertEqual(state, "state can-maximize")
        d.start(["twm"])
        time.sleep(3)
        d.tool("mousemove", d.box(wid)[0] + 20, d.box(wid)[1] + 60, "sleep", 0.3, "windowfocus", wid, "sleep", 0.3, "key", "q")
        self.assertIn("\nstate framed can-minimize can-maximize\n", proc.stdout.read())


PROBE_OUT = """client 200 120
above it 0 0
hit content 1
hit caption 2
hit content on the caption 1
hit maximize 9
hit top 12
hit top left 13
hit top right 14
borders 10 11 15
{drags}maximized 1 0
  its top on the screen 0 0
hit at the very top 2
hit maximize 9
restored 1 0
back by 0 0
  size by 0 0
double click maximizes 1 0
back by 0 0
  size by 0 0
minimized 1 0
shown again 1 0
"""
DRAGS = """dragged by 30 24
  size by 0 0
resized at the top by 0 -12
  size by 0 12
"""
IMPORTS = {"user32": ["FindWindowW", "GetWindowRect", "GetClientRect", "ClientToScreen", "SendMessageW", "PostMessageW", "IsZoomed",
                      "IsIconic", "ShowWindow", "SetForegroundWindow", "SetCursorPos", "SendInput", "SetProcessDPIAware"],
           "kernel32": ["Sleep", "GetStdHandle", "WriteFile", "ExitProcess"]}


def build_probe(tmp: str, *flags: str) -> str:
    exe, obj, libs = os.path.join(tmp, "probe.exe"), os.path.join(tmp, "probe.obj"), []
    for dll, names in IMPORTS.items():
        definition = os.path.join(tmp, f"{dll}.def")
        with open(definition, "w", encoding="utf-8") as fh:
            fh.write(f"LIBRARY {dll}.dll\nEXPORTS\n" + "".join(f"  {n}\n" for n in names))
        libs.append(os.path.join(tmp, f"{dll}.lib"))
        subprocess.run(["llvm-dlltool", "-m", "i386:x86-64", "-d", definition, "-l", libs[-1]], check=True, timeout=60)
    subprocess.run(["clang", "--target=x86_64-pc-windows-msvc", "-O1", "-fshort-wchar", "-fno-builtin", *flags, "-c",
                    os.path.join(DATA, "bare_window.c"), "-o", obj], check=True, timeout=60)
    subprocess.run(["lld-link", "/nologo", "/subsystem:console", "/entry:start", "/nodefaultlib", f"/out:{exe}", obj, *libs],
                   check=True, timeout=60)
    return exe


@unittest.skipUnless(all(shutil.which(t) for t in ("clang", "llvm-dlltool", "lld-link")), "needs clang, llvm-dlltool and lld-link")
class Windows(unittest.TestCase):
    def built(self) -> str:
        self.dir = tempfile.mkdtemp(prefix="myla_bare_")
        self.addCleanup(shutil.rmtree, self.dir, True)
        exe = os.path.join(self.dir, "bare.exe")
        proc = subprocess.run([selfhost_tool("main"), "build", SOURCE, "-o", exe, "--stdlib", STDLIB_ROOT, "--target", "x86_64-windows"],
                              capture_output=True, text=True, timeout=600)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        return exe

    @unittest.skipUnless(ON_WINDOWS, "Windows itself")
    def test_on_windows(self) -> None:
        env = {k: v for k, v in os.environ.items() if k != "MYLA_WINDOW"}
        proc = subprocess.Popen([self.built()], stdout=subprocess.PIPE, text=True, encoding="utf-8", env=env)
        try:
            probe = subprocess.run([build_probe(self.dir, "-DREAL_INPUT")], capture_output=True, text=True, timeout=120)
            self.assertEqual(probe.stdout, PROBE_OUT.format(drags=DRAGS))
            self.check_events(proc.communicate(timeout=30)[0])
        finally:
            proc.kill()
            proc.stdout.close()
            proc.wait(10)

    def check_events(self, out: str) -> None:
        """What the program itself saw of what the probe did."""
        for line in ("button left down 150 20", "button left up 150 20", "state maximized can-minimize can-maximize", "close", "closed"):
            self.assertIn(line + "\n", out)

    @unittest.skipIf(ON_WINDOWS, "test_on_windows")
    @unittest.skipUnless(wine() and shutil.which("Xvfb") and shutil.which("xdotool"), "needs Wine, Xvfb and xdotool")
    def test_under_wine(self) -> None:
        exe = self.built()
        d = _Display(self, [], self.dir)
        env = d.env | {"WINEPREFIX": os.path.join(self.dir, "wine"), "WINEDEBUG": "-all", "LC_ALL": "C.UTF-8"}

        def run(*argv: str) -> str:
            return subprocess.run([*wine(), *argv], env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, text=True, encoding="utf-8", timeout=300).stdout

        run("wineboot", "-i")
        if wine_server():
            self.addCleanup(subprocess.run, [wine_server(), "-k"], env=env, timeout=60, **QUIET)
        run("reg", "add", r"HKCU\Software\Wine\X11 Driver", "/v", "Decorated", "/d", "N", "/f")
        with open(os.path.join(self.dir, "out"), "w+", encoding="utf-8") as fh:
            proc = subprocess.Popen([*wine(), exe], env=env, stdin=subprocess.DEVNULL, stdout=fh, stderr=subprocess.DEVNULL)
            self.addCleanup(proc.kill)
            self.assertEqual(run(build_probe(self.dir)), PROBE_OUT.format(drags=""))
            proc.wait(30)
            fh.seek(0)
            self.check_events(fh.read())
            # X11's pointer: Wine's window is the X11 window, borders included
            proc = subprocess.Popen([*wine(), exe], env=env, stdin=subprocess.DEVNULL, stdout=fh, stderr=subprocess.DEVNULL)
            self.addCleanup(proc.kill)
            wid = ""
            for _ in range(100):
                wid = (d.tool("search", "--name", "^bare$").split() or [""])[-1]
                if wid:
                    break
                time.sleep(0.1)
            time.sleep(1)
            x, y, w, h = d.box(wid)
            d.drag(wid, x + 100, y + 20, 50, 40)
            x, y = x + 50, y + 40
            self.assertEqual(d.becomes(wid, (x, y, w, h)), (x, y, w, h), "moved by its caption")
            d.drag(wid, x + 100, y + 1, 0, -20)
            top = d.box(wid)
            self.assertEqual((top[1] + top[3], top[3] > h), (y + h, True), "resized by its top border")
            d.tool("mousemove", x + 100, y + 10, "sleep", 0.2, "click", 1, "sleep", 0.05, "click", 1, "sleep", 1)
            d.tool("windowfocus", wid, "key", "q")
            proc.wait(30)
            fh.seek(0)
            self.assertRegex(fh.read(), r"state maximized .*\nresize 640 480 1\n")


if __name__ == "__main__":
    unittest.main()
