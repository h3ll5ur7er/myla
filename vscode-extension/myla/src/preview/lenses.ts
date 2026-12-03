// Where the "Preview" code lenses go: a cheap text scan for `#preview` (so a
// file without one costs nothing), and the places `myla preview --list`
// gives. Needs nothing from VS Code.
import type { PreviewInfo } from "./protocol.ts";

/** A lens: the 0-based line it sits on (the `#preview` attribute's) and the preview it opens. */
export interface PreviewLens {
  line: number;
  name: string;
  title: string;
}

const ATTRIBUTE = /^\s*#preview\b/;
const FUN = /^\s*(?:pub\s+)?fun\s+([A-Za-z_][A-Za-z0-9_]*)/;

/** Whether a text has a `#preview` attribute at all (the cheap test before anything else). */
export function hasPreviewAttribute(text: string): boolean {
  return /^[ \t]*#preview\b/m.test(text);
}

/**
 * The `#preview` functions as the text shows them: each attribute line, and
 * the `fun` it is on (other attributes, comments and blank lines may come
 * between). The title is the attribute's first string, else the name.
 */
export function scanPreviews(text: string): PreviewLens[] {
  const lines = text.split(/\r?\n/);
  const out: PreviewLens[] = [];
  for (let i = 0; i < lines.length; i++) {
    if (!ATTRIBUTE.test(lines[i])) continue;
    for (let j = i + 1; j < lines.length && j <= i + 20; j++) {
      const fun = FUN.exec(lines[j]);
      if (fun) {
        const title = /^\s*#preview\s*\(\s*"((?:[^"\\]|\\.)*)"/.exec(lines[i]);
        out.push({ line: i, name: fun[1], title: title ? title[1].replace(/\\(.)/g, "$1") : fun[1] });
        break;
      }
      const t = lines[j].trim();
      if (t && !t.startsWith("#") && !t.startsWith("//")) break;
    }
  }
  return out;
}

/**
 * The lenses of a listing: each preview at its `#preview` attribute (the
 * nearest one above its 1-based `line`, which may be the `fun`'s line or the
 * attribute's), dropped when its line is outside the text.
 */
export function lensesFromListing(list: PreviewInfo[], text: string): PreviewLens[] {
  const lines = text.split(/\r?\n/);
  const out: PreviewLens[] = [];
  for (const p of list) {
    let at = p.line - 1;
    if (at < 0 || at >= lines.length) continue;
    for (let k = at; k >= 0 && k >= at - 20; k--) {
      if (ATTRIBUTE.test(lines[k])) {
        at = k;
        break;
      }
    }
    out.push({ line: at, name: p.name, title: p.title });
  }
  return out.sort((a, b) => a.line - b.line);
}
