// The preview session (src/preview/session.ts) against the REAL
// `myla preview` (MYLA-1264): `examples/ui_settings.my`'s `settings_preview`
// on a copy in a temporary directory, with the repository's test font. The
// first frame at the listing's size times the scale; a toggle found in the
// tree and clicked gives a small frame; typing into the name field; a resize;
// another preview and a theme switch; a redraw; an edit and a rebuild whose
// new first frame differs, with no blank state on the way; a type error shown
// with its line over the kept picture; and no process left (the built program
// `myla preview` runs included). Skipped without the CLI (`build/myla`, or
// MYLA_CLI), as the debugger's integration test is.
// `tests/burn/test_vscode_preview.py` runs it in the Python burn suite.
import { after, test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import * as fs from "node:fs";
import * as os from "node:os";
import * as path from "node:path";
import { spawnProcess, type Spawn } from "../../src/preview/client.ts";
import type { FrameMessage, HelloMessage, TreeNode } from "../../src/preview/protocol.ts";
import { PreviewSession, type SessionStatus } from "../../src/preview/session.ts";

const EXTENSION = path.resolve(import.meta.dirname, "..", "..");
const REPO = path.resolve(EXTENSION, "..", "..");
const CLI = process.env.MYLA_CLI ?? path.join(REPO, "build", "myla");
// the CLI's checkout's library (`import ui` before a bootstrap embeds it)
const STDLIB = process.env.MYLA_STDLIB ?? [path.join(path.dirname(path.dirname(CLI)), "lib"), path.join(REPO, "lib")].find((d) => fs.existsSync(path.join(d, "ui")));
const FONT = path.join(REPO, "tests", "burn", "data", "images", "fonts", "MylaTestSans.ttf");
const EXAMPLE = path.join(REPO, "examples", "ui_settings.my");
const hasCli = fs.existsSync(CLI) && spawnSync(CLI, ["preview", EXAMPLE, "--list", ...(STDLIB ? ["--stdlib", STDLIB] : [])]).status === 0;
const skip = !hasCli ? `no myla CLI with \`myla preview\` (${CLI})` : process.platform === "win32" ? "the process tree is read with pgrep" : false;

const dir = fs.mkdtempSync(path.join(os.tmpdir(), "myla-preview-real-"));
const FILE = path.join(dir, "ui_settings.my");
after(() => fs.rmSync(dir, { recursive: true, force: true }));

type Frame = FrameMessage["frame"];

/** A PNG's size from its IHDR. */
function pngSize(b64: string): [number, number] {
  const png = Buffer.from(b64, "base64");
  assert.deepEqual([...png.subarray(1, 4)], [80, 78, 71], "a PNG");
  return [png.readUInt32BE(16), png.readUInt32BE(20)];
}

/** A process and everything it started, by pid (Linux: pgrep -P). */
function tree(pid: number): number[] {
  const out = [pid];
  const kids = spawnSync("pgrep", ["-P", String(pid)], { encoding: "utf8" }).stdout.split("\n").filter(Boolean).map(Number);
  for (const k of kids) out.push(...tree(k));
  return out;
}

const alive = (pid: number) => {
  try {
    process.kill(pid, 0);
    return true;
  } catch {
    return false;
  }
};

async function until(what: string, pred: () => boolean, ms = 60_000): Promise<void> {
  const t0 = Date.now();
  while (!pred()) {
    if (Date.now() - t0 > ms) throw new Error(`timed out waiting for ${what}`);
    await new Promise((r) => setTimeout(r, 10));
  }
}

const isWhole = (f: Frame) => f.x === 0 && f.y === 0 && f.w === f.width && f.h === f.height;

test("the session against the real myla preview", { skip, timeout: 240_000 }, async (t) => {
  fs.copyFileSync(EXAMPLE, FILE);
  const statuses: SessionStatus[] = [];
  const frames: { at: number; frame: Frame }[] = [];
  const hellos: HelloMessage["hello"][] = [];
  const trees: TreeNode[][] = [];
  const started: number[] = [];
  const spawn: Spawn = (command, args, o) => {
    const child = spawnProcess(command, args, o);
    if (!args.includes("--list") && child.pid) started.push(child.pid);
    return child;
  };
  const session = new PreviewSession(
    {
      file: FILE,
      preview: "settings_preview",
      theme: "light",
      scale: 2,
      resolveCli: () => ({ command: CLI, args: [] }),
      stdlib: STDLIB,
      font: FONT,
      spawn,
      quitGraceMs: 2000,
    },
    {
      state: (s) => statuses.push(s),
      frame: (frame) => frames.push({ at: Date.now(), frame }),
      hello: (h) => hellos.push(h),
      tree: (x) => trees.push((x as { nodes: TreeNode[] }).nodes),
    },
  );
  const timings: Record<string, number> = {};
  const frameAfter = async (what: string, n: number, pred: (f: Frame) => boolean = () => true) => {
    await until(what, () => frames.slice(n).some((f) => pred(f.frame)));
    return frames.slice(n).find((f) => pred(f.frame))!;
  };
  const ask = async (): Promise<TreeNode[]> => {
    const n = trees.length;
    session.requestTree();
    await until("a tree", () => trees.length > n);
    return trees[n];
  };
  const centre = (n: TreeNode) => ({ x: n.x + n.w / 2, y: n.y + n.h / 2 });
  const descendants: number[] = [];
  const watch = () => {
    for (const p of started) for (const d of tree(p)) if (!descendants.includes(d)) descendants.push(d);
  };

  try {
    await t.test("the first frame: the listing's size times the scale", async () => {
      const t0 = Date.now();
      session.start();
      const first = await frameAfter("the first frame", 0);
      timings.firstFrame = first.at - t0;
      assert.deepEqual(
        statuses.map((s) => s.kind),
        ["checking", "building", "starting", "showing"],
      );
      assert.deepEqual(
        hellos[0].previews.map((p) => [p.name, p.width, p.height]),
        [
          ["settings_preview", 360, 520],
          ["section_preview", 320, 140],
        ],
      );
      assert.equal(hellos[0].showing, "settings_preview");
      assert.ok(isWhole(first.frame));
      assert.deepEqual([first.frame.width, first.frame.height, first.frame.scale], [720, 1040, 2]);
      assert.deepEqual(pngSize(first.frame.png), [720, 1040]);
      watch();
      // `myla preview` runs the built program as its child
      assert.ok(descendants.length >= 2, `the process tree: ${descendants.join(", ")}`);
    });

    await t.test("a toggle found in the tree: a click gives a small frame", async () => {
      const nodes = await ask();
      // Sounds: it disables the volume slider below it too, so the damage is the two
      const toggle = nodes.find((n) => n.role === "toggle" && n.label === "Sounds");
      assert.ok(toggle, nodes.map((n) => `${n.role} ${n.label}`).join("; "));
      const n = frames.length;
      const t0 = Date.now();
      // the press: the toggle shows pressed, a small frame of it alone
      session.input({ pointer: "down", ...centre(toggle), button: "left", mods: "" });
      const f = await frameAfter("the press's frame", n, (x) => !isWhole(x));
      timings.press = f.at - t0;
      // the release flips it; that frame is the union of the toggle, the
      // volume slider it disables and the Defaults button at the top, which
      // the changed model enables
      const m = frames.length;
      const t1 = Date.now();
      session.input({ pointer: "up", ...centre(toggle), button: "left", mods: "" });
      const released = await frameAfter("the release's frame", m);
      timings.release = released.at - t1;
      timings.releaseFrame = released.frame.w * released.frame.h;
      assert.ok(!isWhole(released.frame));
      timings.pressFrame = f.frame.w * f.frame.h;
      assert.ok(f.frame.w * f.frame.h < (720 * 1040) / 50, `${f.frame.w}×${f.frame.h}`);
      assert.deepEqual(pngSize(f.frame.png), [f.frame.w, f.frame.h]);
      // the damage is the switch, inside the toggle's row (points × 2, a few pixels of shadow around it)
      const within = (a: number, lo: number, hi: number) => a >= lo - 8 && a <= hi + 8;
      assert.ok(
        within(f.frame.x, toggle.x * 2, (toggle.x + toggle.w) * 2) &&
          within(f.frame.x + f.frame.w, toggle.x * 2, (toggle.x + toggle.w) * 2) &&
          within(f.frame.y, toggle.y * 2, (toggle.y + toggle.h) * 2) &&
          within(f.frame.y + f.frame.h, toggle.y * 2, (toggle.y + toggle.h) * 2),
        JSON.stringify({ ...f.frame, png: "…", toggle }),
      );
      const after = await ask();
      const flipped = after.find((x) => x.role === "toggle" && x.label === "Sounds")!;
      // on is a state, not a word in the value (MYLA-1580)
      assert.notEqual(flipped.states?.includes("checked"), toggle.states?.includes("checked"), "the toggle's state changed");
    });

    await t.test("typing into the name field", async () => {
      const field = (await ask()).find((x) => x.role === "field")!;
      assert.ok(field);
      const n = frames.length;
      session.input({ pointer: "down", ...centre(field), button: "left", mods: "" });
      session.input({ pointer: "up", ...centre(field), button: "left", mods: "" });
      session.input({ key: "end", mods: "", down: true });
      session.input({ key: "end", mods: "", down: false });
      session.input({ key: "x", mods: "", down: true });
      session.input({ text: "x" });
      session.input({ key: "x", mods: "", down: false });
      await frameAfter("the field's frame", n);
      assert.equal(field.value, "Ada");
      let value = "";
      for (let i = 0; i < 50 && value !== "Adax"; i++) value = (await ask()).find((x) => x.role === "field")!.value;
      assert.equal(value, "Adax");
    });

    await t.test("another preview of the file, and a theme switch", async () => {
      const states = statuses.length;
      session.select("section_preview");
      await until("the section", () => hellos.at(-1)!.showing === "section_preview" && session.status.kind === "showing");
      assert.ok(statuses.slice(states).every((s) => s.hasPicture));
      const light = frames.at(-1)!.frame;
      assert.deepEqual([light.width, light.height], [640, 280]);
      const n = frames.length;
      session.setTheme("dark");
      const dark = await frameAfter("the dark frame", n, isWhole);
      assert.deepEqual([dark.frame.width, dark.frame.height], [640, 280]);
      assert.notEqual(dark.frame.png, light.png);
      session.setTheme("light");
      session.select("settings_preview");
      await until("the settings again", () => hellos.at(-1)!.showing === "settings_preview" && session.status.kind === "showing");
      watch();
    });

    await t.test("a resize, a redraw", async () => {
      let n = frames.length;
      session.setSize({ width: 400, height: 600 }, 1);
      const resized = await frameAfter("the resized frame", n, isWhole);
      assert.deepEqual([resized.frame.width, resized.frame.height, resized.frame.scale], [400, 600, 1]);
      assert.deepEqual(pngSize(resized.frame.png), [400, 600]);
      n = frames.length;
      session.refresh();
      const redrawn = await frameAfter("the redraw's frame", n);
      assert.ok(isWhole(redrawn.frame));
      assert.deepEqual([redrawn.frame.width, redrawn.frame.height], [400, 600]);
    });

    await t.test("an edit and a rebuild: a new first frame, never blank", async () => {
      session.setSize(undefined, 2);
      await until("back to its own size", () => frames.at(-1)!.frame.width === 720);
      const before = frames.at(-1)!.frame;
      const states = statuses.length;
      fs.writeFileSync(FILE, fs.readFileSync(FILE, "utf8").replace('toggle("Dark mode"', 'toggle("Night mode"'));
      const n = frames.length;
      const t0 = Date.now();
      await session.rebuild();
      await until("showing again", () => statuses.slice(states).some((s) => s.kind === "showing"));
      timings.rebuild = Date.now() - t0;
      const seen = statuses.slice(states);
      assert.deepEqual(
        seen.map((s) => s.kind),
        ["checking", "building", "starting", "showing"],
      );
      assert.ok(seen.every((s) => s.hasPicture), "the picture stayed");
      const first = frames.slice(n).find((f) => isWhole(f.frame))!;
      assert.deepEqual([first.frame.width, first.frame.height], [720, 1040]);
      assert.notEqual(first.frame.png, before.png, "the new picture differs");
      assert.ok((await ask()).some((x) => x.label === "Night mode"));
      watch();
    });

    await t.test("a type error: the check's message and line over the kept picture", async () => {
      const text = fs.readFileSync(FILE, "utf8");
      fs.writeFileSync(FILE, `${text}\nfun broken() -> int {\n    return "s"\n}\n`);
      const line = text.split("\n").length + 2;
      await session.rebuild();
      await until("the error", () => session.status.kind === "error");
      const e = session.status.error!;
      assert.match(e.message, /return type mismatch/);
      assert.equal(e.file, FILE);
      assert.equal(e.line, line);
      assert.ok(session.status.hasPicture);
      assert.equal(session.pids().length, 1, "the last picture's process still runs");
    });
  } finally {
    watch();
    await session.dispose();
    await until("every process gone", () => descendants.every((p) => !alive(p)), 5000).catch(() => undefined);
    const left = descendants.filter(alive);
    for (const p of left) process.kill(p, "SIGKILL");
    assert.deepEqual(left, [], "processes left after the session ended");
    console.log(`# timings (ms): ${JSON.stringify(timings)}`);
  }
});
