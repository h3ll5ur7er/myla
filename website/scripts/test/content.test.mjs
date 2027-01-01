import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { slugOf, bySlug, moduleSummaries, picturesOf, REPO_ROOT } from "../content.mjs";
import { convertPage } from "../lib/markdown.mjs";

test("a module's name on the site is the last part of its path (MYLA-2005)", () => {
  assert.equal(slugOf("std.io"), "io");
  assert.equal(slugOf("std.data.json"), "json");
  const modules = bySlug([{ name: "std.io" }, { name: "std.data.json" }]);
  assert.deepEqual([...modules.keys()], ["io", "json"]);
  assert.equal(modules.get("json").name, "std.data.json");
});

test("two modules of one name on the site are an error", () => {
  assert.throws(() => bySlug([{ name: "std.map" }, { name: "std.data.map" }]), /std\.data\.map and std\.map would both be \/reference\/map/);
});

test("the summaries of the modules, in folders too", () => {
  const md = "| `std.io` | [[X]] | Input |\n| `std.data.json` | [[Y]] | JSON |\n| `std.linalg.vector`, `std.linalg.vector32` | [[Z]] | Vectors |\n";
  assert.deepEqual([...moduleSummaries(md)], [["io", "Input"], ["json", "JSON"]]);
});

test("a page's picture is copied, and shown from where it is (MYLA-1893)", () => {
  const out = fs.mkdtempSync(path.join(os.tmpdir(), "content-"));
  try {
    const { html } = convertPage("# T\n\n![A \"bar\"](building-title-bar.png)\n", { picture: picturesOf("Tutorial/Building-a-user-interface.md", out) });
    assert.match(html, /<img src="content\/pictures\/Tutorial\/building-title-bar\.png" alt="A &quot;bar&quot;" loading="lazy">/);
    const file = "Tutorial/building-title-bar.png";
    assert.deepEqual(fs.readFileSync(path.join(out, "pictures", file)), fs.readFileSync(path.join(REPO_ROOT, "docs", file)));
    // one that isn't there stops the build
    assert.throws(() => convertPage("![x](none.png)", { picture: picturesOf("Tutorial.md", out) }), /ENOENT/);
  } finally {
    fs.rmSync(out, { recursive: true });
  }
});
