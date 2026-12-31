// The tests that run in the extension host of a real VS Code (run.mjs starts
// it): the extension through VS Code's API, and what a person sees and does,
// the preview's page included, through Chromium's protocol (cdp.ts). They
// work on a copy of work/ and of two examples. The language server's answers
// are test_lsp.py's and the panel's logic is test/unit's: here is what only
// VS Code shows, that the pieces meet.
import * as assert from "node:assert/strict";
import * as fs from "node:fs";
import * as path from "node:path";
import * as vscode from "vscode";
import { Page } from "./cdp.ts";
import { PreviewPage, type Picture } from "./previewPage.ts";
import { runTests, sleep, until, type Test } from "./tests.ts";

const env = process.env as Record<string, string>;
const REPO = env.E2E_REPO;
const work = () => vscode.workspace.workspaceFolders![0].uri.fsPath;
const inWork = (name: string) => path.join(work(), name);

let window: Page;

// --- the editor ------------------------------------------------------------------

async function show(file: string, column = vscode.ViewColumn.One): Promise<vscode.TextEditor> {
  return vscode.window.showTextDocument(await vscode.workspace.openTextDocument(file), column);
}

const errors = (uri: vscode.Uri) => vscode.languages.getDiagnostics(uri).filter((d) => d.severity === vscode.DiagnosticSeverity.Error);

/** The place of `part` in `text`'s first occurrence. */
function place(doc: vscode.TextDocument, text: string, part = text): vscode.Position {
  const at = doc.getText().indexOf(text);
  assert.ok(at >= 0, `no '${text}' in ${doc.fileName}`);
  return doc.positionAt(at + text.indexOf(part));
}

async function replace(editor: vscode.TextEditor, from: string, to: string): Promise<void> {
  const at = place(editor.document, from);
  const range = new vscode.Range(at, editor.document.positionAt(editor.document.offsetAt(at) + from.length));
  assert.ok(await editor.edit((e) => e.replace(range, to)));
}

const hoverText = async (doc: vscode.TextDocument, at: vscode.Position) =>
  (await vscode.commands.executeCommand<vscode.Hover[]>("vscode.executeHoverProvider", doc.uri, at))
    .flatMap((h) => h.contents.map((c) => (typeof c === "string" ? c : c.value)))
    .join("\n");

/** The extension host's own processes that run the program `name`. */
function childrenNamed(name: string): number[] {
  return fs.readdirSync("/proc").filter((pid) => /^\d+$/.test(pid)).map(Number).filter((pid) => {
    try {
      const stat = fs.readFileSync(`/proc/${pid}/stat`, "utf8");
      const [state, parent] = stat.slice(stat.lastIndexOf(")") + 2).split(" ");
      return state !== "Z" && Number(parent) === process.pid && path.basename(fs.readFileSync(`/proc/${pid}/cmdline`, "utf8").split("\0")[0]) === name;
    } catch {
      return false; // ended meanwhile
    }
  });
}

// --- the preview ------------------------------------------------------------------

/** The `myla preview` processes on a file of the workspace, and the programs they run. */
function previewProcesses(): string[] {
  return fs.readdirSync("/proc").filter((pid) => {
    if (!/^\d+$/.test(pid)) return false;
    try {
      return fs.readFileSync(`/proc/${pid}/cmdline`, "utf8").split("\0").some((a) => a === "preview") && fs.readlinkSync(`/proc/${pid}/cwd`) === fs.realpathSync(work());
    } catch {
      return false; // ended meanwhile
    }
  });
}

const preview = () => PreviewPage.find(env.E2E_PROFILE, window);

const showing = () => PreviewPage.showing(env.E2E_PROFILE, window);

/** The picture once its rows `y0` to `y1` are other than `old`'s and it has stopped changing. */
async function changed(p: PreviewPage, old: Picture, what: string, y0 = 0, y1 = old.height): Promise<Picture> {
  let last = old;
  return until(what, async () => {
    const now = await p.picture();
    const settled = !now.part(y0, y1).same(old.part(y0, y1)) && now.same(last);
    last = now;
    await sleep(100);
    return settled ? now : undefined;
  });
}

// ------------------------------------------------------------------------------------

const tests: Test[] = [];
const test = (name: string, f: () => Promise<void>) => tests.push([name, f]);

test("an error is reported at its place", async () => {
  const editor = await show(inWork("shapes.my"));
  const [missing] = await until("the diagnostic", () => { const e = errors(editor.document.uri); return e.length ? e : undefined; });
  assert.match(missing.message, /missing method/);
  assert.equal(missing.range.start.line, place(editor.document, "impl Shape").line);
});

test("the quick fix 'Implement the missing methods' writes them", async () => {
  const editor = await show(inWork("shapes.my"));
  const at = place(editor.document, "impl Shape");
  editor.selection = new vscode.Selection(at, at);
  // as Ctrl+. does: the menu, its first entry taken
  await vscode.commands.executeCommand("editor.action.quickFix");
  await until("the quick fix's menu", () => window.eval<boolean>(`!!document.querySelector(".action-widget")?.textContent.includes("Implement the missing methods of 'Shape'")`));
  await window.press("Enter", "Enter", 13);
  await until("the method", () => editor.document.getText().includes("fun area(self) -> int {\n        panic(\"not written yet\")"));
  await until("no error", () => !errors(editor.document.uri).length);
});

test("hover shows the signature and the doc comment", async () => {
  const { document } = await show(inWork("shapes.my"));
  const text = await hoverText(document, place(document, "print(describe(", "describe"));
  assert.match(text, /fun describe\(s: any Shape\) -> str/);
  assert.match(text, /Says how large `s` is\./);
});

test("typing # offers the attributes", async () => {
  const editor = await show(inWork("shapes.my"));
  const end = editor.document.positionAt(editor.document.getText().length);
  editor.selection = new vscode.Selection(end, end);
  await vscode.commands.executeCommand("workbench.action.focusActiveEditorGroup");
  await window.press("#", "Digit3", 51);
  const labels = await until("the suggestions", () =>
    window.eval<string[] | null>(`(() => {
      const w = document.querySelector(".suggest-widget.visible");
      const rows = [...(w?.querySelectorAll(".monaco-list-row .label-name") ?? [])].map((r) => r.textContent);
      return rows.length ? rows : null;
    })()`));
  for (const want of ["derive", "main", "preview", "test"]) assert.ok(labels.includes(want), `${want} in ${labels}`);
  await vscode.commands.executeCommand("hideSuggestWidget");
  await vscode.commands.executeCommand("undo");
  assert.ok(!editor.document.getText().endsWith("#"));
});

test("`any` and `become await` have the keywords' colours", async () => {
  const editor = await show(inWork("shapes.my"));
  editor.revealRange(new vscode.Range(place(editor.document, "become"), place(editor.document, "become")), vscode.TextEditorRevealType.InCenter);
  /** The colour of the word `word` in the line that has `line`. */
  const colour = (line: string, word: string) =>
    window.eval<string | null>(`(() => {
      const row = [...document.querySelectorAll(".view-line")].find((l) => l.textContent.replaceAll("\\u00a0", " ").includes(${JSON.stringify(line)}));
      const span = [...(row?.querySelectorAll("span > span") ?? [])].find((s) => s.textContent.replaceAll("\\u00a0", " ").trim().split(" ").includes(${JSON.stringify(word)}));
      return span ? getComputedStyle(span).color : null;
    })()`);
  const want = await until("the colour of fun", () => colour("fun describe", "fun"));
  const name = await until("the colour of a name", () => colour("fun describe", "describe"));
  assert.notEqual(want, name);
  assert.equal(await colour("fun describe", "any"), want, "any");
  const flow = await until("the colour of return", () => colour("return f", "return"));
  assert.ok([want, flow].includes((await colour("become await", "become"))!), "become");
  assert.ok([want, flow].includes((await colour("become await", "await"))!), "await");
});

test("`<`, `>` and `=>` are operators, not brackets without a partner", async () => {
  const { document } = await show(inWork("ui_counter.my"));
  // coloured once the text is tokenized
  await until("the brackets' colours", () => window.eval<boolean>(`!!document.querySelector(".view-line .bracket-highlighting-0")`));
  assert.ok(document.getText().includes("Increment => {"));
  assert.deepEqual(await window.eval(`[...document.querySelectorAll(".view-line .unexpected-closing-bracket")].map((s) => s.textContent)`), []);
});

test("a file of a project opened by itself finds the project's modules", async () => {
  const file = path.join(REPO, "examples", "genbeya_lite", "src", "views", "previews.my");
  const { document } = await show(file);
  const text = await until("the hover", async () => (await hoverText(document, place(document, "return parse_task(", "parse_task"))) || undefined, 60_000);
  assert.match(text, /fun parse_task\(/);
  assert.deepEqual(errors(document.uri).map((d) => d.message), []);
  await vscode.commands.executeCommand("workbench.action.closeActiveEditor");
});

test("the server started again answers again", async () => {
  const editor = await show(inWork("shapes.my"));
  await vscode.commands.executeCommand("myla.restartLanguageServer");
  await replace(editor, "s.area()", "s.erea()");
  await until("the diagnostic", () => errors(editor.document.uri).some((d) => d.message.includes("erea")));
  assert.match(await hoverText(editor.document, place(editor.document, "print(describe(", "describe")), /fun describe/);
  await replace(editor, "s.erea()", "s.area()");
  await until("no error", () => !errors(editor.document.uri).length);
});

test("a server that hangs is ended and started again", async () => {
  const { document } = await show(inWork("shapes.my"));
  await until("the server", async () => (await hoverText(document, place(document, "print(describe(", "describe"))) !== "");
  const [hung, ...more] = childrenNamed("myla-lsp");
  assert.deepEqual(more, []);
  process.kill(hung, "SIGSTOP");
  try {
    await vscode.commands.executeCommand("myla.restartLanguageServer");
    assert.match(await hoverText(document, place(document, "print(describe(", "describe")), /fun describe/);
    await until("the end of the one that hung", () => !childrenNamed("myla-lsp").includes(hung));
  } finally {
    if (childrenNamed("myla-lsp").includes(hung)) process.kill(hung, "SIGKILL");
  }
});

test("a #preview has a lens, which opens the panel beside it with a picture", async () => {
  await vscode.commands.executeCommand("workbench.action.closeAllEditors");
  const editor = await show(inWork("ui_counter.my"));
  const lenses = await until("the lenses", async () => {
    const found = await vscode.commands.executeCommand<vscode.CodeLens[]>("vscode.executeCodeLensProvider", editor.document.uri);
    return found.length ? found : undefined;
  });
  assert.deepEqual(lenses.map((l) => [l.range.start.line, l.command?.arguments?.[1]]), [
    [place(editor.document, '#preview("Counter"').line, "counter_preview"],
    [place(editor.document, '#preview("Below').line, "negative_preview"],
  ]);
  await vscode.commands.executeCommand(lenses[0].command!.command, ...lenses[0].command!.arguments!);
  const p = await showing();
  const picture = await p.picture();
  assert.deepEqual([picture.width, picture.height], [240, 180]);
  assert.ok(picture.colours > 2, `a picture of ${picture.colours} colours`);
  assert.equal(vscode.window.tabGroups.all.length, 2);
  assert.equal(await p.eval(`getComputedStyle(document.querySelector(".toolbar")).display`), "flex", "the page's own style sheet is loaded");
});

test("a click in the preview is answered", async () => {
  const p = await showing();
  const zero = await p.picture();
  await p.click(145, 95); // "+"
  const one = await changed(p, zero, "another number", 0, 60);
  await p.click(95, 95); // "-"
  const back = await changed(p, one, "the number before", 0, 60);
  assert.ok(back.part(0, 60).same(zero.part(0, 60)), "and is 0 again");
});

test("a save shows the new program without a blank picture in between", async () => {
  const p = await showing();
  const old = await p.picture();
  await p.record();
  const editor = await show(inWork("ui_counter.my"));
  await replace(editor, "ui.preview(Counter { count: 0 }, ())", "ui.preview(Counter { count: 88 }, ())");
  await editor.document.save();
  await until("the build", async () => (await p.recorded()).states.includes("building"), 60_000);
  await showing();
  await changed(p, old, "the new number", 0, 60);
  const seen = await p.recorded();
  assert.deepEqual(seen.states.filter((s) => s === "error" || s === "stopped"), []);
  assert.equal(seen.blank, 0, `${seen.blank} of ${seen.samples} animation frames had no picture`);
  assert.ok(seen.samples > 10, `${seen.samples} samples`);
  await until("the old process's end", () => previewProcesses().length === 1);
});

test("an error is shown over the last picture, and its link goes to the line", async () => {
  const p = await showing();
  const editor = await show(inWork("ui_counter.my"));
  await replace(editor, "self.count += 1", "self.coumt += 1");
  await editor.document.save();
  await until("the error", async () => (await p.state()) === "error", 60_000);
  assert.ok((await p.picture()).colours > 2, "the picture stays");
  const line = place(editor.document, "self.coumt").line;
  assert.equal(await p.eval(`document.getElementById("error-place").textContent`), `ui_counter.my:${line + 1}`);
  editor.selection = new vscode.Selection(0, 0, 0, 0);
  await p.eval(`document.getElementById("error-place").click()`);
  await until("the cursor at the error", () => vscode.window.activeTextEditor?.selection.active.line === line);
  await replace(editor, "self.coumt += 1", "self.count += 1");
  await editor.document.save();
  await showing();
});

test("Ctrl+P in the preview opens Quick Open, once", async () => {
  const p = await showing();
  await p.click(10, 170);
  await window.press("p", "KeyP", 80, true);
  await until("Quick Open", () => window.eval<boolean>(`!!document.querySelector(".quick-input-widget")?.checkVisibility()`));
  await sleep(300);
  // a second Ctrl+P would have gone on to the next file
  assert.equal(await window.eval(`document.querySelectorAll(".quick-input-widget .monaco-list-row.focused")[0]?.dataset.index`), "0");
  await window.press("Escape", "Escape", 27);
  await until("Quick Open closed", () => window.eval<boolean>(`!document.querySelector(".quick-input-widget")?.checkVisibility()`));
});

test("a panel hidden and shown again has its picture, the program going on", async () => {
  const p = await showing();
  const first = await p.picture();
  await p.click(145, 95);
  const before = await changed(p, first, "another number", 0, 60);
  const processes = previewProcesses();
  await show(inWork("shapes.my"), vscode.ViewColumn.Two);
  await until("the page gone", async () => !(await preview()));
  await vscode.commands.executeCommand("workbench.action.closeActiveEditor");
  const again = await showing();
  assert.ok((await again.picture()).part(0, 60).same(before.part(0, 60)), "the number it had");
  assert.deepEqual(previewProcesses(), processes);
});

test("closing the panel leaves no process", async () => {
  await showing();
  assert.equal(previewProcesses().length, 1);
  const panel = vscode.window.tabGroups.all.flatMap((g) => g.tabs).find((t) => t.input instanceof vscode.TabInputWebview);
  assert.ok(await vscode.window.tabGroups.close(panel!));
  await until("the processes' end", () => !previewProcesses().length, 5000);
});

test("the pointer over the picture has the shape the program gives it", async () => {
  await vscode.commands.executeCommand("myla.openPreviewToSide", vscode.Uri.file(inWork("form.my")));
  const p = await showing();
  const shape = () => p.eval<string>(`getComputedStyle(document.getElementById("canvas")).cursor`);
  await p.hover(230, 110);
  await until("the arrow", async () => (await shape()) === "default");
  await p.hover(60, 55);
  await until("the field's bar", async () => (await shape()) === "text");
});

test("the language picker shows the program's words in another language", async () => {
  const p = await showing();
  const own = await p.picture();
  assert.deepEqual((await p.eval<string>(`[...document.getElementById("locale").options].map((o) => o.value).join()`)).split(",").slice(0, 3), ["", "qps", "de-CH"]);
  await p.pick("locale", "de-CH");
  const german = await changed(p, own, "the German word", 10, 30);
  await p.pick("locale", "");
  assert.ok((await changed(p, german, "the own word")).same(own));
});

test("Ctrl+C and Ctrl+V in the preview are VS Code's clipboard", async () => {
  const p = await showing();
  /** The line that shows the name the program has. */
  const name = async () => (await p.picture()).part(85, 115);
  const settled = async (old: Picture, what: string) => (await changed(p, old, what, 85, 115)).part(85, 115);
  const empty = await p.picture();
  await p.click(60, 55);
  for (const c of "abc") await window.press(c, `Key${c.toUpperCase()}`, c.toUpperCase().charCodeAt(0));
  const abc = await settled(empty, "the text typed");
  await vscode.env.clipboard.writeText("before");
  await window.press("a", "KeyA", 65, true);
  await window.press("c", "KeyC", 67, true);
  await until("the copy", async () => (await vscode.env.clipboard.readText()) === "abc");
  // another program's text replaces the selection, once
  await vscode.env.clipboard.writeText("xy");
  let before = await p.picture();
  await window.press("v", "KeyV", 86, true);
  const xy = await settled(before, "the paste");
  await sleep(500);
  assert.ok((await name()).same(xy), "and nothing after it");
  // the same by hand
  before = await p.picture();
  await window.press("a", "KeyA", 65, true);
  await window.press("x", "KeyX", 88, true);
  await until("the cut", async () => (await vscode.env.clipboard.readText()) === "xy");
  await changed(p, before, "the cut's frame", 85, 115);
  for (const c of "xy") await window.press(c, `Key${c.toUpperCase()}`, c.toUpperCase().charCodeAt(0));
  await until("the text by hand", async () => (await name()).same(xy));
  assert.ok(!abc.same(xy));
});

export async function run(): Promise<void> {
  window = await Page.ofWindow(env.E2E_PROFILE);
  await runTests(tests, window);
}
