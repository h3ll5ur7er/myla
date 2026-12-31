"""The packages CI's jobs install (scripts/ci_packages.py, MYLA-2515): every
job that installs some does so by a group of the script, which checks that the
tools are there; and what the script asks of apt with the .deb files cached,
without them, and when a mirror is slow. apt itself is a stand-in here: a
runner's is only on a runner.
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import os
import re
import tempfile
import unittest

from .test_test_target import jobs

_REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_SPEC = importlib.util.spec_from_file_location("ci_packages_script", os.path.join(_REPO, "scripts", "ci_packages.py"))
script = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(script)


class Workflow(unittest.TestCase):
    def test_every_job_installs_by_a_group(self) -> None:
        used = set()
        for name, text in [*jobs().items(), *jobs("benchmarks").items()]:
            with self.subTest(name):
                self.assertNotRegex(text, r"apt-get|--with-deps", "install by .github/actions/packages: it is cached and checked")
                groups = re.findall(r"uses: \./\.github/actions/packages\n        with:\n          group: (\S+)\n", text)
                self.assertEqual(len(groups), text.count("actions/packages"))
                used.update(groups)
        self.assertEqual(used, set(script.GROUPS))

    def test_the_burn_jobs_require_their_tools(self) -> None:
        # each skips tests when it is missing (docs/Development/Testing.md)
        for group in ("burn", "burn-arm64"):
            tools = script.GROUPS[group].tools
            for tool in ("gdb", "clang", "llvm-dlltool", "gdbus", "Atspi for Python", "Xvfb", "xdotool", "xprop", "twm", "openbox"):
                self.assertIn(tool, tools, group)

    def test_a_missing_tool_is_named(self) -> None:
        self.addCleanup(script.GROUPS.pop, "a")
        script.GROUPS["a"] = script.Group([], ["myla-no-such-tool", "no probe"])
        self.addCleanup(script.PROBES.pop, "no probe")
        script.PROBES["no probe"] = lambda: False
        self.assertEqual(script.missing("a"), ["myla-no-such-tool", "no probe"])


class Install(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.debs = tmp.name
        self.asked: list[str] = []
        self.mirrors = 0

    def install(self, fails=lambda words, limit: False) -> str:
        """`burn` installed by an apt-get that fails where `fails` says so;
        what was printed."""
        def apt(words: list[str], limit: int | None) -> bool:
            what = "update" if words[0] == "update" else "download" if "--download-only" in words else \
                "cached" if "--no-download" in words else "install"
            self.asked.append(what)
            return not fails(what, limit)

        def other_mirror() -> None:
            self.mirrors += 1

        with contextlib.redirect_stdout(io.StringIO()) as out:
            script.install("burn", self.debs, apt, other_mirror)
        return out.getvalue()

    def cached(self) -> str:
        path = os.path.join(self.debs, "gdb_1_amd64.deb")
        open(path, "w").close()
        return path

    def test_cached_packages_need_no_mirror(self) -> None:
        self.cached()
        self.assertEqual(self.install(), "")
        self.assertEqual(self.asked, ["cached"])

    def test_without_a_cache_they_are_downloaded_then_installed(self) -> None:
        self.install()
        self.assertEqual(self.asked, ["update", "download", "install", "download", "install"])
        self.assertEqual(self.mirrors, 0)

    def test_a_cached_set_that_does_not_install_is_downloaded_anew(self) -> None:
        path = self.cached()
        self.assertIn("::warning::", self.install(lambda what, limit: what == "cached"))
        self.assertFalse(os.path.exists(path))
        self.assertEqual(self.asked, ["cached", "update", "download", "install", "download", "install"])

    def test_a_slow_download_goes_on_from_another_mirror(self) -> None:
        self.install(lambda what, limit: what == "download" and limit == script.LIMITS[0] and self.mirrors == 0)
        self.assertEqual(self.asked, ["update", "download", "update", "download", "install", "download", "install"])
        self.assertEqual(self.mirrors, 1)

    def test_the_last_try_has_no_limit(self) -> None:
        self.install(lambda what, limit: limit is not None)
        self.assertEqual(self.asked[-1], "install")
        with self.assertRaisesRegex(SystemExit, "can't be downloaded"):
            self.install(lambda what, limit: what == "download")


if __name__ == "__main__":
    unittest.main()
