// mirror_browser.js — the accessibility mirror over a window's canvas
// (tools/wasm/mirror.mjs, MYLA-1588, MYLA-1589) in Chromium through
// Playwright (tests/burn/test_window_mirror.py):
//
//     node mirror_browser.js <dir>
//
// serves <dir> (tools/wasm/window.html, its modules, and the programs
// plan.json names, built for wasm32-wasi) and, for each run of the plan (a
// program at a device scale factor), once its first frame is shown:
//
// - `dom`: each mirror element (its number, tag, role and ARIA attributes,
//   text, value, tab index) with its box in device pixels from the canvas's
//   top left;
// - `ax`: Chromium's accessibility tree of the mirror
//   (`Accessibility.getFullAXTree`), each node of an element by its number:
//   role, name, value and properties; whether the canvas is in the tree;
// - `steal`: the elements over whose centre the page's hit test finds
//   something else than the canvas (none: the pointer stays the canvas's);
//
// and, at scale 1, what a screen reader and the keyboard do to the program
// (`scenes`): presses, toggles and focus through the mirror's elements
// (DOM clicks and `focus()`, as assistive technology makes them), keys and
// text typed, a field's text set as dictation sets it, what the live
// regions said; a run without the mirror (`&mirror=0`); the cost: the
// first frame with and without the mirror, and the main thread's time over
// 30 Tab presses with and without it. Prints JSON.

const { chromium } = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path');
const root = process.argv[2];
const types = { '.html': 'text/html', '.mjs': 'text/javascript', '.js': 'text/javascript', '.wasm': 'application/wasm' };

const server = http.createServer((req, res) => {
  const f = path.join(root, req.url === '/' ? 'window.html' : decodeURIComponent(req.url.split('?')[0]));
  if (!f.startsWith(root) || !fs.existsSync(f)) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream' });
  res.end(fs.readFileSync(f));
});

const until = (page, f, arg, what) => page.waitForFunction(f, arg, { timeout: 30000 }).catch((e) => {
  throw new Error(`${what}: ${e.message.split('\n')[0]}`);
});

// The page with the program `wasm` running and its mirror built.
async function open(browser, port, wasm, scale, query = '') {
  // (a visitor who reads the examples' reference language, as the program under Node: MYLA-1655)
  const ctx = await browser.newContext({ locale: 'en-GB', deviceScaleFactor: scale, viewport: { width: 800, height: 900 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  await page.goto(`http://127.0.0.1:${port}/window.html?wasm=${wasm}&args=show${query}`);
  await until(page, () => window.windowHost && window.windowHost.frames >= 1, null, 'the first frame');
  const firstFrameMs = await page.evaluate(() => performance.now() - window.windowStarted);
  if (!query.includes('mirror=0')) {
    await until(page, () => window.windowHost.mirror && window.windowHost.mirror.model.messages > 0, null, 'the mirror');
  }
  await settle(page);
  return { ctx, page, errors, firstFrameMs };
}

// The frames asked for shown and the mirror's messages taken, none coming.
async function settle(page) {
  let last = '';
  for (let i = 0; i < 40; i++) {
    const now = await page.evaluate(() => {
      const h = window.windowHost;
      return `${h.frames}/${h.mirror ? h.mirror.model.messages : 0}`;
    });
    if (now === last) return;
    last = now;
    await page.waitForTimeout(120);
  }
}

// Every mirror element, with its box in device pixels from the canvas.
function dumpDom(page) {
  return page.evaluate(() => {
    const c = document.getElementById('canvas');
    const cr = c.getBoundingClientRect();
    const k = devicePixelRatio;
    const out = [];
    for (const el of document.querySelectorAll('[data-myla-mirror] [data-eid]')) {
      const r = el.getBoundingClientRect();
      const attrs = {};
      for (const a of el.attributes) if (a.name === 'role' || a.name.startsWith('aria-') || a.name === 'tabindex' || a.name === 'lang') attrs[a.name] = a.value;
      const centre = [r.left + r.width / 2, r.top + r.height / 2];
      const hit = r.width > 0 && r.height > 0 && centre[0] >= cr.left && centre[0] < cr.right && centre[1] >= cr.top && centre[1] < cr.bottom
        ? document.elementFromPoint(centre[0], centre[1]) : c;
      out.push({ eid: Number(el.dataset.eid), parent: Number(el.parentElement.dataset.eid ?? 0), tag: el.tagName.toLowerCase(),
        attrs, text: el.tagName === 'DIV' ? el.textContent : null, value: el.value ?? null, type: el.type ?? null,
        box: [(r.left - cr.left) * k, (r.top - cr.top) * k, r.width * k, r.height * k],
        pointer: getComputedStyle(el).pointerEvents, opacity: getComputedStyle(el.closest('[data-myla-mirror]')).opacity,
        hit: hit === c ? 'canvas' : hit ? (hit.dataset.eid ?? hit.tagName) : null });
    }
    const root = document.querySelector('[data-myla-mirror]');
    return { elements: out, canvasHidden: c.getAttribute('aria-hidden'), root: root && { role: root.getAttribute('role'),
      label: root.getAttribute('aria-label'), lang: root.getAttribute('lang') }, scale: k };
  });
}

// Chromium's accessibility tree of the page, the mirror's nodes by element
// number.
async function axTree(page) {
  const cdp = await page.context().newCDPSession(page);
  await cdp.send('DOM.enable');
  await cdp.send('Accessibility.enable');
  const doc = await cdp.send('DOM.getDocument', { depth: -1, pierce: true });
  const eidOf = new Map();
  let canvasId = null;
  const walk = (n) => {
    const attrs = n.attributes || [];
    for (let i = 0; i < attrs.length; i += 2) if (attrs[i] === 'data-eid') eidOf.set(n.backendNodeId, Number(attrs[i + 1]));
    if (n.nodeName === 'CANVAS') canvasId = n.backendNodeId;
    for (const k of n.children || []) walk(k);
  };
  walk(doc.root);
  const { nodes } = await cdp.send('Accessibility.getFullAXTree');
  const out = [];
  let canvasInTree = false;
  let region = null;
  for (const n of nodes) {
    if (n.backendDOMNodeId === canvasId && !n.ignored) canvasInTree = true;
    if (!n.ignored && n.role && n.role.value === 'region') region = n.name ? n.name.value : '';
    const eid = eidOf.get(n.backendDOMNodeId);
    if (eid === undefined) continue;
    const props = {};
    for (const p of n.properties || []) props[p.name] = p.value.value;
    out.push({ eid, ignored: !!n.ignored, role: n.role ? n.role.value : null, name: n.name ? n.name.value : '',
      value: n.value ? n.value.value : null, description: n.description ? n.description.value : '', props });
  }
  await cdp.detach();
  return { nodes: out, canvasInTree, region };
}

// The program's focus (lib/ui's, as the mirror was last told) and the
// element with the DOM's focus.
const focusState = (page) => page.evaluate(() => ({
  program: window.windowHost.mirror.model.focus,
  dom: document.activeElement && document.activeElement.dataset ? Number(document.activeElement.dataset.eid ?? 0) : 0,
  inMirror: !!(document.activeElement && document.activeElement.closest('[data-myla-mirror]')),
}));

// The mirror element of role `role` named `name` (its label or its text).
const eidOf = (page, role, name) => page.evaluate(([role, name]) => {
  for (const el of document.querySelectorAll('[data-myla-mirror] [data-eid]')) {
    const r = el.getAttribute('role') ?? el.tagName.toLowerCase();
    const n = el.getAttribute('aria-label') ?? el.textContent;
    if (r === role && n === name) return Number(el.dataset.eid);
  }
  return 0;
}, [role, name]);

const clickEl = (page, eid) => page.evaluate((e) => document.querySelector(`[data-eid="${e}"]`).click(), eid);
const focusEl = (page, eid) => page.evaluate((e) => document.querySelector(`[data-eid="${e}"]`).focus(), eid);
const attr = (page, eid, name) => page.evaluate(([e, n]) => document.querySelector(`[data-eid="${e}"]`)?.getAttribute(n) ?? null, [eid, name]);
const prop = (page, eid, name) => page.evaluate(([e, n]) => document.querySelector(`[data-eid="${e}"]`)?.[n] ?? null, [eid, name]);
const canvasSum = (page) => page.evaluate(() => {
  const c = document.getElementById('canvas');
  const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
  let s = 0;
  for (let i = 0; i < d.length; i += 4) s += d[i] + 2 * d[i + 1] + 3 * d[i + 2];
  return s;
});
// a point of the canvas, in CSS pixels of the page, from one in points
const pageXY = (page, x, y) => page.evaluate(([px, py]) => {
  const r = document.getElementById('canvas').getBoundingClientRect();
  const m = window.windowHost.mirror.model.size;
  return [r.left + px * r.width / m[0], r.top + py * r.height / m[1]];
}, [x, y]);
// the centre of the element `eid` in the program's points
const centre = (page, eid) => page.evaluate((e) => {
  const d = window.windowHost.mirror.model.nodes.get(e);
  return [d.b[0] + d.b[2] / 2, d.b[1] + d.b[3] / 2];
}, eid);

async function counterScene(page) {
  const r = {};
  const plus = await eidOf(page, 'button', '+');
  const minus = await eidOf(page, 'button', '-');
  const count = () => page.evaluate(() => {
    const t = [...window.windowHost.mirror.model.nodes.values()].find((d) => d.r === 'text');
    return t ? t.n : null;
  });
  const before = await canvasSum(page);
  // a screen reader's "activate" on "+": a click on its element
  await clickEl(page, plus);
  await until(page, () => [...window.windowHost.mirror.model.nodes.values()].some((d) => d.r === 'text' && d.n === '1'), null, 'the count of 1');
  await settle(page);
  r.pressed = await count();
  r.canvasChanged = (await canvasSum(page)) !== before;
  // its focus moved to "-" by the screen reader: lib/ui's follows
  await focusEl(page, minus);
  await until(page, (e) => window.windowHost.mirror.model.focus === e, minus, 'the program focusing "-"');
  r.focusMinus = await focusState(page);
  // the keyboard on the focused element's mirror: Enter presses "-"
  await page.keyboard.press('Enter');
  await until(page, () => [...window.windowHost.mirror.model.nodes.values()].some((d) => d.r === 'text' && d.n === '0'), null, 'Enter on "-"');
  r.enter = await count();
  // Tab: lib/ui's focus moves on, the DOM's follows it
  await page.keyboard.press('Tab');
  await until(page, (e) => window.windowHost.mirror.model.focus === e && document.activeElement.dataset.eid === String(e), plus, 'Tab to "+"');
  r.tab = await focusState(page);
  // the pointer still reaches the canvas: a real click on "+"
  const [x, y] = await centre(page, plus);
  const [px, py] = await pageXY(page, x, y);
  await page.mouse.click(px, py);
  await until(page, () => [...window.windowHost.mirror.model.nodes.values()].some((d) => d.r === 'text' && d.n === '1'), null, 'a pointer click on "+"');
  r.pointer = await count();
  return r;
}

async function settingsScene(page) {
  const r = {};
  const dark = await eidOf(page, 'checkbox', 'Dark mode');
  const field = await page.evaluate(() => Number(document.querySelector('[data-myla-mirror] input').dataset.eid));
  // the toggle through the mirror
  await clickEl(page, dark);
  await until(page, (e) => document.querySelector(`[data-eid="${e}"]`).getAttribute('aria-checked') === 'true', dark, 'Dark mode checked');
  await settle(page);
  r.darkChecked = await attr(page, dark, 'aria-checked');
  r.darkPixel = await page.evaluate(() => {
    const c = document.getElementById('canvas');
    const d = c.getContext('2d').getImageData(4, c.height - 4, 1, 1).data;
    return d[0] + d[1] + d[2];
  });
  // the keyboard: the field clicked on the canvas, its text replaced by typing
  const [x, y] = await centre(page, field);
  const [px, py] = await pageXY(page, x, y);
  await page.mouse.click(px, py);
  await until(page, (e) => document.activeElement.dataset.eid === String(e), field, 'the DOM focus on the field\'s input');
  await page.keyboard.press('Control+A');
  await page.keyboard.type('Zoë');
  await until(page, (e) => window.windowHost.mirror.model.nodes.get(e).v === 'Zoë', field, 'Zoë typed');
  await settle(page);
  r.typed = { value: await prop(page, field, 'value'), start: await prop(page, field, 'selectionStart'),
    end: await prop(page, field, 'selectionEnd'), focus: await focusState(page) };
  // shift+Home selects what was typed: the program's selection, the input's
  await page.keyboard.press('Shift+Home');
  await until(page, (e) => document.querySelector(`[data-eid="${e}"]`).selectionStart === 0, field, 'the selection');
  r.selected = { start: await prop(page, field, 'selectionStart'), end: await prop(page, field, 'selectionEnd'),
    dir: await prop(page, field, 'selectionDirection'), k: await page.evaluate((e) => window.windowHost.mirror.model.nodes.get(e).k, field) };
  await page.keyboard.press('End');
  // text inserted without a key (dictation, an input method's commit)
  await page.keyboard.insertText(' Ada');
  await until(page, (e) => window.windowHost.mirror.model.nodes.get(e).v === 'Zoë Ada', field, 'text inserted');
  r.inserted = await prop(page, field, 'value');
  // the whole text replaced (a voice command, a screen reader's set value)
  await page.evaluate((e) => {
    const el = document.querySelector(`[data-eid="${e}"]`);
    el.value = 'Grace';
    el.dispatchEvent(new InputEvent('input', { inputType: 'insertReplacementText', data: 'Grace', bubbles: true }));
  }, field);
  await until(page, (e) => window.windowHost.mirror.model.nodes.get(e).v === 'Grace', field, 'the text replaced');
  r.replaced = await prop(page, field, 'value');
  // Tab from the field: the focus and the DOM's go on together
  await page.keyboard.press('Tab');
  await until(page, (e) => window.windowHost.mirror.model.focus !== e && document.activeElement.dataset.eid === String(window.windowHost.mirror.model.focus), field, 'Tab from the field');
  r.afterTab = await focusState(page);
  return r;
}

async function todoScene(page) {
  const r = {};
  const field = await page.evaluate(() => Number(document.querySelector('[data-myla-mirror] input').dataset.eid));
  const [x, y] = await centre(page, field);
  const [px, py] = await pageXY(page, x, y);
  await page.mouse.click(px, py);
  await until(page, (e) => document.activeElement.dataset.eid === String(e), field, 'the DOM focus on the draft');
  await page.keyboard.type('Tea');
  await until(page, (e) => window.windowHost.mirror.model.nodes.get(e).v === 'Tea', field, 'Tea typed');
  const add = await eidOf(page, 'button', 'Add');
  await until(page, (e) => document.querySelector(`[data-eid="${e}"]`).getAttribute('aria-disabled') === null, add, 'Add enabled');
  await clickEl(page, add);
  await until(page, () => [...document.querySelectorAll('[data-myla-mirror] [role=checkbox]')].some((el) => el.getAttribute('aria-label') === 'Tea'),
    null, 'the row of Tea');
  await settle(page);
  r.rows = await page.evaluate(() => [...document.querySelectorAll('[data-myla-mirror] [role=checkbox]')].map((el) =>
    [el.getAttribute('aria-label'), el.getAttribute('aria-checked')]));
  const write = await eidOf(page, 'checkbox', 'Write the UI guide');
  await clickEl(page, write);
  await until(page, (e) => document.querySelector(`[data-eid="${e}"]`).getAttribute('aria-checked') === 'true', write, 'Write the UI guide checked');
  await settle(page);
  r.left = await page.evaluate(() => [...window.windowHost.mirror.model.nodes.values()].filter((d) => d.r === 'text').map((d) => d.n));
  r.draft = await prop(page, field, 'value');
  // the keyboard removes the row whose button has the focus: the window
  // keeps the keyboard (the focus isn't lost with the element)
  const remove = await page.evaluate(() => {
    const b = [...document.querySelectorAll('[data-myla-mirror] [role=button]')].filter((el) => el.getAttribute('aria-label') === 'Remove');
    return Number(b[0].dataset.eid);
  });
  await focusEl(page, remove);
  await until(page, (e) => window.windowHost.mirror.model.focus === e, remove, 'Remove focused');
  await page.evaluate(() => { window.focusRecords = []; const push = window.windowHost.push.bind(window.windowHost);
    window.windowHost.push = (ev) => { if (ev[0] === 7) window.focusRecords.push(ev[1]); push(ev); }; });
  await page.keyboard.press('Enter');
  await until(page, () => ![...document.querySelectorAll('[data-myla-mirror] [role=checkbox]')].some((el) => el.getAttribute('aria-label') === 'Buy pears'),
    null, 'the row removed');
  await settle(page);
  r.removed = { hasFocus: await page.evaluate(() => window.windowHost.hasFocus), focusRecords: await page.evaluate(() => window.focusRecords),
    focus: await focusState(page) };
  return r;
}

async function kindsScene(page) {
  const r = {};
  const save = await eidOf(page, 'button', 'Save');
  await clickEl(page, save);
  await until(page, () => window.windowHost.mirror.model.said.length >= 2, null, 'what was said');
  // at once: a line leaves the live region after 5 s, which a loaded machine's
  // `settle` can take
  r.polite = await page.evaluate(() => [...document.querySelector('[data-myla-live=polite]').children].map((l) => l.textContent));
  await settle(page);
  r.said = await page.evaluate(() => window.windowHost.mirror.model.said);
  // a picker's segment chosen through the mirror
  const large = await eidOf(page, 'radio', 'L');
  await clickEl(page, large);
  await until(page, (e) => document.querySelector(`[data-eid="${e}"]`).getAttribute('aria-checked') === 'true', large, 'L chosen');
  r.radios = await page.evaluate(() => [...document.querySelectorAll('[data-myla-mirror] [role=radio]')].map((el) =>
    [el.textContent, el.getAttribute('aria-checked')]));
  // a row selected through the mirror
  const rowB = await eidOf(page, 'option', 'Row b');
  await clickEl(page, rowB);
  await until(page, (e) => document.querySelector(`[data-eid="${e}"]`).getAttribute('aria-selected') === 'true', rowB, 'Row b selected');
  r.rowB = await attr(page, rowB, 'aria-selected');
  // the secure field: focused by the screen reader, typed into
  const secret = await page.evaluate(() => Number(document.querySelector('[data-myla-mirror] input[type=password]').dataset.eid));
  await focusEl(page, secret);
  await until(page, (e) => window.windowHost.mirror.model.focus === e, secret, 'the password focused');
  await page.keyboard.type('pw!');
  await until(page, (e) => (window.windowHost.mirror.model.nodes.get(e).v ?? '').length === 3, secret, 'the password typed');
  r.secret = { type: await prop(page, secret, 'type'), value: await prop(page, secret, 'value') };
  // the editor: a <textarea>, typed into on two lines
  const notes = await page.evaluate(() => Number(document.querySelector('[data-myla-mirror] textarea').dataset.eid));
  await focusEl(page, notes);
  await until(page, (e) => window.windowHost.mirror.model.focus === e, notes, 'the notes focused');
  await page.keyboard.type('one');
  await page.keyboard.press('Enter');
  await page.keyboard.type('two');
  await until(page, (e) => window.windowHost.mirror.model.nodes.get(e).v === 'one\ntwo', notes, 'two lines of notes');
  await settle(page);
  r.notes = { value: await prop(page, notes, 'value'), start: await prop(page, notes, 'selectionStart') };
  // the slider: focused, an arrow key steps it
  const level = await page.evaluate(() => Number(document.querySelector('[data-myla-mirror] [role=slider]').dataset.eid));
  await focusEl(page, level);
  await until(page, (e) => window.windowHost.mirror.model.focus === e, level, 'the slider focused');
  const was = await attr(page, level, 'aria-valuenow');
  await page.keyboard.press('ArrowRight');
  await until(page, ([e, w]) => document.querySelector(`[data-eid="${e}"]`).getAttribute('aria-valuenow') !== w, [level, was], 'the slider stepped');
  r.slider = [was, await attr(page, level, 'aria-valuenow')];
  return r;
}

// The main thread's busy time (CDP's TaskDuration, ms) over 30 Tab presses
// of the to-do list, each waited for until its frame is shown.
async function tabCost(browser, port, query) {
  const { ctx, page } = await open(browser, port, 'todo.wasm', 1, query);
  const cdp = await ctx.newCDPSession(page);
  await cdp.send('Performance.enable');
  const busy = async () => (await cdp.send('Performance.getMetrics')).metrics.find((m) => m.name === 'TaskDuration').value;
  await page.evaluate(() => {
    const m = window.windowHost.mirror;
    window.applyMs = 0;
    window.applied = 0;
    if (m) {
      const apply = m.apply.bind(m);
      m.apply = (t) => { const t0 = performance.now(); apply(t); window.applyMs += performance.now() - t0; window.applied++; };
    }
  });
  // the keyboard on the window: its root's or the canvas's input
  const [x, y] = await page.evaluate(() => { const r = document.getElementById("canvas").getBoundingClientRect(); return [r.left + 2, r.top + 2]; });
  await page.mouse.click(x, y);
  await settle(page);
  const b0 = await busy();
  for (let i = 0; i < 30; i++) {
    const f = await page.evaluate(() => window.windowHost.frames);
    await page.keyboard.press('Tab');
    await until(page, (n) => window.windowHost.frames > n, f, 'a frame after Tab');
  }
  await settle(page);
  const ms = (await busy() - b0) * 1000;
  const apply = await page.evaluate(() => [window.applyMs, window.applied]);
  await ctx.close();
  return { busyMs: ms, applyMs: apply[0], applied: apply[1] };
}

server.listen(0, async () => {
  const port = server.address().port;
  const plan = JSON.parse(fs.readFileSync(path.join(root, 'plan.json'), 'utf8'));
  const browser = await chromium.launch();
  const result = { version: browser.version(), runs: {}, scenes: {} };
  try {
    for (const run of plan.runs) {
      const { ctx, page, errors, firstFrameMs } = await open(browser, port, run.wasm, run.scale);
      const key = `${run.name}@${run.scale}`;
      result.runs[key] = { dom: await dumpDom(page), ax: await axTree(page), firstFrameMs };
      if (run.scale === 1) {
        const scene = { counter: counterScene, settings: settingsScene, todo: todoScene, kinds: kindsScene }[run.name];
        result.scenes[run.name] = await scene(page);
        result.scenes[run.name].ax = await axTree(page);
      }
      result.runs[key].errors = errors;
      await ctx.close();
    }
    // without the mirror: the textarea takes the keys, a click still counts
    const plain = await open(browser, port, 'counter.wasm', 1, '&mirror=0');
    const before = await canvasSum(plain.page);
    const [x, y] = await plain.page.evaluate(() => {
      const r = document.getElementById('canvas').getBoundingClientRect();
      return [r.left + 144 * r.width / 240, r.top + 88 * r.height / 180];
    });
    await plain.page.mouse.click(x, y);
    await plain.page.waitForTimeout(500);
    await settle(plain.page);
    result.plain = { mirror: await plain.page.evaluate(() => !!document.querySelector('[data-myla-mirror]')),
      textarea: await plain.page.evaluate(() => !!document.querySelector('textarea')), changed: (await canvasSum(plain.page)) !== before,
      hidden: await plain.page.evaluate(() => document.getElementById('canvas').getAttribute('aria-hidden')), errors: plain.errors };
    await plain.ctx.close();
    // the cost
    const loads = { mirror: [], plain: [] };
    for (let i = 0; i < 3; i++) {
      for (const [k, q] of [['mirror', ''], ['plain', '&mirror=0']]) {
        const o = await open(browser, port, 'todo.wasm', 1, q);
        loads[k].push(o.firstFrameMs);
        await o.ctx.close();
      }
    }
    result.cost = { loads, tabs: { mirror: await tabCost(browser, port, ''), plain: await tabCost(browser, port, '&mirror=0') } };
  } catch (e) {
    result.failure = String(e && e.stack || e);
  }
  console.log(JSON.stringify(result));
  await browser.close();
  server.close();
});
