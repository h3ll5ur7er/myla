// tools/wasm/mirror.mjs — the page's accessibility mirror over a window's
// canvas (MYLA-1588, MYLA-1589, D455).
//
// A <canvas> has no accessibility tree: what a program draws on it doesn't
// exist for a screen reader. So the page keeps a mirror: one invisible
// element per element of lib/ui's semantic tree (ui/mirror.my sends it,
// through `myla_window.access`), with its ARIA role, name, description,
// states, value and range, heading level and place in its set, absolutely
// positioned over the canvas in the element's box (touch exploration and
// magnifiers find it there), `opacity: 0` (which keeps it in the tree, where
// `display: none` and `visibility: hidden` wouldn't) and `pointer-events:
// none` (the canvas keeps the pointer); the canvas itself `aria-hidden`.
// The browser bridges the mirror to the system's interface (UIA, AT-SPI,
// NSAccessibility), so one bridge serves every screen reader.
//
// - `MirrorModel` is the state alone, no DOM: what the program's messages
//   say (the elements by number, their order, the focus, the size, the
//   title, what was said). Under Node the fake canvas keeps one
//   (canvas.mjs); `PageMirror` renders one into the page.
// - Keyboard focus follows lib/ui's: the focused element's mirror element
//   has DOM focus while the window has the keyboard (the stage's keys are
//   taken from the mirror, window_host.mjs). A screen reader moving focus to
//   a mirror element, clicking one (its "activate"), and text typed or set
//   in a field's <input> come back to the program as actions by element
//   number (`takeActions`, ui/mirror.my's `parse_actions`), never as a
//   pointer's events.
// - Text fields are <input>s (`type=password` when secure) and editors
//   <textarea>s, kept to the program's text and selection; the program owns
//   both (see `PageMirror.input`).
// - Two live regions, polite and assertive, say what the program announces
//   (`cx.announce`, `.live` views).
//
// The message's members: ui/mirror.my's header.

// lib/ui's `state_bit`s and `action_bit`s (ui/view.my; test_window_mirror.py
// holds them to it)
export const STATE = {
  Disabled: 1, Focused: 2, Pressed: 4, Hovered: 8, Focusable: 16, Checked: 32, Mixed: 64, Selected: 128,
  Expandable: 256, Expanded: 512, Editable: 1024, ReadOnly: 2048, MultiLine: 4096, Secure: 8192, Modal: 16384,
  Busy: 32768, Draggable: 65536, Dragging: 131072,
};
export const ACTION = {
  "press": 1, "toggle": 2, "increment": 4, "decrement": 8, "expand": 16, "collapse": 32, "show-menu": 64,
  "scroll-into-view": 128, "set-value": 256, "set-text": 512, "focus": 1024, "select": 2048,
};

// An action as the program reads it: `<eid> <name> <bytes>:<text>\n`.
const encoder = new TextEncoder();
export function actionLine(eid, name, text = "") {
  return `${eid} ${name} ${encoder.encode(text).length}:${text}\n`;
}

// What a click on an element (a screen reader's "activate") does: the
// first of its actions that fits.
export function clickAction(d) {
  const a = d.a ?? 0;
  if (a & ACTION.toggle) return "toggle";
  if (a & ACTION.press) return "press";
  if (a & ACTION.select) return "select";
  if (a & ACTION.expand) return "expand";
  if (a & ACTION.collapse) return "collapse";
  if (a & ACTION.focus) return "focus";
  return null;
}

// The program's messages applied to a model of the mirror.
export class MirrorModel {
  constructor() {
    this.nodes = new Map();   // eid -> the element's members (ui/mirror.my's)
    this.order = [];
    this.focus = 0;
    this.size = [0, 0];
    this.title = "";
    this.lang = "";
    this.said = [];
    this.messages = 0;
  }

  // The message `m` (parsed) applied: what changed, `{ touched: Set of
  // eids, structure: elements came or went, focus, said: [[text, how]] }`.
  apply(m) {
    this.messages++;
    const touched = new Set();
    let structure = false;
    if (m.whole) {
      this.nodes.clear();
      structure = true;
    }
    if (m.title !== undefined) this.title = m.title;
    if (m.lang !== undefined) this.lang = m.lang;
    if (m.size) this.size = m.size;
    for (const e of m.gone ?? []) {
      if (this.nodes.delete(e)) structure = true;
    }
    for (const d of m.add ?? []) {
      this.nodes.set(d.e, d);
      touched.add(d.e);
      structure = true;
    }
    for (const s of m.set ?? []) {
      const d = this.nodes.get(s.e);
      if (!d) continue;
      for (const [k, v] of Object.entries(s)) {
        if (v === null) delete d[k];
        else d[k] = v;
      }
      touched.add(s.e);
    }
    if (m.order) this.order = m.order;
    const focusMoved = m.focus !== undefined && m.focus !== this.focus;
    if (m.focus !== undefined) this.focus = m.focus;
    for (const s of m.said ?? []) this.said.push(s);
    return { touched, structure, focus: focusMoved || !!m.whole, said: m.said ?? [] };
  }

  // The tree as nested objects, for tests: `{ eid, role, name, children }`.
  tree() {
    const kids = new Map();
    for (const e of this.order) {
      const d = this.nodes.get(e);
      if (!d) continue;
      if (!kids.has(d.p)) kids.set(d.p, []);
      kids.get(d.p).push(d);
    }
    const walk = (p) => (kids.get(p) ?? []).map((d) => ({ ...d, children: walk(d.e) }));
    return walk(0);
  }
}

// The ARIA role of the element `d` (null: none, a generic element), its
// parent's `parent`, `kind` the role its list takes and `picker` the
// picker it is in, if any. What can be pressed is a button whatever it
// looks like (a tappable text, a stepper's minus), a picker's segment a
// radio button.
export function ariaRole(d, parent, kind, picker = null) {
  const pressable = ((d.a ?? 0) & ACTION.press) !== 0;
  if (pressable && picker) return "radio";
  if (pressable && (d.r === "text" || d.r === "group" || d.r === "shape" || d.r === "image")) return "button";
  switch (d.r) {
    case "group": return d.n ? "group" : null;
    case "text": return d.l > 0 ? "heading" : null;
    case "image": return "img";
    case "button": return "button";
    case "toggle": return "checkbox";
    case "slider": return "slider";
    case "stepper": return "spinbutton";
    case "picker": return "radiogroup";
    case "progress": return "progressbar";
    case "link": return "link";
    case "list": return kind ?? "list";
    case "row": return parent && parent.r === "list" ? ({ listbox: "option", tree: "treeitem" })[kind] ?? "listitem" : "listitem";
    case "menu": return "menu";
    case "menuitem": return (d.s ?? 0) & (STATE.Checked | STATE.Mixed) ? "menuitemcheckbox" : "menuitem";
    case "dialog": return "dialog";
    case "tooltip": return "tooltip";
    case "tab": return "tab";
    case "tablist": return "tablist";
    case "separator": return "separator";
    default: return null;   // scrollview, shape, textfield and textarea (their elements' own)
  }
}

// The role a list takes from its rows: a tree when they have levels, a
// listbox when they can be selected, else a list.
export function listKind(rows) {
  if (rows.some((r) => (r.l ?? 0) > 0)) return "tree";
  if (rows.some((r) => (r.a ?? 0) & ACTION.select)) return "listbox";
  return "list";
}

// A count of code points as one of UTF-16 units, in `s`.
export function utf16At(s, cps) {
  let units = 0;
  let n = 0;
  for (const ch of s) {
    if (n >= cps) break;
    units += ch.length;
    n++;
  }
  return units;
}

const HIDDEN_STYLE = {
  position: "absolute", opacity: "0", pointerEvents: "none", overflow: "clip", margin: "0", padding: "0",
  border: "0", outline: "none", boxSizing: "border-box", background: "transparent", color: "transparent",
  whiteSpace: "pre", font: "12px sans-serif", resize: "none", zIndex: "0",
};

// The mirror in a page, over `canvas`, for the host `host` (window_host.mjs's
// PageCanvas: `push`, `typed`, `hasFocus`).
export class PageMirror {
  constructor(host, canvas) {
    this.host = host;
    this.canvas = canvas;
    this.model = new MirrorModel();
    this.els = new Map();       // eid -> element
    this.actions = [];
    this.waiters = [];
    this.selfFocus = false;
    this.composing = false;
    this.cleanups = [];
    this.placed = new Map();    // eid -> the CSS box last set, "l,t,w,h"
    this.expected = new WeakMap(); // a field's element -> where the program's selection is, UTF-16
    const root = document.createElement("div");
    root.dataset.mylaMirror = "";
    root.setAttribute("role", "region");
    root.setAttribute("aria-label", "window");
    root.tabIndex = 0;
    Object.assign(root.style, HIDDEN_STYLE, { left: "0", top: "0", width: "0", height: "0" });
    this.root = root;
    this.polite = this.liveRegion("polite");
    this.assertive = this.liveRegion("assertive");
    canvas.insertAdjacentElement("afterend", root);
    canvas.setAttribute("aria-hidden", "true");
    this.cleanups.push(() => root.remove());
    const on = (type, f) => {
      root.addEventListener(type, f);
      this.cleanups.push(() => root.removeEventListener(type, f));
    };
    on("click", (e) => this.clicked(e));
    on("focusin", (e) => this.focused(e));
    on("compositionstart", () => { this.composing = true; });
    on("compositionend", (e) => {
      this.composing = false;
      this.host.typed(e.data || "");
      // what the input method left is the browser's until the program's
      // text comes; the next edit is measured from it
      const el = this.element(e.target);
      if (el && el.tagName !== "DIV") {
        el.dataset.value = el.value;
        this.expected.set(el, [el.selectionEnd, el.selectionEnd]);
      }
    });
    on("input", (e) => this.input(e));
  }

  liveRegion(how) {
    const r = document.createElement("div");
    r.setAttribute("aria-live", how);
    r.setAttribute("aria-relevant", "additions");
    r.dataset.mylaLive = how;
    Object.assign(r.style, { position: "absolute", left: "0", top: "0", width: "1px", height: "1px", overflow: "clip" });
    this.root.append(r);
    return r;
  }

  // ---- the program's side ----------------------------------------------------

  // A message from the program (JSON text) applied to the page.
  apply(text) {
    const m = JSON.parse(text);
    if (m.whole) {
      for (const el of this.els.values()) this.drop(el);
      this.els.clear();
      this.placed.clear();
    }
    for (const e of m.gone ?? []) {
      const el = this.els.get(e);
      if (el) {
        this.drop(el);
        this.els.delete(e);
        this.placed.delete(e);
      }
    }
    const ch = this.model.apply(m);
    if (m.title !== undefined) this.root.setAttribute("aria-label", m.title || "window");
    // the window's language (what a screen reader pronounces it in; the page
    // around it may be in another), the live regions' too, inside the root
    if (m.lang !== undefined) this.set(this.root, "lang", m.lang || null);
    for (const d of m.add ?? []) {
      const old = this.els.get(d.e);
      if (old) this.drop(old);
      this.els.set(d.e, this.make(d));
    }
    if (ch.structure) this.arrange();
    // what to draw again: what changed, and what takes its role or state
    // from what changed (a list's rows, a picker's segments)
    const again = new Set(ch.touched);
    for (const e of ch.touched) {
      const d = this.model.nodes.get(e);
      if (!d) continue;
      const p = this.model.nodes.get(d.p);
      if (p && (p.r === "list" || p.r === "picker")) again.add(p.e);
    }
    if (ch.structure) {
      for (const d of this.model.nodes.values()) if (d.r === "list" || d.r === "picker") again.add(d.e);
    }
    for (const e of [...again]) {
      const d = this.model.nodes.get(e);
      if (d && d.r === "list") for (const k of this.childrenOf(e)) again.add(k.e);
      if (d && d.r === "picker") {
        for (const k of this.model.nodes.values()) if (this.pickerOf(k) === d) again.add(k.e);
      }
    }
    for (const e of again) this.render(e);
    this.layout();
    if (ch.focus) this.follow();
    else this.resync();
    for (const [text, how] of ch.said) this.say(text, how);
  }

  // The element `el` taken out of the page. Where it has the DOM's focus,
  // the root takes it first: focus lost to the document would be the
  // window's lost (a key press removing the row it focused), and the root
  // gives it to lib/ui's next focus once the update is applied.
  drop(el) {
    this.rescue(el);
    el.remove();
  }

  rescue(el) {
    const a = document.activeElement;
    if (a && a !== this.root && el.contains(a)) {
      this.focusEl(this.root);
      return true;
    }
    return false;
  }

  // The picker the element `d` is in, if any.
  pickerOf(d) {
    for (let p = this.model.nodes.get(d.p); p; p = this.model.nodes.get(p.p)) {
      if (p.r === "picker") return p;
    }
    return null;
  }

  childrenOf(eid) {
    return this.model.order.map((e) => this.model.nodes.get(e)).filter((d) => d && d.p === eid);
  }

  // A new element for `d`: an <input> for a field, a <textarea> for an
  // editor, else a <div>.
  make(d) {
    const tag = d.r === "textfield" ? "input" : d.r === "textarea" ? "textarea" : "div";
    const el = document.createElement(tag);
    el.dataset.eid = String(d.e);
    Object.assign(el.style, HIDDEN_STYLE, { opacity: "", pointerEvents: "" });
    if (tag !== "div") {
      el.setAttribute("autocomplete", "off");
      el.setAttribute("autocapitalize", "off");
      el.setAttribute("spellcheck", "false");
      el.tabIndex = -1;
    }
    return el;
  }

  // The element `d`'s element goes in, and the element of the program's
  // that is: its parent's, or, inside a field's or an editor's (which take
  // no children), the nearest element around that does; the root's at the
  // top (null).
  containerOf(d) {
    for (let p = this.model.nodes.get(d.p); p; p = this.model.nodes.get(p.p)) {
      const el = this.els.get(p.e);
      if (el && el.tagName === "DIV") return [el, p];
    }
    return [this.root, null];
  }

  // Each element in its container, in the program's order, moving only
  // those out of place (moving the focused one would lose the focus).
  arrange() {
    const at = new Map();
    for (const e of this.model.order) {
      const d = this.model.nodes.get(e);
      const el = this.els.get(e);
      if (!d || !el) continue;
      const [parent] = this.containerOf(d);
      const k = at.get(parent) ?? 0;
      const want = parent.children[k];
      if (want !== el) {
        const had = this.rescue(el);
        parent.insertBefore(el, want ?? (parent === this.root ? this.polite : null));
        if (had) this.focusEl(el);
      }
      at.set(parent, k + 1);
    }
  }

  set(el, name, value) {
    if (value === null || value === undefined || value === false) {
      if (el.hasAttribute(name)) el.removeAttribute(name);
    } else {
      const v = value === true ? "true" : String(value);
      if (el.getAttribute(name) !== v) el.setAttribute(name, v);
    }
  }

  // The element `eid`'s attributes from its members.
  render(eid) {
    const d = this.model.nodes.get(eid);
    const el = this.els.get(eid);
    if (!d || !el) return;
    const parent = this.model.nodes.get(d.p);
    const s = d.s ?? 0;
    const kind = d.r === "list" ? listKind(this.childrenOf(eid).filter((k) => k.r === "row")) :
      d.r === "row" && parent && parent.r === "list" ? listKind(this.childrenOf(parent.e).filter((k) => k.r === "row")) : null;
    const picker = this.pickerOf(d);
    const role = ariaRole(d, parent, kind, picker);
    const name = d.n ?? "";
    const value = d.v ?? "";
    const text = d.r === "text";
    this.set(el, "role", role);
    // a text's name is its content (a heading's too); another's its label
    if (text) {
      const t = name || value;
      if (el.textContent !== t) el.textContent = t;
      this.set(el, "aria-label", null);
    } else {
      this.set(el, "aria-label", name && (role !== null || el.tagName !== "DIV") ? name : null);
    }
    this.set(el, "aria-description", d.d || null);
    this.set(el, "aria-hidden", d.r === "shape" && role === null ? "true" : null);
    this.set(el, "data-myla-id", d.id || null);
    this.set(el, "lang", d.la || null);
    this.set(el, "aria-disabled", s & STATE.Disabled ? "true" : null);
    if (role === "checkbox" || role === "menuitemcheckbox") {
      this.set(el, "aria-checked", s & STATE.Mixed ? "mixed" : s & STATE.Checked ? "true" : "false");
    } else if (role === "radio") {
      this.set(el, "aria-checked", picker && name === (picker.v ?? "") ? "true" : "false");
    } else {
      this.set(el, "aria-checked", null);
    }
    const selectable = role === "tab" || role === "option" || role === "treeitem";
    this.set(el, "aria-selected", selectable ? (s & STATE.Selected ? "true" : "false") : null);
    this.set(el, "aria-expanded", s & STATE.Expandable ? (s & STATE.Expanded ? "true" : "false") : null);
    this.set(el, "aria-busy", s & STATE.Busy ? "true" : null);
    this.set(el, "aria-modal", role === "dialog" && s & STATE.Modal ? "true" : null);
    this.set(el, "aria-level", (role === "heading" || role === "treeitem") && d.l > 0 ? d.l : null);
    const inSet = d.r === "row" && d.i > 0;
    this.set(el, "aria-posinset", inSet ? d.i : null);
    this.set(el, "aria-setsize", inSet && d.c > 0 ? d.c : null);
    // numbers: a slider's, a stepper's, a progress bar's
    const ranged = role === "slider" || role === "spinbutton" || role === "progressbar";
    const g = ranged ? d.g : null;
    const busy = (s & STATE.Busy) !== 0;
    this.set(el, "aria-valuemin", g && !busy ? g[0] : null);
    this.set(el, "aria-valuemax", g && !busy ? g[1] : null);
    this.set(el, "aria-valuenow", g && !busy ? g[3] : null);
    this.set(el, "aria-valuetext", ranged && value && !busy ? value : null);
    if (el.tagName === "DIV") {
      const focusable = (s & STATE.Focusable) !== 0;
      // (a <div>'s tabIndex is -1 without the attribute, and unfocusable)
      if (focusable && el.getAttribute("tabindex") !== "-1") el.setAttribute("tabindex", "-1");
      if (!focusable && el.hasAttribute("tabindex")) el.removeAttribute("tabindex");
    } else {
      if (el.tagName === "INPUT") {
        const type = s & STATE.Secure ? "password" : "text";
        if (el.type !== type) el.type = type;
      }
      el.readOnly = (s & STATE.ReadOnly) !== 0;
      this.syncText(el, d);
    }
  }

  // A field's or an editor's text and selection made the program's
  // (the program owns both: the element is a view of them). Not while an
  // input method composes in it, whose text is the browser's until it ends.
  syncText(el, d) {
    if (this.composing && document.activeElement === el) return;
    const v = d.v ?? "";
    if (el.value !== v) el.value = v;
    el.dataset.value = v;
    const k = d.k;
    if (k && k[0] >= 0) {
      const a = utf16At(v, k[0]);
      const c = utf16At(v, k[1]);
      const [start, end, dir] = a <= c ? [a, c, "forward"] : [c, a, "backward"];
      this.expected.set(el, [start, end]);
      if (document.activeElement === el && (el.selectionStart !== start || el.selectionEnd !== end || el.selectionDirection !== dir)) {
        el.setSelectionRange(start, end, dir);
      }
    }
  }

  // The focused field's text and selection made the program's again (the
  // browser's own edit of it may not have been taken).
  resync() {
    const el = document.activeElement;
    if (!el || el.dataset.eid === undefined || !this.root.contains(el) || el.tagName === "DIV") return;
    const d = this.model.nodes.get(Number(el.dataset.eid));
    if (d) this.syncText(el, d);
  }

  // Every element in its box: window points as CSS pixels of the canvas,
  // relative to its parent's element.
  layout() {
    const c = this.canvas;
    const w = c.clientWidth || c.getBoundingClientRect().width;
    const h = c.clientHeight || c.getBoundingClientRect().height;
    const box = `${c.offsetLeft},${c.offsetTop},${w},${h}`;
    if (this.rootBox !== box) {
      this.rootBox = box;
      Object.assign(this.root.style, { left: `${c.offsetLeft}px`, top: `${c.offsetTop}px`, width: `${w}px`, height: `${h}px` });
      this.placed.clear();
    }
    const q = this.model.size[0] > 0 ? w / this.model.size[0] : 1;
    for (const [e, d] of this.model.nodes) {
      const el = this.els.get(e);
      if (!el || !d.b) continue;
      const [, p] = this.containerOf(d);
      const px = p && p.b ? p.b[0] : 0;
      const py = p && p.b ? p.b[1] : 0;
      const [x, y, bw, bh] = d.b;
      const css = [(x - px) * q, (y - py) * q, bw * q, bh * q].map((v) => Math.round(v * 100) / 100);
      const key = css.join(",");
      if (this.placed.get(e) === key) continue;
      this.placed.set(e, key);
      Object.assign(el.style, { left: `${css[0]}px`, top: `${css[1]}px`, width: `${css[2]}px`, height: `${css[3]}px`,
        fontSize: `${Math.max(1, Math.min(css[3] * 0.7, 16))}px`, lineHeight: `${css[3]}px` });
    }
  }

  // `text` said: a line added to the live region (each is announced, the
  // same text again too, and two in one update both), taken away again
  // once it has been heard.
  say(text, how) {
    const r = how === "assertive" ? this.assertive : this.polite;
    const line = document.createElement("div");
    line.textContent = text;
    r.append(line);
    while (r.childElementCount > 8) r.firstElementChild.remove();
    setTimeout(() => line.remove(), 5000);
  }

  // ---- focus ---------------------------------------------------------------------

  // The element the keyboard goes to: the mirror's of lib/ui's focus, else
  // the mirror's root.
  keyTarget() {
    const el = this.els.get(this.model.focus);
    if (el && (el.tagName !== "DIV" || el.hasAttribute("tabindex"))) return el;
    return this.root;
  }

  focusEl(el) {
    this.selfFocus = true;
    try {
      el.focus({ preventScroll: true });
    } finally {
      this.selfFocus = false;
    }
  }

  // DOM focus where lib/ui's is, while the window has the keyboard.
  follow() {
    if (!this.host.hasFocus) return;
    const t = this.keyTarget();
    if (document.activeElement !== t) this.focusEl(t);
    this.resync();
  }

  // ---- what assistive technology does ------------------------------------------

  act(eid, name, text = "") {
    this.actions.push(actionLine(eid, name, text));
    this.wake();
  }

  element(target) {
    const el = target && target.closest ? target.closest("[data-eid]") : null;
    return el && this.root.contains(el) ? el : null;
  }

  // A click on a mirror element: the pointer can't make one (`pointer-events:
  // none`), so it is assistive technology's "activate" (or a script's).
  clicked(e) {
    const el = this.element(e.target);
    if (!el) return;
    const d = this.model.nodes.get(Number(el.dataset.eid));
    if (!d) return;
    const name = clickAction(d);
    if (name) this.act(d.e, name);
    e.preventDefault();
  }

  // Focus moved to a mirror element by something else than the program
  // (a screen reader's focus): lib/ui's focus moved there too.
  focused(e) {
    if (this.selfFocus) return;
    const el = this.element(e.target);
    if (!el) return;
    const d = this.model.nodes.get(Number(el.dataset.eid));
    if (d && d.e !== this.model.focus && (d.a ?? 0) & ACTION.focus) this.act(d.e, "focus");
  }

  // Text typed, dictated or set in a field's element. Who owns what (the
  // program, always): a pure insertion where the program's caret is goes
  // as typed text (what the keyboard's text does, so input methods,
  // dictation and a screen reader's typing behave as typing); any other
  // change (a replacement, a deletion not made by a key the program took)
  // goes as the field's whole new text (`set-text`), where the field takes
  // it; the element shows the program's text again at its next update.
  input(e) {
    if (this.composing || e.isComposing) return;
    const el = this.element(e.target);
    if (!el || el.tagName === "DIV") return;
    const d = this.model.nodes.get(Number(el.dataset.eid));
    if (!d) return;
    const before = el.dataset.value ?? "";
    const now = el.value;
    if (now === before) return;
    // where the program's selection is: as it last said, moved past what
    // was typed since
    const [lo, hi] = this.expected.get(el) ?? [before.length, before.length];
    const tail = before.length - hi;
    const end = now.length - tail;
    if (end > lo && now.slice(0, lo) === before.slice(0, lo) && now.slice(end) === before.slice(hi)) {
      // typed at the caret, or over the selection
      this.host.typed(now.slice(lo, end));
      this.expected.set(el, [end, end]);
    } else {
      if ((d.a ?? 0) & ACTION["set-text"]) this.act(d.e, "set-text", now);
      this.expected.set(el, [now.length, now.length]);
    }
    el.dataset.value = now;
  }

  // ---- the host's side ------------------------------------------------------------

  // Whether `el` is the mirror's (the keyboard's focus is the window's then).
  contains(el) {
    return !!el && this.root.contains(el);
  }

  takeActions() {
    const t = this.actions.join("");
    this.actions = [];
    return t;
  }

  // As a descriptor of the program's poller (wasi.mjs `addWaitable`).
  ready() { return this.actions.length > 0; }
  whenReady() { return new Promise((resolve) => this.waiters.push(resolve)); }
  wake() {
    const w = this.waiters;
    this.waiters = [];
    for (const f of w) f();
  }
  stalled() { this.host.stalled(); }

  close() {
    for (const f of this.cleanups) f();
    this.cleanups = [];
    this.canvas.removeAttribute("aria-hidden");
  }
}
