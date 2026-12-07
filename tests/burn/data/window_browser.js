// window_browser.js — std.window in a page (tools/wasm/window.html) in
// Chromium through Playwright (tests/burn/test_window_page.py, MYLA-1146):
//
//     node window_browser.js <dir> [shots-dir]
//
// serves <dir> (the page, its modules, counter.wasm and settings.wasm built
// for wasm32-wasi) and, at device scale factors 1 and 2: the counter's
// canvas read back once it shows its first frame, a click on "+" through
// the mouse (real pointer events) and the canvas read again, the settings
// form's name field typed into, its toggle clicked, its frame resized; the
// CPU time the page's process spent over a second of an idle counter;
// how long a frame of 800x600 at scale 2 takes to put. Prints JSON; with a
// shots directory, screenshots of the pages there.

const { chromium } = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path');
const root = process.argv[2];
const shots = process.argv[3] || '';
const types = { '.html': 'text/html', '.mjs': 'text/javascript', '.js': 'text/javascript', '.wasm': 'application/wasm' };

const server = http.createServer((req, res) => {
  const f = path.join(root, req.url === '/' ? 'window.html' : decodeURIComponent(req.url.split('?')[0]));
  if (!f.startsWith(root) || !fs.existsSync(f)) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream' });
  res.end(fs.readFileSync(f));
});

// Wait until the canvas has shown `n` pictures (the host counts them).
async function framesAtLeast(page, n) {
  await page.waitForFunction((k) => window.windowHost && window.windowHost.frames >= k, n, { timeout: 60000 });
}

// The canvas's pixels and size.
async function canvasPixels(page) {
  return page.evaluate(() => {
    const c = document.getElementById('canvas');
    const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
    let s = '';
    for (let i = 0; i < d.length; i += 8192) s += String.fromCharCode(...d.subarray(i, i + 8192));
    return { width: c.width, height: c.height, rgba: btoa(s) };
  });
}

// Settle: the frames the program asked for shown, no more coming.
async function settle(page) {
  let last = -1;
  for (let i = 0; i < 40; i++) {
    const n = await page.evaluate(() => window.windowHost.frames);
    if (n === last) return n;
    last = n;
    await page.waitForTimeout(150);
  }
  return last;
}

// A point of the canvas, in CSS pixels of the page, from one in its pixels.
async function pageXY(page, x, y) {
  return page.evaluate(([px, py]) => {
    const c = document.getElementById('canvas');
    const r = c.getBoundingClientRect();
    return [r.left + px * r.width / c.width, r.top + py * r.height / c.height];
  }, [x, y]);
}

async function counter(browser, port, scale, out) {
  const ctx = await browser.newContext({ deviceScaleFactor: scale, viewport: { width: 760, height: 560 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  const t0 = Date.now();
  await page.goto(`http://127.0.0.1:${port}/window.html?wasm=counter.wasm&args=show`);
  await framesAtLeast(page, 1);
  const firstFrameMs = await page.evaluate(() => performance.now() - window.windowStarted);
  await settle(page);
  const first = await canvasPixels(page);
  const title = await page.title();
  if (shots) await page.screenshot({ path: path.join(shots, `web-${scale === 2 ? 1 : 3}-counter-at-${scale}.png`), fullPage: true });
  // idle: the CPU the renderer spends over a second
  const cdp = await ctx.newCDPSession(page);
  await cdp.send('Performance.enable');
  const cpu = async () => (await cdp.send('Performance.getMetrics')).metrics.find((m) => m.name === 'TaskDuration').value;
  const c0 = await cpu();
  await page.waitForTimeout(1000);
  const idleCpuMs = (await cpu() - c0) * 1000;
  // "+" is the second button of the row: found by clicking where the
  // headless picture has it (the test gives its centre in pixels)
  const [px, py] = await pageXY(page, out.plus[0] * scale, out.plus[1] * scale);
  const before = await page.evaluate(() => window.windowHost.frames);
  await page.mouse.move(px, py);
  await page.mouse.click(px, py);
  await framesAtLeast(page, before + 1);
  await settle(page);
  const after = await canvasPixels(page);
  const cursor = await page.evaluate(() => document.getElementById('canvas').style.cursor);
  if (shots) await page.screenshot({ path: path.join(shots, `web-${scale === 2 ? 2 : 4}-counter-clicked-at-${scale}.png`), fullPage: true });
  await ctx.close();
  return { first, after, title, errors, firstFrameMs, idleCpuMs, loadMs: Date.now() - t0, cursor };
}

async function settings(browser, port, scale, out) {
  const ctx = await browser.newContext({ deviceScaleFactor: scale, viewport: { width: 760, height: 760 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  await page.goto(`http://127.0.0.1:${port}/window.html?wasm=settings.wasm&args=show&fill=1`);
  await framesAtLeast(page, 1);
  await settle(page);
  const first = await canvasPixels(page);
  // the name field: clicked, its text selected and replaced by typing
  const [nx, ny] = await pageXY(page, out.name[0] * scale, out.name[1] * scale);
  await page.mouse.click(nx, ny);
  await page.keyboard.press('Control+A');
  await page.keyboard.type('Zoë');
  await settle(page);
  const typed = await canvasPixels(page);
  if (shots && scale === 2) await page.screenshot({ path: path.join(shots, 'web-5-settings-typed.png'), fullPage: true });
  // the dark theme's toggle
  const [tx, ty] = await pageXY(page, out.toggle[0] * scale, out.toggle[1] * scale);
  await page.mouse.click(tx, ty);
  await settle(page);
  const toggled = await canvasPixels(page);
  if (shots && scale === 2) await page.screenshot({ path: path.join(shots, 'web-6-settings-dark.png'), fullPage: true });
  // the frame made narrower and taller: a resize, laid out again
  await page.evaluate(() => { const f = document.getElementById('frame'); f.style.width = '300px'; f.style.height = '600px'; });
  await page.waitForFunction(() => document.getElementById('canvas').width === Math.round(300 * devicePixelRatio), null,
    { timeout: 30000 });
  await settle(page);
  const resized = await canvasPixels(page);
  if (shots && scale === 2) await page.screenshot({ path: path.join(shots, 'web-7-settings-resized.png'), fullPage: true });
  const log = await page.evaluate(() => window.windowLog);
  await ctx.close();
  return { first, typed, toggled, resized, errors, log };
}

// putImageData of an 800x600 frame at scale 2 (1600x1200) and of a
// 1600x1200 frame, the median of 20.
async function measure(browser, port) {
  const ctx = await browser.newContext({ deviceScaleFactor: 2 });
  const page = await ctx.newPage();
  await page.goto(`http://127.0.0.1:${port}/window.html?wasm=none.wasm`);
  const r = await page.evaluate(() => {
    const c = document.createElement('canvas');
    document.body.append(c);
    const time = (w, h) => {
      c.width = w; c.height = h;
      const g = c.getContext('2d');
      const px = new Uint8ClampedArray(w * h * 4).fill(200);
      const ts = [];
      for (let i = 0; i < 20; i++) {
        px[i * 4] = i;
        const t = performance.now();
        g.putImageData(new ImageData(px, w, h), 0, 0);
        g.getImageData(0, 0, 1, 1);
        ts.push(performance.now() - t);
      }
      ts.sort((a, b) => a - b);
      return ts[10];
    };
    return { put1600x1200Ms: time(1600, 1200), put800x600Ms: time(800, 600) };
  });
  await ctx.close();
  return r;
}

// A browser without JSPI (its two functions taken away before the page
// runs): what the page says.
async function unsupported(browser, port) {
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  await page.addInitScript(() => { delete WebAssembly.Suspending; delete WebAssembly.promising; });
  await page.goto(`http://127.0.0.1:${port}/window.html?wasm=counter.wasm`);
  await page.waitForFunction(() => window.windowState === 'unsupported', null, { timeout: 30000 });
  const text = await page.textContent('#unsupported');
  await ctx.close();
  return text;
}

server.listen(0, async () => {
  const port = server.address().port;
  const out = JSON.parse(fs.readFileSync(path.join(root, 'points.json'), 'utf8'));
  const browser = await chromium.launch();
  const result = { version: browser.version() };
  try {
    result.counter1 = await counter(browser, port, 1, out);
    result.counter2 = await counter(browser, port, 2, out);
    result.settings1 = await settings(browser, port, 1, out);
    result.settings2 = await settings(browser, port, 2, out);
    result.measure = await measure(browser, port);
    result.unsupported = await unsupported(browser, port);
  } catch (e) {
    result.failure = String(e && e.stack || e);
  }
  console.log(JSON.stringify(result));
  await browser.close();
  server.close();
});
