"""`scripts/test-target.py`'s schedule (MYLA-2053, MYLA-2054): the longest
suites first, by the seconds of `_weights.py`, those that bound elapsed time
last and alone, and `--shard K/N`, whose shards hold every suite once and
take about as long as each other; and that CI's workflow runs every shard,
and only scripts that are there."""
import argparse
import glob
import importlib.util
import os
import re
import unittest

from tests.burn import _targets
from tests.burn._weights import ELSEWHERE, WEIGHTS, on

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))
_SPEC = importlib.util.spec_from_file_location("test_target_script", os.path.join(_REPO, "scripts", "test-target.py"))
script = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(script)

EVERY = sorted("tests.burn." + os.path.basename(f)[:-3]
               for f in glob.glob(os.path.join(_REPO, "tests", "burn", "test_*.py")))


class Schedule(unittest.TestCase):
    def test_every_weight_is_a_suites(self):
        for machine in ("aarch64-linux", *ELSEWHERE):
            self.assertEqual([n for n in on(machine) if "tests.burn." + n not in EVERY], [])
        # (a suite that both tables name would have two weights to keep)
        self.assertEqual([n for more in ELSEWHERE.values() for n in more if n in WEIGHTS], [])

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
        loads = [sum(map(script.load, script.shard(EVERY, k, 4))) for k in range(1, 5)]
        self.assertLess(max(loads), 1.1 * min(loads), loads)

    def test_a_shard_is_written_k_of_n(self):
        self.assertEqual(script.shard_of("2/3"), (2, 3))
        for wrong in ("0/3", "4/3", "3", "a/b", "1/0"):
            with self.subTest(shard=wrong), self.assertRaises(argparse.ArgumentTypeError):
                script.shard_of(wrong)


def jobs() -> dict[str, str]:
    """The jobs of CI's workflow: each one's lines, by its name (read as
    text: Python has no YAML of its own)."""
    with open(os.path.join(_REPO, ".github", "workflows", "ci.yml"), encoding="utf-8") as fh:
        text = fh.read().partition("\njobs:\n")[2]
    parts = re.split(r"^  ([\w-]+):\n", text, flags=re.M)
    return dict(zip(parts[1::2], parts[2::2]))


class Workflow(unittest.TestCase):
    def test_each_machine_runs_every_shard(self):
        for name, machine in (("burn", "x86_64-linux"), ("burn-arm64", "aarch64-linux"), ("burn-windows", "x86_64-windows")):
            with self.subTest(job=name):
                job = jobs()[name]
                shards = [int(k) for k in re.search(r"^        shard: \[([\d, ]+)\]$", job, re.M)[1].split(",")]
                self.assertEqual(shards, list(range(1, len(shards) + 1)))
                self.assertEqual(re.findall(r"--shard \$\{\{ matrix\.shard \}\}/(\d+)", job), [str(len(shards))])
                self.assertIn(f"${{{{ matrix.shard }}}} of {len(shards)}\n", job)
                # those shards, with that machine's weights: every suite once
                script.WEIGHTS = on(machine)
                self.addCleanup(setattr, script, "WEIGHTS", on(script._native.HOST_TARGET))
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

    def test_the_machines_modules_are_compared(self):
        # each burn job keeps the record test_wasm_page writes, and the job
        # that compares them waits for all three (MYLA-2058)
        for name in ("burn", "burn-arm64", "burn-windows"):
            self.assertIn("MYLA_PLAY_RECORD: build/play-module\n", jobs()[name])
            self.assertIn("path: build/play-module\n", jobs()[name])
        self.assertIn("needs: [changes, burn, burn-arm64, burn-windows]\n", jobs()["play-module"])


if __name__ == "__main__":
    unittest.main()
