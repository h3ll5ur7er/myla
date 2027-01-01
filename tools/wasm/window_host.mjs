// tools/wasm/window_host.mjs — a Myla program with a window, built for
// wasm32-wasi, run in a page on a <canvas> (MYLA-1146, D344, D345).
//
//     import { canRunWindows, runWindowProgram } from "./window_host.mjs";
//     if (!canRunWindows()) { /* say so: the browser lacks JSPI */ }
//     const run = await runWindowProgram(canvasElement, fetch("counter.wasm"), { args: ["show"] });
//     await run.exit;          // the exit code, once the program ends
//     run.host.close();        // the window's close: a CLOSE event
//
// The program runs on the page's own thread. Its waits suspend it through
// the browsers' promise integration for wasm (JSPI: `WebAssembly.Suspending`
// around wasi.mjs's `poll_oneoff` and the clipboard's imports,
// `WebAssembly.promising` around `_start`), so the page goes on between
// events and an idle program costs nothing: no busy loop, a timer for the
// nearest of its timers, the canvas's events for the rest. A browser
// without JSPI can't run it (`canRunWindows`); a worker blocked on a shared
// buffer would need cross-origin isolation, which GitHub Pages can't give
// (D345).
//
// `PageCanvas` serves std.window's imports (canvas.mjs) with the <canvas>:
// its pixels the program's picture (`putImageData`; CSS shows it at the
// size asked for, or the container's with `fill`), the device pixel ratio
// its scale, a ResizeObserver its resizes, pointer events (captured while a
// button is down), the wheel in notches, keys by their DOM `key` and the
// text typed (composition and dead keys included), focus,
// `requestAnimationFrame` for frames, CSS cursors, `navigator.clipboard`
// where the browser allows it (ENOTSUP where not: std.window's
// `Unsupported`), the document's title; and the accessibility mirror over
// the canvas (mirror.mjs, MYLA-1588: `mirror: false` keeps none), whose
// elements then take the keys, the text and the focus, else a hidden
// <textarea> does.

import { compileError, Wasi } from "./wasi.mjs";
import { MemFs } from "./mem_fs.mjs";
import { visitorEnv, zoneFiles } from "./visitor.mjs";
import { WindowImports, KIND, keyCode, mods, ENOTSUP } from "./canvas.mjs";
import { PageMirror } from "./mirror.mjs";

// Whether this browser can run a window program: JSPI's two functions.
export function canRunWindows() {
  return typeof WebAssembly !== "undefined" && typeof WebAssembly.Suspending === "function" &&
    typeof WebAssembly.promising === "function";
}

// The keys whose default a page mustn't do while the canvas has the
// keyboard (focus moving, the page scrolling, going back).
const CAPTURED = new Set(["Tab", "Backspace", "ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "Home", "End", "PageUp",
  "PageDown", "Enter", "Escape", " ", "Delete"]);

// Whether a key press types its `key` as text: one character, with no
// control or command key (AltGr's, which browsers report as Control and
// Alt, does type).
function typesText(e) {
  if ([...e.key].length !== 1 || CAPTURED.has(e.key)) return false;
  return !(e.ctrlKey || e.metaKey) || (e.getModifierState && e.getModifierState("AltGraph"));
}

export class PageCanvas extends WindowImports {
  // `canvas`: the element; `fill`: its CSS size its container's (else the
  // size the program asks for); `title`: whether the program's title is
  // the document's.
  // `mirror`: an accessibility mirror kept over the canvas (MYLA-1588).
  constructor(canvas, { fill = false, title = true, mirror = true } = {}) {
    super();
    this.wantsMirror = mirror;
    this.hasFocus = false;
    this.canvas = canvas;
    this.fill = fill;
    this.setsTitle = title;
    this.ctx = canvas.getContext("2d", { willReadFrequently: false });
    this.rafPending = false;
    // an input method composes in the page's own element (`composer`, the
    // text before it its first `composedAt` units); `quiet` while this host
    // moves the DOM's focus out and back to end that
    this.composing = false;
    this.composer = null;
    this.composedAt = 0;
    this.quiet = false;
    this.cleanups = [];
    this.lastCss = [0, 0];
    this.frames = 0;
  }

  on(target, type, f, options) {
    target.addEventListener(type, f, options);
    this.cleanups.push(() => target.removeEventListener(type, f, options));
  }

  ratio() { return globalThis.devicePixelRatio || 1; }

  // The canvas's size in device pixels for a CSS size.
  devicePixels(cssW, cssH) {
    const r = this.ratio();
    return [Math.max(1, Math.round(cssW * r)), Math.max(1, Math.round(cssH * r))];
  }

  makeCanvas(width, height) {
    const c = this.canvas;
    if (this.fill) {
      // the container's size, the size asked for at first
      c.style.width = "100%";
      c.style.height = "100%";
      if (c.parentElement) {
        c.parentElement.style.width = `${width}px`;
        c.parentElement.style.height = `${height}px`;
      }
    } else {
      c.style.width = `${width}px`;
      c.style.height = `${height}px`;
    }
    c.style.touchAction = "none";
    c.style.outline = "none";
    const box = c.getBoundingClientRect();
    const cssW = this.fill && box.width > 0 ? box.width : width;
    const cssH = this.fill && box.height > 0 ? box.height : height;
    this.lastCss = [cssW, cssH];
    const [pw, ph] = this.devicePixels(cssW, cssH);
    c.width = pw;
    c.height = ph;
    this.listen();
    return [pw, ph, this.ratio()];
  }

  // The DOM's events as the program's. The keys and the keyboard's focus
  // are taken from the accessibility mirror (mirror.mjs, MYLA-1588) where
  // the page keeps one: its element of lib/ui's focus has the DOM's focus,
  // its fields' <input>s take the text typed; else from a hidden
  // <textarea> over the canvas, as before the mirror.
  listen() {
    const c = this.canvas;
    const parent = c.parentElement;
    if (parent && getComputedStyle(parent).position === "static") parent.style.position = "relative";
    let keys;
    if (this.wantsMirror) {
      this.mirror = new PageMirror(this, c);
      this.cleanups.push(() => this.mirror.close());
      keys = this.mirror.root;
    } else {
      // the keyboard and the text: a <textarea> over the canvas, transparent
      const input = document.createElement("textarea");
      input.setAttribute("aria-label", "the window's keyboard input");
      input.setAttribute("autocapitalize", "off");
      input.setAttribute("autocomplete", "off");
      input.setAttribute("spellcheck", "false");
      Object.assign(input.style, { position: "absolute", opacity: "0", width: "1px", height: "1px", padding: "0",
        border: "0", resize: "none", overflow: "hidden", pointerEvents: "none", left: "0", top: "0" });
      c.insertAdjacentElement("afterend", input);
      this.input = input;
      this.cleanups.push(() => input.remove());
      keys = input;
    }

    // a key the input method took is none of the program's (229: a touch
    // keyboard's, whose text comes by itself)
    const taken = (e) => e.isComposing || this.composing || e.key === "Process" || e.keyCode === 229;
    this.on(keys, "compositionstart", (e) => this.compositionStart(e.target));
    this.on(keys, "input", (e) => {
      if (this.composing && this.composer === e.target) this.compositionInput(e);
    });
    this.on(keys, "compositionend", (e) => this.compositionEnd(e.data || ""));

    this.on(keys, "keydown", (e) => {
      if (taken(e)) return;
      this.push([KIND.KEY, keyCode(e.key, e.keyCode), mods(e), 1]);
      if (CAPTURED.has(e.key) || /^F[0-9]+$/.test(e.key)) e.preventDefault();
      // a mirror's element that isn't a field takes no text of its own: the
      // key's character is the text the hidden <textarea> would have taken
      else if (this.mirror && e.target.tagName === "DIV" && typesText(e)) this.typed(e.key);
    });
    this.on(keys, "keyup", (e) => {
      if (taken(e)) return;
      this.push([KIND.KEY, keyCode(e.key, e.keyCode), mods(e), 0]);
    });
    if (this.mirror) {
      // the window has the keyboard while the mirror has the DOM's focus;
      // the focus moving inside it is lib/ui's focus moving, not the window's
      this.on(keys, "focusin", (e) => {
        if (this.hasFocus) return;
        this.hasFocus = true;
        this.push([KIND.FOCUS, 1, 0, 0]);
        if (e.target === keys) this.mirror.follow();
      });
      this.on(keys, "focusout", (e) => {
        if (this.quiet || this.mirror.contains(e.relatedTarget)) return;
        this.hasFocus = false;
        this.push([KIND.FOCUS, 0, 0, 0]);
      });
    } else {
      const input = keys;
      this.on(input, "input", (e) => {
        if (this.composing || e.isComposing) return;
        if (e.inputType === "insertText" || e.inputType === "insertReplacementText" || e.inputType === "insertFromPaste") {
          this.typed(e.data ?? input.value);
        }
        input.value = "";
      });
      this.on(input, "focus", () => {
        if (this.quiet) return;
        this.hasFocus = true;
        this.push([KIND.FOCUS, 1, 0, 0]);
      });
      this.on(input, "blur", () => {
        if (this.quiet) return;
        this.hasFocus = false;
        this.push([KIND.FOCUS, 0, 0, 0]);
      });
    }

    // the pointer, in the canvas's pixels (times 8)
    const at = (e) => {
      const r = c.getBoundingClientRect();
      const x = (e.clientX - r.left) * (c.width / (r.width || 1));
      const y = (e.clientY - r.top) * (c.height / (r.height || 1));
      return [Math.round(x * 8), Math.round(y * 8)];
    };
    this.on(c, "pointermove", (e) => {
      const [x, y] = at(e);
      this.push([KIND.MOVE, x, y, 0]);
    });
    this.on(c, "pointerdown", (e) => {
      const [x, y] = at(e);
      c.setPointerCapture(e.pointerId);
      this.push([KIND.MOVE, x, y, 0]);
      this.push([KIND.BUTTON, (e.button + 1) | 256, x, y]);
      // the keyboard follows the click, without scrolling the page
      if (this.mirror) {
        if (!this.mirror.contains(document.activeElement)) this.mirror.focusEl(this.mirror.keyTarget());
      } else if (document.activeElement !== this.input) {
        this.input.focus({ preventScroll: true });
      }
      e.preventDefault();
    });
    this.on(c, "pointerup", (e) => {
      const [x, y] = at(e);
      if (c.hasPointerCapture(e.pointerId)) c.releasePointerCapture(e.pointerId);
      this.push([KIND.BUTTON, e.button + 1, x, y]);
    });
    this.on(c, "contextmenu", (e) => e.preventDefault());
    // the wheel in notches: a line is a third of one, a page one, 100 CSS
    // pixels one (Chromium's notch)
    this.on(c, "wheel", (e) => {
      const k = e.deltaMode === 1 ? 1 / 3 : e.deltaMode === 2 ? 1 : 1 / 100;
      this.push([KIND.WHEEL, Math.round(e.deltaX * k * 120), Math.round(e.deltaY * k * 120), 0]);
      e.preventDefault();
    }, { passive: false });

    // its size: the CSS box (the container's with `fill`) times the device
    // pixel ratio, which a zoom changes too. (Not the observer's
    // device-pixel-content-box: Chromium's emulated scale factors leave it
    // in CSS pixels.)
    this.reportedW = c.width;
    this.reportedH = c.height;
    this.reportedRatio = this.ratio();
    const report = () => {
      const r = c.getBoundingClientRect();
      const [pw, ph] = this.devicePixels(c.clientWidth || r.width, c.clientHeight || r.height);
      const ratio = this.ratio();
      if (pw > 0 && ph > 0 && (pw !== this.reportedW || ph !== this.reportedH || ratio !== this.reportedRatio)) {
        this.reportedW = pw;
        this.reportedH = ph;
        this.reportedRatio = ratio;
        this.resized(pw, ph, ratio);
      }
      if (this.mirror) this.mirror.layout();
    };
    const observer = new ResizeObserver(report);
    observer.observe(c);
    this.cleanups.push(() => observer.disconnect());
    // a zoom: the ratio's media query no longer matches
    const watchRatio = () => {
      const mq = matchMedia(`(resolution: ${this.ratio()}dppx)`);
      const changed = () => { report(); watchRatio(); };
      mq.addEventListener("change", changed, { once: true });
      this.cleanups.push(() => mq.removeEventListener("change", changed));
    };
    watchRatio();
  }

  // ---- an input method -------------------------------------------------------
  //
  // The browser composes in an element of the page: the mirror's <input> or
  // <textarea> of the focused field, or the hidden <textarea>. What it
  // composes is given to the program as it changes (once the program says
  // where text is typed), which draws it; what it types in the end as text.
  // The element stands at the program's caret meanwhile, one line high and
  // narrow, so that the browser scrolls its own caret into it: that is where
  // it tells the system the caret is, and the list of candidates opens.

  compositionStart(el) {
    this.composing = true;
    this.composer = el;
    this.composedAt = Math.min(el.selectionStart ?? 0, el.selectionEnd ?? 0);
    this.placeComposer();
  }

  compositionInput(e) {
    if (!this.textPlace) return;
    const el = this.composer;
    // `data` is the whole composition; the caret in it where the element's is
    const text = e.data ?? "";
    this.composed(text, Math.max(0, Math.min(text.length, (el.selectionEnd ?? 0) - this.composedAt)));
  }

  compositionEnd(text) {
    if (!this.composing) return;
    const el = this.composer;
    this.composing = false;
    this.composer = null;
    if (this.mirror) this.mirror.composedIn(el);
    else el.value = "";
    if (this.quiet) return;      // the program ended it: the text is its own
    if (text.length > 0) this.typed(text);
    else if (this.textPlace) this.composed("", 0);
  }

  // The program ended the composition itself (a click, a key): the
  // element's is ended by its focus going and coming back, its text not
  // given.
  dropComposition() {
    const el = this.composer;
    if (!this.composing || !el) return;
    this.quiet = true;
    try {
      el.blur();
      if (this.composing) this.compositionEnd("");
      if (this.mirror) this.mirror.focusEl(el);
      else el.focus({ preventScroll: true });
    } finally {
      this.quiet = false;
    }
  }

  // Where text is typed changed: the hidden <textarea> goes there, and asks
  // for a touch screen's keyboard only while there is such a place (the
  // mirror's fields are elements of their own: focused, they ask).
  showTextPlace() {
    const p = this.textPlace;
    if (this.input) {
      this.input.setAttribute("inputmode", p.typed ? "text" : "none");
      if (p.typed) this.standAt(this.input);
    }
    this.placeComposer();
  }

  placeComposer() {
    if (this.composing && this.mirror && this.composer && this.textPlace && this.textPlace.typed) this.standAt(this.composer);
  }

  // The element `el` at the program's caret, on the canvas.
  standAt(el) {
    const c = this.canvas;
    const p = this.textPlace;
    const box = c.getBoundingClientRect();
    const q = box.width / (c.width || 1);
    const h = Math.max(1, p.h * q);
    Object.assign(el.style, { width: "2em", height: `${h}px`, lineHeight: `${h}px`, fontSize: `${Math.max(1, h * 0.8)}px` });
    const now = el.getBoundingClientRect();
    const by = (name, want, got) => { el.style[name] = `${(parseFloat(el.style[name]) || 0) + want - got}px`; };
    by("left", box.left + p.x * q, now.left);
    by("top", box.top + p.y * q, now.top);
  }

  // Text typed: a TEXT record a code point.
  typed(text) {
    for (const ch of text) this.push([KIND.TEXT, ch.codePointAt(0), 0, 0]);
  }

  // The canvas's pixels made the program's picture's size, what fits kept.
  refit(width, height) {
    const c = this.canvas;
    let keep = null;
    if (this.width > 0 && this.height > 0) {
      keep = this.ctx.getImageData(0, 0, Math.min(this.width, width), Math.min(this.height, height));
    }
    c.width = width;
    c.height = height;
    if (keep) this.ctx.putImageData(keep, 0, 0);
    this.width = width;
    this.height = height;
  }

  draw(rgba, x, y, w, h) {
    this.ctx.putImageData(new ImageData(rgba, w, h), x, y);
    this.frames++;
  }

  pixels() {
    return this.ctx.getImageData(0, 0, this.width, this.height).data;
  }

  requestFrame() {
    if (this.rafPending || this.isClosed) return;
    this.rafPending = true;
    requestAnimationFrame((t) => {
      this.rafPending = false;
      this.push([KIND.FRAME, Math.round(t), 0, 0]);
    });
  }

  showTitle(text) {
    if (this.setsTitle) document.title = text;
  }

  showCursor(css) {
    this.canvas.style.cursor = css;
  }

  // The picture as a CSS cursor, `scale` of its pixels a CSS pixel; the arrow
  // where the browser won't show it (one past 128 pixels, say).
  showCursorPicture(rgba, width, height, x, y) {
    const whole = document.createElement("canvas");
    [whole.width, whole.height] = [width, height];
    whole.getContext("2d").putImageData(new ImageData(rgba, width, height), 0, 0);
    const part = document.createElement("canvas");
    part.width = Math.max(1, Math.round(width / this.scale));
    part.height = Math.max(1, Math.round(height / this.scale));
    part.getContext("2d").drawImage(whole, 0, 0, part.width, part.height);
    this.showCursor(`url(${part.toDataURL()}) ${Math.floor(x / this.scale)} ${Math.floor(y / this.scale)}, default`);
  }

  closed() {
    for (const f of this.cleanups) f();
    this.cleanups = [];
  }

  // The window's close button: a CLOSE event for the program.
  close() {
    this.push([KIND.CLOSE, 0, 0, 0]);
  }

  // The imports, the clipboard's suspending the program while the browser
  // answers (its permission, its promise).
  imports() {
    const imp = super.imports();
    const w = imp.myla_window;
    w.clipboard_set = new WebAssembly.Suspending(async (ptr, len) => {
      const text = this.dec.decode(new Uint8Array(this.memory.buffer, ptr, len).slice());
      try {
        await navigator.clipboard.writeText(text);
        return 0;
      } catch {
        return ENOTSUP;
      }
    });
    w.clipboard_get = new WebAssembly.Suspending(async (buf, cap, out) => {
      let bytes = this.clip;
      if (bytes === null) {
        try {
          bytes = this.enc.encode(await navigator.clipboard.readText());
        } catch {
          return ENOTSUP;
        }
      }
      return this.clipInto(bytes, buf, cap, out);
    });
    return imp;
  }
}

// The visitor's wish for less motion, as lib/ui reads it (MYLA-1852).
export function motionWanted() {
  const less = typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches;
  return less ? { MYLA_UI_MOTION: "reduced" } : {};
}

// The program of `source` (a Response, the bytes, or a compiled Module)
// run with a window on `canvas`: `args` its arguments after its name,
// `files` the files it sees (a MemFs's: `{"path": text or bytes}`), `env`
// its environment over the visitor's languages and time zone, `stdout`
// and `stderr` given what it writes, `mirror` whether the page keeps an
// accessibility mirror over the canvas. Gives `{ host, exit }`: the canvas's
// host and a promise of the exit code (a trap is a runtime error on
// stderr and 1, as myla.mjs has it). Throws where `canRunWindows()` is
// false.
export async function runWindowProgram(canvas, source, { args = [], files = {}, env = {}, fill = false, title = true,
  mirror = true, stdout = () => {}, stderr = () => {} } = {}) {
  if (!canRunWindows()) throw new Error("this browser can't run a window program: it has no WebAssembly JSPI");
  let module = await source;
  try {
    if (typeof Response !== "undefined" && module instanceof Response) module = await WebAssembly.compileStreaming(module);
    else if (!(module instanceof WebAssembly.Module)) module = await WebAssembly.compile(module);
  } catch (e) {
    throw compileError(e);
  }
  const dec = new TextDecoder();
  const wasi = new Wasi({ args: ["program", ...args], env: { PWD: "/", ...visitorEnv(), ...motionWanted(), ...env },
    fs: new MemFs(files, { lazy: zoneFiles }), jspi: true, stdin: () => 0, stdout: (u8) => stdout(dec.decode(u8)), stderr: (u8) => stderr(dec.decode(u8)) });
  const host = new PageCanvas(canvas, { fill, title, mirror }).attach(wasi);
  const instance = await WebAssembly.instantiate(module, { ...wasi.imports(), ...host.imports() });
  const exit = wasi.startAsync(instance).catch((e) => {
    if (!(e instanceof WebAssembly.RuntimeError || e instanceof RangeError)) throw e;
    stderr(/call stack/i.test(e.message) ? "runtime error: stack overflow\n" : `runtime error: ${e.message}\n`);
    return 1;
  }).finally(() => host.closed());
  return { host, exit, wasi };
}
