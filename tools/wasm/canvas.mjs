// tools/wasm/canvas.mjs — std.window's imports for a wasm program, and a
// fake canvas that serves them under Node (MYLA-1107, MYLA-1145, D344):
// what a program's window asks of its host. `WindowImports` holds what
// every host shares (the event queue, the waitable descriptor the program's
// poller watches, the imports themselves); `FakeCanvas` keeps the picture
// in memory for the suites (run.mjs serves it to a module that imports
// `myla_window`); a page's `PageCanvas` (window_host.mjs) wraps a real
// <canvas>.
//
// The imports, module `myla_window` (every number an i32, pointers into the
// program's memory; each gives WASI's errno, 0 when it went well), in
// lib/std/platform/platform_wasm.my's order (W_WIN_OPEN = 32 on):
//
//   open(width, height, out)        the canvas of width x height CSS pixels
//                                   made; the descriptor the program's
//                                   poller watches written at out (ready
//                                   while events wait); its first event a
//                                   RESIZE with its size in pixels
//   size(out)                       its width, height (pixels) and scale
//                                   (device pixels per CSS pixel, x 1000)
//   present(ptr, x, y, w, h, width, height)  the rectangle (x, y, w, h)
//                                   of the width x height RGBA picture at
//                                   ptr shown (a canvas's putImageData),
//                                   the canvas's pixels made the picture's
//                                   size first if they aren't (what fits
//                                   kept): the program's picture decides
//   take(buf, cap, out)             up to `cap` events written at buf, four
//                                   i32 words each [kind][a][b][c]; how
//                                   many at out
//   title(ptr, len)                 the title, UTF-8 (a page's document's)
//   frame()                         one FRAME event at the next animation
//                                   frame
//   cursor(shape)                   std.window's `Cursor` number: CURSORS
//   cursor_picture(ptr, width, height, x, y)  the RGBA picture at ptr as the
//                                   pointer, which points with its pixel
//                                   (x, y), until the next cursor()
//   clipboard_set(ptr, len)         the clipboard's text (ENOTSUP when the
//                                   browser refuses)
//   clipboard_get(buf, cap, out)    the clipboard's text at buf, its whole
//                                   length at out; a text longer than cap
//                                   kept for the next call
//   grab(buf, width, height)        the canvas's pixels, RGBA, at buf
//   close()                         no more events
//   access(ptr, len, buf, cap, out) the accessibility mirror (MYLA-1588,
//                                   mirror.mjs): the message of `len`
//                                   bytes at ptr applied (none for 0); at
//                                   out the descriptor of its actions'
//                                   queue (ready while actions wait), and
//                                   with cap > 0 at out + 4 the length of
//                                   the actions waiting, taken and written
//                                   at buf when they fit (else kept for the
//                                   next call); ENOTSUP for a host without
//                                   a mirror (a fake canvas unless asked)
//   text_input(how, x, y, w, h)     where text is typed (MYLA-1875): how's
//                                   bits 1 it is typed at all, 2 it is
//                                   secret, 4 it has many lines; the
//                                   caret's box in pixels. 8: what the
//                                   input method composes is dropped, the
//                                   place kept. From the first call on a
//                                   composition is given as it goes on
//
// The events' kinds (lib/std/window/page.my decodes them; positions in
// pixels times 8): RESIZE (w, h, scale x 1000), KEY (code, mods, pressed:
// `keyCode`'s code of the DOM's `key`), TEXT (a code point), MOVE (x, y),
// BUTTON (button | pressed << 8, x, y; 1 left, 2 middle, 3 right, 4 back,
// 5 forward), WHEEL (dx x 120, dy x 120, in notches right and down),
// FOCUS (on), CLOSE, FRAME (ms), COMPOSE (how many code points are being
// composed, the caret after how many; 0: none now) and after it so many
// COMPOSED (a code point). `node tools/wasm/canvas.mjs` runs the
// fake's own checks.

import { MirrorModel } from "./mirror.mjs";

export const KIND = { RESIZE: 1, KEY: 2, TEXT: 3, MOVE: 4, BUTTON: 5, WHEEL: 6, FOCUS: 7, CLOSE: 8, FRAME: 9,
  COMPOSE: 10, COMPOSED: 11 };
// the DOM's names of std.window's named keys, in `Key`'s order
export const NAMED_KEYS = ["Enter", "Tab", "Backspace", "Escape", "ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "Home",
  "End", "PageUp", "PageDown", "Insert", "Delete", "Shift", "Control", "Alt", "Meta", "CapsLock"];
// std.window's cursors, in `Cursor`'s order, as CSS cursors
export const CURSORS = ["default", "text", "pointer", "ew-resize", "ns-resize", "nwse-resize", "nesw-resize", "move",
  "not-allowed", "wait", "progress", "crosshair", "none"];
// a FakeCanvas script's pause until a picture is shown
export const WAIT = 0;
export const NAMED = 0x110000;
export const F_KEYS = 0x120000;
export const UNKNOWN = 0x130000;
// WASI's errnos the imports give
const EBADF = 8;
const EBUSY = 10;
const EINVAL = 28;
export const ENOTSUP = 58;

// A DOM KeyboardEvent's `key` as the KEY event's code: one character its
// code point, lower case (shift is in the modifiers); a named key NAMED plus
// its index; F1 to F24 F_KEYS + n; else UNKNOWN plus the event's `keyCode`.
// A space is " " (std.window's `space`).
export function keyCode(key, code = 0) {
  const cps = [...key];
  if (cps.length === 1) return cps[0].toLowerCase().codePointAt(0);
  const i = NAMED_KEYS.indexOf(key);
  if (i >= 0) return NAMED + i;
  const f = /^F([0-9]+)$/.exec(key);
  if (f) return F_KEYS + Number(f[1]);
  return UNKNOWN + (code & 0xffff);
}

// A modifier mask of a DOM event: shift 1, control 2, alt 4, meta 8.
export function mods(e) {
  return (e.shiftKey ? 1 : 0) | (e.ctrlKey ? 2 : 0) | (e.altKey ? 4 : 0) | (e.metaKey ? 8 : 0);
}

// What a host of std.window's imports shares. A subclass gives `makeCanvas
// (width, height)` the canvas's [pixel width, pixel height, scale],
// `refit(width, height)` its pixels made that size (what fits kept, `width`
// and `height` set), `draw(rgba, x, y, w, h)` (the rectangle's pixels,
// copied out of the program's memory), `pixels()` the whole picture, and
// may give
// `requestFrame()`, `showTitle(text)`, `showCursor(css)`, `showCursorPicture(rgba,
// width, height, x, y)`, `writeClipboard(text)`
// and `readClipboard()` (a page's are promises: JSPI suspends the program
// for them), `closed()`.
export class WindowImports {
  constructor() {
    this.wasi = null;
    this.fd = null;
    this.queue = [];
    this.waiters = [];
    this.width = 0;
    this.height = 0;
    this.scale = 1;
    this.titleText = "";
    this.cursorName = CURSORS[0];
    this.frameAsked = false;
    this.isClosed = false;
    this.presented = 0;
    this.clip = null;           // a text longer than the program's buffer, kept
    this.mirror = null;         // the accessibility mirror, where the host keeps one
    this.mirrorFd = null;
    this.mirrorKept = null;     // actions longer than the program's buffer, kept
    this.textPlace = null;      // what `text_input` last said, null before
    this.enc = new TextEncoder();
    this.dec = new TextDecoder();
  }

  // Serve the program of `wasi` (the program's memory and its descriptors).
  attach(wasi) {
    this.wasi = wasi;
    return this;
  }

  get memory() { return this.wasi.memory; }
  view() { return new DataView(this.memory.buffer); }

  // An event given to the program after those before it: [kind, a, b, c].
  push(event) {
    if (this.isClosed) return;
    this.queue.push(event.map((w) => w | 0));
    this.wake();
  }

  // The size changed: the canvas's pixels and the scale, a RESIZE.
  // (The canvas's own pixels follow at the program's next present.)
  resized(width, height, scale) {
    this.scale = scale;
    this.push([KIND.RESIZE, width, height, Math.round(scale * 1000)]);
  }

  // The program's poller asks (wasi.mjs `addWaitable`).
  ready() { return this.queue.length > 0; }
  whenReady() { return new Promise((resolve) => this.waiters.push(resolve)); }
  wake() {
    const w = this.waiters;
    this.waiters = [];
    for (const f of w) f();
  }
  stalled() {
    // (`fatal`: wasi.mjs passes it through instead of making it an errno)
    throw Object.assign(new Error("std.window: the program waits for an event and its host has none to give"),
      { fatal: true });
  }

  // The text an input method composes now, the caret after `caret` of its
  // UTF-16 units.
  composed(text, caret) {
    const cps = [...text];
    this.push([KIND.COMPOSE, cps.length, [...text.slice(0, caret)].length, 0]);
    for (const ch of cps) this.push([KIND.COMPOSED, ch.codePointAt(0), 0, 0]);
  }

  takeInto(buf, cap, out) {
    const n = Math.min(cap, this.queue.length);
    const v = this.view();
    for (let i = 0; i < n; i++) {
      this.queue[i].forEach((word, k) => v.setInt32(buf + 16 * i + 4 * k, word, true));
    }
    this.queue.splice(0, n);
    v.setInt32(out, n, true);
    return 0;
  }

  // The clipboard's text written for the program: its length at out, the
  // text kept when it doesn't fit.
  clipInto(bytes, buf, cap, out) {
    this.view().setInt32(out, bytes.length, true);
    if (bytes.length <= cap) {
      new Uint8Array(this.memory.buffer, buf, bytes.length).set(bytes);
      this.clip = null;
    } else {
      this.clip = bytes;
    }
    return 0;
  }

  imports() {
    return {
      myla_window: {
        open: (width, height, out) => {
          if (this.fd !== null) return EBUSY;
          if (width < 1 || height < 1) return EINVAL;
          this.fd = this.wasi.addWaitable(this);
          const [pw, ph, scale] = this.makeCanvas(width, height);
          this.queue.unshift([KIND.RESIZE, pw, ph, Math.round(scale * 1000)]);
          this.width = pw;
          this.height = ph;
          this.scale = scale;
          this.view().setInt32(out, this.fd, true);
          return 0;
        },
        size: (out) => {
          const v = this.view();
          v.setInt32(out, this.width, true);
          v.setInt32(out + 4, this.height, true);
          v.setInt32(out + 8, Math.round(this.scale * 1000), true);
          return 0;
        },
        present: (ptr, x, y, w, h, width, height) => {
          if (this.fd === null) return EBADF;
          if (x < 0 || y < 0 || x + w > width || y + h > height) return EINVAL;
          if (width !== this.width || height !== this.height) this.refit(width, height);
          const src = new Uint8ClampedArray(this.memory.buffer);
          const rgba = new Uint8ClampedArray(w * h * 4);
          for (let row = 0; row < h; row++) {
            const from = ptr + ((y + row) * width + x) * 4;
            rgba.set(src.subarray(from, from + w * 4), row * w * 4);
          }
          this.draw(rgba, x, y, w, h);
          this.presented++;
          return 0;
        },
        take: (buf, cap, out) => this.takeInto(buf, cap, out),
        title: (ptr, len) => {
          this.titleText = this.dec.decode(new Uint8Array(this.memory.buffer, ptr, len).slice());
          this.showTitle(this.titleText);
          return 0;
        },
        frame: () => {
          this.frameAsked = true;
          this.requestFrame();
          return 0;
        },
        cursor: (shape) => {
          this.cursorName = CURSORS[shape] ?? CURSORS[0];
          this.showCursor(this.cursorName);
          return 0;
        },
        cursor_picture: (ptr, width, height, x, y) => {
          this.cursorName = `picture ${width}x${height} ${x},${y}`;
          this.showCursorPicture(new Uint8ClampedArray(this.memory.buffer, ptr, width * height * 4).slice(), width, height, x, y);
          return 0;
        },
        clipboard_set: (ptr, len) => {
          this.writeClipboard(this.dec.decode(new Uint8Array(this.memory.buffer, ptr, len).slice()));
          return 0;
        },
        clipboard_get: (buf, cap, out) => {
          const bytes = this.clip ?? this.enc.encode(this.readClipboard());
          return this.clipInto(bytes, buf, cap, out);
        },
        grab: (buf, width, height) => {
          if (width !== this.width || height !== this.height) return EINVAL;
          new Uint8Array(this.memory.buffer, buf, width * height * 4).set(this.pixels());
          return 0;
        },
        close: () => {
          this.isClosed = true;
          this.queue = [];
          this.closed();
          return 0;
        },
        text_input: (how, x, y, w, h) => {
          if (how & 8) {
            this.dropComposition();
          } else {
            this.textPlace = { typed: (how & 1) !== 0, secret: (how & 2) !== 0, lines: (how & 4) !== 0, x, y, w, h };
            this.showTextPlace();
          }
          return 0;
        },
        access: (ptr, len, buf, cap, out) => {
          const m = this.mirror;
          if (!m || this.isClosed) return ENOTSUP;
          if (this.mirrorFd === null) this.mirrorFd = this.wasi.addWaitable(m);
          if (len > 0) {
            try {
              m.apply(this.dec.decode(new Uint8Array(this.memory.buffer, ptr, len).slice()));
            } catch (e) {
              console.error(`the accessibility mirror: ${e && e.stack || e}`);
              return EINVAL;
            }
          }
          const v = this.view();
          v.setInt32(out, this.mirrorFd, true);
          if (cap <= 0) {
            v.setInt32(out + 4, 0, true);
            return 0;
          }
          const bytes = this.mirrorKept ?? this.enc.encode(m.takeActions());
          v.setInt32(out + 4, bytes.length, true);
          if (bytes.length <= cap) {
            new Uint8Array(this.memory.buffer, buf, bytes.length).set(bytes);
            this.mirrorKept = null;
          } else {
            this.mirrorKept = bytes;
          }
          return 0;
        },
      },
    };
  }

  // What a subclass may give.
  requestFrame() {}
  showTextPlace() {}
  dropComposition() {}
  showTitle(_text) {}
  showCursor(_css) {}
  showCursorPicture(_rgba, _width, _height, _x, _y) {}
  writeClipboard(_text) {}
  readClipboard() { return ""; }
  closed() {}
}

// The canvas in memory, for the suites under Node: a picture of the scale
// `scale` times the size asked for (white at first), the events `events`
// queued after the first RESIZE, a FRAME given when one was asked for and
// no event waits (as std.window's headless window does), a clipboard of its
// own. `frames` keeps the picture after each `present`. A scripted event
// `[WAIT]` (kind 0, the fake's own) holds the events after it until the
// program shows a picture: a script's "close once the window is drawn".
export class FakeCanvas extends WindowImports {
  constructor({ scale = 1, events = [], keepFrames = false, mirror = false } = {}) {
    super();
    if (mirror) this.mirror = new FakeMirror(this);
    this.scale = scale;
    this.queue = events.map((e) => e.map((w) => w | 0));
    this.picture = null;
    this.keepFrames = keepFrames;
    this.frames = [];
    this.clipboardText = "";
    this.cursorPicture = null;
  }

  makeCanvas(width, height) {
    const pw = Math.round(width * this.scale);
    const ph = Math.round(height * this.scale);
    this.picture = new Uint8ClampedArray(pw * ph * 4).fill(255);
    return [pw, ph, this.scale];
  }

  draw(rgba, x, y, w, h) {
    for (let row = 0; row < h; row++) {
      this.picture.set(rgba.subarray(row * w * 4, (row + 1) * w * 4), ((y + row) * this.width + x) * 4);
    }
    if (this.keepFrames) this.frames.push(this.picture.slice());
    // a picture shown lets the events after a WAIT through
    if (this.queue.length > 0 && this.queue[0][0] === WAIT) this.queue.shift();
  }

  pixels() { return this.picture; }

  // How many events can be given now: those before a WAIT.
  available() {
    const i = this.queue.findIndex((e) => e[0] === WAIT);
    return i < 0 ? this.queue.length : i;
  }

  ready() { return this.available() > 0 || this.frameAsked; }

  takeInto(buf, cap, out) {
    if (this.available() === 0 && this.frameAsked) {
      this.frameAsked = false;
      this.queue.unshift([KIND.FRAME, 0, 0, 0]);
    }
    return super.takeInto(buf, Math.min(cap, this.available()), out);
  }

  // The picture made `width` by `height`: what fits kept, the rest white
  // (as std.window's headless window does on a resize).
  refit(width, height) {
    const old = this.picture;
    this.picture = new Uint8ClampedArray(width * height * 4).fill(255);
    const n = Math.min(width, this.width) * 4;
    for (let row = 0; row < Math.min(height, this.height); row++) {
      this.picture.set(old.subarray(row * this.width * 4, row * this.width * 4 + n), row * width * 4);
    }
    this.width = width;
    this.height = height;
  }

  showCursorPicture(rgba) { this.cursorPicture = rgba; }
  writeClipboard(text) { this.clipboardText = text; }
  readClipboard() { return this.clipboardText; }
}

// The accessibility mirror of a fake canvas made with `mirror: true`
// (MYLA-1588): the model alone (mirror.mjs's `MirrorModel`), each message
// kept as the program sent it; no action ever comes.
export class FakeMirror {
  constructor(host) {
    this.host = host;
    this.model = new MirrorModel();
    this.log = [];
  }

  apply(text) {
    this.model.apply(JSON.parse(text));
    this.log.push(text);
  }

  takeActions() { return ""; }
  ready() { return false; }
  whenReady() { return new Promise(() => {}); }
  stalled() { this.host.stalled(); }
}

// The fake's own checks, on a memory of its own standing for a program's.
function selfTest() {
  const assert = (c, what) => { if (!c) throw new Error(what); };
  const fds = [];
  const wasi = { memory: new WebAssembly.Memory({ initial: 1 }), addWaitable: (w) => { fds.push(w); return 7; } };
  const c = new FakeCanvas({ scale: 2, events: [[KIND.KEY, keyCode("A"), mods({ ctrlKey: true }), 1]] }).attach(wasi);
  const m = new Uint8Array(wasi.memory.buffer);
  const imp = c.imports().myla_window;
  const v = c.view();
  assert(imp.open(2, 1, 0) === 0 && v.getInt32(0, true) === 7 && fds[0] === c, "open");
  assert(imp.open(2, 1, 0) === EBUSY, "one window");
  imp.size(0);
  assert(v.getInt32(0, true) === 4 && v.getInt32(4, true) === 2 && v.getInt32(8, true) === 2000, "size");
  // a 2x1 rectangle at (1, 1) of a 4x2 picture of the program's
  for (let i = 0; i < 32; i++) m[100 + i] = i;
  imp.present(100, 1, 1, 2, 1, 4, 2);
  assert(c.picture[(1 * 4 + 1) * 4] === 20 && c.picture[(1 * 4 + 2) * 4 + 3] === 27 && c.picture[0] === 255, "present");
  c.push([KIND.KEY, keyCode("Escape"), 0, 1]);
  imp.frame();
  assert(c.ready(), "ready");
  assert(imp.take(200, 2, 196) === 0 && v.getInt32(196, true) === 2 && v.getInt32(200, true) === KIND.RESIZE &&
    v.getInt32(216 + 4, true) === 97 && v.getInt32(216 + 8, true) === 2, "take the first two");
  imp.take(200, 8, 196);
  assert(v.getInt32(196, true) === 1 && v.getInt32(204, true) === NAMED + 3, "take the rest");
  imp.take(200, 8, 196);
  assert(v.getInt32(196, true) === 1 && v.getInt32(200, true) === KIND.FRAME, "a frame once nothing waits");
  imp.take(200, 8, 196);
  assert(v.getInt32(196, true) === 0 && !c.ready(), "nothing left");
  m.set(new TextEncoder().encode("héllo"), 300);
  imp.title(300, 6);
  assert(c.titleText === "héllo", "title");
  imp.clipboard_set(300, 6);
  assert(imp.clipboard_get(400, 3, 396) === 0 && v.getInt32(396, true) === 6 && c.clip !== null, "a long text kept");
  assert(imp.clipboard_get(400, 6, 396) === 0 && new TextDecoder().decode(m.subarray(400, 406)) === "héllo", "clipboard");
  imp.cursor(2);
  assert(c.cursorName === "pointer", "cursor");
  imp.grab(500, 4, 2);
  assert(m[500 + (1 * 4 + 1) * 4] === 20, "grab");
  imp.text_input(5, 1, 2, 3, 4);
  assert(c.textPlace.typed && !c.textPlace.secret && c.textPlace.lines && c.textPlace.h === 4, "text_input");
  c.composed("a😀b", 3);
  assert(c.queue.length === 4 && c.queue[0].join() === `${KIND.COMPOSE},3,2,0` && c.queue[2][1] === 0x1f600, "composed");
  assert(keyCode("F5") === F_KEYS + 5 && keyCode("😀") === 0x1f600 && keyCode("Dead", 229) === UNKNOWN + 229 &&
    keyCode(" ") === 32, "keyCode");
  console.log("canvas.mjs: ok");
}

if (typeof process !== "undefined" && import.meta.url === `file://${process.argv[1]}`) selfTest();
