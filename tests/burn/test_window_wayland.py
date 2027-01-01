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
  through wlroots' virtual devices, fingers on Mutter's touch screen,
  `wl-copy` and `wl-paste`. A compositor that isn't there is skipped, saying
  so.
- `Keymaps`: std.window.xkb against libxkbcommon, for the layouts people have."""
from __future__ import annotations

import ctypes
import os
import re
import shutil
import struct
import subprocess
import tempfile
import threading
import time
import unittest
from collections.abc import Callable

from ._native import (BUILD_TARGET, CAN_BUILD_NATIVE, SKIP_REASON, Program, forging_std, native_build, run_argv, selfhost_run, write_program)
from .test_window import MISFITS, MISFITS_OUT
from ._wayland import GLOBALS, MAXIMIZED, Client, Compositor, Fake, Remote, compiled, have, xkbcommon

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
    <AB05> = 56; <SPCE> = 65; <BKSP> = 22;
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
    key <AB05> { [ b, B ] };
    key <SPCE> { [ space ] };
    key <BKSP> { [ BackSpace ] };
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
    SOURCE = SOURCE

    @classmethod
    def setUpClass(cls) -> None:
        cls.dir = tempfile.mkdtemp(prefix="myla_way_")
        cls.addClassCleanup(shutil.rmtree, cls.dir, True)
        cls.binary = os.path.join(cls.dir, "window")
        native_build(Program(cls.SOURCE), cls.binary)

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
        self.ends(c, out)

    def ends(self, c: Fake, out: Output) -> None:
        """The program closes its window and ends. (Its last line may come
        after the end of the connection, at which `says` gives up.)"""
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
        self.assertEqual(c.told("xdg_toplevel.set_title"), ["Tit" + "ä" * 510])
        self.quit(c, out)

    def test_a_picture_whose_list_is_of_another_length(self) -> None:
        binary, self.binary = self.binary, os.path.join(self.dir, "misfits")
        self.addCleanup(setattr, self, "binary", binary)
        native_build(Program(MISFITS), self.binary)
        c, out = self.open()
        while c.open:
            c.pump(1)
        self.assertEqual((out.proc.wait(20), out.proc.stderr.read()), (0, ""))
        out.thread.join(5)
        self.assertEqual("\n".join(out.lines) + "\n", MISFITS_OUT)
        whole = bytes(v for i in range(0, 4800, 4) for v in ((i + 2) % 251, (i + 1) % 251, i % 251, 255))
        self.assertTrue(c.picture == whole, "the compositor has the whole one")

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

    def test_a_touch_screen(self) -> None:
        c, out = self.open("bare", seat=7, scale=2)
        self.says(c, out, "shown 1 400x240 true")
        # the first finger is the left button, and gone when it is lifted
        c.finger(5, 60.25, 50.0)
        c.touch("motion", 0, 5, 70.0, 51.0)
        c.touch("up", c.next_serial(), 0, 5)
        c.until(lambda: len(out.lines) - out.at >= 5, "the events")
        self.assertEqual(out.take(), ["move 120.5 100", "button left down 120.5 100", "move 140 102", "button left up 140 102", "move -1 -1"])
        # one more beside it is nothing, nor is it the first once that is gone
        c.finger(0, 60.0, 50.0)
        c.finger(1, 10.0, 60.0)
        c.touch("motion", 0, 1, 12.0, 60.0)
        c.touch("up", c.next_serial(), 0, 0)
        c.touch("motion", 0, 1, 13.0, 60.0)
        c.finger(0, 80.0, 80.0)
        c.touch("up", c.next_serial(), 0, 1)
        c.touch("up", c.next_serial(), 0, 0)
        c.until(lambda: len(out.lines) - out.at >= 4, "the events")
        c.pump(0.2)
        self.assertEqual(out.take(), ["move 120 100", "button left down 120 100", "button left up 120 100", "move -1 -1"])
        c.finger(1, 5.0, 60.0)
        c.touch("up", c.next_serial(), 0, 1)
        self.says(c, out, "move 10 120", "button left down 10 120", "button left up 10 120", "move -1 -1")
        # the compositor takes the touch for a gesture of its own: let go
        # outside, so that nothing is clicked
        c.finger(0, 60.0, 50.0)
        c.touch("cancel")
        self.says(c, out, "button left down 120 100", "button left up -1 -1", "move -1 -1")
        # one it never says was lifted (it moved the window): its number again
        # is another finger
        pressed = c.finger(0, 60.0, 10.0)
        self.assertEqual(c.told("xdg_toplevel.move"), [c.find("wl_seat"), pressed])
        c.finger(0, 60.0, 50.0)
        self.says(c, out, "button left down 120 20", "button left up -1 -1", "move 120 100", "button left down 120 100")
        # the screen is unplugged
        c.send(c.find("wl_seat"), "capabilities", 3)
        self.says(c, out, "button left up -1 -1", "move -1 -1")
        self.assertIsNotNone(c.told("wl_touch.release"))
        c.focus()
        c.key(F[12])
        self.ends(c, out)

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

    def test_no_pointer_and_one_of_the_programs_own(self) -> None:
        for shapes in (True, False):
            with self.subTest(shapes=shapes):
                offers = GLOBALS if shapes else self.without("wp_cursor_shape_manager_v1")
                c, out = self.open("more", offers=offers, scale=2, env={"XCURSOR_PATH": "/nonexistent"})
                c.pointer("enter", serial := c.next_serial(), c.surface(), 60.0, 10.0)
                c.focus()
                c.told("wp_cursor_shape_device_v1.set_shape" if shapes else "wl_pointer.set_cursor")
                c.key(F[1])
                self.assertEqual(c.told("wl_pointer.set_cursor"), [serial, 0, 0, 0])
                made = []
                for f, red in ((F[2], 100), (F[3], 150)):
                    c.key(f)
                    got = c.told("wl_pointer.set_cursor")
                    self.assertEqual((got[0], got[2:]), (serial, [2, 1]), "its point, in points")
                    pool, w, h, _, _ = self.cursor(c)
                    self.assertEqual((w, h, pool[:48], pool[48:96]), (6, 4, bytes([0, 0, red, 255]) * 12, bytes(48)))
                    made.append(next(a[0] for n, a in reversed(c.log) if n == "wl_surface.attach"))
                # the first one's buffer went
                c.until(lambda: made[0] in c.gone, "the first picture's end")
                self.assertNotIn(made[1], c.gone)
                c.key(F[4])
                c.told("wp_cursor_shape_device_v1.set_shape" if shapes else "wl_pointer.set_cursor")
                self.quit(c, out)

    def test_an_answer_that_came_while_the_program_was_busy(self) -> None:
        c, out = self.open("more", env={"MYLA_THREADS": "1"})
        c.objects[0xff000001] = "wl_data_offer"
        device = c.find("wl_data_device")
        c.send(device, "data_offer", 0xff000001)
        c.send(0xff000001, "offer", "text/plain")
        c.send(device, "selection", 0xff000001)
        c.focus()
        c.key(F[7])
        _, fd = c.told("wl_data_offer.receive")
        time.sleep(2.9)
        os.write(fd, b"late")
        os.close(fd)
        self.says(c, out, "clipboard 'late'")
        self.quit(c, out)

    def test_the_clipboards_formats(self) -> None:
        c, out = self.open("more")
        c.focus()
        device = c.find("wl_data_device")
        c.objects[0xff000001] = "wl_data_offer"
        c.send(device, "data_offer", 0xff000001)
        for t in ("text/html", "STRING", "image/png", "text/plain", "SAVE_TARGETS"):
            c.send(0xff000001, "offer", t)
        c.send(device, "selection", 0xff000001)
        c.key(F[6])
        self.says(c, out, "formats text/html text/plain image/png")
        for kind, data, line in [("image/png", bytes([0, 200, 10]), "image/png 00c80a"), ("text/html", b"", "text/html ")]:
            mime, fd = c.told("wl_data_offer.receive")
            self.assertEqual(mime, kind)
            os.write(fd, data)
            os.close(fd)
            self.says(c, out, line)
        # the window's own
        c.key(F[5])
        source, _ = c.told("wl_data_device.set_selection")
        self.assertEqual([a[0] for n, a in c.log if n == "wl_data_source.offer"],
                         ["image/png", "text/plain;charset=utf-8", "UTF8_STRING", "text/plain", "TEXT", "STRING"])
        for kind, want in [("image/png", bytes([1, 0, 255])), ("TEXT", "ö".encode()), ("text/html", b"")]:
            r, w = os.pipe()
            c.send(source, "send", kind, w)
            os.close(w)
            c.pump(0.2)
            self.assertEqual(os.read(r, 100), want)
            os.close(r)
        c.key(F[6])
        self.says(c, out, "formats image/png text/plain", "image/png 0100ff", "text/html none")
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


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(ON_LINUX, "Linux's Wayland")
class LibUi(AgainstAFake):
    """lib/ui's own title bar around a program that asked for none, where the
    compositor draws none either (GNOME's)."""

    SOURCE = os.path.join(DATA, os.pardir, os.pardir, os.pardir, "examples", "ui_counter.my")

    def shown(self, **how: object) -> tuple[Fake, Output, int]:
        c, out = self.open("show", **how)
        c.until(lambda: not c.pump(0.3) and not c.frame, "the last picture")
        return c, out, c.size[0]

    def test_a_title_bar_that_works(self) -> None:
        c, out, w = self.shown(offers=self.without("zxdg_decoration_manager_v1"))
        c.pointer("enter", c.next_serial(), c.surface(), 100.0, 20.0)
        c.pointer("button", pressed := c.next_serial(), 0, 272, 1)
        c.pointer("motion", 0, 120.0, 24.0)
        self.assertEqual(c.told("xdg_toplevel.move"), [c.find("wl_seat"), pressed])
        c.pointer("leave", c.next_serial(), c.surface())
        c.pointer("enter", c.next_serial(), c.surface(), w - 70.0, 20.0)
        for down in (1, 0):
            c.pointer("button", c.next_serial(), 0, 272, down)
        c.told("xdg_toplevel.set_maximized")
        c.pointer("motion", 0, 1.0, 100.0)
        c.pointer("button", c.next_serial(), 0, 272, 1)
        self.assertEqual(c.told("xdg_toplevel.resize")[2], 4)
        c.pointer("leave", c.next_serial(), c.surface())
        c.pointer("enter", c.next_serial(), c.surface(), w - 25.0, 20.0)
        for down in (1, 0):
            c.pointer("button", c.next_serial(), 0, 272, down)
        self.assertEqual(out.proc.wait(20), 0)

    def test_a_window_with_it_is_as_much_taller(self) -> None:
        bodies = []
        for scale in (1, 2):
            with self.subTest(scale=scale):
                c, _, w = self.shown(scale=scale)
                self.assertEqual(c.size, (240 * scale, 180 * scale))
                body = c.picture
                c, _, w = self.shown(offers=self.without("zxdg_decoration_manager_v1"), scale=scale)
                self.assertEqual(c.size, (242 * scale, 222 * scale), "a line around it and a bar of 40")
                shown = {b[1:3] for b in c.buffers.values()}
                self.assertEqual(shown, {(242 * scale, 222 * scale)}, "from its first picture on")
                # the same picture, a pixel lower or higher where its middle
                # falls between two (a soft edge may round otherwise too)
                row = 240 * scale * 4
                inside = [c.picture[(y * w + scale) * 4:(y * w + scale) * 4 + row] for y in range(41 * scale, 221 * scale)]
                plain = [body[y * row:(y + 1) * row] for y in range(180 * scale)]

                def apart(by: int) -> int:
                    pairs = zip(inside[max(by, 0):len(inside) + min(by, 0)], plain[max(-by, 0):len(plain) - max(by, 0)], strict=True)
                    return max(abs(a - b) for one, other in pairs for a, b in zip(one, other, strict=True))

                self.assertLessEqual(min(apart(by) for by in (0, 1, -1)), 1, "the body is the one without the bar")

    def test_a_size_the_compositor_chose_holds_with_it(self) -> None:
        for states in (b"", MAXIMIZED):
            with self.subTest(maximized=bool(states)):
                c, _, _ = self.shown(offers=self.without("zxdg_decoration_manager_v1"), configure=(300, 200, states))
                self.assertEqual(c.size, (300, 200))
        # no longer maximised: the program's own size, with the bar
        c.resize(0, 0)
        c.until(lambda: c.size == (242, 222), "its own size")

    def test_touched(self) -> None:
        plus, on_it = (141.0, 88.0), (130, 80)

        def number(c: Fake, press: Callable[[], object], let_go: Callable[[], object]) -> bytes:
            """The rows of the count once the "+" was pressed and let go,
            each seen by the button's colour."""
            idle = c.pixel(*on_it)
            press()
            c.until(lambda: c.pixel(*on_it) != idle, "the button pressed")
            let_go()
            c.until(lambda: c.pixel(*on_it) == idle, "the button let go")
            return c.picture[:60 * 240 * 4]

        def moved_away() -> None:
            c.touch("motion", 0, 0, 5.0, 5.0)
            c.touch("up", c.next_serial(), 0, 0)

        c, _, _ = self.shown(seat=7)
        zero = c.picture[:60 * 240 * 4]
        down = lambda: c.finger(0, *plus)
        self.assertTrue(number(c, down, lambda: c.touch("cancel")) == zero, "a press that was taken away")
        self.assertTrue(number(c, down, moved_away) == zero, "one let go elsewhere")
        tapped = number(c, down, lambda: c.touch("up", c.next_serial(), 0, 0))
        self.assertFalse(tapped == zero, "a tap counts")
        # once, as the mouse's click does; the pointer gone afterwards, so
        # that the button doesn't stay lit
        c, _, _ = self.shown()

        def click(down: int) -> None:
            if down:
                c.pointer("enter", c.next_serial(), c.surface(), *plus)
            c.pointer("button", c.next_serial(), 0, 272, down)
            if not down:
                c.pointer("leave", c.next_serial(), c.surface())

        self.assertTrue(number(c, lambda: click(1), lambda: click(0)) == tapped, "the same number")

    def test_none_where_the_compositor_has_one(self) -> None:
        c, out, w = self.shown()
        # the closing cross's place is the window's own ground
        self.assertEqual({c.pixel(x, y) for x in range(w - 35, w - 10) for y in range(10, 30)}, {c.pixel(5, 5)})
        c.send(c.find("xdg_toplevel"), "close")
        self.assertEqual(out.proc.wait(20), 0)


for _name in [n for n in dir(AgainstAFake) if n.startswith("test_")]:
    setattr(LibUi, _name, None)         # (its helpers alone)


def ppm(data: bytes) -> tuple[int, int, bytes]:
    """The width, the height and the pixels of a P6 file."""
    _, w, h, _ = data.split(maxsplit=4)[:4]
    return int(w), int(h), data[-int(w) * int(h) * 3:]


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(BUILD_TARGET == "x86_64-linux", "this machine's compositors")
class UnderCompositors(_Program):
    def under(self, name: str, *args: str, config: str = "") -> tuple[Compositor, Output]:
        if not have(*name.split(" with ")):
            self.skipTest(f"{name} isn't installed")
        # (short: a socket's path has 107 bytes)
        directory = tempfile.mkdtemp(prefix="way_", dir="/tmp")
        self.addCleanup(shutil.rmtree, directory, True)
        c = Compositor(name, directory, config)
        self.addCleanup(c.stop)
        return c, self.start(c.env, *args)

    def says(self, out: Output, *want: str, seconds: float = 10) -> None:
        end = time.monotonic() + seconds
        while not out.said(*want):
            if time.monotonic() > end:
                self.fail(f"{want} not in {out.lines[out.at:]}; {out.proc.poll()}")
            time.sleep(0.02)

    def place(self, c: Compositor) -> tuple[int, int, int]:
        """Where the program's picture is on the screen, and its number: found
        by the first pixels of its first rows."""
        if not have("grim"):
            self.skipTest("grim isn't installed")
        w, h, data = ppm(subprocess.run(["grim", "-t", "ppm", "-"], env=c.env, capture_output=True, timeout=30).stdout)
        self.screen = (w, h)
        for n in range(1, 60):
            blue = n * 40 & 255
            row = bytes(v for x in range(20) for v in (x * 3, 0, blue))
            at = data.find(row)
            while at >= 0:
                if at % 3 == 0 and data[at + w * 3:at + w * 3 + 6] == bytes((0, 5, blue, 3, 5, blue)):
                    return at // 3 % w, at // 3 // w, n
                at = data.find(row, at + 1)
        self.fail("the window isn't on the screen")

    def test_shown_by_each(self) -> None:
        framed = {"sway": True, "labwc": True, "weston": False, "mutter": False}
        for name, has_bar in framed.items():
            with self.subTest(compositor=name):
                c, out = self.under(name)
                self.says(out, f"ready wayland state {'framed ' if has_bar else ''}can-minimize can-maximize")
                self.says(out, "resize 200 120 1", "shown 1 200x120 true")
                if name in ("sway", "labwc"):
                    time.sleep(0.5)
                    self.place(c)
                time.sleep(0.3)
                self.assertIsNone(out.proc.poll())
                c.stop()
                self.assertEqual(out.proc.wait(10), 0)
                self.assertEqual(out.proc.stderr.read(), "")

    def typist(self, c: Compositor, layout: str = "de") -> Client:
        lib = xkbcommon()
        if lib is None:
            self.skipTest("libxkbcommon isn't installed")
        me = Client(c.path)
        self.addCleanup(me.sock.close)
        me.devices(compiled(lib, layout)[1])
        return me

    def test_typed_and_pointed_at(self) -> None:
        for name in ("sway", "labwc"):
            with self.subTest(compositor=name):
                c, out = self.under(name, "bare", config="for_window [app_id=\"window\"] floating enable\n")
                self.says(out, "shown 1 200x120 true")
                me = self.typist(c)
                self.says(out, "focus in")
                me.key(30)
                me.key(40)                          # ä
                me.key(16, ALTGR)                   # @
                me.key(13)                          # a dead acute
                me.key(18)
                me.key(18, SHIFT)
                me.key(46, CTRL)
                self.says(out, "key a down", "text a", "text ä", "text @", "compose 2 0 0 drop ´", "text é", "text E", "key ctrl+c down")
                out.take()
                me.key(30, hold=1.2)
                self.says(out, "key a up")
                self.assertGreater(sum(line == "text a" for line in out.lines), 5, "it repeats")
                # a click, the wheel
                x, y, _ = self.place(c)
                me.screen = self.screen
                me.move(x + 50, y + 60)
                me.button(True)
                me.button(False)
                me.wheel(2)
                self.says(out, "move 50 60", "button left down 50 60", "button left up 50 60", "scroll 0 2")
                # moved by its bar, resized by its corner
                me.drag(x + 60, y + 10, 40, 30)
                self.assertEqual(self.place(c)[:2], (x + 40, y + 30))
                x, y = x + 40, y + 30
                me.drag(x + 195, y + 115, 30, 20)
                sizes = re.findall(r"resize (\d+) (\d+) 1", "\n".join(out.lines))
                now = " ".join(sizes[-1])
                self.assertTrue(all(abs(int(n) - want) <= 1 for n, want in zip(sizes[-1], (230, 140))), sizes)
                self.assertEqual(self.place(c)[:2], (x, y))
                if name == "labwc":
                    me.key(F[6])
                    self.says(out, "state maximized can-minimize can-maximize")
                    me.key(F[6])
                    self.says(out, "state can-minimize can-maximize", f"resize {now} 1")
                me.key(F[12])
                self.says(out, "close", "closed")
                self.assertEqual((out.proc.wait(10), out.proc.stderr.read()), (0, ""))
                c.stop()

    @unittest.skipUnless(have("wl-copy", "wl-paste"), "wl-clipboard isn't installed")
    def test_the_clipboard_with_other_programs(self) -> None:
        c, out = self.under("sway")
        self.says(out, "shown 1 200x120 true")
        me = self.typist(c)
        self.says(out, "focus in")
        me.key(F[2])
        self.says(out, "key f2 up")
        self.assertEqual(c.run("wl-paste", "-n"), "grüße, 世界")
        self.assertEqual(c.run("wl-paste", "-n", "-p"), "picked")
        me.key(F[4])
        self.says(out, "key f4 up")
        self.assertEqual(c.run("wl-paste", "-n"), "abcdefghij" * 100000)
        for args, text in ((["wl-copy"], "von außen"), (["wl-copy", "-p"], "gewählt")):
            proc = subprocess.Popen([*args, "-f", text], env=c.env, stdin=subprocess.DEVNULL)
            self.addCleanup(proc.wait, 10)
            self.addCleanup(proc.kill)
        time.sleep(1)
        me.key(F[3])
        self.says(out, "clipboard 'von außen'", "selection 'gewählt'")

    @unittest.skipUnless(have("swaymsg"), "sway isn't installed")
    def test_the_screens_scale_changes(self) -> None:
        c, out = self.under("sway", config="for_window [app_id=\"window\"] floating enable\n")
        self.says(out, "shown 1 200x120 true")
        for scale, size in (("1.5", "300x180"), ("2", "400x240"), ("1", "200x120")):
            c.run("swaymsg", "output", "HEADLESS-1", "scale", scale)
            self.says(out, f"resize {size.replace('x', ' ')} {scale}")
            time.sleep(0.3)
            self.assertIn(size, " ".join(line for line in out.lines[out.at:] if line.startswith("shown")))
            # pixel for pixel, nothing scaled again: the picture's red, three
            # more from pixel to pixel, somewhere on the screen
            _, _, data = ppm(subprocess.run(["grim", "-t", "ppm", "-"], env=c.env, capture_output=True, timeout=30).stdout)
            self.assertRegex(data[::3], re.escape(bytes(range(30, 201, 3))))
        c.run("swaymsg", "[app_id=window]", "kill")
        self.says(out, "close", "closed")

    def remote(self, c: Compositor, touch: bool = False) -> Remote:
        try:
            return Remote(c, touch)
        except ImportError as e:
            self.skipTest(f"PyGObject isn't there for this Python: {e}")

    def test_under_gnomes_compositor(self) -> None:
        c, out = self.under("mutter")
        self.says(out, "shown 1 200x120 true")
        me = self.remote(c)
        me.key(42)                          # (the keyboard is there from its first key on)
        self.says(out, "focus in")
        me.key(30)
        self.says(out, "key a down", "text a", "key a up")
        me.key(F[6])
        self.says(out, "state maximized can-minimize can-maximize", "resize 800 600 1")
        me.key(F[6])
        self.says(out, "state can-minimize can-maximize", "resize 200 120 1")
        me.key(F[7])
        self.says(out, "focus out")

    def test_touched_under_gnomes_compositor(self) -> None:
        c, out = self.under("mutter with pipewire", "bare")
        self.says(out, "shown 1 200x120 true")
        me = self.remote(c, touch=True)
        # the screen is there from its first finger on, which may be lost
        me.finger(0, (160, 100))
        me.lift(0)
        time.sleep(0.5)
        out.take()
        me.finger(0, (160, 100))
        me.lift(0)
        self.says(out, "move -1 -1")
        # (where in the window that is)
        x, y = next((int(v) for v in line.split()[3:]) for line in reversed(out.lines) if line.startswith("button left down"))
        # moved; a second finger beside it
        me.finger(0, (160, 100), (165, 102))
        me.finger(1, (180, 100))
        me.lift(1)
        me.lift(0)
        self.says(out, f"button left down {x} {y}", f"move {x + 5} {y + 2}", f"button left up {x + 5} {y + 2}", "move -1 -1")
        self.assertNotIn(f"move {x + 20} {y}", out.lines)
        # by its top the window is moved: the finger is Mutter's from then on
        me.finger(0, (160, 110 - y), *((160 + 20 * i, 110 - y + 20 * i) for i in range(1, 5)))
        me.lift(0)
        self.says(out, f"button left down {x} 10", "button left up -1 -1", "move -1 -1")
        me.finger(0, (240, 180))
        self.says(out, f"button left down {x} {y}")

    def test_lib_uis_title_bar_under_gnomes_compositor(self) -> None:
        self.binary = os.path.join(self.dir, "counter")
        native_build(Program(LibUi.SOURCE), self.binary)
        events = os.path.join(self.dir, "events")
        c, out = self.under("mutter", "show")
        out.proc.kill()
        c.env["MYLA_UI_RECORD"] = events
        out = self.start(c.env, "show")
        seen = 0

        def recorded(*want: str) -> None:
            """Waits for `want`, in this order, among the events after those of
            the last call: the window has each size and state twice here, and an
            earlier one says nothing of the step before."""
            nonlocal seen
            wanted, lines = list(want), []
            end = time.monotonic() + 10
            while wanted:
                if time.monotonic() > end:
                    self.fail(f"{wanted} not in {lines[seen:]}, after {lines[:seen]}; {out.proc.poll()}")
                if os.path.exists(events):
                    with open(events, encoding="utf-8") as fh:
                        # (whole lines: the last may be half written)
                        lines = fh.read().split("\n")[:-1]
                    while wanted and wanted[0] in lines[seen:]:
                        seen = lines.index(wanted.pop(0), seen) + 1
                time.sleep(0.02)

        # each step waits for what the one before did to the window: a key or
        # a click that overtakes it finds another state (Mutter toggles; the
        # pointer meets the window only where it has been drawn)
        me = self.remote(c)
        me.key(42)                          # (the keyboard is there from its first key on)
        recorded("focus in")
        me.move(-2000, -2000)
        me.move(300, 20)
        me.key(56, 68)                      # alt and F10: Mutter's own for maximise
        recorded("resize 800 600 1", "move 300 20")
        me.click(2)                         # on the bar: back again
        recorded("state can-minimize can-maximize", "resize 242 222 1")
        me.key(56, 68)
        recorded("resize 800 600 1", "move 300 20")
        me.move(475, 0)
        recorded("move 775 20")
        me.click()                          # the button that closes
        self.assertEqual(out.proc.wait(10), 0)

    def test_an_input_method_of_the_compositors(self) -> None:
        c, out = self.under("sway")
        self.says(out, "shown 1 200x120 true")
        me = self.typist(c)
        methods = me.bind("zwp_input_method_manager_v2")
        im = me.new("zwp_input_method_v2")
        me.send(methods, "get_input_method", me.seat, im)
        me.sync()
        self.says(out, "focus in")
        me.key(F[9])
        self.says(out, "key f9 up")
        me.sync()
        for _ in range(100):
            if ("zwp_input_method_v2", "activate", []) in me.seen:
                break
            me.pump(0.05)
        self.assertIn(("zwp_input_method_v2", "content_type", [0x200, 0]), me.seen)
        done = sum(m[:2] == ("zwp_input_method_v2", "done") for m in me.seen)
        me.send(im, "set_preedit_string", "tiê", 4, 4)
        me.send(im, "commit", done)
        me.sync()
        self.says(out, "compose 4 0 0 keep tiê")
        me.send(im, "commit_string", "tiến")
        me.send(im, "commit", done)
        me.sync()
        self.says(out, "text tiến")
        me.key(F[12])
        self.says(out, "closed")


KEYMAPS = """from std.forge import window_xkb as xkb, window_keys as keys
import std.process as process
import std.fs as fs
import std.num as num

// every key's symbol at each of the modifiers, as a character (minus the
// symbol for one without), and whether it repeats
fun main() {
    let args = process.args()
    for f in args[2:] {
        let Some(k) = xkb.parse_keymap(fs.read_to_string(f).unwrap_or("")) else {
            print(f"{f}: no keymap")
            continue
        }
        for code in 8..256 {
            var sb = StringBuilder()
            for m in args[1].split(",") {
                let s = k.symbol(code, num.parse_int(m).unwrap_or(0) as int)
                let v = match keys.symbol_char(s) {
                    Some(c) => (c as int32) as int64
                    None => -s
                }
                sb.append(f"{v} ")
            }
            print(f"{sb.build()}{k.repeats(code)}")
        }
    }
}
"""
NAMED = """from std.forge import window_keys as keys
import std.process as process
import std.fs as fs

fun main() {
    let names = keys.symbol_names()
    for n in fs.read_to_string(process.args()[1]).unwrap_or("").split(" ") {
        print(match keys.symbol_char(names.symbol(n)) { Some(c) => c as int32, None => 0 })
    }
}
"""
# (layout, variant, options)
LAYOUTS = [("us", "", ""), ("us", "intl", ""), ("us", "dvorak", "compose:ralt"), ("gb", "", ""), ("de", "", ""), ("de", "neo", ""), ("ch", "", ""),
           ("ch", "fr", ""), ("fr", "", ""), ("fr", "bepo", ""), ("be", "", ""), ("es", "", ""), ("it", "", ""), ("pt", "", ""), ("br", "", ""),
           ("nl", "", ""), ("dk", "", ""), ("no", "", ""), ("se", "", ""), ("fi", "", ""), ("is", "", ""), ("pl", "", ""), ("cz", "", ""),
           ("sk", "", ""), ("hu", "", ""), ("ro", "", ""), ("hr", "", ""), ("ee", "", ""), ("lv", "", ""), ("lt", "", ""), ("tr", "", ""),
           ("gr", "", ""), ("ru", "", ""), ("ua", "", ""), ("bg", "", ""), ("rs", "", ""), ("il", "", ""), ("ara", "", ""), ("ir", "", ""),
           ("in", "", ""), ("th", "", ""), ("vn", "", ""), ("am", "", ""), ("ge", "", ""), ("jp", "", ""), ("kr", "", ""),
           ("us,ru", ",", "grp:alt_shift_toggle"), ("de,us", ",", "caps:escape")]
STATES = [0, SHIFT, LOCK, SHIFT | LOCK, NUM, NUM | SHIFT, ALTGR, ALTGR | SHIFT, CTRL, 32, 32 | SHIFT, 1 << 13, 1 << 13 | SHIFT]


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(ON_LINUX, "Linux's keymaps")
class Keymaps(unittest.TestCase):
    def test_every_named_character(self) -> None:
        """What a keymap may call a character, not only the layouts' own: an
        on-screen keyboard's keymap has `ecircumflexacute` for Vietnamese."""
        lib = xkbcommon()
        if lib is None:
            self.skipTest("libxkbcommon isn't installed")
        lib.xkb_utf32_to_keysym.restype = ctypes.c_uint32
        names: dict[str, int] = {}
        for c in [*range(0x20, 0x7f), *range(0xa0, 0x3200)]:
            text = ctypes.create_string_buffer(64)
            lib.xkb_keysym_get_name(lib.xkb_utf32_to_keysym(c), text, 64)
            names[text.value.decode()] = c
        self.assertIn("ecircumflexacute", names)
        with tempfile.TemporaryDirectory() as tmp:
            path, binary, listed = write_program(tmp, NAMED), os.path.join(tmp, "named"), os.path.join(tmp, "names")
            with forging_std():
                native_build(Program(path), binary)
            with open(listed, "w", encoding="utf-8") as fh:
                fh.write(" ".join(names))
            argv, executable = run_argv(binary, "named", (listed,))
            got = subprocess.run(argv, executable=executable, capture_output=True, text=True, timeout=300).stdout.split()
        # (braille's keys and Hangul's letters are no keyboard's symbols here)
        wrong = {n: (hex(c), g) for (n, c), g in zip(names.items(), got, strict=True)
                 if int(g) != c and not n.startswith(("braille_", "Hangul_"))}
        self.assertEqual(wrong, {})

    def test_against_libxkbcommon(self) -> None:
        lib = xkbcommon()
        if lib is None or not compiled(lib, "us")[0]:
            self.skipTest("libxkbcommon or xkeyboard-config isn't installed")
        with tempfile.TemporaryDirectory() as tmp:
            path, binary = write_program(tmp, KEYMAPS), os.path.join(tmp, "keymaps")
            with forging_std():
                native_build(Program(path), binary)
            maps, files = [], []
            for i, (layout, variant, options) in enumerate(LAYOUTS):
                km, text = compiled(lib, layout, variant, options)
                if km:
                    maps.append(((layout, variant), km))
                    files.append(os.path.join(tmp, str(i)))
                    with open(files[-1], "w", encoding="utf-8") as fh:
                        fh.write(text)
            self.assertGreater(len(maps), 40)
            argv, executable = run_argv(binary, "keymaps", (",".join(map(str, STATES)), *files))
            proc = subprocess.run(argv, executable=executable, capture_output=True, text=True, timeout=300)
            self.assertEqual((proc.returncode, proc.stderr), (0, ""))
            lines = iter(proc.stdout.splitlines())
            wrong = []
            for layout, km in maps:
                keymap = ctypes.c_void_p(km)
                state = ctypes.c_void_p(lib.xkb_state_new(keymap))
                for code in range(8, 256):
                    *got, repeats = next(lines).split()
                    for mods, value in zip(STATES, map(int, got)):
                        lib.xkb_state_update_mask(state, mods & 255, 0, 0, 0, 0, mods >> 13)
                        sym = lib.xkb_state_key_get_one_sym(state, code)
                        want = lib.xkb_keysym_to_utf32(sym)
                        # a symbol with no character: the same one, or none
                        # where this module has no name for it
                        same = value in (want, -sym) if want else value in (0, -sym)
                        # capitals by caps lock where the layout has no word on
                        # it: libxkbcommon knows fewer than Unicode
                        if not same and not (mods & LOCK and chr(max(value, 0)).isalpha()):
                            wrong.append((layout, code, mods, value, want))
                    if lib.xkb_keymap_num_layouts_for_key(keymap, code) and (repeats == "true") != bool(lib.xkb_keymap_key_repeats(keymap, code)):
                        wrong.append((layout, code, "repeats", repeats))
            self.assertEqual(wrong[:10], [])


if __name__ == "__main__":
    unittest.main()
