// myla.worker.mjs: the Myla toolchain off the page's thread (MYLA-633, D208).
//
// The page compiles play.wasm once and sends the module ({type: "init",
// module}); then each request {id, op: "check" | "run" | "test", source,
// stdin} is answered with {id, result} (myla.mjs's result) or {id, error}.
// A program that never ends never answers: the page terminates the worker.
// What a run or a test writes to stdout and stderr also goes to the page as
// it is written ({id, stream: 1 | 2, bytes}), so the output printed before a
// Stop or the time limit isn't lost with the worker (MYLA-799).
// Copied to public/play/worker.mjs beside myla.mjs by scripts/prepare.mjs.

import { Myla } from "./myla.mjs";
import { Wasi } from "./wasi.mjs";

let myla = null;
const waiting = [];
// the request whose output streams to the page, while it runs
let streaming = null;

// Myla's calls write stdout and stderr through Wasi.io (the same module
// instance as myla.mjs's): a write of descriptor 1 or 2 is also posted.
const io = Wasi.prototype.io;
Wasi.prototype.io = function (fd, write, u8) {
  if (write && streaming !== null && (fd === 1 || fd === 2) && this.fds.get(fd)?.std === fd) {
    self.postMessage({ id: streaming, stream: fd, bytes: u8 });
  }
  return io.call(this, fd, write, u8);
};

// The program's files in memory have a /tmp, as a machine has, so that
// std.fs's make_temp_dir works (std.fs's example on the site, MYLA-799).
const imports = Wasi.prototype.imports;
Wasi.prototype.imports = function () {
  this.fs?.dirs?.add("/tmp");
  return imports.call(this);
};

self.onmessage = async (event) => {
  const msg = event.data;
  if (msg.type === "init") {
    myla = new Myla(msg.module);
    for (const m of waiting.splice(0)) answer(m);
    return;
  }
  if (!myla) waiting.push(msg);
  else answer(msg);
};

async function answer({ id, op, source, stdin }) {
  try {
    let result;
    if (op === "check") result = await myla.check(source);
    else if (op === "run" || op === "test") {
      streaming = id;
      try {
        result = strip(op === "run" ? await myla.run(source, { stdin: stdin ?? "" }) : await myla.test(source));
      } finally {
        streaming = null;
      }
    } else throw new Error(`unknown request ${op}`);
    self.postMessage({ id, result });
  } catch (e) {
    self.postMessage({ id, error: String(e?.message ?? e) });
  }
}

// a result without its file system, which can't cross to the page
function strip(r) {
  return { stdout: r.stdout, stderr: r.stderr, exitCode: r.exitCode };
}
