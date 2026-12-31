"""Burn test: what an X11 window of `std.window` says to other clients, under
`Xvfb`: X clients in Python own the selections, ask for them, manage the
clipboard and look at the pointer, each with the timing the case is about.
test_window.py has the windows' own ends and xclip."""
import contextlib
import os
import select
import struct
import subprocess
import tempfile
import threading
import time
import unittest
import zlib

from . import test_window
from ._native import Program, native_build, run_argv
from ._tools import STDLIB_ROOT, selfhost_tool
from .test_window import _X

PROGRAM = os.path.join(os.path.dirname(__file__), "data", "x11_window.my")
ATOM, INTEGER, STRING = 4, 19, 31
PROPERTY, SELECTION_CLEAR, SELECTION_REQUEST, SELECTION_NOTIFY = 28, 29, 30, 31


class Client(_X):
    """An X client with a window of its own, which keeps the events that come
    while it waits for a reply."""

    def __init__(self, display: int):
        super().__init__(display)
        self.events: list[bytes] = []
        base, = struct.unpack_from("<I", self.setup, 12)
        self.wid = self.next_id = base + 1
        # CreateWindow, its events PropertyChange
        self.request(struct.pack("<BBHIIhhHHHHIII", 1, 0, 0, self.wid, self.root, 0, 0, 1, 1, 0, 1, 0, 2048, 1 << 22))

    def reply(self) -> bytes:
        while True:
            p = self.recv(32)
            if p[0] == 1:
                return p + self.recv(struct.unpack_from("<I", p, 4)[0] * 4)
            assert p[0] != 0, f"X error {p[1]}"
            self.events.append(p)

    def event(self, kind: int, wait: float = 20.0) -> bytes:
        """The next event of the kind, those before it dropped."""
        end = time.monotonic() + wait
        while True:
            while self.events:
                e = self.events.pop(0)
                if e[0] & 127 == kind:
                    return e
            if not select.select([self.s], [], [], max(0.0, end - time.monotonic()))[0]:
                raise AssertionError(f"no event {kind} in {wait} s")
            p = self.recv(32)
            assert p[0] > 1, f"X error {p[1]}"
            self.events.append(p)

    def change(self, wid: int, prop: int, kind: int, size: int, data: bytes, mode: int = 0) -> None:
        self.request(struct.pack("<BBHIIIBxxxI", 18, mode, 0, wid, prop, kind, size, len(data) * 8 // size) + data)

    def get(self, wid: int, prop: int, delete: bool = False) -> tuple[int, int, bytes]:
        """A property: its type, its format, its bytes."""
        self.request(struct.pack("<BBHIIIII", 20, delete, 0, wid, prop, 0, 0, 1 << 24))
        r = self.reply()
        n, = struct.unpack_from("<I", r, 16)
        return struct.unpack_from("<I", r, 8)[0], r[1], r[32:32 + n * (r[1] // 8)]

    def now(self) -> int:
        """The server's time: that of a property's change."""
        self.change(self.wid, self.atom("NOW"), INTEGER, 32, b"", 2)
        return struct.unpack_from("<I", self.event(PROPERTY), 12)[0]

    def own(self, selection: int) -> int:
        at = self.now()
        self.request(struct.pack("<BxHIII", 22, 0, self.wid, selection, at))
        assert self.owner(selection) == self.wid
        return at

    def owner(self, selection: int) -> int:
        self.request(struct.pack("<BxHI", 23, 0, selection))
        return struct.unpack_from("<I", self.reply(), 8)[0]

    def asked(self) -> tuple[int, int, int, int, int]:
        """The next question for a selection of this client's: the time, the
        window that asks, the selection, the target, the property."""
        e = self.event(SELECTION_REQUEST)
        at, _, *rest = struct.unpack_from("<6I", e, 4)
        return (at, *rest)

    def notify(self, asked: tuple, prop: int) -> None:
        self.send(asked[1], 0, struct.pack("<BxHIIIII8x", SELECTION_NOTIFY, 0, asked[0], *asked[1:4], prop))
        self.sync()

    def watch(self, wid: int) -> None:
        """A window's properties told to this client too."""
        self.request(struct.pack("<BxHIII", 2, 0, wid, 2048, 1 << 22))

    def deleted(self, wid: int, prop: int) -> None:
        while True:
            e = self.event(PROPERTY)
            if struct.unpack_from("<II", e, 4) == (wid, prop) and e[16] == 1:
                return

    def pointer(self, wid: int, at: int, down: int) -> tuple[int, int, int, int, tuple[int, ...]]:
        """The pointer shown at that place of the window: its size, its point
        and its pixels 0xAARRGGBB (XFIXES' GetCursorImage)."""
        self.request(struct.pack("<BxHIIhhHHhh", 41, 0, 0, wid, 0, 0, 0, 0, at, down))      # WarpPointer
        self.request(struct.pack("<BxHHxx", 98, 0, 6) + b"XFIXES")                          # QueryExtension
        major = self.reply()[9]
        self.request(struct.pack("<BBHII", major, 0, 0, 4, 0))
        self.reply()
        self.request(struct.pack("<BBH", major, 4, 0))
        r = self.reply()
        w, h, px, py = struct.unpack_from("<4H", r, 12)
        return w, h, px, py, struct.unpack_from(f"<{w * h}I", r, 32)

    def focus(self, wid: int) -> None:
        self.send(wid, 2097152, struct.pack("<BBHIB23x", 9, 0, 0, wid, 0))
        self.sync()


class Clients(test_window.X11):
    """The display of test_window's class, without its tests."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.dir = tempfile.TemporaryDirectory()
        cls.built = os.path.join(cls.dir.name, "x11")
        native_build(Program(PROGRAM), cls.built)

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls.dir.cleanup()

    @contextlib.contextmanager
    def client(self):
        x = Client(self.display)
        try:
            yield x
        finally:
            x.s.close()

    @contextlib.contextmanager
    def program(self, *args: str, env: dict | None = None, interpreted: bool = False):
        """The program, running: the process and its window."""
        argv, exe = run_argv(self.built, "x11", list(args))
        if interpreted:
            argv, exe = [selfhost_tool("main"), "interp", PROGRAM, *args, "--stdlib", STDLIB_ROOT], None
        p = subprocess.Popen(argv, executable=exe, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                             env=dict(self.x_env(), **(env or {})))
        # (a program that hangs ends its output, which fails the case)
        watchdog = threading.Timer(60, p.kill)
        watchdog.start()
        try:
            ready = p.stdout.readline()
            self.assertTrue(ready.startswith("ready "), ready)
            yield p, int(ready.split()[1])
        finally:
            watchdog.cancel()
            p.kill()
            p.wait(10)
            p.stdout.close()

    def says(self, p: subprocess.Popen, *want: str) -> None:
        self.assertEqual([p.stdout.readline().rstrip("\n") for _ in want], list(want))


for name in [n for n in dir(test_window.X11) if n.startswith("test_")]:
    setattr(Clients, name, None)


class Selections(Clients):
    def pieces(self, x: Client, pause: float, pieces: list[bytes], ends: bool = True) -> None:
        """The next question answered by INCR, `pause` seconds before each
        piece; without `ends` nothing comes after the last."""
        asked = x.asked()
        _, to, _, target, prop = asked
        x.watch(to)
        x.change(to, prop, x.atom("INCR"), 32, struct.pack("<I", sum(map(len, pieces))))
        x.notify(asked, prop)
        for piece in pieces + ([b""] if ends else []):
            x.deleted(to, prop)
            time.sleep(pause)
            x.change(to, prop, target, 8, piece)
            x.sync()

    def test_a_transfer_that_goes_on_may_take_longer_than_the_wait(self):
        pieces = [bytes([97 + i]) * 5000 for i in range(4)]
        with self.client() as x:
            x.own(x.atom("CLIPBOARD"))
            with self.program("read") as (p, _):
                began = time.monotonic()
                self.pieces(x, 0.7, pieces)
                whole = b"".join(pieces)
                self.says(p, f"{len(whole)} bytes {zlib.crc32(whole)}")
                self.assertGreater(time.monotonic() - began, 3)

    def test_a_transfer_that_stands_still_ends(self):
        with self.client() as x:
            x.own(x.atom("CLIPBOARD"))
            with self.program("read") as (p, _):
                self.pieces(x, 0, [b"a" * 5000, b"b" * 5000], ends=False)
                began = time.monotonic()
                self.says(p, "error: protocol error: the selection's owner didn't answer in 2000 ms")
                self.assertGreater(time.monotonic() - began, 1.5)

    def test_an_answer_that_came_while_the_program_was_busy(self):
        # a second task holds the only thread for longer than the wait
        for interpreted in (False, True):
            with self.subTest(interpreted=interpreted), self.client() as x:
                x.own(x.atom("CLIPBOARD"))
                with self.program("busy", env={"MYLA_THREADS": "1"}, interpreted=interpreted) as (p, _):
                    asked = x.asked()
                    x.change(asked[1], asked[4], asked[3], 8, b"in time")
                    # (told once the task is through, as by an owner in the
                    # same program)
                    time.sleep(2.9)
                    x.notify(asked, asked[4])
                    self.says(p, "'in time'")

    def ask(self, x: Client, target: str, at: int = 0, prop: str = "ANSWER") -> tuple[int, int, bytes] | None:
        """The clipboard as the target, asked at the time: None if refused."""
        p = x.atom(prop)
        x.request(struct.pack("<BxHIIIII", 24, 0, x.wid, x.atom("CLIPBOARD"), x.atom(target), p, at))
        return self.answered(x, p)

    def answered(self, x: Client, p: int) -> tuple[int, int, bytes] | None:
        got, = struct.unpack_from("<I", x.event(SELECTION_NOTIFY), 20)
        if got == 0:
            return None
        self.assertEqual(got, p)
        kind, size, data = x.get(x.wid, p, delete=True)
        if kind == x.atom("INCR"):
            whole, = struct.unpack("<I", data)
            data = b""
            while True:
                e = x.event(PROPERTY)
                if struct.unpack_from("<II", e, 4) == (x.wid, p) and e[16] == 0:
                    kind, size, piece = x.get(x.wid, p, delete=True)
                    self.assertLessEqual(len(piece), 65536)
                    if not piece:
                        break
                    data += piece
            self.assertEqual(len(data), whole)
        return kind, size, data

    def test_the_time_and_several_targets_at_once(self):
        with self.client() as x:
            before = x.now()
            time.sleep(0.05)
            with self.program("copy", "grüße", "serve") as (p, wid):
                self.says(p, "copied true")
                after = x.now()
                kind, size, data = self.ask(x, "TIMESTAMP")
                since, = struct.unpack("<I", data)
                self.assertEqual((kind, size), (INTEGER, 32))
                self.assertTrue(before < since <= after, (before, since, after))
                # a question from before the copy is none for it
                self.assertIsNone(self.ask(x, "UTF8_STRING", since - 1))
                self.assertEqual(self.ask(x, "UTF8_STRING", since), (x.atom("UTF8_STRING"), 8, "grüße".encode()))
                names = [x.atom(n) for n in ("TARGETS", "TIMESTAMP", "MULTIPLE", "UTF8_STRING")]
                self.assertEqual(struct.unpack("<8I", self.ask(x, "TARGETS")[2])[:4], tuple(names))
                # two that work and one that doesn't
                a, b, c = x.atom("A"), x.atom("B"), x.atom("C")
                pairs = [x.atom("UTF8_STRING"), a, x.atom("image/png"), b, STRING, c]
                x.change(x.wid, x.atom("ANSWER"), x.atom("ATOM_PAIR"), 32, struct.pack("<6I", *pairs))
                pairs[3] = 0
                self.assertEqual(self.ask(x, "MULTIPLE"), (x.atom("ATOM_PAIR"), 32, struct.pack("<6I", *pairs)))
                self.assertEqual(x.get(x.wid, a)[2], "grüße".encode())
                self.assertEqual(x.get(x.wid, b)[0], 0)
                self.assertEqual(x.get(x.wid, c)[::2], (STRING, "grüße".encode("latin-1")))

    def test_a_loss_from_before_the_copy(self):
        """The program hears of another client's taking the clipboard only
        after it took it back."""
        with self.client() as x:
            with self.program("copy", "one", "wait", "1000", "copy", "two", "serve") as (p, wid):
                self.says(p, "copied true")
                x.own(x.atom("CLIPBOARD"))
                self.says(p, "copied true")
                self.assertEqual(self.ask(x, "UTF8_STRING")[2], b"two")

    def test_the_clipboard_manager_gets_the_text_at_the_close(self):
        for silent in (False, True):
            with self.subTest(silent=silent), self.client() as x:
                manager, save, clip = x.atom("CLIPBOARD_MANAGER"), x.atom("SAVE_TARGETS"), x.atom("CLIPBOARD")
                x.own(manager)
                with self.program("copies", "serve") as (p, wid):
                    self.says(p, "copied true")
                    x.focus(wid)
                    asked = x.asked()
                    self.assertEqual(asked[1:4], (wid, manager, save))
                    kind, size, data = x.get(wid, asked[4])
                    self.assertEqual((kind, size), (ATOM, 32))
                    wanted = struct.unpack(f"<{len(data) // 4}I", data)
                    self.assertEqual(wanted[:2], (x.atom("image/png"), x.atom("text/html")))
                    self.assertIn(x.atom("UTF8_STRING"), wanted)
                    began = time.monotonic()
                    if silent:
                        self.says(p, "served", "closed")
                        self.assertTrue(0.8 < time.monotonic() - began < 8)
                        continue
                    self.assertEqual(self.ask(x, "text/html")[2], "<b>é</b>".encode())
                    self.assertEqual(self.ask(x, "image/png")[2], b"0123456789abcdef" * 18750)
                    x.notify(asked, asked[4])
                    self.says(p, "served", "closed")
                    self.assertLess(time.monotonic() - began, 8)

    def test_nothing_is_saved_that_another_program_owns(self):
        with self.client() as x:
            x.own(x.atom("CLIPBOARD_MANAGER"))
            # (the program hears of its loss only as it closes)
            with self.program("copy", "mine", "wait", "1000") as (p, wid):
                self.says(p, "copied true")
                x.own(x.atom("CLIPBOARD"))
                self.says(p, "closed")
            x.sync()
            self.assertEqual([e[0] & 127 for e in x.events if e[0] & 127 == SELECTION_REQUEST], [])

    def test_formats_of_the_programs_own(self):
        with self.client() as x, self.program("copies", "formats", "data", "text/html", "data", "text/rtf", "serve") as (p, _):
            html = "<b>é</b>".encode()
            self.says(p, "copied true", "image/png text/html text/plain", f"{len(html)} bytes {zlib.crc32(html)}", "none")
            self.assertEqual(self.ask(x, "text/html"), (x.atom("text/html"), 8, html))
            self.assertEqual(self.ask(x, "image/png"), (x.atom("image/png"), 8, b"0123456789abcdef" * 18750))
            self.assertEqual(self.ask(x, "UTF8_STRING")[2], "é".encode())
            self.assertIsNone(self.ask(x, "image/bmp"))
            targets = struct.unpack("<10I", self.ask(x, "TARGETS")[2])
            self.assertEqual([n for n in targets if n in (x.atom("image/png"), x.atom("text/html"), x.atom("text/plain"))],
                             [x.atom("image/png"), x.atom("text/html"), x.atom("text/plain")])

    def test_formats_of_another_program(self):
        with self.client() as x:
            x.own(x.atom("CLIPBOARD"))
            with self.program("formats", "data", "image/png", "data", "image/bmp") as (p, _):
                asked = x.asked()
                self.assertEqual(asked[3], x.atom("TARGETS"))
                names = ["TARGETS", "text/html", "UTF8_STRING", "image/png", "text/plain", "SAVE_TARGETS"]
                x.change(asked[1], asked[4], ATOM, 32, struct.pack("<6I", *map(x.atom, names)))
                x.notify(asked, asked[4])
                self.says(p, "text/html text/plain image/png")
                asked = x.asked()
                self.assertEqual(asked[3], x.atom("image/png"))
                png = bytes(range(256)) * 9
                x.change(asked[1], asked[4], asked[3], 8, png)
                x.notify(asked, asked[4])
                self.says(p, f"{len(png)} bytes {zlib.crc32(png)}")
                x.notify(x.asked(), 0)
                self.says(p, "none")


class Pointer(Clients):
    def theme(self, name: str, **shapes: int) -> str:
        """A folder of themes with one, each shape a picture of 6 by 4 in a
        colour of its own at size 24, and of 12 by 8 at 48."""
        icons = tempfile.mkdtemp(dir=self.dir.name)
        os.makedirs(os.path.join(icons, name, "cursors"))
        for shape, colour in shapes.items():
            def picture(size: int, k: int) -> bytes:
                return struct.pack("<9I", 36, 0xfffd0002, size, 1, 6 * k, 4 * k, 5 * k, 3 * k, 0) + struct.pack("<I", colour) * (24 * k * k)
            small = picture(24, 1)
            with open(os.path.join(icons, name, "cursors", shape), "wb") as fh:
                fh.write(b"Xcur" + struct.pack("<3I", 16, 0x10000, 2)
                         + struct.pack("<6I", 0xfffd0002, 24, 40, 0xfffd0002, 48, 40 + len(small)) + small + picture(48, 2))
        return icons

    def test_a_shape_of_the_desktops_theme(self):
        icons = self.theme("mine", pointer=0x80400020)
        with self.client() as x:
            for env, k in [({"XCURSOR_THEME": "mine"}, 1), ({"XCURSOR_THEME": "mine", "XCURSOR_SIZE": "48"}, 2)]:
                with self.subTest(env=env), self.program("hand", "serve", env={"XCURSOR_PATH": icons, **env}) as (p, wid):
                    self.says(p, "errors 0")
                    self.assertEqual(x.pointer(wid, 30, 20), (6 * k, 4 * k, 5 * k, 3 * k, (0x80400020,) * (24 * k * k)))
            # as the resources have it
            value = b"Xcursor.theme:\tmine\nXcursor.size:\t48\n"
            x.change(x.root, 23, STRING, 8, value)
            try:
                with self.program("hand", "serve", env={"XCURSOR_PATH": icons}) as (p, wid):
                    self.says(p, "errors 0")
                    self.assertEqual(x.pointer(wid, 30, 20)[:2], (12, 8))
            finally:
                x.request(struct.pack("<BxHII", 19, 0, x.root, 23))
                x.sync()
            # no theme: the font's hand, black and white
            with self.program("hand", "serve", env={"XCURSOR_PATH": icons}) as (p, wid):
                self.says(p, "errors 0")
                self.assertEqual(set(x.pointer(wid, 30, 20)[4]), {0, 0xff000000, 0xffffffff})

    def test_no_pointer_and_one_of_the_programs_own(self):
        with self.client() as x, self.program("hide", "serve", "brush", "serve", "brush", "hand", "serve",
                                              env={"XCURSOR_PATH": "/nonexistent"}) as (p, wid):
            self.says(p, "errors 0")
            self.assertEqual(set(x.pointer(wid, 30, 20)[4]), {0})
            x.focus(wid)
            self.says(p, "served", "errors 0")
            w, h, px, py, pixels = x.pointer(wid, 30, 20)
            self.assertEqual((w, h, px, py), (20, 10, 7, 9))
            self.assertEqual(pixels, (0x80800000,) * 100 + (0,) * 100)
            x.focus(wid)
            self.says(p, "served", "errors 0", "errors 0")
            self.assertIn(0xff000000, x.pointer(wid, 30, 20)[4])
        # as many as an evening's strokes: each one's ids are free for the next
        with self.client() as x, self.program("brush", "brushes", "50", "serve") as (p, wid):
            self.says(p, "errors 0", "errors 0")
            self.assertEqual(x.pointer(wid, 30, 20)[4], (0x80800000,) * 100 + (0,) * 100)


if __name__ == "__main__":
    unittest.main()
