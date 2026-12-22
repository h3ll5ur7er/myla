// browser-examples.mjs: which of the site's runnable examples run in a
// browser (MYLA-799).
//
// Some of the wiki's examples need what a page doesn't give a program: a
// socket to listen on, a child process, a signal. In the browser their Run
// button could only fail. The build runs every `run` example of the docs, the tutorial
// and the reference through play.wasm, as the site's worker does (the same
// shim, the same time limit), and turns one that doesn't print its expected
// output into a `native` example: shown with its code and a Check button,
// and a note that it runs with `myla run` on a machine.

import { createHash } from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { Worker } from "node:worker_threads";

const LIMIT_MS = 10_000;

// The examples' files below `contentDir`, each with its examples.
function exampleFiles(contentDir) {
  const out = [];
  const add = (file) => {
    const json = JSON.parse(fs.readFileSync(file, "utf8"));
    const examples = json.examples ?? json.wiki?.examples;
    if (examples?.length) out.push({ file, json, examples });
  };
  for (const dir of ["docs", "tutorial", "reference"]) {
    const d = path.join(contentDir, dir);
    if (fs.existsSync(d)) for (const f of fs.readdirSync(d).sort()) add(path.join(d, f));
  }
  const qs = path.join(contentDir, "quickstart.json");
  if (fs.existsSync(qs)) add(qs);
  return out;
}

// What each worker thread runs: a program through play.wasm, in a thread so
// that one that never ends can be stopped.
const WORKER = `
const { parentPort, workerData } = require("node:worker_threads");
(async () => {
  const { Myla } = await import(workerData.api);
  const { Wasi } = await import(workerData.wasi);
  // as the site's worker (src/worker/myla.worker.mjs): a /tmp
  const imports = Wasi.prototype.imports;
  Wasi.prototype.imports = function () { this.fs?.dirs?.add("/tmp"); return imports.call(this); };
  const myla = new Myla(workerData.module);
  parentPort.on("message", async (source) => {
    try {
      const r = await myla.run(source);
      parentPort.postMessage({ stdout: r.stdout, stderr: r.stderr, exitCode: r.exitCode });
    } catch (e) {
      parentPort.postMessage({ stdout: "", stderr: String(e?.message ?? e), exitCode: -1 });
    }
  });
  parentPort.postMessage("ready");
})();
`;

class Runner {
  constructor(module, playDir) {
    this.module = module;
    this.playDir = playDir;
    this.worker = null;
  }

  async start() {
    const w = new Worker(WORKER, {
      eval: true,
      workerData: {
        module: this.module,
        api: new URL(`file://${path.join(this.playDir, "myla.mjs")}`).href,
        wasi: new URL(`file://${path.join(this.playDir, "wasi.mjs")}`).href,
      },
      // about the stack of a browser's Web Worker
      resourceLimits: { stackSizeMb: 1 },
    });
    await new Promise((resolve, reject) => {
      w.once("message", resolve);
      w.once("error", reject);
    });
    this.worker = w;
  }

  async run(source) {
    if (!this.worker) await this.start();
    const w = this.worker;
    return new Promise((resolve) => {
      const done = (r) => {
        clearTimeout(timer);
        w.off("message", done);
        w.off("error", failed);
        resolve(r);
      };
      const failed = (e) => {
        this.worker = null;
        done({ stdout: "", stderr: String(e), exitCode: -1 });
      };
      const timer = setTimeout(() => {
        // a program that never ends: this thread is done for
        this.worker = null;
        void w.terminate();
        done({ stdout: "", stderr: "timed out", exitCode: -1, timedOut: true });
      }, LIMIT_MS);
      w.on("message", done);
      w.once("error", failed);
      w.postMessage(source);
    });
  }

  async stop() {
    await this.worker?.terminate();
  }
}

// Whether a run did what the example says: exit 0, and its output if given.
export function ranAsExpected(example, r) {
  return r.exitCode === 0 && !r.timedOut && (example.output === null || r.stdout === example.output);
}

// Each `run` example under `contentDir` run through `playDir`'s play.wasm;
// one that ends without running as expected becomes `native`, with what the
// browser said (`browser`), in its file. One that is still running at the
// time limit stays runnable: on a busy machine a slow example is no sign of
// a missing capability (it is listed as `slow`). Answers are kept in
// `cacheFile` by play.wasm and the source, so a rebuild runs only what
// changed. What it found, for the build's log.
export async function markNativeExamples(contentDir, playDir, { cacheFile = null, jobs = Math.max(1, Math.min(4, os.availableParallelism() - 1)) } = {}) {
  const wasm = fs.readFileSync(path.join(playDir, "play.wasm"));
  const wasmHash = hash(wasm);
  let cache = {};
  try {
    const c = JSON.parse(fs.readFileSync(cacheFile, "utf8"));
    if (c.wasm === wasmHash) cache = c.answers;
  } catch {
    /* no cache yet */
  }
  const files = exampleFiles(contentDir);
  const queue = [];
  const answers = {};
  for (const f of files) {
    f.examples.forEach((e, i) => {
      if (e.kind !== "run") return;
      const key = hash(JSON.stringify([e.source, e.output]));
      if (cache[key]) answers[key] = cache[key];
      else queue.push({ e, key });
    });
  }
  if (queue.length) {
    const module = await WebAssembly.compile(wasm);
    const runners = Array.from({ length: Math.min(jobs, queue.length) }, () => new Runner(module, playDir));
    let next = 0;
    await Promise.all(
      runners.map(async (runner) => {
        while (next < queue.length) {
          const job = queue[next++];
          const r = await runner.run(job.e.source);
          answers[job.key] = r.timedOut ? { slow: true } : ranAsExpected(job.e, r) ? { ok: true } : { why: (r.stderr || r.stdout || `exit ${r.exitCode}`).trim().split("\n")[0].slice(0, 200) };
        }
        await runner.stop();
      }),
    );
  }
  const native = [];
  const slow = [];
  for (const f of files) {
    let changed = false;
    f.examples.forEach((e, i) => {
      if (e.kind !== "run") return;
      const a = answers[hash(JSON.stringify([e.source, e.output]))];
      const where = { file: path.relative(contentDir, f.file), i };
      if (a.slow) slow.push(where);
      if (a.why === undefined) return;
      e.kind = "native";
      e.browser = a.why;
      native.push({ ...where, why: a.why });
      changed = true;
    });
    if (changed) fs.writeFileSync(f.file, JSON.stringify(f.json));
  }
  // the slow ones are asked again next time
  const keep = Object.fromEntries(Object.entries(answers).filter(([, a]) => !a.slow));
  if (cacheFile) fs.writeFileSync(cacheFile, JSON.stringify({ wasm: wasmHash, answers: keep }));
  return { ran: queue.length, cached: Object.keys(answers).length - queue.length, native, slow };
}

function hash(data) {
  return createHash("sha256").update(data).digest("hex");
}
