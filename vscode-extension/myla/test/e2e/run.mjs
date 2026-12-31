// The extension in a real VS Code (MYLA-1298): starts one with a profile of
// its own under xvfb, the bundle in out/ as its extension under development
// and suite.ts as the tests that run in its extension host; then a second one for
// reload.ts.
//
//   npm run test:e2e
//
// Not part of `npm test`: it takes a VS Code, which this downloads once
// (vscode.json: the version and its SHA-256; 364 MB, kept in .vscode-test/)
// for x86-64 Linux. MYLA_VSCODE names another one's executable. Needs
// build/myla and build/myla-lsp (scripts/bootstrap.sh; MYLA_REPO for another
// checkout's) and, without a display, xvfb-run.
//   E2E_ONLY=<text>        only the tests whose name has it
//   E2E_SHOTS=<dir>        keeps a picture of the window after each test
import * as fs from "node:fs";
import * as os from "node:os";
import * as path from "node:path";
import { execFileSync, spawn } from "node:child_process";
import { createHash } from "node:crypto";
import { createRequire } from "node:module";
import * as esbuild from "esbuild";

const EXTENSION = path.resolve(import.meta.dirname, "..", "..");
const REPO = process.env.MYLA_REPO ?? path.resolve(EXTENSION, "..", "..");
const TIMEOUT_MS = 8 * 60_000;

async function sha256(file) {
  const hash = createHash("sha256");
  for await (const part of fs.createReadStream(file)) hash.update(part);
  return hash.digest("hex");
}

/** The VS Code to test in: MYLA_VSCODE, the one downloaded before, or a download, checked before it is unpacked. */
async function vscodeExecutable() {
  if (process.env.MYLA_VSCODE) return process.env.MYLA_VSCODE;
  if (process.platform !== "linux" || process.arch !== "x64") throw new Error("name a VS Code with MYLA_VSCODE: this downloads x86-64 Linux's only");
  const { version, sha256: expected } = JSON.parse(fs.readFileSync(path.join(import.meta.dirname, "vscode.json"), "utf8"));
  const cache = path.join(EXTENSION, ".vscode-test");
  const dir = path.join(cache, version);
  const executable = path.join(dir, "code");
  if (fs.existsSync(executable)) return executable;
  fs.mkdirSync(cache, { recursive: true });
  const archive = path.join(cache, `${version}.tar.gz`);
  console.log(`downloading VS Code ${version}`);
  // curl, which takes a proxy from the environment
  execFileSync("curl", ["-fsSL", "--retry", "3", "-o", archive, `https://update.code.visualstudio.com/${version}/linux-x64/stable`], { stdio: "inherit" });
  const got = await sha256(archive);
  if (got !== expected) throw new Error(`VS Code ${version}'s download has the SHA-256 ${got}, not ${expected}`);
  // unpacked beside its place and moved there: never half a VS Code
  const partial = fs.mkdtempSync(path.join(cache, "unpacking-"));
  execFileSync("tar", ["xzf", archive, "-C", partial, "--strip-components=1"]);
  fs.renameSync(partial, dir);
  fs.rmSync(archive);
  return executable;
}

const executable = await vscodeExecutable();
for (const f of [path.join(EXTENSION, "out", "extension.js"), path.join(REPO, "build", "myla"), path.join(REPO, "build", "myla-lsp")]) {
  if (!fs.existsSync(f)) throw new Error(`${f} is missing: npm run build, scripts/bootstrap.sh`);
}

// a short path: VS Code's socket is in the profile (at most 107 bytes)
const root = fs.mkdtempSync(path.join(os.tmpdir(), "myla-e2e-"));
const profile = path.join(root, "profile");
const workspace = path.join(root, "work");
const report = path.join(root, "report.json");
fs.mkdirSync(path.join(profile, "User"), { recursive: true });
fs.cpSync(path.join(import.meta.dirname, "work"), workspace, { recursive: true });
fs.copyFileSync(path.join(REPO, "examples", "ui_counter.my"), path.join(workspace, "ui_counter.my"));
fs.writeFileSync(
  path.join(profile, "User", "settings.json"),
  JSON.stringify({
    "myla.compilerPath": REPO,
    "myla.preview.defaultScale": "1",
    "workbench.colorTheme": "Default Dark Modern",
    "workbench.startupEditor": "none",
    "workbench.secondarySideBar.defaultVisibility": "hidden",
    "chat.disableAIFeatures": true,
    "extensions.ignoreRecommendations": true,
    "files.autoSave": "off",
    "git.enabled": false,
    "security.workspace.trust.enabled": false,
    "telemetry.telemetryLevel": "off",
    "update.mode": "none",
    "window.restoreWindows": "all",
  }),
);
const [suite, reload] = ["suite", "reload"].map((name) => path.join(root, `${name}.js`));
await esbuild.build({
  entryPoints: ["suite.ts", "reload.ts"].map((f) => path.join(import.meta.dirname, f)),
  outdir: root,
  bundle: true,
  platform: "node",
  format: "cjs",
  external: ["vscode"],
  sourcemap: "inline",
  logLevel: "warning",
});
Object.assign(process.env, { E2E_PROFILE: profile, E2E_REPORT: report, E2E_REPO: REPO });

const args = [
  workspace,
  `--extensionDevelopmentPath=${EXTENSION}`,
  `--user-data-dir=${profile}`,
  `--extensions-dir=${path.join(root, "extensions")}`,
  // the page's side of the tests: Chromium's protocol, its port in the profile
  "--remote-debugging-port=0",
  "--disable-extensions",
  "--disable-workspace-trust",
  "--disable-updates",
  "--skip-welcome",
  "--skip-release-notes",
  "--no-sandbox", // a container's root, and Ubuntu 24.04's AppArmor, have no user namespaces for it
  "--disable-gpu",
];
const headless = process.platform === "linux" && !process.env.DISPLAY;
// a home of its own, where VS Code keeps more than its profile; myla's cache stays where it is
const env = { ...process.env, HOME: path.join(root, "home"), XDG_CACHE_HOME: process.env.XDG_CACHE_HOME ?? path.join(os.homedir(), ".cache") };
fs.mkdirSync(env.HOME);
delete env.ELECTRON_RUN_AS_NODE; // set in a terminal of VS Code's own
let output = "";

/** VS Code started with `more` arguments: `ended`, its exit status, and `end`, which ends it. */
function start(...more) {
  const all = [...args, ...more];
  const [command, rest] = headless ? ["xvfb-run", ["-a", "-s", "-screen 0 1400x900x24", executable, ...all]] : [executable, all];
  const child = spawn(command, rest, { env, stdio: ["ignore", "pipe", "pipe"], detached: true });
  for (const s of [child.stdout, child.stderr]) s.on("data", (d) => (output += d));
  // everything started, xvfb-run's server too: they are one process group
  const end = () => {
    try {
      process.kill(-child.pid, "SIGKILL");
    } catch {
      // ended
    }
  };
  const timer = setTimeout(end, TIMEOUT_MS);
  process.once("SIGINT", () => (end(), process.exit(130)));
  const ended = new Promise((resolve) => child.on("close", (code) => (clearTimeout(timer), end(), resolve(code))));
  return { ended, end };
}

const code = await start(`--extensionTestsPath=${suite}`).ended;
fs.rmSync(path.join(profile, "DevToolsActivePort"), { force: true });
const window = start("--goto", path.join(workspace, "ui_counter.my"));
const reloaded = await createRequire(import.meta.url)(reload).run().then(() => true, (err) => ((output += `\n${err.stack}`), false));
window.end();
await window.ended;

const tests = fs.existsSync(report) ? JSON.parse(fs.readFileSync(report, "utf8")) : [];
for (const t of tests) {
  console.log(`${t.error ? "FAIL" : "ok  "} ${t.name} (${(t.ms / 1000).toFixed(1)} s)`);
  if (t.error) console.log(`     ${t.error.replaceAll("\n", "\n     ")}`);
}
const failed = tests.filter((t) => t.error).length;
console.log(`${tests.length} tests, ${failed} failed, VS Code ended with ${code}`);
// an end without a failed test counts too: a window that never came
if (failed || code !== 0 || !reloaded || !tests.length) {
  console.log(output.split("\n").slice(-60).join("\n"));
  process.exitCode = 1;
}
fs.rmSync(root, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
