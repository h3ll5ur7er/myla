"""Burn test: the browser's accessibility bridge, an ARIA mirror over a
window's canvas (MYLA-1588, MYLA-1589, D455, D456).

In a page, lib/ui's `ui/mirror.my` sends its accessibility snapshot and then
each update's changes through `myla_window.access`, and the page's host
(`tools/wasm/mirror.mjs`) keeps invisible elements over the canvas from
them; what a screen reader does to those elements comes back as actions by
element number. Here:

- `Bits`: the host's tables of lib/ui's state and action bits are lib/ui's
  (`state_bit`, `action_bit` in `lib/ui/view.my`).
- `Wire`: under Node the fake canvas keeps a mirror's model when asked
  (`MYLA_CANVAS_MIRROR`): the tree a program sends is its semantic tree, the
  one the automation protocol gives for the same program run natively with
  its window headless (element numbers, parents, roles, names, boxes).
- `InBrowser` (Chromium through Playwright, `data/mirror_browser.js`): the
  three demos of the website and `data/mirror_kinds.my` (every kind of
  element) at device scale factors 1 and 2. Chromium's accessibility tree
  of the mirror against the automation protocol's tree: an element for each
  element, in its parent, with the ARIA role its lib/ui role maps to, its
  name, its states (checked, disabled, selected, busy, level, place in its
  set), its numbers; its box over the canvas within a pixel; the canvas out
  of the tree; no mirror element under the pointer. Then, as assistive
  technology and the keyboard would: a press, a toggle, a segment and a row
  chosen by DOM clicks on the mirror; focus moved by `focus()` and lib/ui's
  following it, and lib/ui's focus moved by Tab with the DOM's following;
  keys reaching the program while a mirror element has the DOM's focus;
  text typed into a field's <input>, inserted without keys, replaced as a
  whole; a secure field an <input type=password>; an editor a <textarea>
  typed into on two lines; what was announced in the live region. A run
  without the mirror (`&mirror=0`) still takes a pointer's click. The cost
  (first frames and 30 Tab presses with and without the mirror) is written
  to the file MYLA_MIRROR_MEASUREMENTS names, if set.

What a screen reader *says* is not tested here (none runs in CI): that is
MYLA-1592's check."""
from __future__ import annotations

import json
import os
import re
import shutil
import socket
import subprocess
import tempfile
import time
import unittest

from ._native import CAN_BUILD_NATIVE, SKIP_REASON
from ._tools import STDLIB_ROOT, selfhost_tool
from .test_wasm import HAVE_WASM, NODE, WASM_SKIP, build_wasm, under_the_runner
from .test_window_page import _have_playwright

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))
_DATA = os.path.join(_REPO, "tests", "burn", "data")
PAGE_FILES = ("window.html", "window_host.mjs", "canvas.mjs", "mirror.mjs", "wasi.mjs", "mem_fs.mjs")
# the programs: the website's demos (website/scripts/prepare.mjs) and the
# kinds of elements
PROGRAMS = {"counter": "examples/ui_counter.my", "settings": "examples/ui_settings.my", "todo": "examples/ui_todo.my",
            "kinds": "tests/burn/data/mirror_kinds.my"}
ANNOUNCE = "myla-ui-automation: "

# lib/ui's role (the automation protocol's `kind`) -> the ARIA role of its
# mirror element, as Chromium reports it (None: a generic element)
ARIA = {"Group": None, "Text": None, "Image": "image", "Shape": None, "Button": "button", "Toggle": "checkbox",
        "TextField": "textbox", "TextArea": "textbox", "Slider": "slider", "Separator": "separator",
        "Stepper": "spinbutton", "Picker": "radiogroup", "Progress": "progressbar", "Link": "link",
        "ScrollView": None, "List": "list", "Row": "listitem", "Menu": "menu", "MenuItem": "menuitem",
        "Dialog": "dialog", "Tooltip": "tooltip", "Tab": "tab", "TabList": "tablist"}


def bits(text: str, fun: str) -> dict[str, int]:
    """The arms `Name => n` of the function `fun` in `text`."""
    body = text[text.index(f"pub fun {fun}("):]
    body = body[:body.index("\n}\n")]
    return {m.group(1): int(m.group(2)) for m in re.finditer(r"^\s+(\w+) => (\d+)$", body, re.M)}


class Bits(unittest.TestCase):
    def test_the_host_s_tables_are_lib_ui_s(self) -> None:
        with open(os.path.join(_REPO, "lib", "ui", "view.my"), encoding="utf-8") as fh:
            view = fh.read()
        with open(os.path.join(_REPO, "tools", "wasm", "mirror.mjs"), encoding="utf-8") as fh:
            js = fh.read()
        table = lambda name: {m.group(1).strip('"'): int(m.group(2)) for m in
                              re.finditer(r'("?[\w-]+"?): (\d+)', js[js.index(f"export const {name} = {{"):].split("};")[0])}
        states = bits(view, "state_bit")
        self.assertEqual(len(states), 18)
        self.assertEqual(table("STATE"), states)
        names = dict(re.findall(r"^\s+(\w+) => \"([\w-]+)\"$", view[view.index("pub fun action_name("):].split("\n}\n")[0], re.M))
        self.assertEqual(table("ACTION"), {names[k]: v for k, v in bits(view, "action_bit").items()})


def build_native(src: str, out: str) -> None:
    p = subprocess.run([selfhost_tool("main"), "build", src, "--stdlib", STDLIB_ROOT, "-o", out], cwd=_REPO,
                       capture_output=True, text=True, timeout=1800)
    assert p.returncode == 0, p.stderr[-3000:]


def automation_tree(binary: str, size: tuple[int, int] | None = None) -> dict:
    """The program's window as the automation protocol gives it (`hello`'s
    window and `tree`'s nodes), run natively with its window headless,
    where the examples' test font isn't (as on a page: the font the tools
    carry). With `size` (its points), at scale 2 as a page's at a device
    scale factor of 2 is (a headless window is the size asked for in
    pixels: a resize to twice that first)."""
    with tempfile.TemporaryDirectory() as cwd:
        env = dict(os.environ, MYLA_WINDOW="headless", MYLA_UI_AUTOMATION="127.0.0.1:0")
        env.pop("MYLA_WINDOW_SCALE", None)
        env.pop("MYLA_WINDOW_EVENTS", None)
        if size is not None:
            events = os.path.join(cwd, "events.txt")
            with open(events, "w", encoding="utf-8") as fh:
                fh.write(f"resize {2 * size[0]} {2 * size[1]} 2\n")
            env.update(MYLA_WINDOW_SCALE="2", MYLA_WINDOW_EVENTS=events)
        proc = subprocess.Popen([binary, "show"], cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True, env=env)
        try:
            line = proc.stderr.readline().strip()
            assert line.startswith(ANNOUNCE + "listening on "), line
            host, port = line[len(ANNOUNCE + "listening on "):].rsplit(":", 1)
            with socket.create_connection((host, int(port)), timeout=60) as sock:
                f = sock.makefile("rw", encoding="utf-8", newline="\n")

                def ask(obj: dict) -> dict:
                    f.write(json.dumps(obj) + "\n")
                    f.flush()
                    return json.loads(f.readline())

                window = ask({"hello": {"protocol": 2}})["hello"]["windows"][0]
                # the server answers from the first frame on, which on a loaded
                # machine comes before the resize
                end = time.monotonic() + 60
                while size is not None and (window["width"], window["height"]) != size and time.monotonic() < end:
                    time.sleep(0.02)
                    window = ask({"hello": {"protocol": 2}})["hello"]["windows"][0]
                nodes = ask({"tree": True})["tree"]["nodes"]
                ask({"close": True})
            proc.communicate(timeout=60)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate()
    return {"window": window, "nodes": nodes}


def by_eid(xs: list[dict]) -> dict[int, dict]:
    return {x["eid"]: x for x in xs}


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(HAVE_WASM, WASM_SKIP)
class Wire(unittest.TestCase):
    def test_the_tree_sent_is_the_semantic_tree(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wasm = os.path.join(tmp, "kinds.wasm")
            build_wasm(PROGRAMS["kinds"], wasm)
            native = os.path.join(tmp, "kinds")
            build_native(PROGRAMS["kinds"], native)
            events = os.path.join(tmp, "events.json")
            with open(events, "w", encoding="utf-8") as fh:
                json.dump([[0], [8, 0, 0, 0]], fh)
            model = os.path.join(tmp, "mirror.json")
            env = {k: v for k, v in os.environ.items() if not k.startswith(("MYLA_WINDOW", "MYLA_CANVAS"))}
            p = subprocess.run([*NODE, under_the_runner(wasm)], capture_output=True, text=True, timeout=300, cwd=tmp,
                               env={**env, "MYLA_CANVAS_EVENTS": events, "MYLA_CANVAS_MIRROR": model})
            self.assertEqual(p.returncode, 0, p.stderr)
            with open(model, encoding="utf-8") as fh:
                got = json.load(fh)
            want = automation_tree(native)
        self.assertEqual(got["title"], "Kinds")
        self.assertEqual(got["size"], [360, 640])
        # the first message is the whole tree
        self.assertTrue(json.loads(got["messages"][0])["whole"])
        flat: list[dict] = []

        def walk(ns: list[dict]) -> None:
            for n in ns:
                flat.append(n)
                walk(n["children"])
        walk(got["tree"])
        self.assertEqual([(n["e"], n["p"]) for n in flat], [(n["eid"], n["parent"]) for n in want["nodes"]])
        for n, w in zip(flat, want["nodes"]):
            with self.subTest(eid=n["e"]):
                self.assertEqual(n["r"], w["kind"].lower())
                self.assertEqual(n.get("n", ""), w["label"])
                self.assertEqual(n.get("v", ""), w["value"])
                self.assertEqual(n["b"], [w["x"], w["y"], w["w"], w["h"]])
                self.assertEqual(n.get("l", 0), w.get("level", 0))
                self.assertEqual((n.get("i", 0), n.get("c", 0)), (w.get("index", 0), w.get("count", 0)))


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(HAVE_WASM, WASM_SKIP)
@unittest.skipUnless(_have_playwright(), "the browser test needs Node's playwright with its Chromium")
class InBrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory()
        tmp = cls.tmp.name
        for f in PAGE_FILES:
            shutil.copy(os.path.join(_REPO, "tools", "wasm", f), tmp)
        cls.trees: dict[str, dict] = {}
        runs = []
        for name, src in PROGRAMS.items():
            build_wasm(src, os.path.join(tmp, f"{name}.wasm"))
            native = os.path.join(tmp, name)
            build_native(src, native)
            one = automation_tree(native)
            w = one["window"]
            cls.trees[f"{name}@1"] = one
            cls.trees[f"{name}@2"] = automation_tree(native, (w["width"], w["height"]))
            for scale in (1, 2):
                runs.append({"name": name, "wasm": f"{name}.wasm", "scale": scale})
        with open(os.path.join(tmp, "plan.json"), "w", encoding="utf-8") as fh:
            json.dump({"runs": runs}, fh)
        p = subprocess.run(["node", os.path.join(_DATA, "mirror_browser.js"), tmp], capture_output=True, text=True,
                           timeout=1200)
        assert p.returncode == 0, p.stderr[-3000:]
        cls.got = json.loads(p.stdout)
        path = os.environ.get("MYLA_MIRROR_MEASUREMENTS", "")
        if path and "cost" in cls.got:
            with open(path, "w", encoding="utf-8") as fh:
                json.dump({"browser": cls.got["version"], **cls.got["cost"]}, fh, indent=1)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp.cleanup()

    def setUp(self) -> None:
        self.assertNotIn("failure", self.got, self.got.get("failure"))

    def test_the_page_s_tree_is_the_program_s(self) -> None:
        for key, tree in self.trees.items():
            run = self.got["runs"][key]
            with self.subTest(run=key):
                self.assertEqual(run["errors"], [])
                if key.startswith("todo"):
                    # its rows are drag sources without a name (MYLA-1687)
                    self.assertEqual([(n["payload"], n["label"]) for n in tree["nodes"] if "payload" in n], [("1", ""), ("2", "")])
                dom = by_eid(run["dom"]["elements"])
                ax = by_eid([n for n in run["ax"]["nodes"] if not n["ignored"] or n["role"] in (None, "generic", "none")])
                self.assertEqual(run["dom"]["canvasHidden"], "true")
                self.assertFalse(run["ax"]["canvasInTree"])
                self.assertEqual(run["dom"]["root"], {"role": "region", "label": tree["window"]["title"], "lang": "en-GB"})
                self.assertEqual(run["ax"]["region"], tree["window"]["title"])
                self.assertEqual(sorted(dom), sorted(n["eid"] for n in tree["nodes"]))
                for n in tree["nodes"]:
                    self.element(key, n, dom[n["eid"]], ax.get(n["eid"]), run["dom"]["scale"])

    def element(self, key: str, n: dict, el: dict, ax: dict | None, scale: float) -> None:
        where = f"{key}: element {n['eid']} ({n['kind']} {n['label']!r})"
        # in its parent's element; what is inside a field or an editor
        # (whose elements take no children) in the nearest one around it
        nodes = by_eid(self.trees[key]["nodes"])
        parent = n["parent"]
        while parent in nodes and nodes[parent]["kind"] in ("TextField", "TextArea"):
            parent = nodes[parent]["parent"]
        self.assertEqual(el["parent"], parent, where)
        self.assertEqual(el["pointer"], "none", where)
        self.assertEqual(el["opacity"], "0", where)
        # its box over the canvas, in device pixels, within one
        want = [v * scale for v in (n["x"], n["y"], n["w"], n["h"])]
        for got, w in zip(el["box"], want):
            self.assertLessEqual(abs(got - w), 1.0, f"{where}: box {el['box']} for {want}")
        if n["w"] > 0 and n["h"] > 0:
            self.assertIn(el["hit"], ("canvas", None), f"{where}: the pointer finds a mirror element")
        self.assertEqual(el["attrs"].get("lang", ""), "de-CH" if n["id"] == "greeting" else "", where)
        self.assertEqual(n.get("lang", ""), el["attrs"].get("lang", ""), where)
        states = set(n["states"])
        role = ARIA[n["kind"]]
        if n["kind"] == "Text" and n.get("level", 0) > 0:
            role = "heading"
        if n["kind"] == "Row" and "select" in n["actions"]:
            role = "option"
        if n["kind"] == "List" and any("select" in m["actions"] for m in self.trees[key]["nodes"] if m["parent"] == n["eid"]):
            role = "listbox"
        if "press" in n["actions"] and n["kind"] in ("Text", "Group", "Shape", "Image"):
            role = "radio" if self.in_picker(key, n) else "button"
        if n["kind"] == "Group" and n["label"]:
            role = "group"
        if n.get("payload") and ax is not None:
            # what a row carries when dragged is an id, not a name (MYLA-1687)
            self.assertNotEqual(ax["name"], n["payload"], where)
        if role is None:
            if n["kind"] == "Text":
                self.assertEqual(el["text"], n["label"] or n["value"], where)
            if n["kind"] == "Shape":
                self.assertEqual(el["attrs"].get("aria-hidden"), "true", where)
            return
        self.assertIsNotNone(ax, where)
        self.assertEqual(ax["role"], role, where)
        if n["kind"] not in ("Row", "List", "Group") or n["label"]:
            name = n["label"]
            self.assertEqual(ax["name"], name, where)
        p = ax["props"]
        self.assertEqual(p.get("disabled", False), "disabled" in states, where)
        if role == "checkbox":
            self.assertEqual(p.get("checked"), "true" if "checked" in states else "false", where)
        if role in ("tab", "option", "treeitem"):
            self.assertEqual(p.get("selected", False), "selected" in states, where)
        if "expandable" in states:
            self.assertEqual(p.get("expanded"), "expanded" in states, where)
        if role == "heading":
            self.assertEqual(p.get("level"), n["level"], where)
        if "focusable" in states:
            self.assertTrue(p.get("focusable"), where)
        if n["kind"] in ("TextField", "TextArea"):
            self.assertEqual(el["tag"], "input" if n["kind"] == "TextField" else "textarea", where)
            self.assertEqual(el["type"], "password" if "secure" in states else ("text" if n["kind"] == "TextField" else "textarea"), where)
            self.assertEqual(el["value"], n["value"], where)
            self.assertEqual(p.get("multiline"), n["kind"] == "TextArea", where)
        if "range" in n and "busy" not in states:
            r = n["range"]
            self.assertEqual((p.get("valuemin"), p.get("valuemax"), ax["value"]), (r["min"], r["max"], r["now"]), where)
        if "busy" in states:
            self.assertEqual(p.get("busy"), 1, where)
        if n.get("count", 0) > 0:
            self.assertEqual((el["attrs"].get("aria-posinset"), el["attrs"].get("aria-setsize")),
                             (str(n["index"]), str(n["count"])), where)
        if n.get("hint"):
            self.assertEqual(ax["description"], n["hint"], where)

    def in_picker(self, key: str, n: dict) -> bool:
        nodes = by_eid(self.trees[key]["nodes"])
        p = nodes.get(n["parent"])
        while p is not None:
            if p["kind"] == "Picker":
                return True
            p = nodes.get(p["parent"])
        return False

    def test_the_counter_through_the_mirror_and_the_keyboard(self) -> None:
        c = self.got["scenes"]["counter"]
        self.assertEqual(c["pressed"], "1")          # "+" pressed by a DOM click on its element
        self.assertTrue(c["canvasChanged"])
        # a screen reader's focus on "-": lib/ui's focus there, the DOM's kept
        self.assertEqual(c["focusMinus"], {"program": 4, "dom": 4, "inMirror": True})
        self.assertEqual(c["enter"], "0")            # Enter on it pressed it: keys reach the program
        self.assertEqual(c["tab"], {"program": 6, "dom": 6, "inMirror": True})
        self.assertEqual(c["pointer"], "1")          # a real pointer click on "+" still reaches the canvas

    def test_the_settings_form_s_toggle_and_field(self) -> None:
        s = self.got["scenes"]["settings"]
        self.assertEqual(s["darkChecked"], "true")
        self.assertLess(s["darkPixel"], 150)         # the dark theme drawn
        self.assertEqual((s["typed"]["value"], s["typed"]["start"], s["typed"]["end"]), ("Zoë", 3, 3))
        self.assertTrue(s["typed"]["focus"]["inMirror"])
        self.assertEqual(s["typed"]["focus"]["program"], s["typed"]["focus"]["dom"])
        # shift+Home: the program's selection, anchor after the caret, as the input's
        self.assertEqual(s["selected"], {"start": 0, "end": 3, "dir": "backward", "k": [3, 0]})
        self.assertEqual(s["inserted"], "Zoë Ada")
        self.assertEqual(s["replaced"], "Grace")
        self.assertEqual(s["afterTab"]["program"], s["afterTab"]["dom"])
        self.assertTrue(s["afterTab"]["inMirror"])

    def test_the_to_do_list_typed_into_and_checked(self) -> None:
        t = self.got["scenes"]["todo"]
        self.assertEqual(t["rows"], [["Buy pears", "true"], ["Write the UI guide", "false"], ["Tea", "false"]])
        self.assertEqual(t["left"], ["To do", "1 left"])
        self.assertEqual(t["draft"], "")
        # Enter on a row's Remove: the row and its button gone, the window
        # kept the keyboard (no focus record) and the DOM's focus is in the
        # mirror, on lib/ui's
        r = t["removed"]
        self.assertTrue(r["hasFocus"])
        self.assertEqual(r["focusRecords"], [])
        self.assertTrue(r["focus"]["inMirror"])

    def test_every_kind_of_element(self) -> None:
        k = self.got["scenes"]["kinds"]
        # `cx.announce` and the live text both said, each a line of the live region
        self.assertEqual(k["said"], [["Saved", "polite"], ["1 saved", "polite"]])
        self.assertEqual(k["polite"], ["Saved", "1 saved"])
        self.assertEqual(k["radios"], [["S", "false"], ["M", "false"], ["L", "true"]])
        self.assertEqual(k["rowB"], "true")
        self.assertEqual(k["secret"], {"type": "password", "value": "•••"})
        self.assertEqual(k["notes"], {"value": "one\ntwo", "start": 7})
        self.assertEqual(k["slider"], ["2", "2.5"])

    def test_without_the_mirror(self) -> None:
        p = self.got["plain"]
        self.assertEqual(p, {"mirror": False, "textarea": True, "changed": True, "hidden": None, "errors": []})


if __name__ == "__main__":
    unittest.main()
