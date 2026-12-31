// The preview page's logic without the DOM, so node tests it: frames drawn in
// order, CSS pixels to points, the animation-frame throttle, the wheel, and
// which keys go to the preview and which stay VS Code's.
import { buttonName, keyName, modsText, type KeyMessage, type PointerMessage } from "../protocol.ts";

/**
 * Draws decoded frames in the order they arrived, though decoding
 * (`createImageBitmap`) is asynchronous and a small frame may decode before a
 * big one: each draw waits for the one before. A frame that fails to decode is
 * reported and skipped.
 */
export class FrameSequencer<T> {
  private tail: Promise<void> = Promise.resolve();
  private readonly onError: (err: unknown) => void;

  constructor(onError: (err: unknown) => void = () => undefined) {
    this.onError = onError;
  }

  push(decoded: Promise<T>, draw: (value: T) => void): Promise<void> {
    // decoding starts now; only the drawing is in order
    decoded.catch(() => undefined);
    this.tail = this.tail.then(
      () => decoded.then(draw, this.onError),
      () => undefined,
    );
    return this.tail;
  }

  /** Resolves when every frame pushed so far is drawn. */
  idle(): Promise<void> {
    return this.tail;
  }
}

export interface RectLike {
  left: number;
  top: number;
  width: number;
  height: number;
}

/**
 * A point of the page (`clientX`, `clientY`) in the preview's points: the
 * canvas shows the preview's `size` (points) over `rect` (CSS pixels, however
 * the canvas is scaled or zoomed), so neither the frame's scale nor the
 * display's devicePixelRatio enters.
 */
export function toPoints(clientX: number, clientY: number, rect: RectLike, size: { width: number; height: number }): { x: number; y: number } {
  const sx = rect.width > 0 ? size.width / rect.width : 1;
  const sy = rect.height > 0 ? size.height / rect.height : 1;
  const round = (v: number) => Math.round(v * 100) / 100;
  return { x: round((clientX - rect.left) * sx), y: round((clientY - rect.top) * sy) };
}

/**
 * Keeps the last value pushed and sends it at the next animation frame (or
 * merges it with the one waiting, as wheel steps add up), so a pointer that
 * moves 500 times a second costs one message a frame. `flush` sends the one
 * waiting now (before a button press, so the press comes after the move).
 */
export class FrameThrottle<T> {
  private waiting: { value: T } | undefined;
  private scheduled = false;
  private readonly schedule: (cb: () => void) => void;
  private readonly send: (value: T) => void;
  private readonly merge: (older: T, newer: T) => T;

  constructor(schedule: (cb: () => void) => void, send: (value: T) => void, merge: (older: T, newer: T) => T = (_o, n) => n) {
    this.schedule = schedule;
    this.send = send;
    this.merge = merge;
  }

  push(value: T): void {
    this.waiting = { value: this.waiting ? this.merge(this.waiting.value, value) : value };
    if (this.scheduled) return;
    this.scheduled = true;
    this.schedule(() => {
      this.scheduled = false;
      this.flush();
    });
  }

  flush(): void {
    const w = this.waiting;
    this.waiting = undefined;
    if (w) this.send(w.value);
  }
}

/** `WheelEvent.deltaMode` */
const DOM_DELTA_PIXEL = 0;
const DOM_DELTA_LINE = 1;

/**
 * A wheel event's deltas in std.window's steps (a wheel's notch is 1, y down):
 * Chromium reports a notch as 100 pixels (VS Code's webview is Chromium), a
 * line-mode wheel 3 lines, a page as 10 steps.
 */
export function wheelSteps(deltaX: number, deltaY: number, deltaMode: number): { dx: number; dy: number } {
  const per = deltaMode === DOM_DELTA_PIXEL ? 1 / 100 : deltaMode === DOM_DELTA_LINE ? 1 / 3 : 10;
  const r = (v: number) => Math.round(v * per * 1000) / 1000;
  return { dx: r(deltaX), dy: r(deltaY) };
}

export interface KeyLike {
  key: string;
  code: string;
  ctrlKey: boolean;
  altKey: boolean;
  shiftKey: boolean;
  metaKey: boolean;
  /** `getModifierState("AltGraph")`: Ctrl+Alt on Windows types characters. */
  altGraph?: boolean;
}

/** The clipboard's keys, the preview's with Ctrl alone. */
const CLIPBOARD_KEYS = new Set(["c", "x", "v"]);

/** Editing chords a text field in the preview may want, though Ctrl/Cmd is held. */
const PREVIEW_CHORDS = new Set(["a", "z", "y", "left", "right", "up", "down", "home", "end", "backspace", "delete"]);

/**
 * Whether a key is VS Code's rather than the preview's: Ctrl or Cmd with
 * anything but the editing chords above (Ctrl+P, Cmd+Shift+P, Ctrl+S, Ctrl+W,
 * Ctrl+Tab, Ctrl+`…), and F1 (the command palette). These are not forwarded and
 * their default is not prevented, so VS Code's keybindings run. Ctrl+C, Ctrl+X
 * and Ctrl+V are the preview's, whose clipboard is VS Code's; Cmd's are not
 * (the program looks for Ctrl): VS Code pastes into the page, which types the
 * text.
 */
export function editorOwnsKey(e: KeyLike): boolean {
  if (e.key === "F1") return true;
  if (e.altGraph) return false;
  if (!e.ctrlKey && !e.metaKey) return false;
  const name = keyName(e.key, e.code, e.shiftKey);
  // a modifier on its own is the preview's: its press and release keep the
  // preview's idea of the modifiers right
  if (name === "control" || name === "shift" || name === "alt" || name === "meta") return false;
  if (e.ctrlKey && !e.metaKey && !e.shiftKey && !e.altKey && CLIPBOARD_KEYS.has(name ?? "")) return false;
  return name === undefined || !PREVIEW_CHORDS.has(name);
}

/** The protocol's key message for a key event, or undefined for one that isn't sent. */
export function keyMessage(e: KeyLike, down: boolean): KeyMessage | undefined {
  const key = keyName(e.key, e.code, e.shiftKey);
  if (key === undefined) return undefined;
  const altGraph = !!e.altGraph;
  return {
    key,
    mods: modsText({ ctrl: e.ctrlKey && !altGraph, alt: e.altKey && !altGraph, shift: e.shiftKey, meta: e.metaKey }),
    down,
  };
}

/**
 * Whether a key's default must be prevented in the hidden text field: the
 * keys that would move the focus or edit the field, but not the ones that
 * type, whose `input` event carries the text.
 */
export function preventsDefault(e: KeyLike): boolean {
  const name = keyName(e.key, e.code, e.shiftKey);
  if (name === undefined) return false;
  return [...name].length > 1 && name !== "space";
}

export interface PointerLike {
  clientX: number;
  clientY: number;
  button: number;
  ctrlKey: boolean;
  altKey: boolean;
  shiftKey: boolean;
  metaKey: boolean;
}

/** The protocol's pointer message for a pointer event. */
export function pointerMessage(
  kind: PointerMessage["pointer"],
  e: PointerLike,
  rect: RectLike,
  size: { width: number; height: number },
): PointerMessage {
  const { x, y } = toPoints(e.clientX, e.clientY, rect, size);
  const mods = modsText({ ctrl: e.ctrlKey, alt: e.altKey, shift: e.shiftKey, meta: e.metaKey });
  return kind === "move" ? { pointer: kind, x, y, mods } : { pointer: kind, x, y, button: buttonName(e.button), mods };
}

/** The scale picker's default: the display's devicePixelRatio, rounded to 1 or 2. */
export function defaultScale(devicePixelRatio: number): number {
  return devicePixelRatio >= 1.5 ? 2 : 1;
}

/** The size picker's presets, in points. */
export const SIZE_PRESETS: readonly { label: string; width: number; height: number }[] = [
  { label: "Phone", width: 390, height: 844 },
  { label: "Small phone", width: 320, height: 568 },
  { label: "Tablet", width: 768, height: 1024 },
  { label: "Laptop", width: 1280, height: 800 },
  { label: "Settings pane", width: 380, height: 520 },
];

/** Bytes of a base64 string (`atob`, without Buffer, which a page hasn't). */
export function base64Bytes(b64: string, atobFn: (s: string) => string): Uint8Array {
  const bin = atobFn(b64);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}
