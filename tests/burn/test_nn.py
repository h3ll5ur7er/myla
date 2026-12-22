"""The neural networks of lib/nn (MYLA-1910 to MYLA-1916): every module with
`#test` cases and every test file of tests/nn/, interpreted and natively (or
for the target MYLA_TEST_TARGET names); the same again in float32, by a copy
of the library with its one `Real` line changed; the same weights to the last
bit from the interpreter and native code; the weight files read by Python; and
the examples in examples/neural_networks/.

The gradients are checked in tests/nn/gradient_test.my and layers_test.my,
against finite differences."""
from __future__ import annotations

import glob
import json
import os
import re
import shutil
import struct
import subprocess
import tempfile
import unittest

from ._native import CAN_BUILD_NATIVE, SKIP_REASON, TEST_TARGET, run_argv, target_flags
from ._tools import STDLIB_ROOT, selfhost_tool

_REPO = os.path.dirname(STDLIB_ROOT)
_NN = os.path.join(STDLIB_ROOT, "nn")
_TESTS = os.path.join(_REPO, "tests", "nn")
_EXAMPLES = os.path.join(_REPO, "examples", "neural_networks")
_RUN_MJS = os.path.join(_REPO, "tools", "wasm", "run.mjs")
# trainings that take most of a minute interpreted
NATIVE_ONLY = {"learning_test.my"}


def _count(path: str) -> int:
    with open(path, encoding="utf-8") as fh:
        return sum(1 for line in fh if line.lstrip().startswith("#test"))


def _files(folder: str) -> list[str]:
    found = sorted(glob.glob(os.path.join(folder, "*.my"))) + sorted(glob.glob(os.path.join(_TESTS, "*.my")))
    return [p for p in found if _count(p) > 0]


def _myla(*args: str, stdlib: str = STDLIB_ROOT) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    if TEST_TARGET == "wasm32-wasi":
        env["MYLA_EMULATOR"] = f"node {_RUN_MJS}"
    return subprocess.run([selfhost_tool("main"), *args, "--stdlib", stdlib],
                          capture_output=True, text=True, timeout=600, cwd=_REPO, env=env)


class NnCase(unittest.TestCase):
    def passes_all(self, path: str, *flags: str, stdlib: str = STDLIB_ROOT) -> None:
        proc = _myla("test", path, *flags, stdlib=stdlib)
        n = _count(path)
        self.assertEqual(proc.returncode, 0, proc.stdout[-4000:] + proc.stderr[-2000:])
        self.assertTrue(proc.stdout.endswith(f"\n{n}/{n} passed.\n"), proc.stdout[-2000:])


class Interpreted(NnCase):
    def test_cases(self) -> None:
        names = [os.path.basename(p) for p in _files(_NN)]
        for expected in ("graph.my", "optim.my", "gradient_test.my"):
            self.assertIn(expected, names)
        for path in _files(_NN):
            if os.path.basename(path) not in NATIVE_ONLY:
                with self.subTest(file=os.path.relpath(path, _REPO)):
                    self.passes_all(path)

    def test_every_module_checks(self) -> None:
        for path in sorted(glob.glob(os.path.join(_NN, "*.my"))):
            with self.subTest(file=os.path.basename(path)):
                proc = _myla("check", path)
                self.assertEqual((proc.returncode, proc.stderr), (0, ""))


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class Native(NnCase):
    def test_cases(self) -> None:
        for path in _files(_NN):
            with self.subTest(file=os.path.relpath(path, _REPO)):
                self.passes_all(path, *(target_flags() or ["--native"]))

    def test_in_float32(self) -> None:
        # `Real` is the one line that says how wide a number is: with it
        # changed everything compiles and learns as before, and the gradient
        # checks hold to what float32 can show
        with tempfile.TemporaryDirectory() as tmp:
            stdlib = os.path.join(tmp, "lib")
            shutil.copytree(STDLIB_ROOT, stdlib)
            tensor = os.path.join(stdlib, "nn", "tensor.my")
            with open(tensor, encoding="utf-8") as fh:
                text = fh.read()
            self.assertEqual(text.count("pub typealias Real = float64\n"), 1)
            with open(tensor, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text.replace("pub typealias Real = float64\n", "pub typealias Real = float32\n"))
            for path in _files(os.path.join(stdlib, "nn")):
                with self.subTest(file=os.path.basename(path)):
                    self.passes_all(path, *(target_flags() or ["--native"]), stdlib=stdlib)


def _built_and_run(path: str, cwd: str, *args: str, package: bool = True) -> str:
    """What the program `path`, built for the suite's target, prints, run in
    `cwd`. `package`: with lib/nn as a package, as a user names it, not by
    the library's root."""
    out = os.path.join(cwd, "prog" + (".exe" if TEST_TARGET == "x86_64-windows" else ""))
    flags = ["--package", f"nn={_NN}"] if package else []
    built = _myla("build", path, "-o", out, *flags, *target_flags())
    assert built.returncode == 0, built.stderr
    argv, exe = run_argv(out, "prog", list(args))
    proc = subprocess.run(argv, executable=exe, capture_output=True, text=True, cwd=cwd, timeout=600, encoding="utf-8")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return proc.stdout


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class Programs(unittest.TestCase):
    maxDiff = None

    def test_the_same_bits_as_the_interpreter(self) -> None:
        path = os.path.join(_TESTS, "same_bits.my")
        interpreted = _myla("interp", path)
        self.assertEqual((interpreted.returncode, interpreted.stderr), (0, ""))
        self.assertEqual(len(interpreted.stdout.splitlines()), 4)
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(_built_and_run(path, tmp, package=False), interpreted.stdout)

    def test_spirals(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = _built_and_run(os.path.join(_EXAMPLES, "spirals.my"), tmp, "plane.png")
            self.assertIn("\n1218 parameters\n", out)
            self.assertIn("\nright: 100.0% of the points it learned from, 100.0% of others\n", out)
            with open(os.path.join(tmp, "plane.png"), "rb") as fh:
                self.assertEqual(fh.read(8), b"\x89PNG\r\n\x1a\n")

    def test_digits(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = _built_and_run(os.path.join(_EXAMPLES, "digits.my"), tmp).splitlines()
            last = next(line for line in out if line.startswith("epoch 6:"))
            self.assertGreater(float(last.split("accuracy ")[1].rstrip("%")), 97.0, last)
            self.assertEqual(out[-1], "that is a 7")

    def test_next_letter(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertTrue(_built_and_run(os.path.join(_EXAMPLES, "next_letter.my"), tmp).endswith("\nall of it right\n"))

    def test_mnist_and_its_weights(self) -> None:
        """The program on eight small files of its format; what it saves is a
        safetensors file, read here from its description."""
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("train", "t10k"):
                pictures = b"".join(bytes([255 * (i % 2)]) * 784 for i in range(40))
                with open(os.path.join(tmp, name + "-images-idx3-ubyte"), "wb") as fh:
                    fh.write(struct.pack(">IIII", 2051, 40, 28, 28) + pictures)
                with open(os.path.join(tmp, name + "-labels-idx1-ubyte"), "wb") as fh:
                    fh.write(struct.pack(">II", 2049, 40) + bytes(i % 2 for i in range(40)))
            out = _built_and_run(os.path.join(_EXAMPLES, "mnist.my"), tmp, ".", "cnn", "4", "kernels.png")
            self.assertIn("accuracy 100.0%", out)
            with open(os.path.join(tmp, "mnist-cnn.safetensors"), "rb") as fh:
                data = fh.read()
        size = struct.unpack("<Q", data[:8])[0]
        header = json.loads(data[8:8 + size])
        self.assertEqual({name: t["shape"] for name, t in header.items()},
                         {"0.weight": [8, 1, 5, 5], "0.bias": [8], "3.weight": [16, 8, 5, 5], "3.bias": [16],
                          "7.weight": [256, 10], "7.bias": [10]})
        end = 0
        for t in header.values():
            self.assertEqual((t["dtype"], t["data_offsets"][0]), ("F64", end))
            end = t["data_offsets"][1]
            self.assertEqual(end - t["data_offsets"][0], 8 * _product(t["shape"]))
        self.assertEqual((8 + size + end, (8 + size) % 8), (len(data), 0))
        bias = struct.unpack("<8d", data[8 + size + 1600:8 + size + 1664])
        self.assertTrue(all(abs(x) < 0.1 for x in bias) and any(bias), bias)


def _product(shape: list[int]) -> int:
    n = 1
    for s in shape:
        n *= s
    return n


class Documented(unittest.TestCase):
    def test_the_page_names_every_public_item(self) -> None:
        # as test_website holds docs/Language/UI-library.md to lib/ui: the
        # items of nn's facade and of nn.idx
        with open(os.path.join(_REPO, "docs", "Language", "Neural-networks.md"), encoding="utf-8") as fh:
            page = fh.read()
        names = set()
        for path in (os.path.join(_NN, "nn.my"), os.path.join(_NN, "idx.my")):
            with open(path, encoding="utf-8") as fh:
                for line in fh:
                    if line.startswith("pub from "):
                        names.update(line.split(" import ")[1].strip().split(", "))
                    elif line.startswith("pub fun "):
                        names.add(line[len("pub fun "):].split("(")[0])
        for name in ("graph", "model", "optim", "tensor", "data", "weights"):
            with open(os.path.join(_NN, name + ".my"), encoding="utf-8") as fh:
                names.update(re.findall(r"^    fun (\w+)\((?:var )?self", fh.read(), re.M))
        self.assertGreater(len(names), 100)
        code = " ".join(re.findall(r"`([^`]+)`", re.sub(r"(?ms)^```.*?^```$", "", page)))
        missing = sorted(n for n in names - {"set_softmax", "format"} if not re.search(r"(?<!\w)" + n + r"(?!\w)", code))
        self.assertEqual(missing, [])


class NotCarried(unittest.TestCase):
    """The tools don't carry lib/nn: a program names it (MYLA-1910)."""

    def test_the_tools_do_not_have_it(self) -> None:
        env = {k: v for k, v in os.environ.items() if k != "MYLA_STDLIB"}
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("import nn as nn\nfun main() {\n    print(nn.shape_text([1, 2]))\n}\n")
            def interp(*flags: str) -> tuple[str, str, int]:
                proc = subprocess.run([selfhost_tool("main"), "interp", path, *flags], capture_output=True, text=True, cwd=tmp, env=env)
                return proc.stdout, proc.stderr, proc.returncode
            out, err, code = interp()
            self.assertEqual((out, code), ("", 1))
            self.assertIn("cannot resolve import 'nn'", err)
            for flags in (["--package", f"nn={_NN}"], ["--stdlib", STDLIB_ROOT]):
                self.assertEqual(interp(*flags), ("[1, 2]\n", "", 0))


if __name__ == "__main__":
    unittest.main()
