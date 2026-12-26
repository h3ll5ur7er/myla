"""Burn tests: the big cell std.rt keeps (MYLA-2161, D752, D753).

A cell bigger than a chunk of the heap (16 MiB) is a mapping of its own. A
freed one of at most 64 MiB is kept, one per worker, for the next cell it
fits (at least what is asked for and at most twice that), so a program that
makes such a cell again and again doesn't pay for its pages each time. It goes
back to the system before anything else is mapped, so the peak is what it was,
and once a second has passed with nothing taking it, which the worker sees
when it waits. Measured in minor page faults (a page touched for the first
time) and in the resident memory /proc tells, without tasks and with them."""
import os
import subprocess
import tempfile
import unittest

from ._native import (BUILD_TARGET, CAN_BUILD_NATIVE, HOST_TARGET, SKIP_REASON, Program, linux_only, native_build,
                      run_argv, write_program)

PROGRAM = """import std.list as list
import std.num as num
import std.task as task
from std.fs import read_to_string
from std.process import args

// A line of /proc/self/status, in MB: `VmRSS`, what is resident now, or
// `VmHWM`, the most that ever was.
fun status_mb(key: str) -> int {
    let text = read_to_string("/proc/self/status").unwrap_or("")
    for line in text.split("\\n") {
        if line.starts_with(key) {
            for w in line.words() {
                match num.parse_int32(w) {
                    Ok(kb) => { return kb / 1024 }
                    Err(_) => {}
                }
            }
        }
    }
    return -1
}

// A cell of nearly `mb` MB, each of its pages written, freed at the end.
fun work(mb: int) -> int {
    let xs = list.filled(mb * 1048576 - 1024, 7u8)
    return xs[xs.len() / 2] as int
}

fun small_cells(mb: int) -> int {
    var kept: [str] = []
    for i in 0..mb * 1024 { kept.push("x".repeat(990 + i % 9)) }
    return kept.len()
}

async fun turns(n: int, mb: int) -> int {
    var sum = 0
    for _ in 0..n {
        sum += work(mb)
        await task.yield()
    }
    return sum
}

TASKS

#main
async fun main() {
    let ns = args()[2:].map((s) => num.parse_int32(s).unwrap_or(0))
    let mode = args()[1]
    if mode == "loop" {
        // ns[0] cells of ns[1] MB, ns[2] ms apart
        var sum = 0
        for _ in 0..ns[0] {
            sum += work(ns[1])
            if ns[2] > 0 { await task.sleep(ns[2]) }
        }
        print(sum)
    }
    if mode == "after" {
        // a cell of ns[0] MB freed: what is resident then, and ns[1] ms later
        let n = work(ns[0])
        let then = status_mb("VmRSS")
        await task.sleep(ns[1])
        print(f"{then} {status_mb("VmRSS")}")
    }
    if mode == "peak" {
        // big cells of each size in turn, then ns[0] MB of small ones
        for mb in ns[1:] { let n = work(mb) }
        let n = small_cells(ns[0])
        print(status_mb("VmHWM"))
    }
    if mode == "live" {
        // a cell of ns[1] MB freed, then one of ns[0] MB in use beside small
        // ones, a second passing
        let n = work(ns[1])
        let xs = list.filled(ns[0] * 1048576, 7u8)
        let then = status_mb("VmRSS")
        for _ in 0..3 { let k = small_cells(1) }
        await task.sleep(1200)
        var sum: int64 = 0
        for x in xs { sum += x as int64 }
        print(f"{then} {status_mb("VmRSS")} {sum}")
    }
    if mode == "trim" { await trim(ns[0]) }
    if mode == "first" { await first(ns[0]) }
    if mode == "tasks" { await tasks(ns[0], ns[1], ns[2]) }
}
"""

ALONE = """async fun tasks(k: int, n: int, mb: int) { print(0) }

async fun first(mb: int) { print(0) }

#allow(primitive)
async fun trim(mb: int) {
    print(work(mb))
    let then = status_mb("VmRSS")
    __heap_trim()
    print(f"{then} {status_mb("VmRSS")}")
}"""

# `k` tasks making `n` cells each: their page faults, what is resident once
# they ended and a second and a half later, and the peak. Every worker maps its
# first chunk of the heap before (`start`), so its pages aren't counted.
TASKS = """import std.fs as fs

// The program's minor page faults so far (the 10th word of /proc/self/stat).
fun faults() -> int {
    let words = read_to_string("/proc/self/stat").unwrap_or("").split(" ")
    return num.parse_int32(words[9]).unwrap_or(-1)
}

// One of `workers` tasks, each on a worker of its own: none ends or suspends
// until all have run (and made a file, which allocates).
fun arrive(dir: str, i: int, workers: int) -> int {
    let made = fs.write_to_file(f"{dir}/{i}", "").is_ok()
    while fs.list_dir(dir).expect("the files").len() < workers {}
    return if made { 1 } else { 0 }
}

async fun start(dir: str, workers: int) -> int {
    var jobs: [async () -> int] = []
    for i in 0..workers { jobs.push(async () => arrive(dir, i, workers)) }
    var n = 0
    for x in await task.all(jobs) { n += x }
    return n
}

// A cell of `mb` MB freed, then each of the workers' first chunk mapped (but
// this one's), then such a cell again: its faults, and what is resident before
// and after the chunks.
async fun first(mb: int) {
    let n = work(mb)
    let then = status_mb("VmRSS")
    let started = await start(args()[3], num.parse_int32(args()[4]).unwrap_or(0))
    let now = status_mb("VmRSS")
    let before = faults()
    print(n + work(mb))
    print(f"{faults() - before} {then} {now}")
}

// A cell of `mb` MB freed by each of the workers, which all hold one at once.
fun one_each(dir: str, i: int, workers: int, mb: int) -> int {
    let xs = list.filled(mb * 1048576 - 1024, 7u8)
    let n = arrive(dir, i, workers)
    return n * xs[xs.len() / 2] as int
}

#allow(primitive)
async fun trim(mb: int) {
    let (dir, workers) = (args()[3], num.parse_int32(args()[4]).unwrap_or(0))
    let started = await start(dir, workers)
    var fs: [async () -> int] = []
    for i in 0..workers { fs.push(async () => one_each(f"{dir}/cells", i, workers, mb)) }
    var sum = 0
    for x in await task.all(fs) { sum += x }
    print(sum)
    let then = status_mb("VmRSS")
    __heap_trim()
    print(f"{then} {status_mb("VmRSS")}")
}

async fun tasks(k: int, n: int, mb: int) {
    let started = await start(args()[5], num.parse_int32(args()[6]).unwrap_or(0))
    let before = faults()
    let fs: [async () -> int] = list.filled(k, async () => await turns(n, mb))
    var sum = 0
    for s in await task.all(fs) { sum += s }
    let made = faults() - before
    let then = status_mb("VmRSS")
    await task.sleep(1500)
    print(f"{sum} {made} {then} {status_mb("VmRSS")} {status_mb("VmHWM")}")
}"""

# Tasks with big cells of sizes around the rules' bounds, each with its own
# value in it, held over turns, handed to another task (which frees it on its
# worker) and looked through: a cell given to two at once, or read once it
# went back, shows.
MIXED = """import std.list as list
import std.num as num
import std.task as task
from std.process import args

const MB: int = 1048576

fun wrong(xs: [uint8], v: uint8) -> int {
    var n = 0
    var i = 0
    while i < xs.len() {
        if xs[i] != v { n += 1 }
        i += 4096
    }
    return n + if xs[xs.len() - 1] == v { 0 } else { 1 }
}

async fun maker(k: int, turns: int, out: task.Channel<(int, [uint8])>) -> int {
    let sizes = [12, 17, 24, 33, 40, 63, 64, 70, 9]
    var bad = 0
    for i in 0..turns {
        let v = (k * 31 + i * 7) % 251
        let mb = sizes[(k * 5 + i) % sizes.len()]
        let xs = list.filled(mb * MB - 100 * k, v as uint8)
        await task.yield()
        bad += wrong(xs, v as uint8)
        if i % 3 == 0 { let sent = await out.send((v, xs)) }
        if i % 7 == 6 { await task.sleep(3) }
    }
    return bad
}

async fun taker(source: task.Channel<(int, [uint8])>) -> int {
    var bad = 0
    while let Some((v, xs)) = await source.recv() {
        bad += wrong(xs, v as uint8)
        await task.yield()
        bad += wrong(xs, v as uint8)
    }
    return bad
}

async fun makers(turns: int, ch: task.Channel<(int, [uint8])>) -> int {
    var fs: [async () -> int] = []
    for k in 0..6 { fs.push(async () => await maker(k, turns, ch)) }
    var bad = 0
    for n in await task.all(fs) { bad += n }
    await ch.close()
    return bad
}

#main
async fun main() {
    let turns = num.parse_int32(args()[1]).unwrap_or(0)
    let ch: task.Channel<(int, [uint8])> = task.channel(2)
    async let a = taker(ch)
    async let b = taker(ch)
    let bad = await makers(turns, ch)
    let (x, y) = (await a, await b)
    print(f"{bad} {x} {y}")
}
"""

PAGES = 256    # of 4 KB, in a MB: the most faults a MB costs


def built(directory: str, name: str, source: str) -> str:
    binary = os.path.join(directory, name)
    native_build(Program(write_program(directory, source, name + ".my")), binary)
    return binary


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class Mixed(unittest.TestCase):
    def test_a_cell_is_one_owners(self):
        with tempfile.TemporaryDirectory() as tmp:
            argv, exe = run_argv(built(tmp, "mixed", MIXED), "mixed", ["20"])
            for workers in (1, 4, 16):
                with self.subTest(workers=workers):
                    p = subprocess.run(argv, executable=exe, capture_output=True, text=True, timeout=300,
                                       env=dict(os.environ, MYLA_THREADS=str(workers)))
                    self.assertEqual((p.stdout, p.stderr, p.returncode), ("0 0 0\n", "", 0))


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(BUILD_TARGET == HOST_TARGET, "counts this machine's page faults and memory")
@linux_only("/proc and the page faults of wait4")
class BigCells(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.binaries = {}
        for name, source in (("alone", PROGRAM.replace("TASKS", ALONE)), ("tasks", PROGRAM.replace("TASKS", TASKS))):
            cls.binaries[name] = built(cls.tmp.name, name, source)

    def run_mode(self, name: str, *args, workers: int = 1) -> tuple[list[int], int]:
        """(the numbers printed, the minor page faults)."""
        with tempfile.TemporaryFile() as out:
            p = subprocess.Popen([self.binaries[name], *map(str, args)], stdout=out,
                                 env=dict(os.environ, MYLA_THREADS=str(workers)))
            _, status, usage = os.wait4(p.pid, 0)
            p.returncode = os.waitstatus_to_exitcode(status)
            self.assertEqual(p.returncode, 0, (name, args))
            out.seek(0)
            return [int(w) for w in out.read().split()], usage.ru_minflt

    def faults_a_turn(self, name: str, mb: int, apart: int = 0, few: int = 2, many: int = 12) -> float:
        (a, x), (b, y) = (self.run_mode(name, "loop", n, mb, apart) for n in (few, many))
        self.assertEqual((a, b), ([7 * few], [7 * many]))
        return (y - x) / (many - few)

    def test_a_loop_of_big_cells_takes_the_freed_one(self):
        for name in self.binaries:
            # (12 MB round up to a chunk, a big cell too)
            for mb, apart in ((12, 0), (17, 0), (40, 0), (64, 0), (40, 20)):    # (the last a frame's pause between)
                with self.subTest(program=name, mb=mb, apart=apart):
                    self.assertLess(self.faults_a_turn(name, mb, apart), 300)

    def test_a_cell_over_the_cap_is_not_kept(self):
        for name in self.binaries:
            with self.subTest(program=name):
                if self.small_pages():
                    self.assertGreater(self.faults_a_turn(name, 80, many=6), 1000)
                (then, _), _ = self.run_mode(name, "after", 80, 0)
                self.assertLess(then, 20)

    def small_pages(self) -> bool:
        """Whether a big mapping isn't given huge pages, whose faults are few
        (the kernel may still map 16 KB at a fault)."""
        try:
            with open("/sys/kernel/mm/transparent_hugepage/enabled", encoding="ascii") as fh:
                return "[always]" not in fh.read()
        except OSError:
            return True

    def test_a_kept_cell_goes_back_after_a_second(self):
        for name in self.binaries:
            with self.subTest(program=name):
                (then, later), _ = self.run_mode(name, "after", 50, 1300)
                self.assertGreater(then, 49)      # kept
                self.assertLess(later, 20)        # and given back
                (_, later), _ = self.run_mode(name, "after", 50, 300)
                self.assertGreater(later, 49)     # not before its time

    def test_a_trim_gives_every_kept_cell_back(self):
        # `__heap_trim`, at once and whoever calls it (MYLA-2271)
        (total, then, later), _ = self.run_mode("alone", "trim", 50)
        self.assertEqual(total, 7)
        self.assertGreater(then, 49)
        self.assertLess(later, 20)
        for workers in (1, 4):
            with self.subTest(workers=workers), tempfile.TemporaryDirectory() as there:
                os.mkdir(os.path.join(there, "cells"))
                (total, then, later), _ = self.run_mode("tasks", "trim", 30, there, workers, workers=workers)
                self.assertEqual(total, 7 * workers)
                self.assertGreater(then, 29 * workers)      # each worker kept its own
                self.assertLess(later, 20)

    def test_the_peak_is_what_it_was(self):
        for name in self.binaries:
            for small, big, most in ((50, [60], 85), (1, [30, 60], 80), (1, [60, 20, 60], 80)):
                with self.subTest(program=name, small=small, big=big):
                    (peak,), _ = self.run_mode(name, "peak", small, *big)
                    self.assertLess(peak, most)

    def test_a_much_smaller_cell_does_not_take_it(self):
        # (it would hold the big one's memory for as long as it lives)
        for name in self.binaries:
            with self.subTest(program=name):
                (then, later, total), _ = self.run_mode(name, "live", 20, 60)
                self.assertEqual(total, 7 * 20 * 1048576)
                self.assertLess(max(then, later), 40)
                self.assertGreater(min(then, later), 19)    # in use: not given back

    def run_tasks(self, k: int, n: int, mb: int, workers: int) -> tuple[int, int, int, int]:
        """`k` tasks making `n` cells of `mb` MB each: (the faults of it, the
        MB resident after, a second and a half later, and at the peak)."""
        with tempfile.TemporaryDirectory() as there:
            (total, *rest), _ = self.run_mode("tasks", "tasks", k, n, mb, there, workers, workers=workers)
            self.assertEqual((total, len(os.listdir(there))), (7 * k * n, workers))
            return tuple(rest)

    def test_a_worker_takes_what_another_kept(self):
        # one task, resumed by whichever worker is free: its cell is made
        # once, not kept by each of them
        faults, _, _, peak = self.run_tasks(1, 60, 40, workers=4)
        self.assertLess(peak, 60)
        self.assertLess(faults, 40 * PAGES + 1000)

    def test_a_workers_first_chunk_gives_nothing_back(self):
        # tasks whose workers run their first frames while another keeps a
        # cell: each of them gave it back for its first chunk, so one task's
        # cell was mapped up to four times on four workers (D755)
        with tempfile.TemporaryDirectory() as there:
            (total, faults, then, now), _ = self.run_mode("tasks", "first", 40, there, 4, workers=4)
            self.assertEqual((total, len(os.listdir(there))), (14, 4))
            self.assertGreater(min(then, now), 39)
            self.assertLess(faults, 300)      # taken, not mapped

    def test_each_worker_keeps_one(self):
        for workers in (1, 4, 16):
            with self.subTest(workers=workers):
                k, n, mb = 8, 20, 20
                faults, _, later, _ = self.run_tasks(k, n, mb, workers)
                # each worker's first, and those that meet while one is being
                # taken (each of the 160 cells', without a kept one)
                self.assertLess(faults, (min(workers, k) + 4) * mb * PAGES + 1000)
                self.assertLess(later, 20 + workers)    # all given back, a parked worker's too


if __name__ == "__main__":
    unittest.main()
