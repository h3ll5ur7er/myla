// A window reload, seen from outside: an extension host under test can't
// outlive one (and keeps nothing of its window), so run.mjs starts a VS Code
// without tests in it, with ui_counter.my open, and this drives it by its
// command palette.
import * as assert from "node:assert/strict";
import { Page } from "./cdp.ts";
import { PreviewPage } from "./previewPage.ts";
import { runTests, sleep, until } from "./tests.ts";

const profile = process.env.E2E_PROFILE!;

async function command(window: Page, title: string): Promise<void> {
  await window.press("F1", "F1", 112);
  await until("the command palette", () => window.eval<boolean>(`!!document.querySelector(".quick-input-widget")?.checkVisibility() && document.activeElement?.tagName === "INPUT"`));
  await window.call("Input.insertText", { text: title });
  await until(`the command ${title}`, () => window.eval<boolean>(`document.querySelector(".quick-input-widget .monaco-list-row.focused")?.textContent.includes(${JSON.stringify(title)}) ?? false`));
  await window.press("Enter", "Enter", 13);
}

export async function run(): Promise<void> {
  const window = await Page.ofWindow(profile);
  await runTests([["a window reload brings the panel back, its toolbar as it was", async () => {
    // the palette has the extension's commands once the file is known as Myla's
    await until("the file", () => window.eval<boolean>(`[...document.querySelectorAll(".statusbar-item")].some((i) => i.textContent.trim() === "Myla")`), 60_000);
    await command(window, "Myla: Open Preview to the Side");
    const before = await PreviewPage.showing(profile, window);
    await before.pick("theme", "light");
    await before.pick("scale", "2");
    await until("the larger picture", async () => (await before.picture()).width === 480);
    // the page keeps its toolbar with VS Code's setState, which is written a moment later
    await sleep(1000);
    await command(window, "Developer: Reload Window");
    await until("the old page's end", async () => !(await PreviewPage.find(profile, window)));
    const after = await PreviewPage.showing(profile, window);
    assert.equal(await after.eval(`document.getElementById("theme").value`), "light");
    const picture = await after.picture();
    assert.deepEqual([picture.width, picture.height], [480, 360], "at scale 2");
  }]], window);
}
