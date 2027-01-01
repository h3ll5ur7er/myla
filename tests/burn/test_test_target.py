"""`scripts/test-target.py`'s schedule (MYLA-2053, MYLA-2054): the longest
suites first, by the seconds of `_weights.py`, those that bound elapsed time
last and alone, and `--shard K/N`, whose shards hold every suite once and
take about as long as each other; and that CI's workflow runs every shard,
and only scripts that are there. And its log: the figures a suite measures
are in it whether the suite passes or not (MYLA-2131). And what ran where
(MYLA-2558): the record `--record` writes, scripts/ci_ran.py's verdict on the
machines' records together, and that CI's jobs hand theirs in."""
import argparse
import ast
import glob
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from tests.burn import _targets
from tests.burn._local_only import LOCAL_ONLY
from tests.burn._weights import DEFAULT, WEIGHTS, on

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))


def load(name: str):
    """The module of scripts/NAME.py."""
    spec = importlib.util.spec_from_file_location(name.replace("-", "_") + "_script", os.path.join(_REPO, "scripts", name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


script = load("test-target")
ci_ran = load("ci_ran")

EVERY = sorted("tests.burn." + os.path.basename(f)[:-3]
               for f in glob.glob(os.path.join(_REPO, "tests", "burn", "test_*.py")))


def jobs(workflow: str = "ci") -> dict[str, str]:
    """The jobs of a workflow: each one's lines, by its name (read as text:
    Python has no YAML of its own)."""
    with open(os.path.join(_REPO, ".github", "workflows", workflow + ".yml"), encoding="utf-8") as fh:
        text = fh.read().partition("\njobs:\n")[2]
    parts = re.split(r"^  ([\w-]+):\n", text, flags=re.M)
    return dict(zip(parts[1::2], parts[2::2]))


# CI's burn jobs and their machines
JOBS = {"burn": "x86_64-linux", "burn-arm64": "aarch64-linux", "burn-windows": "x86_64-windows"}


def shards_of(name: str) -> int:
    """How many shards the workflow cuts the job into."""
    return len(re.search(r"^        shard: \[([\d, ]+)\]$", jobs()[name], re.M)[1].split(","))


def folders_read(path: str) -> set[str]:
    """The repository's folders the test file `path` names in a path it
    joins, or as `folder/…`."""
    with open(path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    said = [a.value for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "join"
            for a in n.args if isinstance(a, ast.Constant) and isinstance(a.value, str)]
    said += [e.value for n in ast.walk(tree) if isinstance(n, (ast.Tuple, ast.List)) for e in n.elts
             if isinstance(e, ast.Constant) and isinstance(e.value, str) and re.fullmatch(r"[\w-]+(/[\w.-]+)+", e.value)]
    return {s.partition("/")[0] for s in said}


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

    def test_suites_may_follow_the_options(self):
        # as CI's browser job names them: argparse took them for unknown
        # arguments before Python 3.13 (what CI's machines have is 3.12)
        for python in dict.fromkeys([sys.executable, shutil.which("python3.12") or sys.executable]):
            with self.subTest(python=python):
                proc = subprocess.run([python, os.path.join(_REPO, "scripts", "test-target.py"), "host", "-j", "1", "test_nothing_of_that_name"],
                                      capture_output=True, text=True, timeout=60)
                self.assertNotIn("unrecognized arguments", proc.stderr)
                self.assertIn("test_nothing_of_that_name", proc.stdout + proc.stderr)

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


def names(tests: str, *more: str) -> list[str]:
    return ["tests.burn." + t for t in [*tests.split(), *more]]


class Record(unittest.TestCase):
    """What `--record` writes, of `_figures_suite.Skips`, whose tests run,
    skip by a decorator, in their body, in a part and with their class."""

    def test_what_ran_and_what_was_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "new", "ran.json")
            subprocess.run([sys.executable, os.path.join(_REPO, "scripts", "test-target.py"), "host", "--record", path,
                            "tests.burn._figures_suite.Skips", "tests.burn._figures_suite.SkipsWhole"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120, check=True)
            with open(path, encoding="utf-8") as fh:
                got = json.load(fh)
        p = "tests.burn._figures_suite."
        self.assertEqual(got["machine"], script._native.HOST_TARGET)
        self.assertEqual(sorted(got["ran"]), [p + "Skips.test_in_a_part", p + "Skips.test_runs"])
        self.assertEqual(got["skipped"], {p + "Skips.test_by_a_decorator": "a decorator", p + "Skips.test_in_its_body": "its body",
                                          p + "SkipsWhole.test_one": "its set-up", p + "SkipsWhole.test_two": "its set-up"})
        self.assertEqual(got["parts"], {p + "Skips.test_in_a_part": [2, "part 1"]})


class EveryTest(unittest.TestCase):
    """scripts/ci_ran.py's verdict."""

    def verdict(self, local_only: dict[str, str], **machines) -> tuple[list[str], str]:
        """`machines`: each one's (ran, skipped); the others ran nothing."""
        records = [{"machine": m, "ran": [], "skipped": {}, "parts": {}} for m in ci_ran.MACHINES]
        for (ran, skipped), r in zip(machines.values(), records):
            r["ran"], r["skipped"] = names(ran), dict.fromkeys(names(skipped), "no qemu")
        problems, told = ci_ran.compare(records, local_only)
        return problems, "\n".join(told)

    def test_a_test_that_ran_somewhere_is_fine(self):
        problems, told = self.verdict({}, linux=("test_a.C.x test_b.C.y", "test_a.C.z"), arm=("test_a.C.z", "test_b.C.y"))
        self.assertEqual(problems, [])
        self.assertIn("3 tests ran, on 4 records of 4 machines", told)

    def test_a_test_that_ran_nowhere(self):
        problems, _ = self.verdict({}, linux=("test_a.C.x", "test_a.C.z"), arm=("test_a.C.x", "test_a.C.z"))
        self.assertEqual(problems, ["test_a.C.z runs on no machine (x86_64-linux: no qemu; aarch64-linux: no qemu)"])

    def test_a_suite_skipped_whole_on_every_machine(self):
        problems, _ = self.verdict({}, linux=("test_b.C.x", "test_a.C.x"), arm=("", "test_a.C.x"))
        self.assertEqual(problems[0], "the suite test_a is skipped whole on every machine")

    def test_the_local_ones_are_told_with_their_reason(self):
        problems, told = self.verdict({"test_a.C": "under qemu"}, linux=("test_b.C.x", "test_a.C.x test_a.C.y"))
        self.assertEqual(problems, [])
        self.assertIn("  test_a.C (2): under qemu", told)
        # (a class's name isn't another's beginning)
        problems, _ = self.verdict({"test_a.C": "under qemu"}, linux=("test_a.D.x", "test_a.C.x test_a.Cc.y"))
        self.assertEqual(problems, ["test_a.Cc.y runs on no machine (x86_64-linux: no qemu)"])

    def test_a_stale_entry(self):
        problems, _ = self.verdict({"test_a.C.x": "", "test_a.C.gone": ""}, linux=("", "test_a.C.x"), arm=("test_a.C.x", ""))
        self.assertEqual(problems, ["_local_only.py names test_a.C.x, but CI runs test_a.C.x",
                                    "_local_only.py names test_a.C.gone, which no machine has"])

    def test_a_machine_without_a_record(self):
        problems, _ = ci_ran.compare([{"machine": "x86_64-linux", "ran": [], "skipped": {}, "parts": {}}], {})
        self.assertEqual(problems, ["no record of aarch64-linux", "no record of x86_64-windows", "no record of wasm32-wasi"])

    def test_a_part_that_every_machine_skips(self):
        records = [{"machine": m, "ran": names("test_a.C.x test_a.C.y"), "skipped": {},
                    "parts": dict.fromkeys(names("test_a.C.x", *skips), [3, "no kwin\nmore"])}
                   for m, skips in zip(ci_ran.MACHINES, (["test_a.C.y"], [], [], []))]
        problems, told = ci_ran.compare(records, {})
        self.assertEqual(problems, [])
        self.assertIn("  test_a.C.x: 3 parts, such as: no kwin", told)
        self.assertNotIn("test_a.C.y", "\n".join(told))

    def test_the_local_only_tests_exist(self):
        for name, why in LOCAL_ONLY.items():
            with self.subTest(name):
                self.assertNotIn("_FailedTest", repr(unittest.defaultTestLoader.loadTestsFromName("tests.burn." + name)))
                self.assertGreater(len(why), 20)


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
        used = {m for w in ("ci", "benchmarks") for job in jobs(w).values() for m in re.findall(r"(?<![\w/])scripts/[\w-]+\.(?:py|sh)", job)}
        self.assertIn("scripts/play-module.py", used)
        self.assertEqual([m for m in sorted(used) if not os.path.exists(os.path.join(_REPO, m))], [])

    def test_no_step_s_name_breaks_the_yaml(self):
        for path in glob.glob(os.path.join(_REPO, ".github", "**", "*.yml"), recursive=True):
            with open(path, encoding="utf-8") as fh:
                names = re.findall(r"^[ -]*(?:name|description): (.*)$", fh.read(), re.M)
            self.assertGreater(len(names), 1, path)
            self.assertEqual([n for n in names if ": " in n or " #" in n], [], path)

    def test_the_benchmarks_are_measured_only_when_asked(self):
        # their time is nobody's to wait for on a pull request (MYLA-270)
        with open(os.path.join(_REPO, ".github", "workflows", "benchmarks.yml"), encoding="utf-8") as fh:
            on = fh.read().partition("\non:\n")[2].partition("\njobs:\n")[0]
        self.assertEqual(re.findall(r"^  ([\w-]+):", on, re.M), ["workflow_dispatch"])

    def test_the_suites_it_names_are_there(self):
        for name, job in jobs().items():
            for m in re.findall(r"(?:(?<=tests\.burn\.)|(?<![\w.-]))test_[a-z0-9_]+(?![\w-]|\.py)", re.sub(r"#.*", "", job)):
                with self.subTest(job=name, suite=m):
                    self.assertIn("tests.burn." + m, EVERY)
            for m in re.findall(r"(?<![\w-])test_[a-z0-9_]+\.[A-Z][\w.]*", re.sub(r"#.*", "", job)):
                with self.subTest(job=name, test=m):
                    self.assertNotIn("_FailedTest", repr(unittest.defaultTestLoader.loadTestsFromName("tests.burn." + m)))

    def test_every_job_that_runs_suites_records_what_ran(self):
        # and the job that puts the records together waits for them all. (Not
        # burn-texts, which runs when the others don't, and `generated`, master's)
        jobs_ = jobs()
        runs = {n for n, job in jobs_.items() if re.search(r"^[^#\n]*(scripts/test-target\.py|-m unittest)", job, re.M)}
        records = {n for n in runs if "--record build/ran.json" in jobs_[n]}
        self.assertEqual(runs - records, {"burn-texts", "generated", "board"})
        for n in records:
            self.assertRegex(jobs_[n], r"name: ran-\S+?( \S+ \}\})?\n          path: build/ran\.json\n")
        self.assertEqual(set(re.search(r"needs: \[([^]]+)\]", jobs_["every-test"])[1].split(", ")), records | {"changes"})
        kept = re.findall(r"name: (ran-.*)", "".join(jobs_[n] for n in records))
        self.assertEqual(len(set(kept)), len(records), kept)

    def test_the_references_are_those_the_corpus_was_made_with(self):
        with open(os.path.join(_REPO, "tests", "burn", "data", "images", "manifest.json"), encoding="utf-8") as fh:
            pillow = json.load(fh)["pillow"]
        self.assertIn(f"pillow=={pillow} ", jobs()["references"])

    def test_a_change_of_texts_runs_every_suite_that_reads_them(self):
        # `texts`: the folders whose change alone doesn't run the burn jobs
        texts = set(re.search(r"^ +((?:[\w-]+/\*\|?)+)\) ;;$", jobs()["changes"], re.M)[1].replace("/*", "").split("|"))
        self.assertEqual(texts, {"website", "docs", "tasks", "learn"})
        texts.add("vscode-extension")
        corpus = {"test_archive", "test_compress", "test_lzw"}    # (any texts to compress)
        there = set(re.findall(r"\btest_\w+", jobs()["burn-texts"]))
        reads = {os.path.basename(f)[:-3] for f in glob.glob(os.path.join(_REPO, "tests", "burn", "test_*.py")) if folders_read(f) & texts}
        self.assertLessEqual({"test_doc_blocks", "test_grammar", "test_website"}, reads)
        self.assertEqual(reads - there - corpus, set())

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
