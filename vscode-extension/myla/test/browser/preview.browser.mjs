// The preview page in Chromium (Playwright): the page's HTML with its content
// security policy, a stand-in `acquireVsCodeApi`, frames from the fake preview
// process drawn on the canvas and compared pixel for pixel with its PNGs at
// device scale factors 1 and 2, and the input the page sends (pointer in
// points, keys, text, the wheel; VS Code's chords left alone).
//
//   npm run test:browser
//
// Not part of `npm test`: CI's extension job has no browser. Needs
// `playwright` resolvable (a global install works) and its Chromium;
// PLAYWRIGHT_CHROMIUM names another executable. PREVIEW_SCREENSHOTS=<dir>
// keeps screenshots (light and dark, scale 1 and 2, narrow, an error) to look at.
import { test } from "node:test";
import assert from "node:assert/strict";
import * as fs from "node:fs";
import * as os from "node:os";
import * as path from "node:path";
import { execSync } from "node:child_process";
import { createRequire } from "node:module";
import { pathToFileURL } from "node:url";
import { inflateSync } from "node:zlib";
import { previewHtml } from "../../src/preview/html.ts";
import { PreviewClient, spawnProcess } from "../../src/preview/client.ts";

const EXTENSION = path.resolve(import.meta.dirname, "..", "..");
const FAKE = path.join(EXTENSION, "test", "fixtures", "fake-preview.mjs");
const SCRIPT = path.join(EXTENSION, "out", "preview.js");
const SHOTS = process.env.PREVIEW_SCREENSHOTS;
const REPO = path.resolve(EXTENSION, "..", "..");
const CLI = process.env.MYLA_CLI ?? path.join(REPO, "build", "myla");
const FONT = path.join(REPO, "tests", "burn", "data", "images", "fonts", "MylaTestSans.ttf");
const SETTINGS = path.join(REPO, "examples", "ui_settings.my");

function loadPlaywright() {
  for (const from of [EXTENSION, process.cwd(), os.homedir()]) {
    try {
      return createRequire(path.join(from, "x.js"))("playwright");
    } catch {
      // next
    }
  }
  try {
    // a global install
    const root = execSync("npm root -g", { encoding: "utf8" }).trim();
    return createRequire(path.join(root, "x.js"))("playwright");
  } catch {
    return undefined;
  }
}
const playwright = loadPlaywright();

/** RGBA pixels of an 8-bit RGB or RGBA PNG (std.image.png writes RGB for an opaque picture), any of the five row filters. */
function decodePng(buf) {
  let at = 8;
  let width = 0;
  let height = 0;
  let bpp = 4;
  const idat = [];
  while (at < buf.length) {
    const len = buf.readUInt32BE(at);
    const type = buf.toString("latin1", at + 4, at + 8);
    const data = buf.subarray(at + 8, at + 8 + len);
    if (type === "IHDR") {
      [width, height] = [data.readUInt32BE(0), data.readUInt32BE(4)];
      assert.ok(data[8] === 8 && (data[9] === 6 || data[9] === 2) && data[12] === 0, "8-bit RGB or RGBA, not interlaced");
      bpp = data[9] === 6 ? 4 : 3;
    }
    if (type === "IDAT") idat.push(data);
    at += 12 + len;
  }
  const raw = inflateSync(Buffer.concat(idat));
  const stride = width * bpp;
  const rows = Buffer.alloc(stride * height);
  for (let y = 0; y < height; y++) {
    const filter = raw[y * (stride + 1)];
    const row = raw.subarray(y * (stride + 1) + 1, (y + 1) * (stride + 1));
    for (let i = 0; i < stride; i++) {
      const a = i >= bpp ? rows[y * stride + i - bpp] : 0;
      const b = y > 0 ? rows[(y - 1) * stride + i] : 0;
      const c = i >= bpp && y > 0 ? rows[(y - 1) * stride + i - bpp] : 0;
      let pred = 0;
      if (filter === 1) pred = a;
      else if (filter === 2) pred = b;
      else if (filter === 3) pred = (a + b) >> 1;
      else if (filter === 4) {
        const p = a + b - c;
        const [pa, pb, pc] = [Math.abs(p - a), Math.abs(p - b), Math.abs(p - c)];
        pred = pa <= pb && pa <= pc ? a : pb <= pc ? b : c;
      } else assert.equal(filter, 0, "a PNG row filter");
      rows[y * stride + i] = (row[i] + pred) & 0xff;
    }
  }
  if (bpp === 4) return { width, height, px: rows };
  const px = Buffer.alloc(width * height * 4, 255);
  for (let i = 0; i < width * height; i++) rows.copy(px, i * 4, i * 3, i * 3 + 3);
  return { width, height, px };
}

/** The fake preview process, its frames collected. */
function fake() {
  const child = spawnProcess(process.execPath, [FAKE, "preview", "x.my"], {});
  const frames = [];
  const waiters = [];
  const client = new PreviewClient(child, {
    message: (m) => {
      if ("frame" in m) frames.push(m.frame);
      waiters.splice(0).forEach((w) => w());
    },
  });
  const frameCount = (n) =>
    new Promise((resolve, reject) => {
      const t = setTimeout(() => reject(new Error(`waited for ${n} frames, have ${frames.length}`)), 5000);
      const check = () => (frames.length >= n ? (clearTimeout(t), resolve(frames[n - 1])) : waiters.push(check));
      check();
    });
  return { client, frames, frameCount };
}

const DARK = `
  --vscode-editor-background: #1f1f1f; --vscode-foreground: #cccccc; --vscode-descriptionForeground: #9d9d9d;
  --vscode-editorWidget-background: #202020; --vscode-panel-border: #2b2b2b; --vscode-dropdown-background: #313131;
  --vscode-dropdown-foreground: #cccccc; --vscode-dropdown-border: #3c3c3c; --vscode-focusBorder: #0078d4;
  --vscode-button-secondaryBackground: #313131; --vscode-button-secondaryForeground: #cccccc;
  --vscode-inputValidation-errorBackground: #5a1d1d; --vscode-inputValidation-errorBorder: #be1100;
  --vscode-errorForeground: #f85149; --vscode-textLink-foreground: #4daafc;`;

async function openPage(browser, dir, { scale, width = 760, height = 420, dark = false }) {
  const context = await browser.newContext({ deviceScaleFactor: scale, viewport: { width, height } });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  await page.addInitScript((darkVars) => {
    window.__posted = [];
    window.__state = undefined;
    window.acquireVsCodeApi = () => ({
      postMessage: (m) => window.__posted.push(m),
      getState: () => window.__state,
      setState: (s) => (window.__state = s),
    });
    // as VS Code sets its theme's variables: through the CSSOM, which the
    // content security policy allows (a style attribute it would not)
    document.addEventListener("DOMContentLoaded", () => {
      for (const decl of darkVars.split(";")) {
        const [name, value] = decl.split(":").map((x) => x.trim());
        if (name) document.documentElement.style.setProperty(name, value);
      }
    });
  }, dark ? DARK : "");
  const html = previewHtml({
    cspSource: "file:",
    scriptUri: pathToFileURL(SCRIPT).href,
    styleUri: pathToFileURL(path.join(EXTENSION, "media", "preview.css")).href,
    title: "a.my",
  });
  const file = path.join(dir, `page-${scale}-${width}x${height}-${dark}.html`);
  fs.writeFileSync(file, html);
  await page.goto(pathToFileURL(file).href);
  await page.waitForFunction(() => window.__posted.some((m) => m.type === "ready"));
  return { context, page, errors };
}

const toPage = (page, message) => page.evaluate((m) => window.postMessage(m, "*"), message);

const TOOLBAR = {
  file: "/w/previews.my",
  fileName: "previews.my",
  previews: [
    { name: "counter_at_three", title: "counter_at_three", line: 4, width: 200, height: 120, kind: "view" },
    { name: "settings_dark", title: "Settings, dark", line: 9, width: 380, height: 520, kind: "model" },
  ],
  preview: "counter_at_three",
  themeChoice: "follow",
  locale: "",
  locales: ["qps", "de-CH"],
  scale: 1,
  size: null,
  ownSize: { width: 200, height: 120 },
};

async function canvasPixels(page) {
  return page.evaluate(() => {
    const c = document.getElementById("canvas");
    const d = c.getContext("2d").getImageData(0, 0, c.width, c.height);
    return { width: c.width, height: c.height, css: [c.getBoundingClientRect().width, c.getBoundingClientRect().height], data: Array.from(d.data) };
  });
}

function samePixels(actual, expected, what) {
  assert.deepEqual([actual.width, actual.height], [expected.width, expected.height], `${what}: size`);
  const want = expected.px;
  let bad = 0;
  for (let i = 0; i < want.length; i++) if (actual.data[i] !== want[i]) bad++;
  assert.equal(bad, 0, `${what}: ${bad} channel values differ`);
}

const launch = () =>
  playwright.chromium.launch(process.env.PLAYWRIGHT_CHROMIUM ? { executablePath: process.env.PLAYWRIGHT_CHROMIUM } : {}).catch(() =>
    playwright.chromium.launch({ executablePath: "/opt/pw-browsers/chromium" }),
  );

test("the preview page in Chromium", { skip: (!playwright && "playwright isn't installed") || (!fs.existsSync(SCRIPT) && "run npm run build first") }, async (t) => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "myla-preview-"));
  if (SHOTS) fs.mkdirSync(SHOTS, { recursive: true });
  const browser = await launch();
  const fakes = [];
  t.after(async () => {
    await Promise.all(fakes.map((f) => f.client.end(200)));
    await browser.close();
    fs.rmSync(dir, { recursive: true, force: true });
  });

  for (const scale of [1, 2]) {
    await t.test(`frames, pixel for pixel, and input at device scale factor ${scale}`, async () => {
      const { context, page, errors } = await openPage(browser, dir, { scale });
      const ready = await page.evaluate(() => window.__posted.find((m) => m.type === "ready"));
      assert.equal(ready.devicePixelRatio, scale);
      const f = fake();
      fakes.push(f);
      // the preview at the display's scale, as the extension starts it
      f.client.send({ resize: { width: 200, height: 120, scale } });
      await toPage(page, { type: "toolbar", toolbar: { ...TOOLBAR, scale } });
      await toPage(page, { type: "status", status: { kind: "showing", hasPicture: true } });
      const first = await f.frameCount(1);
      await toPage(page, { type: "frame", frame: first });
      await page.waitForFunction(() => document.body.dataset.frames === "1");
      let shown = await canvasPixels(page);
      // the backing store is the picture's pixels, the CSS box its points
      assert.deepEqual([shown.width, shown.height], [200 * scale, 120 * scale]);
      assert.deepEqual(shown.css, [200, 120]);
      samePixels(shown, decodePng(Buffer.from(first.png, "base64")), "the first frame");

      // a click at (40, 40) points: the page sends it in points, the fake answers with a small frame
      const box = await page.locator("#canvas").boundingBox();
      await page.mouse.click(box.x + 40, box.y + 40);
      const posted = await page.evaluate(() => window.__posted.filter((m) => m.type === "input").map((m) => m.message));
      const down = posted.find((m) => m.pointer === "down");
      assert.deepEqual(down, { pointer: "down", x: 40, y: 40, button: "left", mods: "" });
      assert.ok(posted.some((m) => m.pointer === "up"));
      f.client.send(down);
      const small = await f.frameCount(2);
      assert.deepEqual([small.x, small.y, small.w, small.h], [32 * scale, 32 * scale, 16 * scale, 16 * scale]);
      await toPage(page, { type: "frame", frame: small });
      await page.waitForFunction(() => document.body.dataset.frames === "2");
      // the canvas is now what a whole frame of the fake shows
      f.client.send({ resize: { width: 200, height: 120, scale } });
      const whole = await f.frameCount(3);
      shown = await canvasPixels(page);
      samePixels(shown, decodePng(Buffer.from(whole.png, "base64")), "after the click's damaged frame");

      // keys and text while the canvas has the focus; VS Code's chords are left alone
      await page.evaluate(() => (window.__posted = []));
      await page.keyboard.type("a");
      await page.keyboard.press("Tab");
      await page.keyboard.press("Control+P");
      await page.keyboard.press("Shift+ArrowLeft");
      const keys = await page.evaluate(() => window.__posted.map((m) => m.message));
      assert.deepEqual(keys, [
        { key: "a", mods: "", down: true },
        { text: "a" },
        { key: "a", mods: "", down: false },
        { key: "tab", mods: "", down: true },
        { key: "tab", mods: "", down: false },
        { key: "control", mods: "ctrl", down: true },
        { key: "control", mods: "", down: false },
        { key: "shift", mods: "shift", down: true },
        { key: "left", mods: "shift", down: true },
        { key: "left", mods: "shift", down: false },
        { key: "shift", mods: "", down: false },
      ]);
      // the focus stayed on the preview (Tab didn't move it)
      assert.equal(await page.evaluate(() => document.activeElement.id), "keys");

      // the wheel, in steps, merged within a frame
      await page.evaluate(() => (window.__posted = []));
      await page.mouse.move(box.x + 10, box.y + 20);
      await page.mouse.wheel(0, 100);
      await page.waitForFunction(() => window.__posted.some((m) => m.message.scroll));
      const scroll = await page.evaluate(() => window.__posted.find((m) => m.message.scroll).message);
      // a notch down (Playwright's 100 pixels reach the page divided by the
      // device scale factor; a real wheel's notch is 100 CSS pixels in Chromium)
      assert.deepEqual([scroll.scroll.x, scroll.scroll.y, scroll.scroll.dx], [10, 20, 0]);
      assert.equal(scroll.scroll.dy, 1 / scale);

      if (SHOTS) await page.screenshot({ path: path.join(SHOTS, `preview-light-x${scale}.png`) });
      assert.deepEqual(errors, []);
      await context.close();
    });
  }

  await t.test("dark, narrow, and an error over the dimmed picture", async () => {
    const f = fake();
    fakes.push(f);
    f.client.send({ theme: "dark" });
    f.client.send({ resize: { width: 380, height: 260, scale: 2 } });
    const first = await f.frameCount(1);
    for (const [width, name] of [
      [760, "dark-x2"],
      [300, "dark-narrow"],
    ]) {
      const { context, page, errors } = await openPage(browser, dir, { scale: 2, width, dark: true });
      await toPage(page, { type: "toolbar", toolbar: { ...TOOLBAR, scale: 2, themeChoice: "dark", size: { width: 380, height: 260 } } });
      await toPage(page, { type: "status", status: { kind: "building", hasPicture: true } });
      await toPage(page, { type: "frame", frame: first });
      await page.waitForFunction(() => document.body.dataset.frames === "1");
      // the toolbar fits: nothing of it outside the viewport
      const overflow = await page.evaluate(() =>
        [...document.querySelectorAll(".toolbar > *:not([hidden])")].filter((e) => e.getBoundingClientRect().right > window.innerWidth + 0.5).map((e) => e.id),
      );
      assert.deepEqual(overflow, [], `cut off at ${width}px`);
      assert.equal(await page.locator("#status").textContent(), "Building…");
      assert.equal(await page.locator("#size").inputValue(), "custom");
      if (SHOTS) await page.screenshot({ path: path.join(SHOTS, `preview-${name}.png`) });
      await toPage(page, {
        type: "status",
        status: { kind: "error", hasPicture: true, error: { message: "check error: unknown name 'conter_view'", file: "/w/previews.my", line: 5 } },
      });
      assert.equal(await page.locator("#error-place").textContent(), "previews.my:5");
      assert.equal(await page.evaluate(() => getComputedStyle(document.getElementById("canvas")).opacity), "0.5");
      await page.click("#error-place");
      assert.deepEqual(await page.evaluate(() => window.__posted.at(-1)), { type: "open", file: "/w/previews.my", line: 5 });
      // input stops while the error shows
      await page.evaluate(() => (window.__posted = []));
      await page.mouse.click(30, 120);
      assert.deepEqual(await page.evaluate(() => window.__posted.filter((m) => m.type === "input")), []);
      if (SHOTS) await page.screenshot({ path: path.join(SHOTS, `preview-${name}-error.png`) });
      assert.deepEqual(errors, []);
      await context.close();
    }
  });

  await t.test("the toolbar posts the pickers' choices", async () => {
    const { context, page } = await openPage(browser, dir, { scale: 1 });
    await toPage(page, { type: "toolbar", toolbar: TOOLBAR });
    await page.evaluate(() => (window.__posted = []));
    await page.selectOption("#theme", "dark");
    assert.deepEqual(await page.locator("#locale option").allTextContents(), ["Own language", "Pseudo (qps)", "de-CH"]);
    await page.selectOption("#locale", "qps");
    await page.selectOption("#scale", "2");
    await page.selectOption("#size", "390x844");
    await page.selectOption("#size", "custom");
    await page.fill("#width", "300");
    await page.press("#width", "Enter");
    await page.selectOption("#preview", "settings_dark");
    await page.click("#reload");
    assert.deepEqual(await page.evaluate(() => window.__posted), [
      { type: "theme", choice: "dark" },
      { type: "locale", locale: "qps" },
      { type: "size", size: null, scale: 2 },
      { type: "size", size: { width: 390, height: 844 }, scale: 2 },
      { type: "size", size: { width: 200, height: 120 }, scale: 2 },
      { type: "size", size: { width: 300, height: 120 }, scale: 2 },
      { type: "select", preview: "settings_dark" },
      { type: "reload" },
    ]);
    // the state a window reload restores
    assert.equal((await page.evaluate(() => window.__state)).preview, "counter_at_three");
    await context.close();
  });
});

/** The real `myla preview` of examples/ui_settings.my's settings_preview, its frames and trees collected. */
function real({ theme, scale }) {
  const child = spawnProcess(CLI, ["preview", SETTINGS, "--only", "settings_preview", "--stdlib", path.join(REPO, "lib"), "--font", FONT], {});
  const frames = [];
  const trees = [];
  const waiters = [];
  const client = new PreviewClient(child, {
    message: (m) => {
      if ("frame" in m) frames.push(m.frame);
      if ("tree" in m) trees.push(m.tree.nodes);
      waiters.splice(0).forEach((w) => w());
    },
  });
  // before the first frame, so it is painted with them
  client.send({ theme });
  client.send({ resize: { width: 360, height: 520, scale } });
  const until = (what, pred, ms = 60_000) =>
    new Promise((resolve, reject) => {
      const t = setTimeout(() => reject(new Error(`waited for ${what}`)), ms);
      const check = () => (pred() ? (clearTimeout(t), resolve()) : waiters.push(check));
      check();
    });
  return { client, frames, trees, until };
}

const hasCli = fs.existsSync(CLI) && fs.existsSync(FONT);

test(
  "the real preview's frames in the page: light and dark, scale 1 and 2, and a click through the page",
  { skip: (!playwright && "playwright isn't installed") || (!fs.existsSync(SCRIPT) && "run npm run build first") || (!hasCli && `no myla CLI (${CLI})`), timeout: 300_000 },
  async (t) => {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), "myla-preview-real-"));
    const browser = await launch();
    const procs = [];
    t.after(async () => {
      await Promise.all(procs.map((p) => p.client.end(2000)));
      await browser.close();
      fs.rmSync(dir, { recursive: true, force: true });
    });
    const toolbar = {
      ...TOOLBAR,
      file: SETTINGS,
      fileName: "ui_settings.my",
      previews: [
        { name: "settings_preview", title: "Settings", line: 160, column: 1, width: 360, height: 520, kind: "model" },
        { name: "section_preview", title: "A section", line: 165, column: 1, width: 320, height: 140, kind: "view" },
      ],
      preview: "settings_preview",
      ownSize: { width: 360, height: 520 },
    };
    for (const [theme, scale] of [
      ["light", 1],
      ["light", 2],
      ["dark", 1],
      ["dark", 2],
    ]) {
      await t.test(`${theme}, scale ${scale}`, async () => {
        const p = real({ theme, scale });
        procs.push(p);
        const { context, page, errors } = await openPage(browser, dir, { scale, width: 560, height: 640, dark: theme === "dark" });
        await toPage(page, { type: "toolbar", toolbar: { ...toolbar, scale, themeChoice: theme === "dark" ? "follow" : "light" } });
        await toPage(page, { type: "status", status: { kind: "showing", hasPicture: true } });
        await p.until("the first frame", () => p.frames.length > 0);
        const first = p.frames[0];
        assert.deepEqual([first.width, first.height, first.scale], [360 * scale, 520 * scale, scale]);
        await toPage(page, { type: "frame", frame: first });
        await page.waitForFunction(() => document.body.dataset.frames === "1");
        const shown = await canvasPixels(page);
        assert.deepEqual(shown.css, [360, 520]);
        samePixels(shown, decodePng(Buffer.from(first.png, "base64")), `${theme} at scale ${scale}`);
        if (SHOTS) await page.screenshot({ path: path.join(SHOTS, `settings-${theme}-x${scale}.png`) });

        if (theme === "dark" && scale === 2) {
          // a click through the page's own input: the pointer on the canvas,
          // the messages the page posts, sent to the process, its frames drawn
          p.client.send({ tree: true });
          await p.until("a tree", () => p.trees.length > 0);
          const toggle = p.trees[0].find((n) => n.role === "toggle" && n.label === "Dark mode");
          assert.ok(toggle);
          const box = await page.locator("#canvas").boundingBox();
          const before = await canvasPixels(page);
          await page.evaluate(() => (window.__posted = []));
          const n = p.frames.length;
          await page.mouse.click(box.x + toggle.x + toggle.w - 20, box.y + toggle.y + toggle.h / 2);
          const posted = await page.evaluate(() => window.__posted.filter((m) => m.type === "input").map((m) => m.message));
          for (const m of posted) p.client.send(m);
          assert.deepEqual(
            posted.filter((m) => m.pointer !== "move").map((m) => m.pointer),
            ["down", "up"],
          );
          // the release flips the model's dark mode: frames until the picture settles
          await p.until("the toggle's frames", () => p.frames.length > n);
          await new Promise((r) => setTimeout(r, 500));
          const sent = p.frames.length;
          for (const f of p.frames.slice(n)) await toPage(page, { type: "frame", frame: f });
          await page.waitForFunction((k) => Number(document.body.dataset.frames) === k, 1 + sent - n);
          // the canvas is what a whole frame of the process shows now
          const m = p.frames.length;
          p.client.send({ redraw: true });
          await p.until("the redraw", () => p.frames.length > m);
          const after = await canvasPixels(page);
          samePixels(after, decodePng(Buffer.from(p.frames[m].png, "base64")), "after the click, against a redraw");
          let changed = 0;
          for (let i = 0; i < after.data.length; i += 4) if (after.data[i] !== before.data[i]) changed++;
          assert.ok(changed > (after.width * after.height) / 4, `the picture turned dark: ${changed} pixels changed`);
          if (SHOTS) await page.screenshot({ path: path.join(SHOTS, "settings-dark-x2-clicked.png") });
        }
        assert.deepEqual(errors, []);
        await context.close();
      });
    }
  },
);
