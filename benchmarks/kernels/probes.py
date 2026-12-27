#!/usr/bin/env python3
"""The other measurements of docs/Project/Proposals/Hardware-acceleration.md.

    python3 benchmarks/kernels/probes.py [--rounds N] [--json FILE] peephole|nn|frames|present|show|tasks|std|images|simd|simd_wasm|gl

Each builds what it needs into a temporary directory from the working tree
(build/myla and build/stage3 must exist: scripts/bootstrap.sh), changes
nothing in the repository, runs its variants in turn `--rounds` times and
prints the fastest of each beside a checksum; `--json FILE` adds them to that
file, under the probe's name. x86-64 Linux only.

- peephole  kernels.my as built, and with its assembly rewritten by
            probes/peephole.py, without bounds checks (the better
            instruction forms and the single precision it tried first are
            the backend's own since MYLA-2033 and MYLA-1020)
- nn        a training (probes/networks.my) as built, and with C's inner
            loops (probes/nn_kernels.c) in lib/nn's two products
- frames    a whole frame of the to-do example, painted at three sizes
- present   a finished picture, 3840 x 2160 and 1280 x 800, converted to what
            X11, Windows and Wayland take, as a list of its own (std.image's
            `to_bgra`) and in the pieces X11's window writes
- show      the whole of `Window.present` of such a picture (conversion, the
            window's own copy, the system calls), and on X11 until the
            server has drawn it, on Xvfb, a headless weston
            and Wine on Xvfb, whichever are installed
- tasks     a matrix product split over four tasks (mind the machine's load)
- std       std's codecs, hashes, blur and regex (probes/std_work.my)
- images    std.image.imgproc, function by function (probes/image_work.my)
- simd      loops over std.simd's vectors beside plain ones (probes/simd_loops.my)
- simd_wasm the same built for wasm32, under Node, and the module's size
- gl        a Myla program linked dynamically that has OpenGL ES clear a
            texture; with a task, its workers' state is moved from %fs to %gs
"""
import argparse
import contextlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE / "probes"))
from peephole import rewrite  # noqa: E402

LIBS = Path("/usr/lib/x86_64-linux-gnu")


def run(*cmd, **env):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, cwd=ROOT, env={**os.environ, **env})
    if r.returncode:
        raise SystemExit(f"{' '.join(map(str, cmd))}: exit {r.returncode}\n{r.stdout[-2000:]}{r.stderr[-2000:]}")
    return r.stdout


def assemble(tmp, name, text, *link):
    (tmp / f"{name}.s").write_text(text)
    run("as", "--64", tmp / f"{name}.s", "-o", tmp / f"{name}.o")
    run("ld", tmp / f"{name}.o", *link, "-o", tmp / name)
    return tmp / name


def edit(text, *changes):
    for old, new in changes:
        if old not in text:
            raise SystemExit(f"the source has changed, no {old!r}")
        text = text.replace(old, new)
    return text


def instead_of(text, function, symbol):
    """`function`'s label jumps to `symbol`, which C defines."""
    label = f"\nmyla_{function}:"
    return edit(text, (label, f"{label}\n\tjmp {symbol}"))


TAKEN = {}  # what `fastest` printed, for `--json`


def fastest(rounds, variants, parse):
    """`variants`: {name: command}; `parse(output)`: [(what, time, answer)]."""
    best = {}
    for _ in range(rounds):
        for name, cmd in variants.items():
            for what, time, answer in parse(run(*cmd)):
                if time < best.get((what, name), (float("inf"),))[0]:
                    best[what, name] = (time, answer)
    width = max(len(n) for n in variants)
    for what, name in sorted(best, key=lambda k: (k[0], list(variants).index(k[1]))):
        time, answer = best[what, name]
        print(f"{what:<24} {name:<{width}} {time:>10.3f}  {answer}")
        TAKEN[f"{what} {name}".strip()] = time


def peephole(tmp, rounds):
    text = run("build/stage3", HERE / "kernels.my", "lib")
    hot = ["dot64", "dot32", "Frame64.product", "Frame32.product", "Frame64.smooth", "Frame32.smooth",
           "Pixels.blur", "Pixels.blend"]
    built = {"as built": text, "unchecked": rewrite(text, hot)}
    exes = {name: [assemble(tmp, f"k{i}", t)] for i, (name, t) in enumerate(built.items())}
    print("nanoseconds a step")
    fastest(rounds, exes, lambda out: [(n, float(t), a) for n, t, a in map(str.split, out.splitlines())])


def nn(tmp, rounds):
    lib = tmp / "lib"
    shutil.copytree(ROOT / "lib", lib)
    # only std reads raw memory
    algebra = lib / "std/linalg/algebra.my"
    algebra.write_text(algebra.read_text() + "\npub fun address(xs: [float32]) -> int64 { return __list_addr(xs) + 16i64 }\n")
    kernels = lib / "nn/kernels.my"
    stub = "    var i: int64 = 0\n    while i < 9i64 { print({0}); i += 1i64 }\n    return i + {1}\n"
    plain = kernels.read_text()
    # the loops over four rows of the first product, vectors and rest
    first = plain.index("                if quick {\n")
    end = "k3 * ys[r3 + j]\n                }\n"
    four_rows = plain[first:plain.index(end, first) + len(end)]
    text = edit(
        plain,
        ("from .tensor import", "from std.linalg.algebra import address\nfrom .tensor import"),
        ("\nimpl Tensor {",
         "\nfun axpy4(d: int64, y: int64, m: int64, k: int64, across: int64) -> int64 {\n"
         + stub.replace("{0}", "d + y").replace("{1}", "m + k + across")
         + "}\n\nfun dot4(x: int64, y: int64, n: int64, d: int64) -> int64 {\n"
         + stub.replace("{0}", "x + y").replace("{1}", "n + d") + "}\n\nimpl Tensor {"),
        (four_rows, "                calls += axpy4(address(self.data) + 4i64 * (row as int64), address(ys) + 4i64 * (r0 as int64), m as int64, "
           "address(xs) + 4i64 * ((src + (p - 4) * at.across) as int64), at.across as int64)\n"),
        # the list unshared before its address is taken
        ("        for i in 0..n {\n            let row = start + i * m\n",
         "        if self.data.len() > 0 { self.data[0] = self.data[0] }\n        var calls: int64 = 0\n"
         "        for i in 0..n {\n            let row = start + i * m\n"))
    first, last = text.index("                var s0: Real = 0.0"), text.index("                j += 4\n")
    text = (text[:first] + "                calls += dot4(address(xs) + 4i64 * (src as int64), address(ys) + 4i64 * (r0 as int64), "
            "inner as int64, address(self.data) + 4i64 * ((row + j) as int64))\n" + text[last:])
    kernels.write_text(text)
    source = HERE / "probes/networks.my"
    asm = run("build/stage3", source, "lib")
    exes = {"as built": assemble(tmp, "n0", asm)}
    asm = run("build/stage3", source, lib)
    asm = instead_of(instead_of(asm, "nn$kernels$axpy4", "nn_axpy4"), "nn$kernels$dot4", "nn_dot4")
    flags = {"C, scalar": ["-O2", "-fno-tree-vectorize"], "C, SSE2": ["-O3", "-DVECTORS"],
             "C, AVX2": ["-O3", "-DVECTORS", "-mavx2", "-mtune=haswell"],
             "C, AVX2 and fused": ["-O3", "-DVECTORS", "-mavx2", "-mfma", "-mtune=haswell"]}
    for i, (name, fs) in enumerate(flags.items()):
        obj = tmp / f"c{i}.o"
        run("gcc", "-c", "-fno-stack-protector", *fs, HERE / "probes/nn_kernels.c", "-o", obj)
        exes[name] = assemble(tmp, f"v{i}", asm, obj)
    print("milliseconds an epoch, a prediction afterwards")
    for size in (["dense", "3000"], ["cnn", "300"]):
        fastest(rounds, {n: [e, *size] for n, e in exes.items()},
                lambda out: [(w[1], float(w[4]), w[0]) for w in [out.split()]])


def frames(tmp, rounds):
    exes = {}
    # its relative import is of examples/, two folders up
    (tmp / "tests/ui").mkdir(parents=True)
    (tmp / "examples").symlink_to(ROOT / "examples")
    for w, h in ((1280, 800), (1920, 1080), (3840, 2160)):
        bench = tmp / f"tests/ui/frame_{w}.my"
        bench.write_text(edit((ROOT / "tests/ui/frame_bench.my").read_text(), ("800, 600, 2.0", f"{w}, {h}, 2.0")))
        run("build/myla", "build", bench, "--root", tmp, "--stdlib", ROOT / "lib", "-o", tmp / f"f{w}")
        exes[f"{w}x{h}"] = [tmp / f"f{w}"]
    print("milliseconds a whole frame of the to-do example")
    fastest(rounds, exes, lambda out: [("frame", int(re.search(r"paint\): (\d+)", out)[1]) / 1000, "")])


def present(tmp, rounds):
    lib = tmp / "lib"
    shutil.copytree(ROOT / "lib", lib)
    # Wayland's conversion is private, only std reads raw memory, and only its
    # own modules import the window systems': one of the copy's passes them on
    (lib / "std/systems.my").write_text("pub import .window.x11 as x11\npub import .window.wayland as wayland\n")
    wayland, algebra = lib / "std/window/wayland.my", lib / "std/linalg/algebra.my"
    wayland.write_text(edit(wayland.read_text(), ("\nfun put_pixels(", "\npub fun put_pixels(")))
    algebra.write_text(algebra.read_text() + "\npub fun address_of(b: [uint8]) -> int64 { return __list_addr(b) + 16i64 }\n")
    exe = tmp / "present"
    run("build/myla", "build", HERE / "probes/present.my", "--stdlib", lib, "-o", exe)
    print("milliseconds a picture")
    fastest(rounds, {"": [exe]}, lines)


def lines(out):
    """`what milliseconds size/answer` a line, as `fastest` takes them."""
    rows = [line.split() for line in out.splitlines()]
    return [(f"{what} {answer.split('/')[0]}", float(t), answer.split("/")[1]) for what, t, answer in rows]


@contextlib.contextmanager
def server(cmd, ready):
    """A display server run until the block ends, once the file `ready` is there."""
    proc = subprocess.Popen([str(c) for c in cmd], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, env={**os.environ, "XDG_RUNTIME_DIR": str(ready.parent)})
    try:
        for _ in range(400):
            if ready.exists():
                break
            time.sleep(0.05)
        else:
            raise SystemExit(f"{cmd[0]} didn't start")
        yield
    finally:
        proc.terminate()
        proc.wait()


def show(tmp, rounds):
    sizes = ((3840, 2160), (1280, 800))
    os.environ.pop("MYLA_WINDOW", None)
    exe = tmp / "show"
    run("build/myla", "build", HERE / "probes/show.my", "--stdlib", ROOT / "lib", "-o", exe)
    if shutil.which("weston"):
        tmp.chmod(0o700)
        with server(["weston", "--backend=headless", "--renderer=pixman", "--width=4000", "--height=2400",
                     "--socket=probe"], tmp / "probe"):
            for w, h in sizes:
                cmd = ["env", f"XDG_RUNTIME_DIR={tmp}", "WAYLAND_DISPLAY=probe", exe, w, h]
                fastest(rounds, {"Wayland, weston": cmd}, lines)
    if not shutil.which("Xvfb"):
        return
    n = next(n for n in range(90, 200) if not Path(f"/tmp/.X11-unix/X{n}").exists())
    with server(["Xvfb", f":{n}", "-screen", "0", "4000x2400x24", "-nolisten", "tcp", "-noreset"],
                Path(f"/tmp/.X11-unix/X{n}")):
        for w, h in sizes:
            fastest(rounds, {"X11, Xvfb": ["env", "-u", "WAYLAND_DISPLAY", f"DISPLAY=:{n}", exe, w, h]}, lines)
        if not shutil.which("wine"):
            return
        run("build/myla", "build", HERE / "probes/show.my", "--stdlib", ROOT / "lib", "-o", tmp / "show.exe",
            "--target", "x86_64-windows")
        # (Wine aborts with a TMPDIR)
        wine = ["env", "-u", "TMPDIR", f"DISPLAY=:{n}", f"WINEPREFIX={tmp / 'wine'}", "WINEDEBUG=-all"]
        run(*wine, "wineboot", "-i")
        try:
            for w, h in sizes:
                fastest(rounds, {"Windows, Wine": [*wine, "wine", tmp / "show.exe", w, h]}, lines)
        finally:
            subprocess.run([str(c) for c in [*wine, "wineserver", "-k"]])


def tasks(tmp, rounds):
    exe = tmp / "tasks"
    run("build/myla", "build", HERE / "probes/tasks_product.my", "-o", exe)
    print(f"load {os.getloadavg()[0]:.1f} on {os.cpu_count()} processors")
    for n in (128, 256, 512, 1024):
        for _ in range(rounds):
            print(run(exe, n), end="")


def std(tmp, rounds):
    exe = tmp / "std"
    run("build/myla", "build", HERE / "probes/std_work.my", "-o", exe)
    print("milliseconds for a megapixel (the pictures) or a mebibyte (the rest)")
    works = ["blur", "blurgray", "box", "resize", "png", "deflate", "inflate", "sha256", "crc32", "regex"]
    for w in works:
        fastest(rounds, {"": [exe, w, 5]}, lambda out: [(w, float(out.split()[2]), "")])


def images(tmp, rounds):
    run("build/myla", "build", HERE / "probes/image_work.my", "-o", tmp / "images")
    print("milliseconds for a megapixel")
    fastest(rounds, {"": [tmp / "images"]}, lambda out: [(r[:34].strip(), float(r[34:].split()[0]), r[34:].split()[1]) for r in out.splitlines()])


def simd(tmp, rounds, target=(), runner=()):
    run("build/myla", "build", HERE / "probes/simd_loops.my", *target, "-o", tmp / "simd")
    print("nanoseconds a step (a multiply-add, a number, a pixel)")
    fastest(rounds, {"": [*runner, tmp / "simd"]}, lambda out: [(" ".join(r[:-2]), float(r[-2]), r[-1]) for r in map(str.split, out.splitlines())])


def simd_wasm(tmp, rounds):
    simd(tmp, rounds, ["--target", "wasm32-wasi"], ["node", ROOT / "tools/wasm/run.mjs"])
    TAKEN["bytes"] = (tmp / "simd").stat().st_size
    print(f"{TAKEN['bytes']:,} bytes")


def gl(tmp, rounds):
    glue = tmp / "glue.o"
    run("gcc", "-O2", "-c", "-fPIC", HERE / "probes/gl_probe.c", "-o", glue)
    asm = instead_of(run("build/stage3", HERE / "probes/gl.my", "lib"), "gpu_probe", "gl_probe")
    libraries = ["-dynamic-linker", "/lib64/ld-linux-x86-64.so.2", glue, LIBS / "libEGL.so.1", LIBS / "libc.so.6",
                 "-rpath-link", LIBS]
    # arch_prctl(ARCH_SET_FS), the main worker's state, becomes ARCH_SET_GS
    moved = edit(asm, ("%fs", "%gs"), ("movq $4098, %rdi", "movq $4097, %rdi"))
    for name, text in (("workers' state in %fs", asm), ("in %gs", moved)):
        exe = assemble(tmp, "gl", text, *libraries)
        r = subprocess.run([str(exe)], capture_output=True, text=True, env={**os.environ, "MYLA_THREADS": "1"})
        print(f"{name}: exit {r.returncode}\n{r.stdout}", end="")


def main():
    probes = {f.__name__: f for f in (peephole, nn, frames, present, show, tasks, std, images, simd, simd_wasm, gl)}
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rounds", type=int, default=5)
    ap.add_argument("--json", type=Path, metavar="FILE")
    ap.add_argument("probe", choices=probes)
    args = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        probes[args.probe](Path(tmp), args.rounds)
    if args.json:
        kept = json.loads(args.json.read_text()) if args.json.exists() else {}
        args.json.write_text(json.dumps({**kept, args.probe: TAKEN}, indent=1) + "\n")


if __name__ == "__main__":
    main()
