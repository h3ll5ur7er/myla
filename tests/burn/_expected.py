"""Hard expectations for the corpus: the examples' tokens and syntax trees
(MYLA-288).

The lexer's and the parser's corpus gates compared the self-hosted tools with
the retired Python toolchain's recorded answers (`_golden.py`), which are
keyed by a file's text: an edited or a new example had no answer, and the
gates skipped it. They compare with files instead now, one per corpus file and
kind, `tests/burn/data/expected/<kind>/<path below the repository>.<kind>`
(`tokens`: `lex_main`'s canonical dump; `ast`: `parse_main`'s canonical tree,
or its errors). The pins were written from the self-hosted tools on
2026-12-02, where the recordings agreed with them on every file they answer
(197 of the 438), so they carry the Python toolchain's answers forward.

A missing pin fails, naming the file. `MYLA_PIN_EXPECTATIONS=1` writes the
missing ones (for a new example or error file); `MYLA_PIN_EXPECTATIONS=all`
rewrites the ones that differ too (a deliberate change of the lexer, the
parser or an example): read the diff before committing it.
"""
from __future__ import annotations

import glob
import os

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))
EXPECTED_DIR = os.path.join(_REPO, "tests", "burn", "data", "expected")
PIN = os.environ.get("MYLA_PIN_EXPECTATIONS", "")


def corpus() -> list[str]:
    """The corpus the expectations cover: the examples and the error corpus."""
    files: list[str] = []
    for pat in ("examples/*.my", "examples/errors/*.my"):
        files.extend(sorted(glob.glob(os.path.join(_REPO, pat))))
    return files


def pin_path(kind: str, path: str) -> str:
    rel = os.path.relpath(os.path.abspath(path), _REPO)
    return os.path.join(EXPECTED_DIR, kind, rel[:-3] + "." + kind if rel.endswith(".my") else rel + "." + kind)


def expected(kind: str, path: str, actual: str) -> str | None:
    """The pinned `kind` of the corpus file `path`, or None when it has no
    pin. With MYLA_PIN_EXPECTATIONS set, `actual` is written first where the
    pin is missing (`1`) or differs (`all`), and returned."""
    return _expected_at(pin_path(kind, path), actual)


def _expected_at(pin: str, actual: str) -> str | None:
    have = None
    if os.path.exists(pin):
        with open(pin, encoding="utf-8", newline="") as fh:
            have = fh.read().rstrip("\n")
    if (PIN and have is None) or (PIN == "all" and have != actual):
        os.makedirs(os.path.dirname(pin), exist_ok=True)
        with open(pin, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(actual + "\n")
        return actual
    return have


def missing_message(kind: str, path: str) -> str:
    return (f"{os.path.relpath(path, _REPO)} has no pinned {kind} "
            f"({os.path.relpath(pin_path(kind, path), _REPO)}): run the test with "
            "MYLA_PIN_EXPECTATIONS=1 to write it, and read it before committing it")


def stray(kind: str) -> list[str]:
    """Pins of `kind` whose corpus file is gone, relative to the repository."""
    want = {pin_path(kind, p) for p in corpus()}
    have = glob.glob(os.path.join(EXPECTED_DIR, kind, "**", f"*.{kind}"), recursive=True)
    cases = os.path.join(EXPECTED_DIR, kind, "cases") + os.sep
    return sorted(os.path.relpath(p, _REPO) for p in have if p not in want and not p.startswith(cases))


def case_path(kind: str, module: str, name: str) -> str:
    """The pin of a test's own small program, `name` in `module`'s cases."""
    return os.path.join(EXPECTED_DIR, kind, "cases", module, f"{name}.{kind}")


def expected_case(kind: str, module: str, name: str, actual: str) -> str | None:
    """`expected` for a test's own program, pinned under `cases/`."""
    return _expected_at(case_path(kind, module, name), actual)
