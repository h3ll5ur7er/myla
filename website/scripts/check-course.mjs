// check-course.mjs: every exercise as the browser runs it (MYLA-634): through
// play.wasm and tools/wasm/myla.mjs, by the rules of the site's Check button,
// unsolved as given and solved by its solution. tests/burn/test_website.py
// checks the same with the native toolchain; this one checks the toolchain
// the learner actually has (wasm, one worker).
//
//   node scripts/check-course.mjs     (after scripts/prepare.mjs)

import fs from "node:fs";
import path from "node:path";
import { Worker } from "node:worker_threads";
import { fileURLToPath } from "node:url";
import { buildCourse } from "./lib/learn.mjs";
import { checkedProgram } from "../src/app/core/exercise-check.ts";

const SITE = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const course = buildCourse(path.resolve(SITE, "../learn"), { byPath: new Set(), byTitle: new Map(), tasks: new Map() });
const LIMIT = 10_000;

// One check in a worker thread of its own, so an endless loop can be stopped.
function run(op, source) {
  return new Promise((resolve) => {
    const w = new Worker(
      `const { parentPort, workerData } = require("node:worker_threads");
       (async () => {
         const { loadMyla } = await import(workerData.api);
         const myla = await loadMyla(require("node:fs").readFileSync(workerData.wasm));
         const r = workerData.op === "test" ? await myla.test(workerData.source) : await myla.run(workerData.source);
         parentPort.postMessage({ stdout: r.stdout, stderr: r.stderr, exitCode: r.exitCode });
       })();`,
      { eval: true, workerData: { op, source, api: new URL("../public/play/myla.mjs", import.meta.url).href, wasm: path.join(SITE, "public/play/play.wasm") } },
    );
    const timer = setTimeout(() => {
      w.terminate();
      resolve({ stdout: "", stderr: "timed out", exitCode: -1 });
    }, LIMIT);
    w.on("message", (r) => {
      clearTimeout(timer);
      w.terminate();
      resolve(r);
    });
    w.on("error", (e) => {
      clearTimeout(timer);
      resolve({ stdout: "", stderr: String(e), exitCode: -1 });
    });
  });
}

async function solved(ex, source) {
  if (ex.mode === "output") {
    const r = await run("run", source);
    return r.exitCode === 0 && r.stdout === ex.expected;
  }
  // as the Check button: the exercise's own cases and its hidden ones
  const prog = checkedProgram(source, ex.tests, ex.hidden, ex.ownTests);
  if ("missing" in prog) return false;
  if (ex.ownTests > 0 && source.split("\n").filter((l) => l.trim().startsWith("#test")).length < ex.ownTests) return false;
  const r = await run("test", prog.source);
  const m = /(\d+)\/(\d+) passed\./.exec(r.stdout);
  return r.exitCode === 0 && !!m && m[1] === m[2] && +m[2] > 0 && +m[2] >= prog.cases;
}

let bad = 0;
let n = 0;
for (const ch of course.chapters) {
  for (const ex of ch.exercises) {
    n++;
    const [given, sol] = await Promise.all([solved(ex, ex.starter), solved(ex, ex.solution)]);
    if (given || !sol) {
      bad++;
      console.log(`BAD ${ch.id}/${ex.id}: solved as given ${given}, by its solution ${sol}`);
    }
  }
}

// Wrong answers that once passed (MYLA-799: the visible case's answer
// returned whatever the arguments), each refused now by a hidden case.
const WRONG = [
  ["avengers-assemble", "quantum-pair", (s) => s.replace("let p = Pair { first: a, second: b }.swap()\n    return (p.first, p.second)", "return (2, 1)")],
  ["avengers-assemble", "combined-power", (s) => s.replace("return a + b", "return Power { strength: 13, speed: 8 }")],
  ["avengers-assemble", "pym-particles", (s) => s.replace("return s * k", "return Size { cm: 1800 }").replace("return s / k", "return Size { cm: 1 }")],
  ["deep-thought", "the-guide-entry", (s) => s.replace(/return match json\.decode<Entry>\(text\) \{[\s\S]*?\n    \}\n/, 'return "Vogsphere"\n')],
];
for (const [chapter, id, wrong] of WRONG) {
  n++;
  const ex = course.chapters.find((c) => c.id === chapter)?.exercises.find((e) => e.id === id);
  const source = ex ? wrong(ex.solution) : "";
  if (!ex || source === ex.solution || (await solved(ex, source))) {
    bad++;
    console.log(`BAD ${chapter}/${id}: a wrong answer ${ex && source !== ex.solution ? "is accepted" : "couldn't be made"}`);
  }
}
console.log(`check-course: ${n} exercises and wrong answers in play.wasm, ${bad} wrong`);
process.exit(bad ? 1 : 0);
