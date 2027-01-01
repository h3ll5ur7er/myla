// The preview page's logic (src/preview/webview/logic.ts) and HTML
// (src/preview/html.ts), without a browser: frames in order, points at any
// scale and devicePixelRatio, the throttle, the wheel, which keys are VS
// Code's, and the content security policy. test/browser/ runs the page.
import { test } from "node:test";
import assert from "node:assert/strict";
import { previewHtml } from "../../src/preview/html.ts";
import {
  base64Bytes,
  defaultScale,
  editorOwnsKey,
  FrameSequencer,
  FrameThrottle,
  keyMessage,
  pointerMessage,
  preventsDefault,
  toPoints,
  wheelSteps,
  type KeyLike,
} from "../../src/preview/webview/logic.ts";

const delay = <T>(ms: number, v: T) => new Promise<T>((r) => setTimeout(() => r(v), ms));

test("frames are drawn in the order they came, though they decode out of order", async () => {
  const drawn: string[] = [];
  const errors: unknown[] = [];
  const seq = new FrameSequencer<string>((e) => errors.push(e));
  void seq.push(delay(40, "whole"), (v) => drawn.push(v));
  void seq.push(delay(5, "small 1"), (v) => drawn.push(v));
  void seq.push(Promise.reject(new Error("bad png")), (v) => drawn.push(v));
  void seq.push(delay(1, "small 2"), (v) => drawn.push(v));
  await seq.idle();
  assert.deepEqual(drawn, ["whole", "small 1", "small 2"]);
  assert.equal(errors.length, 1);
});

test("CSS pixels to points at any scale and devicePixelRatio", () => {
  // the canvas shows 380×520 points; its CSS box is the same size at any
  // scale (the backing store is what scale changes) and any devicePixelRatio
  const size = { width: 380, height: 520 };
  const rect = { left: 12, top: 40, width: 380, height: 520 };
  assert.deepEqual(toPoints(12, 40, rect, size), { x: 0, y: 0 });
  assert.deepEqual(toPoints(112.5, 90.25, rect, size), { x: 100.5, y: 50.25 });
  // a zoomed webview or a canvas shrunk to half: the same points
  assert.deepEqual(toPoints(12 + 50.25, 40 + 25.125, { ...rect, width: 190, height: 260 }, size), { x: 100.5, y: 50.25 });
  // a zero box (before the first frame) doesn't divide by zero
  assert.deepEqual(toPoints(5, 5, { left: 0, top: 0, width: 0, height: 0 }, size), { x: 5, y: 5 });
  const e = { clientX: 22, clientY: 50, button: 2, ctrlKey: true, altKey: false, shiftKey: false, metaKey: false };
  assert.deepEqual(pointerMessage("down", e, rect, size), { pointer: "down", x: 10, y: 10, button: "right", mods: "ctrl" });
  assert.deepEqual(pointerMessage("move", e, rect, size), { pointer: "move", x: 10, y: 10, mods: "ctrl" });
});

test("the throttle sends the last move once a frame, merges wheels, and flushes before a press", () => {
  const queued: (() => void)[] = [];
  const sent: number[] = [];
  const t = new FrameThrottle<number>((cb) => queued.push(cb), (v) => sent.push(v));
  t.push(1);
  t.push(2);
  t.push(3);
  assert.equal(queued.length, 1);
  queued.shift()!();
  assert.deepEqual(sent, [3]);
  t.push(4);
  t.flush();
  assert.deepEqual(sent, [3, 4]);
  queued.shift()!(); // nothing left to send
  assert.deepEqual(sent, [3, 4]);
  const sums: number[] = [];
  const w = new FrameThrottle<number>((cb) => queued.push(cb), (v) => sums.push(v), (a, b) => a + b);
  w.push(1);
  w.push(0.5);
  queued.shift()!();
  assert.deepEqual(sums, [1.5]);
});

test("wheel deltas in std.window's steps", () => {
  assert.deepEqual(wheelSteps(0, 100, 0), { dx: 0, dy: 1 });
  assert.deepEqual(wheelSteps(-50, 0, 0), { dx: -0.5, dy: 0 });
  assert.deepEqual(wheelSteps(0, 3, 1), { dx: 0, dy: 1 });
  assert.deepEqual(wheelSteps(0, -1, 2), { dx: 0, dy: -10 });
});

const key = (k: string, code: string, mods: Partial<KeyLike> = {}): KeyLike => ({
  key: k,
  code,
  ctrlKey: false,
  altKey: false,
  shiftKey: false,
  metaKey: false,
  ...mods,
});

test("VS Code keeps its keys: Ctrl/Cmd chords and F1; the preview gets the rest", () => {
  const editors = [
    key("p", "KeyP", { ctrlKey: true }),
    key("P", "KeyP", { metaKey: true, shiftKey: true }),
    key("s", "KeyS", { ctrlKey: true }),
    key("w", "KeyW", { metaKey: true }),
    key("Tab", "Tab", { ctrlKey: true }),
    key("`", "Backquote", { ctrlKey: true }),
    key("C", "KeyC", { ctrlKey: true, shiftKey: true }),
    key("v", "KeyV", { metaKey: true }),
    key("F1", "F1"),
  ];
  for (const k of editors) assert.ok(editorOwnsKey(k), JSON.stringify(k));
  const previews = [
    key("a", "KeyA"),
    key("Tab", "Tab"),
    key("Tab", "Tab", { shiftKey: true }),
    key("Escape", "Escape"),
    key("F5", "F5"),
    key("a", "KeyA", { ctrlKey: true }),
    key("c", "KeyC", { ctrlKey: true }),
    key("x", "KeyX", { ctrlKey: true }),
    key("v", "KeyV", { ctrlKey: true }),
    key("z", "KeyZ", { metaKey: true }),
    key("ArrowLeft", "ArrowLeft", { ctrlKey: true }),
    key("Backspace", "Backspace", { altKey: true }),
    // AltGr+Q types @ on a German layout: Ctrl+Alt on Windows
    key("@", "KeyQ", { ctrlKey: true, altKey: true, altGraph: true }),
  ];
  for (const k of previews) assert.ok(!editorOwnsKey(k), JSON.stringify(k));
});

test("key messages and which keys keep their default", () => {
  assert.deepEqual(keyMessage(key("A", "KeyA", { shiftKey: true }), true), { key: "a", mods: "shift", down: true });
  assert.deepEqual(keyMessage(key("Tab", "Tab", { shiftKey: true }), false), { key: "tab", mods: "shift", down: false });
  assert.deepEqual(keyMessage(key("@", "KeyQ", { ctrlKey: true, altKey: true, altGraph: true }), true), { key: "@", mods: "", down: true });
  assert.equal(keyMessage(key("Dead", "BracketLeft"), true), undefined);
  // typing keys keep their default, so the hidden field's input event carries the text
  assert.ok(!preventsDefault(key("a", "KeyA")));
  assert.ok(!preventsDefault(key(" ", "Space")));
  assert.ok(!preventsDefault(key("Dead", "BracketLeft")));
  // the rest would move the focus or edit the field
  for (const k of ["Tab", "Enter", "Backspace", "ArrowUp", "Escape", "F5", "PageDown"]) assert.ok(preventsDefault(key(k, k)), k);
});

test("the default scale follows the display", () => {
  assert.deepEqual([1, 1.25, 1.5, 2, 3].map(defaultScale), [1, 1, 2, 2, 2]);
});

test("base64 without Buffer", () => {
  assert.deepEqual([...base64Bytes("iVBORw==", atob)], [0x89, 0x50, 0x4e, 0x47]);
});

test("the page's content security policy: nothing remote, the script by nonce", () => {
  const html = previewHtml({ cspSource: "https://file+.vscode-resource.vscode-cdn.net", scriptUri: "S.js", styleUri: "S.css", nonce: "abc123", title: "a.my" });
  const csp = /Content-Security-Policy" content="([^"]*)"/.exec(html)![1];
  assert.equal(csp, "default-src 'none'; style-src https://file+.vscode-resource.vscode-cdn.net; script-src 'nonce-abc123'");
  assert.match(html, /<script nonce="abc123" src="S.js"><\/script>/);
  assert.equal((html.match(/<script/g) ?? []).length, 1);
  assert.doesNotMatch(html, /https?:\/\/(?!file\+)/);
  // a title is escaped
  assert.match(previewHtml({ cspSource: "x", scriptUri: "s", styleUri: "c", title: "<a&b>" }), /<title>&lt;a&amp;b&gt;<\/title>/);
});
