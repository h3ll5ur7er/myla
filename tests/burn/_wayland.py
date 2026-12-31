"""Wayland for test_window_wayland.py, standard library only: the wire format,
a compositor of the tests' own (`Fake`), a client that types and points through
wlroots' virtual devices or is an input method (`Client`), and the real
compositors run headless (`Compositor`)."""
from __future__ import annotations

import array
import ctypes
import ctypes.util
import mmap
import os
import select
import shutil
import signal
import socket
import struct
import subprocess
import tempfile
import time
from typing import Callable

# Per interface its requests and its events, `name:arguments` in the
# protocol's order: u and i numbers, f a fixed one, s text, a an array, h a
# descriptor, o an object, n(interface) a new one.
SPEC = {
    "wl_display": ("sync:n(wl_callback) get_registry:n(wl_registry)", "error:ous delete_id:u"),
    "wl_registry": ("bind:usun(?)", "global:usu global_remove:u"),
    "wl_callback": ("", "done:u"),
    "wl_compositor": ("create_surface:n(wl_surface) create_region:n(wl_region)", ""),
    "wl_shm": ("create_pool:n(wl_shm_pool)hi", "format:u"),
    "wl_shm_pool": ("create_buffer:n(wl_buffer)iiiiu destroy: resize:i", ""),
    "wl_buffer": ("destroy:", "release:"),
    "wl_surface": ("destroy: attach:oii damage:iiii frame:n(wl_callback) set_opaque_region:o set_input_region:o commit: "
                   "set_buffer_transform:i set_buffer_scale:i damage_buffer:iiii offset:ii",
                   "enter:o leave:o preferred_buffer_scale:i preferred_buffer_transform:u"),
    "wl_seat": ("get_pointer:n(wl_pointer) get_keyboard:n(wl_keyboard) get_touch:n(wl_touch) release:", "capabilities:u name:s"),
    "wl_pointer": ("set_cursor:uoii release:", "enter:uoff leave:uo motion:uff button:uuuu axis:uuf frame: axis_source:u axis_stop:uu "
                   "axis_discrete:ui axis_value120:ui"),
    "wl_keyboard": ("release:", "keymap:uhu enter:uoa leave:uo key:uuuu modifiers:uuuuu repeat_info:ii"),
    "wl_touch": ("release:", "down:uuoiff up:uui motion:uiff frame: cancel: shape:iff orientation:if"),
    "wl_output": ("release:", "geometry:iiiiissi mode:uiii done: scale:i name:s description:s"),
    "wl_data_device_manager": ("create_data_source:n(wl_data_source) get_data_device:n(wl_data_device)o", ""),
    "wl_data_device": ("start_drag:ooou set_selection:ou release:", "data_offer:n(wl_data_offer) enter:uoffo leave: motion:uff drop: selection:o"),
    "wl_data_source": ("offer:s destroy: set_actions:u", "target:s send:sh cancelled: dnd_drop_performed: dnd_finished: action:u"),
    "wl_data_offer": ("accept:us receive:sh destroy: finish: set_actions:uu", "offer:s source_actions:u action:u"),
    "zwp_primary_selection_device_manager_v1": ("create_source:n(zwp_primary_selection_source_v1) "
                                                "get_device:n(zwp_primary_selection_device_v1)o destroy:", ""),
    "zwp_primary_selection_device_v1": ("set_selection:ou destroy:", "data_offer:n(zwp_primary_selection_offer_v1) selection:o"),
    "zwp_primary_selection_source_v1": ("offer:s destroy:", "send:sh cancelled:"),
    "zwp_primary_selection_offer_v1": ("receive:sh destroy:", "offer:s"),
    "xdg_wm_base": ("destroy: create_positioner:n(xdg_positioner) get_xdg_surface:n(xdg_surface)o pong:u", "ping:u"),
    "xdg_surface": ("destroy: get_toplevel:n(xdg_toplevel) get_popup:n(xdg_popup)oo set_window_geometry:iiii ack_configure:u", "configure:u"),
    "xdg_toplevel": ("destroy: set_parent:o set_title:s set_app_id:s show_window_menu:ouii move:ou resize:ouu set_max_size:ii set_min_size:ii "
                     "set_maximized: unset_maximized: set_fullscreen:o unset_fullscreen: set_minimized:",
                     "configure:iia close: configure_bounds:ii wm_capabilities:a"),
    "zxdg_decoration_manager_v1": ("destroy: get_toplevel_decoration:n(zxdg_toplevel_decoration_v1)o", ""),
    "zxdg_toplevel_decoration_v1": ("destroy: set_mode:u unset_mode:", "configure:u"),
    "wp_fractional_scale_manager_v1": ("destroy: get_fractional_scale:n(wp_fractional_scale_v1)o", ""),
    "wp_fractional_scale_v1": ("destroy:", "preferred_scale:u"),
    "wp_viewporter": ("destroy: get_viewport:n(wp_viewport)o", ""),
    "wp_viewport": ("destroy: set_source:ffff set_destination:ii", ""),
    "wp_cursor_shape_manager_v1": ("destroy: get_pointer:n(wp_cursor_shape_device_v1)o", ""),
    "wp_cursor_shape_device_v1": ("destroy: set_shape:uu", ""),
    "zwp_text_input_manager_v3": ("destroy: get_text_input:n(zwp_text_input_v3)o", ""),
    "zwp_text_input_v3": ("destroy: enable: disable: set_surrounding_text:sii set_text_change_cause:u set_content_type:uu "
                          "set_cursor_rectangle:iiii commit:",
                          "enter:o leave:o preedit_string:sii commit_string:s delete_surrounding_text:uu done:u"),
    # what a test's client needs of wlroots
    "zwlr_virtual_pointer_manager_v1": ("create_virtual_pointer:on(zwlr_virtual_pointer_v1)", ""),
    "zwlr_virtual_pointer_v1": ("motion:uff motion_absolute:uuuuu button:uuu axis:uuf frame: axis_source:u axis_stop:uu axis_discrete:uufi", ""),
    "zwp_virtual_keyboard_manager_v1": ("create_virtual_keyboard:on(zwp_virtual_keyboard_v1)", ""),
    "zwp_virtual_keyboard_v1": ("keymap:uhu key:uuu modifiers:uuuu destroy:", ""),
    "zwp_input_method_manager_v2": ("get_input_method:on(zwp_input_method_v2)", ""),
    "zwp_input_method_v2": ("commit_string:s set_preedit_string:sii delete_surrounding_text:uu commit:u",
                            "activate: deactivate: surrounding_text:suu text_change_cause:u content_type:uu done: unavailable:"),
}


def signature(interface: str, event: bool) -> list[tuple[str, str]]:
    return [tuple(m.split(":", 1)) for m in SPEC.get(interface, ("", ""))[event].split()]


REQUESTS = {i: signature(i, False) for i in SPEC}
EVENTS = {i: signature(i, True) for i in SPEC}


def encode(obj: int, op: int, sig: str, args: tuple) -> tuple[bytes, list[int]]:
    out, fds, given = b"", [], list(args)
    i = 0
    while i < len(sig):
        c, v = sig[i], given.pop(0)
        if c == "n":
            i = sig.index(")", i)
            out += struct.pack("<I", v)
        elif c == "f":
            out += struct.pack("<i", round(v * 256))
        elif c in "sa":
            b = v.encode() + b"\0" if c == "s" else v
            out += struct.pack("<I", len(b)) + b + b"\0" * (-len(b) % 4)
        elif c == "h":
            fds.append(v)
        else:
            out += struct.pack("<i" if v < 0 else "<I", v)
        i += 1
    return struct.pack("<II", obj, (len(out) + 8) << 16 | op) + out, fds


class Peer:
    """One end of a connection: messages in and out, objects by number."""

    def __init__(self, sock: socket.socket, incoming: dict, outgoing: dict) -> None:
        self.sock, self.incoming, self.outgoing = sock, incoming, outgoing
        self.objects: dict[int, str] = {1: "wl_display"}
        self.buf, self.fds, self.open = b"", [], True

    def send(self, obj: int, name: str, *args: object, cut: int = 0) -> None:
        """The message `name` of `obj`; in two pieces, `cut` bytes first."""
        table = self.outgoing[self.objects[obj]]
        op = [n for n, _ in table].index(name)
        data, fds = encode(obj, op, table[op][1], args)
        if cut:
            self.sock.sendall(data[:cut])
            time.sleep(0.05)
            data = data[cut:]
        anc = [(socket.SOL_SOCKET, socket.SCM_RIGHTS, array.array("i", fds))] if fds else []
        try:
            self.sock.sendmsg([data], anc)
        except (BrokenPipeError, ConnectionResetError):
            pass                        # (what it sent before is still to be read)

    def read(self, wait: float) -> list[tuple[int, str, str, list]]:
        """The messages that come within `wait` seconds: number, interface,
        name, arguments."""
        if not self.open or not select.select([self.sock], [], [], wait)[0]:
            return []
        try:
            data, anc, _, _ = self.sock.recvmsg(1 << 20, 4096)
        except ConnectionResetError:
            data, anc = b"", []
        for _, _, d in anc:
            fds = array.array("i")
            fds.frombytes(d[:len(d) - len(d) % 4])
            self.fds += fds
        if not data:
            self.open = False
        self.buf += data
        out = []
        while len(self.buf) >= 8:
            obj, word = struct.unpack_from("<II", self.buf)
            n = word >> 16
            if len(self.buf) < n:
                break
            body, self.buf = self.buf[8:n], self.buf[n:]
            iface = self.objects.get(obj)
            if iface is None or not self.incoming.get(iface):
                continue
            name, sig = self.incoming[iface][word & 65535]
            args, at, i = [], 0, 0
            while i < len(sig):
                c = sig[i]
                if c == "h":
                    args.append(self.fds.pop(0))
                elif c in "sa":
                    k, = struct.unpack_from("<I", body, at)
                    raw = body[at + 4:at + 4 + k]
                    args.append(raw[:-1].decode() if c == "s" else raw)
                    at += 4 + (k + 3) // 4 * 4
                else:
                    v, = struct.unpack_from("<i" if c in "if" else "<I", body, at)
                    args.append(v / 256 if c == "f" else v)
                    at += 4
                    if c == "n":
                        end = sig.index(")", i)
                        new = sig[i + 2:end]
                        self.objects[v] = args[1] if new == "?" else new
                        i = end
                i += 1
            out.append((obj, iface, name, args))
        return out

    def find(self, iface: str) -> int:
        """The newest object of an interface."""
        return max(o for o, i in self.objects.items() if i == iface)


# --- a compositor of the tests' own --------------------------------------------------

GLOBALS = {"wl_compositor": 5, "wl_shm": 1, "xdg_wm_base": 5, "wl_seat": 8, "wl_output": 4, "wl_data_device_manager": 3,
           "zwp_primary_selection_device_manager_v1": 1, "zxdg_decoration_manager_v1": 1, "zwp_text_input_manager_v3": 1,
           "wp_cursor_shape_manager_v1": 1}

MAXIMIZED = struct.pack("<2I", 1, 4)


class Fake(Peer):
    """A compositor for one client. It answers what each must (the registry,
    a sync, the first configure, a released buffer, a frame) and keeps the
    rest in `log`; the test says what else happens with `send`."""

    def __init__(self, directory: str, keymap: str = "", offers: dict[str, int] | None = None, scale: int = 1,
                 configure: tuple[int, int, bytes] = (0, 0, b""), seat: int = 3) -> None:
        self.path = os.path.join(directory, "wayland-test")
        self.listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.listener.bind(self.path)
        self.listener.listen(1)
        self.listener.settimeout(30)
        self.offers = GLOBALS if offers is None else offers
        self.keymap, self.scale = keymap, scale
        self.seat = seat                # its devices: 1 a pointer, 2 a keyboard, 4 a touch screen
        self.log: list[tuple[str, list]] = []
        self.pools: dict[int, mmap.mmap] = {}
        self.buffers: dict[int, tuple[mmap.mmap, int, int, int, int]] = {}
        self.gone: list[int] = []       # the buffers destroyed
        self.pending: dict = {"damage": []}
        self.shown = 0                  # the buffer on the screen
        self.size = (0, 0)
        self.picture = b""              # what it holds
        self.damaged = bytearray()      # the same, but only what was said to have changed copied
        self.frames = True              # whether frame callbacks are answered at once
        self.frame = 0
        self.serial = 100
        self.configure = configure      # the first, while the window opens
        self.acked: list[int] = []
        self.shape = (0, 0)

    def accept(self) -> None:
        super().__init__(self.listener.accept()[0], REQUESTS, EVENTS)

    def next_serial(self) -> int:
        self.serial += 1
        return self.serial

    def pump(self, wait: float = 0.05) -> None:
        for obj, iface, name, args in self.read(wait):
            self.log.append((f"{iface}.{name}", args))
            handler = getattr(self, f"on_{iface}_{name}", None)
            if handler:
                handler(obj, *args)
            if name in ("destroy", "release") and iface != "wl_surface" and obj < 0xff000000:
                self.send(1, "delete_id", obj)

    def until(self, done: Callable[[], object], what: str = "it", seconds: float = 20) -> object:
        end = time.monotonic() + seconds
        while not (got := done()):
            if time.monotonic() > end or not self.open:
                raise AssertionError(f"{what} didn't happen; the last requests: {self.log[-12:]}")
            self.pump()
        return got

    def asked(self, name: str) -> list | None:
        """The arguments of the last request `name`, forgotten with it."""
        for i in range(len(self.log) - 1, -1, -1):
            if self.log[i][0] == name:
                return self.log.pop(i)[1] or [None]
        return None

    def told(self, name: str) -> list:
        return self.until(lambda: self.asked(name), name)

    # what a compositor answers by itself

    def on_wl_display_sync(self, _: int, cb: int) -> None:
        self.send(cb, "done", 0)
        self.send(1, "delete_id", cb)

    def on_wl_display_get_registry(self, _: int, reg: int) -> None:
        for i, (name, version) in enumerate(self.offers.items()):
            self.send(reg, "global", i + 1, name, version)

    def on_wl_registry_bind(self, _: int, number: int, name: str, version: int, obj: int) -> None:
        if version > self.offers[name]:
            raise AssertionError(f"{name} bound at {version}")
        if name == "wl_seat":
            self.send(obj, "capabilities", self.seat)
        elif name == "wl_output":
            self.send(obj, "geometry", 0, 0, 0, 0, 0, "test", "screen", 0)
            self.send(obj, "scale", self.scale)
            self.send(obj, "done")

    def on_wl_seat_get_keyboard(self, _: int, kb: int) -> None:
        with tempfile.TemporaryFile() as fh:
            fh.write(self.keymap.encode() + b"\0")
            fh.flush()
            self.send(kb, "keymap", 1 if self.keymap else 0, fh.fileno(), len(self.keymap.encode()) + 1)
        self.send(kb, "repeat_info", 50, 300)

    def on_wl_shm_create_pool(self, _: int, pool: int, fd: int, size: int) -> None:
        self.pools[pool] = mmap.mmap(fd, size, prot=mmap.PROT_READ)
        os.close(fd)

    def on_wl_shm_pool_create_buffer(self, pool: int, buf: int, offset: int, w: int, h: int, stride: int, fmt: int) -> None:
        self.buffers[buf] = (self.pools[pool], w, h, stride, fmt)

    def on_wl_buffer_destroy(self, buf: int) -> None:
        self.gone.append(buf)

    def on_wl_surface_attach(self, surface: int, buf: int, x: int, y: int) -> None:
        self.pending["buffer"] = buf

    def on_wl_surface_damage_buffer(self, _: int, x: int, y: int, w: int, h: int) -> None:
        self.pending["damage"].append((x, y, w, h))

    def on_wl_surface_frame(self, _: int, cb: int) -> None:
        self.frame = cb

    def on_wl_surface_commit(self, surface: int) -> None:
        if "xdg_toplevel" not in self.objects.values():
            return                      # a cursor's
        buf = self.pending.pop("buffer", 0)
        damage, self.pending["damage"] = self.pending["damage"], []
        if not self.acked and not self.log_has("xdg_surface.ack_configure"):
            self.resize(*self.configure)
        if not buf or self.buffers[buf][4] == 0:
            return
        pool, w, h, stride, _ = self.buffers[buf]
        self.picture = bytes(pool[:stride * h])
        if self.size != (w, h):
            self.size, self.damaged = (w, h), bytearray(stride * h)
        for x, y, dw, dh in damage:
            for row in range(y, y + dh):
                at = row * stride + x * 4
                self.damaged[at:at + dw * 4] = self.picture[at:at + dw * 4]
        if self.shown and self.shown != buf:
            self.send(self.shown, "release")
        self.shown = buf
        if self.frames and self.frame:
            self.next_frame()

    def log_has(self, name: str) -> bool:
        return any(n == name for n, _ in self.log)

    def on_xdg_surface_ack_configure(self, _: int, serial: int) -> None:
        self.acked.append(serial)

    def on_zxdg_toplevel_decoration_v1_set_mode(self, obj: int, mode: int) -> None:
        self.send(obj, "configure", mode)

    # what a test does

    def next_frame(self) -> None:
        cb, self.frame = self.frame, 0
        self.send(cb, "done", 0)
        self.send(1, "delete_id", cb)

    def resize(self, w: int, h: int, states: bytes = b"") -> int:
        self.send(self.find("xdg_toplevel"), "configure", w, h, states)
        serial = self.next_serial()
        self.send(self.find("xdg_surface"), "configure", serial)
        return serial

    def pixel(self, x: int, y: int) -> tuple[int, int, int]:
        at = (y * self.size[0] + x) * 4
        b, g, r = self.picture[at:at + 3]
        return r, g, b

    def focus(self) -> None:
        self.send(self.find("wl_keyboard"), "enter", self.next_serial(), self.surface(), b"")
        self.mods()

    def surface(self) -> int:
        return min(o for o, i in self.objects.items() if i == "wl_surface")

    def mods(self, held: int = 0, locked: int = 0, group: int = 0) -> None:
        self.send(self.find("wl_keyboard"), "modifiers", self.next_serial(), held, 0, locked, group)

    def key(self, code: int, down: bool | None = None) -> None:
        """The key with evdev's number pressed, let go, or both."""
        for state in ([1, 0] if down is None else [int(down)]):
            self.send(self.find("wl_keyboard"), "key", self.next_serial(), 0, code, state)

    def pointer(self, name: str, *args: object) -> None:
        self.send(self.find("wl_pointer"), name, *args)

    def touch(self, name: str, *args: object) -> None:
        self.send(self.find("wl_touch"), name, *args)
        if name != "cancel":
            self.send(self.find("wl_touch"), "frame")

    def finger(self, id: int, x: float, y: float) -> int:
        """The finger `id` put down there; its serial."""
        self.touch("down", serial := self.next_serial(), 0, self.surface(), id, x, y)
        return serial

    def end(self) -> None:
        self.listener.close()
        if hasattr(self, "sock"):
            self.sock.close()


# --- a client of a real compositor ---------------------------------------------------

class Client(Peer):
    """Types and points through wlroots' virtual devices."""

    def __init__(self, path: str) -> None:
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.connect(path)
        super().__init__(sock, EVENTS, REQUESTS)
        self.names: dict[str, tuple[int, int]] = {}
        self.next, self.done, self.seen, self.screen = 2, set(), [], (800, 600)
        self.registry = self.new("wl_registry")
        self.send(1, "get_registry", self.registry)
        self.sync()

    def new(self, iface: str) -> int:
        self.next += 1
        self.objects[self.next - 1] = iface
        return self.next - 1

    def bind(self, iface: str, version: int = 1) -> int:
        obj = self.new(iface)
        self.send(self.registry, "bind", self.names[iface][0], iface, version, obj)
        return obj

    def pump(self, wait: float) -> None:
        for obj, iface, name, args in self.read(wait):
            if name == "global":
                self.names[args[1]] = (args[0], args[2])
            elif iface == "wl_callback":
                self.done.add(obj)
            elif iface == "wl_display" and name == "error":
                raise AssertionError(f"the compositor's error: {args}")
            self.seen.append((iface, name, args))

    def sync(self) -> None:
        cb = self.new("wl_callback")
        self.send(1, "sync", cb)
        for _ in range(200):
            if cb in self.done:
                return
            self.pump(0.05)
        raise AssertionError("no answer to a sync")

    def devices(self, keymap: str) -> None:
        # (numbers go to the compositor in the order they are taken)
        self.seat = self.bind("wl_seat")
        keyboards, pointers = self.bind("zwp_virtual_keyboard_manager_v1"), self.bind("zwlr_virtual_pointer_manager_v1")
        self.keyboard, self.mouse = self.new("zwp_virtual_keyboard_v1"), self.new("zwlr_virtual_pointer_v1")
        self.send(keyboards, "create_virtual_keyboard", self.seat, self.keyboard)
        with tempfile.TemporaryFile() as fh:
            fh.write(keymap.encode() + b"\0")
            fh.flush()
            self.send(self.keyboard, "keymap", 1, fh.fileno(), len(keymap.encode()) + 1)
        self.send(pointers, "create_virtual_pointer", self.seat, self.mouse)
        self.sync()

    def key(self, code: int, mods: int = 0, hold: float = 0) -> None:
        if mods:
            self.send(self.keyboard, "modifiers", mods, 0, 0, 0)
        self.send(self.keyboard, "key", 0, code, 1)
        if hold:
            self.sync()
            time.sleep(hold)
        self.send(self.keyboard, "key", 0, code, 0)
        if mods:
            self.send(self.keyboard, "modifiers", 0, 0, 0, 0)
        self.sync()

    def move(self, x: int, y: int) -> None:
        self.send(self.mouse, "motion_absolute", 0, x, y, *self.screen)
        self.send(self.mouse, "frame")
        self.sync()

    def button(self, down: bool, button: int = 272) -> None:
        self.send(self.mouse, "button", 0, button, int(down))
        self.send(self.mouse, "frame")
        self.sync()

    def drag(self, x: int, y: int, dx: int, dy: int) -> None:
        self.move(x, y)
        time.sleep(0.2)
        self.button(True)
        time.sleep(0.3)
        for i in range(1, 5):
            self.move(x + dx * i // 4, y + dy * i // 4)
            time.sleep(0.05)
        self.button(False)
        time.sleep(0.3)

    def wheel(self, steps: int) -> None:
        self.send(self.mouse, "axis_source", 0)
        self.send(self.mouse, "axis_discrete", 0, 0, 15.0 * steps, steps)
        self.send(self.mouse, "frame")
        self.sync()


class Compositor:
    """A real compositor without a screen, in a directory of its own."""

    COMMANDS = {
        "sway": ["sway", "-c", "{dir}/sway.conf"],
        "labwc": ["labwc", "-C", "{dir}"],
        "weston": ["weston", "--backend=headless", "--renderer=pixman", "--width=800", "--height=600", "--debug", "--socket=wayland-9"],
        "mutter": ["dbus-run-session", "--", "sh", "-c", "echo $DBUS_SESSION_BUS_ADDRESS > bus; "
                   "exec mutter --wayland --headless --no-x11 --virtual-monitor 800x600"],
        # (its touch screen's places are a screen cast's)
        "mutter with pipewire": ["dbus-run-session", "--", "sh", "-c", "echo $DBUS_SESSION_BUS_ADDRESS > bus; pipewire & sleep 0.5; "
                                 "exec mutter --wayland --headless --no-x11 --virtual-monitor 800x600"],
    }

    def __init__(self, name: str, directory: str, config: str = "") -> None:
        os.chmod(directory, 0o700)
        with open(os.path.join(directory, "sway.conf"), "w", encoding="utf-8") as fh:
            fh.write("output HEADLESS-1 resolution 800x600 position 0 0\nfocus_follows_mouse no\n" + config)
        self.env = {k: v for k, v in os.environ.items()
                    if k not in ("DISPLAY", "WAYLAND_DISPLAY", "MYLA_WINDOW", "TMPDIR", "DBUS_SESSION_BUS_ADDRESS")}
        self.env |= {"XDG_RUNTIME_DIR": directory, "HOME": directory, "XDG_CONFIG_HOME": directory, "LC_ALL": "C.UTF-8",
                     "WLR_BACKENDS": "headless", "WLR_LIBINPUT_NO_DEVICES": "1", "WLR_RENDERER": "pixman"}
        self.log = open(os.path.join(directory, "log"), "w+", encoding="utf-8")
        # (a session of its own: a compositor's helpers end with it)
        self.proc = subprocess.Popen([a.format(dir=directory) for a in self.COMMANDS[name]], env=self.env, cwd=directory,
                                     stdin=subprocess.DEVNULL, stdout=self.log, stderr=self.log, start_new_session=True)
        for _ in range(200):
            found = [f for f in os.listdir(directory) if f.startswith("wayland-") and not f.endswith(".lock") and "." not in f]
            if found and self.answers(os.path.join(directory, found[0])):
                break
            if self.proc.poll() is not None:
                break
            time.sleep(0.05)
        else:
            found = []
        if not found or self.proc.poll() is not None:
            self.log.seek(0)
            text = self.log.read()
            self.stop()
            raise AssertionError(f"{name} didn't start: {text[-1500:]}")
        self.path = os.path.join(directory, found[0])
        self.env["WAYLAND_DISPLAY"] = found[0]
        for f in os.listdir(directory):
            if f.startswith("sway-ipc"):
                self.env["SWAYSOCK"] = os.path.join(directory, f)

    @staticmethod
    def answers(path: str) -> bool:
        try:
            c = Client(path)
        except (OSError, AssertionError):
            return False
        ok = "xdg_wm_base" in c.names and "wl_output" in c.names
        c.sock.close()
        return ok

    def run(self, *argv: str) -> str:
        return subprocess.run(argv, env=self.env, cwd=self.env["HOME"], capture_output=True, text=True, timeout=30).stdout

    def stop(self) -> None:
        if self.proc.poll() is None:
            os.killpg(self.proc.pid, signal.SIGTERM)
            try:
                self.proc.wait(10)
            except subprocess.TimeoutExpired:
                os.killpg(self.proc.pid, signal.SIGKILL)
                self.proc.wait(10)
        self.log.close()


class Remote:
    """Types and points in Mutter, which has no virtual devices of wlroots', by
    its remote desktop's interface on the session bus. Needs PyGObject."""

    NAME = "org.gnome.Mutter.RemoteDesktop"
    CAST = "org.gnome.Mutter.ScreenCast"

    def __init__(self, c: Compositor, touch: bool = False) -> None:
        from gi.repository import Gio, GLib
        self.variant = GLib.Variant
        with open(os.path.join(c.env["HOME"], "bus"), encoding="utf-8") as fh:
            flags = Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION
            self.bus = Gio.DBusConnection.new_for_address_sync(fh.read().strip(), flags, None, None)
        self.path = self._call("/org/gnome/Mutter/RemoteDesktop", self.NAME, "CreateSession").unpack()[0]
        if touch:
            v = self.variant
            number = self._call(self.path, "org.freedesktop.DBus.Properties", "Get", v("(ss)", (f"{self.NAME}.Session", "SessionId"))).unpack()[0]
            made = self._call("/org/gnome/Mutter/ScreenCast", self.CAST, "CreateSession",
                              v("(a{sv})", ({"remote-desktop-session-id": v("s", number)},)), self.CAST).unpack()[0]
            self.stream = self._call(made, f"{self.CAST}.Session", "RecordMonitor", v("(sa{sv})", ("", {})), self.CAST).unpack()[0]
        self.do("Start")

    def _call(self, path: str, iface: str, method: str, args: object = None, name: str = NAME) -> object:
        return self.bus.call_sync(name, path, iface, method, args, None, 0, 5000, None)

    def do(self, method: str, sig: str = "", *args: object) -> None:
        self._call(self.path, f"{self.NAME}.Session", method, self.variant(sig, args) if sig else None)

    def key(self, *codes: int) -> None:
        for c in codes:
            self.do("NotifyKeyboardKeycode", "(ub)", c, True)
        for c in reversed(codes):
            self.do("NotifyKeyboardKeycode", "(ub)", c, False)
        time.sleep(0.1)

    def move(self, dx: int, dy: int) -> None:
        self.do("NotifyPointerMotionRelative", "(dd)", float(dx), float(dy))
        time.sleep(0.1)

    def finger(self, id: int, *places: tuple[int, int]) -> None:
        """The finger put down at the first place and moved to the others."""
        for i, (x, y) in enumerate(places):
            self.do("NotifyTouchMotion" if i else "NotifyTouchDown", "(sudd)", self.stream, id, float(x), float(y))
            time.sleep(0.1)

    def lift(self, id: int) -> None:
        self.do("NotifyTouchUp", "(u)", id)
        time.sleep(0.1)

    def click(self, times: int = 1) -> None:
        for down in (True, False) * times:
            self.do("NotifyPointerButton", "(ib)", 272, down)


# --- keymaps -------------------------------------------------------------------------

def xkbcommon() -> ctypes.CDLL | None:
    name = ctypes.util.find_library("xkbcommon") or "libxkbcommon.so.0"
    try:
        lib = ctypes.CDLL(name)
    except OSError:
        return None
    for f in ("xkb_context_new", "xkb_keymap_new_from_names", "xkb_keymap_get_as_string", "xkb_state_new"):
        getattr(lib, f).restype = ctypes.c_void_p
    lib.xkb_state_key_get_one_sym.restype = lib.xkb_keysym_to_utf32.restype = ctypes.c_uint32
    return lib


class Names(ctypes.Structure):
    _fields_ = [(n, ctypes.c_char_p) for n in ("rules", "model", "layout", "variant", "options")]


def compiled(lib: ctypes.CDLL, layout: str, variant: str = "", options: str = "") -> tuple[int, str]:
    """libxkbcommon's keymap of a layout and its text."""
    ctx = ctypes.c_void_p(lib.xkb_context_new(0))
    names = Names(b"evdev", b"pc105", layout.encode(), variant.encode(), options.encode())
    km = lib.xkb_keymap_new_from_names(ctx, ctypes.byref(names), 0)
    if not km:
        return 0, ""
    return km, ctypes.string_at(lib.xkb_keymap_get_as_string(ctypes.c_void_p(km), 1)).decode()


def have(*tools: str) -> bool:
    return all(shutil.which(t) for t in tools)
