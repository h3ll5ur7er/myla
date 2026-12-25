import { test } from "node:test";
import assert from "node:assert/strict";
import { slugOf, bySlug, moduleSummaries } from "../content.mjs";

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
