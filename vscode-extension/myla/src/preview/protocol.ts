// The preview protocol of `myla preview file.my`, version 1, as the plan page
// writes it (docs/Project/Editor-plan.md, "myla preview"; settled by MYLA-1264,
// D365): one JSON object a line on the process's standard streams. Lines sent
// before the first frame (the panel's theme and size, written as it starts the
// process) count for it; `quit`, or the end of its input, ends it and the
// program it runs. This file is the panel's one copy of the protocol; it
// imports nothing at run time, so the webview's script shares it (the key
// names, the modifiers) with the extension.

/** The protocol version this panel speaks (`hello.protocol`). */
export const PROTOCOL_VERSION = 1;

// --- to the process --------------------------------------------------------------

/**
 * The modifier keys held, as std.window's text form writes them: `ctrl`,
 * `alt`, `shift`, `meta`, in that order, joined by `+` ("" for none). The
 * process reads them with keys and ignores them with the pointer (std.window's
 * button events carry none); the page sends them with both.
 */
export type Mods = string;

/** A pointer's button, std.window's `button_name`: `left`, `middle`, `right`, `back`, `forward` (`left` when left out). */
export type ButtonName = string;

/** Pointer events, in points from the preview's top left; `button` is read with `down` and `up` only. */
export interface PointerMessage {
  pointer: "move" | "down" | "up";
  x: number;
  y: number;
  button?: ButtonName;
  mods: Mods;
}

/**
 * The pointer moved to `x`, `y` (points), then a wheel's or a touchpad's
 * std.window steps (`Event.Scroll`: x to the right, y down, a notch is 1).
 */
export interface ScrollMessage {
  scroll: { x: number; y: number; dx: number; dy: number };
}

/**
 * A key pressed or released, by std.window's `key_name`: a character's key is
 * that character (a letter in lower case, ' ' is `space`), the others their
 * name in lower case (`tab`, `enter`, `pageup`, `f5`). Without `down`, the
 * process presses and releases it; the page always says which.
 */
export interface KeyMessage {
  key: string;
  mods: Mods;
  down?: boolean;
}

/** The characters a key press typed (std.window's `Event.Text`). */
export interface TextMessage {
  text: string;
}

/**
 * The panel's size picker: `width` and `height` in points (1 to 8192),
 * `scale` the pixels per point (0 keeps the current one). The next frame is
 * the whole picture, also for a resize to the same size.
 */
export interface ResizeMessage {
  resize: { width: number; height: number; scale: number };
}

export type ThemeName = "light" | "dark";

/** The whole picture again in that theme (ignored by a preview that sets its own). */
export interface ThemeMessage {
  theme: ThemeName;
}

/** The panel's locale picker: a tag (`de-CH`, `qps`), "" the texts' own language (ignored by a preview that sets its own). */
export interface LocaleMessage {
  locale: string;
}

/** The panel's clipboard is the program's from now on: a paste asks for its text (`PasteRequest`). */
export interface BridgeMessage {
  bridge: "clipboard";
}

/** To the process: the text on the editor's clipboard, the answer to a `PasteRequest`. From it: the text the program copied. */
export interface ClipboardMessage {
  clipboard: string;
}

export interface TreeRequest {
  tree: true;
}

/** The whole picture again in the next frame: the panel shown again. */
export interface RedrawMessage {
  redraw: true;
}

export interface QuitMessage {
  quit: true;
}

/** What the panel sends the process. */
export type ToProcess =
  | PointerMessage
  | ScrollMessage
  | KeyMessage
  | TextMessage
  | ResizeMessage
  | ThemeMessage
  | LocaleMessage
  | BridgeMessage
  | ClipboardMessage
  | TreeRequest
  | RedrawMessage
  | QuitMessage;

/** Input forwarded from the canvas (what the page may send; the rest is the extension's). */
export type InputMessage = PointerMessage | ScrollMessage | KeyMessage | TextMessage;

/** A message's line, with its end. */
export function encode(message: ToProcess): string {
  return `${JSON.stringify(message)}\n`;
}

// --- from the process ------------------------------------------------------------

/** Whether a preview is a plain view or a model whose app loop runs. */
export type PreviewKind = "view" | "model";

/**
 * One `#preview` function, as `--list` (a bare JSON array) and
 * `hello.previews` give it: `{"name", "title", "line", "column", "width",
 * "height", "scale", "kind"}`, `line` and `column` the `#preview` attribute's
 * (1-based), the sizes in points and the scale the attribute's or `null`
 * (here 0 and left out: the panel picks).
 */
export interface PreviewInfo {
  name: string;
  title: string;
  line: number;
  column: number;
  width: number;
  height: number;
  scale?: number;
  kind: PreviewKind;
}

export interface HelloMessage {
  hello: { protocol: number; previews: PreviewInfo[]; showing: string };
}

/**
 * A frame that painted, a PNG of its damage: every number is pixels but
 * `scale` (pixels a point): `width`×`height` the whole picture, `x`, `y`, `w`,
 * `h` the rectangle the PNG covers, so the picture shows at `width / scale`
 * CSS pixels. The first frame, and the next after a resize, a theme or a
 * redraw, is the whole picture.
 */
export interface FrameMessage {
  frame: { width: number; height: number; scale: number; x: number; y: number; w: number; h: number; png: string };
}

/** One node of the semantic tree (lib/ui's `Semantic`), its rectangle in points. */
export interface TreeNode {
  role: string;
  label: string;
  value: string;
  id: string;
  x: number;
  y: number;
  w: number;
  h: number;
  depth: number;
  disabled: boolean;
  focused: boolean;
  pressed: boolean;
  hovered: boolean;
  /** For assistive technology (MYLA-1580; absent from an older program): the element's number and its parent's (0: the window), its states and actions by name. */
  eid?: number;
  parent?: number;
  states?: string[];
  actions?: string[];
}

/** The semantic tree in order, `{"nodes": [...]}`; the panel passes it on. */
export interface TreeMessage {
  tree: { nodes: TreeNode[] } | unknown;
}

/** A runtime error (`file` absolute, `line` and `column` 1-based); the process ends after it. */
export interface ErrorMessage {
  error: { message: string; file?: string; line?: number; column?: number };
}

/** The pointer's shape over the preview changed (see `cssCursor`). */
export interface CursorMessage {
  cursor: string;
}

/** The program pastes and waits for a `ClipboardMessage` (after a `BridgeMessage` only). */
export interface PasteRequest {
  paste: true;
}

export type FromProcess = HelloMessage | FrameMessage | TreeMessage | ErrorMessage | CursorMessage | ClipboardMessage | PasteRequest;

/** A line that isn't a message this panel knows: reported, never thrown. */
export interface Invalid {
  invalid: string;
  line: string;
}

const isObject = (v: unknown): v is Record<string, unknown> => typeof v === "object" && v !== null && !Array.isArray(v);
const isNum = (v: unknown): v is number => typeof v === "number" && Number.isFinite(v);

/** The line's message (without its end), or why it isn't one. */
export function parseMessage(line: string): FromProcess | Invalid {
  const shown = line.length > 200 ? `${line.slice(0, 200)}…` : line;
  let value: unknown;
  try {
    value = JSON.parse(line);
  } catch (err) {
    return { invalid: `not JSON: ${(err as Error).message}`, line: shown };
  }
  if (!isObject(value)) return { invalid: "not a JSON object", line: shown };
  if ("frame" in value) {
    const f = value.frame;
    if (
      isObject(f) &&
      ["width", "height", "scale", "x", "y", "w", "h"].every((k) => isNum(f[k])) &&
      typeof f.png === "string"
    ) {
      return value as unknown as FrameMessage;
    }
    return { invalid: "a frame needs width, height, scale, x, y, w, h and png", line: shown };
  }
  if ("hello" in value) {
    const h = value.hello;
    if (!isObject(h) || !isNum(h.protocol)) return { invalid: "a hello needs a protocol", line: shown };
    const previews = parsePreviews(h.previews ?? []);
    if ("invalid" in previews) return { invalid: previews.invalid, line: shown };
    const showing = typeof h.showing === "string" ? h.showing : (previews[0]?.name ?? "");
    return { hello: { protocol: h.protocol, previews, showing } };
  }
  if ("error" in value) {
    const e = value.error;
    if (!isObject(e) || typeof e.message !== "string") return { invalid: "an error needs a message", line: shown };
    return {
      error: {
        message: e.message,
        ...(typeof e.file === "string" ? { file: e.file } : {}),
        ...(isNum(e.line) ? { line: e.line } : {}),
        ...(isNum(e.column) ? { column: e.column } : {}),
      },
    };
  }
  if ("tree" in value) return { tree: value.tree };
  if (typeof value.cursor === "string") return { cursor: value.cursor };
  if (typeof value.clipboard === "string") return { clipboard: value.clipboard };
  if (value.paste === true) return { paste: true };
  return { invalid: `unknown message ${Object.keys(value).join(", ") || "{}"}`, line: shown };
}

/** The previews of `--list`'s output or a hello: a JSON array (a size or scale not given is `null`). */
export function parsePreviews(list: unknown): PreviewInfo[] | { invalid: string } {
  if (!Array.isArray(list)) return { invalid: "the previews are not a list" };
  const out: PreviewInfo[] = [];
  for (const item of list) {
    if (!isObject(item) || typeof item.name !== "string") return { invalid: "a preview needs a name" };
    const width = isNum(item.width) ? item.width : 0;
    const height = isNum(item.height) ? item.height : 0;
    out.push({
      name: item.name,
      title: typeof item.title === "string" && item.title ? item.title : item.name,
      line: isNum(item.line) ? item.line : 0,
      column: isNum(item.column) ? item.column : 1,
      width,
      height,
      ...(isNum(item.scale) ? { scale: item.scale } : {}),
      kind: item.kind === "model" ? "model" : "view",
    });
  }
  return out;
}

/** The text of `--list`'s standard output as previews. */
export function parsePreviewList(stdout: string): PreviewInfo[] | { invalid: string } {
  try {
    return parsePreviews(JSON.parse(stdout));
  } catch (err) {
    return { invalid: `not JSON: ${(err as Error).message}` };
  }
}

/** Whether a line is a message the panel may send (for the recorded session's `in` lines). */
export function isToProcess(value: unknown): value is ToProcess {
  if (!isObject(value)) return false;
  if ("pointer" in value) return ["move", "down", "up"].includes(value.pointer as string) && isNum(value.x) && isNum(value.y);
  if ("scroll" in value) return isObject(value.scroll) && ["x", "y", "dx", "dy"].every((k) => isNum((value.scroll as Record<string, unknown>)[k]));
  if ("key" in value) return typeof value.key === "string" && (value.down === undefined || typeof value.down === "boolean");
  if ("text" in value) return typeof value.text === "string";
  if ("resize" in value) return isObject(value.resize) && ["width", "height", "scale"].every((k) => isNum((value.resize as Record<string, unknown>)[k]));
  if ("theme" in value) return value.theme === "light" || value.theme === "dark";
  if ("locale" in value) return typeof value.locale === "string";
  if ("bridge" in value) return value.bridge === "clipboard";
  if ("clipboard" in value) return typeof value.clipboard === "string";
  return value.tree === true || value.redraw === true || value.quit === true;
}

/** The protocol's names of the pointer's shapes, as CSS names them. */
const CSS_CURSORS: Readonly<Record<string, string>> = {
  text: "text",
  pointer: "pointer",
  move: "move",
  "not-allowed": "not-allowed",
  wait: "wait",
  progress: "progress",
  crosshair: "crosshair",
  none: "none",
  "resize-horizontal": "ew-resize",
  "resize-vertical": "ns-resize",
  "resize-top-left": "nwse-resize",
  "resize-top-right": "nesw-resize",
};

/** The CSS `cursor` of a shape the process names; the arrow for one this panel doesn't know. */
export function cssCursor(name: string): string {
  return Object.hasOwn(CSS_CURSORS, name) ? CSS_CURSORS[name] : "default";
}

/** Where a frame goes on a canvas whose backing store is the picture's pixels. */
export function frameGeometry(f: FrameMessage["frame"]): {
  canvasWidth: number;
  canvasHeight: number;
  cssWidth: number;
  cssHeight: number;
  x: number;
  y: number;
} {
  const scale = f.scale > 0 ? f.scale : 1;
  return { canvasWidth: f.width, canvasHeight: f.height, cssWidth: f.width / scale, cssHeight: f.height / scale, x: f.x, y: f.y };
}

// --- keys and modifiers ------------------------------------------------------------

/** The modifiers' text form (see `Mods`). */
export function modsText(m: { ctrl: boolean; alt: boolean; shift: boolean; meta: boolean }): Mods {
  return [m.ctrl && "ctrl", m.alt && "alt", m.shift && "shift", m.meta && "meta"].filter(Boolean).join("+");
}

/** The browser's `KeyboardEvent.key` names of std.window's named keys. */
export const NAMED_KEYS: Readonly<Record<string, string>> = {
  Enter: "enter",
  Tab: "tab",
  Backspace: "backspace",
  Escape: "escape",
  ArrowUp: "up",
  ArrowDown: "down",
  ArrowLeft: "left",
  ArrowRight: "right",
  Home: "home",
  End: "end",
  PageUp: "pageup",
  PageDown: "pagedown",
  Insert: "insert",
  Delete: "delete",
  Shift: "shift",
  Control: "control",
  Alt: "alt",
  AltGraph: "alt",
  Meta: "meta",
  OS: "meta",
  CapsLock: "capslock",
};

/**
 * The unshifted character of a key on a US layout, by `KeyboardEvent.code`:
 * std.window names a key by the layout's unshifted symbol (shift+1 is the key
 * `1` with shift), which the browser gives only as the shifted `key` (`!`).
 */
const UNSHIFTED: Readonly<Record<string, string>> = {
  Backquote: "`",
  Minus: "-",
  Equal: "=",
  BracketLeft: "[",
  BracketRight: "]",
  Backslash: "\\",
  Semicolon: ";",
  Quote: "'",
  Comma: ",",
  Period: ".",
  Slash: "/",
};

/**
 * The protocol's name of a browser key (`KeyboardEvent.key` and `.code`), or
 * undefined for one std.window has no name for (`Dead`, `Process`, media keys),
 * which is not sent.
 */
export function keyName(key: string, code: string, shift: boolean): string | undefined {
  if (key in NAMED_KEYS) return NAMED_KEYS[key];
  const f = /^F([1-9]|[1-2][0-9]|3[0-5])$/.exec(key);
  if (f) return `f${f[1]}`;
  if ([...key].length !== 1) return undefined;
  if (key === " ") return "space";
  if (shift) {
    const digit = /^Digit([0-9])$/.exec(code);
    if (digit) return digit[1];
    if (code in UNSHIFTED) return UNSHIFTED[code];
  }
  return key.toLowerCase();
}

/** std.window's name of `MouseEvent.button`. */
export function buttonName(button: number): ButtonName {
  return ["left", "middle", "right", "back", "forward"][button] ?? `button${button + 1}`;
}
