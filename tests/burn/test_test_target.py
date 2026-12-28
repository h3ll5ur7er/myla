"""`scripts/test-target.py`'s schedule (MYLA-2053, MYLA-2054): the longest
suites first, by the seconds of `_weights.py`, those that bound elapsed time
last and alone, and `--shard K/N`, whose shards hold every suite once and
take about as long as each other; and that CI's workflow runs every shard,
and only scripts that are there. And its log: the figures a suite measures
are in it whether the suite passes or not (MYLA-2131)."""
import argparse
import glob
import importlib.util
import os
import re
import subprocess
import sys
import unittest

from tests.burn import _targets
from tests.burn._weights import DEFAULT, WEIGHTS, on

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))
_SPEC = importlib.util.spec_from_file_location("test_target_script", os.path.join(_REPO, "scripts", "test-target.py"))
script = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(script)

EVERY = sorted("tests.burn." + os.path.basename(f)[:-3]
               for f in glob.glob(os.path.join(_REPO, "tests", "burn", "test_*.py")))


def jobs() -> dict[str, str]:
    """The jobs of CI's workflow: each one's lines, by its name (read as
    text: Python has no YAML of its own)."""
    with open(os.path.join(_REPO, ".github", "workflows", "ci.yml"), encoding="utf-8") as fh:
        text = fh.read().partition("\njobs:\n")[2]
    parts = re.split(r"^  ([\w-]+):\n", text, flags=re.M)
    return dict(zip(parts[1::2], parts[2::2]))


# CI's burn jobs and their machines
JOBS = {"burn": "x86_64-linux", "burn-arm64": "aarch64-linux", "burn-windows": "x86_64-windows"}


def shards_of(name: str) -> int:
    """How many shards the workflow cuts the job into."""
    return len(re.search(r"^        shard: \[([\d, ]+)\]$", jobs()[name], re.M)[1].split(","))


class Schedule(unittest.TestCase):
    def on(self, machine: str) -> None:
        """The script's weights, for this test, `machine`'s."""
        self.addCleanup(setattr, script, "WEIGHTS", script.WEIGHTS)
        script.WEIGHTS = on(machine)

    def test_every_weight_is_a_suites(self):
        self.assertEqual(sorted(WEIGHTS), ["aarch64-linux", "x86_64-linux", "x86_64-windows"])
        for machine, weights in WEIGHTS.items():
            self.assertEqual([n for n in weights if "tests.burn." + n not in EVERY], [], machine)
            self.assertGreater(min(weights.values()), DEFAULT, machine)

    def test_the_longest_first(self):
        order = script.longest_first(EVERY)
        self.assertEqual(sorted(order), EVERY)
        weights = [script.weight(m) for m in order]
        self.assertEqual(weights, sorted(weights, reverse=True))

    def test_the_shards_hold_every_suite_once(self):
        for modules in (EVERY, _targets.SUITES):
            for n in range(1, 9):
                with self.subTest(suites=len(modules), shards=n):
                    shards = [script.shard(modules, k, n) for k in range(1, n + 1)]
                    self.assertEqual(sorted(m for s in shards for m in s), sorted(modules))

    def test_the_shards_do_not_depend_on_the_order_of_the_suites(self):
        self.assertEqual(script.shard(EVERY, 2, 3), script.shard(EVERY[::-1], 2, 3))

    def test_the_shards_are_balanced(self):
        # as CI cuts each machine's: within a tenth of what no split can
        # beat, the longest suite or a part of all the work
        for name, machine in JOBS.items():
            with self.subTest(machine=machine):
                self.on(machine)
                n = shards_of(name)
                least = max(script.length(EVERY) / n, max(map(script.weight, EVERY)))
                lengths = [script.length(script.shard(EVERY, k, n)) for k in range(1, n + 1)]
                self.assertLess(max(lengths), 1.1 * least, lengths)

    def test_a_length(self):
        self.addCleanup(setattr, script, "WEIGHTS", script.WEIGHTS)
        script.WEIGHTS = {"test_a": 100, "test_b": 60, "test_c": 60, "test_http": 30}
        self.assertEqual(script.length(["tests.burn.test_a", "tests.burn.test_b"]), 100)
        self.assertEqual(script.length(["tests.burn." + n for n in ("test_a", "test_b", "test_c", "test_http")]), 130)
        self.assertEqual(script.length(["tests.burn.test_b"] * 8), 120)

    def test_a_shard_is_written_k_of_n(self):
        self.assertEqual(script.shard_of("2/3"), (2, 3))
        for wrong in ("0/3", "4/3", "3", "a/b", "1/0"):
            with self.subTest(shard=wrong), self.assertRaises(argparse.ArgumentTypeError):
                script.shard_of(wrong)


class Log(unittest.TestCase):
    def run_suite(self, name: str) -> tuple[int, str]:
        p = subprocess.run([sys.executable, os.path.join(_REPO, "scripts", "test-target.py"), "host",
                            "tests.burn._figures_suite." + name],
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, encoding="utf-8", timeout=120,
                           env=dict(os.environ, PYTHONUTF8="1"))    # (as CI's Windows jobs)
        return p.returncode, p.stdout

    def test_a_passing_suites_figures(self):
        code, log = self.run_suite("Passes")
        self.assertEqual(code, 0, log)
        self.assertEqual([line for line in log.splitlines() if "Sample" in line],
                         ["figures: Sample: 1.5 µs, limit 2 µs"])
        self.assertNotIn("not a figure", log)    # (not all the suite wrote)

    def test_a_failing_suites_figures_once(self):
        # in its log, which is shown whole
        code, log = self.run_suite("Fails")
        self.assertEqual(code, 1, log)
        self.assertEqual([line for line in log.splitlines() if "Sample" in line],
                         ["figures: Sample: 2.5 µs, limit 2 µs"])


class Workflow(unittest.TestCase):
    def test_each_machine_runs_every_shard(self):
        for name, machine in JOBS.items():
            with self.subTest(job=name):
                job = jobs()[name]
                shards = [int(k) for k in re.search(r"^        shard: \[([\d, ]+)\]$", job, re.M)[1].split(",")]
                self.assertEqual(shards, list(range(1, len(shards) + 1)))
                self.assertEqual(re.findall(r"--shard \$\{\{ matrix\.shard \}\}/(\d+)", job), [str(len(shards))])
                self.assertIn(f"${{{{ matrix.shard }}}} of {len(shards)}\n", job)
                # those shards, with that machine's weights: every suite once
                self.addCleanup(setattr, script, "WEIGHTS", script.WEIGHTS)
                script.WEIGHTS = on(machine)
                held = [m for k in shards for m in script.shard(EVERY, k, len(shards))]
                self.assertEqual(sorted(held), EVERY)

    def test_the_scripts_it_runs_are_there(self):
        used = {m for job in jobs().values() for m in re.findall(r"(?<![\w/])scripts/[\w-]+\.(?:py|sh)", job)}
        self.assertIn("scripts/play-module.py", used)
        self.assertEqual([m for m in sorted(used) if not os.path.exists(os.path.join(_REPO, m))], [])

    def test_the_suites_it_names_are_there(self):
        for name, job in jobs().items():
            for m in re.findall(r"(?<![\w-])test_[a-z0-9_]+(?![\w-]|\.py)", re.sub(r"#.*", "", job)):
                with self.subTest(job=name, suite=m):
                    self.assertIn("tests.burn." + m, EVERY)

    def test_a_change_of_texts_checks_every_block_of_the_documentation(self):
        # one of the three suites alone is a third of the blocks (MYLA-2385)
        parts = {m.removeprefix("tests.burn.") for m in EVERY if m.startswith("tests.burn.test_doc_blocks")}
        self.assertEqual(len(parts), 3)
        self.assertLessEqual(parts, set(re.findall(r"\btest_\w+", jobs()["burn-texts"])))

    def test_the_machines_modules_are_compared(self):
        # each burn job keeps the records test_wasm_page and _b write, and the job
        # that compares them waits for all three (MYLA-2058)
        for name in ("burn", "burn-arm64", "burn-windows"):
            self.assertIn("MYLA_PLAY_RECORD: build/play-module\n", jobs()[name])
            self.assertIn("path: build/play-module\n", jobs()[name])
        self.assertIn("needs: [changes, burn, burn-arm64, burn-windows]\n", jobs()["play-module"])


if __name__ == "__main__":
    unittest.main()
