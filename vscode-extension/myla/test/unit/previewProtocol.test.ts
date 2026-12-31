// The preview protocol (src/preview/protocol.ts) and its client
// (src/preview/client.ts): the line framing, the messages, the key names,
// `--list`, and the recorded session of the real process when it exists.
import { test } from "node:test";
import assert from "node:assert/strict";
import * as fs from "node:fs";
import * as path from "node:path";
import { EventEmitter } from "node:events";
import { PassThrough } from "node:stream";
import { LineSplitter, listPreviews, PreviewClient, previewCommand, type ChildLike } from "../../src/preview/client.ts";
import {
  buttonName,
  cssCursor,
  encode,
  frameGeometry,
  isToProcess,
  keyName,
  modsText,
  parseMessage,
  parsePreviewList,
  PROTOCOL_VERSION,
  type FromProcess,
} from "../../src/preview/protocol.ts";

const EXTENSION = path.resolve(import.meta.dirname, "..", "..");
const FAKE = path.join(EXTENSION, "test", "fixtures", "fake-preview.mjs");
const REPO = path.resolve(EXTENSION, "..", "..");
const RECORDED = path.join(REPO, "tests", "burn", "data", "preview", "session-1.jsonl");
const NODE = { command: process.execPath, args: [FAKE] };

function split(chunks: (string | Buffer)[]): string[] {
  const lines: string[] = [];
  const s = new LineSplitter((l) => lines.push(l));
  for (const c of chunks) s.push(c);
  s.end();
  return lines;
}

test("lines: split and joined chunks, CRLF, a last line without its end", () => {
  assert.deepEqual(split(['{"a":', '1}\n{"b"', ":2}\n"]), ['{"a":1}', '{"b":2}']);
  assert.deepEqual(split(["x\ny\r\nz"]), ["x", "y", "z"]);
  assert.deepEqual(split(["\n\n"]), ["", ""]);
  // a character split across chunks
  const bytes = Buffer.from("é\n", "utf8");
  assert.deepEqual(split([bytes.subarray(0, 1), bytes.subarray(1)]), ["é"]);
});

test("lines: a megabyte line in 64 KiB pieces", () => {
  const png = Buffer.alloc(768 * 1024, 7).toString("base64"); // a megabyte of base64
  const line = JSON.stringify({ frame: { width: 760, height: 1040, scale: 2, x: 0, y: 0, w: 760, h: 1040, png } });
  const data = Buffer.from(`${line}\n{"tree":true}\n`);
  const chunks: Buffer[] = [];
  for (let i = 0; i < data.length; i += 65536) chunks.push(data.subarray(i, i + 65536));
  const lines = split(chunks);
  assert.equal(lines.length, 2);
  assert.ok(lines[0].length > 1_000_000);
  const m = parseMessage(lines[0]);
  assert.ok("frame" in m && m.frame.png === png);
});

test("messages: every kind, and garbage reported not thrown", () => {
  const hello = parseMessage('{"hello":{"protocol":1,"previews":[{"name":"a","title":"A","line":3,"column":1,"width":10,"height":20,"scale":null,"kind":"view"}],"showing":"a"}}');
  assert.deepEqual(hello, { hello: { protocol: 1, previews: [{ name: "a", title: "A", line: 3, column: 1, width: 10, height: 20, kind: "view" }], showing: "a" } });
  const frame = parseMessage('{"frame":{"width":4,"height":2,"scale":2,"x":0,"y":0,"w":4,"h":2,"png":"AA=="}}');
  assert.ok("frame" in frame);
  assert.deepEqual(parseMessage('{"error":{"message":"boom","file":"a.my","line":3}}'), { error: { message: "boom", file: "a.my", line: 3 } });
  assert.deepEqual(parseMessage('{"tree":{"role":"window"}}'), { tree: { role: "window" } });
  assert.deepEqual(parseMessage('{"cursor":"resize-horizontal"}'), { cursor: "resize-horizontal" });
  assert.deepEqual(parseMessage('{"clipboard":"a\\nb"}'), { clipboard: "a\nb" });
  assert.deepEqual(parseMessage('{"paste":true}'), { paste: true });
  for (const bad of ['{"cursor":3}', '{"clipboard":null}', '{"paste":false}', "", "nope", "[1]", "null", '{"frame":{"width":1}}', '{"what":1}', '{"error":{}}', '{"hello":{"protocol":1,"previews":5}}']) {
    const m = parseMessage(bad);
    assert.ok("invalid" in m, `${bad}: ${JSON.stringify(m)}`);
  }
  // a long bad line is shortened in the report
  const long = parseMessage(`{${"x".repeat(5000)}`);
  assert.ok("invalid" in long && long.line.length < 300);
});

test("messages to the process: one line each, and recognised", () => {
  assert.equal(encode({ quit: true }), '{"quit":true}\n');
  const sent = [
    { pointer: "down", x: 1, y: 2, button: "left", mods: "" },
    { scroll: { x: 1, y: 2, dx: 0, dy: -1 } },
    { key: "tab", mods: "shift", down: true },
    { text: "é" },
    { resize: { width: 380, height: 520, scale: 2 } },
    { theme: "dark" },
    { locale: "" },
    { bridge: "clipboard" },
    { clipboard: "" },
    { tree: true },
    { quit: true },
  ];
  for (const m of sent) assert.ok(isToProcess(m), JSON.stringify(m));
  assert.ok(!isToProcess({ pointer: "drag", x: 1, y: 2 }));
  assert.ok(!isToProcess({ theme: "blue" }));
  assert.ok(!isToProcess({ locale: 1 }));
  assert.ok(!isToProcess({ bridge: "selection" }));
  assert.ok(!isToProcess({ clipboard: null }));
});

test("cursors: CSS's names, the arrow for one of a later program", () => {
  assert.deepEqual(["default", "text", "pointer", "resize-horizontal", "resize-vertical", "resize-top-left", "resize-top-right"].map(cssCursor), ["default", "text", "pointer", "ew-resize", "ns-resize", "nwse-resize", "nesw-resize"]);
  assert.deepEqual(["hologram", "constructor", "url(https://x)"].map(cssCursor), ["default", "default", "default"]);
  // every name the host writes (lib/ui/host.my) is known here
  const host = fs.readFileSync(path.join(REPO, "lib", "ui", "host.my"), "utf8");
  const names = [...host.slice(host.indexOf("fun cursor_name(")).split("\n}\n")[0].matchAll(/=> "([a-z-]+)"/g)].map((m) => m[1]);
  assert.ok(names.length >= 12, names.join());
  for (const n of names) assert.ok(n === "default" || cssCursor(n) !== "default", n);
});

test("frame geometry: pixels on the canvas, points in CSS", () => {
  assert.deepEqual(frameGeometry({ width: 760, height: 1040, scale: 2, x: 16, y: 32, w: 32, h: 32, png: "" }), {
    canvasWidth: 760,
    canvasHeight: 1040,
    cssWidth: 380,
    cssHeight: 520,
    x: 16,
    y: 32,
  });
});

test("keys: std.window's names from the browser's", () => {
  const cases: [string, string, boolean, string | undefined][] = [
    ["a", "KeyA", false, "a"],
    ["A", "KeyA", true, "a"],
    ["!", "Digit1", true, "1"],
    ["?", "Slash", true, "/"],
    [" ", "Space", false, "space"],
    ["Tab", "Tab", false, "tab"],
    ["Enter", "Enter", false, "enter"],
    ["ArrowLeft", "ArrowLeft", false, "left"],
    ["PageDown", "PageDown", false, "pagedown"],
    ["F5", "F5", false, "f5"],
    ["F24", "F24", false, "f24"],
    ["Control", "ControlLeft", false, "control"],
    ["Meta", "MetaLeft", false, "meta"],
    ["é", "Digit2", false, "é"],
    ["Dead", "BracketLeft", false, undefined],
    ["Process", "KeyA", false, undefined],
    ["AudioVolumeUp", "AudioVolumeUp", false, undefined],
  ];
  for (const [key, code, shift, want] of cases) assert.equal(keyName(key, code, shift), want, `${key} ${code}`);
  assert.equal(modsText({ ctrl: true, alt: false, shift: true, meta: false }), "ctrl+shift");
  assert.equal(modsText({ ctrl: false, alt: true, shift: true, meta: true }), "alt+shift+meta");
  assert.equal(modsText({ ctrl: false, alt: false, shift: false, meta: false }), "");
  assert.deepEqual([0, 1, 2, 3, 4, 5].map(buttonName), ["left", "middle", "right", "back", "forward", "button6"]);
});

test("--list: the listing's shapes", () => {
  // examples/ui_settings.my's, as build/myla prints it, and one with a scale; sizes and scale not given are null
  assert.deepEqual(
    parsePreviewList(
      '[{"name":"settings_preview","title":"Settings","line":160,"column":1,"width":360,"height":520,"scale":null,"kind":"model"},' +
        '{"name":"p","title":"p","line":3,"column":5,"width":null,"height":null,"scale":2,"kind":"view"}]',
    ),
    [
      { name: "settings_preview", title: "Settings", line: 160, column: 1, width: 360, height: 520, kind: "model" },
      { name: "p", title: "p", line: 3, column: 5, width: 0, height: 0, scale: 2, kind: "view" },
    ],
  );
  assert.ok("invalid" in (parsePreviewList('{"previews":[]}') as object));
  assert.ok("invalid" in (parsePreviewList("oops") as object));
  assert.ok("invalid" in (parsePreviewList('[{"title":"no name"}]') as object));
});

test("listPreviews runs `preview --list` and reads it", async () => {
  const list = await listPreviews(NODE, "/w/a.my");
  assert.ok(Array.isArray(list), JSON.stringify(list));
  assert.deepEqual(
    list.map((p) => [p.name, p.title, p.line, p.column, p.width, p.height, p.kind]),
    [
      ["counter_at_three", "counter_at_three", 3, 1, 200, 120, "view"],
      ["settings_dark", "Settings, dark", 8, 1, 380, 520, "model"],
    ],
  );
  const missing = await listPreviews({ command: path.join(EXTENSION, "no-such-myla"), args: [] }, "/w/a.my");
  assert.ok("error" in missing && /no-such-myla/.test(missing.error), JSON.stringify(missing));
  const failing = await listPreviews({ command: process.execPath, args: ["-e", "console.error('check error: no'); process.exit(1)"] }, "a.my");
  assert.deepEqual(failing, { error: "check error: no" });
});

test("the command lines", () => {
  const cli = { command: "C:\\myla\\build\\myla.exe", args: [] };
  assert.deepEqual(previewCommand(cli, "C:\\w\\a.my", { only: "p" }, { stdlib: "C:\\myla\\lib" }).args, ["preview", "C:\\w\\a.my", "--only", "p", "--stdlib", "C:\\myla\\lib"]);
  assert.deepEqual(previewCommand(cli, "a.my", { list: true }).args, ["preview", "a.my", "--list"]);
  assert.deepEqual(previewCommand(cli, "a.my", {}).args, ["preview", "a.my"]);
});

/** A child process made of streams, for the client. */
function fakeChild(): ChildLike & { stdinData: string[]; exit(code: number | null): void; out: PassThrough; err: PassThrough } {
  const ee = new EventEmitter();
  const stdin = new PassThrough();
  const out = new PassThrough();
  const err = new PassThrough();
  const stdinData: string[] = [];
  stdin.on("data", (d) => stdinData.push(d.toString()));
  const child = Object.assign(ee, {
    pid: 4242,
    stdin,
    stdout: out,
    stderr: err,
    exitCode: null,
    signalCode: null,
    kill: () => true,
    stdinData,
    out,
    err,
    exit(code: number | null) {
      out.end();
      ee.emit("exit", code, null);
    },
  });
  return child as unknown as ReturnType<typeof fakeChild>;
}

test("the client: messages in order, invalid lines, stderr, the exit after the last message", async () => {
  const child = fakeChild();
  const got: string[] = [];
  const client = new PreviewClient(child, {
    message: (m: FromProcess) => got.push(Object.keys(m)[0]),
    invalid: (i) => got.push(`invalid: ${i.invalid.split(":")[0]}`),
    exit: (e) => got.push(`exit ${e.code}`),
  });
  assert.ok(client.send({ theme: "dark" }));
  child.out.write('{"hello":{"protocol":1,"previews":[],"showing":""}}\n{"fra');
  child.out.write('me":{"width":1,"height":1,"scale":1,"x":0,"y":0,"w":1,"h":1,"png":""}}\ngarbage\n');
  child.err.write("panic: oh\n");
  child.out.write('{"error":{"message":"m"}}');
  child.exit(1);
  const exit = await client.whenExited();
  assert.equal(exit.code, 1);
  assert.deepEqual(got, ["hello", "frame", "invalid: not JSON", "error", "exit 1"]);
  assert.equal(client.stderr, "panic: oh\n");
  assert.deepEqual(child.stdinData, ['{"theme":"dark"}\n']);
  assert.equal(client.send({ quit: true }), false);
});

test("the client against the fake process: hello, frame, a click's small frame, quit", async () => {
  const { spawnProcess } = await import("../../src/preview/client.ts");
  const child = spawnProcess(process.execPath, [FAKE, "preview", "x.my"], {});
  const frames: { w: number; h: number; x: number }[] = [];
  let hello: unknown;
  const client = new PreviewClient(child, {
    message: (m) => {
      if ("hello" in m) hello = m.hello;
      if ("frame" in m) {
        frames.push({ w: m.frame.w, h: m.frame.h, x: m.frame.x });
        if (frames.length === 1) client.send({ pointer: "down", x: 20, y: 20, button: "left", mods: "" });
        if (frames.length === 2) void client.end();
      }
    },
  });
  const exit = await client.whenExited();
  assert.equal(exit.code, 0);
  assert.equal((hello as { protocol: number }).protocol, PROTOCOL_VERSION);
  assert.deepEqual(frames, [
    { w: 200, h: 120, x: 0 },
    { w: 16, h: 16, x: 16 },
  ]);
});

test("the client ends a process that ignores quit: killed after the grace", async () => {
  const { spawnProcess } = await import("../../src/preview/client.ts");
  const child = spawnProcess(process.execPath, [FAKE, "preview", "x.my"], { env: { ...process.env, FAKE_PREVIEW_IGNORE_QUIT: "1" } });
  const client = new PreviewClient(child, {});
  await new Promise<void>((resolve) => child.stdout?.once("data", () => resolve()));
  const t0 = Date.now();
  const exit = await client.end(200);
  assert.ok(exit.signal === "SIGTERM" || exit.signal === "SIGKILL", JSON.stringify(exit));
  assert.ok(Date.now() - t0 >= 190);
  assert.throws(() => process.kill(child.pid!, 0), /ESRCH/);
});

test(
  "the recorded session of the real process replays (tests/burn/data/preview/session-1.jsonl)",
  { skip: !fs.existsSync(RECORDED) && "no recorded session: scripts/record_preview_session.py makes tests/burn/data/preview/session-1.jsonl" },
  () => {
    const records = fs
      .readFileSync(RECORDED, "utf8")
      .split("\n")
      .filter((l) => l.trim())
      .map((l) => JSON.parse(l) as { dir: "in" | "out"; ms: number; line: string });
    const out: FromProcess[] = [];
    // the process's lines as one stream in odd pieces, as a pipe gives them
    const stream = Buffer.from(records.filter((r) => r.dir === "out").map((r) => `${r.line}\n`).join(""));
    const splitter = new LineSplitter((line) => {
      const m = parseMessage(line);
      assert.ok(!("invalid" in m), `${(m as { invalid: string }).invalid}: ${line.slice(0, 200)}`);
      out.push(m as FromProcess);
    });
    for (let i = 0; i < stream.length; i += 4093) splitter.push(stream.subarray(i, i + 4093));
    splitter.end();
    for (const r of records.filter((x) => x.dir === "in")) assert.ok(isToProcess(JSON.parse(r.line)), r.line);
    assert.ok(out.length > 0 && "hello" in out[0], "the first message is the hello");
    assert.equal((out[0] as { hello: { protocol: number } }).hello.protocol, PROTOCOL_VERSION);
    const frames = out.filter((m) => "frame" in m).map((m) => (m as { frame: { width: number; height: number; x: number; y: number; w: number; h: number; png: string } }).frame);
    assert.ok(frames.length > 0, "a frame");
    // the tree: nodes in order with their role, label and rectangle in points
    const trees = out.filter((m) => "tree" in m).map((m) => (m as { tree: { nodes: { role: string; w: number }[] } }).tree);
    assert.ok(trees.length > 0, "a tree");
    for (const t of trees) assert.ok(t.nodes.length > 0 && t.nodes.every((n) => typeof n.role === "string" && n.w >= 0), JSON.stringify(t).slice(0, 200));
    // a redraw sent is answered by a whole frame
    const redraw = records.findIndex((r) => r.dir === "in" && JSON.parse(r.line).redraw === true);
    if (redraw >= 0) {
      const next = records.slice(redraw).find((r) => r.dir === "out" && r.line.startsWith('{"frame"'));
      const f = (parseMessage(next!.line) as { frame: { x: number; y: number; w: number; h: number; width: number; height: number } }).frame;
      assert.deepEqual([f.x, f.y, f.w, f.h], [0, 0, f.width, f.height]);
    }
    for (const f of frames) {
      const png = Buffer.from(f.png, "base64");
      assert.deepEqual([...png.subarray(1, 4)], [80, 78, 71], "a PNG");
      // the IHDR's size is the damaged rectangle's
      assert.deepEqual([png.readUInt32BE(16), png.readUInt32BE(20)], [f.w, f.h]);
      assert.ok(f.x >= 0 && f.y >= 0 && f.x + f.w <= f.width && f.y + f.h <= f.height, JSON.stringify({ ...f, png: "…" }));
    }
  },
);
