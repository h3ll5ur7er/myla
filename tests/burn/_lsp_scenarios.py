"""The language server's scenarios over stdio JSON-RPC, shared by the burn
tests of the server written in Myla (tests/burn/test_lsp.py, MYLA-80): a
protocol client (`_Client`), the diagnostics scenarios (`LspScenarios`) and
the request scenarios (`LspRequestScenarios`, the cases of the retired Python
server's unit tests). A subclass names the server (`server_command`) and mixes
in unittest.TestCase. Until MYLA-83 these ran against the Python server too.
"""
import json
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))


class _Client:
    """A minimal LSP client: framed JSON-RPC over the server's stdin/stdout. A
    reader thread queues incoming messages, so a missing one fails the test
    after a timeout instead of hanging it."""

    TIMEOUT = 10

    def __init__(self, argv):
        self.proc = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.DEVNULL)
        self.next_id = 1
        self.messages: queue.Queue = queue.Queue()
        threading.Thread(target=self._read_all, daemon=True).start()

    def send(self, method, params, request=False):
        """Send a notification, or a request (returns its id)."""
        msg = {"jsonrpc": "2.0", "method": method, "params": params}
        if request:
            msg["id"] = self.next_id
            self.next_id += 1
        self.send_raw(json.dumps(msg).encode())
        return msg.get("id")

    def send_raw(self, body: bytes):
        self.proc.stdin.write(b"Content-Length: %d\r\n\r\n" % len(body) + body)
        self.proc.stdin.flush()

    def _read_all(self):
        try:
            while True:
                length = 0
                while True:
                    line = self.proc.stdout.readline()
                    if line == b"":
                        return
                    if line == b"\r\n":
                        break
                    if line.lower().startswith(b"content-length:"):
                        length = int(line.split(b":")[1])
                self.messages.put(json.loads(self.proc.stdout.read(length)))
        except (OSError, ValueError):   # the pipe closed under us
            return

    def receive(self):
        try:
            return self.messages.get(timeout=self.TIMEOUT)
        except queue.Empty:
            raise AssertionError("no message from the language server") from None

    def response(self, request_id):
        """The response to request `request_id` (skipping notifications)."""
        while True:
            msg = self.receive()
            if "method" not in msg and msg.get("id") == request_id:
                return msg

    def diagnostics(self, count, full=False):
        """The next `count` publishDiagnostics notifications, as {uri: [message]}
        (with `full`, {uri: [diagnostic]})."""
        got = {}
        while len(got) < count:
            msg = self.receive()
            if msg.get("method") == "textDocument/publishDiagnostics":
                p = msg["params"]
                got[p["uri"]] = p["diagnostics"] if full else [d["message"] for d in p["diagnostics"]]
        return got

    def close(self):
        self.proc.kill()
        self.proc.wait()
        self.proc.stdin.close()
        self.proc.stdout.close()


def _uri(path):
    # (a Windows path's URI is file:///C:/..., MYLA-926; Linux's as it was)
    if os.name == "nt":
        import pathlib
        return pathlib.Path(os.path.realpath(path)).as_uri()
    return "file://" + os.path.realpath(path)


def _another_spelling(path):
    """Another URI of the file `path`, as valid as `_uri`'s (MYLA-938): VS
    Code's on Windows, the drive lower-case and its colon percent-encoded
    (`file:///c%3A/Users/...`); elsewhere with each `_` percent-encoded."""
    from urllib.parse import quote
    real = os.path.realpath(path)
    if os.name == "nt":
        drive, rest = os.path.splitdrive(real)
        return "file:///" + drive[0].lower() + "%3A" + quote(rest.replace("\\", "/"))
    return "file://" + quote(real).replace("_", "%5F")


class LspScenarios:
    """Diagnostics scenarios; a subclass names the server (`server_command`)
    and mixes in unittest.TestCase."""

    def server_command(self) -> list[str]:
        raise NotImplementedError

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="myla_lsp_")
        self.main = os.path.join(self.root, "main.my")
        self.bad = os.path.join(self.root, "bad.my")
        self.main_src = "from .bad import f\nfun main() {\n    print(f())\n}\n"
        with open(self.main, "w") as fh:
            fh.write(self.main_src)
        with open(self.bad, "w") as fh:
            fh.write("pub fun f() -> int {\n    return \"oops\"\n}\n")
        self.client = _Client(self.server_command())
        self.addCleanup(self.client.close)
        rid = self.client.send("initialize", {"processId": None, "rootUri": _uri(self.root),
                                              "capabilities": {}}, request=True)
        reply = self.client.response(rid)
        self.assertIn("result", reply)
        self.capabilities = reply["result"]["capabilities"]
        self.client.send("initialized", {})

    def open(self, path, text):
        self.client.send("textDocument/didOpen", {"textDocument": {
            "uri": _uri(path), "languageId": "myla", "version": 1, "text": text}})

    def change(self, path, text, version=2):
        self.client.send("textDocument/didChange", {
            "textDocument": {"uri": _uri(path), "version": version},
            "contentChanges": [{"text": text}]})

    def test_an_imported_module_error_is_published_for_that_module(self):
        # MYLA-10: the error belongs to bad.my, not to the open main.my
        self.open(self.main, self.main_src)
        got = self.client.diagnostics(2)
        self.assertEqual(got[_uri(self.main)], [])
        self.assertEqual(len(got[_uri(self.bad)]), 1)
        self.assertIn("return type mismatch", got[_uri(self.bad)][0])

    def test_fixing_the_module_clears_its_diagnostic(self):
        self.open(self.main, self.main_src)
        self.client.diagnostics(2)
        self.open(self.bad, "pub fun f() -> int {\n    return 1\n}\n")
        self.assertEqual(self.client.diagnostics(1), {_uri(self.bad): []})
        self.client.send("textDocument/didSave", {"textDocument": {"uri": _uri(self.main)}})
        got = self.client.diagnostics(2)   # main.my, and bad.my cleared
        self.assertEqual(got, {_uri(self.main): [], _uri(self.bad): []})

    def test_the_unsaved_text_is_checked(self):
        self.open(self.bad, "pub fun f() -> int {\n    return 1\n}\n")
        self.assertEqual(self.client.diagnostics(1), {_uri(self.bad): []})
        self.change(self.bad, "pub fun f() -> int {\n    return true\n}\n")
        got = self.client.diagnostics(1, full=True)[_uri(self.bad)]
        self.assertEqual(len(got), 1)
        # under the whole `return true`, as the command line underlines it (MYLA-65)
        self.assertEqual(got[0]["range"], {"start": {"line": 1, "character": 4},
                                           "end": {"line": 1, "character": 15}})
        self.assertEqual((got[0]["severity"], got[0]["source"], got[0]["code"]), (1, "myla", "type"))

    def test_warnings_have_their_severity(self):
        # D95 (MYLA-146): a warning is published as one, with its note as
        # related information; the program has no error
        src = ("actor Pay {\n    n: int,\n}\nimpl Pay {\n    fun charge(var self) -> bool {\n"
               "        self.n = self.n + 1\n        return true\n    }\n}\n"
               "actor Inv {\n    stock: int,\n}\nimpl Inv {\n    async fun buy(var self, p: Pay) -> bool {\n"
               "        if self.stock == 0 {\n            return false\n        }\n"
               "        let paid = await p.charge()\n        self.stock = self.stock - 1\n        return true\n    }\n}\n"
               "async fun main() {\n    let i = Inv { stock: 1 }\n    print(await i.buy(Pay { n: 0 }))\n}\n")
        self.open(self.main, src)
        got = self.client.diagnostics(1, full=True)[_uri(self.main)]
        self.assertEqual(len(got), 1)
        # the code is the warning's name, the one `#allow` takes (D161)
        self.assertEqual((got[0]["severity"], got[0]["code"]), (2, "reentrancy"))
        self.assertEqual(got[0]["range"], {"start": {"line": 18, "character": 8},
                                           "end": {"line": 18, "character": 18}})
        self.assertIn("'self.stock' was checked before an 'await'", got[0]["message"])
        self.assertEqual(got[0]["relatedInformation"][0]["location"]["range"]["start"], {"line": 17, "character": 19})

    def test_an_imported_entry_point_is_not_the_importer_s(self):
        # MYLA-1191: bad.my's `#main` is an ordinary function in main.my,
        # whose `main` is the program's entry point
        lib = "pub fun f() -> int {\n    return 1\n}\n\n#main\nfun go() {\n    print(f())\n}\n"
        self.open(self.bad, lib)
        self.assertEqual(self.client.diagnostics(1), {_uri(self.bad): []})
        self.open(self.main, self.main_src)
        self.assertEqual(self.client.diagnostics(1), {_uri(self.main): []})

    def test_other_open_buffers_are_used_unsaved(self):
        # MYLA-49: bad.my is fixed in the editor but not on disk
        self.open(self.bad, "pub fun f() -> int {\n    return 1\n}\n")
        self.client.diagnostics(1)
        self.open(self.main, self.main_src)
        self.assertEqual(self.client.diagnostics(1), {_uri(self.main): []})

    def test_ranges_count_utf16_units(self):
        src = 'fun main() {\n    let s = "😀é"; let x: int = s\n}\n'
        self.open(self.main, src)
        got = self.client.diagnostics(1, full=True)[_uri(self.main)]
        self.assertEqual(len(got), 1)
        # the second `let` statement, from code point 18; "😀" is two UTF-16 units
        self.assertEqual(got[0]["range"], {"start": {"line": 1, "character": 19},
                                           "end": {"line": 1, "character": 33}})

    def test_a_parse_error(self):
        self.open(self.main, "fun main() {\n    let = 1\n}\n")
        got = self.client.diagnostics(1, full=True)[_uri(self.main)]
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0]["code"], "parse")
        self.assertEqual(got[0]["range"]["start"], {"line": 1, "character": 8})

    def test_every_error_is_published(self):
        # every function is checked on its own (MYLA-65, D80)
        src = "fun f() -> int {\n    return \"s\"\n}\nfun main() {\n    let x: int = true\n}\n"
        self.open(self.main, src)
        got = self.client.diagnostics(1, full=True)[_uri(self.main)]
        self.assertEqual([(d["range"]["start"]["line"], d["code"]) for d in got], [(1, "type"), (4, "type")])

    def test_notes_are_related_information(self):
        # a note with a place is related information, a help line ends the
        # message (MYLA-65)
        src = ("fun f() {\n    let n = 1\n    n = 2\n}\n"
               "fun main() {\n    let count = 1\n    print(cuont)\n}\n")
        self.open(self.main, src)
        got = self.client.diagnostics(1, full=True)[_uri(self.main)]
        self.assertEqual(len(got), 2)
        self.assertEqual(got[0]["relatedInformation"], [{
            "location": {"uri": _uri(self.main), "range": {"start": {"line": 1, "character": 4},
                                                           "end": {"line": 1, "character": 13}}},
            "message": "'n' is declared here"}])
        self.assertEqual(got[1]["message"], "unknown name 'cuont'\nhelp: did you mean 'count'?")
        self.assertNotIn("relatedInformation", got[1])

    def test_every_parse_error_is_published(self):
        self.open(self.main, "fun main() {\n    let = 1\n    print(1 +)\n}\n")
        got = self.client.diagnostics(1, full=True)[_uri(self.main)]
        self.assertEqual([(d["range"]["start"]["line"], d["code"]) for d in got], [(1, "parse"), (2, "parse")])

    def test_errors_in_two_files_are_published_for_each(self):
        self.open(self.main, "from .bad import f\nfun main() {\n    print(f())\n    let x: int = true\n}\n")
        got = self.client.diagnostics(2)
        self.assertEqual(len(got[_uri(self.main)]), 1)
        self.assertIn("cannot assign", got[_uri(self.main)][0])
        self.assertEqual(len(got[_uri(self.bad)]), 1)
        self.assertIn("return type mismatch", got[_uri(self.bad)][0])

    def test_an_unknown_request_is_an_error(self):
        rid = self.client.send("myla/noSuchThing", {}, request=True)
        self.assertEqual(self.client.response(rid)["error"]["code"], -32601)

    def test_shutdown_and_exit(self):
        rid = self.client.send("shutdown", None, request=True)
        self.assertIsNone(self.client.response(rid)["result"])
        self.client.send("exit", None)
        self.assertEqual(self.client.proc.wait(10), 0)


def rng(line, start, end):
    return {"start": {"line": line, "character": start}, "end": {"line": line, "character": end}}


SOURCE = ("fun un(n: int) -> int {\n"
          "    return n\n"
          "}\n"
          "fun main() {\n"
          "    // un in a comment\n"
          "    print(un(1) + un(2))\n"
          "    print(\"un\")\n"
          "}\n")

COMPLETION_SOURCE = ("struct P { x: int }\nenum E { A, B }\nfun get(p: P) -> int {\n    return p.x\n}\n"
                     "fun main() {\n    let p = P { x: 1 }\n    print(p.x)\n}\n")


class LspRequestHelpers:
    """Starts the server named by `server_command` in a workspace of its own
    (`self.root`) for each test, with helpers to open documents and send
    requests. Mixed in with unittest.TestCase."""

    def server_command(self) -> list:
        raise NotImplementedError

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="myla_lsp_req_")
        self.addCleanup(shutil.rmtree, self.root, True)
        self.client = _Client(self.server_command())
        self.addCleanup(self.client.close)
        rid = self.client.send("initialize", {"processId": None, "rootUri": _uri(self.root),
                                              "capabilities": {}}, request=True)
        self.capabilities = self.client.response(rid)["result"]["capabilities"]
        self.client.send("initialized", {})

    def write(self, name, text):
        path = os.path.join(self.root, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        return path

    def open(self, text, name="doc.my"):
        """Write `text` to the workspace and open it; its URI."""
        path = self.write(name, text)
        self.client.send("textDocument/didOpen", {"textDocument": {
            "uri": _uri(path), "languageId": "myla", "version": 1, "text": text}})
        return _uri(path)

    def request(self, method, uri, **params):
        params["textDocument"] = {"uri": uri}
        rid = self.client.send(method, params, request=True)
        reply = self.client.response(rid)
        self.assertNotIn("error", reply)
        return reply["result"]

    def at(self, method, uri, line, character, **params):
        return self.request(method, uri, position={"line": line, "character": character}, **params)

    def symbols(self, text, name="doc.my"):
        return self.request("textDocument/documentSymbol", self.open(text, name))

    def flat(self, symbols):
        out = {}
        for s in symbols:
            out.setdefault(s["name"], s)
            out.update({k: v for k, v in self.flat(s.get("children", [])).items() if k not in out})
        return out



VIEW_SOURCE = ("import ui\n"
               "from ui import Action, text_field, button, vstack\n"
               "\n"
               "view counter(label: str) {\n"
               "    state count = 0\n"
               "    state name = \"\"\n"
               "\n"
               "    fun bump(by: int) -> Action {\n"
               "        return action { count += by }\n"
               "    }\n"
               "\n"
               "    body {\n"
               "        vstack {\n"
               "            button(label, bump(count))\n"
               "            text_field(\"Name\", $name)\n"
               "        }\n"
               "    }\n"
               "}\n")


class LspRequestScenarios(LspRequestHelpers):
    """The cases of tests/unit/test_lsp_features.py as requests."""

    # -- a `view` declaration (D419, MYLA-1527): as it was written ------------

    def test_a_view_s_outline(self):
        [view] = self.symbols(VIEW_SOURCE)
        self.assertEqual((view["name"], view["detail"], view["selectionRange"]),
                         ("counter", "view counter(label: str)", rng(3, 5, 12)))
        self.assertEqual([(c["name"], c["detail"], c["selectionRange"]) for c in view["children"]],
                         [("count", "state count", rng(4, 10, 15)), ("name", "state name", rng(5, 10, 14)),
                          ("bump", "fun bump(by: int) -> Action", rng(7, 8, 12))])

    def test_a_view_s_names_lead_to_what_it_declares(self):
        uri = self.open(VIEW_SOURCE)
        # a state field read in a helper and in the body, `$name`, a helper,
        # a parameter
        self.assertEqual(self.at("textDocument/definition", uri, 8, 24), {"uri": uri, "range": rng(4, 10, 15)})
        self.assertEqual(self.at("textDocument/definition", uri, 13, 31), {"uri": uri, "range": rng(4, 10, 15)})
        self.assertEqual(self.at("textDocument/definition", uri, 14, 32), {"uri": uri, "range": rng(5, 10, 14)})
        self.assertEqual(self.at("textDocument/definition", uri, 13, 26), {"uri": uri, "range": rng(7, 8, 12)})
        self.assertEqual(self.at("textDocument/definition", uri, 13, 19), {"uri": uri, "range": rng(3, 13, 18)})
        self.assertEqual(self.at("textDocument/hover", uri, 3, 8)["contents"]["value"],
                         "```myla\nview counter(label: str)\n```")
        self.assertEqual(self.at("textDocument/hover", uri, 13, 26)["contents"]["value"],
                         "```myla\nfun bump(by: int) -> Action\n```")
        self.assertEqual(self.at("textDocument/hover", uri, 8, 24)["contents"]["value"], "```myla\nstate count: int\n```")
        self.assertEqual(self.at("textDocument/hover", uri, 14, 33)["contents"]["value"], "```myla\nstate name: str\n```")

    def test_completion_inside_a_view_offers_its_state_and_helpers(self):
        uri = self.open(VIEW_SOURCE.replace("button(label, bump(count))", "button(label, bump(c))"))
        labels = set(self.labels(uri, 13, 32))
        self.assertTrue({"count", "name", "label", "bump"} <= labels, labels)
        self.assertFalse([l for l in labels if "$" in l or l.startswith("%")], labels)

    # -- capabilities --------------------------------------------------------

    def test_capabilities(self):
        for cap in ("documentSymbolProvider", "definitionProvider", "referencesProvider", "hoverProvider"):
            self.assertTrue(self.capabilities.get(cap), cap)
        self.assertIn("completionProvider", self.capabilities)

    # -- document symbols (MYLA-48: the selection range is the name) ----------

    def test_short_names_inside_the_keyword(self):
        syms = self.flat(self.symbols("fun un() {}\nconst t: int = 1\nstruct S { s: int }\nenum E { E }\n"))
        self.assertEqual(syms["un"]["selectionRange"], rng(0, 4, 6))
        self.assertEqual(syms["t"]["selectionRange"], rng(1, 6, 7))
        self.assertEqual(syms["S"]["selectionRange"], rng(2, 7, 8))
        self.assertEqual(syms["s"]["selectionRange"], rng(2, 11, 12))

    def test_variant_named_like_its_enum(self):
        [enum] = self.symbols("enum E { E, F }\n")
        self.assertEqual(enum["selectionRange"], rng(0, 5, 6))
        self.assertEqual([(v["name"], v["selectionRange"]) for v in enum["children"]],
                         [("E", rng(0, 9, 10)), ("F", rng(0, 12, 13))])

    def test_generic_declarations(self):
        syms = self.flat(self.symbols(
            "fun id<T>(x: T) -> T {\n    return x\n}\n"
            "struct Box<T> { v: T }\n"
            "trait Tr<T> {\n    fun get(self) -> T\n}\n"
            "impl<T> Box<T> {\n    fun un(self) -> T {\n        return self.v\n    }\n}\n"
            "typealias ty = int\n"))
        self.assertEqual(syms["id"]["selectionRange"], rng(0, 4, 6))
        self.assertEqual(syms["Box"]["selectionRange"], rng(3, 7, 10))
        self.assertEqual(syms["Tr"]["selectionRange"], rng(4, 6, 8))
        self.assertEqual(syms["get"]["selectionRange"], rng(5, 8, 11))
        self.assertEqual(syms["Box<T>"]["selectionRange"], rng(7, 8, 11))   # the impl
        self.assertEqual(syms["un"]["selectionRange"], rng(8, 8, 10))
        self.assertEqual(syms["ty"]["selectionRange"], rng(12, 10, 12))

    def test_impl_selects_its_target(self):
        impl = self.symbols("trait G<T> {\n    fun g(self) -> T\n}\n"
                            "impl G<int32> for int32 {\n    fun g(self) -> int32 {\n        return self\n    }\n}\n")[1]
        self.assertEqual((impl["name"], impl["selectionRange"]), ("int32", rng(3, 18, 23)))

    def test_attributes_and_pub_before_the_keyword(self):
        syms = self.flat(self.symbols("#test(2)[4]\npub fun f(f: int) -> int {\n    return f * 2\n}\n"))
        self.assertEqual(syms["f"]["selectionRange"], rng(1, 8, 9))

    def test_names_after_astral_characters(self):
        syms = self.flat(self.symbols('const A: str = "😀"\nconst B: int = 1\n'))
        self.assertEqual(syms["B"]["selectionRange"], rng(1, 6, 7))
        syms = self.flat(self.symbols('struct P { a: str }\nfun f() -> P {\n    return P { a: "😀" }\n}\n',
                                      "doc2.my"))
        self.assertEqual(syms["f"]["selectionRange"], rng(1, 4, 5))

    def test_declarations_separated_by_semicolons(self):
        syms = self.flat(self.symbols("const A: int = 1; const B: int = A\nfun f() {}; fun g() {}\n"))
        self.assertEqual(syms["A"]["selectionRange"], rng(0, 6, 7))
        self.assertEqual(syms["B"]["selectionRange"], rng(0, 24, 25))
        self.assertEqual(syms["g"]["selectionRange"], rng(1, 16, 17))

    def test_outline(self):
        source = ("struct P { x: int, y: int }\nenum Sh { Dot, Box(int) }\n"
                  "trait Area {\n    fun area(self) -> int\n}\n"
                  "impl Area for P {\n    fun area(self) -> int {\n        return self.x\n    }\n}\n"
                  "fun main() {}\n")
        outline = [(s["name"], s["kind"], [(c["name"], c["kind"]) for c in s.get("children", [])])
                   for s in self.symbols(source)]
        self.assertEqual(outline, [
            ("P", 23, [("x", 8), ("y", 8)]),
            ("Sh", 10, [("Dot", 22), ("Box", 22)]),
            ("Area", 11, [("area", 6)]),
            ("P", 19, [("area", 6)]),
            ("main", 12, []),
        ])
        details = {s["name"]: s.get("detail") for s in self.symbols(source)}
        self.assertEqual(details["main"], "fun main()")

    def test_a_parse_error_gives_no_symbols(self):
        self.assertEqual(self.symbols("fun (\n"), [])

    # -- definition and references --------------------------------------------

    def test_definition_jumps_to_the_name(self):
        uri = self.open(SOURCE)
        self.assertEqual(self.at("textDocument/definition", uri, 5, 11), {"uri": uri, "range": rng(0, 4, 6)})

    def test_definition_falls_back_to_the_workspace_while_a_document_does_not_parse(self):
        # MYLA-1260: by name only where nothing could resolve (MYLA-51); in
        # a document that parses, a name nothing declares has no definition
        other = self.write("other.my", "fun helper() {}\n\n\npub fun other() {}\n")
        uri = self.open("fun main() {\n    other(\n}\n")
        self.assertEqual(self.at("textDocument/definition", uri, 1, 5),
                         {"uri": _uri(other), "range": rng(3, 8, 13)})
        self.assertIsNone(self.at("textDocument/definition", uri, 1, 0))      # not on an identifier
        uri = self.open("fun main() {\n    other()\n}\n", "doc2.my")
        self.assertIsNone(self.at("textDocument/definition", uri, 1, 5))

    def test_references_skip_comments_and_strings(self):
        uri = self.open(SOURCE)
        refs = self.at("textDocument/references", uri, 5, 11, context={"includeDeclaration": True})
        self.assertEqual([r["range"] for r in refs], [rng(0, 4, 6), rng(5, 10, 12), rng(5, 18, 20)])

    def test_references_without_the_declaration(self):
        uri = self.open(SOURCE)
        refs = self.at("textDocument/references", uri, 5, 11, context={"includeDeclaration": False})
        self.assertEqual([r["range"] for r in refs], [rng(5, 10, 12), rng(5, 18, 20)])

    def test_references_include_other_files_once(self):
        other = self.write("other.my", "from .doc import un\nfun g() {\n  un(3)\n}\n")
        self.write("unrelated.my", "fun g() {\n  un(3)\n}\n")      # some other `un`: none of its
        uri = self.open(SOURCE)
        refs = self.at("textDocument/references", uri, 5, 11, context={"includeDeclaration": True})
        self.assertEqual(len(refs), 5)                     # doc.my is in the workspace too: no duplicates
        self.assertIn({"uri": _uri(other), "range": rng(2, 2, 4)}, refs)
        self.assertIn({"uri": _uri(other), "range": rng(0, 17, 19)}, refs)

    def test_any_spelling_of_a_uri(self):
        # MYLA-938: a file has more than one URI (VS Code on Windows writes a
        # drive `file:///c%3A/...`, Python `file:///C:/...`); the server reads
        # any, and answers in the client's own for an open document and in
        # `_uri`'s for another
        other = self.write("other.my", "pub fun helper() -> int {\n    return 1\n}\n")
        text = ("from .other import helper\nfun twice() -> int {\n    return 2 * helper()\n}\n"
                "fun main() {\n    print(twice())\n}\n")
        path = self.write("doc.my", text)
        uri = _another_spelling(path)
        self.assertNotEqual(uri, _uri(path))
        self.client.send("textDocument/didOpen", {"textDocument": {
            "uri": uri, "languageId": "myla", "version": 1, "text": text}})
        self.assertEqual(self.client.diagnostics(1), {uri: []})          # its import is found
        self.assertEqual(self.at("textDocument/definition", uri, 5, 10), {"uri": uri, "range": rng(1, 4, 9)})
        self.assertEqual(self.at("textDocument/definition", uri, 2, 17), {"uri": _uri(other), "range": rng(0, 8, 14)})
        refs = self.at("textDocument/references", uri, 5, 10, context={"includeDeclaration": True})
        self.assertEqual([(r["uri"], r["range"]) for r in refs], [(uri, rng(1, 4, 9)), (uri, rng(5, 10, 15))])

    # -- hover -----------------------------------------------------------------

    def test_hover(self):
        uri = self.open("struct P { x: int }\nenum E { A, B(int) }\nconst N: int = 3\n"
                        "fun get(p: P) -> int {\n    return p.x + N\n}\n")
        def hover(line, character):
            h = self.at("textDocument/hover", uri, line, character)
            return None if h is None else h["contents"]["value"]
        self.assertEqual(hover(3, 5), "```myla\nfun get(p: P) -> int\n```")
        self.assertEqual(hover(3, 11), "```myla\nstruct P\n```")
        self.assertEqual(hover(4, 13), "```myla\nx: int\n```")
        self.assertEqual(hover(4, 17), "```myla\nconst N: int\n```")
        self.assertEqual(hover(1, 12), "```myla\nB(int)\n```")
        self.assertIsNone(hover(4, 6))                     # `return`

    def test_a_field_and_a_method_of_one_name(self):
        # MYLA-406: `c.keys` is the field, `c.keys()` the method
        uri = self.open("struct C { keys: [int] }\nimpl C {\n    fun keys(self) -> [int] {\n        return self.keys\n    }\n}\n"
                        "fun main() {\n    let c = C { keys: [1] }\n    print(c.keys.len())\n    print(c.keys().len())\n}\n")
        self.assertEqual(self.at("textDocument/definition", uri, 8, 13), {"uri": uri, "range": rng(0, 11, 15)})
        self.assertEqual(self.at("textDocument/definition", uri, 9, 13), {"uri": uri, "range": rng(2, 8, 12)})
        self.assertEqual(self.at("textDocument/hover", uri, 3, 22)["contents"]["value"], "```myla\nkeys: [int]\n```")
        self.assertEqual(self.at("textDocument/hover", uri, 9, 13)["contents"]["value"], "```myla\nfun keys(self) -> [int]\n```")

    def test_a_bound_with_type_arguments_and_a_loop_over_an_iterator(self):
        # D171: a bound naming a generic trait with its arguments, and the
        # variable of a `for` over an iterator, typed by its `next`
        uri = self.open("struct P { x: int }\nstruct It { n: int }\n"
                        "impl Iterator<P> for It {\n    fun next(var self) -> Option<P> {\n        return None\n    }\n}\n"
                        "fun first<I: Iterator<P>>(it: I) -> int {\n    return 0\n}\n"
                        "fun main() {\n    for p in (It { n: 1 }) {\n        print(p.x)\n    }\n}\n")
        h = self.at("textDocument/hover", uri, 7, 5)
        self.assertEqual(h["contents"]["value"], "```myla\nfun first<I: Iterator<P>>(it: I) -> int\n```")
        self.assertEqual(self.labels(uri, 12, 16), {"x"})
        self.assertEqual(self.at("textDocument/definition", uri, 7, 22), {"uri": uri, "range": rng(0, 7, 8)})

    # -- completion ------------------------------------------------------------

    def labels(self, uri, line, character):
        result = self.at("textDocument/completion", uri, line, character)
        return {item["label"] for item in result["items"]}

    # the receiver's members (MYLA-80 step 6)
    MEMBERS_OF_P = {"x"}

    def test_members_after_a_dot(self):
        uri = self.open(COMPLETION_SOURCE)
        self.assertEqual(self.labels(uri, 7, 12), self.MEMBERS_OF_P)

    def test_keywords_and_declarations_elsewhere(self):
        uri = self.open(COMPLETION_SOURCE)
        labels = self.labels(uri, 6, 4)
        self.assertLessEqual({"fun", "match", "float64", "char", "P", "E", "get", "main"}, labels)
        self.assertNotIn("x", labels)
        # every keyword of the lexer, the soft ones too (MYLA-583)
        self.assertLessEqual({"typealias", "become", "uint64", "defer"}, labels)

    def test_member_access_after_astral_characters(self):
        uri = self.open('fun main() {\n    let s = "😀" + p.\n    let t = "😀" + q\n}\n')
        result = self.at("textDocument/completion", uri, 1, 21)    # just after `p.`
        self.assertTrue(all(item.get("kind") != 14 for item in result["items"]))
        uri = self.open('fun main() {\n    let s = "😀" .x\n}\n', "doc2.my")
        self.assertIn("fun", self.labels(uri, 1, 17))               # before the `.`


    # -- completion in imports: modules and their public names ---------------

    def test_modules_after_from_and_import(self):
        self.write("helper.my", "pub fun helper() -> int {\n    return 1\n}\nfun hidden() {}\n")
        os.makedirs(os.path.join(self.root, "tools"))
        self.write(os.path.join("tools", "kit.my"), "pub fun kit() {}\n")
        uri = self.open("from \nfun main() {}\n")
        top = self.labels(uri, 0, 5)
        self.assertLessEqual({"std", "helper", "tools"}, top)
        self.assertNotIn("fun", top)                     # no keywords in an import path
        self.assertNotIn("doc", top)                     # nor the document itself
        uri = self.open("from std.\nfun main() {}\n", "doc2.my")
        self.assertLessEqual({"io", "data", "fs", "process"}, self.labels(uri, 0, 9))
        uri = self.open("import std.\nfun main() {}\n", "doc3.my")
        self.assertIn("io", self.labels(uri, 0, 11))
        uri = self.open("from .\nfun main() {}\n", "doc4.my")
        self.assertLessEqual({"helper", "tools"}, self.labels(uri, 0, 6))
        uri = self.open("from tools.\nfun main() {}\n", "doc5.my")
        self.assertEqual(self.labels(uri, 0, 11), {"kit"})

    def test_public_names_after_import(self):
        self.write("helper.my", "pub fun helper() -> int {\n    return 1\n}\nfun hidden() {}\npub struct Box { v: int }\n")
        uri = self.open("from std.io import \nfun main() {}\n")
        names = self.labels(uri, 0, 19)
        self.assertLessEqual({"println", "eprintln", "write", "stdin", "Reader"}, names)
        self.assertNotIn("slice", names)                 # not public
        self.assertNotIn("fun", names)
        uri = self.open("from .helper import Box, hel\nfun main() {}\n", "doc2.my")
        self.assertEqual(self.labels(uri, 0, 28), {"helper", "Box"})
        detail = [i for i in self.at("textDocument/completion", uri, 0, 28)["items"] if i["label"] == "helper"]
        self.assertIn("-> int", detail[0].get("detail", ""))
        # an alias is the user's own name: nothing to complete
        uri = self.open("from .helper import helper as \nfun main() {}\n", "doc3.my")
        self.assertEqual(self.labels(uri, 0, 30), set())


GEO = "// geo\npub fun area(n: int) -> int {\n    return n * n\n}\n"
SHAPES = ("from .geo import area\npub struct Square { side: int }\n"
          "pub fun square_area(s: Square) -> int {\n    return area(s.side)\n}\n")
# A module of `geo` with `priv` members (D395).
RING = ("pub struct Ring {\n    name: str,\n    priv count: int,\n}\n\n"   # 0-4
        "impl Ring {\n"                                                     # 5
        "    fun size(self) -> int {\n        return self.count\n    }\n"  # 6-8; `bump` on 9
        "    priv fun bump(var self) {\n        self.count += 1\n    }\n"
        "    fun grow(var self) {\n        self.bump()\n    }\n}\n\n"
        "pub fun ring(n: int) -> Ring {\n    return Ring { name: \"r\", count: n }\n}\n")
APP_MAIN = ("import geo\nfrom geo.shapes import Square, square_area\nfun main() {\n"
            "    print(geo.area(2) + square_area(Square { side: 3 }))\n}\n")


class ProjectScenarios(LspRequestHelpers):
    """Documents inside a project (MYLA-97): the workspace root holds
    `myla.toml` for a package `app` with a path dependency `geo`, which lies
    outside the workspace. A document is checked and resolved as `myla check`
    loads it: with the project's packages and `src/` as the project root."""

    def setUp(self):
        super().setUp()
        self.geo = tempfile.mkdtemp(prefix="myla_lsp_geo_")
        self.addCleanup(shutil.rmtree, self.geo, True)
        self.write_in(self.geo, "myla.toml", '[package]\nname = "geo"\nversion = "0.1.0"\n')
        self.write_in(self.geo, "src/geo.my", GEO)
        self.write_in(self.geo, "src/shapes.my", SHAPES)
        self.manifest = self.write("myla.toml", '[package]\nname = "app"\nversion = "0.1.0"\n\n[dependencies]\n'
                                   'geo = { path = "%s" }\n' % self.geo_path())

    def geo_path(self):
        """The dependency's path from the manifest, as a TOML string holds it:
        with `/` (Windows' `\\` would start an escape, MYLA-926)."""
        return os.path.relpath(self.geo, self.root).replace(os.sep, "/")

    def write_in(self, base, name, text):
        path = os.path.join(base, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        return path

    def open_src(self, name, text):
        os.makedirs(os.path.dirname(os.path.join(self.root, name)), exist_ok=True)
        return self.open(text, name)

    def geo_file(self, name):
        return _uri(os.path.join(self.geo, "src", name))

    def labels(self, uri, line, character):
        return sorted(i["label"] for i in self.at("textDocument/completion", uri, line, character)["items"])

    def test_imports_of_a_dependency_check_clean(self):
        uri = self.open_src("src/main.my", APP_MAIN)
        self.assertEqual(self.client.diagnostics(1), {uri: []})

    def test_a_file_of_tests_resolves_from_src(self):
        # as `myla test` loads it (MYLA-1325)
        self.write_in(self.root, "src/util/strings.my", 'pub fun shout(s: str) -> str {\n    return s + "!"\n}\n')
        uri = self.open_src("tests/shout_test.my", 'import geo\nimport util.strings as strings\n\n'
                            'fun f() -> str {\n    return strings.shout(f"{geo.area(2)}")\n}\n')
        self.assertEqual(self.client.diagnostics(1), {uri: []})

    def test_an_error_in_a_dependency_is_published_for_its_file(self):
        self.write_in(self.geo, "src/shapes.my", SHAPES.replace("return area(s.side)", 'return "side"'))
        uri = self.open_src("src/main.my", APP_MAIN)
        got = self.client.diagnostics(2)
        self.assertEqual(got[uri], [])
        [msg] = got[self.geo_file("shapes.my")]
        self.assertIn("return type mismatch", msg)

    def test_a_name_a_module_passes_on_completes_as_what_it_is(self):
        # MYLA-2180: it was a constant without a signature
        self.write_in(self.geo, "src/parts.my", "pub from .shapes import Square, square_area as area_of\npub from .geo import area\npub const SIDES: int = 4\n")
        self.write_in(self.root, "src/all.my", "pub from geo.parts import area_of as measure, Square, SIDES\npub from nowhere import gone\n")
        uri = self.open_src("src/main.my", "from geo.parts import \nfrom all import \n")
        def given(line, typed):
            return {i["label"]: (i["kind"], i.get("detail")) for i in self.at("textDocument/completion", uri, line, len(typed))["items"]}
        area_of = (3, "pub fun square_area(s: Square) -> int")
        self.assertEqual(given(0, "from geo.parts import "), {"Square": (22, "pub struct Square"), "area_of": area_of,
                                                              "area": (3, "pub fun area(n: int) -> int"), "SIDES": (21, "int")})
        self.assertEqual(given(1, "from all import "), {"measure": area_of, "Square": (22, "pub struct Square"), "SIDES": (21, "int"), "gone": (21, None)})

    def test_a_file_of_tests_imports_from_src(self):
        # `myla test` loads the files of tests/ with src/ as the root too
        self.write_in(self.root, "src/deep/part.my", "pub struct Part { size: int }\npub fun part() -> Part { return Part { size: 1 } }\n")
        uri = self.open_src("tests/part_test.my", "from deep.part import part\n\nfun main() {\n    print(part().size)\n}\n")
        self.assertEqual(self.client.diagnostics(1), {uri: []})
        self.assertEqual(self.at("textDocument/definition", uri, 3, 18),
                         {"uri": _uri(os.path.join(self.root, "src/deep/part.my")), "range": rng(0, 18, 22)})

    def test_definition_and_hover_reach_into_the_dependency(self):
        uri = self.open_src("src/main.my", APP_MAIN)
        self.assertEqual(self.at("textDocument/definition", uri, 3, 15),
                         {"uri": self.geo_file("geo.my"), "range": rng(1, 8, 12)})
        self.assertEqual(self.at("textDocument/definition", uri, 1, 33),
                         {"uri": self.geo_file("shapes.my"), "range": rng(2, 8, 19)})
        self.assertEqual(self.at("textDocument/definition", uri, 3, 11),
                         {"uri": self.geo_file("geo.my"), "range": rng(0, 0, 0)})      # the module
        hover = self.at("textDocument/hover", uri, 3, 15)["contents"]["value"]
        self.assertEqual(hover, "```myla\npub fun area(n: int) -> int\n```\n\ngeo")

    def test_references_include_the_dependency_s_files(self):
        uri = self.open_src("src/main.my", APP_MAIN)
        found = self.at("textDocument/references", uri, 3, 15, context={"includeDeclaration": True})
        spots = sorted((l["uri"], l["range"]["start"]["line"], l["range"]["start"]["character"]) for l in found)
        self.assertEqual(spots, sorted([(uri, 3, 14), (self.geo_file("geo.my"), 1, 8),
                                        (self.geo_file("shapes.my"), 0, 17), (self.geo_file("shapes.my"), 3, 11)]))

    def test_completion_after_a_package_module(self):
        uri = self.open_src("src/main.my", APP_MAIN)
        self.client.send("textDocument/didChange", {"textDocument": {"uri": uri, "version": 2}, "contentChanges": [
            {"text": APP_MAIN.replace("print(geo.area(2) + square_area(Square { side: 3 }))", "print(geo.")}]})
        self.assertEqual(self.labels(uri, 3, len("    print(geo.")), ["area"])

    def test_internal_modules_complete_only_inside_their_package(self):
        # MYLA-2000: what the dependency's `[modules] internal` lists isn't
        # offered in the project's imports, an import of it is an error, and
        # its names still have their hover and definition; the dependency's
        # own files are offered them
        self.write_in(self.geo, "myla.toml", '[package]\nname = "geo"\nversion = "0.1.0"\n[modules]\ninternal = ["shapes", "parts.*"]\n')
        self.write_in(self.geo, "src/parts/parts.my", "pub fun p() -> int {\n    return 1\n}\n")
        self.write_in(self.geo, "src/parts/gear.my", "pub fun g() -> int {\n    return 1\n}\n")
        self.write_in(self.geo, "src/bits/bit.my", "pub fun b() -> int {\n    return 1\n}\n")
        uri = self.open_src("src/main.my", "import geo.\nfrom geo.shapes import square_area\nfrom geo.shapes import \nimport geo.parts.\nimport std.\n")
        self.assertEqual(self.labels(uri, 0, len("import geo.")), ["bits", "geo", "parts"])
        self.assertEqual(self.labels(uri, 2, len("from geo.shapes import ")), [])
        self.assertEqual(self.labels(uri, 3, len("import geo.parts.")), [])
        std = self.labels(uri, 4, len("import std."))
        self.assertIn("str", std)
        self.assertNotIn("rt", std)
        self.assertEqual(self.at("textDocument/definition", uri, 1, 26),
                         {"uri": self.geo_file("shapes.my"), "range": rng(2, 8, 19)})
        path = self.write_in(self.geo, "src/other.my", "")
        other = _uri(path)
        text = "import .\nimport .parts.\n"
        self.client.send("textDocument/didOpen", {"textDocument": {"uri": other, "languageId": "myla", "version": 1, "text": text}})
        self.assertEqual(self.labels(other, 1, len("import .parts.")), ["gear", "parts"])
        self.assertIn("shapes", self.labels(other, 0, len("import .")))

    def test_what_a_module_passes_on_from_an_internal_one(self):
        # MYLA-2140: a program knows it as the public module's: in a
        # diagnostic, on hover and in a completion
        self.write_in(self.geo, "myla.toml", '[package]\nname = "geo"\nversion = "0.1.0"\n[modules]\ninternal = ["shapes"]\n')
        self.write_in(self.geo, "src/geo.my", "pub from .shapes import Square, square_area, square\n" + GEO)
        self.write_in(self.geo, "src/shapes.my", SHAPES + "\npub fun square(n: int) -> Square {\n    return Square { side: n }\n}\n")
        uri = self.open_src("src/main.my", "import geo\nfrom geo import Square\n\nfun main() {\n    let s = geo.square(2)\n    let n: int = s\n    print(s.side)\n}\n")
        self.assertEqual(self.client.diagnostics(1), {uri: ["cannot assign value of type 'geo.Square' to binding of type 'int32'"]})
        for line, character, text in ((1, 18, "pub struct Square"), (4, 8, "let s: Square"),
                                      (4, 18, "pub fun square(n: int) -> Square")):
            self.assertEqual(self.at("textDocument/hover", uri, line, character)["contents"]["value"], f"```myla\n{text}\n```")
        for text, want in (("    geo.", [("area", "pub fun area(n: int) -> int"), ("Square", "pub struct Square"),
                                         ("square_area", "pub fun square_area(s: Square) -> int"),
                                         ("square", "pub fun square(n: int) -> Square")]),
                           ("    s.", [("side", "int")])):
            self.client.send("textDocument/didChange", {"textDocument": {"uri": uri, "version": 2}, "contentChanges": [
                {"text": f"import geo\n\nfun main() {{\n    let s = geo.square(2)\n{text}\n}}\n"}]})
            items = self.at("textDocument/completion", uri, 4, len(text))["items"]
            self.assertEqual([(i["label"], i["detail"]) for i in items], want)

    def test_a_list_of_public_modules_completes_them_and_the_root(self):
        # MYLA-2040: `[modules] public`: only what it lists is offered
        # outside the package, and the root module
        self.write_in(self.geo, "src/parts/parts.my", "pub fun p() -> int {\n    return 1\n}\n")
        self.write_in(self.geo, "src/parts/gear.my", "pub fun g() -> int {\n    return 1\n}\n")
        self.write_in(self.geo, "src/bits/bit.my", "pub fun b() -> int {\n    return 1\n}\n")
        self.write_in(self.geo, "myla.toml", '[package]\nname = "geo"\nversion = "0.1.0"\n[modules]\npublic = ["parts.*"]\n')
        uri = self.open_src("src/main.my", "import geo.\nfrom geo.shapes import \nimport geo.parts.\nfrom geo import \nfrom geo.parts import \n")
        self.assertEqual(self.labels(uri, 0, len("import geo.")), ["geo", "parts"])
        self.assertEqual(self.labels(uri, 1, len("from geo.shapes import ")), [])
        self.assertEqual(self.labels(uri, 2, len("import geo.parts.")), ["gear"])
        self.assertIn("area", self.labels(uri, 3, len("from geo import ")))
        self.assertEqual(self.labels(uri, 4, len("from geo.parts import ")), [])
        path = self.write_in(self.geo, "src/other.my", "")
        other = _uri(path)
        self.client.send("textDocument/didOpen", {"textDocument": {"uri": other, "languageId": "myla", "version": 1, "text": "import .\n"}})
        self.assertIn("shapes", self.labels(other, 0, len("import .")))
        self.write_in(self.geo, "myla.toml", '[package]\nname = "geo"\nversion = "0.1.0"\n[modules]\npublic = []\n')
        self.assertEqual(self.labels(uri, 0, len("import geo.")), ["geo"])
        self.assertEqual(self.labels(uri, 2, len("import geo.parts.")), [])
        # a folder's root module hidden by name isn't offered from inside the folder
        self.write_in(self.geo, "myla.toml", '[package]\nname = "geo"\nversion = "0.1.0"\n[modules]\ninternal = ["parts"]\n')
        self.assertEqual(self.labels(uri, 2, len("import geo.parts.")), ["gear"])

    def test_modules_taken_out_of_a_list_complete_by_except(self):
        # MYLA-2041: `except` beside `internal` offers what it names, beside
        # `public` it takes it away
        self.write_in(self.geo, "src/parts/gear.my", "pub fun g() -> int {\n    return 1\n}\n")
        self.write_in(self.geo, "src/parts/rim.my", "pub fun r() -> int {\n    return 1\n}\n")
        head = '[package]\nname = "geo"\nversion = "0.1.0"\n[modules]\n'
        uri = self.open_src("src/main.my", "import geo.\nimport geo.parts.\nfrom geo.parts.gear import \n")
        for key, modules, names in (("internal", ["gear"], ["g"]), ("public", ["rim"], [])):
            with self.subTest(list=key):
                self.write_in(self.geo, "myla.toml", f'{head}{key} = ["parts.*"]\nexcept = ["parts.gear"]\n')
                self.assertIn("parts", self.labels(uri, 0, len("import geo.")))
                self.assertEqual(self.labels(uri, 1, len("import geo.parts.")), modules)
                self.assertEqual(self.labels(uri, 2, len("from geo.parts.gear import ")), names)

    def test_an_import_of_a_module_not_listed_as_public_is_an_error(self):
        self.write_in(self.geo, "myla.toml", '[package]\nname = "geo"\nversion = "0.1.0"\n[modules]\npublic = []\n')
        uri = self.open_src("src/main.my", APP_MAIN)
        self.assertEqual(self.client.diagnostics(1), {uri: ["cannot import 'geo.shapes': the module is internal to package 'geo'\n"
                                                             "note: its package's myla.toml doesn't list it under [modules] public"]})

    def test_an_import_of_an_internal_module_is_an_error(self):
        self.write_in(self.geo, "myla.toml", '[package]\nname = "geo"\nversion = "0.1.0"\n[modules]\ninternal = ["shapes"]\n')
        uri = self.open_src("src/main.my", APP_MAIN)
        self.assertEqual(self.client.diagnostics(1), {uri: ["cannot import 'geo.shapes': the module is internal to package 'geo'\n"
                                                             "note: its package's myla.toml lists it under [modules] internal"]})

    def test_a_module_of_std_that_moved(self):
        # MYLA-2003: an import of a locale's data by its old name is an error
        # that names the new one, and the folder's modules complete
        uri = self.open_src("src/main.my", "import std.locale_fr_ch as fr_ch\n\nfun main() {\n    print(fr_ch.locale().tag())\n}\n")
        self.assertEqual(self.client.diagnostics(1), {uri: ["cannot import 'std.locale_fr_ch': the module is now 'std.locale.fr_ch'\n"
                                                             "note: in a module that `myla i18n gen` wrote, run `myla i18n gen` again"]})
        uri = self.open_src("src/other.my", "import std.\nimport std.locale.\n")
        std = self.labels(uri, 0, len("import std."))
        self.assertIn("locale", std)
        self.assertNotIn("locale_fr_ch", std)
        self.assertEqual(self.labels(uri, 1, len("import std.locale.")),
                         ["de", "de_ch", "en_gb", "en_us", "fr", "fr_ch", "it", "it_ch", "vi"])

    def test_modules_of_std_that_moved_into_a_folder(self):
        # MYLA-2005: the same of the pictures, data formats, collections and
        # linear algebra; `std.image` is a module and its folder
        uri = self.open_src("src/main.my", "import std.png as png\n\nfun main() {\n    print(png.decode([]).is_ok())\n}\n")
        self.assertEqual(self.client.diagnostics(1), {uri: ["cannot import 'std.png': the module is now 'std.image.png'"]})
        uri = self.open_src("src/other.my", "import std.\nimport std.image.\nimport std.data.\nfrom std.image import \n")
        std = self.labels(uri, 0, len("import std."))
        self.assertLessEqual({"image", "data", "collections", "linalg"}, set(std))
        self.assertEqual({"png", "json", "deque", "vector"} & set(std), set())
        self.assertEqual(self.labels(uri, 1, len("import std.image.")),
                         # `image` is the folder's root, by its longer path (MYLA-2171)
                         ["bmp", "gif", "image", "imageio", "imgproc", "jpeg", "png", "pnm", "qoi", "tiff"])
        self.assertEqual(self.labels(uri, 2, len("import std.data.")), ["csv", "ini", "json", "toml", "xml", "yaml"])
        self.assertIn("Image", self.labels(uri, 3, len("from std.image import ")))

    def test_priv_members_complete_only_inside_their_package(self):
        # D395, MYLA-1480: the dependency's `priv` field and method aren't
        # offered to the program, which can't reach them (its check says so),
        # and are to the package's own modules; hover shows the mark
        ring = self.write_in(self.geo, "src/ring.my", RING)
        main = ("from geo.ring import Ring, ring\nfun main() {\n    var r = ring(2)\n    print(r.size())\n}\n")
        uri = self.open_src("src/main.my", main)
        self.assertEqual(self.client.diagnostics(1), {uri: []})
        self.client.send("textDocument/didChange", {"textDocument": {"uri": uri, "version": 2}, "contentChanges": [
            {"text": main.replace("print(r.size())", "print(r.count)")}]})
        [msg] = self.client.diagnostics(1)[uri]
        self.assertIn("field 'count' of 'ring.Ring' is private to package 'geo'", msg)
        self.client.send("textDocument/didChange", {"textDocument": {"uri": uri, "version": 3}, "contentChanges": [
            {"text": main.replace("print(r.size())", "print(r.")}]})
        self.assertEqual(self.labels(uri, 3, len("    print(r.")), ["grow", "name", "size"])
        inside = self.write_in(self.geo, "src/use.my", "from .ring import Ring\npub fun f(r: Ring) -> int {\n"
                                                       "    return r.\n}\n")
        self.open_file(inside)
        self.assertEqual(self.labels(_uri(inside), 2, len("    return r.")), ["bump", "count", "grow", "name", "size"])
        self.open_file(ring)
        # and whose it is, by the package's name (D400, MYLA-1503)
        hover = self.at("textDocument/hover", self.geo_file("ring.my"), 2, 10)["contents"]["value"]
        self.assertEqual(hover, "```myla\npriv count: int\n```\n\nPrivate to package 'geo'.")
        hover = self.at("textDocument/hover", self.geo_file("ring.my"), 9, 14)["contents"]["value"]
        self.assertEqual(hover, "```myla\npriv fun bump(var self)\n```\n\nPrivate to package 'geo'.")
        # the program's own: the project's package, named in its myla.toml
        own = self.open_src("src/tally.my", "pub struct Tally {\n    priv n: int,\n}\n")
        hover = self.at("textDocument/hover", own, 1, 10)["contents"]["value"]
        self.assertEqual(hover, "```myla\npriv n: int\n```\n\nPrivate to package 'app'.")

    def open_file(self, path):
        """Open the file `path` (outside the workspace) as it is on disk."""
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        self.client.send("textDocument/didOpen", {"textDocument": {"uri": _uri(path), "languageId": "myla",
                                                                   "version": 1, "text": text}})

    def test_a_nested_file_imports_from_src(self):
        helpers = self.write_in(self.root, "src/helpers.my", "pub fun double(n: int) -> int {\n    return n * 2\n}\n")
        uri = self.open_src("src/util/round.my", "import helpers\nimport geo\npub fun twice(n: int) -> int {\n"
                                                 "    return helpers.double(geo.area(n))\n}\n")
        self.assertEqual(self.client.diagnostics(1), {uri: []})
        self.assertEqual(self.at("textDocument/definition", uri, 3, 20),
                         {"uri": _uri(helpers), "range": rng(0, 8, 14)})

    def test_a_checked_out_git_dependency(self):
        commit = "0b1c2d3e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b9c"
        checkout = os.path.join(self.root, ".myla", "deps", "color-" + commit)
        self.write_in(checkout, "myla.toml", '[package]\nname = "color"\nversion = "1.0.0"\n')
        color = self.write_in(checkout, "src/color.my", "pub fun red() -> int {\n    return 1\n}\n")
        self.write("myla.toml", '[package]\nname = "app"\nversion = "0.1.0"\n\n[dependencies]\n'
                                'color = { git = "https://example.org/color.git" }\n')
        self.write("myla.lock", 'version = 1\n\n[git.color]\nurl = "https://example.org/color.git"\n'
                                'commit = "%s"\n' % commit)
        uri = self.open_src("src/main.my", "import color\nfun main() {\n    print(color.red())\n}\n")
        self.assertEqual(self.client.diagnostics(1), {uri: []})
        self.assertEqual(self.at("textDocument/definition", uri, 2, 16),
                         {"uri": _uri(color), "range": rng(0, 8, 11)})

    def test_a_git_dependency_that_is_not_checked_out(self):
        # the server never fetches: the import fails, and the manifest says why
        self.write("myla.toml", '[package]\nname = "app"\nversion = "0.1.0"\n\n[dependencies]\n'
                                'geo = { path = "%s" }\n' % self.geo_path()
                                + 'color = { git = "https://example.org/color.git" }\n')
        self.write("myla.lock", 'version = 1\n\n[git.color]\nurl = "https://example.org/color.git"\n'
                                'commit = "0b1c2d3e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b9c"\n')
        uri = self.open_src("src/main.my", "import color\nimport geo\nfun main() {\n    print(color.red() + geo.area(1))\n}\n")
        got = self.client.diagnostics(2, full=True)
        self.assertEqual([d["message"] for d in got[uri]], ["cannot resolve import 'color'"])   # geo still resolves
        [d] = got[_uri(self.manifest)]
        self.assertEqual(d["message"], "dependency 'color' is not checked out: run `myla fetch`")
        self.assertEqual(d["range"], rng(6, 0, 5))  # under its key
        self.assertFalse(os.path.exists(os.path.join(self.root, ".myla")))

    def test_a_manifest_error_is_published_for_the_manifest(self):
        self.write("myla.toml", '[package]\nname = "app"\n')
        uri = self.open_src("src/main.my", "fun main() {\n    print(1)\n}\n")
        got = self.client.diagnostics(2, full=True)
        self.assertEqual(got[uri], [])              # checked as a single file
        [d] = got[_uri(self.manifest)]
        self.assertEqual((d["message"], d["code"]), ("missing 'version' in [package]", "manifest"))
        self.assertEqual(d["range"], rng(0, 0, 9))  # under `[package]`
        # fixed on disk: the open documents are checked again
        self.write("myla.toml", '[package]\nname = "app"\nversion = "0.1.0"\n')
        self.client.send("workspace/didChangeWatchedFiles", {"changes": [{"uri": _uri(self.manifest), "type": 2}]})
        self.assertEqual(self.client.diagnostics(2), {uri: [], _uri(self.manifest): []})

    def test_a_file_of_a_git_checkout_resolves_with_the_project_that_fetched_it(self):
        # MYLA-155: a Git dependency's own Git dependencies are checked out
        # under the root package's .myla/deps/; a file of a checkout is
        # loaded with the project whose .myla holds it, not with the
        # checkout's own myla.toml (whose dependencies aren't checked out
        # beside it)
        c1, c2 = "0b1c2d3e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b9c", "4f3c2a1e9b0d5c6a7e8f9a0b1c2d3e4f5a6b7c8d"
        color = os.path.join(self.root, ".myla", "deps", "color-" + c1)
        shade = os.path.join(self.root, ".myla", "deps", "shade-" + c2)
        self.write_in(color, "myla.toml", '[package]\nname = "color"\nversion = "1.0.0"\n\n[dependencies]\n'
                                          'shade = { git = "https://example.org/shade.git" }\n')
        self.write_in(shade, "myla.toml", '[package]\nname = "shade"\nversion = "1.0.0"\n')
        dark = self.write_in(shade, "src/shade.my", "pub fun dark() -> int {\n    return 2\n}\n")
        self.write("myla.toml", '[package]\nname = "app"\nversion = "0.1.0"\n\n[dependencies]\n'
                                'color = { git = "https://example.org/color.git" }\n')
        self.write("myla.lock", 'version = 1\n\n[git.color]\nurl = "https://example.org/color.git"\ncommit = "%s"\n'
                                '\n[git.shade]\nurl = "https://example.org/shade.git"\ncommit = "%s"\n' % (c1, c2))
        text = "import shade\npub fun red() -> int {\n    return shade.dark() - 1\n}\n"
        path = self.write_in(color, "src/color.my", text)
        self.client.send("textDocument/didOpen", {"textDocument": {
            "uri": _uri(path), "languageId": "myla", "version": 1, "text": text}})
        self.assertEqual(self.client.diagnostics(1), {_uri(path): []})
        self.assertEqual(self.at("textDocument/definition", _uri(path), 2, 18),
                         {"uri": _uri(dark), "range": rng(0, 8, 12)})

    def test_an_open_manifest_is_checked_itself(self):
        # MYLA-155: a myla.toml the editor opens is checked as it is typed,
        # its errors published for it (the extension syncs it too)
        uri = _uri(self.manifest)
        self.client.send("textDocument/didOpen", {"textDocument": {
            "uri": uri, "languageId": "toml", "version": 1, "text": '[package]\nname = "app"\n'}})
        got = self.client.diagnostics(1, full=True)
        [d] = got[uri]
        self.assertEqual((d["message"], d["code"]), ("missing 'version' in [package]", "manifest"))
        self.assertEqual(d["range"], rng(0, 0, 9))
        # fixed in the editor, before it is saved
        self.client.send("textDocument/didChange", {"textDocument": {"uri": uri, "version": 2}, "contentChanges": [
            {"text": '[package]\nname = "app"\nversion = "0.1.0"\n\n[dependencies]\n'
                     'geo = { path = "%s" }\n' % self.geo_path()}]})
        self.assertEqual(self.client.diagnostics(1), {uri: []})
        # once saved, the project's errors too: a dependency that isn't there,
        # said under its key
        saved = '[package]\nname = "app"\nversion = "0.1.0"\n\n[dependencies]\nnope = { path = "../nope" }\n'
        # the file holds the editor's text byte for byte (no CRLF on Windows:
        # the server compares the two to know it is saved)
        with open(self.manifest, "w", encoding="utf-8", newline="") as fh:
            fh.write(saved)
        self.client.send("textDocument/didChange", {"textDocument": {"uri": uri, "version": 3}, "contentChanges": [
            {"text": saved}]})
        [d] = self.client.diagnostics(1, full=True)[uri]
        self.assertIn("nope", d["message"])
        self.assertEqual(d["range"]["start"]["line"], 5)


class WorkspaceScanScenarios(LspRequestHelpers):
    """The workspace's files are listed with std.fs (MYLA-97), skipping the
    directories that hold builds, fetched dependencies and tools' data."""

    def test_the_scan_skips_build_and_dependency_directories(self):
        for d in ("sub/deeper", "build", ".myla/deps/x/src", ".git", "node_modules"):
            os.makedirs(os.path.join(self.root, d), exist_ok=True)
        self.write("sub/deeper/ok.my", "pub fun in_sub() {}\n")
        self.write("build/gen.my", "pub fun in_build() {}\n")
        self.write(".myla/deps/x/src/x.my", "pub fun in_deps() {}\n")
        self.write(".git/hook.my", "pub fun in_git() {}\n")
        self.write("node_modules/mod.my", "pub fun in_node() {}\n")
        self.open("fun main() {\n}\n")
        rid = self.client.send("workspace/symbol", {"query": "in_"}, request=True)
        found = [(s["name"], s["location"]) for s in self.client.response(rid)["result"]]
        self.assertEqual(found, [("in_sub", {"uri": _uri(os.path.join(self.root, "sub", "deeper", "ok.my")),
                                             "range": rng(0, 8, 14)})])

    def found(self, query):
        """The workspace's declarations that match `query`, as
        (name, path relative to the root)."""
        rid = self.client.send("workspace/symbol", {"query": query}, request=True)
        root = _uri(self.root) + "/"
        return sorted((s["name"], s["location"]["uri"].removeprefix(root)) for s in self.client.response(rid)["result"])

    def put(self, name, text):
        os.makedirs(os.path.dirname(os.path.join(self.root, name)), exist_ok=True)
        return self.write(name, text)

    def test_the_scan_skips_dot_folders_and_the_ones_git_ignores(self):
        # MYLA-1290: another checkout under .claude/worktrees was indexed too
        self.put("lib.my", "pub fun in_lib() -> int {\n    return 1\n}\n")
        self.put(".claude/worktrees/w/lib.my", "pub fun in_worktree() {}\n")
        self.put(".gitignore", "# built\ngen/\n*.egg-info\n/top\ndocs/site/\ncache\n!sub/cache/\n*.my\n")
        self.put("gen/a.my", "pub fun in_gen() {}\n")
        self.put("sub/gen/a.my", "pub fun in_sub_gen() {}\n")
        self.put("x.egg-info/a.my", "pub fun in_egg() {}\n")
        self.put("top/a.my", "pub fun in_top() {}\n")
        self.put("sub/top/a.my", "pub fun in_sub_top() {}\n")            # `/top` is the root's
        self.put("docs/site/a.my", "pub fun in_site() {}\n")
        self.put("sub/docs/site/a.my", "pub fun in_sub_site() {}\n")     # a `/` inside: from the root too
        self.put("cache/a.my", "pub fun in_cache() {}\n")
        self.put("sub/cache/a.my", "pub fun in_sub_cache() {}\n")        # let back in
        self.put("sub/deep/.gitignore", "mine\n")
        self.put("sub/deep/mine/a.my", "pub fun in_mine() {}\n")
        self.put("mine/a.my", "pub fun in_root_mine() {}\n")             # that .gitignore's folder only
        self.open("fun main() {\n}\n")
        # (a file that is ignored itself, `*.my`, still counts: a rename
        # that left it out would break it)
        self.assertEqual(self.found("in_"), [
            ("in_lib", "lib.my"), ("in_root_mine", "mine/a.my"), ("in_sub_cache", "sub/cache/a.my"),
            ("in_sub_site", "sub/docs/site/a.my"), ("in_sub_top", "sub/top/a.my")])

    def test_an_open_document_in_a_folder_left_out_counts(self):
        lib = self.open("pub fun helper() -> int {\n    return 1\n}\n", "lib.my")
        os.makedirs(os.path.join(self.root, ".hidden"))
        user = self.open("from ..lib import helper\nfun main() {\n    print(helper())\n}\n", ".hidden/user.my")
        refs = self.at("textDocument/references", lib, 0, 9, context={"includeDeclaration": False})
        self.assertEqual({r["uri"] for r in refs}, {user})
        self.assertEqual(len(refs), 2)

    def test_links_that_lead_round_in_circles(self):
        # `is_dir` follows a link: two links to the parent made the scan walk
        # 2^32 paths, and a request never got an answer (MYLA-1290)
        self.put("sub/a.my", "pub fun in_sub() {}\n")
        other = tempfile.mkdtemp(prefix="myla_lsp_linked_")
        self.addCleanup(shutil.rmtree, other, True)
        with open(os.path.join(other, "b.my"), "w", encoding="utf-8") as fh:
            fh.write("pub fun in_linked() {}\n")
        # (the root as the client names it: Windows' short names, `RUNNER~1`,
        # are another spelling still, MYLA-1382)
        root = os.path.realpath(self.root)
        try:
            os.symlink(root, os.path.join(self.root, "sub", "up"), target_is_directory=True)
            os.symlink(root, os.path.join(self.root, "sub", "again"), target_is_directory=True)
            os.symlink(os.path.join(root, "sub"), os.path.join(self.root, "alias"), target_is_directory=True)
            os.symlink(other, os.path.join(self.root, "linked"), target_is_directory=True)
        except (OSError, NotImplementedError) as e:  # Windows without the privilege
            self.skipTest(f"no symbolic link here: {e}")
        self.open("fun main() {\n}\n")
        # each folder once, by its own path where it is in the workspace
        self.assertEqual(self.found("in_"), [("in_linked", "linked/b.my"), ("in_sub", "sub/a.my")])

    @unittest.skipUnless(hasattr(os, "mkfifo"), "no named pipes here")
    def test_a_pipe_named_as_a_source_is_not_read(self):
        os.mkfifo(os.path.join(self.root, "pipe.my"))        # reading it would wait for a writer
        self.put("a.my", "pub fun in_a() {}\n")
        self.open("fun main() {\n}\n")
        self.assertEqual(self.found("in_"), [("in_a", "a.my")])

    def test_files_are_listed_in_sorted_order(self):
        # the first declaration of a name in sorted path order wins, where a
        # document that doesn't parse is looked up by name (MYLA-1260)
        os.makedirs(os.path.join(self.root, "a"))
        self.write("a/z.my", "\npub fun twin() {}\n")
        self.write("a.my", "pub fun twin() {}\n")
        self.write("b.my", "\n\npub fun twin() {}\n")
        uri = self.open("fun main() {\n    twin(\n}\n", "main.my")
        self.assertEqual(self.at("textDocument/definition", uri, 1, 4),
                         {"uri": _uri(os.path.join(self.root, "a.my")), "range": rng(0, 8, 12)})
