// visitor_browser.js — what a program in a page knows of its visitor
// (tools/wasm/visitor.mjs), in Chromium through Playwright
// (tests/burn/test_window_page.py, MYLA-1639, MYLA-1655):
//
//     node visitor_browser.js <dir>
//
// serves <dir> (window.html, its modules, visitor.wasm) and runs
// visitor.wasm with window_host.mjs's `runWindowProgram` for a visitor from
// Switzerland in Newfoundland; prints what the program printed, as JSON.

const { chromium } = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path');
const root = process.argv[2];
const types = { '.html': 'text/html', '.mjs': 'text/javascript', '.wasm': 'application/wasm' };

const server = http.createServer((req, res) => {
  const f = path.join(root, decodeURIComponent(req.url.split('?')[0]));
  if (!f.startsWith(root) || !fs.existsSync(f)) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream' });
  res.end(fs.readFileSync(f));
});

server.listen(0, async () => {
  const browser = await chromium.launch();
  try {
    const ctx = await browser.newContext({ locale: 'de-CH', timezoneId: 'America/St_Johns' });
    const page = await ctx.newPage();
    await page.goto(`http://127.0.0.1:${server.address().port}/window.html?wasm=none.wasm`);
    console.log(JSON.stringify(await page.evaluate(async () => {
      const { runWindowProgram } = await import('./window_host.mjs');
      const run = async (env) => {
        let stdout = '', stderr = '';
        const { exit } = await runWindowProgram(document.createElement('canvas'), fetch('visitor.wasm'),
          { env, stdout: (s) => { stdout += s; }, stderr: (s) => { stderr += s; } });
        return { exit: await exit, stdout, stderr };
      };
      return { visitor: await run({}), asked: await run({ LANGUAGE: 'fr', TZ: 'Asia/Tokyo' }) };
    })));
  } finally {
    await browser.close();
    server.close();
  }
});
