// The locales the preview panel offers (src/preview/locales.ts).
import { test } from "node:test";
import assert from "node:assert/strict";
import * as fs from "node:fs";
import * as os from "node:os";
import * as path from "node:path";
import { localesFolder, localesFor } from "../../src/preview/locales.ts";

test("the manifest's folder of catalogs", () => {
  assert.equal(localesFolder('[package]\nname = "a"\n'), "locales");
  assert.equal(localesFolder('[package]\nname = "a"\n\n[i18n] # texts\nreference = "en-GB"\nlocales = "texts/all"\n'), "texts/all");
  assert.equal(localesFolder('[i18n]\nlocales = "a"\n[other]\nlocales = "b"\n'), "a");
  // another section's key isn't it
  assert.equal(localesFolder('[i18n]\nreference = "fr"\n[other]\nlocales = "b"\n'), "locales");
});

test("the project's locales and lib/ui's, once each and in order, the pseudo-locale first", () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "myla-locales-"));
  const write = (name: string, text = "") => {
    fs.mkdirSync(path.dirname(path.join(root, name)), { recursive: true });
    fs.writeFileSync(path.join(root, name), text);
  };
  try {
    write("lib/ui/locales/fr.ftl");
    write("lib/ui/locales/de-CH.ftl");
    write("app/myla.toml", '[i18n]\nlocales = "texts"\n');
    write("app/texts/fr.ftl");
    write("app/texts/rm.ftl");
    write("app/texts/notes.txt");
    write("app/src/views/a.my");
    write("alone/b.my");
    const file = path.join(root, "app", "src", "views", "a.my");
    const lib = path.join(root, "lib");
    assert.deepEqual(localesFor(file, lib), ["qps", "de-CH", "fr", "rm"]);
    assert.deepEqual(localesFor(file, undefined), ["qps", "fr", "rm"]);
    assert.deepEqual(localesFor(path.join(root, "alone", "b.my"), lib), ["qps", "de-CH", "fr"]);
  } finally {
    fs.rmSync(root, { recursive: true });
  }
});
