// The preview page's HTML: a toolbar, a canvas, an error over it. Needs
// nothing from VS Code, so the browser test loads exactly this page.
import { randomBytes } from "node:crypto";

export interface PageOptions {
  /** `webview.cspSource`: where the page's own script and style may come from. */
  cspSource: string;
  scriptUri: string;
  styleUri: string;
  /** A fresh nonce for the script (each time the HTML is set). */
  nonce?: string;
  title: string;
}

export function makeNonce(): string {
  return randomBytes(18).toString("base64").replace(/[^A-Za-z0-9]/g, "");
}

// text and double-quoted attributes
const escape = (s: string) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c] as string);

/**
 * The page. Its content security policy allows no remote content: its one
 * script by nonce, its one style sheet from the extension, no images, fonts,
 * frames or connections (frames are decoded with `createImageBitmap` from
 * bytes, which needs no `img-src`).
 */
export function previewHtml(o: PageOptions): string {
  const nonce = o.nonce ?? makeNonce();
  const csp = [
    "default-src 'none'",
    `style-src ${o.cspSource}`,
    `script-src 'nonce-${nonce}'`,
  ].join("; ");
  return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta http-equiv="Content-Security-Policy" content="${escape(csp)}">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link rel="stylesheet" href="${escape(o.styleUri)}">
<title>${escape(o.title)}</title>
</head>
<body>
<header class="toolbar" role="toolbar" aria-label="Preview">
  <select id="preview" title="The file's previews" aria-label="Preview"></select>
  <select id="theme" title="Theme" aria-label="Theme">
    <option value="follow">Follow VS Code</option>
    <option value="light">Light</option>
    <option value="dark">Dark</option>
  </select>
  <select id="locale" title="Language" aria-label="Language"></select>
  <select id="scale" title="Pixels per point" aria-label="Scale">
    <option value="1">1×</option>
    <option value="2">2×</option>
  </select>
  <select id="size" title="Size in points" aria-label="Size"></select>
  <span id="custom" class="custom" hidden>
    <input id="width" type="number" min="16" max="4096" step="1" aria-label="Width" title="Width in points">
    <span aria-hidden="true">×</span>
    <input id="height" type="number" min="16" max="4096" step="1" aria-label="Height" title="Height in points">
  </span>
  <button id="reload" type="button" title="Check, build and start again" aria-label="Reload">⟳</button>
  <span id="status" class="status" role="status" aria-live="polite"></span>
</header>
<main class="stage" id="stage">
  <div class="frame" id="frame">
    <canvas id="canvas" width="0" height="0" aria-label="The preview"></canvas>
    <textarea id="keys" class="keys" aria-label="Keyboard input for the preview" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false"></textarea>
    <div id="error" class="error" role="alert" hidden>
      <div id="error-message" class="error-message"></div>
      <a id="error-place" class="error-place" href="#" hidden></a>
      <pre id="error-detail" class="error-detail" hidden></pre>
    </div>
  </div>
  <div id="empty" class="empty">Starting the preview…</div>
</main>
<script nonce="${nonce}" src="${escape(o.scriptUri)}"></script>
</body>
</html>
`;
}
