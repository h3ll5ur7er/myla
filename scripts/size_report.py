#!/usr/bin/env python3
"""Where a Myla program's bytes are (MYLA-1730): its code and its constants by
module, its largest functions, and why each of them is there.

    scripts/size_report.py examples/ui_todo.my
    scripts/size_report.py examples/i18n_cli/src/main.my --target wasm32-wasi
    scripts/size_report.py examples/ui_todo.my --without 'ui\\$atspi\\$'
    scripts/size_report.py examples/ui_todo.my --why 'std$dbus$bus$connect'

The compiler (`build/stage3`, or $MYLA_COMPILER) writes the program's
assembly, which names every function, routine and constant; the report takes
the constants' sizes and who refers to whom from that text, and the code's
sizes from the object the target's assembler makes of it (on wasm32, from the
linked module, where the numbers the code refers by have their final length).
What only the names cost (ELF's symbol table, wasm's name section) and the
headers is the rest of the file.

`--without REGEX` counts what would go if the functions whose names match
weren't there: they, and all that only they reach. That is what a feature
costs, where a module's own row isn't: `ui.atspi` is less than half of what it
brings along. `--why NAME` prints the shortest chain of references from the
program's start to NAME. A name is the assembly's without `myla_`:
`std$data$json$parse`, `__drop_list_.str`.

A constant is counted with the module of the functions that use it, or under
"(shared constants)" when several do. A routine the compiler makes for a type
(a drop, a clone, a comparison, a function value's thunk) is counted under
"(routines of types)", the runtime's own under "(runtime)"."""
from __future__ import annotations

import argparse
import collections
import os
import re
import subprocess
import sys
import tempfile

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
TARGETS = ("x86_64-linux", "aarch64-linux", "x86_64-windows", "wasm32-wasi")

# how many bytes one value of a data directive takes
_WIDTH = {".quad": 8, ".int64": 8, ".long": 4, ".int32": 4, ".short": 2, ".byte": 1}
_NAME = re.compile(r"[A-Za-z_.$][\w.$]*")
_LABEL = re.compile(r'^("?)([^\s#:"]+)\1:')
# instructions after which control doesn't reach the next line
_ENDS = ("ret", "jmp", "b", "br", "ud2", "end_function", "syscall", "brk")


class Unit:
    """A function, a routine or a constant: its size in bytes, whether it is
    code, and the names it refers to."""

    def __init__(self, name: str, code: bool):
        self.name, self.code, self.size, self.refs = name, code, 0, set()


def _run(argv: list[str], **kw) -> subprocess.CompletedProcess:
    proc = subprocess.run(argv, capture_output=True, **kw)
    if proc.returncode != 0:
        err = proc.stderr if isinstance(proc.stderr, str) else proc.stderr.decode("utf-8", "replace")
        raise SystemExit(f"{' '.join(argv)} failed:\n{err}")
    return proc


def assembly(path: str, target: str, root: str = "") -> str:
    """The assembly of the program `path` for `target`."""
    compiler = os.environ.get("MYLA_COMPILER", os.path.join(_REPO, "build", "stage3"))
    argv = [compiler, path, os.path.join(_REPO, "lib"), "--target", target]
    return _run(argv + (["--root", root] if root else []), encoding="utf-8").stdout


def parse(asm: str) -> dict[str, Unit]:
    """The units of `asm`, the constants with their sizes, each with the names
    it refers to."""
    sections = {".text": "code", ".data": "data", ".bss": "bss"}
    lines = asm.splitlines()
    units: dict[str, Unit] = {}
    # first the names: a function's own jump labels (`.Lf_3`) are none, a
    # constant's `.L` name is one
    kind = "code"
    for line in lines:
        words = line.split(None, 1)
        if line[:1] in "\t ":
            if words and words[0] in sections: kind = sections[words[0]]
            elif words and words[0] == ".section":
                kind = "data" if re.match(r"\.(rodata|rdata|data)", words[1]) else "bss" if words[1].startswith(".bss") else "other"
            continue
        m = _LABEL.match(line)
        if m and (kind == "data" or kind == "code" and not m[2].startswith(".L")):
            units[m[2]] = Unit(m[2], kind == "code")
    here: Unit | None = None
    kind, last, pending, at = "code", "", 0, 0
    aliases: dict[str, str] = {}
    for line in lines:
        if line[:1] not in "\t ":
            m = _LABEL.match(line)
            if m and m[2] in units:
                # a routine that runs on into the next one
                if here and kind == "code" and here.code and last not in _ENDS: here.refs.add(m[2])
                here = units[m[2]]
                # a string's cell starts with its size and count, before its
                # name (`static_str`)
                here.size += pending
                pending = 0
            continue
        words = line.split(None, 1)
        if not words: continue
        op, rest = words[0], words[1] if len(words) > 1 else ""
        if op in sections or op == ".section":
            kind = sections.get(op) or ("data" if re.match(r"\.(rodata|rdata|data)", rest) else "bss" if rest.startswith(".bss") else "other")
            here, pending, at = None, 0, 0
            continue
        if kind == "code":
            if op == ".set":     # another name of a routine
                alias, of = (w.strip() for w in rest.split(","))
                if of in units: aliases[alias] = of
                continue
            if here is None: continue
            if not op.startswith("."): last = op
            for n in _NAME.findall(rest):
                if n != here.name and (n in units or n.startswith("__")): here.refs.add(n)
        elif kind == "data":
            n = 0
            if op in _WIDTH:
                vals = rest.split(",")
                n = _WIDTH[op] * len(vals)
                for v in _NAME.findall(rest):
                    if v in units and here is not None: here.refs.add(v)
            elif op in (".ascii", ".asciz"):
                n = len(re.sub(r"\\([0-7]{1,3}|.)", "x", rest[1:rest.rindex('"')]).encode("utf-8")) + (op == ".asciz")
            elif op in (".skip", ".zero"):
                n = int(rest.split(",")[0])
            elif op in (".balign", ".p2align"):
                step = int(rest) if op == ".balign" else 1 << int(rest)
                n = -at % step
                at += n
                if here is not None: here.size += n
                # what follows an alignment without a name belongs to the next
                here = None
                continue
            at += n
            if here is not None: here.size += n
            else: pending += n
    for u in units.values(): u.refs = {aliases.get(r, r) for r in u.refs if aliases.get(r, r) in units}
    return units


def _leb(b: bytes, i: int) -> tuple[int, int]:
    r = s = 0
    while True:
        c = b[i]
        i += 1
        r |= (c & 127) << s
        s += 7
        if c < 128: return r, i


def wasm_functions(path: str) -> dict[str, int]:
    """The size of each function of the wasm module `path`, by the names its
    name section gives them."""
    with open(path, "rb") as fh: b = fh.read()
    i, imported, bodies, names = 8, 0, [], {}
    while i < len(b):
        sec = b[i]
        n, i = _leb(b, i + 1)
        end = i + n
        if sec == 2:
            k, j = _leb(b, i)
            for _ in range(k):
                for _ in range(2):
                    l, j = _leb(b, j)
                    j += l
                what = b[j]
                j += 1
                if what == 0:
                    imported += 1
                    _, j = _leb(b, j)
                else:   # a table or memory: a type byte for a table, then limits
                    if what == 1: j += 1
                    flags = b[j]
                    _, j = _leb(b, j + 1)
                    if flags & 1: _, j = _leb(b, j)
        elif sec == 10:
            k, j = _leb(b, i)
            for _ in range(k):
                l, body = _leb(b, j)
                bodies.append(body + l - j)
                j = body + l
        elif sec == 0:
            l, j = _leb(b, i)
            if b[j:j + l] == b"name":
                j += l
                while j < end:
                    sub = b[j]
                    l, j = _leb(b, j + 1)
                    if sub == 1:
                        k, q = _leb(b, j)
                        for _ in range(k):
                            ix, q = _leb(b, q)
                            m, q = _leb(b, q)
                            names[ix] = b[q:q + m].decode("utf-8")
                            q += m
                    j += l
        i = end
    return {names.get(imported + k, f"function {k}"): size for k, size in enumerate(bodies)}


def measure(asm: str, units: dict[str, Unit], target: str, tmp: str) -> None:
    """The code's sizes, from the object of `asm`, put into `units`."""
    src, obj, out = (os.path.join(tmp, n) for n in ("a.s", "a.o", "a.out"))
    with open(src, "w", encoding="utf-8") as fh: fh.write(asm)
    triple = {"x86_64-linux": "x86_64-linux-gnu", "aarch64-linux": "aarch64-linux-gnu", "x86_64-windows": "x86_64-pc-windows-msvc",
              "wasm32-wasi": "wasm32-wasi"}[target]
    features = ["-mtail-call", "-mbulk-memory", "-mnontrapping-fptoint", "-msign-ext", "-msimd128"] if target == "wasm32-wasi" else []
    _run(["clang", "--target=" + triple, *features, "-c", "-o", obj, src])
    if target == "wasm32-wasi":
        _run(["wasm-ld", "--stack-first", "-z", "stack-size=8388608", "--strip-debug", "--compress-relocations", "-o", out, obj])
        for name, size in wasm_functions(out).items():
            if name in units: units[name].size = size
        return
    sizes = _run(["llvm-size", "-A", obj], encoding="utf-8").stdout
    end = int(re.search(r"^\.text\s+(\d+)", sizes, re.M)[1])
    at: list[tuple[int, str]] = []
    for line in _run(["llvm-nm", "-n", obj], encoding="utf-8").stdout.splitlines():
        m = re.match(r"([0-9a-f]+) [tT] (\S+)$", line)
        if m and m[2] in units: at.append((int(m[1], 16), m[2]))
    for (start, name), (stop, _) in zip(at, at[1:] + [(end, "")]): units[name].size = stop - start


def plain(name: str) -> str:
    return name.removeprefix("myla_")


def module_of(name: str, code: bool = True) -> str:
    """The module a function's name says it is of."""
    n = plain(name)
    if n.startswith("_"): return "(routines of types)" if name.startswith("myla_") else "(runtime)"
    n = n.split("__")[0]
    parts = n.split("$")
    return ".".join(parts[:-1]) if len(parts) > 1 and parts[0] else "(the program)"


def reached(units: dict[str, Unit], without: re.Pattern | None = None) -> dict[str, str]:
    """The units reached from the start, each with the one that first reaches
    it, those whose name matches `without` left out."""
    start = "_start" if "_start" in units else next(iter(units))
    roots = [start] + [n for n in ("__env_plain_routines", "__drop_routines") if n in units]
    came = {r: "" for r in roots}
    queue = collections.deque(roots)
    while queue:
        n = queue.popleft()
        for r in units[n].refs:
            if r not in came and not (without and without.search(plain(r))):
                came[r] = n
                queue.append(r)
    return came


def owners(units: dict[str, Unit]) -> dict[str, str]:
    """Each unit's module: a constant's by who uses it."""
    users: dict[str, set[str]] = collections.defaultdict(set)
    for u in units.values():
        for r in u.refs:
            if not units[r].code: users[r].add(u.name)
    out: dict[str, str] = {}

    def owner(n: str, seen: tuple[str, ...] = ()) -> str:
        if n in out: return out[n]
        if units[n].code: out[n] = module_of(n)
        elif n in seen: return ""
        else:
            mods = {owner(u, seen + (n,)) for u in users[n]} - {""}
            out[n] = mods.pop() if len(mods) == 1 else "(shared constants)" if mods else "(runtime)"
        return out[n]
    sys.setrecursionlimit(100_000)
    for n in units: owner(n)
    return out


def report(path: str, target: str, root: str, top: int, without: list[str], why: str) -> None:
    asm = assembly(path, target, root)
    units = parse(asm)
    with tempfile.TemporaryDirectory() as tmp: measure(asm, units, target, tmp)
    came = reached(units)
    if why:
        full = why if why in units else "myla_" + why
        if full not in came: raise SystemExit(f"{why}: {'not reached from the start' if full in units else 'not in the program'}")
        chain = [full]
        while came[chain[-1]]: chain.append(came[chain[-1]])
        for k, n in enumerate(reversed(chain)): print(f"{'  ' * min(k, 20)}{plain(n)}  ({units[n].size:,})")
        return
    code, data = (sum(u.size for u in units.values() if u.code == c) for c in (True, False))
    print(f"{path} for {target}: code {code:,}, constants {data:,}, together {code + data:,} bytes")
    if without:
        for pattern in without:
            left = reached(units, re.compile(pattern))
            gone = [units[n] for n in came if n not in left]
            print(f"  without {pattern}: {sum(u.size for u in gone):,} bytes less (code {sum(u.size for u in gone if u.code):,}, {len(gone):,} names)")
            by = collections.Counter()
            for u in gone: by[module_of(u.name) if u.code else "(constants)"] += u.size
            for m, n in by.most_common(top): print(f"    {n:>10,}  {m}")
        return
    own = owners(units)
    table: dict[str, list[int]] = collections.defaultdict(lambda: [0, 0, 0])
    for u in units.values():
        row = table[own[u.name]]
        row[0 if u.code else 1] += u.size
        row[2] += u.code
    print(f"\n{'code':>10} {'constants':>10} {'together':>10} {'functions':>9}  module")
    rows = sorted(table.items(), key=lambda kv: -kv[1][0] - kv[1][1])
    for m, (c, d, n) in rows: print(f"{c:>10,} {d:>10,} {c + d:>10,} {n:>9,}  {m}")
    print(f"\nthe {top} largest functions")
    for u in sorted((u for u in units.values() if u.code), key=lambda u: -u.size)[:top]: print(f"{u.size:>10,}  {plain(u.name)}")
    print(f"\nthe {top} largest constants, with a user of each")
    for u in sorted((u for u in units.values() if not u.code), key=lambda u: -u.size)[:top]:
        user = next((plain(v.name) for v in units.values() if u.name in v.refs), "")
        print(f"{u.size:>10,}  {u.name}  {user}")
    idle = [u for u in units.values() if u.name not in came]
    if idle: print(f"\nin the program but not reached from its start: {sum(u.size for u in idle):,} bytes in {len(idle):,} names")
    for u in sorted(idle, key=lambda u: -u.size)[:top]: print(f"{u.size:>10,}  {plain(u.name)}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--target", default="x86_64-linux", choices=TARGETS)
    ap.add_argument("--root", default="", help="the project's root (its src/), for a file whose imports need it")
    ap.add_argument("--top", type=int, default=20)
    ap.add_argument("--without", action="append", default=[], metavar="REGEX")
    ap.add_argument("--why", default="", metavar="NAME")
    a = ap.parse_args()
    report(a.file, a.target, a.root, a.top, a.without, a.why)


if __name__ == "__main__":
    main()
