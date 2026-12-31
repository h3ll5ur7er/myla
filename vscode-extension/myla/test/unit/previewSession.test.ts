// The preview session's state machine (src/preview/session.ts) against the
// fake preview process (test/fixtures/fake-preview.mjs): the first frame, the
// picture that never goes blank, errors over the dimmed picture, crashes,
// debounced saves, and no process left behind.
import { afterEach, test } from "node:test";
import assert from "node:assert/strict";
import * as fs from "node:fs";
import * as os from "node:os";
import * as path from "node:path";
import { spawnProcess, type Spawn } from "../../src/preview/client.ts";
import { PreviewSession, type SessionStatus, type StateKind } from "../../src/preview/session.ts";
import type { FrameMessage, HelloMessage } from "../../src/preview/protocol.ts";

const EXTENSION = path.resolve(import.meta.dirname, "..", "..");
const FAKE = path.join(EXTENSION, "test", "fixtures", "fake-preview.mjs");
// the fake doesn't read it; its directory is where the processes run
const FILE = path.join(EXTENSION, "test", "fixtures", "previews.my");

interface Harness {
  session: PreviewSession;
  states: StateKind[];
  statuses: SessionStatus[];
  frames: FrameMessage["frame"][];
  hellos: HelloMessage["hello"][];
  /** The pointer's shapes and the copies, in order. */
  said: string[];
  spawned: { args: string[]; pid?: number }[];
  /** The environment of the next processes. */
  env: Record<string, string>;
  until(what: string, pred: () => boolean, ms?: number): Promise<void>;
}

/** Every session a test made, ended after it whatever happened, so a failing test leaves no process behind. */
const sessions: PreviewSession[] = [];
afterEach(async () => {
  await Promise.all(sessions.splice(0).map((s) => s.dispose()));
});

function harness(opts: { cli?: boolean; debounceMs?: number; quitGraceMs?: number; size?: { width: number; height: number }; scale?: number; locale?: string; readClipboard?: () => Promise<string> } = {}): Harness {
  const h = { states: [], statuses: [], frames: [], hellos: [], said: [], spawned: [], env: {} } as unknown as Harness;
  const spawn: Spawn = (command, args, o) => {
    const child = spawnProcess(command, args, { ...o, env: { ...process.env, ...h.env } });
    h.spawned.push({ args, pid: child.pid });
    return child;
  };
  const waiters: (() => void)[] = [];
  const poke = () => waiters.splice(0).forEach((w) => w());
  h.session = new PreviewSession(
    {
      file: FILE,
      theme: "light",
      scale: opts.scale ?? 1,
      size: opts.size,
      locale: opts.locale,
      readClipboard: opts.readClipboard,
      resolveCli: () => (opts.cli === false ? { missing: "The myla CLI wasn't found: build it with scripts/bootstrap.sh" } : { command: process.execPath, args: [FAKE] }),
      spawn,
      debounceMs: opts.debounceMs ?? 50,
      quitGraceMs: opts.quitGraceMs ?? 300,
    },
    {
      state: (s) => {
        h.states.push(s.kind);
        h.statuses.push(s);
        poke();
      },
      frame: (f) => {
        h.frames.push(f);
        poke();
      },
      hello: (x) => {
        h.hellos.push(x);
        poke();
      },
      cursor: (c) => {
        h.said.push(`cursor ${c}`);
        poke();
      },
      copied: (t) => {
        h.said.push(`copied ${t}`);
        poke();
      },
    },
  );
  sessions.push(h.session);
  h.until = (what, pred, ms = 5000) =>
    new Promise((resolve, reject) => {
      // checked at each event of the session, and every 20 ms for what isn't one (a process's end)
      const poll = setInterval(() => check(), 20);
      const timer = setTimeout(() => {
        clearInterval(poll);
        reject(new Error(`timed out waiting for ${what}; states ${h.states.join(" ")}`));
      }, ms);
      const check = () => {
        if (pred()) {
          clearTimeout(timer);
          clearInterval(poll);
          resolve();
        } else if (!waiters.includes(check)) waiters.push(check);
      };
      check();
    });
  return h;
}

function alive(pid: number | undefined): boolean {
  if (pid === undefined) return false;
  try {
    process.kill(pid, 0);
    return true;
  } catch {
    return false;
  }
}

async function closeAndCheck(h: Harness): Promise<void> {
  await h.session.dispose();
  assert.equal(h.session.status.kind, "stopped");
  assert.deepEqual(h.session.pids(), []);
  for (const s of h.spawned) assert.ok(!alive(s.pid), `process ${s.pid} (${s.args.join(" ")}) is left running`);
}

test("the first frame: checking, building, starting, showing", async () => {
  const h = harness();
  h.session.start();
  await h.until("showing", () => h.session.status.kind === "showing");
  assert.deepEqual(h.states, ["checking", "building", "starting", "showing"]);
  // the check is `--list` (it gives the sizes too), then the preview
  assert.deepEqual(
    h.spawned.map((s) => s.args.slice(1)),
    [
      ["preview", FILE, "--list"],
      ["preview", FILE],
    ],
  );
  assert.equal(h.frames.length, 1);
  assert.deepEqual([h.frames[0].width, h.frames[0].height, h.frames[0].w], [200, 120, 200]);
  assert.equal(h.hellos[0].showing, "counter_at_three");
  assert.equal(h.session.preview, "counter_at_three");
  assert.ok(h.session.status.hasPicture);
  // a click: a small damaged frame
  h.session.input({ pointer: "down", x: 40, y: 40, button: "left", mods: "" });
  await h.until("the click's frame", () => h.frames.length === 2);
  assert.deepEqual([h.frames[1].x, h.frames[1].y, h.frames[1].w, h.frames[1].h], [32, 32, 16, 16]);
  await closeAndCheck(h);
});

/** A file the fake process logs the lines it gets to; `lines` reads them. */
function logged(h: Harness): { lines(): string[] } {
  const log = path.join(fs.mkdtempSync(path.join(os.tmpdir(), "myla-preview-session-")), "log");
  h.env.FAKE_PREVIEW_LOG = log;
  return { lines: () => (fs.existsSync(log) ? fs.readFileSync(log, "utf8").split("\n") : []) };
}

test("the locale and the clipboard's bridge are sent as the process starts, and to the next one", async () => {
  const h = harness({ locale: "de-CH", readClipboard: async () => "" });
  const log = logged(h);
  const count = (line: string) => log.lines().filter((l) => l === line).length;
  h.session.start();
  await h.until("showing", () => h.session.status.kind === "showing");
  assert.deepEqual([count('{"locale":"de-CH"}'), count('{"bridge":"clipboard"}')], [1, 1]);
  h.session.setLocale("qps");
  await h.until("the locale picked", () => count('{"locale":"qps"}') === 1);
  await h.session.rebuild();
  await h.until("the next process", () => h.spawned.length === 4 && h.session.status.kind === "showing");
  assert.deepEqual([count('{"locale":"de-CH"}'), count('{"locale":"qps"}'), count('{"bridge":"clipboard"}')], [1, 2, 2]);
  await closeAndCheck(h);
});

test("the pointer's shape and copies are passed on; another process starts with the arrow", async () => {
  const h = harness();
  h.session.start();
  await h.until("showing", () => h.session.status.kind === "showing");
  h.session.input({ pointer: "move", x: 20, y: 20, mods: "" });
  h.session.input({ key: "c", mods: "ctrl", down: true });
  await h.until("the copy", () => h.said.length === 3);
  assert.deepEqual(h.said, ["cursor default", "cursor text", "copied fake copy"]);
  h.session.select("settings_dark");
  await h.until("the other preview", () => h.hellos.length === 2 && h.session.status.kind === "showing");
  assert.equal(h.said.at(-1), "cursor default");
  await closeAndCheck(h);
});

test("a paste is answered with the clipboard's text, and with none when it can't be read", async () => {
  let clipboard: () => Promise<string> = async () => 'x "y"\n';
  const h = harness({ readClipboard: () => clipboard() });
  const log = logged(h);
  h.session.start();
  await h.until("showing", () => h.session.status.kind === "showing");
  h.session.input({ key: "v", mods: "ctrl", down: true });
  await h.until("the answer", () => log.lines().includes('{"clipboard":"x \\"y\\"\\n"}'));
  clipboard = async () => {
    throw new Error("no clipboard");
  };
  h.session.input({ key: "v", mods: "ctrl", down: true });
  await h.until("an answer all the same", () => log.lines().includes('{"clipboard":""}'));
  await closeAndCheck(h);
});

test("the size and scale the panel asks for count for the first frame", async () => {
  const h = harness({ size: { width: 100, height: 50 }, scale: 2 });
  h.session.start();
  await h.until("showing", () => h.frames.length > 0);
  assert.deepEqual([h.frames[0].width, h.frames[0].height, h.frames[0].scale], [200, 100, 2]);
  h.session.setSize(undefined, 2);
  await h.until("the preview's own size", () => h.frames.length > 1);
  assert.deepEqual([h.frames[1].width, h.frames[1].height], [400, 240]);
  await closeAndCheck(h);
});

test("the preview's own size, from the listing, at the panel's scale in the first frame", async () => {
  const h = harness({ scale: 2 });
  h.session.start();
  await h.until("a frame", () => h.frames.length > 0);
  assert.deepEqual([h.frames[0].width, h.frames[0].height, h.frames[0].scale], [400, 240, 2]);
  await closeAndCheck(h);
});

test("a rebuild keeps the old picture until the new process's first frame", async () => {
  const h = harness();
  h.session.start();
  await h.until("showing", () => h.session.status.kind === "showing");
  const oldPid = h.spawned[1].pid;
  h.env.FAKE_PREVIEW_DELAY = "400";
  const states = h.states.length;
  void h.session.rebuild();
  await h.until("building", () => h.session.status.kind === "building");
  // the old process still runs and still answers
  assert.ok(alive(oldPid));
  h.session.input({ pointer: "down", x: 1, y: 1, button: "left", mods: "" });
  await h.until("the old process's frame", () => h.frames.length === 2);
  assert.equal(h.frames[1].w, 16);
  await h.until("showing again", () => h.session.status.kind === "showing");
  assert.deepEqual(h.states.slice(states), ["checking", "building", "starting", "showing"]);
  // the new one's first frame is whole; the old one was asked to quit
  assert.equal(h.frames[2].w, 200);
  await h.until("the old process ends", () => !alive(oldPid), 3000);
  await closeAndCheck(h);
});

test("a failed check shows over the dimmed picture with its place; the old process keeps the picture", async () => {
  const h = harness();
  h.session.start();
  await h.until("showing", () => h.session.status.kind === "showing");
  const oldPid = h.spawned[1].pid;
  h.env.FAKE_PREVIEW_CHECK_ERROR = "1";
  void h.session.rebuild();
  await h.until("the error", () => h.session.status.kind === "error");
  const s = h.session.status;
  assert.equal(s.hasPicture, true);
  assert.match(s.error!.message, /unknown name 'conter_view'/);
  assert.equal(s.error!.file, FILE);
  assert.equal(s.error!.line, 5);
  assert.ok(alive(oldPid));
  // fixed: shows again
  delete h.env.FAKE_PREVIEW_CHECK_ERROR;
  void h.session.rebuild();
  await h.until("showing", () => h.session.status.kind === "showing");
  await closeAndCheck(h);
});

test("a build that fails before its hello is an error with the compiler's place", async () => {
  const h = harness();
  h.env.FAKE_PREVIEW_BUILD_ERROR = "1";
  h.session.start();
  await h.until("the error", () => h.session.status.kind === "error");
  assert.equal(h.session.status.error!.line, 5);
  assert.equal(h.session.status.hasPicture, false);
  await closeAndCheck(h);
});

test("a runtime error from the process: its message, file and line", async () => {
  const h = harness();
  h.session.start();
  await h.until("showing", () => h.session.status.kind === "showing");
  h.session.input({ key: "f9", mods: "", down: true });
  await h.until("the error", () => h.session.status.kind === "error");
  const e = h.session.status.error!;
  assert.equal(e.message, "the fake preview failed on purpose");
  assert.equal(e.file, FILE);
  assert.equal(e.line, 3);
  assert.ok(h.session.status.hasPicture);
  // the input stops going anywhere while the error shows
  h.session.input({ pointer: "down", x: 1, y: 1, button: "left", mods: "" });
  await closeAndCheck(h);
});

test("a crash: the exit and the panic's place", async () => {
  const h = harness();
  h.env.FAKE_PREVIEW_CRASH = "1";
  h.session.start();
  await h.until("the error", () => h.session.status.kind === "error");
  const e = h.session.status.error!;
  assert.match(e.message, /ended with 101: panic: index 7 out of range/);
  assert.equal(e.file, path.join(path.dirname(FILE), "fake.my"));
  assert.equal(e.line, 12);
  assert.ok(h.session.status.hasPicture);
  await closeAndCheck(h);
});

test("without a CLI: the message that says how to build it", async () => {
  const h = harness({ cli: false });
  h.session.start();
  await h.until("the error", () => h.session.status.kind === "error");
  assert.match(h.session.status.error!.message, /scripts\/bootstrap\.sh/);
  assert.equal(h.spawned.length, 0);
  await closeAndCheck(h);
});

test("saves close together rebuild once", async () => {
  const h = harness({ debounceMs: 80 });
  h.session.start();
  await h.until("showing", () => h.session.status.kind === "showing");
  for (let i = 0; i < 5; i++) h.session.saved();
  await new Promise((r) => setTimeout(r, 40));
  h.session.saved();
  await h.until("showing again", () => h.states.filter((s) => s === "showing").length === 2);
  assert.equal(h.spawned.filter((s) => s.args.includes("--list")).length, 2);
  await closeAndCheck(h);
});

test("closing while a new process builds ends both, and the check", async () => {
  const h = harness();
  h.session.start();
  await h.until("showing", () => h.session.status.kind === "showing");
  h.env.FAKE_PREVIEW_DELAY = "5000";
  void h.session.rebuild();
  await h.until("building", () => h.session.status.kind === "building");
  assert.equal(h.session.pids().length, 2);
  await closeAndCheck(h);
});

test("closing during the check ends it", async () => {
  const h = harness();
  h.session.start();
  await h.until("checking", () => h.session.status.kind === "checking");
  await closeAndCheck(h);
  assert.equal(h.spawned.length, 1);
});

test("a process that ignores quit is killed", async () => {
  const h = harness({ quitGraceMs: 150 });
  h.env.FAKE_PREVIEW_IGNORE_QUIT = "1";
  h.session.start();
  await h.until("showing", () => h.session.status.kind === "showing");
  const t0 = Date.now();
  await closeAndCheck(h);
  assert.ok(Date.now() - t0 >= 140);
});

test("another preview of the file: a new process with --only", async () => {
  const h = harness();
  h.session.start();
  await h.until("showing", () => h.session.status.kind === "showing");
  h.session.select("settings_dark");
  await h.until("the other preview", () => h.hellos.length === 2);
  assert.deepEqual(h.spawned.at(-1)!.args.slice(1), ["preview", FILE, "--only", "settings_dark"]);
  assert.equal(h.hellos[1].showing, "settings_dark");
  assert.deepEqual([h.frames.at(-1)!.width, h.frames.at(-1)!.height], [380, 520]);
  await closeAndCheck(h);
});
