// tools/wasm/canvas.mjs — std.window's imports in a page, and a fake canvas
// that serves them under Node (MYLA-1107): what a wasm program's window
// asks of its host, whichever way the host drives its loop (the three
// candidates of tasks/GUI/MYLA-1107.md differ only in how the program
// waits, not in these).
//
// The imports, module `myla_window` (every number an i32, pointers into
// the program's memory):
//
//   size(out)                       the canvas's width, height and scale
//                                   (dots per CSS pixel, times 1000) at out
//   present(ptr, x, y, w, h, width) the rectangle (x, y, w, h) of the RGBA
//                                   picture at ptr, `width` pixels a row,
//                                   shown (putImageData of it)
//   take(buf, cap)                  up to `cap` events written at buf, four
//                                   i32 words each [kind][a][b][c]: how many
//   title(ptr, len)                 the page's title, UTF-8
//   frame()                         one frame asked for: a FRAME event at
//                                   the next animation frame
//
// The events' kinds (std.window's `Event`s; positions in pixels, times 8
// for an eighth of a pixel): RESIZE (w, h, scale*1000), KEY (code, mods,
// pressed: the key's `KeyboardEvent.key` as a code point when it is one
// character, else NAMED_KEYS' index + 0x110000), TEXT (a code point), MOVE
// (x*8, y*8), BUTTON (button, pressed, x*8 | y*8 << 16), WHEEL (dx*120,
// dy*120), FOCUS (on), CLOSE, FRAME (ms).
//
// `FakeCanvas` keeps the picture and queues what `inject` gives, so that a
// burn test can compare the "browser's" picture with the headless one; a
// page's `PageCanvas` (later, with the candidate chosen) wraps a real
// <canvas>. `node tools/wasm/canvas.mjs` runs the fake's own checks.

export const KIND = { RESIZE: 1, KEY: 2, TEXT: 3, MOVE: 4, BUTTON: 5, WHEEL: 6, FOCUS: 7, CLOSE: 8, FRAME: 9 };
export const NAMED_KEYS = ["Enter", "Tab", "Backspace", "Escape", "ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "Home",
  "End", "PageUp", "PageDown", "Insert", "Delete", "Shift", "Control", "Alt", "Meta", "CapsLock"];

// A DOM KeyboardEvent's `key` as the KEY event's code: one character its
// code point, a named key 0x110000 plus its index, F1 to F24 0x120000 + n.
export function keyCode(key) {
  const cps = [...key];
  if (cps.length === 1) return cps[0].codePointAt(0);
  const i = NAMED_KEYS.indexOf(key);
  if (i >= 0) return 0x110000 + i;
  const f = /^F([0-9]+)$/.exec(key);
  if (f) return 0x120000 + Number(f[1]);
  return 0x130000;
}

// A modifier mask of a DOM event: shift 1, control 2, alt 4, meta 8.
export function mods(e) {
  return (e.shiftKey ? 1 : 0) | (e.ctrlKey ? 2 : 0) | (e.altKey ? 4 : 0) | (e.metaKey ? 8 : 0);
}

export class FakeCanvas {
  constructor(width, height, scale = 1) {
    this.width = width;
    this.height = height;
    this.scale = scale;
    this.picture = new Uint8ClampedArray(width * height * 4).fill(255);
    this.queue = [[KIND.RESIZE, width, height, Math.round(scale * 1000)]];
    this.titleText = "";
    this.frameWanted = false;
    this.presented = 0;
    this.memory = null;          // the program's, once it runs
  }

  // An event given to the program after those before it: [kind, a, b, c].
  inject(event) {
    this.queue.push(event);
  }

  view() { return new DataView(this.memory.buffer); }

  imports() {
    return {
      myla_window: {
        size: (out) => {
          const v = this.view();
          v.setInt32(out, this.width, true);
          v.setInt32(out + 4, this.height, true);
          v.setInt32(out + 8, Math.round(this.scale * 1000), true);
        },
        present: (ptr, x, y, w, h, width) => {
          const src = new Uint8Array(this.memory.buffer);
          for (let row = 0; row < h; row++) {
            const from = ptr + ((y + row) * width + x) * 4;
            this.picture.set(src.subarray(from, from + w * 4), ((y + row) * this.width + x) * 4);
          }
          this.presented++;
        },
        take: (buf, cap) => {
          if (this.queue.length === 0 && this.frameWanted) {
            this.frameWanted = false;
            this.queue.push([KIND.FRAME, 0, 0, 0]);
          }
          const n = Math.min(cap, this.queue.length);
          const v = this.view();
          for (let i = 0; i < n; i++) {
            this.queue[i].forEach((word, k) => v.setInt32(buf + 16 * i + 4 * k, word, true));
          }
          this.queue.splice(0, n);
          return n;
        },
        title: (ptr, len) => {
          this.titleText = new TextDecoder().decode(new Uint8Array(this.memory.buffer, ptr, len));
        },
        frame: () => { this.frameWanted = true; },
      },
    };
  }
}

// The fake's own checks, on a memory of its own standing for a program's.
function selfTest() {
  const assert = (c, what) => { if (!c) throw new Error(what); };
  const c = new FakeCanvas(4, 2, 2);
  c.memory = new WebAssembly.Memory({ initial: 1 });
  const m = new Uint8Array(c.memory.buffer);
  const imp = c.imports().myla_window;
  imp.size(0);
  const v = c.view();
  assert(v.getInt32(0, true) === 4 && v.getInt32(4, true) === 2 && v.getInt32(8, true) === 2000, "size");
  // a 2x1 rectangle at (1, 1) of a 4x2 picture of the program's
  for (let i = 0; i < 32; i++) m[100 + i] = i;
  imp.present(100, 1, 1, 2, 1, 4);
  assert(c.picture[(1 * 4 + 1) * 4] === 20 && c.picture[(1 * 4 + 2) * 4 + 3] === 27 && c.picture[0] === 255, "present");
  c.inject([KIND.KEY, keyCode("a"), mods({ ctrlKey: true }), 1]);
  c.inject([KIND.KEY, keyCode("Escape"), 0, 1]);
  imp.frame();
  assert(imp.take(200, 2) === 2 && v.getInt32(200, true) === KIND.RESIZE && v.getInt32(216 + 4, true) === 97 &&
    v.getInt32(216 + 8, true) === 2, "take the first two");
  assert(imp.take(200, 8) === 1 && v.getInt32(204, true) === 0x110003, "take the rest");
  assert(imp.take(200, 8) === 1 && v.getInt32(200, true) === KIND.FRAME, "a frame once nothing waits");
  assert(imp.take(200, 8) === 0, "nothing left");
  m.set(new TextEncoder().encode("héllo"), 300);
  imp.title(300, 6);
  assert(c.titleText === "héllo", "title");
  assert(keyCode("F5") === 0x120005 && keyCode("😀") === 0x1f600 && keyCode("Dead") === 0x130000, "keyCode");
  console.log("canvas.mjs: ok");
}

if (import.meta.url === `file://${process.argv[1]}`) selfTest();
