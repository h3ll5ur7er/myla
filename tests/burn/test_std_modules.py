"""Every standard library module's own `#test` cases pass, interpreted and
natively, the two reports the same (MYLA-325, D164), and on the target MYLA_TEST_TARGET names
(`scripts/test-target.py`): on wasm32 under Node and on Windows under Wine,
where `myla test` runs the harness again after each case that ends a run
(MYLA-370); under qemu-aarch64 it is excused (`_targets.py`: a qemu process
per case takes minutes).

The modules are found, not listed, so a new module of `lib/std/` is covered by
adding its cases, and each run must report every case of the file (one per
`#test` line), all passed. Left out natively: `std.rt`, the runtime itself,
whose cases run in the interpreter only (natively it is the code the harness
runs on), and the other targets' platform modules, which only their own
targets can run: on a target, its own platform module runs (`platform_wasm`
on wasm32, `platform_windows` on Windows; on aarch64 Linux's own `platform`,
with aarch64's std.platform.linux_calls, MYLA-758), which is its `std.platform`,
built as that module (MYLA-397). Interpreted,
every platform module runs (MYLA-418: the 36 cases of the foreign two ran
nowhere, MYLA-325).

It is two suites, which `scripts/test-target.py` runs side by side
(MYLA-2386): `test_std_modules` and `test_std_modules_b`, each with about half
of the cases (`Part` in this module, which they share). A module's runs are in
one suite, so its two reports are compared there. Both are every module:

    python3 scripts/test-target.py host test_std_modules test_std_modules_b
"""
from __future__ import annotations

import functools
import glob
import os
import subprocess
import unittest

from ._native import BUILD_TARGET, CAN_BUILD_NATIVE, ON_WINDOWS, SKIP_REASON, TEST_TARGET, target_flags
from ._targets import program_excuse
from ._tools import STDLIB_ROOT, report_blocks, selfhost_tool

NOT_NATIVE = {"rt"}
PLATFORMS = {"platform/platform", "platform/platform_wasm", "platform/platform_windows"}   # `platform` is Linux's (D161)
# each target's own (on Windows itself too, MYLA-926)
OWN_PLATFORM = {"x86_64-linux": "platform/platform", "aarch64-linux": "platform/platform", "wasm32-wasi": "platform/platform_wasm",
                "x86_64-windows": "platform/platform_windows"}
_RUN_MJS = os.path.join(os.path.dirname(STDLIB_ROOT), "tools", "wasm", "run.mjs")


def _modules(target: str | None = BUILD_TARGET) -> list[str]:
    """The modules of `lib/std/` that have `#test` cases, each by its path
    there without `.my` (`data/json`, `window/x11`), with
    the platform module of `target` (by default the one the programs are
    built for, the machine's without MYLA_TEST_TARGET) and no other; with
    `target` None, every platform module."""
    return [name for name in sorted(_COUNTS)
            if target is None or name not in PLATFORMS or name == OWN_PLATFORM.get(target)]


def _case_counts() -> dict[str, int]:
    """Each module of `lib/std/` with cases, and how many: one per `#test`
    attribute, each on a line of its own."""
    counts = {}
    for path in sorted(glob.glob(os.path.join(STDLIB_ROOT, "std", "**", "*.my"), recursive=True)):
        with open(path, encoding="utf-8") as fh:
            n = sum(1 for line in fh if line.lstrip().startswith("#test"))
        if n > 0:
            counts[os.path.relpath(path, os.path.join(STDLIB_ROOT, "std"))[:-3].replace(os.sep, "/")] = n
    return counts


_COUNTS = _case_counts()


def _path(name: str) -> str:
    return os.path.join(STDLIB_ROOT, "std", *(name + ".my").split("/"))


def _myla_test(*args: str, timeout: int = 600) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    if TEST_TARGET == "wasm32-wasi":
        env["MYLA_EMULATOR"] = f"node {_RUN_MJS}"
    return subprocess.run([selfhost_tool("main"), "test", *args, "--stdlib", STDLIB_ROOT],
                          capture_output=True, text=True, timeout=timeout, env=env)


@functools.cache
def _test(name: str, *flags: str) -> subprocess.CompletedProcess:
    """`myla test` of the module `name`, run once for the tests that read its
    report."""
    return _myla_test(_path(name), *flags)


def part_of(part: int, of: int) -> list[str]:
    """The modules of the `part`th (from 0) of `of` parts of every module with
    cases, in order: each module, the one with the most cases first, goes to
    the part with the fewest so far, since natively a case is a process."""
    parts: list[list[str]] = [[] for _ in range(of)]
    for name in sorted(_COUNTS, key=lambda name: (-_COUNTS[name], name)):
        min(parts, key=lambda p: sum(_COUNTS[n] for n in p)).append(name)
    return sorted(parts[part])


@functools.cache
def _together(names: tuple[str, ...], *flags: str) -> tuple[dict[str, str], subprocess.CompletedProcess]:
    """The modules `names` tested in one run, which builds what they
    share once (MYLA-2057): each one's report, as its own run prints it
    (test_harness_set), and the run."""
    proc = _myla_test(*map(_path, names), *flags, timeout=1400)
    blocks = report_blocks(proc.stdout)
    return {name: blocks[_path(name)] for name in names if _path(name) in blocks}, proc


def _excuse(name: str) -> str | None:
    return program_excuse("std." + name.replace("/", "."))


class Modules(unittest.TestCase):
    """The modules found, and which suite has them."""

    def test_modules_are_found(self) -> None:
        names = _modules()
        for expected in ("data/json", "num", "fmt", "test", "window/window", "window/x11"):
            self.assertIn(expected, names)
        # each target's own platform module, and only that one (MYLA-397)
        self.assertIn("platform/platform_wasm", _modules("wasm32-wasi"))
        self.assertNotIn("platform/platform", _modules("wasm32-wasi"))
        self.assertIn("platform/platform", _modules("aarch64-linux"))
        self.assertNotIn("platform/platform_wasm", _modules("aarch64-linux"))
        self.assertIn("platform/platform_windows", _modules("x86_64-windows"))
        self.assertNotIn("platform/platform_windows", _modules("x86_64-linux"))
        if BUILD_TARGET:
            self.assertIn(OWN_PLATFORM[BUILD_TARGET], _modules())

        self.assertEqual(len(_modules(None)), len(_modules()) + len(PLATFORMS) - 1)

    def test_the_suites_have_every_module_once(self) -> None:
        from tests.burn import test_std_modules_b
        suites = [StdModuleCases, test_std_modules_b.StdModuleCases]
        self.assertEqual([(s.PART, s.OF) for s in suites], [(k, len(suites)) for k in range(len(suites))])
        parts = [part_of(s.PART, s.OF) for s in suites]
        self.assertEqual(sorted(name for p in parts for name in p), _modules(None))
        # and halves of the cases, whatever modules there are
        cases = [sum(_COUNTS[name] for name in p) for p in parts]
        self.assertLess(max(cases) - min(cases), sum(cases) // 20, cases)


TARGETS_REPORT = "the native report is the host's: a target's is held to every case passed"


class Part:
    """What the two suites share: their part of the modules, interpreted and
    natively, and the two reports of each."""

    PART, OF = 0, 2

    def _modules(self, target: str | None = BUILD_TARGET) -> list[str]:
        """The part's modules among `_modules(target)`."""
        mine = part_of(self.PART, self.OF)
        return [name for name in _modules(target) if name in mine]

    def _batch(self) -> tuple[str, ...]:
        """The part's modules run natively together: all of the target's but
        the platform ones, each a program of its own, and those excused
        there."""
        return tuple(name for name in self._modules() if name not in NOT_NATIVE | PLATFORMS and not _excuse(name))

    def _passes_all(self, proc: subprocess.CompletedProcess, name: str) -> None:
        n = _COUNTS[name]
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertTrue(proc.stdout.endswith(f"\n{n}/{n} passed.\n"), proc.stdout[-2000:])

    def interpreted(self) -> None:
        # the platform modules of the other targets too: the interpreter
        # runs their cases on this machine (MYLA-325)
        for name in self._modules(None):
            with self.subTest(module=name):
                self._passes_all(_test(name), name)

    def natively(self) -> None:
        # on the target MYLA_TEST_TARGET names, the native report is the
        # host's, every case run (on wasm32 too, MYLA-370)
        flags = target_flags() or ["--native"]
        for name in self._modules():
            if name in NOT_NATIVE:
                continue
            with self.subTest(module=name):
                # a module whose cases need what the target lacks yet
                why = _excuse(name)
                if why:
                    self.skipTest(why)
                if name in PLATFORMS:
                    self._passes_all(_test(name, *flags), name)
                    continue
                blocks, proc = _together(self._batch(), *flags)
                n, got = _COUNTS[name], blocks.get(name, "no block in the report\n" + proc.stderr[-2000:])
                self.assertTrue(got.endswith(f"\n{n}/{n} passed.\n"), got[-2000:])
        self.assertEqual(_together(self._batch(), *flags)[1].returncode, 0)

    def the_reports_are_the_same(self) -> None:
        # line for line, every platform module's too (MYLA-307; the examples'
        # in test_test_native): the runs of the two tests above, read again
        for name in self._modules(None):
            if name in NOT_NATIVE:
                continue
            with self.subTest(module=name):
                interp = _test(name)
                if name not in PLATFORMS:
                    self.assertEqual((_together(self._batch(), "--native")[0].get(name), 0), (interp.stdout, interp.returncode))
                    continue
                native = _test(name, "--native")
                if ON_WINDOWS and name == "platform/platform":
                    # Linux's std.platform: natively on Windows its place is
                    # platform_windows.my's, whose cases run there (S3)
                    self.assertEqual((native.stdout, native.returncode), ("", 1))
                    self.assertIn("is std.platform for x86_64-linux; for x86_64-windows it is", native.stderr)
                    continue
                self.assertEqual((native.stdout, native.stderr, native.returncode),
                                 (interp.stdout, interp.stderr, interp.returncode))
        # what their cases write on stderr, one module after the other
        native = _together(self._batch(), "--native")[1]
        self.assertEqual((native.stderr, native.returncode), ("".join(_test(name).stderr for name in self._batch()), 0))


class StdModuleCases(Part, unittest.TestCase):
    PART = 0

    def test_interpreted(self) -> None:
        self.interpreted()

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_native(self) -> None:
        self.natively()

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    @unittest.skipIf(TEST_TARGET, TARGETS_REPORT)
    def test_the_native_report_is_the_interpreters(self) -> None:
        self.the_reports_are_the_same()


class RootSpellings(unittest.TestCase):
    """A module of `lib/std` tested or checked with its library's root, or
    the file, written with a leading `..` (MYLA-545, MYLA-397): it is that
    library's module, not the entry of a program with the library beside it
    (`duplicate method 'map'`)."""

    def _run(self, cwd: str, *argv: str) -> subprocess.CompletedProcess:
        env = {k: v for k, v in os.environ.items() if k != "MYLA_STDLIB"}
        return subprocess.run([selfhost_tool("main"), *argv], capture_output=True, text=True,
                              timeout=600, cwd=cwd, env=env)

    def test_a_root_or_a_file_written_with_dot_dot(self) -> None:
        std = os.path.join(STDLIB_ROOT, "std")
        repo = os.path.dirname(STDLIB_ROOT)
        # (spelt with `/`, which Windows takes too, MYLA-926)
        up = "/".join((os.pardir, os.path.basename(repo), "lib", "std", "option.my"))
        lib_up = "/".join((os.pardir, os.pardir, os.path.basename(STDLIB_ROOT)))
        for cwd, name, argv in ((std, "option", ["test", "option.my", "--stdlib", ".."]),
                                (std, "data/yaml", ["test", "data/yaml.my", "--stdlib", lib_up]),
                                (repo, "option", ["test", up, "--stdlib", "lib"])):
            with self.subTest(argv=argv):
                proc = self._run(cwd, *argv)
                n = _COUNTS[name]
                self.assertEqual(proc.stderr, "")
                self.assertTrue(proc.stdout.endswith(f"\n{n}/{n} passed.\n"), proc.stdout[-2000:])
        proc = self._run(std, "check", "fs.my", "--stdlib", "..")
        self.assertEqual((proc.stdout, proc.stderr, proc.returncode), ("ok\n", "", 0))


if __name__ == "__main__":
    unittest.main()
