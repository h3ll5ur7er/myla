// Bundles the extension and the standalone debug adapter into out/, with
// vscode-languageclient inlined, so the .vsix needs no node_modules, and the
// preview page's script (src/preview/webview/main.ts) into out/preview.js for
// the browser.
//   node esbuild.mjs            one build
//   node esbuild.mjs --watch    rebuild on change
import * as esbuild from "esbuild";

const watch = process.argv.includes("--watch");

const options = {
  entryPoints: {
    extension: "src/extension.ts",
    debugAdapter: "src/debug/adapterMain.ts",
  },
  outdir: "out",
  bundle: true,
  platform: "node",
  format: "cjs",
  // VS Code 1.90 runs extensions on Node 20
  target: "node20",
  external: ["vscode"],
  // a release build is minified; `--watch` keeps it readable, with source maps
  minify: !watch,
  keepNames: true,
  sourcemap: watch ? "linked" : false,
  logLevel: "info",
};

// the preview's page: a script for the webview (Chromium), no node
const page = {
  entryPoints: { preview: "src/preview/webview/main.ts" },
  outdir: "out",
  bundle: true,
  platform: "browser",
  format: "iife",
  target: "chrome120",
  minify: !watch,
  sourcemap: watch ? "linked" : false,
  logLevel: "info",
};

if (watch) {
  for (const o of [options, page]) await (await esbuild.context(o)).watch();
} else {
  await Promise.all([esbuild.build(options), esbuild.build(page)]);
}
