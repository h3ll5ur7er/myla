#!/usr/bin/env python3
"""The Ubuntu packages CI's jobs install, and the tools they must have after it.

Used by .github/actions/packages, a step of each job that needs packages:

    ci_packages.py key GROUP            the cache's key, as a line for $GITHUB_OUTPUT
    ci_packages.py install GROUP DIR    install GROUP from DIR's .deb files; when they
                                        aren't there, download them into DIR first
    ci_packages.py check GROUP          fail, naming each tool of GROUP that isn't there

A test that needs a tool skips where it is missing, so a tool CI has lost would
go unnoticed: `check` fails the job instead. docs/Development/Testing.md says
which tests need which package.

What varied was the download (MYLA-2515): 8 to 30 seconds usually, 821 on 28
December 2026 and up to 2,994 in November, from a mirror that was slow and not
down, so apt never went to the next one. Hence the .deb files are cached, and a
download that takes too long is ended and goes on from another mirror.
"""
from __future__ import annotations

import glob
import hashlib
import os
import platform
import shutil
import subprocess
import sys
from typing import Callable, NamedTuple


class Group(NamedTuple):
    packages: list[str]
    # commands on PATH, and names of PROBES
    tools: list[str]
    # installed after `packages`, without what they recommend
    bare: list[str] = []


CLANG = ["clang", "lld"]
CLANG_TOOLS = ["clang", "ld.lld", "wasm-ld", "lld-link"]
LLVM_TOOLS = ["llvm-dlltool", "llvm-nm", "llvm-size", "llvm-readobj", "llvm-dwarfdump", "llvm-symbolizer", "llvm-objdump",
              "llvm-objcopy"]
# the buses (std.dbus, the AT-SPI bridge) and X11's window managers
DESKTOP = ["dbus-daemon", "dbus-bin", "libglib2.0-bin", "at-spi2-core", "python3-gi", "gir1.2-atspi-2.0",
           "xvfb", "openbox", "twm", "xdotool", "x11-utils"]
DESKTOP_TOOLS = ["dbus-daemon", "dbus-send", "dbus-monitor", "gdbus", "at-spi2-registryd", "Atspi for Python",
                 "Xvfb", "openbox", "twm", "xdotool", "xprop", "mutter", "libxkbcommon", "xkb-data"]
# what Playwright's `install-deps chromium` installs on Ubuntu 24.04 (the same in
# 1.63 and 1.65); Chromium says which library it lacks, and its tests fail
CHROMIUM = """xvfb fonts-noto-color-emoji fonts-unifont libfontconfig1 libfreetype6 xfonts-cyrillic xfonts-scalable
    fonts-liberation fonts-ipafont-gothic fonts-wqy-zenhei fonts-tlwg-loma-otf fonts-freefont-ttf
    libasound2t64 libatk-bridge2.0-0t64 libatk1.0-0t64 libatspi2.0-0t64 libcairo2 libcups2t64 libdbus-1-3 libdrm2 libgbm1
    libglib2.0-0t64 libnspr4 libnss3 libpango-1.0-0 libx11-6 libxcb1 libxcomposite1 libxdamage1 libxext6 libxfixes3
    libxkbcommon0 libxrandr2""".split()

GROUPS = {
    # valgrind counts the instructions that test_check_cost and others bound; ibus
    # with a Vietnamese engine is test_ui_input_method's
    "burn": Group(["gdb", "lldb", *CLANG, "llvm", *DESKTOP],
                  ["gdb", "lldb", "an instruction counter", "ibus-daemon", "ibus-unikey", *CLANG_TOOLS, *LLVM_TOOLS, *DESKTOP_TOOLS,
                   "weston", "sway", "swaymsg", "labwc", "mutter", "pipewire", "grim", "wl-copy", "wl-paste"],
                  ["weston", "sway", "labwc", "mutter", "pipewire", "grim", "wl-clipboard", "libxkbcommon0", "xkb-data",
                   "valgrind", "ibus", "ibus-unikey"]),
    # test_window_wayland's compositors run on x86-64 only; mutter is one of
    # test_window_bare's window managers too
    "burn-arm64": Group(["gdb", *CLANG, "llvm", *DESKTOP],
                        ["gdb", *CLANG_TOOLS, *LLVM_TOOLS, *DESKTOP_TOOLS],
                        ["mutter", "libxkbcommon0", "xkb-data"]),
    "texts": Group(["gdb", *CLANG], ["gdb", *CLANG_TOOLS]),
    "wasm": Group(CLANG, CLANG_TOOLS),
    "browser": Group(CLANG, CLANG_TOOLS, CHROMIUM),
    "windows": Group([*CLANG, "llvm"], [*CLANG_TOOLS, "llvm-dlltool"]),
    # the wasm versions in C need a libc for WASI and clang's helpers for wasm
    "benchmarks": Group([*CLANG, "wasi-libc", "libclang-rt-18-dev-wasm32", "valgrind"],
                        ["gcc", *CLANG_TOOLS, "a C program for WASI", "an instruction counter"]),
    "gdb": Group(["gdb"], ["gdb"]),
    "just": Group(["just"], ["just"]),
}

# what isn't a command on PATH: whether it is there
PROBES: dict[str, Callable[[], bool]] = {
    "at-spi2-registryd": lambda: os.path.exists("/usr/libexec/at-spi2-registryd"),
    "Atspi for Python": lambda: python("import gi; gi.require_version('Atspi', '2.0'); from gi.repository import Atspi"),
    "libxkbcommon": lambda: python("import ctypes; ctypes.CDLL('libxkbcommon.so.0')"),
    "xkb-data": lambda: os.path.exists("/usr/share/X11/xkb/rules/evdev"),
    "a C program for WASI": lambda: subprocess.run(
        ["clang", "--target=wasm32-wasi", "--sysroot=/usr", "-x", "c", "-", "-lm", "-o", "/dev/null"],
        input=b"#include <stdio.h>\nint main(void) { return puts(\"\") < 0; }\n", capture_output=True).returncode == 0,
    "ibus-unikey": lambda: os.path.exists("/usr/share/ibus/component/unikey.xml"),
    # (that it is there isn't enough: valgrind ends at an instruction it doesn't know)
    "an instruction counter": lambda: shutil.which("valgrind") is not None and b"Collected" in subprocess.run(
        ["valgrind", "--tool=callgrind", "--callgrind-out-file=/dev/null", "true"], capture_output=True).stderr,
}

# the seconds a download may take before it goes on from the next mirror; the
# last has no limit but the job's
LIMITS = [90, 180, None]
# the runner image's list of mirrors, the first to be asked at the top
MIRRORS = "/etc/apt/apt-mirrors.txt"
SUDO = [] if not hasattr(os, "geteuid") or os.geteuid() == 0 else ["sudo"]

Apt = Callable[[list[str], "int | None"], bool]


def python(code: str) -> bool:
    # (apt's own Python, for which python3-gi is)
    return subprocess.run(["/usr/bin/python3", "-c", code], capture_output=True).returncode == 0


def key(group: str) -> str:
    """The .deb files that fit depend on what the machine has: its installed
    packages are part of the key, so another runner image downloads its own."""
    installed = subprocess.run(["dpkg-query", "-W"], capture_output=True, text=True, check=True).stdout
    said = "\n".join([*GROUPS[group].packages, "--", *GROUPS[group].bare, "--", installed])
    return f"apt-{group}-{platform.machine()}-{hashlib.sha256(said.encode()).hexdigest()[:20]}"


def apt_in(debs: str) -> Apt:
    """apt-get with its .deb files in `debs`, ended after some seconds."""
    def apt(words: list[str], limit: int | None) -> bool:
        ended = ["timeout", "-k", "10", str(limit)] if limit else []
        argv = [*SUDO, "env", "DEBIAN_FRONTEND=noninteractive", *ended, "apt-get", "-y", "-o", f"Dir::Cache::archives={debs}",
                # a line per package instead of a progress bar's; no fsync per file, as the machine is thrown away
                "-o", "DPkg::Use-Pty=0", "-o", "DPkg::Options::=--force-unsafe-io", *words]
        print("+", *argv, flush=True)
        return subprocess.run(argv).returncode == 0
    return apt


def next_mirror() -> None:
    """Takes the first mirror off the image's list, if two remain."""
    try:
        with open(MIRRORS, encoding="utf-8") as fh:
            mirrors = fh.read().splitlines()
    except OSError:
        return
    if len(mirrors) > 2:
        print(f"without the mirror {mirrors[0].split()[0]}", flush=True)
        subprocess.run([*SUDO, "sed", "-i", "1d", MIRRORS], check=True)


def install(group: str, debs: str, apt: Apt, other_mirror: Callable[[], None] = next_mirror) -> None:
    cached = sorted(glob.glob(os.path.join(debs, "*.deb")))
    if cached:
        # (all that was recommended is among them)
        if apt(["install", "--no-download", "--no-install-recommends", *cached], None):
            return
        print(f"::warning::the cached packages of '{group}' don't install: downloading them")
        for deb in cached:
            os.remove(deb)
    updated = False
    for packages, bare in ((GROUPS[group].packages, []), (GROUPS[group].bare, ["--no-install-recommends"])):
        if not packages:
            continue
        words = ["install", *bare, *packages]
        for limit in LIMITS:
            updated = updated or apt(["update", "-q"], limit)
            # (what a download got so far is kept, and the next goes on from it)
            if updated and apt([*words, "--download-only"], limit):
                break
            updated = False
            other_mirror()
        else:
            raise SystemExit(f"the packages of '{group}' can't be downloaded")
        if not apt(words, None):
            raise SystemExit(f"the packages of '{group}' don't install")


def missing(group: str) -> list[str]:
    return [t for t in GROUPS[group].tools if not (PROBES[t]() if t in PROBES else shutil.which(t))]


def main() -> int:
    command, group, *rest = sys.argv[1:]
    if command == "key":
        print(f"key={key(group)}")
    elif command == "install":
        debs = os.path.abspath(rest[0])
        os.makedirs(os.path.join(debs, "partial"), exist_ok=True)
        install(group, debs, apt_in(debs))
        # apt's own, which the cache couldn't read
        subprocess.run([*SUDO, "rm", "-rf", os.path.join(debs, "partial"), os.path.join(debs, "lock")], check=True)
    elif command == "check":
        if gone := missing(group):
            print(f"::error::'{group}' (scripts/ci_packages.py) lacks {', '.join(gone)}: tests would skip")
            return 1
        print(f"{len(GROUPS[group].tools)} tools there:", *GROUPS[group].tools)
    else:
        raise SystemExit(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
