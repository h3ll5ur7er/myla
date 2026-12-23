"""Burn test: `std.window` on Wayland (MYLA-1940 to MYLA-1947,
docs/Architecture/UI/Wayland.md), with `data/wayland_window.my`, whose keys try
what a window offers.

- `AgainstAFake`: a compositor of the test's own (`_wayland.Fake`), so that
  every message is seen and what a real compositor does only now and then
  happens on demand: other scales, no title bar, an input method, a clipboard
  that never answers, an error, a message in two pieces. Needs nothing
  installed.
- `UnderCompositors`: Sway, labwc, Weston and Mutter without a screen, those
  that are installed: the pixels on the screen (grim), keys and a pointer
  through wlroots' virtual devices, `wl-copy` and `wl-paste`. A compositor that
  isn't there is skipped, saying so.
- `Keymaps`: std.window_xkb against libxkbcommon, for the layouts people have."""
from __future__ import annotations

import os
import shutil
import struct
import subprocess
import tempfile
import threading
import time
import unittest

from ._native import (BUILD_TARGET, CAN_BUILD_NATIVE, SKIP_REASON, Program, native_build, run_argv, selfhost_run, write_program)
from ._wayland import GLOBALS, MAXIMIZED, Client, Compositor, Fake, compiled, have, xkbcommon

DATA = os.path.join(os.path.dirname(__file__), "data")
SOURCE = os.path.join(DATA, "wayland_window.my")
ON_LINUX = BUILD_TARGET not in ("wasm32-wasi", "x86_64-windows")
F = {n: 58 + n for n in range(1, 11)} | {11: 87, 12: 88}        # evdev's codes of F1 to F12

# Two layouts, a German one and a Russian one, as libxkbcommon writes them,
# with the keys the tests press.
KEYMAP = """xkb_keymap {
xkb_keycodes "test" {
    minimum = 8; maximum = 255;
    <AE01> = 10; <AD01> = 24; <AD03> = 26; <AD06> = 29; <AC01> = 38; <AC03> = 40; <AE12> = 21; <AB03> = 54; <LFSH> = 50; <LCTL> = 37;
    <CAPS> = 66; <LVL3> = 92; <RALT> = 108; <NMLK> = 77; <KP7> = 79; <LEFT> = 113; <I130> = 122;
""" + "".join(f"    <FK{n:02}> = {c + 8};\n" for n, c in F.items()) + """    indicator 1 = "Caps Lock"; alias <ALGR> = <RALT>;
};
xkb_types "test" {
    virtual_modifiers NumLock,LevelThree;
    type "ONE_LEVEL" { modifiers= none; level_name[1]= "Any"; };
    type "TWO_LEVEL" { modifiers= Shift; map[Shift]= 2; };
    type "ALPHABETIC" { modifiers= Shift+Lock; map[Shift]= 2; map[Lock]= 2; };
    type "KEYPAD" { modifiers= Shift+NumLock; map[NumLock]= 2; };
    type "FOUR_LEVEL" { modifiers= Shift+LevelThree; map[Shift]= 2; map[LevelThree]= 3; map[Shift+LevelThree]= 4; };
    type "FOUR_LEVEL_SEMIALPHABETIC" { modifiers= Shift+Lock+LevelThree; map[Shift]= 2; map[Lock]= 2; map[LevelThree]= 3;
        map[Shift+LevelThree]= 4; map[Lock+LevelThree]= 3; preserve[Lock+LevelThree]= Lock; };
};
xkb_compatibility "test" {
    virtual_modifiers NumLock,LevelThree;
    interpret.repeat= False;
    interpret ISO_Level3_Shift+AnyOf(all) { virtualModifier= LevelThree; useModMapMods=level1; action= SetMods(modifiers=LevelThree,clearLocks); };
    interpret Num_Lock+AnyOf(all) { virtualModifier= NumLock; action= LockMods(modifiers=NumLock); };
};
xkb_symbols "test" {
    name[Group1]="German";
    key <AE01> { [ 1, exclam, onesuperior ] };
    key <AD01> { [ q, Q, at, Greek_OMEGA ], [ Cyrillic_shorti, Cyrillic_SHORTI ] };
    key <AD03> { [ e, E, EuroSign ], [ Cyrillic_u, Cyrillic_U ] };
    key <AD06> { [ z, Z ], [ Cyrillic_en, Cyrillic_EN ] };
    key <AC01> { [ a, A ], [ Cyrillic_ef, Cyrillic_EF ] };
    key <AC03> { [ d, D ], [ Cyrillic_ve, Cyrillic_VE ] };
    key <AE12> { [ dead_acute, dead_grave ] };
    key <AB03> { [ c, C ], [ Cyrillic_es, Cyrillic_ES ] };
    key <LFSH> { [ Shift_L ] };
    key <LCTL> { [ Control_L ] };
    key <CAPS> { [ Caps_Lock ], actions[Group1]= [ LockMods(modifiers=Lock) ] };
    key <LVL3> { [ ISO_Level3_Shift ] };
    key <RALT> { type= "ONE_LEVEL", symbols[Group1]= [ ISO_Level3_Shift ] };
    key <NMLK> { [ Num_Lock ] };
    key <KP7> { type= "KEYPAD", symbols[Group1]= [ KP_Home, KP_7 ] };
    key <LEFT> { [ Left ] };
    key <I130> { [ XF86AudioLowerVolume ] };
""" + "".join(f"    key <FK{n:02}> {{ [ F{n} ] }};\n" for n in F) + """    modifier_map Shift { <LFSH> };
    modifier_map Lock { <CAPS> };
    modifier_map Control { <LCTL> };
    modifier_map Mod2 { <NMLK> };
    modifier_map Mod5 { <LVL3>, <RALT> };
};
};
"""
CTRL, SHIFT, LOCK, NUM, ALTGR = 4, 1, 2, 16, 128


class Output:
    """What a program prints, line by line, read by a thread."""

    def __init__(self, proc: subprocess.Popen) -> None:
        self.proc, self.lines, self.at = proc, [], 0
        self.thread = threading.Thread(target=self._read, daemon=True)
        self.thread.start()

    def _read(self) -> None:
        for line in self.proc.stdout:
            self.lines.append(line.rstrip("\n"))

    def take(self) -> list[str]:
        """The lines since the last take."""
        out = self.lines[self.at:]
        self.at += len(out)
        return out

    def said(self, *want: str) -> bool:
        """Whether these lines came, in order, after those already passed;
        they are passed then."""
        i = self.at
        for w in want:
            while i < len(self.lines) and self.lines[i] != w:
                i += 1
            if i == len(self.lines):
                return False
            i += 1
        self.at = i
        return True


class _Program(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.dir = tempfile.mkdtemp(prefix="myla_way_")
        cls.addClassCleanup(shutil.rmtree, cls.dir, True)
        cls.binary = os.path.join(cls.dir, "window")
        native_build(Program(SOURCE), cls.binary)

    def start(self, env: dict[str, str], *args: str) -> Output:
        argv, executable = run_argv(self.binary, "/bin/window", args)
        proc = subprocess.Popen(argv, executable=executable, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True, encoding="utf-8")
        self.addCleanup(proc.stderr.close)
        self.addCleanup(proc.stdout.close)
        self.addCleanup(proc.wait, 10)
        self.addCleanup(proc.kill)
        return Output(proc)


def expected(w: int, h: int, n: int) -> bytes:
    """The picture `n` of the program as XRGB words."""
    return b"".join(bytes(v for x in range(w) for v in ((n * 40) & 255, (y * 5) & 255, (x * 3) & 255, 255)) for y in range(h))


def with_square(picture: bytes, w: int, n: int) -> bytes:
    """`picture` after F1 drew its square."""
    out = bytearray(picture)
    for y in range(10, 19):
        for x in range(10 * n, 10 * n + 7):
            at = (y * w + x) * 4
            out[at:at + 4] = bytes(((n * 40) & 255, (y * 5) & 255, (x * 3) & 255, 255))
    return bytes(out)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(ON_LINUX, "Linux's Wayland")
class AgainstAFake(_Program):
    def open(self, *args: str, **how: object) -> tuple[Fake, Output]:
        directory = tempfile.mkdtemp(dir=self.dir)
        extra = how.pop("env", {})
        c = Fake(directory, KEYMAP, **how)
        self.addCleanup(c.end)
        env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "MYLA_WINDOW", "XCURSOR_THEME", "XCURSOR_SIZE")}
        out = self.start(env | {"XDG_RUNTIME_DIR": directory, "WAYLAND_DISPLAY": "wayland-test"} | extra, *args)
        c.accept()
        c.until(lambda: c.shown, "a picture")
        return c, out

    def says(self, c: Fake, out: Output, *want: str) -> None:
        try:
            c.until(lambda: out.said(*want), "")
        except AssertionError:
            self.fail(f"{want} not in {out.lines[out.at:]}; the last requests: {c.log[-8:]}")

    def without(self, *names: str, **more: int) -> dict[str, int]:
        return {k: v for k, v in GLOBALS.items() if k not in names} | more

    def quit(self, c: Fake, out: Output) -> None:
        c.send(c.find("xdg_toplevel"), "close")
        while c.open:                                 # the program closes the connection
            c.pump(1)
        self.assertEqual((out.proc.wait(20), out.proc.stderr.read()), (0, ""))
        out.thread.join(5)
        self.assertEqual(out.lines[-2:], ["close", "closed"])
        self.assertIsNotNone(c.asked("xdg_toplevel.destroy"))

    def test_a_window_its_pictures_and_their_parts(self) -> None:
        c, out = self.open()
        self.says(c, out, "ready wayland state framed can-minimize can-maximize", "resize 200 120 1", "shown 1 200x120 true")
        self.assertEqual(c.asked("xdg_toplevel.set_title"), ["Fenster"])
        self.assertEqual(c.asked("xdg_toplevel.set_app_id"), ["window"])
        self.assertEqual(c.asked("zxdg_toplevel_decoration_v1.set_mode"), [2])
        self.assertEqual(c.acked, [101], "the first configure answered")
        picture = expected(200, 120, 1)
        self.assertTrue(c.picture == picture, "every pixel of the first picture")
        # squares drawn into it: each buffer is brought up to date from the
        # one shown before, and only the square is said to have changed
        c.focus()
        for n in range(2, 8):
            c.key(F[1])
            self.says(c, out, f"changed {n} same true")
            picture = with_square(picture, 200, n)
            c.until(lambda: c.picture == picture, f"square {n}")
            self.assertTrue(bytes(c.damaged) == picture, f"square {n} told")
        self.assertLessEqual(len(c.buffers), 4)
        c.key(F[5])
        self.assertEqual(c.told("xdg_toplevel.set_title"), ["Titel"])
        self.quit(c, out)

    def test_resized_and_maximised(self) -> None:
        c, out = self.open()
        last = [c.resize(200 + 10 * i, 120 + i) for i in range(1, 6)][-1]
        c.until(lambda: c.size == (250, 125), "the last of the sizes")
        self.assertEqual(c.acked[-1], last)
        self.assertIn(c.picture, [expected(250, 125, n) for n in range(1, 8)])
        c.focus()
        c.key(F[6])
        self.assertEqual(c.told("xdg_toplevel.set_maximized"), [None])
        c.resize(640, 480, MAXIMIZED)
        self.says(c, out, "state maximized framed can-minimize can-maximize", "resize 640 480 1")
        c.until(lambda: c.size == (640, 480), "the large picture")
        c.key(F[6])
        c.told("xdg_toplevel.unset_maximized")
        serial = c.resize(0, 0)                       # the program's own size again
        self.says(c, out, "state framed can-minimize can-maximize", "resize 250 125 1")
        c.until(lambda: c.acked[-1] == serial, "its answer")
        c.key(F[7])
        c.told("xdg_toplevel.set_minimized")
        # a configure that changes nothing is answered without a picture
        serial = c.resize(250, 125, struct.pack("<I", 4))
        c.until(lambda: c.acked[-1] == serial, "its answer")
        # what the compositor can't do
        c.send(c.find("xdg_toplevel"), "wm_capabilities", struct.pack("<I", 2))
        c.resize(250, 125)
        self.says(c, out, "state framed can-maximize")
        c.send(c.find("xdg_wm_base"), "ping", 7)
        self.assertEqual(c.told("xdg_wm_base.pong"), [7])
        self.quit(c, out)

    def test_other_scales(self) -> None:
        # a whole one, the output's
        c, out = self.open(scale=2)
        self.says(c, out, "resize 400 240 2", "shown 1 400x240 true")
        self.assertEqual(c.told("wl_surface.set_buffer_scale"), [2])
        c.pointer("enter", c.next_serial(), c.surface(), 10.5, 20.0)
        self.says(c, out, "move 21 40")
        self.quit(c, out)
        # a fractional one, told once the window is on the screen
        c, out = self.open(offers=GLOBALS | {"wp_fractional_scale_manager_v1": 1, "wp_viewporter": 1})
        self.says(c, out, "resize 200 120 1", "shown 1 200x120 true")
        c.send(c.find("wp_fractional_scale_v1"), "preferred_scale", 150)
        self.says(c, out, "resize 250 150 1.25")
        c.until(lambda: c.size == (250, 150), "the finer picture")
        self.assertEqual(c.asked("wp_viewport.set_destination"), [200, 120])
        self.assertFalse(c.log_has("wl_surface.set_buffer_scale"))
        c.pointer("enter", c.next_serial(), c.surface(), 40.0, 20.0)
        self.says(c, out, "move 50 25")
        c.resize(101, 99)
        self.says(c, out, "resize 126 124 1.25")
        self.quit(c, out)
        # the compositor's own word for a surface
        c, out = self.open(offers=GLOBALS | {"wl_compositor": 6})
        c.send(c.surface(), "preferred_buffer_scale", 3)
        self.says(c, out, "resize 600 360 3")
        self.quit(c, out)

    def test_who_draws_the_title_bar(self) -> None:
        c, out = self.open(offers=self.without("zxdg_decoration_manager_v1"))
        self.says(c, out, "ready wayland state can-minimize can-maximize")
        self.quit(c, out)
        c, out = self.open("bare")
        self.assertEqual(c.asked("zxdg_toplevel_decoration_v1.set_mode"), [1])
        self.says(c, out, "ready wayland state can-minimize can-maximize")
        # one that insists on its own
        c.send(c.find("zxdg_toplevel_decoration_v1"), "configure", 2)
        c.resize(200, 120)
        self.says(c, out, "state framed can-minimize can-maximize")
        self.quit(c, out)

    def test_an_old_compositor(self) -> None:
        old = {"wl_compositor": 3, "wl_shm": 1, "xdg_wm_base": 1, "wl_seat": 4, "wl_output": 2}
        c, out = self.open(offers=old)
        self.says(c, out, "ready wayland state can-minimize can-maximize", "shown 1 200x120 true")
        self.assertEqual(c.told("wl_surface.damage")[:2], [0, 0])
        c.pointer("enter", c.next_serial(), c.surface(), 1.0, 2.0)
        c.pointer("axis", 0, 0, 20.0)                  # without a frame
        self.says(c, out, "move 1 2", "scroll 0 0.5")
        # a clipboard of the window's own
        c.focus()
        c.key(F[2])
        c.key(F[3])
        self.says(c, out, "clipboard 'grüße, 世界'", "selection 'picked'")
        self.quit(c, out)

    def test_the_keyboard(self) -> None:
        c, out = self.open()
        c.focus()
        self.says(c, out, "focus in")
        c.key(30)
        self.says(c, out, "key a down", "text a", "key a up")
        c.mods(SHIFT)
        c.key(30)
        self.says(c, out, "key shift+a down", "text A", "key shift+a up")
        c.mods(locked=LOCK)
        c.key(21)
        c.key(2)
        self.says(c, out, "text Z", "text 1")
        c.mods(ALTGR)
        c.key(16)
        c.key(18)
        self.says(c, out, "key q down", "text @", "text €")
        c.mods(CTRL)
        c.key(46)
        self.says(c, out, "key ctrl+c down", "key ctrl+c up")
        # a dead key, its letter; one that is given up
        c.mods()
        c.key(13)
        self.says(c, out, "compose 2 0 0 drop ´")
        c.key(18)
        self.says(c, out, "text é")
        # the number pad with number lock and without
        c.key(71)
        c.mods(locked=NUM)
        c.key(71)
        self.says(c, out, "key home down", "key home up", "key 7 down", "text 7")
        # the second layout: its letters, and shortcuts by the first's
        c.mods(group=1)
        c.key(30)
        self.says(c, out, "key a down", "text ф")
        c.mods(CTRL, group=1)
        c.key(46)
        self.says(c, out, "key ctrl+c down")
        self.assertNotIn("text", " ".join(out.take()))
        # a key without a symbol here
        c.mods()
        c.key(114)
        self.says(c, out, "key unknown:-122 down")
        c.send(c.find("wl_keyboard"), "leave", c.next_serial(), c.surface())
        self.says(c, out, "focus out")
        self.quit(c, out)

    def test_a_key_held_down(self) -> None:
        c, out = self.open()
        c.focus()
        out.take()
        began = time.monotonic()
        c.key(30, True)
        c.until(lambda: "\n".join(out.lines[out.at:]).count("text a") >= 6, "a repeated key")
        took = time.monotonic() - began
        self.assertGreater(took, 0.3 + 4 / 50 - 0.02, "after the delay, at the rate")
        c.key(30, False)
        self.says(c, out, "key a up")
        time.sleep(0.4)
        self.assertEqual(out.take(), [], "none after it is let go")
        c.key(42, True)                 # shift isn't one
        time.sleep(0.5)
        c.pump()
        self.assertEqual(out.take(), ["key shift down"])
        c.key(30, True)
        c.send(c.find("wl_keyboard"), "leave", c.next_serial(), c.surface())
        self.says(c, out, "focus out")
        time.sleep(0.4)
        self.assertEqual(out.take(), [], "none in another window")
        self.quit(c, out)

    def test_the_pointer_and_its_drags(self) -> None:
        c, out = self.open("bare")
        entered = c.next_serial()
        c.pointer("enter", entered, c.surface(), 60.25, 10.0)
        self.assertEqual(c.told("wp_cursor_shape_device_v1.set_shape"), [entered, 1])
        self.says(c, out, "move 60.25 10")
        pressed = c.next_serial()
        c.pointer("button", pressed, 0, 272, 1)
        self.assertEqual(c.told("xdg_toplevel.move"), [c.find("wl_seat"), pressed])
        c.pointer("leave", c.next_serial(), c.surface())
        self.says(c, out, "button left down 60.25 10", "move -1 -1")
        c.pointer("enter", c.next_serial(), c.surface(), 195.0, 115.0)
        c.pointer("button", pressed := c.next_serial(), 0, 272, 1)
        self.assertEqual(c.told("xdg_toplevel.resize"), [c.find("wl_seat"), pressed, 10])
        for n in (273, 274, 275, 276):
            c.pointer("button", c.next_serial(), 0, n, 1)
        self.says(c, out, "button right down 195 115", "button middle down 195 115", "button back down 195 115", "button forward down 195 115")
        # a wheel's notch, half a notch, a touchpad's way
        c.pointer("axis_source", 0)
        c.pointer("axis_discrete", 0, 1)
        c.pointer("axis", 0, 0, 15.0)
        c.pointer("frame")
        c.pointer("axis_value120", 1, -60)
        c.pointer("axis", 0, 1, -7.5)
        c.pointer("frame")
        c.pointer("axis_source", 1)
        c.pointer("axis", 0, 0, 10.0)
        c.pointer("axis", 0, 1, 4.0)
        c.pointer("frame")
        self.says(c, out, "scroll 0 1", "scroll -0.5 0", "scroll 0.1 0.25")
        c.focus()
        c.key(F[8])
        menu = c.told("xdg_toplevel.show_window_menu")
        self.assertEqual((menu[0], menu[2:]), (c.find("wl_seat"), [10, 20]))
        c.key(F[11])
        c.until(lambda: c.asked("wp_cursor_shape_device_v1.set_shape")[1:] == [9] if c.log_has("wp_cursor_shape_device_v1.set_shape") else None,
                "the I-beam")
        self.quit(c, out)

    def cursor(self, c: Fake) -> tuple:
        """The last buffer with an alpha that was shown: the pointer's."""
        return next(c.buffers[a[0]] for n, a in reversed(c.log) if n == "wl_surface.attach" and c.buffers[a[0]][4] == 0)

    def test_the_pointer_from_a_theme(self) -> None:
        def picture(size: int, w: int, x: int, y: int) -> bytes:
            return struct.pack("<9I", 36, 0xfffd0002, size, 1, w, w, x, y, 0) + bytes([size, 0, 0, 255]) * (w * w)

        icons = tempfile.mkdtemp(dir=self.dir)
        os.makedirs(os.path.join(icons, "base", "cursors"))
        os.makedirs(os.path.join(icons, "mine"))
        with open(os.path.join(icons, "mine", "index.theme"), "w", encoding="utf-8") as fh:
            fh.write("[Icon Theme]\nInherits=nothing,base\n")
        with open(os.path.join(icons, "base", "cursors", "left_ptr"), "wb") as fh:
            small, large = picture(24, 8, 3, 4), picture(48, 17, 6, 8)
            fh.write(b"Xcur" + struct.pack("<3I", 16, 0x10000, 2)
                     + struct.pack("<6I", 0xfffd0002, 24, 40, 0xfffd0002, 48, 40 + len(small)) + small + large)
        env = {"XCURSOR_PATH": icons, "XCURSOR_THEME": "mine"}
        c, out = self.open(offers=self.without("wp_cursor_shape_manager_v1"), env=env, scale=2)
        c.pointer("enter", serial := c.next_serial(), c.surface(), 60.0, 10.0)
        got = c.told("wl_pointer.set_cursor")
        self.assertEqual((got[0], got[2:]), (serial, [3, 4]))
        pool, w, h, _, _ = self.cursor(c)
        self.assertEqual((w, h), (18, 18), "a whole number of points")
        self.assertEqual(pool[:4] + pool[17 * 4:18 * 4], bytes([48, 0, 0, 255, 0, 0, 0, 0]))
        # no theme at all: an arrow
        c.focus()
        c.key(F[11])
        c.told("wl_pointer.set_cursor")
        self.assertEqual(self.cursor(c)[1:3], (12, 16))
        self.quit(c, out)

    def test_the_clipboard(self) -> None:
        for primary in (False, True):
            with self.subTest(primary=primary):
                c, out = self.open()
                kind = "zwp_primary_selection" if primary else "wl_data"
                version = "_v1" if primary else ""
                device, offer_kind = c.find(f"{kind}_device{version}"), f"{kind}_offer{version}"
                word = "selection" if primary else "clipboard"

                def offered(number: int, *types: str) -> int:
                    c.objects[number] = offer_kind
                    c.send(device, "data_offer", number)
                    for t in types:
                        c.send(number, "offer", t)
                    c.send(device, "selection", number)
                    return number

                offered(0xff000001, "image/png", "text/plain", "text/plain;charset=utf-8")
                c.focus()
                c.key(F[3])
                mime, fd = c.told(f"{offer_kind}.receive")
                self.assertEqual(mime, "text/plain;charset=utf-8")
                for piece in ("grü".encode(), "ße\n世".encode()[:-1], "世".encode()[-1:]):
                    os.write(fd, piece)
                    time.sleep(0.03)
                os.close(fd)
                self.says(c, out, *([f"{word} 'grüße", "世'"]))
                # the next owner, whose text is Latin-1; then none
                offered(0xff000002, "STRING")
                self.assertIsNotNone(c.told(f"{offer_kind}.destroy"))
                c.key(F[3])
                mime, fd = c.told(f"{offer_kind}.receive")
                os.write(fd, "é".encode("latin-1"))
                os.close(fd)
                self.says(c, out, f"{word} 'é'")
                offered(0xff000003, "image/png")
                c.key(F[3])
                self.says(c, out, f"{word} ''")
                # one that never answers
                offered(0xff000004, "text/plain")
                c.key(F[3])
                _, fd = c.told(f"{offer_kind}.receive")
                self.says(c, out, f"{word} error: protocol error: the selection's owner didn't answer in 2000 ms")
                os.close(fd)
                self.quit(c, out)

    def test_what_the_window_puts_on_the_clipboard(self) -> None:
        c, out = self.open()
        c.focus()
        c.key(F[2])
        source, serial = c.told("wl_data_device.set_selection")
        self.assertEqual(c.objects[source], "wl_data_source")
        c.told("zwp_primary_selection_device_v1.set_selection")
        types = [a[0] for n, a in c.log if n == "wl_data_source.offer"]
        self.assertEqual(types, ["text/plain;charset=utf-8", "UTF8_STRING", "text/plain", "TEXT", "STRING"])

        def pasted(kind: str) -> bytes:
            r, w = os.pipe()
            c.send(source, "send", kind, w)
            os.close(w)
            data = b""
            while piece := os.read(r, 65536):
                data += piece
                c.pump(0)
            os.close(r)
            return data

        self.assertEqual(pasted("text/plain;charset=utf-8").decode(), "grüße, 世界")
        self.assertEqual(pasted("STRING").decode("latin-1"), "grüße, ??")
        # its own text comes back without a question
        c.key(F[3])
        self.says(c, out, "clipboard 'grüße, 世界'", "selection 'picked'")
        # a megabyte, more than a pipe holds, while the window goes on
        c.key(F[4])
        source, _ = c.told("wl_data_device.set_selection")
        r, w = os.pipe()
        c.send(source, "send", "UTF8_STRING", w)
        os.close(w)
        c.key(30)
        self.says(c, out, "key a down")
        data = b""
        while piece := os.read(r, 65536):
            data += piece
        os.close(r)
        self.assertTrue(data == b"abcdefghij" * 100000, len(data))
        # another program's text: this window's is forgotten
        c.send(source, "cancelled")
        c.key(F[3])
        self.says(c, out, "clipboard ''")
        self.quit(c, out)

    def test_an_input_method(self) -> None:
        c, out = self.open(offers=GLOBALS | {"wp_fractional_scale_manager_v1": 1, "wp_viewporter": 1})
        c.send(c.find("wp_fractional_scale_v1"), "preferred_scale", 240)
        text = c.find("zwp_text_input_v3")
        c.focus()
        c.send(text, "enter", c.surface())
        c.pump()
        self.assertFalse(c.log_has("zwp_text_input_v3.enable"), "nothing is typed anywhere")
        c.key(F[9])
        self.assertEqual(c.told("zwp_text_input_v3.set_cursor_rectangle"), [10, 20, 1, 8])
        self.assertEqual(c.asked("zwp_text_input_v3.set_content_type"), [0x200, 0])
        self.assertIsNotNone(c.asked("zwp_text_input_v3.enable"))
        self.assertIsNotNone(c.asked("zwp_text_input_v3.commit"))
        c.send(text, "preedit_string", "tiê", 4, 4)
        c.send(text, "done", 1)
        self.says(c, out, "compose 4 0 0 keep tiê")
        c.send(text, "preedit_string", "にほん", 0, 6)
        c.send(text, "done", 1)
        self.says(c, out, "compose 6 0 6 keep にほん")
        c.send(text, "commit_string", "日本")
        c.send(text, "preedit_string", "x", 1, 1)
        c.send(text, "done", 1)
        self.says(c, out, "text 日本", "compose 1 0 0 keep x")
        # the program ends it: the input method hears of it, and what it
        # types all the same comes once
        c.key(F[10])
        c.told("zwp_text_input_v3.disable")
        self.assertIsNotNone(c.told("zwp_text_input_v3.enable"))
        out.take()
        c.send(text, "commit_string", "x")
        c.send(text, "done", 2)
        c.send(text, "commit_string", "y")
        c.send(text, "done", 2)
        self.says(c, out, "text y")
        self.assertNotIn("text x", out.lines[-6:])
        c.key(F[9])
        c.told("zwp_text_input_v3.disable")
        self.quit(c, out)

    def test_a_window_nobody_sees(self) -> None:
        c, out = self.open()
        c.until(lambda: not c.frame, "a frame")
        c.frames = False
        c.focus()
        c.key(F[1])
        self.says(c, out, "changed 2 same true")
        # a frame is asked for while the compositor owes one: it comes all the
        # same, later
        began = time.monotonic()
        c.resize(210, 120)
        self.says(c, out, "resize 210 120 1", "shown 3 210x120 true")
        self.assertGreater(time.monotonic() - began, 0.1)
        self.quit(c, out)

    def test_an_error_ends_the_window_and_says_so(self) -> None:
        c, out = self.open()
        c.send(1, "error", c.surface(), 3, "invalid something")
        self.assertEqual(out.proc.wait(20), 0)
        out.thread.join(5)
        self.assertEqual(out.lines[-1], "closed")
        self.assertIn("std.window: the Wayland compositor closed the window: invalid something (object ", out.proc.stderr.read())

    def test_messages_in_pieces(self) -> None:
        c, out = self.open()
        for cut in (3, 8, 11):
            c.send(c.find("wl_pointer"), "enter", c.next_serial(), c.surface(), float(cut), 5.0, cut=cut)
            self.says(c, out, f"move {cut} 5")
        self.quit(c, out)

    def test_the_compositor_goes(self) -> None:
        c, out = self.open()
        c.sock.close()
        self.assertEqual(out.proc.wait(20), 0)

    def test_which_display(self) -> None:
        empty = tempfile.mkdtemp(dir=self.dir)
        env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "MYLA_WINDOW", "WAYLAND_DISPLAY", "XDG_RUNTIME_DIR")}

        def first(**more: str) -> str:
            out = self.start(env | more)
            out.proc.wait(20)
            out.thread.join(5)
            return out.lines[0]

        self.assertEqual(first(), "no display: DISPLAY is not set")
        self.assertEqual(first(WAYLAND_DISPLAY="w", XDG_RUNTIME_DIR=empty), f"no display: {empty}/w: not found (NotFound)")
        self.assertEqual(first(WAYLAND_DISPLAY="w"), "no display: XDG_RUNTIME_DIR is not set")
        self.assertEqual(first(WAYLAND_DISPLAY="w", XDG_RUNTIME_DIR=empty, MYLA_WINDOW="x11"), "no display: DISPLAY is not set")
        # no compositor there: the X11 display is tried
        self.assertIn("display :987", first(WAYLAND_DISPLAY="w", XDG_RUNTIME_DIR=empty, DISPLAY=":987"))
        self.assertIn(f"{empty}/wayland-0", first(MYLA_WINDOW="wayland", XDG_RUNTIME_DIR=empty, DISPLAY=":987"))

    def test_interpreted_it_is_x11(self) -> None:
        # the interpreter has no memory to share
        with tempfile.TemporaryDirectory() as tmp:
            with open(SOURCE, encoding="utf-8") as fh:
                path = write_program(tmp, fh.read())
            was = dict(os.environ)
            try:
                os.environ.update(WAYLAND_DISPLAY="w", XDG_RUNTIME_DIR=tmp, DISPLAY=":987")
                os.environ.pop("MYLA_WINDOW", None)
                out, _, code = selfhost_run(path)
                self.assertEqual(code, 0)
                self.assertIn("display :987", out)
                os.environ["MYLA_WINDOW"] = "wayland"
                self.assertIn("unsupported: shared memory", selfhost_run(path)[0])
            finally:
                os.environ.clear()
                os.environ.update(was)


if __name__ == "__main__":
    unittest.main()
