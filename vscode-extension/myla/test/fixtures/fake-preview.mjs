#!/usr/bin/env node
// A stand-in for the `myla` CLI's preview (docs/Project/Editor-plan.md, the
// protocol of `myla preview`), for the tests and for trying the panel before
// the real process exists: point `myla.cliPath` at a script that runs
// `node fake-preview.mjs "$@"`.
//
//   fake-preview.mjs preview <file> --list         two previews as JSON (or the check's diagnostic, below)
//   fake-preview.mjs preview <file> [--only name]  serves one on stdio
//
// Served: `hello`, a first frame (a PNG made here: a background and three
// rectangles), after each pointer `down` a small damaged frame (a square at
// the click toggles its colour), a whole frame on `resize`, `theme` and `redraw`, a
// `tree` when asked, a `cursor` as the pointer enters or leaves the first
// rectangle, a `clipboard` ("fake copy") on Ctrl+C and a `paste` on Ctrl+V (its
// answer is in the log), an `error` (then exit 1) on the key `f9`; it ends on
// `quit` or when its standard input closes.
//
// Environment:
//   FAKE_PREVIEW_DELAY=ms         wait this long before the hello (a slow build)
//   FAKE_PREVIEW_FRAME_DELAY=ms   and this long between the hello and the first frame
//   FAKE_PREVIEW_CRASH=1          after the first frame, write a panic and exit 101
//   FAKE_PREVIEW_CHECK_ERROR=1    `--list` prints a diagnostic and fails
//   FAKE_PREVIEW_BUILD_ERROR=1    `preview` prints a diagnostic and fails before the hello
//   FAKE_PREVIEW_IGNORE_QUIT=1    ignore `quit` and the end of stdin (to test the kill)
//   FAKE_PREVIEW_LOG=file         append `pid <pid>` and every line received to this file
import { appendFileSync } from "node:fs";
import { resolve } from "node:path";
import { deflateSync } from "node:zlib";

const env = process.env;
const [command, file, ...rest] = process.argv.slice(2);

const PREVIEWS = [
  { name: "counter_at_three", title: "counter_at_three", line: 3, column: 1, width: 200, height: 120, scale: null, kind: "view" },
  { name: "settings_dark", title: "Settings, dark", line: 8, column: 1, width: 380, height: 520, scale: null, kind: "model" },
];

function diagnostic(stage) {
  return `${stage} error: unknown name 'conter_view'\n  --> ${file}:5:12\n   |\n 5 |     return conter_view(3)\n   |            ^^^^^^^^^^^\n`;
}

if (command !== "preview" || !file) {
  process.stderr.write(`usage: fake-preview.mjs preview <file> [--list] [--only name] [--font file] [--stdlib dir]\n`);
  process.exit(2);
}
if (rest.includes("--list")) {
  // as `myla preview --list`: the check's errors and 1, else the previews
  if (env.FAKE_PREVIEW_CHECK_ERROR) {
    process.stderr.write(diagnostic("type"));
    process.exit(1);
  }
  process.stdout.write(`${JSON.stringify(PREVIEWS)}\n`);
  process.exit(0);
}

// --- a PNG encoder: 8-bit RGBA, no filter, zlib ---------------------------------

const CRC = new Int32Array(256).map((_, n) => {
  let c = n;
  for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
  return c;
});
function crc32(bytes) {
  let c = -1;
  for (const b of bytes) c = CRC[(c ^ b) & 0xff] ^ (c >>> 8);
  return (c ^ -1) >>> 0;
}
function chunk(type, data) {
  const out = Buffer.alloc(12 + data.length);
  out.writeUInt32BE(data.length, 0);
  out.write(type, 4, "latin1");
  data.copy(out, 8);
  out.writeUInt32BE(crc32(out.subarray(4, 8 + data.length)), 8 + data.length);
  return out;
}
/** A PNG of `w`×`h` pixels whose colour at (x, y) is `rgba(x, y)`. */
export function png(w, h, rgba) {
  const raw = Buffer.alloc((w * 4 + 1) * h);
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) raw.set(rgba(x, y), y * (w * 4 + 1) + 1 + x * 4);
  }
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(w, 0);
  ihdr.writeUInt32BE(h, 4);
  ihdr.set([8, 6, 0, 0, 0], 8);
  const sig = Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]);
  return Buffer.concat([sig, chunk("IHDR", ihdr), chunk("IDAT", deflateSync(raw)), chunk("IEND", Buffer.alloc(0))]);
}

// --- the picture ------------------------------------------------------------------

const only = rest.includes("--only") ? rest[rest.indexOf("--only") + 1] : undefined;
const preview = PREVIEWS.find((p) => p.name === only) ?? PREVIEWS[0];
let width = preview.width; // points
let height = preview.height;
let scale = 1;
let theme = "light";
let cursor = "default";
const SQUARE = 16; // points: the grid of squares a click toggles
const toggled = new Set();

const RECTS = [
  { x: 10, y: 10, w: 60, h: 30, rgba: [220, 50, 47, 255] },
  { x: 80, y: 10, w: 60, h: 30, rgba: [38, 139, 210, 255] },
  { x: 10, y: 50, w: 130, h: 20, rgba: [133, 153, 0, 255] },
];

/** The colour of the point (px, py) in points. */
function colourAt(px, py) {
  const cell = `${Math.floor(px / SQUARE)},${Math.floor(py / SQUARE)}`;
  if (toggled.has(cell)) return [255, 200, 0, 255];
  for (const r of RECTS) if (px >= r.x && px < r.x + r.w && py >= r.y && py < r.y + r.h) return r.rgba;
  return theme === "dark" ? [30, 30, 30, 255] : [243, 243, 243, 255];
}

/** A frame of the rectangle x, y, w, h in pixels. */
function frame(x, y, w, h) {
  const image = png(w, h, (ix, iy) => colourAt((x + ix) / scale, (y + iy) / scale));
  const W = Math.round(width * scale);
  const H = Math.round(height * scale);
  send({ frame: { width: W, height: H, scale, x, y, w, h, png: image.toString("base64") } });
}
const whole = () => frame(0, 0, Math.round(width * scale), Math.round(height * scale));

function send(message) {
  process.stdout.write(`${JSON.stringify(message)}\n`);
}

// --- serving ------------------------------------------------------------------------

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let ready = false;
const queued = [];

function handle(message) {
  if (message.quit) {
    if (!env.FAKE_PREVIEW_IGNORE_QUIT) process.exit(0);
    return;
  }
  if (message.resize) {
    width = message.resize.width;
    height = message.resize.height;
    scale = message.resize.scale;
    whole();
  } else if (message.theme) {
    theme = message.theme;
    whole();
  } else if (message.pointer === "down") {
    const cx = Math.floor(message.x / SQUARE);
    const cy = Math.floor(message.y / SQUARE);
    const cell = `${cx},${cy}`;
    if (toggled.has(cell)) toggled.delete(cell);
    else toggled.add(cell);
    const px = Math.round(cx * SQUARE * scale);
    const py = Math.round(cy * SQUARE * scale);
    const size = Math.round(SQUARE * scale);
    const w = Math.min(size, Math.round(width * scale) - px);
    const h = Math.min(size, Math.round(height * scale) - py);
    if (w > 0 && h > 0) frame(px, py, w, h);
  } else if (message.pointer === "move") {
    const r = RECTS[0];
    const over = message.x >= r.x && message.x < r.x + r.w && message.y >= r.y && message.y < r.y + r.h ? "text" : "default";
    if (over !== cursor) send({ cursor: (cursor = over) });
  } else if (message.key === "c" && message.mods === "ctrl" && message.down) {
    send({ clipboard: "fake copy" });
  } else if (message.key === "v" && message.mods === "ctrl" && message.down) {
    send({ paste: true });
  } else if (message.redraw) {
    whole();
  } else if (message.key === "f9" && message.down !== false) {
    send({ error: { message: "the fake preview failed on purpose", file: resolve(file), line: 3, column: 5 } });
    process.exit(1);
  } else if (message.tree) {
    send({ tree: { role: "window", label: preview.title, children: RECTS.map((r, i) => ({ role: "group", label: `rect ${i}`, rect: [r.x, r.y, r.w, r.h] })) } });
  }
}

if (env.FAKE_PREVIEW_LOG) appendFileSync(env.FAKE_PREVIEW_LOG, `pid ${process.pid}\n`);
let buffered = "";
process.stdin.setEncoding("utf8");
process.stdin.on("data", (d) => {
  buffered += d;
  let at;
  while ((at = buffered.indexOf("\n")) >= 0) {
    const line = buffered.slice(0, at);
    buffered = buffered.slice(at + 1);
    if (env.FAKE_PREVIEW_LOG) appendFileSync(env.FAKE_PREVIEW_LOG, `${line}\n`);
    let message;
    try {
      message = JSON.parse(line);
    } catch {
      process.stderr.write(`fake-preview: not JSON: ${line}\n`);
      continue;
    }
    if (ready) handle(message);
    else queued.push(message);
  }
});
let stdinEnded = false;
process.stdin.on("end", () => {
  stdinEnded = true;
  if (ready && !env.FAKE_PREVIEW_IGNORE_QUIT) process.exit(0);
});
if (env.FAKE_PREVIEW_IGNORE_QUIT) process.on("SIGTERM", () => undefined);

await sleep(Number(env.FAKE_PREVIEW_DELAY ?? 0));
if (env.FAKE_PREVIEW_BUILD_ERROR) {
  process.stderr.write(diagnostic("check"));
  process.exit(1);
}
send({ hello: { protocol: 1, previews: PREVIEWS, showing: preview.name } });
await sleep(Number(env.FAKE_PREVIEW_FRAME_DELAY ?? 0));
// a size and a theme sent before the first frame count for it (the panel
// sends them as it starts the process)
while (queued.length && (queued[0].resize || queued[0].theme || "locale" in queued[0] || queued[0].bridge)) {
  const m = queued.shift();
  if ("locale" in m || m.bridge) continue; // nothing to translate, nothing copied yet
  if (m.resize) [width, height, scale] = [m.resize.width, m.resize.height, m.resize.scale];
  else theme = m.theme;
}
whole();
ready = true;
for (const m of queued.splice(0)) handle(m);
if (stdinEnded && !env.FAKE_PREVIEW_IGNORE_QUIT) process.exit(0);
if (env.FAKE_PREVIEW_CRASH) {
  await sleep(50);
  process.stderr.write("panic: index 7 out of range for a list of 3\n  --> fake.my:12:5\n");
  process.exit(101);
}
// stay alive until quit or the end of stdin
setInterval(() => undefined, 1 << 30);
