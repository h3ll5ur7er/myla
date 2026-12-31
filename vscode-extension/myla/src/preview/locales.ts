// The locales the preview panel offers: those the file's project translates
// to and those lib/ui's own words are in. Needs node but not VS Code.
import * as fs from "node:fs";
import * as path from "node:path";

/** The pseudo-locale, which every catalog has: accented, longer texts in brackets. */
export const PSEUDO = "qps";

/** The tags of the catalogs (`<tag>.ftl`) in `dir`, none if it isn't there. */
function catalogs(dir: string): string[] {
  try {
    return fs.readdirSync(dir).filter((f) => f.endsWith(".ftl")).map((f) => f.slice(0, -".ftl".length));
  } catch {
    return [];
  }
}

/** The folder of the catalogs a manifest names (`locales` of its `[i18n]`), "locales" by default. */
export function localesFolder(manifest: string): string {
  const section = /^\s*\[i18n\]\s*(?:#.*)?$([\s\S]*?)(?=^\s*\[|$(?![\s\S]))/m.exec(manifest)?.[1] ?? "";
  return /^\s*locales\s*=\s*"([^"]*)"/m.exec(section)?.[1] || "locales";
}

/** The locales for a preview of `file`: its project's and, from `stdlib` (the repository's lib), lib/ui's, in order; the pseudo-locale first. */
export function localesFor(file: string, stdlib: string | undefined): string[] {
  const found = new Set(stdlib ? catalogs(path.join(stdlib, "ui", "locales")) : []);
  for (let dir = path.dirname(file); ; dir = path.dirname(dir)) {
    const manifest = path.join(dir, "myla.toml");
    if (fs.existsSync(manifest)) {
      for (const tag of catalogs(path.join(dir, localesFolder(fs.readFileSync(manifest, "utf8"))))) found.add(tag);
      break;
    }
    if (path.dirname(dir) === dir) break;
  }
  found.delete(PSEUDO);
  return [PSEUDO, ...[...found].sort()];
}
