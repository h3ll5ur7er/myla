// What suite.ts and reload.ts share: waiting, and running tests into the
// report run.mjs prints.
import * as fs from "node:fs";
import * as path from "node:path";
import type { Page } from "./cdp.ts";

export const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

/** The value of `f` once it is truthy; asked again every 50 ms. */
export async function until<T>(what: string, f: () => T | Promise<T>, ms = 20_000): Promise<NonNullable<T>> {
  const end = Date.now() + ms;
  for (;;) {
    const v = await f();
    if (v) return v;
    if (Date.now() > end) throw new Error(`timed out waiting for ${what}`);
    await sleep(50);
  }
}

export type Test = [name: string, run: () => Promise<void>];

/** Runs the tests E2E_ONLY names (all without it), in order, adds them to the report, and throws if one failed. */
export async function runTests(tests: Test[], window: Page): Promise<void> {
  const { E2E_ONLY: only, E2E_SHOTS: shots } = process.env;
  const report = process.env.E2E_REPORT!;
  const done: { name: string; ms: number; error?: string }[] = fs.existsSync(report) ? JSON.parse(fs.readFileSync(report, "utf8")) : [];
  let failed = false;
  for (const [name, run] of tests) {
    if (only && !only.split("|").some((o) => name.includes(o))) continue;
    const t0 = Date.now();
    let error: string | undefined;
    try {
      await run();
    } catch (err) {
      failed = true;
      error = (err as Error).stack ?? String(err);
    }
    done.push({ name, ms: Date.now() - t0, ...(error ? { error } : {}) });
    fs.writeFileSync(report, JSON.stringify(done));
    if (shots) {
      const shot = await window.call<{ data: string }>("Page.captureScreenshot");
      fs.writeFileSync(path.join(shots, `${String(done.length).padStart(2, "0")}.png`), Buffer.from(shot.data, "base64"));
    }
  }
  if (failed) throw new Error("tests failed");
}
