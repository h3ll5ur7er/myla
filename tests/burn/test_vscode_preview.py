"""Burn test: the VS Code extension's preview session against the real `myla preview` (MYLA-1265).

Runs `vscode-extension/myla/test/integration/preview.test.ts` under node (types
stripped, no `npm ci` needed) with the self-hosted CLI: the panel's session
checks, builds and starts `examples/ui_settings.my`'s `settings_preview`
(a copy in a temporary directory, the repository's test font), and checks the
first frame's size and scale, a toggle's press and release, typing, another
preview and a theme, a resize and a redraw, a rebuild after an edit that never
shows a blank picture, a type error over the kept picture, and that no
process is left (the built program `myla preview` runs included). Skipped
without node 22.6+ or a native toolchain.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import unittest

from ._native import CAN_BUILD_NATIVE, HOST_TARGET, SKIP_REASON
from ._tools import STDLIB_ROOT, selfhost_tool

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))
_EXTENSION = os.path.join(_REPO, "vscode-extension", "myla")


def _node_strips_types() -> bool:
    if shutil.which("node") is None:
        return False
    return subprocess.run(["node", "--experimental-strip-types", "-e", "0"], capture_output=True).returncode == 0


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(_node_strips_types(), "needs node 22.6+")
@unittest.skipUnless(HOST_TARGET.endswith("-linux") and shutil.which("pgrep"), "the test reads the process tree with pgrep")
class TestPreviewSession(unittest.TestCase):
    def test_with_the_self_hosted_cli(self) -> None:
        # the CLI in a checkout's layout, so it finds the standard library and lib/ui
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "build"))
            os.symlink(STDLIB_ROOT, os.path.join(root, "lib"))
            cli = os.path.join(root, "build", "myla")
            shutil.copy(selfhost_tool("main"), cli)
            env = dict(os.environ, MYLA_CLI=cli)
            env.pop("MYLA_STDLIB", None)
            proc = subprocess.run(
                ["node", "--experimental-strip-types", "--no-warnings", "--test", "--test-reporter=tap",
                 os.path.join("test", "integration", "preview.test.ts")],
                cwd=_EXTENSION, env=env, capture_output=True, text=True, timeout=600)
            self.assertEqual(proc.returncode, 0, proc.stdout[-6000:] + proc.stderr[-2000:])
            self.assertIn("# fail 0", proc.stdout)
            self.assertIn("# skipped 0", proc.stdout)


if __name__ == "__main__":
    unittest.main()
