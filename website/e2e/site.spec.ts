import { expect, Page, test } from '@playwright/test';

// What a visitor sees and does (MYLA-635): every page renders without an
// error, the editors run Myla in the browser, an exercise can be solved,
// search finds things, deep links work.

function watchErrors(page: Page): string[] {
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  page.on('console', (m) => {
    // the download page looks for the CI's manifest, which a local build lacks
    if (m.type() === 'error' && !/downloads\/manifest\.json|status of 404/.test(m.text())) errors.push(m.text());
  });
  return errors;
}

const PAGES: [string, RegExp][] = [
  ['', /no hidden machinery/],
  ['quickstart', /Hello, Universe/],
  ['download', /Get Myla/],
  ['docs', /The Myla language/],
  ['docs/types', /^Types$/],
  ['docs/concurrency', /Concurrency/],
  ['tutorial', /^Tutorial$/],
  ['tutorial/variables', /^Variables$/],
  ['reference', /The standard library/],
  ['reference/builtins', /Builtins/],
  ['reference/vector', /std\.vector/],
  ['reference/http', /std\.http/],
  ['learn', /Grand Line/],
  ['learn/dont-panic', /Don't Panic/],
  ['learn/dont-panic/hello-galaxy', /Hello, Galaxy/],
  ['learn/profile', /journey/],
  ['playground', /Playground/],
  ['no/such/page', /404/],
];

for (const [path, heading] of PAGES) {
  test(`/${path} renders`, async ({ page }) => {
    const errors = watchErrors(page);
    await page.goto(path);
    await expect(page.locator('h1, .code').filter({ hasText: heading }).first()).toBeVisible();
    expect(errors).toEqual([]);
  });
}

test('the hero program runs in the browser and prints 42', async ({ page }) => {
  await page.goto('');
  const editor = page.locator('myla-editor').first();
  await editor.getByRole('button', { name: 'Run' }).click();
  await expect(editor.locator('.output')).toContainText('Life, the universe and everything: 42', { timeout: 30_000 });
  await expect(editor.locator('.output')).toContainText('Output as expected');
});

test("a docs page's example runs and matches its expected output", async ({ page }) => {
  await page.goto('docs/structs-enums-and-match');
  const editor = page.locator('app-doc-content .myla-example').filter({ has: page.getByRole('button', { name: 'Run' }) }).first();
  await editor.scrollIntoViewIfNeeded();
  await editor.getByRole('button', { name: 'Run' }).click();
  await expect(editor.locator('.output')).toContainText('Output as expected', { timeout: 30_000 });
});

test('an exercise is solved, earns XP, and stays solved', async ({ page }) => {
  await page.goto('learn/dont-panic/hello-galaxy');
  const content = page.locator('myla-editor .cm-content');
  await content.click();
  await page.keyboard.press('ControlOrMeta+a');
  // in one piece: typed key by key, the editor would close the brackets too
  await page.keyboard.insertText('fun main() {\n    print("Hello, Galaxy!")\n}\n');
  await page.getByRole('button', { name: /Check/ }).click();
  await expect(page.locator('.verdict.ok')).toBeVisible({ timeout: 30_000 });
  await expect(page.locator('.toast').first()).toContainText('+10 XP');
  await expect(page.locator('.toast').filter({ hasText: "Don't Panic" })).toBeVisible();
  await page.reload();
  await expect(page.locator('.chip.good')).toContainText('solved');
  await expect(page.locator('app-header .xp')).toContainText('Lv 1');
});

test('the next exercise opens with its own code', async ({ page }) => {
  await page.goto('learn/dont-panic/hello-galaxy');
  const content = page.locator('myla-editor .cm-content');
  await content.click();
  await page.keyboard.press('ControlOrMeta+a');
  await page.keyboard.insertText('fun main() {\n    print("Hello, Galaxy!")\n}\n');
  await page.getByRole('button', { name: /Check/ }).click();
  await page.getByRole('button', { name: /Next exercise/ }).click();
  await expect(page).toHaveURL(/learn\/dont-panic\/the-answer/);
  await expect(page.locator('h1')).toContainText('The Answer');
  await expect(content).toContainText('let answer = 6 + 7');
  await expect(content).not.toContainText('Hello, Galaxy!');
});

test('a wrong answer is not accepted', async ({ page }) => {
  await page.goto('learn/dont-panic/the-answer');
  await page.getByRole('button', { name: /Check/ }).click();
  await expect(page.locator('.verdict:not(.ok)')).toBeVisible({ timeout: 30_000 });
  await expect(page.locator('.verdict .detail')).toContainText('The answer is 13');
});

test("replacing the given cases with a trivial one doesn't pass", async ({ page }) => {
  await page.goto('learn/dont-panic/let-or-var');
  const content = page.locator('myla-editor .cm-content');
  await content.click();
  await page.keyboard.press('ControlOrMeta+a');
  await page.keyboard.insertText('#test(0)[0]\nfun triangle(n: int) -> int {\n    return 0\n}\n');
  await page.getByRole('button', { name: /Check/ }).click();
  await expect(page.locator('.verdict:not(.ok)')).toBeVisible({ timeout: 30_000 });
});

test('the search finds a method and goes to it', async ({ page }) => {
  await page.goto('');
  await page.keyboard.press('ControlOrMeta+k');
  await page.getByRole('searchbox', { name: 'Search' }).fill('str.split');
  await expect(page.locator('.results li').first()).toContainText('split');
  await page.keyboard.press('Enter');
  await expect(page).toHaveURL(/reference\/str/);
});

test('the theme switches and is kept', async ({ page }) => {
  await page.goto('');
  const before = await page.locator('html').getAttribute('data-theme');
  await page.getByRole('button', { name: /theme/ }).click();
  const after = await page.locator('html').getAttribute('data-theme');
  expect(after).not.toBe(before);
  await page.reload();
  await expect(page.locator('html')).toHaveAttribute('data-theme', after!);
});

test('the playground shares a program in its link', async ({ page }) => {
  await page.goto('playground#code=' + Buffer.from('fun main() {\n    print(6 * 7)\n}\n').toString('base64url'));
  await page.locator('myla-editor').getByRole('button', { name: 'Run' }).click();
  await expect(page.locator('myla-editor .output')).toContainText('42', { timeout: 30_000 });
});

test('a phone sees no sideways scrolling', async ({ browser }) => {
  const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
  // every page (MYLA-799: /quickstart did)
  for (const [path, heading] of PAGES) {
    await page.goto(path);
    await page.locator('h1, .code').filter({ hasText: heading }).first().waitFor();
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(overflow, path).toBeLessThanOrEqual(0);
  }
  await page.close();
});

// --- the review's findings (MYLA-799) -------------------------------------------------------

test('the skip link moves to the content of a deep route, by keyboard', async ({ page }) => {
  await page.goto('docs/types');
  await expect(page.locator('h1')).toHaveText('Types');
  await page.keyboard.press('Tab');
  const skip = page.getByRole('link', { name: 'Skip to the content' });
  await expect(skip).toBeFocused();
  await expect(skip).toBeInViewport();
  await page.keyboard.press('Enter');
  await expect(page).toHaveURL(/\/myla\/docs\/types$/);
  await expect(page.locator('h1')).toHaveText('Types');
  await expect(page.locator('main#main')).toBeFocused();
  // the next Tab goes on inside the content, not back to the header
  await page.keyboard.press('Tab');
  expect(await page.evaluate(() => !!document.activeElement?.closest('main'))).toBe(true);
});

const loopsAfter = (prints: string) => `import std.io as io\n\nfun main() {\n${prints}    var i = 0\n    while true {\n        i += 1\n    }\n}\n`;

test('output printed before a Stop is kept', async ({ page }) => {
  await page.goto('playground#code=' + Buffer.from(loopsAfter('    print("before the loop")\n')).toString('base64url'));
  const editor = page.locator('myla-editor');
  await editor.getByRole('button', { name: 'Run' }).click();
  // it shows while the program runs
  await expect(editor.locator('.output')).toContainText('before the loop', { timeout: 30_000 });
  await editor.getByRole('button', { name: 'Stop' }).click();
  await expect(editor.locator('.output')).toContainText('Stopped');
  await expect(editor.locator('.output .stdout')).toHaveText('before the loop\n');
});

test('output printed before the time limit is kept', async ({ page }) => {
  test.setTimeout(90_000);
  await page.goto('playground#code=' + Buffer.from(loopsAfter('    print("one")\n    io.eprintln("two")\n')).toString('base64url'));
  const editor = page.locator('myla-editor');
  await editor.getByRole('button', { name: 'Run' }).click();
  await expect(editor.locator('.output')).toContainText('Stopped after 10 s', { timeout: 45_000 });
  await expect(editor.locator('.output .stdout')).toHaveText('one\n');
  await expect(editor.locator('.output .stderr')).toHaveText('two\n');
});

test('a damaged progress in storage leaves the learn area working', async ({ page }) => {
  const errors = watchErrors(page);
  await page.addInitScript(() => localStorage.setItem('myla.progress.v1', '{"version":1,"solved":null}'));
  for (const [path, heading] of [
    ['learn', /Grand Line/],
    ['learn/dont-panic', /Don't Panic/],
    ['learn/dont-panic/hello-galaxy', /Hello, Galaxy/],
    ['learn/profile', /journey/],
  ] as const) {
    await page.goto(path);
    await expect(page.locator('h1').filter({ hasText: heading })).toBeVisible();
  }
  expect(errors).toEqual([]);
});

test("an example a browser can't run offers Check, not Run, and says why", async ({ page }) => {
  await page.goto('reference/process');
  const editor = page.locator('app-doc-content .myla-example').first();
  await editor.scrollIntoViewIfNeeded();
  await expect(editor.locator('.chip')).toHaveText('needs a machine');
  await expect(editor.getByRole('button', { name: 'Run' })).toHaveCount(0);
  await expect(editor.locator('.native-note')).toContainText('myla run');
  await editor.getByRole('button', { name: 'Check' }).click();
  await expect(editor.locator('.output')).toContainText('It type-checks', { timeout: 30_000 });
});

test("std.fs's example runs in the browser, with a /tmp", async ({ page }) => {
  await page.goto('reference/fs');
  const editor = page.locator('app-doc-content .myla-example').filter({ hasText: 'make_temp_dir' }).first();
  await editor.scrollIntoViewIfNeeded();
  await editor.getByRole('button', { name: 'Run' }).click();
  await expect(editor.locator('.output')).toContainText('Output as expected', { timeout: 30_000 });
});

test("the reference shows a parameter's default value and no Windows twins", async ({ page }) => {
  await page.goto('reference/args');
  await expect(page.locator('#function-spec')).toContainText('about: str = ""');
  await page.goto('reference');
  const names = page.locator('a.mod .name');
  await expect(names.filter({ hasText: /^std\.system_error$/ })).toHaveCount(1);
  await expect(names.filter({ hasText: /^std\.path_windows$/ })).toHaveCount(1);
  for (const twin of [/^std\.system_error_windows$/, /^std\.path_style$/, /^std\.path_style_windows$/]) await expect(names.filter({ hasText: twin })).toHaveCount(0);
});

test('highlighted code without an editor near loads no CodeMirror', async ({ page }) => {
  const scripts: Promise<string>[] = [];
  page.on('response', (r) => {
    if (r.url().endsWith('.js')) scripts.push(r.text().catch(() => ''));
  });
  // a module without a page of examples: signatures only
  await page.goto('reference/path_windows');
  await expect(page.locator('.tok-keyword').first()).toBeVisible();
  await page.waitForTimeout(500);
  await expect(page.locator('.cm-editor')).toHaveCount(0);
  const bodies = await Promise.all(scripts);
  expect(bodies.filter((b) => b.includes('cm-scroller')).length).toBe(0);
});

test('the download page offers the Windows tools (MYLA-739)', async ({ page }) => {
  const file = (name: string, platform: string) => ({ name, platform, size: 2_000_000, sha256: 'ab'.repeat(32) });
  await page.route('**/downloads/manifest.json', (r) =>
    r.fulfill({ json: { commit: 'abcdef1234567', date: '2026-12-02', files: [file('myla-x86_64-linux.tar.gz', 'x86_64-linux'), file('myla-x86_64-windows.zip', 'x86_64-windows')] } }),
  );
  await page.goto('download');
  await expect(page.getByRole('link', { name: 'Download myla-x86_64-windows.zip' })).toHaveAttribute('href', 'downloads/myla-x86_64-windows.zip');
  await expect(page.getByRole('heading', { name: 'Windows x86-64' })).toBeVisible();
});

test('Import refuses a damaged progress file', async ({ page }) => {
  await page.goto('learn/profile');
  await page.locator('input[type=file]').setInputFiles({ name: 'progress.json', mimeType: 'application/json', buffer: Buffer.from('{"version":1,"solved":null}') });
  await expect(page.getByText("That file isn't a Myla progress file.")).toBeVisible();
});

test('a UI demo starts on click, not on load, and its "+" counts (MYLA-1146)', async ({ page }) => {
  const errors = watchErrors(page);
  const wasm: string[] = [];
  page.on('request', (r) => { if (r.url().endsWith('.wasm')) wasm.push(r.url()); });
  await page.goto('demos');
  await expect(page.getByRole('heading', { name: 'UI demos' })).toBeVisible();
  const demo = page.locator('section[data-demo=counter]');
  await expect(demo.locator('pre')).toContainText('enum Msg { Increment, Decrement, Reset }');
  await page.waitForTimeout(300);
  expect(wasm).toEqual([]);
  await demo.getByRole('button', { name: /Start the demo/ }).click();
  await expect(demo.locator('.status')).toContainText('first frame', { timeout: 30_000 });
  const canvas = demo.locator('canvas');
  const sum = () => canvas.evaluate((c: HTMLCanvasElement) => {
    const d = c.getContext('2d')!.getImageData(0, 0, c.width, c.height).data;
    let s = 0;
    for (let i = 0; i < d.length; i += 4) s += d[i];
    return s;
  });
  const before = await sum();
  // "+" is at (143, 88) of the counter's 240 x 180 window
  const box = (await canvas.boundingBox())!;
  await page.mouse.click(box.x + 143 * box.width / 240, box.y + 88 * box.height / 180);
  await expect.poll(sum, { timeout: 10_000 }).not.toBe(before);
  expect(wasm.filter((u) => u.endsWith('counter.wasm')).length).toBe(1);
  expect(errors).toEqual([]);
});
