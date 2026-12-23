// input_method_browser.js — an input method in a page's window
// (tools/wasm/window_host.mjs, MYLA-1875) in Chromium through Playwright
// (tests/burn/test_ui_input_method.py):
//
//     node input_method_browser.js <dir> [screenshots]
//
// serves <dir> (tools/wasm/window.html, its modules, form.wasm) and composes
// in the form's fields with the browser's own `Input.imeSetComposition` and
// `Input.insertText`, which go the way of a system's input method: into the
// focused element, whose composition events the page hands to the program.
// With the accessibility mirror and without it. Prints JSON: for each, the
// records the program was given, what it printed (each field's new text),
// where the page's element stood while it composed.

const { chromium } = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path');
const [root, shots] = process.argv.slice(2);
const types = { '.html': 'text/html', '.mjs': 'text/javascript', '.wasm': 'application/wasm' };

const server = http.createServer((req, res) => {
  const f = path.join(root, decodeURIComponent(req.url.split('?')[0]));
  if (!f.startsWith(root) || !fs.existsSync(f)) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream' });
  res.end(fs.readFileSync(f));
});

async function run(browser, port, query, name) {
  const ctx = await browser.newContext({ deviceScaleFactor: 2, viewport: { width: 500, height: 500 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  await page.goto(`http://127.0.0.1:${port}/window.html?wasm=form.wasm${query}`);
  await page.waitForFunction(() => window.windowHost && window.windowHost.frames >= 1, null, { timeout: 30000 });
  // the text records the program is given, as text: `~tiế|3` composed (the
  // caret after 3), `tiến` typed, `<k>` a key pressed
  await page.evaluate(() => {
    const h = window.windowHost;
    window.given = [];
    let left = 0, text = '', caret = 0;
    const push = h.push.bind(h);
    const done = () => window.given.push(`~${text}|${caret}`);
    h.push = (e) => {
      if (e[0] === 10) { left = e[1]; caret = e[2]; text = ''; if (left === 0) done(); }
      else if (e[0] === 11) { text += String.fromCodePoint(e[1]); if (--left === 0) done(); }
      else if (e[0] === 3) window.given.push(String.fromCodePoint(e[1]));
      else if (e[0] === 2 && e[3] === 1) window.given.push(`<${e[1]}>`);
      else if (e[0] === 7) window.given.push(e[1] ? 'focus' : 'blur');
      push(e);
    };
  });
  const cdp = await ctx.newCDPSession(page);
  const pause = () => page.waitForTimeout(150);
  const compose = async (text, at = text.length) => {
    await cdp.send('Input.imeSetComposition', { text, selectionStart: at, selectionEnd: at });
    await pause();
  };
  const commit = async (text) => { await cdp.send('Input.insertText', { text }); await pause(); };
  const click = async (x, y) => {
    const b = await page.evaluate(() => { const r = document.getElementById('canvas').getBoundingClientRect(); return [r.left, r.top]; });
    await page.mouse.click(b[0] + x, b[1] + y);
    await pause();
  };
  const taken = async () => page.evaluate(() => { const g = window.given; window.given = []; return g; });
  const place = () => page.evaluate(() => {
    const c = document.getElementById('canvas').getBoundingClientRect();
    const e = document.activeElement, r = e.getBoundingClientRect(), p = window.windowHost.textPlace;
    return { tag: e.tagName, mode: window.windowHost.input ? window.windowHost.input.getAttribute('inputmode') : null, x: r.left - c.left, y: r.top - c.top, h: r.height,
      caret: p && [p.x / 2, p.y / 2, p.h / 2], typed: !!p && p.typed };
  });
  const out = { start: await place() };
  await click(60, 34);          // the name field
  await taken();
  await compose('t');
  await compose('tiê', 2);
  out.composing = await place();
  if (shots) await page.screenshot({ path: path.join(shots, `composing-${name}.png`) });
  await commit('tiến');
  out.typed = await taken();
  // given up by the input method
  await compose('x');
  await compose('');
  out.cancelled = await taken();
  // a click on another field ends it: typed once, by the program
  await compose('gz');
  await click(60, 130);         // the notes
  out.clicked = await taken();
  out.after = await place();
  await compose('に');
  out.notes = await place();
  await commit('日本');
  await page.keyboard.press('Enter');
  await page.keyboard.type('ok');
  await pause();
  out.last = await taken();
  out.log = await page.evaluate(() => window.windowLog);
  out.state = await page.evaluate(() => window.windowState);
  out.errors = errors;
  await ctx.close();
  return out;
}

(async () => {
  await new Promise((r) => server.listen(0, '127.0.0.1', r));
  const port = server.address().port;
  const browser = await chromium.launch();
  const result = {};
  try {
    result.mirror = await run(browser, port, '', 'mirror');
    result.plain = await run(browser, port, '&mirror=0', 'plain');
  } catch (e) {
    result.failure = String(e.stack || e);
  }
  await browser.close();
  server.close();
  console.log(JSON.stringify(result));
})();
