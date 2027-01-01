#!/usr/bin/env python3
"""test_faults.py: do a module's tests notice when the module is wrong?
(MYLA-2556, D990)

    scripts/test_faults.py lib/std/path.my                  # a sample of 40 faults
    scripts/test_faults.py lib/std/path.my --faults 0       # every fault
    scripts/test_faults.py lib/ui/menu.my --tests tests/ui/menu_test.my
    scripts/test_faults.py selfhost/objects.my --suite test_trait_objects
    scripts/test_faults.py lib/std/path.my --list           # name them, run nothing
    scripts/test_faults.py lib/std/path.my --at 78:19       # one of them again

It puts one small fault at a time into a copy of the module, runs the tests
that should notice, and names the faults that none did, by function. The
kinds of fault:

    compare   `<` for `<=`, `==` for `!=`, ...
    operator  `+` for `-`, `&&` for `||`, `<<` for `>>`, a `!` left out, ...
    constant  a number one more, `true` for `false`
    branch    an `if` whose condition never holds
    statement a call, an assignment, a `break` or `continue` left out
    return    `return` with the type's empty value (0, "", None, []), a bool's opposite

The tokens and their places are the compiler's own (`selfhost/lex_main.my`),
so a fault never lands in a comment or a string. No fault is put into the
tests: attributes, test functions, `#preview` functions, and private functions
only tests use. Nor into what a `panic` or `assert` says or a `StringBuilder`'s
size.

The tests are the module's own `#test` cases, then every `--tests` file (for
`lib/ui/x.my` the `tests/ui/x*_test.my`, for `lib/nn` all of `tests/nn`, for a
package of `lib/std` its `cases.my`, without being asked), then, for a fault
nothing before noticed, the burn suites named with `--suite` or a shell
`--command`, run in the copy of the repository. The copy is a tree of links
with one real file in it; what a test writes stays in the copy. For a module of
`selfhost/` a suite builds its tools anew for each fault, a minute or two each:
ask it of few (`--at`).

A fault that doesn't compile isn't counted. One that makes a test run past its
limit counts as noticed. One whose run the system killed (signal 9: the machine
was out of memory) is not known: it counts neither way, and the report names it,
to be run again (`--at`). The faults are drawn by `--seed`, from each function in turn, so
that a small sample sees many functions; the same seed gives the same faults.

What is left over needs a reader: a survivor is a gap, a test that can't fail,
or an equivalent fault, which changes nothing a caller can see
(docs/Development/Test-quality.md).
"""

from __future__ import annotations

import argparse
import collections
import concurrent.futures
import dataclasses
import glob
import json
import os
import random
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

try:
    import resource
except ImportError:     # Windows, where the script doesn't run, but its tests are found
    resource = None

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

COMPARE = {"==": "!=", "!=": "==", "<": "<=", "<=": "<", ">": ">=", ">=": ">"}
OPERATOR = {"&&": "||", "||": "&&", "+": "-", "-": "+", "*": "/", "/": "*", "%": "/", "&": "|", "|": "&", "^": "&",
            "<<": ">>", ">>": "<<"}
OPENERS, CLOSERS = {"LPAREN", "LBRACE", "LBRACKET"}, {"RPAREN", "RBRACE", "RBRACKET"}
# what ends a value, so that an operator after it has two operands
VALUE_END = {"IDENT", "INT", "FLOAT", "CHAR", "STRING", "RPAREN", "RBRACKET", "SELF", "TRUE", "FALSE", "QUESTION"}
# calls whose arguments only say something, or only size something
SILENT = {"panic", "assert", "assert_eq", "StringBuilder"}
INTS = re.compile(r"u?int(8|16|32|64)?$")
MEMORY = 3 << 30        # all jobs' together: a fault that never stops pushing ends here
# how a run says that something in it was killed: `myla test --native` of its
# harness, Python's subprocess, a shell
KILLED = re.compile(r"ended with status (-9|137)\b|SIGKILL|exit status (-9|137)\b|^Killed$|: +\d+ Killed ", re.M)


@dataclasses.dataclass(frozen=True)
class Token:
    kind: str
    start: int          # offsets into the source
    end: int
    line: int
    col: int


@dataclasses.dataclass
class Function:
    name: str           # `f`, `T.m`, or `const C`
    first: int          # its first token and the one after its last
    after: int
    result: str         # its result's type as written without spaces; "" for none
    public: bool
    cases: int          # `#test(...)[...]` cases
    is_test: bool       # a bare `#test`, or a `#preview`


@dataclasses.dataclass(frozen=True)
class Fault:
    line: int
    col: int
    start: int
    end: int
    text: str           # what stands there instead
    kind: str
    function: str

    def applied(self, source: str) -> str:
        return source[:self.start] + self.text + source[self.end:]

    def says(self, source: str) -> str:
        def short(s: str) -> str:
            s = " ".join(s.split())
            return s if len(s) <= 60 else s[:57] + "..."
        was = short(source[self.start:self.end])
        return f"{was} left out" if self.text == "" else f"{was} -> {short(self.text)}"


# ---- reading the module ----

_LINE = re.compile(r'^(\w+) (\d+) (\d+) .* end=(\d+):(\d+)$')


def tokens_of(source: str, dump: str) -> list[Token]:
    """The tokens of `source` from lex_main's `dump`: those that stand in the
    source as such (an f-string's are made up but for its holes' own)."""
    starts = [0]
    for line in source.split("\n"):
        starts.append(starts[-1] + len(line) + 1)
    out: list[Token] = []
    for row in dump.split("\n"):
        m = _LINE.match(row)
        if not m or m.group(1) == "EOF":
            continue
        line, col, eline, ecol = (int(g) for g in m.groups()[1:])
        start, end = starts[line - 1] + col - 1, starts[eline - 1] + ecol - 1
        # made up tokens share the f-string's place; the first of them (the
        # name `format`) stays as one value
        if out and start < out[-1].end and m.group(1) != "NEWLINE":
            continue
        if m.group(1) == "IDENT" and source[start:start + 2] == 'f"':
            out.append(Token("STRING", start, _string_end(source, start + 1), line, col))
            continue
        out.append(Token(m.group(1), start, end, line, col))
    return out


def _string_end(source: str, at: int) -> int:
    """The offset after the string that opens at `at`, an f-string's holes
    with the strings in them included."""
    i, depth = at + 1, 0
    while i < len(source):
        c = source[i]
        if c == "\\":
            i += 1
        elif depth == 0 and c == '"':
            return i + 1
        elif c == '"':
            i = _string_end(source, i) - 1
        elif source[i:i + 2] in ("{{", "}}") and depth == 0:
            i += 1
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
        i += 1
    return i


def _matching(toks: list[Token], i: int) -> int:
    """The index of the bracket that closes the one at `i`."""
    depth = 0
    while i < len(toks):
        if toks[i].kind in OPENERS:
            depth += 1
        elif toks[i].kind in CLOSERS:
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return len(toks) - 1


def _to_end(toks: list[Token], i: int, stop: set[str]) -> int:
    """The first token from `i` on, outside brackets, that is of a kind in
    `stop` or closes a bracket opened before `i`."""
    while i < len(toks):
        if toks[i].kind in stop or toks[i].kind in CLOSERS:
            return i
        i = _matching(toks, i) + 1 if toks[i].kind in OPENERS else i + 1
    return len(toks) - 1


def functions_of(source: str, toks: list[Token]) -> tuple[list[Function], list[tuple[int, int]]]:
    """The module's functions, methods and constants, and the token ranges
    of its attributes."""
    def text(i: int) -> str:
        return source[toks[i].start:toks[i].end]
    out: list[Function] = []
    attributes: list[tuple[int, int]] = []
    owners: list[tuple[int, str]] = []      # (the closing brace, the type) of the impl we are in
    cases, is_test, public = 0, False, False
    i = 0
    while i < len(toks):
        kind = toks[i].kind
        while owners and i > owners[-1][0]:
            owners.pop()
        if kind == "NEWLINE" or kind == "ASYNC":
            i += 1
        elif kind == "PUB":
            public = True
            i += 1
        elif kind == "HASH":
            end = _to_end(toks, i, {"NEWLINE"})
            words = [text(j) for j in range(i + 1, min(end, i + 3))]
            if words[:1] == ["test"]:
                bare = len(words) == 1
                cases, is_test = cases + (not bare), is_test or bare
            elif words[:1] == ["preview"]:
                is_test = True
            attributes.append((i, end))
            i = end
        elif kind in ("IMPL", "TRAIT"):
            brace = _to_end(toks, i, {"LBRACE"})
            words = source[toks[i].end:toks[brace].start]
            owner = re.split(r"\bfor\b", words)[-1].strip()
            owner = re.sub(r"^<[^>]*>\s*", "", owner)
            owners.append((_matching(toks, brace), owner if owner.startswith("[") else re.split(r"[<:\s]", owner)[0]))
            cases, is_test, public = 0, False, False
            i = brace + 1
        elif kind == "FUN":
            name = text(i + 1)
            head = _to_end(toks, i, {"LBRACE", "NEWLINE"})
            arrow = next((j for j in range(i, head) if toks[j].kind == "ARROW"
                          and _to_end(toks, i, {"ARROW", "LBRACE"}) == j), -1)
            result = re.sub(r"\s", "", source[toks[arrow].end:toks[head].start]) if arrow >= 0 else ""
            if toks[head].kind == "LBRACE":
                after = _matching(toks, head) + 1
                full = f"{owners[-1][1]}.{name}" if owners else name
                # (another file's `impl` of the type may call a `priv`
                # method, so every method counts as public)
                out.append(Function(full, head, after, result, public or bool(owners), cases, is_test))
                i = after
            else:
                i = head        # a trait's signature
            cases, is_test, public = 0, False, False
        elif kind == "CONST":
            end = _to_end(toks, i, {"NEWLINE"})
            assign = next((j for j in range(i, end) if toks[j].kind == "ASSIGN"), end)
            out.append(Function(f"const {text(i + 1)}", assign, end, "", True, 0, False))
            cases, is_test, public = 0, False, False
            i = end
        elif kind == "IDENT" and text(i) == "view" and i + 2 < len(toks) and toks[i + 1].kind == "IDENT":
            brace = _to_end(toks, i, {"LBRACE", "NEWLINE"})
            after = _matching(toks, brace) + 1 if toks[brace].kind == "LBRACE" else brace
            out.append(Function(f"view {text(i + 1)}", brace, after, "", True, 0, is_test))
            cases, is_test, public = 0, False, False
            i = after
        else:
            # a type's declaration: past its body
            end = i + 1
            if kind in ("STRUCT", "ENUM", "ACTOR"):
                brace = _to_end(toks, i, {"LBRACE", "NEWLINE"})
                if kind == "ACTOR" and toks[brace].kind == "LBRACE":
                    owners.append((_matching(toks, brace), text(i + 1)))
                    end = brace + 1
                else:
                    end = _matching(toks, brace) + 1 if toks[brace].kind == "LBRACE" else brace
                cases, is_test, public = 0, False, False
            i = end
    return out, attributes


def only_for_tests(source: str, toks: list[Token], functions: list[Function]) -> set[str]:
    """The private functions nothing but the module's tests uses: a case's
    fixture, or a function that exists to carry cases."""
    users: dict[str, set[str]] = collections.defaultdict(set)
    for f in functions:
        for t in toks[f.first:f.after]:
            word = source[t.start:t.end]
            # (an f-string's holes call functions too)
            for name in [word] if t.kind == "IDENT" else re.findall(r"\w+", word) if word.startswith('f"') else []:
                users[name].add(f.name)
    tests = {f.name for f in functions if f.is_test}
    while True:
        more = {f.name for f in functions if not f.public and f.name not in tests
                and f.name.split(".")[-1] != "main"
                and users[f.name.split(".")[-1]] <= tests | {f.name}}
        if not more:
            return tests
        tests |= more


def plain_result(result: str, value: str) -> str:
    """What a `return value` of the type `result` gives instead; "" when
    there is no simple other value."""
    if INTS.match(result):
        return "0" if value != "0" else "1"
    if result == "bool":
        return {"true": "false", "false": "true"}.get(value, f"!({value})")
    if re.match(r"float(32|64)?$", result):
        return "0.0" if value != "0.0" else "1.0"
    if result == "str":
        return '""' if value != '""' else '"?"'
    if result.startswith("Option<") and value != "None":
        return "None"
    if result.startswith("[") and value not in ("[]", "[:]"):
        return "[:]" if _is_map(result) else "[]"
    return ""


def _is_map(result: str) -> bool:
    depth = 0
    for c in result:
        depth += (c in "[(<") - (c in "])>")
        if c == ":" and depth == 1:
            return True
    return False


def faults_in(source: str, toks: list[Token], f: Function) -> list[Fault]:
    """Every fault of the kinds above in one function's body."""
    out: list[Fault] = []

    def text(i: int) -> str:
        return source[toks[i].start:toks[i].end]

    def put(first: int, last: int, new: str, kind: str) -> None:
        t = toks[first]
        out.append(Fault(t.line, t.col, t.start, toks[last].end, new, kind, f.name))

    i = f.first
    while i < f.after:
        t, word = toks[i], text(i)
        before = toks[i - 1].kind if i > f.first else "LBRACE"
        after_value = before in VALUE_END
        if t.kind == "IDENT" and word in SILENT and toks[i + 1].kind == "LPAREN":
            # the call may be left out, its arguments are not worth a fault
            end = _matching(toks, i + 1)
            if before in ("NEWLINE", "LBRACE", "RBRACE") and word != "StringBuilder":
                put(i, end, "", "statement")
            i = end + 1
            continue
        if before in ("NEWLINE", "LBRACE", "RBRACE", "SEMI") and t.kind in ("IDENT", "SELF", "AWAIT", "BREAK", "CONTINUE"):
            end = _to_end(toks, i, {"NEWLINE", "SEMI"})
            kinds = []
            j = i
            while j < end:
                kinds.append(toks[j].kind)
                j = _matching(toks, j) + 1 if toks[j].kind in OPENERS else j + 1
            does = t.kind in ("BREAK", "CONTINUE") or "ASSIGN" in kinds or toks[end - 1].kind in ("RPAREN", "RBRACE")
            if does and "FATARROW" not in kinds and "COLON" not in kinds and end > i:
                put(i, end - 1, "", "statement")
        if t.kind == "IF" and toks[i + 1].kind not in ("LET", "VAR"):
            brace = _to_end(toks, i + 1, {"LBRACE", "NEWLINE"})
            if toks[brace].kind == "LBRACE":
                cond = source[toks[i + 1].start:toks[brace - 1].end]
                put(i + 1, brace - 1, f"false && ({cond})", "branch")
        if t.kind == "RETURN":
            end = _to_end(toks, i + 1, {"NEWLINE", "SEMI"})
            if end > i + 1:
                value = source[toks[i + 1].start:toks[end - 1].end]
                new = plain_result(f.result, value)
                if new:
                    put(i + 1, end - 1, new, "return")
        pair = i + 1 < f.after and toks[i + 1].start == t.end and word + text(i + 1) in ("<<", ">>")
        if pair and after_value:
            put(i, i + 1, OPERATOR[word * 2], "operator")
            i += 2
            continue
        if word in COMPARE and after_value and before != "DOTDOT":
            put(i, i, COMPARE[word], "compare")
        elif word in OPERATOR and after_value and t.kind != "STRING":
            put(i, i, OPERATOR[word], "operator")
        elif t.kind == "BANG":
            put(i, i, "", "operator")
        elif t.kind == "TRUE":
            put(i, i, "false", "constant")
        elif t.kind == "FALSE":
            put(i, i, "true", "constant")
        elif t.kind == "INT" and before != "DOT":
            m = re.match(r"([0-9][0-9_]*)([iu]\d+)?$", word)
            if m:
                put(i, i, str(int(m.group(1).replace("_", "")) + 1) + (m.group(2) or ""), "constant")
            elif re.match(r"0[xX][0-9a-fA-F]", word):
                # the first digit, as a suffix may follow the last
                put(i, i, word[:2] + ("1" if word[2] == "0" else "0") + word[3:], "constant")
        elif t.kind == "FLOAT":
            put(i, i, str((int(word[0]) + 1) % 10) + word[1:] if word[0].isdigit() else word, "constant")
        i += 1
    return [x for x in out if source[x.start:x.end] != x.text]


def all_faults(source: str, dump: str) -> tuple[list[Fault], list[Function], set[str]]:
    """The module's faults, its functions, and those of them only tests use
    (which have no faults here)."""
    toks = tokens_of(source, dump)
    functions, _ = functions_of(source, toks)
    tests = only_for_tests(source, toks, functions)
    faults = [x for f in functions if f.name not in tests for x in faults_in(source, toks, f)]
    return faults, functions, tests


def sample(faults: list[Fault], many: int, seed: int) -> list[Fault]:
    """`many` of `faults` in a drawn order that takes one of each function
    before a second of any; all of them, in the source's order, for 0."""
    if many == 0:
        return faults
    rng = random.Random(seed)
    of: dict[str, list[Fault]] = collections.defaultdict(list)
    for x in faults:
        of[x.function].append(x)
    names = sorted(of)
    rng.shuffle(names)
    for name in names:
        rng.shuffle(of[name])
    out: list[Fault] = []
    round_ = 0
    while len(out) < min(many, len(faults)):
        out += [of[n][round_] for n in names if round_ < len(of[n])]
        round_ += 1
    return out[:many]


# ---- running the tests ----

# the folders a run may put files into (a picture that differs is written
# beside the pinned one): folders of the copy's own, links to their files
OWN = ("examples", "lib", "selfhost", "tests", "tools")


def scratch(module: str, root: str) -> str:
    """A copy of the repository in `root` in which only `module` (relative)
    is a file of its own: the rest are links. Returns the copy's path of it."""
    os.makedirs(os.path.join(root, "build"), exist_ok=True)
    for name in os.listdir(REPO):
        if name not in ("build", ".git", *OWN):
            os.symlink(os.path.join(REPO, name), os.path.join(root, name))
    for top in OWN:
        for at, folders, files in os.walk(os.path.join(REPO, top)):
            there = os.path.join(root, os.path.relpath(at, REPO))
            os.makedirs(there, exist_ok=True)
            for name in files:
                os.symlink(os.path.join(at, name), os.path.join(there, name))
            folders[:] = [f for f in folders if f not in ("node_modules", "__pycache__")]
    path = os.path.join(root, module)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.lexists(path):
        os.remove(path)
    shutil.copy(os.path.join(REPO, module), path)
    return path


@dataclasses.dataclass
class Run:
    outcome: str        # passed, failed, late, broken (didn't compile), killed (by the system)
    seconds: float
    says: str


def run(command: list[str] | str, cwd: str, limit: float, memory: int = MEMORY) -> Run:
    """One run of tests, ended with everything it started after `limit`
    seconds."""
    def bounded() -> None:
        resource.setrlimit(resource.RLIMIT_AS, (memory, memory))
    began = time.monotonic()
    shell = isinstance(command, str)
    proc = subprocess.Popen(command, cwd=cwd, shell=shell, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            stdin=subprocess.DEVNULL, start_new_session=True, preexec_fn=None if shell else bounded)
    try:
        out = proc.communicate(timeout=limit)[0].decode(errors="replace")
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        proc.communicate()
        return Run("late", time.monotonic() - began, "")
    seconds = time.monotonic() - began
    if proc.returncode == 0:
        return Run("passed", seconds, out)
    if proc.returncode in (-signal.SIGKILL, 128 + signal.SIGKILL) or KILLED.search(out):
        return Run("killed", seconds, out)
    failed = re.search(r"^FAIL|^\d+/\d+ passed", out, re.M)
    if not shell and not failed and re.search(r"error:|didn't build", out):
        return Run("broken", seconds, out)
    return Run("failed", seconds, out)


class Tests:
    """The tests of one module, run in one copy of the repository."""

    def __init__(self, args: argparse.Namespace, module: str, root: str):
        self.args, self.root, self.module = args, root, module
        self.path = scratch(module, root)
        self.memory = MEMORY // args.jobs
        self.files = ([module] if has_cases(os.path.join(REPO, module)) else []) + args.tests
        self.last = "the suites" if args.suite else "the command"     # what --command is called
        self.native: dict[str, bool] = {}
        self.took: dict[str, float] = {}

    def command(self, file: str, native: bool) -> list[str]:
        return [self.args.myla, "test", os.path.join(self.root, file), "--stdlib", os.path.join(self.root, "lib"),
                "--timeout", str(round(5 + 3 * self.took.get(file, 20))), *(["--native"] if native else [])]

    def baseline(self) -> None:
        """Every test passes on the module as it is; how each file is run,
        interpreted or natively, is what was quicker."""
        for file in self.files:
            tried = {}
            for native in ([True] if self.args.native or "pictures" in file else [False, True]):
                r = run(self.command(file, native), self.root, 600, self.memory)
                if r.outcome == "passed":
                    tried[native] = r.seconds
                    if r.seconds < 3:
                        break
                elif not native or len(tried) == 0:
                    sys.exit(f"{file}: its tests don't pass as it is\n{r.says[-2000:]}")
            self.native[file] = min(tried, key=lambda n: tried[n])
            self.took[file] = tried[self.native[file]]
        if self.args.command:
            r = run(self.args.command, self.root, 3600)
            if r.outcome != "passed":
                sys.exit(f"{self.args.command}: fails as it is\n{r.says[-2000:]}")
            self.took[self.last] = r.seconds

    def notice(self, source: str, fault: Fault) -> str:
        """Which tests notice `fault`: a file's name (with "(late)" when it
        ran past its limit), "broken" when it doesn't compile, "killed" when
        the system ended a run, or ""."""
        with open(self.path, "w", encoding="utf-8") as fh:
            fh.write(fault.applied(source))
        # (type-checking alone is quick, and says "broken" without a harness)
        checked = run([self.args.myla, "check", self.path, "--stdlib", os.path.join(self.root, "lib")], self.root, 120, self.memory)
        if checked.outcome != "passed":
            return "killed" if checked.outcome == "killed" else "broken"
        for file in [*self.files, *([self.last] if self.args.command else [])]:
            command = self.args.command if file == self.last else self.command(file, self.native[file])
            r = run(command, self.root, 10 + 6 * self.took[file], self.memory)
            if r.outcome in ("broken", "killed"):
                return r.outcome
            if r.outcome != "passed":
                return file + (" (late)" if r.outcome == "late" else "")
        return ""


def has_cases(path: str) -> bool:
    with open(path, encoding="utf-8") as fh:
        return any(line.lstrip().startswith("#test") for line in fh)


def tests_beside(module: str) -> list[str]:
    """The files besides `module` that hold its tests, by the libraries'
    habits."""
    stem = os.path.basename(module)[:-3]
    found = []
    if module.startswith("lib/ui/"):
        found = glob.glob(os.path.join(REPO, "tests", "ui", f"{stem}_*test.my"))
    elif module.startswith("lib/nn/"):
        found = glob.glob(os.path.join(REPO, "tests", "nn", "*_test.my"))
    elif module.startswith("lib/std/") and stem != "cases":
        found = glob.glob(os.path.join(REPO, os.path.dirname(module), "cases.my"))
    return sorted((os.path.relpath(p, REPO) for p in found), key=lambda p: ("pictures" in p, p))


def suites_command(suites: list[str], module: str, myla: str) -> str:
    """The command that runs burn suites in the copy. The tools they build
    are put into the copy's cache first where the fault can't be in them: for
    a module of the compiler only what compiles it, `build/stage3` in place
    of the stage it would bootstrap from the seed; for any other the compiler
    and `myla` too."""
    stage = os.path.join(REPO, "build", "stage3")
    ready = {"stage0": stage, "stage1": stage}
    if not module.startswith("selfhost/"):
        ready |= {"stage2": stage, "gen_main": stage, "main": myla}
    put = ("import shutil; from tests.burn import _tools as t; "
           f"[t._cached(k, lambda out, v=v: shutil.copy(v, out)) for k, v in {ready!r}.items()]")
    names = " ".join(f"tests.burn.{s}" for s in suites)
    return f'env -u TMPDIR {sys.executable} -c "{put}" && env -u TMPDIR {sys.executable} -m unittest -f {names}'


def lexed(path: str, myla: str) -> str:
    """lex_main's dump of a file, built once per compiler."""
    tool = os.path.join(REPO, "build", "test-faults-lex")
    if not os.path.exists(tool) or os.path.getmtime(tool) < os.path.getmtime(myla):
        made = f"{tool}.{os.getpid()}"
        subprocess.run([myla, "build", os.path.join(REPO, "selfhost", "lex_main.my"), "-o", made,
                        "--stdlib", os.path.join(REPO, "lib")], check=True, stdout=subprocess.DEVNULL)
        os.replace(made, tool)
    return subprocess.run([tool, path], check=True, capture_output=True, text=True).stdout


def measure(args: argparse.Namespace, module: str) -> dict:
    """The faults of `module` that were run, each with what noticed it."""
    path = os.path.join(REPO, module)
    with open(path, encoding="utf-8") as fh:
        source = fh.read()
    faults, functions, tests = all_faults(source, lexed(path, args.myla))
    if args.only:
        faults = [x for x in faults if args.only in x.function]
    if args.at:
        faults = [x for x in faults if f"{x.line}:{x.col}" in args.at]
    # as many again as are asked for: some won't compile
    chosen = sample(faults, 0 if args.at or args.faults == 0 else 2 * args.faults, args.seed)
    cases = {f.name: f.cases for f in functions}
    result = {"module": module, "faults": len(faults), "functions": len([f for f in functions if f.name not in tests]),
              "seed": args.seed, "broken": 0, "killed": [], "ran": [], "out of time": False}
    if args.list:
        result["ran"] = [_row(source, x, cases, "") for x in chosen]
        return result
    args = argparse.Namespace(**{**vars(args), "tests": args.tests or tests_beside(module)})
    if args.suite:
        args.command = suites_command(args.suite, module, args.myla)
    if not has_cases(path) and not args.tests and not args.command:
        sys.exit(f"{module} has no `#test` cases: name what tests it with --tests or --command")
    ends = time.monotonic() + args.budget
    with tempfile.TemporaryDirectory(prefix="test-faults-") as tmp:
        jobs = [Tests(args, module, os.path.join(tmp, str(j))) for j in range(args.jobs)]
        jobs[0].baseline()
        for j in jobs[1:]:
            j.native, j.took = jobs[0].native, jobs[0].took
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
            # in rounds of one fault a job, so that the sample, and so the
            # result, doesn't depend on which was quicker
            for i in range(0, len(chosen), args.jobs):
                if args.faults and not args.at and len(result["ran"]) >= args.faults:
                    break
                if time.monotonic() > ends:
                    result["out of time"] = True
                    break
                batch = chosen[i:i + args.jobs]
                for x, by in zip(batch, pool.map(lambda p: p[0].notice(source, p[1]), zip(jobs, batch))):
                    if args.faults and not args.at and len(result["ran"]) >= args.faults:
                        break       # one more than was asked for, by the last round
                    if by == "broken":
                        result["broken"] += 1
                    elif by == "killed":
                        result["killed"].append(_row(source, x, cases, "not known"))
                    else:
                        result["ran"].append(_row(source, x, cases, by))
                    if args.verbose:
                        print(f"  {x.line}:{x.col} {x.function}: {x.says(source)}: {by or 'NOT NOTICED'}", flush=True)
    return result


def _row(source: str, x: Fault, cases: dict[str, int], by: str) -> dict:
    return {"at": f"{x.line}:{x.col}", "function": x.function, "cases": cases.get(x.function, 0), "kind": x.kind,
            "fault": x.says(source), "noticed by": by}


def report(r: dict, listed: bool) -> str:
    """The unnoticed faults of one module, by function."""
    ran = r["ran"]
    if listed:
        return "\n".join(f"{r['module']}:{x['at']}: {x['function']}: {x['kind']}: {x['fault']}" for x in ran)
    left = [x for x in ran if not x["noticed by"]]
    late = sum("(late)" in x["noticed by"] for x in ran)
    lines = [f"{r['module']}: {len(ran) - len(left)} of {len(ran)} faults noticed"
             + (f" ({late} by running too long)" if late else "")
             + f"; {r['broken']} more didn't compile; {r['faults']} possible, seed {r['seed']}"
             + (f"; {len(r['killed'])} not known: killed, run them again with " + " ".join(f"--at {x['at']}" for x in r["killed"]) if r["killed"] else "")
             + ("; stopped at --budget" if r["out of time"] else "")]
    by_function: dict[str, list[dict]] = collections.defaultdict(list)
    for x in left:
        by_function[x["function"]].append(x)
    for name in sorted(by_function, key=lambda n: int(by_function[n][0]["at"].split(":")[0])):
        rows = by_function[name]
        n = rows[0]["cases"]
        lines.append(f"  {name} ({n} case{'s' if n != 1 else ''} of its own)")
        lines += [f"    {r['module']}:{x['at']}: {x['fault']}" for x in rows]
    return "\n".join(lines)


def main() -> int:
    p = argparse.ArgumentParser(description="Put small faults into a module and name those its tests don't notice.")
    p.add_argument("modules", nargs="+", help="a .my file of the repository")
    p.add_argument("--faults", type=int, default=40, help="how many faults to run per module (default 40, 0: all)")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--only", default="", help="only in functions whose name has this text")
    p.add_argument("--at", action="append", help="only the faults at this line:column (repeatable)")
    p.add_argument("--tests", action="append", default=[], help="a test file besides the module's own cases (repeatable)")
    p.add_argument("--suite", action="append", default=[], help="a burn suite that tests it, as test_regex (repeatable)")
    p.add_argument("--command", default="", help="a shell command that tests it too, run in the copy")
    p.add_argument("--native", action="store_true", help="run the cases natively even where interpreting is quicker")
    p.add_argument("--jobs", type=int, default=2, help="runs at once (default 2)")
    p.add_argument("--budget", type=float, default=1800, help="start no more faults of a module after these seconds (default 1800)")
    p.add_argument("--list", action="store_true", help="name the faults without running them")
    p.add_argument("--json", default="", help="write the results to this file as well")
    p.add_argument("--verbose", action="store_true", help="say each fault's result as it comes")
    p.add_argument("--myla", default=os.path.join(REPO, "build", "myla"))
    args = p.parse_args()
    args.myla = os.path.abspath(args.myla)
    if not os.path.exists(args.myla):
        sys.exit(f"{args.myla} isn't there: run scripts/bootstrap.sh")
    results = []
    for m in args.modules:
        r = measure(args, os.path.relpath(os.path.abspath(m), REPO))
        results.append(r)
        print(report(r, args.list), flush=True)
        if args.json:
            with open(args.json, "w", encoding="utf-8") as fh:
                json.dump(results, fh, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
