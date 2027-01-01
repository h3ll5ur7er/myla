"""`myla preview` (MYLA-1264) driven as the editor's panel drives it: a
process on real pipes, JSON lines in and out (protocol version 1,
docs/Project/Editor-plan.md). Its frames are compared with `ui.test`'s
pictures of the same views (tests/burn/data/preview/pictures.my), pixel for
pixel. `--list` needs no build; the rest builds the file natively, once,
into a run cache of the test's own.
"""
from __future__ import annotations

import base64
import json
import os
import queue
import shutil
import subprocess
import tempfile
import threading
import time
import unittest

from ._images import png_decode
from ._native import CAN_BUILD_NATIVE, ON_WINDOWS, SKIP_REASON, shown
from ._tools import STDLIB_ROOT, selfhost_tool

_REPO = os.path.dirname(STDLIB_ROOT)
DATA = "tests/burn/data/preview"
GALLERY = f"{DATA}/gallery.my"
FONT = "tests/burn/data/images/fonts/MylaTestSans.ttf"


def _myla() -> str:
    return selfhost_tool("main")


class Session:
    """A `myla preview` process: lines sent to its stdin, its stdout's
    lines read by a thread into a queue."""

    def __init__(self, env: dict, *args: str) -> None:
        self.proc = subprocess.Popen([_myla(), "preview", *args, "--stdlib", STDLIB_ROOT], cwd=_REPO, env=env,
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                     text=True, bufsize=1)
        self.lines: queue.Queue = queue.Queue()
        self.sent: list[dict] = []
        self.got: list[str] = []
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self) -> None:
        for line in self.proc.stdout:
            self.lines.put(line.rstrip("\n"))
        self.lines.put(None)

    def send(self, obj: dict) -> None:
        self.sent.append(obj)
        self.proc.stdin.write(json.dumps(obj) + "\n")
        self.proc.stdin.flush()

    def next(self, timeout: float = 60.0) -> dict | None:
        """The next message, None when the output ended; a failure after
        `timeout` seconds."""
        try:
            line = self.lines.get(timeout=timeout)
        except queue.Empty:
            raise AssertionError(f"no line from the preview in {timeout} s; stderr so far unknown") from None
        if line is None:
            return None
        self.got.append(line)
        return json.loads(line)

    def expect(self, kind: str, timeout: float = 60.0) -> dict:
        """The next message of `kind`. A model with a job sends frames at any
        time (a `tick`), so while another kind is awaited, frames before it
        are passed over: the protocol matches an answer by its kind, never by
        its order among frames. Any other message is a failure."""
        end = time.monotonic() + timeout
        while True:
            msg = self.next(max(end - time.monotonic(), 0.01))
            if msg is None:
                self.proc.wait(timeout=10)
                raise AssertionError(f"the preview ended before a {kind!r}: {self.proc.stderr.read()}")
            if kind != "frame" and "frame" in msg:
                continue
            if kind != "cursor" and "cursor" in msg:
                # optional (MYLA-1219): the pointer's shape, passed over
                continue
            assert kind in msg, f"expected a {kind!r}, got {str(msg)[:300]}"
            return msg[kind]

    def frames_until_quiet(self, quiet: float = 0.6, timeout: float = 20.0) -> list[dict]:
        """The frames that come until none has come for `quiet` seconds."""
        out = []
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            try:
                line = self.lines.get(timeout=quiet)
            except queue.Empty:
                return out
            if line is None:
                return out
            self.got.append(line)
            msg = json.loads(line)
            if "cursor" in msg:
                # optional (MYLA-1219): the pointer's shape, passed over
                continue
            assert "frame" in msg, f"expected frames, got {line[:300]}"
            out.append(msg["frame"])
        return out

    def close(self) -> int:
        try:
            self.proc.stdin.close()
        except BrokenPipeError:
            pass
        try:
            return self.proc.wait(timeout=20)
        finally:
            if self.proc.poll() is None:
                self.proc.kill()
            self.proc.stdout.close()
            self.proc.stderr.close()


class Canvas:
    """The picture the panel keeps: the first frame, then each frame's
    rectangle pasted in."""

    def __init__(self, frame: dict) -> None:
        self.width, self.height = frame["width"], frame["height"]
        self.px = bytearray(self.width * self.height * 4)
        self.paste(frame)

    def paste(self, frame: dict) -> None:
        assert (frame["width"], frame["height"]) == (self.width, self.height), "a frame of another size"
        p = png_decode(base64.b64decode(frame["png"]))
        assert (p.width, p.height) == (frame["w"], frame["h"]), "the PNG isn't the rectangle's size"
        rgba = _rgba(p)
        for row in range(p.height):
            start = ((frame["y"] + row) * self.width + frame["x"]) * 4
            self.px[start:start + p.width * 4] = rgba[row * p.width * 4:(row + 1) * p.width * 4]


def _rgba(p) -> bytes:
    data = bytes(p.samples) if not isinstance(p.samples, (bytes, bytearray)) else bytes(p.samples)
    if p.layout == "rgba":
        return data
    if p.layout == "rgb":
        out = bytearray()
        for i in range(0, len(data), 3):
            out += data[i:i + 3] + b"\xff"
        return bytes(out)
    raise AssertionError(f"a PNG of layout {p.layout}")


def _picture(dir: str, name: str) -> tuple[int, int, bytes]:
    with open(os.path.join(dir, name + ".png"), "rb") as fh:
        p = png_decode(fh.read())
    return p.width, p.height, _rgba(p)


class ListingTests(unittest.TestCase):
    """`--list`: from the parse and the check, nothing built."""

    def run_list(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([_myla(), "preview", "--stdlib", STDLIB_ROOT, "--list", *args], cwd=_REPO,
                              capture_output=True, text=True, timeout=120)

    def test_three_previews(self) -> None:
        proc = self.run_list(f"{DATA}/three.my")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        got = json.loads(proc.stdout)
        self.assertEqual(got, [
            {"name": "plain", "title": "plain", "line": 9, "column": 1, "width": None, "height": None,
             "scale": None, "kind": "view"},
            {"name": "titled", "title": "Titled", "line": 14, "column": 1, "width": 200, "height": None,
             "scale": None, "kind": "view"},
            {"name": "model_one", "title": "model_one", "line": 23, "column": 1, "width": None, "height": 90,
             "scale": 2.0, "kind": "model"},
        ])

    def test_a_file_with_an_error_reports_it_as_check_does(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bad.my")
            with open(path, "w") as fh:
                fh.write("import ui\n\n#preview\nfun p(n: int) -> ui.View {\n    return ui.text(\"x\")\n}\n")
            proc = self.run_list(path)
            check = subprocess.run([_myla(), "check", path, "--stdlib", STDLIB_ROOT], cwd=_REPO,
                                   capture_output=True, text=True, timeout=120)
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(proc.stdout, "")
        self.assertIn("'#preview'", proc.stderr)
        self.assertEqual(proc.stderr, check.stderr)

    def test_only_an_unknown_name_lists_the_names(self) -> None:
        proc = subprocess.run([_myla(), "preview", f"{DATA}/three.my", "--only", "nope", "--stdlib", STDLIB_ROOT],
                              cwd=_REPO, capture_output=True, text=True, timeout=120)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("no preview named 'nope'", proc.stderr)
        self.assertIn("plain, titled, model_one", proc.stderr)

    def test_the_file_still_runs_and_checks(self) -> None:
        run = subprocess.run([_myla(), "interp", GALLERY, "--stdlib", STDLIB_ROOT], cwd=_REPO,
                             capture_output=True, text=True, timeout=300)
        self.assertEqual((run.returncode, run.stdout), (0, "gallery\n"), run.stderr)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class ServingTests(unittest.TestCase):
    """The protocol, against `ui.test`'s pictures."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.mkdtemp(prefix="myla-preview-")
        cls.env = dict(os.environ, XDG_CACHE_HOME=os.path.join(cls.tmp, "cache"))
        cls.pictures = os.path.join(cls.tmp, "pictures")
        os.makedirs(cls.pictures)
        proc = subprocess.run([_myla(), "run", f"{DATA}/pictures.my", cls.pictures, "--stdlib", STDLIB_ROOT],
                              cwd=_REPO, capture_output=True, text=True, timeout=600, env=cls.env)
        assert proc.returncode == 0 and proc.stdout == "ok\n", proc.stdout + proc.stderr

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def start(self, only: str) -> Session:
        s = Session(self.env, GALLERY, "--only", only, "--font", FONT)
        self.addCleanup(s.close)
        return s

    def assert_picture(self, canvas: Canvas, name: str) -> None:
        w, h, want = _picture(self.pictures, name)
        self.assertEqual((canvas.width, canvas.height), (w, h))
        if bytes(canvas.px) != want:
            diff = sum(1 for i in range(0, len(want), 4) if canvas.px[i:i + 4] != want[i:i + 4])
            self.fail(f"the preview's picture differs from ui.test's {name}: {diff} pixels")

    def hello_and_first(self, s: Session, showing: str) -> Canvas:
        hello = s.expect("hello")
        self.assertEqual(hello["protocol"], 1)
        self.assertEqual(hello["showing"], showing)
        self.assertEqual([p["name"] for p in hello["previews"]], ["still", "the_form", "ticking", "night"])
        first = s.expect("frame")
        self.assertEqual((first["x"], first["y"], first["w"], first["h"]), (0, 0, first["width"], first["height"]))
        return Canvas(first)

    def tree_node(self, s: Session, id: str) -> dict:
        s.send({"tree": True})
        nodes = s.expect("tree")["nodes"]
        found = [n for n in nodes if n["id"] == id]
        self.assertEqual(len(found), 1, nodes)
        return found[0]

    def test_a_view_s_first_frame_is_ui_test_s_picture(self) -> None:
        s = self.start("still")
        canvas = self.hello_and_first(s, "still")
        self.assertEqual(s.got and json.loads(s.got[1])["frame"]["scale"], 1.0)
        self.assert_picture(canvas, "still")
        s.send({"quit": True})
        self.assertIsNone(s.next(20))
        self.assertEqual(s.close(), 0)

    def test_a_press_on_a_toggle_damages_about_the_toggle(self) -> None:
        s = self.start("the_form")
        canvas = self.hello_and_first(s, "the_form")
        self.assert_picture(canvas, "form")
        toggle = self.tree_node(s, "wifi")
        self.assertEqual(toggle["role"], "toggle")
        x, y = toggle["x"] + toggle["w"] / 2, toggle["y"] + toggle["h"] / 2
        s.send({"pointer": "move", "x": x, "y": y})
        s.send({"pointer": "down", "x": x, "y": y, "button": "left"})
        s.send({"pointer": "up", "x": x, "y": y, "button": "left"})
        frames = s.frames_until_quiet()
        self.assertTrue(frames, "no frame after the press")
        for f in frames:
            canvas.paste(f)
            # within the toggle's row, give or take its focus ring
            self.assertGreaterEqual(f["x"], toggle["x"] - 8)
            self.assertGreaterEqual(f["y"], toggle["y"] - 8)
            self.assertLessEqual(f["x"] + f["w"], toggle["x"] + toggle["w"] + 8)
            self.assertLessEqual(f["y"] + f["h"], toggle["y"] + toggle["h"] + 8)
            self.assertLess(len(f["png"]), 8000)
        self.assert_picture(canvas, "form-wifi")
        self.assertIn("checked", self.tree_node(s, "wifi")["states"], self.tree_node(s, "wifi"))

    def test_typing_into_a_text_field(self) -> None:
        s = self.start("the_form")
        self.hello_and_first(s, "the_form")
        field = self.tree_node(s, "name")
        x, y = field["x"] + field["w"] / 2, field["y"] + field["h"] / 2
        s.send({"pointer": "down", "x": x, "y": y, "button": "left"})
        s.send({"pointer": "up", "x": x, "y": y, "button": "left"})
        s.send({"text": "Ada"})
        s.send({"key": "backspace"})
        s.send({"text": "a!"})
        frames = s.frames_until_quiet()
        self.assertTrue(frames)
        node = self.tree_node(s, "name")
        self.assertEqual(node["value"], "Ada!")
        self.assertTrue(node["focused"])
        # the pointer over the field: an I-beam, said once (MYLA-1219)
        self.assertEqual([json.loads(g)["cursor"] for g in s.got if '"cursor"' in g], ["text"])

    def focused_field(self, s: Session) -> tuple[float, float]:
        """`the_form`'s field clicked: where it is."""
        self.hello_and_first(s, "the_form")
        field = self.tree_node(s, "name")
        x, y = field["x"] + field["w"] / 2, field["y"] + field["h"] / 2
        s.send({"pointer": "down", "x": x, "y": y})
        s.send({"pointer": "up", "x": x, "y": y})
        return x, y

    def test_the_clipboard_is_the_program_s_own_without_a_bridge(self) -> None:
        s = self.start("the_form")
        self.focused_field(s)
        s.send({"text": "Ada"})
        for key in ("a", "c", "end", "v"):
            s.send({"key": key, "mods": "" if key == "end" else "ctrl"})
        self.assertEqual(s.expect("clipboard"), "Ada")          # the copy is said, for who wants it
        self.assertEqual(self.tree_node(s, "name")["value"], "AdaAda")
        self.assertFalse([g for g in s.got if '"paste"' in g], "a client that didn't ask for the bridge is asked for nothing")

    def test_a_client_that_bridges_the_clipboard_is_asked_for_a_paste_s_text(self) -> None:
        # MYLA-1455: the editor's clipboard, not the program's
        s = self.start("the_form")
        s.send({"bridge": "clipboard"})
        self.focused_field(s)
        s.send({"text": "Ada"})
        for key in ("a", "c", "end", "v"):
            s.send({"key": key, "mods": "" if key == "end" else "ctrl"})
        self.assertEqual(s.expect("clipboard"), "Ada")
        self.assertIs(s.expect("paste"), True)
        self.assertEqual(self.tree_node(s, "name")["value"], "Ada", "it waits for the client's text")
        s.send({"clipboard": ' "Lovelace" ü'})
        self.assertEqual(self.tree_node(s, "name")["value"], 'Ada "Lovelace" ü')
        # asked again for each paste, not answered from the last
        s.send({"key": "v", "mods": "ctrl"})
        self.assertIs(s.expect("paste"), True)
        s.send({"clipboard": ""})
        s.send({"text": "!"})
        self.assertEqual(self.tree_node(s, "name")["value"], 'Ada "Lovelace" ü!')
        self.assertEqual(len([g for g in s.got if '"paste"' in g]), 2)

    def test_a_locale_switch(self) -> None:
        # MYLA-1643: lib/ui's own words, in the field's context menu
        s = self.start("the_form")
        x, y = self.focused_field(s)
        s.send({"pointer": "down", "x": x, "y": y, "button": "right"})
        s.send({"pointer": "up", "x": x, "y": y, "button": "right"})

        def labels() -> list[str]:
            s.send({"tree": True})
            return [n["label"] for n in s.expect("tree")["nodes"]]
        self.assertIn("Paste", labels())
        for tag, word in (("fr", "Coller"), ("de-CH", "Einfügen"), ("", "Paste")):
            s.send({"locale": tag})
            got = labels()
            self.assertIn(word, got)
            self.assertEqual("Paste" in got, word == "Paste", got)

    def test_a_resize_lays_out_again(self) -> None:
        s = self.start("still")
        self.hello_and_first(s, "still")
        s.send({"resize": {"width": 300, "height": 160, "scale": 1}})
        f = s.expect("frame")
        self.assertEqual((f["width"], f["height"], f["x"], f["y"], f["w"], f["h"]), (300, 160, 0, 0, 300, 160))
        self.assert_picture(Canvas(f), "still-wide")
        s.send({"resize": {"width": 240, "height": 120, "scale": 2}})
        f = s.expect("frame")
        self.assertEqual((f["width"], f["height"], f["scale"]), (480, 240, 2.0))
        self.assert_picture(Canvas(f), "still-2x")

    def test_a_theme_switch(self) -> None:
        s = self.start("still")
        self.hello_and_first(s, "still")
        s.send({"theme": "dark"})
        f = s.expect("frame")
        self.assertEqual((f["x"], f["y"], f["w"], f["h"]), (0, 0, 240, 120))
        self.assert_picture(Canvas(f), "still-dark")

    def test_a_preview_with_its_own_theme_keeps_it(self) -> None:
        s = self.start("night")
        canvas = self.hello_and_first(s, "night")
        self.assert_picture(canvas, "night")
        s.send({"theme": "light"})
        s.send({"tree": True})
        # no frame: the tree is the next line
        self.assertIn("tree", s.next(20))

    def test_a_model_s_job_sends_frames_without_input(self) -> None:
        s = self.start("ticking")
        canvas = self.hello_and_first(s, "ticking")
        self.assertEqual((canvas.width, canvas.height), (320, 200))
        self.assert_picture(canvas, "ticking")
        frames = [s.expect("frame", 10) for _ in range(3)]
        for f in frames:
            self.assertLess(f["w"] * f["h"], 320 * 200)
        ticks = self.tree_node(s, "ticks")
        self.assertTrue(ticks["label"].startswith("ticks "), ticks)
        self.assertGreaterEqual(int(ticks["label"].split()[1]), 3)

    def test_a_runtime_error_is_reported_with_its_line(self) -> None:
        s = self.start("the_form")
        self.hello_and_first(s, "the_form")
        boom = self.tree_node(s, "boom")
        x, y = boom["x"] + boom["w"] / 2, boom["y"] + boom["h"] / 2
        s.send({"pointer": "down", "x": x, "y": y, "button": "left"})
        s.send({"pointer": "up", "x": x, "y": y, "button": "left"})
        msg = s.next(30)
        while msg is not None and "frame" in msg:
            msg = s.next(30)
        self.assertIsNotNone(msg)
        self.assertIn("error", msg)
        err = msg["error"]
        self.assertIn("index", err["message"])
        # absolute, with `/` on every platform, as the tools show paths
        self.assertEqual((err["file"], err["line"]), (shown(os.path.join(_REPO, GALLERY)), 45))
        self.assertIsNone(s.next(20))
        self.assertEqual(s.close(), 1)

    def test_stderr_comes_through_as_the_program_writes_it(self) -> None:
        # MYLA-1285: a preview's own `eprintln` while it runs, not at its end
        s = self.start("the_form")
        self.hello_and_first(s, "the_form")
        err: queue.Queue = queue.Queue()
        threading.Thread(target=lambda: [err.put(line) for line in s.proc.stderr], daemon=True).start()
        for node_id in ("wifi", "boom"):
            node = self.tree_node(s, node_id)
            x, y = node["x"] + node["w"] / 2, node["y"] + node["h"] / 2
            s.send({"pointer": "down", "x": x, "y": y, "button": "left"})
            s.send({"pointer": "up", "x": x, "y": y, "button": "left"})
            if node_id == "wifi":
                try:
                    self.assertEqual(err.get(timeout=20), "wifi true \u00fc\n")
                except queue.Empty:
                    self.fail("nothing on stderr while the preview runs")
                self.assertIsNone(s.proc.poll(), "it still runs")
        self.assertIn("index", err.get(timeout=20))
        self.assertRegex(err.get(timeout=20), r"gallery\.my:%d:" % 45)

    def test_the_process_ends_when_its_input_closes(self) -> None:
        s = self.start("ticking")
        self.hello_and_first(s, "ticking")
        start = time.monotonic()
        self.assertEqual(s.close(), 0)
        self.assertLess(time.monotonic() - start, 5)

    def test_lines_before_the_first_frame_count_for_it(self) -> None:
        # the panel writes its theme and size as it starts the process
        s = self.start("still")
        s.send({"theme": "dark"})
        s.send({"resize": {"width": 240, "height": 120, "scale": 1}})
        canvas = self.hello_and_first(s, "still")
        self.assert_picture(canvas, "still-dark")

    def test_a_redraw_sends_the_whole_picture(self) -> None:
        s = self.start("still")
        self.hello_and_first(s, "still")
        s.send({"redraw": True})
        f = s.expect("frame")
        self.assertEqual((f["x"], f["y"], f["w"], f["h"]), (0, 0, 240, 120))
        self.assert_picture(Canvas(f), "still")

    def test_a_killed_preview_leaves_no_program_behind(self) -> None:
        s = self.start("ticking")
        self.hello_and_first(s, "ticking")
        programs = _children(s.proc.pid)
        self.assertTrue(programs, "the built program runs as a child")
        # killed with its input still open: the program sees no end of input
        s.proc.kill()
        s.proc.wait(timeout=10)
        end = time.monotonic() + 5
        while time.monotonic() < end and any(_alive(p) for p in programs):
            time.sleep(0.1)
        self.assertFalse([p for p in programs if _alive(p)], "the program outlived myla preview")

    def test_an_idle_preview_does_not_spin(self) -> None:
        s = self.start("still")
        self.hello_and_first(s, "still")
        pid = s.proc.pid

        def cpu() -> float:
            # the preview's process and its children (the built program)
            return sum(_cpu_seconds(p) for p in [pid] + _children(pid))

        before = cpu()
        time.sleep(3)
        used = cpu() - before
        self.assertLess(used, 0.3, f"an idle preview used {used:.2f} s of CPU in 3 s")


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class SlotTests(unittest.TestCase):
    """Views with state of their own in a preview (MYLA-1475, D398): each
    slot starts at its initial value and keeps what the session's events
    write; another session starts again."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.mkdtemp(prefix="myla-preview-slots-")
        cls.env = dict(os.environ, XDG_CACHE_HOME=os.path.join(cls.tmp, "cache"))

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def start(self, only: str) -> Session:
        s = Session(self.env, f"{DATA}/slots.my", "--only", only, "--font", FONT)
        self.addCleanup(s.close)
        self.assertEqual(s.expect("hello")["showing"], only)
        s.expect("frame")
        return s

    def tree(self, s: Session) -> dict:
        s.send({"tree": True})
        return {n["id"]: n for n in s.expect("tree")["nodes"] if n["id"]}

    def press(self, s: Session, node: dict) -> list[dict]:
        x, y = node["x"] + node["w"] / 2, node["y"] + node["h"] / 2
        s.send({"pointer": "move", "x": x, "y": y})
        s.send({"pointer": "down", "x": x, "y": y, "button": "left"})
        s.send({"pointer": "up", "x": x, "y": y, "button": "left"})
        return s.frames_until_quiet()

    def test_slots_start_at_their_initial_values_and_keep_what_events_write(self) -> None:
        s = self.start("closed")
        nodes = self.tree(s)
        self.assertEqual(nodes["toggle"]["label"], "> Details")
        self.assertNotIn("details", nodes)
        self.assertEqual(nodes["count"]["label"], "pressed 0")
        self.assertTrue(self.press(s, nodes["toggle"]), "no frame after the press")
        nodes = self.tree(s)
        self.assertEqual(nodes["toggle"]["label"], "v Details")
        self.assertIn("details", nodes)
        self.press(s, nodes["count"])
        self.press(s, self.tree(s)["count"])
        nodes = self.tree(s)
        self.assertEqual(nodes["count"]["label"], "pressed 2")
        # the disclosure's slot untouched by the counter's
        self.assertEqual(nodes["toggle"]["label"], "v Details")
        s.send({"quit": True})
        self.assertIsNone(s.next(20))
        self.assertEqual(s.close(), 0)
        # another session: every slot at its initial value again
        again = self.tree(self.start("closed"))
        self.assertEqual((again["toggle"]["label"], again["count"]["label"]), ("> Details", "pressed 0"))

    def test_a_preview_of_another_state_passes_its_initial_value(self) -> None:
        s = self.start("opened")
        nodes = self.tree(s)
        self.assertEqual(nodes["toggle"]["label"], "v Details")
        self.assertIn("details", nodes)
        self.press(s, nodes["toggle"])
        self.assertNotIn("details", self.tree(s))

    def test_a_model_s_preview_starts_its_slots_in_a_state(self) -> None:
        """`Preview.set_local` (MYLA-1501): a slot found by a query starts
        with the value given, from the first frame on, and the events go on
        from there."""
        s = self.start("started")
        nodes = self.tree(s)
        self.assertEqual(nodes["title"]["label"], "A page")
        self.assertEqual(nodes["toggle"]["label"], "v Details")
        self.assertIn("details", nodes)
        self.assertEqual(nodes["count"]["label"], "pressed 5")
        self.press(s, nodes["count"])
        self.assertEqual(self.tree(s)["count"]["label"], "pressed 6")

    def test_a_slot_the_preview_cannot_find_is_said_and_passed_over(self) -> None:
        s = self.start("missing")
        nodes = self.tree(s)
        self.assertEqual(nodes["toggle"]["label"], "> Details")
        self.assertEqual(nodes["count"]["label"], "pressed 2")
        s.send({"quit": True})
        self.assertIsNone(s.next(20))
        err = s.proc.stderr.read()
        self.assertEqual(s.close(), 0)
        self.assertIn("no slot 'open' around or inside what by.id(\"nowhere\") matches", err)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class ViewTests(unittest.TestCase):
    """`view` declarations in a preview (D419, D423): `#preview` on a view,
    listed as the view it is; a model's preview starts a view's state field
    with `Preview.set_state`."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.mkdtemp(prefix="myla-preview-views-")
        cls.env = dict(os.environ, XDG_CACHE_HOME=os.path.join(cls.tmp, "cache"))

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def start(self, only: str) -> Session:
        s = Session(self.env, f"{DATA}/views.my", "--only", only, "--font", FONT)
        self.addCleanup(s.close)
        self.assertEqual(s.expect("hello")["showing"], only)
        s.expect("frame")
        return s

    def tree(self, s: Session) -> dict:
        s.send({"tree": True})
        return {n["id"]: n for n in s.expect("tree")["nodes"] if n["id"]}

    def press(self, s: Session, node: dict) -> list[dict]:
        x, y = node["x"] + node["w"] / 2, node["y"] + node["h"] / 2
        s.send({"pointer": "move", "x": x, "y": y})
        s.send({"pointer": "down", "x": x, "y": y, "button": "left"})
        s.send({"pointer": "up", "x": x, "y": y, "button": "left"})
        return s.frames_until_quiet()

    def test_a_view_is_listed_as_a_preview(self) -> None:
        proc = subprocess.run([_myla(), "preview", "--stdlib", STDLIB_ROOT, "--list", f"{DATA}/views.my"], cwd=_REPO,
                              capture_output=True, text=True, timeout=120)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        got = json.loads(proc.stdout)
        self.assertEqual([(p["name"], p["title"], p["line"], p["kind"]) for p in got],
                         [("counting", "Counter", 23, "view"), ("started", "Started", 51, "model")])

    def test_a_view_s_preview_keeps_its_state(self) -> None:
        s = self.start("counting")
        nodes = self.tree(s)
        self.assertEqual(nodes["count"]["label"], "pressed 0 in 0")
        self.press(s, nodes["count"])
        self.assertEqual(self.tree(s)["count"]["label"], "pressed 2 in 1")

    def test_a_model_s_preview_starts_a_view_s_state_field(self) -> None:
        s = self.start("started")
        nodes = self.tree(s)
        self.assertEqual(nodes["title"]["label"], "A page")
        self.assertEqual(nodes["count"]["label"], "pressed 5 in 3")
        self.press(s, nodes["count"])
        self.assertEqual(self.tree(s)["count"]["label"], "pressed 6 in 4")


def _alive(pid: int) -> bool:
    """Whether the process `pid` runs (a zombie, ended and not yet reaped by
    init, doesn't)."""
    if ON_WINDOWS:
        return _win_alive(pid)
    try:
        with open(f"/proc/{pid}/stat") as fh:
            return fh.read().rsplit(")", 1)[1].split()[0] != "Z"
    except OSError:
        return False


def _children(pid: int) -> list[int]:
    """The processes `pid` started, and theirs (Linux's /proc; Windows' list
    of processes with their parents' ids)."""
    if ON_WINDOWS:
        tree = _win_parents()
        out, todo = [], [pid]
        while todo:
            p = todo.pop()
            kids = [c for c, parent in tree.items() if parent == p and c != p]
            out += kids
            todo += kids
        return out
    out = []
    try:
        with open(f"/proc/{pid}/task/{pid}/children") as fh:
            for c in fh.read().split():
                out.append(int(c))
                out += _children(int(c))
    except OSError:
        pass
    return out


def _cpu_seconds(pid: int) -> float:
    """The CPU time (user and kernel) the process `pid` has used, 0 for one
    that has ended."""
    if ON_WINDOWS:
        return _win_cpu_seconds(pid)
    try:
        with open(f"/proc/{pid}/stat") as fh:
            parts = fh.read().rsplit(")", 1)[1].split()
    except OSError:
        return 0.0
    return (int(parts[11]) + int(parts[12])) / os.sysconf("SC_CLK_TCK")


# -- Windows: the same through kernel32 (MYLA-926: no /proc there) -----------

def _kernel32():
    import ctypes
    from ctypes import wintypes
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenProcess.restype = wintypes.HANDLE
    k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    k32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    k32.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    k32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    return k32


def _win_parents() -> dict[int, int]:
    """Each running process's id and its parent's (a Toolhelp snapshot)."""
    import ctypes
    from ctypes import wintypes

    class Entry(ctypes.Structure):   # PROCESSENTRY32W
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
                    ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_size_t),
                    ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
                    ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long),
                    ("dwFlags", wintypes.DWORD), ("szExeFile", ctypes.c_wchar * 260)]

    k32 = _kernel32()
    k32.Process32FirstW.argtypes = k32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(Entry)]
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)   # TH32CS_SNAPPROCESS
    if snap in (None, wintypes.HANDLE(-1).value):
        raise ctypes.WinError(ctypes.get_last_error())
    out = {}
    try:
        e = Entry()
        e.dwSize = ctypes.sizeof(Entry)
        more = k32.Process32FirstW(snap, ctypes.byref(e))
        while more:
            out[e.th32ProcessID] = e.th32ParentProcessID
            more = k32.Process32NextW(snap, ctypes.byref(e))
    finally:
        k32.CloseHandle(snap)
    return out


def _win_open(pid: int):
    return _kernel32().OpenProcess(0x1000, False, pid)   # PROCESS_QUERY_LIMITED_INFORMATION


def _win_alive(pid: int) -> bool:
    import ctypes
    from ctypes import wintypes
    k32 = _kernel32()
    handle = _win_open(pid)
    if not handle:
        return False
    try:
        code = wintypes.DWORD()
        return bool(k32.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == 259   # STILL_ACTIVE
    finally:
        k32.CloseHandle(handle)


def _win_cpu_seconds(pid: int) -> float:
    import ctypes
    from ctypes import wintypes
    k32 = _kernel32()
    handle = _win_open(pid)
    if not handle:
        return 0.0
    try:
        times = [wintypes.FILETIME() for _ in range(4)]   # created, exited, kernel, user
        if not k32.GetProcessTimes(handle, *(ctypes.byref(t) for t in times)):
            raise ctypes.WinError(ctypes.get_last_error())
        return sum(t.dwHighDateTime << 32 | t.dwLowDateTime for t in times[2:]) / 1e7   # 100 ns units
    finally:
        k32.CloseHandle(handle)
