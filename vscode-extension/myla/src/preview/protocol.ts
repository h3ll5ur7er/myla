// The preview protocol of `myla preview file.my` (docs/Project/Editor-plan.md,
// "myla preview"): one JSON object a line on the process's standard streams.
//
// THIS FILE IS THE ONE PLACE that fixes what the plan page's tables leave
// open. Every assumption is marked `ASSUMED` below; when the process (MYLA-1264)
// settles a detail, change it here and the client, the session, the panel and
// the page follow. It imports nothing at run time, so the webview's script
// shares it (the key names, the modifiers) with the extension.

// ASSUMED of the process as a whole:
// - it reads the messages sent before its first frame (the panel's `theme`
//   and `resize`, written as it starts) before painting that frame;
// - a `resize` with the size it already has repaints the whole picture (the
//   panel asks so when its page is made again; a `{"redraw": true}` would say
//   it plainly);
// - it ends on `quit` and when its standard input closes, and the program it
//   runs ends with it (no grandchild left when `myla preview` is killed).

/** The protocol version this panel speaks (`hello.protocol`). */
export const PROTOCOL_VERSION = 1;

// --- to the process --------------------------------------------------------------

/**
 * The modifier keys held, as std.window's text form writes a chord's prefix:
 * `ctrl`, `alt`, `shift`, `meta`, in that order, joined by `+` ("" for none).
 * ASSUMED: `"mods": "ctrl+shift"` (the plan names the field only).
 */
export type Mods = string;

/** A pointer's button, std.window's `button_name`: `left`, `middle`, `right`, `back`, `forward`, `button<n>`. */
export type ButtonName = string;

/**
 * Pointer events, in points from the preview's top left.
 * ASSUMED: `button` is sent with `down` and `up` only; `mods` with all three.
 */
export interface PointerMessage {
  pointer: "move" | "down" | "up";
  x: number;
  y: number;
  button?: ButtonName;
  mods: Mods;
}

/**
 * A wheel or a touchpad at a point, in std.window's steps (`Event.Scroll`:
 * x to the right, y down, a wheel's notch is 1).
 */
export interface ScrollMessage {
  scroll: { x: number; y: number; dx: number; dy: number };
}

/**
 * A key pressed or released, by std.window's `key_name`: a character's key is
 * that character (a letter in lower case, ' ' is `space`), the others their
 * name in lower case (`tab`, `enter`, `pageup`, `f5`).
 * ASSUMED: lower case as std.window's text form writes it; the plan's example
 * writes `"Tab"`.
 */
export interface KeyMessage {
  key: string;
  mods: Mods;
  down: boolean;
}

/** The characters a key press typed (std.window's `Event.Text`). */
export interface TextMessage {
  text: string;
}

/**
 * The panel's size picker. ASSUMED: `width` and `height` in points (the unit
 * of `#preview(width:, height:)`), `scale` the pixels per point (1 or 2).
 */
export interface ResizeMessage {
  resize: { width: number; height: number; scale: number };
}

export type ThemeName = "light" | "dark";

export interface ThemeMessage {
  theme: ThemeName;
}

export interface TreeRequest {
  tree: true;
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
  | TreeRequest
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
 * One `#preview` function, as `--list` and `hello.previews` give it.
 * ASSUMED: `{"name", "title", "line", "width", "height", "scale"?, "kind"}`
 * with `line` 1-based (the function's `fun` line); `size: {width, height}` and
 * `size: [w, h]` are read too. `width`/`height` are 0 when the attribute names
 * none (the panel then picks a size).
 */
export interface PreviewInfo {
  name: string;
  title: string;
  line: number;
  width: number;
  height: number;
  scale?: number;
  kind: PreviewKind;
}

export interface HelloMessage {
  hello: { protocol: number; previews: PreviewInfo[]; showing: string };
}

/**
 * The damaged rectangle of a frame, a PNG.
 * ASSUMED: every number is in pixels: `width`×`height` the whole picture,
 * `x`, `y`, `w`, `h` the rectangle the PNG covers; `scale` the pixels per
 * point, so the picture shows at `width / scale` CSS pixels.
 */
export interface FrameMessage {
  frame: { width: number; height: number; scale: number; x: number; y: number; w: number; h: number; png: string };
}

/** The semantic tree; its shape is lib/ui's (`tree_text`) and the panel only passes it on. */
export interface TreeMessage {
  tree: unknown;
}

/** A runtime error; the process ends after it. ASSUMED: `file` may be relative to the previewed file's directory, `line` is 1-based, either may be missing. */
export interface ErrorMessage {
  error: { message: string; file?: string; line?: number };
}

export type FromProcess = HelloMessage | FrameMessage | TreeMessage | ErrorMessage;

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
      },
    };
  }
  if ("tree" in value) return { tree: value.tree };
  return { invalid: `unknown message ${Object.keys(value).join(", ") || "{}"}`, line: shown };
}

/** The previews of `--list`'s output or a hello: an array, or `{"previews": [...]}`. */
export function parsePreviews(value: unknown): PreviewInfo[] | { invalid: string } {
  const list = isObject(value) && Array.isArray(value.previews) ? value.previews : value;
  if (!Array.isArray(list)) return { invalid: "the previews are not a list" };
  const out: PreviewInfo[] = [];
  for (const item of list) {
    if (!isObject(item) || typeof item.name !== "string") return { invalid: "a preview needs a name" };
    let width = isNum(item.width) ? item.width : 0;
    let height = isNum(item.height) ? item.height : 0;
    const size = item.size;
    if (Array.isArray(size) && isNum(size[0]) && isNum(size[1])) [width, height] = [size[0], size[1]];
    else if (isObject(size) && isNum(size.width) && isNum(size.height)) [width, height] = [size.width, size.height];
    out.push({
      name: item.name,
      title: typeof item.title === "string" && item.title ? item.title : item.name,
      line: isNum(item.line) ? item.line : 0,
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
  if ("key" in value) return typeof value.key === "string" && typeof value.down === "boolean";
  if ("text" in value) return typeof value.text === "string";
  if ("resize" in value) return isObject(value.resize) && ["width", "height", "scale"].every((k) => isNum((value.resize as Record<string, unknown>)[k]));
  if ("theme" in value) return value.theme === "light" || value.theme === "dark";
  return value.tree === true || value.quit === true;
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
