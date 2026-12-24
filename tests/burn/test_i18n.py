"""Internationalization (MYLA-1631 to MYLA-1634, MYLA-1638; D480 to D488).

- std.i18n's formatting and plural rules against ICU's, Node's `Intl` being
  the oracle: `tests/i18n/oracle.my` formats every case of
  `tests/burn/data/i18n_oracle.json` (which `scripts/gen_std_cldr.py
  --oracle` writes from `Intl`) for every shipped locale, interpreted and
  natively, and must find no difference. Where `node` is installed with the
  same CLDR, the oracle file and the generated locale modules are checked
  to be what the generator writes now.
- `myla i18n check`'s messages for broken catalogs, pinned as the error
  corpus pins diagnostics: `tests/i18n/errors/<case>/*.ftl` against
  `tests/i18n/errors/<case>.stderr` (`MYLA_PIN_DIAGNOSTICS=1` writes them).
- `myla i18n gen` writes `examples/i18n_cli/src/msg.my` as committed (the
  check says so too), and `myla test` there runs the check.
- the example built for the other targets prints what it prints natively:
  aarch64 under qemu, Windows under Wine, WASI under Node.
- the list of locales whose data std carries is the same in the generator
  and in the tool.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest

from ._native import CAN_BUILD_NATIVE, SKIP_REASON, wine_run
from ._tools import STDLIB_ROOT, selfhost_tool

_REPO = os.path.dirname(STDLIB_ROOT)
ORACLE_PROGRAM = os.path.join(_REPO, "tests", "i18n", "oracle.my")
ORACLE_DATA = os.path.join(_REPO, "tests", "burn", "data", "i18n_oracle.json")
ERRORS = os.path.join(_REPO, "tests", "i18n", "errors")
EXAMPLE = os.path.join(_REPO, "examples", "i18n_cli")
GENERATOR = os.path.join(_REPO, "scripts", "gen_std_cldr.py")


def myla(*args: str, cwd: str | None = None, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([selfhost_tool("main"), *args], capture_output=True, text=True, cwd=cwd, env=env)


def node_cldr() -> str:
    """The CLDR version of the installed Node's ICU, "" without one."""
    if shutil.which("node") is None:
        return ""
    proc = subprocess.run(["node", "-p", "process.versions.cldr || ''"], capture_output=True, text=True)
    return proc.stdout.strip() if proc.returncode == 0 else ""


def oracle_cldr() -> str:
    with open(ORACLE_DATA, encoding="utf-8") as fh:
        return json.load(fh)["cldr"]


class TestOracle(unittest.TestCase):
    """std.i18n's output against ICU's."""

    def expect_no_difference(self, out: str) -> None:
        last = out.strip().splitlines()[-1]
        m = re.fullmatch(r"(\d+) cases, (\d+) differ from ICU", last)
        self.assertIsNotNone(m, out[-2000:])
        self.assertGreater(int(m.group(1)), 5000)
        self.assertEqual(m.group(2), "0", out[-4000:])

    def test_interpreted(self):
        proc = myla("interp", ORACLE_PROGRAM, ORACLE_DATA, "--stdlib", STDLIB_ROOT)
        self.assertEqual((proc.stderr, proc.returncode), ("", 0))
        self.expect_no_difference(proc.stdout)

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_native(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = os.path.join(tmp, "oracle")
            proc = myla("build", ORACLE_PROGRAM, "-o", exe, "--stdlib", STDLIB_ROOT)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            run = subprocess.run([exe, ORACLE_DATA], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.expect_no_difference(run.stdout)

    def test_oracle_cases(self):
        proc = myla("test", ORACLE_PROGRAM, "--stdlib", STDLIB_ROOT)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    @unittest.skipUnless(node_cldr() != "" and node_cldr() == oracle_cldr(), "no node with the oracle's CLDR")
    def test_generated_files_current(self):
        # the locale modules are what the generator writes from this ICU
        proc = subprocess.run(["python3", GENERATOR, "--check"], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


class TestLocaleLists(unittest.TestCase):
    def test_tool_and_generator_agree(self):
        with open(GENERATOR, encoding="utf-8") as fh:
            gen = re.search(r'^LOCALES = (\[.*\])$', fh.read(), re.M)
        with open(os.path.join(_REPO, "selfhost", "i18n_cmd.my"), encoding="utf-8") as fh:
            tool = re.search(r'pub fun data_tags\(\) -> \[str\] \{\n    return (\[.*\])\n', fh.read())
        self.assertIsNotNone(gen)
        self.assertIsNotNone(tool)
        self.assertEqual(json.loads(gen.group(1)), json.loads(tool.group(1)))
        for tag in json.loads(gen.group(1)):
            module = os.path.join("locale", tag.lower().replace("-", "_") + ".my")
            self.assertTrue(os.path.exists(os.path.join(STDLIB_ROOT, "std", module)), module)


def _error_cases() -> list[str]:
    return sorted(d for d in os.listdir(ERRORS) if os.path.isdir(os.path.join(ERRORS, d)))


class TestCheckMessages(unittest.TestCase):
    """`myla i18n check` on broken catalogs: the whole message pinned."""

    def test_cases_are_pinned(self):
        for case in _error_cases():
            self.assertTrue(os.path.exists(os.path.join(ERRORS, case + ".stderr"))
                            or os.environ.get("MYLA_PIN_DIAGNOSTICS"), f"{case} has no .stderr")


def _make_error_case(case: str):
    def test(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = myla("i18n", "check", "--locales", case, "--module", os.path.join(tmp, "msg.my"),
                        "--domain", "t", cwd=ERRORS)
        self.assertEqual(proc.returncode, 1, proc.stderr)
        self.assertEqual(proc.stdout, "")
        pinned = os.path.join(ERRORS, case + ".stderr")
        if os.environ.get("MYLA_PIN_DIAGNOSTICS"):
            with open(pinned, "w", encoding="utf-8") as fh:
                fh.write(proc.stderr)
        with open(pinned, encoding="utf-8") as fh:
            self.assertEqual(proc.stderr, fh.read())
    return test


for _case in _error_cases():
    setattr(TestCheckMessages, f"test_{_case}", _make_error_case(_case))


class TestExample(unittest.TestCase):
    """The i18n example's catalogs, module and tests."""

    def test_check_passes(self):
        proc = myla("i18n", "check", cwd=EXAMPLE)
        self.assertEqual((proc.returncode, proc.stderr), (0, ""))
        self.assertEqual(proc.stdout, "8 locales, 6 messages: 0 errors, 0 warnings\n")

    def test_gen_writes_the_committed_module(self):
        with tempfile.TemporaryDirectory() as tmp:
            copy = os.path.join(tmp, "i18n_cli")
            shutil.copytree(EXAMPLE, copy, ignore=shutil.ignore_patterns("build"))
            os.remove(os.path.join(copy, "src", "msg.my"))
            stale = myla("i18n", "check", cwd=copy)
            self.assertEqual(stale.returncode, 1)
            self.assertIn("error: src/msg.my doesn't exist; run `myla i18n gen`", stale.stderr)
            proc = myla("i18n", "gen", cwd=copy)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stdout, "wrote src/msg.my: 6 messages in 8 locales; 0 errors, 0 warnings\n")
            with open(os.path.join(copy, "src", "msg.my"), encoding="utf-8") as a, \
                    open(os.path.join(EXAMPLE, "src", "msg.my"), encoding="utf-8") as b:
                self.assertEqual(a.read(), b.read())
            # a changed catalog makes the module stale, and `myla test` fails
            with open(os.path.join(copy, "locales", "de-CH.ftl"), "a", encoding="utf-8") as fh:
                fh.write("\nextra = Nicht in der Referenz\n")
            proc = myla("test", "--stdlib", STDLIB_ROOT, cwd=copy)
            self.assertEqual(proc.returncode, 1)
            self.assertIn("error: locales/de-CH.ftl:25: 'extra' is no message of the reference locale (en-GB.ftl)",
                          proc.stderr)
            self.assertIn("FAIL  the catalogs (above)", proc.stdout)

    def test_a_module_written_before_the_locales_moved(self):
        # MYLA-2003: a generated module that imports std.locale_de_ch is
        # refused with the new name, stale for the check, and right again
        # once it is generated
        with tempfile.TemporaryDirectory() as tmp:
            copy = os.path.join(tmp, "i18n_cli")
            shutil.copytree(EXAMPLE, copy, ignore=shutil.ignore_patterns("build"))
            module = os.path.join(copy, "src", "msg.my")
            with open(module, encoding="utf-8") as fh:
                text = fh.read()
            with open(module, "w", encoding="utf-8") as fh:
                fh.write(text.replace("import std.locale.", "import std.locale_"))
            proc = myla("check", "--stdlib", STDLIB_ROOT, cwd=copy)
            self.assertEqual(proc.returncode, 1)
            self.assertIn("cannot import 'std.locale_en_gb': the module is now 'std.locale.en_gb'", proc.stderr)
            self.assertIn("note: in a module that `myla i18n gen` wrote, run `myla i18n gen` again", proc.stderr)
            self.assertEqual(myla("i18n", "check", cwd=copy).returncode, 1)
            self.assertEqual(myla("i18n", "gen", cwd=copy).returncode, 0)
            proc = myla("check", "--stdlib", STDLIB_ROOT, cwd=copy)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_project_tests_run_the_check(self):
        proc = myla("test", "--stdlib", STDLIB_ROOT, cwd=EXAMPLE)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("== myla i18n check\nPASS  the catalogs\n", proc.stdout)

    def test_usage(self):
        proc = myla("i18n", "publish")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("myla i18n: unknown command 'publish'", proc.stderr)
        with tempfile.TemporaryDirectory() as tmp:
            proc = myla("i18n", "check", cwd=tmp)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("no myla.toml with an [i18n] table here or above", proc.stderr)

    def write_project(self, tmp: str, catalogs: dict[str, str], main: str = "") -> None:
        os.makedirs(os.path.join(tmp, "locales"))
        os.makedirs(os.path.join(tmp, "src"))
        for name, text in {"myla.toml": '[package]\nname = "x"\nversion = "1"\n\n[i18n]\n', "src/main.my": main,
                           **{f"locales/{t}.ftl": c for t, c in catalogs.items()}}.items():
            with open(os.path.join(tmp, name), "w", encoding="utf-8") as fh:
                fh.write(text)

    def test_a_region_takes_the_rest_from_its_language(self):
        # fr-CH shows fr's texts, so what only fr has isn't untranslated; what
        # fr lacks is said once, for fr
        with tempfile.TemporaryDirectory() as tmp:
            self.write_project(tmp, {"en-GB": "yes = Yes\nno = No\nname = English\n",
                                     "fr": "yes = Oui\nname = Français\n", "fr-CH": "name = Français (Suisse)\n"})
            proc = myla("i18n", "gen", cwd=tmp)
            self.assertEqual((proc.returncode, proc.stderr),
                             (0, "warning: locales/fr.ftl: 'no' isn't translated; 'fr' shows the reference's text\n"))

    def test_stats(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.write_project(tmp, {"en-GB": "yes = Yes\nno = No\nname = English\nok = OK\nboth = { yes } { no }\n",
                                     "en-US": "name = American\n",
                                     "fr": "yes = Oui\nname = Français\nok = OK\nboth = { yes }\n",
                                     "fr-CH": "name = Français (Suisse)\n"},
                               'import msg as tr\nfrom msg import name\nfun main() {\n    let m = name()\n'
                               '    // tr.ok() in a comment is no use\n    let b = tr.both()\n}\n')
            proc = myla("i18n", "stats", cwd=tmp)
            self.assertEqual((proc.returncode, proc.stderr), (0, ""))
            self.assertEqual(proc.stdout, (
                "en-GB  5 messages, the reference\n"
                "en-US  1 of its own, 4 from en-GB\n"
                "fr     4 of 5 translated (80%), 1 missing; 1 the same as in en-GB\n"
                "         missing: no\n"
                "         the same: ok\n"
                "fr-CH  1 of its own, 3 from fr, 1 missing\n"
                "1 message is used nowhere in src: ok\n"))
            # a catalog with errors has no figures
            with open(os.path.join(tmp, "locales", "fr.ftl"), "a", encoding="utf-8") as fh:
                fh.write("oui = Oui\n")
            proc = myla("i18n", "stats", cwd=tmp)
            self.assertEqual((proc.returncode, proc.stdout), (1, ""))
            self.assertIn("error: locales/fr.ftl:5: 'oui' is no message of the reference locale", proc.stderr)

    def test_manifest_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "myla.toml"), "w", encoding="utf-8") as fh:
                fh.write('[package]\nname = "x"\nversion = "1"\n\n[i18n]\nfolder = "locales"\n')
            proc = myla("i18n", "check", cwd=tmp)
            self.assertEqual(proc.returncode, 1)
            self.assertIn("unknown key 'folder' in [i18n] (it has reference, locales, module, domain and features)", proc.stderr)
            proc = myla("check", cwd=tmp)
            self.assertIn("unknown key 'folder' in [i18n]", proc.stderr)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestTargets(unittest.TestCase):
    """The example on the other targets prints what it prints natively."""

    def expected(self, tag: str) -> str:
        proc = myla("run", "--stdlib", STDLIB_ROOT, "--", "--locale", tag, cwd=EXAMPLE)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return proc.stdout

    def build(self, tmp: str, target: str) -> str:
        out = os.path.join(tmp, "i18n_cli-" + target)
        proc = myla("build", "src/main.my", "--root", "src", "-o", out, "--target", target,
                    "--stdlib", STDLIB_ROOT, cwd=EXAMPLE)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return out

    def run_on(self, target: str, runner: list[str]) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            exe = self.build(tmp, target)
            for tag in ("en-GB", "de-CH", "fr-CH", "vi"):
                proc = subprocess.run([*runner, exe, "--locale", tag], capture_output=True, text=True,
                                      encoding="utf-8", timeout=300)
                self.assertEqual(proc.stdout, self.expected(tag), proc.stderr)

    @unittest.skipUnless(shutil.which("qemu-aarch64"), "no qemu-aarch64")
    def test_aarch64(self):
        self.run_on("aarch64-linux", ["qemu-aarch64"])

    @unittest.skipUnless(shutil.which("node"), "no node")
    def test_wasm(self):
        self.run_on("wasm32-wasi", ["node", os.path.join(_REPO, "tools", "wasm", "run.mjs")])

    @unittest.skipUnless(wine_run(), "no wine")
    def test_windows(self):
        self.run_on("x86_64-windows", wine_run())


if __name__ == "__main__":
    unittest.main()
