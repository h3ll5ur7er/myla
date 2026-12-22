"""A client of the AT-SPI2 accessibility bus through libatspi, the library
Orca uses (MYLA-1587): `tests/burn/test_atspi.py` runs it with a Python that
has GObject introspection's `Atspi` (the system's: `python3-gi` and
`gir1.2-atspi-2.0`), on the private bus `AT_SPI_BUS_ADDRESS` names.

It reads one command a line on stdin and answers each with one JSON line:

- `walk APP`: the application APP's tree (each element's depth, role, name,
  states, interfaces, its index in its parent, its locale and its box in
  window coordinates);
- `do ROLE NAME I`: the element's action I done (`Action.DoAction`);
- `set_text ROLE|NAME|TEXT`, `insert ROLE|NAME|POS|TEXT`: through
  `EditableText`;
- `text ROLE NAME`: its text, character count, caret, the word at 1;
- `value ROLE NAME`: its `Value`;
- `focus ROLE NAME`: `Component.GrabFocus`;
- `listen`: event listeners registered (through the registry);
- `events MS`: the events that came within MS milliseconds (or as soon as
  one of the types in the rest of the line came), each with its source's
  role and name.

Element names may contain spaces: ROLE and NAME are separated by `|`
(`push button|Add`).
"""
from __future__ import annotations

import json
import sys
import time

import gi

gi.require_version("Atspi", "2.0")
from gi.repository import Atspi, GLib  # noqa: E402

APP: list = []
EVENTS: list[dict] = []
LISTENERS: list = []
TYPES = ("object:state-changed", "object:children-changed", "object:property-change", "object:text-changed",
         "object:text-caret-moved", "object:announcement", "focus:", "window:activate", "window:deactivate",
         "window:create")


def states(a) -> list[str]:
    return sorted(Atspi.StateType(s).value_nick for s in a.get_state_set().get_states())


def app_named(name: str):
    desktop = Atspi.get_desktop(0)
    for i in range(desktop.get_child_count()):
        c = desktop.get_child_at_index(i)
        if c is not None and c.get_name() == name:
            return c
    return None


def walk(a, depth: int, out: list) -> None:
    a.clear_cache()
    entry = {"depth": depth, "role": a.get_role_name(), "name": a.get_name(), "states": states(a),
             "interfaces": sorted(a.get_interfaces()), "index": a.get_index_in_parent(),
             "locale": a.get_object_locale()}
    if "Component" in entry["interfaces"]:
        e = a.get_extents(Atspi.CoordType.WINDOW)
        entry["box"] = [e.x, e.y, e.width, e.height]
    out.append(entry)
    for i in range(a.get_child_count()):
        walk(a.get_child_at_index(i), depth + 1, out)


def find(a, role: str, name: str):
    a.clear_cache()
    if a.get_role_name() == role and a.get_name() == name:
        return a
    for i in range(a.get_child_count()):
        hit = find(a.get_child_at_index(i), role, name)
        if hit is not None:
            return hit
    return None


def target(rest: str):
    role, name = rest.split("|", 1)
    hit = find(APP[0], role, name)
    if hit is None:
        raise LookupError(f"no {role} named {name!r}")
    return hit


def on_event(e) -> None:
    src = e.source
    try:
        role, name = src.get_role_name(), src.get_name()
    except Exception:  # noqa: BLE001 - an element gone since
        role, name = "?", "?"
    data = e.any_data
    EVENTS.append({"type": e.type, "role": role, "name": name, "detail1": e.detail1, "detail2": e.detail2,
                   "data": data if isinstance(data, (str, int, float)) else None})


def pump(ms: int, until: tuple[str, ...]) -> None:
    ctx = GLib.MainContext.default()
    end = time.monotonic() + ms / 1000
    while time.monotonic() < end:
        while ctx.pending():
            ctx.iteration(False)
        if until and any(e["type"].startswith(until) for e in EVENTS):
            # a little longer for the rest of the burst
            end = min(end, time.monotonic() + 0.2)
            until = ()
        time.sleep(0.01)


def answer(line: str) -> object:
    cmd, _, rest = line.partition(" ")
    if cmd == "walk":
        # the application, once it has registered (20 s at most: under qemu
        # that takes a while)
        app = app_named(rest)
        end = time.monotonic() + 20
        while app is None and time.monotonic() < end:
            pump(100, ())
            app = app_named(rest)
        if app is None:
            names = [Atspi.get_desktop(0).get_child_at_index(i).get_name()
                     for i in range(Atspi.get_desktop(0).get_child_count())]
            return {"error": f"no application {rest!r} among {names}"}
        APP[:] = [app]
        out: list = []
        walk(app, 0, out)
        return out
    if cmd == "do":
        what, i = rest.rsplit(" ", 1)
        return target(what).do_action(int(i))
    if cmd == "set_text":
        role, name, text = rest.split("|", 2)
        return target(f"{role}|{name}").set_text_contents(text)
    if cmd == "insert":
        role, name, pos, text = rest.split("|", 3)
        return target(f"{role}|{name}").insert_text(int(pos), text, len(text))
    if cmd == "text":
        a = target(rest)
        n = Atspi.Text.get_character_count(a)
        word = Atspi.Text.get_string_at_offset(a, 1, Atspi.TextGranularity.WORD)
        return {"text": Atspi.Text.get_text(a, 0, -1), "count": n, "caret": Atspi.Text.get_caret_offset(a),
                "word_at_1": [word.content, word.start_offset, word.end_offset]}
    if cmd == "value":
        a = target(rest)
        return {"min": Atspi.Value.get_minimum_value(a), "max": Atspi.Value.get_maximum_value(a),
                "now": Atspi.Value.get_current_value(a), "step": Atspi.Value.get_minimum_increment(a)}
    if cmd == "focus":
        return target(rest).grab_focus()
    if cmd == "listen":
        listener = Atspi.EventListener.new(on_event)
        for t in TYPES:
            listener.register(t)
        LISTENERS.append(listener)
        return True
    if cmd == "events":
        ms, _, until = rest.partition(" ")
        pump(int(ms), tuple(until.split()) if until else ())
        got = list(EVENTS)
        EVENTS.clear()
        return got
    return {"error": f"no command {cmd!r}"}


def main() -> None:
    Atspi.init()
    print(json.dumps({"ready": True}), flush=True)
    for line in sys.stdin:
        line = line.rstrip("\n")
        if not line:
            continue
        try:
            out = answer(line)
        except Exception as e:  # noqa: BLE001 - the test reads why
            out = {"error": f"{type(e).__name__}: {e}"}
        print(json.dumps(out), flush=True)


if __name__ == "__main__":
    main()
