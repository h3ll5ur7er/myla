"""Burn test: the parts of a package a build leaves out (D520, MYLA-1739).

A package's module `features` offers them as constants; the root package's
`[features]` in myla.toml and the `--feature` flag set them. An `if` on one is
decided when the program is built (D519), so what a feature turns off isn't in
the program; interpreted, checked and tested the program sees the same values.
"""
from __future__ import annotations

import os
import subprocess
import tempfile
import unittest

from ._native import CAN_BUILD_NATIVE, EXE, HOST_TARGET, SKIP_REASON
from ._tools import STDLIB_ROOT, selfhost_tool

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))

FILES = {
    "geo/myla.toml": '[package]\nname = "geo"\nversion = "1"\n\n[features]\ngeo.grids = false\n',
    "geo/src/geo.my": "from .features import GRIDS\n\npub fun kinds() -> str {\n    if GRIDS { return \"points, a grid nobody else mentions\" }\n    return \"points\"\n}\n",
    "geo/src/features.my": "// Grids.\npub const GRIDS: bool = true\nconst OWN: bool = true\npub const SIZE: int = 3\n",
    "app/myla.toml": '[package]\nname = "app"\nversion = "1"\n\n[dependencies]\ngeo = { path = "../geo" }\n',
    "app/src/main.my": ("import geo\nimport features\n\n#test()[true]\nfun tracing() -> bool { return features.TRACE }\n\n"
                        "fun main() {\n    print(geo.kinds())\n    if features.TRACE { print(\"traced\") }\n}\n"),
    "app/src/features.my": "pub const TRACE: bool = true\n",
}


class Features(unittest.TestCase):
    def setUp(self) -> None:
        self.myla = selfhost_tool("main")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name
        for name, text in FILES.items():
            path = os.path.join(self.dir, name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)

    def manifest(self, features: str) -> None:
        with open(os.path.join(self.dir, "app", "myla.toml"), "w", encoding="utf-8") as fh:
            fh.write(FILES["app/myla.toml"] + "\n[features]\n" + features)

    def run_myla(self, *args: str) -> tuple[int, str, str]:
        proc = subprocess.run([self.myla, *args, "--stdlib", STDLIB_ROOT], cwd=os.path.join(self.dir, "app"),
                              capture_output=True, text=True, timeout=180, env=dict(os.environ, XDG_CACHE_HOME=self.dir))
        return proc.returncode, proc.stdout, proc.stderr

    def test_every_command_takes_them(self) -> None:
        full, bare = "points, a grid nobody else mentions\ntraced\n", "points\n"
        # all in by default; a dependency's own manifest says nothing about it
        self.assertEqual(self.run_myla("interp"), (0, full, ""))
        self.manifest("geo.grids = false\napp.trace = false\n")
        self.assertEqual(self.run_myla("interp"), (0, bare, ""))
        self.assertEqual(self.run_myla("check")[0], 0)
        code, out, _ = self.run_myla("test")
        self.assertEqual(code, 1)
        self.assertIn("FAIL  tracing #1", out)
        # the flag wins over the manifest
        self.assertEqual(self.run_myla("interp", "--feature", "geo.grids=true"), (0, full.replace("traced\n", ""), ""))
        self.assertEqual(self.run_myla("interp", "--feature", "geo.grids=true", "--feature", "app.trace=true"), (0, full, ""))

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_what_is_left_out_is_not_in_the_program(self) -> None:
        exe = os.path.join(self.dir, "app", "build", "app" + EXE)

        def built(*flags: str) -> bool:
            self.assertEqual(self.run_myla("build", *flags), (0, "", ""))
            with open(exe, "rb") as fh:
                return b"nobody else mentions" in fh.read()

        self.assertTrue(built())
        self.assertFalse(built("--feature", "geo.grids=false"))
        # `myla run`'s cache keeps them apart
        self.assertEqual(self.run_myla("run")[1], "points, a grid nobody else mentions\ntraced\n")
        self.manifest("geo.grids = false\n")
        self.assertEqual(self.run_myla("run")[1], "points\ntraced\n")

    def test_errors(self) -> None:
        for features, want in {
            "geo.grid = false\n": "module error: the package 'geo' has no feature 'geo.grid'\nhelp: it has geo.grids\n",
            "geo.own = false\n": "module error: the package 'geo' has no feature 'geo.own'\nhelp: it has geo.grids\n",
            "gio.grids = false\n": "module error: feature 'gio.grids': this build has no package 'gio'\n",
            "geo.grids = 1\n": "manifest error: the feature 'geo.grids' must be true or false\n",
            "geo = false\n": "manifest error: a feature is named with its package, as 'ui.automation = false'\n",
        }.items():
            with self.subTest(features=features):
                self.manifest(features)
                code, _, err = self.run_myla("check")
                self.assertEqual(code, 1)
                self.assertIn(want, err)
        self.manifest("")
        os.remove(os.path.join(self.dir, "geo", "src", "features.my"))
        with open(os.path.join(self.dir, "geo", "src", "geo.my"), "w", encoding="utf-8") as fh:
            fh.write("pub fun kinds() -> str { return \"points\" }\n")
        self.assertIn("feature 'geo.grids': the package 'geo' has no features", self.run_myla("interp", "--feature", "geo.grids=true")[2])
        self.assertIn("malformed --feature 'geo.grids'", self.run_myla("interp", "--feature", "geo.grids")[2])

    def test_the_ui_librarys(self) -> None:
        # lib/ui's locales: a catalog left out, its words fall back
        src = os.path.join(self.dir, "words.my")
        with open(src, "w", encoding="utf-8") as fh:
            fh.write("import ui.messages as messages\nfun main() {\n    print(messages.locales().join(\" \"))\n"
                     "    print(messages.catalog(\"de-CH\").text(messages.copy()))\n}\n")
        for flags, want in (((), "en-GB de-CH en-US fr fr-CH it it-CH vi\nKopieren\n"), (("--feature", "ui.locale_de_ch=false"), "en-GB en-US fr fr-CH it it-CH vi\nCopy\n")):
            proc = subprocess.run([self.myla, "interp", *flags, "--stdlib", STDLIB_ROOT, src], capture_output=True, text=True)
            self.assertEqual((proc.stdout, proc.stderr), (want, ""))

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_a_ui_program_without_its_servers(self) -> None:
        def build(*flags: str) -> str:
            exe = os.path.join(self.dir, "todo" + EXE)
            proc = subprocess.run([self.myla, "build", os.path.join(_REPO, "examples", "ui_todo.my"), "-o", exe, *flags,
                                   "--stdlib", STDLIB_ROOT], capture_output=True, text=True)
            self.assertEqual((proc.returncode, proc.stderr), (0, ""))
            return exe

        whole = os.path.getsize(build())
        exe = build("--feature", "ui.automation=false")
        self.assertLess(os.path.getsize(exe), whole - 150_000)
        # asked for the server it hasn't, it says so and goes on
        env = dict(os.environ, MYLA_UI_AUTOMATION="127.0.0.1:0")
        proc = subprocess.run([exe], capture_output=True, text=True, env=env, timeout=60, cwd=_REPO)
        self.assertEqual((proc.returncode, proc.stdout), (0, "3 items, 2 left, 1 pictures\n"))
        self.assertIn("not served: this program was built without the automation server", proc.stderr)
        if HOST_TARGET.endswith("-linux"):
            # (std.dbus stays: the input method's IBus client speaks it too,
            # MYLA-1873, so the bridge alone is what goes, 126 KB of 3.2 MB)
            self.assertLess(os.path.getsize(build("--feature", "ui.atspi=false")), whole - 100_000)


if __name__ == "__main__":
    unittest.main()
