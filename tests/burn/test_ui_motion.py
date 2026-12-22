"""Burn test: lib/ui's animations in a run (MYLA-1850, MYLA-1852;
docs/Architecture/UI/Animation.md), beside tests/ui/motion_test.my's cases
under the driver.

- `MYLA_UI_MOTION`, the program's own setting and the window decide whether
  a change is animated, in that order (on every target).
- `examples/ui_animation.my` in a real window (X11 under `Xvfb`), driven
  through its automation server: a picture taken on the way is neither the
  first nor the last one, and the last is the one a run without motion
  shows at once.
- When an animation is over the loop sleeps: no CPU time in the second after
  it."""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import time
import unittest

from ._native import BUILD_TARGET, CAN_BUILD_NATIVE, SKIP_REASON, TEST_TARGET, Program, native_build, run_argv, write_program
from ._tools import STDLIB_ROOT
from .test_window import xvfb_display

_REPO = os.path.dirname(STDLIB_ROOT)

SETTINGS = """import std.window as window
from ui.motion import MotionSetting, motion_reduced

fun main() {
    let w = window.headless(10, 10, 1.0)
    for m in [MotionSetting.System, MotionSetting.Full, MotionSetting.Reduced] {
        print(if motion_reduced(m, w) { "reduced" } else { "full" })
    }
}
"""

# argv: the example's binary. What a person sees of a ball sent across.
WATCH = """import std.process as process
import std.image as image
import ui
from ui import by, RemoteApp

async fun open(motion: str) -> RemoteApp {
    match await ui.launch(process.args()[1], ["show"], env: [("MYLA_UI_MOTION", motion)], window: true) {
        Ok(app) => { return app }
        Err(e) => { panic(e) }
    }
}

#main
async fun main() {
    var still = await open("reduced")
    await still.press(by.label("Send"))
    let end = await still.picture()
    let c1 = await still.close()
    var app = await open("full")
    let start = await app.picture()
    await app.press(by.label("Send"))
    await app.advance(60)
    let middle = await app.picture()
    print(f"on its way {middle != start && middle != end}")
    await app.advance(1200)
    print(f"arrived {await app.picture() == end}")
    let c2 = await app.close()
}
"""

IDLE = """import std.task as task
import std.fs as fs
import std.num as num
import std.process as process
from ui import Model, Context, Job, View, rectangle, options, run_with, MotionSetting

enum Msg { Move, Rest, Done }

struct App {
    right: bool,
    ticks: int64,
}

// The process's CPU time in clock ticks (user + system).
fun cpu_ticks() -> int64 {
    let Ok(s) = fs.read_to_string("/proc/self/stat") else {
        return -1
    }
    let fields = s[s.rfind(")").unwrap_or(0) + 2:].split(" ")
    return num.parse_int(fields[11]).unwrap_or(0) + num.parse_int(fields[12]).unwrap_or(0)
}

impl Model<Msg, ()> for App {
    fun update(var self, m: Msg, cx: Context<Msg, ()>) -> [Job] {
        match m {
            Move => {
                self.right = true
                return [cx.animate(.Linear(0.2)), cx.perform(async () => await task.sleep(500), (u: ()) => Msg.Rest)]
            }
            Rest => {
                self.ticks = cpu_ticks()
                return [cx.perform(async () => await task.sleep(1000), (u: ()) => Msg.Done)]
            }
            Done => {
                let n = cpu_ticks() - self.ticks
                print(if n <= 3 { "asleep" } else { f"{n} ticks" })
                process.exit(0)
            }
        }
        return []
    }

    fun body(self, cx: Context<Msg, ()>) -> View {
        return rectangle().frame(width: 50, height: 50).offset(x: if self.right { 100 } else { 0 })
    }
}

#main
async fun main() {
    match await run_with(App { right: false, ticks: 0i64 }, (), options().size(300, 100).motion(.Full), [Msg.Move]) {
        Ok(_) => { print("closed") }
        Err(e) => { print(f"{e}") }
    }
}
"""


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class WhetherItMoves(unittest.TestCase):
    def test_the_variable_then_the_program_then_the_window(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            binary = os.path.join(tmp, "prog")
            native_build(Program(write_program(tmp, SETTINGS)), binary)
            for said, answers in ((None, "reduced full reduced"), ("full", "full full full"),
                                  ("reduced", "reduced reduced reduced"), ("nonsense", "reduced full reduced")):
                with self.subTest(MYLA_UI_MOTION=said):
                    env = {k: v for k, v in os.environ.items() if k != "MYLA_UI_MOTION"}
                    if said is not None:
                        env["MYLA_UI_MOTION"] = said
                    argv, exe = run_argv(binary)
                    proc = subprocess.run(argv, executable=exe, capture_output=True, text=True, env=env)
                    self.assertEqual(proc.stdout.split(), answers.split(), proc.stderr)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(shutil.which("Xvfb"), "Xvfb isn't installed: a real window's frames need one")
@unittest.skipIf(TEST_TARGET or BUILD_TARGET == "x86_64-windows", "a window of the machine's own X11, timed: not under an emulator")
class InAWindow(unittest.TestCase):
    def setUp(self) -> None:
        display = xvfb_display()
        self.xvfb = subprocess.Popen(["Xvfb", f":{display}", "-screen", "0", "800x600x24", "-nolisten", "tcp", "-noreset"],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(self.xvfb.wait)
        self.addCleanup(self.xvfb.terminate)
        for _ in range(200):
            if os.path.exists(f"/tmp/.X11-unix/X{display}"):
                break
            time.sleep(0.05)
        else:
            self.skipTest("Xvfb didn't start")
        self.env = dict(os.environ, DISPLAY=f":{display}", XAUTHORITY="/nonexistent", MYLA_UI_ACCESSIBILITY="off")
        for name in ("MYLA_WINDOW", "MYLA_UI_MOTION"):
            self.env.pop(name, None)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name

    def run_program(self, source: str, *args: str) -> str:
        binary = os.path.join(self.tmp, "prog")
        native_build(Program(write_program(self.tmp, source)), binary)
        proc = subprocess.run([binary, *args], capture_output=True, text=True, env=self.env, timeout=120)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        return proc.stdout

    def test_a_picture_on_the_way(self) -> None:
        app = os.path.join(self.tmp, "ui_animation")
        native_build(Program(os.path.join(_REPO, "examples", "ui_animation.my")), app)
        self.assertEqual(self.run_program(WATCH, app), "on its way true\narrived true\n")

    def test_it_sleeps_once_it_has_arrived(self) -> None:
        self.assertEqual(self.run_program(IDLE), "asleep\n")


if __name__ == "__main__":
    unittest.main()
