// prepare.mjs: what the website needs from the rest of the repository,
// generated before `ng build` and `ng serve` (D208):
//
//   public/play/      play.wasm (the checker and interpreter, MYLA-158), the
//                     page API and WASI shim (tools/wasm/*.mjs), the worker
//   public/content/   the docs, the reference and the course (content.mjs)
//
// It uses the toolchain of scripts/bootstrap.sh (build/myla, or $MYLA).
//
//   node scripts/prepare.mjs [--skip-wasm]

import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { buildContent, REPO_ROOT } from "./content.mjs";
import { markNativeExamples } from "./lib/browser-examples.mjs";

const SITE = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const MYLA = process.env.MYLA ?? path.join(REPO_ROOT, "build", "myla");
const BUILD = path.join(REPO_ROOT, "build", "website");
const skipWasm = process.argv.includes("--skip-wasm");

if (!fs.existsSync(MYLA)) {
  console.error(`prepare: no Myla toolchain at ${MYLA}: run scripts/bootstrap.sh first (or set MYLA)`);
  process.exit(1);
}

function myla(args) {
  execFileSync(MYLA, args, { cwd: REPO_ROOT, stdio: ["ignore", "inherit", "inherit"] });
}

const t0 = Date.now();
fs.mkdirSync(BUILD, { recursive: true });

// --- the toolchain in the page --------------------------------------------------------
const play = path.join(SITE, "public", "play");
fs.mkdirSync(play, { recursive: true });
if (!skipWasm || !fs.existsSync(path.join(play, "play.wasm"))) {
  myla(["build", "selfhost/play_main.my", "--target", "wasm32-wasi", "-o", path.join(play, "play.wasm")]);
}
for (const f of ["myla.mjs", "wasi.mjs", "mem_fs.mjs", "visitor.mjs"]) fs.copyFileSync(path.join(REPO_ROOT, "tools", "wasm", f), path.join(play, f));
fs.copyFileSync(path.join(SITE, "src", "worker", "myla.worker.mjs"), path.join(play, "worker.mjs"));

// --- the live UI demos (MYLA-1146) ---------------------------------------------------
// Programs with a window, built for wasm32-wasi and run on a canvas in the
// page (tools/wasm/window_host.mjs, JSPI) when the visitor starts one; their
// sources shown beside them (demos.json).
const demos = path.join(SITE, "public", "demos");
fs.mkdirSync(demos, { recursive: true });
const DEMOS = [
  { name: "counter", file: "examples/ui_counter.my", title: "A counter",
    about: "The smallest program with a model, messages and a window: two buttons and a label." },
  { name: "settings", file: "examples/ui_settings.my", title: "A settings form",
    about: "Toggles, sliders and a text field bound to the model's fields, and a switch to the dark theme." },
  { name: "todo", file: "examples/ui_todo.my", title: "A to-do list",
    about: "A text field, a list that grows, check boxes and a button that clears what is done." },
];
const shown = [];
for (const d of DEMOS) {
  const out = path.join(demos, `${d.name}.wasm`);
  if (!skipWasm || !fs.existsSync(out)) myla(["build", d.file, "--target", "wasm32-wasi", "-o", out]);
  shown.push({ ...d, wasm: `${d.name}.wasm`, bytes: fs.statSync(out).size,
    source: fs.readFileSync(path.join(REPO_ROOT, d.file), "utf8") });
}
fs.writeFileSync(path.join(demos, "demos.json"), JSON.stringify(shown));
for (const f of ["window_host.mjs", "canvas.mjs", "mirror.mjs", "wasi.mjs", "mem_fs.mjs", "visitor.mjs"]) {
  fs.copyFileSync(path.join(REPO_ROOT, "tools", "wasm", f), path.join(demos, f));
}

// --- the API reference ------------------------------------------------------------------
const doc = path.join(BUILD, "doc");
myla(["build", "tools/doc/main.my", "-o", doc]);
// tools/doc leaves out the modules lib/std/myla.toml keeps internal (the
// runtime, the platform layers, the copies the loader takes for a module on
// another target). More are public and nothing for a reader: std.platform,
// whose one name for programs is TARGET, std.slice, the language's own, and
// what lib/ui's accessibility bridges take from a window.
const unlisted = new Set([path.join("platform", "platform.my"), "slice.my", path.join("window", "com.my"), path.join("window", "mirror.my")]);
const modules = fs
  .readdirSync(path.join(REPO_ROOT, "lib", "std"), { recursive: true })
  .filter((f) => f.endsWith(".my") && !unlisted.has(f))
  .sort()
  .map((f) => path.join("lib", "std", f));
const api = path.join(BUILD, "api.json");
execFileSync(doc, ["-o", api, ...modules], { cwd: REPO_ROOT, stdio: ["ignore", "inherit", "inherit"] });

// --- the content -------------------------------------------------------------------------
const out = path.join(SITE, "public", "content");
fs.rmSync(out, { recursive: true, force: true });
const stats = buildContent(api, out);
// the examples a browser can't run: no Run button (MYLA-799)
const probed = await markNativeExamples(out, play, { cacheFile: path.join(BUILD, "browser-examples.json") });
console.log(`prepare: ${probed.ran} examples run through play.wasm (${probed.cached} known); ${probed.native.length} need a machine:`);
for (const n of probed.native) console.log(`  ${n.file} #${n.i}: ${n.why}`);
if (probed.slow.length) console.log(`prepare: still running after 10 s, so kept runnable: ${probed.slow.map((s) => `${s.file} #${s.i}`).join(", ")}`);
console.log(`prepare: ${stats.docs} docs pages, ${stats.lessons} tutorial pages, ${stats.modules} modules, ${stats.chapters} chapters (${stats.exercises} exercises), ${stats.search} search entries, in ${((Date.now() - t0) / 1000).toFixed(1)} s`);
