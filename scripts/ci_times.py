#!/usr/bin/env python3
"""ci_times.py [RUN...]: where CI's time goes (MYLA-2050), read from GitHub.

For each run of .github/workflows/ci.yml (ids, or with none the newest
finished runs, `--last N`): the wall clock, the runner minutes, and per job
the wait for a runner, the set-up (checkout, packages, caches), the bootstrap,
the tests and when it ended. With `--suites`, each burn job's suites from its
log (scripts/test-target.py's lines): when each ran, for how long, and how
much of the job's four processors the schedule used. With `--shards N`, what
each burn job, its shards' suites together, would take cut into N jobs
(scripts/test-target.py's split and order) with the seconds its suites took; `--as SUITE=SECONDS` puts another
time in a suite's place, or a new suite. With `--weights`, the tables of
tests/burn/_weights.py from the median of the runs. `--job TEXT` keeps to the
jobs with TEXT in their names.

It only reads, through `gh api` (REST), and keeps what it read in `--cache
DIR`, since a finished run doesn't change.

    python3 scripts/ci_times.py --last 5
    python3 scripts/ci_times.py --suites 51433458152
    python3 scripts/ci_times.py --shards 4 --job "aarch64 (native" 51433458152"""
from __future__ import annotations

import argparse
import heapq
import importlib.util
import json
import os
import re
import statistics
import subprocess
import sys
import tempfile
from datetime import datetime

# What a step is, by the start of its name (the bootstrap's looked at first);
# the steps left are the tests.
SETUP = ("Set up job", "Run actions/", "Post ", "Complete job", "gdb for", "gdb,", "clang", "llvm", "LLVM", "just",
         "tree-sitter CLI", "Toolchain versions", "The packages", "Their versions", "Its version", "The checkout's line",
         "Playwright", "Install dependencies")
BOOTSTRAP = ("Build stage 0", "just bootstrap", "scripts/bootstrap.sh", "Bootstrap build/myla")
LINE = re.compile(r"^\ufeff?(\S+Z) (ok  |FAIL) tests\.burn\.(\S+) \((\d+) s(?:, (\d+) s CPU)?\)", re.M)


def when(text: str) -> float:
    """GitHub's time (`2026-12-23T20:41:48Z`, a log's with seven digits of a
    second) in seconds."""
    return datetime.fromisoformat(re.sub(r"(\.\d{6})\d*Z$|Z$", lambda m: (m[1] or "") + "+00:00", text)).timestamp()


class GitHub:
    """`gh api` for one repository, its answers kept in `cache`."""

    def __init__(self, repo: str, cache: str, job: str = ""):
        self.repo, self.cache, self.job = repo, cache, job
        os.makedirs(cache, exist_ok=True)

    def get(self, path: str, name: str = "") -> str:
        """The answer for `path` under the repository, from the cache's file
        `name` when it is there."""
        file = os.path.join(self.cache, name)
        if name and os.path.exists(file):
            with open(file, encoding="utf-8") as fh:
                return fh.read()
        proc = subprocess.run(["gh", "api", f"repos/{self.repo}/{path}"], capture_output=True)
        if proc.returncode:
            sys.exit(f"gh api {path}: {proc.stderr.decode(errors='replace').strip()}")
        text = proc.stdout.decode("utf-8", errors="replace")
        if name:
            with open(file, "w", encoding="utf-8") as fh:
                fh.write(text)
        return text

    def newest(self, n: int) -> list[int]:
        """The newest `n` runs that weren't cancelled."""
        runs = json.loads(self.get("actions/workflows/ci.yml/runs?status=completed&per_page=100"))["workflow_runs"]
        return [r["id"] for r in runs if r["conclusion"] in ("success", "failure")][:n]

    def run(self, run: int) -> dict:
        """A finished run's description (one still running would be kept half
        done, and has no times to tell)."""
        info = json.loads(self.get(f"actions/runs/{run}", f"run-{run}.json"))
        if info["status"] != "completed":
            os.remove(os.path.join(self.cache, f"run-{run}.json"))
            sys.exit(f"run {run} is still {info['status']}")
        return info

    def jobs(self, run: int) -> list[dict]:
        jobs = json.loads(self.get(f"actions/runs/{run}/jobs?per_page=100", f"jobs-{run}.json"))["jobs"]
        return [j for j in jobs if j["conclusion"] != "skipped" and self.job in j["name"]]

    def log(self, job: int) -> str:
        return self.get(f"actions/jobs/{job}/logs", f"log-{job}.txt")


def parts(job: dict) -> dict[str, float]:
    """The seconds of a job by what they went to."""
    out = {"queue": when(job["started_at"]) - when(job["created_at"]), "setup": 0.0, "bootstrap": 0.0, "tests": 0.0}
    for step in job["steps"]:
        if not step.get("started_at") or not step.get("completed_at"):
            continue
        name = step["name"]
        kind = "bootstrap" if name.startswith(BOOTSTRAP) else "setup" if name.startswith(SETUP) else "tests"
        out[kind] += when(step["completed_at"]) - when(step["started_at"])
    out["total"] = when(job["completed_at"]) - when(job["started_at"])
    return out


def machine(job: dict) -> str:
    """The machine a job ran on, as tests/burn/_weights.py names it."""
    label = " ".join(job["labels"])
    return "x86_64-windows" if "windows" in label else "aarch64-linux" if "-arm" in label else "x86_64-linux"


def suites(log: str) -> list[tuple[str, float, float]]:
    """The suites of a burn job's log: (name, start, end) in seconds since the
    first one's start, as they ended."""
    rows = [(m[3], when(m[1]) - int(m[4]), when(m[1])) for m in LINE.finditer(log)]
    first = min((start for _, start, _ in rows), default=0.0)
    return [(name, start - first, end - first) for name, start, end in rows]


def show_run(gh: GitHub, run: int) -> None:
    info, jobs = gh.run(run), gh.jobs(run)
    start = when(info["run_started_at"])
    ends = {j["name"]: when(j["completed_at"]) - start for j in jobs}
    minutes = sum(parts(j)["total"] for j in jobs) / 60
    print(f"\nrun {run} ({info['event']}, {info['head_sha'][:8]}, {info['conclusion']}):"
          f" {max(ends.values()) / 60:.1f} min, {minutes:.0f} runner minutes")
    print(f"{'job':60} {'queue s':>7} {'set-up s':>8} {'boot s':>7} {'tests s':>8} {'ends min':>8}")
    for j in sorted(jobs, key=lambda j: -ends[j["name"]]):
        p = parts(j)
        print(f"{j['name'][:60]:60} {p['queue']:7.0f} {p['setup']:8.0f} {p['bootstrap']:7.0f} {p['tests']:8.0f}"
              f" {ends[j['name']] / 60:8.1f}")


def show_suites(gh: GitHub, run: int, top: int) -> None:
    for j in gh.jobs(run):
        rows = suites(gh.log(j["id"]))
        if not rows:
            continue
        wall, total = max(end for *_, end in rows), sum(end - start for _, start, end in rows)
        print(f"\n{j['name']}: {len(rows)} suites, {wall:.0f} s, their sum {total:.0f} s"
              f" ({total / wall / 4:.0%} of four at once)")
        for name, start, end in sorted(rows, key=lambda r: r[1] - r[2])[:top]:
            print(f"  {name:36} {end - start:5.0f} s, from {start:5.0f} to {end:5.0f}")


def schedule(modules: list[str], secs: dict[str, float], quiet: set[str]) -> float:
    """How long scripts/test-target.py takes for `modules` in this order: four
    side by side, then the quiet ones alone."""
    slots = [0.0] * 4
    for m in modules:
        if m not in quiet:
            heapq.heapreplace(slots, slots[0] + secs[m])
    return max(slots) + sum(secs[m] for m in modules if m in quiet)


def show_shards(gh: GitHub, run: int, n: int, instead: dict[str, float]) -> None:
    spec = importlib.util.spec_from_file_location("test_target", os.path.join(os.path.dirname(__file__), "test-target.py"))
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    # (a job that runs in shards already, `…, 2 of 3`, is one again: a suite
    # that moves to another shard keeps the seconds its own runner took)
    whole: dict[str, list[dict]] = {}
    for j in gh.jobs(run):
        whole.setdefault(re.sub(r", \d+ of \d+$", "", j["name"]), []).append(j)
    for name, jobs in whole.items():
        shards = [rows for rows in (suites(gh.log(j["id"])) for j in jobs) if rows]
        if not shards:
            continue
        secs = {"tests.burn." + suite: end - start for rows in shards for suite, start, end in rows}
        script.WEIGHTS = script._weights.on(machine(jobs[0]))
        took = max(end for rows in shards for *_, end in rows)
        secs.update(instead)
        walls = [schedule(script.longest_first(script.shard(list(secs), k, n)), secs, script.QUIET)
                 for k in range(1, n + 1)]
        print(f"{name[:60]:60} took {took:5.0f} s in {len(shards)}; "
              f"in {n}: {', '.join(f'{w:.0f}' for w in walls)} s; longest suite {max(secs.values()):.0f} s")


def show_weights(gh: GitHub, runs: list[int], least: int = 5) -> None:
    """The tables of tests/burn/_weights.py, one for each machine of the burn
    jobs: the median of the runs' seconds for the suites of `least` seconds
    or more, longest first."""
    seen: dict[str, dict[str, list[float]]] = {}
    for run in runs:
        for j in gh.jobs(run):
            # (the suites built for another target aren't the machine's)
            if j["name"].startswith("Burn suites on wasm32"):
                continue
            for name, start, end in suites(gh.log(j["id"])):
                seen.setdefault(machine(j), {}).setdefault(name, []).append(end - start)
    if not seen:
        sys.exit(f"no suites in a job named {gh.job!r} in runs {runs}")
    print("WEIGHTS = {")
    for on in sorted(seen):
        print(f'    "{on}": {{')
        for name, secs in sorted(seen[on].items(), key=lambda kv: (-statistics.median(kv[1]), kv[0])):
            if statistics.median(secs) >= least:
                print(f'        "{name}": {statistics.median(secs):.0f},')
        print("    },")
    print("}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="*", type=int, help="run ids (default: the newest finished ones)")
    ap.add_argument("--last", type=int, default=3, help="how many of the newest runs without ids (default 3)")
    ap.add_argument("--suites", action="store_true", help="the burn jobs' suites, from their logs")
    ap.add_argument("--top", type=int, default=20, help="how many suites of each job (default 20)")
    ap.add_argument("--shards", type=int, metavar="N", help="what the burn jobs would take cut into N each")
    ap.add_argument("--as", dest="instead", action="append", default=[], metavar="SUITE=SECONDS",
                    help="with --shards: another time for a suite")
    ap.add_argument("--weights", action="store_true", help="the suites' weights on each machine")
    ap.add_argument("--job", default="", metavar="TEXT", help="only the jobs whose name holds TEXT")
    ap.add_argument("--repo", default="h3ll5ur7er/myla")
    ap.add_argument("--cache", default=os.path.join(tempfile.gettempdir(), "myla-ci-times"),
                    help="where the answers are kept")
    args = ap.parse_args()
    gh = GitHub(args.repo, args.cache, args.job)
    runs = args.runs or gh.newest(args.last)
    if args.weights:
        show_weights(gh, runs)
        return
    for run in runs:
        gh.run(run)
        if args.shards:
            show_shards(gh, run, args.shards, {"tests.burn." + k: float(v) for k, _, v in
                                               (a.partition("=") for a in args.instead)})
            continue
        show_run(gh, run)
        if args.suites:
            show_suites(gh, run, args.top)


if __name__ == "__main__":
    main()
