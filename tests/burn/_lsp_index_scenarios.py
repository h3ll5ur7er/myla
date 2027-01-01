"""The language server's answers by resolution across files (MYLA-1260,
MYLA-1261, MYLA-1262): references from the workspace index, definition and
hover without a guess by name, rename with its refusals, workspace symbols.
Mixed in with unittest.TestCase by tests/burn/test_lsp.py (`stdlib()` names
the library root the server is given)."""
import os

from ._lsp_scenarios import LspRequestHelpers, _uri, rng


def col(text, line, needle, nth=0):
    """The column of the `nth` `needle` on line `line` of `text` (ASCII)."""
    at = -1
    for _ in range(nth + 1):
        at = text.splitlines()[line].index(needle, at + 1)
    return at


def span(text, line, needle, nth=0):
    """(line, start, end) of the `nth` `needle` on line `line` of `text`."""
    start = col(text, line, needle, nth)
    return (line, start, start + len(needle))


class IndexHelpers(LspRequestHelpers):
    def stdlib(self) -> str:
        raise NotImplementedError

    def write(self, name, text):
        os.makedirs(os.path.dirname(os.path.join(self.root, name)), exist_ok=True)
        return super().write(name, text)

    def read(self, name):
        with open(os.path.join(self.root, name), encoding="utf-8") as fh:
            return fh.read()

    def short(self, uri):
        """A URI as a path relative to the workspace (`/`-separated)."""
        root = _uri(self.root) + "/"
        return uri[len(root):] if uri.startswith(root) else uri

    def refs(self, uri, line, character, decl=True):
        found = self.at("textDocument/references", uri, line, character, context={"includeDeclaration": decl})
        return sorted((self.short(l["uri"]), l["range"]["start"]["line"], l["range"]["start"]["character"],
                       l["range"]["end"]["character"]) for l in found)

    def defn(self, uri, line, character):
        return self.at("textDocument/definition", uri, line, character)

    def hover(self, uri, line, character):
        h = self.at("textDocument/hover", uri, line, character)
        return h and h["contents"]["value"].removeprefix("```myla\n").split("\n```")[0]    # (its comment: TestMylaLspDocs)


A = ("pub fun update(n: int) -> int {\n"         # 0
     "    return n + 1\n"                          # 1
     "}\n"                                         # 2
     "pub fun twice(n: int) -> int {\n"           # 3
     "    return update(update(n))\n"              # 4
     "}\n")
B = ("pub fun update(s: str) -> str {\n"         # 0
     "    return s\n"
     "}\n")
C = ("from .a import update\n"                    # 0
     "from .b import update as change\n"          # 1
     "fun main() {\n"                              # 2
     "    print(update(1))\n"                      # 3
     "    print(change(\"x\"))\n"                  # 4
     "}\n")

TYPES = ("pub struct A { x: int }\n"                                      # 0
         "pub struct B { x: int }\n"                                      # 1
         "impl A {\n    fun update(self) -> int { return self.x }\n}\n"   # 2-4
         "impl B {\n    fun update(self) -> int { return self.x }\n}\n"   # 5-7
         "pub enum Mode {\n    Fast\n    Slow\n}\n"                       # 8-11
         "pub enum Speed {\n    Fast\n}\n")                               # 12-14
USES = ("from .types import A, B, Mode, Speed\n"                          # 0
        "fun pick(m: Mode) -> int {\n"                                    # 1
        "    return match m {\n"                                          # 2
        "        Fast => 1\n"                                             # 3
        "        .Slow => 2\n"                                            # 4
        "    }\n"                                                         # 5
        "}\n"                                                             # 6
        "fun main() {\n"                                                  # 7
        "    let a = A { x: 1 }\n"                                        # 8
        "    let b = B { x: 2 }\n"                                        # 9
        "    print(a.update() + b.update() + a.x + b.x)\n"                # 10
        "    let m: Mode = .Fast\n"                                       # 11
        "    let s = Speed.Fast\n"                                        # 12
        "    print(pick(Mode.Fast) + pick(m))\n"                          # 13
        "    match a {\n"                                                 # 14
        "        A { x } => print(x)\n"                                   # 15
        "    }\n"                                                         # 16
        "}\n")


def in_types(*a):
    return ("types.my",) + span(TYPES, *a)


def in_uses(*a):
    return ("uses.my",) + span(USES, *a)


class IndexScenarios(IndexHelpers):
    """References by declaration across files, from the index (MYLA-1260)."""

    def test_two_modules_declare_update(self):
        self.write("a.my", A)
        self.write("b.my", B)
        uri = self.open(C, "c.my")
        want = [("a.my", 0, 8, 14), ("a.my", 4, 11, 17), ("a.my", 4, 18, 24), ("c.my", 0, 15, 21), ("c.my", 3, 10, 16)]
        self.assertEqual(self.refs(uri, 3, 11), want)
        self.assertEqual(self.refs(uri, 3, 11, decl=False), want[1:])
        # b's, through its alias: the import's name and the alias's uses
        self.assertEqual(self.refs(uri, 4, 11), [("b.my", 0, 8, 14), ("c.my", 1, 15, 21), ("c.my", 1, 25, 31),
                                                 ("c.my", 4, 10, 16)])
        # asked in the declaring file: the same
        a = self.open(A, "a.my")
        self.assertEqual(self.refs(a, 0, 9), want)

    def test_methods_fields_and_variants_by_type(self):
        self.write("types.my", TYPES)
        uri = self.open(USES, "uses.my")
        # A's update, not B's
        self.assertEqual(self.refs(uri, 10, col(USES, 10, "update")), [in_types(3, "update"), in_uses(10, "update")])
        # A's x: the literal, the access, the struct pattern; not B's
        at = col(USES, 10, "a.x") + 2
        self.assertEqual(self.refs(uri, 10, at), [in_types(0, "x"), in_types(3, "x"), in_uses(8, "x"),
                                                  ("uses.my", 10, at, at + 1), in_uses(15, "x")])
        # Mode.Fast: bare in a pattern, `.Fast` where a Mode is expected,
        # `Mode.Fast`; not Speed.Fast
        self.assertEqual(self.refs(uri, 11, col(USES, 11, "Fast")),
                         [in_types(9, "Fast"), in_uses(3, "Fast"), in_uses(11, "Fast"), in_uses(13, "Fast")])
        self.assertEqual(self.refs(uri, 4, col(USES, 4, "Slow")), [in_types(10, "Slow"), in_uses(4, "Slow")])
        self.assertEqual(self.refs(uri, 12, col(USES, 12, "Fast")), [in_types(13, "Fast"), in_uses(12, "Fast")])

    def test_a_name_through_a_facade(self):
        # the UI library's `ui` passes on `vstack` from ui/view.my (`pub from`)
        view = _uri(os.path.join(self.stdlib(), "ui", "view.my"))
        with open(os.path.join(self.stdlib(), "ui", "view.my"), encoding="utf-8") as fh:
            decl = [n for n, line in enumerate(fh.read().splitlines()) if line.startswith("pub fun vstack(")][0]
        self.write("other.my", "import ui\npub fun col() -> ui.View {\n    return ui.vstack()\n}\n")
        text = "from ui import vstack, View\nfun main() {\n    let v: View = vstack()\n}\n"
        uri = self.open(text, "main.my")
        found = self.refs(uri, 2, col(text, 2, "vstack"))
        self.assertEqual(found, sorted([("main.my", 0, 15, 21), ("main.my", 2, 18, 24), ("other.my", 2, 14, 20),
                                        (view, decl, 8, 14)]))

    def test_definition_and_hover_never_guess(self):
        self.write("other.my", "pub fun other() -> int {\n    return 1\n}\n")
        uri = self.open("fun main() {\n    print(other())\n}\n")
        self.assertIsNone(self.defn(uri, 1, 11))           # not imported: nothing
        self.assertIsNone(self.hover(uri, 1, 11))
        self.assertEqual(self.refs(uri, 1, 11), [])
        # a document that doesn't parse still finds a declaration by name
        broken = self.open("fun main() {\n    print(other(\n}\n", "broken.my")
        self.assertEqual(self.defn(broken, 1, 11), {"uri": _uri(os.path.join(self.root, "other.my")),
                                                    "range": rng(0, 8, 13)})

    def test_an_edit_to_an_imported_module_is_seen(self):
        a = self.write("a.my", A)
        uri = self.open(C, "c.my")
        self.assertIn(("a.my", 4, 11, 17), self.refs(uri, 3, 11))
        # two lines above the declaration: the importer is resolved again
        self.write("a.my", "// one\n// two\n" + A)
        self.client.send("workspace/didChangeWatchedFiles", {"changes": [{"uri": _uri(a), "type": 2}]})
        self.assertEqual(self.refs(uri, 3, 11), [("a.my", 2, 8, 14), ("a.my", 6, 11, 17), ("a.my", 6, 18, 24),
                                                 ("c.my", 0, 15, 21), ("c.my", 3, 10, 16)])
        # an open document's unsaved text counts
        self.client.send("textDocument/didOpen", {"textDocument": {
            "uri": _uri(os.path.join(self.root, "d.my")), "languageId": "myla", "version": 1,
            "text": "from .a import update\nfun g() -> int {\n    return update(2)\n}\n"}})
        self.assertIn(("d.my", 2, 11, 17), self.refs(uri, 3, 11))

    def test_a_module_that_appears_is_seen(self):
        # c.my was indexed while the module it imports wasn't there
        self.write("c.my", "from .late import f\nfun main() {\n    print(f())\n}\n")
        a = self.open(A, "a.my")
        self.assertEqual(len(self.refs(a, 0, 9)), 3)
        late = self.open("pub fun f() -> int {\n    return 1\n}\n", "late.my")
        self.assertEqual(self.refs(late, 0, 8), [("c.my", 0, 18, 19), ("c.my", 2, 10, 11), ("late.my", 0, 8, 9)])

    def test_files_that_do_not_parse_vanish_or_import_in_a_cycle(self):
        self.write("a.my", A)
        self.write("broken.my", "from .a import update\nfun f( {\n    update(1)\n")
        self.write("p.my", "from .q import g\npub fun f() -> int {\n    return g()\n}\n")
        self.write("q.my", "from .p import f\npub fun g() -> int {\n    return f()\n}\n")
        uri = self.open(C, "c.my")
        self.assertNotIn("broken.my", {f[0] for f in self.refs(uri, 3, 11)})
        os.remove(os.path.join(self.root, "a.my"))
        self.assertEqual(self.refs(uri, 3, 11), [])        # its declaration went: nothing resolves
        q = self.open(self.read("q.my"), "q.my")
        self.assertEqual(self.refs(q, 2, 11), [("p.my", 1, 8, 9), ("q.my", 0, 15, 16), ("q.my", 2, 11, 12)])


class RenameScenarios(IndexHelpers):
    """textDocument/prepareRename and textDocument/rename (MYLA-1261)."""

    def rename(self, uri, line, character, new):
        """The edits as {relative path: [(line, start, end, text)]}, or the
        error's message."""
        rid = self.client.send("textDocument/rename", {"textDocument": {"uri": uri}, "newName": new,
                                                       "position": {"line": line, "character": character}},
                               request=True)
        reply = self.client.response(rid)
        if "error" in reply:
            return reply["error"]["message"]
        out = {}
        for u, edits in (reply["result"] or {}).get("changes", {}).items():
            out[self.short(u)] = sorted((e["range"]["start"]["line"], e["range"]["start"]["character"],
                                         e["range"]["end"]["character"], e["newText"]) for e in edits)
        return out

    def test_renaming_a_view_s_state_field(self):
        # D419, D424: the state's line, its reads in the body and the
        # helpers, `$name`
        from ._lsp_scenarios import VIEW_SOURCE
        uri = self.open(VIEW_SOURCE, "v.my")
        self.assertEqual(self.rename(uri, 4, 11, "total"),
                         {"v.my": [(4, 10, 15, "total"), (8, 24, 29, "total"), (13, 31, 36, "total")]})
        self.assertEqual(self.rename(uri, 14, 33, "title"),
                         {"v.my": [(5, 10, 14, "title"), (14, 32, 36, "title")]})

    def prepare(self, uri, line, character):
        rid = self.client.send("textDocument/prepareRename", {"textDocument": {"uri": uri},
                                                              "position": {"line": line, "character": character}},
                               request=True)
        reply = self.client.response(rid)
        return reply["error"]["message"] if "error" in reply else reply["result"]

    def test_capabilities(self):
        self.assertEqual(self.capabilities["renameProvider"], {"prepareProvider": True})
        self.assertTrue(self.capabilities["workspaceSymbolProvider"])

    def test_prepare(self):
        uri = self.open("fun main() {\n    let total = 1\n    print(total)\n}\n")
        self.assertEqual(self.prepare(uri, 2, 12), {"range": rng(2, 10, 15), "placeholder": "total"})
        self.assertIn("println", self.prepare(self.open("from std.io import println\n", "p.my"), 0, 20))
        self.assertIn("nothing to rename", self.prepare(uri, 2, 5))      # `print`: a builtin
        self.assertIn("nothing to rename", self.prepare(uri, 1, 1))

    def test_a_function_across_files(self):
        self.write("a.my", A)
        self.write("b.my", B)
        uri = self.open(C, "c.my")
        self.assertEqual(self.rename(uri, 3, 11, "bump"), {
            "a.my": [(0, 8, 14, "bump"), (4, 11, 17, "bump"), (4, 18, 24, "bump")],
            "c.my": [(0, 15, 21, "bump"), (3, 10, 16, "bump")]})
        # at the alias: only the alias, in this file
        self.assertEqual(self.rename(uri, 4, 11, "alter"), {"c.my": [(1, 25, 31, "alter"), (4, 10, 16, "alter")]})
        # b's declaration: the import's name, not the alias
        self.assertEqual(self.rename(uri, 1, 16, "swap"), {"b.my": [(0, 8, 14, "swap")], "c.my": [(1, 15, 21, "swap")]})

    def test_members_and_kinds(self):
        self.write("types.my", TYPES)
        uri = self.open(USES, "uses.my")

        def t(new, *a):
            return span(TYPES, *a) + (new,)

        def u(new, *a):
            return span(USES, *a) + (new,)

        at = col(USES, 10, "a.x") + 2
        # a field: its shorthand in a pattern keeps the binding's name
        self.assertEqual(self.rename(uri, 10, at, "w"), {
            "types.my": [t("w", 0, "x"), t("w", 3, "x")],
            "uses.my": [u("w", 8, "x"), (10, at, at + 1, "w"), u("w: x", 15, "x")]})
        # the binding of a shorthand keeps the field's name
        self.assertEqual(self.rename(uri, 15, col(USES, 15, "x", 1), "v"),
                         {"uses.my": [u("x: v", 15, "x"), u("v", 15, "x", 1)]})
        # a method
        self.assertEqual(self.rename(uri, 10, col(USES, 10, "update"), "get"), {
            "types.my": [t("get", 3, "update")], "uses.my": [u("get", 10, "update")]})
        # a variant: bare, `.Fast`, `Mode.Fast`
        self.assertEqual(self.rename(uri, 13, col(USES, 13, "Fast"), "Quick"), {
            "types.my": [t("Quick", 9, "Fast")],
            "uses.my": [u("Quick", 3, "Fast"), u("Quick", 11, "Fast"), u("Quick", 13, "Fast")]})
        # a type: its uses in types, literals, patterns and imports
        self.assertEqual(self.rename(uri, 8, col(USES, 8, "A"), "Pair"), {
            "types.my": [t("Pair", 0, "A"), t("Pair", 2, "A")],
            "uses.my": [u("Pair", 0, "A"), u("Pair", 8, "A"), u("Pair", 15, "A")]})
        # a parameter, and its name as a named argument elsewhere (D317)
        self.write("p.my", "pub fun area(side: int, scale: int = 1) -> int {\n    return side * scale\n}\n")
        user = self.open("from .p import area\nfun main() {\n    print(area(2, scale: 3))\n}\n", "user.my")
        self.assertEqual(self.rename(user, 2, 18, "factor"), {
            "p.my": [(0, 24, 29, "factor"), (1, 18, 23, "factor")], "user.my": [(2, 18, 23, "factor")]})

    def test_locals_type_parameters_constants_and_module_aliases(self):
        text = ("import std.text as tx\n"                       # 0
                "const LIMIT: int = 3\n"                        # 1
                "fun first<T>(xs: [T]) -> T {\n"                # 2
                "    let n = LIMIT\n"                           # 3
                "    print(n + LIMIT)\n"                        # 4
                "    return xs[0]\n"                            # 5
                "}\n"                                           # 6
                "fun main() {\n"                                # 7
                "    print(tx.wrap(\"a b\", 3).len())\n"        # 8
                "}\n")
        uri = self.open(text)
        self.assertEqual(self.rename(uri, 4, 10, "count"), {"doc.my": [(3, 8, 9, "count"), (4, 10, 11, "count")]})
        self.assertEqual(self.rename(uri, 2, 10, "E"), {"doc.my": [(2, 10, 11, "E"), (2, 18, 19, "E"), (2, 25, 26, "E")]})
        self.assertEqual(self.rename(uri, 1, 7, "MAX"), {"doc.my": [(1, 6, 11, "MAX"), (3, 12, 17, "MAX"), (4, 14, 19, "MAX")]})
        self.assertEqual(self.rename(uri, 8, 10, "words"), {"doc.my": [(0, 19, 21, "words"), (8, 10, 12, "words")]})
        # a module imported without an alias is named by its file
        self.write("geo.my", "pub fun f() -> int {\n    return 1\n}\n")
        m = self.open("import geo\nfun main() {\n    print(geo.f())\n}\n", "m.my")
        self.assertIn("module geo.my", self.rename(m, 2, 11, "g"))

    def test_trait_methods(self):
        text = ("trait Shape {\n    fun area(self) -> int\n}\n"                                     # 0-2
                "struct Sq { s: int }\n"                                                           # 3
                "impl Shape for Sq {\n    fun area(self) -> int { return self.s * self.s }\n}\n"   # 4-6
                "fun total<T: Shape>(x: T) -> int {\n    return x.area()\n}\n"                     # 7-9
                "fun main() {\n    print(total(Sq { s: 2 }) + Sq { s: 1 }.area())\n}\n")          # 10-12
        uri = self.open(text)
        want = {"doc.my": [(1, 8, 12, "size"), (5, 8, 12, "size"), (8, 13, 17, "size"), span(text, 11, "area") + ("size",)]}
        self.assertEqual(self.rename(uri, 1, 9, "size"), want)
        # at an impl's method: refused, the trait's declaration names it
        self.assertIn("trait 'Shape'", self.rename(uri, 5, 9, "size"))

    def test_refusals(self):
        text = ("from std.io import println\n"              # 0
                "fun helper() -> int {\n"                    # 1
                "    return 1\n"                             # 2
                "}\n"                                        # 3
                "fun other() -> int {\n"                     # 4
                "    return 2\n"                             # 5
                "}\n"                                        # 6
                "fun main() {\n"                             # 7
                "    let other_n = 1\n"                      # 8
                "    println(f\"{helper() + other_n}\")\n"   # 9
                "}\n")
        uri = self.open(text)
        self.assertIn("standard library", self.rename(uri, 9, 6, "say"))
        self.assertIn("keyword", self.rename(uri, 1, 5, "fun"))
        self.assertIn("keyword", self.rename(uri, 1, 5, "defer"))
        self.assertIn("not an identifier", self.rename(uri, 1, 5, "1x"))
        self.assertIn("not an identifier", self.rename(uri, 1, 5, "a-b"))
        # the file declares `other` already
        self.assertIn("already", self.rename(uri, 1, 5, "other"))
        # the local `other_n` renamed `helper` would hide the function where
        # it is called after it
        self.assertIn("'helper'", self.rename(uri, 8, 8, "helper"))
        # nothing changed: a valid rename still works
        self.assertEqual(self.rename(uri, 8, 8, "k"), {"doc.my": [span(text, 8, "other_n") + ("k",),
                                                                 span(text, 9, "other_n") + ("k",)]})

    def test_a_file_that_does_not_parse_and_would_keep_the_old_name_is_named(self):
        # MYLA-1297: it has no uses in the index, so the rename changed every
        # other file and left it with the old name, silently
        self.write("a.my", A)
        self.write("mid.my", "from .a import update\npub fun mid() -> int {\n    return update(1)\n}\n")
        uri = self.open(C.replace("from .b import update as change\n", "").replace("change(", "print("), "c.my")
        good = self.rename(uri, 2, 11, "renew")
        self.assertEqual(set(good), {"a.my", "c.my", "mid.my"})
        for name, text, line in (
                ("importer.my", "from .a import update\nfun f( {\n    update(1)\n", 1),
                ("lexless.my", "from .a import twice\nfun f() {\n    let s = \"open\n    update(1)\n}\n", 4),
                # through a module that imports it, and an import still being typed
                ("far.my", "from .mid import mid\nfun f( {\n    mid().update\n", 3),
                ("typing.my", "from .a impor\nfun f() {\n    update(1)\n}\n", 3)):
            with self.subTest(file=name):
                self.write(name, text)
                message = self.rename(uri, 2, 11, "renew")
                self.assertIsInstance(message, str, message)
                self.assertIn(f"{name}:{line}", message)
                self.assertIn("'update'", message)
                self.assertIn("doesn't parse", message)
                os.remove(os.path.join(self.root, name))
        # one that can't mean this `update`: no import leads there, or the
        # name is only part of a longer one, or in a comment
        self.write("alone.my", "fun update( {\n    update(1)\n")
        self.write("other.my", "from .c import main\nfun f( {\n    updated(1)   // update\n")
        self.assertEqual(self.rename(uri, 2, 11, "renew"), good)

    def test_a_named_argument_after_its_parameter_moved(self):
        # MYLA-1297: a module's fingerprint left out where its parameters
        # are, so an importer's named arguments kept the old place, and a
        # rename of the parameter left them behind
        old = "pub fun slide(from_x: int, to_x: int) -> int {\n    return to_x - from_x\n}\n"
        new = old.replace("int, to_x", "int,   to_x")
        self.write("use.my", "from .lib import slide\nfun main() {\n    print(slide(1, to_x: 5))\n}\n")
        lib = self.open(old, "lib.my")
        at = old.index("to_x")
        self.assertIn(("use.my", 2, 19, 23), self.refs(lib, 0, at))
        self.client.send("textDocument/didChange", {"textDocument": {"uri": lib, "version": 2},
                                                     "contentChanges": [{"text": new}]})
        self.assertIn(("use.my", 2, 19, 23), self.refs(lib, 0, at + 2))
        self.assertEqual(self.rename(lib, 0, at + 2, "end_x")["use.my"], [(2, 19, 23, "end_x")])

    def test_a_member_with_accesses_of_unknown_type_is_refused(self):
        self.write("t.my", "pub struct P { size: int }\npub fun all() -> [P] {\n    return [P { size: 1 }]\n}\n")
        uri = self.open("from .t import P, all\nfun main() {\n    let p = P { size: 2 }\n"
                        "    for q in all().sorted_by((a, b) => a.size < b.size) {\n        print(q.size + p.size)\n    }\n"
                        "    print(nowhere(p).size)\n}\n")
        message = self.rename(uri, 2, 16, "len")
        self.assertIsInstance(message, str)
        self.assertIn("'size' at", message)
        self.assertIn("doc.my:7 ", message)

    def test_a_field_reached_through_a_lambda_s_parameter(self):
        # MYLA-1291: such an access refused the rename
        self.write("t.my", "pub struct P { size: int }\npub fun all() -> [P] {\n    return [P { size: 1 }]\n}\n")
        uri = self.open("from .t import all\nfun main() {\n"
                        "    for (i, q) in all().sorted_by((a, b) => a.size < b.size).enumerate() {\n        print(q.size + i)\n    }\n}\n", "use.my")
        self.assertEqual(self.rename(uri, 3, 16, "length"),
                         {"t.my": [(0, 15, 19, "length"), (2, 16, 20, "length")],
                          "use.my": [(2, 46, 50, "length"), (2, 55, 59, "length"), (3, 16, 20, "length")]})

    def test_a_variant_s_pattern_of_unknown_type_refuses(self):
        # MYLA-2580: two enums in scope have a `Key`, and nothing tells which
        # one `nowhere()` gives: renaming either would leave the pattern
        self.write("ev.my", "pub enum Ev {\n    Key(int)\n    Focus\n}\npub enum Other { Key(int) }\n")
        uri = self.open("from .ev import Ev, Other\nfun main() {\n    let e = Ev.Key(1)\n"
                        "    match nowhere() {\n        Key(k) => print(k)\n        _ => {}\n    }\n}\n", "use.my")
        message = self.rename(uri, 2, 16, "Press")
        self.assertIsInstance(message, str)
        self.assertIn("whose type the server can't tell", message)
        self.assertIn("'Key' at", message)
        self.assertIn("use.my:5 ", message)


class WorkspaceSymbolScenarios(IndexHelpers):
    """workspace/symbol (MYLA-1262)."""

    def symbols(self, query):
        rid = self.client.send("workspace/symbol", {"query": query}, request=True)
        return self.client.response(rid)["result"]

    def test_fuzzy_query(self):
        self.write("geo.my", "pub struct Square { side: int }\npub fun square_area(s: Square) -> int {\n"
                             "    return s.side * s.side\n}\nfun other() {}\n")
        self.open("fun main() {}\n")
        found = self.symbols("sq_ar")
        self.assertEqual([(s["name"], s["kind"], self.short(s["location"]["uri"])) for s in found],
                         [("square_area", 12, "geo.my")])
        self.assertEqual(found[0]["location"]["range"], rng(1, 8, 19))
        names = [s["name"] for s in self.symbols("SQ")]
        self.assertEqual(names[:2], ["Square", "square_area"])                 # case-insensitive
        side = [s for s in self.symbols("side") if s["name"] == "side"]
        self.assertEqual([(s["kind"], s.get("containerName")) for s in side], [(8, "Square")])

    def test_at_most_a_hundred(self):
        self.write("many.my", "".join(f"pub fun zz{i}() {{}}\n" for i in range(150)))
        self.open("fun main() {}\n")
        self.assertEqual(len(self.symbols("zz")), 100)
        self.assertEqual(len(self.symbols("")), 100)

    def test_the_document_s_project_first(self):
        self.write("app/myla.toml", '[package]\nname = "app"\nversion = "0.1.0"\n')
        self.write("aaa/handler.my", "pub fun handler() {}\n")
        self.open("fun handle() {}\nfun main() {}\n", "app/src/main.my")
        self.assertEqual([self.short(s["location"]["uri"]) for s in self.symbols("hand")],
                         ["app/src/main.my", "aaa/handler.my"])
