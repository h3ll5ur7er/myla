import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { publish } from "../downloads.mjs";

// The artifacts as actions/download-artifact unpacks them: a directory per
// artifact (MYLA-739: the windows job's holds myla.exe and myla-lsp.exe).
function artifacts() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "artifacts-"));
  const put = (rel, text) => {
    fs.mkdirSync(path.dirname(path.join(dir, rel)), { recursive: true });
    fs.writeFileSync(path.join(dir, rel), text);
  };
  put("myla-x86_64-linux-abc/myla-x86_64-linux.tar.gz", "linux tarball");
  put("myla-aarch64-linux-abc/myla-aarch64-linux.tar.gz", "arm tarball");
  put("myla-x86_64-windows-abc/myla.exe", "MZ the compiler ".repeat(100));
  put("myla-x86_64-windows-abc/myla-lsp.exe", "MZ the language server");
  put("myla-vscode-extension/myla-0.1.0.vsix", "vsix");
  return dir;
}

test("the downloads: the Linux tarballs, a zip of the Windows tools, the extension", () => {
  const to = fs.mkdtempSync(path.join(os.tmpdir(), "downloads-"));
  const manifest = publish(artifacts(), to, "abc");
  assert.deepEqual(
    manifest.files.map((f) => [f.platform, f.name]).sort(),
    [
      ["aarch64-linux", "myla-aarch64-linux.tar.gz"],
      ["vscode", "myla-vscode.vsix"],
      ["x86_64-linux", "myla-x86_64-linux.tar.gz"],
      ["x86_64-windows", "myla-x86_64-windows.zip"],
    ],
  );
  assert.deepEqual(JSON.parse(fs.readFileSync(path.join(to, "manifest.json"), "utf8")), manifest);
  const zip = path.join(to, "myla-x86_64-windows.zip");
  const win = manifest.files.find((f) => f.platform === "x86_64-windows");
  assert.equal(win.size, fs.statSync(zip).size);
  // a zip that unzip reads, with both tools as they were
  execFileSync("unzip", ["-tq", zip]);
  assert.equal(execFileSync("unzip", ["-p", zip, "myla.exe"], { encoding: "utf8" }), "MZ the compiler ".repeat(100));
  assert.equal(execFileSync("unzip", ["-p", zip, "myla-lsp.exe"], { encoding: "utf8" }), "MZ the language server");
});

test("no artifacts, no files", () => {
  const to = fs.mkdtempSync(path.join(os.tmpdir(), "downloads-"));
  assert.deepEqual(publish(path.join(to, "none"), to, "abc").files, []);
});
