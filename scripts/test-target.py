#!/usr/bin/env python3
"""test-target.py TARGET [MODULE...] — run the burn suites for another target
(MYLA-268): the programs are built with `--target TARGET` and run under
qemu-aarch64 (aarch64-linux), Node (wasm32-wasi) or Wine (x86_64-windows,
MYLA-702), and the tests that target is excused from are skipped with their
reason. Which suites run, and the exceptions, are in tests/burn/_targets.py.
`host` runs every suite of tests/burn for the machine itself, as
`scripts/test.sh` does but in parallel and each within its limit (MYLA-926:
CI's native aarch64 runner).

Each suite runs in its own process, as many at once as there are CPUs
(`-j N` to change), and is stopped after `--limit` seconds (a program hung
under an emulator then fails its suite, with the test it was in, instead of
holding the run until CI cancels it with nothing said); each suite's result
is printed as it ends, with the processor time it used, the figures it
measured (`_tools.log_figures`, MYLA-2131), failures' logs, the slowest tests
and the summary at the end (scripts/ci_times.py reads them from CI's logs,
MYLA-2050). Exits 1 if any suite failed."""
from __future__ import annotations

import argparse
import atexit
import concurrent.futures
import glob
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tests.burn import _native, _targets, _tools, _weights  # noqa: E402


def _excused(suite: unittest.TestSuite) -> unittest.TestSuite:
    """`suite` with every test its target is excused from replaced by a skip."""
    out = unittest.TestSuite()
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            out.addTest(_excused(test))
            continue
        why = _targets.excuse_for(test.id())
        if why:
            setattr(test, test._testMethodName, unittest.skip(f"{_targets.target()}: {why}")(
                getattr(test, test._testMethodName)))
        out.addTest(test)
    return out


# What each target's runs need besides the host's `as` and `ld` (the
# compiler is built natively): with none of them every suite would skip and
# the summary still say they passed (MYLA-297).
TOOLS = {
    "aarch64-linux": ["clang", "ld.lld", "qemu-aarch64"],
    "wasm32-wasi": ["clang", "wasm-ld", "node"],
    "x86_64-windows": ["clang", "llvm-dlltool", "lld-link"],
}


def missing_tools(target: str) -> list[str]:
    """The tools `target`'s runs need that aren't on PATH (Wine for Windows'
    wherever `_native.wine` finds it)."""
    # (the machine's own tools for `host`: as and ld, or Windows' LLVM tools)
    base = _native._HOST_TOOLS if target == "host" else ["as", "ld"]
    missing = [t for t in [*base, *TOOLS.get(target, [])] if shutil.which(t) is None]
    if target == "x86_64-windows" and not _native.wine():
        missing.append("wine")
    return missing


def prepare_wine() -> None:
    """Wine as Windows' emulator (D213): its command in MYLA_EMULATOR, which
    `myla test --target` and the suites' runs read, its quiet defaults, its
    prefix, and its server and services started here, before the suites
    start their programs at once (`_native.wine_env`). The server is kept
    for the whole run (`-p`), not started again for a program after each
    pause (a hello world started in 0.37 s without it, 0.1 s with it,
    2026-11-15 at 31639e8), and stopped at the end."""
    server = _native.wine_server()
    if server:
        _native.wine_env(persist="")
        atexit.register(subprocess.run, [server, "-k"], capture_output=True)
    else:
        _native.wine_env()
    # (behind `_wine_run.py`, which ends with the program, whatever
    # Wine's services still hold, MYLA-759)
    wine = _native.wine_run()
    if wine and not os.environ.get("MYLA_EMULATOR"):
        os.environ["MYLA_EMULATOR"] = " ".join(wine)


def stop_tree(proc: subprocess.Popen) -> None:
    """`proc` and everything it started stopped: its process group's SIGKILL,
    or on Windows `taskkill /F /T`, which ends the tree."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
    else:
        os.killpg(proc.pid, signal.SIGKILL)


class TimedResult(unittest.TextTestResult):
    """Keeps each test's seconds. What passes between two tests (a class's or
    module's set-up) is the next test's, under the name `(set-up before) …`.
    And which tests started, for the record of what ran."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.times: list[tuple[str, float]] = []
        self.started: list[str] = []
        self._mark = time.monotonic()

    def _lap(self, name: str) -> None:
        now = time.monotonic()
        self.times.append((name, now - self._mark))
        self._mark = now

    def startTest(self, test):
        self._lap("(set-up before) " + test.id())
        self.started.append(test.id())
        super().startTest(test)

    def stopTest(self, test):
        super().stopTest(test)
        self._lap(test.id())


def _tests(suite: unittest.TestSuite) -> list[str]:
    return [i for t in suite for i in (_tests(t) if isinstance(t, unittest.TestSuite) else [t.id()])]


def what_ran(every: list[str], started: list[str], skipped: list[tuple[str, str]]) -> dict:
    """Of the tests `every`, by the ids and reasons unittest gives: `ran`,
    those that started and weren't skipped; `skipped`, the others, each with
    its reason; and `parts`, those that ran and skipped a part (a `subTest`),
    each with how many and the first's reason."""
    whole = {i: why for i, why in skipped if i in every}
    for i, why in skipped:
        if i.startswith("setUpClass ("):    # (none of its tests starts)
            whole |= {t: why for t in every if t.startswith(i[len("setUpClass ("):-1] + ".")}
    parts: dict[str, list] = {}
    for i, why in skipped:
        t = i.partition(" ")[0]
        if t != i and t in started:
            parts.setdefault(t, [0, why])[0] += 1
    ran = [t for t in every if t in started and t not in whole]
    return {"ran": ran, "skipped": {t: whole.get(t, "it never started") for t in every if t not in ran}, "parts": parts}


def run_one(module: str, report_to: str | None = None) -> int:
    """Run one suite in this process (the target is in MYLA_TEST_TARGET);
    `report_to`: a file for its tests' seconds and its processor time."""
    suite = _excused(unittest.defaultTestLoader.loadTestsFromName(module))
    # each test named as it starts: a suite stopped at its limit says which
    every = _tests(suite)    # (a suite that ran has let go of its tests)
    result = unittest.TextTestRunner(verbosity=2, resultclass=TimedResult).run(suite)
    if report_to:
        t = os.times()    # (Windows has no time of the children: this process's alone)
        with open(report_to, "w", encoding="utf-8") as fh:
            json.dump({"cpu": t.user + t.system + t.children_user + t.children_system, "tests": result.times,
                       **what_ran(every, result.started, [(t.id(), why) for t, why in result.skipped])}, fh)
    return 0 if result.wasSuccessful() else 1


# Suites whose tests bound elapsed time (a server's time limits, the reactor's
# scaling): run alone, after the suites that run side by side.
QUIET = {"tests.burn.test_http", "tests.burn.test_reactor_scaling"}


# How many suites run side by side on CI's runners, for a shard's length
SIDE_BY_SIDE = 4

# About how many seconds the suites take (tests/burn/_weights.py), here
WEIGHTS = _weights.on(_native.HOST_TARGET)


def weight(module: str) -> int:
    """About how many seconds a suite takes."""
    return WEIGHTS.get(module.removeprefix("tests.burn."), _weights.DEFAULT)


def longest_first(modules: list[str]) -> list[str]:
    """The order the suites start in: a long suite started last keeps the
    whole run waiting for it alone (test_wasm did, for 14 of the 70 minutes
    of CI's aarch64 job, MYLA-2053)."""
    return sorted(modules, key=lambda m: (-weight(m), m))


def shard_of(text: str) -> tuple[int, int]:
    """`2/3`: the second of three shards."""
    k, _, n = text.partition("/")
    if not (k.isdigit() and n.isdigit() and 1 <= int(k) <= int(n)):
        raise argparse.ArgumentTypeError(f"{text!r} is no shard K/N (1/3, 2/3 or 3/3 of three)")
    return int(k), int(n)


def length(modules: list[str]) -> float:
    """About how many seconds a shard of these suites takes: four side by
    side, which is no less than the longest of them, then the QUIET ones."""
    beside = [weight(m) for m in modules if m not in QUIET]
    return max(sum(beside) / SIDE_BY_SIDE, max(beside, default=0)) + sum(weight(m) for m in modules if m in QUIET)


def shard(modules: list[str], k: int, n: int) -> list[str]:
    """The `k`th of `n` parts of the suites (from 1), about as long as each
    other: each suite, the QUIET ones and then the longest first, goes to the
    part that is the shortest with it, so that every job of a run finds the
    same split."""
    parts: list[list[str]] = [[] for _ in range(n)]
    for m in sorted(modules, key=lambda m: (m not in QUIET, -weight(m), m)):
        # (of parts as long, the one with the least work)
        min(parts, key=lambda p: (length([*p, m]), sum(map(weight, p)))).append(m)
    return parts[k - 1]


def main() -> int:
    # the suites' logs are UTF-8; a console in another code page (Windows'
    # cp1252) must not end the run before it prints them (MYLA-926)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("target", choices=[*_targets.TARGETS, "host"])
    ap.add_argument("modules", nargs="*",
                    help="suites (default: all of tests/burn/_targets.py SUITES; for host, every tests/burn/test_*.py)")
    ap.add_argument("-j", type=int, default=os.cpu_count() or 1, help="suites run at once")
    # The longest suite, test_selfhost_codegen on x86_64-windows, took 609 s
    # in CI (2026-11-18, 04d8956); once, on 4c91ba2, it was still running at
    # the job's 75 minutes.
    ap.add_argument("--limit", type=int, default=1500, help="seconds a suite may run (default 1500)")
    ap.add_argument("--shard", type=shard_of, metavar="K/N",
                    help="only the Kth of N parts of the suites, about as long as each other (MYLA-2054)")
    ap.add_argument("--shorter", type=int, metavar="SECONDS",
                    help="only the suites that take less than this on CI's machine of this kind (scripts/test.sh fast)")
    ap.add_argument("--slowest", type=int, default=40, help="how many of the slowest tests to list (default 40)")
    ap.add_argument("--record", metavar="FILE",
                    help="write there which tests ran and which were skipped, for scripts/ci_ran.py (MYLA-2558)")
    ap.add_argument("--one", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--report-to", help=argparse.SUPPRESS)
    args = ap.parse_intermixed_args()
    if args.target == "host":
        os.environ.pop("MYLA_TEST_TARGET", None)
    else:
        os.environ["MYLA_TEST_TARGET"] = args.target
    os.chdir(ROOT)
    if args.one:
        return run_one(args.modules[0], args.report_to)
    missing = missing_tools(args.target)
    if args.target == "x86_64-windows":
        prepare_wine()
    if missing:
        msg = f"{args.target}: missing {', '.join(missing)}: the suites would skip"
        if os.environ.get("MYLA_REQUIRE_TARGETS"):
            print(msg, file=sys.stderr)
            return 1
        print(f"warning: {msg}", file=sys.stderr)
    every = sorted("tests.burn." + os.path.basename(f)[:-3]
                   for f in glob.glob(os.path.join(ROOT, "tests", "burn", "test_*.py")))
    modules = ([m if m.startswith("tests.") else "tests.burn." + m for m in args.modules]
               or (every if args.target == "host" else _targets.SUITES))
    if args.shorter:
        every_one = len(modules)
        modules = [m for m in modules if weight(m) < args.shorter]
        print(f"{len(modules)} of {every_one} suites, those under {args.shorter} s", flush=True)
    if args.shard:
        modules = shard(modules, *args.shard)
        print(f"shard {args.shard[0]} of {args.shard[1]}: {len(modules)} suites", flush=True)
    modules = longest_first(modules)

    reports = tempfile.TemporaryDirectory(prefix="myla-test-times-")
    tests: list[tuple[str, float]] = []      # every suite's tests and their seconds
    record = {"machine": _native.HOST_TARGET if args.target == "host" else args.target, "ran": [], "skipped": {}, "parts": {}}

    def run(module: str) -> tuple[str, int, float, float | None, str]:
        start = time.monotonic()
        report_to = os.path.join(reports.name, module + ".json")
        with tempfile.TemporaryFile("w+", encoding="utf-8", errors="replace") as log:
            # its own process group, so that its programs stop with it (on
            # Windows a new group, its tree ended by taskkill, MYLA-926)
            group = ({"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt"
                     else {"start_new_session": True})
            proc = subprocess.Popen([sys.executable, os.path.abspath(__file__), args.target, module, "--one",
                                     "--report-to", report_to],
                                    stdout=log, stderr=subprocess.STDOUT, **group)
            try:
                code = proc.wait(timeout=args.limit)
                note = ""
            except subprocess.TimeoutExpired:
                stop_tree(proc)
                proc.wait()
                code = 1
                note = f"\nSTOPPED after its {args.limit} s (--limit): the test above it was still running"
            secs = time.monotonic() - start
            log.seek(0)
            cpu = None
            if os.path.exists(report_to):    # (a suite that was stopped or crashed wrote none)
                with open(report_to, encoding="utf-8") as fh:
                    times = json.load(fh)
                cpu = times["cpu"]
                tests.extend(times["tests"])
                record["ran"] += times["ran"]
                record["skipped"] |= times["skipped"]
                record["parts"] |= times["parts"]
            return module, code, secs, cpu, log.read() + note

    failed = []

    def report(result: tuple[str, int, float, float | None, str]) -> None:
        module, code, secs, cpu, log = result
        spent = "" if cpu is None or os.name == "nt" else f", {cpu:.0f} s CPU"
        tail = log.strip().splitlines()[-1] if log.strip() else ""
        print(f"{'ok  ' if code == 0 else 'FAIL'} {module} ({secs:.0f} s{spent}) {tail}", flush=True)
        if code:
            failed.append((module, log))    # (shown whole below, its figures too)
            return
        for line in log.splitlines():
            if line.startswith(_tools.FIGURES):
                print(line, flush=True)

    # The suites that assert wall-clock bounds run after the others, one at a
    # time, when several suites run at once: beside a suite that keeps every
    # CPU busy (test_genbeya_lite builds and paints for minutes) a server's
    # keeper got so little time that 300 connections due within 4.5 s were
    # closed in 12.4 (MYLA-863, CI's Windows runner, 2026-12-04). Their bounds
    # are unchanged.
    quiet = [m for m in modules if m in QUIET] if args.j > 1 and len(modules) > 1 else []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.j)) as pool:
        for future in concurrent.futures.as_completed([pool.submit(run, m) for m in modules if m not in quiet]):
            report(future.result())
    for m in quiet:
        report(run(m))
    for module, log in failed:
        print(f"\n===== {module} =====\n{log}")
    if args.record:
        os.makedirs(os.path.dirname(os.path.abspath(args.record)), exist_ok=True)
        with open(args.record, "w", encoding="utf-8") as fh:
            json.dump(record, fh, indent=1, sort_keys=True)
    if args.slowest:
        print(f"\nThe slowest {args.slowest} tests, in seconds as they ran beside the others:")
        for name, secs in sorted(tests, key=lambda t: -t[1])[:args.slowest]:
            print(f"slow {secs:7.1f} {name}")
    print(f"\n{args.target}: {len(modules) - len(failed)} of {len(modules)} suites passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
