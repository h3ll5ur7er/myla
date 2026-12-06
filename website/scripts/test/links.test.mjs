import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { deadLinks, hrefsOf, idsOf } from "../lib/links.mjs";
import { BLOB, REPO } from "../lib/markdown.mjs";

test("the links and ids of some HTML", () => {
  const html = '<h2 id="a-b"><a class="anchor" href="#a-b">#</a>A b</h2><p><a href="/docs/types#x">t</a> <a title="q" href="https://example.com/">e</a></p>';
  assert.deepEqual(hrefsOf(html), ["#a-b", "/docs/types#x", "https://example.com/"]);
  assert.deepEqual([...idsOf(html)], ["a-b"]);
});

test("a dead link to a route, an anchor or a file of the repository is found (MYLA-799)", () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "links-"));
  fs.mkdirSync(path.join(root, "lib", "std"), { recursive: true });
  fs.writeFileSync(path.join(root, "lib", "std", "io.my"), "");
  const pages = new Map([
    ["/docs/types", { ids: new Set(["function-types"]), html: ['<a href="#function-types">ok</a> <a href="#gone">dead</a>'] }],
    [
      "/reference/io",
      {
        ids: new Set(["fun-print"]),
        html: [
          `<a href="/docs/types#function-types">ok</a> <a href="/docs/types">ok</a> <a href="/reference/rt">dead</a> <a href="/docs/types#track_caller">dead</a>`,
          `<a href="${BLOB}/lib/std/io.my#L3">ok</a> <a href="${BLOB}/lib/std/gone.my">dead</a> <a href="${REPO}/tree/master/lib">ok</a> <a href="/learn">ok</a> <a href="https://example.com/">not checked</a>`,
        ],
      },
    ],
  ]);
  assert.deepEqual(deadLinks(pages, { root, routes: ["/learn"] }), [
    { from: "/docs/types", href: "#gone" },
    { from: "/reference/io", href: "/reference/rt" },
    { from: "/reference/io", href: "/docs/types#track_caller" },
    { from: "/reference/io", href: `${BLOB}/lib/std/gone.my` },
  ]);
});

test("an anchor on a route whose ids aren't known isn't checked", () => {
  const pages = new Map([["/docs", { ids: new Set(), html: ['<a href="/learn#anything">ok</a>'] }]]);
  assert.deepEqual(deadLinks(pages, { root: os.tmpdir(), routes: ["/learn"] }), []);
});
