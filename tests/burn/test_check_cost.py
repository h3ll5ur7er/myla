"""What a hello world's `myla check` and `myla interp` cost, in instructions
(D258, MYLA-793): an implicit module costs every program its share, as
std.float's 4.6 M instructions did unnoticed (22 percent of a check,
MYLA-552's and MYLA-608's follow-up). The bounds have headroom over the
count measured; an implicit module added, or a start-up made dearer by as
much, goes past them.

Instructions are counted, not timed, so that a loaded machine doesn't
matter: by valgrind's callgrind where it is installed, else by `perf stat`
(user space), else the test is skipped."""
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

from ._tools import log_figures, selfhost_tool

HELLO = 'fun main() {\n    print("hello")\n}\n'

# The counts of 2026-12-31 (f3ecd6d8), with the library the tools carry: `check`
# 22,869,408 and `interp` 24,154,299, by callgrind. (On 2026-11-18, with
# std.float loaded only where a float method may be called, D258: 21,358,782 and
# 22,964,527; before that 25,494,608 and 28,859,804.) The tools ask no processor
# what it can do, and callgrind counts the program's own instructions, so with
# the environment of `instructions` the count is the machine's no more, but the
# compiler's: the bounds can be close, 5 percent over it. An implicit module of
# std.float's size is about 18 percent. A change that goes past one says in its
# commit what the instructions are for, and one that makes the start cheaper
# lowers it, so that they keep guarding (MYLA-2516). Each run logs the counts.
BOUNDS = {"check": 24_000_000, "interp": 25_300_000}


def counter() -> str:
    """"valgrind", "perf", or "" where neither counts here."""
    if shutil.which("valgrind"):
        proc = subprocess.run(["valgrind", "--tool=callgrind", "--callgrind-out-file=/dev/null", "true"],
                              capture_output=True, text=True)
        if proc.returncode == 0 and "Collected" in proc.stderr:
            return "valgrind"
    if shutil.which("perf"):
        proc = subprocess.run(["perf", "stat", "-x,", "-e", "instructions:u", "true"], capture_output=True, text=True)
        if proc.returncode == 0 and re.search(r"^\d+,", proc.stderr, re.M):
            return "perf"
    return ""


COUNTER = counter()


def instructions(argv: list[str], cwd: str, stdin: int | None = None) -> int:
    """The instructions `argv` runs, as COUNTER counts them, in an
    environment that is the same on every machine."""
    env = {"PATH": os.environ["PATH"], "MYLA_THREADS": "1"}
    if COUNTER == "valgrind":
        proc = subprocess.run(["valgrind", "--tool=callgrind", "--callgrind-out-file=/dev/null", *argv],
                              capture_output=True, text=True, cwd=cwd, env=env, stdin=stdin, timeout=600)
        m = re.search(r"Collected : (\d+)", proc.stderr)
    else:
        proc = subprocess.run(["perf", "stat", "-x,", "-e", "instructions:u", *argv],
                              capture_output=True, text=True, cwd=cwd, env=env, stdin=stdin, timeout=600)
        m = re.search(r"^(\d+),", proc.stderr, re.M)
    if proc.returncode != 0 or not m:
        raise AssertionError(f"{' '.join(argv)} under {COUNTER} failed:\n{proc.stdout[-1000:]}{proc.stderr[-2000:]}")
    return int(m.group(1))


@unittest.skipUnless(COUNTER, "no instruction counter (valgrind or perf) here")
class HelloWorldCost(unittest.TestCase):
    def test_the_count_does_not_depend_on_the_caller_s_environment(self) -> None:
        # the start reads every variable: 200 more were 20,000 instructions,
        # and one machine's count another's by 0.4 % (MYLA-2516)
        myla = selfhost_tool("main")
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            with open(os.path.join(tmp, "hello.my"), "w", encoding="utf-8") as fh:
                fh.write(HELLO)
            here = instructions([myla, "check", "hello.my"], tmp)
            with mock.patch.dict(os.environ, {f"MYLA_COST_{k}": "x" * 100 for k in range(200)}):
                self.assertEqual(instructions([myla, "check", "hello.my"], tmp), here)

    def test_check_and_run_stay_within_their_bounds(self) -> None:
        myla = selfhost_tool("main")
        # (a short path on every machine: 200 characters more are 0.4 % more)
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            with open(os.path.join(tmp, "hello.my"), "w", encoding="utf-8") as fh:
                fh.write(HELLO)
            for cmd, bound in BOUNDS.items():
                with self.subTest(cmd=cmd):
                    n = instructions([myla, cmd, "hello.my"], tmp)
                    log_figures(f"`myla {cmd}` of a hello world: {n:,} instructions, bound {bound:,}")
                    self.assertLessEqual(n, bound, f"`myla {cmd}` of a hello world ran {n:,} instructions "
                                         f"(bound {bound:,}, by {COUNTER}): did a module become implicit, "
                                         "or the start dearer? (D258)")


# A modest scene painted under the interpreter (MYLA-1225): a clear through a
# clip, an opaque fill, two scrolls and a small shadow on a 400 by 300
# canvas. std.draw moves rows with `list.copy_within`, which the interpreter
# does on the host; when that copied the whole list at each call (the list
# shared with a copy the host kept), each row cost the canvas's 480,000
# elements and genbeya_lite's interpreted headless run went from 177 s to
# past 30 minutes, while the small benchmarks stayed fast. 3,545,357,188
# instructions by callgrind on 2026-12-05 (most of it loading and checking
# std.draw); that copying would more than double it. The bound is about 15
# percent over the count.
SCENE = """import std.draw as draw
import std.image as image
from std.draw import Paint

fun main() {
    var c = draw.blank(400, 300, image.rgb(240u8, 240u8, 240u8))
    c.save()
    c.clip_to(image.rect(10, 10, 380, 280))
    c.clear(image.rgb(250u8, 250u8, 250u8))
    c.restore()
    c.fill_rect(20.0f32, 20.0f32, 300.0f32, 200.0f32, Paint.Solid(image.rgb(10u8, 132u8, 255u8)))
    c.scroll(image.rect(0, 0, 400, 300), 0, 12)
    c.scroll(image.rect(0, 0, 400, 300), -8, 0)
    c.shadow(draw.rounded_rect(40.0f32, 40.0f32, 60.0f32, 40.0f32, 6.0f32), 2.0f32, 0.0f32, 2.0f32, image.rgba(0u8, 0u8, 0u8, 51u8))
    print(c.image.data[(150 * 400 + 200) * 4] as int)
}
"""
SCENE_BOUND = 4_100_000_000


@unittest.skipUnless(COUNTER, "no instruction counter (valgrind or perf) here")
class InterpretedPaintCost(unittest.TestCase):
    def test_a_scene_painted_interpreted_stays_within_its_bound(self) -> None:
        myla = selfhost_tool("main")
        lib = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, os.pardir, "lib")
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            with open(os.path.join(tmp, "scene.my"), "w", encoding="utf-8") as fh:
                fh.write(SCENE)
            n = instructions([myla, "interp", "scene.my", "--stdlib", os.path.abspath(lib)], tmp)
        log_figures(f"an interpreted paint of a scene: {n:,} instructions, bound {SCENE_BOUND:,}")
        self.assertLessEqual(n, SCENE_BOUND, f"an interpreted paint of 400 by 300 pixels ran {n:,} instructions "
                             f"(bound {SCENE_BOUND:,}, by {COUNTER}): does a std.draw row operation copy the "
                             "canvas under the interpreter? (MYLA-1225)")


if __name__ == "__main__":
    unittest.main()
