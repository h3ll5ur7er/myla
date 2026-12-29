"""Burn test: the grammar description `grammar/myla.ebnf` and what is generated
from it (MYLA-77).

- The wiki page Language/Grammar shows the same rules (compared in the
  canonical form `grammar canon` prints: annotations dropped, spacing and
  redundant groups normalised).
- `editor/tree-sitter-myla/grammar.js` and `queries/highlights.scm` are what
  `tools/grammar` generates: not edited by hand, not stale.
- The self-hosted parser accepts thousands of random programs sampled from
  the grammar, so the grammar allows nothing the compiler rejects.
- The keywords are Myla's own (MYLA-583, D337): `@keywords` in the grammar
  description is the list, and `keywords()`, `keyword_kind` and the keyword
  variants of `TokenKind` in `selfhost/tokens.my` name the same words, as
  `@soft` and `soft_keywords()` do the soft ones. The grammar tool checks the
  lists against each other and every word terminal against them.

  Adding a hard keyword `w`: put it in `@keywords` and in a rule of
  `grammar/myla.ebnf` (and the wiki's Language/Grammar), in `keywords()`,
  `keyword_kind`, `TokenKind` and `kind_name` in `selfhost/tokens.my`, then
  regenerate the editor grammars (`scripts/gen_treesitter.sh`, which writes the
  TextMate grammar too). It costs every program that uses `w` as a name: `let
  w = 1` no longer parses, so rename such names in the repository first
  (`grep -rw`), and if the compiler or the standard library must use the word,
  D207's seed steps apply. A word that can't take that cost is soft: `@soft`
  and `soft_keywords()`, an identifier the parser recognises in place, as
  `defer` is.
- The grammar tool's own `#test` cases pass (`myla test` of the self-hosted CLI).

With the tree-sitter CLI (`TREE_SITTER`, the package's `node_modules`, or
`PATH`) and a C compiler:

- `src/grammar.json` and `src/node-types.json` are what `tree-sitter generate`
  makes of the committed `grammar.js`;
- tree-sitter parses every `.my` file of `examples/`, `selfhost/`, `tools/` and
  the standard library, and the random programs, without an ERROR or MISSING
  node, so the grammar allows everything the compiler accepts;
- every lex and parse error of the error corpus gives an ERROR or MISSING node;
- the query files compile.
"""
from __future__ import annotations

import glob
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest

from ._native import CAN_BUILD_NATIVE, SKIP_REASON
from ._tools import STDLIB_ROOT, myla_tool, selfhost_tool

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))
_GRAMMAR = os.path.join(_REPO, "grammar", "myla.ebnf")
_WIKI = os.path.join(_REPO, "docs", "Language", "Grammar.md")
_TEMPLATE = os.path.join(_REPO, "tools", "grammar", "highlights.scm")
_PACKAGE = os.path.join(_REPO, "editor", "tree-sitter-myla")
_TEXTMATE_TEMPLATE = os.path.join(_REPO, "tools", "grammar", "myla.tmLanguage.json")
_TEXTMATE = os.path.join(_REPO, "vscode-extension", "myla", "syntaxes", "myla.tmLanguage.json")
_SNIPPETS = os.path.join(_REPO, "vscode-extension", "myla", "snippets", "myla.code-snippets")

SAMPLE_SEEDS = (1, 2)            # coverage builds up within a run, so few long runs
SAMPLES_PER_SEED = 5000
TREE_SITTER_SAMPLES = 2000


# What async methods in traits write (MYLA-2499), with `any` as a name too.
_ASYNC = """trait Clock {
    async fun now(self) -> int
}

struct Fake {}

impl Clock for Fake {
    async fun now(self) -> int { return 1 }
}

async fun run(c: any Clock, any: int) -> int {
    let n = await c.now()
    let more = [n].any((x) => x > any)
    become await run(c, n)
}
"""


def _tree_sitter() -> str | None:
    """The tree-sitter CLI, if it and a C compiler are available."""
    if shutil.which("cc") is None:
        return None
    candidates = [os.environ.get("TREE_SITTER", ""),
                  os.path.join(_PACKAGE, "node_modules", ".bin", "tree-sitter"),
                  shutil.which("tree-sitter") or ""]
    for c in candidates:
        if c and os.path.exists(c):
            return c
    return None


def _corpus() -> list[str]:
    """Every Myla source file the compiler accepts."""
    files = (glob.glob(os.path.join(_REPO, "examples", "**", "*.my"), recursive=True)
             + glob.glob(os.path.join(_REPO, "selfhost", "*.my"))
             + glob.glob(os.path.join(_REPO, "tools", "**", "*.my"), recursive=True)
             + glob.glob(os.path.join(_REPO, "lib", "std", "**", "*.my"), recursive=True))
    errors = os.path.join(_REPO, "examples", "errors") + os.sep
    return sorted(f for f in files if not f.startswith(errors))


# Error-corpus files whose program the grammar accepts: they break a limit of
# the parsers, not a rule of the grammar (MYLA-182: 256 levels of nesting), or
# a rule that depends on where the form stands (D186: in a literal's
# parentheses a comma ends `name<A, B>(…)`'s type arguments, which the
# grammar, without that context, reads as a call; MYLA-545). Two more depend
# on where a `.Name` stands (D318): a block's first line can't start a
# statement with it, a rule of lines the grammar doesn't see, and after
# `Box<int>` the grammar reads `.zero()` as an implicit variant on the right
# of a comparison where the parser refuses a generic type's function (D172)
_PARSER_LIMITS = {"parse_nested_too_deeply.my", "parse_d186_call_read_as_comparisons.my",
                  "parse_implicit_variant_statement.my", "parse_generic_type_function.my",
                  # a view's names that must agree, which the parser checks
                  # with the view in hand (D420, D424, D426)
                  "parse_view_dollar_outside.my", "parse_view_dollar_parameter.my", "parse_view_dollar_index.my",
                  "parse_view_state_parameter_clash.my", "parse_view_helper_state_clash.my"}


# Continued lines (MYLA-993): each form of D315's leading side, with a blank
# line and comments between, beside a match arm's `.Name =>`, a line `- 2`
# that is a statement of its own and a block's last line before `}`.
_CONTINUED = """\
enum Color {
    Red
    Blue
}

fun name(c: Color) -> str {
    return match c {
        .Red => "red"
        .Blue => "blue"
    }
}

fun twice(x: int) -> int {
    return x * 2
}

fun main() {
    let xs = [1, 2, 3]
    let n = xs
        .map(twice)

        // a comment between
        .len()
    let total = n
        + 1
        * 2
    var ok = total > 1
        && n < 10
        || false
    let big = total
        as int64
    let piped = n
        |> twice
    ok = ok
        == true
    let two = 2
    - 2
    print(name(Color.Red).len() + piped + (big as int))
}
"""


# Round 8's call forms (MYLA-1001, D317 to D321).
_CALL_FORMS = """\
#derive(Eq)
enum Weight {
    Thin
    Bold
}

enum Msg {
    Rename(str)
}

fun style(text: str, weight: Weight = Weight.Thin, size: int = 12) -> int {
    return if weight == .Bold { size * 2 } else { text.len() }
}

fun twice(f: () -> int) -> int {
    return f() + f()
}

fun apply(x: int, f: (int) -> int) -> int {
    return f(x)
}

fun items(xs: [int]) -> int {
    return xs.len()
}

fun send(make: (str) -> Msg) -> Msg {
    return make("a")
}

fun main() {
    let a = style("t", size: 3, weight: .Bold)
    let b = twice { 3 }
    let c = apply(2) { (x) => x + 1 }
    let n = items() {
        1
        if a > 1 { 2 }
    }
    let m = send(Msg.Rename)
    print(a + b + c + n)
}
"""


def _syntax_errors() -> list[str]:
    """The error-corpus files that must fail to lex or parse by the grammar."""
    out = []
    for path in sorted(glob.glob(os.path.join(_REPO, "examples", "errors", "*.my"))):
        if os.path.basename(path) in _PARSER_LIMITS:
            continue
        with open(path, encoding="utf-8") as fh:
            if re.match(r"//~\s*(lex|parse) error", fh.readline()):
                out.append(path)
    return out


def _tokens_my_keywords() -> dict[str, list[str]]:
    """The keyword lists of `selfhost/tokens.my`, read from its source."""
    with open(os.path.join(_REPO, "selfhost", "tokens.my"), encoding="utf-8") as fh:
        src = fh.read()

    def body(fn: str) -> str:
        m = re.search(r"pub fun " + fn + r"\(\) -> \[str\] \{\s*return \[(.*?)\]", src, re.S)
        assert m, f"{fn}() not found in selfhost/tokens.my"
        return m.group(1)

    kind_fn = src.split("pub fun keyword_kind(")[1].split("\n}\n")[0]
    variants = re.findall(r"\b[A-Z][A-Z0-9]*\b", src.split("pub enum TokenKind {")[1].split("}")[0])
    words = variants[variants.index("IDENT") + 1:variants.index("ARROW")]
    return {
        "keywords()": sorted(re.findall(r'"(\w+)"', body("keywords"))),
        "keyword_kind": sorted(re.findall(r'text == "(\w+)"', kind_fn)),
        "TokenKind": sorted(v.lower() for v in words),
        "soft_keywords()": sorted(re.findall(r'"(\w+)"', body("soft_keywords"))),
    }


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class GrammarDescription(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tool = myla_tool("tools/grammar/main.my", "grammar")

    def run_tool(self, *argv: str) -> subprocess.CompletedProcess:
        return subprocess.run([self.tool, *argv], capture_output=True, text=True)

    def canon(self, path: str) -> list[str]:
        proc = self.run_tool("canon", path)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return proc.stdout.splitlines()

    @unittest.skipUnless(os.path.exists(_WIKI), "the wiki isn't in this checkout")
    def test_the_wiki_shows_the_grammar_file(self) -> None:
        wiki, ebnf = self.canon(_WIKI), self.canon(_GRAMMAR)
        self.assertEqual(sorted(set(wiki) - set(ebnf)), [], "rules on the wiki page only (or different)")
        self.assertEqual(sorted(set(ebnf) - set(wiki)), [], "rules in grammar/myla.ebnf only (or different)")

    def test_generated_files_are_current(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "queries"))
            proc = self.run_tool("treesitter", _GRAMMAR, _TEMPLATE, tmp)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            for name in ("grammar.js", os.path.join("queries", "highlights.scm")):
                with self.subTest(file=name):
                    with open(os.path.join(tmp, name), encoding="utf-8") as fh:
                        fresh = fh.read()
                    with open(os.path.join(_PACKAGE, name), encoding="utf-8") as fh:
                        committed = fh.read()
                    self.assertEqual(committed, fresh, f"{name} is stale: run scripts/gen_treesitter.sh")

    def test_the_textmate_grammar_is_current(self) -> None:
        # MYLA-154: the VS Code grammar's keyword and operator lists come from
        # the grammar description (tools/grammar/myla.tmLanguage.json is the
        # hand-written rest)
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "myla.tmLanguage.json")
            proc = self.run_tool("textmate", _GRAMMAR, _TEXTMATE_TEMPLATE, out)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with open(out, encoding="utf-8") as fh:
                fresh = fh.read()
        with open(_TEXTMATE, encoding="utf-8") as fh:
            committed = fh.read()
        self.assertEqual(committed, fresh, "the TextMate grammar is stale: run scripts/gen_treesitter.sh")
        # every keyword is in a `\b(…|…)` group of some pattern
        words = set()
        for group in re.findall(r'"match": "\\\\b\(([\w|]+)\)', committed):
            words.update(group.split("|"))
        json.loads(committed)
        proc = self.run_tool("keywords", _GRAMMAR)
        for line in proc.stdout.splitlines():
            with self.subTest(word=line):
                self.assertIn(line.split()[1], words)

    def test_the_textmate_grammar_colours_async(self) -> None:
        # MYLA-2499: `async` before a trait's method, `become await`, and
        # `any` only before a trait's name. The patterns are tried as an
        # editor does (at each place the first that matches wins), with \\p{…}
        # for ASCII letters, as this text has no others
        with open(_TEXTMATE, encoding="utf-8") as fh:
            grammar = json.load(fh)
        rules = []
        for include in grammar["patterns"]:
            for rule in grammar["repository"][include["include"][1:]]["patterns"]:
                if "match" in rule:
                    pattern = rule["match"].replace("\\p{L}", "A-Za-z").replace("\\p{Nd}", "0-9")
                    rules.append((re.compile(re.sub(r"\\p\{\w+\}", "", pattern)), rule))
        words = []
        for line in _ASYNC.splitlines():
            at = 0
            while at < len(line):
                found = min(((m.start(), k, m) for k, (p, _) in enumerate(rules) if (m := p.search(line, at)) and m.end() > at),
                            default=None, key=lambda f: f[:2])
                if found is None:
                    break
                _, k, m = found
                scopes = rules[k][1].get("captures")
                if scopes and "0" not in scopes:
                    words += [(m.group(int(g)), c["name"]) for g, c in scopes.items()]
                else:
                    words.append((m.group(), rules[k][1]["name"]))
                at = m.end()
        scopes = {w: [s for t, s in words if t == w] for w in ("async", "await", "become", "any", "now")}
        self.assertEqual(scopes["async"], ["keyword.control.async.myla"] * 3)
        self.assertEqual(scopes["await"], ["keyword.control.async.myla"] * 2)
        self.assertEqual(scopes["become"], ["keyword.control.flow.myla"])
        self.assertEqual(scopes["now"], ["entity.name.function.myla"] * 2 + ["entity.name.function.call.myla"])
        self.assertEqual([s for s in scopes["any"] if s.startswith("keyword")], ["keyword.other.object.myla"], scopes["any"])

    def test_the_snippets(self) -> None:
        # MYLA-196: each VS Code snippet starts with a keyword of the grammar
        # (or an attribute), parses with its placeholders' defaults (a
        # statement's inside a function), and the keywords that start a
        # declaration or a statement each have one, `actor`, `async fun`,
        # `async let` and `#main` among them
        with open(_SNIPPETS, encoding="utf-8") as fh:
            snippets = json.load(fh)
        proc = self.run_tool("keywords", _GRAMMAR)
        keywords = {line.split()[1] for line in proc.stdout.splitlines()}
        starts = set()
        parse = selfhost_tool("parse_main")
        with tempfile.TemporaryDirectory() as tmp:
            for name, snippet in snippets.items():
                with self.subTest(snippet=name):
                    body = snippet["body"] if isinstance(snippet["body"], list) else [snippet["body"]]
                    text = "\n".join(body)
                    # ${1:x} is x, ${1} and $0 nothing; a repeated ${1:x} the same
                    text = re.sub(r"\$\{\d+:([^}]*)\}", r"\1", text)
                    text = re.sub(r"\$\{\d+\}|\$\d", "", text)
                    first, second = re.match(r"\s*(#?\w+)\s*(\w*)", text).groups()
                    self.assertTrue(first.startswith("#") or first in keywords, first)
                    starts.add(first + " " + second if first == "async" else first)
                    top = first.startswith("#") or first in ("fun", "struct", "enum", "trait", "impl", "typealias",
                                                             "const", "import", "from", "actor", "async", "pub")
                    if top and not text.startswith("async let"):
                        program = text + "\n"
                    else:
                        program = "fun main() {\n" + text + "\n}\n"
                    path = os.path.join(tmp, "snippet.my")
                    with open(path, "w", encoding="utf-8") as fh:
                        fh.write(program)
                    out = subprocess.run([parse, path], capture_output=True, text=True)
                    self.assertFalse(out.stdout.startswith("err "), program + out.stdout)
        for want in ("fun", "struct", "enum", "trait", "impl", "typealias", "const", "import", "from",
                     "actor", "async fun", "async let", "#main", "match", "while", "for", "if"):
            self.assertIn(want, starts)

    def test_the_self_hosted_parser_accepts_samples(self) -> None:
        for seed in SAMPLE_SEEDS:
            with self.subTest(seed=seed):
                proc = self.run_tool("sample", _GRAMMAR, str(seed), str(SAMPLES_PER_SEED), "parse")
                self.assertEqual(proc.returncode, 0, proc.stdout[-3000:] + proc.stderr)

    def test_the_keyword_list_is_the_grammar_s(self) -> None:
        # MYLA-583, D337: grammar/myla.ebnf's @keywords and @soft are the
        # reference, and the lexer's lists follow them in both directions.
        proc = self.run_tool("keywords", _GRAMMAR)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        pairs = [line.split() for line in proc.stdout.splitlines()]
        hard = sorted(w for k, w in pairs if k == "keyword")
        soft = sorted(w for k, w in pairs if k == "soft")
        self.assertGreater(len(hard), 30)
        self.assertIn("defer", soft)
        lists = _tokens_my_keywords()
        for name in ("keywords()", "keyword_kind", "TokenKind"):
            with self.subTest(list=name):
                self.assertEqual(lists[name], hard)
        self.assertEqual(lists["soft_keywords()"], soft)

    def test_the_tool_s_own_tests_pass(self) -> None:
        sources = sorted(glob.glob(os.path.join(_REPO, "tools", "grammar", "*.my")))
        sources.append(os.path.join(_REPO, "selfhost", "tokens.my"))
        for path in sources:
            with self.subTest(file=os.path.relpath(path, _REPO)):
                proc = subprocess.run([selfhost_tool("main"), "test", path, "--stdlib", STDLIB_ROOT],
                                      capture_output=True, text=True)
                self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


@unittest.skipUnless(CAN_BUILD_NATIVE and _tree_sitter() is not None,
                     "needs the tree-sitter CLI (npm install in editor/tree-sitter-myla) and cc")
class TreeSitterGrammar(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.ts = _tree_sitter()
        cls.tool = myla_tool("tools/grammar/main.my", "grammar")
        # The CLI caches the compiled parser by language name and reuses it
        # while it is newer than src/parser.c, so another checkout's `myla`
        # grammar could stand in for this one: build it afresh once.
        proc = subprocess.run([cls.ts, "parse", "-q", "--rebuild", os.path.join(_REPO, "examples", "hello.my")],
                              cwd=_PACKAGE, capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"tree-sitter could not build the parser:\n{proc.stdout}{proc.stderr}")

    def parse(self, paths: list[str]) -> subprocess.CompletedProcess:
        """`tree-sitter parse -q` over `paths`: it prints a line for each file
        with an ERROR or MISSING node and then exits with 1."""
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as fh:
            fh.write("\n".join(paths) + "\n")
            listing = fh.name
        try:
            return subprocess.run([self.ts, "parse", "-q", "--paths", listing], cwd=_PACKAGE,
                                  capture_output=True, text=True)
        finally:
            os.remove(listing)

    def test_src_is_current(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("grammar.js", "tree-sitter.json"):
                shutil.copy(os.path.join(_PACKAGE, name), tmp)
            proc = subprocess.run([self.ts, "generate", "--abi", "14"], cwd=tmp, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            for name in ("grammar.json", "node-types.json"):
                with self.subTest(file=name):
                    with open(os.path.join(tmp, "src", name), encoding="utf-8") as fh:
                        fresh = fh.read()
                    with open(os.path.join(_PACKAGE, "src", name), encoding="utf-8") as fh:
                        committed = fh.read()
                    self.assertEqual(committed, fresh, f"src/{name} is stale: run scripts/gen_treesitter.sh")

    def test_parses_every_source_file(self) -> None:
        proc = self.parse(_corpus())
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_parses_samples(self) -> None:
        proc = subprocess.run([self.tool, "sample", _GRAMMAR, "7", str(TREE_SITTER_SAMPLES)],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        parts = re.split(r"^// sample (\d+)\n", proc.stdout, flags=re.M)
        with tempfile.TemporaryDirectory() as tmp:
            paths = []
            for i in range(1, len(parts), 2):
                path = os.path.join(tmp, f"sample_{int(parts[i]):04d}.my")
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(parts[i + 1])
                paths.append(path)
            self.assertEqual(len(paths), TREE_SITTER_SAMPLES)
            result = self.parse(paths)
            self.assertEqual(result.returncode, 0, result.stdout[-3000:] + result.stderr)

    def test_syntax_errors_give_error_nodes(self) -> None:
        files = _syntax_errors()
        self.assertGreater(len(files), 15)
        proc = self.parse(files)
        flagged = {line.split("\t")[0].strip() for line in proc.stdout.splitlines() if line.strip()}
        for path in files:
            with self.subTest(file=os.path.basename(path)):
                self.assertIn(path, flagged, "parsed without an ERROR or MISSING node")

    def test_continued_lines(self) -> None:
        # MYLA-993, D315: a line that starts with `.name` or a binary operator
        # other than `-` continues the one before (src/scanner.c decides as
        # the lexer does); a match arm's `.Red =>` and a line `- 2` don't
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "continued.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(_CONTINUED)
            check = subprocess.run([selfhost_tool("main"), "check", path, "--stdlib", STDLIB_ROOT],
                                   capture_output=True, text=True)
            self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
            proc = subprocess.run([self.ts, "parse", path], cwd=_PACKAGE, capture_output=True, text=True)
        tree = proc.stdout
        self.assertEqual(proc.returncode, 0, tree + proc.stderr)
        self.assertNotIn("ERROR", tree)
        self.assertNotIn("MISSING", tree)
        # main's statements, at the rows that start one: the continued lines
        # add none, and `- 2` is one of its own
        main = tree.split("(fun_decl")[-1]
        statements = re.findall(r"^ {8}\((\w+) \[(\d+), 4\]", main, re.M)
        self.assertEqual(statements, [
            ("var_decl", "17"), ("var_decl", "18"), ("var_decl", "23"), ("var_decl", "26"),
            ("var_decl", "29"), ("var_decl", "31"), ("assignment", "33"), ("var_decl", "35"),
            ("unary_expression", "36"), ("call_expression", "37")], tree)
        self.assertEqual(tree.count("(match_arm"), 2, tree)
        self.assertEqual(tree.count("(cast_expression"), 2, tree)
        self.assertEqual(tree.count("(unary_expression"), 1, tree)

    def test_round_8_call_forms(self) -> None:
        # MYLA-1001: a named argument (D317), `.Name` where an enum is
        # expected (D318), a variant as a function (D319) and a call's
        # trailing block (D320, D321) make their nodes
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "calls.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(_CALL_FORMS)
            check = subprocess.run([selfhost_tool("main"), "check", path, "--stdlib", STDLIB_ROOT],
                                   capture_output=True, text=True)
            self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
            proc = subprocess.run([self.ts, "parse", path], cwd=_PACKAGE, capture_output=True, text=True)
        tree = proc.stdout
        self.assertEqual(proc.returncode, 0, tree + proc.stderr)
        self.assertNotIn("ERROR", tree)
        self.assertEqual(tree.count("(named_argument"), 2, tree)
        self.assertEqual(tree.count("(implicit_variant"), 2, tree)
        # `twice { 3 }`, `apply(2) { (x) => x + 1 }` and the collecting block:
        # a call with a block among its children
        lines = tree.splitlines()
        trailing = 0
        for i, line in enumerate(lines):
            if line.lstrip().startswith("(call_expression"):
                depth = len(line) - len(line.lstrip())
                for child in lines[i + 1:]:
                    d = len(child) - len(child.lstrip())
                    if d <= depth:
                        break
                    if d == depth + 2 and child.lstrip().startswith("(block"):
                        trailing += 1
        self.assertEqual(trailing, 3, tree)
        self.assertIn("(field_expression", tree)   # `send(Msg.Rename)`, a variant as a function

    def test_the_query_colours_async(self) -> None:
        # MYLA-2499: as test_the_textmate_grammar_colours_async, by the tree
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "async.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(_ASYNC)
            check = subprocess.run([selfhost_tool("main"), "check", path, "--stdlib", STDLIB_ROOT],
                                   capture_output=True, text=True)
            self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
            proc = subprocess.run([self.ts, "query", "--captures", os.path.join(_PACKAGE, "queries", "highlights.scm"), path],
                                  cwd=_PACKAGE, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        got = re.findall(r"capture: \d+ - ([\w.]+), start: \((\d+), (\d+)\), end: \(\d+, \d+\), text: `(\w+)`", proc.stdout)
        keywords = {w: len({(r, c) for name, r, c, t in got if t == w and name == "keyword"})
                    for w in ("async", "await", "become", "any")}
        self.assertEqual(keywords, {"async": 3, "await": 2, "become": 1, "any": 1}, proc.stdout)

    def test_queries_compile(self) -> None:
        sample = os.path.join(_REPO, "examples", "control_flow.my")
        for query in sorted(glob.glob(os.path.join(_PACKAGE, "queries", "*.scm"))):
            with self.subTest(query=os.path.basename(query)):
                proc = subprocess.run([self.ts, "query", query, sample], cwd=_PACKAGE,
                                      capture_output=True, text=True)
                self.assertEqual(proc.returncode, 0, proc.stderr)


if __name__ == "__main__":
    unittest.main()
