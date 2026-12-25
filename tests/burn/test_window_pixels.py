"""Burn tests of a picture's way to the screen (MYLA-2031, MYLA-2032): the
bytes a window system is given, and how often the picture is copied.

- `Conversions`: X11's words in both byte orders and std.image's `to_bgra`,
  for sizes that end inside a machine word (1 by 1, odd widths) and for parts
  of a wider picture, against the same conversion written here; natively and
  in the interpreter.
- `OnTheWire`: what a program sends an X server for `Window.present`, read
  between the two: the `PutImage` requests, their headers and pixels, for a
  picture that goes out in several pieces too, and the window repainted
  where it was covered, from the window's own copy.
- `SharedMemory`: the same pictures by way of memory the X server reads too
  (MIT-SHM, MYLA-1041), read back with GetImage: odd sizes, parts, the window
  resized, several windows; and the ways it falls back to `PutImage` (a
  server without the extension, a proxy that loses the descriptor, a display
  over TCP), and a server that goes away.
- `Copies`: page faults of a program that paints and presents pictures over
  16 MiB, whose copies are fresh memory from the kernel each: a frame more
  must not cost a picture's worth of them. Counts, so a loaded machine
  doesn't matter.
"""
from __future__ import annotations

import array
import os
import shutil
import socket
import struct
import subprocess
import tempfile
import threading
import time
import unittest

from ._native import (BUILD_TARGET, CAN_BUILD_NATIVE, SKIP_REASON, Program, forging_std, native_build, run_argv,
                      selfhost_run, write_program)
from ._tools import STDLIB_ROOT, selfhost_tool
from .test_window import _X, xvfb_display

HAVE_X11 = shutil.which("Xvfb") and BUILD_TARGET not in ("wasm32-wasi", "x86_64-windows")

# A stride in pixels, the rectangle x, y, w, h.
CASES = [(1, 0, 0, 1, 1), (3, 0, 0, 3, 2), (5, 0, 0, 5, 3), (4, 0, 0, 4, 1), (16, 0, 0, 16, 2), (17, 0, 0, 17, 5),
         (5, 1, 1, 3, 2), (9, 2, 0, 1, 4), (9, 3, 1, 6, 3), (33, 1, 2, 31, 3), (8, 7, 5, 1, 1)]

CONVERSIONS = """from std.forge import window_x11 as x11
import std.image as image

fun main() {
    var s: uint32 = 7
    for (stride, x, y, w, h) in [CASES] {
        var d: [uint8] = []
        for i in 0..stride * (y + h) * 4 {
            s = s.wrapping_mul(1664525).wrapping_add(1013904223)
            d.push((s >> 24) as uint8)
        }
        print(x11.hex(d))
        let img = image.Image8 { width: stride, height: y + h, layout: image.Layout.Rgba, data: d }
        let r = image.rect(x, y, w, h)
        print(x11.hex(x11.rgba_to_bgrx(d, stride, x, y, w, h, true)))
        print(x11.hex(x11.rgba_to_bgrx(d, stride, x, y, w, h, false)))
        print(x11.hex(image.to_bgra(img, r, true)))
        print(x11.hex(image.to_bgra(img, r, false)))
        // the picture itself is as it was
        print(x11.hex(img.data))
    }
}
""".replace("CASES", ", ".join(map(str, CASES))).replace("image.Image8 {", "Image {").replace(
    "import std.image as image\n", "import std.image as image\nfrom std.image import Image\n")


def pixels(data: bytes, stride: int, x: int, y: int, w: int, h: int) -> list[bytes]:
    return [data[(row * stride + col) * 4:][:4] for row in range(y, y + h) for col in range(x, x + w)]


def bgrx(px: list[bytes], fill: int = 0) -> bytes:
    return b"".join(bytes((p[2], p[1], p[0], fill)) for p in px)


def premultiplied(px: list[bytes]) -> bytes:
    return b"".join(bytes(((p[2] * p[3] + 127) // 255, (p[1] * p[3] + 127) // 255, (p[0] * p[3] + 127) // 255, p[3]))
                    for p in px)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class Conversions(unittest.TestCase):
    def check(self, out: str) -> None:
        rows = [bytes.fromhex(r) for r in out.split()]
        self.assertEqual(len(rows), 6 * len(CASES))
        for i, case in enumerate(CASES):
            with self.subTest(case=case):
                data, lsb, msb, opaque, alpha, after = rows[6 * i:6 * i + 6]
                px = pixels(data, *case)
                self.assertEqual(lsb, bgrx(px))
                self.assertEqual(msb, b"".join(b"\0" + p[:3] for p in px))
                self.assertEqual(opaque, bgrx(px, 255))
                self.assertEqual(alpha, premultiplied(px))
                self.assertEqual(after, data)

    def test_words_of_every_size(self) -> None:
        with forging_std(), tempfile.TemporaryDirectory() as tmp:
            path, binary = write_program(tmp, CONVERSIONS), os.path.join(tmp, "conv")
            out, err, code = selfhost_run(path)
            self.assertEqual((err, code), ("", 0))
            with self.subTest(runner="interpreted"):
                self.check(out)
            native_build(Program(path), binary)
            argv, exe = run_argv(binary, "conv")
            proc = subprocess.run(argv, executable=exe, capture_output=True, text=True, timeout=120)
            self.assertEqual((proc.stderr, proc.returncode), ("", 0))
            with self.subTest(runner="native"):
                self.check(proc.stdout)


WIDTH, HEIGHT = 301, 260
# Presents a whole picture, then one of which three parts changed (the first
# reaches outside), says so, and goes on until the window is closed.
WIRE = """import std.window as window
import std.image as image

fun picture(k: int) -> image.Image8 {
    var img: image.Image8 = image.new(WIDTH, HEIGHT, image.Layout.Rgba, 0u8)
    for i in 0..img.data.len() {
        img.data[i] = ((i * k + i / 7) & 255) as uint8
    }
    return img
}

async fun main() {
    var w = window.open("wire", WIDTH, HEIGHT).expect("a window")
    w.present(picture(3), []).expect("shown")
    w.present(picture(5), [image.rect(-4, -2, 7, 5), image.rect(300, 259, 1, 1), image.rect(10, 20, 33, 2)]).expect("shown")
    print(f"window {w.id()}")
    while let Some(e) = await w.next_event() {}
}
""".replace("WIDTH", str(WIDTH)).replace("HEIGHT", str(HEIGHT))


def picture(k: int) -> bytes:
    return bytes((i * k + i // 7) & 255 for i in range(WIDTH * HEIGHT * 4))


class Tap:
    """A socket in an X display's place that passes everything on and keeps
    what the client sent, the last one's if several came. Descriptors sent beside it are lost, as in a proxy
    to another machine, but for one that `passes_fds`."""

    def __init__(self, number: int, server: int, passes_fds: bool = False) -> None:
        self.path, self.server = f"/tmp/.X11-unix/X{number}", f"/tmp/.X11-unix/X{server}"
        self.sent, self.passes_fds, self.fds = bytearray(), passes_fds, 0
        self.listener = socket.socket(socket.AF_UNIX)
        self.listener.bind(self.path)
        self.listener.listen(1)
        threading.Thread(target=self.serve, daemon=True).start()

    def serve(self) -> None:
        while True:
            try:
                client, _ = self.listener.accept()
            except OSError:
                return
            server = socket.socket(socket.AF_UNIX)
            server.connect(self.server)
            self.sent = bytearray()
            threading.Thread(target=self.copy, args=(server, client, None), daemon=True).start()
            self.copy(client, server, self.sent)

    def copy(self, src: socket.socket, dst: socket.socket, kept: bytearray | None) -> None:
        try:
            while True:
                data, beside, _, _ = src.recvmsg(65536, socket.CMSG_SPACE(4 * 8))
                if not data:
                    break
                fds = array.array("i")
                for level, kind, body in beside:
                    if (level, kind) == (socket.SOL_SOCKET, socket.SCM_RIGHTS):
                        fds.frombytes(body[:len(body) // 4 * 4])
                self.fds += len(fds)
                if kept is not None:
                    kept += data
                if fds and self.passes_fds:
                    n = dst.sendmsg([data], [(socket.SOL_SOCKET, socket.SCM_RIGHTS, fds)])
                    data = data[n:]
                for fd in fds:
                    os.close(fd)
                dst.sendall(data)
        except OSError:
            pass
        for s in (src, dst):
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
        dst.close()

    def close(self) -> None:
        self.listener.close()
        os.unlink(self.path)

    def pictures(self) -> list[tuple[tuple[int, int, int, int], int, bytes]]:
        """The `PutImage` requests so far: the rectangle, the depth and the
        pixels."""
        out = []
        for request, head in self.requests():
            if request[0] == 72:
                assert request[1] == 2, "ZPixmap"
                w, h, x, y, pad, depth, _ = struct.unpack_from("<HHhhBBH", request, head - 12)
                assert pad == 0
                out.append(((x, y, w, h), depth, request[head:]))
        return out

    def shared(self) -> list[tuple[int, int, int, int]]:
        """The rectangles of the `ShmPutImage` requests so far."""
        return [(x, y, w, h) for r, _ in self.requests() if r[0] >= 128 and r[1] == 3 and len(r) == 40
                for w, h, x, y in [struct.unpack_from("<HHhh", r, 20)]]

    def requests(self) -> list[tuple[bytes, int]]:
        """The requests so far that are whole, and for `PutImage` where its
        pixels begin. Each is stepped over by its length, so a wrong one
        shows."""
        b = bytes(self.sent)
        names, values = struct.unpack_from("<HH", b, 6)
        at = 12 + (names + 3) // 4 * 4 + (values + 3) // 4 * 4
        out = []
        while at + 8 <= len(b):
            units, head = struct.unpack_from("<H", b, at + 2)[0], 24
            if units == 0:
                units, head = struct.unpack_from("<I", b, at + 4)[0], 28
            end = at + units * 4
            if end > len(b):
                break
            out.append((b[at:end], head))
            at = end
        return out


def start_xvfb(test: unittest.TestCase, *options: str) -> tuple[int, subprocess.Popen]:
    """An Xvfb with the `options`, ended with the test: its display's number."""
    number = xvfb_display()
    server = subprocess.Popen(["Xvfb", f":{number}", "-screen", "0", "640x480x24", "-noreset", *options],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    test.addCleanup(server.wait, 10)
    test.addCleanup(server.terminate)
    for _ in range(200):
        if os.path.exists(f"/tmp/.X11-unix/X{number}"):
            return number, server
        time.sleep(0.05)
    test.skipTest("Xvfb didn't start")


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(HAVE_X11, "needs Linux's X11 and Xvfb")
class OnTheWire(unittest.TestCase):
    def test_put_image_requests(self) -> None:
        number, _ = start_xvfb(self, "-nolisten", "tcp")
        with tempfile.TemporaryDirectory() as tmp:
            path, binary = write_program(tmp, WIRE), os.path.join(tmp, "wire")
            native_build(Program(path), binary)
            argv, exe = run_argv(binary, "wire")
            interp = [selfhost_tool("main"), "interp", path, "--stdlib", STDLIB_ROOT]
            for i, (runner, cmd, executable) in enumerate((("native", argv, exe), ("interpreted", interp, None))):
                with self.subTest(runner=runner):
                    self.requests(number + 1000 * (i + 1), number, cmd, executable)

    def requests(self, tapped: int, number: int, argv: list[str], exe: str | None) -> None:
        """What the program `argv` sends the display `number`, through a tap
        that calls itself display `tapped`."""
        tap = Tap(tapped, number)
        self.addCleanup(tap.close)
        env = {k: v for k, v in os.environ.items() if k not in ("MYLA_WINDOW", "WAYLAND_DISPLAY")}
        env |= {"DISPLAY": f":{tapped}", "XAUTHORITY": "/nonexistent"}
        proc = subprocess.Popen(argv, executable=exe, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
        self.addCleanup(proc.stderr.close)
        self.addCleanup(proc.stdout.close)
        self.addCleanup(proc.wait)
        self.addCleanup(proc.kill)
        said = proc.stdout.readline().split()
        if not said:
            self.fail(proc.stderr.read())
        wid = int(said[1])
        first, second = picture(3), picture(5)
        shown = bytearray(first)

        def want(r: tuple[int, int, int, int], data: bytes) -> tuple[tuple[int, int, int, int], int, bytes]:
            return r, 24, bgrx(pixels(data, WIDTH, *r))

        parts = [(0, 0, 3, 3), (300, 259, 1, 1), (10, 20, 33, 2)]
        for x, y, w, h in parts:
            for row in range(y, y + h):
                at = (row * WIDTH + x) * 4
                shown[at:at + w * 4] = second[at:at + w * 4]
        x = _X(number)
        self.addCleanup(x.s.close)

        def after(n: int) -> list:
            for _ in range(400):
                got = tap.pictures()
                if len(got) >= n:
                    return got
                time.sleep(0.05)
            self.fail(f"{len(tap.pictures())} pictures, not {n}")

        whole = [want((0, 0, WIDTH, HEIGHT), first)]
        got = after(4)
        self.assertEqual([g[:2] for g in got[:4]], [((0, 0, WIDTH, HEIGHT), 24)] + [(p, 24) for p in parts])
        self.assertTrue(got[:4] == whole + [want(p, second) for p in parts], "the pixels")
        # an Expose is answered from the window's own copy: the server's (the
        # window mapped), which come when they come, and two of a part
        asked = [(0, 0, 7, 5), (280, 200, 21, 60)]
        for part in asked:
            x.send(wid, 0x8000, struct.pack("<BBHIHHHHH14x", 12, 0, 0, wid, *part, 0))
        x.sync()
        for _ in range(400):
            got = tap.pictures()[4:]
            if all(p in [g[0] for g in got] for p in asked):
                break
            time.sleep(0.05)
        self.assertTrue(set(asked) <= {g[0] for g in got}, [g[0] for g in got])
        for g in got:
            self.assertTrue(g == want(g[0], bytes(shown)), f"repainted {g[0]}")


# Windows of odd sizes, each shown whole and then parts of other pictures, many
# at once too, read back and compared; then one that another client resizes,
# until its connection ends. Says how much memory it shares each time.
SHOWN = """import std.draw as draw
import std.fs as fs
import std.image as image
import std.window as window

fun picture(w: int, h: int, k: int) -> image.Image8 {
    var img: image.Image8 = image.new(w, h, image.Layout.Rgba, 255u8)
    for i in 0..w * h {
        for c in 0..3 {
            img.data[i * 4 + c] = ((i * k + i / 7 + c * 90) & 255) as uint8
        }
    }
    return img
}

// The segments this program has mapped, in KiB.
fun shared() -> str {
    var out: [str] = []
    for line in fs.read_to_string("/proc/self/maps").expect("the maps").split("\\n") {
        if line.contains("memfd:myla") {
            let ends = line.split(" ")[0].split("-")
            out.push(f"{(hex(ends[1]) - hex(ends[0])) / 1024}")
        }
    }
    return "[" + out.join(" ") + "]"
}

fun hex(s: str) -> int64 {
    var v: int64 = 0
    for c in s {
        v = v * 16 + ((if c >= 'a' { c - 'a' + 10 } else { c - '0' }) as int64)
    }
    return v
}

async fun main() {
    for (w, h) in [(1, 1), (301, 260), (257, 129), (639, 33), (640, 480)] {
        var win = window.open("shown", w, h).expect("a window")
        var want = picture(w, h, 3)
        win.present(want, []).expect("shown")
        var same = win.screenshot().expect("a screenshot").data == want.data
        for k in 5..12 {
            let next = picture(w, h, k)
            let parts = [image.rect(-4, -2, 7, 5), image.rect(w - 1, h - 1, 5, 5), image.rect(k, 1, w - k - 2, h - k),
                         image.rect(0, h / 2, w, h)]
            win.present(next, parts).expect("shown")
            for p in parts {
                let cut = p.intersect(image.rect(0, 0, w, h))
                if !cut.is_empty() {
                    want.paste(next.crop(cut), cut.x, cut.y)
                }
            }
            if k % 3 == 0 {
                same = same && win.screenshot().expect("a screenshot").data == want.data
            }
        }
        same = same && win.screenshot().expect("a screenshot").data == want.data
        print(f"{w}x{h} {same} {shared()} errors {win.protocol_errors()}")
        win.close()
    }
    print(f"closed {shared()}")
    var win = window.open("resized", 200, 150).expect("a window")
    print(f"window {win.id()}")
    while let Some(e) = await win.next_event() {
        match e {
            Resize(w, h, _) => {
                let img = picture(w, h, 9)
                win.present(img, []).expect("shown")
                let same = win.screenshot().expect("a screenshot").data == img.data
                print(f"{w}x{h} {same} {shared()} errors {win.protocol_errors()}")
            }
            _ => {}
        }
    }
    print(f"gone {shared()}")
}
"""
# What it says of each size, but for the memory: a segment is the picture's
# bytes and a quarter, in whole pages, and stays while it is large enough and
# not four times too large.
SIZES = [("1x1", "[]"), ("301x260", "[384]"), ("257x129", "[164]"), ("639x33", "[104]"), ("640x480", "[1500]")]
RESIZED = [((301, 260), "[384]"), ((310, 270), "[384]"), ((501, 400), "[980]"), ((199, 120), "[120]")]


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(HAVE_X11, "needs Linux's X11 and Xvfb")
class SharedMemory(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.binary = os.path.join(cls.tmp.name, "shown")
        native_build(Program(write_program(cls.tmp.name, SHOWN)), cls.binary)

    def shows(self, display: str, number: int, shares: bool, end: subprocess.Popen) -> None:
        """The program on `display`, which is Xvfb `number` in the end: every
        picture right, in shared memory or in none. `end` is stopped at
        last, and the program ends well."""
        argv, exe = run_argv(self.binary, "shown")
        env = {k: v for k, v in os.environ.items() if k not in ("MYLA_WINDOW", "WAYLAND_DISPLAY")}
        env |= {"DISPLAY": display, "XAUTHORITY": "/nonexistent"}
        proc = subprocess.Popen(argv, executable=exe, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
        self.addCleanup(proc.stderr.close)
        self.addCleanup(proc.stdout.close)
        self.addCleanup(proc.wait)
        self.addCleanup(proc.kill)

        def says(want: str) -> None:
            self.assertEqual(proc.stdout.readline().rstrip("\n") or proc.stderr.read(), want)

        for size, memory in SIZES:
            says(f"{size} true {memory if shares else '[]'} errors 0")
        says("closed []")
        wid = int(proc.stdout.readline().split()[1])
        says(f"200x150 true {'[148]' if shares else '[]'} errors 0")
        x = _X(number)
        self.addCleanup(x.s.close)
        for (w, h), memory in RESIZED:
            x.request(struct.pack("<BBHIHHII", 12, 0, 0, wid, 12, 0, w, h))        # ConfigureWindow
            says(f"{w}x{h} true {memory if shares else '[]'} errors 0")
        end.terminate()
        says("gone []")
        self.assertEqual((proc.wait(30), proc.stderr.read()), (0, ""))

    def test_a_local_server(self) -> None:
        number, server = start_xvfb(self, "-nolisten", "tcp")
        self.shows(f":{number}", number, True, server)

    def test_through_a_tap(self) -> None:
        # what goes through the memory isn't on the wire, a small part is
        for passes in (True, False):
            with self.subTest(passes_fds=passes):
                number, server = start_xvfb(self, "-nolisten", "tcp")
                tapped = number + (1000 if passes else 2000)
                tap = Tap(tapped, number, passes)
                self.addCleanup(tap.close)
                self.shows(f":{tapped}", number, passes, server)
                # the last window's, shown whole each time
                whole = [(0, 0, w, h) for w, h in [(200, 150)] + [r[0] for r in RESIZED]]
                shared, sent = tap.shared(), [p[0] for p in tap.pictures()]
                self.assertEqual([w for w in whole if w in shared], whole if passes else [])
                self.assertEqual([w for w in whole if w in sent], [] if passes else whole)

    def test_a_server_without_the_extension(self) -> None:
        number, server = start_xvfb(self, "-nolisten", "tcp", "-extension", "MIT-SHM")
        self.shows(f":{number}", number, False, server)

    def test_a_display_over_tcp(self) -> None:
        number, server = start_xvfb(self, "-listen", "tcp", "-ac")
        self.shows(f"127.0.0.1:{number}", number, False, server)


# Paints a 2560 by 2048 picture and shows it in a headless window, as often
# as its argument says: cleared, filled, a small layer over it, presented.
FRAMES = """import std.draw as draw
import std.image as image
import std.num as num
import std.process as process
import std.window as window

fun main() {
    let args = process.args()
    let n = num.parse_int(args[1]).expect("a number") as int
    var c = draw.blank(2560, 2048, image.rgb(255u8, 255u8, 255u8))
    var w = window.headless(2560, 2048, 1.0)
    for i in 0..n {
        if args[2] != "present" {
            c.clear(image.rgb(255u8, 255u8, 255u8))
            c.fill_rect(8.0, 8.0, 64.0, 32.0, draw.Paint.Solid(image.rgb(i as uint8, 0u8, 0u8)))
        }
        if args[2] == "layer" {
            c.begin_layer(0.5, Some(image.rect(0, 0, 32, 32)))
            c.fill_rect(0.0, 0.0, 16.0, 16.0, draw.Paint.Solid(image.rgb(0u8, 0u8, 255u8)))
            c.end_layer()
        }
        if args[2] == "present" {
            c.set_pixel(i, 0, image.rgb(0u8, 0u8, 0u8))
            w.present(c.image, if i % 2 == 0 { [] } else { [image.rect(3, 3, 400, 300)] }).expect("shown")
        }
    }
    print(c.image.data.len())
}
"""


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(BUILD_TARGET == "x86_64-linux", "counts this machine's page faults")
class Copies(unittest.TestCase):
    def test_a_frame_copies_no_picture(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            binary = os.path.join(tmp, "frames")
            native_build(Program(write_program(tmp, FRAMES)), binary)
            for what in ("clear", "layer", "present"):
                with self.subTest(what=what):
                    few, many = self.faults(binary, 4, what), self.faults(binary, 24, what)
                    # one copy of the picture is 5120 pages
                    self.assertLess((many - few) / 20, 300, f"page faults a frame ({few} for 4, {many} for 24)")

    def faults(self, binary: str, n: int, what: str) -> int:
        pid = os.posix_spawn(binary, [binary, str(n), what], {**os.environ, "MYLA_THREADS": "1"},
                             file_actions=[(os.POSIX_SPAWN_OPEN, 1, os.devnull, os.O_WRONLY, 0)])
        _, status, usage = os.wait4(pid, 0)
        self.assertEqual(os.waitstatus_to_exitcode(status), 0)
        return usage.ru_minflt


if __name__ == "__main__":
    unittest.main()
