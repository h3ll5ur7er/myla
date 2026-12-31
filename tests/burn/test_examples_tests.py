"""Burn test enforcing the project's `#test` convention for examples.

Convention (docs/Development/Conventions.md): every `.my` example must (a) have all of its embedded
`#test` cases pass, and (b) test every value-returning function, `pub` or not:
with a `#test` case of its own, or by a `#test` function that calls it.
Entry points / void helpers are exempt (they cannot be unit-tested), and so is a
function that returns a `View` or a `Job`, which have no `==`: it is tested
through the program that shows or runs it (MYLA-1243).

Once Myla is self-hosting, these in-language tests are the regression suite that
guards the compiler against breakage, so we keep them green from day one.
"""
import os
import re
import subprocess
import unittest

from tests.burn._tools import STDLIB_ROOT, selfhost_tool

EXAMPLES_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), os.pardir, os.pardir, "examples")
)

# a top-level function declaration: at the start of a line, maybe pub or async
_FUN = re.compile(r"^(?:pub\s+)?(async\s+)?fun\s+(\w+)")
# the result types with no `==`, so that no case can expect one
_NO_EQ = {"View", "ui.View", "Job", "ui.Job"}


def _example_files() -> list[str]:
    return sorted(f for f in os.listdir(EXAMPLES_DIR) if f.endswith(".my"))


def _functions(source: str) -> list[dict]:
    """The top-level functions of `source`, found by a scan of its text (the
    examples are formatted consistently: top-level declarations start in the
    first column, their attributes on the lines right above them): for each,
    its name, whether it is async or generic, the type it returns ("" for
    none), and whether a `#test` is attached or a `#test` function calls it."""
    lines = source.splitlines()
    found = []
    for i, line in enumerate(lines):
        m = _FUN.match(line)
        if not m:
            continue
        # the signature runs from the name to the parameter list's closing
        # parenthesis; a return type follows it before the body's `{`
        rest = "\n".join(lines[i:])[m.end():]
        generic = rest.startswith("<")
        depth, pos = 0, rest.index("(")
        while True:
            depth += {"(": 1, ")": -1}.get(rest[pos], 0)
            pos += 1
            if depth == 0:
                break
        returns = rest[pos:rest.index("{", pos)].strip().removeprefix("->").strip()
        # attributes sit on the lines above, maybe among comments and blanks
        tested = preview = False
        for above in reversed(lines[:i]):
            above = above.strip()
            if above.startswith("#test"):
                tested = True
            elif above.startswith("#preview"):
                preview = True
            elif not (above.startswith("#") or above.startswith("//") or above == ""):
                break
        found.append({"name": m.group(2), "async": bool(m.group(1)), "generic": generic,
                      "returns": returns, "tested": tested, "preview": preview,
                      "body": rest[pos:rest.index("\n}", pos)] if "\n}" in rest[pos:] else ""})
    called = {name for fn in found if fn["tested"] for name in re.findall(r"(?<![\w.])(\w+)\(", fn["body"])}
    for fn in found:
        fn["tested"] = fn["tested"] or fn["name"] in called
    return found


def _untested(source: str) -> list[str]:
    """The functions of `source` the convention asks a test for and that have none."""
    # Generic functions have no single concrete instantiation, so they can't
    # carry a `#test`; they are covered through tested concrete wrappers
    # instead. `#test` can't expect an async function's result (D89); its
    # example's output covers it. A `#preview` (MYLA-1263) returns a view or a
    # preview: `myla preview` shows it.
    return [fn["name"] for fn in _functions(source)
            if fn["returns"] and fn["returns"] not in _NO_EQ
            and not (fn["generic"] or fn["async"] or fn["preview"] or fn["tested"])]


def _run_tests(name: str) -> tuple[str, str, int]:
    """(stdout, stderr, exit) of the self-hosted `myla test` on an example."""
    proc = subprocess.run([selfhost_tool("main"), "test", name, "--stdlib", STDLIB_ROOT],
                          capture_output=True, text=True, cwd=EXAMPLES_DIR)
    return proc.stdout, proc.stderr, proc.returncode


class TestExamplesTestSuite(unittest.TestCase):
    def test_there_are_examples(self):
        self.assertTrue(_example_files(), "no example .my files found")

    def test_every_value_returning_function_is_tested(self):
        seen = 0
        for name in _example_files():
            with open(os.path.join(EXAMPLES_DIR, name), encoding="utf-8") as fh:
                source = fh.read()
            seen += len(_functions(source))
            with self.subTest(example=name):
                self.assertEqual(_untested(source), [], "these return a value, and no #test case or #test function tests them")
        self.assertGreater(seen, 0, "the scan found no top-level functions in the examples")

    def test_the_convention_sees_what_it_should(self):
        source = """
pub fun shown(x: int) -> str {
    return f"{x}"
}

fun hidden() -> int {
    return 1
}

pub fun row(b: Binding<bool>) -> View {
    return text("")
}

fun started() -> State {
    return State { n: helped() }
}

fun helped() -> int {
    return 0
}

#test(1)[2]
pub fun next(x: int) -> int {
    return x + 1
}

#test
fun it_starts_at_nothing() {
    expect_eq(started().n, 0)
    expect_eq(app.hidden(), 1)
}

fun main() {
    print(shown(1))
}
"""
        # `row` returns a view and `it_starts_at_nothing` calls `started`;
        # a method of the same name, or a call from `main`, tests nothing
        self.assertEqual(_untested(source), ["shown", "hidden", "helped"])

    def test_all_embedded_tests_pass(self):
        total = 0
        for name in _example_files():
            out, err, code = _run_tests(name)
            # one `PASS  f #1` or `FAIL  f #1: detail` line per case
            cases = [line for line in out.splitlines() if line.startswith(("PASS ", "FAIL "))]
            total += len(cases)
            for line in cases:
                self.assertTrue(line.startswith("PASS "), f"{name}: {line[6:]}")
            self.assertEqual((err, code), ("", 0), f"{name}: myla test failed:\n{out}{err}")
        self.assertGreater(total, 0, "expected at least one #test across the examples")


if __name__ == "__main__":
    unittest.main()
