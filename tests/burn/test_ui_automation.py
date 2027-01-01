"""Burn tests: lib/ui's automation server (MYLA-1282, MYLA-1550 to
MYLA-1552; docs/Architecture/UI.md, "The automation server").

Any lib/ui program, run with `MYLA_UI_AUTOMATION=127.0.0.1:0` (or
`unix:PATH`), serves protocol 2 beside its window: one JSON request a line,
one answer a line. `examples/ui_todo.my` is built once (for the target the
suites run for) and run in its own window (`show`), headless:

- `Protocol` speaks the protocol from Python, as a script in any language
  would: where the program says it listens, `hello` and its token, a request
  of each kind and its answer, no copy of the canvas for one (MYLA-2073), the errors, an address off loopback refused,
  a Unix socket, the client's end ending the program, nothing when the
  variable is unset, and an interpreted program served alike.
- `EndToEnd` runs `tests/ui_automation/`'s Myla tests, which start the
  program with `ui.launch` and drive it with the in-process driver's calls
  (`todo_recorded_test.my` is a session recorded by query and printed as a
  test, MYLA-1556):
  interpreted, natively (the screenshot compared with the in-process
  picture and the pinned one there: painting in process takes minutes
  interpreted), and, for another target, as that target's program under
  its emulator.

Genbeya Lite's end-to-end tests through the server are its own
(`examples/genbeya_lite/tests/automation_test.my` and `automation_edit_test.my`, run by
`test_genbeya_lite`'s native run).

On wasm32 there are no sockets and no processes: the program says it isn't
served and runs on (checked), and the rest is skipped with that reason.
"""
from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest

from ._native import (BUILD_TARGET, CAN_BUILD_NATIVE, SKIP_REASON, TEST_TARGET, run_argv, target_flags, wine,
                      linux_only)
from ._tools import STDLIB_ROOT, selfhost_tool

_REPO = os.path.dirname(STDLIB_ROOT)
ANNOUNCE = "myla-ui-automation: "
NO_SOCKETS = "wasm32 (WASI preview 1) has no sockets and no processes: the program can't be served nor launched"
WASM = BUILD_TARGET == "wasm32-wasi"

_BUILT: list[str] = []
_TMP = tempfile.mkdtemp(prefix="ui-automation-")


def program() -> str:
    """examples/ui_todo.my built once for the suite's target."""
    if not _BUILT:
        suffix = {"x86_64-windows": ".exe", "wasm32-wasi": ".wasm"}.get(BUILD_TARGET, "")
        out = os.path.join(_TMP, "ui_todo" + suffix)
        proc = subprocess.run([selfhost_tool("main"), "build", "examples/ui_todo.my", "--stdlib", STDLIB_ROOT,
                               *target_flags(), "-o", out], cwd=_REPO, capture_output=True, text=True, timeout=1800)
        assert proc.returncode == 0, proc.stderr[-3000:]
        _BUILT.append(out)
    return _BUILT[0]


def start(env: dict[str, str], args=("show",)) -> subprocess.Popen:
    """The to-do list started with `env` added, its window headless."""
    argv, exe = run_argv(program(), "ui_todo", list(args))
    return subprocess.Popen(argv, executable=exe, cwd=_REPO, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True,
                            env=dict(os.environ, MYLA_WINDOW="headless", **env))


class Session:
    """A program served, and a connection to it."""

    def __init__(self, env: dict[str, str] | None = None, at: str = "127.0.0.1:0", begin=start) -> None:
        self.proc = begin(dict(env or {}, MYLA_UI_AUTOMATION=at))
        self.line = self.proc.stderr.readline().strip()
        assert self.line.startswith(ANNOUNCE + "listening on "), f"{self.line!r}; {self.rest()}"
        where = self.line[len(ANNOUNCE + "listening on "):]
        if where.startswith("unix:"):
            self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            self.sock.connect(where[len("unix:"):])
        else:
            host, port = where.rsplit(":", 1)
            self.sock = socket.create_connection((host, int(port)), timeout=60)
        self.sock.settimeout(60)
        self.file = self.sock.makefile("rw", encoding="utf-8", newline="\n")

    def rest(self) -> str:
        try:
            self.proc.kill()
            out, err = self.proc.communicate(timeout=30)
        except Exception:  # noqa: BLE001 - a report, best effort
            return ""
        return err[-3000:]

    def send(self, obj: dict) -> None:
        self.file.write(json.dumps(obj) + "\n")
        self.file.flush()

    def answer(self) -> dict:
        line = self.file.readline()
        assert line, "the connection ended"
        return json.loads(line)

    def ask(self, obj: dict) -> dict:
        self.send(obj)
        return self.answer()

    def hello(self, token: str | None = None) -> dict:
        h: dict = {"protocol": 2}
        if token is not None:
            h["token"] = token
        return self.ask({"hello": h})

    def end(self) -> tuple[int, str, str]:
        """The program's end: its status, stdout and stderr."""
        # (the file made of the socket holds it open too)
        for c in (self.file, self.sock):
            try:
                c.close()
            except OSError:
                pass
        out, err = self.proc.communicate(timeout=60)
        return self.proc.returncode, out, err


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipIf(WASM, NO_SOCKETS)
class Protocol(unittest.TestCase):
    def test_each_request_is_answered_once_in_order(self) -> None:
        s = Session({"MYLA_UI_AUTOMATION_TOKEN": "t0k"})
        try:
            h = s.hello("t0k")
            self.assertEqual(h["hello"]["protocol"], 2)
            self.assertEqual(h["hello"]["windows"], [{"id": 0, "title": "To do", "width": 400, "height": 300,
                                                      "scale": 1.0, "headless": True}])
            nodes = s.ask({"tree": True})["tree"]["nodes"]
            self.assertEqual(nodes[1]["label"], "To do")
            self.assertEqual({n["kind"] for n in nodes if n["role"] == "toggle"}, {"Toggle"})
            found = s.ask({"find": {"by": "role", "role": "Toggle"}})["found"]["nodes"]
            self.assertEqual([n["label"] for n in found], ["Buy pears", "Write the UI guide"])
            within = s.ask({"find": {"by": "label", "text": "Remove", "within": {"by": "id", "text": "draft"}}})
            self.assertEqual(within, {"found": {"nodes": []}})
            # several requests sent at once: answered one at a time, in order
            for r in ({"type_into": {"by": "id", "text": "draft"}, "text": "Tea"},
                      {"press": {"by": "label", "text": "Add"}},
                      {"wait": {"by": "label", "text": "Tea"}, "timeout": 2000},
                      {"settle": True, "timeout": 2000},
                      {"advance": 600},
                      {"key": "Tab"},
                      {"windows": True}):
                s.send(r)
            answers = [s.answer() for _ in range(7)]
            self.assertEqual(answers[:2], [{"ok": True}, {"ok": True}])
            self.assertEqual(answers[2]["found"]["nodes"][0]["role"], "toggle")
            self.assertEqual(answers[3:6], [{"settled": True}, {"ok": True}, {"ok": True}])
            self.assertEqual(answers[6]["windows"][0]["title"], "To do")
            shot = s.ask({"screenshot": True})["frame"]
            self.assertEqual((shot["width"], shot["height"], shot["x"], shot["y"], shot["w"], shot["h"]),
                             (400, 300, 0, 0, 400, 300))
            self.assertTrue(shot["png"].startswith("iVBORw0KGgo"))  # a PNG's signature, in base64
            self.assertEqual(s.ask({"close": True}), {"ok": True})
            code, out, err = s.end()
            self.assertEqual((code, out), (0, "ended with 3 items\n"), err)
        finally:
            s.rest()

    @unittest.skipUnless(BUILD_TARGET == "x86_64-linux", "counts this machine's page faults")
    def test_a_request_copies_no_canvas(self) -> None:
        # a canvas over 16 MiB, whose copy is 5120 pages of fresh memory
        s = Session({"MYLA_THREADS": "1"})
        try:
            s.hello()
            self.assertEqual(s.ask({"resize": {"width": 2560, "height": 2048}}), {"ok": True})
            for what, request in (("type", {"type_into": {"by": "id", "text": "draft"}, "text": "a"}),
                                  ("redraw", {"redraw": True})):
                for _ in range(4):
                    self.assertEqual(s.ask(request), {"ok": True})
                before = self.faults(s.proc.pid)
                for _ in range(20):
                    s.ask(request)
                self.assertLess((self.faults(s.proc.pid) - before) / 20, 300, f"page faults a request ({what})")
            self.assertEqual(s.ask({"close": True}), {"ok": True})
            s.end()
        finally:
            s.rest()

    def faults(self, pid: int) -> int:
        with open(f"/proc/{pid}/stat", encoding="utf-8") as f:
            return int(f.read().rsplit(")", 1)[1].split()[7])

    def test_errors_are_answered_and_change_nothing(self) -> None:
        s = Session()
        try:
            s.hello()
            missing = s.ask({"press": {"by": "label", "text": "Nope"}})
            self.assertEqual(missing["error"], "by.label(\"Nope\") matches 0 elements, not one")
            self.assertIn("button \"Add\"", missing["tree"])
            several = s.ask({"press": {"by": "label", "text": "Remove"}})
            self.assertEqual(several["error"], "by.label(\"Remove\") matches 2 elements, not one")
            self.assertEqual(s.ask({"warp": 1}), {"error": "not a request of protocol 2"})
            self.assertEqual(s.ask({"press": {"by": "size"}}),
                             {"error": "a query is by \"id\", \"label\", \"text\", \"message\", \"message_key\", \"payload\" or \"role\", not \"size\""})
            s.send({"oops": True})
            self.file_write_raw(s, "not json\n")
            self.assertEqual(s.answer(), {"error": "not a request of protocol 2"})
            self.assertTrue(s.answer()["error"].startswith("not JSON"))
            late = s.ask({"wait": {"by": "label", "text": "Nope"}, "timeout": 50})
            self.assertEqual(late["error"], "by.label(\"Nope\") matches nothing after the wait's time")
            self.assertEqual(len(s.ask({"find": {"by": "role", "role": "Toggle"}})["found"]["nodes"]), 2)
            # protocol 1's quit closes too
            self.assertEqual(s.ask({"quit": True}), {"ok": True})
            self.assertEqual(s.end()[0], 0)
        finally:
            s.rest()

    def test_a_drag_to_an_element_out_of_view_says_so(self) -> None:
        # MYLA-1555: a drag aims at the target's centre; where the window
        # doesn't show that point (the window too small, the element
        # scrolled away), the release lands on nothing and nothing moved,
        # silently. The answer says why now, and nothing is done
        s = Session()
        try:
            s.hello()
            self.assertEqual(s.ask({"resize": {"width": 400, "height": 80}}), {"ok": True})
            row = s.ask({"find": {"by": "label", "text": "Write the UI guide"}})["found"]["nodes"][0]
            self.assertGreater(row["y"] + row["h"] / 2, 80)
            out = s.ask({"drag": {"by": "label", "text": "Buy pears"}, "to": {"by": "label", "text": "Write the UI guide"}})
            self.assertRegex(out.get("error", ""),
                             r'^by\.label\("Write the UI guide"\) \(toggle "Write the UI guide"\): its centre \(\d+, \d+\) isn\'t in view: the window \(400x80\)')
            self.assertIn("toggle \"Buy pears\"", out["tree"])
            found = s.ask({"find": {"by": "role", "role": "Toggle"}})["found"]["nodes"]
            self.assertEqual([n["label"] for n in found], ["Buy pears", "Write the UI guide"])
            # in view, the drag is done
            self.assertEqual(s.ask({"resize": {"width": 400, "height": 300}}), {"ok": True})
            self.assertEqual(s.ask({"drag": {"by": "label", "text": "Buy pears"},
                                    "to": {"by": "label", "text": "Write the UI guide"}}), {"ok": True})
            found = s.ask({"find": {"by": "role", "role": "Toggle"}})["found"]["nodes"]
            self.assertEqual([n["label"] for n in found], ["Write the UI guide", "Buy pears"])
            self.assertEqual(s.ask({"close": True}), {"ok": True})
            self.assertEqual(s.end()[0], 0)
        finally:
            s.rest()

    def test_an_action_that_can_t_reach_its_element_says_so(self) -> None:
        # MYLA-1642: the actions of the pointer alike, and nothing is done
        s = Session()
        try:
            s.hello()
            self.assertEqual(s.ask({"resize": {"width": 400, "height": 80}}), {"ok": True})
            q = {"by": "label", "text": "Write the UI guide"}
            before = s.ask({"tree": True})["tree"]
            for request in [{a: q} for a in ("press", "double_click", "triple_click", "secondary_press", "hover", "press_and_hold")] \
                    + [{"type_into": q, "text": "x"}, {"scroll": q, "dx": 0, "dy": 1}, {"drag": q, "to": {"by": "label", "text": "Buy pears"}}]:
                with self.subTest(request=request):
                    out = s.ask(request)
                    self.assertRegex(out.get("error", ""), r'^by\.label\("Write the UI guide"\) .* isn\'t in view')
                    self.assertIn("toggle \"Buy pears\"", out["tree"])
                    self.assertEqual(s.ask({"tree": True})["tree"], before)
            self.assertEqual(s.ask({"resize": {"width": 400, "height": 300}}), {"ok": True})
            self.assertEqual(s.ask({"press": q}), {"ok": True})
            self.assertNotEqual(s.ask({"tree": True})["tree"], before)
            self.assertEqual(s.ask({"close": True}), {"ok": True})
            self.assertEqual(s.end()[0], 0)
        finally:
            s.rest()

    @staticmethod
    def file_write_raw(s: Session, text: str) -> None:
        s.file.write(text)
        s.file.flush()

    def test_a_wrong_token_is_refused_and_the_right_one_served(self) -> None:
        s = Session({"MYLA_UI_AUTOMATION_TOKEN": "secret"})
        try:
            self.assertEqual(s.hello("guess"), {"error": "a wrong token"})
            self.assertEqual(s.file.readline(), "")  # closed
            where = s.line[len(ANNOUNCE + "listening on "):]
            host, port = where.rsplit(":", 1)
            again = socket.create_connection((host, int(port)), timeout=60)
            f = again.makefile("rw", encoding="utf-8", newline="\n")
            f.write(json.dumps({"tree": True}) + "\n")
            f.flush()
            self.assertEqual(json.loads(f.readline()), {"error": "the first line is a hello"})
            f.close()
            again.close()
            self.again(s)
            self.assertEqual(s.hello("secret")["hello"]["protocol"], 2)
            self.assertEqual(s.ask({"close": True}), {"ok": True})
            self.assertEqual(s.end()[0], 0)
        finally:
            s.rest()

    def test_a_client_that_says_nothing_is_let_go_after_ten_seconds(self) -> None:
        s = Session()
        try:
            # s's connection says nothing: the next client waits, then is served
            start = time.monotonic()
            self.assertEqual(json.loads(s.file.readline()), {"error": "no hello in 10000 ms"})
            self.assertEqual(s.file.readline(), "")  # closed
            self.assertGreaterEqual(time.monotonic() - start, 9.0)
            self.again(s)
            self.assertEqual(s.hello()["hello"]["protocol"], 2)
            self.assertEqual(s.ask({"close": True}), {"ok": True})
            self.assertEqual(s.end()[0], 0)
        finally:
            s.rest()

    def test_the_clients_end_ends_the_program(self) -> None:
        s = Session()
        try:
            s.hello()
            s.ask({"press": {"by": "label", "text": "Buy pears"}})
            code, out, err = s.end()
            self.assertEqual((code, out), (0, "ended with 2 items\n"), err)
        finally:
            s.rest()

    @staticmethod
    def again(s: Session) -> None:
        """Another connection to the program of `s`, whose own is closed."""
        host, port = s.line[len(ANNOUNCE + "listening on "):].rsplit(":", 1)
        s.file.close()
        s.sock.close()
        s.sock = socket.create_connection((host, int(port)), timeout=60)
        s.file = s.sock.makefile("rw", encoding="utf-8", newline="\n")

    def test_half_a_line_or_one_too_long_is_no_request(self) -> None:
        # a client that dies while it writes: half a hello opens no session,
        # and what it wrote of a request isn't done
        s = Session()
        try:
            self.file_write_raw(s, '{"hello": {"protocol": 2}}')
            s.sock.shutdown(socket.SHUT_WR)
            self.assertEqual(s.file.readline(), "")  # closed, without an answer
            self.again(s)
            self.file_write_raw(s, " " * (1048576 + 1))  # past the longest line
            self.assertEqual(s.file.readline(), "")
            self.again(s)
            s.hello()
            self.assertEqual(s.ask({"type_into": {"by": "id", "text": "draft"}, "text": "Tea"}), {"ok": True})
            self.file_write_raw(s, '{"press": {"by": "label", "text": "Add"}}')
            s.sock.shutdown(socket.SHUT_WR)
            code, out, err = s.end()
            self.assertEqual((code, out), (0, "ended with 2 items\n"), err)
        finally:
            s.rest()

    def test_an_address_off_loopback_is_refused(self) -> None:
        for at, why in (("0.0.0.0:0", "0.0.0.0:0 is not a loopback address"),
                        ("192.168.1.1:4100", "192.168.1.1:4100 is not a loopback address"),
                        ("example.com:80", "'example.com:80' is no address")):
            with self.subTest(at=at):
                proc = start({"MYLA_UI_AUTOMATION": at})
                out, err = proc.communicate(timeout=120)
                # said, and the program runs on without the server: a headless
                # window whose events are used up ends
                self.assertTrue(err.startswith(f"{ANNOUNCE}not served: {why}"), err)
                self.assertEqual((proc.returncode, out), (0, "ended with 2 items\n"))

    def test_unset_it_serves_nothing(self) -> None:
        proc = start({})
        out, err = proc.communicate(timeout=120)
        self.assertEqual((proc.returncode, out, err), (0, "ended with 2 items\n", ""))

    @linux_only("Unix-domain sockets (Windows' std.net has none)")
    @unittest.skipIf(BUILD_TARGET == "x86_64-windows", "Unix-domain sockets (Windows' std.net has none)")
    def test_a_unix_socket(self) -> None:
        path = os.path.join(_TMP, "todo.sock")
        s = Session(at="unix:" + path)
        try:
            self.assertEqual(s.line, f"{ANNOUNCE}listening on unix:{path}")
            s.hello()
            self.assertEqual(len(s.ask({"find": {"by": "role", "role": "Toggle"}})["found"]["nodes"]), 2)
            self.assertEqual(s.ask({"close": True}), {"ok": True})
            self.assertEqual(s.end()[0], 0)
            self.assertFalse(os.path.exists(path), "the socket's file is removed")
        finally:
            s.rest()

    @unittest.skipIf(TEST_TARGET != "", "the interpreter is the host's")
    def test_an_interpreted_program_is_served_alike(self) -> None:
        proc = subprocess.Popen([selfhost_tool("main"), "interp", "examples/ui_todo.my", "--stdlib", STDLIB_ROOT, "show"],
                                cwd=_REPO, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True, env=dict(os.environ, MYLA_WINDOW="headless", MYLA_UI_AUTOMATION="localhost:0"))
        try:
            line = proc.stderr.readline().strip()
            self.assertTrue(line.startswith(ANNOUNCE + "listening on 127.0.0.1:"), line)
            port = int(line.rsplit(":", 1)[1])
            sock = socket.create_connection(("127.0.0.1", port), timeout=120)
            f = sock.makefile("rw", encoding="utf-8", newline="\n")
            for r in ({"hello": {"protocol": 2}}, {"press": {"by": "label", "text": "Buy pears"}},
                      {"find": {"by": "label", "text": "Buy pears"}}, {"close": True}):
                f.write(json.dumps(r) + "\n")
            f.flush()
            answers = [json.loads(f.readline()) for _ in range(4)]
            self.assertEqual(answers[1], {"ok": True})
            # a toggle's state is a state, not a word in its value (MYLA-1580)
            self.assertNotIn("checked", answers[2]["found"]["nodes"][0]["states"])
            self.assertEqual(answers[3], {"ok": True})
            f.close()
            sock.close()
            out, err = proc.communicate(timeout=120)
            self.assertEqual((proc.returncode, out), (0, "ended with 2 items\n"), err)
        finally:
            proc.kill()
            proc.wait()


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(WASM, "wasm32's own check")
class NoSockets(unittest.TestCase):
    def test_wasm_says_it_is_not_served_and_runs_on(self) -> None:
        proc = start({"MYLA_UI_AUTOMATION": "127.0.0.1:0"})
        out, err = proc.communicate(timeout=300)
        self.assertTrue(err.startswith(f"{ANNOUNCE}not served: no listening on 127.0.0.1:0: unsupported"), err)
        self.assertEqual((proc.returncode, out), (0, "ended with 2 items\n"))


def _runner_for_host_client() -> str:
    """The emulator a client on this machine starts the target's program
    with ("" for one it runs itself)."""
    if BUILD_TARGET == "aarch64-linux" and TEST_TARGET:
        return "qemu-aarch64"
    if BUILD_TARGET == "x86_64-windows" and TEST_TARGET:
        return wine()[0] if wine() else ""
    return ""


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipIf(WASM, NO_SOCKETS)
class EndToEnd(unittest.TestCase):
    def _test(self, path: str, *flags: str, runner: str = "", windows_path: bool = False) -> None:
        prog = program()
        if windows_path and not sys.platform == "win32":
            prog = "Z:" + prog  # Wine's drive for the Unix root
        env = dict(os.environ, UI_TODO_PROGRAM=prog, UI_TODO_RUNNER=runner)
        proc = subprocess.run([selfhost_tool("main"), "test", path, *flags, "--stdlib", STDLIB_ROOT], cwd=_REPO,
                              capture_output=True, text=True, timeout=900, env=env)
        with open(os.path.join(_REPO, path), encoding="utf-8") as fh:
            n = sum(1 for line in fh if line.lstrip().startswith("#test"))
        self.assertEqual(proc.returncode, 0, proc.stdout[-4000:] + proc.stderr[-2000:])
        self.assertTrue(proc.stdout.endswith(f"\n{n}/{n} passed.\n"), proc.stdout[-2000:])

    def test_the_todo_list_interpreted(self) -> None:
        # the client interpreted on this machine, the program the target's
        start = time.monotonic()
        self._test("tests/ui_automation/todo_test.my", runner=_runner_for_host_client())
        # the test a recorded session printed (MYLA-1556), as it was printed
        self._test("tests/ui_automation/todo_recorded_test.my", runner=_runner_for_host_client())
        self.assertLess(time.monotonic() - start, 120)

    def test_the_todo_list_natively(self) -> None:
        # the client built for the target too: a program of its own target
        # it starts itself (an aarch64 one through qemu, which runs what it
        # starts on the machine)
        runner = "qemu-aarch64" if BUILD_TARGET == "aarch64-linux" and TEST_TARGET else ""
        flags = target_flags() if TEST_TARGET else ["--native"]
        self._test("tests/ui_automation/todo_test.my", *flags, runner=runner,
                   windows_path=BUILD_TARGET == "x86_64-windows")
        self._test("tests/ui_automation/todo_pictures_test.my", *flags, runner=runner,
                   windows_path=BUILD_TARGET == "x86_64-windows")
        self._test("tests/ui_automation/todo_recorded_test.my", *flags, runner=runner,
                   windows_path=BUILD_TARGET == "x86_64-windows")


def tearDownModule() -> None:
    shutil.rmtree(_TMP, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
