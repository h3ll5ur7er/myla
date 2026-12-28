"""Burn test: the Myla code in the documentation (D114, MYLA-233).

Every fenced block of the wiki (`docs/`), the README and the `myla` agent
skill (`.claude/skills/myla/`, MYLA-581) whose info string is `myla` is a
program: it must type-check, and when it has a `main` it must run
in the self-hosted interpreter (in an empty directory, stdin empty) with exit
status 0, and natively print the same. A block may end with its output, which
must be exactly what it prints:

    // output:
    // 7
    // (3, -4)

(`//` alone stands for an empty line). Blocks that are deliberately pieces of
a program are marked `myla fragment` and only kept apart; blocks that are
deliberately wrong are marked `myla error` and must fail to check. A block
using what the host lacks (`_HOST_LACKS`: Unix-domain sockets on Windows) is
checked there but not run. A block with a trait object (`any Shape`) is
interpreted, and `myla build` may still refuse it, with the one message that
says so, until the native back ends build objects: `NATIVE_TOO` in
test_trait_objects.py is the switch (MYLA-2446).

The convention is on the wiki page Development/Conventions. The skill's two copies
(`.claude/skills/myla/` and `.agents/skills/myla/`) must be identical.

It is three suites, which `scripts/test-target.py` runs side by side
(MYLA-2385): `test_doc_blocks`, `test_doc_blocks_b` and `test_doc_blocks_c`,
each with a third of the blocks (`Part` in this module, which they share). All
three are every block:

    python3 scripts/test-target.py host test_doc_blocks test_doc_blocks_b test_doc_blocks_c"""
import filecmp
import glob
import os
import re
import subprocess
import tempfile
import unittest

from tests.burn._native import CAN_BUILD_NATIVE, SKIP_REASON
from tests.burn._tools import STDLIB_ROOT, selfhost_tool
from tests.burn.test_trait_objects import NATIVE_TOO as OBJECTS_BUILD

_REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

_FENCE = re.compile(r"^(\s*)```(\S*)[ \t]*(.*)$")
_MAIN = re.compile(r"^(async )?fun main\(", re.M)
_SKILL = os.path.join(_REPO, ".claude", "skills", "myla")
_SKILL_MIRROR = os.path.join(_REPO, ".agents", "skills", "myla")
# What a block may use that the host hasn't, and why: such a block is checked
# there but not run (Unix-domain sockets are `Unsupported` on Windows, MYLA-1040)
_HOST_LACKS = [(re.compile(r"\bunix_(listen|connect)"), os.name == "nt",
                "Windows has no Unix-domain sockets in std.net (MYLA-1040)")]

# `myla build`'s refusal of a program with a trait object, which only the
# interpreter runs so far. Once objects build (`OBJECTS_BUILD`), nothing is
# excused: delete this with `excused` (MYLA-2443 to MYLA-2445).
_OBJECT_REFUSED = re.compile(r"^type error: a trait object, 'any [^']+', can't be compiled yet: "
                             r"only the interpreter runs a program with one$", re.M)


def excused(stderr: str, objects_build: bool = OBJECTS_BUILD) -> bool:
    """Whether a build that failed with `stderr` failed for a trait object
    alone, while the back ends don't build one."""
    return not objects_build and _OBJECT_REFUSED.search(stderr) is not None and stderr.count("error:") == 1


def skill_files(root: str) -> list[str]:
    """The skill's Markdown files below `root`, relative to it."""
    return sorted(os.path.relpath(p, root) for p in glob.glob(os.path.join(root, "**", "*.md"), recursive=True))


def blocks() -> list[tuple[str, int, str, str]]:
    """(file relative to the repository, line of the opening fence, kind:
    "myla", "fragment" or "error", source) of every `myla` block."""
    files = sorted(glob.glob(os.path.join(_REPO, "docs", "**", "*.md"), recursive=True))
    files.append(os.path.join(_REPO, "README.md"))
    files += [os.path.join(_SKILL, f) for f in skill_files(_SKILL)]
    out = []
    for path in files:
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().split("\n")
        i = 0
        while i < len(lines):
            m = _FENCE.match(lines[i])
            if m and m.group(2) != "":
                indent, lang, rest = m.group(1), m.group(2), m.group(3).strip()
                j = i + 1
                while j < len(lines) and not re.match(r"^\s*```\s*$", lines[j]):
                    j += 1
                if lang == "myla":
                    body = [ln[len(indent):] if ln.startswith(indent) else ln for ln in lines[i + 1:j]]
                    kind = rest if rest in ("fragment", "error") else "myla"
                    out.append((os.path.relpath(path, _REPO), i + 1, kind, "\n".join(body) + "\n"))
                i = j
            i += 1
    return out


def expected_output(source: str) -> str | None:
    """The block's `// output:` section, as the text it states is printed, or
    None without one."""
    lines = source.rstrip("\n").split("\n")
    for k in range(len(lines) - 1, -1, -1):
        if lines[k].strip() == "// output:":
            tail = lines[k + 1:]
            if all(ln.startswith("//") for ln in tail):
                return "".join((ln[3:] if ln.startswith("// ") else ln[2:]) + "\n" for ln in tail)
            return None
        if not lines[k].startswith("//"):
            return None
    return None


def part_of(part: int, of: int) -> list[tuple[str, int, str, str]]:
    """Every `of`th of the blocks to check (all but the fragments), from the
    `part`th (from 0): a page's blocks, which cost about the same, are spread
    over the parts."""
    return [b for b in blocks() if b[2] != "fragment"][part::of]


class Part:
    """What the three suites share: their part of the blocks, each checked,
    run and compared."""

    PART, OF = 0, 3

    def run_myla(self, *args: str, cwd: str) -> subprocess.CompletedProcess:
        return subprocess.run([selfhost_tool("main"), *args, "--stdlib", STDLIB_ROOT], capture_output=True,
                              text=True, cwd=cwd, stdin=subprocess.DEVNULL, timeout=60)

    def every_block_of_the_part(self) -> None:
        for path, line, kind, source in part_of(self.PART, self.OF):
            with self.subTest(block=f"{path}:{line}"), tempfile.TemporaryDirectory() as tmp:
                file = os.path.join(tmp, "main.my")
                with open(file, "w", encoding="utf-8") as fh:
                    fh.write(source)
                if kind == "error":
                    self.is_refused(file, tmp, has_main=_MAIN.search(source) is not None)
                else:
                    self.is_right(file, tmp, source)

    def is_refused(self, file: str, tmp: str, has_main: bool) -> None:
        checked = self.run_myla("check", file, cwd=tmp)
        self.assertNotEqual(checked.returncode, 0, "a `myla error` block checks")
        # `interp` and `build` check a program as `check` does before they run
        # or build it, which `is_right` relies on
        if has_main:
            for argv in (["interp", file], ["build", file, "-o", os.path.join(tmp, "prog")]):
                other = self.run_myla(*argv, cwd=tmp)
                self.assertEqual((other.returncode, other.stdout, other.stderr),
                                 (checked.returncode, "", checked.stderr), argv[0])

    def is_right(self, file: str, tmp: str, source: str) -> None:
        want = expected_output(source)
        has_main = _MAIN.search(source) is not None
        if not has_main:
            self.assertIsNone(want, "an output section without a main")
        if not has_main or any(lacking and uses.search(source) for uses, lacking, _ in _HOST_LACKS):
            checked = self.run_myla("check", file, cwd=tmp)
            self.assertEqual(checked.returncode, 0, checked.stderr)
            return
        # `interp` type-checks the program first, by the call `check` makes
        # (selfhost/driver.my's `load_for_host`), and runs nothing that has an
        # error: a `check` before it would do the same work twice (MYLA-2385)
        ran = self.run_myla("interp", file, cwd=tmp)
        self.assertEqual(ran.returncode, 0, ran.stderr)
        if want is not None:
            self.assertEqual(ran.stdout, want)
        exe = os.path.join(tmp, "prog")
        built = self.run_myla("build", file, "-o", exe, cwd=tmp)
        if built.returncode != 0 and excused(built.stderr):
            return
        self.assertEqual(built.returncode, 0, built.stderr)
        native = subprocess.run([exe], capture_output=True, text=True, cwd=tmp,
                                stdin=subprocess.DEVNULL, timeout=60)
        self.assertEqual((native.stdout, native.returncode), (ran.stdout, 0))


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class DocBlocks(Part, unittest.TestCase):
    PART = 0

    def test_every_block_checks_runs_and_prints_its_output(self) -> None:
        self.every_block_of_the_part()


class Blocks(unittest.TestCase):
    """The blocks found, and how they are read."""

    def test_the_docs_have_blocks(self) -> None:
        found = blocks()
        self.assertGreater(len(found), 40)
        self.assertGreater(sum(1 for b in found if _MAIN.search(b[3]) and b[2] == "myla"), 30)

    def test_the_suites_have_every_block_once(self) -> None:
        from tests.burn import test_doc_blocks_b, test_doc_blocks_c
        suites = [DocBlocks, test_doc_blocks_b.DocBlocks, test_doc_blocks_c.DocBlocks]
        self.assertEqual({s.OF for s in suites}, {len(suites)})
        self.assertEqual(sorted(b for s in suites for b in part_of(s.PART, s.OF)),
                         sorted(b for b in blocks() if b[2] != "fragment"))

    def test_the_skill_has_blocks(self) -> None:
        self.assertGreater(sum(1 for b in blocks() if b[0].startswith(".claude")), 3)

    def test_only_the_refusal_of_an_object_is_excused(self) -> None:
        refusal = ("type error: a trait object, 'any Shape', can't be compiled yet: only the interpreter runs a program with one\n"
                   "  --> main.my:4:14\n")
        self.assertTrue(excused(refusal, objects_build=False))
        self.assertFalse(excused(refusal, objects_build=True))
        self.assertFalse(excused(refusal + "\ntype error: unknown name 'x'\n", objects_build=False))
        self.assertFalse(excused("type error: unknown name 'x'\n", objects_build=False))

    def test_output_sections_are_parsed(self) -> None:
        self.assertEqual(expected_output("fun main() {}\n// output:\n// 1\n//\n// a b\n"), "1\n\na b\n")
        self.assertIsNone(expected_output("fun main() {}\n// 1\n"))
        self.assertIsNone(expected_output("// output:\n// 1\nfun main() {}\n"))


class SkillCopies(unittest.TestCase):
    def test_the_two_copies_of_the_skill_are_identical(self) -> None:
        files = skill_files(_SKILL)
        self.assertIn("SKILL.md", files)
        self.assertEqual(skill_files(_SKILL_MIRROR), files)
        _, mismatch, errors = filecmp.cmpfiles(_SKILL, _SKILL_MIRROR, files, shallow=False)
        self.assertEqual((mismatch, errors), ([], []))


if __name__ == "__main__":
    unittest.main()
