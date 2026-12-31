// The preview page: draws the frames the extension passes on, forwards the
// canvas's input in points, and runs the toolbar. Bundled by esbuild into
// out/preview.js; its logic is in logic.ts, which node tests.
import type { FromPage, ThemeChoice, ToolbarState, ToPage, SessionStatus, Size } from "../messages.ts";
import { frameGeometry, type FrameMessage, type InputMessage, type ScrollMessage } from "../protocol.ts";
import {
  base64Bytes,
  editorOwnsKey,
  FrameSequencer,
  FrameThrottle,
  keyMessage,
  pointerMessage,
  preventsDefault,
  SIZE_PRESETS,
  wheelSteps,
  type KeyLike,
} from "./logic.ts";

interface VsCodeApi {
  postMessage(message: FromPage): void;
  getState(): ToolbarState | undefined;
  setState(state: ToolbarState): void;
}
declare function acquireVsCodeApi(): VsCodeApi;

const vscode = acquireVsCodeApi();
const post = (m: FromPage) => vscode.postMessage(m);
const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;

const canvas = $<HTMLCanvasElement>("canvas");
const ctx = canvas.getContext("2d")!;
const keys = $<HTMLTextAreaElement>("keys");
const frameBox = $<HTMLDivElement>("frame");
const empty = $<HTMLDivElement>("empty");
const previewSel = $<HTMLSelectElement>("preview");
const themeSel = $<HTMLSelectElement>("theme");
const localeSel = $<HTMLSelectElement>("locale");
const scaleSel = $<HTMLSelectElement>("scale");
const sizeSel = $<HTMLSelectElement>("size");
const custom = $<HTMLSpanElement>("custom");
const widthIn = $<HTMLInputElement>("width");
const heightIn = $<HTMLInputElement>("height");
const statusEl = $<HTMLSpanElement>("status");
const errorEl = $<HTMLDivElement>("error");
const errorMessage = $<HTMLDivElement>("error-message");
const errorPlace = $<HTMLAnchorElement>("error-place");
const errorDetail = $<HTMLPreElement>("error-detail");

let toolbar: ToolbarState | undefined = vscode.getState();
let status: SessionStatus = { kind: "idle", hasPicture: false };
/** The picture's size in points (CSS pixels), from the last frame. */
let points: Size = { width: 0, height: 0 };

// --- frames -------------------------------------------------------------------------

const frames = new FrameSequencer<ImageBitmap>((err) => console.error("a frame failed to decode", err));

function decode(f: FrameMessage["frame"]): Promise<ImageBitmap> {
  const bytes = base64Bytes(f.png, atob);
  return createImageBitmap(new Blob([bytes as BlobPart], { type: "image/png" }));
}

function draw(f: FrameMessage["frame"], bitmap: ImageBitmap): void {
  const g = frameGeometry(f);
  if (canvas.width !== g.canvasWidth || canvas.height !== g.canvasHeight) {
    // a new size: keep what was there (the next frame is whole anyway)
    const old = canvas.width && canvas.height ? ctx.getImageData(0, 0, Math.min(canvas.width, g.canvasWidth), Math.min(canvas.height, g.canvasHeight)) : undefined;
    canvas.width = g.canvasWidth;
    canvas.height = g.canvasHeight;
    if (old) ctx.putImageData(old, 0, 0);
  }
  points = { width: g.cssWidth, height: g.cssHeight };
  canvas.style.width = `${g.cssWidth}px`;
  canvas.style.height = `${g.cssHeight}px`;
  ctx.drawImage(bitmap, g.x, g.y);
  bitmap.close();
  empty.hidden = true;
  document.body.dataset.frames = String(Number(document.body.dataset.frames ?? 0) + 1);
}

// --- status and errors --------------------------------------------------------------

const STATUS_TEXT: Record<SessionStatus["kind"], string> = {
  idle: "",
  checking: "Checking…",
  building: "Building…",
  starting: "Starting…",
  showing: "",
  error: "Error",
  stopped: "Stopped",
};

function showStatus(s: SessionStatus): void {
  status = s;
  document.body.dataset.state = s.kind;
  statusEl.textContent = STATUS_TEXT[s.kind];
  statusEl.dataset.kind = s.kind;
  const e = s.kind === "error" ? s.error : undefined;
  errorEl.hidden = !e;
  frameBox.classList.toggle("dimmed", !!e);
  frameBox.classList.toggle("nopicture", !s.hasPicture);
  if (e) {
    errorMessage.textContent = e.message;
    errorPlace.hidden = !e.file;
    if (e.file) {
      const name = e.file.split(/[\\/]/).pop() ?? e.file;
      errorPlace.textContent = e.line ? `${name}:${e.line}` : name;
      errorPlace.title = `Open ${e.file}${e.line ? ` at line ${e.line}` : ""}`;
      errorPlace.onclick = (ev) => {
        ev.preventDefault();
        post({ type: "open", file: e.file!, line: e.line ?? 1 });
      };
    }
    const detail = e.detail && e.detail.trim() !== e.message.trim() ? e.detail : "";
    errorDetail.hidden = !detail;
    errorDetail.textContent = detail;
  }
  if (!s.hasPicture) {
    empty.hidden = !!e;
    empty.textContent = STATUS_TEXT[s.kind] || "Starting the preview…";
  }
}

// --- the toolbar ----------------------------------------------------------------------

function option(value: string, label: string): HTMLOptionElement {
  const o = document.createElement("option");
  o.value = value;
  o.textContent = label;
  return o;
}

function showToolbar(t: ToolbarState): void {
  toolbar = t;
  vscode.setState(t);
  document.title = `Preview ${t.fileName}`;
  previewSel.replaceChildren(...t.previews.map((p) => option(p.name, p.title)));
  if (!t.previews.length) previewSel.append(option("", t.fileName));
  previewSel.value = t.preview ?? t.previews[0]?.name ?? "";
  previewSel.disabled = t.previews.length < 2;
  themeSel.value = t.themeChoice;
  const locales = t.locales ?? []; // a state saved before there was a picker
  localeSel.replaceChildren(option("", "Own language"), ...locales.map((tag) => option(tag, tag === "qps" ? "Pseudo (qps)" : tag)));
  if (t.locale && !locales.includes(t.locale)) localeSel.append(option(t.locale, t.locale)); // its catalog is gone since
  localeSel.value = t.locale ?? "";
  scaleSel.value = String(t.scale);
  const own = `${t.ownSize.width}×${t.ownSize.height}`;
  sizeSel.replaceChildren(
    option("own", `Own size (${own})`),
    ...SIZE_PRESETS.map((p) => option(`${p.width}x${p.height}`, `${p.label} (${p.width}×${p.height})`)),
    option("custom", "Custom…"),
  );
  const picked = t.size ? `${t.size.width}x${t.size.height}` : "own";
  const known = [...sizeSel.options].some((o) => o.value === picked);
  sizeSel.value = known ? picked : "custom";
  custom.hidden = sizeSel.value !== "custom";
  const shown = t.size ?? t.ownSize;
  widthIn.value = String(shown.width);
  heightIn.value = String(shown.height);
}

previewSel.addEventListener("change", () => post({ type: "select", preview: previewSel.value }));
themeSel.addEventListener("change", () => post({ type: "theme", choice: themeSel.value as ThemeChoice }));

localeSel.addEventListener("change", () => post({ type: "locale", locale: localeSel.value }));

function postSize(): void {
  const scale = Number(scaleSel.value) || 1;
  let size: Size | null = null;
  if (sizeSel.value === "custom") {
    const w = Math.round(Number(widthIn.value));
    const h = Math.round(Number(heightIn.value));
    if (!(w >= 16 && h >= 16 && w <= 4096 && h <= 4096)) return;
    size = { width: w, height: h };
  } else if (sizeSel.value !== "own") {
    const [w, h] = sizeSel.value.split("x").map(Number);
    size = { width: w, height: h };
  }
  post({ type: "size", size, scale });
}
scaleSel.addEventListener("change", postSize);
sizeSel.addEventListener("change", () => {
  custom.hidden = sizeSel.value !== "custom";
  postSize();
});
widthIn.addEventListener("change", postSize);
heightIn.addEventListener("change", postSize);
$<HTMLButtonElement>("reload").addEventListener("click", () => post({ type: "reload" }));

// --- input ------------------------------------------------------------------------------

const live = () => status.hasPicture && status.kind !== "error" && points.width > 0;
const send = (message: InputMessage) => {
  if (live()) post({ type: "input", message });
};
const raf = (cb: () => void) => void requestAnimationFrame(cb);
const moves = new FrameThrottle<InputMessage>(raf, send);
const wheels = new FrameThrottle<ScrollMessage>(raf, send, (a, b) => ({
  scroll: { ...b.scroll, dx: a.scroll.dx + b.scroll.dx, dy: a.scroll.dy + b.scroll.dy },
}));

canvas.addEventListener("pointermove", (e) => moves.push(pointerMessage("move", e, canvas.getBoundingClientRect(), points)));
canvas.addEventListener("pointerdown", (e) => {
  keys.focus({ preventScroll: true });
  canvas.setPointerCapture(e.pointerId);
  moves.flush();
  send(pointerMessage("down", e, canvas.getBoundingClientRect(), points));
  e.preventDefault();
});
canvas.addEventListener("pointerup", (e) => {
  moves.flush();
  send(pointerMessage("up", e, canvas.getBoundingClientRect(), points));
});
canvas.addEventListener("contextmenu", (e) => e.preventDefault());
canvas.addEventListener(
  "wheel",
  (e) => {
    e.preventDefault();
    const at = pointerMessage("move", e, canvas.getBoundingClientRect(), points);
    wheels.push({ scroll: { x: at.x, y: at.y, ...wheelSteps(e.deltaX, e.deltaY, e.deltaMode) } });
  },
  { passive: false },
);

const keyLike = (e: KeyboardEvent): KeyLike => ({
  key: e.key,
  code: e.code,
  ctrlKey: e.ctrlKey,
  altKey: e.altKey,
  shiftKey: e.shiftKey,
  metaKey: e.metaKey,
  altGraph: e.getModifierState("AltGraph"),
});

/** When a Ctrl+V last went to the program: VS Code pastes at that key too, into the page. */
let askedToPaste = -Infinity;

function onKey(e: KeyboardEvent, down: boolean): void {
  // a composition (an input method, a dead key) sends its text when it ends
  if (e.isComposing || e.key === "Process") return;
  const k = keyLike(e);
  if (editorOwnsKey(k)) return; // VS Code's keybindings: not forwarded, not prevented
  const m = keyMessage(k, down);
  if (m) send(m);
  if (m && down && m.key === "v" && m.mods === "ctrl") askedToPaste = performance.now();
  if (preventsDefault(k)) e.preventDefault();
}
keys.addEventListener("keydown", (e) => onKey(e, true));
keys.addEventListener("keyup", (e) => onKey(e, false));

/** The field types; what it typed is sent as text and the field emptied. */
function typed(text: string | null | undefined): void {
  if (text) send({ text });
  keys.value = "";
}
keys.addEventListener("input", (e) => {
  const ie = e as InputEvent;
  if (ie.isComposing) return;
  if (ie.inputType === "insertFromPaste" && performance.now() - askedToPaste < 1000) {
    askedToPaste = -Infinity;
    keys.value = "";
  } else if (ie.inputType === "insertText" || ie.inputType === "insertReplacementText" || ie.inputType === "insertFromPaste") typed(ie.data ?? keys.value);
  else keys.value = "";
});
keys.addEventListener("compositionend", (e) => typed(e.data));
keys.addEventListener("focus", () => frameBox.classList.add("focused"));
keys.addEventListener("blur", () => frameBox.classList.remove("focused"));

// --- the extension ----------------------------------------------------------------------

window.addEventListener("message", (event: MessageEvent<ToPage>) => {
  const m = event.data;
  if (m.type === "frame") {
    const f = m.frame;
    void frames.push(decode(f), (bitmap) => draw(f, bitmap));
  } else if (m.type === "cursor") canvas.style.cursor = m.cursor;
  else if (m.type === "status") showStatus(m.status);
  else if (m.type === "toolbar") showToolbar(m.toolbar);
});

if (toolbar) showToolbar(toolbar);
showStatus(status);
// the scale picker's default is this display's; the extension answers with
// the toolbar, the status and a whole frame (also after the panel was hidden:
// its page is made again then)
post({ type: "ready", devicePixelRatio: window.devicePixelRatio || 1 });
