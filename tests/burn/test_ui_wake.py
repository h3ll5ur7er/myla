"""Burn test: lib/ui's loop sleeps until a window event or a post to its
inbox (MYLA-1190), on a real window (X11 under `Xvfb`; skipped, saying
so, where it isn't installed).

- A sender posting from outside any job (a task beside the run, as an
  actor's own news would) is seen at once: the model prints how long the
  message took, then a tiny X client sends the close.
- While a job runs and nothing else happens, the loop doesn't turn: the
  model counts the frames painted while a 600 ms job runs, and the process's
  CPU time over that stretch is near zero (before MYLA-1190 the loop asked
  for a frame every sixtieth of a second while a job ran).
- While a field's caret blinks and nothing else moves, the loop sleeps from
  blink to blink (MYLA-1281)."""
from __future__ import annotations

import os
import queue
import shutil
import subprocess
import tempfile
import threading
import time
import unittest

from ._native import CAN_BUILD_NATIVE, SKIP_REASON, BUILD_TARGET, Program, native_build, write_program
from .test_window import _X, xvfb_display

PROGRAM = """import std.task as task
import std.time as time
import std.fs as fs
import std.num as num
import std.window as window
from ui.app import Model, Context, Job, Sender, job, run_on, options
from ui.view import View, text

#derive(Eq)
enum Msg { Hello, Ping(int64), Slow, SlowDone }

struct Deps {
    senders: task.Channel<Sender<int64>>,
}

struct App {
    pings: int,
    slow_from: int64,
    ticks: int64,
}

// The process's CPU time in clock ticks (user + system).
fun cpu_ticks() -> int64 {
    let Ok(s) = fs.read_to_string("/proc/self/stat") else {
        return -1
    }
    let rest = s[s.rfind(")").unwrap_or(0) + 2:]
    let fields = rest.split(" ")
    return num.parse_int(fields[11]).unwrap_or(0) + num.parse_int(fields[12]).unwrap_or(0)
}

impl Model<Msg, Deps> for App {
    fun update(var self, msg: Msg, cx: Context<Msg, Deps>) -> [Job] {
        match msg {
            Hello => {
                // a sender handed out of the run, to a task beside it
                let s = cx.sender<int64>(Msg.Ping)
                let out = cx.deps.senders
                return [job(async () => {
                    let r = await out.send(s)
                })]
            }
            Ping(t0) => {
                self.pings += 1
                print(f"ping {self.pings} seen at once: {time.now_ms() - t0 < 100}")
                if self.pings == 2 {
                    self.slow_from = time.now_ms()
                    self.ticks = cpu_ticks()
                    return [cx.perform(async () => { await task.sleep(600) }, (u: ()) => Msg.SlowDone)]
                }
            }
            Slow => {}
            SlowDone => {
                let ms = time.now_ms() - self.slow_from
                let ticks = cpu_ticks() - self.ticks
                print(f"a 600 ms job: seen at its end {ms >= 600 && ms < 700}, idle meanwhile {ticks <= 3}")
                if ticks > 3 || ms >= 700 {
                    print(f"  ({ms} ms, {ticks} ticks)")
                }
            }
        }
        return []
    }

    fun body(self, cx: Context<Msg, Deps>) -> View {
        return text(f"{self.pings}")
    }
}

// Beside the run: two pings, the first 200 ms after the sender came, the
// second 200 ms later, with no job running.
async fun pinger(senders: task.Channel<Sender<int64>>) {
    let Some(s) = await senders.recv() else {
        return
    }
    for i in 0..2 {
        await task.sleep(200)
        await s.post(time.now_ms())
    }
}

#main
async fun main() {
    var w = match window.open("wake", 64, 32) {
        Ok(w) => w
        Err(e) => {
            print(f"{e}")
            return
        }
    }
    print(f"ready {w.id()}")
    let senders: task.Channel<Sender<int64>> = task.unbounded()
    async let p = pinger(senders)
    let (end, _) = await run_on(App { pings: 0, slow_from: 0, ticks: 0 }, Deps { senders: senders }, options(), [Msg.Hello], w)
    await p
    print(f"closed after {end.pings} pings")
}
"""


CARET = """import std.task as task
import std.fs as fs
import std.num as num
import std.process as process
from ui import Model, Context, Job, View, text_field, constant, options, run_with, progress_indeterminate, vstack

enum Msg { Settled, Done }

struct App { waits: int64, ticks: int64, blinks: bool }

// The times the process's threads gave up the CPU to wait, and its CPU time.
fun costs() -> (int64, int64) {
    var waits = 0i64
    for t in fs.list_dir("/proc/self/task").unwrap_or([]) {
        for l in fs.read_to_string(f"/proc/self/task/{t}/status").unwrap_or("").lines() {
            if l.starts_with("voluntary_ctxt_switches:") {
                waits += num.parse_int(l[24:].trim()).unwrap_or(0)
            }
        }
    }
    let s = fs.read_to_string("/proc/self/stat").unwrap_or("")
    let fields = s[s.rfind(")").unwrap_or(0) + 2:].split(" ")
    return (waits, num.parse_int(fields[11]).unwrap_or(0) + num.parse_int(fields[12]).unwrap_or(0))
}

impl Model<Msg, ()> for App {
    fun update(var self, m: Msg, cx: Context<Msg, ()>) -> [Job] {
        match m {
            Settled => {
                let (w, t) = costs()
                self.waits = w
                self.ticks = t
                return [cx.perform(async () => await task.sleep(2120), (u: ()) => Msg.Done)]
            }
            Done => {
                let (w, t) = costs()
                print(f"{w - self.waits} waits, {t - self.ticks} ticks")
                process.exit(0)
            }
        }
        return []
    }

    fun body(self, cx: Context<Msg, ()>) -> View {
        return if self.blinks { text_field("Name", constant("Ada")).focused(constant(true)) } else { progress_indeterminate() }
    }
}

#main
async fun main() {
    let blinks = process.args().len() == 1
    match await run_with(App { waits: 0i64, ticks: 0i64, blinks: blinks }, (), options().size(300, 100), [Msg.Settled]) {
        Ok(_) => { print("closed") }
        Err(e) => { print(f"{e}") }
    }
}
"""


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(shutil.which("Xvfb"), "Xvfb isn't installed: the loop's waits need a real window")
@unittest.skipIf(BUILD_TARGET in ("wasm32-wasi", "x86_64-windows"), "Linux's X11: DISPLAY means nothing to Windows' or wasm32's programs")
class UiLoopWakes(unittest.TestCase):
    def setUp(self) -> None:
        self.display = xvfb_display()
        xvfb = subprocess.Popen(["Xvfb", f":{self.display}", "-screen", "0", "320x240x24", "-nolisten", "tcp", "-noreset"],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(xvfb.wait, 10)
        self.addCleanup(xvfb.terminate)
        for _ in range(200):
            if os.path.exists(f"/tmp/.X11-unix/X{self.display}"):
                break
            time.sleep(0.05)
        else:
            self.skipTest("Xvfb didn't start")
        # (no AT-SPI bridge: a test never reaches the desktop's session
        # bus, MYLA-1585)
        self.env = dict(os.environ, DISPLAY=f":{self.display}", XAUTHORITY="/nonexistent", MYLA_UI_ACCESSIBILITY="off",
                        MYLA_UI_INPUT_METHOD="off")
        self.env.pop("MYLA_WINDOW", None)

    def test_a_sender_outside_any_job_is_seen_at_once_and_a_running_job_costs_no_turns(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, PROGRAM)
            binary = os.path.join(tmp, "prog")
            native_build(Program(path), binary)
            proc = subprocess.Popen([binary], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=self.env)
            lines: list[str] = []
            got: queue.Queue[str] = queue.Queue()
            try:
                ready = proc.stdout.readline()
                if not ready.startswith("ready "):
                    proc.kill()
                    self.fail(ready + proc.stdout.read() + proc.stderr.read())
                wid = int(ready.split()[1])
                reader = threading.Thread(target=lambda: [got.put(l) for l in proc.stdout], daemon=True)
                reader.start()
                # the pings and the job's end, or 5 s: then the close
                deadline = time.monotonic() + 5
                while len(lines) < 3 and time.monotonic() < deadline:
                    try:
                        line = got.get(timeout=0.1)
                    except queue.Empty:
                        continue
                    if line.startswith("  (") and lines:
                        lines[-1] += line
                    else:
                        lines.append(line)
                x = _X(self.display)
                protocols, delete = x.atom("WM_PROTOCOLS"), x.atom("WM_DELETE_WINDOW")
                x.send(wid, 0, x.struct.pack("<BBHII5I", 33, 32, 0, wid, protocols, delete, 0, 0, 0, 0))
                x.sync()
                x.s.close()
                proc.wait(30)
                reader.join(10)
                err = proc.stderr.read()
                while not got.empty():
                    lines.append(got.get())
            finally:
                proc.kill()
                proc.stdout.close()
                proc.stderr.close()
        self.assertEqual(("".join(lines), err, proc.returncode),
                         ("ping 1 seen at once: true\nping 2 seen at once: true\n"
                          "a 600 ms job: seen at its end true, idle meanwhile true\nclosed after 2 pings\n", "", 0))

    def test_a_blinking_caret_wakes_the_loop_only_when_it_blinks(self):
        """The waits (voluntary context switches, of every thread) in 2.1 s
        with a focused field, four blinks: 380 when the loop asked for a
        frame sixty times a second meanwhile, about 40 since MYLA-1281. A
        busy bar still gets its sixty frames."""
        with tempfile.TemporaryDirectory() as tmp:
            binary = os.path.join(tmp, "prog")
            native_build(Program(write_program(tmp, CARET)), binary)
            waits = {}
            for args in ((), ("bar",)):
                proc = subprocess.run([binary, *args], capture_output=True, text=True, env=self.env, timeout=60)
                self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                waits[args] = int(proc.stdout.split()[0])
        self.assertLess(waits[()], 120)
        self.assertGreater(waits[("bar",)], 200)


if __name__ == "__main__":
    unittest.main()
