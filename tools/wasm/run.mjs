// run.mjs — runs a Myla program built for wasm32-wasi under Node, through
// the WASI shim of wasi.mjs over the host's files (MYLA-158):
//
//     node tools/wasm/run.mjs program.wasm [args…]
//
// The program sees the host's `/` as its root, the working directory as
// `PWD`, the environment and the arguments (the module's path first); its
// exit code is the process's. A trap the program didn't report itself ends
// it as a runtime error does natively: the engine's call stack running out
// as `runtime error: stack overflow`, anything else as `runtime error:
// <the engine's message>`, with exit code 1 (MYLA-261, as myla.mjs).

import { readFileSync, writeFileSync } from "node:fs";
import { compileError, Wasi } from "./wasi.mjs";
import { NodeFs, nodeStdio } from "./node_fs.mjs";
import { FakeCanvas } from "./canvas.mjs";

// `--argv0 NAME` first: the name the program sees as its argv[0] (the test
// harness gives the native binaries' one, MYLA-268), else the file's.
let given = process.argv.slice(2);
let argv0 = null;
if (given[0] === "--argv0" && given.length >= 2) {
  argv0 = given[1];
  given = given.slice(2);
}
const [file, ...rest] = given;
if (!file) {
  process.stderr.write("usage: node run.mjs program.wasm [args…]\n");
  process.exit(2);
}
// the working directory as the program sees it (`PWD`): Node's, or, when it
// was removed (so Node can't say), the one the shell left in the environment,
// which the program then finds gone (MYLA-281)
let pwd;
try {
  pwd = process.cwd();
} catch {
  pwd = process.env.PWD ?? "";
}
// on Windows the program's `/` is the root of the working directory's drive
// (Node reads a path from `/` there), so its working directory is the same
// path without the drive and with `/` (MYLA-940)
if (process.platform === "win32") pwd = pwd.replace(/^[A-Za-z]:/, "").replaceAll("\\", "/");
const wasi = new Wasi({ args: [argv0 ?? file, ...rest], env: { ...process.env, PWD: pwd }, fs: new NodeFs(), ...nodeStdio });
let module;
try {
  module = new WebAssembly.Module(readFileSync(file));
} catch (e) {
  const why = compileError(e);
  if (why === e) throw e;
  process.stderr.write(`error: ${why.message}\n`);
  process.exit(1);
}
// a program that opens a window (MYLA-1145) gets canvas.mjs's fake: at the
// scale MYLA_CANVAS_SCALE (1), with the events of the JSON file
// MYLA_CANVAS_EVENTS (a list of [kind, a, b, c]) after its first RESIZE;
// MYLA_CANVAS_FRAMES names a directory for the picture after each present
// (`page-<n>.rgba`, from 1) and its title, cursor and clipboard at the end
// (`page.json`); MYLA_CANVAS_MIRROR names a file for the accessibility
// mirror's tree and messages at the end (the fake keeps none without it)
let canvas = null;
let imports = wasi.imports();
if (WebAssembly.Module.imports(module).some((i) => i.module === "myla_window")) {
  const events = process.env.MYLA_CANVAS_EVENTS ? JSON.parse(readFileSync(process.env.MYLA_CANVAS_EVENTS, "utf8")) : [];
  canvas = new FakeCanvas({ scale: Number(process.env.MYLA_CANVAS_SCALE || "1"), events,
    keepFrames: !!process.env.MYLA_CANVAS_FRAMES, mirror: !!process.env.MYLA_CANVAS_MIRROR }).attach(wasi);
  imports = { ...imports, ...canvas.imports() };
}
const instance = new WebAssembly.Instance(module, imports);
let code;
try {
  code = wasi.start(instance);
} catch (e) {
  if (e.fatal) {
    // the fake canvas's: a window waited for with no event left to give
    process.stderr.write(`${e.message}\n`);
    code = 3;
  } else if (e instanceof WebAssembly.RuntimeError || e instanceof RangeError) {
    process.stderr.write(/call stack/i.test(e.message) ? "runtime error: stack overflow\n" : `runtime error: ${e.message}\n`);
    code = 1;
  } else {
    throw e;
  }
}
// MYLA_WASM_MEMORY_OUT: a file to write the program's linear memory size
// to, in bytes, at its end: its peak, as a wasm memory only grows (the test
// harness's peak-memory bounds, MYLA-297; Node's own peak RSS is no measure)
if (canvas && process.env.MYLA_CANVAS_FRAMES) {
  const dir = process.env.MYLA_CANVAS_FRAMES;
  canvas.frames.forEach((f, i) => writeFileSync(`${dir}/page-${i + 1}.rgba`, f));
  writeFileSync(`${dir}/page.json`, JSON.stringify({ title: canvas.titleText, cursor: canvas.cursorName, cursorPicture: canvas.cursorPicture && [...canvas.cursorPicture],
    clipboard: canvas.clipboardText, textPlace: canvas.textPlace, width: canvas.width, height: canvas.height, presented: canvas.presented }));
}
if (canvas && canvas.mirror && process.env.MYLA_CANVAS_MIRROR) {
  const m = canvas.mirror.model;
  writeFileSync(process.env.MYLA_CANVAS_MIRROR, JSON.stringify({ tree: m.tree(), focus: m.focus, size: m.size,
    title: m.title, said: m.said, messages: canvas.mirror.log }));
}
if (process.env.MYLA_WASM_MEMORY_OUT) {
  writeFileSync(process.env.MYLA_WASM_MEMORY_OUT, `${instance.exports.memory.buffer.byteLength}\n`);
}
process.exitCode = code;
