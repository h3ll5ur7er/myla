// tools/wasm/window_probe.mjs — the measured prototypes of MYLA-1107's three
// ways for a page's wasm program to wait for its window's events (the
// numbers are in tasks/GUI/MYLA-1107.md). Each measures what one event
// costs to deliver, from the host's side to the program's and back:
//
//   node tools/wasm/window_probe.mjs host       (a) the host calls an export per event
//   node tools/wasm/window_probe.mjs worker     (b) the program in a worker, blocked on a shared buffer
//   node --experimental-wasm-jspi tools/wasm/window_probe.mjs jspi
//                                               (c) the program suspended on a promise (JSPI)
//   node tools/wasm/window_probe.mjs frame      a 960x640 frame copied out of shared memory
//
// The modules are written here byte by byte (no Myla: none of the three can
// be built in Myla before the choice; what each needs of the compiler and
// the runtime is in the task), so the numbers are the mechanisms' own.

import { Worker, isMainThread, parentPort, workerData } from "node:worker_threads";

const N = 20000;

// A wasm module's bytes from its sections.
function leb(n) {
  const out = [];
  do {
    let b = n & 0x7f;
    n >>>= 7;
    if (n) b |= 0x80;
    out.push(b);
  } while (n);
  return out;
}
function section(id, body) { return [id, ...leb(body.length), ...body]; }
function str(s) { return [...leb(s.length), ...Buffer.from(s)]; }
function module(types, imports, funcs, exports, bodies) {
  const bytes = [0, 0x61, 0x73, 0x6d, 1, 0, 0, 0];
  bytes.push(...section(1, [...leb(types.length), ...types.flat()]));
  if (imports.length) bytes.push(...section(2, [...leb(imports.length), ...imports.flat()]));
  bytes.push(...section(3, [...leb(funcs.length), ...funcs]));
  bytes.push(...section(7, [...leb(exports.length), ...exports.flat()]));
  bytes.push(...section(10, [...leb(bodies.length), ...bodies.map((b) => [...leb(b.length), ...b]).flat()]));
  return new Uint8Array(bytes);
}
const I32 = 0x7f, EXTERNREF = 0x6f;

// `run(n)`: n times `s += wait()`, the sum; with JSPI the first parameter is
// the suspender (`externref`), handed on to the import (V8 12's API).
function waitLoop(withSuspender) {
  const p = withSuspender ? [EXTERNREF] : [];
  const types = [[0x60, ...leb(p.length), ...p, 1, I32], [0x60, ...leb(p.length + 1), ...p, I32, 1, I32]];
  const imports = [[...str("env"), ...str("wait"), 0, 0]];
  const a = withSuspender ? 1 : 0;           // n's index
  const i = a + 1, s = a + 2;
  const susp = withSuspender ? [0x20, 0] : [];
  const body = [1, 2, I32,
    0x02, 0x40, 0x03, 0x40,
    0x20, i, 0x20, a, 0x4e, 0x0d, 1,                     // i >= n: out
    0x20, s, ...susp, 0x10, 0, 0x6a, 0x21, s,            // s += wait()
    0x20, i, 0x41, 1, 0x6a, 0x21, i, 0x0c, 0, 0x0b, 0x0b,
    0x20, s, 0x0b];
  return module(types, imports, [1], [[...str("run"), 0, 1]], [body]);
}

// `step(e)`: the program's part of an event when the host calls it: the
// sum of what it was given.
function stepModule() {
  const types = [[0x60, 1, I32, 1, I32]];
  // a global would do; a local add is the event's handling here
  const body = [0, 0x20, 0, 0x41, 1, 0x6a, 0x0b];
  return module(types, [], [0], [[...str("step"), 0, 0]], [body]);
}

function report(name, ns, n) {
  console.log(`${name}: ${n} events, ${(ns / n / 1000).toFixed(2)} us an event`);
}

async function host() {
  // (a) the host's loop calls the program's export per event, queued as a
  // page's events are (a macrotask each, setImmediate standing for the
  // browser's event loop), and the program returns when it waits again
  const { instance } = await WebAssembly.instantiate(stepModule());
  let k = 0;
  const t0 = process.hrtime.bigint();
  await new Promise((done) => {
    const next = () => {
      instance.exports.step(1);
      if (++k < N) setImmediate(next); else done();
    };
    setImmediate(next);
  });
  report("host-driven (an export per event, a macrotask each)", Number(process.hrtime.bigint() - t0), N);
}

async function worker() {
  // (b) the program blocks in its wait (Atomics.wait on a shared word, as
  // its poll_oneoff would) in a worker; the page writes an event and
  // notifies; the program answers on another word (a frame presented)
  const sab = new SharedArrayBuffer(16);
  const w = new Worker(new URL(import.meta.url), { workerData: { sab, n: N } });
  const words = new Int32Array(sab);
  await new Promise((r) => w.once("message", r));          // started
  const t0 = process.hrtime.bigint();
  for (let k = 1; k <= N; k++) {
    Atomics.store(words, 0, k);
    Atomics.notify(words, 0);
    while (Atomics.load(words, 1) !== k) Atomics.wait(words, 1, k - 1);
  }
  report("worker (Atomics.wait/notify, a round trip each)", Number(process.hrtime.bigint() - t0), N);
  await w.terminate();
}

function workerSide() {
  const words = new Int32Array(workerData.sab);
  parentPort.postMessage("go");
  for (let k = 1; k <= workerData.n; k++) {
    while (Atomics.load(words, 0) !== k) Atomics.wait(words, 0, k - 1);
    Atomics.store(words, 1, k);
    Atomics.notify(words, 1);
  }
}

async function jspi() {
  // (c) the program's wait is an import that returns a promise; JSPI
  // suspends the wasm stack until it settles, and the page's loop runs
  if (typeof WebAssembly.Function !== "function" && typeof WebAssembly.Suspending !== "function") {
    console.log("jspi: not in this engine (node --experimental-wasm-jspi)");
    return;
  }
  const settle = () => new Promise((r) => setImmediate(() => r(1)));
  let run;
  if (typeof WebAssembly.Suspending === "function") {
    const { instance } = await WebAssembly.instantiate(waitLoop(false), { env: { wait: new WebAssembly.Suspending(settle) } });
    run = WebAssembly.promising(instance.exports.run);
  } else {
    const wait = new WebAssembly.Function({ parameters: ["externref"], results: ["i32"] }, settle, { suspending: "first" });
    const { instance } = await WebAssembly.instantiate(waitLoop(true), { env: { wait } });
    run = new WebAssembly.Function({ parameters: ["i32"], results: ["externref"] }, instance.exports.run, { promising: "first" });
  }
  const t0 = process.hrtime.bigint();
  const sum = await run(N);
  if (sum !== N) throw new Error(`jspi: ${sum}`);
  report("JSPI (a suspension per event, a macrotask each)", Number(process.hrtime.bigint() - t0), N);
}

function frame() {
  // what (b) adds to a frame: putImageData takes no view of shared memory,
  // so the picture is copied out of the SharedArrayBuffer first
  const w = 960, h = 640, size = w * h * 4;
  const shared = new Uint8Array(new SharedArrayBuffer(size));
  shared.fill(7);
  const own = new Uint8ClampedArray(size);
  const runs = 200;
  const t0 = process.hrtime.bigint();
  for (let k = 0; k < runs; k++) own.set(shared);
  const ms = Number(process.hrtime.bigint() - t0) / 1e6 / runs;
  console.log(`frame: a ${w}x${h} RGBA picture copied out of shared memory in ${ms.toFixed(3)} ms`);
}

if (!isMainThread) {
  workerSide();
} else {
  const which = process.argv[2] || "all";
  if (which === "host" || which === "all") await host();
  if (which === "worker" || which === "all") await worker();
  if (which === "jspi" || which === "all") await jspi();
  if (which === "frame" || which === "all") frame();
}
