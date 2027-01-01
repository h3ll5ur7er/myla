"""Burn tests: the language server written in Myla (`tools/lsp`, MYLA-80).

It runs the shared scenarios (tests/burn/_lsp_scenarios.py, once also run
against the retired Python server, MYLA-83), plus what only it promises: a
malformed message gets a parse error, a burst of changes is checked once (the
debounce), and its memory stays flat over hundreds of checks. They run against
the cached tool build; `TestOneServer` holds the one scripts/bootstrap.sh
makes (build/myla-lsp, by `gen_main`) to the same code (MYLA-2411).

What the members in the examples resolve to is pinned (`tests/burn/_expected.py`,
MYLA-1111).
"""
from __future__ import annotations

import glob
import json
import re
import os
import subprocess
import sys
import tempfile
import time
import unittest
from urllib.parse import unquote, urlparse
from urllib.request import url2pathname

from ._expected import expected, missing_message, stray
from ._native import CAN_BUILD_NATIVE, SKIP_REASON, linux_only, shown

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))
from ._tools import STDLIB_ROOT, myla_tool, native_compiler, selfhost_tool
from ._lsp_scenarios import (LspScenarios, LspRequestHelpers, LspRequestScenarios, ProjectScenarios,
                             WorkspaceScanScenarios, _Client, _uri, rng)
from ._lsp_index_scenarios import IndexScenarios, RenameScenarios, WorkspaceSymbolScenarios


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestMylaLsp(LspScenarios, unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.binary = myla_tool("tools/lsp/main.my", "lsp")

    def server_command(self) -> list[str]:
        return [self.binary, "--stdlib", STDLIB_ROOT]

    def test_a_malformed_message_is_a_parse_error(self):
        self.client.send_raw(b"{not json")
        msg = self.client.receive()
        self.assertEqual(msg["error"]["code"], -32700)
        self.assertIsNone(msg["id"])
        # and the server keeps going
        rid = self.client.send("shutdown", None, request=True)
        self.assertIsNone(self.client.response(rid)["result"])

    def test_a_burst_of_changes_is_checked_once(self):
        self.open(self.bad, "pub fun f() -> int {\n    return 1\n}\n")
        self.client.diagnostics(1)
        body = b""
        for v in range(2, 40):
            body_text = "pub fun f() -> int {\n    return %s\n}\n" % ("1" if v < 39 else "true")
            msg = json.dumps({"jsonrpc": "2.0", "method": "textDocument/didChange", "params": {
                "textDocument": {"uri": _uri(self.bad), "version": v},
                "contentChanges": [{"text": body_text}]}}).encode()
            body += b"Content-Length: %d\r\n\r\n" % len(msg) + msg
        self.client.proc.stdin.write(body)            # all at once
        self.client.proc.stdin.flush()
        got = self.client.diagnostics(1)[_uri(self.bad)]
        self.assertEqual(len(got), 1)                 # the last text, checked once
        rid = self.client.send("shutdown", None, request=True)
        self.client.response(rid)                     # no other diagnostics came first
        self.assertTrue(self.client.messages.empty())

    @linux_only("reads the server's resident size in /proc")
    def test_memory_stays_flat(self):
        # std/data/json.my matches on Option and Result throughout: checking it
        # leaked about 7 kB a time before loops released what they iterate on
        # an early return, and the Python backend reused large cells (MYLA-80)
        path = os.path.join(_REPO, "lib", "std", "data", "json.my")
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        uri = _uri(path)
        self.client.send("textDocument/didOpen", {"textDocument": {
            "uri": uri, "languageId": "myla", "version": 1, "text": text}})
        self.assertEqual(self.client.diagnostics(1), {uri: []})

        def rss_kb() -> int:
            with open(f"/proc/{self.client.proc.pid}/status") as fh:
                for line in fh:
                    if line.startswith("VmRSS:"):
                        return int(line.split()[1])
            return 0

        # a name json.my declares and uses: references read the index, which
        # resolves the document again after each change (MYLA-1260)
        lines = text.splitlines()
        at = next((n, line.index("fun parse(") + 4) for n, line in enumerate(lines) if "fun parse(" in line)

        def churn(n: int, start: int) -> None:
            for v in range(start, start + n):
                self.client.send("textDocument/didChange", {
                    "textDocument": {"uri": uri, "version": v},
                    "contentChanges": [{"text": text + "\n" * (v % 5)}]})
                # a save checks at once (a change alone waits out the debounce)
                self.client.send("textDocument/didSave", {"textDocument": {"uri": uri}})
                self.client.diagnostics(1)
                rid = self.client.send("textDocument/references", {
                    "textDocument": {"uri": uri}, "position": {"line": at[0], "character": at[1]},
                    "context": {"includeDeclaration": True}}, request=True)
                self.assertTrue(self.client.response(rid)["result"])

        churn(20, 2)
        before = rss_kb()
        churn(200, 100)
        after = rss_kb()
        self.assertLess(after - before, 256, f"RSS grew from {before} kB to {after} kB")

@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestMylaLspRequests(LspRequestScenarios, unittest.TestCase):
    """Symbols, definition, references, hover and completion (step 2)."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.binary = myla_tool("tools/lsp/main.my", "lsp")

    def server_command(self) -> list[str]:
        return [self.binary, "--stdlib", STDLIB_ROOT]


class RobustnessScenarios(LspRequestHelpers):
    """What the Myla server does beyond the Python one (MYLA-51, step 4)."""

    GOOD = "struct P { x: int }\nfun get(p: P) -> int {\n    return p.x\n}\nfun main() {\n    print(get(P { x: 1 }))\n}\n"

    def change(self, uri, text, version=2):
        self.client.send("textDocument/didChange", {"textDocument": {"uri": uri, "version": version},
                                                     "contentChanges": [{"text": text}]})

    def test_a_lex_error_keeps_the_last_good_parse(self):
        uri = self.open(self.GOOD)
        self.assertEqual([s["name"] for s in self.request("textDocument/documentSymbol", uri)], ["P", "get", "main"])
        # a half-typed string on a new last line: the file no longer lexes
        self.change(uri, self.GOOD + "fun later() {\n    let s = \"unfinished\n")
        self.assertEqual([s["name"] for s in self.request("textDocument/documentSymbol", uri)], ["P", "get", "main"])
        self.assertEqual(self.at("textDocument/definition", uri, 5, 11), {"uri": uri, "range": rng(1, 4, 7)})
        hover = self.at("textDocument/hover", uri, 5, 11)
        self.assertEqual(hover["contents"]["value"], "```myla\nfun get(p: P) -> int\n```")

    def test_a_parse_error_keeps_the_last_good_outline(self):
        uri = self.open(self.GOOD)
        self.change(uri, self.GOOD.replace("fun main() {", "fun main( {"))
        self.assertEqual([s["name"] for s in self.request("textDocument/documentSymbol", uri)], ["P", "get", "main"])
        labels = {i["label"] for i in self.at("textDocument/completion", uri, 5, 4)["items"]}
        self.assertIn("get", labels)

    def test_completion_triggers_on_a_dot(self):
        self.assertEqual(self.capabilities["completionProvider"].get("triggerCharacters"), [".", "#"])

    def test_added_workspace_folders_are_searched(self):
        self.assertTrue(self.capabilities["workspace"]["workspaceFolders"]["changeNotifications"])
        other = tempfile.mkdtemp(prefix="myla_lsp_other_")
        self.addCleanup(__import__("shutil").rmtree, other, True)
        with open(os.path.join(other, "lib.my"), "w", encoding="utf-8") as fh:
            fh.write("pub fun helper() -> int {\n    return 1\n}\n")
        self.open("fun main() {\n    print(1)\n}\n")

        def found():
            rid = self.client.send("workspace/symbol", {"query": "helper"}, request=True)
            return [(s["location"]["uri"], s["location"]["range"]) for s in self.client.response(rid)["result"]]

        self.assertEqual(found(), [])
        self.client.send("workspace/didChangeWorkspaceFolders", {"event": {
            "added": [{"uri": _uri(other), "name": "other"}], "removed": []}})
        self.assertEqual(found(), [(_uri(os.path.join(other, "lib.my")), rng(0, 8, 14))])
        self.client.send("workspace/didChangeWorkspaceFolders", {"event": {
            "added": [], "removed": [{"uri": _uri(other), "name": "other"}]}})
        self.assertEqual(found(), [])

    def test_watched_file_changes_are_seen(self):
        lib = self.write("lib.my", "pub fun helper() -> int {\n    return 1\n}\n")
        uri = self.open("from .lib import helper\nfun main() {\n    print(helper())\n}\n")
        self.assertEqual(self.at("textDocument/definition", uri, 2, 11)["range"], rng(0, 8, 14))
        with open(lib, "w", encoding="utf-8") as fh:
            fh.write("\n\npub fun helper() -> int {\n    return 2\n}\n")
        self.client.send("workspace/didChangeWatchedFiles", {"changes": [{"uri": _uri(lib), "type": 2}]})
        self.assertEqual(self.at("textDocument/definition", uri, 2, 11)["range"], rng(2, 8, 14))


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestMylaLspRobustness(RobustnessScenarios, unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.binary = myla_tool("tools/lsp/main.my", "lsp")

    def server_command(self) -> list[str]:
        return [self.binary, "--stdlib", STDLIB_ROOT]


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestMylaLspLimits(LspRequestHelpers, unittest.TestCase):
    """Big workspaces, big and deep documents, many documents, cancelled
    requests, each with a time bound (MYLA-188). The bounds are about ten
    times what the server takes on the development machine (2026-12-02)."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.binary = myla_tool("tools/lsp/main.my", "lsp")

    def server_command(self) -> list[str]:
        return [self.binary, "--stdlib", STDLIB_ROOT]

    def timed(self, method, uri, line, character, bound, **params):
        start = time.perf_counter()
        result = self.at(method, uri, line, character, **params)
        elapsed = time.perf_counter() - start
        self.assertLess(elapsed, bound, f"{method} took {elapsed:.2f} s")
        return result

    def test_bare_completion_is_bounded(self):
        # a workspace of 400 files with 5 functions each: a bare completion
        # offers the document's names and the keywords, and of the
        # workspace's only those that start as the word typed, at most a
        # page of them, saying the list is incomplete
        for i in range(400):
            self.write(f"w{i}.my", "".join(f"pub fun zz{i}_{j}() -> int {{\n    return {j}\n}}\n" for j in range(5)))
        uri = self.open("fun mine() -> int {\n    return 1\n}\n\nfun main() {\n    \n    let v = zz1\n}\n")
        result = self.timed("textDocument/completion", uri, 5, 4, 10.0)
        labels = [i["label"] for i in result["items"]]
        self.assertTrue(result["isIncomplete"])
        self.assertLess(len(labels), 300)
        self.assertIn("mine", labels)
        self.assertIn("typealias", labels)
        self.assertFalse(any(l.startswith("zz") for l in labels), labels)
        # the word typed narrows the workspace's names: `zz1` gives
        # zz1_0 … zz1_4 and zz10_0 …, a page at most
        result = self.timed("textDocument/completion", uri, 6, 15, 2.0)
        labels = [i["label"] for i in result["items"]]
        self.assertIn("zz1_3", labels)
        self.assertIn("zz10_0", labels)
        self.assertFalse(any(l.startswith("zz2") for l in labels))
        self.assertLessEqual(sum(1 for l in labels if l.startswith("zz")), 100)

    def test_a_cancelled_request_is_answered_as_cancelled(self):
        # the request and its cancellation arrive together: the server sees
        # the cancellation before it starts, and answers RequestCancelled
        uri = self.open("fun main() {\n    print(1)\n}\n")
        self.client.diagnostics(1)
        rid = self.client.next_id
        self.client.next_id += 1
        request = {"jsonrpc": "2.0", "id": rid, "method": "textDocument/completion",
                   "params": {"textDocument": {"uri": uri}, "position": {"line": 1, "character": 4}}}
        cancel = {"jsonrpc": "2.0", "method": "$/cancelRequest", "params": {"id": rid}}
        frames = b""
        for msg in (request, cancel):
            body = json.dumps(msg).encode()
            frames += b"Content-Length: %d\r\n\r\n" % len(body) + body
        self.client.proc.stdin.write(frames)
        self.client.proc.stdin.flush()
        reply = self.client.response(rid)
        self.assertEqual(reply["error"]["code"], -32800)
        # a cancellation of a request already answered changes nothing
        self.client.send("$/cancelRequest", {"id": rid})
        self.assertIn("mine", {i["label"] for i in self.at("textDocument/completion", self.open(
            "fun mine() {\n}\n", "other.my"), 1, 0)["items"]})

    def test_a_request_is_answered_while_a_check_runs(self):
        # a document that imports a big module checks for long (about 1.3 s:
        # 0.7 s loading, then the type check); a hover on another document,
        # sent once the check has started, is answered after the loading,
        # before the check's diagnostics (it waited for them until MYLA-188)
        self.write("big.my", "".join(f"pub fun f{i}(x: int) -> int {{\n    let y = x * {i} + 1\n"
                                     f"    if y > 10 {{ return y - 3 }}\n    return y\n}}\n\n" for i in range(40000)))
        other = self.open("fun main() {\n    let v = 1\n    print(v)\n}\n", "b.my")
        self.client.diagnostics(1)
        self.at("textDocument/hover", other, 2, 10)
        importer = self.open("from .big import f1\n\nfun main() {\n    print(f1(2))\n}\n", "a.my")
        time.sleep(0.05)
        rid = self.client.send("textDocument/hover", {"textDocument": {"uri": other},
                                                      "position": {"line": 2, "character": 10}}, request=True)
        order = []
        while len(order) < 2:
            msg = self.client.receive()
            if msg.get("id") == rid:
                order.append("hover")
                self.assertIn("v", msg["result"]["contents"]["value"])
            elif msg.get("method") == "textDocument/publishDiagnostics" and msg["params"]["uri"] == importer:
                order.append("diagnostics")
        self.assertEqual(order, ["hover", "diagnostics"])

    def test_the_index_is_bounded_and_answers_between_files(self):
        # MYLA-1260: a workspace of 400 files, each importing the one before:
        # the first references request resolves every file (answering a
        # hover sent after it while it does), a later one only what changed
        for i in range(400):
            prev = f"from .w{i - 1} import f{i - 1}\n" if i else ""
            call = f"f{i - 1}() + 1" if i else "0"
            self.write(f"w{i}.my", prev + f"pub fun f{i}() -> int {{\n    let k = {i}\n    return {call} + k\n}}\n")
        uri = self.open("from .w0 import f0\nfun main() {\n    let v = f0()\n    print(v)\n}\n")
        self.client.diagnostics(1)
        start = time.perf_counter()
        refs = self.client.send("textDocument/references", {"textDocument": {"uri": uri},
                                                             "position": {"line": 2, "character": 12},
                                                             "context": {"includeDeclaration": True}}, request=True)
        hover = self.client.send("textDocument/hover", {"textDocument": {"uri": uri},
                                                        "position": {"line": 3, "character": 10}}, request=True)
        order = []
        while len(order) < 2:
            msg = self.client.receive()
            if msg.get("id") == hover:
                order.append("hover")
            elif msg.get("id") == refs:
                order.append("references")
                # w0's declaration, w1's import and call, the document's two
                self.assertEqual(len(msg["result"]), 5)
        elapsed = time.perf_counter() - start
        self.assertEqual(order, ["hover", "references"])
        self.assertLess(elapsed, 20.0, f"the first references took {elapsed:.2f} s")
        # one file changed: only it (and what imports it) is resolved again
        self.write("w200.my", self.read_text("w200.my") + "\n")
        self.client.send("workspace/didChangeWatchedFiles", {"changes": [{"uri": _uri(os.path.join(self.root, "w200.my")),
                                                                          "type": 2}]})
        self.timed("textDocument/references", uri, 2, 12, 3.0, context={"includeDeclaration": True})

    def cpu(self) -> float:
        """The processor time the server has used, in seconds."""
        with open(f"/proc/{self.client.proc.pid}/stat", encoding="ascii") as fh:
            fields = fh.read().rsplit(")", 1)[1].split()
        return (int(fields[11]) + int(fields[12])) / os.sysconf("SC_CLK_TCK")

    def settled(self) -> float:
        """Wait until the server does nothing; the processor time it used."""
        last, end = -1.0, time.monotonic() + 120
        while self.cpu() != last:
            self.assertLess(time.monotonic(), end, "the server never came to rest")
            last = self.cpu()
            time.sleep(0.5)
        return last

    def chain(self, count):
        """`count` files, each importing the one before and with 40 functions;
        a document that uses the first, and the position of that use."""
        for i in range(count):
            prev = f"from .w{i - 1} import f{i - 1}\n" if i else ""
            call = f"f{i - 1}() + 1" if i else "0"
            self.write(f"w{i}.my", prev + f"pub fun f{i}() -> int {{\n    let k = {i}\n    return {call} + k\n}}\n" + "".join(
                f"fun g{j}(a: int, b: int) -> int {{\n    let c = a * {j} + b\n    return c + a - b\n}}\n" for j in range(40)))
        return "from .w0 import f0\nfun main() {\n    let v = f0()\n    print(v)\n}\n", 2, 12

    @linux_only("reads the server's processor time in /proc")
    def test_the_index_is_built_while_nothing_waits(self):
        # MYLA-1290: the first references request finds the index ready: it
        # takes a small part of the processor time that building it took
        text, line, character = self.chain(300)
        uri = self.open(text)
        self.client.diagnostics(1)
        before = self.settled()
        result = self.timed("textDocument/references", uri, line, character, 5.0, context={"includeDeclaration": True})
        self.assertEqual(len(result), 5)
        first = self.cpu() - before
        self.assertLess(first, before / 5, f"building took {before:.2f} s, the first request {first:.2f} s")
        # an edit that changes what an import means is indexed the same way,
        # and a rest is a rest: nothing runs without a message
        self.assertEqual(self.settled(), self.settled())

    @linux_only("reads the server's processor time in /proc")
    def test_a_change_is_checked_before_the_index_goes_on(self):
        # the index gives way: an edit and a hover sent while it is built are
        # answered with much of it still to do
        text, line, character = self.chain(600)
        uri = self.open(text)
        self.client.diagnostics(1)
        start, end = self.cpu(), time.monotonic() + 30
        while self.cpu() < start + 0.05:                 # building it
            self.assertLess(time.monotonic(), end, "the index isn't built while nothing waits")
            time.sleep(0.002)
        self.client.send("textDocument/didChange", {"textDocument": {"uri": uri, "version": 2},
                                                     "contentChanges": [{"text": text.replace("f0()", "f0(1)")}]})
        hover = self.at("textDocument/hover", uri, 3, 10)
        self.assertIn("v", hover["contents"]["value"])
        self.assertEqual(len(self.client.diagnostics(1)[uri]), 1)
        answered = self.cpu()
        self.assertLess(answered, self.settled() * 0.7)

    def read_text(self, name):
        with open(os.path.join(self.root, name), encoding="utf-8") as fh:
            return fh.read()

    def test_deep_nesting(self):
        text = "fun main() {\n    let x = " + "(" * 5000 + "1" + ")" * 5000 + "\n    print(x)\n}\n"
        start = time.perf_counter()
        uri = self.open(text)
        got = self.client.diagnostics(1)
        self.assertLess(time.perf_counter() - start, 5.0)
        self.assertIn("expression nested too deeply", list(got.values())[0])
        self.timed("textDocument/hover", uri, 2, 10, 5.0)
        self.timed("textDocument/completion", uri, 2, 4, 5.0)
        self.assertEqual(self.request("textDocument/documentSymbol", uri), [])   # it never parsed

    def test_a_bounds_error_says_what_would_satisfy_it(self):
        # MYLA-1700: the types that implement the trait, and the help line
        self.open("trait Labelled {\n    fun label(self) -> str\n}\n\nimpl Labelled for str {\n"
                  "    fun label(self) -> str { return self }\n}\n\n"
                  "fun text<L: Labelled>(label: L) -> str {\n    return label.label()\n}\n\n"
                  "fun main() {\n    let n = 5\n    print(text(n))\n}\n")
        got = list(self.client.diagnostics(1).values())[0]
        self.assertEqual(got, ["type 'int32' does not satisfy the bound 'L: Labelled' required by 'text': "
                               "'Labelled' is implemented for 'str'\n"
                               "help: write it as text, in an f-string: f\"{n}\""])

    def test_a_big_document(self):
        # 66,000 lines (1.1 MB): checked, and every request answered, in
        # bounded time
        n = 11000
        text = "".join(f"fun f{i}(x: int) -> int {{\n    let y = x * {i} + 1\n    if y > 10 {{ return y - 3 }}\n"
                       f"    return y\n}}\n\n" for i in range(n)) + "fun main() {\n    print(f0(1))\n}\n"
        start = time.perf_counter()
        uri = self.open(text)
        self.assertEqual(list(self.client.diagnostics(1).values()), [[]])
        self.assertLess(time.perf_counter() - start, 10.0)
        last = 6 * n + 1
        self.timed("textDocument/hover", uri, last, 10, 10.0)
        self.timed("textDocument/definition", uri, last, 10, 10.0)
        self.timed("textDocument/completion", uri, last, 4, 10.0)
        start = time.perf_counter()
        rid = self.client.send("textDocument/semanticTokens/full", {"textDocument": {"uri": uri}}, request=True)
        self.assertGreater(len(self.client.response(rid)["result"]["data"]), 5 * n)
        self.assertLess(time.perf_counter() - start, 10.0)

    def test_many_open_documents(self):
        count = 500
        start = time.perf_counter()
        for i in range(count):
            self.open(f"pub fun g{i}(x: int) -> int {{\n    return x + {i}\n}}\n", f"m{i}.my")
        got = self.client.diagnostics(count)
        self.assertEqual(len(got), count)
        self.assertLess(time.perf_counter() - start, 60.0)
        uri = self.open("fun main() {\n    \n}\n")
        result = self.timed("textDocument/completion", uri, 1, 4, 5.0)
        self.assertLess(len(result["items"]), 300)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestMylaLspIncremental(LspRequestHelpers, unittest.TestCase):
    """Documents synced by their changes (MYLA-1268)."""

    # (names in and beyond the BMP, one and two UTF-16 units; the line ends)
    PIECES = ["ab", "x", "größe", "𝒳y", "字", " ", "  ", "\n", "\n", "\r\n", "\n\n", "(", "+", "7", "fun f() {\n", "}\n"]

    @classmethod
    def setUpClass(cls) -> None:
        cls.binary = myla_tool("tools/lsp/main.my", "lsp")

    def server_command(self) -> list[str]:
        return [self.binary, "--stdlib", STDLIB_ROOT]

    @staticmethod
    def position(text: str, offset: int) -> dict:
        """The LSP position of the character `offset` of `text`."""
        before = re.split(r"\r\n|\n|\r", text[:offset])
        return {"line": len(before) - 1, "character": len(before[-1].encode("utf-16-le")) // 2}

    def tokens(self, uri):
        return self.request("textDocument/semanticTokens/full", uri)["data"]

    def change(self, uri, version, changes):
        self.client.send("textDocument/didChange", {"textDocument": {"uri": uri, "version": version},
                                                     "contentChanges": changes})

    def test_random_edits_give_the_text_a_full_sync_gives(self):
        import random
        self.assertEqual(self.capabilities["textDocumentSync"]["change"], 2)
        rand = random.Random(1268)
        text = "".join(rand.choice(self.PIECES) for _ in range(60))
        by_edits, in_full = self.open(text, "edits.my"), self.open(text, "full.my")
        told = 0
        for version in range(2, 302):
            changes = []
            for _ in range(rand.choice((1, 1, 1, 2, 3))):
                if rand.random() < 0.03:                       # the whole text among the edits
                    text = "".join(rand.choice(self.PIECES) for _ in range(60))
                    changes.append({"text": text})
                    continue
                # (no position is between a line end's \r and \n)
                spots = [i for i in range(len(text) + 1) if text[i - 1:i + 1] != "\r\n"]
                start = rand.choice(spots)
                end = rand.choice([i for i in spots if start <= i <= start + rand.choice((0, 0, 4, 20))])
                new = "".join(rand.choice(self.PIECES) for _ in range(rand.randrange(4 if len(text) < 200 else 2)))
                changes.append({"range": {"start": self.position(text, start), "end": self.position(text, end)}, "text": new})
                text = text[:start] + new + text[end:]
            self.change(by_edits, version, changes)
            self.change(in_full, version, [{"text": text}])
            want = self.tokens(in_full)
            self.assertEqual(self.tokens(by_edits), want, (version, changes, text))
            told += bool(want)
        self.assertGreater(told, 200)          # texts whose tokens tell them apart

    def test_an_edit_reaches_the_checker(self):
        uri = self.open("fun f() -> int {\n    return 1\n}\n")
        self.assertEqual(self.client.diagnostics(1), {uri: []})
        self.change(uri, 2, [{"range": rng(1, 11, 12), "text": "true"}])
        self.assertEqual(len(self.client.diagnostics(1)[uri]), 1)
        self.change(uri, 3, [{"range": rng(1, 11, 15), "text": "2"}])
        self.assertEqual(self.client.diagnostics(1), {uri: []})


DOCUMENTED = '''\
// The program's header: no declaration's comment.
import std.fs as fs
from std.io import println

// The most there can be,
// in `points`.
const LIMIT: int = 10

/// A place.
///
///     Point { x: 1, y: 2 }
#derive(Eq)
struct Point {
    // Across.
    x: int, // not y's
    y: int,
    // Up.
    priv z: int,
}

// How it goes.
enum Mode { Fast, Slow }

enum Speed {
    // Not at all.
    None_
    // By `int` a second.
    By(int)
}

// What has a size.
trait Sized_ {
    // Its size.
    fun size(self) -> int
}

// (an impl's comment is not its methods')
impl Point {
    // Its distance
    // from the corner.
    #test(Point { x: 1, y: 2, z: 0 })[3]
    #test(Point { x: 1, y: 2,
                  z: 0 })[3]
    fun far(self) -> int {
        return self.x + self.y
    }

    fun bare(self) -> int { return 0 }
}

// Another name of it.
typealias Spot = Point

// Too far above.

#derive(Eq) struct Lone { a: int, b: int }

// On the attribute's line.
#derive(Eq, Hash) struct Tight { a: int, b: int }

/* a block comment */
fun main() {
    // a local's, which hover leaves out
    let p: Spot = Point { x: LIMIT, y: 1, z: 2 }
    let m = Mode.Fast
    let s = [Speed.None_, Speed.By(p.far())]
    println(f"{p.x} {p.y} {p.bare()}")
    let there = fs.exists("a")
    let t = Tight { a: 1, b: 2 }
    let l = Lone { a: 1, b: 2 }
}
'''


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestMylaLspDocs(LspRequestHelpers, unittest.TestCase):
    """A declaration's `//` or `///` comment, in hover and completion
    (MYLA-2555). The server has the library it carries, as an installed one."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.binary = myla_tool("tools/lsp/main.my", "lsp")

    def server_command(self) -> list[str]:
        return [self.binary]

    def hover_at(self, uri, text, needle, offset=0, nth=0):
        """The hover at the `nth` line that has `needle`, `offset` into it."""
        line = [n for n, l in enumerate(text.split("\n")) if needle in l][nth]
        character = text.split("\n")[line].index(needle) + offset
        return self.at("textDocument/hover", uri, line, character)["contents"]["value"]

    def test_hover_shows_the_comment_above_the_declaration(self):
        uri = self.open(DOCUMENTED)
        self.assertEqual(self.client.diagnostics(1), {uri: []})
        for needle, offset, nth, want in (
                ("LIMIT,", 0, 0, "```myla\nconst LIMIT: int\n```\n\nThe most there can be,\nin `points`."),
                ("struct Point", 7, 0, "```myla\nstruct Point\n```\n\nA place.\n\n    Point { x: 1, y: 2 }"),
                ("p.x", 2, 0, "```myla\nx: int\n```\n\nAcross."),
                ("p.y", 2, 0, "```myla\ny: int\n```"),                          # not the comment beside x
                ("z: 2", 0, 0, "```myla\npriv z: int\n```\n\nPrivate to package '%s'.\n\nUp." % os.path.basename(self.root)),
                ("Mode.Fast", 0, 0, "```myla\nenum Mode\n```\n\nHow it goes."),
                ("Mode.Fast", 5, 0, "```myla\nFast\n```"),                      # on the enum's line
                ("Speed.None_", 6, 0, "```myla\nNone_\n```\n\nNot at all."),
                ("Speed.By", 6, 0, "```myla\nBy(int)\n```\n\nBy `int` a second."),
                ("trait Sized_", 6, 0, "```myla\ntrait Sized_\n```\n\nWhat has a size."),
                ("fun size", 4, 0, "```myla\nfun size(self) -> int\n```\n\nIts size."),
                ("p.far", 2, 0, "```myla\nfun far(self) -> int\n```\n\nIts distance\nfrom the corner."),
                ("p.bare", 2, 0, "```myla\nfun bare(self) -> int\n```"),
                ("typealias Spot", 10, 0, "```myla\ntypealias Spot = Point\n```\n\nAnother name of it."),
                ("Lone {", 0, 1, "```myla\nstruct Lone\n```"),                  # a blank line ends a comment
                ("Tight {", 0, 1, "```myla\nstruct Tight\n```\n\nOn the attribute's line."),
                ("Tight { a", 8, 1, "```myla\na: int\n```"),
                ("fun main", 4, 0, "```myla\nfun main()\n```"),
                ("let p", 4, 0, "```myla\nlet p: Spot\n```")):
            with self.subTest(at=needle, offset=offset):
                self.assertEqual(self.hover_at(uri, DOCUMENTED, needle, offset, nth), want)

    def test_hover_shows_the_library_s_and_another_file_s(self):
        uri = self.open(DOCUMENTED)
        println = self.hover_at(uri, DOCUMENTED, "println(f")
        self.assertRegex(println, r"^```myla\npub fun println\(s: str\)\n```\n\nWrite `s` to stdout, followed by a newline\.")
        self.assertRegex(self.hover_at(uri, DOCUMENTED, "fs.exists", 3), r"```\n\nWhether `path` names something that exists")
        self.write("lib.my", "// Another file's.\npub fun helper() {}\n")
        text = "from .lib import helper\nfun main() {\n    helper()\n}\n"
        user = self.open(text, "user.my")
        self.assertEqual(self.hover_at(user, text, "helper()"), "```myla\npub fun helper()\n```\n\nAnother file's.")
        # an open document's text counts, not the file's
        self.open("\n\n// As typed.\npub fun helper() {}\n", "lib.my")
        self.write("lib.my", "pub fun helper() {}\n")
        self.assertEqual(self.hover_at(user, text, "helper()"), "```myla\npub fun helper()\n```\n\nAs typed.")
        # and in a document that doesn't parse, where names are found by name
        broken = text + "fun g( {\n"
        self.client.send("textDocument/didChange", {"textDocument": {"uri": user, "version": 2}, "contentChanges": [{"text": broken}]})
        self.assertIn("As typed.", self.hover_at(user, broken, "helper()"))

    def completed(self, text, label, needle):
        """The completion item `label` after `needle` in `text`, as the client
        shows it: resolved when it is looked at."""
        uri = self.open(text, "typing.my")
        line = next(n for n, l in enumerate(text.split("\n")) if needle in l)
        character = text.split("\n")[line].index(needle) + len(needle)
        [item] = [i for i in self.at("textDocument/completion", uri, line, character)["items"] if i["label"] == label]
        self.assertNotIn("documentation", item)
        rid = self.client.send("completionItem/resolve", item, request=True)
        return self.client.response(rid)["result"]

    def test_completion_shows_it_when_an_item_is_looked_at(self):
        self.assertTrue(self.capabilities["completionProvider"]["resolveProvider"])
        self.write("lib.my", "// Another file's.\npub fun helper(n: int) {}\n// A box.\npub struct Box {\n    // Its size.\n    w: int,\n}\n"
                             "impl Box {\n    // Bigger.\n    fun grown(self) -> Box { return self }\n}\npub fun plain() {}\n")
        use = "from .lib import helper, Box\nfun main() {\n    let b = Box { w: 1 }\n    %s\n}\n"

        def doc(item):
            self.assertEqual(item["documentation"]["kind"], "markdown")
            return item["documentation"]["value"]
        self.assertEqual(doc(self.completed(use % "b.", "w", "b.")), "Its size.")
        grown = self.completed(use % "b.", "grown", "b.")
        self.assertEqual((doc(grown), grown["detail"], grown["label"], grown["kind"]), ("Bigger.", "fun grown(self) -> Box", "grown", 2))
        self.assertEqual(doc(self.completed(use % "help", "helper", "    help")), "Another file's.")
        self.assertIn("ASCII whitespace", doc(self.completed("fun main() {\n    let s = \"ab\"\n    s.\n}\n", "trim", "    s.")))
        self.assertIn("Whether `path` names", doc(self.completed("import std.fs as fs\nfun main() {\n    fs.\n}\n", "exists", "    fs.")))
        # the names of an import, one that a facade passes on too
        self.assertEqual(doc(self.completed("from .lib import \n", "helper", "import ")), "Another file's.")
        self.assertIn("followed by a newline", doc(self.completed("from std.io import \n", "println", "import ")))
        stacked = self.completed("from ui import \n", "hstack", "import ")
        self.assertIn("side by side", doc(stacked))
        self.assertIn("fun hstack(", stacked["detail"])
        # nothing to say: the item as it came
        self.assertNotIn("documentation", self.completed("from .lib import \n", "plain", "import "))
        self.assertNotIn("documentation", self.completed(use % "ret", "return", "    ret"))


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestMylaLspProjects(ProjectScenarios, unittest.TestCase):
    """Documents in a project with a path dependency (MYLA-97)."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.binary = myla_tool("tools/lsp/main.my", "lsp")

    def server_command(self) -> list[str]:
        return [self.binary, "--stdlib", STDLIB_ROOT]


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestMylaLspWorkspaceScan(WorkspaceScanScenarios, unittest.TestCase):
    """The workspace's files, listed with std.fs (MYLA-97)."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.binary = myla_tool("tools/lsp/main.my", "lsp")

    def server_command(self) -> list[str]:
        return [self.binary, "--stdlib", STDLIB_ROOT]


SCOPES = ("fun total(xs: [int]) -> int {\n"     # 0
          "    var total = 0\n"                      # 1
          "    for x in xs {\n"                      # 2
          "        total = total + x\n"              # 3
          "    }\n"                                  # 4
          "    return total\n"                       # 5
          "}\n"                                      # 6
          "fun main() {\n"                           # 7
          "    let xs = [1, 2]\n"                    # 8
          "    print(total(xs))\n"                   # 9
          "}\n")

KINDS = ("enum Color { Red, Green }\n"                                  # 0
         "enum Light { Red, Off }\n"                                     # 1
         "struct P { x: int }\n"                                         # 2
         "struct Q { x: int }\n"                                         # 3
         "fun first<T>(xs: [T], f: (T) -> T) -> T {\n"                   # 4
         "    return f(xs[0])\n"                                         # 5
         "}\n"                                                           # 6
         "fun main() {\n"                                                # 7
         "    let c = Color.Red\n"                                       # 8
         "    let p = P { x: 1 }\n"                                      # 9
         "    match c {\n"                                               # 10
         "        Color.Red => print(first([p.x], (v: int) => v + 1)),\n"  # 11
         "        _ => {},\n"                                            # 12
         "    }\n"                                                       # 13
         "    match Some(p) {\n"                                         # 14
         "        Some(P { x: n }) => print(n),\n"                       # 15
         "        None => {},\n"                                         # 16
         "    }\n"                                                       # 17
         "}\n")


class ScopeScenarios(LspRequestHelpers):
    """Definition, hover and references resolved by scope and imports
    (MYLA-51, step 5): a name means the declaration in scope where it is
    used, not any declaration so named."""

    def defn(self, uri, line, character):
        return self.at("textDocument/definition", uri, line, character)

    def hover(self, uri, line, character):
        h = self.at("textDocument/hover", uri, line, character)
        return h and h["contents"]["value"].removeprefix("```myla\n").split("\n```")[0]    # (its comment: TestMylaLspDocs)

    def refs(self, uri, line, character, decl=True):
        found = self.at("textDocument/references", uri, line, character, context={"includeDeclaration": decl})
        return sorted((l["uri"], l["range"]["start"]["line"], l["range"]["start"]["character"],
                       l["range"]["end"]["character"]) for l in found)

    def test_locals_and_parameters(self):
        uri = self.open(SCOPES)
        self.assertEqual(self.defn(uri, 3, 8), {"uri": uri, "range": rng(1, 8, 13)})      # the local
        self.assertEqual(self.defn(uri, 3, 16), {"uri": uri, "range": rng(1, 8, 13)})
        self.assertEqual(self.defn(uri, 9, 10), {"uri": uri, "range": rng(0, 4, 9)})      # the function
        self.assertEqual(self.defn(uri, 2, 13), {"uri": uri, "range": rng(0, 10, 12)})    # the parameter
        self.assertEqual(self.defn(uri, 9, 16), {"uri": uri, "range": rng(8, 8, 10)})     # main's xs
        self.assertEqual(self.defn(uri, 3, 24), {"uri": uri, "range": rng(2, 8, 9)})      # the loop variable
        self.assertEqual(self.hover(uri, 3, 8), "var total: int")
        self.assertEqual(self.hover(uri, 3, 24), "let x: int")
        self.assertEqual(self.hover(uri, 2, 13), "xs: [int]")
        self.assertEqual(self.hover(uri, 9, 10), "fun total(xs: [int]) -> int")

    def test_references_follow_the_declaration(self):
        uri = self.open(SCOPES)
        self.assertEqual(self.refs(uri, 3, 8), [(uri, 1, 8, 13), (uri, 3, 8, 13), (uri, 3, 16, 21), (uri, 5, 11, 16)])
        self.assertEqual(self.refs(uri, 3, 8, decl=False), [(uri, 3, 8, 13), (uri, 3, 16, 21), (uri, 5, 11, 16)])
        self.assertEqual(self.refs(uri, 0, 4), [(uri, 0, 4, 9), (uri, 9, 10, 15)])
        self.assertEqual(self.refs(uri, 8, 8), [(uri, 8, 8, 10), (uri, 9, 16, 18)])

    def test_references_in_other_files_skip_their_locals(self):
        other = self.write("other.my", "fun use_it() -> int {\n    let total = 1\n    return total\n}\n")
        uri = self.open(SCOPES)
        self.assertEqual(self.refs(uri, 0, 4), [(uri, 0, 4, 9), (uri, 9, 10, 15)])

    def test_variants_fields_and_type_parameters(self):
        uri = self.open(KINDS)
        self.assertEqual(self.defn(uri, 8, 18), {"uri": uri, "range": rng(0, 13, 16)})    # Color.Red, not Light's
        self.assertEqual(self.defn(uri, 11, 14), {"uri": uri, "range": rng(0, 13, 16)})   # in a pattern
        self.assertEqual(self.defn(uri, 9, 16), {"uri": uri, "range": rng(2, 11, 12)})    # P's x, not Q's
        self.assertEqual(self.defn(uri, 15, 17), {"uri": uri, "range": rng(2, 11, 12)})   # in a struct pattern
        self.assertEqual(self.defn(uri, 15, 34), {"uri": uri, "range": rng(15, 20, 21)})  # the match binding
        self.assertEqual(self.hover(uri, 15, 34), "let n: int")       # typed by the pattern (MYLA-1260)
        self.assertEqual(self.defn(uri, 4, 18), {"uri": uri, "range": rng(4, 10, 11)})    # a type parameter
        self.assertEqual(self.hover(uri, 4, 18), "type parameter T")
        self.assertEqual(self.defn(uri, 11, 52), {"uri": uri, "range": rng(11, 41, 42)})  # a lambda parameter
        self.assertEqual(self.hover(uri, 11, 52), "v: int")
        self.assertEqual(self.refs(uri, 0, 13), [(uri, 0, 13, 16), (uri, 8, 18, 21), (uri, 11, 14, 17)])

    def test_a_file_s_own_get(self):
        # the prelude's free `get(m, k)` went for `m.get(k)` (MYLA-393): a
        # file may declare a `get`, and a call of it is its own
        uri = self.open("fun get(url: str) -> str {\n"                  # 0
                        "    return url\n"
                        "}\n"
                        "fun main() {\n"                                # 3
                        "    let m = [\"k\": \"v\"]\n"
                        "    print(get(\"x\"))\n"                       # 5
                        "    print(m.get(\"k\").unwrap_or(\"\"))\n"
                        "}\n", name="own_get.my")
        self.assertEqual(self.defn(uri, 5, 11), {"uri": uri, "range": rng(0, 4, 7)})
        self.assertEqual(self.hover(uri, 5, 11), "fun get(url: str) -> str")
        self.assertEqual(self.refs(uri, 0, 4), [(uri, 0, 4, 7), (uri, 5, 10, 13)])

    def test_names_in_a_method_s_test_cases(self):
        # a method's `#test` cases (D116) resolve in the module's scope
        uri = self.open("const BASE: int = 2\n"
                        "struct C {\n    n: int,\n}\n"
                        "impl C {\n"
                        "    #test(C { n: BASE }, 1)[3]\n"
                        "    fun add(self, k: int) -> int {\n        return self.n + k\n    }\n"
                        "}\n")
        self.assertEqual(self.defn(uri, 5, 18), {"uri": uri, "range": rng(0, 6, 10)})   # BASE
        self.assertEqual(self.defn(uri, 5, 10), {"uri": uri, "range": rng(1, 7, 8)})    # C
        self.assertEqual(self.defn(uri, 5, 14), {"uri": uri, "range": rng(2, 4, 5)})    # C's n

    def test_explicit_type_arguments(self):
        # a call's type arguments (D169, MYLA-373) resolve as a type's do
        uri = self.open("struct P { x: int }\n"                       # 0
                        "fun mk<T>() -> [T] {\n    return []\n}\n"    # 1
                        "fun main() {\n"                              # 4
                        "    let ps = mk<P>()\n"                      # 5
                        "    print(ps.len())\n}\n")
        self.assertEqual(self.defn(uri, 5, 16), {"uri": uri, "range": rng(0, 7, 8)})    # P
        self.assertEqual(self.defn(uri, 5, 13), {"uri": uri, "range": rng(1, 4, 6)})    # mk

    def test_trait_functions_without_self(self):
        # D172 (MYLA-384): `T.zero()` is the bound's trait's function, `int.zero()`
        # and `Money.zero()` their impls'; the type parameter shows its bounds
        uri = self.open("trait Zero {\n    fun zero() -> Self\n}\n"                       # 0
                        "impl Zero for int {\n    fun zero() -> int { return 0 }\n}\n"     # 3
                        "struct Money { c: int }\n"                                        # 6
                        "impl Zero for Money {\n    fun zero() -> Money { return Money { c: 0 } }\n}\n"   # 7
                        "fun make<T: Zero>() -> T {\n    return T.zero()\n}\n"            # 10
                        "fun main() {\n"                                                   # 13
                        "    print(int.zero())\n"                                          # 14
                        "    print(Money.zero().c)\n}\n")                                  # 15
        self.assertEqual(self.defn(uri, 11, 13), {"uri": uri, "range": rng(1, 8, 12)})    # T.zero: the trait's
        self.assertEqual(self.hover(uri, 11, 13), "fun zero() -> Self")
        self.assertEqual(self.defn(uri, 11, 11), {"uri": uri, "range": rng(10, 9, 10)})   # T
        self.assertEqual(self.hover(uri, 11, 11), "type parameter T: Zero")
        self.assertEqual(self.defn(uri, 14, 15), {"uri": uri, "range": rng(4, 8, 12)})    # int.zero: its impl's
        self.assertEqual(self.hover(uri, 14, 15), "fun zero() -> int")
        self.assertEqual(self.defn(uri, 15, 17), {"uri": uri, "range": rng(8, 8, 12)})    # Money.zero
        self.assertEqual(self.defn(uri, 15, 24), {"uri": uri, "range": rng(6, 15, 16)})   # its result's field

    def test_a_module_s_type_by_the_module_s_name(self):
        # `m.T` in a type (D170, MYLA-371): `T` is the module's declaration,
        # `m` the module
        geo = self.write("geo.my", "// geo\npub struct Point {\n    x: int,\n}\n"
                                   "pub fun zero() -> Point {\n    return Point { x: 0 }\n}\n")
        uri = self.open("import geo as g\n"                       # 0
                        "fun origin() -> g.Point {\n"            # 1
                        "    return g.zero()\n"                  # 2
                        "}\n"
                        "fun xs(ps: [g.Point]) -> int {\n"       # 4
                        "    return ps.len()\n}\n")
        self.assertEqual(self.defn(uri, 1, 18), {"uri": _uri(geo), "range": rng(1, 11, 16)})   # Point
        self.assertEqual(self.defn(uri, 4, 14), {"uri": _uri(geo), "range": rng(1, 11, 16)})   # in a list type
        self.assertEqual(self.defn(uri, 1, 16), {"uri": _uri(geo), "range": rng(0, 0, 0)})     # the module
        self.assertEqual(self.hover(uri, 1, 18), "pub struct Point")

    def test_a_module_s_trait_in_a_bound(self):
        # `T: m.Trait` (MYLA-398): the trait is the module's declaration,
        # `m` the module
        geo = self.write("geo.my", "// geo\npub trait Area {\n    fun area(self) -> int\n}\n")
        uri = self.open("import geo as g\n"                             # 0
                        "fun total<T: g.Area>(x: T) -> int {\n"        # 1
                        "    return x.area()\n"                        # 2
                        "}\n")
        self.assertEqual(self.defn(uri, 1, 16), {"uri": _uri(geo), "range": rng(1, 10, 14)})   # Area
        self.assertEqual(self.defn(uri, 1, 13), {"uri": _uri(geo), "range": rng(0, 0, 0)})     # the module
        self.assertEqual(self.hover(uri, 1, 10), "type parameter T: g.Area")

    def test_a_trait_object_s_traits(self):
        # `any A + m.B` (D898, MYLA-2441): each name is its trait
        geo = self.write("geo.my", "// geo\npub trait Area {\n    fun area(self) -> int\n}\n")
        uri = self.open("import geo as g\n"                                          # 0
                        "trait Named {\n    fun name(self) -> str\n}\n"              # 1
                        "fun shown(xs: [any Named + g.Area]) -> any Named {\n"       # 4
                        "    let x = xs[0]\n"                                        # 5
                        "    print(x.name())\n"                                      # 6
                        "    return x as any Named\n}\n")                            # 7
        self.assertEqual(self.defn(uri, 4, 21), {"uri": uri, "range": rng(1, 6, 11)})           # Named
        self.assertEqual(self.defn(uri, 4, 29), {"uri": _uri(geo), "range": rng(1, 10, 14)})    # g.Area
        self.assertEqual(self.defn(uri, 7, 21), {"uri": uri, "range": rng(1, 6, 11)})
        self.assertEqual(self.hover(uri, 4, 5), "fun shown(xs: [any Named + g.Area]) -> any Named")
        self.assertEqual(self.refs(uri, 1, 6, decl=False), [(uri, 4, 19, 24), (uri, 4, 43, 48), (uri, 7, 20, 25)])
        self.assertIsNotNone(self.request("textDocument/documentSymbol", uri))

    def test_a_module_trait_s_functions_on_a_type_parameter(self):
        # `T.zero()` with `T: g.Zero` (MYLA-398's follow-up, MYLA-417): the
        # module's trait's members, as a bound by the trait's plain name has
        geo = self.write("geo.my", "// geo\npub trait Zero {\n    fun zero() -> Self\n    fun one() -> Self\n}\n")
        text = ("import geo as g\n"                              # 0
                "fun make<T: g.Zero>() -> T {\n"                 # 1
                "    return T.zero()\n"                          # 2
                "}\n")
        uri = self.open(text)
        self.assertEqual(self.defn(uri, 2, 13), {"uri": _uri(geo), "range": rng(2, 8, 12)})   # T.zero: the trait's
        lines = text.splitlines()
        self.client.send("textDocument/didChange", {"textDocument": {"uri": uri, "version": 2},
                                                     "contentChanges": [{"text": "\n".join(lines[:2] + ["    return T."] + lines[3:]) + "\n"}]})
        items = self.at("textDocument/completion", uri, 2, len("    return T."))["items"]
        self.assertEqual(sorted(i["label"] for i in items), ["one", "zero"])

    def test_a_trait_s_async_methods(self):
        # MYLA-2488: hover, completion and signature help show `async`, as
        # the trait declares it, whatever its impls are
        text = ("trait Source {\n    async fun read(var self, n: int) -> int\n    async fun open(p: str) -> Self\n}\n"   # 0
                "async fun first<S: Source>(s: S) -> int {\n"   # 4
                "    var r = s\n"                               # 5
                "    let t = await S.open(\"a\")\n"             # 6
                "    return await r.read(4)\n"                  # 7
                "}\n")
        uri = self.open(text)
        self.assertEqual(self.hover(uri, 7, 20), "async fun read(var self, n: int) -> int")
        self.assertEqual(self.hover(uri, 6, 21), "async fun open(p: str) -> Self")
        self.assertEqual(self.defn(uri, 7, 20), {"uri": uri, "range": rng(1, 14, 18)})
        help = self.at("textDocument/signatureHelp", uri, 7, len("    return await r.read("))
        self.assertEqual(help["signatures"][0]["label"], "async fun read(var self, n: int) -> int")
        items = self.at("textDocument/completion", uri, 7, len("    return await r."))["items"]
        self.assertEqual([(i["label"], i["detail"]) for i in items if i["label"] == "read"],
                         [("read", "async fun read(var self, n: int) -> int")])

    # Two sources, the impl of the one with a plain `fun` above the trait: what
    # the receiver is decides what is shown (MYLA-2499)
    ASYNC = ("import std.task as task\n\nstruct Memory { text: str }\n\n"            # 0 to 3
             "impl Source for Memory {\n"                                             # 4
             "    fun read(var self, n: int) -> str { return self.text[:n] }\n}\n\n"  # 5 to 7
             "trait Source {\n    async fun read(var self, n: int) -> str\n}\n\n"     # 8 to 11
             "async fun f<S: Source>(s: S, o: any Source, m: Memory) {\n"             # 12
             "    var bound = s\n    var object = o\n    var own = m\n"               # 13 to 15
             "    print(await bound.read(1))\n"                                       # 16
             "    print(await object.read(2))\n"                                      # 17
             "    print(own.read(3))\n"                                               # 18
             "    become await f(s, o, m)\n}\n")                                      # 19

    def test_async_follows_the_receiver(self):
        uri = self.open(self.ASYNC)
        lines = self.ASYNC.splitlines()
        for row, want in ((16, "async fun"), (17, "async fun"), (18, "fun")):
            with self.subTest(line=lines[row].strip()):
                sig = want + " read(var self, n: int) -> str"
                at = lines[row].index("read(")
                self.assertEqual(self.hover(uri, row, at + 1), sig)
                help = self.at("textDocument/signatureHelp", uri, row, at + len("read("))
                self.assertEqual(help["signatures"][0]["label"], sig)
        self.assertEqual(self.hover(uri, 19, lines[19].index("f(")),
                         "async fun f<S: Source>(s: S, o: any Source, m: Memory)")
        # and while the argument isn't written yet, so nothing parses
        for row in (16, 17):
            with self.subTest(unfinished=lines[row].strip()):
                cut = lines[row][:lines[row].index("read(") + len("read(")]
                self.client.send("textDocument/didChange", {
                    "textDocument": {"uri": uri, "version": 2},
                    "contentChanges": [{"text": "\n".join(lines[:row] + [cut] + lines[row + 1:]) + "\n"}]})
                help = self.at("textDocument/signatureHelp", uri, row, len(cut))
                self.assertEqual(help["signatures"][0]["label"], "async fun read(var self, n: int) -> str")

    # -- implement the missing methods (MYLA-2499) ---------------------------

    def fixes(self, uri, line, **context):
        """The code actions at the start of `line`."""
        return self.request("textDocument/codeAction", uri, range=rng(line, 0, 0),
                            context={"diagnostics": [], **context})

    def applied(self, uri, text, action):
        """`text` with the action's one insertion made."""
        (edit,) = action["edit"]["changes"][uri]
        start = edit["range"]["start"]
        self.assertEqual(start, edit["range"]["end"])
        lines = text.split("\n")
        line = lines[start["line"]]
        lines[start["line"]] = line[:start["character"]] + edit["newText"] + line[start["character"]:]
        return "\n".join(lines)

    def test_implement_the_missing_methods(self):
        self.assertEqual(self.capabilities["codeActionProvider"], {"codeActionKinds": ["quickfix"]})
        text = ("trait Source<T> {\n    async fun read(var self, n: int) -> Option<T>\n    fun name(self) -> str\n"   # 0 to 2
                "    async fun open(path: str) -> Self\n    async fun close(self)\n}\n"                              # 3 to 5
                "struct Memory { text: str }\n"                                                                    # 6
                "impl Source<str> for Memory {\n"                                                                  # 7
                "    fun name(self) -> str { return \"memory\" }\n\n    // the rest\n}\n"                          # 8 to 11
                "struct Empty {}\nimpl Source<int> for Empty {}\n")                                                # 12, 13
        uri = self.open(text)
        diags = self.client.diagnostics(1, full=True)[uri]
        missing = [d for d in diags if "is missing method(s)" in d["message"]]
        self.assertEqual(len(missing), 2, diags)
        for line in (7, 9):
            (action,) = self.fixes(uri, line, diagnostics=missing)
            self.assertEqual((action["title"], action["kind"]), ("Implement the missing methods of 'Source'", "quickfix"))
            self.assertEqual(action["diagnostics"], missing[:1])
        text = self.applied(uri, text, action)
        self.assertIn("    // the rest\n\n"
                      "    async fun read(var self, n: int) -> Option<str> {\n        panic(\"not written yet\")\n    }\n\n"
                      "    async fun open(path: str) -> Memory {\n        panic(\"not written yet\")\n    }\n\n"
                      "    async fun close(self) {\n        panic(\"not written yet\")\n    }\n}\nstruct Empty", text)
        # the impl without a body line, after the first edit
        self.client.send("textDocument/didChange", {"textDocument": {"uri": uri, "version": 2},
                                                     "contentChanges": [{"text": text}]})
        row = text.split("\n").index("impl Source<int> for Empty {}")
        (action,) = self.fixes(uri, row)
        text = self.applied(uri, text, action)
        self.assertIn("impl Source<int> for Empty {\n    async fun read(var self, n: int) -> Option<int> {\n", text)
        self.client.send("textDocument/didChange", {"textDocument": {"uri": uri, "version": 3},
                                                     "contentChanges": [{"text": text}]})
        self.assertEqual(self.fixes(uri, row), [])                  # nothing is missing any more
        path = self.write("written.my", text)
        proc = subprocess.run([selfhost_tool("main"), "check", path, "--stdlib", STDLIB_ROOT], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_implement_the_missing_methods_of_an_imported_trait(self):
        # a module's trait, by its name and by the module's; an actor; and
        # where nothing is offered
        self.write("store.my", "pub trait Store {\n    async fun load(self, key: str) -> Option<str>\n}\n")
        text = ("import .store as store\nfrom .store import Store\n"
                "actor Memory { rows: [str: str] }\nimpl Store for Memory {\n}\n"      # 2 to 4
                "struct Nothing {}\nimpl store.Store for Nothing {\n}\n"               # 5 to 7
                "impl Nothing {\n}\nimpl Lost for Nothing {\n}\n")                     # 8 to 11
        uri = self.open(text)
        for line in (3, 6):
            with self.subTest(line=line):
                (action,) = self.fixes(uri, line)
                (edit,) = action["edit"]["changes"][uri]
                self.assertEqual(edit["newText"],
                                 "    async fun load(self, key: str) -> Option<str> {\n        panic(\"not written yet\")\n    }\n")
        for line in (2, 5, 8, 10):
            self.assertEqual(self.fixes(uri, line), [], text.split("\n")[line])
        self.assertEqual(self.fixes(uri, 3, only=["refactor"]), [])
        self.assertEqual(len(self.fixes(uri, 3, only=["quickfix"])), 1)

    def test_unicode_identifiers(self):
        # XID identifiers (MYLA-84); ranges in UTF-16 units, 😀 counting two
        uri = self.open('fun main() {\n    let größe = 1\n    let 日本 = größe\n    print(f"😀{日本}")\n}\n')
        self.assertEqual(self.defn(uri, 2, 14), {"uri": uri, "range": rng(1, 8, 13)})
        self.assertEqual(self.defn(uri, 3, 15), {"uri": uri, "range": rng(2, 8, 10)})
        self.assertEqual(self.hover(uri, 2, 9), "let 日本: int")

    def test_imports(self):
        decoy = self.write("a.my", "pub fun helper() -> int {\n    return 0\n}\n")
        util = self.write("util.my", "// util\npub fun helper() -> int {\n    return 1\n}\n")
        uri = self.open("from util import helper\nfrom util import helper as h\nimport util\n"
                        "from std.fs import read_to_string\n"
                        "fun main() {\n    print(helper() + h() + util.helper())\n}\n")
        at_util = {"uri": _uri(util), "range": rng(1, 8, 14)}
        self.assertEqual(self.defn(uri, 5, 10), at_util)
        self.assertEqual(self.defn(uri, 0, 18), at_util)          # the imported name
        self.assertEqual(self.defn(uri, 5, 21), at_util)          # through an alias
        self.assertEqual(self.defn(uri, 5, 33), at_util)          # through the module
        self.assertEqual(self.defn(uri, 5, 28), {"uri": _uri(util), "range": rng(0, 0, 0)})
        fs = os.path.join(STDLIB_ROOT, "std", "fs.my")
        found = self.defn(uri, 3, 22)
        self.assertEqual(found["uri"], _uri(fs))
        with open(fs, encoding="utf-8") as fh:
            line = fh.read().splitlines()[found["range"]["start"]["line"]]
        self.assertIn("fun read_to_string(", line)
        self.assertEqual(self.hover(uri, 5, 21), "pub fun helper() -> int")


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestMylaLspScopes(ScopeScenarios, unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.binary = myla_tool("tools/lsp/main.my", "lsp")

    def server_command(self) -> list[str]:
        return [self.binary, "--stdlib", STDLIB_ROOT]


TYPED = ("struct P { x: int, y: int }\n"                       # 0
         "impl P {\n"                                           # 1
         "    fun norm(self) -> int {\n"                        # 2
         "        return self.x + self.y\n"                     # 3
         "    }\n"                                              # 4
         "    fun scaled(self, k: int) -> P {\n"                # 5
         "        return P { x: self.x * k, y: self.y * k }\n"  # 6
         "    }\n"                                              # 7
         "}\n"                                                  # 8
         "struct Q { x: int, name: str }\n"                     # 9
         "enum Color { Red, Green }\n"                          # 10
         "fun make() -> P {\n"                                  # 11
         "    return P { x: 1, y: 2 }\n"                        # 12
         "}\n"                                                  # 13
         "fun main() {\n"                                       # 14
         "    let p = make()\n"                                 # 15
         "    let q = Q { x: 1, name: \"q\" }\n"              # 16
         "    let ps = [p]\n"                                   # 17
         "    print(p.norm() + q.x + ps[0].scaled(2).y)\n"      # 18
         "    let c = Color.Red\n"                              # 19
         "}\n")

SIGNATURES = ("pub fun first<T: Eq>(xs: [T]) -> T {\n    return xs[0]\n}\n"
              "pub struct Box<T> { value: T }\n"
              "trait Show {\n    fun show(self) -> str\n}\n"
              "impl<T> Show for Box<T> {\n    fun show(self) -> str {\n        return \"box\"\n    }\n}\n")


# Trait objects (MYLA-2446): methods through one, of several traits, one of
# them a module's and one with a type argument.
OBJECTS = ("import geo as g\n"                                          # 0
           "trait Counter {\n"                                          # 1
           "    fun add(var self, step: int, twice: bool) -> int\n"     # 2
           "}\n"                                                        # 3
           "trait Source<T> {\n"                                        # 4
           "    fun pull(var self) -> Option<T>\n"                      # 5
           "}\n"                                                        # 6
           "struct Steps { n: int }\n"                                  # 7
           "impl Counter for Steps {\n"                                 # 8
           "    fun add(var self, step: int, twice: bool) -> int {\n"   # 9
           "        self.n += step\n"                                   # 10
           "        return self.n\n"                                    # 11
           "    }\n"                                                    # 12
           "}\n"                                                        # 13
           "typealias Both = any Counter + g.Area\n"                    # 14
           "fun use_all(c: any Counter + g.Area, s: any Source<str> + Counter, cs: [any Counter], b: Both) -> int {\n"   # 15
           "    var one = c\n"                                          # 16
           "    let n = one.add(1, true) + one.area()\n"                # 17
           "    var src = s\n"                                          # 18
           "    let got = src.pull()\n"                                 # 19
           "    let first = cs[0]\n"                                    # 20
           "    let size = b.area()\n"                                  # 21
           "    let o = Steps { n: 1 } as any Counter\n"                # 22
           "    let same = same_one(o)\n"                               # 23
           "    return n\n"                                             # 24
           "}\n"                                                        # 25
           "fun same_one<T>(x: T) -> T { return x }\n")


class TypeScenarios(LspRequestHelpers):
    """Members through values and completion by the receiver's type, and
    fuller signatures (MYLA-51, step 6)."""

    def defn(self, uri, line, character):
        return self.at("textDocument/definition", uri, line, character)

    def hover(self, uri, line, character):
        h = self.at("textDocument/hover", uri, line, character)
        return h and h["contents"]["value"].removeprefix("```myla\n").split("\n```")[0]    # (its comment: TestMylaLspDocs)

    def labels(self, uri, line, character):
        return sorted(i["label"] for i in self.at("textDocument/completion", uri, line, character)["items"])

    def change(self, uri, text, version=2):
        self.client.send("textDocument/didChange", {"textDocument": {"uri": uri, "version": version},
                                                     "contentChanges": [{"text": text}]})

    def test_members_through_values(self):
        uri = self.open(TYPED)
        line = TYPED.splitlines()[18]
        self.assertEqual(self.defn(uri, 18, line.index("norm")), {"uri": uri, "range": rng(2, 8, 12)})
        self.assertEqual(self.defn(uri, 18, line.index("q.x") + 2), {"uri": uri, "range": rng(9, 11, 12)})
        self.assertEqual(self.defn(uri, 18, line.index("scaled")), {"uri": uri, "range": rng(5, 8, 14)})
        self.assertEqual(self.defn(uri, 18, line.index(".y") + 1), {"uri": uri, "range": rng(0, 19, 20)})
        self.assertEqual(self.defn(uri, 3, 20), {"uri": uri, "range": rng(0, 11, 12)})      # self.x
        self.assertEqual(self.hover(uri, 18, line.index("norm")), "fun norm(self) -> int")
        self.assertEqual(self.hover(uri, 15, 8), "let p: P")
        self.assertEqual(self.hover(uri, 17, 8), "let ps: [P]")

    def test_methods_through_a_trait_object(self):
        geo = self.write("geo.my", "// geo\npub trait Area {\n    fun area(self) -> int\n}\n")
        uri = self.open(OBJECTS)
        self.assertEqual(self.client.diagnostics(1), {uri: []})
        lines = OBJECTS.splitlines()
        self.assertEqual(self.defn(uri, 17, lines[17].index("add")), {"uri": uri, "range": rng(2, 8, 11)})
        self.assertEqual(self.defn(uri, 17, lines[17].index("area")), {"uri": _uri(geo), "range": rng(2, 8, 12)})
        self.assertEqual(self.defn(uri, 21, lines[21].index("area")), {"uri": _uri(geo), "range": rng(2, 8, 12)})
        self.assertEqual(self.hover(uri, 19, lines[19].index("pull")), "fun pull(var self) -> Option<str>")
        self.assertEqual(self.hover(uri, 17, lines[17].index("add")), "fun add(var self, step: int, twice: bool) -> int")
        for line, want in ((15, "c: any Counter + g.Area"), (16, "var one: any Counter + g.Area"), (17, "let n: int"),
                           (18, "var src: any Source<str> + Counter"), (19, "let got: Option<str>"),
                           (20, "let first: any Counter"), (21, "let size: int"), (22, "let o: any Counter"),
                           (23, "let same: any Counter")):
            with self.subTest(line=line):
                self.assertEqual(self.hover(uri, line, 12 if line == 15 else 8), want)
        # signature help, the argument the cursor is in
        help = self.at("textDocument/signatureHelp", uri, 17, lines[17].index("true"))
        self.assertEqual([p["label"] for p in help["signatures"][0]["parameters"]], ["step: int", "twice: bool"])
        self.assertEqual(help["activeParameter"], 1)

    def test_completion_after_a_trait_object(self):
        # the methods of all its traits, and nothing of the type inside
        self.write("geo.my", "// geo\npub trait Area {\n    fun area(self) -> int\n}\n")
        uri = self.open(OBJECTS)
        lines = OBJECTS.splitlines()
        for typed, expected in (("c.", ["add", "area"]), ("s.", ["add", "pull"]), ("cs[0].", ["add"]), ("b.", ["add", "area"]),
                                ("c.ar", ["add", "area"])):
            with self.subTest(typed=typed):
                self.change(uri, "\n".join(lines[:17] + ["    print(" + typed] + lines[17:]) + "\n")
                self.assertEqual(self.labels(uri, 17, len("    print(" + typed)), expected)

    def test_an_object_of_the_prelude_s_traits(self):
        # `Iterator` and `Format` are declared in no file: their methods
        # complete and give their types
        text = ("fun f(it: any Iterator<str>, x: any Format) -> str {\n    var c = it\n    let got = c.next()\n"
                "    for word in it { return word }\n    return x.format(\"\")\n}\n")
        uri = self.open(text)
        self.assertEqual(self.client.diagnostics(1), {uri: []})
        self.assertEqual(self.hover(uri, 2, 8), "let got: Option<str>")
        self.assertEqual(self.hover(uri, 3, 8), "let word: str")
        self.assertIsNone(self.defn(uri, 2, 17))
        for typed, expected in (("it.", ["next"]), ("x.", ["format"])):
            with self.subTest(typed=typed):
                self.change(uri, text.replace("    return x.format", "    " + typed + "\n    return x.format"))
                self.assertEqual(self.labels(uri, 4, 4 + len(typed)), expected)

    def test_rename_through_a_trait_object(self):
        # the trait's method, the impl's and the calls on an object are one
        self.write("geo.my", "// geo\npub trait Area {\n    fun area(self) -> int\n}\n")
        uri = self.open(OBJECTS)
        call = OBJECTS.splitlines()[17].index("add")
        got = self.at("textDocument/rename", uri, 17, call, newName="bump")
        spots = sorted((e["range"]["start"]["line"], e["range"]["start"]["character"]) for e in got["changes"][uri])
        self.assertEqual(spots, [(2, 8), (9, 8), (17, call)])

    def test_a_trait_object_s_errors(self):
        # under what is wrong, with the help
        text = ("trait Shape {\n    fun area(self) -> int\n}\nstruct Dot { x: int }\n"            # 0 to 3
                "impl Shape for Dot { fun area(self) -> int { return self.x } }\n"                  # 4
                "fun plain(s: Shape) -> int {\n    return 1\n}\n"                                  # 5
                "fun object(s: any Shape) -> int {\n    return s.x\n}\n"                           # 8
                "fun all(dots: [Dot]) -> [any Shape] {\n    return dots\n}\n"                      # 11
                "fun missing() -> any Shape {\n    return 3\n}\n"                                  # 14
                "fun ordered(a: any Ord) {}\n")                                                    # 17
        uri = self.open(text)
        got = self.client.diagnostics(1, full=True)[uri]
        lines = text.splitlines()
        want = {5: ("Shape", "'Shape' is a trait, not a type", "write 'any Shape', or '<T: Shape>'"),
                9: ("s.x", "'any Shape' has no field 'x'", ""),
                12: ("return dots", "found '[Dot]'", "dots.map((x) => x as any Shape)"),
                15: ("return 3", "found 'int32'", "Shape"),
                17: ("Ord", "the trait 'Ord' can't be used as a type", "write '<T: Ord>'")}
        self.assertEqual(sorted(d["range"]["start"]["line"] for d in got), sorted(want))
        for d in got:
            line = d["range"]["start"]["line"]
            at, message, help = want[line]
            with self.subTest(line=line):
                self.assertIn(message, d["message"])
                self.assertIn(help, d["message"])
                col = d["range"]["start"]["character"]
                self.assertEqual(lines[line][col:d["range"]["end"]["character"]], at)

    def test_a_method_named_as_another_package_s_priv_one(self):
        # std.collections.heap has a `priv fun sift_down` on `Heap`: the
        # program's own is the one a call here means (MYLA-2391)
        lib = self.write("lib.my", "from std.collections.heap import Heap\nimpl<T: Ord> Heap<T> {\n"
                                   "    fun sift_down(self) -> int {\n        return 1\n    }\n}\npub fun one() -> int { return 1 }\n")
        uri = self.open("import std.collections.heap as heap\nfrom .lib import one\nfun main() {\n"
                        "    let h = heap.of([one()])\n    print(h.sift_down())\n}\n")
        self.assertEqual(self.defn(uri, 4, 14), {"uri": _uri(lib), "range": rng(2, 8, 17)})
        self.assertEqual(self.hover(uri, 4, 14), "fun sift_down(self) -> int")

    def test_a_method_named_as_a_public_one_of_another_package(self):
        # std.simd has a public `store` on lists, which std.image loads for
        # itself: a call here means the program's own, also where the file
        # imports std.simd first, which the checker reports (MYLA-2435)
        lib = self.write("lists.my", "impl [int] {\n    fun store(self) -> int {\n        return 1\n    }\n}\npub fun one() -> int { return 1 }\n")
        own = "impl [int] {\n    fun store(self) -> int { return 2 }\n}\nfun main() {\n    print([1].store())\n}\n"
        uri = self.open("import std.image as image\n" + own)
        self.assertEqual(self.client.diagnostics(1), {uri: []})
        self.assertEqual(self.defn(uri, 5, 14), {"uri": uri, "range": rng(2, 8, 13)})
        self.assertEqual(self.hover(uri, 5, 14), "fun store(self) -> int")
        for name, first in (("alone.my", "import std.image as image"), ("both.my", "import std.simd as simd")):
            with self.subTest(first=first):
                uri = self.open(first + "\nfrom .lists import one\nfun main() {\n    let n = [one()].store()\n}\n", name)
                self.assertEqual(self.defn(uri, 3, 21), {"uri": _uri(lib), "range": rng(1, 8, 13)})
                self.assertEqual(self.hover(uri, 3, 8), "let n: int")
                items = self.at("textDocument/completion", uri, 3, 20)["items"]
                self.assertEqual([i["detail"] for i in items if i["label"] == "store"], ["fun store(self) -> int"])
        # std.simd's own, where the program has none
        uri = self.open("import std.simd as simd\nfun main() {\n    var xs = [1]\n    xs.store(0, 1)\n}\n", "simds.my")
        self.assertIn("/std/simd.my", self.defn(uri, 3, 8)["uri"])

    def hovers(self, uri, text):
        """What hover shows at each name a `^` in a comment below it points
        at, where the comment gives it: `// ^ let r: Rect`."""
        lines = text.splitlines()
        for i, line in enumerate(lines):
            m = re.match(r"\s*//\s*\^ (.*)", line)
            if not m:
                code = i
            else:
                with self.subTest(line=code, name=lines[code].strip()):
                    self.assertEqual(self.hover(uri, code, line.index("^")), m.group(1))

    def test_a_type_is_what_its_declaration_s_file_means(self):
        # MYLA-2580: a type's name was looked up in the file that reads the
        # signature, which may have none, or another type of that name
        round_ = self.write("round.my", "pub struct Rect { radius: int }\nimpl Rect {\n    fun big(self) -> bool { return self.radius > 9 }\n}\n")
        self.write("flat.my", "pub struct Rect { width: int }\nimpl Rect {\n    fun big(self) -> bool { return self.width > 9 }\n}\n")
        lib = self.write("lib.my", "from .round import Rect\nimport .round as rd\npub enum Ev {\n    Key(Rect)\n    Focus\n}\n"
                                   "pub struct Box<T> { rect: Rect, tag: T, other: rd.Rect }\n"
                                   "pub fun rect() -> Rect { return Rect { radius: 1 } }\n"
                                   "pub fun take() -> [Ev] { return [] }\n"
                                   "pub fun boxed<T>(tag: T) -> Box<T> { return Box { rect: rect(), tag: tag, other: rect() } }\n"
                                   "pub fun send(e: Ev) -> int { return 1 }\n")
        text = ("from .flat import Rect\n"
                "from .lib import rect, take, boxed, send\n"
                "enum Other { Key(int) }\n"
                "enum Third { Key(int) }\n"
                "fun main() {\n"
                "    let r = rect()\n"
                "    //  ^ let r: Rect\n"
                "    print(r.radius)\n"
                "    //      ^ radius: int\n"
                "    let b = boxed(\"x\")\n"
                "    //  ^ let b: Box<str>\n"
                "    let o = b.other.big()\n"
                "    //  ^ let o: bool\n"
                "    let mine = Rect { width: 1 }\n"
                "    print(mine.big())\n"
                "    for e in take() {\n"
                "        match e {\n"
                "            Key(k) => print(k.radius)\n"
                "            Focus => print(send(.Focus))\n"
                "        }\n"
                "    }\n"
                "}\n")
        uri = self.open(text)
        self.assertEqual(self.client.diagnostics(1), {uri: []})
        self.hovers(uri, text)
        lines = text.splitlines()
        for line, what, path, at in ((7, "radius", round_, rng(0, 18, 24)), (11, "other", lib, rng(6, 40, 45)), (11, "big", round_, rng(2, 8, 11)),
                                     (14, "big", self.root + "/flat.my", rng(2, 8, 11)), (17, "Key", lib, rng(3, 4, 7)),
                                     (17, "radius", round_, rng(0, 18, 24)), (18, "Focus", lib, rng(4, 4, 9)), (18, ".Focus", lib, rng(4, 4, 9))):
            with self.subTest(line=line, what=what):
                self.assertEqual(self.defn(uri, line, lines[line].index(what) + what.count(".")), {"uri": _uri(path), "range": at})

    def test_values_typed_by_their_context(self):
        # MYLA-1291: a lambda's parameters by the function type the call
        # expects, the variables of a loop over pairs, an `if`'s and a
        # `match`'s value, a generic call's result by what its lambda gives
        text = ("import std.iter as iter\n"
                "struct Card { size: int, name: str, tags: [str] }\n"
                "struct Pair<A, B> { left: A, right: B }\n"
                "fun with<T, U>(x: T, f: (T) -> U) -> U { return f(x) }\n"
                "fun cards() -> [Card] { return [] }\n"
                "fun main() {\n"
                "    let by_name: [str: [Card]] = [:]\n"
                "    let sizes = cards().filter((c) => c.name != \"\").map((d) => d.size as int64)\n"
                "    //                          ^ c: Card\n"
                "    //                                                   ^ d: Card\n"
                "    //  ^ let sizes: [int64]\n"
                "    let sorted = cards().sorted_by((a, b) => a.size < b.size)\n"
                "    //                                         ^ size: int\n"
                "    for (key, group) in by_name.items() {\n"
                "    //        ^ let group: [Card]\n"
                "        for (i, card) in group.enumerate() {\n"
                "        //      ^ let card: Card\n"
                "            print(card.name)\n"
                "            //         ^ name: str\n"
                "        }\n"
                "    }\n"
                "    for (i, name) in cards().iter() |> iter.map((e) => e.name) |> iter.enumerate() {\n"
                "    //                                           ^ e: Card\n"
                "    //      ^ let name: str\n"
                "        print(name.len() + i)\n"
                "    }\n"
                "    let one = if sizes.len() > 1 { cards()[0] } else { sorted[0] }\n"
                "    //  ^ let one: Card\n"
                "    let found = match cards().find((c) => c.size > 1) {\n"
                "    //  ^ let found: [str]\n"
                "        None => []\n"
                "        Some(c) => {\n"
                "            let tags = c.tags\n"
                "            tags\n"
                "        }\n"
                "    }\n"
                "    let deep = with(one, (o) => {\n"
                "    //  ^ let deep: Pair<str, Card>\n"
                "        if o.size > 1 { return Pair { left: \"\", right: o } }\n"
                "        return Pair { left: o.name, right: o }\n"
                "    })\n"
                "    print(deep.right.name)\n"
                "    //               ^ name: str\n"
                "    let first = Some(one).map((c) => c.tags)\n"
                "    //  ^ let first: Option<[str]>\n"
                "    let total = cards().fold(0i64, (sum, c) => sum + c.size as int64)\n"
                "    //  ^ let total: int64\n"
                "    let names = [for c in cards() { c.name }]\n"
                "    //  ^ let names: [str]\n"
                "    let twice = [1.5, 2.5].map((x) => 2.0f32)\n"
                "    //  ^ let twice: [float32]\n"
                "    print(f\"{found.len()} {first.is_some()} {total} {names.len()} {twice.len()}\")\n"
                "}\n")
        uri = self.open(text)
        self.assertEqual(self.client.diagnostics(1), {uri: []})
        self.hovers(uri, text)

    def test_types_that_grow_and_impls_of_themselves(self):
        # a type's text doubles with each line here, and the impl's `next`
        # asks for its own item: the server says nothing of them and goes on
        # (20 lines: the checker, which runs after the server's own look,
        # doubles its time with each and never ended with 60, MYLA-2630)
        text = ("struct I { n: int }\nimpl<I: Iterator<T>, T> Iterator<T> for I {\n    fun next(var self) -> Option<T> { return None }\n}\n"
                "fun main() {\n    let a0 = (1, 2)\n" + "".join(f"    let a{k + 1} = (a{k}, a{k})\n" for k in range(20))
                + "    let it = I { n: 1 }\n    for x in it { print(x) }\n    let last = a20.0\n    let small = a1.0\n}\n")
        uri = self.open(text)
        lines = text.splitlines()
        self.assertEqual(self.hover(uri, len(lines) - 2, 8), "let small: (int, int)")
        self.assertEqual(self.hover(uri, len(lines) - 3, 8), "let last")

    def test_completion_in_an_attribute(self):
        # MYLA-1296: the names the checker knows, and nothing else
        self.assertIn("#", self.capabilities["completionProvider"]["triggerCharacters"])
        text = "\n#main\nfun start() {\n    print(1)\n}\n"
        uri = self.open(text)
        for typed, expected in (("#", ["allow", "derive", "main", "preview", "test", "track_caller"]),
                                ("#pre", ["allow", "derive", "main", "preview", "test", "track_caller"]),
                                ("#derive(Eq, ", ["Eq", "Hash", "Json", "Ord", "Toml"]),
                                ("#allow(", ["early_defer", "primitive", "reentrancy", "unused_result"])):
            with self.subTest(typed=typed):
                self.change(uri, typed + text)
                self.assertEqual(self.labels(uri, 0, len(typed)), expected)
        items = self.at("textDocument/completion", uri, 0, 1)["items"]
        self.assertIn("#test(args)[expected]", [i["detail"] for i in items if i["label"] == "test"][0])
        # a `#` typed in a comment brings up nothing
        self.change(uri, text + "// #")
        typed = self.at("textDocument/completion", uri, 5, 4, context={"triggerKind": 2, "triggerCharacter": "#"})
        self.assertEqual(typed["items"], [])

    def test_completion_on_a_lambda_s_parameter(self):
        text = ("struct Card { size: int, name: str }\nstruct Other { owner: str }\nfun main() {\n    let cards = [Card { size: 1, name: \"\" }]\n"
                "    print(cards.any((c) => c.size > 1))\n}\n")
        uri = self.open(text)
        self.change(uri, text.replace("c.size > 1", "c."))
        self.assertEqual(self.labels(uri, 4, 29), ["name", "size"])

    def test_a_return_inside_a_lambda_is_the_lambda_s(self):
        # `.Low` in the lambda is a Level's, not the function's Pitch
        text = ("enum Pitch { Low, High }\nenum Level { Low, High }\nfun level(f: (int) -> Level) -> int { return 1 }\n"
                "fun main_pitch() -> Pitch {\n    let n = level((x) => { return .Low })\n    return .Low\n}\n")
        uri = self.open(text)
        self.assertEqual(self.client.diagnostics(1), {uri: []})
        self.assertEqual(self.defn(uri, 4, 36), {"uri": uri, "range": rng(1, 13, 16)})
        self.assertEqual(self.defn(uri, 5, 12), {"uri": uri, "range": rng(0, 13, 16)})

    def test_references_to_a_field_skip_other_types(self):
        uri = self.open(TYPED)
        found = self.at("textDocument/references", uri, 0, 11, context={"includeDeclaration": False})
        spots = sorted((l["range"]["start"]["line"], l["range"]["start"]["character"]) for l in found)
        line6 = TYPED.splitlines()[6]
        self.assertEqual(spots, [(3, 20), (6, line6.index("x:")), (6, line6.index("self.x") + 5), (12, 15)])

    def test_member_completion_by_type(self):
        uri = self.open(TYPED)
        lines = TYPED.splitlines()
        for typed, expected in (("p.", ["norm", "scaled", "x", "y"]), ("q.", ["name", "x"]),
                                ("Color.", ["Green", "Red"]), ("ps[0].", ["norm", "scaled", "x", "y"]),
                                ("p.sc", ["norm", "scaled", "x", "y"])):
            with self.subTest(typed=typed):
                broken = lines[:18] + ["    print(" + typed] + lines[19:]
                self.change(uri, "\n".join(broken) + "\n")
                self.assertEqual(self.labels(uri, 18, len("    print(" + typed)), expected)

    def test_variants_in_a_pattern(self):
        uri = self.open(TYPED)
        typing = TYPED + "fun code(c: Color) -> int {\n    return match c {\n        Color. => 1,\n        _ => 0,\n    }\n}\n"
        self.change(uri, typing)
        self.assertEqual(self.labels(uri, 23, len("        Color.")), ["Green", "Red"])

    def test_completion_offers_the_locals_in_scope(self):
        uri = self.open(TYPED)
        lines = TYPED.splitlines()
        self.change(uri, "\n".join(lines[:18] + ["    "] + lines[18:]) + "\n")
        labels = self.labels(uri, 18, 4)
        for name in ("p", "q", "ps", "make", "P", "let"):
            self.assertIn(name, labels)
        for name in ("c", "k"):                # declared later, or elsewhere
            self.assertNotIn(name, labels)

    def test_fuller_signatures(self):
        uri = self.open(SIGNATURES)
        symbols = {s["name"]: s for s in self.request("textDocument/documentSymbol", uri)}
        self.assertEqual(symbols["first"]["detail"], "pub fun first<T: Eq>(xs: [T]) -> T")
        self.assertEqual(symbols["Box"]["detail"], "pub struct Box<T>")
        impl = [s for s in self.request("textDocument/documentSymbol", uri) if s["kind"] == 5 or s["detail"].startswith("impl")]
        self.assertEqual([s["detail"] for s in impl if s["detail"].startswith("impl")], ["impl<T> Show for Box<T>"])
        self.assertEqual(impl[-1]["children"][0]["detail"], "fun show(self) -> str")
        self.assertEqual(self.hover(uri, 0, 8), "pub fun first<T: Eq>(xs: [T]) -> T")
        self.assertEqual(self.hover(uri, 3, 11), "pub struct Box<T>")

    def test_a_parameter_s_default_is_in_its_signature(self):
        # MYLA-1090: as the source writes it, on one line
        text = ("const TWO: int = 2\n"
                "pub fun area(n: int, k: int = TWO, sep: str = \", )\", up: bool = 1 < 2) -> int {\n    return n * k\n}\n"
                "struct P { x: int }\nimpl P {\n    fun at(\n        self,\n        by: (int, int) = (1, 2),   // where, = here\n"
                "        url: str = \"a//b\",\n    ) -> P {\n        return self\n    }\n}\n"
                "fun main() {\n    print(area(1))\n    let p = P { x: 1 }.at()\n    print(p.x)\n}\n")
        uri = self.open(text)
        self.assertEqual(self.client.diagnostics(1), {uri: []})
        area = "pub fun area(n: int, k: int = TWO, sep: str = \", )\", up: bool = 1 < 2) -> int"
        self.assertEqual(self.hover(uri, 1, 9), area)
        self.assertEqual(self.hover(uri, 15, 11), area)
        self.assertEqual(self.hover(uri, 6, 9), 'fun at(self, by: (int, int) = (1, 2), url: str = "a//b") -> P')
        self.assertEqual(self.hover(uri, 16, 8), "let p: P")
        help = self.at("textDocument/signatureHelp", uri, 15, 15)
        self.assertEqual([p["label"] for p in help["signatures"][0]["parameters"]],
                         ["n: int", "k: int = TWO", "sep: str = \", )\"", "up: bool = 1 < 2"])

    def test_literals_and_index_results_are_typed(self):
        # MYLA-710's follow-up (the review of 2026-11-17): a float literal's
        # type, and the result of a type's `Index` impl, were unknown, so
        # `let m = (2.5).floor()` and `let h = g[0]` had no type, nor `.floor`
        # its hover
        text = ("struct Grid { cells: [int], w: int }\n\n"
                "impl Index<int, int> for Grid {\n    fun index(self, at: int) -> int { return self.cells[at] }\n}\n\n"
                "fun main() {\n    let m = (2.5).floor()\n    let k = 2.5.floor()\n    let s = 2.0f32\n    let t = 7u8\n"
                "    let g = Grid { cells: [1], w: 1 }\n    let h = g[0]\n    let b = \"ab\"[0]\n    print(h)\n}\n")
        uri = self.open(text)
        lines = text.splitlines()
        for line, want in ((7, "let m: float64"), (8, "let k: float64"), (9, "let s: float32"), (10, "let t: uint8"),
                           (12, "let h: int"), (13, "let b: uint8")):
            with self.subTest(line=line):
                self.assertEqual(self.hover(uri, line, 8), want)
        self.assertEqual(self.hover(uri, 7, lines[7].index("floor")), "fun floor(self) -> float64")
        self.assertEqual(self.hover(uri, 8, lines[8].index("floor")), "fun floor(self) -> float64")


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestMylaLspABrokenLibraryBody(LspRequestHelpers, unittest.TestCase):
    """MYLA-710's follow-up (the review of 2026-11-17): a library module with
    one body that doesn't parse, which no program calls (D179), keeps its
    other members' hover, definition and completion; they were all gone, in a
    document that checks clean."""

    @classmethod
    def setUpClass(cls) -> None:
        import shutil
        cls.binary = myla_tool("tools/lsp/main.my", "lsp")
        cls._lib = tempfile.TemporaryDirectory(prefix="myla_lsp_lib_")
        cls.lib = os.path.join(cls._lib.name, "lib")
        shutil.copytree(STDLIB_ROOT, cls.lib)
        for name, head in (("str", "    fun split(self, sep: str) -> [str] {"), ("text", "pub fun fill(")):
            path = os.path.join(cls.lib, "std", name + ".my")
            with open(path, encoding="utf-8") as fh:
                src = fh.read()
            at = src.index("{", src.index(head)) + 1
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(src[:at] + "\n    let = 1\n" + src[at:])

    @classmethod
    def tearDownClass(cls) -> None:
        cls._lib.cleanup()

    def server_command(self) -> list[str]:
        return [self.binary, "--stdlib", self.lib]

    def hover(self, uri, line, character):
        h = self.at("textDocument/hover", uri, line, character)
        return h and h["contents"]["value"].removeprefix("```myla\n").split("\n```")[0]    # (its comment: TestMylaLspDocs)

    def labels(self, uri, line, character):
        return sorted(i["label"] for i in self.at("textDocument/completion", uri, line, character)["items"])

    def test_the_other_members_stay(self):
        uri = self.open("import std.text as text\n\nfun main() {\n    print(text.dedent(\"  x\"))\n    print(\"x\".trim())\n}\n")
        self.assertEqual(self.hover(uri, 3, 16), "pub fun dedent(text: str) -> str")
        self.assertEqual(self.hover(uri, 4, 14), "fun trim(self) -> str")
        found = self.at("textDocument/definition", uri, 4, 14)
        found = found[0] if isinstance(found, list) else found
        self.assertTrue(found["uri"].endswith("/std/str.my"), found)
        self.assertIn("trim", self.labels(uri, 4, len("    print(\"x\".")))
        self.assertIn("dedent", self.labels(uri, 3, len("    print(text.")))


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestMylaLspTypes(TypeScenarios, unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.binary = myla_tool("tools/lsp/main.my", "lsp")

    def server_command(self) -> list[str]:
        return [self.binary, "--stdlib", STDLIB_ROOT]


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestMylaLspIndex(IndexScenarios, unittest.TestCase):
    """References by declaration across files (MYLA-1260)."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.binary = myla_tool("tools/lsp/main.my", "lsp")

    def server_command(self) -> list[str]:
        return [self.binary, "--stdlib", STDLIB_ROOT]

    def stdlib(self) -> str:
        return STDLIB_ROOT


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestMylaLspRename(RenameScenarios, unittest.TestCase):
    """Rename (MYLA-1261)."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.binary = myla_tool("tools/lsp/main.my", "lsp")

    def server_command(self) -> list[str]:
        return [self.binary, "--stdlib", STDLIB_ROOT]

    def stdlib(self) -> str:
        return STDLIB_ROOT


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestMylaLspWorkspaceSymbols(WorkspaceSymbolScenarios, unittest.TestCase):
    """workspace/symbol (MYLA-1262)."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.binary = myla_tool("tools/lsp/main.my", "lsp")

    def server_command(self) -> list[str]:
        return [self.binary, "--stdlib", STDLIB_ROOT]

    def stdlib(self) -> str:
        return STDLIB_ROOT


def _corpus() -> list[str]:
    import glob
    return sorted(glob.glob(os.path.join(_REPO, "examples", "*.my")) + glob.glob(os.path.join(_REPO, "selfhost", "*.my"))
                  + glob.glob(os.path.join(_REPO, "tools", "*", "*.my"))
                  + glob.glob(os.path.join(_REPO, "lib", "std", "**", "*.my"), recursive=True))


def _soft_keyword_at(line: str, column: int, lexeme: str) -> bool:
    """Whether `lexeme` at the 1-based `column` of `line` is a soft keyword
    where it stands as one: a `view`'s (D419, D421, D422), `view name(`, a
    member's `state name =`, `body {`, `key …`, and `action {`; or a trait
    object's, `any Name` (D898)."""
    import re
    if lexeme == "any":
        return re.match(r"[ \t]+[^\W\d]", line[column - 1 + len(lexeme):]) is not None
    if lexeme not in ("view", "state", "body", "key", "action"):
        return False
    before, after = line[:column - 1], line[column - 1 + len(lexeme):]
    first = before.strip() in ("", "pub")
    if lexeme == "view":
        return re.match(r"\s+\w+\s*\(", after) is not None
    if lexeme == "state":
        return first and re.match(r"\s+\w+\s*[:=]", after) is not None
    if lexeme == "body":
        return first and after.lstrip().startswith("{")
    if lexeme == "key":
        return first and re.match(r"\s+[\w(\"]", after) is not None
    return after.lstrip().startswith("{")


def _named_argument_at(source_lines: list[str], pos: tuple[int, int]) -> bool:
    """Whether the identifier at `pos` (0-based line, UTF-16 column) is a
    named argument's name: after a `(` or `,`, before a `:` (D317)."""
    line = source_lines[pos[0]]
    units = 0
    for col, ch in enumerate(line):
        if units >= pos[1]:
            break
        units += len(ch.encode("utf-16-le")) // 2
    else:
        return False
    m = re.match(r"\w+", line[col:])
    if not m:
        return False
    after = line[col + m.end():].lstrip()
    return after.startswith(":") and not after.startswith("::") and line[:col].rstrip()[-1:] in ("(", ",")


def _identifiers(path: str) -> list[tuple[str, int, int, bool]]:
    """Each identifier token of the file `path` by the self-hosted lexer
    (`lex_main`'s canonical dump, which matched the Python lexer's byte for
    byte): (lexeme, 1-based line and column, whether it follows `.` or `#`,
    i.e. is a member, an attribute's name or a part of an import's path, which
    `..` may start: `import ..num as num`). (The Python lexer's answers were
    recorded, which left out every file changed since, MYLA-219.)"""
    out = subprocess.run([selfhost_tool("lex_main"), path], capture_output=True, text=True,
                         check=True).stdout
    toks = []
    for line in out.splitlines():
        m = re.match(r'(\w+) (\d+) (\d+) "(.*)" end=', line)
        if m:
            toks.append((m.group(1), m.group(4), int(m.group(2)), int(m.group(3))))
    def follows(k: int) -> bool:
        if k > 1 and toks[k - 1][1] == ".." and toks[k - 2][1] in ("import", "from"):
            return True
        return k > 0 and toks[k - 1][0] in ("DOT", "HASH")
    return [(lexeme, ln, col, follows(k))
            for k, (kind, lexeme, ln, col) in enumerate(toks) if kind == "IDENT"]


def _repo_path(path: str) -> str:
    """A path as `lsp --resolve` prints it, below the repository, with `/`."""
    return path[len(shown(_REPO)) + 1:]


def _after_a_dot(line: str, column: int) -> bool:
    """Whether the UTF-16 column `column` of `line` follows a `.`."""
    return column > 0 and line.encode("utf-16-le")[2 * column - 2:2 * column] == b".\0"


def _owner_and_line(path: str, line: int) -> str:
    """What stands at `line` (0-based) of the source `path`, after the
    declaration it is in: `impl Vec2: fun norm(self) -> int`. Not the
    line's number, which any edit above it moves."""
    with open(path, encoding="utf-8") as fh:
        source = fh.read().splitlines()
    text = source[line].strip()
    for k in range(line, -1, -1):
        if re.match(r"(pub )?(impl|struct|enum|trait|actor|view)\b", source[k]):
            return text if k == line else f"{source[k].rstrip(' {')}: {text}"
    return text


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestResolutionCorpus(unittest.TestCase):
    """`lsp --resolve` over every source in the repository: each name used
    outside a member access that the file declares (as a global, local,
    parameter or type parameter) resolves, a local only after its
    declaration, and no position twice."""

    def test_a_compound_assignment_is_one_use(self) -> None:
        # `n += 2` is parsed as `n = n + 2`, one `n` walked as the place and as
        # the value: one use, not two (MYLA-223; std.math's `n -= 1023` found it)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "compound.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("fun main() {\n    var n = 1\n    n += 2\n    print(n)\n}\n")
            out = subprocess.run([myla_tool("tools/lsp/main.my", "lsp"), "--stdlib", STDLIB_ROOT, "--resolve", path],
                                 capture_output=True, text=True, check=True).stdout
        uses = [line.split()[1] for line in out.splitlines() if line.startswith("use ")]
        self.assertEqual(uses, ["2:4-5", "3:10-11"])

    def _resolve(self, *files: str) -> dict[str, list[str]]:
        """`lsp --resolve`'s lines for each of `files`, by the path as it
        prints it (`shown`: with `/` on Windows, MYLA-926)."""
        out = subprocess.run([myla_tool("tools/lsp/main.my", "lsp"), "--stdlib", STDLIB_ROOT, "--resolve",
                              *files], capture_output=True, text=True, check=True).stdout
        sections = {}
        for line in out.splitlines():
            if line.startswith("file "):
                current = sections.setdefault(line[5:], [])
            else:
                current.append(line)
        return sections

    def _resolves(self, path: str, lines: list[str]) -> int:
        """Checks `lsp --resolve`'s `lines` for `path`: each name the file
        declares resolves where it is used bare, a local only after its
        declaration, no position twice. A member (a field, a method) is used
        bare only where it is one, never in a call: a field in a struct's
        literal or pattern, a method nowhere (there is no implicit `self`),
        so `format(…)` beside a field or method `format` is the builtin
        (MYLA-710). How many uses it checked."""
        self.assertNotIn("unparsed", lines)
        declared, members, defs, uses = set(), set(), set(), set()
        with open(path, encoding="utf-8") as fh:
            source_lines = fh.read().splitlines()
        for line in lines:
            parts = line.split()
            l, rest = parts[1].split(":")
            pos = (int(l), int(rest.split("-")[0]))
            if parts[0] == "unresolved":
                continue
            if parts[0] == "def":
                (members if parts[2] in ("field", "method") else declared).add(parts[3])
                defs.add(pos)
            else:
                self.assertNotIn(pos, uses, line)
                uses.add(pos)
                # a named argument's name is the callee's parameter, which a
                # field's name is not, declared anywhere (D317, MYLA-1002)
                named = parts[-1] == "param" and _named_argument_at(source_lines, pos)
                if parts[-1] not in ("global", "module", "field", "method", "variant") and not named:
                    self.assertEqual(parts[4], shown(path), line)
                    dl, dc = parts[5].split(":")
                    # a bound may name a type parameter declared after
                    # it in the same list, `<I: Iterator<T>, T>` (D171)
                    if not (parts[-1] == "typeparam" and int(dl) == pos[0]):
                        self.assertLess((int(dl), int(dc)), pos, line)
        known = defs | uses
        resolved = 0
        for lexeme, line, column, member in _identifiers(path):
            if lexeme not in declared and lexeme not in members:
                continue
            if lexeme in ("int", "float"):
                continue    # the type names that are identifiers, never resolved, also a method's name (`r.float()`, `sc.int()`)
            if _soft_keyword_at(source_lines[line - 1], column, lexeme):
                continue    # a soft keyword where it stands as one (D419, D421, D422, D898)
            if member:
                continue    # a member, or an attribute's name
            if not source_lines[line - 1][column - 1:].startswith(lexeme):
                continue    # the lexer's own, as the `format` an f-string expands to (MYLA-299)
            after = source_lines[line - 1][column - 1 + len(lexeme):].lstrip()
            if lexeme not in declared and after.startswith("("):
                continue    # a call, which no member is: a builtin's, as `format(…)` (MYLA-710)
            prefix = source_lines[line - 1][:column - 1]
            pos = (line - 1, len(prefix.encode("utf-16-le")) // 2)
            self.assertIn(pos, known, f"{lexeme} at {line}:{column} is not resolved")
            resolved += 1
        return resolved

    def test_the_corpus_resolves(self) -> None:
        files = _corpus()
        self.assertGreater(len(files), 50)
        sections = self._resolve(*files)
        self.assertEqual(sorted(sections), sorted(shown(f) for f in files))
        resolved_total = 0
        for path in files:
            with self.subTest(file=os.path.relpath(path, _REPO)):
                resolved_total += self._resolves(path, sections[shown(path)])
        self.assertGreater(resolved_total, 30000)

    def test_a_member_is_no_global(self) -> None:
        # a field and a method are their type's, not the file's: a call of
        # the builtin `format` beside them is no use of either (MYLA-710:
        # `--resolve` listed them as globals, and std files and
        # selfhost/target.my wrote f-strings instead)
        source = ("struct T { format: int }\n\nstruct U { n: int }\n\nimpl U {\n"
                  "    fun format(self, spec: str) -> str { return format(\"{}\", self.n) }\n}\n\n"
                  "enum E {\n    A(int)\n}\n\n"
                  "fun f(n: int) -> str {\n    let t = T { format: n }\n    let e = E.A(n)\n"
                  "    let k = match e { A(v) => v }\n    return format(\"{} {}\", t.format, k)\n}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "members.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            lines = self._resolve(path)[shown(path)]
            defs = sorted(line for line in lines if line.startswith("def ") and line.split()[2] not in ("param", "local"))
            self.assertEqual(defs, ["def 0:11-17 field format", "def 0:7-8 global T", "def 12:4-5 global f",
                                    "def 2:11-12 field n", "def 2:7-8 global U", "def 5:8-14 method format",
                                    "def 8:5-6 global E", "def 9:4-5 variant A"])
            self.assertIn("use 13:16-22 format -> " + shown(path) + " 0:11 field", lines)    # the literal's field
            self.assertIn("use 15:22-23 A -> " + shown(path) + " 9:4 variant", lines)        # the pattern's variant
            self.assertEqual(self._resolves(path, lines), 24)

    def test_aliases_defaults_and_wildcards(self) -> None:
        # MYLA-955 (found by D313's image modules): an import's alias is a use
        # of its module, a parameter's default is resolved (as the caller's
        # expression), and `_` binds nothing, so a `_` pattern needn't resolve
        source = ("import std.option as option\n\nenum Mode {\n    Fast\n    Slow\n}\n\n"
                  "struct S { option: int }\n\n"
                  "fun f(n: int, m: Mode = Mode.Fast) -> int {\n    var c = 0\n"
                  "    for _ in 0..n {\n        c += 1\n    }\n"
                  "    return match m {\n        Fast => c\n        _ => 0\n    }\n}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "aliases.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            lines = self._resolve(path)[shown(path)]
            self.assertTrue(any(line.startswith("use 0:21-27 option -> ") and line.endswith(" module") for line in lines), lines)
            self.assertIn("use 9:24-28 Mode -> " + shown(path) + " 2:5 global", lines)    # the default's type name
            self.assertFalse([line for line in lines if line.split()[-1] == "_"], lines)
            self._resolves(path, lines)

    def test_the_examples_members(self) -> None:
        """What each `x.f` and `x.m(…)` of an example resolves to, by its
        pinned file (`expected/members/`, MYLA-1111): the declaration, its
        type and its file; `?` where the server can't tell (the compiler's own
        methods, as `xs.len()`, are declared nowhere and left out). A gain or a loss
        of the resolver is a line of that file's diff."""
        files = sorted(glob.glob(os.path.join(_REPO, "examples", "*.my")))
        sections = self._resolve(*files)
        for path in files:
            with self.subTest(file=os.path.basename(path)):
                self.assertNotIn("unparsed", sections[shown(path)])
                got = self._members(path, sections[shown(path)])
                want = expected("members", path, got)
                self.assertIsNotNone(want, missing_message("members", path))
                self.assertEqual(got.splitlines(), want.splitlines())
        self.assertEqual(stray("members"), [])

    def _members(self, path: str, lines: list[str]) -> str:
        """The pin of `path`'s members, from `lsp --resolve`'s `lines` for
        it: each line of the source that has some, and below it each one's
        name and declaration. No line numbers, so that an edit of the example
        changes only what it touches."""
        with open(path, encoding="utf-8") as fh:
            source = fh.read().splitlines()
        found = {}
        for line in lines:
            parts = line.split()
            if parts[0] == "def":
                continue
            at, start = (int(n) for n in parts[1].split("-")[0].split(":"))
            if parts[0] == "unresolved":
                found[(at, start)] = (parts[2], "?")
            elif _after_a_dot(source[at], start) and not re.match(r"(pub )?(from|import) ", source[at]):
                where, line_there = _repo_path(parts[4]), int(parts[5].split(":")[0])
                target = f"module {where}" if parts[-1] == "module" else f"{_owner_and_line(os.path.join(_REPO, where), line_there)}  ({where})"
                found[(at, start)] = (parts[2], target)
        out = []
        for at in sorted({at for at, _ in found}):
            out.append(source[at].strip())
            out.extend(f"    {name}  {target}" for (line, _), (name, target) in sorted(found.items()) if line == at)
        return "\n".join(out)


LEGEND_TYPES = ["namespace", "type", "enum", "interface", "struct", "typeParameter", "parameter", "variable",
                "property", "enumMember", "function", "method", "keyword", "comment", "string", "number",
                "operator", "decorator"]

LEGEND_MODIFIERS = ["declaration", "readonly", "defaultLibrary"]

SEMANTIC_SOURCE = (
    "from std.io import println   // a comment\n"
    "/* a block\n"
    "   comment */\n"
    "struct Point { x: int, y: int }\n"
    "enum Shape { Dot, Box(int) }\n"
    "const MAX: int = 255u8 as int\n"
    "#test(1)[2]\n"
    "fun twice(n: int) -> int {\n"
    "    let p = Point { x: n, y: 2 }\n"
    "    let s = Shape.Box(p.x)\n"
    "    println(f\"😀 {p.y} of {MAX}\")\n"
    "    return p.len() + 'a' as int\n"
    "}\n"
)


def decode_tokens(data: list, lines: list) -> list:
    """(line, start, length, type, modifiers, text) for LSP semantic tokens
    (UTF-16 offsets; `text` sliced from the line by code points, the lines
    here being in the BMP except where a test says otherwise)."""
    out = []
    line = start = 0
    for i in range(0, len(data), 5):
        dl, ds, length, typ, mods = data[i:i + 5]
        line += dl
        start = start + ds if dl == 0 else ds
        units = lines[line].encode("utf-16-le")
        text = units[2 * start:2 * (start + length)].decode("utf-16-le")
        mod_names = [m for b, m in enumerate(LEGEND_MODIFIERS) if mods & (1 << b)]
        out.append((line, start, length, LEGEND_TYPES[typ], mod_names, text))
    return out


class SemanticTokenScenarios:
    """Semantic tokens (step 3): a subclass names the server binary."""

    def semantic(self, text: str, name: str = "sem.my") -> list:
        root = tempfile.mkdtemp(prefix="myla_sem_")
        self.addCleanup(__import__("shutil").rmtree, root, True)
        path = os.path.join(root, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        c = _Client([self.binary, "--stdlib", STDLIB_ROOT])
        self.addCleanup(c.close)
        # a second more per 100 KB: selfhost/embedded_std.my, 5 MB with the
        # image modules, took over 10 s on aarch64 beside the other suites
        # (1.3 s on x86-64, MYLA-929; MYLA-956)
        c.TIMEOUT = _Client.TIMEOUT + len(text) // 100_000
        rid = c.send("initialize", {"processId": None, "rootUri": _uri(root), "capabilities": {}}, request=True)
        caps = c.response(rid)["result"]["capabilities"]
        self.assertEqual(caps["semanticTokensProvider"]["legend"]["tokenTypes"], LEGEND_TYPES)
        self.assertEqual(caps["semanticTokensProvider"]["legend"]["tokenModifiers"], LEGEND_MODIFIERS)
        c.send("textDocument/didOpen", {"textDocument": {"uri": _uri(path), "languageId": "myla", "version": 1,
                                                          "text": text}})
        rid = c.send("textDocument/semanticTokens/full", {"textDocument": {"uri": _uri(path)}}, request=True)
        return decode_tokens(c.response(rid)["result"]["data"], text.splitlines())

    def kinds(self, tokens: list) -> list:
        return [(t[5], t[3], t[4]) for t in tokens]

    def test_classification(self) -> None:
        got = self.kinds(self.semantic(SEMANTIC_SOURCE))
        # identifiers by what they resolve to (MYLA-1262): a parameter, a
        # `let` (readonly), the library's function (defaultLibrary); what
        # resolves to nothing (`len`, a builtin) by its neighbours
        expect = [
            ("from", "keyword", []), ("std", "namespace", []), ("io", "namespace", []),
            ("import", "keyword", []), ("println", "function", ["defaultLibrary"]), ("// a comment", "comment", []),
            ("/* a block", "comment", []), ("   comment */", "comment", []),
            ("struct", "keyword", []), ("Point", "struct", ["declaration"]), ("x", "property", ["declaration"]),
            ("int", "type", []), ("y", "property", ["declaration"]), ("int", "type", []),
            ("enum", "keyword", []), ("Shape", "enum", ["declaration"]), ("Dot", "enumMember", ["declaration"]),
            ("Box", "enumMember", ["declaration"]), ("int", "type", []),
            ("const", "keyword", []), ("MAX", "variable", ["declaration", "readonly"]), ("int", "type", []),
            ("=", "operator", []), ("255u8", "number", []), ("as", "keyword", []), ("int", "type", []),
            ("test", "decorator", []), ("1", "number", []), ("2", "number", []),
            ("fun", "keyword", []), ("twice", "function", ["declaration"]), ("n", "parameter", ["declaration"]),
            ("int", "type", []), ("->", "operator", []), ("int", "type", []),
            ("let", "keyword", []), ("p", "variable", ["declaration", "readonly"]), ("=", "operator", []),
            ("Point", "struct", []), ("x", "property", []), ("n", "parameter", []), ("y", "property", []),
            ("2", "number", []),
            ("let", "keyword", []), ("s", "variable", ["declaration", "readonly"]), ("=", "operator", []),
            ("Shape", "enum", []), ("Box", "enumMember", []), ("p", "variable", ["readonly"]), ("x", "property", []),
            ("println", "function", ["defaultLibrary"]), ('f"😀 ', "string", []), ("p", "variable", ["readonly"]),
            ("y", "property", []), (" of ", "string", []), ("MAX", "variable", ["readonly"]), ('"', "string", []),
            ("return", "keyword", []), ("p", "variable", ["readonly"]), ("len", "method", []), ("+", "operator", []),
            ("'a'", "string", []), ("as", "keyword", []), ("int", "type", []),
        ]
        self.assertEqual(got, expect)

    def test_a_view_s_soft_keywords(self) -> None:
        # D419, D421, D422: keywords where they stand as such, names elsewhere
        from ._lsp_scenarios import VIEW_SOURCE
        got = self.kinds(self.semantic(VIEW_SOURCE))
        words = [(t, k) for (t, k, m) in got if t in ("view", "state", "body", "action", "$")]
        self.assertEqual(words, [("view", "keyword"), ("state", "keyword"), ("state", "keyword"),
                                 ("action", "keyword"), ("body", "keyword"), ("$", "operator")])
        names = self.kinds(self.semantic("fun f(state: int, view: int) -> int {\n    let body = state + view\n    return body\n}\n"))
        self.assertNotIn("keyword", [k for (t, k, m) in names if t in ("state", "view", "body")])

    def test_any_is_a_keyword_before_a_trait(self) -> None:
        # D898: the soft keyword of a trait object's type, a name elsewhere
        text = ("trait Shape {\n    fun area(self) -> int\n}\n"
                "fun total(xs: [any Shape], any: bool) -> int {\n    let n = xs.any((x) => x.area() > 1)\n"
                "    return if any && n { 1 } else { 0 }\n}\n")
        got = self.kinds(self.semantic(text))
        self.assertEqual([k for (t, k, m) in got if t == "any"], ["keyword", "parameter", "method", "parameter"])
        self.assertIn(("Shape", "interface", []), got)
        # and in a document that doesn't parse
        got = self.kinds(self.semantic(text + "fun broken( {\n", "broken.my"))
        self.assertEqual([k for (t, k, m) in got if t == "any"][0], "keyword")

    def test_async_words(self) -> None:
        # MYLA-2499: `async` in a trait and an impl, `become await`, also in a
        # document that doesn't parse
        text = ("trait Clock {\n    async fun now(self) -> int\n}\n"
                "struct Fake {}\nimpl Clock for Fake {\n    async fun now(self) -> int { return 1 }\n}\n"
                "async fun run<C: Clock>(c: C, o: any Clock) -> int {\n    let n = await c.now() + await o.now()\n"
                "    become await run(c, o)\n}\n")
        for name, src in (("good.my", text), ("broken.my", text + "fun broken( {\n")):
            with self.subTest(file=name):
                got = self.kinds(self.semantic(src, name))
                self.assertEqual({k for (t, k, m) in got if t in ("async", "await", "become", "any", "trait")}, {"keyword"})
                self.assertEqual([t for (t, k, m) in got].count("async"), 3)

    def test_classification_by_resolution(self) -> None:
        # MYLA-1262: what the neighbour rules got wrong: a function value, a
        # constant named like a type, a `var`, a type parameter, a module
        text = ("import std.text as tx\n"
                "const Limit: int = 3\n"
                "fun inc(n: int) -> int {\n    return n + 1\n}\n"
                "fun first<T>(xs: [T]) -> T {\n    return xs[0]\n}\n"
                "fun main() {\n    var f = inc\n    f = inc\n    print(f(Limit) + first([1]))\n"
                "    print(tx.wrap(\"a\", 1).len())\n}\n")
        got = [(t[5], t[3], t[4]) for t in self.semantic(text) if t[3] not in ("keyword", "operator", "number", "string")]
        self.assertIn(("tx", "namespace", ["defaultLibrary"]), got)          # a module of the library
        self.assertIn(("Limit", "variable", ["declaration", "readonly"]), got)
        self.assertIn(("Limit", "variable", ["readonly"]), got)
        self.assertIn(("T", "typeParameter", ["declaration"]), got)
        self.assertIn(("T", "typeParameter", []), got)
        self.assertEqual([k for k in got if k[0] == "inc"], [("inc", "function", ["declaration"]),
                                                             ("inc", "function", []), ("inc", "function", [])])
        self.assertEqual([k for k in got if k[0] == "f"], [("f", "variable", ["declaration"]), ("f", "variable", []),
                                                         ("f", "variable", [])])
        self.assertIn(("wrap", "function", ["defaultLibrary"]), got)
        # a document that doesn't parse: the neighbour rules
        broken = [(t[5], t[3]) for t in self.semantic(text.replace("fun main() {", "fun main( {"), "broken.my")]
        self.assertIn(("Limit", "type"), broken)

    def test_utf16_offsets(self) -> None:
        tokens = self.semantic('fun f() {\n    let s = "😀😀"; let t = s\n}\n')
        t = [x for x in tokens if x[5] == "t"][0]
        self.assertEqual((t[0], t[1], t[2]), (1, 24, 1))   # code point 22, after two astral characters: +2

    def test_a_lex_error_gives_no_tokens(self) -> None:
        self.assertEqual(self.semantic('fun f() {\n    let s = "open\n}\n'), [])

    def test_the_corpus_is_covered(self) -> None:
        import glob, re
        with open(os.path.join(_REPO, "selfhost", "tokens.my"), encoding="utf-8") as fh:
            tokens_src = fh.read()   # closed, not left to the collector (MYLA-192)
        keywords = set(tokens_src.split("keywords() -> [str] {")[1]
                       .split("]")[0].replace('"', "").replace("return [", "").replace(",", " ").split())
        files = sorted(glob.glob(os.path.join(_REPO, "examples", "*.my")) + glob.glob(os.path.join(_REPO, "selfhost", "*.my")))
        for path in files:
            with self.subTest(file=os.path.relpath(path, _REPO)):
                with open(path, encoding="utf-8") as fh:
                    text = fh.read()
                lines = text.splitlines()
                tokens = self.semantic(text, os.path.basename(path))
                self.assertTrue(tokens)
                covered = [bytearray(len(l.encode("utf-16-le")) // 2) for l in lines]
                last = (-1, -1)
                for line, start, length, typ, mods, tok in tokens:
                    self.assertGreater((line, start), last, "tokens out of order")
                    self.assertGreater(length, 0)
                    self.assertLessEqual(start + length, len(covered[line]), "past the end of the line")
                    self.assertFalse(any(covered[line][start:start + length]), f"overlap at {line}:{start}")
                    covered[line][start:start + length] = b"\x01" * length
                    last = (line, start + length - 1)
                    if typ == "keyword" and not _soft_keyword_at(lines[line], start + 1, tok):
                        self.assertIn(tok, keywords | {"_"})
                    elif typ == "number":
                        self.assertRegex(tok, r"^[0-9]")
                    elif typ == "comment":
                        self.assertNotEqual(tok.strip(), "")
                    elif typ in ("variable", "function", "method", "property", "type", "struct", "enum",
                                 "enumMember", "interface", "namespace", "decorator"):
                        self.assertTrue(tok.isidentifier(), tok)       # Unicode identifiers (MYLA-84)
                # every character that isn't white space or punctuation has a token
                for n, line in enumerate(lines):
                    units = line.encode("utf-16-le")
                    for k in range(len(covered[n])):
                        ch = units[2 * k:2 * k + 2].decode("utf-16-le", "replace")
                        if not covered[n][k] and not ch.isspace() and ch not in "()[]{},.:;#\ufffd":
                            self.fail(f"line {n + 1} column {k + 1}: {ch!r} has no token: {line!r}")


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestSemanticTokens(SemanticTokenScenarios, unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.binary = myla_tool("tools/lsp/main.my", "lsp")


def _node_strips_types() -> bool:
    import shutil
    if shutil.which("node") is None:
        return False
    return subprocess.run(["node", "--experimental-strip-types", "-e", "0"], capture_output=True).returncode == 0


_EXTENSION = os.path.join(_REPO, "vscode-extension", "myla")


@linux_only("the extension's choice is checked with POSIX paths (`/r/build/myla-lsp`) and links")
@unittest.skipUnless(CAN_BUILD_NATIVE and _node_strips_types(), "needs a native toolchain and node 22.6+")
class TestExtensionStartsTheServer(unittest.TestCase):
    """The VS Code extension's server command (`vscode-extension/myla/src/
    server.ts`, run by node with its types stripped): the Myla server, from
    `myla.serverPath` or the repository's build/, or why there is none; and the
    command it picks serves (MYLA-80 step 7, MYLA-83)."""

    def choose(self, settings: dict, existing: list) -> dict | None:
        script = ("import { chooseServer } from " + json.dumps(os.path.join(_EXTENSION, "src", "server.ts")) + ";\n"
                  "const [settings, existing] = JSON.parse(process.argv[1]);\n"
                  "console.log(JSON.stringify(chooseServer(settings, (p) => existing.includes(p)) ?? null));\n")
        out = subprocess.run(["node", "--experimental-strip-types", "--no-warnings", "--input-type=module", "-e", script,
                              json.dumps([settings, existing])], capture_output=True, text=True, check=True).stdout
        return json.loads(out)

    def settings(self, **over) -> dict:
        s = {"serverPath": "", "compilerEntry": "/r/selfhost/main.my", "searchPath": []}
        s.update(over)
        return s

    def test_the_built_server(self):
        c = self.choose(self.settings(), ["/r/build/myla-lsp", "/r/lib/std"])
        self.assertEqual((c["command"], c["args"]), ("/r/build/myla-lsp", ["--stdlib", "/r/lib"]))

    def test_a_configured_binary(self):
        c = self.choose(self.settings(serverPath="/opt/myla-lsp", compilerEntry=None), ["/opt/myla-lsp"])
        self.assertEqual((c["command"], c["args"]), ("/opt/myla-lsp", []))

    def test_the_server_on_the_path(self):
        # an installed myla-lsp carries its standard library (MYLA-243)
        c = self.choose(self.settings(compilerEntry=None, searchPath=["/nope", "/usr/local/bin"]),
                        ["/usr/local/bin/myla-lsp"])
        self.assertEqual((c["command"], c["args"]), ("/usr/local/bin/myla-lsp", []))

    def test_no_server_says_what_to_do(self):
        # the Python server it fell back to is gone (MYLA-83)
        self.assertIn("scripts/bootstrap.sh", self.choose(self.settings(), [])["missing"])
        self.assertIn("myla.serverPath", self.choose(self.settings(compilerEntry=None), [])["missing"])

    def test_the_chosen_command_serves(self):
        binary = myla_tool("tools/lsp/main.my", "lsp")
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "build"))
            os.symlink(binary, os.path.join(tmp, "build", "myla-lsp"))
            os.symlink(os.path.join(_REPO, "lib"), os.path.join(tmp, "lib"))
            entry = os.path.join(tmp, "selfhost", "main.my")
            c = self.choose(self.settings(compilerEntry=entry),
                            [os.path.join(tmp, "build", "myla-lsp"), os.path.join(tmp, "lib", "std")])
            client = _Client([c["command"], *c["args"]])
            self.addCleanup(client.close)
            rid = client.send("initialize", {"processId": None, "rootUri": _uri(tmp), "capabilities": {}}, request=True)
            self.assertIn("completionProvider", client.response(rid)["result"]["capabilities"])


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestMylaLspCalls(LspRequestHelpers, unittest.TestCase):
    """Named arguments (D317, MYLA-987): signature help names the parameter
    an argument is for, and a call's argument list completes the names of
    the parameters not given yet."""

    TEXT = ("fun slider(value: float, lo: float = 0.0, to: float = 1.0, step: float = 0.0) -> float {\n"
            "    return value\n}\n\nfun main() {\n    let v = slider(0.5, step: 1.0, )\n}\n")

    @classmethod
    def setUpClass(cls) -> None:
        cls.binary = myla_tool("tools/lsp/main.my", "lsp")

    def server_command(self) -> list[str]:
        return [self.binary, "--stdlib", STDLIB_ROOT]

    def test_signature_help(self):
        self.assertEqual(self.capabilities["signatureHelpProvider"]["triggerCharacters"], ["(", ","])
        uri = self.open(self.TEXT)
        line = self.TEXT.splitlines()[5]
        help = self.at("textDocument/signatureHelp", uri, 5, len(line) - 1)
        self.assertEqual(help["signatures"][0]["label"],
                         "fun slider(value: float, lo: float = 0.0, to: float = 1.0, step: float = 0.0) -> float")
        self.assertEqual([p["label"] for p in help["signatures"][0]["parameters"]],
                         ["value: float", "lo: float = 0.0", "to: float = 1.0", "step: float = 0.0"])
        self.assertEqual(help["activeParameter"], 2)
        # a named argument is its parameter's
        help = self.at("textDocument/signatureHelp", uri, 5, line.index("1.0"))
        self.assertEqual(help["activeParameter"], 3)
        self.assertIsNone(self.at("textDocument/signatureHelp", uri, 1, 8))

    def test_a_named_argument_is_its_parameter(self):
        # MYLA-1002: definition, hover and references go from a named
        # argument's name to the callee's parameter, a function's, a
        # method's, and one of an imported module's
        self.write("widgets.my", "pub fun knob(at: int, size: int = 3) -> int {\n    return at + size\n}\n")
        text = ("from .widgets import knob\n\nstruct P { x: int }\n\nimpl P {\n"
                "    fun moved(self, dx: int = 0, dy: int = 0) -> P { return P { x: self.x + dx + dy } }\n}\n\n"
                + self.TEXT.split("\n\nfun main() {")[0] + "\n\n"
                "fun main() {\n    let v = slider(0.5, step: 1.0, to: 2.0)\n"
                "    let p = P { x: 1 }.moved(dy: 2)\n    let k = knob(1, size: 4)\n}\n")
        uri = self.open(text)
        lines = text.splitlines()
        call = lines.index("    let v = slider(0.5, step: 1.0, to: 2.0)")
        decl = next(i for i, l in enumerate(lines) if l.startswith("fun slider"))
        rng = lambda line, col, name: {"start": {"line": line, "character": col},
                                       "end": {"line": line, "character": col + len(name)}}
        step = lines[call].index("step")
        self.assertEqual(self.at("textDocument/definition", uri, call, step),
                         {"uri": uri, "range": rng(decl, lines[decl].index("step"), "step")})
        hover = self.at("textDocument/hover", uri, call, step)
        self.assertIn("step: float", hover["contents"]["value"])
        refs = self.at("textDocument/references", uri, decl, lines[decl].index("step"),
                       context={"includeDeclaration": False})
        self.assertEqual(refs, [{"uri": uri, "range": rng(call, step, "step")}])
        # a method's parameter
        moved = lines.index("    let p = P { x: 1 }.moved(dy: 2)")
        mdecl = next(i for i, l in enumerate(lines) if "fun moved" in l)
        self.assertEqual(self.at("textDocument/definition", uri, moved, lines[moved].index("dy")),
                         {"uri": uri, "range": rng(mdecl, lines[mdecl].index("dy:"), "dy")})
        # an imported function's parameter
        knob = lines.index("    let k = knob(1, size: 4)")
        target = self.at("textDocument/definition", uri, knob, lines[knob].index("size"))
        self.assertTrue(target["uri"].endswith("/widgets.my"), target)
        self.assertEqual(target["range"], rng(0, len("pub fun knob(at: int, "), "size"))

    def test_parameter_names_complete(self):
        uri = self.open(self.TEXT)
        line = self.TEXT.splitlines()[5]
        items = self.at("textDocument/completion", uri, 5, len(line) - 1)["items"]
        labels = [i["label"] for i in items]
        self.assertEqual([x for x in labels if x.endswith(":")], ["value:", "lo:", "to:"])
        self.assertEqual(items[labels.index("to:")]["insertText"], "to: ")
        # inside an argument's value, no names
        labels = [i["label"] for i in self.at("textDocument/completion", uri, 5, line.index("1.0") + 1)["items"]]
        self.assertFalse([x for x in labels if x.endswith(":")])


class RenameAcidScenarios:
    """MYLA-1261's acid test: renames of six declarations of different kinds
    in examples/ and lib/ui/ (a function, a parameter given by name, a type, a
    variant, a field, an example's type) applied to a copy of the tree, as an
    editor applies a WorkspaceEdit; every changed file still checks, and two
    programs print what they printed before."""

    RENAMES = [("lib/ui/view.my", "pub fun hstack", 8, "hrow"),
               ("lib/ui/view.my", "spacing: int = 8", 0, "gap"),
               # (not `View`: the checker knows that type by name, for `#preview`, MYLA-1263)
               ("lib/ui/theme.my", "pub struct Theme", 11, "Palette"),
               ("examples/ui_counter.my", "Increment,", 0, "Inc"),
               ("examples/ui_counter.my", "count: int", 0, "total"),
               ("examples/structs.my", "struct Point", 7, "Spot")]
    PROGRAMS = ["examples/ui_counter.my", "examples/structs.my"]

    def setUp(self):
        # resolved, as `_uri` makes the documents' URIs: Windows' temporary
        # directory is an 8.3 short name (`RUNNER~1`), and `--stdlib` names
        # the copy's library too (MYLA-1382)
        self.tmp = os.path.realpath(tempfile.mkdtemp(prefix="myla_rename_"))
        self.addCleanup(__import__("shutil").rmtree, self.tmp, True)
        for d in ("examples", "lib"):
            __import__("shutil").copytree(os.path.join(_REPO, d), os.path.join(self.tmp, d))
        self.lib = os.path.join(self.tmp, "lib")
        self.myla = selfhost_tool("main")

    def project_root(self, path):
        """`--root` and the `src/` of the project (a `myla.toml` above it in
        examples/, as examples/genbeya_lite) a file belongs to, whose modules
        import each other from there; none for a lone example."""
        d = os.path.dirname(path)
        while len(d) > len(self.tmp):
            if os.path.exists(os.path.join(d, "myla.toml")):
                return ["--root", os.path.join(d, "src")]
            d = os.path.dirname(d)
        return []

    def run_program(self, rel):
        proc = subprocess.run([self.myla, "run", os.path.join(self.tmp, rel), "--stdlib", self.lib],
                              capture_output=True, text=True, timeout=300)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return proc.stdout

    def test_renamed_programs_check_and_run_the_same(self):
        before = {rel: self.run_program(rel) for rel in self.PROGRAMS}
        # the library is the copy's, and its ui/ a workspace folder: a
        # declaration of it can be renamed (MYLA-1261)
        client = _Client([self.binary, "--stdlib", self.lib])
        self.addCleanup(client.close)
        client.TIMEOUT = 120
        rid = client.send("initialize", {"processId": None, "capabilities": {}, "workspaceFolders": [
            {"uri": _uri(os.path.join(self.tmp, "examples")), "name": "examples"},
            {"uri": _uri(os.path.join(self.lib, "ui")), "name": "ui"}]}, request=True)
        client.response(rid)
        opened, changed = {}, set()
        for rel, needle, offset, new in self.RENAMES:
            # (normalized: on Windows the `/` of `rel` made `\`, the spelling
            # of the targets below, or the opened document isn't recognised
            # among them and never gets its didChange, MYLA-1383)
            path = os.path.normpath(os.path.join(self.tmp, rel))
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            if path not in opened:
                client.send("textDocument/didOpen", {"textDocument": {"uri": _uri(path), "languageId": "myla",
                                                                      "version": 1, "text": text}})
                opened[path] = 1
            line, ch = next((n, l.index(needle)) for n, l in enumerate(text.splitlines()) if needle in l)
            rid = client.send("textDocument/rename", {"textDocument": {"uri": _uri(path)}, "newName": new,
                                                      "position": {"line": line, "character": ch + offset}}, request=True)
            reply = client.response(rid)
            self.assertNotIn("error", reply, (rel, needle))
            touched = []
            for uri, edits in reply["result"]["changes"].items():
                # the file's path (on Windows `/C:/...` made `C:\...`)
                target = url2pathname(urlparse(uri).path) if os.name == "nt" else unquote(urlparse(uri).path)
                with open(target, encoding="utf-8") as fh:
                    lines = fh.read().split("\n")
                for e in sorted(edits, key=lambda e: (e["range"]["start"]["line"], e["range"]["start"]["character"]),
                                reverse=True):
                    s, t = e["range"]["start"], e["range"]["end"]
                    self.assertEqual(s["line"], t["line"])
                    lines[s["line"]] = lines[s["line"]][:s["character"]] + e["newText"] + lines[s["line"]][t["character"]:]
                new_text = "\n".join(lines)
                with open(target, "w", encoding="utf-8") as fh:
                    fh.write(new_text)
                touched.append(target)
                if target in opened:
                    opened[target] += 1
                    client.send("textDocument/didChange", {"textDocument": {"uri": _uri(target), "version": opened[target]},
                                                           "contentChanges": [{"text": new_text}]})
            client.send("workspace/didChangeWatchedFiles", {"changes": [{"uri": _uri(p), "type": 2} for p in touched]})
            changed.update(touched)
        self.assertGreater(len(changed), 10)
        # every changed file checks (as an entry: all its bodies)
        for path in sorted(changed):
            if os.sep + os.path.join("examples", "errors") + os.sep in path:
                continue    # the error corpus: files that are meant not to check
            with self.subTest(file=os.path.relpath(path, self.tmp)):
                proc = subprocess.run([self.myla, "check", path, *self.project_root(path), "--stdlib", self.lib],
                                      capture_output=True, text=True)
                self.assertEqual((proc.returncode, proc.stdout.strip()), (0, "ok"), proc.stderr)
        for rel in self.PROGRAMS:
            self.assertEqual(self.run_program(rel), before[rel], rel)

    def test_a_file_reached_through_a_link_is_one_file(self):
        """MYLA-1383: the library and the workspace folders named through a
        symbolic link, the documents opened one by its own path and one
        through the link: a rename edits each file once, an open document
        under the client's URI of it (a file in two edit lists is edited
        twice: corrupted)."""
        link = self.tmp + "_link"
        try:
            os.symlink(self.tmp, link, target_is_directory=True)
        except (OSError, NotImplementedError) as e:  # Windows without the privilege
            self.skipTest(f"no symbolic link here: {e}")
        self.addCleanup(os.remove if os.name != "nt" else os.rmdir, link)

        def raw_uri(path):  # (not `_uri`: the spelling as given, unresolved)
            if os.name == "nt":
                import pathlib
                return pathlib.Path(path).as_uri()
            return "file://" + path
        client = _Client([self.binary, "--stdlib", os.path.join(link, "lib")])
        self.addCleanup(client.close)
        client.TIMEOUT = 120
        rid = client.send("initialize", {"processId": None, "capabilities": {}, "workspaceFolders": [
            {"uri": raw_uri(os.path.join(link, "examples")), "name": "examples"},
            {"uri": raw_uri(os.path.join(link, "lib", "ui")), "name": "ui"}]}, request=True)
        client.response(rid)
        counter_path = os.path.join(self.tmp, "examples", "ui_counter.my")
        counter = raw_uri(counter_path)
        view_path = os.path.join(link, "lib", "ui", "view.my")
        view = raw_uri(view_path)
        for uri, path in ((counter, counter_path), (view, view_path)):
            with open(path, encoding="utf-8") as fh:
                client.send("textDocument/didOpen", {"textDocument": {"uri": uri, "languageId": "myla",
                                                                      "version": 1, "text": fh.read()}})
        with open(view_path, encoding="utf-8") as fh:
            line, ch = next((n, l.index("pub fun hstack")) for n, l in enumerate(fh.read().splitlines())
                            if "pub fun hstack" in l)
        rid = client.send("textDocument/rename", {"textDocument": {"uri": view}, "newName": "hrow",
                                                  "position": {"line": line, "character": ch + 8}}, request=True)
        reply = client.response(rid)
        self.assertNotIn("error", reply)
        uris = list(reply["result"]["changes"])

        def target(uri):
            return url2pathname(urlparse(uri).path) if os.name == "nt" else unquote(urlparse(uri).path)
        files = [os.path.normcase(os.path.realpath(target(u))) for u in uris]
        self.assertEqual(len(files), len(set(files)), "a file in two edit lists")
        self.assertGreater(len(files), 10)
        self.assertIn(counter, uris)
        self.assertIn(view, uris)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestMylaLspRenameAcid(RenameAcidScenarios, unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.binary = myla_tool("tools/lsp/main.my", "lsp")


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestCommandLine(unittest.TestCase):
    """What `myla-lsp` says when it isn't started as a server (MYLA-2605): it
    waited on standard input whatever it was given."""

    def run_lsp(self, *args: str) -> subprocess.CompletedProcess:
        # (the input stays open: a server would wait on it)
        r, w = os.pipe()
        try:
            return subprocess.run([myla_tool("tools/lsp/main.my", "lsp"), *args], stdin=r, capture_output=True, text=True, timeout=30)
        finally:
            os.close(r)
            os.close(w)

    def test_version(self) -> None:
        with open(os.path.join(STDLIB_ROOT, "std", "myla.toml"), encoding="utf-8") as fh:
            version = re.search(r'^version = "(.*)"', fh.read(), re.M).group(1)
        got = self.run_lsp("--version")
        self.assertEqual((got.returncode, got.stdout, got.stderr), (0, f"myla-lsp {version}\n", ""))

    def test_help(self) -> None:
        got = self.run_lsp("--help")
        self.assertEqual((got.returncode, got.stderr), (0, ""))
        for option in ("--stdlib <dir>", "--resolve <file>", "--version", "--help"):
            self.assertIn(option, got.stdout)

    def test_what_it_does_not_know(self) -> None:
        for args, says in ((["--verison"], "myla-lsp: unknown option '--verison'"), (["file.my"], "myla-lsp: unexpected argument 'file.my'"),
                           (["--stdlib"], "myla-lsp: '--stdlib' needs a directory"), (["--resolve"], "myla-lsp: '--resolve' needs a file")):
            with self.subTest(args=args):
                got = self.run_lsp(*args)
                self.assertEqual((got.returncode, got.stdout), (2, ""))
                self.assertEqual(got.stderr.splitlines()[0], says)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestOneServer(unittest.TestCase):
    def test_the_compiler_and_the_one_it_builds_write_the_same_server(self) -> None:
        """The scenarios run once, against the cached tool build: the server
        that `gen_main` compiles, as scripts/bootstrap.sh does, is the same
        code. (Until MYLA-2411 every scenario ran against both, from when
        the first was the Python backend's.)"""
        by_tool, by_gen_main = (subprocess.run([compiler, "tools/lsp/main.my", STDLIB_ROOT], capture_output=True,
                                               check=True, cwd=_REPO).stdout
                                for compiler in (native_compiler(), selfhost_tool("gen_main")))
        self.assertGreater(len(by_tool), 1_000_000)
        self.assertTrue(by_gen_main == by_tool, "the assembly differs")


class TestOwnTests(unittest.TestCase):
    def test_the_server_s_own_tests_pass(self) -> None:
        # (each module named: `myla test` runs the cases of the files it is
        # given, not those of the modules they import)
        files = sorted(glob.glob(os.path.join(_REPO, "tools", "lsp", "*.my")))
        proc = subprocess.run([selfhost_tool("main"), "test", *files, "--stdlib", STDLIB_ROOT], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn(f" passed in {len(files)} files.", proc.stdout)


if __name__ == "__main__":
    unittest.main()
