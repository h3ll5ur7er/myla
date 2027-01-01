"""Burn test: environment variables (`std.process.env`, MYLA-243).

`env(name)` is `Some` of the variable's value, `""` included, or `None` when
the environment has no variable of that name (a longer or shorter name that
shares a prefix doesn't count). The self-hosted interpreter and native code
agree."""
import os
import subprocess
import tempfile
import unittest

from tests.burn._native import CAN_BUILD_NATIVE, EXE, ON_WINDOWS, SKIP_REASON
from tests.burn._tools import STDLIB_ROOT, selfhost_tool

_PROGRAM = """from std.process import env

fun show(name: str) {
    match env(name) {
        Some(v) => print(f"{name}=[{v}]"),
        None => print(f"{name} unset"),
    }
}

fun main() {
    show("MYLA_TEST_VAR")
    show("MYLA_TEST_EMPTY")
    show("MYLA_TEST")
    show("MYLA_TEST_VAR_LONGER")
    show("MYLA_TEST_UNSET")
    show("")
}
"""

_WANT = ("MYLA_TEST_VAR=[a=b c]\nMYLA_TEST_EMPTY=[]\nMYLA_TEST unset\nMYLA_TEST_VAR_LONGER unset\n"
         "MYLA_TEST_UNSET unset\n unset\n")


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class Env(unittest.TestCase):
    def test_in_the_interpreter_and_natively(self):
        myla = selfhost_tool("main")
        environment = {k: v for k, v in os.environ.items() if not k.startswith("MYLA_TEST")}
        environment.update({"MYLA_TEST_VAR": "a=b c", "MYLA_TEST_EMPTY": ""})
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "env.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(_PROGRAM)
            proc = subprocess.run([myla, "interp", path, "--stdlib", STDLIB_ROOT], capture_output=True, text=True,
                                  env=environment)
            self.assertEqual((proc.stdout, proc.stderr, proc.returncode), (_WANT, "", 0))
            exe = os.path.join(tmp, "env")
            built = subprocess.run([myla, "build", path, "-o", exe, "--stdlib", STDLIB_ROOT], capture_output=True,
                                   text=True)
            self.assertEqual(built.returncode, 0, built.stderr)
            proc = subprocess.run([exe], capture_output=True, text=True, env=environment)
            self.assertEqual((proc.stdout, proc.stderr, proc.returncode), (_WANT, "", 0))

    def test_the_user_s_directories(self):
        """std.fs's config_dir and cache_dir (MYLA-1377), interpreted and
        built: XDG's variables, else HOME's directories, else none; Windows'
        folders."""
        myla = selfhost_tool("main")
        base = {k: v for k, v in os.environ.items()
                if k not in ("XDG_CONFIG_HOME", "XDG_CACHE_HOME", "HOME", "APPDATA", "LOCALAPPDATA")}
        if ON_WINDOWS:
            cases = [({"APPDATA": "C:\\u\\Roaming", "LOCALAPPDATA": "C:\\u\\Local\\", "XDG_CONFIG_HOME": "/x"},
                      "C:\\u\\Roaming\nC:\\u\\Local\n"), ({}, "none\nnone\n")]
        else:
            cases = [({"HOME": "/home/u"}, "/home/u/.config\n/home/u/.cache\n"),
                     ({"HOME": "/home/u", "XDG_CONFIG_HOME": "/c/", "XDG_CACHE_HOME": "rel"}, "/c\n/home/u/.cache\n"),
                     ({"XDG_CACHE_HOME": "/k"}, "none\n/k\n")]
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "dirs.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("from std.fs import config_dir, cache_dir\n\nfun main() {\n"
                         "    print(config_dir().unwrap_or(\"none\"))\n    print(cache_dir().unwrap_or(\"none\"))\n}\n")
            exe = os.path.join(tmp, "dirs" + EXE)
            built = subprocess.run([myla, "build", path, "-o", exe, "--stdlib", STDLIB_ROOT], capture_output=True, text=True)
            self.assertEqual(built.returncode, 0, built.stderr)
            for more, want in cases:
                for argv in ([myla, "interp", path, "--stdlib", STDLIB_ROOT], [exe]):
                    with self.subTest(env=more, how=argv[1:2] or "built"):
                        proc = subprocess.run(argv, capture_output=True, text=True, env=dict(base, **more))
                        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), (want, "", 0))


if __name__ == "__main__":
    unittest.main()
